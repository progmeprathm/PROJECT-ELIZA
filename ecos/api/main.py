import asyncio
import datetime
import json
import os
from pathlib import Path
from typing import Optional
import uuid

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from llms.keys import load_saved_keys, set_api_key
from ..db import database, models
from ..kernel.automation_runner import automation_loop, execute_scheduled_task
from ..kernel.event_bus import event_bus
from ..kernel.folder_indexer import mount_and_index_folder
from ..kernel.intent_engine import execute_goal_plan, process_intent
from ..kernel.knowledge import knowledge_manager
from ..kernel.llm_router import llm_router
from ..kernel.memory import memory_manager
from ..kernel.planner import planner
from ..kernel.settings_store import load_settings, save_settings
from ..kernel.simulator import simulator
from ..kernel.world_model import world_model
from ..paths import get_data_dir

app = FastAPI(title="E.L.I.Z.A. Personal Intelligence Environment API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_automation_task: Optional[asyncio.Task] = None


@app.on_event("startup")
async def startup():
    global _automation_task
    load_saved_keys()
    async with database.engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)
    if _automation_task is None or _automation_task.done():
        _automation_task = asyncio.create_task(automation_loop())


@app.on_event("shutdown")
async def shutdown():
    global _automation_task
    if _automation_task and not _automation_task.done():
        _automation_task.cancel()


@app.get("/api/health")
async def health():
    return {"status": "ok", "data_dir": str(get_data_dir())}


@app.get("/api/settings")
async def get_settings():
    return load_settings()


@app.post("/api/settings")
async def update_settings(payload: dict):
    return save_settings(payload)


@app.get("/api/models/status")
async def get_models_status():
    return await llm_router.detect_available_models()


@app.post("/api/models/keys")
async def save_provider_key(payload: dict):
    provider = payload.get("provider", "").strip().lower()
    api_key = payload.get("api_key", "").strip()
    if not provider or not api_key:
        raise HTTPException(status_code=400, detail="provider and api_key are required")
    set_api_key(provider, api_key, persist=True)
    return {"status": "saved", "provider": provider}


@app.get("/api/events")
async def get_recent_events(limit: int = 50):
    return event_bus.get_recent_events(limit=limit)


@app.post("/api/intent")
async def handle_intent(payload: dict, db: AsyncSession = Depends(database.get_db)):
    message = payload.get("message", "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")
    return await process_intent(
        db=db,
        message=message,
        project_id=payload.get("project_id"),
        conversation_id=payload.get("conversation_id"),
        auto_approve=bool(payload.get("auto_approve", False)),
    )


@app.post("/api/chat")
async def chat_interaction(payload: dict, db: AsyncSession = Depends(database.get_db)):
    user_msg = payload.get("message", "").strip()
    if not user_msg:
        return {"response": ""}
    return await process_intent(
        db=db,
        message=user_msg,
        project_id=payload.get("project_id"),
        conversation_id=payload.get("conversation_id"),
        auto_approve=bool(payload.get("auto_approve", False)),
    )


@app.get("/api/conversations")
async def get_conversations(project_id: Optional[str] = None, db: AsyncSession = Depends(database.get_db)):
    q = select(models.Conversation)
    if project_id:
        q = q.filter(models.Conversation.project_id == project_id)
    res = await db.execute(q)
    return list(res.scalars().all())


@app.post("/api/conversations")
async def create_conversation(payload: dict, db: AsyncSession = Depends(database.get_db)):
    conv = models.Conversation(
        id=f"conv_{uuid.uuid4().hex[:8]}",
        title=payload.get("title", "New Conversation"),
        project_id=payload.get("project_id"),
        assistant_id=payload.get("assistant_id", "architect"),
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


@app.get("/api/conversations/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str, db: AsyncSession = Depends(database.get_db)):
    res = await db.execute(
        select(models.Message).filter(models.Message.conversation_id == conversation_id)
    )
    return list(res.scalars().all())


@app.get("/api/goals")
async def get_goals(project_id: Optional[str] = None, db: AsyncSession = Depends(database.get_db)):
    q = select(models.Goal)
    if project_id:
        q = q.filter(models.Goal.project_id == project_id)
    result = await db.execute(q)
    goals = list(result.scalars().all())
    return [
        {
            "id": g.id,
            "title": g.title,
            "priority": g.priority,
            "progress": g.progress,
            "status": g.status,
            "activity": g.activity,
            "next_step": g.next_step,
            "project_id": g.project_id,
            "conversation_id": g.conversation_id,
            "requires_approval": g.requires_approval,
            "plan": g.plan,
            "created_at": g.created_at,
        }
        for g in goals
    ]


@app.post("/api/goals")
async def create_goal(goal: dict, db: AsyncSession = Depends(database.get_db)):
    title = goal.get("title", "Untitled Goal")
    generated_plan = await planner.decompose(title)
    await memory_manager.extract_and_store(db, title, source="Goal", project_id=goal.get("project_id"))
    await world_model.extract_and_store_graph(db, title)

    new_goal = models.Goal(
        id=goal.get("id", f"goal_{uuid.uuid4().hex[:8]}"),
        title=title,
        priority=goal.get("priority", "Medium"),
        project_id=goal.get("project_id"),
        plan=generated_plan,
    )
    db.add(new_goal)
    await db.commit()
    await db.refresh(new_goal)

    await event_bus.emit_event(
        "TaskCreated",
        {"goal_id": new_goal.id, "title": new_goal.title, "project_id": new_goal.project_id},
        module="Planner",
    )
    return {
        "id": new_goal.id,
        "title": new_goal.title,
        "priority": new_goal.priority,
        "progress": new_goal.progress,
        "status": new_goal.status,
        "project_id": new_goal.project_id,
        "plan": new_goal.plan,
    }


@app.get("/api/approvals")
async def get_approvals(status: Optional[str] = None, db: AsyncSession = Depends(database.get_db)):
    q = select(models.ApprovalRequest)
    if status:
        q = q.filter(models.ApprovalRequest.status == status)
    res = await db.execute(q)
    return list(res.scalars().all())


@app.post("/api/approvals/{approval_id}/resolve")
async def resolve_approval(approval_id: str, payload: dict, db: AsyncSession = Depends(database.get_db)):
    res = await db.execute(select(models.ApprovalRequest).filter(models.ApprovalRequest.id == approval_id))
    approval = res.scalars().first()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found")

    decision = payload.get("decision", "APPROVED").upper()
    approval.status = "APPROVED" if decision == "APPROVED" else "REJECTED"
    approval.resolved_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    await db.commit()

    execution_result = None
    if approval.goal_id:
        g_res = await db.execute(select(models.Goal).filter(models.Goal.id == approval.goal_id))
        goal = g_res.scalars().first()
        if goal:
            if approval.status == "APPROVED":
                if isinstance(payload.get("steps"), list):
                    goal.plan = payload["steps"]
                execution_result = await execute_goal_plan(db, goal)
            else:
                goal.status = "REJECTED"
                goal.activity = "Rejected by user"
                await db.commit()

    return {"approval_id": approval.id, "status": approval.status, "execution": execution_result}


@app.get("/api/knowledge")
async def search_knowledge(q: str = "", project_id: Optional[str] = None, db: AsyncSession = Depends(database.get_db)):
    query = select(models.Document)
    if project_id:
        query = query.filter(models.Document.project_id == project_id)
    if q:
        query = query.filter(models.Document.title.ilike(f"%{q}%") | models.Document.content.ilike(f"%{q}%"))
    res = await db.execute(query.limit(50))
    return list(res.scalars().all())


@app.post("/api/knowledge")
async def add_knowledge(payload: dict, db: AsyncSession = Depends(database.get_db)):
    doc = models.Document(
        id=f"doc_{uuid.uuid4().hex[:8]}",
        title=payload.get("title", "Untitled"),
        content=payload.get("content", ""),
        source_url=payload.get("source_url", ""),
        project_id=payload.get("project_id"),
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc


@app.get("/api/projects")
async def get_projects(db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(select(models.Project))
    return list(result.scalars().all())


@app.post("/api/projects")
async def create_project(payload: dict, db: AsyncSession = Depends(database.get_db)):
    proj = models.Project(
        id=f"proj_{uuid.uuid4().hex[:8]}",
        name=payload.get("name", "New Project"),
        description=payload.get("description", ""),
    )
    db.add(proj)
    await db.commit()
    await db.refresh(proj)
    return proj


@app.get("/api/projects/{project_id}")
async def get_project_detail(project_id: str, db: AsyncSession = Depends(database.get_db)):
    proj_res = await db.execute(select(models.Project).filter(models.Project.id == project_id))
    project = proj_res.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    convs = list((await db.execute(select(models.Conversation).filter(models.Conversation.project_id == project_id))).scalars().all())
    docs = list((await db.execute(select(models.Document).filter(models.Document.project_id == project_id))).scalars().all())
    folders = list((await db.execute(select(models.MountedFolder).filter(models.MountedFolder.project_id == project_id))).scalars().all())
    goals = list((await db.execute(select(models.Goal).filter(models.Goal.project_id == project_id))).scalars().all())
    memories = await memory_manager.retrieve(db, project_id=project_id, limit=50)

    return {
        "project": project,
        "conversations": convs,
        "documents": docs,
        "mounted_folders": folders,
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "priority": g.priority,
                "progress": g.progress,
                "status": g.status,
                "activity": g.activity,
                "plan": g.plan,
            }
            for g in goals
        ],
        "memories": memories,
    }


@app.get("/api/projects/{project_id}/folders")
async def list_project_folders(project_id: str, db: AsyncSession = Depends(database.get_db)):
    res = await db.execute(select(models.MountedFolder).filter(models.MountedFolder.project_id == project_id))
    return list(res.scalars().all())


@app.post("/api/projects/{project_id}/folders")
async def mount_project_folder(project_id: str, payload: dict, db: AsyncSession = Depends(database.get_db)):
    folder_path = payload.get("folder_path", "").strip()
    if not folder_path:
        raise HTTPException(status_code=400, detail="folder_path is required")
    permission = payload.get("permission", "read")
    try:
        return await mount_and_index_folder(db, project_id, folder_path, permission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/agents")
async def get_agents(db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(select(models.Agent))
    return list(result.scalars().all())


@app.post("/api/agents")
async def create_agent(payload: dict, db: AsyncSession = Depends(database.get_db)):
    agent = models.Agent(
        id=f"agent_{uuid.uuid4().hex[:8]}",
        name=payload.get("name", "New Agent"),
        role=payload.get("role", "Worker"),
        capabilities=payload.get("capabilities", "[]"),
        status=payload.get("status", "Idle"),
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@app.get("/api/skills")
async def get_skills(db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(select(models.Skill))
    return list(result.scalars().all())


@app.post("/api/skills")
async def create_skill(payload: dict, db: AsyncSession = Depends(database.get_db)):
    skill = models.Skill(
        id=f"skill_{uuid.uuid4().hex[:8]}",
        name=payload.get("name", "new_skill"),
        description=payload.get("description", "A cognitive skill"),
        endpoint_mock=payload.get("endpoint_mock", ""),
    )
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return skill


@app.get("/api/memory")
async def get_memories(project_id: Optional[str] = None, db: AsyncSession = Depends(database.get_db)):
    return await memory_manager.retrieve(db, project_id=project_id)


@app.get("/api/world")
async def get_world(db: AsyncSession = Depends(database.get_db)):
    return await world_model.retrieve_graph(db)


@app.post("/api/simulate")
async def simulate_plan(payload: dict, db: AsyncSession = Depends(database.get_db)):
    plan = payload.get("plan", [])
    goal_title = payload.get("goal_title", "")
    return await simulator.simulate(db, plan, goal_title)


@app.get("/api/automations")
async def list_automations(db: AsyncSession = Depends(database.get_db)):
    res = await db.execute(select(models.ScheduledTask))
    return list(res.scalars().all())


@app.post("/api/automations")
async def create_automation(payload: dict, db: AsyncSession = Depends(database.get_db)):
    task = models.ScheduledTask(
        id=f"auto_{uuid.uuid4().hex[:8]}",
        name=payload.get("name", "Scheduled Workflow"),
        prompt=payload.get("prompt", "Summarize project status"),
        interval_minutes=float(payload.get("interval_minutes", 60)),
        project_id=payload.get("project_id"),
        enabled=bool(payload.get("enabled", True)),
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


@app.post("/api/automations/{task_id}/run")
async def run_automation_now(task_id: str):
    output = await execute_scheduled_task(task_id)
    if output is None:
        raise HTTPException(status_code=404, detail="Automation not found")
    return {"status": "COMPLETED", "output": output}


@app.post("/api/automations/{task_id}/toggle")
async def toggle_automation(task_id: str, db: AsyncSession = Depends(database.get_db)):
    res = await db.execute(select(models.ScheduledTask).filter(models.ScheduledTask.id == task_id))
    task = res.scalars().first()
    if not task:
        raise HTTPException(status_code=404, detail="Automation not found")
    task.enabled = not task.enabled
    await db.commit()
    await db.refresh(task)
    return task


@app.websocket("/ws/stream")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    queue = event_bus.subscribe("thought_stream")
    try:
        while True:
            trace_event = await queue.get()
            await websocket.send_text(json.dumps(trace_event))
    except WebSocketDisconnect:
        event_bus.unsubscribe("thought_stream", queue)


# Serve built studio-ui/dist SPA when available
_DIST_DIR = Path(__file__).resolve().parents[2] / "studio-ui" / "dist"
if _DIST_DIR.exists() and (_DIST_DIR / "index.html").exists():
    assets_dir = _DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        candidate = _DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_DIST_DIR / "index.html"))

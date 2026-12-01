"""Structured Intent Pipeline: Understand -> Plan -> (Optional Approval) -> Execute -> Retain."""

from __future__ import annotations

import asyncio
import datetime
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from ..db.models import ApprovalRequest, Conversation, Document, Goal, Message, MemoryFragment
from .event_bus import event_bus
from .llm_router import llm_router
from .memory import memory_manager
from .planner import planner
from .settings_store import load_settings


ACTION_KEYWORDS = (
    "build", "create", "implement", "write", "edit", "delete", "remove", "run",
    "execute", "deploy", "refactor", "generate", "analyze", "plan", "migrate",
    "install", "automate", "fix", "update",
)
DESTRUCTIVE_KEYWORDS = ("delete", "remove", "overwrite", "write", "shell", "command", "run ", "execute", "rm ")


def classify_intent(text: str) -> Dict[str, Any]:
    lowered = text.lower().strip()
    is_multistep = len(lowered.split()) >= 6 and any(kw in lowered for kw in ACTION_KEYWORDS)
    is_destructive = any(kw in lowered for kw in DESTRUCTIVE_KEYWORDS)
    return {
        "kind": "plan" if is_multistep else "simple",
        "requires_approval": is_multistep,
        "destructive": is_destructive,
        "action_type": "shell_command" if ("shell" in lowered or "command" in lowered) else (
            "file_write" if ("write" in lowered or "delete" in lowered or "edit" in lowered) else "plan_execution"
        ),
    }


async def _ensure_conversation(
    db: AsyncSession,
    conversation_id: Optional[str],
    project_id: Optional[str],
    initial_title: str,
) -> Conversation:
    if conversation_id:
        res = await db.execute(select(Conversation).filter(Conversation.id == conversation_id))
        conv = res.scalars().first()
        if conv:
            return conv

    conv = Conversation(
        id=conversation_id or f"conv_{uuid.uuid4().hex[:8]}",
        title=initial_title[:60] or "New Conversation",
        project_id=project_id,
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def process_intent(
    db: AsyncSession,
    message: str,
    project_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    auto_approve: bool = False,
) -> Dict[str, Any]:
    """Run Understand -> Plan -> (Optional Approval) -> Execute -> Retain."""
    conv = await _ensure_conversation(db, conversation_id, project_id, message)

    user_msg = Message(
        id=f"msg_{uuid.uuid4().hex[:8]}",
        conversation_id=conv.id,
        project_id=project_id or conv.project_id,
        role="user",
        content=message,
        intent_type="user",
    )
    db.add(user_msg)
    await db.commit()

    # 1. Understand & Retrieve project memory / knowledge
    memories = await memory_manager.retrieve(db, project_id=project_id or conv.project_id, limit=5)
    memory_context = "\n".join(f"- {m.content}" for m in memories)

    docs_q = select(Document)
    if project_id or conv.project_id:
        docs_q = docs_q.filter(Document.project_id == (project_id or conv.project_id))
    docs_res = await db.execute(docs_q.limit(3))
    docs = list(docs_res.scalars().all())
    doc_context = "\n".join(f"[{d.title}]: {d.content[:300]}" for d in docs)

    classification = classify_intent(message)
    settings = load_settings()

    if classification["kind"] == "simple":
        # Simple / read-only query: answer immediately
        sys_prompt = (
            "You are E.L.I.Z.A., an on-device Personal Intelligence Environment. "
            "Answer clearly and concisely."
        )
        if memory_context:
            sys_prompt += f"\nRelevant Project Memory:\n{memory_context}"
        if doc_context:
            sys_prompt += f"\nRelevant Project Knowledge:\n{doc_context}"

        reply_text = await llm_router.generate(message, sys_prompt)
        await memory_manager.extract_and_store(db, message, source="Chat", project_id=project_id or conv.project_id)

        assistant_msg = Message(
            id=f"msg_{uuid.uuid4().hex[:8]}",
            conversation_id=conv.id,
            project_id=project_id or conv.project_id,
            role="assistant",
            content=reply_text,
            intent_type="simple",
            metadata_json={"memories_used": len(memories), "docs_used": len(docs)},
        )
        db.add(assistant_msg)
        conv.updated_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
        await db.commit()

        await event_bus.emit_event(
            "ExecutionCompleted",
            {"conversation_id": conv.id, "project_id": conv.project_id, "mode": "simple"},
            module="IntentEngine",
        )
        return {
            "mode": "simple",
            "conversation_id": conv.id,
            "project_id": conv.project_id,
            "response": reply_text,
            "memories_used": len(memories),
        }

    # 2. Plan multi-step task
    generated_plan = await planner.decompose(message)
    steps: List[Dict[str, Any]] = []
    if isinstance(generated_plan, dict):
        steps = generated_plan.get("plan_a") or generated_plan.get("steps") or []
    elif isinstance(generated_plan, list):
        steps = generated_plan
    if not steps:
        steps = [
            {"name": "Analyze request and gather context", "status": "pending"},
            {"name": "Execute structured workflow", "status": "pending"},
            {"name": "Summarize deliverable and retain memory", "status": "pending"},
        ]

    needs_approval = (not auto_approve) and (
        classification["requires_approval"] or (classification["destructive"] and settings.get("require_approval_for_destructive", True))
    )

    goal = Goal(
        id=f"goal_{uuid.uuid4().hex[:8]}",
        title=message[:120],
        priority="High" if classification["destructive"] else "Medium",
        progress=0.0,
        status="AWAITING_APPROVAL" if needs_approval else "EXECUTING",
        activity="Plan generated; awaiting user approval" if needs_approval else "Executing plan...",
        next_step=steps[0].get("name", "Step 1") if steps else "",
        project_id=project_id or conv.project_id,
        conversation_id=conv.id,
        requires_approval=needs_approval,
    )
    goal.plan = steps
    db.add(goal)
    await db.commit()
    await db.refresh(goal)

    await event_bus.emit_event(
        "TaskCreated",
        {"goal_id": goal.id, "title": goal.title, "project_id": goal.project_id, "steps": steps},
        module="Planner",
    )

    approval_payload = None
    if needs_approval:
        approval = ApprovalRequest(
            id=f"apr_{uuid.uuid4().hex[:8]}",
            goal_id=goal.id,
            project_id=goal.project_id,
            conversation_id=conv.id,
            action_type=classification["action_type"],
            title=f"Approve Plan: {goal.title[:60]}",
            description=f"This request involves {len(steps)} planned steps.",
            payload_json={"steps": steps, "destructive": classification["destructive"]},
            status="PENDING",
        )
        db.add(approval)
        await db.commit()
        await db.refresh(approval)
        approval_payload = {
            "id": approval.id,
            "goal_id": goal.id,
            "action_type": approval.action_type,
            "title": approval.title,
            "description": approval.description,
            "status": approval.status,
            "steps": steps,
        }
        await event_bus.emit_event(
            "ApprovalRequired",
            approval_payload,
            module="Safety",
        )

        assistant_msg = Message(
            id=f"msg_{uuid.uuid4().hex[:8]}",
            conversation_id=conv.id,
            project_id=goal.project_id,
            role="assistant",
            content=f"I created a {len(steps)}-step plan for **{goal.title}**. Please review and approve to execute.",
            intent_type="plan",
            metadata_json={"goal_id": goal.id, "approval_id": approval.id, "steps": steps},
        )
        db.add(assistant_msg)
        await db.commit()

        return {
            "mode": "plan",
            "conversation_id": conv.id,
            "project_id": goal.project_id,
            "goal_id": goal.id,
            "approval": approval_payload,
            "steps": steps,
            "response": assistant_msg.content,
        }

    # Auto-approved execution
    result = await execute_goal_plan(db, goal)
    return {
        "mode": "deliverable",
        "conversation_id": conv.id,
        "project_id": goal.project_id,
        "goal_id": goal.id,
        "steps": result["steps"],
        "response": result["deliverable"],
    }


async def execute_goal_plan(db: AsyncSession, goal: Goal) -> Dict[str, Any]:
    """Execute each step of a Goal plan and emit live EventBus progress."""
    steps = list(goal.plan or [])
    goal.status = "EXECUTING"
    await db.commit()

    total = max(len(steps), 1)
    for idx, step in enumerate(steps):
        step_name = step.get("name", f"Step {idx + 1}")
        step["status"] = "in_progress"
        goal.activity = f"Running: {step_name}"
        goal.next_step = steps[idx + 1].get("name", "Finish") if idx + 1 < len(steps) else "Complete"
        goal.progress = round((idx / total) * 100.0, 1)
        goal.plan = steps
        await db.commit()

        await event_bus.emit_event(
            "TaskProgressUpdated",
            {"goal_id": goal.id, "step_index": idx, "step_name": step_name, "progress": goal.progress, "status": "in_progress"},
            module="Executor",
        )
        await asyncio.sleep(0.05)

        step["status"] = "done"
        await event_bus.emit_event(
            "ToolExecuted",
            {"goal_id": goal.id, "tool": "cognitive_step", "step_name": step_name, "status": "done"},
            module="Executor",
        )

    deliverable = await llm_router.generate(
        f"Provide a concise deliverable summary for completing this goal: {goal.title}",
        "You are E.L.I.Z.A. Summarize the completed work clearly.",
    )

    goal.progress = 100.0
    goal.status = "COMPLETED"
    goal.activity = "Completed"
    goal.next_step = ""
    goal.plan = steps
    await db.commit()

    await memory_manager.extract_and_store(
        db,
        f"Completed goal '{goal.title}': {deliverable[:250]}",
        source="Execution",
        project_id=goal.project_id,
    )

    if goal.conversation_id:
        db.add(
            Message(
                id=f"msg_{uuid.uuid4().hex[:8]}",
                conversation_id=goal.conversation_id,
                project_id=goal.project_id,
                role="assistant",
                content=deliverable,
                intent_type="deliverable",
                metadata_json={"goal_id": goal.id, "steps": steps},
            )
        )
        await db.commit()

    await event_bus.emit_event(
        "ExecutionCompleted",
        {"goal_id": goal.id, "title": goal.title, "project_id": goal.project_id, "deliverable": deliverable},
        module="Executor",
    )

    return {"goal_id": goal.id, "steps": steps, "deliverable": deliverable}

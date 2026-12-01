"""Lightweight SQLite-backed scheduled workflow runner for E.L.I.Z.A."""

from __future__ import annotations

import asyncio
import datetime
from typing import Optional

from sqlalchemy.future import select

from ..db.database import AsyncSessionLocal
from ..db.models import ScheduledTask
from .event_bus import event_bus
from .llm_router import llm_router


async def execute_scheduled_task(task_id: str) -> Optional[str]:
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(ScheduledTask).filter(ScheduledTask.id == task_id))
        task = res.scalars().first()
        if not task:
            return None

        output = await llm_router.generate(
            task.prompt,
            "You are E.L.I.Z.A. Automation Runner. Execute this scheduled check concisely.",
        )
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        task.last_run_at = now
        task.last_status = "COMPLETED"
        task.last_output = output
        await db.commit()

        await event_bus.emit_event(
            "ExecutionCompleted",
            {
                "automation_id": task.id,
                "name": task.name,
                "project_id": task.project_id,
                "deliverable": output,
            },
            module="Automation",
        )
        return output


async def automation_loop() -> None:
    """Periodic background loop checking due ScheduledTasks."""
    while True:
        try:
            async with AsyncSessionLocal() as db:
                res = await db.execute(select(ScheduledTask).filter(ScheduledTask.enabled == True))  # noqa: E712
                tasks = list(res.scalars().all())
                now = datetime.datetime.now(datetime.timezone.utc)
                for t in tasks:
                    due = False
                    if not t.last_run_at:
                        due = True
                    else:
                        try:
                            last = datetime.datetime.fromisoformat(t.last_run_at)
                            elapsed_min = (now - last).total_seconds() / 60.0
                            if elapsed_min >= float(t.interval_minutes or 60):
                                due = True
                        except Exception:
                            due = True
                    if due:
                        await execute_scheduled_task(t.id)
        except asyncio.CancelledError:
            break
        except Exception:
            pass
        await asyncio.sleep(30)

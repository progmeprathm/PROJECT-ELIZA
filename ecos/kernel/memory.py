import json
import uuid
from typing import List, Dict, Any, Optional, Union
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from ..db.models import MemoryFragment
from .llm_router import llm_router
from .event_bus import event_bus

class MemoryManager:
    def __init__(self) -> None:
        pass

    async def extract_and_store(
        self,
        db: AsyncSession,
        context: Union[str, Dict[str, Any]],
        source: str = "Chat",
        operation_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> List[str]:
        """Uses LLM to extract beliefs and facts from text, then stores them."""
        await event_bus.publish("thought_stream", {
            "type": "thought",
            "content": f"Extracting cognitive fragments from {source}...",
            "module": "Memory"
        })
        if operation_id:
            query = select(MemoryFragment).filter(MemoryFragment.operation_id == operation_id)
            result = await db.execute(query)
            existing = result.scalars().first()
            if existing:
                await event_bus.publish("telemetry", {
                    "event": "MemoryIdempotentSkip",
                    "operation_id": operation_id
                })
                return []
                
        prompt = f"Extract exactly 2 core facts or user beliefs from the following text. Return ONLY a JSON array of strings.\nText: {context}"
        system = "You are the Memory module. Output strictly valid JSON."
        
        try:
            response = await llm_router.generate(prompt, system)
            # Naive parse
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
                
            facts = json.loads(response.strip())
            
            import datetime
            for fact in facts:
                frag = MemoryFragment(
                    id=f"mem_{uuid.uuid4().hex[:8]}",
                    content=fact,
                    tier="Working",
                    confidence=0.9,
                    source=source,
                    agent=context.get("agent_id", "unknown") if isinstance(context, dict) else "unknown",
                    goal=context.get("goal_id", "") if isinstance(context, dict) else "",
                    project_id=project_id,
                    created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    operation_id=operation_id or ""
                )
                db.add(frag)
                
                # Emit MemoryWritten event
                await event_bus.publish("telemetry", {
                    "event": "MemoryWritten",
                    "memory_id": frag.id,
                    "source": frag.source,
                    "agent": frag.agent,
                    "goal": frag.goal,
                    "created_at": frag.created_at,
                    "confidence": frag.confidence
                })
                
            await db.commit()
            
            await event_bus.publish("thought_stream", {
                "type": "thought",
                "content": f"Stored {len(facts)} memory fragments.",
                "module": "Memory"
            })
            
            return facts
        except Exception as e:
            print(f"Memory extraction failed: {e}")
            return []

    async def retrieve(
        self,
        db: AsyncSession,
        tier: Optional[str] = None,
        project_id: Optional[str] = None,
        limit: int = 20,
    ) -> List[MemoryFragment]:
        query = select(MemoryFragment)
        if tier:
            query = query.filter(MemoryFragment.tier == tier)
        if project_id:
            query = query.filter(MemoryFragment.project_id == project_id)
        result = await db.execute(query.limit(limit))
        memories = list(result.scalars().all())

        if memories:
            await event_bus.emit_event(
                "MemoryRetrieved",
                {"count": len(memories), "project_id": project_id, "tier": tier},
                module="Memory",
            )

        return memories

memory_manager = MemoryManager()

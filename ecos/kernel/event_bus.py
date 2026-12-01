import asyncio
from collections import deque
import datetime
from typing import Dict, List, Deque, Any


class EventBus:
    """
    A lightweight, in-memory Pub/Sub message broker using asyncio.Queues,
    plus a bounded ring buffer for recent activity inspection.
    """

    def __init__(self, history_limit: int = 200) -> None:
        self.channels: Dict[str, List[asyncio.Queue[Any]]] = {}
        self.history: Deque[Dict[str, Any]] = deque(maxlen=history_limit)

    def subscribe(self, channel: str) -> asyncio.Queue[Any]:
        if channel not in self.channels:
            self.channels[channel] = []
        queue: asyncio.Queue[Any] = asyncio.Queue()
        self.channels[channel].append(queue)
        return queue

    def unsubscribe(self, channel: str, queue: asyncio.Queue[Any]) -> None:
        if channel in self.channels and queue in self.channels[channel]:
            self.channels[channel].remove(queue)

    async def publish(self, channel: str, message: Dict[str, Any]) -> None:
        enriched = dict(message)
        enriched.setdefault("timestamp", datetime.datetime.now(datetime.timezone.utc).isoformat())
        if channel == "thought_stream":
            self.history.append(enriched)
        if channel in self.channels:
            for queue in list(self.channels[channel]):
                await queue.put(enriched)

    async def emit_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        module: str = "Kernel",
        channel: str = "thought_stream",
    ) -> Dict[str, Any]:
        """Emit a standardized typed EventBus message."""
        payload: Dict[str, Any] = {
            "event": event_type,
            "type": event_type,
            "module": module,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "data": data,
        }
        await self.publish(channel, payload)
        return payload

    def get_recent_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        items = list(self.history)
        return items[-limit:][::-1]

    def publish_sync(self, channel: str, message: Dict[str, Any]) -> None:
        """Helper to publish from synchronous code without blocking."""
        try:
            loop = asyncio.get_running_loop()
            loop.call_soon_threadsafe(asyncio.create_task, self.publish(channel, message))
        except RuntimeError:
            asyncio.run(self.publish(channel, message))


event_bus = EventBus()

import asyncio
from typing import Dict, List, Callable, Awaitable, Any

class EventBus:
    """
    A lightweight, in-memory Pub/Sub message broker using asyncio.Queues.
    In a full production cluster, this would be backed by Redis.
    """
    def __init__(self) -> None:
        # Maps channel names to a list of asyncio.Queues (one for each subscriber)
        self.channels: Dict[str, List[asyncio.Queue[Any]]] = {}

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
        if channel in self.channels:
            for queue in self.channels[channel]:
                await queue.put(message)

    def publish_sync(self, channel: str, message: Dict[str, Any]) -> None:
        """Helper to publish from synchronous code without blocking."""
        try:
            loop = asyncio.get_running_loop()
            loop.call_soon_threadsafe(asyncio.create_task, self.publish(channel, message))
        except RuntimeError:
            # No running event loop, we might be in a purely sync script/test
            # Not ideal for high-throughput, but works for testing
            asyncio.run(self.publish(channel, message))

event_bus = EventBus()

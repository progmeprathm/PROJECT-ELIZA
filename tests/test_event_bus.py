import unittest
import asyncio
from ecos.kernel.event_bus import event_bus

class TestEventBus(unittest.TestCase):
    def test_sync_publish(self):
        # We need an event loop to run async queue
        async def run_test():
            queue = event_bus.subscribe("test_channel")
            
            event_bus.publish_sync("test_channel", {"event": "TestEvent"})
            
            # Wait for event
            msg = await asyncio.wait_for(queue.get(), timeout=1.0)
            self.assertEqual(msg["event"], "TestEvent")
            
            event_bus.unsubscribe("test_channel", queue)
            
        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()

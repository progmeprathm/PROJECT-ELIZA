import unittest
import asyncio
import os
import json
from ecos.kernel.event_bus import event_bus
from ecos.kernel.event_logger import EventLogger

class TestEventPersistence(unittest.TestCase):
    def test_event_persistence(self):
        async def run_test():
            log_dir = "results/test_v1_1"
            logger = EventLogger(log_dir=log_dir)
            logger.start()
            
            event_bus.publish_sync("telemetry", {"event": "PersistMe"})
            
            # Wait for event to be processed
            await asyncio.sleep(0.1)
            logger.stop()
            
            log_file = os.path.join(log_dir, "events.jsonl")
            self.assertTrue(os.path.exists(log_file))
            with open(log_file, "r") as f:
                lines = f.readlines()
                self.assertTrue(len(lines) > 0)
                parsed = json.loads(lines[-1])
                self.assertEqual(parsed["event"], "PersistMe")
                
            # Cleanup
            os.remove(log_file)
            os.rmdir(log_dir)
            
        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()

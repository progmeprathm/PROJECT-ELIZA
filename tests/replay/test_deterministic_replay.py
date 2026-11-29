import unittest
import os
import json
from ecos.kernel.replay import ReplayEngine, ReplayMode

class TestDeterministicReplay(unittest.TestCase):
    def setUp(self) -> None:
        self.test_dir = "results/test_v1_2"
        os.makedirs(self.test_dir, exist_ok=True)
        
        self.snapshot_path = f"{self.test_dir}/snap.json"
        with open(self.snapshot_path, "w") as f:
            json.dump({"state": "test"}, f)
            
        self.events_path = f"{self.test_dir}/events.jsonl"
        with open(self.events_path, "w") as f:
            f.write(json.dumps({"event": "AgentStarted"}) + "\n")
            f.write(json.dumps({"event": "MemoryWritten", "memory_id": "mem_123"}) + "\n")

    def test_replay_execution(self) -> None:
        engine = ReplayEngine(mode=ReplayMode.EVENT_REPLAY)
        engine.load_trace(self.snapshot_path, self.events_path)
        
        self.assertEqual(len(engine.events), 2)
        
        result = engine.execute_replay()
        self.assertTrue(result["status"] == "success")
        self.assertEqual(result["replayed"], 2)
        self.assertFalse(result["divergence"])

    def tearDown(self) -> None:
        if os.path.exists(self.snapshot_path):
            os.remove(self.snapshot_path)
        if os.path.exists(self.events_path):
            os.remove(self.events_path)

if __name__ == '__main__':
    unittest.main()

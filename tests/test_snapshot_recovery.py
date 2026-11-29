import unittest
import os
import json
from ecos.kernel.snapshot import RuntimeSnapshot

class TestSnapshotRecovery(unittest.TestCase):
    def test_save_and_load(self) -> None:
        data = {"state": "active", "agents": ["planner", "scientist"]}
        snap = RuntimeSnapshot(data)
        
        filepath = "results/test_v1_1/snapshot.json"
        snap.save(filepath)
        
        loaded = RuntimeSnapshot.load(filepath)
        self.assertEqual(loaded.data["state"], "active")
        self.assertEqual(len(loaded.data["agents"]), 2)
        
        os.remove(filepath)

    def test_corrupt_snapshot_handling(self) -> None:
        filepath = "results/test_v1_1/corrupt_snapshot.json"
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w") as f:
            f.write("{invalid_json: true,")
            
        with self.assertRaises(ValueError) as context:
            RuntimeSnapshot.load(filepath)
            
        self.assertIn("corrupted", str(context.exception))
        os.remove(filepath)

if __name__ == '__main__':
    unittest.main()

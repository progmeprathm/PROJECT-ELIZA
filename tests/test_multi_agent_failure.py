import unittest
from unittest.mock import patch, MagicMock

from ecos.civilization.minds import SpecializedMind
from ecos.civilization.collaboration import CognitiveCoordinator
from ecos.civilization.governance import ReputationEngine

class TestMultiAgentFailure(unittest.TestCase):
    def test_agent_failure_and_replan(self) -> None:
        engine = ReputationEngine()
        coordinator = CognitiveCoordinator(engine)
        
        scientist = SpecializedMind(role="Scientist")
        planner = SpecializedMind(role="Planner")
        engineer = SpecializedMind(role="Engineer")
        
        # Mock process_task
        scientist.process_task = MagicMock(return_value={"status": "success", "result": "Hypothesis"})
        planner.process_task = MagicMock(side_effect=[
            {"status": "success", "result": "Plan A"}, 
            {"status": "success", "result": "Plan B (Replanned)"}
        ])
        engineer.process_task = MagicMock(side_effect=[
            {"status": "failed", "result": "Error executing Plan A"},
            {"status": "success", "result": "Built Plan B"}
        ])
        
        coordinator.register_mind(scientist)
        coordinator.register_mind(planner)
        coordinator.register_mind(engineer)
        
        results = coordinator.execute_collaborative_workflow("TestProject", "Build a web app")
        
        self.assertEqual(planner.process_task.call_count, 2)
        self.assertEqual(engineer.process_task.call_count, 2)
        self.assertEqual(results["pipeline_outputs"]["Engineer"]["status"], "failed")
        self.assertEqual(results["pipeline_outputs"]["Planner_Replan"]["result"], "Plan B (Replanned)")
        self.assertEqual(results["pipeline_outputs"]["Engineer_Retry"]["status"], "success")

if __name__ == '__main__':
    unittest.main()

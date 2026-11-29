import unittest
import os
from unittest.mock import patch, MagicMock

from llms.router import ModelRouter, TaskIntent
from llms.adapters.mock import MockAdapter

class TestModelFailover(unittest.TestCase):

    def setUp(self):
        # Setup a config that points everything to a mock that will fail
        self.router = ModelRouter()
        self.router.config = {
            "conversation": {"provider": "mock", "model": "failing-mock"}
        }
        
        # Create a failing adapter
        failing_adapter = MagicMock()
        failing_adapter.generate.side_effect = Exception("Intentional Failure for Test")
        
        self.router.adapters["conversation"] = failing_adapter
        self.router.adapters["fallback"] = MockAdapter(model_name="mock-fallback")

    def test_router_failover_emits_events_and_recovers(self):
        # We need to capture the events published to event_bus
        with patch('llms.router.event_bus.publish_sync') as mock_publish:
            result = self.router.route_task(TaskIntent.CONVERSATION, "Hello")
            
            # Should have fallen back to the mock-fallback
            self.assertEqual(result["selected_model"], "mock-fallback")
            self.assertEqual(result["routed_by"], "ModelRouter_Failover")
            
            # Check events
            calls = mock_publish.call_args_list
            events_emitted = [call[0][1]["event"] for call in calls]
            
            self.assertIn("ModelRouteSelected", events_emitted)
            self.assertIn("ModelExecutionStarted", events_emitted)
            self.assertIn("ModelExecutionFailed", events_emitted)
            self.assertIn("ModelRouterFailover", events_emitted)

if __name__ == '__main__':
    unittest.main()

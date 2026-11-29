import unittest
import time
from ecos.civilization.minds import SpecializedMind
from ecos.civilization.supervisor import AgentSupervisor, AgentStatus

class TestAgentSupervision(unittest.TestCase):
    def test_heartbeat_timeout_and_quarantine(self) -> None:
        # Extremely short timeout for testing
        supervisor = AgentSupervisor(heartbeat_timeout_seconds=0.1)
        
        agent1 = SpecializedMind(role="Scientist")
        supervisor.register_agent(agent1)
        
        self.assertEqual(supervisor.agent_states[agent1.mind_id], AgentStatus.STARTING)
        
        # Record a heartbeat
        supervisor.record_heartbeat(agent1.mind_id, AgentStatus.RUNNING)
        self.assertEqual(supervisor.agent_states[agent1.mind_id], AgentStatus.RUNNING)
        
        # Wait for timeout
        time.sleep(0.2)
        
        # Check health - should detect timeout
        dead = supervisor.check_health()
        self.assertIn(agent1.mind_id, dead)
        self.assertEqual(supervisor.agent_states[agent1.mind_id], AgentStatus.FAILED)
        self.assertEqual(supervisor.failure_counts[agent1.mind_id], 1)
        
        # Simulate 2 more failures to trigger quarantine
        supervisor.record_failure(agent1.mind_id, "Simulated crash 2")
        supervisor.record_failure(agent1.mind_id, "Simulated crash 3")
        
        self.assertEqual(supervisor.agent_states[agent1.mind_id], AgentStatus.QUARANTINED)
        self.assertEqual(supervisor.failure_counts[agent1.mind_id], 3)

if __name__ == '__main__':
    unittest.main()

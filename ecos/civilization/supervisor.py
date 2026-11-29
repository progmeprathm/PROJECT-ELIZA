import time
from typing import Dict, Any, List
from ecos.kernel.event_bus import event_bus
from ecos.civilization.minds import SpecializedMind

class AgentStatus:
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    QUARANTINED = "QUARANTINED"

class AgentSupervisor:
    """
    Monitors agent health, heartbeats, and handles fault isolation.
    """
    def __init__(self, heartbeat_timeout_seconds: float = 30.0):
        self.heartbeat_timeout = heartbeat_timeout_seconds
        self.agents: Dict[str, SpecializedMind] = {}
        self.agent_states: Dict[str, str] = {}
        self.last_heartbeats: Dict[str, float] = {}
        self.failure_counts: Dict[str, int] = {}
        
    def register_agent(self, agent: SpecializedMind) -> None:
        self.agents[agent.mind_id] = agent
        self.agent_states[agent.mind_id] = AgentStatus.STARTING
        self.last_heartbeats[agent.mind_id] = time.time()
        self.failure_counts[agent.mind_id] = 0
        event_bus.publish_sync("telemetry", {
            "event": "AgentStarted",
            "agent_id": agent.mind_id,
            "role": agent.role
        })

    def record_heartbeat(self, agent_id: str, status: str = AgentStatus.RUNNING) -> None:
        if agent_id in self.last_heartbeats:
            self.last_heartbeats[agent_id] = time.time()
            self.agent_states[agent_id] = status
            event_bus.publish_sync("telemetry", {
                "event": "AgentHeartbeat",
                "agent_id": agent_id,
                "status": status
            })

    def record_failure(self, agent_id: str, error: str) -> None:
        if agent_id in self.failure_counts:
            self.failure_counts[agent_id] += 1
            self.agent_states[agent_id] = AgentStatus.FAILED
            
            event_bus.publish_sync("telemetry", {
                "event": "AgentFailed",
                "agent_id": agent_id,
                "error": error,
                "failure_count": self.failure_counts[agent_id]
            })
            
            if self.failure_counts[agent_id] >= 3:
                self.agent_states[agent_id] = AgentStatus.QUARANTINED
                event_bus.publish_sync("telemetry", {
                    "event": "AgentQuarantined",
                    "agent_id": agent_id,
                    "reason": "Repeated failures"
                })

    def check_health(self) -> List[str]:
        """Detects deadlocks and missing heartbeats."""
        current_time = time.time()
        dead_agents = []
        
        for agent_id, last_hb in self.last_heartbeats.items():
            state = self.agent_states.get(agent_id)
            if state in [AgentStatus.RUNNING, AgentStatus.BLOCKED]:
                if current_time - last_hb > self.heartbeat_timeout:
                    dead_agents.append(agent_id)
                    event_bus.publish_sync("telemetry", {
                        "event": "AgentTimeout",
                        "agent_id": agent_id,
                        "last_heartbeat_age": current_time - last_hb
                    })
                    self.record_failure(agent_id, "Heartbeat timeout")
                    
        return dead_agents

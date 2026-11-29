from typing import Dict, Any, List, Optional
from ecos.kernel.event_bus import event_bus

class PermissionDeniedError(Exception):
    pass

class ToolPermissionPolicy:
    def __init__(self, allowed_permissions: List[str] = None):
        self.allowed = set(allowed_permissions or [])

    def check(self, required_permission: str, agent_id: str, tool_id: str, input_data: Any) -> bool:
        if required_permission not in self.allowed:
            event_bus.publish_sync("telemetry", {
                "event": "ToolExecutionDenied",
                "tool_id": tool_id,
                "agent_id": agent_id,
                "required_permission": required_permission,
                "input": input_data
            })
            return False
        return True

def execute_with_permissions(tool_instance: Any, arguments: Dict[str, Any], context: Dict[str, Any], policy: ToolPermissionPolicy) -> Dict[str, Any]:
    import time
    from ecos.tools.base import ToolRisk
    
    agent_id = context.get("agent_id", "unknown_agent")
    request_id = f"tool_req_{int(time.time()*1000)}"
    tool_id = tool_instance.name
    required_permission = getattr(tool_instance, "required_permission", None)
    risk_level = getattr(tool_instance, "risk_level", ToolRisk.READ_ONLY)
    dry_run = context.get("DRY_RUN", False)

    event_bus.publish_sync("telemetry", {
        "event": "ToolExecutionRequested",
        "tool_id": tool_id,
        "request_id": request_id,
        "agent_id": agent_id,
        "risk_level": risk_level.value,
        "input": arguments
    })

    # Phase 1: Prepare
    try:
        if hasattr(tool_instance, "prepare"):
            prepared_args = tool_instance.prepare(arguments, context)
        else:
            prepared_args = arguments
    except Exception as e:
        event_bus.publish_sync("telemetry", {
            "event": "ToolPreparationFailed",
            "tool_id": tool_id,
            "error": str(e)
        })
        raise

    # Permission Check
    if required_permission and not policy.check(required_permission, agent_id, tool_id, prepared_args):
        raise PermissionDeniedError(f"Permission '{required_permission}' denied for agent '{agent_id}'")

    # Safety Check (Layer 14 context checks would go here)
    
    # DRY_RUN handling
    if dry_run and risk_level != ToolRisk.READ_ONLY:
        event_bus.publish_sync("telemetry", {
            "event": "ToolExecutionDryRun",
            "tool_id": tool_id,
            "agent_id": agent_id,
            "message": f"Skipped execution of {tool_id} due to DRY_RUN mode."
        })
        return {"status": "dry_run", "message": "Side effects bypassed.", "intended_args": prepared_args}

    # Phase 2: Execute
    event_bus.publish_sync("telemetry", {
        "event": "ToolExecutionStarted",
        "tool_id": tool_id,
        "request_id": request_id,
        "agent_id": agent_id
    })

    start_time = time.time()
    try:
        result = tool_instance.execute(prepared_args, context)
        duration = time.time() - start_time
        
        event_bus.publish_sync("telemetry", {
            "event": "ToolExecutionCompleted",
            "tool_id": tool_id,
            "request_id": request_id,
            "agent_id": agent_id,
            "duration": duration,
            "status": "success"
        })
        return result
    except Exception as e:
        duration = time.time() - start_time
        event_bus.publish_sync("telemetry", {
            "event": "ToolExecutionFailed",
            "tool_id": tool_id,
            "request_id": request_id,
            "agent_id": agent_id,
            "duration": duration,
            "error": str(e)
        })
        raise

import unittest
import time
from ecos.kernel.resilience import CircuitBreaker, CircuitState, RetryPolicy
from ecos.tools.permissions import ToolPermissionPolicy, execute_with_permissions
from ecos.tools.live import ShellTool

class TestChaosValidation(unittest.TestCase):
    def test_injected_tool_failure_recovery(self) -> None:
        """
        Simulate an injected failure on a tool and ensure that 
        circuit breakers and retry policies contain the fault.
        """
        policy = ToolPermissionPolicy(allowed_permissions=["shell.execute"])
        tool = ShellTool()
        
        # Inject Chaos
        self.chaos_triggered = False
        original_execute = tool.execute
        
        def chaotic_execute(arguments, context):
            if not self.chaos_triggered:
                self.chaos_triggered = True
                raise RuntimeError("CHAOS: Network partition during shell execution")
            return original_execute(arguments, context)
            
        tool.execute = chaotic_execute
        
        # Wrap in retry policy
        retry = RetryPolicy(max_attempts=3, base_delay=0.01)
        
        res = retry.execute(execute_with_permissions, tool, {"command": "echo 'recovered'"}, {}, policy)
        
        self.assertTrue(self.chaos_triggered)
        self.assertIn("recovered", res.get("stdout", ""))

if __name__ == '__main__':
    unittest.main()

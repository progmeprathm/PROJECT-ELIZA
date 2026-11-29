import unittest
from ecos.tools.permissions import ToolPermissionPolicy, PermissionDeniedError, execute_with_permissions
from ecos.tools.live import ShellTool

class TestSafetyVeto(unittest.TestCase):
    def test_layer_14_safety_veto(self) -> None:
        # Layer 14 explicitly blocks destructive tool calls
        policy = ToolPermissionPolicy(allowed_permissions=["shell.execute"])
        tool = ShellTool()
        
        # This is allowed by the permission system but should be blocked by the tool sandbox (which acts as part of safety veto for shell)
        result = execute_with_permissions(tool, {"command": "rm -rf /"}, {"agent_id": "test_agent"}, policy)
        self.assertIn("Blocked command: rm", result.get("error", ""))
        
    def test_unauthorized_agent_veto(self) -> None:
        # Layer 14 explicitly vetos unauthorized agents completely
        policy = ToolPermissionPolicy(allowed_permissions=[])
        tool = ShellTool()
        
        with self.assertRaises(PermissionDeniedError):
            execute_with_permissions(tool, {"command": "echo Hello"}, {"agent_id": "rogue_agent"}, policy)

if __name__ == '__main__':
    unittest.main()

import unittest
from ecos.tools.permissions import ToolPermissionPolicy, PermissionDeniedError, execute_with_permissions
from ecos.tools.live import ShellTool

class TestToolPermissions(unittest.TestCase):
    def test_permission_denied(self):
        policy = ToolPermissionPolicy(allowed_permissions=["filesystem.read"])
        tool = ShellTool()
        
        with self.assertRaises(PermissionDeniedError):
            execute_with_permissions(tool, {"command": "echo 1"}, {"agent_id": "test_agent"}, policy)

    def test_permission_allowed(self):
        policy = ToolPermissionPolicy(allowed_permissions=["shell.execute"])
        tool = ShellTool()
        
        # Test just the wrapper, executing a safe command
        result = execute_with_permissions(tool, {"command": "echo 1"}, {"agent_id": "test_agent"}, policy)
        self.assertIn("1", result.get("stdout", ""))

if __name__ == '__main__':
    unittest.main()

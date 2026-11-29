import unittest
from typing import Dict, Any
from ecos.tools.base import Tool, ToolRisk
from ecos.tools.permissions import ToolPermissionPolicy, execute_with_permissions

class TwoPhaseTool(Tool):
    name = "two_phase_tool"
    risk_level = ToolRisk.REVERSIBLE
    required_permission = "custom.permission"
    
    def prepare(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        if "invalid" in arguments:
            raise ValueError("Invalid argument during preparation")
        # Modify args during prepare
        arguments["prepared"] = True
        return arguments

    def execute(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        return {"executed": True, "args": arguments}

class TestTwoPhaseTools(unittest.TestCase):
    def test_prepare_phase(self) -> None:
        tool = TwoPhaseTool()
        policy = ToolPermissionPolicy(allowed_permissions=["custom.permission"])
        
        # Prepare fails
        with self.assertRaises(ValueError):
            execute_with_permissions(tool, {"invalid": True}, {}, policy)
            
        # Prepare succeeds, passes prepared args to execute
        res = execute_with_permissions(tool, {"test": 123}, {}, policy)
        self.assertTrue(res["executed"])
        self.assertTrue(res["args"]["prepared"])
        
    def test_dry_run_mode(self) -> None:
        tool = TwoPhaseTool()
        policy = ToolPermissionPolicy(allowed_permissions=["custom.permission"])
        
        res = execute_with_permissions(tool, {"test": 123}, {"DRY_RUN": True}, policy)
        self.assertEqual(res.get("status"), "dry_run")
        self.assertTrue(res["intended_args"]["prepared"])
        self.assertNotIn("executed", res)

if __name__ == '__main__':
    unittest.main()

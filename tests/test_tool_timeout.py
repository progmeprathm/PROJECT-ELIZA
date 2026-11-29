import unittest
from ecos.tools.live import ShellTool, HTTPTool

class TestToolTimeout(unittest.TestCase):
    def test_shell_timeout(self):
        tool = ShellTool()
        # Sleep for 3 seconds, but timeout is 1
        # On windows, sleep is Start-Sleep in powershell or ping workaround
        # For cross-platform, python -c "import time; time.sleep(3)"
        result = tool.execute({"command": "python -c \"import time; time.sleep(3)\"", "timeout": 1})
        self.assertIn("error", result)
        self.assertIn("timed out", result["error"])

if __name__ == '__main__':
    unittest.main()

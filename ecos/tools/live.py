import os
import urllib.request
import subprocess
from typing import Dict, Any
from ecos.tools.base import Tool, ToolRisk

class FilesystemReadTool(Tool):
    name = "filesystem_read"
    description = "Read a file from the sandbox directory."
    required_permission = "filesystem.read"
    risk_level = ToolRisk.READ_ONLY
    
    def execute(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        path = arguments.get("path", "")
        # Very simple sandbox: limit to current dir
        base_dir = os.path.abspath(context.get("sandbox_dir", "."))
        target_path = os.path.abspath(os.path.join(base_dir, path))
        
        if not target_path.startswith(base_dir):
            raise Exception("Sandbox violation: path outside allowed directory")
            
        try:
            with open(target_path, "r") as f:
                return {"content": f.read()}
        except Exception as e:
            return {"error": str(e)}

class FilesystemWriteTool(Tool):
    name = "filesystem_write"
    description = "Write a file to the sandbox directory."
    required_permission = "filesystem.write"
    risk_level = ToolRisk.REVERSIBLE
    
    def execute(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        path = arguments.get("path", "")
        content = arguments.get("content", "")
        base_dir = os.path.abspath(context.get("sandbox_dir", "."))
        target_path = os.path.abspath(os.path.join(base_dir, path))
        
        if not target_path.startswith(base_dir):
            raise Exception("Sandbox violation: path outside allowed directory")
            
        try:
            with open(target_path, "w") as f:
                f.write(content)
            return {"status": "success", "bytes_written": len(content)}
        except Exception as e:
            return {"error": str(e)}

class ShellTool(Tool):
    name = "shell_execute"
    description = "Execute a sandboxed shell command."
    required_permission = "shell.execute"
    risk_level = ToolRisk.IRREVERSIBLE
    
    def execute(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        command = arguments.get("command", "")
        timeout = arguments.get("timeout", 10)
        
        # Sandbox checks
        blocked = ["rm", "sudo", "mv", "chmod", "chown"]
        cmd_base = command.split()[0] if command.split() else ""
        if cmd_base in blocked:
            raise Exception(f"Blocked command: {cmd_base}")
            
        try:
            result = subprocess.run(
                command, shell=True, check=False, 
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                timeout=timeout, text=True
            )
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"error": f"Command timed out after {timeout}s"}
        except Exception as e:
            return {"error": str(e)}

class HTTPTool(Tool):
    name = "http_request"
    description = "Make an HTTP request."
    required_permission = "network.request"
    risk_level = ToolRisk.EXTERNAL_SIDE_EFFECT
    
    def execute(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        url = arguments.get("url", "")
        method = arguments.get("method", "GET")
        timeout = arguments.get("timeout", 10)
        
        req = urllib.request.Request(url, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return {
                    "status": response.getcode(),
                    "body": response.read().decode('utf-8')[:10000] # Limit size
                }
        except Exception as e:
            return {"error": str(e)}

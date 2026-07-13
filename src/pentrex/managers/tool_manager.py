import os
import sys
import subprocess
import logging
from typing import Optional, List

from pentrex.config.settings import TOOLS_DIR
from pentrex.models.result import CommandResult
from pentrex.models.enums import CommandStatus
from pentrex.core.decorators import handle_errors

logger = logging.getLogger("PenTrex")


class ToolManager:
    def __init__(self, tools_dir: str = TOOLS_DIR):
        self.tools_dir = tools_dir
        os.makedirs(self.tools_dir, mode=0o755, exist_ok=True)

    def get_tool_path(self, tool_name: str) -> Optional[str]:
        tool_dir = os.path.join(self.tools_dir, tool_name)
        if not os.path.exists(tool_dir):
            return None
        for file in os.listdir(tool_dir):
            if file.endswith("_FR.py"):
                return os.path.join(tool_dir, file)
        for file in os.listdir(tool_dir):
            if file.endswith(".py") and file != "__init__.py":
                return os.path.join(tool_dir, file)
        return None

    def validate_tool(self, tool_name: str) -> bool:
        return self.get_tool_path(tool_name) is not None

    def list_tools(self) -> List[str]:
        tools = []
        if not os.path.exists(self.tools_dir):
            return tools
        for item in os.listdir(self.tools_dir):
            tool_dir = os.path.join(self.tools_dir, item)
            if os.path.isdir(tool_dir):
                if self.get_tool_path(item):
                    tools.append(item)
        return sorted(tools)

    @handle_errors
    def run_tool(self, tool_name: str, args: List[str]) -> CommandResult:
        tool_path = self.get_tool_path(tool_name)
        if not tool_path:
            return CommandResult(CommandStatus.ERROR, f"Tool '{tool_name}' not found")
        try:
            cmd = [sys.executable, tool_path] + args
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            output = result.stdout
            if result.stderr:
                output += "\n" + result.stderr
            if result.returncode == 0:
                return CommandResult(CommandStatus.SUCCESS, output)
            return CommandResult(CommandStatus.ERROR, f"Tool failed (code {result.returncode}): {output}")
        except subprocess.TimeoutExpired:
            return CommandResult(CommandStatus.ERROR, "Tool execution timed out")
        except Exception as e:
            return CommandResult(CommandStatus.ERROR, f"Error running tool: {e}")

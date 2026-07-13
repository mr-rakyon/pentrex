import os
import sys
import subprocess
from typing import Dict, Type

from pentrex.models.result import CommandResult
from pentrex.models.enums import CommandStatus
from pentrex.tools.base import BaseTool, ToolResult


class ToolExecutor:
    def __init__(self):
        self._builtin_registry: Dict[str, Type[BaseTool]] = {}
        self._standalone_registry: Dict[str, str] = {}
        self._missing: Dict[str, str] = {}

    def register_builtin(self, name: str, tool_class: Type[BaseTool]):
        self._builtin_registry[name] = tool_class

    def register_standalone(self, name: str, tool_path: str):
        self._standalone_registry[name] = tool_path

    def register_missing(self, name: str, message: str = "not yet implemented"):
        self._missing[name] = message

    def execute(self, name: str, args: list) -> CommandResult:
        if name in self._builtin_registry:
            return self._execute_builtin(name, args)
        if name in self._standalone_registry:
            return self._execute_standalone(name, args)
        if name in self._missing:
            return CommandResult(CommandStatus.ERROR, self._missing[name])
        return CommandResult(CommandStatus.ERROR, f"Unknown tool: '{name}'")

    def _execute_builtin(self, name: str, args: list) -> CommandResult:
        try:
            tool_class = self._builtin_registry[name]
            tool = tool_class()
            result: ToolResult = tool.execute(args)
            return result.to_command_result()
        except Exception as e:
            return CommandResult(CommandStatus.ERROR, f"Error executing {name}: {e}")

    def _execute_standalone(self, name: str, args: list) -> CommandResult:
        tool_path = self._standalone_registry[name]
        if not os.path.exists(tool_path):
            return CommandResult(CommandStatus.ERROR, f"Tool '{name}' not found at {tool_path}")
        try:
            result = subprocess.run(
                [sys.executable, tool_path] + args,
                capture_output=True, text=True, timeout=300
            )
            if result.stdout:
                print(result.stdout)
            if result.returncode == 0:
                return CommandResult(CommandStatus.SUCCESS, f"{name} completed")
            return CommandResult(CommandStatus.ERROR, result.stderr or f"{name} failed ({result.returncode})")
        except subprocess.TimeoutExpired:
            return CommandResult(CommandStatus.ERROR, f"{name} timed out")
        except Exception as e:
            return CommandResult(CommandStatus.ERROR, f"Error running {name}: {e}")

    def is_available(self, name: str) -> bool:
        return name in self._builtin_registry or name in self._standalone_registry

    def list_tools(self) -> Dict[str, str]:
        result = {}
        for name in self._builtin_registry:
            result[name] = "builtin"
        for name in self._standalone_registry:
            result[name] = "standalone"
        for name in self._missing:
            result[name] = "missing"
        return result

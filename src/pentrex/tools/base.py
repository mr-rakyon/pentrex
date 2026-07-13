import abc
from dataclasses import dataclass, field
from typing import List, Any
from datetime import datetime

from pentrex.models.enums import ToolCategory, CommandStatus, EnvironmentMode
from pentrex.models.result import CommandResult


@dataclass
class ToolResult:
    success: bool
    data: Any = None
    message: str = ""
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    def to_command_result(self) -> CommandResult:
        status = CommandStatus.SUCCESS if self.success else CommandStatus.ERROR
        return CommandResult(status, self.message, self.data, self.execution_time)


@dataclass
class ToolMeta:
    name: str
    description: str
    command: str
    category: ToolCategory = ToolCategory.UTILITY
    version: str = "1.0.0"
    author: str = "PenTrex Team"
    requires_root: bool = False
    env: EnvironmentMode = EnvironmentMode.GLOBAL


class BaseTool(abc.ABC):
    def __init__(self):
        self._meta = self._get_meta()

    @abc.abstractmethod
    def _get_meta(self) -> ToolMeta:
        pass

    @abc.abstractmethod
    def execute(self, args: List[str]) -> ToolResult:
        pass

    def get_help(self) -> str:
        return f"{self._meta.name} - {self._meta.description}"

    @property
    def meta(self) -> ToolMeta:
        return self._meta

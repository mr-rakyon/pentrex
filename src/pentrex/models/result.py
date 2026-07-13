from dataclasses import dataclass, field
from typing import Any
from datetime import datetime

from pentrex.models.enums import CommandStatus, ToolCategory, EnvironmentMode


@dataclass
class CommandResult:
    status: CommandStatus
    message: str
    data: Any = None
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    def __bool__(self) -> bool:
        return self.status == CommandStatus.SUCCESS


@dataclass
class ToolInfo:
    name: str
    description: str
    command: str
    category: ToolCategory
    version: str = "1.0.0"
    author: str = "PenTrex Team"
    requires_root: bool = False
    env: EnvironmentMode = EnvironmentMode.GLOBAL
    enabled: bool = True

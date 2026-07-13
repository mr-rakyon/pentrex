from typing import Dict, List, Any, Callable, Union
from pathlib import Path

from pentrex.models.result import CommandResult

CommandHandler = Callable[[List[str]], "CommandResult"]
CommandDict = Dict[str, Dict[str, Any]]
EnvDict = Dict[str, Dict[str, Any]]
ToolDict = Dict[str, Dict[str, Any]]
PathLike = Union[str, Path]

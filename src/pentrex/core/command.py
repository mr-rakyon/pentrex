from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field



@dataclass
class CommandDef:
    handler: Callable
    description: str
    usage: str
    full_help: str = ""
    aliases: List[str] = field(default_factory=list)
    category: str = "general"
    hidden: bool = False


class CommandRegistry:
    def __init__(self):
        self._commands: Dict[str, CommandDef] = {}

    def register(self, name: str, cmd_def: CommandDef):
        self._commands[name] = cmd_def
        for alias in cmd_def.aliases:
            self._commands[alias] = cmd_def

    def unregister(self, name: str):
        self._commands.pop(name, None)

    def get(self, name: str) -> Optional[CommandDef]:
        return self._commands.get(name)

    def list_all(self) -> Dict[str, CommandDef]:
        return {k: v for k, v in self._commands.items() if not v.hidden}

    def list_by_category(self, category: str) -> Dict[str, CommandDef]:
        return {k: v for k, v in self._commands.items() if v.category == category and not v.hidden}

    def has(self, name: str) -> bool:
        return name in self._commands

    def search(self, term: str) -> List[str]:
        term = term.lower()
        return [k for k, v in self._commands.items() if term in k.lower() or term in v.description.lower()]

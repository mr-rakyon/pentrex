from typing import Dict, Optional, List
from dataclasses import dataclass, field

from pentrex.models.enums import EnvironmentMode


@dataclass
class EnvironmentDef:
    name: str
    description: str
    tools: List[str]
    mode: EnvironmentMode
    figlet_text: str = ""
    banner_color: str = "info"
    allowed_commands: List[str] = field(default_factory=list)


class EnvironmentManager:
    def __init__(self):
        self._environments: Dict[str, EnvironmentDef] = {}
        self._current: Optional[EnvironmentMode] = None
        self._setup_defaults()

    def _setup_defaults(self):
        self.register(
            EnvironmentDef(
                name="reconnaissance",
                description="Information gathering, DNS enumeration, subdomain discovery, network scanning",
                tools=["dnsreconx", "subscanx", "ipradar", "phantomscan"],
                mode=EnvironmentMode.RECONNAISSANCE,
                banner_color="bold #FF79C6",
                figlet_text="RECON",
            )
        )
        self.register(
            EnvironmentDef(
                name="source_review",
                description="Static analysis and code auditing",
                tools=[],
                mode=EnvironmentMode.SOURCE_REVIEW,
                banner_color="bold #50FA7B",
                figlet_text="REVIEW",
            )
        )
        self.register(
            EnvironmentDef(
                name="plugins",
                description="Community plugins and external tools",
                tools=[],
                mode=EnvironmentMode.PLUGINS,
                banner_color="bold #BD93F9",
                figlet_text="PLUGINS",
            )
        )

    def register(self, env_def: EnvironmentDef):
        self._environments[env_def.name] = env_def

    def get(self, name: str) -> Optional[EnvironmentDef]:
        return self._environments.get(name.lower())

    def list_all(self) -> Dict[str, EnvironmentDef]:
        return dict(self._environments)

    def has(self, name: str) -> bool:
        return name.lower() in self._environments

    def enter(self, name: str) -> bool:
        env = self.get(name)
        if env:
            self._current = env.mode
            return True
        return False

    def leave(self) -> bool:
        if self._current:
            self._current = None
            return True
        return False

    @property
    def current(self) -> Optional[EnvironmentMode]:
        return self._current

    @current.setter
    def current(self, mode: Optional[EnvironmentMode]):
        self._current = mode

    def get_current_def(self) -> Optional[EnvironmentDef]:
        if not self._current:
            return None
        name = self._current.name.lower()
        return self._environments.get(name)

    def get_tools_for_current(self) -> List[str]:
        env_def = self.get_current_def()
        return env_def.tools if env_def else []

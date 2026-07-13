from enum import Enum, auto


class EnvironmentMode(Enum):
    GLOBAL = auto()
    RECONNAISSANCE = auto()
    SOURCE_REVIEW = auto()
    PLUGINS = auto()


class CommandStatus(Enum):
    SUCCESS = auto()
    ERROR = auto()
    WARNING = auto()
    INFO = auto()
    DEBUG = auto()


class ToolCategory(Enum):
    RECON = "Reconnaissance"
    SCANNING = "Scanning"
    EXPLOITATION = "Exploitation"
    POST_EXPLOIT = "Post-Exploitation"
    REPORTING = "Reporting"
    UTILITY = "Utility"


class PluginState(Enum):
    LOADED = auto()
    ERROR = auto()
    DISABLED = auto()

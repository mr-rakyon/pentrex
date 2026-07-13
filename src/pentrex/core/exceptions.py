class PenTrexError(Exception):
    """Base exception for all PenTrex framework errors."""


class ToolNotFoundError(PenTrexError):
    """Raised when a tool is not found."""


class PluginError(PenTrexError):
    """Raised when a plugin operation fails."""


class ConfigError(PenTrexError):
    """Raised when configuration is invalid."""


class NetworkError(PenTrexError):
    """Raised on network-related failures."""


class ToolExecutionError(PenTrexError):
    """Raised when a tool fails during execution."""


class EnvironmentError(PenTrexError):
    """Raised for environment-related issues."""

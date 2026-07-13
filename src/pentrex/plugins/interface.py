import abc
from typing import List

from pentrex.models.result import CommandResult


class PenTrexPlugin(abc.ABC):
    """Base class for all PenTrex plugins."""

    COMMAND_NAME: str = ""
    __version__: str = "1.0.0"
    __description__: str = ""

    @abc.abstractmethod
    def handle_command(self, args: List[str]) -> CommandResult:
        """Handle the command invocation."""

    def get_help(self) -> str:
        return f"{self.COMMAND_NAME} - {self.__description__}"

import time
import os
import logging
from functools import wraps
from typing import Callable, Any

from pentrex.models.result import CommandResult
from pentrex.models.enums import CommandStatus
from pentrex.config.settings import PathLike

logger = logging.getLogger("PenTrex")


def handle_errors(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs) -> CommandResult:
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            if isinstance(result, CommandResult):
                result.execution_time = time.time() - start_time
            return result
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}", exc_info=True)
            return CommandResult(
                CommandStatus.ERROR,
                f"Error in {func.__name__}: {e}",
                execution_time=time.time() - start_time,
            )

    return wrapper


def validate_path(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(self, path: PathLike, *args, **kwargs) -> CommandResult:
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.exists(path):
            return CommandResult(CommandStatus.ERROR, f"Path does not exist: {path}")
        return func(self, path, *args, **kwargs)

    return wrapper


def timing(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        result = func(*args, **kwargs)
        exec_time = time.time() - start_time
        if isinstance(result, CommandResult):
            result.execution_time = exec_time
        return result

    return wrapper


def require_env(*required_envs):
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            if hasattr(self, 'current_env') and self.current_env:
                if self.current_env not in required_envs:
                    return CommandResult(
                        CommandStatus.ERROR,
                        f"Command not available in {self.current_env.name} environment",
                    )
            return func(self, *args, **kwargs)
        return wrapper
    return decorator

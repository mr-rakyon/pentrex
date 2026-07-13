import os
import json
import logging
from typing import List, Tuple

from pentrex.config.settings import HISTORY_FILE, MAX_HISTORY

logger = logging.getLogger("PenTrex")


class CommandHistory:
    def __init__(self, max_history: int = MAX_HISTORY):
        self.history: List[str] = []
        self.max_history = max_history
        self.history_index = 0
        self.history_file = HISTORY_FILE
        self._ensure_dir()
        self.load()

    def _ensure_dir(self):
        os.makedirs(os.path.dirname(self.history_file), mode=0o700, exist_ok=True)

    def add(self, command: str):
        if command and (not self.history or self.history[-1] != command):
            self.history.append(command)
            if len(self.history) > self.max_history:
                self.history.pop(0)
            self.save()

    def get_previous(self) -> str:
        if not self.history:
            return ""
        if self.history_index > 0:
            self.history_index -= 1
        return self.history[self.history_index]

    def get_next(self) -> str:
        if not self.history:
            return ""
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            return self.history[self.history_index]
        self.history_index = len(self.history)
        return ""

    def load(self):
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
        except Exception as e:
            logger.error(f"Failed to load history: {e}")
            self.history = []

    def save(self):
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save history: {e}")

    def clear(self):
        self.history = []
        self.history_index = 0
        try:
            if os.path.exists(self.history_file):
                os.remove(self.history_file)
        except Exception as e:
            logger.error(f"Failed to clear history: {e}")

    def search(self, term: str) -> List[Tuple[int, str]]:
        return [(i, cmd) for i, cmd in enumerate(self.history, 1) if term.lower() in cmd.lower()]

    def recent(self, count: int = 20) -> List[str]:
        return self.history[-count:]

    @property
    def empty(self) -> bool:
        return len(self.history) == 0

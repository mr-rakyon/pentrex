import os
import logging

from pentrex.config.settings import MODULES_DIR

logger = logging.getLogger("PenTrex")


class ModuleManager:
    def __init__(self, modules_dir: str = MODULES_DIR):
        self.modules_dir = modules_dir
        os.makedirs(self.modules_dir, mode=0o755, exist_ok=True)

    def list_modules(self):
        if not os.path.exists(self.modules_dir):
            return []
        return [f for f in os.listdir(self.modules_dir) if f.endswith(".py")]

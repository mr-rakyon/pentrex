import json
import os
import hashlib
import random
import string
import platform
from datetime import datetime
from typing import Any, List, Optional


class Helpers:
    @staticmethod
    def timestamp() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def file_hash(filepath: str, algo: str = "sha256") -> str:
        h = hashlib.new(algo)
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def generate_id(length: int = 8) -> str:
        return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))

    @staticmethod
    def safe_read_json(filepath: str) -> Optional[Any]:
        try:
            with open(filepath) as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    @staticmethod
    def safe_write_json(filepath: str, data: Any, indent: int = 2) -> bool:
        try:
            with open(filepath, "w") as f:
                json.dump(data, f, indent=indent)
            return True
        except Exception:
            return False

    @staticmethod
    def truncate(text: str, max_length: int = 100) -> str:
        return text[:max_length] + "..." if len(text) > max_length else text

    @staticmethod
    def unique(seq: List[Any]) -> List[Any]:
        seen = set()
        return [x for x in seq if not (x in seen or seen.add(x))]

    @staticmethod
    def is_admin() -> bool:
        try:
            if platform.system() == "Windows":
                import ctypes
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            return os.geteuid() == 0
        except Exception:
            return False

    @staticmethod
    def is_linux() -> bool:
        return platform.system() == "Linux"

    @staticmethod
    def is_windows() -> bool:
        return platform.system() == "Windows"

import os
import configparser
import logging
from typing import Dict, Optional

from pentrex.config.settings import CONFIG_FILE, MAX_THREADS, DEFAULT_TIMEOUT
from pentrex.models.result import CommandResult
from pentrex.models.enums import CommandStatus

logger = logging.getLogger("PenTrex")


class ConfigManager:
    def __init__(self, config_file: str = CONFIG_FILE):
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        self.default_config = {
            "core": {
                "autocomplete": "true",
                "color_theme": "default",
                "developer_mode": "false",
                "safe_mode": "true",
                "max_threads": str(MAX_THREADS),
                "timeout": str(DEFAULT_TIMEOUT),
            },
            "aliases": {},
            "plugins": {},
            "network": {
                "proxy": "",
                "tor_port": "9050",
                "user_agent": "PenTrex/5.3",
            },
        }
        self._ensure_config_dir()
        self.load_config()

    def _ensure_config_dir(self):
        config_dir = os.path.dirname(self.config_file)
        os.makedirs(config_dir, mode=0o700, exist_ok=True)

    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                self.config.read(self.config_file)
                if "core" not in self.config:
                    self.config["core"] = self.default_config["core"]
            else:
                self.config.read_dict(self.default_config)
                self.save_config()
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            self.config = configparser.ConfigParser()
            self.config.read_dict(self.default_config)

    def save_config(self):
        try:
            with open(self.config_file, "w") as f:
                self.config.write(f)
        except Exception as e:
            logger.error(f"Failed to save config: {e}")

    def get(self, section: str, key: str, default: Optional[str] = None) -> Optional[str]:
        try:
            return self.config.get(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return default

    def set(self, section: str, key: str, value: str):
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value
        self.save_config()

    def get_bool(self, section: str, key: str, default: bool = False) -> bool:
        val = self.get(section, key)
        if val is None:
            return default
        return val.lower() in ("true", "1", "yes")

    def get_int(self, section: str, key: str, default: int = 0) -> int:
        val = self.get(section, key)
        if val is None:
            return default
        try:
            return int(val)
        except ValueError:
            return default

    def get_aliases(self) -> Dict[str, str]:
        try:
            return dict(self.config.items("aliases"))
        except configparser.NoSectionError:
            return {}

    def add_alias(self, alias: str, command: str) -> CommandResult:
        try:
            if not alias or not command:
                return CommandResult(CommandStatus.ERROR, "Alias and command cannot be empty")
            if "aliases" not in self.config:
                self.config["aliases"] = {}
            self.config["aliases"][alias] = command
            self.save_config()
            return CommandResult(CommandStatus.SUCCESS, f"Alias '{alias}' -> '{command}'")
        except Exception as e:
            logger.error(f"Failed to add alias: {e}")
            return CommandResult(CommandStatus.ERROR, str(e))

    def remove_alias(self, alias: str) -> CommandResult:
        try:
            if self.config.remove_option("aliases", alias):
                self.save_config()
                return CommandResult(CommandStatus.SUCCESS, f"Alias '{alias}' removed")
            return CommandResult(CommandStatus.ERROR, f"Alias '{alias}' not found")
        except configparser.NoSectionError:
            return CommandResult(CommandStatus.ERROR, "No aliases defined")
        except Exception as e:
            logger.error(f"Failed to remove alias: {e}")
            return CommandResult(CommandStatus.ERROR, str(e))

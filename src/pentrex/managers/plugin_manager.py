import os
import sys
import importlib.util
import logging
from typing import Dict, Optional, Any, List

from pentrex.config.settings import PLUGINS_DIR, DEFAULT_TIMEOUT
from pentrex.models.result import CommandResult
from pentrex.models.enums import CommandStatus
from pentrex.core.decorators import handle_errors

logger = logging.getLogger("PenTrex")


class PluginManager:
    def __init__(self, plugins_dir: str = PLUGINS_DIR):
        self.plugins_dir = plugins_dir
        self.plugins: Dict[str, Any] = {}
        self._ensure_plugins_dir()
        self.load_plugins()

    def _ensure_plugins_dir(self):
        os.makedirs(self.plugins_dir, mode=0o700, exist_ok=True)

    def load_plugins(self):
        self.plugins.clear()
        if not os.path.exists(self.plugins_dir):
            return
        for plugin_file in os.listdir(self.plugins_dir):
            if plugin_file.endswith(".py") and plugin_file != "__init__.py":
                plugin_name = os.path.splitext(plugin_file)[0]
                try:
                    spec = importlib.util.spec_from_file_location(
                        plugin_name, os.path.join(self.plugins_dir, plugin_file)
                    )
                    module = importlib.util.module_from_spec(spec)
                    sys.modules[plugin_name] = module
                    spec.loader.exec_module(module)
                    if not hasattr(module, "COMMAND_NAME"):
                        logger.warning(f"Plugin {plugin_name} missing COMMAND_NAME, skipping")
                        continue
                    self.plugins[module.COMMAND_NAME] = module
                    logger.info(f"Loaded plugin: {plugin_name}")
                except Exception as e:
                    logger.error(f"Failed to load plugin {plugin_name}: {e}")

    def get_plugin(self, name: str) -> Optional[Any]:
        return self.plugins.get(name)

    def list_plugins(self) -> List[str]:
        return list(self.plugins.keys())

    @handle_errors
    def install_plugin(self, source: str) -> CommandResult:
        import requests
        import shutil
        try:
            if source.startswith(("http://", "https://")):
                response = requests.get(source, timeout=DEFAULT_TIMEOUT)
                if response.status_code != 200:
                    return CommandResult(CommandStatus.ERROR, "Failed to download plugin")
                if not response.text.strip().startswith(("import", "from", "def", "class")):
                    return CommandResult(CommandStatus.ERROR, "Invalid Python plugin")
                plugin_name = os.path.basename(source).split(".")[0]
                dest_path = os.path.join(self.plugins_dir, f"{plugin_name}.py")
                with open(dest_path, "w", encoding="utf-8") as f:
                    f.write(response.text)
            else:
                source = os.path.expanduser(source)
                if not os.path.exists(source):
                    return CommandResult(CommandStatus.ERROR, "Source file not found")
                if not source.endswith(".py"):
                    return CommandResult(CommandStatus.ERROR, "Only .py files can be installed")
                plugin_name = os.path.splitext(os.path.basename(source))[0]
                dest_path = os.path.join(self.plugins_dir, f"{plugin_name}.py")
                shutil.copyfile(source, dest_path)
            self.load_plugins()
            return CommandResult(CommandStatus.SUCCESS, f"Plugin '{plugin_name}' installed")
        except Exception as e:
            return CommandResult(CommandStatus.ERROR, f"Install failed: {e}")

    @handle_errors
    def uninstall_plugin(self, name: str) -> CommandResult:
        plugin_path = os.path.join(self.plugins_dir, f"{name}.py")
        if os.path.exists(plugin_path):
            os.remove(plugin_path)
            self.plugins.pop(name, None)
            return CommandResult(CommandStatus.SUCCESS, f"Plugin '{name}' uninstalled")
        return CommandResult(CommandStatus.ERROR, f"Plugin '{name}' not found")

import os
import sys
import importlib
import logging
from typing import Dict, Any

from pentrex.config.settings import PLUGINS_DIR

logger = logging.getLogger("PenTrex")


class PluginLoader:
    @staticmethod
    def discover(plugins_dir: str = PLUGINS_DIR) -> Dict[str, Any]:
        plugins = {}
        if not os.path.exists(plugins_dir):
            return plugins
        for plugin_file in os.listdir(plugins_dir):
            if plugin_file.endswith(".py") and plugin_file != "__init__.py":
                plugin_name = os.path.splitext(plugin_file)[0]
                try:
                    spec = importlib.util.spec_from_file_location(
                        plugin_name, os.path.join(plugins_dir, plugin_file)
                    )
                    module = importlib.util.module_from_spec(spec)
                    sys.modules[plugin_name] = module
                    spec.loader.exec_module(module)
                    if hasattr(module, "COMMAND_NAME"):
                        plugins[module.COMMAND_NAME] = module
                    elif hasattr(module, "register"):
                        result = module.register()
                        if result:
                            plugins.update(result)
                except Exception as e:
                    logger.error(f"Failed to load plugin {plugin_name}: {e}")
        return plugins

    @staticmethod
    def validate_plugin(module: Any) -> bool:
        return hasattr(module, "COMMAND_NAME") or hasattr(module, "handle_command")

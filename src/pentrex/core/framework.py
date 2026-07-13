import sys
import signal
import logging
import platform
from functools import partial
from typing import List, Optional
from concurrent.futures import ThreadPoolExecutor
import psutil
from rich.markdown import Markdown
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Confirm

from pentrex.models.result import CommandResult
from pentrex.models.enums import CommandStatus, EnvironmentMode, ToolCategory
from pentrex.models.types import CommandDict, ToolDict
from pentrex.core.decorators import handle_errors
from pentrex.core.environment import EnvironmentManager
from pentrex.config.settings import (
    HISTORY_FILE, MAX_THREADS,
)
from pentrex.config.config_manager import ConfigManager
from pentrex.managers.history_manager import CommandHistory
from pentrex.managers.plugin_manager import PluginManager
from pentrex.managers.tool_manager import ToolManager
from pentrex.managers.module_manager import ModuleManager
from pentrex.managers.report_manager import ReportManager
from pentrex.managers.update_manager import UpdateManager
from pentrex.ui.console import console
from pentrex.ui.banner import Banners
from pentrex.ui.progress import LoadingIndicator
from pentrex.cli.prompt import PromptBuilder
from pentrex.utils.network import NetworkUtils
from pentrex.utils.wordlist_manager import WordlistManager
from pentrex.core.tool_executor import ToolExecutor

logger = logging.getLogger("PenTrex")


class PenTrex:
    def __init__(
        self,
        command_history: Optional[CommandHistory] = None,
        plugin_manager: Optional[PluginManager] = None,
        config_manager: Optional[ConfigManager] = None,
        tool_manager: Optional[ToolManager] = None,
        module_manager: Optional[ModuleManager] = None,
        report_manager: Optional[ReportManager] = None,
        update_manager: Optional[UpdateManager] = None,
        env_manager: Optional[EnvironmentManager] = None,
        wordlist_manager: Optional[WordlistManager] = None,
        tool_executor: Optional[ToolExecutor] = None,
    ):
        self.command_history = command_history or CommandHistory()
        self.plugin_manager = plugin_manager or PluginManager()
        self.config_manager = config_manager or ConfigManager()
        self.tool_manager = tool_manager or ToolManager()
        self.module_manager = module_manager or ModuleManager()
        self.report_manager = report_manager or ReportManager()
        self.update_manager = update_manager or UpdateManager()
        self.env_manager = env_manager or EnvironmentManager()
        self.wordlist_manager = wordlist_manager or WordlistManager()
        self.tool_executor = tool_executor or ToolExecutor()
        self._register_tools_with_executor()

        self.current_env: Optional[EnvironmentMode] = None
        self.running = True
        self._thread_pool = ThreadPoolExecutor(
            max_workers=self.config_manager.get_int("core", "max_threads", MAX_THREADS)
        )

        self.commands: CommandDict = {}
        self.tools: ToolDict = {}
        self.setup_commands()
        self.setup_tools()
        self._register_signal_handlers()
        self.update_manager.check(background=True)
        Banners.show_main()

    def _register_signal_handlers(self):
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        console.print("\n[yellow]Shutting down gracefully...[/]")
        self.running = False
        self._thread_pool.shutdown(wait=False)
        sys.exit(0)

    # =============================================
    # SETUP
    # =============================================

    def setup_commands(self):
        self.commands = {
            "help": {"handler": self.cmd_help, "description": "Show help information", "usage": "help [command]",
                     "full_help": "Show general or detailed help for a command.\n\nUsage:\n  help\n  help <command>"},
            "exit": {"handler": self.cmd_exit, "description": "Exit the program", "usage": "exit",
                     "full_help": "Exit PenTrex_1TX framework.\n\nUsage:\n  exit"},
            "quit": {"handler": self.cmd_exit, "description": "Exit the program", "usage": "quit",
                     "full_help": "Exit PenTrex_1TX framework.\n\nUsage:\n  quit"},
            "cls": {"handler": self.cmd_clear, "description": "Clear the screen", "usage": "cls",
                    "full_help": "Clear terminal screen.\n\nUsage:\n  cls"},
            "history": {"handler": self.cmd_history, "description": "Show command history", "usage": "history [cls|search <term>]",
                        "full_help": "Manage command history.\n\nUsage:\n  history\n  history cls\n  history search <term>"},
            "tools": {"handler": self.cmd_tools, "description": "List available tools", "usage": "tools [env]",
                      "full_help": "List available tools.\n\nUsage:\n  tools\n  tools reconnaissance"},
            "myip": {"handler": self.cmd_myip, "description": "Show network information", "usage": "myip",
                     "full_help": "Show internal/external IP, ISP, SSID.\n\nUsage:\n  myip"},
            "env": {"handler": self.cmd_env, "description": "Enter or list environments", "usage": "env [name]",
                    "full_help": "List or enter environments.\n\nUsage:\n  env\n  env reconnaissance\n  env source_review\n  env plugins"},
            "unenv": {"handler": self.cmd_unenv, "description": "Exit current environment", "usage": "unenv",
                      "full_help": "Exit current environment.\n\nUsage:\n  unenv"},
            "about": {"handler": self.cmd_about, "description": "Show framework information", "usage": "about",
                      "full_help": "Display framework info.\n\nUsage:\n  about"},
            "update": {"handler": self.cmd_update, "description": "Check for updates", "usage": "update [install]",
                       "full_help": "Check or install updates.\n\nUsage:\n  update\n  update install"},
            "config": {"handler": self.cmd_config, "description": "View or modify configuration", "usage": "config [get|set|list] [section] [key] [value]",
                       "full_help": "Manage configuration.\n\nUsage:\n  config list\n  config get <section>\n  config set <section> <key> <value>"},
            "plugins": {"handler": self.cmd_plugins, "description": "Manage plugins", "usage": "plugins [list|install|uninstall] [name|url]",
                        "full_help": "Manage plugins.\n\nUsage:\n  plugins list\n  plugins install <path/url>\n  plugins uninstall <name>"},
            "alias": {"handler": self.cmd_alias, "description": "Create command aliases", "usage": "alias [<name> <command>]",
                      "full_help": "Create or list aliases.\n\nUsage:\n  alias\n  alias <name> <command>"},
            "unalias": {"handler": self.cmd_unalias, "description": "Remove command aliases", "usage": "unalias <name>",
                        "full_help": "Remove an alias.\n\nUsage:\n  unalias <name>"},
            "explan": {"handler": self.cmd_explan, "description": "Explain any command or tool", "usage": "explan [name]",
                       "full_help": "Explain a command or tool in detail.\n\nUsage:\n  explan\n  explan config\n  explan dnsreconx"},
        }

    def setup_tools(self):
        self.tools = {
            "dnsreconx": {"handler": partial(self._execute_tool, "dnsreconx"), "description": "DNS Scanning and Enumeration",
                          "category": ToolCategory.RECON, "env": EnvironmentMode.RECONNAISSANCE,
                          "full_help": "dnsreconx -h    Show full options"},
            "subscanx": {"handler": partial(self._execute_tool, "subscanx"), "description": "Subdomain Enumeration Tool",
                         "category": ToolCategory.RECON, "env": EnvironmentMode.RECONNAISSANCE,
                         "full_help": "subscanx -h    Show full options"},
            "phantomscan": {"handler": partial(self._execute_tool, "phantomscan"), "description": "Stealth port scanner with Tor",
                            "category": ToolCategory.SCANNING, "env": EnvironmentMode.RECONNAISSANCE,
                            "full_help": "phantomscan -h    Show full options"},
            "ipradar": {"handler": partial(self._execute_tool, "ipradar"), "description": "LAN Network Scanner",
                        "category": ToolCategory.RECON, "env": EnvironmentMode.RECONNAISSANCE,
                        "full_help": "ipradar -h    Show full options"},
        }

    def _register_tools_with_executor(self):
        from pentrex.tools.dnsreconx.scanner import DNSReconXTool
        from pentrex.tools.subscanx.scanner import SubScanXTool
        from pentrex.tools.phantomscan.scanner import PhantomScanTool
        from pentrex.tools.ipradar.scanner import IPRadarTool

        self.tool_executor.register_builtin("dnsreconx", DNSReconXTool)
        self.tool_executor.register_builtin("subscanx", SubScanXTool)
        self.tool_executor.register_builtin("phantomscan", PhantomScanTool)
        self.tool_executor.register_builtin("ipradar", IPRadarTool)

    def _execute_tool(self, tool_name: str, args: list) -> CommandResult:
        return self.tool_executor.execute(tool_name, args)

    # =============================================
    # CLI LOOP
    # =============================================

    def start(self):
        prompt_builder = PromptBuilder(
            history_file=HISTORY_FILE,
            commands=list(self.commands.keys()),
            tools=list(self.tools.keys()),
            aliases=self.config_manager.get_aliases(),
            env_names=list(self.env_manager.list_all().keys()),
        )
        session = prompt_builder.build_session()

        while self.running:
            try:
                fragments = prompt_builder.get_prompt_fragments(self.current_env)
                command = session.prompt(fragments)
                if command is None:
                    continue
                if command.strip():
                    self.command_history.add(command)
                    result = self._run_command(command)
                    self._display_result(result)
            except KeyboardInterrupt:
                console.print("\n[yellow]Use 'exit' to quit[/]")
            except EOFError:
                self.running = False
            except Exception as e:
                logger.error(f"Unexpected error: {e}", exc_info=True)
                console.print(f"[red]Unexpected error: {e}[/]")

    def _run_command(self, command: str) -> CommandResult:
        parts = command.split()
        cmd = self._resolve_alias(parts[0].lower())
        args = parts[1:] if len(parts) > 1 else []

        if cmd in self.commands:
            return self.commands[cmd]["handler"](args)
        if cmd in self.tools:
            if self.current_env:
                env_tools = self.env_manager.get_tools_for_current()
                if cmd not in env_tools:
                    return CommandResult(CommandStatus.ERROR, f"Tool '{cmd}' not available in {self.current_env.name} environment")
            return self.tools[cmd]["handler"](args)
        if cmd in self.plugin_manager.plugins:
            plugin = self.plugin_manager.get_plugin(cmd)
            if hasattr(plugin, "handle_command"):
                return plugin.handle_command(args)
            return CommandResult(CommandStatus.ERROR, f"Plugin '{cmd}' doesn't support command handling")

        suggestions = self._fuzzy_match(cmd)
        msg = f"Unknown command: {cmd}"
        if suggestions:
            msg += f"\n[yellow]Did you mean: {', '.join(suggestions)}[/]"
        return CommandResult(CommandStatus.ERROR, msg)

    def _resolve_alias(self, command: str) -> str:
        aliases = self.config_manager.get_aliases()
        return aliases.get(command, command)

    def _fuzzy_match(self, command: str) -> List[str]:
        from fuzzywuzzy import process
        all_cmds = list(self.commands.keys()) + list(self.tools.keys()) + list(self.plugin_manager.plugins.keys())
        return [cmd for cmd, _ in process.extract(command, all_cmds, limit=3)]

    def _display_result(self, result: CommandResult):
        if result.status == CommandStatus.ERROR:
            console.print(f"[red]{result.message}[/]")
        elif result.status == CommandStatus.WARNING:
            console.print(f"[yellow]{result.message}[/]")
        elif result.status == CommandStatus.SUCCESS and result.message:
            console.print(result.message)

    # =============================================
    # CORE COMMAND HANDLERS
    # =============================================

    @handle_errors
    def cmd_help(self, args: List[str]) -> CommandResult:
        if not args:
            table = Table(title="Commands", show_header=True, header_style="special")
            table.add_column("Command", style="command")
            table.add_column("Description", style="info")
            table.add_column("Usage", style="param")
            for cmd, data in sorted(self.commands.items()):
                table.add_row(cmd, data["description"], data["usage"])
            console.print(table)
            envs = self.env_manager.list_all()
            env_table = Table(title="Environments", show_header=True, header_style="special")
            env_table.add_column("Name", style="command")
            env_table.add_column("Tools", style="info")
            for e in envs.values():
                env_table.add_row(e.name, ", ".join(e.tools) if e.tools else "—")
            console.print(env_table)
            aliases = self.config_manager.get_aliases()
            if aliases:
                alias_table = Table(title="Aliases", show_header=True, header_style="special")
                alias_table.add_column("Alias", style="command")
                alias_table.add_column("Command", style="info")
                for alias, cmd in sorted(aliases.items()):
                    alias_table.add_row(alias, cmd)
                console.print(alias_table)
            console.print("[dim]Tip: use [bold]help <command>[/bold] or [bold]help <tool>[/bold] for details[/dim]")
            return CommandResult(CommandStatus.SUCCESS, "")

        topic = args[0].lower()
        if topic in self.commands:
            data = self.commands[topic]
            help_text = data.get("full_help", "").strip()
            if not help_text:
                help_text = data["usage"]
            console.print(Panel(Text(help_text, style="info"), title=f"[bold]{topic}[/]", border_style="special"))
            return CommandResult(CommandStatus.SUCCESS, "")
        if topic in self.tools:
            data = self.tools[topic]
            info = Text(f"[bold]Description:[/] {data['description']}")
            info.append(f"\n[bold]Tool:[/] {topic}")
            if "category" in data:
                info.append(f"\n[bold]Category:[/] {data['category'].name.lower()}")
            if "env" in data:
                info.append(f"\n[bold]Environment:[/] {data['env'].name.lower()}")
            full = data.get("full_help", "").strip()
            if full:
                info.append(f"\n\n{full}")
            console.print(Panel(info, title=f"[bold]{topic}[/]", border_style="special"))
            return CommandResult(CommandStatus.SUCCESS, "")
        return CommandResult(CommandStatus.ERROR, f"No help for '{topic}'")

    @handle_errors
    def cmd_tools(self, args: List[str]) -> CommandResult:
        env_name = args[0].lower() if args else None
        if env_name:
            if env_name not in self.env_manager.list_all():
                return CommandResult(CommandStatus.ERROR, f"Unknown environment: '{env_name}'")
            tools_to_show = {k: v for k, v in self.tools.items() if k in self.env_manager.get(env_name).tools}
            title = f"Tools in Environment: {env_name}"
        else:
            if self.current_env:
                env_tools = self.env_manager.get_tools_for_current()
                tools_to_show = {k: v for k, v in self.tools.items() if k in env_tools}
                title = f"Tools in Current Environment: {self.current_env.name}"
            else:
                tools_to_show = self.tools
                title = "Available Tools (Global Mode)"

        if not tools_to_show:
            return CommandResult(CommandStatus.WARNING, "No tools available")

        table = Table(title=title, show_header=True, header_style="special")
        table.add_column("Tool", style="command", no_wrap=True)
        table.add_column("Category", style="info")
        table.add_column("Description", style="info")
        for key, data in sorted(tools_to_show.items()):
            table.add_row(key, data.get("category", ToolCategory.UTILITY).value, data["description"])
        console.print(table)
        return CommandResult(CommandStatus.SUCCESS, "")

    @handle_errors
    def cmd_exit(self, args: List[str]) -> CommandResult:
        self.running = False
        return CommandResult(CommandStatus.SUCCESS, "[green]Goodbye![/]")

    @handle_errors
    def cmd_clear(self, args: List[str]) -> CommandResult:
        console.clear()
        return CommandResult(CommandStatus.SUCCESS, "")

    @handle_errors
    def cmd_history(self, args: List[str]) -> CommandResult:
        if not args:
            table = Table(title="Command History (Last 20)", show_header=True, header_style="special")
            table.add_column("#", style="info", width=5)
            table.add_column("Command", style="command")
            for i, cmd in enumerate(self.command_history.recent(20), 1):
                table.add_row(str(i), cmd)
            console.print(table)
            return CommandResult(CommandStatus.SUCCESS, "")
        if args[0] == "cls":
            self.command_history.clear()
            return CommandResult(CommandStatus.SUCCESS, "[green]History cleared[/]")
        if args[0] == "search" and len(args) > 1:
            found = self.command_history.search(" ".join(args[1:]))
            if found:
                table = Table(title=f"History Search: '{' '.join(args[1:])}'", show_header=True, header_style="special")
                table.add_column("#", style="info", width=5)
                table.add_column("Command", style="command")
                for i, cmd in found[-20:]:
                    table.add_row(str(i), cmd)
                console.print(table)
                return CommandResult(CommandStatus.SUCCESS, "")
            return CommandResult(CommandStatus.WARNING, "No matches found")
        return CommandResult(CommandStatus.ERROR, "Invalid usage. See 'help history'")

    @handle_errors
    def cmd_myip(self, args: List[str]) -> CommandResult:
        internal_ip = NetworkUtils.get_internal_ip()
        external_info = NetworkUtils.get_external_ip_info()
        network_name = NetworkUtils.get_network_name()
        interfaces = NetworkUtils.get_network_interfaces()

        table = Table(title="Network Information", show_header=True, header_style="bold magenta")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("SSID", network_name)
        table.add_row("Internal IP", internal_ip)
        if external_info:
            table.add_row("External IP", external_info["ip"])
            table.add_row("ISP", external_info["isp"])
            table.add_row("Location", f'{external_info["city"]}, {external_info["region"]}, {external_info["country"]}')
        else:
            table.add_row("External IP", "Unavailable")
            table.add_row("ISP", "Unavailable")
            table.add_row("Location", "Unavailable")
        console.print(Panel(table, title="My IP Information", border_style="bright_blue"))

        if interfaces:
            int_table = Table(title="Network Interfaces", show_header=True, header_style="bold magenta")
            int_table.add_column("Interface", style="cyan")
            int_table.add_column("IP Address", style="green")
            int_table.add_column("Netmask", style="green")
            for intf in interfaces:
                int_table.add_row(intf["name"], intf["ip"], intf["netmask"])
            console.print(Panel(int_table, border_style="bright_blue"))
        return CommandResult(CommandStatus.SUCCESS, "")

    @handle_errors
    def cmd_env(self, args: List[str]) -> CommandResult:
        if not args:
            table = Table(title="Available Environments", show_header=True, header_style="special")
            table.add_column("Environment", style="highlight")
            table.add_column("Description", style="info")
            table.add_column("Tools", style="command")
            for name, data in sorted(self.env_manager.list_all().items()):
                table.add_row(name, data.description, ", ".join(data.tools))
            console.print(table)
            return CommandResult(CommandStatus.SUCCESS, "")
        env_name = args[0].lower()
        if self.env_manager.enter(env_name):
            self.current_env = self.env_manager.current
            env_def = self.env_manager.get(env_name)
            Banners.show_env_banner(env_def)
            return CommandResult(CommandStatus.SUCCESS, "")
        return CommandResult(CommandStatus.ERROR, f"Environment '{env_name}' not found")

    @handle_errors
    def cmd_unenv(self, args: List[str]) -> CommandResult:
        if self.env_manager.leave():
            self.current_env = None
            Banners.show_main()
            return CommandResult(CommandStatus.SUCCESS, "")
        return CommandResult(CommandStatus.WARNING, "Not in any environment")

    @handle_errors
    def cmd_about(self, args: List[str]) -> CommandResult:
        Banners.show_about()
        tools = self.tool_executor.list_tools()
        builtin = sum(1 for v in tools.values() if v == "builtin")
        standalone = sum(1 for v in tools.values() if v == "standalone")
        missing = sum(1 for v in tools.values() if v == "missing")
        cmd_count = len(self.commands)
        envs = self.env_manager.list_all()
        info = Text(f"""
Project:
  Commands        : {cmd_count}
  Tools total     : {len(tools)} ({builtin} builtin, {standalone} standalone, {missing} missing)
  Environments    : {len(envs)} ({', '.join(e.name for e in envs.values())})
  Plugins loaded  : {len(self.plugin_manager.plugins)}
  Aliases defined : {len(self.config_manager.get_aliases())}

System:
  OS      : {platform.system()} {platform.release()}
  Python  : {platform.python_version()}
  CPU     : {psutil.cpu_count()} logical cores
  RAM     : {psutil.virtual_memory().total / (1024**3):.1f} GB total ({psutil.virtual_memory().percent}% used)
  Disk    : {psutil.disk_usage('/').total / (1024**3):.1f} GB free
        """, style="info")
        console.print(Panel(info, title="Details"))
        return CommandResult(CommandStatus.SUCCESS, "")

    @handle_errors
    def cmd_update(self, args: List[str]) -> CommandResult:
        if not args:
            self.update_manager.check(background=False)
            return CommandResult(CommandStatus.SUCCESS, "")
        if args[0] == "install":
            if Confirm.ask("[yellow]Download and install latest version?[/]"):
                ok = self.update_manager.install()
                if ok:
                    return CommandResult(CommandStatus.SUCCESS, "")
            return CommandResult(CommandStatus.INFO, "Update cancelled")
        return CommandResult(CommandStatus.ERROR, "Invalid usage. See 'help update'")

    @handle_errors
    def cmd_config(self, args: List[str]) -> CommandResult:
        if not args:
            return CommandResult(CommandStatus.ERROR, "Specify action. See 'help config'")
        action = args[0].lower()
        if action == "list":
            table = Table(title="Configuration Sections", show_header=True, header_style="special")
            table.add_column("Section", style="command")
            table.add_column("Description", style="info")
            table.add_row("core", "Core framework settings")
            table.add_row("aliases", "Command aliases")
            table.add_row("plugins", "Plugin configurations")
            console.print(table)
            return CommandResult(CommandStatus.SUCCESS, "")
        if action == "get":
            if len(args) < 2:
                return CommandResult(CommandStatus.ERROR, "Specify section")
            section = args[1]
            if len(args) == 2:
                try:
                    items = self.config_manager.config.items(section)
                except Exception:
                    return CommandResult(CommandStatus.ERROR, f"Section '{section}' not found")
                table = Table(title=f"Config Section: {section}", show_header=True, header_style="special")
                table.add_column("Key", style="command")
                table.add_column("Value", style="info")
                for key, value in items:
                    table.add_row(key, value)
                console.print(table)
                return CommandResult(CommandStatus.SUCCESS, "")
            if len(args) == 3:
                value = self.config_manager.get(section, args[2])
                if value is not None:
                    console.print(f"[info]{section}.{args[2]} = [command]{value}[/]")
                    return CommandResult(CommandStatus.SUCCESS, "")
                return CommandResult(CommandStatus.ERROR, "Key not found")
        if action == "set":
            if len(args) < 4:
                return CommandResult(CommandStatus.ERROR, "Usage: config set <section> <key> <value>")
            self.config_manager.set(args[1], args[2], " ".join(args[3:]))
            return CommandResult(CommandStatus.SUCCESS, f"[green]Set {args[1]}.{args[2]}[/]")
        return CommandResult(CommandStatus.ERROR, f"Unknown action: '{action}'")

    @handle_errors
    def cmd_plugins(self, args: List[str]) -> CommandResult:
        if not args:
            return CommandResult(CommandStatus.ERROR, "Specify action. See 'help plugins'")
        action = args[0].lower()
        if action == "list":
            plugins = self.plugin_manager.list_plugins()
            if not plugins:
                return CommandResult(CommandStatus.INFO, "No plugins installed")
            table = Table(title="Installed Plugins", show_header=True, header_style="special")
            table.add_column("Plugin", style="command")
            table.add_column("Version", style="info")
            table.add_column("Description", style="info")
            for plugin in sorted(plugins):
                mod = self.plugin_manager.get_plugin(plugin)
                table.add_row(plugin, getattr(mod, "__version__", "N/A"), getattr(mod, "__description__", ""))
            console.print(table)
            return CommandResult(CommandStatus.SUCCESS, "")
        if action == "install" and len(args) >= 2:
            return self.plugin_manager.install_plugin(args[1])
        if action == "uninstall" and len(args) >= 2:
            return self.plugin_manager.uninstall_plugin(args[1])
        return CommandResult(CommandStatus.ERROR, "Invalid plugin command")

    @handle_errors
    def cmd_alias(self, args: List[str]) -> CommandResult:
        if not args:
            aliases = self.config_manager.get_aliases()
            if not aliases:
                return CommandResult(CommandStatus.INFO, "No aliases defined")
            table = Table(title="Command Aliases", show_header=True, header_style="special")
            table.add_column("Alias", style="command")
            table.add_column("Command", style="info")
            for alias, cmd in sorted(aliases.items()):
                table.add_row(alias, cmd)
            console.print(table)
            return CommandResult(CommandStatus.SUCCESS, "")
        if len(args) < 2:
            return CommandResult(CommandStatus.ERROR, "Usage: alias <name> <command>")
        return self.config_manager.add_alias(args[0], " ".join(args[1:]))

    @handle_errors
    def cmd_unalias(self, args: List[str]) -> CommandResult:
        if not args:
            return CommandResult(CommandStatus.ERROR, "Usage: unalias <name>")
        return self.config_manager.remove_alias(args[0])

    @handle_errors
    def cmd_explan(self, args: List[str]) -> CommandResult:
        if not args:
            console.print(Panel(
                "[bold #F1FA8C]PenTrex_1TX \u2014 Full Explanation[/]\n\n"
                "Below is every command and tool with description, usage, and examples.",
                title="[bold]EXPLAN[/]", border_style="special"
            ))
            for cmd, data in sorted(self.commands.items()):
                help_text = data.get("full_help", "").strip()
                parts = [
                    f"[bold #2ECC71]Name:[/] {cmd}",
                    f"[bold #58D68D]Description:[/] {data['description']}",
                    f"[bold #F1FA8C]Usage:[/] {data['usage']}",
                ]
                if help_text and help_text != data["usage"]:
                    parts.append(f"\n[bold #FFA908]Details:[/]\n{help_text}")
                console.print(Panel("\n".join(parts), title=f"Command: {cmd}", border_style="info"))

            for tool, data in sorted(self.tools.items()):
                parts = [
                    f"[bold #2ECC71]Name:[/] {tool}",
                    f"[bold #58D68D]Description:[/] {data['description']}",
                    f"[bold #F1FA8C]Tool:[/] {tool}",
                ]
                if "category" in data:
                    parts.append(f"[bold #FFA908]Category:[/] {data['category'].name.lower()}")
                if "env" in data:
                    parts.append(f"[bold #FFA908]Environment:[/] {data['env'].name.lower()}")
                full = data.get("full_help", "").strip()
                if full:
                    parts.append(f"\n[bold #FFA908]Details:[/]\n{full}")
                console.print(Panel("\n".join(parts), title=f"Tool: {tool}", border_style="info"))

            console.print("[dim]Tip: [bold]explan <name>[/bold] shows info for a single item[/dim]")
            return CommandResult(CommandStatus.SUCCESS, "")

        topic = args[0].lower()
        if topic in self.commands:
            data = self.commands[topic]
            help_text = data.get("full_help", "").strip()
            if not help_text:
                help_text = data["usage"]
            parts = [
                f"[bold #2ECC71]Type:[/] Command",
                f"[bold #2ECC71]Name:[/] {topic}",
                f"[bold #58D68D]Description:[/] {data['description']}",
                f"[bold #F1FA8C]Usage:[/] {data['usage']}",
            ]
            if help_text and help_text != data["usage"]:
                parts.append(f"\n[bold #FFA908]Examples & Details:[/]\n{help_text}")
            console.print(Panel("\n".join(parts), title=f"[bold]{topic}[/]", border_style="special"))
            return CommandResult(CommandStatus.SUCCESS, "")
        if topic in self.tools:
            data = self.tools[topic]
            parts = [
                f"[bold #2ECC71]Type:[/] Tool",
                f"[bold #2ECC71]Name:[/] {topic}",
                f"[bold #58D68D]Description:[/] {data['description']}",
                f"[bold #F1FA8C]Tool:[/] {data.get('tool_name', topic)}",
            ]
            if "category" in data:
                parts.append(f"[bold #FFA908]Category:[/] {data['category'].name.lower()}")
            if "env" in data:
                parts.append(f"[bold #FFA908]Environment:[/] {data['env'].name.lower()}")
            full = data.get("full_help", "").strip()
            if full:
                parts.append(f"\n[bold #FFA908]Examples & Details:[/]\n{full}")
            console.print(Panel("\n".join(parts), title=f"[bold]{topic}[/]", border_style="special"))
            return CommandResult(CommandStatus.SUCCESS, "")
        return CommandResult(CommandStatus.ERROR, f"No explainable item '{topic}'")




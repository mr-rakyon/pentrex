from typing import Optional

from rich.text import Text
from rich.panel import Panel
from rich.markdown import Markdown
import pyfiglet

from pentrex.ui.console import console
from pentrex.config.settings import VERSION
from pentrex.models.enums import EnvironmentMode


class Banners:
    @staticmethod
    def show_main(current_env: Optional[EnvironmentMode] = None):
        banner_text = pyfiglet.figlet_format("PenTrex 1TX", font="slant")
        console.print("\n", Panel(banner_text, width=74, style="banner"))
        console.print(Panel.fit(f"PenTrex_1TX Framework v{VERSION}", style="version"))

        if current_env:
            return

        console.print("\n[develop]Develop by : Abdulrahman Mohammed[/]\n")
        quick_start = Markdown(
            "**Quick Start:**\n"
            "- `help` - Show full command reference\n"
            "- `explan` - Explain any command or tool in detail\n"
            "- `tools` - List available tools\n"
            "- `env <name>` - Enter an environment\n"
            "- `myip` - Show network information\n"
            "- `about` - Show other information\n\n"
            "**Tip:** Use Tab for command completion and arrows for history"
        )
        console.print(quick_start)

    @staticmethod
    def show_env_banner(env_def):
        color = getattr(env_def, "banner_color", "info")
        figlet = env_def.figlet_text or env_def.name.upper()
        banner = pyfiglet.figlet_format(figlet, font="slant")
        console.print("\n", Panel(banner, width=74, style="banner"))

        info = Text()
        info.append(f"\n{env_def.description}\n", style="info")
        if env_def.tools:
            info.append(f"\nTools: ", style="bold")
            info.append(", ".join(env_def.tools), style="command")
        else:
            info.append("\nNo tools assigned yet.", style="dim")
        console.print(Panel(info, title=f"[bold]{env_def.name}[/]", border_style=color))

    @staticmethod
    def show_about():
        from pentrex.config.settings import UPDATE_URL
        about_text = Text(
            f"""
Version      : {VERSION}
Developed by : Abdulrahman Mohammed
License      : MIT
GitHub       : github.com/mr-rakyon
Updates      : {UPDATE_URL}
            """,
            style="info",
        )
        console.print(Panel(about_text, title="About PenTrex_1TX"))

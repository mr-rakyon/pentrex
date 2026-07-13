from typing import Dict, List, Any

from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from pentrex.ui.console import console


class TableBuilder:
    @staticmethod
    def simple(title: str, columns: List[str], rows: List[List[Any]], **kwargs) -> Table:
        table = Table(title=title, **kwargs)
        for col in columns:
            table.add_column(col)
        for row in rows:
            table.add_row(*[str(c) for c in row])
        return table

    @staticmethod
    def command_table(commands: Dict[str, Dict], title: str = "Available Commands") -> Table:
        table = Table(title=title, show_header=True, header_style="special")
        table.add_column("Command", style="command")
        table.add_column("Description", style="info")
        table.add_column("Usage", style="param")
        for cmd, data in sorted(commands.items()):
            table.add_row(cmd, data["description"], data["usage"])
        return table

    @staticmethod
    def tool_table(tools: Dict, title: str = "Available Tools") -> Table:
        table = Table(title=title, show_header=True, header_style="special")
        table.add_column("Tool Name", style="module", no_wrap=True)
        table.add_column("Command", style="command", no_wrap=True)
        table.add_column("Category", style="info")
        table.add_column("Description", style="info")
        for key, data in sorted(tools.items(), key=lambda x: x[0]):
            table.add_row(data["tool_name"], key, data.get("category", "Utility").value, data["description"])
        return table

    @staticmethod
    def env_table(envs: Dict, title: str = "Available Environments") -> Table:
        table = Table(title=title, show_header=True, header_style="special")
        table.add_column("Environment", style="highlight")
        table.add_column("Description", style="info")
        table.add_column("Tools", style="command")
        for name, data in sorted(envs.items()):
            table.add_row(name, data["description"], ", ".join(data["tools"]))
        return table

    @staticmethod
    def print_info_panel(title: str, content: str, style: str = "info"):
        console.print(Panel(Text(content, style=style), title=title))

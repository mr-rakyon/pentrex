import os
import time
import socket
import platform
import subprocess
from typing import List

from rich.console import Console
from rich.table import Table
from rich.progress import Progress, BarColumn, TimeRemainingColumn, TextColumn
from rich.panel import Panel
from rich import box
from rich.style import Style
from pyfiglet import figlet_format

from pentrex.tools.base import BaseTool, ToolMeta, ToolResult
from pentrex.models.enums import ToolCategory, EnvironmentMode
from pentrex.utils.vendor_db import lookup_vendor

console = Console()


class IPRadarTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.results = []
        self.scan_time = 0
        self.local_ip = self._get_local_ip()
        self.network_prefix = ".".join(self.local_ip.split(".")[:3]) + "."
        self.os_type = platform.system()

    def _get_meta(self) -> ToolMeta:
        return ToolMeta(
            name="IPRadar",
            description="LAN Network Scanner for discovering connected devices",
            command="ipradar",
            category=ToolCategory.RECON,
            version="3.0.0",
            author="PenTrex Team",
            env=EnvironmentMode.RECONNAISSANCE,
        )

    def execute(self, args: List[str]) -> ToolResult:
        if "-h" in args or "--help" in args:
            print("usage: ipradar [-r RANGE]")
            print()
            print("LAN Network Scanner for discovering connected devices")
            print()
            print("options:")
            print("  -r, --range RANGE  IP range to scan (e.g. 1-100)")
            return ToolResult(success=True, message="")

        console.print(figlet_format("IPRadar"))
        ip_range = None
        if args:
            if "-r" in args or "--range" in args:
                try:
                    idx = args.index("-r") if "-r" in args else args.index("--range")
                    ip_range = args[idx + 1]
                except (ValueError, IndexError):
                    return ToolResult(success=False, message="Invalid range specified")

        start, end = (1, 255)
        if ip_range:
            try:
                start, end = map(int, ip_range.split("-"))
            except ValueError:
                return ToolResult(success=False, message="Invalid range format. Use start-end (e.g., 1-100)")

        self.scan_network(start, end)
        self.display_results()
        return ToolResult(success=True, message=f"Found {len(self.results)} devices on the network")

    def _get_local_ip(self) -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _ping_host(self, ip: str) -> bool:
        try:
            if self.os_type == "Windows":
                cmd = ["ping", "-n", "1", "-w", "300", ip]
            else:
                cmd = ["ping", "-c", "1", "-W", "1", ip]
            return subprocess.run(cmd, capture_output=True, timeout=5).returncode == 0
        except Exception:
            return False

    def _get_mac(self, ip: str) -> str:
        try:
            if self.os_type == "Windows":
                output = os.popen(f"arp -a {ip}").read()
                for line in output.split("\n"):
                    if ip in line:
                        parts = line.split()
                        if len(parts) >= 3:
                            return parts[1].replace("-", ":").upper()
            else:
                output = os.popen(f"arp -n {ip}").read()
                for line in output.split("\n"):
                    if ip in line:
                        parts = line.split()
                        if len(parts) >= 3:
                            return parts[2].upper()
        except Exception:
            pass
        return "Unknown"

    def _get_hostname(self, ip: str) -> str:
        try:
            return socket.gethostbyaddr(ip)[0]
        except (socket.herror, socket.gaierror):
            return "Unknown"

    def _guess_device_type(self, mac: str, hostname: str) -> str:
        vendor = lookup_vendor(mac).lower()
        hostname_lower = hostname.lower()
        if any(x in vendor for x in ["router", "cisco", "tp-link", "netgear", "d-link", "mikrotik"]):
            return "Router"
        if any(x in vendor for x in ["apple"]):
            return "Apple Device"
        if any(x in vendor for x in ["samsung"]):
            return "Samsung Device"
        if any(x in vendor for x in ["huawei", "xiaomi", "oneplus"]):
            return "Mobile"
        if any(x in hostname_lower for x in ["raspberry", "pi"]):
            return "Raspberry Pi"
        if any(x in vendor for x in ["dell", "hp", "lenovo", "acer", "asus"]):
            return "Computer"
        return "Network Device"

    def scan_network(self, start: int = 1, end: int = 255):
        self.results = []
        start_time = time.time()

        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            "[progress.percentage]{task.percentage:>3.0f}%",
            TimeRemainingColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]Scanning network...", total=end - start + 1)
            for i in range(start, end + 1):
                ip = f"{self.network_prefix}{i}"
                progress.update(task, advance=1, description=f"[cyan]Scanning {ip}")
                if self._ping_host(ip):
                    mac = self._get_mac(ip)
                    hostname = self._get_hostname(ip)
                    self.results.append({
                        "ip": ip, "mac": mac, "hostname": hostname,
                        "type": self._guess_device_type(mac, hostname),
                        "vendor": lookup_vendor(mac),
                    })
        self.scan_time = time.time() - start_time

    def display_results(self):
        if not self.results:
            console.print(Panel("[bold red]No devices found on the network![/]", border_style="red"))
            return

        table = Table(title=f"Network Scan - {len(self.results)} devices found", box=box.ROUNDED,
                      header_style="bold magenta", border_style="blue", show_lines=True)
        table.add_column("#", style="cyan", justify="right")
        table.add_column("IP Address", style="bold green")
        table.add_column("MAC Address", style="bold yellow")
        table.add_column("Hostname", style="magenta")
        table.add_column("Device Type", style="bold blue")

        for idx, device in enumerate(self.results, 1):
            style = None
            if "Router" in device["type"]:
                style = Style(color="bright_cyan")
            elif "Mobile" in device["type"]:
                style = Style(color="bright_green")
            elif "Computer" in device["type"]:
                style = Style(color="bright_blue")
            table.add_row(str(idx), device["ip"], device["mac"], device["hostname"], device["type"], style=style)
        console.print(table)

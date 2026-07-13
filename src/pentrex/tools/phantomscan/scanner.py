import socket
import re
import ssl
import warnings
from typing import List
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from pyfiglet import Figlet

from pentrex.tools.base import BaseTool, ToolMeta, ToolResult
from pentrex.models.enums import ToolCategory, EnvironmentMode

warnings.filterwarnings("ignore")
console = Console()


class PhantomScanTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.open_ports = []
        self.closed_ports = []
        self.scan_start_time = None
        self.total_ports = 0
        self.scanned_ports = 0
        self.version_cache = {}
        self.estimated_time = "Calculating..."
        self.last_update_time = datetime.now()
        self.port_scan_speeds = []
        self.tor_ports = [9050, 9150]

    def _get_meta(self) -> ToolMeta:
        return ToolMeta(
            name="PhantomScan",
            description="Stealth port scanner with Tor support and service detection",
            command="phantomscan",
            category=ToolCategory.SCANNING,
            version="5.0.0",
            author="Ghost Security Team",
            env=EnvironmentMode.RECONNAISSANCE,
        )

    def execute(self, args: List[str]) -> ToolResult:
        if "-h" in args or "--help" in args:
            import argparse
            p = argparse.ArgumentParser(prog="phantomscan", description="PhantomScan - Stealth Port Scanner", add_help=False)
            p.add_argument("target", nargs="?", help="Target IP or hostname")
            p.add_argument("-p", "--ports", default="1-1024", help="Port range to scan")
            p.add_argument("-t", "--threads", type=int, default=20, help="Thread count")
            p.add_argument("-c", "--closed", action="store_true", help="Show closed ports")
            p.add_argument("-f", "--fast", action="store_true", help="Fast scan mode")
            p.add_argument("--tor", action="store_true", help="Enable Tor anonymization")
            p.add_argument("--verbose", action="store_true", help="Show detailed info")
            p.print_help()
            return ToolResult(success=True, message="")

        import argparse

        class _Parser(argparse.ArgumentParser):
            def exit(self, status=0, message=None):
                raise RuntimeError("exit")

        parser = _Parser(prog="phantomscan", description="", add_help=False)
        parser.add_argument("target", nargs="?")
        parser.add_argument("-p", "--ports", default="1-1024")
        parser.add_argument("-t", "--threads", type=int, default=20)
        parser.add_argument("-c", "--closed", action="store_true")
        parser.add_argument("-f", "--fast", action="store_true")
        parser.add_argument("--tor", action="store_true")
        parser.add_argument("--verbose", action="store_true")

        try:
            parsed = parser.parse_args(args)
        except RuntimeError:
            return ToolResult(success=False, message="")

        if not parsed.target:
            print(f"Usage: {parser.prog} target [-p PORTS] [-t THREADS] [--tor]")
            print(f"{parser.prog}: error: target is required")
            return ToolResult(success=False, message="")

        self.print_banner()

        try:
            target_ip = socket.gethostbyname(parsed.target)
        except socket.gaierror:
            return ToolResult(success=False, message=f"Could not resolve: {parsed.target}")

        ports = self._get_ports(parsed.ports)
        if not ports:
            return ToolResult(success=False, message="No valid ports specified")

        self.scan_ports(target_ip, ports, parsed.threads, parsed.closed, parsed.fast, parsed.tor, parsed.verbose)
        self.print_results(target_ip)

        count = len(self.open_ports)
        return ToolResult(success=True, message=f"Scan complete. Found {count} open ports.")

    def print_banner(self):
        f = Figlet(font="slant")
        banner = f.renderText("PhantomScan")
        console.print(Panel.fit(Text(banner, style="bold cyan"), subtitle="Stealth Port Scanner", border_style="blue"))

    def _get_ports(self, port_range: str) -> List[int]:
        ports = set()
        for part in port_range.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                try:
                    start, end = map(int, part.split("-"))
                    ports.update(range(max(1, min(start, end)), min(65535, max(start, end)) + 1))
                except ValueError:
                    continue
            else:
                try:
                    port = int(part)
                    if 1 <= port <= 65535:
                        ports.add(port)
                except ValueError:
                    continue
        return sorted(ports)

    def scan_ports(self, target: str, ports: List[int], threads: int = 20,
                   show_closed: bool = False, fast_mode: bool = False,
                   use_tor: bool = False, verbose: bool = False):
        self.scan_start_time = datetime.now()
        self.last_update_time = datetime.now()
        self.total_ports = len(ports)

        with ThreadPoolExecutor(max_workers=threads) as executor:
            scan_func = partial(self._scan_port, target, show_closed=show_closed, fast_mode=fast_mode, use_tor=use_tor, verbose=verbose)
            executor.map(scan_func, ports)

    def _scan_port(self, target: str, port: int, show_closed: bool = False,
                   fast_mode: bool = False, use_tor: bool = False, verbose: bool = False):
        self.scanned_ports += 1
        try:
            if use_tor:
                s = self._tor_connection(target, port)
            else:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(2 if fast_mode else 4)

            if not s:
                return

            result = s.connect_ex((target, port))
            if result == 0:
                service_type, version = self._get_service_info(target, port)
                self.open_ports.append((port, service_type, version, "Tor" if use_tor else "Direct"))
            elif show_closed:
                self.closed_ports.append(port)
            s.close()
        except Exception:
            pass

    def _tor_connection(self, target: str, port: int):
        try:
            import socks
            tor_port = self._tor_check()
            if not tor_port:
                return None
            socks.set_default_proxy(socks.SOCKS5, "127.0.0.1", tor_port)
            socket.socket = socks.socksocket
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(5)
            s.connect((target, port))
            return s
        except Exception:
            return None

    def _tor_check(self):
        for port in self.tor_ports:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(2)
                s.connect(("127.0.0.1", port))
                s.close()
                return port
            except Exception:
                continue
        return None

    def _get_service_info(self, target: str, port: int):
        if port in self.version_cache:
            return self.version_cache[port]
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            s.connect((target, port))
            probes = {80: b"GET / HTTP/1.1\r\nHost: example.com\r\n\r\n", 22: b"SSH-2.0\r\n", 21: b"USER anonymous\r\n"}
            probe = probes.get(port, b"\r\n")
            if port == 443:
                context = ssl.create_default_context()
                s = context.wrap_socket(s, server_hostname=target)
            s.send(probe)
            data = s.recv(1024)
            s.close()
            service_type, version = self._analyze_response(port, data)
            self.version_cache[port] = (service_type, version)
            return service_type, version
        except Exception:
            return "Unknown", "Unknown"

    def _analyze_response(self, port: int, data: bytes):
        service_type = "Unknown"
        version = "Unknown"
        if not data:
            return service_type, version
        try:
            decoded = data.decode("utf-8", errors="ignore").strip()
            if re.search(r"HTTP/\d\.\d", decoded):
                service_type = "HTTP/HTTPS"
                server = re.search(r"Server: (.+)", decoded, re.IGNORECASE)
                version = server.group(1) if server else decoded.split("\r\n")[0]
            elif "SSH" in decoded:
                service_type = "SSH"
                version = decoded.split("\n")[0]
            elif "FTP" in decoded or "220" in decoded:
                service_type = "FTP"
                version = decoded.split("\n")[0]
            else:
                service_type = self._guess_service(port)
                version = decoded[:80]
        except Exception:
            service_type = self._guess_service(port)
        return service_type, version

    def _guess_service(self, port: int) -> str:
        services = {20: "FTP-DATA", 21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
                    80: "HTTP", 110: "POP3", 143: "IMAP", 443: "HTTPS", 445: "SMB", 993: "IMAPS",
                    995: "POP3S", 1433: "MSSQL", 1521: "Oracle", 3306: "MySQL", 3389: "RDP",
                    5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 8080: "HTTP-Alt", 8443: "HTTPS-Alt",
                    27017: "MongoDB", 11211: "Memcached"}
        return services.get(port, "Unknown")

    def print_results(self, target: str):
        if not self.open_ports:
            console.print("[yellow][!] No open ports found.[/]")
            return
        table = Table(title=f"Scan Results for {target}", border_style="blue")
        table.add_column("Port", style="cyan")
        table.add_column("Status", style="bold")
        table.add_column("Service", style="bold cyan")
        table.add_column("Version/Banner", style="green")
        for port, service_type, version, _ in sorted(self.open_ports):
            table.add_row(str(port), "[green]OPEN[/green]", service_type, version[:70])
        console.print(table)

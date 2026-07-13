import time
from typing import List, Optional

import dns.resolver
import dns.query
import dns.zone
import dns.exception
import requests

from rich.table import Table
from rich.console import Console
from pyfiglet import figlet_format

from pentrex.tools.base import BaseTool, ToolMeta, ToolResult
from pentrex.models.enums import ToolCategory, EnvironmentMode

console = Console()
DNS_RECORDS = ["A", "AAAA", "CNAME", "MX", "NS", "TXT", "SOA", "PTR"]


class DNSReconXTool(BaseTool):
    def _get_meta(self) -> ToolMeta:
        return ToolMeta(
            name="DNSReconX",
            description="Advanced DNS scanning and enumeration tool",
            command="dnsreconx",
            category=ToolCategory.RECON,
            version="2.0.0",
            author="PenTrex Team",
            env=EnvironmentMode.RECONNAISSANCE,
        )

    def execute(self, args: List[str]) -> ToolResult:
        if "-h" in args or "--help" in args:
            from argparse import ArgumentParser
            p = ArgumentParser(prog="dnsreconx", description="DNS Scanning Tool", add_help=False)
            p.add_argument("-d", "--domain", help="Domain to query")
            p.add_argument("-t", "--type", help="DNS record type (A, AAAA, MX, TXT, ...)")
            p.add_argument("-s", "--server", help="Custom DNS server")
            p.add_argument("--axfr", action="store_true", help="Zone transfer (AXFR)")
            p.add_argument("--doh", action="store_true", help="Use DNS-over-HTTPS (DoH)")
            p.print_help()
            return ToolResult(success=True, message="")

        from argparse import ArgumentParser

        class _Parser(ArgumentParser):
            def exit(self, status=0, message=None):
                raise RuntimeError("exit")

        parser = _Parser(prog="dnsreconx", description="", add_help=False)
        parser.add_argument("-d", "--domain", required=True)
        parser.add_argument("-t", "--type")
        parser.add_argument("-s", "--server")
        parser.add_argument("--axfr", action="store_true")
        parser.add_argument("--doh", action="store_true")

        try:
            parsed = parser.parse_args(args)
        except RuntimeError:
            return ToolResult(success=False, message="")

        start = time.time()
        if parsed.axfr:
            if not parsed.server:
                return ToolResult(success=False, message="AXFR requires a custom DNS server (--server)")
            self._dns_axfr(parsed.domain, parsed.server)
        else:
            self._scan_dns(parsed.domain, parsed.type, parsed.server, parsed.doh)

        elapsed = time.time() - start
        return ToolResult(success=True, message=f"DNS scan completed in {elapsed:.2f}s")

    def _scan_dns(self, domain: str, record_type: Optional[str] = None, server: Optional[str] = None, doh: Optional[bool] = None):
        print(figlet_format("DNSReconX"))
        resolver = dns.resolver.Resolver()
        if server:
            resolver.nameservers = [server]
        records_to_query = [record_type] if record_type else DNS_RECORDS

        table = Table(title=f"DNS Records for {domain}")
        table.add_column("Record Type", style="cyan")
        table.add_column("Result", style="magenta")
        table.add_column("Time (ms)", style="green")

        for rtype in records_to_query:
            try:
                start_record = time.time()
                if doh:
                    result = self._dns_over_https(domain, rtype)
                else:
                    data = resolver.resolve(domain, rtype)
                    result = "\n".join(str(i) for i in data)
                response_time = round((time.time() - start_record) * 1000, 2)
                table.add_row(rtype, result, str(response_time))
            except dns.resolver.NoAnswer:
                table.add_row(rtype, "No record found")
            except dns.resolver.NXDOMAIN:
                console.print(f"[red]Error: Domain {domain} does not exist[/red]")
                return
            except Exception as e:
                table.add_row(rtype, f"Error - {e}")
        console.print(table)

    def _dns_over_https(self, domain: str, record_type: str) -> str:
        url = f"https://cloudflare-dns.com/dns-query?name={domain}&type={record_type}"
        headers = {"accept": "application/dns-json"}
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            return "\n".join(answer["data"] for answer in data.get("Answer", []))
        except requests.exceptions.RequestException as e:
            return f"Error {e}"

    def _dns_axfr(self, domain: str, server: str):
        try:
            zone_transfer = dns.query.xfr(server, domain)
            zone = dns.zone.from_xfr(zone_transfer)
            if not zone:
                console.print("[red]AXFR Failed: no data received[/red]")
                return
            for name, node in zone.nodes.items():
                console.print(f"{name}: {node.to_text()}")
        except dns.exception.DNSException as e:
            console.print(f"[red]AXFR Failed: {e}[/red]")

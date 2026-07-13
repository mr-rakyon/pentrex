import os
import re
import time
import socket
import json
import csv
import concurrent.futures
import threading
from typing import List, Optional

import requests
import dns.resolver
import dns.query
import dns.zone
import tldextract
from rich.table import Table
from rich.console import Console
from rich import box
from pyfiglet import figlet_format

from pentrex.tools.base import BaseTool, ToolMeta, ToolResult
from pentrex.models.enums import ToolCategory, EnvironmentMode
from pentrex.config.settings import WORDLISTS_DIR

console = Console()
lock = threading.Lock()

API_SOURCES = {
    "crt.sh": "https://crt.sh/?q=%.{domain}&output=json",
    "HackerTarget": "https://api.hackertarget.com/hostsearch/?q={domain}",
    "VirusTotal": "https://www.virustotal.com/vtapi/v2/domain/report?apikey=YOUR_APIKEY&domain={domain}",
    "Anubis": "https://jldc.me/anubis/subdomains/{domain}",
    "CertSpotter": "https://certspotter.com/api/v1/issuances?domain={domain}&include_subdomains=true&expand=dns_names",
}


class SubScanXTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.subdomains = set()
        self.wildcard_ip = None
        self.output_data = {"subdomains": [], "dns_records": {}, "zone_transfer": False}

    def _get_meta(self) -> ToolMeta:
        return ToolMeta(
            name="SubScanX",
            description="Comprehensive subdomain enumeration tool",
            command="subscanx",
            category=ToolCategory.RECON,
            version="2.0.0",
            author="PenTrex Team",
            env=EnvironmentMode.RECONNAISSANCE,
        )

    def execute(self, args: List[str]) -> ToolResult:
        if "-h" in args or "--help" in args:
            import argparse
            p = argparse.ArgumentParser(prog="subscanx", description="SubScanX - Subdomain Enumeration", add_help=False)
            p.add_argument("-d", "--domain", help="Domain to scan")
            p.add_argument("--brute", action="store_true", help="Enable brute force")
            p.add_argument("--wordlist", default="small.txt", help="Custom wordlist")
            p.add_argument("--resolve", action="store_true", help="Resolve DNS records")
            p.add_argument("--recursive", action="store_true", help="Recursive scanning")
            p.add_argument("--takeover", action="store_true", help="Check takeover")
            p.add_argument("--dns", help="Custom DNS resolver")
            p.add_argument("--threads", type=int, default=20, help="Thread count")
            p.add_argument("--timeout", type=int, default=3, help="Request timeout")
            p.add_argument("--output", help="Output file name")
            p.print_help()
            return ToolResult(success=True, message="")

        import argparse

        class _Parser(argparse.ArgumentParser):
            def exit(self, status=0, message=None):
                raise RuntimeError("exit")

        parser = _Parser(prog="subscanx", description="", add_help=False)
        parser.add_argument("-d", "--domain", required=True)
        parser.add_argument("--brute", action="store_true")
        parser.add_argument("--wordlist", default="small.txt")
        parser.add_argument("--resolve", action="store_true")
        parser.add_argument("--recursive", action="store_true")
        parser.add_argument("--takeover", action="store_true")
        parser.add_argument("--dns")
        parser.add_argument("--threads", type=int, default=20)
        parser.add_argument("--timeout", type=int, default=3)
        parser.add_argument("--output")

        try:
            parsed = parser.parse_args(args)
        except RuntimeError:
            return ToolResult(success=False, message="")

        start_time = time.time()
        domain = parsed.domain

        console.print(f"[+] Validating domain: {domain}")
        if not self._is_valid_domain(domain):
            return ToolResult(success=False, message=f"Invalid or unreachable domain: {domain}")

        console.print(figlet_format("\nSubScanX"))

        if self._is_wildcard(domain):
            console.print("[!] Wildcard domain detected")

        self._passive_enum(domain)

        if parsed.brute:
            wordlist_path = self._resolve_wordlist(parsed.wordlist)
            if wordlist_path:
                self._brute_force(domain, wordlist_path, parsed.threads)

        if parsed.recursive:
            for sub in list(self.subdomains):
                ext = tldextract.extract(sub)
                if ext.domain == domain and ext.subdomain:
                    self._brute_force(f"{ext.subdomain}.{domain}", self._resolve_wordlist(parsed.wordlist) or "", parsed.threads)

        if parsed.resolve:
            console.print("[*] Resolving DNS records...")
            for sub in self.subdomains:
                self.output_data["dns_records"][sub] = self._resolve_dns(sub, parsed.dns)

        self._check_zone_transfer(domain)

        if parsed.takeover:
            console.print("[*] Checking for Subdomain Takeover...")
            for sub in self.subdomains:
                self._check_takeover(sub)

        table = Table(title="Discovered Subdomains", box=box.ROUNDED, show_lines=True)
        table.add_column("Subdomain", style="cyan")
        for sub in sorted(self.subdomains):
            table.add_row(sub)
        console.print(table)

        if parsed.output:
            self._export_results(parsed.output)

        elapsed = time.time() - start_time
        console.print(f"\n[+] Scan completed in {elapsed:.2f}s")
        console.print(f"[+] Total Subdomains Found: {len(self.subdomains)}")
        return ToolResult(success=True, message=f"Found {len(self.subdomains)} subdomains")

    def _is_valid_domain(self, domain: str, custom_dns: Optional[str] = None) -> bool:
        resolver = dns.resolver.Resolver()
        if custom_dns:
            resolver.nameservers = [custom_dns]
        try:
            resolver.resolve(domain, "A")
            return True
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.Timeout):
            try:
                resolver.resolve(domain, "CNAME")
                return True
            except Exception:
                return False

    def _is_wildcard(self, domain: str) -> bool:
        try:
            answers = dns.resolver.resolve(f"unlikely-subdomain-{int(time.time())}.{domain}", "A")
            self.wildcard_ip = answers[0].address
            return True
        except Exception:
            return False

    def _passive_enum(self, domain: str):
        console.print("[*] Starting Passive Enumeration...")
        for name, url in API_SOURCES.items():
            try:
                resp = requests.get(url.replace("{domain}", domain), timeout=5)
                if resp.status_code == 200:
                    self._extract_subdomains(resp.text, domain)
            except Exception:
                pass

    def _extract_subdomains(self, text: str, domain: str):
        matches = re.findall(r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+" + re.escape(domain), text)
        for sub in set(matches):
            if "*" not in sub and sub != domain:
                self.subdomains.add(sub)

    def _resolve_wordlist(self, name: str) -> Optional[str]:
        for path in [name, os.path.join(WORDLISTS_DIR, name), os.path.join(WORDLISTS_DIR, f"{name}.txt")]:
            if os.path.exists(path):
                return path
        return None

    def _brute_force(self, domain: str, wordlist: str, threads: int):
        if not os.path.exists(wordlist):
            console.print("[!] Wordlist not found!")
            return
        console.print(f"[*] Brute-forcing subdomains using {wordlist}")
        with open(wordlist) as f:
            words = [line.strip() for line in f.readlines()]

        def check_sub(sub: str):
            subdomain = f"{sub}.{domain}"
            try:
                ip = socket.gethostbyname(subdomain)
                if self.wildcard_ip and ip == self.wildcard_ip:
                    return
                self.subdomains.add(subdomain)
            except socket.gaierror:
                pass

        with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
            executor.map(check_sub, words)

    def _resolve_dns(self, subdomain: str, custom_dns: Optional[str] = None) -> dict:
        resolver = dns.resolver.Resolver()
        if custom_dns:
            resolver.nameservers = [custom_dns]
        records = {}
        for rtype in ["A", "AAAA", "CNAME", "MX", "TXT"]:
            try:
                answers = resolver.resolve(subdomain, rtype)
                records[rtype] = [str(rdata) for rdata in answers]
            except Exception:
                continue
        return records

    def _check_zone_transfer(self, domain: str):
        try:
            ns_records = dns.resolver.resolve(domain, "NS")
            for ns in ns_records:
                ns_ip = socket.gethostbyname(str(ns))
                zone = dns.zone.from_xfr(dns.query.xfr(ns_ip, domain))
                if zone:
                    self.output_data["zone_transfer"] = True
                    console.print(f"[+] Zone transfer successful via {ns}")
        except Exception:
            pass

    def _check_takeover(self, subdomain: str):
        services = {
            "github.io": "Repository not found",
            "herokuapp.com": "Heroku | Error 404",
            "s3.amazonaws.com": "NoSuchBucket",
        }
        try:
            resp = requests.get(f"https://{subdomain}", timeout=5)
            for service, keyword in services.items():
                if service in resp.text or keyword in resp.text:
                    console.print(f"[+] Possible Takeover: {subdomain} ({service})")
        except Exception:
            pass

    def _export_results(self, output_file: str):
        base = output_file or "results"
        with lock:
            with open(f"{base}.txt", "w") as f:
                f.write("\n".join(self.subdomains))
            with open(f"{base}.json", "w") as f:
                json.dump({"subdomains": list(self.subdomains)}, f, indent=2)
            with open(f"{base}.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Subdomain"])
                for s in self.subdomains:
                    writer.writerow([s])
        console.print(f"[+] Results saved to {base}.{{txt,json,csv}}")

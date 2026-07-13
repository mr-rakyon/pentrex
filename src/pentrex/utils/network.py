import socket
import platform
import subprocess
from typing import Dict, List, Optional

import requests
import psutil

from pentrex.config.settings import DEFAULT_TIMEOUT


class NetworkUtils:
    @staticmethod
    def get_internal_ip() -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "Unavailable"

    @staticmethod
    def get_external_ip_info() -> Optional[Dict[str, str]]:
        try:
            response = requests.get("http://ip-api.com/json/", timeout=DEFAULT_TIMEOUT)
            data = response.json()
            if data.get("status") == "success":
                return {
                    "ip": data.get("query", "Unavailable"),
                    "isp": data.get("isp", "Unavailable"),
                    "org": data.get("org", "Unavailable"),
                    "city": data.get("city", "Unavailable"),
                    "region": data.get("regionName", "Unavailable"),
                    "country": data.get("country", "Unavailable"),
                    "timezone": data.get("timezone", "Unavailable"),
                }
            return None
        except Exception:
            return None

    @staticmethod
    def get_network_name() -> str:
        system = platform.system()
        try:
            if system == "Windows":
                output = subprocess.check_output(
                    "netsh wlan show interfaces", shell=True, encoding="utf-8", errors="ignore"
                )
                for line in output.splitlines():
                    if "SSID" in line and "BSSID" not in line:
                        return line.split(":", 1)[1].strip() or "Unavailable"
            elif system == "Linux":
                output = subprocess.check_output(
                    "nmcli -t -f active,ssid dev wifi", shell=True, encoding="utf-8", errors="ignore"
                )
                for line in output.splitlines():
                    if line.startswith("yes:"):
                        return line.split(":", 1)[1] or "Unavailable"
            elif system == "Darwin":
                output = subprocess.check_output(
                    "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -I",
                    shell=True, encoding="utf-8", errors="ignore",
                )
                for line in output.splitlines():
                    if " SSID:" in line:
                        return line.split(":", 1)[1].strip() or "Unavailable"
            return "Unsupported OS"
        except Exception:
            return "Unavailable"

    @staticmethod
    def get_network_interfaces() -> List[Dict[str, str]]:
        interfaces = []
        for name, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    interfaces.append({"name": name, "ip": addr.address, "netmask": addr.netmask})
        return interfaces

    @staticmethod
    def resolve_hostname(hostname: str) -> Optional[str]:
        try:
            return socket.gethostbyname(hostname)
        except socket.gaierror:
            return None

    @staticmethod
    def ping(host: str, count: int = 1) -> bool:
        system = platform.system()
        try:
            if system == "Windows":
                cmd = ["ping", "-n", str(count), "-w", "1000", host]
                return subprocess.run(cmd, capture_output=True, timeout=10).returncode == 0
            else:
                cmd = ["ping", "-c", str(count), "-W", "1", host]
                return subprocess.run(cmd, capture_output=True, timeout=10).returncode == 0
        except Exception:
            return False

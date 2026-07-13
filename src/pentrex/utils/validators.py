import re
import socket


class Validators:
    @staticmethod
    def is_valid_ip(ip: str) -> bool:
        pattern = r"^(\d{1,3}\.){3}\d{1,3}$"
        if not re.match(pattern, ip):
            return False
        return all(0 <= int(octet) <= 255 for octet in ip.split("."))

    @staticmethod
    def is_valid_domain(domain: str) -> bool:
        pattern = r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
        return bool(re.match(pattern, domain))

    @staticmethod
    def is_valid_port(port: int) -> bool:
        return 1 <= port <= 65535

    @staticmethod
    def is_valid_hostname(hostname: str) -> bool:
        try:
            socket.gethostbyname(hostname)
            return True
        except socket.gaierror:
            return False

    @staticmethod
    def is_valid_url(url: str) -> bool:
        pattern = r"^https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+"
        return bool(re.match(pattern, url))

    @staticmethod
    def is_valid_email(email: str) -> bool:
        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        return bool(re.match(pattern, email))

    @staticmethod
    def is_valid_mac(mac: str) -> bool:
        pattern = r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$"
        return bool(re.match(pattern, mac))

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        return re.sub(r'[<>:"/\\|?*]', "_", filename)

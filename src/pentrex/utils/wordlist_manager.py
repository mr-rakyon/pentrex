import os
from typing import List, Optional

from pentrex.config.settings import WORDLISTS_DIR


class WordlistManager:
    def __init__(self, wordlists_dir: str = WORDLISTS_DIR):
        self.wordlists_dir = wordlists_dir
        self._ensure_defaults()

    def _ensure_defaults(self):
        os.makedirs(self.wordlists_dir, exist_ok=True)
        defaults = {
            "small.txt": ["admin", "test", "dev", "stage", "prod", "api", "www", "mail"],
            "common_subdomains.txt": ["www", "mail", "ftp", "webmail", "admin", "blog", "shop", "api"],
            "common_ports.txt": ["21", "22", "23", "25", "53", "80", "110", "143", "443", "445", "3389", "8080"],
        }
        for filename, words in defaults.items():
            fpath = os.path.join(self.wordlists_dir, filename)
            if not os.path.exists(fpath):
                with open(fpath, "w") as f:
                    f.write("\n".join(words))

    def list_wordlists(self) -> List[str]:
        if not os.path.exists(self.wordlists_dir):
            return []
        return sorted([f for f in os.listdir(self.wordlists_dir) if os.path.isfile(os.path.join(self.wordlists_dir, f))])

    def get_path(self, name: str) -> Optional[str]:
        fpath = os.path.join(self.wordlists_dir, name)
        if os.path.exists(fpath):
            return fpath
        if not name.endswith(".txt"):
            fpath = os.path.join(self.wordlists_dir, f"{name}.txt")
            if os.path.exists(fpath):
                return fpath
        return None

    def read_wordlist(self, name: str) -> List[str]:
        fpath = self.get_path(name)
        if not fpath:
            return []
        with open(fpath, errors="ignore") as f:
            return [line.strip() for line in f if line.strip()]

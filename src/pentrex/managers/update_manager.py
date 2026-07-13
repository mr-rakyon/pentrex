import threading
import logging
import tempfile
import os
import subprocess
import sys
from typing import Optional

import requests
from packaging import version as version_parse

from pentrex.config.settings import VERSION, UPDATE_URL, DEFAULT_TIMEOUT
from pentrex.ui.console import console

logger = logging.getLogger("PenTrex")


class UpdateManager:
    def __init__(self):
        self.latest_version: Optional[str] = None
        self.update_available: bool = False
        self._release_data: Optional[dict] = None

    def _fetch_latest(self) -> Optional[dict]:
        try:
            resp = requests.get(UPDATE_URL, timeout=DEFAULT_TIMEOUT)
            if resp.status_code != 200:
                return None
            releases = resp.json()
            if not isinstance(releases, list):
                return None
            published = [
                r for r in releases
                if r.get("tag_name") and not r.get("draft")
            ]
            if not published:
                return None
            def _ver(r):
                try:
                    return version_parse.parse(r["tag_name"].lstrip("v"))
                except Exception:
                    return version_parse.parse("0")
            published.sort(key=_ver, reverse=True)
            return published[0]
        except requests.RequestException:
            return None
        except Exception as e:
            logger.debug(f"Update fetch failed: {e}")
            return None

    def check(self, background: bool = True):
        def _check():
            data = self._fetch_latest()
            if data is None:
                if not background:
                    console.print("[yellow]No published releases found on GitHub.[/]")
                return

            latest_ver = data.get("tag_name", "").lstrip("v")
            if not latest_ver:
                return

            current = version_parse.parse(VERSION)
            latest = version_parse.parse(latest_ver)

            if latest > current:
                self.latest_version = latest_ver
                self.update_available = True
                self._release_data = data
                body = data.get("body", "").strip()
                console.print(
                    f"\n[yellow]Update available![/] Current: [info]{VERSION}[/] "
                    f"Latest: [success]{latest_ver}[/]"
                )
                if body:
                    for line in body.splitlines()[:8]:
                        console.print(f"  [dim]{line}[/]")
            else:
                if not background:
                    console.print(f"[green]You're up to date![/] Version: [info]{VERSION}[/]")

        if background:
            threading.Thread(target=_check, daemon=True).start()
        else:
            _check()

    def install(self) -> bool:
        data = self._release_data
        if not data:
            data = self._fetch_latest()
        if not data:
            console.print("[red]Could not fetch release info from GitHub.[/]")
            return False

        latest_ver = data.get("tag_name", "").lstrip("v")
        if not latest_ver:
            console.print("[red]Invalid release data.[/]")
            return False

        if version_parse.parse(latest_ver) <= version_parse.parse(VERSION):
            console.print(f"[green]Already up to date. Version: {VERSION}[/]")
            return False

        zipball_url = data.get("zipball_url")
        if not zipball_url:
            console.print("[red]No downloadable archive in this release.[/]")
            return False

        try:
            r = requests.get(zipball_url, timeout=30)
            r.raise_for_status()
            tmp = tempfile.mktemp(suffix=".zip")
            with open(tmp, "wb") as f:
                f.write(r.content)
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--upgrade", tmp],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            os.remove(tmp)
            console.print(f"[green]Updated to v{latest_ver}! Restart to apply.[/]")
            return True
        except Exception as e:
            console.print(f"[red]Installation failed: {e}[/]")
            return False

import threading
import logging
import re
import tempfile
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Optional

import requests
from packaging import version as version_parse
from rich.progress import (
    Progress, BarColumn, DownloadColumn,
    TransferSpeedColumn, TextColumn, TimeRemainingColumn,
)

from pentrex.config.settings import VERSION, UPDATE_URL, DEFAULT_TIMEOUT, BASE_DIR, SRC_DIR
from pentrex.ui.console import console

logger = logging.getLogger("PenTrex")


def _download_zip(url: str) -> str:
    """Download a file with progress bar, return path to temp zip."""
    tmp_zip = tempfile.mktemp(suffix=".zip")
    resp = requests.get(url, stream=True, timeout=30)
    resp.raise_for_status()
    total = int(resp.headers.get("content-length", 0))
    progress_cols = [
        TextColumn("[cyan]Downloading..."),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
    ]
    with Progress(*progress_cols, console=console) as prog:
        task = prog.add_task("", total=total)
        with open(tmp_zip, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                prog.update(task, advance=len(chunk))
    return tmp_zip


def _copy_tree(src: Path, dst: Path) -> None:
    """Copy directory tree, overwriting existing files."""
    skip = {"venv", ".venv", "__pycache__", ".git", ".egg-info", "node_modules"}
    for item in src.iterdir():
        if item.name in skip or item.suffix in (".pyc", ".pyo"):
            continue
        dest = dst / item.name
        if item.is_dir():
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(item, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(item, dest)


def _update_version_in_file(filepath: str, new_ver: str) -> None:
    """Update VERSION constant in a Python file."""
    with open(filepath, encoding="utf-8") as f:
        content = f.read()
    content = re.sub(
        r'^VERSION\s*=\s*["\']([^"\']+)["\']',
        f'VERSION = "{new_ver}"',
        content,
        count=1,
        flags=re.MULTILINE,
    )
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)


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

        tmp_dir = None
        try:
            tmp_zip = _download_zip(zipball_url)

            with console.status("[yellow]Extracting..."):
                tmp_dir = tempfile.mkdtemp()
                with zipfile.ZipFile(tmp_zip) as z:
                    z.extractall(tmp_dir)
                os.remove(tmp_zip)
                inner = list(Path(tmp_dir).iterdir())[0]

            with console.status("[yellow]Installing update..."):
                _copy_tree(inner, Path(BASE_DIR))

            settings_path = os.path.join(SRC_DIR, "pentrex", "config", "settings.py")
            _update_version_in_file(settings_path, latest_ver)

            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-e", ".", "--no-deps"],
                cwd=BASE_DIR, capture_output=True,
            )
            if proc.returncode != 0:
                console.print(f"[green]Updated to v{latest_ver}! Restart to apply.[/]")
                console.print("[yellow]Run after close: pip install -e . --no-deps[/]")
            else:
                console.print(f"[green]Updated to v{latest_ver}! Restart to apply.[/]")

            return True
        except Exception as e:
            console.print(f"[red]Update failed: {e}[/]")
            return False
        finally:
            if tmp_dir and os.path.isdir(tmp_dir):
                shutil.rmtree(tmp_dir, ignore_errors=True)

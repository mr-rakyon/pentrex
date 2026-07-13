import threading
import logging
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

    def check(self, background: bool = True):
        def _check():
            try:
                response = requests.get(UPDATE_URL, timeout=DEFAULT_TIMEOUT)
                if response.status_code == 200:
                    latest = response.json()
                    latest_ver = latest.get("tag_name", "").lstrip("v")
                    if version_parse.parse(latest_ver) > version_parse.parse(VERSION):
                        self.latest_version = latest_ver
                        self.update_available = True
                        console.print(
                            f"\n[yellow]Update available![/] Current: [info]{VERSION}[/] "
                            f"Latest: [success]{latest_ver}[/]"
                        )
            except Exception as e:
                logger.debug(f"Update check failed: {e}")

        if background:
            threading.Thread(target=_check, daemon=True).start()
        else:
            _check()

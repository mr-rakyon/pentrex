import os
from typing import Union

VERSION = "5.3"
MIN_PYTHON_VERSION = (3, 10)
DEFAULT_TIMEOUT = 5
MAX_THREADS = 15
MAX_HISTORY = 1000
UPDATE_URL = "https://api.github.com/repos/mr-rakyon/pentrex/releases/latest"

_SETTINGS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.normpath(os.path.join(_SETTINGS_DIR, "..", "..", ".."))
SRC_DIR = os.path.normpath(os.path.join(_SETTINGS_DIR, "..", ".."))
PENTREX_DIR = os.path.normpath(os.path.join(_SETTINGS_DIR, ".."))

CONFIG_DIR = os.path.expanduser("~/.pentrex")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.ini")
HISTORY_FILE = os.path.join(CONFIG_DIR, "history")
LOG_FILE = os.path.join(CONFIG_DIR, "pentrex.log")
PLUGINS_DIR = os.path.join(CONFIG_DIR, "plugins")
CACHE_DIR = os.path.join(CONFIG_DIR, "cache")

DATA_DIR = os.path.join(BASE_DIR, "data")
TOOLS_DIR = os.path.join(BASE_DIR, "tools")
WORDLISTS_DIR = os.path.join(BASE_DIR, "wordlists")
MODULES_DIR = os.path.join(BASE_DIR, "Modules")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

REQUIRED_DIRS = [CONFIG_DIR, CACHE_DIR, PLUGINS_DIR, DATA_DIR, WORDLISTS_DIR, REPORTS_DIR]

PathLike = Union[str, os.PathLike]


def ensure_dirs() -> None:
    for d in REQUIRED_DIRS:
        os.makedirs(d, exist_ok=True)


def setup_logging() -> None:
    import logging as _logging
    _logging.basicConfig(
        level=_logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            _logging.FileHandler(LOG_FILE),
            _logging.StreamHandler(),
        ],
    )
    _logging.getLogger("PenTrex").setLevel(_logging.INFO)

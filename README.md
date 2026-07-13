# PenTrex_1TX Framework

> Modular penetration testing framework — Cross-platform CLI for DNS recon, subdomain enumeration, port scanning, and LAN discovery

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20|%20Linux%20|%20macOS-lightgrey)](#)

---

## Overview

PenTrex is a modular penetration testing framework built for professionals and researchers. It provides a unified CLI environment with tools for reconnaissance and network scanning — all organized into clean module interfaces.

**Cross-platform:** Works on Windows, Linux, and macOS. No platform-specific tools are currently bundled.

## Architecture

```
src/pentrex/
├── __init__.py
├── __main__.py          # Entry point (setup I/O + CLI loop)
├── config/
│   ├── settings.py      # Constants, paths, ensure_dirs(), setup_logging()
│   ├── config_manager.py
├── core/
│   ├── framework.py     # CLI loop, command dispatch
│   ├── environment.py   # 3 environments (reconnaissance, source_review, plugins)
│   ├── tool_executor.py # Unified tool execution
├── managers/
│   ├── history_manager.py  # CommandHistory (JSON-backed)
│   ├── module_manager.py
│   ├── plugin_manager.py
│   ├── report_manager.py
│   ├── session_manager.py
│   ├── task_manager.py
│   ├── tool_manager.py
│   ├── update_manager.py
│   └── watchdog_manager.py
├── models/
│   ├── enums.py         # ToolCategory, EnvironmentMode, CommandStatus
│   └── types.py
├── tools/
│   ├── base.py          # BaseTool + ToolResult + ToolMeta
│   ├── dnsreconx/       # DNS Enumeration
│   ├── subscanx/        # Subdomain Discovery
│   ├── phantomscan/     # Port Scanning
│   ├── ipradar/         # LAN Device Discovery
├── utils/
│   ├── network.py
│   ├── validators.py
│   ├── vendor_db.py
│   └── helpers.py
├── ui/                  # CLI components (prompts, themes, widgets)
└── plugins/             # Plugin loading infrastructure
```

## Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Git

### Linux / macOS

```bash
# Clone the repository
git clone https://github.com/mr-rakyon/pentrex.git
cd pentrex

# (Recommended) Create a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install the package
pip install -e .
```

### Windows

```powershell
# Clone the repository
git clone https://github.com/mr-rakyon/pentrex.git
cd pentrex

# (Recommended) Create a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install the package
pip install -e .
```

### With development dependencies

```bash
pip install -e .[dev]     # Testing (pytest, ruff)
```

## Usage

```bash
# Start the interactive CLI
pentrex

# Or via Python module
python -m pentrex
```

### Quick Start

Once inside the CLI, try these commands:

| Command            | Description                              |
|--------------------|------------------------------------------|
| `help`             | Show full command reference              |
| `explan`           | Explain any command or tool in detail    |
| `tools`            | List available tools                     |
| `env <name>`       | Enter an environment                     |
| `myip`             | Show network information                 |
| `about`            | Show framework information               |
| `config list`      | View current configuration               |
| `cls`              | Clear the screen                         |
| `exit` / `quit`    | Exit the program                         |

### Tools (run directly or inside `env reconnaissance`)

| Tool          | Command       | Description                          |
|---------------|---------------|--------------------------------------|
| DNSReconX     | `dnsreconx`   | DNS enumeration & record query       |
| SubScanX      | `subscanx`    | Subdomain enumeration                |
| PhantomScan   | `phantomscan` | Stealth port scanning                |
| IPRadar       | `ipradar`     | LAN network device discovery         |

Use `explan <tool>` for full details or `<tool> -h` for CLI options.

### Tab Completion

The CLI supports intelligent tab completion:
- Type `config ` + Tab → shows subcommands (`list`, `get`, `set`)
- Type `plugins install ` + Tab → shows inline hint `<path/url>`
- Type partial command + Tab → auto-completes

## Cross-Platform Notes

| Feature            | Linux | Windows | macOS |
|--------------------|-------|---------|-------|
| All current tools  | ✅    | ✅      | ✅    |
| Tab completion     | ✅    | ✅      | ✅    |
| CLI colors         | ✅    | ✅      | ✅    |
| IPRadar (ping scan)| ✅    | ✅      | ✅    |

All tools are platform-independent. No administrator/root privileges are required for basic operation.

## Development

```bash
pip install -e .[dev]

# Run tests
pytest

# With coverage
pytest --cov=pentrex

# Lint
ruff check src/

# Type check
mypy src/
```

## Design Principles

- **Dependency Injection** — All managers injectable via `PenTrex(managers=...)` for testability
- **No I/O on import** — `os.makedirs()` and `logging.basicConfig()` only called at entry point
- **JSON over Pickle** — All serialization uses JSON (safe, readable, diffable)
- **Unified tool execution** — `ToolExecutor` handles all tool execution via a single interface
- **Strategy Pattern** — Tools implement `BaseTool.execute()` for polymorphic dispatch

## License

MIT © Abdulrahman Mohammed

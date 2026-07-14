<div align="center">
  <img src="https://img.shields.io/badge/version-5.6.4-blue?style=for-the-badge" alt="Version 5.6.4"/>
  <img src="https://img.shields.io/badge/python-3.10%2B-brightgreen?style=for-the-badge" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/license-MIT-green?style=for-the-badge" alt="MIT License"/>
  <img src="https://img.shields.io/badge/platform-win%20%7C%20linux%20%7C%20macos-lightgrey?style=for-the-badge" alt="Cross-platform"/>
</div>

<h1 align="center">🕵️ PenTrex 1TX Framework</h1>
<p align="center"><strong>Modular Security Testing & Reconnaissance Platform</strong></p>

<p align="center">
  <b>DNS Enumeration · Subdomain Discovery · Port Scanning · IP Reconnaissance</b>
</p>

<p align="center">
  An interactive CLI framework for security researchers, penetration testers, and network administrators. Built with a modular architecture, rich terminal UI, and cross-platform support.
</p>

---

## ✨ Features

| Feature | Description |
|---|---|
| **4 Built-in Tools** | DNSReconX, SubScanX, PhantomScan, IPRadar |
| **Interactive Shell** | Tab completion, syntax highlighting, command history |
| **Modular Architecture** | Plugin system, environment management, DI-ready |
| **Cross-platform** | Windows, Linux, macOS — tested on all three |
| **Self-Updating** | Built-in `update` command fetches latest releases from GitHub |
| **3 Environments** | Reconnaissance, Source Review, Plugins |
| **Professional UI** | Rich-powered console with themes, colors, banners |
| **Config System** | INI-based persistent configuration with aliases |
| **Command History** | Search, clear, and persistent session history (JSON) |

---

## 🛠️ Tools

| Tool | Description | Type |
|---|---|---|
| **dnsreconx** | DNS enumeration & record discovery — A, AAAA, MX, NS, TXT, CNAME, SOA | Built-in |
| **subscanx** | Subdomain enumeration with wordlist-based brute force & API resolution | Built-in |
| **phantomscan** | Stealth port scanner with SYN/TCP modes, service detection, multi-threaded | Built-in |
| **ipradar** | IP geolocation, RDAP lookup, reverse DNS, WHOIS data enrichment | Built-in |
| **plugins** | Extend with custom Python modules via the plugin system | Extensible |

---

## 🚀 Quick Start

### Prerequisites
- Python **3.10** or higher
- `pip` (Python package installer)
- (Optional) `git` for version-based updates

### Installation

```bash
# Clone or download
git clone https://github.com/mr-rakyon/pentrex.git
cd pentrex

# Create virtual environment (recommended)
python -m venv venv

# Activate it
# Linux/macOS: source venv/bin/activate
# Windows:     venv\Scripts\activate

# Install
pip install -e .
```

### Launch

```bash
pentrex
```

Or directly:

```bash
python -m pentrex
```

### First Commands

```text
┌──(PenTrex_1TX)-[reconnaissance]
└─>>> help                # Show available commands
└─>>> about               # System info & statistics
└─>>> tools               # List installed tools
└─>>> environ             # View current environment
└─>>> set environ recon   # Switch environment
└─>>> update              # Check for updates
└─>>> cls                 # Clear screen
└─>>> exit                # Quit
```

### Running a Tool

```text
┌──(PenTrex_1TX)-[reconnaissance]
└─>>> dnsreconx example.com

┌──(PenTrex_1TX)-[reconnaissance]
└─>>> subscanx example.com -w wordlists/subdomains.txt

┌──(PenTrex_1TX)-[reconnaissance]
└─>>> ipradar 8.8.8.8

┌──(PenTrex_1TX)-[reconnaissance]
└─>>> phantomscan 192.168.1.1 -p 1-1000
```

---

## 🏗️ Architecture

```
pentrex/
├── src/pentrex/          # Main package
│   ├── __main__.py       # Entry point
│   ├── cli/              # Prompt toolkit shell, completer, theme
│   ├── config/           # Settings, constants, paths
│   ├── core/             # Framework, environment, tool executor
│   ├── managers/         # Update, history, config, plugin managers
│   ├── models/           # Enums, data classes
│   ├── tools/            # Tool implementations (4 scanners)
│   ├── ui/               # Banners, console, Rich UI helpers
│   └── utils/            # Validators, helpers, vendor DB
├── tests/                # pytest test suite
├── wordlists/            # Port & subdomain wordlists
├── data/                 # Runtime data directory
└── pyproject.toml        # Project metadata & dependencies
```

### Environments

| Environment | Purpose |
|---|---|
| `reconnaissance` | Information gathering, DNS, subdomains, ports, IP (4 tools available) |
| `source_review` | Code analysis & review tools (extensible) |
| `plugins` | Third-party plugin execution (extensible) |

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `rich` | Terminal UI (tables, panels, progress bars, themes) |
| `prompt-toolkit` | Interactive shell with auto-completion & history |
| `requests` | HTTP client for APIs & GitHub releases |
| `dnspython` | DNS queries & resolution |
| `pygments` | Syntax highlighting |
| `fuzzywuzzy` | Fuzzy command matching |
| `psutil` | System information (CPU, RAM, disk) |
| `pyfiglet` | ASCII banner generation |
| `packaging` | Version comparison |
| `colorama` | Cross-platform ANSI color support |

---

## 🔄 Updating

PenTrex includes a built-in update system that checks for new releases on GitHub:

```text
└─>>> update              # Check for updates
└─>>> update install      # Download & install latest version
```

The update system:
1. Fetches the latest release from `github.com/mr-rakyon/pentrex/releases`
2. Downloads the source archive with a progress bar
3. Extracts and installs it automatically
4. Refreshes package metadata (`pip install -e . --no-deps`)

---

## 🧪 Testing

```bash
# Install dev dependencies
pip install -e .

# Run all tests
python -m pytest

# Run with coverage
python -m pytest --cov=src/pentrex
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -am 'Add my feature'`
4. Push: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**Abdulrahman Mohammed** (mr-rakyon)

- GitHub: [@mr-rakyon](https://github.com/mr-rakyon)

---

<div align="center">
  <sub>Built with Python · Designed for Security Research</sub>
</div>

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pentrex.config.settings import ensure_dirs, setup_logging


def main():
    ensure_dirs()
    setup_logging()

    from pentrex.core.framework import PenTrex
    from pentrex.ui.console import console
    from pentrex.ui.progress import LoadingIndicator
    from pentrex.config.settings import TOOLS_DIR, WORDLISTS_DIR, MODULES_DIR, REPORTS_DIR

    try:
        with LoadingIndicator("Loading PenTrex_1TX Framework..."):
            pass
        for d in [TOOLS_DIR, WORDLISTS_DIR, MODULES_DIR, REPORTS_DIR]:
            os.makedirs(d, exist_ok=True)
        cli = PenTrex()
        cli.start()
    except KeyboardInterrupt:
        console.print("\n[yellow]Exiting...[/]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red]Fatal error: {e}[/]")
        import traceback
        console.print(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()

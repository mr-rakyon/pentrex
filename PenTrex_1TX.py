#!/usr/bin/env python3
"""
PenTrex_1TX Framework - Version 5.3
Ultimate Security Testing Platform

Legacy entry point. Use `python -m pentrex` instead.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

if __name__ == "__main__":
    from pentrex.__main__ import main
    main()

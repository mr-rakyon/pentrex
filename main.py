#!/usr/bin/env python3
"""
PenTrex_1TX Framework - Version 5.3
Ultimate Security Testing Platform

This is the legacy entry point.
For the new structure, run: python -m pentrex
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

if __name__ == "__main__":
    from pentrex.__main__ import main
    main()


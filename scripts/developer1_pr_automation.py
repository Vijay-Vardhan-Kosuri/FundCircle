#!/usr/bin/env python3
"""Developer 1 PR automation entrypoint for FundCircle (odd PRs 001-109)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pr_automation_core import run_cli

if __name__ == "__main__":
    raise SystemExit(run_cli(dev_num=1))

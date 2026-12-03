"""Thin runner so `python cli.py` works directly from a fresh git clone."""

import os
import sys

SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from web3_agent_skills.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())

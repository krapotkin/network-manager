"""Pytest configuration."""

import sys
from pathlib import Path

# Add project root to sys.path so `app` module is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

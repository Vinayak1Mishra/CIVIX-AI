"""
Runs the full automated test suite.

    python tests/backend/test_all_scenarios.py      (same as: python -m pytest)

The tests cover the 14 acceptance scenarios (submission, photo checks, duplicates, assignment,
cleaning, verification passed and failed, hotspots, forecast, routes, surge alerts, reopening,
deadlines and access control) and more. They use a temporary database, never your own.
"""
import sys
from pathlib import Path

import pytest

if __name__ == "__main__":
    sys.exit(pytest.main([str(Path(__file__).resolve().parents[1]), "-v"]))

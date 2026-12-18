"""Entry point for Vercel: runs the same FastAPI app as every other way of hosting the project."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]

from app.main import app  # noqa: E402,F401

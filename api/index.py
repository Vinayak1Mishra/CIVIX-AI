"""
Vercel entry point. Vercel runs the FastAPI application named `app` from this file as one serverless
function; vercel.json sends /api/*, /storage/*, /docs and /health to it. The website itself (the built
React app in frontend/dist) is served by Vercel's CDN.

Nothing here changes how the backend works: it is the same app that Render and Docker run.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# backend/ holds the `app` package; the project root holds ai_engine, optimization and chatbot
for folder in (ROOT / "backend", ROOT):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from app.main import app  # noqa: E402,F401  (Vercel looks for this name)

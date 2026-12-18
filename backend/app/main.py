import asyncio
import importlib.util
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

# Add project root to sys.path so ai_engine, optimization, and chatbot packages are discoverable
PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import config
from app.database.connection import engine
from app.middleware.logging import LoggingMiddleware
from app.startup import DEADLINE_CHECK_SECONDS, check_deadlines_if_due, ensure_ready
from app.websocket.manager import manager, websocket_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _warm_up_models():
    """Load the AI models in the background so the first photo is checked quickly."""
    from ai_engine.forecasting.predict import load_model
    from ai_engine.garbage_detection.inference import load_models
    load_models()
    load_model()


async def _background_jobs():
    try:
        await asyncio.to_thread(ensure_ready)
    except Exception:
        logger.exception("The database is not ready. The next request tries again.")
    try:
        await asyncio.to_thread(_warm_up_models)
    except Exception as e:
        logger.warning("AI warm-up failed: %s", e)
    while True:
        await asyncio.to_thread(check_deadlines_if_due)
        await asyncio.sleep(DEADLINE_CHECK_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if config.SECRET_KEY_IS_TEMPORARY:
        logger.warning("SECRET_KEY is not set. %s", "Everyone is signed out whenever the server restarts."
                       if config.IS_PRODUCTION else "Fine for local use; set it before going live.")
    manager.loop = asyncio.get_running_loop()
    # Vercel pauses the app between visits, so there the same work happens during requests
    jobs = None if config.ON_VERCEL else asyncio.create_task(_background_jobs())
    logger.info("CIVIX AI backend is running.")
    yield
    if jobs:
        jobs.cancel()


app = FastAPI(
    title="CIVIX AI API",
    description="AI-Powered Smart Garbage Complaint and Municipal Resolution System",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,  # login uses a token header, not cookies
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(LoggingMiddleware)


def _needs_database(path: str) -> bool:
    return path.startswith(("/api/", "/storage/")) and not path.startswith(("/api/demo/", "/api/ai/status"))


@app.middleware("http")
async def database_first(request, call_next):
    if _needs_database(request.url.path):
        if config.DATABASE_MISSING:
            return JSONResponse({"detail": "No database is connected yet. In Vercel open Storage, create a Neon Postgres "
                                           "database for this project, then redeploy."}, 503)
        try:
            await asyncio.to_thread(ensure_ready)
        except Exception:
            logger.exception("The database is not reachable")
            return JSONResponse({"detail": "The database cannot be reached right now. Please try again in a minute."}, 503)
        if config.ON_VERCEL:
            await asyncio.to_thread(check_deadlines_if_due)
    return await call_next(request)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.get("/storage/complaint_images/{path:path}", include_in_schema=False)
def uploaded_photo(path: str):
    from app.services.storage_service import PUBLIC_PREFIX, load_photo
    data = load_photo(f"{PUBLIC_PREFIX}/{path}")
    if not data:
        raise HTTPException(404, "Photo not found")
    # Only photos are ever stored, so the type follows from the first bytes
    kind = "image/png" if data[:4] == b"\x89PNG" else "image/webp" if data[8:12] == b"WEBP" else "image/jpeg"
    return Response(data, media_type=kind, headers={"Cache-Control": "public, max-age=31536000, immutable"})


# Import and include routers
from app.routes import auth, complaints, ai_routes, admin, worker, map_routes, analytics, route_opt, chatbot, notifications, demo

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(complaints.router, prefix="/api/complaints", tags=["Complaints"])
app.include_router(ai_routes.router, prefix="/api/ai", tags=["AI"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(worker.router, prefix="/api/worker", tags=["Worker"])
app.include_router(map_routes.router, prefix="/api/map", tags=["Map"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(route_opt.router, prefix="/api/routes", tags=["Routes"])
app.include_router(chatbot.router, prefix="/api/chatbot", tags=["Chatbot"])
app.include_router(demo.router, prefix="/api/demo", tags=["Public demo"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])

app.include_router(websocket_router, prefix="/ws", tags=["WebSocket"])


def get_runtime_ai_status():
    """
    What is really loaded right now. Returns (ai_mode, components) where ai_mode is:
      - 'real': every AI component is operational.
      - 'partial': some components are missing.
      - 'unavailable': none are.
    """
    import ai_engine.garbage_detection.inference as vision
    from ai_engine.forecasting.predict import load_model as load_forecast

    waste, coco, _ = vision.load_models()
    both = waste is not None and coco is not None
    vision_ok = waste is not None or coco is not None
    forecast, _ = load_forecast()
    has = lambda module: importlib.util.find_spec(module) is not None

    def part(ok, **info):
        return {"status": "operational" if ok else "unavailable", "mode": "real" if ok else "unavailable", **info}

    components = {
        "garbage_detection": part(both, model=vision._model_name if vision_ok else None,
                                  fine_tuned_classes=list(waste.names.values()) if waste else []),
        "cleanup_verification": part(vision_ok, method="Before/after YOLOv8 waste coverage comparison"),
        "forecasting": part(forecast is not None, model="XGBoost Regressor (15 lag & cyclical features)"),
        "hotspot_detection": part(True, algorithm="Haversine DBSCAN (eps=300m, 45 days)"),
        "route_optimization": part(True, solver="Google OR-Tools" if has("ortools") else "Iterated local search (2-opt, or-opt)"),
    }
    working = sum(c["mode"] == "real" for c in components.values())
    mode = "real" if working == len(components) else "partial" if working else "unavailable"
    return mode, components


@app.get("/health")
def health():
    """Light check used by the hosting platform."""
    return {"status": "healthy"}


@app.get("/api/ai/status")
def ai_status():
    """AI components status panel."""
    ai_mode, components = get_runtime_ai_status()
    return {"ai_mode": ai_mode, "components": components,
            "database": "PostgreSQL" if engine.dialect.name == "postgresql" else "SQLite"}


# ── Website ──
# When the frontend has been built (npm run build), this server also serves it, so the whole
# project runs as one service on one address.
if (config.FRONTEND_DIST / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=config.FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str):
        if path.split("/", 1)[0] in ("api", "ws", "storage"):
            raise HTTPException(404, "Not found")
        file = (config.FRONTEND_DIST / path).resolve()
        if path and file.is_relative_to(config.FRONTEND_DIST.resolve()) and file.is_file():
            return FileResponse(file)
        return FileResponse(config.FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache"})
else:
    @app.get("/")
    def root():
        return {"message": "CIVIX AI API", "version": app.version, "status": "operational", "docs": "/docs"}

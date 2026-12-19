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
from sqlalchemy import text

# Add project root to sys.path so ai_engine, optimization, and chatbot packages are discoverable
PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import config
from app.database.connection import Base, SessionLocal, engine
from app.middleware.logging import LoggingMiddleware
from app.websocket.manager import manager, websocket_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _warm_up_models():
    """Load the AI models in the background so the first photo is checked quickly."""
    from ai_engine.forecasting.predict import load_model
    from ai_engine.garbage_detection.inference import load_models
    load_models()
    load_model()


def _check_deadlines():
    from app.services.sla_service import check_overdue
    with SessionLocal() as db:
        check_overdue(db)


async def _background_jobs():
    await _prepare_quietly()  # the tables must exist before the first deadline check
    try:
        await asyncio.to_thread(_warm_up_models)
    except Exception as e:
        logger.warning("AI warm-up failed: %s", e)
    while True:
        try:
            await asyncio.to_thread(_check_deadlines)
        except Exception as e:
            logger.warning("Deadline check failed: %s", e)
        await asyncio.sleep(300)


_PREPARE_LOCK_ID = 727274  # any fixed number: "the database is being prepared" for Postgres
_prepared = False
_prepare_lock = None


def _prepare_database():
    """Creates the tables and, when the database is empty, the sample data."""
    lock = None
    if engine.dialect.name == "postgresql":
        # Several new server instances can start together (as on Vercel): one prepares, the others wait
        lock = engine.connect()
        lock.execute(text("SELECT pg_advisory_lock(:id)"), {"id": _PREPARE_LOCK_ID})
    try:
        Base.metadata.create_all(bind=engine)
        if config.SEED_DEMO_DATA:
            from app.seed import seed_if_empty
            seed_if_empty()
    finally:
        if lock is not None:
            try:
                lock.execute(text("SELECT pg_advisory_unlock(:id)"), {"id": _PREPARE_LOCK_ID})
            finally:
                lock.close()


async def ensure_ready():
    """Runs once per server instance. Called at start-up and again before the first request, so the
    site also works where start-up code is skipped or the database was not reachable at first."""
    global _prepared, _prepare_lock
    if _prepared:
        return
    if _prepare_lock is None:
        _prepare_lock = asyncio.Lock()
    async with _prepare_lock:
        if not _prepared:
            await asyncio.to_thread(_prepare_database)
            _prepared = True


async def _prepare_quietly():
    try:
        await ensure_ready()
    except Exception:
        # Do not stop the whole site: every request tries again and says what is wrong
        logger.exception("The database could not be prepared; will retry on the next request")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if config.IS_VERCEL:
        # The first start can take a while (it fills an empty database with sample data). Start-up must
        # stay quick there, so this runs alongside it; requests wait for it in database_ready below.
        preparing = asyncio.create_task(_prepare_quietly())
    else:
        await _prepare_quietly()
    if config.SECRET_KEY_IS_TEMPORARY:
        logger.warning("SECRET_KEY is not set. %s", "Everyone is signed out whenever the server restarts."
                       if config.IS_PRODUCTION else "Fine for local use; set it before going live.")
    if config.DATABASE_IS_TEMPORARY:
        logger.warning("DATABASE_URL is not set: using a temporary database that is erased when the "
                       "server restarts. Connect a Postgres database (see VERCEL_DEPLOY.md).")
    manager.loop = asyncio.get_running_loop()
    jobs = asyncio.create_task(_background_jobs())
    logger.info("CIVIX AI backend is ready.")
    yield
    jobs.cancel()
    if config.IS_VERCEL:
        preparing.cancel()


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


@app.middleware("http")
async def database_ready(request, call_next):
    if not _prepared and request.url.path != "/health":
        try:
            await ensure_ready()
        except Exception:
            logger.exception("The database is not reachable")
            return JSONResponse({"detail": "The database is not reachable right now. Please try again in a moment."},
                                status_code=503)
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
        "hotspot_detection": part(has("sklearn"), algorithm="Haversine DBSCAN (eps=300m, 45 days)"),
        "route_optimization": part(has("ortools"), solver="Google OR-Tools"),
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

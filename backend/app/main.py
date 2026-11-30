import sys
from pathlib import Path
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Add project root to sys.path so ai_engine, optimization, and chatbot packages are discoverable
PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.database.connection import engine, Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting CIVIX AI backend...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created/verified.")
    # Eagerly initialize runtime AI models
    try:
        from ai_engine.garbage_detection.inference import load_models
        load_models()
        logger.info("AI garbage detection dual-pipeline models initialized.")
    except Exception as e:
        logger.warning(f"AI model warmup warning: {e}")
    yield
    logger.info("Shutting down CIVIX AI backend.")


app = FastAPI(
    title="CIVIX AI API",
    description="AI-Powered Smart Garbage Complaint and Municipal Resolution System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploaded images
upload_dir = os.getenv("UPLOAD_DIR", "./storage/complaint_images")
os.makedirs(upload_dir, exist_ok=True)
os.makedirs("./storage", exist_ok=True)
app.mount("/storage", StaticFiles(directory="./storage"), name="storage")

# Import and include routers
from app.routes import auth, complaints, ai_routes, admin, worker, map_routes, analytics, route_opt, chatbot, notifications

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(complaints.router, prefix="/api/complaints", tags=["Complaints"])
app.include_router(ai_routes.router, prefix="/api/ai", tags=["AI"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(worker.router, prefix="/api/worker", tags=["Worker"])
app.include_router(map_routes.router, prefix="/api/map", tags=["Map"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(route_opt.router, prefix="/api/routes", tags=["Routes"])
app.include_router(chatbot.router, prefix="/api/chatbot", tags=["Chatbot"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])

# WebSocket
from app.websocket.manager import websocket_router
app.include_router(websocket_router, prefix="/ws", tags=["WebSocket"])


def get_runtime_ai_status():
    """
    Derives actual runtime AI model loading and operational health.
    Returns (ai_mode, components) where ai_mode is:
      - 'real': Required production models are loaded and operational.
      - 'partial': Some components operational, others missing.
      - 'demo': Simulated fallback.
    """
    components = {}

    # 1. Computer Vision / Dual-Pipeline YOLOv8 Garbage Detection
    try:
        from ai_engine.garbage_detection.inference import load_models, _model_name
        waste_m, coco_m, yolo_status = load_models()
        if waste_m is not None and coco_m is not None and yolo_status == "ready":
            components["garbage_detection"] = {
                "status": "operational",
                "mode": "real",
                "model": _model_name,
                "fine_tuned_classes": list(waste_m.names.values()) if hasattr(waste_m, "names") else []
            }
        elif waste_m is not None or coco_m is not None:
            components["garbage_detection"] = {
                "status": "partial",
                "mode": "partial",
                "model": _model_name
            }
        else:
            components["garbage_detection"] = {
                "status": "unavailable",
                "mode": "demo",
                "model": "simulated"
            }
    except Exception as e:
        components["garbage_detection"] = {"status": f"error: {e}", "mode": "demo"}

    # 2. Cleanup Verification
    try:
        components["cleanup_verification"] = {
            "status": "operational",
            "mode": "real" if components.get("garbage_detection", {}).get("mode") == "real" else "demo",
            "method": "Dual-Image YOLOv8 Differential Coverage"
        }
    except Exception as e:
        components["cleanup_verification"] = {"status": f"error: {e}", "mode": "demo"}

    # 3. 7-Day Demand Forecasting (XGBoost)
    try:
        from ai_engine.forecasting.predict import load_model as load_forecast_model
        fc_model, fc_enc = load_forecast_model()
        if fc_model is not None and fc_enc is not None:
            components["forecasting"] = {
                "status": "operational",
                "mode": "real",
                "model": "XGBoost Regressor (15 lag & cyclical features)"
            }
        else:
            components["forecasting"] = {"status": "unavailable", "mode": "demo"}
    except Exception as e:
        components["forecasting"] = {"status": f"error: {e}", "mode": "demo"}

    # 4. Geographic Hotspot Detection (DBSCAN)
    try:
        from sklearn.cluster import DBSCAN
        components["hotspot_detection"] = {
            "status": "operational",
            "mode": "real",
            "algorithm": "Haversine DBSCAN (BallTree, eps=200m)"
        }
    except Exception as e:
        components["hotspot_detection"] = {"status": f"error: {e}", "mode": "demo"}

    # 5. Route Optimization (OR-Tools VRP)
    try:
        from ortools.constraint_solver import routing_enums_pb2, pywrapcp
        components["route_optimization"] = {
            "status": "operational",
            "mode": "real",
            "solver": "Google OR-Tools Guided Local Search VRP"
        }
    except Exception as e:
        components["route_optimization"] = {"status": f"error: {e}", "mode": "demo"}

    # Evaluate overall mode
    real_count = sum(1 for c in components.values() if c.get("mode") == "real")
    total_count = len(components)

    if real_count == total_count:
        ai_mode = "real"
    elif real_count > 0:
        ai_mode = "partial"
    else:
        ai_mode = "demo"

    return ai_mode, components


@app.get("/")
async def root():
    return {"message": "CIVIX AI API", "version": "1.0.0", "status": "operational"}


@app.get("/health")
async def health():
    ai_mode, components = get_runtime_ai_status()
    return {
        "status": "healthy",
        "ai_mode": ai_mode,
        "models": {
            "garbage_detection": components.get("garbage_detection", {}).get("model", "unknown"),
            "forecasting": components.get("forecasting", {}).get("model", "unknown")
        }
    }


@app.get("/api/ai/status")
async def ai_status():
    """AI components status panel."""
    ai_mode, components = get_runtime_ai_status()
    return {
        "ai_mode": ai_mode,
        "components": components
    }

"""All settings in one place. Values come from environment variables or the .env file."""
import hashlib
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


def _flag(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


# Vercel sets VERCEL=1 on every deployment. There the code folder is read-only and every request may
# be served by a different short-lived instance, so the database must be Postgres (see VERCEL_DEPLOY.md).
IS_VERCEL = bool(os.getenv("VERCEL"))

ENVIRONMENT = os.getenv("ENVIRONMENT", "").strip().lower() or (
    "production" if IS_VERCEL else "development")
IS_PRODUCTION = ENVIRONMENT == "production"

# Vercel's Postgres/Neon integration names the address DATABASE_URL or POSTGRES_URL
DATABASE_URL = (os.getenv("DATABASE_URL", "").strip() or os.getenv("POSTGRES_URL", "").strip()
                or os.getenv("POSTGRES_PRISMA_URL", "").strip())
if not DATABASE_URL:
    # Without a database address the app still starts (so the site never shows a crash page), using a
    # temporary file: the only place a Vercel function may write. Data there is lost when it restarts.
    _sqlite_file = Path("/tmp/civix.db") if IS_VERCEL else BACKEND_DIR / "civix_dev.db"
    DATABASE_URL = f"sqlite:///{_sqlite_file.as_posix()}"
DATABASE_IS_TEMPORARY = IS_VERCEL and DATABASE_URL.startswith("sqlite")
if DATABASE_URL.startswith("postgres://"):  # form used by some hosts, not accepted by SQLAlchemy
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

_INSECURE_KEYS = {"", "civix-secret-key-change-in-production", "civix-dev-secret-key-change-in-production"}
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
SECRET_KEY_IS_TEMPORARY = SECRET_KEY in _INSECURE_KEYS
if SECRET_KEY_IS_TEMPORARY:
    # The old default key is public on GitHub: anyone could sign their own admin token with it.
    if IS_VERCEL and not DATABASE_URL.startswith("sqlite"):
        # Many instances serve one site, so a random key per instance would sign people out at random.
        # A key made from the private database address is the same everywhere and is not guessable.
        SECRET_KEY = hashlib.sha256(f"civix-login-key:{DATABASE_URL}".encode()).hexdigest()
        SECRET_KEY_IS_TEMPORARY = False  # stable; setting SECRET_KEY yourself is still better
    elif IS_PRODUCTION:
        SECRET_KEY = secrets.token_urlsafe(48)
    else:
        SECRET_KEY = "civix-dev-secret-key-change-in-production"
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

# Needed to self-register as a worker or admin. Empty = only an admin can create staff accounts.
STAFF_ACCESS_CODE = os.getenv("STAFF_ACCESS_CODE", "").strip()

CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

# Uploaded photos are stored here and served from /storage/complaint_images/...
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "").strip()
                  or ("/tmp/complaint_images" if IS_VERCEL else BACKEND_DIR / "storage" / "complaint_images"))
if not UPLOAD_DIR.is_absolute():
    UPLOAD_DIR = (BACKEND_DIR / UPLOAD_DIR).resolve()
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))

# Fills an empty database with clearly marked sample data on first start
# (On Vercel the sample data is on by default: the site is a portfolio demo with ready-made logins.)
SEED_DEMO_DATA = _flag("SEED_DEMO_DATA", default=IS_VERCEL or not IS_PRODUCTION)

FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", "").strip() or PROJECT_ROOT / "frontend" / "dist")

# Times are stored in UTC. Charts group them into days of the city's own clock (India: UTC+5:30).
CITY_UTC_OFFSET_MINUTES = int(os.getenv("CITY_UTC_OFFSET_MINUTES", "330"))

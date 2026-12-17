"""Checks, shrinks and stores uploaded photos."""
import io
import uuid

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

from app.config import MAX_UPLOAD_MB, UPLOAD_DIR
from app.database.connection import SessionLocal, engine
from app.models.models import StoredPhoto

PUBLIC_PREFIX = "/storage/complaint_images"
MAX_SIDE = 1600
Image.MAX_IMAGE_PIXELS = 80_000_000  # refuse decompression bombs


def read_photo(upload: UploadFile) -> bytes:
    """
    Returns a clean JPEG. Rejects files that are not real photos or are too large.
    Re-saving also removes hidden data such as the phone's GPS position.
    """
    data = upload.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"The photo is larger than {MAX_UPLOAD_MB} MB. Please choose a smaller one.")
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ("JPEG", "PNG", "WEBP", "MPO"):
            raise ValueError("format")
        img.draft("RGB", (MAX_SIDE, MAX_SIDE))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception:
        raise HTTPException(400, "This file is not a readable photo. Please upload a JPEG, PNG or WebP image.")
    if min(img.size) < 64:
        raise HTTPException(400, "The photo is too small. Please upload one at least 64 pixels wide.")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()


def _keep_in_database() -> bool:
    return engine.dialect.name == "postgresql"


def store_photo(jpeg: bytes, subfolder: str) -> str:
    """Saves the photo and returns the address the browser uses for it."""
    name = f"{subfolder}/{uuid.uuid4()}.jpg"
    if _keep_in_database():
        with SessionLocal() as db:
            db.add(StoredPhoto(path=name, data=jpeg))
            db.commit()
    else:
        (UPLOAD_DIR / subfolder).mkdir(parents=True, exist_ok=True)
        (UPLOAD_DIR / name).write_bytes(jpeg)
    return f"{PUBLIC_PREFIX}/{name}"


def load_photo(public_path: str) -> bytes:
    """Reads a stored photo back; empty bytes if it no longer exists."""
    if not public_path or not public_path.startswith(PUBLIC_PREFIX + "/"):
        return b""
    name = public_path[len(PUBLIC_PREFIX) + 1:]
    file = (UPLOAD_DIR / name).resolve()
    if file.is_relative_to(UPLOAD_DIR.resolve()) and file.is_file():
        return file.read_bytes()
    if _keep_in_database():
        with SessionLocal() as db:
            row = db.get(StoredPhoto, name)
            return row.data if row else b""
    return b""

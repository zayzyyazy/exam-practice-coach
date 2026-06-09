from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

UPLOAD_DIR = Path(__file__).resolve().parent / "data" / "uploads"


def ensure_upload_dir() -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR


def save_upload(upload: UploadFile) -> dict[str, str | int]:
    ensure_upload_dir()
    extension = Path(upload.filename or "").suffix.lower()
    safe_name = f"{uuid4().hex}{extension}"
    target = UPLOAD_DIR / safe_name
    with target.open("wb") as f:
        shutil.copyfileobj(upload.file, f)
    size = target.stat().st_size
    return {
        "stored_path": str(target),
        "stored_name": safe_name,
        "file_name": upload.filename or safe_name,
        "file_type": extension.lstrip(".") or "bin",
        "size_bytes": size,
    }

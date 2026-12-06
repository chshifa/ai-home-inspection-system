from __future__ import annotations
import uuid
from pathlib import Path
from app.core.config import settings
from app.utils.file_validation import sniff_image, safe_filename

def store_image(inspection_id: int, filename: str, data: bytes) -> dict:
    fmt, mime, ext, w, h = sniff_image(data)
    folder = settings.upload_dir / str(inspection_id)
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    (folder / stored_name).write_bytes(data)
    return {
        "stored_path": f"{inspection_id}/{stored_name}",
        "original_filename": safe_filename(filename),
        "mime_type": mime, "file_format": fmt, "file_size": len(data),
        "width": w, "height": h,
    }

def image_abs_path(stored_path: str) -> Path:
    # Prevent path traversal: stored_path is server-generated "<id>/<uuid>.<ext>"
    p = (settings.upload_dir / stored_path).resolve()
    root = settings.upload_dir.resolve()
    if root not in p.parents and p != root:
        raise ValueError("Invalid image path.")
    return p

def delete_inspection_files(inspection_id: int) -> None:
    folder = settings.upload_dir / str(inspection_id)
    if folder.exists():
        for f in folder.glob("*"):
            try: f.unlink()
            except OSError: pass
        try: folder.rmdir()
        except OSError: pass

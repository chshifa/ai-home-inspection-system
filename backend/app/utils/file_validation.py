from __future__ import annotations
import io
from PIL import Image, UnidentifiedImageError

ALLOWED = {"JPEG": ("image/jpeg", ".jpg"), "PNG": ("image/png", ".png"), "WEBP": ("image/webp", ".webp")}

def sniff_image(data: bytes) -> tuple[str, str, str, int | None, int | None]:
    """Return (format, mime, ext, width, height) validating by content, not extension."""
    if not data:
        raise ValueError("Empty file.")
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            fmt = (im.format or "").upper()
            if fmt not in ALLOWED:
                raise ValueError(f"Unsupported image format '{fmt}'. Use JPEG, PNG or WEBP.")
            mime, ext = ALLOWED[fmt]
            return fmt, mime, ext, im.width, im.height
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError) as e:
        raise ValueError("File is not a valid image or is corrupt.") from e

def safe_filename(name: str) -> str:
    base = name.replace("\\", "/").split("/")[-1].strip()
    return "".join(c if c.isalnum() or c in "._- " else "_" for c in base)[:200] or "image.jpg"

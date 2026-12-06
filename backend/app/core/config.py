from __future__ import annotations
import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
load_dotenv(BASE_DIR / ".env")

class Settings:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.database_url = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'inspection.db'}")
        self.cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "10"))
        self.upload_dir = BASE_DIR / "uploads"
        self.reference_dir = BASE_DIR / "reference_documents"
        self.report_dir = BASE_DIR / "generated_reports"
        for d in (self.upload_dir, self.reference_dir, self.report_dir):
            d.mkdir(parents=True, exist_ok=True)

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

settings = Settings()

from __future__ import annotations
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func

from app.core.config import settings
from app.database.base import Base
from app.database.connection import engine, SessionLocal
from app.database import connection as _conn  # noqa
import app.models.inspection  # noqa: F401  (register models)
from app.api.routes import inspections, references

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Auto-register a BCP-2021 PDF already present in reference_documents/ (not yet in DB)
    try:
        db = SessionLocal()
        try:
            from app.models.inspection import ReferenceDocument
            known = {d.file_path for d in db.query(ReferenceDocument).all()}
            for pdf in sorted(settings.reference_dir.glob("*.pdf")):
                if pdf.name not in known:
                    doc = ReferenceDocument(name=pdf.name, file_path=pdf.name, file_size=pdf.stat().st_size, status="pending")
                    db.add(doc); db.commit(); db.refresh(doc)
                    from app.api.routes.references import process_document
                    process_document(db, doc)
        finally:
            db.close()
    except Exception as e:
        print(f"[startup] Reference auto-process skipped: {e}")
    yield

app = FastAPI(title="AI Home Inspection & Property Assessment System", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(inspections.router)
app.include_router(references.router)

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "AI Home Inspection API"}

@app.get("/api/config/status")
def config_status():
    """Public-safe configuration status. Never exposes keys."""
    from app.models.inspection import ReferenceDocument, ReferenceChunk
    db = SessionLocal()
    try:
        docs = db.query(func.count(ReferenceDocument.id)).scalar() or 0
        ready = db.query(func.count(ReferenceDocument.id)).filter(ReferenceDocument.status == "ready").scalar() or 0
        chunks = db.query(func.count(ReferenceChunk.id)).scalar() or 0
    finally:
        db.close()
    return {
        "gemini_configured": settings.gemini_configured,
        "gemini_model": settings.gemini_model,
        "gemini_hint": None if settings.gemini_configured else "Set GEMINI_API_KEY in backend/.env (copy .env.example), then restart the backend. Get a key at https://aistudio.google.com/apikey",
        "reference_documents": int(docs), "references_ready": int(ready), "reference_chunks": int(chunks),
        "max_upload_mb": settings.max_upload_mb,
    }

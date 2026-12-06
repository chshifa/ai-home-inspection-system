from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.connection import get_db
from app.models.inspection import ReferenceDocument, ReferenceChunk
from app.schemas.inspection import ReferenceOut
from app.services.document_service import extract_chunks
from app.services.retrieval_service import Retriever

router = APIRouter(prefix="/api/references", tags=["references"])

def process_document(db: Session, doc: ReferenceDocument) -> ReferenceOut:
    doc.status = "processing"; db.commit()
    path = settings.reference_dir / doc.file_path
    try:
        if not path.exists(): raise FileNotFoundError("PDF file missing on server.")
        header = path.read_bytes()[:5]
        if not header.startswith(b"%PDF"):
            raise ValueError("Uploaded file is not a valid PDF (content check failed).")
        chunks = extract_chunks(path)
        if not chunks: raise ValueError("No extractable text found in PDF (scanned image PDFs need OCR, not supported in this version).")
        db.query(ReferenceChunk).filter(ReferenceChunk.document_id == doc.id).delete()
        for c in chunks:
            db.add(ReferenceChunk(document_id=doc.id, **c))
        doc.chunk_count = len(chunks); doc.status = "ready"; doc.error_message = None
    except Exception as e:
        doc.status = "failed"; doc.error_message = str(e)[:500]; doc.chunk_count = 0
    db.commit(); db.refresh(doc)
    return ReferenceOut.model_validate(doc)

@router.get("", response_model=list[ReferenceOut])
def list_refs(db: Session = Depends(get_db)):
    return [ReferenceOut.model_validate(d) for d in db.query(ReferenceDocument).order_by(ReferenceDocument.created_at.desc()).all()]

@router.post("/upload", response_model=ReferenceOut, status_code=201)
async def upload_ref(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(422, "Only PDF documents are accepted (content check failed).")
    if len(data) > 60 * 1024 * 1024:
        raise HTTPException(413, "Reference PDF exceeds the 60 MB limit.")
    settings.reference_dir.mkdir(parents=True, exist_ok=True)
    stored = f"{uuid.uuid4().hex}.pdf"
    (settings.reference_dir / stored).write_bytes(data)
    doc = ReferenceDocument(name=file.filename or "reference.pdf", file_path=stored, file_size=len(data), status="pending")
    db.add(doc); db.commit(); db.refresh(doc)
    return process_document(db, doc)

@router.post("/{doc_id}/process", response_model=ReferenceOut)
def reprocess(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(ReferenceDocument).filter(ReferenceDocument.id == doc_id).first()
    if not doc: raise HTTPException(404, "Reference document not found.")
    return process_document(db, doc)

@router.delete("/{doc_id}", status_code=204)
def delete_ref(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(ReferenceDocument).filter(ReferenceDocument.id == doc_id).first()
    if not doc: raise HTTPException(404, "Reference document not found.")
    p = settings.reference_dir / doc.file_path
    db.delete(doc); db.commit()
    if p.exists():
        try: p.unlink()
        except OSError: pass
    return None

@router.get("/search")
def search_refs(q: str = "", top_k: int = 5, db: Session = Depends(get_db)):
    if not q.strip(): raise HTTPException(422, "Provide a search query (?q=...).")
    results = Retriever(db).search(q, top_k=max(1, min(top_k, 10)))
    return {"query": q, "results": results,
            "note": "Retrieved passages only. A photograph cannot by itself confirm code compliance or non-compliance."}

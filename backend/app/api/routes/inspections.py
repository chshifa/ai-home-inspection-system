from __future__ import annotations
import json
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.database.connection import get_db
from app.models.inspection import Inspection, InspectionImage, ImageAnalysis, Issue, InspectionStatus, AnalysisStatus
from app.schemas.inspection import InspectionCreate, InspectionOut, InspectionSummary, AnalyzeResult, DashboardStats
from app.services.image_service import store_image, image_abs_path, delete_inspection_files
from app.services.assessment_service import analyse_inspection
from app.services.gemini_service import GeminiNotConfigured
from app.services.report_service import generate_report

router = APIRouter(prefix="/api/inspections", tags=["inspections"])

def _img_out(img: InspectionImage) -> dict:
    from app.schemas.inspection import ImageOut
    d = ImageOut.model_validate(img).model_dump()
    d["file_url"] = f"/api/inspections/{img.inspection_id}/images/{img.id}/file"
    return d

def _summary(db: Session, ins: Inspection) -> InspectionSummary:
    ic = db.query(func.count(Issue.id)).join(ImageAnalysis, Issue.analysis_id == ImageAnalysis.id).join(InspectionImage, ImageAnalysis.image_id == InspectionImage.id).filter(InspectionImage.inspection_id == ins.id).scalar() or 0
    ac = db.query(func.count(ImageAnalysis.id)).join(InspectionImage, ImageAnalysis.image_id == InspectionImage.id).filter(InspectionImage.inspection_id == ins.id, ImageAnalysis.status == AnalysisStatus.completed).scalar() or 0
    return InspectionSummary(id=ins.id, title=ins.title, property_type=ins.property_type, location=ins.location,
                             status=ins.status.value, created_at=ins.created_at, image_count=len(ins.images),
                             issue_count=int(ic), analyzed_count=int(ac),
                             cover_image_id=ins.images[0].id if ins.images else None)

@router.get("/stats", response_model=DashboardStats)
def stats(db: Session = Depends(get_db)):
    total = db.query(func.count(Inspection.id)).scalar() or 0
    def cnt(status): return int(db.query(func.count(Inspection.id)).filter(Inspection.status == status).scalar() or 0)
    photos = db.query(func.count(InspectionImage.id)).scalar() or 0
    issues = db.query(func.count(Issue.id)).scalar() or 0
    high = db.query(func.count(Issue.id)).filter(Issue.severity == "High").scalar() or 0
    from app.models.inspection import ReferenceDocument, ReferenceChunk
    refs = db.query(func.count(ReferenceDocument.id)).filter(ReferenceDocument.status == "ready").scalar() or 0
    chunks = db.query(func.count(ReferenceChunk.id)).scalar() or 0
    since = datetime.now(timezone.utc) - timedelta(days=13)
    rows = db.query(func.date(Inspection.created_at), func.count(Inspection.id)).filter(Inspection.created_at >= since).group_by(func.date(Inspection.created_at)).all()
    by_day = {str(d): int(c) for d, c in rows}
    activity = [{"date": (since + timedelta(days=i)).date().isoformat(), "count": by_day.get((since + timedelta(days=i)).date().isoformat(), 0)} for i in range(14)]
    recent = db.query(Inspection).order_by(Inspection.created_at.desc()).limit(6).all()
    return DashboardStats(total_inspections=int(total), completed=cnt(InspectionStatus.completed),
        partially_completed=cnt(InspectionStatus.partially_completed), failed=cnt(InspectionStatus.failed),
        total_photographs=int(photos), total_issues=int(issues), high_severity_issues=int(high),
        references_ready=int(refs), reference_chunks=int(chunks), activity=activity,
        recent=[_summary(db, r) for r in recent])

@router.post("", response_model=InspectionOut, status_code=201)
def create(payload: InspectionCreate, db: Session = Depends(get_db)):
    ins = Inspection(**payload.model_dump(), status=InspectionStatus.draft)
    db.add(ins); db.commit(); db.refresh(ins)
    return _detail(db, ins.id)

def _detail(db: Session, iid: int) -> dict:
    ins = db.query(Inspection).options(joinedload(Inspection.images).joinedload(InspectionImage.analysis).joinedload(ImageAnalysis.issues)).filter(Inspection.id == iid).first()
    if not ins: raise HTTPException(404, "Inspection not found.")
    from app.schemas.inspection import InspectionOut as IO
    d = IO.model_validate(ins).model_dump()
    d["image_count"] = len(ins.images)
    for img_dict, img in zip(d["images"], ins.images):
        img_dict["file_url"] = f"/api/inspections/{ins.id}/images/{img.id}/file"
    return d

@router.get("", response_model=list[InspectionSummary])
def list_inspections(search: str = "", status: str = "", db: Session = Depends(get_db)):
    q = db.query(Inspection)
    if search: q = q.filter(Inspection.title.ilike(f"%{search}%") | Inspection.location.ilike(f"%{search}%"))
    if status:
        try: q = q.filter(Inspection.status == InspectionStatus(status))
        except ValueError: raise HTTPException(422, "Invalid status filter.")
    items = q.order_by(Inspection.created_at.desc()).all()
    return [_summary(db, i) for i in items]

@router.get("/{inspection_id}", response_model=InspectionOut)
def get_one(inspection_id: int, db: Session = Depends(get_db)):
    return _detail(db, inspection_id)

@router.delete("/{inspection_id}", status_code=204)
def delete_one(inspection_id: int, db: Session = Depends(get_db)):
    ins = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not ins: raise HTTPException(404, "Inspection not found.")
    db.delete(ins); db.commit()
    delete_inspection_files(inspection_id)
    report = settings.report_dir / f"inspection_{inspection_id}_report.pdf"
    if report.exists(): report.unlink()
    return None

@router.post("/{inspection_id}/images", response_model=InspectionOut, status_code=201)
async def upload_images(inspection_id: int, files: list[UploadFile] = File(...),
                        metadatas: str = Form(default="[]"), db: Session = Depends(get_db)):
    ins = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not ins: raise HTTPException(404, "Inspection not found.")
    if not files: raise HTTPException(422, "No images submitted.")
    try: metas = json.loads(metadatas) if metadatas else []
    except json.JSONDecodeError: metas = []
    max_bytes = settings.max_upload_mb * 1024 * 1024
    saved = []
    for idx, f in enumerate(files):
        data = await f.read()
        if len(data) > max_bytes:
            raise HTTPException(413, f"'{f.filename}' exceeds the {settings.max_upload_mb} MB limit.")
        meta = metas[idx] if idx < len(metas) and isinstance(metas[idx], dict) else {}
        try:
            info = store_image(inspection_id, f.filename or "image.jpg", data)
        except ValueError as e:
            raise HTTPException(422, f"'{f.filename}': {e}")
        img = InspectionImage(inspection_id=inspection_id, area=(meta.get("area") or "General")[:120],
                              notes=meta.get("notes") or None, **info)
        db.add(img); saved.append(img)
    if ins.status == InspectionStatus.draft:
        ins.status = InspectionStatus.pending
    db.commit()
    return _detail(db, inspection_id)

@router.get("/{inspection_id}/images/{image_id}/file")
def serve_image(inspection_id: int, image_id: int, db: Session = Depends(get_db)):
    img = db.query(InspectionImage).filter(InspectionImage.id == image_id, InspectionImage.inspection_id == inspection_id).first()
    if not img: raise HTTPException(404, "Image not found.")
    try: path = image_abs_path(img.stored_path)
    except ValueError: raise HTTPException(400, "Invalid image path.")
    if not path.exists(): raise HTTPException(404, "Image file missing on server.")
    return FileResponse(path, media_type=img.mime_type, filename=img.original_filename)

@router.post("/{inspection_id}/analyze", response_model=AnalyzeResult)
def analyze(inspection_id: int, force: bool = False, db: Session = Depends(get_db)):
    ins = db.query(Inspection).options(joinedload(Inspection.images).joinedload(InspectionImage.analysis).joinedload(ImageAnalysis.issues)).filter(Inspection.id == inspection_id).first()
    if not ins: raise HTTPException(404, "Inspection not found.")
    if not ins.images: raise HTTPException(422, "Upload at least one photograph before analysis.")
    try:
        return analyse_inspection(db, ins, force=force)
    except GeminiNotConfigured as e:
        ins.status = InspectionStatus.failed; db.commit()
        raise HTTPException(503, str(e))

@router.get("/{inspection_id}/results", response_model=InspectionOut)
def results(inspection_id: int, db: Session = Depends(get_db)):
    return _detail(db, inspection_id)

@router.get("/{inspection_id}/report/download")
def download_report(inspection_id: int, regenerate: bool = False, db: Session = Depends(get_db)):
    ins = db.query(Inspection).options(joinedload(Inspection.images).joinedload(InspectionImage.analysis).joinedload(ImageAnalysis.issues)).filter(Inspection.id == inspection_id).first()
    if not ins: raise HTTPException(404, "Inspection not found.")
    path = settings.report_dir / f"inspection_{inspection_id}_report.pdf"
    try:
        if regenerate or not path.exists():
            path = generate_report(ins)
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {str(e)[:300]}")
    return FileResponse(path, media_type="application/pdf", filename=f"{ins.title[:40].replace(' ','_')}_report.pdf")

from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.inspection import Inspection, InspectionImage, ImageAnalysis, Issue, AnalysisStatus, InspectionStatus
from app.services import gemini_service
from app.services.image_service import image_abs_path
from app.services.retrieval_service import Retriever

def _ensure_analysis(db: Session, image: InspectionImage) -> ImageAnalysis:
    if image.analysis:
        # clear previous issues for re-analysis
        for iss in list(image.analysis.issues):
            db.delete(iss)
        db.flush()
        return image.analysis
    a = ImageAnalysis(image_id=image.id, status=AnalysisStatus.pending)
    db.add(a); db.flush()
    return a

def analyse_inspection(db: Session, inspection: Inspection, force: bool = False) -> dict:
    """Analyse each image individually with Gemini, retrieve BCP passages, persist structured results."""
    if not settings.gemini_configured:
        raise gemini_service.GeminiNotConfigured(
            "Gemini API key is not configured on the server. Add GEMINI_API_KEY to backend/.env and restart the backend. "
            "Get a key from Google AI Studio. Analysis was not run and no results were fabricated.")
    retriever = Retriever(db)
    inspection.status = InspectionStatus.analyzing
    db.commit()

    analyzed = failed = skipped = 0
    failures = []
    # Build per-issue reference payloads first for optional Gemini relevance pass
    pending_ref_items = []  # (issue_obj, retriever_results, global_index)

    for image in inspection.images:
        if image.analysis and image.analysis.status == AnalysisStatus.completed and not force:
            skipped += 1; continue
        analysis = _ensure_analysis(db, image)
        analysis.status = AnalysisStatus.pending; analysis.error_message = None
        db.commit()
        try:
            data = image_abs_path(image.stored_path).read_bytes()
            result = gemini_service.analyse_image(data, image.mime_type, image.area, image.notes)
            analysis.status = AnalysisStatus.completed
            analysis.area_identified = result.area or image.area
            analysis.visible_features = result.visible_features
            analysis.inferred_conditions = result.inferred_conditions
            analysis.limitations = list(result.limitations)
            analysis.positive_observations = list(result.positive_observations)
            analysis.additional_inspection_needed = list(result.additional_inspection_needed)
            analysis.overall_assessment = result.overall_assessment
            analysis.model_used = settings.gemini_model
            analysis.analyzed_at = datetime.now(timezone.utc)
            analysis.error_message = None
            for iss in result.issues:
                issue = Issue(
                    analysis_id=analysis.id, issue_name=iss.issue_name, category=iss.category,
                    description=iss.description, approximate_location=iss.approximate_location or None,
                    visual_evidence=iss.visual_evidence or None, severity=iss.severity.value,
                    severity_basis=iss.severity_basis or None, confidence=iss.confidence.value,
                    recommended_action=iss.recommended_action or None, reference_sections=[],
                )
                db.add(issue); db.flush()
                query = f"{iss.issue_name} {iss.category} {iss.description}"
                refs = retriever.search(query, top_k=3) if retriever.chunks else []
                issue.reference_sections = refs
                pending_ref_items.append((issue, refs))
            analyzed += 1
        except gemini_service.GeminiNotConfigured:
            raise
        except Exception as e:
            analysis.status = AnalysisStatus.failed
            analysis.error_message = str(e)[:1000]
            failed += 1
            failures.append({"image_id": image.id, "filename": image.original_filename, "error": str(e)[:300]})
        db.commit()

    # Optional Gemini relevance explanations for retrieved passages (best-effort, never invents sections)
    if pending_ref_items:
        payload = [{"index": i, "issue_name": iss.issue_name, "description": iss.description, "references": refs}
                   for i, (iss, refs) in enumerate(pending_ref_items) if refs]
        if payload:
            explanations = gemini_service.explain_references(payload)
            idx_map = {item["index"]: item for item in payload}
            for i, sentence in explanations.items():
                item = idx_map.get(i)
                if not item: continue
                # attach to first ref's relevance
                for iss, refs in pending_ref_items:
                    if iss.issue_name == item["issue_name"] and refs:
                        refs[0] = {**refs[0], "relevance": sentence}
                        iss.reference_sections = refs
                        break
            db.commit()

    total = len(inspection.images)
    if failed == 0 and analyzed + skipped > 0:
        inspection.status = InspectionStatus.completed
    elif analyzed > 0 or skipped > 0:
        inspection.status = InspectionStatus.partially_completed
    else:
        inspection.status = InspectionStatus.failed
    db.commit()
    return {"inspection_id": inspection.id, "status": inspection.status.value,
            "analyzed": analyzed, "failed": failed, "skipped": skipped, "total": total,
            "message": f"Analysed {analyzed} photograph(s); {failed} failed; {skipped} already completed.",
            "failures": failures}

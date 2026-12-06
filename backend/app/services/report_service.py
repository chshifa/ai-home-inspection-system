from __future__ import annotations
from pathlib import Path
from collections import defaultdict
from app.core.config import settings
from app.models.inspection import Inspection
from app.services.image_service import image_abs_path

NAVY = "#14324A"; TEAL = "#0E7C7B"; GREY = "#5B6B7A"

def _sev_color(s: str) -> str:
    return {"High": "#B42318", "Moderate": "#B54708", "Low": "#027A48"}.get(s, "#5B6B7A")

def generate_report(inspection: Inspection) -> Path:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib.colors import HexColor, white, black
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                    Image as RLImage, PageBreak, KeepTogether, HRFlowable)
    from reportlab.lib import colors

    settings.report_dir.mkdir(parents=True, exist_ok=True)
    out = settings.report_dir / f"inspection_{inspection.id}_report.pdf"

    def header_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8); canvas.setFillColor(HexColor(GREY))
        canvas.drawString(15*mm, 282*mm, "AI Home Inspection & Property Assessment System")
        canvas.drawRightString(195*mm, 282*mm, inspection.title[:60])
        canvas.setStrokeColor(HexColor("#D0D7DE")); canvas.line(15*mm, 280*mm, 195*mm, 280*mm)
        canvas.drawCentredString(105*mm, 10*mm, f"Page {doc.page}  •  Photo-based assessment — not a certified structural inspection")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=18*mm, bottomMargin=14*mm,
                            title=f"Inspection Report — {inspection.title}", author="AI Home Inspection System")
    S = {
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=HexColor(NAVY), spaceAfter=4*mm),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=HexColor(NAVY), spaceBefore=7*mm, spaceAfter=2.5*mm),
        "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=HexColor(TEAL), spaceBefore=4*mm, spaceAfter=1.5*mm),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=HexColor("#24313D"), spaceAfter=2*mm),
        "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=HexColor(GREY)),
        "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5, leading=11, textColor=HexColor("#24313D")),
        "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=HexColor("#24313D")),
        "cellw": ParagraphStyle("cellw", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=white),
    }
    def P(text, style="body"): return Paragraph(str(text or "—").replace("&", "&amp;"), S[style])
    def bullets(items):
        return [Paragraph(f"•&nbsp;&nbsp;{str(i).replace('&','&amp;')}", S["body"]) for i in items] if items else [P("None recorded from the supplied photographs.")]

    story = []
    images = inspection.images
    all_issues = [(img, iss) for img in images if img.analysis for iss in img.analysis.issues]
    completed = [img for img in images if img.analysis and img.analysis.status.value == "completed"]
    failed_imgs = [img for img in images if img.analysis and img.analysis.status.value == "failed"]
    positives = [(img, p) for img in images if img.analysis for p in (img.analysis.positive_observations or [])]
    high = [iss for _, iss in all_issues if iss.severity == "High"]
    moderate = [iss for _, iss in all_issues if iss.severity == "Moderate"]
    areas = sorted({img.area for img in images})

    # Cover
    story += [Spacer(1, 22*mm), P("AI Home Inspection &amp;<br/>Property Assessment Report", "h1"),
              HRFlowable(width="100%", thickness=1.2, color=HexColor(TEAL), spaceAfter=6*mm),
              P(f"<b>{inspection.title}</b>", "h2")]
    cover_rows = [
        ["Property type", inspection.property_type], ["Location", inspection.location or "Not provided"],
        ["Inspection date", str(inspection.created_at)[:19] if inspection.created_at else "—"],
        ["Status", inspection.status.value], ["Photographs analysed", f"{len(completed)} of {len(images)} supplied"],
        ["Areas covered", ", ".join(areas) or "—"],
    ]
    t = Table([[P(f"<b>{a}</b>", "cell"), P(b, "cell")] for a, b in cover_rows], colWidths=[45*mm, 125*mm])
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (0,-1), HexColor("#EEF3F6")), ("BOX", (0,0), (-1,-1), 0.5, HexColor("#D0D7DE")),
                           ("INNERGRID", (0,0), (-1,-1), 0.25, HexColor("#D0D7DE")), ("VALIGN", (0,0), (-1,-1), "TOP"),
                           ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
    story += [t, Spacer(1, 6*mm),
              P("This report is based solely on photographs supplied by the user. It records visible observations and indicative concerns. "
                "It is <b>not</b> a certified structural inspection, and building-code compliance cannot be conclusively established from photographs alone.", "body"),
              PageBreak()]

    # Executive summary
    story += [P("1. Executive Summary", "h2")]
    if not completed:
        story += [P("No photograph was successfully analysed for this inspection, so no evidence-based findings can be summarised. "
                    "Check the analysis errors in the application and re-run analysis once configuration is corrected.", "body")]
    else:
        story += [P(f"Of {len(images)} photograph(s) supplied, {len(completed)} were analysed. {len(all_issues)} potential visible issue(s) were recorded "
                    f"({len(high)} indicative High, {len(moderate)} indicative Moderate), alongside {len(positives)} positive observation(s). "
                    "Severity labels are indicative, based only on visible evidence in the photographs.", "body")]
        if high:
            story += [P("Most significant concerns (indicative High):", "h3")] + bullets([f"<b>{i.issue_name}</b> ({img.area}) — {i.description}" for img, i in all_issues if i.severity == "High"])
        elif all_issues:
            top = sorted(all_issues, key=lambda x: {"Moderate":0,"Low":1}.get(x[1].severity, 2))[:5]
            story += [P("Main observations:", "h3")] + bullets([f"<b>{i.issue_name}</b> ({img.area}, {i.severity}) — {i.description}" for img, i in top])
        else:
            story += [P("No potential defects were identified in the analysed photographs. This reflects only the photographed portions and is not proof that the property is defect-free.", "body")]
        lims = [l for img in completed for l in (img.analysis.limitations or [])]
        if lims:
            story += [P("Important limitations:", "h3")] + bullets(lims[:8])

    # Overview
    story += [P("2. Inspection Overview", "h2"),
              P(f"<b>Property:</b> {inspection.title} ({inspection.property_type})" + (f", {inspection.location}" if inspection.location else ""), "body")]
    if inspection.description: story += [P(f"<b>Description:</b> {inspection.description}", "body")]
    if inspection.notes: story += [P(f"<b>Inspector notes:</b> {inspection.notes}", "body")]
    story += [P(f"<b>Areas inspected:</b> {', '.join(areas) or '—'} &nbsp;|&nbsp; <b>Photographs:</b> {len(images)} supplied, {len(completed)} analysed.", "body"),
              P("<b>Scope:</b> Visual analysis of supplied photographs using Gemini Vision, with relevant passages retrieved from the Building Code of Pakistan 2021 (BCP-2021) where available. Hidden defects, internal conditions, and structural capacity cannot be assessed from photographs.", "body")]
    if failed_imgs:
        story += [P("Photographs requiring attention (analysis failed):", "h3")] + bullets([f"{img.original_filename} ({img.area}) — {(img.analysis.error_message or 'Analysis failed')[:220]}" for img in failed_imgs])

    # Area-wise
    story += [P("3. Area-wise Assessment", "h2")]
    by_area = defaultdict(list)
    for img in images: by_area[img.area].append(img)
    for area, imgs in by_area.items():
        story += [P(f"Area: {area}", "h3")]
        for img in imgs:
            story += [P(f"<b>{img.original_filename}</b>" + (f" — {img.notes}" if img.notes else ""), "body")]
            try:
                p = image_abs_path(img.stored_path)
                if p.exists():
                    story.append(RLImage(str(p), width=85*mm, height=62*mm, kind="proportional"))
                    story.append(Spacer(1, 2*mm))
            except Exception:
                pass
            a = img.analysis
            if not a or a.status.value != "completed":
                story += [P(f"<i>Analysis not completed{f': ' + a.error_message[:200] if a and a.error_message else ''}.</i>", "body")]
                continue
            if a.visible_features:
                story += [P("<b>Visible features:</b>", "body"), P(a.visible_features, "body")]
            if a.inferred_conditions:
                story += [P("<b>Inferred conditions:</b>", "body"), P(a.inferred_conditions, "body")]
            if a.limitations:
                story += [P("<b>Limitations of analysis:</b>", "body")] + bullets(a.limitations)
            if a.issues:
                story += [P("Identified issues:", "body")] + bullets([f"<b>{i.issue_name}</b> [{i.severity}] — {i.description} Location: {i.approximate_location or '—'}. Evidence: {i.visual_evidence or '—'}. Action: {i.recommended_action or '—'}" for i in a.issues])
            else:
                story += [P("No potential defects identified in this photograph (photographed portion only).", "body")]
            if a.positive_observations:
                story += [P("Positive observations:", "body")] + bullets(a.positive_observations)
            if a.additional_inspection_needed:
                story += [P("Additional inspection needed:", "body")] + bullets(a.additional_inspection_needed)

    # Issue register
    story += [P("4. Issue Register", "h2")]
    if not all_issues:
        story += [P("No issues were recorded in the analysed photographs.")]
    else:
        hdr = [P("ID", "cellw"), P("Issue (Area)", "cellw"), P("Category", "cellw"), P("Severity*", "cellw"), P("Confidence", "cellw"), P("Location in photo", "cellw")]
        rows = [hdr]
        for img, iss in all_issues:
            rows.append([P(str(iss.id), "cell"), P(f"<b>{iss.issue_name}</b><br/>{img.area}", "cell"), P(iss.category, "cell"),
                         P(f"<b>{iss.severity}</b>", "cell"), P(iss.confidence, "cell"), P(iss.approximate_location or "—", "cell")])
        t = Table(rows, colWidths=[12*mm, 52*mm, 32*mm, 24*mm, 24*mm, 36*mm], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), HexColor(NAVY)), ("BOX", (0,0), (-1,-1), 0.5, HexColor("#D0D7DE")),
                               ("INNERGRID", (0,0), (-1,-1), 0.25, HexColor("#D0D7DE")), ("VALIGN", (0,0), (-1,-1), "TOP"),
                               ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, HexColor("#F7FAFC")]), ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
        story += [t, P("* Indicative severity based on visible photographic evidence only — not a certified structural-risk classification.", "small")]
        for img, iss in all_issues:
            story += [P(f"Issue #{iss.id} — {iss.issue_name} ({img.area})", "h3"),
                      P(f"<b>Description:</b> {iss.description}<br/><b>Visual evidence:</b> {iss.visual_evidence or '—'}<br/>"
                        f"<b>Severity basis:</b> {iss.severity_basis or '—'}<br/><b>Recommended action:</b> {iss.recommended_action or '—'}", "body")]
            refs = iss.reference_sections or []
            if refs:
                story += [P("BCP-2021 references (retrieved passages — relevance only, not a compliance finding):", "body")]
                for r in refs:
                    story += [P(f"• <b>{r.get('document','BCP-2021')}</b> — {r.get('chapter') or 'Chapter not detected'}"
                                f"{', ' + r['section'] if r.get('section') else ''}, p.{r.get('page_number') or '—'}. {r.get('relevance','')}<br/>"
                                f"<i>“{(r.get('excerpt') or '')[:350]}…”</i>", "body")]
            else:
                story += [P("BCP-2021 references: No directly relevant provision was identified in the available reference material for this observation.", "small")]

    # Positives
    story += [P("5. Positive Observations", "h2")]
    story += bullets([f"{p} ({img.area})" for img, p in positives]) if positives else [P("No positive observations were recorded from the supplied photographs.")]

    # Recommendations
    story += [P("6. Recommendations", "h2")]
    groups = {
        "Prompt professional attention (indicative High severity)": [f"{i.issue_name} ({img.area}): {i.recommended_action or 'Seek assessment by a qualified professional.'}" for img, i in all_issues if i.severity == "High"],
        "Professional assessment": [f"{i.issue_name} ({img.area}): {i.recommended_action}" for img, i in all_issues if i.severity in ("Moderate", "Undetermined") and i.recommended_action],
        "Routine maintenance / monitoring": [f"{i.issue_name} ({img.area}): {i.recommended_action}" for img, i in all_issues if i.severity == "Low" and i.recommended_action],
        "Additional photographic inspection": [x for img in completed for x in (img.analysis.additional_inspection_needed or [])],
    }
    for title, items in groups.items():
        story += [P(title, "h3")] + (bullets(items) if items else [P("None arising from the current evidence.")])

    # References summary
    story += [P("7. BCP-2021 References Used", "h2")]
    seen = []
    for _, iss in all_issues:
        for r in (iss.reference_sections or []):
            key = (r.get("chapter"), r.get("section"), r.get("page_number"))
            if key not in seen: seen.append(key)
    if seen:
        story += bullets([f"{c or 'Chapter not detected'}{', ' + s if s else ''}, page {p} — Building Code of Pakistan 2021" for c, s, p in seen])
    else:
        story += [P("No directly relevant BCP-2021 provision was retrieved for the recorded observations (reference document may not be processed yet, or no passage matched). No reference has been invented.")]

    # Limitations + final
    story += [P("8. Limitations", "h2")] + bullets([
        "Assessment is based solely on user-provided photographs; the inspector did not visit the property.",
        "Hidden defects (behind finishes, below ground, inside concealed elements) cannot be evaluated from photographs.",
        "Photographs may not reveal the full extent, depth, or cause of a defect.",
        "This is not a certified structural inspection and does not certify structural safety.",
        "Building-code compliance or non-compliance cannot be conclusively established through image analysis alone.",
        "Significant or uncertain concerns should be assessed by a qualified professional on site.",
    ])
    story += [P("9. Final Assessment", "h2")]
    assessments = [img.analysis.overall_assessment for img in completed if img.analysis and img.analysis.overall_assessment]
    if assessments:
        for a in assessments: story.append(P(a, "body"))
    elif completed:
        story += [P(f"Based on {len(completed)} analysed photograph(s), {len(all_issues)} potential visible issue(s) were recorded. "
                    "No photograph alone establishes overall structural safety or code compliance; see the issue register and recommendations above.")]
    else:
        story += [P("No conclusion can be drawn because no photograph was successfully analysed. Resolve the analysis errors and re-run.")]
    story += [Spacer(1, 4*mm), HRFlowable(width="100%", thickness=0.6, color=HexColor(TEAL)),
              P("Generated by the AI Home Inspection &amp; Property Assessment System from stored inspection data. "
                "Visual observations are distinguished from potential technical concerns and from retrieved code provisions throughout this report.", "small")]

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    return out

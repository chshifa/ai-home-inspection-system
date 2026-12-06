from __future__ import annotations
import re
from pathlib import Path

CHAPTER_RE = re.compile(r"CHAPTER\s+(\d+[A-Z]?)\s*\n?\s*([A-Z][A-Z ,\-/]{3,80})?", re.I)
SECTION_RE = re.compile(r"SECTION\s+(\d{3,4}(?:\.\d+)?)\s+([A-Z][A-Z ,\-/]{3,60})?", re.I)

def extract_chunks(pdf_path: Path, chunk_size: int = 1400, overlap: int = 250) -> list[dict]:
    import pymupdf  # PyMuPDF (module name pymupdf; fitz is deprecated alias)
    fitz = pymupdf
    doc = fitz.open(pdf_path)
    chunks: list[dict] = []
    current_chapter = None
    idx = 0
    for page_no, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        m = CHAPTER_RE.search(text)
        if m:
            title = (m.group(2) or "").strip().title()
            # Reject garbled running-header fragments from the PDF text layer
            if title and any(bad in title for bad in ("Nfpa", "And The Following", "And Nfpa")):
                title = ""
            current_chapter = f"Chapter {m.group(1)}" + (f" — {title}" if title else "")
        sm = SECTION_RE.search(text)
        section = f"Section {sm.group(1)}" if sm else None
        clean = re.sub(r"\s+", " ", text).strip()
        if len(clean) < 80:
            continue
        start = 0
        while start < len(clean):
            end = min(len(clean), start + chunk_size)
            piece = clean[start:end].strip()
            if len(piece) >= 120:
                chunks.append({"text": piece, "page_number": page_no, "chapter": current_chapter, "section": section, "chunk_index": idx})
                idx += 1
            if end >= len(clean):
                break
            start = end - overlap
    return chunks

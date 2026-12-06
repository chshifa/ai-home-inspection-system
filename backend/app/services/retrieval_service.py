from __future__ import annotations
import math, re
from collections import Counter
from sqlalchemy.orm import Session
from app.models.inspection import ReferenceChunk

STOP = set("the a an and or of to in is are was were be been for with on at by from as it its this that these those visible surface area photograph photo image observed appears seem seems possible potential".split())
TOKEN_RE = re.compile(r"[a-z][a-z\-]{2,}")

def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP]

class Retriever:
    """Lightweight TF-IDF keyword retrieval over BCP chunks. No vector DB needed at this scale."""
    def __init__(self, db: Session):
        self.chunks: list[ReferenceChunk] = db.query(ReferenceChunk).all()
        self.doc_freq: Counter = Counter()
        self.term_counts: list[Counter] = []
        for c in self.chunks:
            toks = tokenize(c.text)
            tc = Counter(toks)
            self.term_counts.append(tc)
            for t in tc: self.doc_freq[t] += 1
        self.n = max(len(self.chunks), 1)

    def search(self, query: str, top_k: int = 3, min_score: float = 1.0) -> list[dict]:
        if not self.chunks or not query.strip():
            return []
        qterms = set(tokenize(query))
        if not qterms:
            return []
        min_hits = 2 if len(qterms) >= 4 else 1
        scored = []
        for i, tc in enumerate(self.term_counts):
            score = 0.0; hits = 0
            for t in qterms:
                if t in tc:
                    hits += 1
                    idf = math.log(1 + self.n / (1 + self.doc_freq[t]))
                    score += (1 + math.log(tc[t])) * idf
            if hits >= min_hits and score >= min_score:
                scored.append((score, i, hits))
        scored.sort(reverse=True)
        out = []
        for score, i, hits in scored[:top_k]:
            c = self.chunks[i]
            out.append({
                "document": "Building Code of Pakistan 2021 (BCP-2021)",
                "chapter": c.chapter, "section": c.section, "page_number": c.page_number,
                "excerpt": c.text[:600], "score": round(score, 2), "matched_terms": hits,
                "relevance": "Retrieved passage shares technical terminology with this observation. Relevance to be read alongside the issue description; a photograph alone cannot confirm code compliance or non-compliance.",
            })
        return out

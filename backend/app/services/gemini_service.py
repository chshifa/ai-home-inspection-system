from __future__ import annotations
import json
from enum import Enum
from pydantic import BaseModel, Field, ValidationError
from app.core.config import settings

class Severity(str, Enum):
    low = "Low"; moderate = "Moderate"; high = "High"; undetermined = "Undetermined"
class Confidence(str, Enum):
    high = "High"; medium = "Medium"; low = "Low"; undetermined = "Undetermined"
class Quality(str, Enum):
    good = "Good"; fair = "Fair"; poor = "Poor"

class GeminiIssue(BaseModel):
    issue_name: str
    category: str = "Other"
    description: str = ""
    approximate_location: str = ""
    visual_evidence: str = ""
    severity: Severity = Severity.undetermined
    severity_basis: str = ""
    confidence: Confidence = Confidence.undetermined
    recommended_action: str = ""
    reference_sections: list = Field(default_factory=list)

class GeminiImageQuality(BaseModel):
    quality: Quality = Quality.fair
    limitations: list[str] = Field(default_factory=list)

class GeminiAnalysis(BaseModel):
    area: str = ""
    visible_features: str = ""
    inferred_conditions: str = ""
    limitations: list[str] = Field(default_factory=list)
    issues: list[GeminiIssue] = Field(default_factory=list)
    positive_observations: list[str] = Field(default_factory=list)
    additional_inspection_needed: list[str] = Field(default_factory=list)
    overall_assessment: str = ""

class GeminiNotConfigured(RuntimeError): pass
class GeminiCallFailed(RuntimeError): pass

PROMPT = """You are assisting a photo-based home inspection. Analyse ONLY this single photograph.
User-assigned area: "{area}". User note: "{note}".

Rules — follow strictly:
- Describe only what is visible. Do not invent defects, measurements, bounding boxes, pixel coordinates, code section numbers, or confidence percentages.
- Structure your analysis:
  1. visible_features: Detailed, factual description of what is actually seen in the photo.
  2. inferred_conditions: Logical deductions regarding state, damage, or potential issues derived from those visible features.
  3. limitations: Clearly state what cannot be determined (e.g., structural depth, hidden components, history, safety certification).
- Do not assume every dark patch is dampness, every line is a structural crack, or every surface mark is damage. If evidence is weak, say so and use severity/confidence "Undetermined".
- Categories may include: Cracks, Spalling, Corrosion / exposed reinforcement, Water leakage indicators, Dampness / moisture indicators, Peeling paint, Surface deterioration, Masonry damage, Roof deterioration, Other. Use "Other" when none fits.
- Severity (Low/Moderate/High/Undetermined) is INDICATIVE only, based on visible evidence in this photo. Never present it as a certified structural-risk classification.
- Positive observations must use cautious language (e.g. "No obvious visible ... in the photographed portion"). Absence of a detected issue is NOT proof the whole area is defect-free.
- reference_sections must be an empty list — building-code references are retrieved separately from the official document; do not invent any.
- If the photo is blurry, dark, too distant, or inconclusive, return empty issues, explain limitations, and set severity/confidence to Undetermined.
- approximate_location describes position in the photograph in words (e.g. "upper-left wall area"), never coordinates."""

def _client():
    if not settings.gemini_configured:
        raise GeminiNotConfigured("Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env (see .env.example).")
    from google import genai
    return genai.Client(api_key=settings.gemini_api_key)

def analyse_image(image_bytes: bytes, mime_type: str, area: str, note: str | None) -> GeminiAnalysis:
    """Call Gemini with structured output. Retry once on invalid JSON/schema."""
    from google.genai import types
    client = _client()
    prompt = PROMPT.format(area=area or "General", note=note or "None")
    last_err = None
    for attempt in range(2):
        try:
            contents = [types.Part.from_bytes(data=image_bytes, mime_type=mime_type), prompt]
            try:
                config = types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiAnalysis,
                    temperature=0.2,
                )
                resp = client.models.generate_content(model=settings.gemini_model, contents=contents, config=config)
            except TypeError:
                # SDK versions without response_schema support: prompt for JSON and validate with Pydantic.
                resp = client.models.generate_content(model=settings.gemini_model, contents=contents,
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
            text = (resp.text or "").strip()
            if not text:
                raise ValueError("Gemini returned an empty response.")
            return GeminiAnalysis.model_validate(json.loads(text))
        except GeminiNotConfigured:
            raise
        except (ValidationError, ValueError, json.JSONDecodeError) as e:
            last_err = e
            if attempt == 1:
                raise GeminiCallFailed(f"Gemini returned invalid structured output after retry: {e}") from e
        except Exception as e:  # network, quota, auth — do not retry blindly on auth/quota
            msg = str(e)
            if any(k in msg.lower() for k in ("api_key", "api key", "permission", "invalid_argument", "quota", "429", "401", "403")):
                raise GeminiCallFailed(f"Gemini API call failed ({msg[:300]}). Check GEMINI_API_KEY and quota.") from e
            last_err = e
            if attempt == 1:
                raise GeminiCallFailed(f"Gemini API call failed: {msg[:300]}") from e
    raise GeminiCallFailed(str(last_err))

def explain_references(issues_with_refs: list[dict]) -> dict[int, str]:
    """Best-effort: ask Gemini to explain relevance of retrieved BCP passages. Returns {} on any failure."""
    if not issues_with_refs:
        return {}
    try:
        from google.genai import types
        client = _client()
        lines = []
        for item in issues_with_refs:
            lines.append(f"ISSUE {item['index']}: {item['issue_name']} — {item['description']}")
            for j, r in enumerate(item["references"]):
                lines.append(f"  REF {j}: Chapter={r.get('chapter')} Section={r.get('section')} Page={r.get('page_number')} Text: {r.get('excerpt','')[:500]}")
        prompt = ("For each ISSUE below, write ONE cautious sentence explaining how the listed BCP-2021 passage is relevant. "
                  "Do not claim a code violation is confirmed from a photograph. Do not invent section numbers. "
                  "Reply only with JSON object mapping issue index (string) to sentence.\n\n" + "\n".join(lines))
        resp = client.models.generate_content(model=settings.gemini_model, contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
        data = json.loads((resp.text or "{}").strip())
        return {int(k): str(v) for k, v in data.items()}
    except Exception:
        return {}

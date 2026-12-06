"""Isolated tests. Gemini is mocked here ONLY for automated tests — never in the app UI."""
import io, json
from unittest.mock import patch
from PIL import Image
import pytest
from fastapi.testclient import TestClient

def _png_bytes(color=(180, 90, 60)):
    buf = io.BytesIO(); Image.new("RGB", (120, 90), color).save(buf, format="PNG"); return buf.getvalue()

@pytest.fixture(scope="module")
def client(tmp_path_factory):
    import os
    dbfile = tmp_path_factory.mktemp("db") / "test.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{dbfile}"
    # fresh import with test DB
    import importlib, app.core.config as cfg
    importlib.reload(cfg)
    import app.database.connection as conn; importlib.reload(conn)
    import app.main as main; importlib.reload(main)
    with TestClient(main.app) as c:
        yield c

def test_health(client):
    r = client.get("/api/health"); assert r.status_code == 200 and r.json()["status"] == "ok"

def test_create_and_upload_and_delete(client):
    r = client.post("/api/inspections", json={"title": "Test House", "property_type": "House", "location": "Lahore"})
    assert r.status_code == 201, r.text
    iid = r.json()["id"]
    files = {"files": ("wall.png", io.BytesIO(_png_bytes()), "image/png")}
    data = {"metadatas": json.dumps([{"area": "Wall", "notes": "front"}])}
    r = client.post(f"/api/inspections/{iid}/images", files=files, data=data)
    assert r.status_code == 201, r.text
    assert r.json()["images"][0]["area"] == "Wall"
    # invalid file rejected by content
    r = client.post(f"/api/inspections/{iid}/images", files={"files": ("x.txt", io.BytesIO(b"hello"), "text/plain")}, data={"metadatas": "[]"})
    assert r.status_code == 422
    # report generates (no analysis yet -> honest empty findings)
    r = client.get(f"/api/inspections/{iid}/report/download")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
    assert client.get(f"/api/inspections/{iid}").status_code == 200
    assert client.delete(f"/api/inspections/{iid}").status_code == 204
    assert client.get(f"/api/inspections/{iid}").status_code == 404

def test_analyze_without_key_is_honest_503(client, monkeypatch):
    import app.core.config as cfg
    monkeypatch.setattr(cfg.settings, "gemini_api_key", "")
    # also patch service settings reference
    import app.services.assessment_service as svc
    monkeypatch.setattr(svc.settings, "gemini_api_key", "")
    r = client.post("/api/inspections", json={"title": "NoKey House", "property_type": "House"})
    iid = r.json()["id"]
    client.post(f"/api/inspections/{iid}/images", files={"files": ("a.png", io.BytesIO(_png_bytes()), "image/png")}, data={"metadatas": json.dumps([{"area": "Ceiling"}])})
    r = client.post(f"/api/inspections/{iid}/analyze")
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]
    assert client.get(f"/api/inspections/{iid}").json()["status"] == "failed"

def test_mocked_gemini_flow(client, monkeypatch):
    """Mocked Gemini for test isolation only — verifies persistence + retrieval plumbing."""
    from app.services.gemini_service import GeminiAnalysis, GeminiIssue, GeminiImageQuality
    import app.services.assessment_service as svc, app.services.gemini_service as gs
    monkeypatch.setattr(svc.settings, "gemini_api_key", "test-key")
    fake = GeminiAnalysis(area="Wall", overall_description="Wall with paint peeling.",
        image_quality=GeminiImageQuality(quality="Fair", limitations=["Photo is distant."]),
        issues=[GeminiIssue(issue_name="Peeling paint", category="Peeling paint", description="Paint peeling near corner.",
                            approximate_location="upper wall", visual_evidence="Flakes visible.", severity="Low",
                            severity_basis="Surface only.", confidence="Medium", recommended_action="Repaint after surface prep.")],
        positive_observations=["No obvious cracking in photographed portion."],
        additional_inspection_needed=["Closer photo of corner."], overall_assessment="Minor surface issue visible.")
    monkeypatch.setattr(gs, "analyse_image", lambda *a, **k: fake)
    monkeypatch.setattr(svc.gemini_service, "analyse_image", lambda *a, **k: fake)
    r = client.post("/api/inspections", json={"title": "Mock House", "property_type": "House"})
    iid = r.json()["id"]
    client.post(f"/api/inspections/{iid}/images", files={"files": ("a.png", io.BytesIO(_png_bytes()), "image/png")}, data={"metadatas": json.dumps([{"area": "Wall"}])})
    r = client.post(f"/api/inspections/{iid}/analyze")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "completed"
    detail = client.get(f"/api/inspections/{iid}").json()
    assert detail["images"][0]["analysis"]["issues"][0]["issue_name"] == "Peeling paint"
    assert client.get(f"/api/inspections/{iid}/report/download").status_code == 200

import pytest
from backend.app import create_app

@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_api.db"
    app = create_app(db_path=str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_api_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "healthy"
    assert "ai_provider" in data
    assert "data_status" in data

def test_api_get_cases(client):
    res = client.get("/api/cases")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["count"] >= 30

def test_api_get_case_valid(client):
    res = client.get("/api/cases/CASE-VLAN-001")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["case"]["case_id"] == "CASE-VLAN-001"

def test_api_get_case_invalid(client):
    res = client.get("/api/cases/CASE-INVALID-999")
    assert res.status_code == 404
    data = res.get_json()
    assert data["success"] is False

def test_api_diagnose_valid(client):
    res = client.post("/api/diagnose/CASE-VLAN-001")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "rule_engine" in data
    assert "ai_diagnosis" in data
    assert data["ai_diagnosis"]["evidence_grounding_status"] in ("VERIFIED", "PARTIALLY_VERIFIED")

def test_api_diagnose_invalid_case(client):
    res = client.post("/api/diagnose/CASE-NONEXISTENT")
    assert res.status_code == 404

def test_api_review_accept(client):
    payload = {
        "review_status": "ACCEPTED",
        "reviewer_name": "QA Specialist",
        "original_ai_diagnosis": {"root_cause": "Fault identified"},
        "final_diagnosis": {"root_cause": "Fault identified"},
        "reviewer_reason": "Verified accurate",
        "applied_fix_verified": True
    }
    res = client.post("/api/review/CASE-VLAN-001", json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True

def test_api_review_edit_missing_reason(client):
    payload = {
        "review_status": "EDITED",
        "reviewer_name": "QA Specialist",
        "original_ai_diagnosis": {},
        "final_diagnosis": {},
        "reviewer_reason": ""  # Missing mandatory reason
    }
    res = client.post("/api/review/CASE-VLAN-001", json=payload)
    assert res.status_code == 400
    data = res.get_json()
    assert data["success"] is False

def test_api_dashboard_stats(client):
    res = client.get("/api/dashboard/stats")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    stats = data["stats"]
    assert "total_cases" in stats
    assert "synthetic_cases" in stats
    assert "lab_verified_cases" in stats
    assert "category_counts" in stats

def test_api_responsible_ai_log(client):
    res = client.get("/api/responsible-ai-log")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "logs" in data
    assert data["count"] >= 0

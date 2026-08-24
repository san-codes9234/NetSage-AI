import pytest
from backend.review_manager import ReviewManager
from backend.app import create_app

@pytest.fixture
def temp_review_mgr(tmp_path):
    db_file = tmp_path / "test_verif.db"
    mgr = ReviewManager(str(db_file))
    return mgr

def test_record_lab_verification_pass(temp_review_mgr):
    res = temp_review_mgr.record_lab_verification(
        case_id="CASE-VLAN-001",
        verification_result="PASS",
        verification_evidence="PC> ping 192.168.30.50\nReply from 192.168.30.50: bytes=32 time<1ms TTL=127",
        observed_result="Ping to Server-B succeeded after no shutdown.",
        verified_fix="interface GigabitEthernet0/0.30\nno shutdown"
    )
    assert res["success"] is True
    assert res["verification_status"] == "LAB_VERIFIED"
    assert res["verification_result"] == "PASS"

    stats = temp_review_mgr.get_dashboard_stats()
    assert stats["lab_verified_cases"] == 1

def test_record_lab_verification_fail(temp_review_mgr):
    res = temp_review_mgr.record_lab_verification(
        case_id="CASE-VLAN-002",
        verification_result="FAIL",
        verification_evidence="PC> ping 192.168.30.50\nRequest timed out.",
        observed_result="Ping still fails.",
        verified_fix="interface GigabitEthernet0/0.30\nshutdown"
    )
    assert res["success"] is True
    assert res["verification_status"] == "VERIFICATION_FAILED"
    assert res["verification_result"] == "FAIL"

    stats = temp_review_mgr.get_dashboard_stats()
    assert stats["lab_verified_cases"] == 0

def test_api_verification_endpoint(tmp_path):
    db_file = tmp_path / "test_api_verif.db"
    app = create_app(db_path=str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as client:
        payload = {
            "verification_result": "PASS",
            "verification_evidence": "PC> ping 192.168.30.50\nReply from 192.168.30.50: bytes=32 time<1ms",
            "observed_result": "Remediation verified in Packet Tracer",
            "verified_fix": "no shutdown"
        }
        res = client.post("/api/verify/CASE-VLAN-001", json=payload)
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True
        assert data["result"]["verification_status"] == "LAB_VERIFIED"

def test_api_custom_diagnose(tmp_path):
    db_file = tmp_path / "test_api_diag.db"
    app = create_app(db_path=str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as client:
        payload = {
            "case_id": "CASE-CUSTOM-01",
            "symptom": "PC cannot ping default gateway",
            "topology_notes": "PC on Switch port Fa0/1",
            "show_outputs": """
=== R1: show ip interface brief ===
GigabitEthernet0/0      192.168.1.1    YES manual administratively down down
"""
        }
        res = client.post("/api/diagnose", json=payload)
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True
        assert "evidence_coverage" in data
        assert data["rule_engine"]["has_findings"] is True

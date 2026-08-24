import pytest
import sqlite3
from pathlib import Path
from backend.review_manager import ReviewManager
from backend.case_loader import CaseLoader

@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_netsage.db"
    mgr = ReviewManager(str(db_file))
    return mgr

def test_submit_accept_review(temp_db):
    res = temp_db.submit_review(
        case_id="CASE-VLAN-001",
        review_status="ACCEPTED",
        reviewer_name="Test Engineer",
        original_ai_diagnosis={"root_cause": "Sub-interface down", "osi_layer": 3},
        final_diagnosis={"root_cause": "Sub-interface down", "osi_layer": 3},
        reviewer_reason="Accurate"
    )
    assert res["success"] is True
    assert res["status"] == "ACCEPTED"

    latest = temp_db.get_latest_review_for_case("CASE-VLAN-001")
    assert latest is not None
    assert latest["review_status"] == "ACCEPTED"
    assert latest["is_seed"] == 0

def test_submit_edit_review(temp_db):
    res = temp_db.submit_review(
        case_id="CASE-VLAN-002",
        review_status="EDITED",
        reviewer_name="Senior Engineer",
        original_ai_diagnosis={"root_cause": "Wrong VLAN"},
        final_diagnosis={"root_cause": "Missing dot1q encapsulation"},
        reviewer_reason="AI missed encapsulation line",
        ai_fault_summary="AI said wrong VLAN",
        root_cause_of_ai_error="Missing encapsulation correlation"
    )
    assert res["success"] is True
    assert res["status"] == "EDITED"

    logs = temp_db.get_responsible_ai_logs()
    assert len(logs) == 1
    assert logs[0]["case_id"] == "CASE-VLAN-002"
    assert logs[0]["is_seed"] == 0

def test_missing_reason_for_edit_raises(temp_db):
    with pytest.raises(ValueError, match="Reviewer reason is required"):
        temp_db.submit_review(
            case_id="CASE-VLAN-003",
            review_status="EDITED",
            reviewer_name="Engineer",
            original_ai_diagnosis={},
            final_diagnosis={},
            reviewer_reason=""
        )

def test_zero_reviews_agreement_rate(temp_db):
    stats = temp_db.get_dashboard_stats()
    assert stats["total_reviewed"] == 0
    assert stats["agreement_rate_percent"] is None  # Must be None (N/A) for 0 reviews

def test_agreement_rate_calculation(temp_db):
    # 2 accepted, 1 edited
    temp_db.submit_review(
        case_id="C1", review_status="ACCEPTED", reviewer_name="A",
        original_ai_diagnosis={}, final_diagnosis={}, reviewer_reason="OK"
    )
    temp_db.submit_review(
        case_id="C2", review_status="ACCEPTED", reviewer_name="A",
        original_ai_diagnosis={}, final_diagnosis={}, reviewer_reason="OK"
    )
    temp_db.submit_review(
        case_id="C3", review_status="EDITED", reviewer_name="A",
        original_ai_diagnosis={}, final_diagnosis={}, reviewer_reason="Error in diagnosis"
    )
    stats = temp_db.get_dashboard_stats()
    assert stats["total_reviewed"] == 3
    assert stats["review_counts"]["accepted"] == 2
    assert stats["review_counts"]["edited"] == 1
    assert stats["agreement_rate_percent"] == 66.7
    assert stats["correction_rate_percent"] == 33.3

def test_seeded_corrections_flag(temp_db):
    temp_db.seed_documented_corrections()
    logs = temp_db.get_responsible_ai_logs()
    assert len(logs) >= 5
    for log in logs:
        assert log["is_seed"] == 1

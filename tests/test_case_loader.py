import pytest
from backend.case_loader import CaseLoader, Case

def test_load_all_cases():
    loader = CaseLoader()
    cases = loader.load_all_cases()
    assert len(cases) >= 30
    assert len(cases) == 36

def test_case_schema_attributes():
    loader = CaseLoader()
    cases = loader.load_all_cases()
    for c in cases:
        assert isinstance(c.case_id, str) and c.case_id.startswith("CASE-")
        assert isinstance(c.title, str) and len(c.title) > 0
        assert c.category in {"VLAN", "GATEWAY", "DHCP", "DNS", "ROUTING", "ACL", "NAT", "WIRELESS"}
        assert c.severity in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
        assert c.difficulty in {"EASY", "MEDIUM", "HARD"}
        assert 1 <= c.expected_osi_layer <= 7
        assert c.data_status in {"SYNTHETIC", "LAB_VERIFIED"}
        assert isinstance(c.device_context, dict)
        assert len(c.show_outputs) > 0
        assert len(c.expected_fault) > 0
        assert len(c.expected_fix) > 0

def test_get_case_by_id():
    loader = CaseLoader()
    case = loader.get_case("CASE-VLAN-001")
    assert case is not None
    assert case.case_id == "CASE-VLAN-001"
    assert case.category == "VLAN"
    # CASE-VLAN-001 has LAB_VERIFIED evidence in the database (11 DB-confirmed cases)
    assert case.data_status == "LAB_VERIFIED"

def test_get_nonexistent_case():
    loader = CaseLoader()
    case = loader.get_case("CASE-NONEXISTENT-999")
    assert case is None

def test_challenge_cases_loaded():
    loader = CaseLoader()
    for i in range(1, 6):
        cid = f"CASE-CHAL-00{i}"
        case = loader.get_case(cid)
        assert case is not None, f"Challenge case {cid} must exist in dataset"
        assert case.data_status == "SYNTHETIC"

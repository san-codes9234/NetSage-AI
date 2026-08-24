import pytest
from backend.ai_engine import AIEngine, EvidenceItem, EvidenceGroundingValidator
from backend.rule_checker import DeterministicRuleChecker, RuleCheckerResult, RuleFinding

def test_prompt_builder():
    engine = AIEngine(provider="MOCK")
    case_data = {
        "case_id": "CASE-TEST-001",
        "title": "Test Case",
        "category": "VLAN",
        "concept": "Trunking",
        "severity": "HIGH",
        "symptom": "VLAN 10 down",
        "topology_notes": "S1 to R1",
        "device_context": {},
        "show_outputs": "show ip interface brief"
    }
    prompt = engine.build_prompt(case_data)
    assert "CASE-TEST-001" in prompt
    assert "VLAN 10 down" in prompt

def test_mock_diagnosis_generation():
    engine = AIEngine(provider="MOCK")
    case_data = {
        "case_id": "CASE-TEST-002",
        "expected_fault": "Interface Gig0/0.30 is down",
        "expected_osi_layer": 3,
        "expected_evidence": "Gig0/0.30 administratively down",
        "expected_next_command": "show ip interface brief",
        "expected_fix": "interface Gig0/0.30\nno shutdown",
        "show_outputs": "Gig0/0.30 administratively down down"
    }
    diag = engine.diagnose(case_data)
    assert diag.case_id == "CASE-TEST-002"
    assert diag.osi_layer == 3
    assert diag.is_mock is True
    assert diag.ai_provider == "OFFLINE_MOCK"
    assert diag.confidence >= 0.8
    assert len(diag.fix_steps) > 0
    assert diag.evidence_grounding_status == "VERIFIED"

def test_evidence_grounding_verified():
    items = [
        EvidenceItem(text="GigabitEthernet0/0.30 is administratively down down", source="show_outputs")
    ]
    show_outputs = "GigabitEthernet0/0.30 192.168.30.1 YES manual administratively down down"
    status = EvidenceGroundingValidator.validate_evidence(items, show_outputs)
    assert status == "VERIFIED"
    assert items[0].verification == "VERIFIED"

def test_evidence_grounding_failed():
    items = [
        EvidenceItem(text="OSPF neighbor 2.2.2.2 is in FULL state", source="show_outputs")
    ]
    show_outputs = "GigabitEthernet0/0 is up. No OSPF running."
    status = EvidenceGroundingValidator.validate_evidence(items, show_outputs)
    assert status == "FAILED"
    assert items[0].verification == "UNVERIFIED"

def test_evidence_grounding_with_rule_finding():
    rule_res = RuleCheckerResult(
        case_id="C1",
        rules_evaluated=6,
        has_findings=True,
        findings=[
            RuleFinding(
                rule_id="RULE-INT-DOWN",
                rule_name="Interface Down",
                detected=True,
                severity="HIGH",
                device="R1",
                interface="G0/0",
                evidence="G0/0 is down",
                recommended_action="no shutdown",
                verified=True
            )
        ]
    )
    items = [
        EvidenceItem(text="Deterministic Rule [RULE-INT-DOWN]: G0/0 is down", source="rule_checker")
    ]
    status = EvidenceGroundingValidator.validate_evidence(items, "some log", rule_res)
    assert status == "VERIFIED"

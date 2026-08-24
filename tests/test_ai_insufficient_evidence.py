import pytest
from backend.ai_engine import AIEngine
from backend.rule_checker import DeterministicRuleChecker

def test_ai_engine_insufficient_evidence():
    engine = AIEngine(provider="OFFLINE_MOCK")
    checker = DeterministicRuleChecker()

    case_data = {
        "case_id": "EMPTY-CASE",
        "symptom": "Network is down",
        "topology_notes": "None",
        "show_outputs": ""
    }

    rule_result = checker.evaluate_case(case_data)
    diag = engine.diagnose(case_data, rule_result)

    assert "INSUFFICIENT EVIDENCE" in diag.root_cause
    assert diag.confidence <= 0.30
    assert diag.evidence_grounding_status == "FAILED"
    assert "show" in diag.next_command.lower()

def test_ai_engine_minimal_text_insufficient():
    engine = AIEngine(provider="OFFLINE_MOCK")
    checker = DeterministicRuleChecker()

    case_data = {
        "case_id": "MINIMAL-CASE",
        "symptom": "Ping failed",
        "topology_notes": "None",
        "show_outputs": "Ping failed."
    }

    rule_result = checker.evaluate_case(case_data)
    diag = engine.diagnose(case_data, rule_result)

    assert "INSUFFICIENT EVIDENCE" in diag.root_cause
    assert diag.confidence <= 0.30

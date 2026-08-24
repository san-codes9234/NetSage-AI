"""
Tests for RULE-OSPF-ADJACENCY and RULE-RIP-AUTOSUMMARY.
Covers: positive, negative, missing-evidence, conflicting-evidence cases.
"""
import pytest
from backend.rule_checker import DeterministicRuleChecker


@pytest.fixture
def checker():
    return DeterministicRuleChecker()


# =============================================================================
# RULE-OSPF-ADJACENCY — Area Mismatch
# =============================================================================

def test_ospf_area_mismatch_positive(checker):
    """Area 0 on R1, Area 1 on R2 with empty neighbor table -> RULE-OSPF-ADJACENCY fires."""
    show = (
        "=== R1: show ip ospf interface GigabitEthernet0/0 ===\n"
        "GigabitEthernet0/0 is up, line protocol is up\n"
        "  Internet Address 10.0.0.1/30, Area 0\n"
        "  Process ID 1, Router ID 1.1.1.1\n"
        "\n"
        "=== R2: show ip ospf interface GigabitEthernet0/0 ===\n"
        "GigabitEthernet0/0 is up, line protocol is up\n"
        "  Internet Address 10.0.0.2/30, Area 1\n"
        "  Process ID 1, Router ID 2.2.2.2\n"
        "\n"
        "=== R1: show ip ospf neighbor ===\n"
        "(No neighbors listed)"
    )
    case = {
        "case_id": "TEST-OSPF-001",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "R1 to R2 link",
        "symptom": "OSPF neighbors not forming",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-OSPF-ADJACENCY"]
    assert len(findings) == 1
    assert "Area ID Mismatch" in findings[0].rule_name
    assert "Area0" in findings[0].evidence or "Area 0" in findings[0].evidence or "Area1" in findings[0].evidence
    assert findings[0].severity == "HIGH"


def test_ospf_passive_interface_positive(checker):
    """passive-interface on GigabitEthernet0/1 + empty neighbor table -> RULE-OSPF-ADJACENCY fires."""
    show = (
        "=== R1: show running-config | section router ospf ===\n"
        "router ospf 1\n"
        " router-id 1.1.1.1\n"
        " passive-interface GigabitEthernet0/1\n"
        " network 192.168.12.0 0.0.0.255 area 0\n"
        "\n"
        "=== R1: show ip ospf neighbor ===\n"
        "(No neighbors listed)"
    )
    case = {
        "case_id": "TEST-OSPF-002",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "R1 Gi0/1 to R2",
        "symptom": "No OSPF adjacency",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-OSPF-ADJACENCY"]
    assert len(findings) == 1
    assert "Passive Interface" in findings[0].rule_name
    assert "GigabitEthernet0/1" in findings[0].evidence


def test_ospf_exstart_positive(checker):
    """Neighbor stuck in EXSTART state (MTU mismatch) -> RULE-OSPF-ADJACENCY fires."""
    show = (
        "=== R1: show ip ospf neighbor ===\n"
        "Neighbor ID     Pri   State           Dead Time   Address         Interface\n"
        "2.2.2.2           1   EXSTART/DR      00:00:33    10.0.0.2        GigabitEthernet0/0\n"
    )
    case = {
        "case_id": "TEST-OSPF-003",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "R1 to R2",
        "symptom": "OSPF stuck EXSTART",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-OSPF-ADJACENCY"]
    assert len(findings) == 1
    assert "EXSTART" in findings[0].rule_name
    assert findings[0].severity == "HIGH"


def test_ospf_negative_full_adjacency(checker):
    """Both routers in same area with FULL neighbor -> no OSPF finding."""
    show = (
        "=== R1: show ip ospf interface GigabitEthernet0/0 ===\n"
        "  Internet Address 10.0.0.1/30, Area 0\n"
        "\n"
        "=== R2: show ip ospf interface GigabitEthernet0/0 ===\n"
        "  Internet Address 10.0.0.2/30, Area 0\n"
        "\n"
        "=== R1: show ip ospf neighbor ===\n"
        "Neighbor ID     Pri   State           Dead Time\n"
        "2.2.2.2           1   FULL/DR         00:00:38\n"
    )
    case = {
        "case_id": "TEST-OSPF-NEG-001",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "Network functional",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-OSPF-ADJACENCY"]
    assert len(findings) == 0


def test_ospf_missing_evidence_no_ospf(checker):
    """No OSPF output at all -> rule does not fire."""
    show = (
        "=== R1: show ip interface brief ===\n"
        "GigabitEthernet0/0  10.0.0.1  YES manual up up\n"
    )
    case = {
        "case_id": "TEST-OSPF-NEG-002",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "Basic connectivity check",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-OSPF-ADJACENCY"]
    assert len(findings) == 0


def test_ospf_conflicting_evidence_area_mismatch_but_full(checker):
    """Area mismatch in config BUT neighbor is FULL — conflicting; rule should NOT fire
    because FULL state overrides the suspected area mismatch (might be different interfaces)."""
    show = (
        "=== R1: show ip ospf interface GigabitEthernet0/0 ===\n"
        "  Internet Address 10.0.0.1/30, Area 0\n"
        "\n"
        "=== R2: show ip ospf interface GigabitEthernet0/1 ===\n"
        "  Internet Address 10.0.0.2/30, Area 1\n"
        "\n"
        "=== R1: show ip ospf neighbor ===\n"
        "Neighbor ID     Pri   State\n"
        "2.2.2.2           1   FULL/DR\n"
    )
    case = {
        "case_id": "TEST-OSPF-CONFLICT",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "Network functional",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-OSPF-ADJACENCY"]
    # FULL neighbor suppresses the area-mismatch path; it only fires on empty neighbors
    assert len(findings) == 0


# =============================================================================
# RULE-RIP-AUTOSUMMARY
# =============================================================================

def test_rip_autosummary_positive(checker):
    """RIPv2 running with auto-summary in effect -> RULE-RIP-AUTOSUMMARY fires."""
    show = (
        "=== R1: show ip protocols ===\n"
        "Routing Protocol is \"rip\"\n"
        "  Sending updates every 30 seconds\n"
        "  version 2\n"
        "  Automatic network summarization is in effect\n"
        "  Maximum path: 4\n"
        "  Routing for Networks:\n"
        "    10.0.0.0\n"
        "    172.16.0.0\n"
    )
    case = {
        "case_id": "TEST-RIP-001",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "R1-R2-R3 discontiguous",
        "symptom": "Remote subnets unreachable",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-RIP-AUTOSUMMARY"]
    assert len(findings) == 1
    assert "Auto-Summary" in findings[0].rule_name
    assert findings[0].severity == "HIGH"
    assert "Automatic network summarization is in effect" in findings[0].evidence


def test_rip_autosummary_with_classful_route(checker):
    """Auto-summary + classful route in routing table -> evidence includes route detail."""
    show = (
        "=== R2: show ip protocols ===\n"
        "Routing Protocol is \"rip\"\n"
        "  version 2\n"
        "  Automatic network summarization is in effect\n"
        "\n"
        "=== R2: show ip route rip ===\n"
        "R    10.0.0.0/8 [120/1] via 172.16.1.1, 00:00:15, Serial0/0/0\n"
    )
    case = {
        "case_id": "TEST-RIP-002",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "10.1.0.0/24 unreachable",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-RIP-AUTOSUMMARY"]
    assert len(findings) == 1
    assert "10.0.0.0/8" in findings[0].evidence


def test_rip_autosummary_negative_no_auto_summary(checker):
    """RIPv2 with 'no auto-summary' (auto-summary line absent) -> rule does NOT fire."""
    show = (
        "=== R1: show ip protocols ===\n"
        "Routing Protocol is \"rip\"\n"
        "  version 2\n"
        "  Routing for Networks:\n"
        "    10.0.0.0\n"
    )
    case = {
        "case_id": "TEST-RIP-NEG-001",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "Routes working",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-RIP-AUTOSUMMARY"]
    assert len(findings) == 0


def test_rip_autosummary_negative_no_rip(checker):
    """No RIP protocol in show ip protocols -> rule does NOT fire."""
    show = (
        "=== R1: show ip protocols ===\n"
        "Routing Protocol is \"ospf\"\n"
        "  Automatic network summarization is in effect\n"
    )
    case = {
        "case_id": "TEST-RIP-NEG-002",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "Test case",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-RIP-AUTOSUMMARY"]
    assert len(findings) == 0


def test_rip_autosummary_missing_evidence_only_route(checker):
    """Only a classful route in routing table (no show ip protocols) -> rule does NOT fire.
    A single signal is insufficient."""
    show = (
        "=== R2: show ip route rip ===\n"
        "R    10.0.0.0/8 [120/1] via 172.16.1.1, 00:00:15, Serial0/0/0\n"
    )
    case = {
        "case_id": "TEST-RIP-NEG-003",
        "show_outputs": show,
        "device_context": {},
        "topology_notes": "",
        "symptom": "Subnet unreachable",
    }
    result = checker.evaluate_case(case)
    findings = [f for f in result.findings if f.rule_id == "RULE-RIP-AUTOSUMMARY"]
    assert len(findings) == 0


# =============================================================================
# Rule count verification
# =============================================================================

def test_rule_count_is_12(checker):
    """Rule engine must evaluate exactly 12 rules after adding OSPF and RIP."""
    case = {
        "case_id": "TEST-COUNT",
        "show_outputs": "",
        "device_context": {},
        "topology_notes": "",
        "symptom": "",
    }
    result = checker.evaluate_case(case)
    assert result.rules_evaluated == 12

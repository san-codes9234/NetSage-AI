import pytest
from backend.evidence_validator import EvidenceValidator

def test_evidence_validator_full_coverage():
    cli_output = """
=== R1: show ip interface brief ===
GigabitEthernet0/0      unassigned      YES unset  up                    up
GigabitEthernet0/0.10   192.168.10.1    YES manual up                    up
GigabitEthernet0/0.30   192.168.30.1    YES manual administratively down down

=== S1: show interfaces trunk ===
Port        Mode         Encapsulation  Status        Native vlan
Gig0/1      on           802.1q         trunking      1

=== S1: show vlan brief ===
1    default                          active    Fa0/3, Fa0/4
10   Engineering                      active    Fa0/1
30   Servers                          active    Fa0/2

=== R1: show ip route ===
Gateway of last resort is not set
C    192.168.10.0/24 is directly connected, GigabitEthernet0/0.10
    """
    report = EvidenceValidator.validate(cli_output, symptom="PC cannot reach server", category="VLAN")
    assert report["is_sufficient"] is True
    assert report["present_count"] >= 4
    assert "show_ip_int_brief" in report["present_command_ids"]
    assert "show_interfaces_trunk" in report["present_command_ids"]
    assert "show_vlan_brief" in report["present_command_ids"]
    assert "show_ip_route" in report["present_command_ids"]

def test_evidence_validator_missing_evidence():
    cli_output = "Ping failed with request timed out."
    report = EvidenceValidator.validate(cli_output, symptom="VLAN issue", category="VLAN")
    assert report["is_sufficient"] is False
    assert len(report["gap_analysis"]) > 0

def test_evidence_validator_empty():
    report = EvidenceValidator.validate("", symptom="", category="")
    assert report["is_sufficient"] is False
    assert report["present_count"] == 0

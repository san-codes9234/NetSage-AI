import pytest
from backend.rule_checker import DeterministicRuleChecker

def test_rule_trunk_native_vlan_mismatch():
    checker = DeterministicRuleChecker()
    case_data = {
        "case_id": "TEST-TRUNK-01",
        "symptom": "Native VLAN mismatch detected on switch trunk link",
        "show_outputs": """
=== Switch1: show log ===
%CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on GigabitEthernet0/1 (1) with Switch2 GigabitEthernet0/1 (10).
"""
    }
    result = checker.evaluate_case(case_data)
    assert result.has_findings is True
    found = any(f.rule_id == "RULE-TRUNK-VLAN" for f in result.findings)
    assert found is True

def test_rule_acl_traffic_drop():
    checker = DeterministicRuleChecker()
    case_data = {
        "case_id": "TEST-ACL-01",
        "symptom": "Traffic to server 10.1.1.50 blocked by firewall ACL",
        "show_outputs": """
=== R1: show access-lists ===
Extended IP access list 101
    10 deny ip any host 10.1.1.50 (42 matches)
    20 permit ip any any (120 matches)
"""
    }
    result = checker.evaluate_case(case_data)
    assert result.has_findings is True
    found = any(f.rule_id == "RULE-ACL-BLOCK" for f in result.findings)
    assert found is True

def test_rule_dhcp_apipa_failure():
    checker = DeterministicRuleChecker()
    case_data = {
        "case_id": "TEST-DHCP-01",
        "symptom": "Client PC cannot reach internet or internal servers via DHCP",
        "show_outputs": """
=== PC-1: ipconfig /all ===
FastEthernet0 Connection:
   Connection-specific DNS Suffix: 
   Physical Address. . . . . . . . . : 0001.42D5.B2A1
   Link-local IPv6 Address . . . . . : FE80::201:42FF:FED5:B2A1
   IPv4 Address. . . . . . . . . . . : 169.254.120.45
   Subnet Mask . . . . . . . . . . . : 255.255.0.0
   Default Gateway . . . . . . . . . : 0.0.0.0
"""
    }
    result = checker.evaluate_case(case_data)
    assert result.has_findings is True
    found = any(f.rule_id == "RULE-DHCP-FAULT" for f in result.findings)
    assert found is True

def test_rule_nat_zero_translations():
    checker = DeterministicRuleChecker()
    case_data = {
        "case_id": "TEST-NAT-01",
        "symptom": "LAN host cannot browse external websites due to NAT failure",
        "show_outputs": """
=== R1: show ip nat statistics ===
Total active translations: 0 (0 static, 0 dynamic, 0 extended)
Outside interfaces: GigabitEthernet0/1
Inside interfaces: GigabitEthernet0/0
Hits: 0  Misses: 15
"""
    }
    result = checker.evaluate_case(case_data)
    assert result.has_findings is True
    found = any(f.rule_id == "RULE-NAT-MISMATCH" for f in result.findings)
    assert found is True

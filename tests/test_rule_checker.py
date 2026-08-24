import pytest
from backend.rule_checker import DeterministicRuleChecker

@pytest.fixture
def checker():
    return DeterministicRuleChecker()

# ------------------------------------------------------------------------------
# 1. Interface Down Rule Tests
# ------------------------------------------------------------------------------
def test_rule_int_down_positive(checker):
    case_data = {
        "case_id": "TEST-INT-001",
        "show_outputs": "=== R1: show ip interface brief ===\nGigabitEthernet0/0.30  192.168.30.1  YES manual administratively down down",
        "device_context": {},
        "topology_notes": "R1 connected to S1",
        "symptom": "Cannot reach server"
    }
    result = checker.evaluate_case(case_data)
    assert result.has_findings is True
    findings = [f for f in result.findings if f.rule_id == "RULE-INT-DOWN"]
    assert len(findings) == 1
    assert findings[0].device == "R1"
    assert findings[0].interface == "GigabitEthernet0/0.30"
    assert findings[0].severity == "HIGH"
    assert findings[0].verified is True

def test_rule_int_down_err_disabled(checker):
    case_data = {
        "case_id": "TEST-INT-002",
        "show_outputs": "=== S1: show interfaces status ===\nFa0/5  Workstation-5  err-disabled 10 auto auto 10/100BaseTX",
        "device_context": {},
        "topology_notes": "S1 port Fa0/5",
        "symptom": "Host cannot connect"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-INT-DOWN"]
    assert len(findings) == 1
    assert "err-disabled" in findings[0].evidence

def test_rule_int_down_negative(checker):
    case_data = {
        "case_id": "TEST-INT-003",
        "show_outputs": "=== R1: show ip interface brief ===\nGigabitEthernet0/0  192.168.1.1  YES manual up up\nGigabitEthernet0/1  10.0.0.1     YES manual up up",
        "device_context": {},
        "topology_notes": "",
        "symptom": "Network works fine"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-INT-DOWN"]
    assert len(findings) == 0

# ------------------------------------------------------------------------------
# 2. Duplicate IP Rule Tests
# ------------------------------------------------------------------------------
def test_rule_dup_ip_positive(checker):
    case_data = {
        "case_id": "TEST-DUP-001",
        "show_outputs": "=== PC-1: ipconfig ===\nIPv4 Address: 192.168.1.50\n\n=== PC-2: ipconfig ===\nIPv4 Address: 192.168.1.50",
        "device_context": {},
        "topology_notes": "Both on Switch S1",
        "symptom": "IP conflict warning"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-DUP-IP"]
    assert len(findings) == 1
    assert findings[0].severity == "CRITICAL"
    assert "192.168.1.50" in findings[0].evidence

def test_rule_dup_ip_negative(checker):
    case_data = {
        "case_id": "TEST-DUP-002",
        "show_outputs": "=== PC-1: ipconfig ===\nIPv4 Address: 192.168.1.10\n\n=== PC-2: ipconfig ===\nIPv4 Address: 192.168.1.20",
        "device_context": {},
        "topology_notes": "",
        "symptom": ""
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-DUP-IP"]
    assert len(findings) == 0

def test_rule_dup_ip_alias_not_duplicate(checker):
    """Verifies that Gig0/0 and GigabitEthernet0/0 on the SAME device are not falsely flagged as duplicate IP."""
    case_data = {
        "case_id": "TEST-DUP-ALIAS",
        "show_outputs": "=== R1: show ip interface brief ===\nGig0/0  192.168.10.1  YES manual up up",
        "device_context": {
            "devices": [
                {
                    "name": "R1",
                    "interfaces": [
                        {"name": "GigabitEthernet0/0", "ip": "192.168.10.1", "mask": "255.255.255.0"}
                    ]
                }
            ]
        },
        "topology_notes": "",
        "symptom": ""
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-DUP-IP"]
    assert len(findings) == 0

# ------------------------------------------------------------------------------
# 3. Subnet Mask & Boundary Rule Tests
# ------------------------------------------------------------------------------
def test_rule_subnet_mask_partition_positive(checker):
    case_data = {
        "case_id": "TEST-MASK-001",
        "show_outputs": "=== R1: interface GigabitEthernet0/0 ===\nip address 192.168.1.1 255.255.255.128\n\n=== PC-A: ipconfig ===\nIPv4 Address: 192.168.1.130\nSubnet Mask: 255.255.255.128",
        "device_context": {},
        "topology_notes": "R1 connected to PC-A",
        "symptom": "Cannot ping gateway"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-SUBNET-MASK"]
    assert len(findings) == 1
    assert "Subnet Boundary Partition" in findings[0].rule_name

def test_rule_subnet_mask_mismatch_positive(checker):
    case_data = {
        "case_id": "TEST-MASK-002",
        "show_outputs": "=== R1: interface GigabitEthernet0/0 ===\nip address 10.1.1.1 255.255.255.0\n\n=== Host-1: ipconfig ===\nIPv4 Address: 10.1.1.200\nSubnet Mask: 255.255.255.128",
        "device_context": {},
        "topology_notes": "",
        "symptom": "Host cannot reach gateway"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-SUBNET-MASK"]
    assert len(findings) == 1
    assert "Inconsistent Subnet Mask" in findings[0].rule_name

# ------------------------------------------------------------------------------
# 4. Gateway Mismatch Rule Tests
# ------------------------------------------------------------------------------
def test_rule_gw_outside_subnet_positive(checker):
    case_data = {
        "case_id": "TEST-GW-001",
        "show_outputs": "=== PC-1: ipconfig ===\nIPv4 Address: 192.168.1.50\nSubnet Mask: 255.255.255.0\nDefault Gateway: 192.168.2.1",
        "device_context": {},
        "topology_notes": "",
        "symptom": "Cannot reach internet"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-GW-MISMATCH"]
    assert len(findings) == 1
    assert "Outside Host Local Subnet" in findings[0].rule_name

def test_rule_gw_unassigned_positive(checker):
    case_data = {
        "case_id": "TEST-GW-002",
        "show_outputs": "=== PC-1: ipconfig ===\nIPv4 Address: 10.10.10.20\nSubnet Mask: 255.255.255.0\nDefault Gateway: 0.0.0.0",
        "device_context": {},
        "topology_notes": "",
        "symptom": "Cannot route packets"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-GW-MISMATCH"]
    assert len(findings) == 1
    assert "Unassigned" in findings[0].rule_name

# ------------------------------------------------------------------------------
# 5. Missing VLAN Rule Tests
# ------------------------------------------------------------------------------
def test_rule_missing_vlan_positive(checker):
    case_data = {
        "case_id": "TEST-VLAN-001",
        "show_outputs": "=== S1: show running-config ===\ninterface FastEthernet0/5\n switchport access vlan 50\n switchport mode access\n\n=== S1: show vlan brief ===\n1    default   active\n10   Sales     active",
        "device_context": {},
        "topology_notes": "",
        "symptom": "Port inactive"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-MISSING-VLAN"]
    assert len(findings) == 1
    assert "VLAN 50" in findings[0].evidence

def test_rule_missing_vlan_negative(checker):
    case_data = {
        "case_id": "TEST-VLAN-002",
        "show_outputs": "=== S1: show running-config ===\ninterface FastEthernet0/1\n switchport access vlan 10\n\n=== S1: show vlan brief ===\n1    default   active\n10   Sales     active",
        "device_context": {},
        "topology_notes": "",
        "symptom": ""
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-MISSING-VLAN"]
    assert len(findings) == 0

# ------------------------------------------------------------------------------
# 6. Missing Route Rule Tests
# ------------------------------------------------------------------------------
def test_rule_missing_route_positive(checker):
    case_data = {
        "case_id": "TEST-ROUT-001",
        "show_outputs": "=== R1: show ip route ===\nCodes: C - connected, S - static\nGateway of last resort is not set\nC 10.1.1.0/24 is directly connected, GigabitEthernet0/0",
        "device_context": {},
        "topology_notes": "R1 connected to R2",
        "symptom": "Host cannot ping 10.2.2.10 on remote branch"
    }
    result = checker.evaluate_case(case_data)
    findings = [f for f in result.findings if f.rule_id == "RULE-MISSING-ROUTE"]
    assert len(findings) == 1
    assert "10.2.2.10" in findings[0].evidence

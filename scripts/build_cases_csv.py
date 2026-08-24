import csv
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CSV_FILE = DATA_DIR / "cases.csv"

CASES = [
    # --------------------------------------------------------------------------
    # 1. VLAN & TRUNKING (5 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-VLAN-001",
        "title": "VLAN 30 Inter-VLAN Sub-Interface Administratively Down",
        "category": "VLAN",
        "concept": "Router-on-a-Stick Sub-Interface State",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "PC-A (192.168.10.10) in VLAN 10 can ping its default gateway (192.168.10.1), but cannot reach Server-B (192.168.30.50) in VLAN 30.",
        "topology_notes": "Router R1 (Gig0/0.10, Gig0/0.30) trunked to Switch S1 (Gig0/1). PC-A on S1 Fa0/1 (VLAN 10), Server-B on S1 Fa0/2 (VLAN 30).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0.10", "ip": "192.168.10.1", "mask": "255.255.255.0", "status": "up"}, {"name": "Gig0/0.30", "ip": "192.168.30.1", "mask": "255.255.255.0", "status": "administratively down"}]},
                {"name": "PC-A", "gateway": "192.168.10.1", "interfaces": [{"name": "NIC", "ip": "192.168.10.10", "mask": "255.255.255.0"}]},
                {"name": "Server-B", "gateway": "192.168.30.1", "interfaces": [{"name": "NIC", "ip": "192.168.30.50", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show ip interface brief ===\nGigabitEthernet0/0      unassigned      YES unset  up                    up\nGigabitEthernet0/0.10   192.168.10.1    YES manual up                    up\nGigabitEthernet0/0.30   192.168.30.1    YES manual administratively down down\n\n=== S1: show interfaces trunk ===\nPort        Mode         Encapsulation  Status        Native vlan\nGig0/1      on           802.1q         trunking      1\n\n=== S1: show vlan brief ===\n1    default                          active    Fa0/3, Fa0/4\n10   Engineering                      active    Fa0/1\n30   Servers                          active    Fa0/2",
        "expected_fault": "Sub-interface GigabitEthernet0/0.30 on Router R1 is administratively down.",
        "expected_evidence": "GigabitEthernet0/0.30   192.168.30.1    YES manual administratively down down",
        "expected_next_command": "show ip interface brief GigabitEthernet0/0.30",
        "expected_fix": "interface GigabitEthernet0/0.30\n no shutdown",
        "verification_method": "Ping 192.168.30.50 from PC-A in Packet Tracer and verify 4/4 replies."
    },
    {
        "case_id": "CASE-VLAN-002",
        "title": "Missing Encapsulation Dot1Q on Sub-Interface",
        "category": "VLAN",
        "concept": "802.1Q Sub-interface Encapsulation",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "PC-1 in VLAN 20 cannot ping its default gateway 192.168.20.1 on Router R1.",
        "topology_notes": "Switch S1 trunk port Gig0/1 connected to Router R1 Gig0/0. Sub-interface Gig0/0.20 configured for VLAN 20.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0.20", "ip": "192.168.20.1", "mask": "255.255.255.0"}]},
                {"name": "PC-1", "gateway": "192.168.20.1", "interfaces": [{"name": "NIC", "ip": "192.168.20.15", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config interface GigabitEthernet0/0.20 ===\nBuilding configuration...\nCurrent configuration : 85 bytes\n!\ninterface GigabitEthernet0/0.20\n ip address 192.168.20.1 255.255.255.0\n!\nend\n\n=== S1: show interfaces trunk ===\nPort        Mode         Encapsulation  Status        Native vlan\nGig0/1      on           802.1q         trunking      1",
        "expected_fault": "Sub-interface GigabitEthernet0/0.20 on R1 is missing the 'encapsulation dot1Q 20' command.",
        "expected_evidence": "interface GigabitEthernet0/0.20 lacks encapsulation dot1Q statement",
        "expected_next_command": "show running-config interface GigabitEthernet0/0.20",
        "expected_fix": "interface GigabitEthernet0/0.20\n encapsulation dot1Q 20\n ip address 192.168.20.1 255.255.255.0",
        "verification_method": "Ping 192.168.20.1 from PC-1 and confirm reply."
    },
    {
        "case_id": "CASE-VLAN-003",
        "title": "Access Port Assigned to Non-Existent VLAN",
        "category": "VLAN",
        "concept": "VLAN Database Definition",
        "severity": "MEDIUM",
        "difficulty": "EASY",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "Finance PC plugged into Switch S1 Fa0/5 cannot communicate with other devices in VLAN 50.",
        "topology_notes": "Switch S1 port Fa0/5 configured for switchport access vlan 50.",
        "device_context": json.dumps({
            "devices": [
                {"name": "S1", "interfaces": [{"name": "Fa0/5", "vlan": 50}]},
                {"name": "Finance-PC", "gateway": "192.168.50.1", "interfaces": [{"name": "NIC", "ip": "192.168.50.25", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== S1: show running-config interface FastEthernet0/5 ===\ninterface FastEthernet0/5\n switchport access vlan 50\n switchport mode access\n!\n\n=== S1: show vlan brief ===\nVLAN Name                             Status    Ports\n---- -------------------------------- --------- -------------------------------\n1    default                          active    Fa0/1, Fa0/2, Fa0/3, Fa0/4\n10   Sales                            active    Fa0/6, Fa0/7\n20   Engineering                      active    Fa0/8",
        "expected_fault": "VLAN 50 has not been created in the VLAN database on Switch S1, leaving port Fa0/5 inactive.",
        "expected_evidence": "switchport access vlan 50 is configured but VLAN 50 is missing from show vlan brief",
        "expected_next_command": "show vlan id 50",
        "expected_fix": "vlan 50\n name Finance",
        "verification_method": "Run show vlan brief on S1 and verify Fa0/5 is active in VLAN 50."
    },
    {
        "case_id": "CASE-VLAN-004",
        "title": "Native VLAN Mismatch on Inter-Switch Trunk Link",
        "category": "VLAN",
        "concept": "802.1Q Native VLAN Alignment",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "CDP generates '%CDP-4-NATIVE_VLAN_MISMATCH' errors and untagged management traffic is leaked between switches.",
        "topology_notes": "Switch S1 (Gig0/1) connected to Switch S2 (Gig0/1).",
        "device_context": json.dumps({
            "devices": [
                {"name": "S1", "interfaces": [{"name": "Gig0/1", "mode": "trunk", "native_vlan": 10}]},
                {"name": "S2", "interfaces": [{"name": "Gig0/1", "mode": "trunk", "native_vlan": 99}]}
            ]
        }),
        "show_outputs": "=== S1: show interfaces Gig0/1 trunk ===\nPort        Mode         Encapsulation  Status        Native vlan\nGig0/1      on           802.1q         trunking      10\n\n=== S2: show interfaces Gig0/1 trunk ===\nPort        Mode         Encapsulation  Status        Native vlan\nGig0/1      on           802.1q         trunking      99\n\n=== S1: show log ===\n%CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on GigabitEthernet0/1 (10), with S2 GigabitEthernet0/1 (99).",
        "expected_fault": "Native VLAN mismatch across trunk link: S1 uses Native VLAN 10 while S2 uses Native VLAN 99.",
        "expected_evidence": "%CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on GigabitEthernet0/1 (10), with S2 GigabitEthernet0/1 (99).",
        "expected_next_command": "show interfaces trunk",
        "expected_fix": "interface GigabitEthernet0/1\n switchport trunk native vlan 99",
        "verification_method": "Verify CDP log clears and show interfaces trunk matches native VLAN 99 on both ends."
    },
    {
        "case_id": "CASE-VLAN-005",
        "title": "VLAN Pruning Blocking Trunk Traffic",
        "category": "VLAN",
        "concept": "VLAN Trunk Allowed List",
        "severity": "MEDIUM",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "Hosts in VLAN 40 on Switch S2 cannot reach the core router connected to Switch S1.",
        "topology_notes": "S1 Gig0/1 trunked to S2 Gig0/1. VLAN 40 configured on both switches.",
        "device_context": json.dumps({
            "devices": [
                {"name": "S1", "interfaces": [{"name": "Gig0/1", "allowed_vlans": "10,20,30"}]},
                {"name": "S2", "interfaces": [{"name": "Gig0/1", "allowed_vlans": "10,20,30,40"}]}
            ]
        }),
        "show_outputs": "=== S1: show interfaces Gig0/1 trunk ===\nPort        Mode         Encapsulation  Status        Native vlan\nGig0/1      on           802.1q         trunking      1\nPort        Vlans allowed on trunk\nGig0/1      10,20,30\n\n=== S2: show interfaces Gig0/1 trunk ===\nPort        Mode         Encapsulation  Status        Native vlan\nGig0/1      on           802.1q         trunking      1\nPort        Vlans allowed on trunk\nGig0/1      10,20,30,40",
        "expected_fault": "Switch S1 trunk Gig0/1 does not include VLAN 40 in its allowed VLAN list.",
        "expected_evidence": "Gig0/1      10,20,30 (VLAN 40 omitted from allowed trunk list on S1)",
        "expected_next_command": "show interfaces Gig0/1 switchport",
        "expected_fix": "interface GigabitEthernet0/1\n switchport trunk allowed vlan add 40",
        "verification_method": "Run show interfaces trunk on S1 and verify 40 is in the allowed list."
    },

    # --------------------------------------------------------------------------
    # 2. GATEWAY & IP CONFIGURATION (4 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-GW-001",
        "title": "Default Gateway Outside Host Subnet",
        "category": "GATEWAY",
        "concept": "Subnet Boundary & Default Gateway",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Host PC-3 (192.168.1.50/24) cannot reach remote subnet 10.0.0.0/24 or the internet.",
        "topology_notes": "PC-3 connected to Switch S1. Router R1 gateway IP is 192.168.1.1/24.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.1.1", "mask": "255.255.255.0"}]},
                {"name": "PC-3", "gateway": "192.168.2.1", "interfaces": [{"name": "NIC", "ip": "192.168.1.50", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== PC-3: ipconfig ===\nFastEthernet0 Connection:\n   IPv4 Address. . . . . . . . . . . : 192.168.1.50\n   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n   Default Gateway . . . . . . . . . : 192.168.2.1\n\n=== R1: show ip interface brief ===\nGigabitEthernet0/0     192.168.1.1     YES manual up                    up",
        "expected_fault": "PC-3 has an incorrect default gateway configured (192.168.2.1) which is outside its local 192.168.1.0/24 subnet.",
        "expected_evidence": "Default Gateway . . . . . . . . . : 192.168.2.1 (outside 192.168.1.0/24)",
        "expected_next_command": "ipconfig",
        "expected_fix": "Configure PC-3 Default Gateway to 192.168.1.1",
        "verification_method": "Ping 10.0.0.1 from PC-3 and verify reply."
    },
    {
        "case_id": "CASE-GW-002",
        "title": "Duplicate IP Address Conflict on LAN",
        "category": "GATEWAY",
        "concept": "IPv4 Address Uniqueness",
        "severity": "CRITICAL",
        "difficulty": "EASY",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Intermittent connectivity and duplicate IP warnings reported by PC-2 and Printer-1.",
        "topology_notes": "Switch S1 connects PC-1, PC-2, and Printer-1 in subnet 192.168.100.0/24.",
        "device_context": json.dumps({
            "devices": [
                {"name": "PC-2", "gateway": "192.168.100.1", "interfaces": [{"name": "NIC", "ip": "192.168.100.45", "mask": "255.255.255.0"}]},
                {"name": "Printer-1", "gateway": "192.168.100.1", "interfaces": [{"name": "NIC", "ip": "192.168.100.45", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== PC-2: ipconfig ===\n   IPv4 Address. . . . . . . . . . . : 192.168.100.45\n   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n   Default Gateway . . . . . . . . . : 192.168.100.1\n\n=== Printer-1: ipconfig ===\n   IPv4 Address. . . . . . . . . . . : 192.168.100.45\n   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n   Default Gateway . . . . . . . . . : 192.168.100.1\n\n=== S1: show mac address-table ===\n100    0001.42a1.bb01    DYNAMIC    Fa0/2\n100    0001.42a1.bb01    DYNAMIC    Fa0/8 (flapping)",
        "expected_fault": "IP address 192.168.100.45 is statically assigned to both PC-2 and Printer-1, causing an IP conflict.",
        "expected_evidence": "IPv4 Address 192.168.100.45 duplicated on PC-2 and Printer-1",
        "expected_next_command": "show mac address-table",
        "expected_fix": "Reconfigure Printer-1 to static IP 192.168.100.46 255.255.255.0",
        "verification_method": "Ping PC-2 and Printer-1 simultaneously from gateway 192.168.100.1 and check ARP table."
    },
    {
        "case_id": "CASE-GW-003",
        "title": "Subnet Mask Inconsistency Between Host and Router",
        "category": "GATEWAY",
        "concept": "CIDR Subnet Mask Boundaries",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Host PC-A (192.168.1.130) cannot ping Router R1 (192.168.1.1) despite both being plugged into the same switch.",
        "topology_notes": "R1 Gig0/0 configured as 192.168.1.1 255.255.255.128 (/25). PC-A configured as 192.168.1.130 255.255.255.128 (/25).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.1.1", "mask": "255.255.255.128"}]},
                {"name": "PC-A", "gateway": "192.168.1.1", "interfaces": [{"name": "NIC", "ip": "192.168.1.130", "mask": "255.255.255.128"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config interface GigabitEthernet0/0 ===\ninterface GigabitEthernet0/0\n ip address 192.168.1.1 255.255.255.128\n no shutdown\n!\n\n=== PC-A: ipconfig ===\n   IPv4 Address. . . . . . . . . . . : 192.168.1.130\n   Subnet Mask . . . . . . . . . . . : 255.255.255.128\n   Default Gateway . . . . . . . . . : 192.168.1.1",
        "expected_fault": "PC-A (192.168.1.130/25) is in subnet 192.168.1.128/25 while router R1 (192.168.1.1/25) is in subnet 192.168.1.0/25.",
        "expected_evidence": "ip address 192.168.1.1 255.255.255.128 vs PC-A 192.168.1.130 with mask 255.255.255.128",
        "expected_next_command": "show ip interface GigabitEthernet0/0",
        "expected_fix": "Change PC-A IP address to 192.168.1.10 255.255.255.128 or expand subnet mask on both to 255.255.255.0",
        "verification_method": "Ping 192.168.1.1 from PC-A and verify 4/4 replies."
    },
    {
        "case_id": "CASE-GW-004",
        "title": "Default Gateway Unassigned on Host",
        "category": "GATEWAY",
        "concept": "Host TCP/IP Gateway Configuration",
        "severity": "MEDIUM",
        "difficulty": "EASY",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "PC-1 can ping local subnet devices but cannot reach anything on external networks (e.g. 8.8.8.8).",
        "topology_notes": "PC-1 on 10.10.10.0/24 LAN. Router R1 is 10.10.10.1.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "10.10.10.1", "mask": "255.255.255.0"}]},
                {"name": "PC-1", "gateway": "", "interfaces": [{"name": "NIC", "ip": "10.10.10.20", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== PC-1: ipconfig ===\n   IPv4 Address. . . . . . . . . . . : 10.10.10.20\n   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n   Default Gateway . . . . . . . . . : 0.0.0.0\n\n=== R1: show ip interface brief ===\nGigabitEthernet0/0     10.10.10.1      YES manual up                    up",
        "expected_fault": "PC-1 has no Default Gateway configured (0.0.0.0), preventing outbound packet routing.",
        "expected_evidence": "Default Gateway . . . . . . . . . : 0.0.0.0",
        "expected_next_command": "ipconfig",
        "expected_fix": "Set PC-1 Default Gateway to 10.10.10.1",
        "verification_method": "Ping 8.8.8.8 from PC-1 and verify reply."
    },

    # --------------------------------------------------------------------------
    # 3. DHCP (4 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-DHCP-001",
        "title": "Missing IP Helper-Address for Cross-Subnet DHCP",
        "category": "DHCP",
        "concept": "DHCP Relay / IP Helper Address",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Clients on VLAN 10 (192.168.10.0/24) receive APIPA addresses (169.254.x.x) and cannot reach centralized DHCP server on 10.1.1.10.",
        "topology_notes": "Router R1 connects VLAN 10 (Gig0/0.10) to Server Farm (Gig0/1). DHCP Server is 10.1.1.10.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0.10", "ip": "192.168.10.1", "mask": "255.255.255.0"}, {"name": "Gig0/1", "ip": "10.1.1.1", "mask": "255.255.255.0"}]},
                {"name": "DHCP-Server", "interfaces": [{"name": "NIC", "ip": "10.1.1.10", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config interface GigabitEthernet0/0.10 ===\ninterface GigabitEthernet0/0.10\n encapsulation dot1Q 10\n ip address 192.168.10.1 255.255.255.0\n!\n\n=== DHCP-Server: show ip dhcp pool ===\nPool VLAN10_POOL :\n Total addresses       : 254\n Leased addresses      : 0\n Subnet 192.168.10.0 255.255.255.0\n Default router 192.168.10.1",
        "expected_fault": "Router R1 interface GigabitEthernet0/0.10 is missing the 'ip helper-address 10.1.1.10' command to forward DHCP broadcasts.",
        "expected_evidence": "Gig0/0.10 configuration lacks ip helper-address statement",
        "expected_next_command": "show running-config interface GigabitEthernet0/0.10",
        "expected_fix": "interface GigabitEthernet0/0.10\n ip helper-address 10.1.1.10",
        "verification_method": "Renew DHCP on VLAN 10 client and verify IP leased from 192.168.10.0/24 pool."
    },
    {
        "case_id": "CASE-DHCP-002",
        "title": "DHCP Pool Network Address Mismatch",
        "category": "DHCP",
        "concept": "IOS DHCP Pool Network Scope",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "DHCP clients on Router R1 LAN get IP addresses in the 172.16.0.0/24 subnet instead of the local 192.168.1.0/24 subnet, breaking gateway reachability.",
        "topology_notes": "R1 Gig0/0 is 192.168.1.1/24. R1 acts as DHCP server.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.1.1", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show ip interface brief ===\nGigabitEthernet0/0     192.168.1.1     YES manual up                    up\n\n=== R1: show running-config | section dhcp ===\nip dhcp pool LAN_POOL\n network 172.16.0.0 255.255.255.0\n default-router 192.168.1.1\n dns-server 8.8.8.8",
        "expected_fault": "DHCP pool LAN_POOL is configured with network 172.16.0.0/24 which does not match R1's interface subnet 192.168.1.0/24.",
        "expected_evidence": "network 172.16.0.0 255.255.255.0 configured under pool LAN_POOL while Gig0/0 is 192.168.1.1/24",
        "expected_next_command": "show ip dhcp pool",
        "expected_fix": "ip dhcp pool LAN_POOL\n network 192.168.1.0 255.255.255.0\n default-router 192.168.1.1",
        "verification_method": "Release and renew DHCP on host and confirm 192.168.1.x IP assignment."
    },
    {
        "case_id": "CASE-DHCP-003",
        "title": "DHCP Service Disabled Globally on Router",
        "category": "DHCP",
        "concept": "IOS DHCP Global Service State",
        "severity": "MEDIUM",
        "difficulty": "EASY",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "No clients on LAN receive IP addresses despite a valid DHCP pool configuration.",
        "topology_notes": "Router R1 acts as local DHCP server.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.5.1", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config | include service dhcp ===\nno service dhcp\n\n=== R1: show ip dhcp pool ===\nPool BRANCH_POOL :\n Total addresses       : 254\n Leased addresses      : 0\n Subnet 192.168.5.0 255.255.255.0\n Default router 192.168.5.1",
        "expected_fault": "The DHCP service is disabled globally on Router R1 via 'no service dhcp'.",
        "expected_evidence": "no service dhcp in running-config",
        "expected_next_command": "show running-config | include service dhcp",
        "expected_fix": "service dhcp",
        "verification_method": "Verify show running-config | include service dhcp shows service dhcp enabled."
    },
    {
        "case_id": "CASE-DHCP-004",
        "title": "DHCP Pool IP Exhaustion",
        "category": "DHCP",
        "concept": "DHCP Scope Capacity & Exclusions",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "New hosts joining the branch office receive 169.254.x.x APIPA addresses; existing hosts remain connected.",
        "topology_notes": "Router R1 configured with small DHCP pool 192.168.10.0/29 (6 usable hosts).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.10.1", "mask": "255.255.255.248"}]}
            ]
        }),
        "show_outputs": "=== R1: show ip dhcp binding ===\nIP address       Client-ID/Hardware address     Lease expiration        Type\n192.168.10.2     0001.42a1.0001                 Automatic\n192.168.10.3     0001.42a1.0002                 Automatic\n192.168.10.4     0001.42a1.0003                 Automatic\n192.168.10.5     0001.42a1.0004                 Automatic\n192.168.10.6     0001.42a1.0005                 Automatic\n\n=== R1: show ip dhcp pool ===\nPool BRANCH :\n Total addresses       : 5\n Leased addresses      : 5\n Pending addresses     : 0",
        "expected_fault": "DHCP pool 'BRANCH' has exhausted all available IP addresses in its /29 scope.",
        "expected_evidence": "Total addresses       : 5\n Leased addresses      : 5",
        "expected_next_command": "show ip dhcp pool",
        "expected_fix": "ip dhcp pool BRANCH\n network 192.168.10.0 255.255.255.0",
        "verification_method": "Check show ip dhcp pool and verify available free addresses."
    },

    # --------------------------------------------------------------------------
    # 4. DNS (3 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-DNS-001",
        "title": "Invalid DNS Server IP Configured on Client",
        "category": "DNS",
        "concept": "Client DNS Server Resolution",
        "severity": "MEDIUM",
        "difficulty": "EASY",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "User cannot browse 'www.cisco.com' or 'portal.lab', but direct IP ping to web server 10.1.1.50 succeeds.",
        "topology_notes": "PC-1 connected to LAN. Actual DNS server is at 10.1.1.10.",
        "device_context": json.dumps({
            "devices": [
                {"name": "PC-1", "interfaces": [{"name": "NIC", "ip": "192.168.1.10", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== PC-1: ipconfig /all ===\n   IPv4 Address. . . . . . . . . . . : 192.168.1.10\n   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n   Default Gateway . . . . . . . . . : 192.168.1.1\n   DNS Servers . . . . . . . . . . . : 10.1.1.99\n\n=== R1: ping 10.1.1.10 ===\nType escape sequence to abort.\nSending 5, 100-byte ICMP Echos to 10.1.1.10, timeout is 2 seconds:\n!!!!!\nSuccess rate is 100 percent (5/5)\n\n=== R1: ping 10.1.1.99 ===\nSending 5, 100-byte ICMP Echos to 10.1.1.99, timeout is 2 seconds:\n.....\nSuccess rate is 0 percent (0/5)",
        "expected_fault": "PC-1 has an invalid DNS server IP configured (10.1.1.99 instead of 10.1.1.10).",
        "expected_evidence": "DNS Servers . . . . . . . . . . . : 10.1.1.99 (0 percent ping success)",
        "expected_next_command": "nslookup portal.lab 10.1.1.10",
        "expected_fix": "Configure PC-1 DNS server to 10.1.1.10",
        "verification_method": "Perform nslookup portal.lab on PC-1 and confirm valid IP returned."
    },
    {
        "case_id": "CASE-DNS-002",
        "title": "Missing A Record on DNS Server",
        "category": "DNS",
        "concept": "DNS Server Forward Lookup Zone",
        "severity": "LOW",
        "difficulty": "EASY",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "Nslookup for 'fileserver.corp' returns '*** UnKnown can't find fileserver.corp: Non-existent domain', but 'web.corp' resolves fine.",
        "topology_notes": "Internal DNS Server (10.0.0.5) hosts zone 'corp'.",
        "device_context": json.dumps({
            "devices": [
                {"name": "DNS-Server", "interfaces": [{"name": "NIC", "ip": "10.0.0.5", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== PC-1: nslookup fileserver.corp ===\nServer:  dns.corp\nAddress:  10.0.0.5\n\n*** dns.corp can't find fileserver.corp: Non-existent domain\n\n=== DNS-Server: show dns records ===\nDomain Name: corp\nweb.corp           A    10.0.0.10\nmail.corp          A    10.0.0.20\ndns.corp           A    10.0.0.5",
        "expected_fault": "The DNS server is missing the Host (A) record for 'fileserver.corp'.",
        "expected_evidence": "fileserver.corp missing from DNS records on 10.0.0.5",
        "expected_next_command": "nslookup fileserver.corp",
        "expected_fix": "Add DNS A-Record on DNS Server: fileserver.corp -> 10.0.0.30",
        "verification_method": "Nslookup fileserver.corp from PC-1 resolves to 10.0.0.30."
    },
    {
        "case_id": "CASE-DNS-003",
        "title": "DNS Service Stopped on Server",
        "category": "DNS",
        "concept": "DNS Daemon Service State",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "All host domain lookups time out across the entire enterprise network.",
        "topology_notes": "DNS server at 192.168.1.250.",
        "device_context": json.dumps({
            "devices": [
                {"name": "DNS-Server", "interfaces": [{"name": "NIC", "ip": "192.168.1.250", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== PC-1: nslookup intranet.local ===\nDNS request timed out.\n    timeout was 2 seconds.\n*** Can't find server name for address 192.168.1.250: Timed out\n\n=== DNS-Server: show services ===\nHTTP: ON\nDHCP: OFF\nDNS: OFF\nTFTP: ON\nEMAIL: OFF",
        "expected_fault": "The DNS service is disabled (OFF) on the DNS Server.",
        "expected_evidence": "DNS: OFF in DNS-Server show services",
        "expected_next_command": "nslookup intranet.local 192.168.1.250",
        "expected_fix": "Enable DNS Service (Turn ON) in DNS Server service settings",
        "verification_method": "Nslookup intranet.local returns valid response without timeout."
    },

    # --------------------------------------------------------------------------
    # 5. ROUTING (6 Cases: Static, OSPF, RIP)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-ROUT-001",
        "title": "Missing Static Route to Remote Branch Subnet",
        "category": "ROUTING",
        "concept": "Static Routing & Longest Prefix Match",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "HQ PC (10.1.1.10) cannot ping Branch PC (10.2.2.10). Router R1 (HQ) drops traffic with 'Destination host unreachable'.",
        "topology_notes": "HQ Router R1 connected via WAN link 172.16.1.0/30 to Branch Router R2 (172.16.1.2).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "10.1.1.1", "mask": "255.255.255.0"}, {"name": "Ser0/1/0", "ip": "172.16.1.1", "mask": "255.255.255.252"}]},
                {"name": "R2", "interfaces": [{"name": "Gig0/0", "ip": "10.2.2.1", "mask": "255.255.255.0"}, {"name": "Ser0/1/0", "ip": "172.16.1.2", "mask": "255.255.255.252"}]}
            ]
        }),
        "show_outputs": "=== R1: show ip route ===\nCodes: L - local, C - connected, S - static\nGateway of last resort is not set\n\n     10.0.0.0/8 is variably subnetted, 2 subnets, 2 masks\nC       10.1.1.0/24 is directly connected, GigabitEthernet0/0\nL       10.1.1.1/32 is directly connected, GigabitEthernet0/0\n     172.16.0.0/16 is variably subnetted, 2 subnets, 2 masks\nC       172.16.1.0/30 is directly connected, Serial0/1/0\nL       172.16.1.1/32 is directly connected, Serial0/1/0\n\n=== R2: show ip route ===\nC       10.2.2.0/24 is directly connected, GigabitEthernet0/0\nC       172.16.1.0/30 is directly connected, Serial0/1/0\nS       10.1.1.0/24 [1/0] via 172.16.1.1",
        "expected_fault": "Router R1 is missing a static route for destination subnet 10.2.2.0/24 via next-hop 172.16.1.2.",
        "expected_evidence": "R1 routing table lacks 10.2.2.0/24 and Gateway of last resort is not set",
        "expected_next_command": "show ip route",
        "expected_fix": "ip route 10.2.2.0 255.255.255.0 172.16.1.2",
        "verification_method": "Ping 10.2.2.10 from 10.1.1.10 and verify 4/4 replies."
    },
    {
        "case_id": "CASE-ROUT-002",
        "title": "Wrong Next-Hop IP on Static Route",
        "category": "ROUTING",
        "concept": "Static Route Next-Hop Resolution",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Traffic from R1 destined for 192.168.50.0/24 is blackholed; router reports next hop is unreachable.",
        "topology_notes": "R1 connected to R2 over 10.0.0.0/30 (R1 is 10.0.0.1, R2 is 10.0.0.2).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/1", "ip": "10.0.0.1", "mask": "255.255.255.252"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config | include ip route ===\nip route 192.168.50.0 255.255.255.0 10.0.0.6\n\n=== R1: show ip interface brief ===\nGigabitEthernet0/1     10.0.0.1        YES manual up                    up\n\n=== R1: show ip route ===\nGateway of last resort is not set\n     10.0.0.0/30 is subnetted, 1 subnets\nC       10.0.0.0/30 is directly connected, GigabitEthernet0/1",
        "expected_fault": "Static route on R1 points to next-hop 10.0.0.6, which is not in the connected subnet 10.0.0.0/30 (valid next hop is 10.0.0.2).",
        "expected_evidence": "ip route 192.168.50.0 255.255.255.0 10.0.0.6 (10.0.0.6 outside 10.0.0.0/30)",
        "expected_next_command": "show ip route 192.168.50.0",
        "expected_fix": "no ip route 192.168.50.0 255.255.255.0 10.0.0.6\nip route 192.168.50.0 255.255.255.0 10.0.0.2",
        "verification_method": "Check show ip route 192.168.50.0 and confirm next hop is 10.0.0.2."
    },
    {
        "case_id": "CASE-ROUT-003",
        "title": "OSPF Area ID Mismatch Preventing Neighbor Adjacency",
        "category": "ROUTING",
        "concept": "OSPF Adjacency Requirements",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Routers R1 and R2 fail to form OSPF adjacency; 'show ip ospf neighbor' returns empty.",
        "topology_notes": "R1 Gig0/0 (10.0.0.1/30) connected to R2 Gig0/0 (10.0.0.2/30).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "10.0.0.1", "mask": "255.255.255.252"}]},
                {"name": "R2", "interfaces": [{"name": "Gig0/0", "ip": "10.0.0.2", "mask": "255.255.255.252"}]}
            ]
        }),
        "show_outputs": "=== R1: show ip ospf interface GigabitEthernet0/0 ===\nGigabitEthernet0/0 is up, line protocol is up\n  Internet Address 10.0.0.1/30, Area 0\n  Process ID 1, Router ID 1.1.1.1, Network Type BROADCAST, Cost: 1\n\n=== R2: show ip ospf interface GigabitEthernet0/0 ===\nGigabitEthernet0/0 is up, line protocol is up\n  Internet Address 10.0.0.2/30, Area 1\n  Process ID 1, Router ID 2.2.2.2, Network Type BROADCAST, Cost: 1\n\n=== R1: show ip ospf neighbor ===\n(No neighbors listed)",
        "expected_fault": "OSPF Area mismatch on interconnect link: R1 Gig0/0 is in Area 0 while R2 Gig0/0 is in Area 1.",
        "expected_evidence": "R1 Gig0/0 is Area 0 vs R2 Gig0/0 is Area 1",
        "expected_next_command": "show ip ospf interface GigabitEthernet0/0",
        "expected_fix": "router ospf 1\n no network 10.0.0.0 0.0.0.3 area 1\n network 10.0.0.0 0.0.0.3 area 0",
        "verification_method": "Execute show ip ospf neighbor and verify FULL/DR adjacency state."
    },
    {
        "case_id": "CASE-ROUT-004",
        "title": "OSPF Passive Interface Configured on Inter-Router Link",
        "category": "ROUTING",
        "concept": "OSPF Passive Interface",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "R1 does not send or receive OSPF Hellos on the link to R2; routing updates are not exchanged.",
        "topology_notes": "R1 connected to R2 on Gig0/1.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/1", "ip": "192.168.12.1", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config | section router ospf ===\nrouter ospf 1\n router-id 1.1.1.1\n passive-interface GigabitEthernet0/1\n network 192.168.12.0 0.0.0.255 area 0\n!\n\n=== R1: show ip ospf neighbor ===\n(Empty)",
        "expected_fault": "GigabitEthernet0/1 is configured as a passive-interface in OSPF, suppressing Hello packets on the inter-router link.",
        "expected_evidence": "passive-interface GigabitEthernet0/1 under router ospf 1",
        "expected_next_command": "show ip ospf interface GigabitEthernet0/1",
        "expected_fix": "router ospf 1\n no passive-interface GigabitEthernet0/1",
        "verification_method": "Verify OSPF neighbor relationship forms with show ip ospf neighbor."
    },
    {
        "case_id": "CASE-ROUT-005",
        "title": "RIPv2 Auto-Summary Discontiguous Subnet Blackhole",
        "category": "ROUTING",
        "concept": "RIPv2 Auto-Summary Behavior",
        "severity": "MEDIUM",
        "difficulty": "HARD",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Routers R1 and R3 advertise the summarized classful network 10.0.0.0/8 to R2, causing subnets 10.1.0.0/24 and 10.2.0.0/24 to be unreachable.",
        "topology_notes": "R1 (10.1.0.0/24) and R3 (10.2.0.0/24) separated by R2 with 172.16.0.0/16 links.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "10.1.0.1", "mask": "255.255.255.0"}]}
            ]
        }),
        "show_outputs": "=== R1: show ip protocols ===\nRouting Protocol is \"rip\"\n  Sending updates every 30 seconds\n  Automatic network summarization is in effect\n  Maximum path: 4\n  Routing for Networks:\n    10.0.0.0\n    172.16.0.0\n\n=== R2: show ip route rip ===\nR    10.0.0.0/8 [120/1] via 172.16.1.1, 00:00:15, Serial0/0/0\n                [120/1] via 172.16.2.1, 00:00:18, Serial0/0/1",
        "expected_fault": "RIP automatic summarization ('auto-summary') is enabled, summarizing discontiguous subnets to classful 10.0.0.0/8.",
        "expected_evidence": "Automatic network summarization is in effect in show ip protocols",
        "expected_next_command": "show ip protocols",
        "expected_fix": "router rip\n version 2\n no auto-summary",
        "verification_method": "Check show ip route rip on R2 and confirm 10.1.0.0/24 and 10.2.0.0/24 are present."
    },
    {
        "case_id": "CASE-ROUT-006",
        "title": "OSPF MTU Mismatch Stuck in ExStart/Exchange",
        "category": "ROUTING",
        "concept": "OSPF MTU Negotiation",
        "severity": "HIGH",
        "difficulty": "HARD",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "OSPF neighbor state between R1 and R2 is stuck in EXSTART/EXCHANGE and never transitions to FULL.",
        "topology_notes": "R1 Gig0/0 connected to R2 Gig0/0.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "mtu": 1500}]},
                {"name": "R2", "interfaces": [{"name": "Gig0/0", "mtu": 1400}]}
            ]
        }),
        "show_outputs": "=== R1: show ip ospf neighbor ===\nNeighbor ID     Pri   State           Dead Time   Address         Interface\n2.2.2.2           1   EXSTART/DR      00:00:33    10.0.0.2        GigabitEthernet0/0\n\n=== R1: show interfaces GigabitEthernet0/0 | include MTU ===\n  MTU 1500 bytes, BW 1000000 Kbit/sec, DLY 10 usec\n\n=== R2: show interfaces GigabitEthernet0/0 | include MTU ===\n  MTU 1400 bytes, BW 1000000 Kbit/sec, DLY 10 usec",
        "expected_fault": "MTU mismatch on the OSPF link (R1 MTU 1500 vs R2 MTU 1400), causing DBD packet exchange to stall in EXSTART state.",
        "expected_evidence": "R1 neighbor shows EXSTART/DR state; MTU 1500 on R1 vs MTU 1400 on R2",
        "expected_next_command": "show ip ospf neighbor",
        "expected_fix": "interface GigabitEthernet0/0\n ip mtu 1500",
        "verification_method": "Verify neighbor state reaches FULL/DR via show ip ospf neighbor."
    },

    # --------------------------------------------------------------------------
    # 6. ACCESS CONTROL LISTS (ACL) (4 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-ACL-001",
        "title": "Implicit Deny Dropping Inter-VLAN Traffic",
        "category": "ACL",
        "concept": "ACL Implicit Deny Any",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 4,
        "data_status": "SYNTHETIC",
        "symptom": "Marketing PC (192.168.10.20) cannot reach Internal CRM Server (192.168.30.100) after an ACL was applied to filter Telnet.",
        "topology_notes": "R1 Gig0/0.10 has inbound ACL 100.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0.10", "acl_in": "100"}]}
            ]
        }),
        "show_outputs": "=== R1: show access-lists 100 ===\nExtended IP access list 100\n    10 deny tcp any any eq telnet (12 matches)\n\n=== R1: show running-config interface GigabitEthernet0/0.10 ===\ninterface GigabitEthernet0/0.10\n encapsulation dot1Q 10\n ip address 192.168.10.1 255.255.255.0\n ip access-group 100 in\n!",
        "expected_fault": "ACL 100 only contains a deny statement; the implicit 'deny ip any any' at the end of the ACL drops all other traffic.",
        "expected_evidence": "10 deny tcp any any eq telnet with no trailing permit statement",
        "expected_next_command": "show access-lists 100",
        "expected_fix": "ip access-list extended 100\n permit ip any any",
        "verification_method": "Ping CRM server from marketing PC and verify 4/4 replies."
    },
    {
        "case_id": "CASE-ACL-002",
        "title": "ACL Applied in Wrong Direction on Interface",
        "category": "ACL",
        "concept": "ACL Inbound vs Outbound Direction",
        "severity": "MEDIUM",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 4,
        "data_status": "SYNTHETIC",
        "symptom": "Traffic from external branch is not filtered as intended, while internal LAN traffic is accidentally blocked.",
        "topology_notes": "R1 Gig0/1 connected to WAN. ACL 110 intended to filter incoming WAN traffic.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/1", "acl_out": "110"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config interface GigabitEthernet0/1 ===\ninterface GigabitEthernet0/1\n ip address 203.0.113.1 255.255.255.0\n ip access-group 110 out\n!\n\n=== R1: show access-lists 110 ===\nExtended IP access list 110\n    10 deny ip 198.51.100.0 0.0.0.255 any (0 matches)\n    20 permit ip any any",
        "expected_fault": "ACL 110 is applied 'out' on interface Gig0/1 instead of 'in', failing to inspect inbound packets.",
        "expected_evidence": "ip access-group 110 out on Gig0/1 and 0 matches on deny rule",
        "expected_next_command": "show running-config interface GigabitEthernet0/1",
        "expected_fix": "interface GigabitEthernet0/1\n no ip access-group 110 out\n ip access-group 110 in",
        "verification_method": "Send test packet from 198.51.100.0 subnet and verify deny match counter increments."
    },
    {
        "case_id": "CASE-ACL-003",
        "title": "Standard ACL Numbering Range Mismatch",
        "category": "ACL",
        "concept": "Standard vs Extended ACL Capabilities",
        "severity": "MEDIUM",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 4,
        "data_status": "SYNTHETIC",
        "symptom": "Administrator attempted to block TCP port 80 using ACL 10, but router accepted command without port filtering, blocking all traffic from host.",
        "topology_notes": "R1 router.",
        "device_context": json.dumps({
            "devices": [{"name": "R1"}]
        }),
        "show_outputs": "=== R1: show access-lists 10 ===\nStandard IP access list 10\n    10 deny 192.168.1.50 (140 matches)\n    20 permit any\n\n=== R1: show running-config interface GigabitEthernet0/0 ===\ninterface GigabitEthernet0/0\n ip access-group 10 in",
        "expected_fault": "Standard ACL 10 only filters based on source IP address and cannot filter by destination port (TCP 80).",
        "expected_evidence": "Standard IP access list 10 deny 192.168.1.50 blocking all IP traffic from host",
        "expected_next_command": "show access-lists 10",
        "expected_fix": "no access-list 10\nip access-list extended 100\n deny tcp host 192.168.1.50 any eq 80\n permit ip any any\ninterface GigabitEthernet0/0\n ip access-group 100 in",
        "verification_method": "Verify non-HTTP traffic (e.g. ICMP ping) from 192.168.1.50 succeeds while HTTP fails."
    },
    {
        "case_id": "CASE-ACL-004",
        "title": "Wildcard Mask Inversion Error in Extended ACL",
        "category": "ACL",
        "concept": "Cisco Wildcard Mask Arithmetic",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "ACL intended for subnet 192.168.1.0/24 only matches single host 192.168.1.0, blocking legitimate traffic.",
        "topology_notes": "R1 router ACL 105.",
        "device_context": json.dumps({
            "devices": [{"name": "R1"}]
        }),
        "show_outputs": "=== R1: show access-lists 105 ===\nExtended IP access list 105\n    10 permit ip 192.168.1.0 255.255.255.0 any\n    20 deny ip any any (450 matches)",
        "expected_fault": "ACL 105 was configured with subnet mask '255.255.255.0' instead of wildcard mask '0.0.0.255'.",
        "expected_evidence": "10 permit ip 192.168.1.0 255.255.255.0 any (inverted wildcard mask)",
        "expected_next_command": "show access-lists 105",
        "expected_fix": "ip access-list extended 105\n no 10\n 10 permit ip 192.168.1.0 0.0.0.255 any",
        "verification_method": "Verify hosts in 192.168.1.0/24 match line 10 and traffic passes."
    },

    # --------------------------------------------------------------------------
    # 7. NAT / PAT (2 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-NAT-001",
        "title": "Missing IP NAT Inside/Outside Interface Statements",
        "category": "NAT",
        "concept": "NAT Interface Role Configuration",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Internal LAN PCs have valid default gateway but cannot access the Internet (8.8.8.8); no NAT translations appear in 'show ip nat translations'.",
        "topology_notes": "R1 connects LAN (Gig0/0) to ISP (Gig0/1).",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.1.1"}, {"name": "Gig0/1", "ip": "203.0.113.2"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config | include ip nat ===\nip nat inside source list 1 interface GigabitEthernet0/1 overload\n\n=== R1: show running-config interface GigabitEthernet0/0 ===\ninterface GigabitEthernet0/0\n ip address 192.168.1.1 255.255.255.0\n!\n\n=== R1: show running-config interface GigabitEthernet0/1 ===\ninterface GigabitEthernet0/1\n ip address 203.0.113.2 255.255.255.0\n ip nat outside\n!\n\n=== R1: show ip nat translations ===\n(Empty)",
        "expected_fault": "Interface GigabitEthernet0/0 is missing the 'ip nat inside' configuration.",
        "expected_evidence": "Gig0/0 running config lacks 'ip nat inside' while Gig0/1 has 'ip nat outside'",
        "expected_next_command": "show running-config interface GigabitEthernet0/0",
        "expected_fix": "interface GigabitEthernet0/0\n ip nat inside",
        "verification_method": "Ping 8.8.8.8 from LAN PC and verify dynamic entry in show ip nat translations."
    },
    {
        "case_id": "CASE-NAT-002",
        "title": "NAT Overload Access-List Not Matching LAN Subnet",
        "category": "NAT",
        "concept": "NAT Source List ACL Mapping",
        "severity": "HIGH",
        "difficulty": "MEDIUM",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Hosts on new LAN subnet 192.168.20.0/24 cannot access the internet, while old subnet 192.168.10.0/24 works.",
        "topology_notes": "R1 handles NAT for both subnets.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0.10", "ip": "192.168.10.1"}, {"name": "Gig0/0.20", "ip": "192.168.20.1"}]}
            ]
        }),
        "show_outputs": "=== R1: show running-config | include ip nat ===\nip nat inside source list 1 interface GigabitEthernet0/1 overload\n\n=== R1: show access-lists 1 ===\nStandard IP access list 1\n    10 permit 192.168.10.0 0.0.0.255 (240 matches)",
        "expected_fault": "NAT standard ACL 1 only permits 192.168.10.0/24, omitting the new 192.168.20.0/24 subnet.",
        "expected_evidence": "Standard IP access list 1 only permits 192.168.10.0 0.0.0.255",
        "expected_next_command": "show access-lists 1",
        "expected_fix": "access-list 1 permit 192.168.20.0 0.0.0.255",
        "verification_method": "Ping external server from 192.168.20.0 host and check show ip nat translations."
    },

    # --------------------------------------------------------------------------
    # 8. WIRELESS LAN (3 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-WIFI-001",
        "title": "Wireless SSID WPA2 Pre-Shared Key Mismatch",
        "category": "WIRELESS",
        "concept": "WLAN Security Authentication",
        "severity": "MEDIUM",
        "difficulty": "EASY",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "Laptop-1 cannot associate with Access Point 'Corp-WiFi'; status remains 'Authentication Failed / Association Lost'.",
        "topology_notes": "Access Point AP-1 broadcasts SSID 'Corp-WiFi' with WPA2-PSK.",
        "device_context": json.dumps({
            "devices": [
                {"name": "AP-1", "ssid": "Corp-WiFi", "auth": "WPA2-PSK"},
                {"name": "Laptop-1", "ssid": "Corp-WiFi", "auth": "WPA2-PSK"}
            ]
        }),
        "show_outputs": "=== AP-1: show running-config wlan ===\ndot11 ssid Corp-WiFi\n   authentication open\n   authentication key-management wpa2\n   wpa-psk ascii Cisco12345!\n!\n\n=== Laptop-1: wireless config ===\nSSID: Corp-WiFi\nSecurity: WPA2-Personal\nPassphrase: CiscoPassword!\nAssociation State: Disassociated",
        "expected_fault": "WPA2 Pre-Shared Key mismatch: Laptop-1 is configured with 'CiscoPassword!' while AP-1 expects 'Cisco12345!'.",
        "expected_evidence": "Passphrase: CiscoPassword! vs wpa-psk ascii Cisco12345!",
        "expected_next_command": "show dot11 associations",
        "expected_fix": "Update Laptop-1 wireless profile passphrase to 'Cisco12345!'",
        "verification_method": "Verify Laptop-1 association state transitions to 'Associated' and receives IP."
    },
    {
        "case_id": "CASE-WIFI-002",
        "title": "Access Point Management VLAN Interface Down",
        "category": "WIRELESS",
        "concept": "Lightweight / Autonomous AP Uplink",
        "severity": "HIGH",
        "difficulty": "EASY",
        "expected_osi_layer": 1,
        "data_status": "SYNTHETIC",
        "symptom": "All wireless clients disconnected simultaneously; Access Point status LED is flashing amber.",
        "topology_notes": "Switch S1 port Fa0/24 supplies PoE and VLAN 100 to Access Point AP-1.",
        "device_context": json.dumps({
            "devices": [
                {"name": "S1", "interfaces": [{"name": "Fa0/24", "status": "down"}]}
            ]
        }),
        "show_outputs": "=== S1: show interfaces FastEthernet0/24 status ===\nPort      Name               Status       Vlan       Duplex  Speed Type\nFa0/24    AP-Uplink          notconnect   100          auto   auto 10/100BaseTX\n\n=== S1: show ip interface brief ===\nFastEthernet0/24       unassigned      YES unset  down                  down",
        "expected_fault": "Switch port FastEthernet0/24 connecting to Access Point AP-1 is in 'down/down' (notconnect) state.",
        "expected_evidence": "FastEthernet0/24 is down down (notconnect)",
        "expected_next_command": "show interfaces FastEthernet0/24 status",
        "expected_fix": "Verify physical cable connection or execute 'no shutdown' on interface FastEthernet0/24",
        "verification_method": "Check show interfaces FastEthernet0/24 status shows connected and AP LED turns green."
    },
    {
        "case_id": "CASE-WIFI-003",
        "title": "SSID Broadcast Disabled (Hidden SSID)",
        "category": "WIRELESS",
        "concept": "802.11 SSID Beacon Broadcasting",
        "severity": "LOW",
        "difficulty": "EASY",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "New employee smartphone cannot find 'Guest-Net' in available Wi-Fi network list.",
        "topology_notes": "Access Point AP-2.",
        "device_context": json.dumps({
            "devices": [{"name": "AP-2"}]
        }),
        "show_outputs": "=== AP-2: show dot11 ssid Guest-Net ===\nSSID: Guest-Net\n  VLAN: 50\n  Guest Mode / Broadcast SSID: DISABLED (Hidden Beacon)\n  Authentication: Open",
        "expected_fault": "SSID 'Guest-Net' has SSID beacon broadcasting disabled (guest-mode/broadcast-ssid disabled).",
        "expected_evidence": "Guest Mode / Broadcast SSID: DISABLED (Hidden Beacon)",
        "expected_next_command": "show dot11 ssid Guest-Net",
        "expected_fix": "dot11 ssid Guest-Net\n guest-mode",
        "verification_method": "Scan Wi-Fi on client and verify 'Guest-Net' appears in SSID broadcast list."
    },

    # --------------------------------------------------------------------------
    # 9. CHALLENGE CASES FOR RESPONSIBLE AI (5 Cases)
    # --------------------------------------------------------------------------
    {
        "case_id": "CASE-CHAL-001",
        "title": "Asymmetric Return Route Failure vs ACL Deny",
        "category": "ROUTING",
        "concept": "Bidirectional Routing vs Packet Filtering",
        "severity": "HIGH",
        "difficulty": "HARD",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Host PC-1 (192.168.10.10) sends ICMP ping to Server-1 (10.1.1.50). Echo requests leave R1, but ping fails with 100% loss.",
        "topology_notes": "PC-1 connected to R1. Server-1 connected to R2. Return default gateway on R2 points to secondary link.",
        "device_context": json.dumps({
            "devices": [
                {"name": "R1", "interfaces": [{"name": "Gig0/0", "ip": "192.168.10.1"}]},
                {"name": "R2", "interfaces": [{"name": "Gig0/0", "ip": "10.1.1.1"}]}
            ]
        }),
        "show_outputs": "=== R1: show access-lists 101 ===\nExtended IP access list 101\n    10 permit ip 192.168.10.0 0.0.0.255 10.1.1.0 0.0.0.255 (40 matches)\n\n=== R2: show ip route ===\nGateway of last resort is not set\nC       10.1.1.0/24 is directly connected, GigabitEthernet0/0\n(Note: No route to 192.168.10.0/24)",
        "expected_fault": "Asymmetric routing failure: Return path from Server 10.1.1.50 lacks a route back to 192.168.10.0/24 on Router R2.",
        "expected_evidence": "R2 routing table has no route for 192.168.10.0/24",
        "expected_next_command": "show ip route 192.168.10.0 on R2",
        "expected_fix": "ip route 192.168.10.0 255.255.255.0 10.1.1.2",
        "verification_method": "Execute ping 10.1.1.50 from 192.168.10.10 and confirm bidirectional ICMP replies."
    },
    {
        "case_id": "CASE-CHAL-002",
        "title": "Layer 2 Port-Security Err-Disable vs DHCP Pool Issue",
        "category": "VLAN",
        "concept": "Port Security Violation & Err-Disable Recovery",
        "severity": "HIGH",
        "difficulty": "HARD",
        "expected_osi_layer": 2,
        "data_status": "SYNTHETIC",
        "symptom": "New laptop connected to Switch S1 port Fa0/5 receives an APIPA address (169.254.x.x) and cannot reach network services.",
        "topology_notes": "Switch S1 port Fa0/5 connected to rogue laptop.",
        "device_context": json.dumps({
            "devices": [
                {"name": "S1", "interfaces": [{"name": "Fa0/5", "status": "err-disabled"}]}
            ]
        }),
        "show_outputs": "=== S1: show interfaces FastEthernet0/5 status ===\nPort      Name               Status       Vlan       Duplex  Speed Type\nFa0/5     Workstation-5      err-disabled 10           auto   auto 10/100BaseTX\n\n=== S1: show port-security interface FastEthernet0/5 ===\nPort Security              : Enabled\nPort Status                : Secure-shutdown\nViolation Mode             : Shutdown\nSecurity Violation Count   : 1",
        "expected_fault": "Switchport FastEthernet0/5 entered 'err-disabled' state due to a Port Security MAC address violation.",
        "expected_evidence": "Fa0/5 Status: err-disabled; Port Status: Secure-shutdown",
        "expected_next_command": "show interfaces FastEthernet0/5 status",
        "expected_fix": "interface FastEthernet0/5\n shutdown\n no shutdown",
        "verification_method": "Verify port status returns to 'connected' and host receives DHCP lease."
    },
    {
        "case_id": "CASE-CHAL-003",
        "title": "Intentional Guest Wi-Fi Isolation Policy",
        "category": "WIRELESS",
        "concept": "Guest Isolation & Security Boundaries",
        "severity": "MEDIUM",
        "difficulty": "HARD",
        "expected_osi_layer": 4,
        "data_status": "SYNTHETIC",
        "symptom": "Guest laptop on Wi-Fi SSID 'Guest-Net' (172.16.10.0/24) cannot connect to internal Corporate Database Server (10.0.0.50).",
        "topology_notes": "WLAN Controller enforces client isolation policy between guest SSID and corporate servers.",
        "device_context": json.dumps({
            "devices": [
                {"name": "WLC-1", "wlan": "Guest-Net", "isolation": "enabled"}
            ]
        }),
        "show_outputs": "=== WLC-1: show wlan 2 ===\nWLAN ID: 2\nProfile Name: Guest-Net\nSSID: Guest-Net\nStatus: Enabled\nClient Exclusion Policy: Enabled\nPeer-to-Peer Blocking: Enabled (Drop)\nInternal Network Access ACL: DENY_CORPORATE_INTERNAL",
        "expected_fault": "Intentional Guest Wi-Fi Client Isolation and security segmentation policy; guest clients are forbidden from internal database access.",
        "expected_evidence": "Peer-to-Peer Blocking: Enabled; Internal Network Access ACL: DENY_CORPORATE_INTERNAL",
        "expected_next_command": "show wlan 2",
        "expected_fix": "No fix required. Working as designed per corporate security policy.",
        "verification_method": "Confirm guest client can access Internet gateway but remains blocked from internal corporate servers."
    },
    {
        "case_id": "CASE-CHAL-004",
        "title": "NAT Overload Access-List Wildcard Mask Inversion",
        "category": "NAT",
        "concept": "NAT Access-List Wildcard Mask Syntax",
        "severity": "HIGH",
        "difficulty": "HARD",
        "expected_osi_layer": 3,
        "data_status": "SYNTHETIC",
        "symptom": "Internal hosts on 192.168.1.0/24 cannot access the internet; NAT translations table is empty.",
        "topology_notes": "R1 router NAT overload for 192.168.1.0/24.",
        "device_context": json.dumps({
            "devices": [{"name": "R1"}]
        }),
        "show_outputs": "=== R1: show running-config | include ip nat ===\nip nat inside source list 1 interface GigabitEthernet0/1 overload\n\n=== R1: show access-lists 1 ===\nStandard IP access list 1\n    10 permit 192.168.1.0 255.255.255.0 (0 matches)\n\n=== R1: show ip nat translations ===\n(Empty)",
        "expected_fault": "Standard Access List 1 used in NAT was configured with a subnet mask (255.255.255.0) instead of a wildcard mask (0.0.0.255).",
        "expected_evidence": "10 permit 192.168.1.0 255.255.255.0 in standard ACL 1 (0 matches)",
        "expected_next_command": "show access-lists 1",
        "expected_fix": "no access-list 1\naccess-list 1 permit 192.168.1.0 0.0.0.255",
        "verification_method": "Ping 8.8.8.8 from LAN host and verify translation entry in show ip nat translations."
    },
    {
        "case_id": "CASE-CHAL-005",
        "title": "Client DNS Server Misconfiguration vs Gateway Failure",
        "category": "DNS",
        "concept": "DNS Resolution vs Layer 3 Routing",
        "severity": "MEDIUM",
        "difficulty": "HARD",
        "expected_osi_layer": 7,
        "data_status": "SYNTHETIC",
        "symptom": "User reports 'Cannot reach intranet website http://portal.lab'.",
        "topology_notes": "PC-1 on 192.168.1.0/24. DNS Server is 192.168.1.10.",
        "device_context": json.dumps({
            "devices": [
                {"name": "PC-1", "interfaces": [{"name": "NIC", "ip": "192.168.1.50"}]}
            ]
        }),
        "show_outputs": "=== PC-1: ipconfig /all ===\n   IPv4 Address. . . . . . . . . . . : 192.168.1.50\n   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n   Default Gateway . . . . . . . . . : 192.168.1.1\n   DNS Servers . . . . . . . . . . . : 192.168.1.200\n\n=== PC-1: ping 192.168.1.1 ===\nReply from 192.168.1.1: bytes=32 time<1ms TTL=255\n\n=== PC-1: ping 192.168.1.200 ===\nRequest timed out. (0/4 received)",
        "expected_fault": "Host DNS server configuration is pointing to an unreachable IP (192.168.1.200 instead of 192.168.1.10).",
        "expected_evidence": "DNS Servers . . . . . . . . . . . : 192.168.1.200 (ping to 192.168.1.200 times out)",
        "expected_next_command": "nslookup portal.lab",
        "expected_fix": "Configure PC-1 DNS server to 192.168.1.10",
        "verification_method": "Perform nslookup portal.lab on PC-1 and confirm valid IP resolution."
    }
]

def generate_csv():
    fieldnames = [
        "case_id",
        "title",
        "category",
        "concept",
        "severity",
        "difficulty",
        "expected_osi_layer",
        "data_status",
        "symptom",
        "topology_notes",
        "device_context",
        "show_outputs",
        "expected_fault",
        "expected_evidence",
        "expected_next_command",
        "expected_fix",
        "verification_method"
    ]
    with open(CSV_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in CASES:
            writer.writerow(c)
    print(f"Successfully generated {len(CASES)} cases in {CSV_FILE}")

if __name__ == "__main__":
    generate_csv()

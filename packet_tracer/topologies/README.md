# Cisco Packet Tracer Lab Topology Repository

This directory contains verified Cisco Packet Tracer network topologies, device configurations, fault injection scripts, and post-remediation verification evidence for NetSage AI troubleshooting cases.

---

## 🗺️ Master Topology Catalog (All 8 Cisco Domains)

| Domain | Case ID | Topology File / Guide | Injected Fault | Post-Remediation Verification |
| :--- | :--- | :--- | :--- | :--- |
| **VLAN** | `CASE-VLAN-001` | [`CASE-VLAN-001_InterVLAN_Trunking.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-VLAN-001_InterVLAN_Trunking.md) | `Gig0/0.30` administratively down on Router R1 | `ping 192.168.30.50` (4/4 replies, 0% loss) |
| **ROUTING** | `CASE-ROUT-001` | [`CASE-ROUT-001_Static_Route_Missing.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-ROUT-001_Static_Route_Missing.md) | Missing static route to `10.2.2.0/24` on Router R1 | `ping 10.2.2.10` from `10.1.1.10` (4/4 replies) |
| **DHCP** | `CASE-DHCP-001` | [`CASE-DHCP-001_DHCP_Relay_APIPA.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-DHCP-001_DHCP_Relay_APIPA.md) | Missing `ip helper-address 192.168.1.10` on `Gig0/0.20` | `ipconfig /renew` assigns `192.168.20.101` |
| **ACL** | `CASE-ACL-001` | [`CASE-ACL-001_Standard_ACL_Drop.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-ACL-001_Standard_ACL_Drop.md) | Inadvertent `deny host 192.168.10.25` in ACL 10 | `ping 10.0.0.50` succeeds after rule update |
| **NAT** | `CASE-NAT-001` | [`CASE-NAT-001_PAT_Overload_Misconfig.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-NAT-001_PAT_Overload_Misconfig.md) | Missing `overload` keyword in `ip nat inside source` | `show ip nat translations` shows active PAT translations |
| **GATEWAY** | `CASE-GW-001` | [`CASE-GW-001_Gateway_Subnet_Mismatch.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-GW-001_Gateway_Subnet_Mismatch.md) | Workstation configured with gateway `192.168.2.1` on `192.168.1.0/24` | `ipconfig /all` corrected; `ping 192.168.1.1` passes |
| **DNS** | `CASE-DNS-001` | [`CASE-DNS-001_DNS_Server_Unreachable.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-DNS-001_DNS_Server_Unreachable.md) | Invalid DNS IP `192.168.1.250` assigned via DHCP | `nslookup server.corp.local` resolves to `192.168.1.10` |
| **WIRELESS** | `CASE-WLAN-001` | [`CASE-WLAN-001_WPA2_PSK_Key_Mismatch.md`](file:///c:/Users/KIIT0001/OneDrive/Desktop/jj/NetSage_AI/packet_tracer/topologies/CASE-WLAN-001_WPA2_PSK_Key_Mismatch.md) | Laptop PSK passphrase typo `Cisc0123` vs `Cisco123` | Laptop associates with AP; DHCP IP acquired |

---

## 🛠️ Step-by-Step Lab Execution & Verification Procedure

1. **Topology Loading**: Open Cisco Packet Tracer and build or load the device topology according to the port layout.
2. **Baseline Evidence Extraction**: Capture initial CLI state (`show ip interface brief`, `show ip route`, `show access-lists`, etc.).
3. **Evidence Ingestion**: Paste the raw CLI capture into NetSage AI's **Real Packet Tracer Evidence Console**.
4. **Evidence Validation & Diagnosis**:
   - Click `[ Validate Evidence Coverage ]` to inspect command coverage.
   - Click `[ Run Diagnostics ]` to execute the Deterministic Rule Engine and AI Engine.
5. **Human Review**: Evaluate the AI root cause and fix steps; click **Accept**, **Edit & Correct**, or **Reject**.
6. **Remediation & Lab Verification**:
   - Execute the remediation commands on the Packet Tracer device console.
   - Run verification tests (e.g. `ping`, `traceroute`, `show ip int brief`).
   - Paste verification output into the **Packet Tracer Verification Console**, select `PASS`, and click **Record Lab Verification**.

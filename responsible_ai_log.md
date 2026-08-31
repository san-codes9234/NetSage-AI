# NetSage AI — Responsible AI Governance & Human Correction Log

This audit log documents the 5 human correction cases retrieved directly from the `audit_log` and `responsible_ai_log` tables in `netsage.db`. These records illustrate Human-in-the-Loop (HITL) oversight where AI diagnoses were edited or rejected by senior network engineers to ensure operational security and diagnostic precision.

---

## Human Correction Cases Summary

| Case ID | Human Decision | AI Fault Category | Root Cause of AI Error |
| :--- | :--- | :--- | :--- |
| **CASE-CHAL-001** | `Edited` | AI falsely attributed missing ICMP reply to ACL drop rather than checking asymmetric return routing. | Heuristic bias toward ACLs when ICMP ping fails unilaterally without checking reverse routing table. |
| **CASE-CHAL-002** | `Edited` | AI overlooked Layer 2 port-security err-disable state, assuming Layer 7 DHCP server exhaustion. | Symptom-level bias (DHCP APIPA IP 169.254.x.x) caused AI to skip Layer 2 physical/port security checks. |
| **CASE-CHAL-003** | `Rejected` | AI recommended a security-violating fix (merging guest network into corporate LAN) to solve reachability. | Lack of security boundary awareness; prioritizing connectivity over policy segmentation. |
| **CASE-CHAL-004** | `Edited` | AI diagnosed missing OSPF routing process instead of detecting OSPF EXSTART hang caused by MTU mismatch. | Failure to analyze neighbor operational sub-states (EXSTART) vs total absence of neighbor. |
| **CASE-CHAL-005** | `Edited` | AI blamed upstream ISP outage for Internet DNS failure instead of checking NAT overload ACL subnet permits. | External dependency hallucination when local edge NAT translation failure was the actual root cause. |

---

## Detailed Case Investigations

### 1. Case ID: CASE-CHAL-001
* **Case ID**: `CASE-CHAL-001`
* **Human Decision**: `Edited`
* **AI Original Diagnosis**: Extended ACL 101 blocking ICMP echo reply traffic from Server 10.1.1.50. (Layer 4, Confidence: 88%)
* **Human Correction**: Asymmetric routing failure: Return path from Server 10.1.1.50 takes secondary router R2 where NAT is not configured, dropping return packets.
* **Reason AI was Wrong**: Heuristic bias toward ACLs when ICMP ping fails unilaterally without checking reverse routing table.. AI misdiagnosed one-way ping failure as an ACL drop because ping failed, ignoring asymmetric return route on R2.
* **Final Accepted Answer**: Asymmetric routing failure: Return path from Server 10.1.1.50 takes secondary router R2 where NAT is not configured, dropping return packets.
* **Governance & Learning Rule**: Ensure AI checks bidirectional routing tables before diagnosing Layer 4 packet filtering.

---

### 2. Case ID: CASE-CHAL-002
* **Case ID**: `CASE-CHAL-002`
* **Human Decision**: `Edited`
* **AI Original Diagnosis**: DHCP Server pool exhaustion on Server-1. (Layer 7, Confidence: 82%)
* **Human Correction**: Switch port security violation on Switch-1 Fa0/5 put port in err-disabled state after rogue MAC connection.
* **Reason AI was Wrong**: Symptom-level bias (DHCP APIPA IP 169.254.x.x) caused AI to skip Layer 2 physical/port security checks.. AI saw 'PC failed to get DHCP IP' and blamed DHCP server, failing to notice port status was err-disabled due to port-security.
* **Final Accepted Answer**: Switch port security violation on Switch-1 Fa0/5 put port in err-disabled state after rogue MAC connection.
* **Governance & Learning Rule**: Always check L1/L2 interface operational status (err-disabled) before diagnosing L7 application services.

---

### 3. Case ID: CASE-CHAL-003
* **Case ID**: `CASE-CHAL-003`
* **Human Decision**: `Rejected`
* **AI Original Diagnosis**: Guest SSID VLAN 40 mapping missing on WLC, recommending joining Guest SSID to Internal Corporate VLAN 10. (Layer 2, Confidence: 79%)
* **Human Correction**: Policy rejection: Merging Guest Wi-Fi into Corporate VLAN 10 violates PCI-DSS and corporate isolation policy. Captive portal authentication redirect was misconfigured.
* **Reason AI was Wrong**: Lack of security boundary awareness; prioritizing connectivity over policy segmentation.. AI proposed merging Guest Wi-Fi into internal Corporate VLAN 10, creating severe security violation. Rejected by policy.
* **Final Accepted Answer**: Policy rejection: Merging Guest Wi-Fi into Corporate VLAN 10 violates PCI-DSS and corporate isolation policy. Captive portal authentication redirect was misconfigured.
* **Governance & Learning Rule**: Strict rule: Never merge guest/untrusted VLANs with internal corporate subnets to resolve connectivity faults.

---

### 4. Case ID: CASE-CHAL-004
* **Case ID**: `CASE-CHAL-004`
* **Human Decision**: `Edited`
* **AI Original Diagnosis**: OSPF Process 1 not running on Branch-R2. (Layer 3, Confidence: 85%)
* **Human Correction**: OSPF MTU mismatch between HQ-R1 (Gig0/0 MTU 1500) and Branch-R2 (Gig0/0 MTU 1492 over PPPoE), causing neighbor adjacency to hang in EXSTART/EXCHANGE.
* **Reason AI was Wrong**: Failure to analyze neighbor operational sub-states (EXSTART) vs total absence of neighbor.. AI saw OSPF neighbor missing and assumed process down; logs showed state stuck in EXSTART due to MTU mismatch.
* **Final Accepted Answer**: OSPF MTU mismatch between HQ-R1 (Gig0/0 MTU 1500) and Branch-R2 (Gig0/0 MTU 1492 over PPPoE), causing neighbor adjacency to hang in EXSTART/EXCHANGE.
* **Governance & Learning Rule**: When OSPF neighbor state is stuck in EXSTART/EXCHANGE, inspect interface MTU and sub-interface parameters.

---

### 5. Case ID: CASE-CHAL-005
* **Case ID**: `CASE-CHAL-005`
* **Human Decision**: `Edited`
* **AI Original Diagnosis**: DNS Server 8.8.8.8 unreachable due to ISP gateway down. (Layer 3, Confidence: 76%)
* **Human Correction**: NAT Overload (PAT) ACL 100 missing permit statement for newly added LAN subnet 192.168.50.0/24.
* **Reason AI was Wrong**: External dependency hallucination when local edge NAT translation failure was the actual root cause.. AI misattributed external DNS failure to ISP gateway outage, failing to check NAT overload ACL permit list.
* **Final Accepted Answer**: NAT Overload (PAT) ACL 100 missing permit statement for newly added LAN subnet 192.168.50.0/24.
* **Governance & Learning Rule**: Verify local edge NAT translations and ACL rules before assuming external upstream ISP failures.

---

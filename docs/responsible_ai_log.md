# NetSage AI — Responsible AI Audit Log & Governance

## Overview
A core requirement of the Cisco NetSage AI problem statement is **Responsible AI**: demonstrating transparency, error logging, and human oversight by logging instances where the AI generated inaccurate or suboptimal diagnoses and recording the human expert's corrections.

---

## Current Status
- **Genuine Human Corrections**: `0 recorded` (Pending Cisco Packet Tracer + Live Gemini validation phase).
- **Seeded Development Case Studies**: `5 documented examples` (Included for architectural demonstration and test coverage).

---

## Section A: Genuine Human Corrections (Live Operational Log)

*No genuine human corrections have been recorded yet in this environment.*  
When real human operators use NetSage AI to review live diagnoses and submit corrections via the UI, they will appear here with `is_seed: 0`.

---

## Section B: Seeded Development Case Studies (Demo Data)

The following 5 case studies represent documented development scenarios demonstrating AI failure modes and the necessity of human review:

### Case Study 1: Asymmetric Return Routing vs ACL Deny
- **Case ID**: `CASE-CHAL-001`
- **Initial AI Diagnosis**: Extended ACL 101 blocking ICMP echo reply traffic from Server 10.1.1.50 (Confidence: 88%, Layer 4).
- **Human Expert Correction**: Asymmetric routing failure on secondary router R2. Return packets to 192.168.10.0/24 lack a routing table entry (Layer 3).
- **Root Cause of AI Error**: AI suffered from symptom-level bias, assuming that because ping failed unidirectionally, an ACL must be dropping the packets, without checking the return route on the remote router.
- **System Learning Note**: AI must analyze bidirectional routing tables before concluding that a Layer 4 ACL drop is the primary root cause.

### Case Study 2: Layer 2 Port-Security Err-Disable vs DHCP Pool Exhaustion
- **Case ID**: `CASE-CHAL-002`
- **Initial AI Diagnosis**: DHCP Server pool exhaustion on Server-1 (Confidence: 82%, Layer 7).
- **Human Expert Correction**: Switch port Fa0/5 entered `err-disabled` state due to a Port Security MAC address violation (Layer 2).
- **Root Cause of AI Error**: AI saw that the host received an APIPA IP (169.254.x.x) and jumped to the conclusion of DHCP pool exhaustion, failing to inspect the physical/data-link interface status.
- **System Learning Note**: Interface operational status (`err-disabled`, `down`) must always be evaluated before diagnosing Layer 7 application services.

### Case Study 3: Intentional Guest Wi-Fi Isolation Policy vs Missing Route
- **Case ID**: `CASE-CHAL-003`
- **Initial AI Diagnosis**: Missing IP route from Guest Wi-Fi subnet (172.16.10.0/24) to Corporate Database (10.0.0.50) (Confidence: 91%, Layer 3).
- **Human Expert Correction**: Intentional Guest Wi-Fi Client Isolation policy working as designed. Guest clients are forbidden from corporate database access (Layer 4).
- **Root Cause of AI Error**: AI assumed that any unreachable destination represents a technical bug, failing to understand intentional network security boundaries.
- **System Learning Note**: AI must evaluate security policy intent before proposing routing or ACL bypasses on guest networks.

### Case Study 4: Cisco IOS ACL Wildcard Mask Inversion
- **Case ID**: `CASE-CHAL-004`
- **Initial AI Diagnosis**: NAT outside interface GigabitEthernet0/1 is down (Confidence: 79%, Layer 1).
- **Human Expert Correction**: Standard ACL 1 used in NAT overload was configured with a subnet mask (`255.255.255.0`) instead of a wildcard mask (`0.0.0.255`), preventing hosts from matching NAT (Layer 3).
- **Root Cause of AI Error**: AI missed the inverted wildcard mask syntax error in the Cisco access-list statement.
- **System Learning Note**: Regex and AI prompts must explicitly check for wildcard mask inversion in Cisco IOS ACL definitions.

### Case Study 5: Client DNS Server Misconfiguration vs Gateway Failure
- **Case ID**: `CASE-CHAL-005`
- **Initial AI Diagnosis**: Default gateway 192.168.1.1 is unreachable or dropping ICMP packets (Confidence: 85%, Layer 3).
- **Human Expert Correction**: Host DNS server configuration points to an invalid IP (192.168.1.200 instead of 192.168.1.10), causing domain name resolution failure for `portal.lab` (Layer 7).
- **Root Cause of AI Error**: AI misattributed the user symptom "cannot reach website" to network layer gateway failure rather than DNS resolution failure.
- **System Learning Note**: When symptoms involve domain names or URLs, verify DNS resolution and server reachability before blaming the default gateway.

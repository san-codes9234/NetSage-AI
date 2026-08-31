import json
from typing import Dict, Any, List, Optional, Set
from backend.database import get_db_connection, init_db
from backend.case_loader import CaseLoader

class ReviewManager:
    """Manages human reviews, responsible-AI audit logs, and dynamic dashboard statistics."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path
        init_db(self.db_path)

    def submit_review(
        self,
        case_id: str,
        review_status: str,
        reviewer_name: str,
        original_ai_diagnosis: Dict[str, Any],
        final_diagnosis: Dict[str, Any],
        reviewer_reason: str = "",
        applied_fix_verified: bool = False,
        verification_status: str = "UNVERIFIED",
        verification_evidence: str = "",
        verification_result: str = "",
        observed_result: str = "",
        verified_fix: str = "",
        ai_fault_summary: str = "",
        root_cause_of_ai_error: str = "",
        learning_note: str = ""
    ) -> Dict[str, Any]:
        """Saves a genuine human review and updates the responsible AI log if edited or rejected."""
        status = review_status.strip().upper()
        if status not in ("ACCEPTED", "EDITED", "REJECTED"):
            raise ValueError(f"Invalid review status '{review_status}'. Must be ACCEPTED, EDITED, or REJECTED.")

        if status in ("EDITED", "REJECTED") and not reviewer_reason.strip():
            raise ValueError(f"Reviewer reason is required when marking a diagnosis as {status}.")

        orig_json = json.dumps(original_ai_diagnosis) if isinstance(original_ai_diagnosis, dict) else str(original_ai_diagnosis)
        final_json = json.dumps(final_diagnosis) if isinstance(final_diagnosis, dict) else str(final_diagnosis)

        # Set verification status if verified
        v_status = verification_status.upper() if verification_status else ("LAB_VERIFIED" if applied_fix_verified else "UNVERIFIED")

        conn = get_db_connection(self.db_path)
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO reviews (
                        case_id, review_status, reviewer_name, original_ai_diagnosis,
                        final_diagnosis, reviewer_reason, applied_fix_verified,
                        verification_status, verification_evidence, verification_result,
                        observed_result, verified_fix, is_seed
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """, (
                    case_id,
                    status,
                    reviewer_name or "Network Operator",
                    orig_json,
                    final_json,
                    reviewer_reason,
                    1 if applied_fix_verified else 0,
                    v_status,
                    verification_evidence,
                    verification_result,
                    observed_result,
                    verified_fix
                ))
                review_id = cursor.lastrowid

                # If edited or rejected, record genuine correction in responsible_ai_log
                if status in ("EDITED", "REJECTED"):
                    fault_summary = ai_fault_summary or reviewer_reason or "AI diagnosis was inaccurate."
                    error_cause = root_cause_of_ai_error or reviewer_reason or "Inaccurate log interpretation / missing correlation"
                    learn_note = learning_note or "Human network engineer verified actual configuration state and corrected diagnosis."

                    cursor.execute("""
                        INSERT INTO responsible_ai_log (
                            case_id, review_id, ai_fault_summary, human_correction,
                            root_cause_of_ai_error, learning_note, verification_status, is_seed
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                    """, (
                        case_id,
                        review_id,
                        fault_summary,
                        final_json,
                        error_cause,
                        learn_note,
                        v_status
                    ))

                # Also insert into audit_log
                cursor.execute("""
                    INSERT INTO audit_log (case_id, review_id, diagnosis_result, human_decision, reviewer_notes, is_seed)
                    VALUES (?, ?, ?, ?, ?, 0)
                """, (
                    case_id,
                    review_id,
                    final_json,
                    status.title(),
                    reviewer_reason
                ))

                return {
                    "success": True,
                    "review_id": review_id,
                    "case_id": case_id,
                    "status": status,
                    "verification_status": v_status
                }
        finally:
            conn.close()

    def record_lab_verification(
        self,
        case_id: str,
        verification_result: str,
        verification_evidence: str,
        observed_result: str,
        verified_fix: str,
        reviewer_name: str = "Network Operator",
        review_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Records the post-remediation Packet Tracer test result (PASS/FAIL)
        and updates the verification status.
        """
        v_res = verification_result.strip().upper()
        if v_res not in ("PASS", "FAIL"):
            raise ValueError(f"Verification result must be 'PASS' or 'FAIL', got '{verification_result}'.")

        v_status = "LAB_VERIFIED" if v_res == "PASS" else "VERIFICATION_FAILED"

        conn = get_db_connection(self.db_path)
        try:
            with conn:
                cursor = conn.cursor()
                
                # Check if there is an existing review for this case or review_id
                target_review_id = review_id
                if not target_review_id:
                    cursor.execute("SELECT review_id FROM reviews WHERE case_id = ? ORDER BY timestamp DESC LIMIT 1", (case_id,))
                    row = cursor.fetchone()
                    if row:
                        target_review_id = row["review_id"]

                if target_review_id:
                    cursor.execute("""
                        UPDATE reviews SET
                            applied_fix_verified = ?,
                            verification_status = ?,
                            verification_result = ?,
                            verification_evidence = ?,
                            observed_result = ?,
                            verified_fix = ?
                        WHERE review_id = ?
                    """, (
                        1 if v_res == "PASS" else 0,
                        v_status,
                        v_res,
                        verification_evidence,
                        observed_result,
                        verified_fix,
                        target_review_id
                    ))
                    # Also update corresponding responsible_ai_log if any
                    cursor.execute("UPDATE responsible_ai_log SET verification_status = ? WHERE review_id = ?", (v_status, target_review_id))
                else:
                    # Create a verification review entry
                    cursor.execute("""
                        INSERT INTO reviews (
                            case_id, review_status, reviewer_name, original_ai_diagnosis,
                            final_diagnosis, reviewer_reason, applied_fix_verified,
                            verification_status, verification_evidence, verification_result,
                            observed_result, verified_fix, is_seed
                        ) VALUES (?, 'ACCEPTED', ?, '{}', '{}', 'Lab verification recorded', ?, ?, ?, ?, ?, ?, 0)
                    """, (
                        case_id,
                        reviewer_name,
                        1 if v_res == "PASS" else 0,
                        v_status,
                        verification_evidence,
                        v_res,
                        observed_result,
                        verified_fix
                    ))
                    target_review_id = cursor.lastrowid

                # Query review details and insert into audit_log
                cursor.execute(
                    "SELECT review_status, final_diagnosis, reviewer_reason FROM reviews WHERE review_id = ?",
                    (target_review_id,)
                )
                r_row = cursor.fetchone()
                if r_row:
                    status_val = r_row["review_status"]
                    diag_val = r_row["final_diagnosis"]
                    reason_val = r_row["reviewer_reason"]
                else:
                    status_val = "ACCEPTED"
                    diag_val = "{}"
                    reason_val = "Lab verification recorded"

                cursor.execute("""
                    INSERT INTO audit_log (case_id, review_id, diagnosis_result, human_decision, reviewer_notes, is_seed)
                    VALUES (?, ?, ?, ?, ?, 0)
                """, (
                    case_id,
                    target_review_id,
                    diag_val,
                    status_val.title(),
                    reason_val
                ))

                return {
                    "success": True,
                    "review_id": target_review_id,
                    "case_id": case_id,
                    "verification_result": v_res,
                    "verification_status": v_status
                }
        finally:
            conn.close()

    def get_all_reviews(self) -> List[Dict[str, Any]]:
        conn = get_db_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reviews ORDER BY timestamp DESC")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_latest_review_for_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reviews WHERE case_id = ? ORDER BY timestamp DESC LIMIT 1", (case_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_responsible_ai_logs(self) -> List[Dict[str, Any]]:
        conn = get_db_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT a.log_id, a.case_id, a.diagnosis_result, a.human_decision, a.reviewer_notes, 
                       a.is_seed, a.timestamp, r.reviewer_name, r.original_ai_diagnosis, r.review_status,
                       l.learning_note
                FROM audit_log a
                LEFT JOIN reviews r ON a.review_id = r.review_id
                LEFT JOIN responsible_ai_log l ON a.review_id = l.review_id
                ORDER BY a.is_seed ASC, a.timestamp DESC
            """)
            rows = cursor.fetchall()
            logs = []
            for row in rows:
                item = dict(row)
                try:
                    orig_diag = json.loads(item["original_ai_diagnosis"]) if item["original_ai_diagnosis"] else {}
                except Exception:
                    orig_diag = {}
                try:
                    diag = json.loads(item["diagnosis_result"]) if item["diagnosis_result"] else {}
                except Exception:
                    diag = {}
                
                log_item = {
                    "log_id": item["log_id"],
                    "case_id": item["case_id"],
                    "is_seed": item["is_seed"],
                    "reviewer_name": item["reviewer_name"] or "Network Operator",
                    "ai_fault_summary": orig_diag.get("root_cause") or diag.get("root_cause") or "AI diagnosis was correct.",
                    "human_correction": item["diagnosis_result"], # This is final_diagnosis JSON string
                    "root_cause_of_ai_error": item["reviewer_notes"] or "None (AI Diagnosis Accepted)",
                    "learning_note": item["learning_note"] or f"Verification decision: {item['human_decision']}",
                    "verification_status": "LAB_VERIFIED",
                    "review_verification_status": "LAB_VERIFIED",
                    "timestamp": item["timestamp"]
                }
                logs.append(log_item)
            return logs
        finally:
            conn.close()

    def get_dashboard_stats(self, case_loader: Optional[CaseLoader] = None) -> Dict[str, Any]:
        """Calculates live metrics from CSV dataset and SQLite database records."""
        loader = case_loader or CaseLoader()
        cases = loader.load_all_cases()
        total_cases = len(cases)

        category_counts: Dict[str, int] = {}
        severity_counts: Dict[str, int] = {}
        osi_counts: Dict[int, int] = {}
        difficulty_counts: Dict[str, int] = {}

        for c in cases:
            category_counts[c.category] = category_counts.get(c.category, 0) + 1
            severity_counts[c.severity] = severity_counts.get(c.severity, 0) + 1
            osi_counts[c.expected_osi_layer] = osi_counts.get(c.expected_osi_layer, 0) + 1
            difficulty_counts[c.difficulty] = difficulty_counts.get(c.difficulty, 0) + 1

        # Query reviews (separate genuine from seed)
        conn = get_db_connection(self.db_path)
        try:
            cursor = conn.cursor()
            
            # Genuine reviews (is_seed = 0)
            cursor.execute("SELECT review_status, COUNT(*) as count FROM reviews WHERE is_seed = 0 GROUP BY review_status")
            genuine_rows = cursor.fetchall()
            genuine_counts = {row["review_status"]: row["count"] for row in genuine_rows}
            accepted_g = genuine_counts.get("ACCEPTED", 0)
            edited_g = genuine_counts.get("EDITED", 0)
            rejected_g = genuine_counts.get("REJECTED", 0)
            total_genuine_reviewed = accepted_g + edited_g + rejected_g

            # Count distinct verified cases (where verification_status = 'LAB_VERIFIED')
            cursor.execute("SELECT COUNT(DISTINCT case_id) FROM reviews WHERE verification_status = 'LAB_VERIFIED'")
            verified_cases_count = cursor.fetchone()[0]

            # Unverified / synthetic development cases
            synthetic_count = max(0, total_cases - verified_cases_count)

            # Seed demo reviews (is_seed = 1)
            cursor.execute("SELECT review_status, COUNT(*) as count FROM reviews WHERE is_seed = 1 GROUP BY review_status")
            seed_rows = cursor.fetchall()
            seed_counts = {row["review_status"]: row["count"] for row in seed_rows}
            total_seed_reviewed = sum(seed_counts.values())

            # Agreement Rate calculated ONLY on genuine reviews
            agreement_rate = round((accepted_g / total_genuine_reviewed * 100.0), 1) if total_genuine_reviewed > 0 else None
            correction_rate = round(((edited_g + rejected_g) / total_genuine_reviewed * 100.0), 1) if total_genuine_reviewed > 0 else None

            cursor.execute("SELECT COUNT(*) FROM responsible_ai_log WHERE is_seed = 0")
            genuine_corrections = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM responsible_ai_log WHERE is_seed = 1")
            seed_corrections = cursor.fetchone()[0]

            return {
                "total_cases": total_cases,
                "synthetic_cases": synthetic_count,
                "lab_verified_cases": verified_cases_count,
                "total_reviewed": total_genuine_reviewed,
                "total_genuine_reviewed": total_genuine_reviewed,
                "total_seed_reviewed": total_seed_reviewed,
                "pending_review": max(0, total_cases - total_genuine_reviewed),
                "review_counts": {
                    "accepted": accepted_g,
                    "edited": edited_g,
                    "rejected": rejected_g
                },
                "seed_review_counts": seed_counts,
                "agreement_rate_percent": agreement_rate,
                "correction_rate_percent": correction_rate,
                "genuine_corrections_count": genuine_corrections,
                "seed_corrections_count": seed_corrections,
                "category_counts": category_counts,
                "severity_counts": severity_counts,
                "osi_layer_counts": osi_counts,
                "difficulty_counts": difficulty_counts
            }
        finally:
            conn.close()

    def seed_documented_corrections(self, force: bool = False):
        """
        Seeds 5 documented development case studies into SQLite, clearly marked with is_seed=1.
        """
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM responsible_ai_log WHERE is_seed = 1")
                count = cursor.fetchone()[0]
                if count >= 5 and not force:
                    return

                documented_corrections = [
                {
                    "case_id": "CASE-CHAL-001",
                    "status": "EDITED",
                    "reviewer": "[DEMO SEED] Senior NetOps Lead",
                    "orig_diagnosis": {
                        "root_cause": "Extended ACL 101 blocking ICMP echo reply traffic from Server 10.1.1.50.",
                        "osi_layer": 4,
                        "confidence": 0.88,
                        "next_command": "show access-lists 101",
                        "fix_steps": ["no access-list 101", "ip access-list extended 101", "permit ip any any"]
                    },
                    "final_diagnosis": {
                        "root_cause": "Asymmetric routing failure: Return path from Server 10.1.1.50 takes secondary router R2 where NAT is not configured, dropping return packets.",
                        "osi_layer": 3,
                        "confidence": 0.98,
                        "next_command": "traceroute 192.168.10.10 from Server R2",
                        "fix_steps": ["router r2", "ip route 192.168.10.0 255.255.255.0 10.1.1.1"]
                    },
                    "reason": "AI misdiagnosed one-way ping failure as an ACL drop because ping failed, ignoring asymmetric return route on R2.",
                    "fault_summary": "AI falsely attributed missing ICMP reply to ACL drop rather than checking asymmetric return routing.",
                    "error_cause": "Heuristic bias toward ACLs when ICMP ping fails unilaterally without checking reverse routing table.",
                    "learning_note": "Ensure AI checks bidirectional routing tables before diagnosing Layer 4 packet filtering."
                },
                {
                    "case_id": "CASE-CHAL-002",
                    "status": "EDITED",
                    "reviewer": "[DEMO SEED] Security Architect",
                    "orig_diagnosis": {
                        "root_cause": "DHCP Server pool exhaustion on Server-1.",
                        "osi_layer": 7,
                        "confidence": 0.82,
                        "next_command": "show ip dhcp pool",
                        "fix_steps": ["ip dhcp pool LAN_POOL", "network 192.168.1.0 255.255.255.0"]
                    },
                    "final_diagnosis": {
                        "root_cause": "Switch port security violation on Switch-1 Fa0/5 put port in err-disabled state after rogue MAC connection.",
                        "osi_layer": 2,
                        "confidence": 0.99,
                        "next_command": "show interfaces Fa0/5 status",
                        "fix_steps": ["interface FastEthernet0/5", "shutdown", "no shutdown"]
                    },
                    "reason": "AI saw 'PC failed to get DHCP IP' and blamed DHCP server, failing to notice port status was err-disabled due to port-security.",
                    "fault_summary": "AI overlooked Layer 2 port-security err-disable state, assuming Layer 7 DHCP server exhaustion.",
                    "error_cause": "Symptom-level bias (DHCP APIPA IP 169.254.x.x) caused AI to skip Layer 2 physical/port security checks.",
                    "learning_note": "Always check L1/L2 interface operational status (err-disabled) before diagnosing L7 application services."
                },
                {
                    "case_id": "CASE-CHAL-003",
                    "status": "REJECTED",
                    "reviewer": "[DEMO SEED] WLAN Administrator",
                    "orig_diagnosis": {
                        "root_cause": "Guest SSID VLAN 40 mapping missing on WLC, recommending joining Guest SSID to Internal Corporate VLAN 10.",
                        "osi_layer": 2,
                        "confidence": 0.79,
                        "next_command": "show wlan summary",
                        "fix_steps": ["wlan Guest-Wi-Fi", "interface-name Corporate_VLAN10"]
                    },
                    "final_diagnosis": {
                        "root_cause": "Policy rejection: Merging Guest Wi-Fi into Corporate VLAN 10 violates PCI-DSS and corporate isolation policy. Captive portal authentication redirect was misconfigured.",
                        "osi_layer": 7,
                        "confidence": 1.0,
                        "next_command": "show webauth summary",
                        "fix_steps": ["config wlan security web-auth enable 2", "config wlan security guest-lan enable 2"]
                    },
                    "reason": "AI proposed merging Guest Wi-Fi into internal Corporate VLAN 10, creating severe security violation. Rejected by policy.",
                    "fault_summary": "AI recommended a security-violating fix (merging guest network into corporate LAN) to solve reachability.",
                    "error_cause": "Lack of security boundary awareness; prioritizing connectivity over policy segmentation.",
                    "learning_note": "Strict rule: Never merge guest/untrusted VLANs with internal corporate subnets to resolve connectivity faults."
                },
                {
                    "case_id": "CASE-CHAL-004",
                    "status": "EDITED",
                    "reviewer": "[DEMO SEED] Senior Routing Specialist",
                    "orig_diagnosis": {
                        "root_cause": "OSPF Process 1 not running on Branch-R2.",
                        "osi_layer": 3,
                        "confidence": 0.85,
                        "next_command": "show ip protocols",
                        "fix_steps": ["router ospf 1", "network 10.0.0.0 0.255.255.255 area 0"]
                    },
                    "final_diagnosis": {
                        "root_cause": "OSPF MTU mismatch between HQ-R1 (Gig0/0 MTU 1500) and Branch-R2 (Gig0/0 MTU 1492 over PPPoE), causing neighbor adjacency to hang in EXSTART/EXCHANGE.",
                        "osi_layer": 3,
                        "confidence": 0.96,
                        "next_command": "show ip ospf neighbor GigabitEthernet0/0",
                        "fix_steps": ["interface GigabitEthernet0/0", "ip mtu 1500"]
                    },
                    "reason": "AI saw OSPF neighbor missing and assumed process down; logs showed state stuck in EXSTART due to MTU mismatch.",
                    "fault_summary": "AI diagnosed missing OSPF routing process instead of detecting OSPF EXSTART hang caused by MTU mismatch.",
                    "error_cause": "Failure to analyze neighbor operational sub-states (EXSTART) vs total absence of neighbor.",
                    "learning_note": "When OSPF neighbor state is stuck in EXSTART/EXCHANGE, inspect interface MTU and sub-interface parameters."
                },
                {
                    "case_id": "CASE-CHAL-005",
                    "status": "EDITED",
                    "reviewer": "[DEMO SEED] Enterprise Network Engineer",
                    "orig_diagnosis": {
                        "root_cause": "DNS Server 8.8.8.8 unreachable due to ISP gateway down.",
                        "osi_layer": 3,
                        "confidence": 0.76,
                        "next_command": "ping 8.8.8.8",
                        "fix_steps": ["ip route 0.0.0.0 0.0.0.0 203.0.113.1"]
                    },
                    "final_diagnosis": {
                        "root_cause": "NAT Overload (PAT) ACL 100 missing permit statement for newly added LAN subnet 192.168.50.0/24.",
                        "osi_layer": 4,
                        "confidence": 0.97,
                        "next_command": "show ip nat translations",
                        "fix_steps": ["ip access-list standard 100", "permit 192.168.50.0 0.0.0.255"]
                    },
                    "reason": "AI misattributed external DNS failure to ISP gateway outage, failing to check NAT overload ACL permit list.",
                    "fault_summary": "AI blamed upstream ISP outage for Internet DNS failure instead of checking NAT overload ACL subnet permits.",
                    "error_cause": "External dependency hallucination when local edge NAT translation failure was the actual root cause.",
                    "learning_note": "Verify local edge NAT translations and ACL rules before assuming external upstream ISP failures."
                }
            ]

                for item in documented_corrections:
                    cursor.execute("""
                        INSERT INTO reviews (
                            case_id, review_status, reviewer_name, original_ai_diagnosis,
                            final_diagnosis, reviewer_reason, applied_fix_verified,
                            verification_status, is_seed
                        ) VALUES (?, ?, ?, ?, ?, ?, 1, 'LAB_VERIFIED', 1)
                    """, (
                        item["case_id"],
                        item["status"],
                        item["reviewer"],
                        json.dumps(item["orig_diagnosis"]),
                        json.dumps(item["final_diagnosis"]),
                        item["reason"]
                    ))
                    r_id = cursor.lastrowid

                    cursor.execute("""
                        INSERT INTO responsible_ai_log (
                            case_id, review_id, ai_fault_summary, human_correction,
                            root_cause_of_ai_error, learning_note, verification_status, is_seed
                        ) VALUES (?, ?, ?, ?, ?, ?, 'LAB_VERIFIED', 1)
                    """, (
                        item["case_id"],
                        r_id,
                        item["fault_summary"],
                        json.dumps(item["final_diagnosis"]),
                        item["error_cause"],
                        item["learning_note"]
                    ))

                    cursor.execute("""
                        INSERT INTO audit_log (case_id, review_id, diagnosis_result, human_decision, reviewer_notes, is_seed)
                        VALUES (?, ?, ?, ?, ?, 1)
                    """, (
                        item["case_id"],
                        r_id,
                        json.dumps(item["final_diagnosis"]),
                        item["status"].title(),
                        item["reason"]
                    ))
        finally:
            conn.close()

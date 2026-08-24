#!/usr/bin/env python3
"""
NetSage AI — Dataset Validation Script
Validates data/cases.csv against strict schema, integrity, and grounding rules.
"""

import csv
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CASES_CSV = BASE_DIR / "data" / "cases.csv"

VALID_CATEGORIES = {
    "VLAN",
    "GATEWAY",
    "DHCP",
    "DNS",
    "ROUTING",
    "ACL",
    "NAT",
    "WIRELESS"
}

VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
VALID_DIFFICULTIES = {"EASY", "MEDIUM", "HARD"}
VALID_DATA_STATUS = {"SYNTHETIC", "LAB_VERIFIED"}

REQUIRED_COLUMNS = [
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

def validate_dataset(csv_path: Path = CASES_CSV) -> bool:
    if not csv_path.exists():
        print(f"[ERROR] Dataset file not found: {csv_path}")
        return False

    errors = []
    warnings = []
    seen_ids = set()
    category_counts = {}
    severity_counts = {}
    status_counts = {"SYNTHETIC": 0, "LAB_VERIFIED": 0}

    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        
        # 1. Validate Columns
        fieldnames = reader.fieldnames or []
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in fieldnames]
        if missing_cols:
            errors.append(f"Missing required columns in CSV header: {missing_cols}")

        rows = list(reader)

    total_cases = len(rows)
    if total_cases < 30:
        errors.append(f"Dataset has only {total_cases} cases (minimum required is 30).")

    for idx, row in enumerate(rows, start=1):
        cid = row.get("case_id", "").strip()

        # Check unique ID
        if not cid:
            errors.append(f"Row {idx}: Empty case_id.")
            continue
        if cid in seen_ids:
            errors.append(f"Row {idx}: Duplicate case_id '{cid}'.")
        seen_ids.add(cid)

        # Check category
        cat = row.get("category", "").strip().upper()
        if cat not in VALID_CATEGORIES:
            errors.append(f"Case {cid}: Invalid category '{cat}'. Must be one of {sorted(VALID_CATEGORIES)}.")
        else:
            category_counts[cat] = category_counts.get(cat, 0) + 1

        # Check severity
        sev = row.get("severity", "").strip().upper()
        if sev not in VALID_SEVERITIES:
            errors.append(f"Case {cid}: Invalid severity '{sev}'. Must be one of {sorted(VALID_SEVERITIES)}.")
        else:
            severity_counts[sev] = severity_counts.get(sev, 0) + 1

        # Check difficulty
        diff = row.get("difficulty", "").strip().upper()
        if diff not in VALID_DIFFICULTIES:
            errors.append(f"Case {cid}: Invalid difficulty '{diff}'. Must be one of {sorted(VALID_DIFFICULTIES)}.")

        # Check OSI layer
        try:
            layer = int(row.get("expected_osi_layer", 0))
            if not (1 <= layer <= 7):
                errors.append(f"Case {cid}: Invalid OSI layer '{layer}'. Must be between 1 and 7.")
        except ValueError:
            errors.append(f"Case {cid}: Non-integer OSI layer '{row.get('expected_osi_layer')}'.")

        # Check data status
        status = row.get("data_status", "").strip().upper()
        if status not in VALID_DATA_STATUS:
            errors.append(f"Case {cid}: Invalid data_status '{status}'. Must be SYNTHETIC or LAB_VERIFIED.")
        else:
            status_counts[status] = status_counts.get(status, 0) + 1

        # Check device_context JSON
        dctx_str = row.get("device_context", "")
        if dctx_str:
            try:
                json.loads(dctx_str)
            except json.JSONDecodeError as e:
                errors.append(f"Case {cid}: Malformed device_context JSON: {e}")

        # Check required non-empty text fields
        for field in ["title", "symptom", "topology_notes", "show_outputs", "expected_fault", "expected_evidence", "expected_next_command", "expected_fix"]:
            val = row.get(field, "").strip()
            if not val:
                errors.append(f"Case {cid}: Missing or empty required field '{field}'.")

        # Check LAB_VERIFIED constraint: no placeholder text
        if status == "LAB_VERIFIED":
            so = row.get("show_outputs", "")
            for ph in ["WAITING", "TODO", "PLACEHOLDER"]:
                if ph in so.upper():
                    errors.append(f"Case {cid}: Marked as LAB_VERIFIED but show_outputs contains placeholder '{ph}'.")

        # Check PT-compatibility: inauthentic CLI commands must not appear in corrected cases
        KNOWN_FAKE_CMDS = {
            "CASE-DNS-002": "show dns records",
            "CASE-DNS-003": "show services",
            "CASE-WIFI-001": "show running-config wlan",
            "CASE-WIFI-003": "show dot11 ssid",
            "CASE-CHAL-003": "show wlan 2",
        }
        if cid in KNOWN_FAKE_CMDS:
            so_lower = row.get("show_outputs", "").lower()
            bad_cmd = KNOWN_FAKE_CMDS[cid].lower()
            if bad_cmd in so_lower:
                errors.append(
                    f"Case {cid}: show_outputs still contains inauthentic PT command "
                    f"'{KNOWN_FAKE_CMDS[cid]}'. Replace with PT GUI description."
                )

    # Check provenance consistency: known DB-verified cases must be LAB_VERIFIED in CSV
    DB_VERIFIED_CASES = {
        "CASE-VLAN-001", "CASE-VLAN-002", "CASE-DHCP-001", "CASE-DNS-001",
        "CASE-GW-001", "CASE-NAT-001", "CASE-ROUT-001", "CASE-ROUT-002",
        "CASE-ACL-001", "CASE-ACL-002", "CASE-WIFI-001",
    }
    csv_lab_verified = {r.get("case_id","").strip() for r in rows if r.get("data_status","").strip() == "LAB_VERIFIED"}
    missing_provenance = DB_VERIFIED_CASES - csv_lab_verified
    for cid_m in missing_provenance:
        errors.append(
            f"Provenance mismatch: {cid_m} has LAB_VERIFIED evidence in database "
            f"but data_status is SYNTHETIC in CSV."
        )

    # Print Summary Report
    print("=" * 60)
    print("NETSAGE AI — DATASET VALIDATION REPORT")
    print("=" * 60)
    print(f"File Path:          {csv_path}")
    print(f"Total Cases:        {total_cases}")
    print(f"Duplicate IDs:      {len(rows) - len(seen_ids)}")
    print(f"Data Status:        Synthetic: {status_counts.get('SYNTHETIC', 0)} | Lab Verified: {status_counts.get('LAB_VERIFIED', 0)}")
    print(f"Categories ({len(category_counts)}):     {dict(sorted(category_counts.items()))}")
    print(f"Severities:         {dict(sorted(severity_counts.items()))}")
    print("-" * 60)

    if errors:
        print(f"[FAIL] Found {len(errors)} validation error(s):")
        for err in errors:
            print(f"  ❌ {err}")
        print("=" * 60)
        return False
    else:
        print("[PASS] Dataset schema, enums, provenance, PT-authenticity, and integrity rules verified.")
        print("=" * 60)
        return True

if __name__ == "__main__":
    success = validate_dataset()
    sys.exit(0 if success else 1)

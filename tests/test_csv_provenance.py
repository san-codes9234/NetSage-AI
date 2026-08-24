"""
CSV provenance consistency test.
Verifies that:
  1. The 11 DB-confirmed LAB_VERIFIED cases are correctly marked in cases.csv.
  2. No extra cases are incorrectly marked LAB_VERIFIED.
  3. No placeholder text ('WAITING', 'TODO', 'PLACEHOLDER') appears in LAB_VERIFIED rows.
  4. All 36 cases load without error.

This test is the guard against stale provenance silently re-appearing.
"""
import csv
import json
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
CASES_CSV = BASE_DIR / "data" / "cases.csv"

# Exactly these 11 cases have LAB_VERIFIED evidence recorded in netsage.db
EXPECTED_LAB_VERIFIED = {
    "CASE-VLAN-001",
    "CASE-VLAN-002",
    "CASE-DHCP-001",
    "CASE-DNS-001",
    "CASE-GW-001",
    "CASE-NAT-001",
    "CASE-ROUT-001",
    "CASE-ROUT-002",
    "CASE-ACL-001",
    "CASE-ACL-002",
    "CASE-WIFI-001",
}


def load_cases():
    with open(CASES_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def test_total_case_count():
    rows = load_cases()
    assert len(rows) >= 30, f"Dataset must have at least 30 cases; found {len(rows)}"


def test_lab_verified_cases_match_db_evidence():
    """CSV LAB_VERIFIED set must exactly match the 11 DB-confirmed cases."""
    rows = load_cases()
    csv_lab_verified = {r["case_id"].strip() for r in rows if r.get("data_status", "").strip() == "LAB_VERIFIED"}

    missing_from_csv = EXPECTED_LAB_VERIFIED - csv_lab_verified
    extra_in_csv = csv_lab_verified - EXPECTED_LAB_VERIFIED

    assert not missing_from_csv, (
        f"Cases confirmed LAB_VERIFIED in DB but SYNTHETIC in CSV: {sorted(missing_from_csv)}"
    )
    assert not extra_in_csv, (
        f"Cases marked LAB_VERIFIED in CSV without DB evidence: {sorted(extra_in_csv)}"
    )


def test_no_placeholder_in_lab_verified_rows():
    """LAB_VERIFIED cases must not contain placeholder text in their show_outputs."""
    rows = load_cases()
    placeholders = ["WAITING", "TODO", "PLACEHOLDER", "SAMPLE OUTPUT"]
    for row in rows:
        if row.get("data_status", "").strip() == "LAB_VERIFIED":
            so = row.get("show_outputs", "")
            for ph in placeholders:
                assert ph not in so.upper(), (
                    f"Case {row['case_id']} is marked LAB_VERIFIED but show_outputs contains "
                    f"placeholder text '{ph}'"
                )


def test_all_cases_have_required_fields():
    """Every case must have non-empty values for critical fields."""
    rows = load_cases()
    required = ["case_id", "title", "category", "symptom", "show_outputs",
                "expected_fault", "expected_fix", "verification_method"]
    for row in rows:
        cid = row.get("case_id", "UNKNOWN")
        for field in required:
            val = row.get(field, "").strip()
            assert val, f"Case {cid}: required field '{field}' is empty"


def test_lab_verified_count_is_eleven():
    """Exactly 11 cases must be LAB_VERIFIED (the DB-confirmed set)."""
    rows = load_cases()
    count = sum(1 for r in rows if r.get("data_status", "").strip() == "LAB_VERIFIED")
    assert count == 11, f"Expected 11 LAB_VERIFIED cases, found {count}"


def test_pt_incompatible_commands_removed():
    """Previously inauthentic PT CLI commands must not appear in corrected cases."""
    rows = load_cases()
    checks = {
        "CASE-DNS-002": "show dns records",
        "CASE-DNS-003": "show services",
        "CASE-WIFI-001": "show running-config wlan",
        "CASE-WIFI-003": "show dot11 ssid",
        "CASE-CHAL-003": "show wlan 2",
    }
    for row in rows:
        cid = row.get("case_id", "").strip()
        if cid in checks:
            so = row.get("show_outputs", "").lower()
            bad_cmd = checks[cid].lower()
            assert bad_cmd not in so, (
                f"Case {cid} still contains inauthentic PT command: '{bad_cmd}'. "
                f"Replace with PT GUI description."
            )


def test_pt_cases_describe_gui_location():
    """Corrected PT cases must reference 'Packet Tracer' GUI path in show_outputs."""
    rows = load_cases()
    pt_cases = {"CASE-DNS-002", "CASE-DNS-003", "CASE-WIFI-001", "CASE-WIFI-003", "CASE-CHAL-003"}
    for row in rows:
        cid = row.get("case_id", "").strip()
        if cid in pt_cases:
            so = row.get("show_outputs", "")
            assert "Packet Tracer" in so or "GUI" in so, (
                f"Case {cid}: corrected show_outputs should mention 'Packet Tracer' or 'GUI' "
                f"to clearly label non-CLI evidence."
            )

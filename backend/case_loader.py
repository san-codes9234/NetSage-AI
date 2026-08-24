import csv
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional, Dict, Any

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

@dataclass
class Case:
    case_id: str
    title: str
    category: str
    concept: str
    severity: str
    difficulty: str
    expected_osi_layer: int
    data_status: str
    symptom: str
    topology_notes: str
    device_context: Dict[str, Any]
    show_outputs: str
    expected_fault: str
    expected_evidence: str
    expected_next_command: str
    expected_fix: str
    verification_method: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Case":
        device_ctx = data.get("device_context", {})
        if isinstance(device_ctx, str):
            try:
                device_ctx = json.loads(device_ctx)
            except Exception:
                device_ctx = {}

        return cls(
            case_id=str(data.get("case_id", "")).strip(),
            title=str(data.get("title", "")).strip(),
            category=str(data.get("category", "")).strip().upper(),
            concept=str(data.get("concept", "")).strip(),
            severity=str(data.get("severity", "")).strip().upper(),
            difficulty=str(data.get("difficulty", "MEDIUM")).strip().upper(),
            expected_osi_layer=int(data.get("expected_osi_layer", 3)),
            data_status=str(data.get("data_status", "SYNTHETIC")).strip().upper(),
            symptom=str(data.get("symptom", "")).strip(),
            topology_notes=str(data.get("topology_notes", "")).strip(),
            device_context=device_ctx,
            show_outputs=str(data.get("show_outputs", "")).strip(),
            expected_fault=str(data.get("expected_fault", "")).strip(),
            expected_evidence=str(data.get("expected_evidence", "")).strip(),
            expected_next_command=str(data.get("expected_next_command", "")).strip(),
            expected_fix=str(data.get("expected_fix", "")).strip(),
            verification_method=str(data.get("verification_method", "")).strip()
        )


class CaseLoader:
    """Handles loading and querying troubleshooting cases from CSV."""

    def __init__(self, csv_path: Optional[Path] = None):
        if csv_path is None:
            from backend.config import Config
            csv_path = Config.CASES_CSV
        self.csv_path = Path(csv_path)

    def load_all_cases(self) -> List[Case]:
        """Loads all cases from the CSV file."""
        if not self.csv_path.exists():
            return []

        cases = []
        with open(self.csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not row or not row.get("case_id"):
                    continue
                cases.append(Case.from_dict(row))
        return cases

    def get_case(self, case_id: str) -> Optional[Case]:
        """Retrieves a single case by its unique case_id."""
        cases = self.load_all_cases()
        for case in cases:
            if case.case_id == case_id:
                return case
        return None

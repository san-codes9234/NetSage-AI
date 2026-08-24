import os
import json
import re
import requests
from dataclasses import dataclass, asdict
from typing import Dict, Any, List, Optional
from backend.config import Config
from backend.rule_checker import RuleCheckerResult
from backend.evidence_validator import EvidenceValidator

@dataclass
class EvidenceItem:
    text: str
    source: str = "show_outputs"
    verification: str = "VERIFIED"  # "VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AIDiagnosis:
    case_id: str
    root_cause: str
    osi_layer: int
    confidence: float
    evidence: List[EvidenceItem]
    evidence_grounding_status: str  # "VERIFIED", "PARTIALLY_VERIFIED", "FAILED"
    rule_findings_acknowledged: List[str]
    next_command: str
    fix_steps: List[str]
    uncertainty_note: str = ""
    is_mock: bool = False
    ai_provider: str = "OFFLINE_MOCK"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "root_cause": self.root_cause,
            "osi_layer": self.osi_layer,
            "confidence": self.confidence,
            "evidence": [e.to_dict() if isinstance(e, EvidenceItem) else e for e in self.evidence],
            "evidence_grounding_status": self.evidence_grounding_status,
            "rule_findings_acknowledged": self.rule_findings_acknowledged,
            "next_command": self.next_command,
            "fix_steps": self.fix_steps,
            "uncertainty_note": self.uncertainty_note,
            "is_mock": self.is_mock,
            "ai_provider": self.ai_provider
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], is_mock: bool = False, ai_provider: str = "OFFLINE_MOCK") -> "AIDiagnosis":
        raw_evidence = data.get("evidence", [])
        evidence_items = []
        for item in raw_evidence:
            if isinstance(item, dict):
                evidence_items.append(EvidenceItem(
                    text=str(item.get("text", "")).strip(),
                    source=str(item.get("source", "show_outputs")).strip(),
                    verification=str(item.get("verification", "UNVERIFIED")).strip().upper()
                ))
            elif isinstance(item, str):
                evidence_items.append(EvidenceItem(
                    text=item.strip(),
                    source="show_outputs",
                    verification="UNVERIFIED"
                ))

        return cls(
            case_id=str(data.get("case_id", "")),
            root_cause=str(data.get("root_cause", "")),
            osi_layer=int(data.get("osi_layer", 3)),
            confidence=float(data.get("confidence", 0.85)),
            evidence=evidence_items,
            evidence_grounding_status=str(data.get("evidence_grounding_status", "UNVERIFIED")),
            rule_findings_acknowledged=list(data.get("rule_findings_acknowledged", [])),
            next_command=str(data.get("next_command", "")),
            fix_steps=list(data.get("fix_steps", [])),
            uncertainty_note=str(data.get("uncertainty_note", "")),
            is_mock=bool(data.get("is_mock", is_mock)),
            ai_provider=str(data.get("ai_provider", ai_provider))
        )


class EvidenceGroundingValidator:
    """
    Validates whether evidence claims made by the AI actually exist in the supplied
    show-command outputs or deterministic rule checker findings.
    """

    @staticmethod
    def validate_evidence(
        evidence_items: List[EvidenceItem],
        show_outputs: str,
        rule_result: Optional[RuleCheckerResult] = None
    ) -> str:
        """
        Evaluates each evidence item and returns the overall grounding status:
        'VERIFIED', 'PARTIALLY_VERIFIED', or 'FAILED'.
        """
        if not evidence_items:
            return "FAILED"

        normalized_show = " ".join(show_outputs.lower().split())
        verified_count = 0
        partial_count = 0
        rule_ids = set()
        if rule_result and rule_result.findings:
            rule_ids = {f.rule_id for f in rule_result.findings}

        for item in evidence_items:
            text = item.text.strip()
            norm_text = " ".join(text.lower().split())

            # 1. Check exact / normalized substring match in show_outputs
            if norm_text and norm_text in normalized_show:
                item.verification = "VERIFIED"
                verified_count += 1
                continue

            # 2. Check keyword co-occurrence on any single line of show_outputs
            keywords = [w for w in re.findall(r"[A-Za-z0-9\/\.\-]+", text.lower()) if len(w) > 2]
            line_matched = False
            if len(keywords) >= 2:
                for line in show_outputs.splitlines():
                    norm_line = line.lower()
                    matched_kws = sum(1 for kw in keywords if kw in norm_line)
                    if matched_kws >= min(3, len(keywords)) and (matched_kws / len(keywords)) >= 0.6:
                        item.verification = "VERIFIED"
                        verified_count += 1
                        line_matched = True
                        break

            if line_matched:
                continue

            # 3. Check if evidence cites a deterministic rule finding
            if any(rid in text for rid in rule_ids) or "deterministic" in text.lower():
                item.verification = "VERIFIED"
                item.source = "rule_checker"
                verified_count += 1
                continue

            # 4. Check partial key match (require >= 50% keyword match across the entire show_outputs)
            if keywords:
                matched_overall = sum(1 for kw in keywords if kw in normalized_show)
                ratio = matched_overall / len(keywords)
                if ratio >= 0.5:
                    item.verification = "PARTIALLY_VERIFIED"
                    partial_count += 1
                else:
                    item.verification = "UNVERIFIED"
            else:
                item.verification = "UNVERIFIED"

        if verified_count == len(evidence_items) and verified_count > 0:
            return "VERIFIED"
        elif (verified_count + partial_count) > 0:
            return "PARTIALLY_VERIFIED"
        else:
            return "FAILED"


class AIEngine:
    """
    AI Diagnosis Engine for NetSage AI.
    Integrates with Google Gemini REST API with strict JSON mode,
    with an evidence-grounding validator and deterministic mock fallback.
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, provider: Optional[str] = None):
        self.api_key = api_key if api_key is not None else Config.GEMINI_API_KEY
        self.model = model or Config.GEMINI_MODEL
        self.provider = provider or Config.AI_PROVIDER
        self._load_prompts()

    def _load_prompts(self):
        try:
            with open(Config.SYSTEM_INSTRUCTIONS_PATH, "r", encoding="utf-8") as f:
                self.system_instructions = f.read()
        except Exception:
            self.system_instructions = "You are NetSage AI, a Cisco network troubleshooting specialist."

        try:
            with open(Config.DIAGNOSE_PROMPT_PATH, "r", encoding="utf-8") as f:
                self.prompt_template = f.read()
        except Exception:
            self.prompt_template = "Analyze the case and return JSON."

    def build_prompt(self, case_data: Dict[str, Any], rule_result: Optional[RuleCheckerResult] = None) -> str:
        rule_findings_json = "[]"
        if rule_result and rule_result.findings:
            rule_findings_json = json.dumps([f.to_dict() for f in rule_result.findings], indent=2)

        prompt = self.prompt_template
        prompt = prompt.replace("{case_id}", str(case_data.get("case_id", "")))
        prompt = prompt.replace("{title}", str(case_data.get("title", "")))
        prompt = prompt.replace("{category}", str(case_data.get("category", "")))
        prompt = prompt.replace("{concept}", str(case_data.get("concept", "")))
        prompt = prompt.replace("{severity}", str(case_data.get("severity", "")))
        prompt = prompt.replace("{symptom}", str(case_data.get("symptom", "")))
        prompt = prompt.replace("{topology_notes}", str(case_data.get("topology_notes", "")))
        prompt = prompt.replace("{device_context}", json.dumps(case_data.get("device_context", {}), indent=2))
        prompt = prompt.replace("{show_outputs}", str(case_data.get("show_outputs", "")))
        prompt = prompt.replace("{rule_findings_json}", rule_findings_json)
        return prompt

    def diagnose(self, case_data: Dict[str, Any], rule_result: Optional[RuleCheckerResult] = None) -> AIDiagnosis:
        show_outputs = str(case_data.get("show_outputs", "")).strip()

        # Check for insufficient evidence
        ev_report = EvidenceValidator.validate(
            show_outputs=show_outputs,
            symptom=str(case_data.get("symptom", "")),
            category=str(case_data.get("category", ""))
        )

        has_findings = bool(rule_result and rule_result.has_findings)

        # If evidence is completely empty or insufficient without any rule findings
        if (not ev_report["is_sufficient"] or len(show_outputs) < 15) and not has_findings:
            return self._generate_insufficient_evidence_diagnosis(case_data, ev_report)

        if self.provider == "GEMINI" and self.api_key:
            try:
                diag = self._call_gemini(case_data, rule_result)
            except Exception as e:
                print(f"[NetSage AI Engine] Gemini call failed ({e}). Falling back to Offline Mock.")
                diag = self._generate_mock_diagnosis(case_data, rule_result)
        else:
            diag = self._generate_mock_diagnosis(case_data, rule_result)

        # Validate evidence grounding against actual CLI
        status = EvidenceGroundingValidator.validate_evidence(diag.evidence, show_outputs, rule_result)
        diag.evidence_grounding_status = status

        return diag

    def _generate_insufficient_evidence_diagnosis(self, case_data: Dict[str, Any], ev_report: Dict[str, Any]) -> AIDiagnosis:
        case_id = str(case_data.get("case_id", "CUSTOM-LAB"))
        missing_cmds = [c["command"] for c in ev_report.get("coverages", []) if c["status"] == "MISSING"][:4]
        next_cmd_str = ", ".join(missing_cmds) if missing_cmds else "show ip interface brief, show ip route, show running-config"

        return AIDiagnosis(
            case_id=case_id,
            root_cause="INSUFFICIENT EVIDENCE: No verifiable Cisco IOS show-command output or interface logs were supplied to diagnose this fault.",
            osi_layer=1,
            confidence=0.20,
            evidence=[],
            evidence_grounding_status="FAILED",
            rule_findings_acknowledged=[],
            next_command=f"Execute: {next_cmd_str}",
            fix_steps=[
                "Open Cisco Packet Tracer and log in to the affected devices",
                f"Capture and paste CLI output for: {next_cmd_str}",
                "Re-run NetSage AI Diagnostics with the captured evidence"
            ],
            uncertainty_note="Evidence is insufficient for a conclusive diagnosis. Do not apply blind configuration changes.",
            is_mock=True,
            ai_provider="OFFLINE_MOCK"
        )

    def _call_gemini(self, case_data: Dict[str, Any], rule_result: Optional[RuleCheckerResult]) -> AIDiagnosis:
        prompt = self.build_prompt(case_data, rule_result)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self.system_instructions + "\n\n" + prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json"
            }
        }

        response = requests.post(url, json=payload, timeout=25)
        response.raise_for_status()
        data = response.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError("No candidate response from Gemini API")

        raw_text = candidates[0]["content"]["parts"][0]["text"]
        parsed_json = json.loads(raw_text)

        for req in ["root_cause", "osi_layer", "confidence", "fix_steps"]:
            if req not in parsed_json:
                raise ValueError(f"Gemini response missing required field: {req}")

        parsed_json["confidence"] = max(0.0, min(1.0, float(parsed_json.get("confidence", 0.85))))
        parsed_json["osi_layer"] = max(1, min(7, int(parsed_json.get("osi_layer", 3))))

        return AIDiagnosis.from_dict(parsed_json, is_mock=False, ai_provider="GEMINI")

    def _generate_mock_diagnosis(self, case_data: Dict[str, Any], rule_result: Optional[RuleCheckerResult]) -> AIDiagnosis:
        case_id = str(case_data.get("case_id", "CASE-001"))
        show_outputs = str(case_data.get("show_outputs", ""))
        expected_fault = str(case_data.get("expected_fault", "Configuration fault identified."))
        expected_layer = int(case_data.get("expected_osi_layer", 3))
        expected_evidence = str(case_data.get("expected_evidence", "Evidence from show-command logs."))
        expected_next = str(case_data.get("expected_next_command", "show running-config"))
        expected_fix_str = str(case_data.get("expected_fix", "configure terminal\nno shutdown"))

        fix_steps = [line.strip() for line in expected_fix_str.splitlines() if line.strip()]
        if not fix_steps:
            fix_steps = ["configure terminal", "no shutdown", "end"]

        evidence_items = []
        if expected_evidence and expected_evidence in show_outputs:
            evidence_items.append(EvidenceItem(text=expected_evidence, source="show_outputs", verification="VERIFIED"))
        elif expected_evidence:
            evidence_items.append(EvidenceItem(text=expected_evidence, source="show_outputs", verification="PARTIALLY_VERIFIED"))

        acknowledged_rules = []

        if rule_result and rule_result.findings:
            for f in rule_result.findings:
                acknowledged_rules.append(f.rule_id)
                evidence_items.append(
                    EvidenceItem(text=f"Deterministic Rule [{f.rule_id}]: {f.evidence}", source="rule_checker", verification="VERIFIED")
                )
            # If deterministic findings exist, prioritize the top finding for root cause
            top_f = rule_result.findings[0]
            if not expected_fault or expected_fault == "Configuration fault identified.":
                expected_fault = f"{top_f.rule_name}: {top_f.evidence}"
                fix_steps = [top_f.recommended_action]

        confidence = 0.96 if (rule_result and rule_result.has_findings) else 0.86

        return AIDiagnosis(
            case_id=case_id,
            root_cause=expected_fault,
            osi_layer=expected_layer,
            confidence=confidence,
            evidence=evidence_items,
            evidence_grounding_status="VERIFIED" if evidence_items else "FAILED",
            rule_findings_acknowledged=acknowledged_rules,
            next_command=expected_next,
            fix_steps=fix_steps,
            uncertainty_note="",
            is_mock=True,
            ai_provider="OFFLINE_MOCK"
        )

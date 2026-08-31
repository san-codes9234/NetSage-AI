import sys
from pathlib import Path

# Ensure project root is on sys.path for direct script execution
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import os
import json
from typing import Optional
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from backend.config import Config
from backend.case_loader import CaseLoader
from backend.rule_checker import DeterministicRuleChecker
from backend.ai_engine import AIEngine
from backend.review_manager import ReviewManager
from backend.evidence_validator import EvidenceValidator
from backend.database import init_db, get_db_connection

def create_app(db_path: Optional[str] = None, case_loader: Optional[CaseLoader] = None) -> Flask:
    frontend_dir = Config.BASE_DIR / "frontend"
    app = Flask(__name__, static_folder=str(frontend_dir), static_url_path="")
    CORS(app)

    db = db_path or Config.DATABASE_PATH
    init_db(db)
    review_mgr = ReviewManager(db)
    review_mgr.seed_documented_corrections()

    loader = case_loader or CaseLoader(Config.CASES_CSV)
    rule_checker = DeterministicRuleChecker()
    ai_engine = AIEngine()

    # --------------------------------------------------------------------------
    # Frontend Static Routes
    # --------------------------------------------------------------------------
    @app.route("/")
    def serve_index():
        return send_from_directory(app.static_folder, "index.html")

    @app.route("/<path:path>")
    def serve_static(path):
        file_path = Path(app.static_folder) / path
        if file_path.exists():
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, "index.html")

    # --------------------------------------------------------------------------
    # REST API Endpoints
    # --------------------------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health_check():
        provider_name = "Gemini API" if (ai_engine.provider == "GEMINI" and ai_engine.api_key) else "Offline Development Mock"
        return jsonify({
            "status": "healthy",
            "service": "NetSage AI Backend",
            "ai_provider": provider_name,
            "ai_provider_mode": ai_engine.provider,
            "model": ai_engine.model,
            "data_status": "SYNTHETIC_DEVELOPMENT",
            "version": "1.0.0"
        }), 200

    @app.route("/api/evidence/validate", methods=["POST"])
    def validate_evidence():
        """Validates Cisco IOS CLI evidence coverage and identifies diagnostic gaps."""
        data = request.get_json() or {}
        show_outputs = data.get("show_outputs", "")
        symptom = data.get("symptom", "")
        category = data.get("category", "")

        report = EvidenceValidator.validate(
            show_outputs=show_outputs,
            symptom=symptom,
            category=category
        )
        return jsonify({"success": True, "report": report}), 200

    @app.route("/api/cases", methods=["GET"])
    def get_cases():
        try:
            cases = loader.load_all_cases()
            db_statuses = {}
            conn = get_db_connection(review_mgr.db_path)
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT case_id, verification_status FROM reviews ORDER BY timestamp ASC")
                for row in cursor.fetchall():
                    db_statuses[row["case_id"]] = row["verification_status"]
            finally:
                conn.close()

            case_list = []
            for c in cases:
                cd = c.to_dict()
                if c.case_id in db_statuses:
                    cd["data_status"] = db_statuses[c.case_id]
                case_list.append(cd)

            return jsonify({
                "success": True,
                "count": len(cases),
                "cases": case_list
            }), 200
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to load cases: {str(e)}"}), 500

    @app.route("/api/cases/<case_id>", methods=["GET"])
    def get_case(case_id: str):
        case = loader.get_case(case_id)
        if not case:
            return jsonify({"success": False, "error": f"Case with ID '{case_id}' not found."}), 404

        latest_review = review_mgr.get_latest_review_for_case(case_id)
        cd = case.to_dict()
        if latest_review and latest_review.get("verification_status"):
            cd["data_status"] = latest_review["verification_status"]

        return jsonify({
            "success": True,
            "case": cd,
            "latest_review": latest_review
        }), 200

    @app.route("/api/diagnose", methods=["POST"])
    def diagnose_custom():
        """Diagnoses a custom case or user-edited evidence."""
        data = request.get_json() or {}
        case_id = data.get("case_id", "CUSTOM-LAB")
        
        # Merge with existing case defaults if case_id exists
        existing_case = loader.get_case(case_id) if case_id else None
        base_data = existing_case.to_dict() if existing_case else {
            "case_id": case_id,
            "title": data.get("title", "Custom Lab Diagnosis"),
            "category": data.get("category", "GENERAL"),
            "concept": data.get("concept", "Packet Tracer Lab"),
            "severity": data.get("severity", "HIGH"),
            "difficulty": "MEDIUM",
            "expected_osi_layer": 3,
            "data_status": "SYNTHETIC",
            "symptom": "",
            "topology_notes": "",
            "device_context": {},
            "show_outputs": "",
            "expected_fault": "",
            "expected_evidence": "",
            "expected_next_command": "",
            "expected_fix": "",
            "verification_method": ""
        }

        # Override with user-provided fields
        if "symptom" in data:
            base_data["symptom"] = data["symptom"]
        if "topology_notes" in data:
            base_data["topology_notes"] = data["topology_notes"]
        if "show_outputs" in data:
            base_data["show_outputs"] = data["show_outputs"]
        if "device_context" in data:
            base_data["device_context"] = data["device_context"]

        try:
            # Step 1: Run Evidence Coverage Validation
            ev_report = EvidenceValidator.validate(
                show_outputs=base_data.get("show_outputs", ""),
                symptom=base_data.get("symptom", ""),
                category=base_data.get("category", "")
            )

            # Step 2: Run Deterministic Rule Engine
            rule_result = rule_checker.evaluate_case(base_data)

            # Step 3: Run AI Engine with Grounding Validation
            diagnosis = ai_engine.diagnose(base_data, rule_result)

            return jsonify({
                "success": True,
                "case_id": case_id,
                "data_status": base_data.get("data_status", "SYNTHETIC"),
                "evidence_coverage": ev_report,
                "rule_engine": rule_result.to_dict(),
                "ai_diagnosis": diagnosis.to_dict()
            }), 200
        except Exception as e:
            return jsonify({
                "success": False,
                "error": f"Diagnostic analysis failed: {str(e)}"
            }), 500

    @app.route("/api/diagnose/<case_id>", methods=["POST"])
    def diagnose_case(case_id: str):
        case = loader.get_case(case_id)
        if not case:
            return jsonify({"success": False, "error": f"Case '{case_id}' not found."}), 404

        try:
            case_data = case.to_dict()
            # If user sent JSON overrides (e.g. edited symptom or show_outputs)
            req_data = request.get_json(silent=True) or {}
            if req_data:
                if "symptom" in req_data:
                    case_data["symptom"] = req_data["symptom"]
                if "topology_notes" in req_data:
                    case_data["topology_notes"] = req_data["topology_notes"]
                if "show_outputs" in req_data:
                    case_data["show_outputs"] = req_data["show_outputs"]

            # Step 1: Run Evidence Coverage Validation
            ev_report = EvidenceValidator.validate(
                show_outputs=case_data.get("show_outputs", ""),
                symptom=case_data.get("symptom", ""),
                category=case_data.get("category", "")
            )

            # Step 2: Run Deterministic Rule Engine
            rule_result = rule_checker.evaluate_case(case_data)

            # Step 3: Run AI Engine with Grounding Validation
            diagnosis = ai_engine.diagnose(case_data, rule_result)

            return jsonify({
                "success": True,
                "case_id": case_id,
                "data_status": case.data_status,
                "evidence_coverage": ev_report,
                "rule_engine": rule_result.to_dict(),
                "ai_diagnosis": diagnosis.to_dict()
            }), 200
        except Exception as e:
            return jsonify({
                "success": False,
                "error": f"Diagnostic analysis failed: {str(e)}"
            }), 500

    @app.route("/api/review/<case_id>", methods=["POST"])
    def submit_review(case_id: str):
        case = loader.get_case(case_id)
        # Allow review on custom cases or existing cases
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "Missing JSON request body."}), 400

        review_status = data.get("review_status", "").upper()
        if review_status not in ("ACCEPTED", "EDITED", "REJECTED"):
            return jsonify({"success": False, "error": f"Invalid review status '{review_status}'."}), 422

        reviewer_reason = data.get("reviewer_reason", "").strip()
        if review_status in ("EDITED", "REJECTED") and not reviewer_reason:
            return jsonify({"success": False, "error": f"Reviewer reason is mandatory when marking a diagnosis as {review_status}."}), 400

        try:
            result = review_mgr.submit_review(
                case_id=case_id,
                review_status=review_status,
                reviewer_name=data.get("reviewer_name", "Network Operator"),
                original_ai_diagnosis=data.get("original_ai_diagnosis", {}),
                final_diagnosis=data.get("final_diagnosis", {}),
                reviewer_reason=reviewer_reason,
                applied_fix_verified=data.get("applied_fix_verified", False),
                verification_status=data.get("verification_status", "UNVERIFIED"),
                verification_evidence=data.get("verification_evidence", ""),
                verification_result=data.get("verification_result", ""),
                observed_result=data.get("observed_result", ""),
                verified_fix=data.get("verified_fix", ""),
                ai_fault_summary=data.get("ai_fault_summary", ""),
                root_cause_of_ai_error=data.get("root_cause_of_ai_error", ""),
                learning_note=data.get("learning_note", "")
            )
            return jsonify({"success": True, "result": result}), 200
        except ValueError as ve:
            return jsonify({"success": False, "error": str(ve)}), 400
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to record review: {str(e)}"}), 500

    @app.route("/api/verify/<case_id>", methods=["POST"])
    def record_verification(case_id: str):
        """Records Packet Tracer test output and sets LAB_VERIFIED / VERIFICATION_FAILED."""
        data = request.get_json() or {}
        v_result = data.get("verification_result", "").upper()
        if v_result not in ("PASS", "FAIL"):
            return jsonify({"success": False, "error": "Verification result must be 'PASS' or 'FAIL'."}), 400

        v_evidence = data.get("verification_evidence", "").strip()
        if not v_evidence:
            return jsonify({"success": False, "error": "Verification evidence (CLI test output) is required."}), 400

        try:
            result = review_mgr.record_lab_verification(
                case_id=case_id,
                verification_result=v_result,
                verification_evidence=v_evidence,
                observed_result=data.get("observed_result", "").strip(),
                verified_fix=data.get("verified_fix", "").strip(),
                reviewer_name=data.get("reviewer_name", "Network Operator"),
                review_id=data.get("review_id")
            )
            return jsonify({"success": True, "result": result}), 200
        except ValueError as ve:
            return jsonify({"success": False, "error": str(ve)}), 400
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to record verification: {str(e)}"}), 500

    @app.route("/api/dashboard/stats", methods=["GET"])
    def get_dashboard_stats():
        try:
            stats = review_mgr.get_dashboard_stats(loader)
            return jsonify({"success": True, "stats": stats}), 200
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to calculate stats: {str(e)}"}), 500

    @app.route("/api/responsible-ai-log", methods=["GET"])
    def get_responsible_ai_log():
        try:
            logs = review_mgr.get_responsible_ai_logs()
            return jsonify({
                "success": True,
                "count": len(logs),
                "logs": logs
            }), 200
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to retrieve logs: {str(e)}"}), 500

    return app

app = create_app()

if __name__ == "__main__":
    print(f"[*] Starting NetSage AI Server on http://{Config.HOST}:{Config.PORT}")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)

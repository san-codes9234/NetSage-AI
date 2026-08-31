# NetSage AI — Cisco Packet Tracer Troubleshooting Assistant

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-71%20passing-brightgreen.svg)](https://github.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**NetSage AI** is an AI-assisted network troubleshooting system with mandatory human-in-the-loop verification designed for Cisco Packet Tracer and enterprise networking labs.

---

## 📌 Implementation Status Notice

> **CURRENT STATUS: SOFTWARE IMPLEMENTATION HARDENED & TESTED**  
> All backend logic, deterministic rule checkers, AI reasoning prompts, evidence-grounding validators, human review workflows, SQLite persistence, and UI components are fully implemented and verified via 71 automated tests.  
> **Note**: The 36 cases in `data/cases.csv` currently contain **synthetic development evidence** and 0 `.pkt` topology files exist in `packet_tracer/topologies/`. Real Packet Tracer verification will occur in Phase 2.

---

## ⚡ Core Features

- **Pure-Python Deterministic Rule Engine**:
  - `RULE-DUP-IP`: Duplicate IP address conflict detection.
  - `RULE-SUBNET-MASK`: Subnet boundary partition and mask inconsistency detection using `ipaddress.IPv4Network`.
  - `RULE-GW-MISMATCH`: Default gateway outside host subnet or unmatched on router interfaces.
  - `RULE-INT-DOWN`: Interface administratively down, line down, or err-disabled detection.
  - `RULE-MISSING-VLAN`: Access port assigned to undefined switch VLAN.
  - `RULE-MISSING-ROUTE`: Missing destination subnet prefix in routing table.
- **Evidence-Grounded AI Engine**:
  - Interfaces with Google Gemini API (`gemini-2.0-flash`) via structured JSON mode.
  - High-fidelity offline deterministic mock fallback when no API key is provided.
  - `EvidenceGroundingValidator` cross-references AI evidence claims against raw CLI output, tagging claims as `VERIFIED`, `PARTIALLY_VERIFIED`, or `UNVERIFIED`.
- **Human-in-the-Loop Governance**:
  - Review pathways: `ACCEPT` (approve diagnosis), `EDIT` (correct AI error with mandatory reason), `REJECT` (flag policy violations).
  - SQLite persistence preserving original AI output, human correction, and verification state.
- **Responsible AI Audit Trail**:
  - Full audit logging of AI errors, human corrections, root cause analysis, and learnings.
- **Executive Dashboard**:
  - Live KPIs (Total Cases, Human Agreement Rate, Review Outcomes) and Chart.js analytics.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.10+, Flask, Flask-CORS, python-dotenv, requests
- **Database**: SQLite 3 (`data/netsage.db`)
- **Frontend**: HTML5, CSS3 (Dark Terminal Engineering Theme), Vanilla ES6+ JavaScript, Chart.js
- **Testing**: pytest (38 unit and integration tests)

---

## 🚀 Getting Started (Windows & Cross-Platform)

### 1. Clone & Set Up Virtual Environment

```powershell
# Open terminal in project root
python -m venv .venv
.venv\Scripts\activate
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
copy .env.example .env
```

*(Optional)* To use live Google Gemini API instead of the offline mock:
```ini
GEMINI_API_KEY=your_google_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash
AI_PROVIDER=GEMINI
```

### 4. Validate Dataset Integrity

```powershell
python scripts/validate_dataset.py
```

### 5. Run Automated Tests

```powershell
python -m pytest -v
```

### 6. Start the Application Server

```powershell
python backend/app.py
```

Open your browser and navigate to:
👉 **`http://127.0.0.1:5000`**

---

## 📁 Repository Structure

```text
NetSage_AI/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
│
├── data/
│   ├── cases.csv                      # 36 structured troubleshooting cases
│   └── netsage.db                     # SQLite database (reviews & audit log)
│
├── packet_tracer/
│   ├── topologies/                    # Destination for .pkt lab files
│   └── README.md
│
├── prompts/
│   ├── diagnose_prompt.md             # Structured AI prompt template with few-shot examples
│   └── system_instructions.md         # System instructions with FACT/INFERENCE/UNKNOWN rules
│
├── backend/
│   ├── __init__.py
│   ├── app.py                         # Flask REST API and static server
│   ├── config.py                      # Environment and path configuration
│   ├── database.py                    # SQLite schema and connection helpers
│   ├── case_loader.py                 # Case dataclass and CSV parser
│   ├── rule_checker.py                # Deterministic rule engine (6 rules)
│   ├── ai_engine.py                   # Gemini REST client & EvidenceGroundingValidator
│   └── review_manager.py              # Human review lifecycle and KPI calculator
│
├── frontend/
│   ├── index.html                     # Single-page web application
│   ├── css/
│   │   └── style.css                  # Dark-mode terminal design system
│   └── js/
│       ├── api.js                     # REST API client
│       ├── app.js                     # Global utilities, escaping, and toast system
│       ├── case_viewer.js             # Case catalog, terminal viewer, and diagnosis controller
│       ├── review.js                  # Accept / Edit / Reject modal controller
│       └── dashboard.js               # Chart.js analytics and Responsible AI table
│
├── scripts/
│   ├── build_cases_csv.py             # Case dataset generator
│   └── validate_dataset.py            # Dataset integrity and schema validator
│
├── docs/
│   ├── architecture.md                # System architecture specification
│   ├── development_status.md          # Current software vs lab verification status
│   ├── responsible_ai_log.md          # Responsible AI case studies and audit trail
│   ├── demo_script.md                 # 5-7 minute presentation demo script
│   └── labs/
│       └── CASE-VLAN-001.md           # Ground-truth lab guide for CASE-VLAN-001
│
└── tests/
    ├── __init__.py
    ├── test_case_loader.py            # Dataset loading and schema tests
    ├── test_rule_checker.py           # Positive/negative tests for all 6 rules
    ├── test_ai_engine.py              # Prompt builder, grounding, and mock tests
    ├── test_review_manager.py         # Human review and dashboard KPI tests
    └── test_api.py                    # REST API integration tests
```

---

## 🧪 Testing Summary
 
NetSage AI includes **71 automated tests** covering:
- **Case Loader** (`test_case_loader.py`): 5 tests verifying schema, enums, JSON parsing, and challenge case availability.
- **Rule Checker** (`test_rule_checker.py`, `test_rule_checker_expanded.py`): 17 tests verifying positive, negative, and boundary conditions for all 6 deterministic rules.
- **Routing Protocol Rules** (`test_ospf_rip_rules.py`): 12 tests validating OSPF MTU, area mismatch, passive interface, and RIP auto-summary rules.
- **AI Engine & Grounding** (`test_ai_engine.py`, `test_ai_insufficient_evidence.py`, `test_evidence_validator.py`): 10 tests verifying prompt formatting, evidence grounding validation (`VERIFIED`, `PARTIALLY_VERIFIED`, `FAILED`), insufficient evidence handling, and mock fallback diagnosis.
- **Review Manager & HITL Workflow** (`test_review_manager.py`, `test_verification_workflow.py`): 10 tests verifying `ACCEPTED`, `EDITED`, `REJECTED` workflows, mandatory reason validation, dynamic Agreement Rate calculation, lab verification status transitions, and `is_seed` flags.
- **REST API Integration** (`test_api.py`): 10 tests verifying status codes, response envelopes, error handling (400, 404, 422), and static file delivery.
- **Dataset Provenance** (`test_csv_provenance.py`): 7 tests ensuring integrity of the 36-case dataset across all domains.

---

## 📄 License
This project is licensed under the MIT License.

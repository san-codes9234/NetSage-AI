# NetSage AI — System Architecture Specification

## 1. Executive Summary
**NetSage AI** is a specialized network troubleshooting assistant engineered for Cisco Packet Tracer and enterprise lab environments. It integrates a pure-Python deterministic rule checker with Google Gemini structured AI diagnostics and a mandatory human-in-the-loop review workflow.

---

## 2. Multi-Layer Diagnostic Pipeline

```text
+-------------------------------------------------------------------------+
|                       Cisco IOS Network Evidence                        |
|      (CLI show outputs, interface status, routing tables, symptoms)     |
+-------------------------------------------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                  Layer 1: Deterministic Rule Engine                     |
|                      (backend/rule_checker.py)                          |
|  - RULE-DUP-IP        : Duplicate IP conflicts                         |
|  - RULE-SUBNET-MASK   : Boundary partition & mask mismatch             |
|  - RULE-GW-MISMATCH   : Gateway outside subnet or unassigned           |
|  - RULE-INT-DOWN      : Admin down, down/down, err-disabled            |
|  - RULE-MISSING-VLAN  : Access port mapped to undefined VLAN           |
|  - RULE-MISSING-ROUTE : Missing destination prefix in routing table    |
+-------------------------------------------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                     Layer 2: AI Diagnosis Engine                        |
|                       (backend/ai_engine.py)                            |
|  - Google Gemini REST API (Structured JSON Mode)                       |
|  - High-Fidelity Deterministic Offline Mock Fallback                   |
|  - Formats: Root Cause, OSI Layer, Confidence, Next Command, Fix Steps  |
+-------------------------------------------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                 Layer 3: Evidence Grounding Validator                   |
|                 (EvidenceGroundingValidator in ai_engine.py)            |
|  - Cross-checks AI evidence claims against raw CLI logs & rule findings |
|  - Tags claims: VERIFIED, PARTIALLY_VERIFIED, UNVERIFIED                |
+-------------------------------------------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                Layer 4: Human-in-the-Loop Review Console                |
|                    (backend/review_manager.py)                          |
|  - ACCEPT : Approve diagnosis and record verified fix                   |
|  - EDIT   : Correct AI misdiagnoses with mandatory reason               |
|  - REJECT : Reject diagnoses that violate network security policy       |
+-------------------------------------------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                 Layer 5: SQLite Persistence & Analytics                 |
|                   (data/netsage.db & frontend dashboard)                |
|  - reviews table (review_status, original_ai, final_diag, is_seed)      |
|  - responsible_ai_log (error cause, human correction, learnings)        |
|  - Live KPIs & Chart.js Visualizations                                  |
+-------------------------------------------------------------------------+
```

---

## 3. Technology Stack

- **Backend**: Python 3.10+ / Flask / Flask-CORS
- **AI Integration**: Google Gemini API (`gemini-2.0-flash`) via REST JSON schema + Offline Mock Fallback
- **Deterministic Engine**: Python Standard Library (`ipaddress`, `re`, `json`, `csv`)
- **Database**: SQLite 3 (`data/netsage.db`)
- **Frontend**: Vanilla HTML5 / Modern Dark Terminal CSS3 / Vanilla ES6+ JavaScript
- **Data Visualization**: Chart.js
- **Testing Framework**: pytest (38 comprehensive unit & integration tests)

---

## 4. API Endpoints

| Method | Endpoint | Description | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | System health, AI provider mode, and data status | `200` |
| `GET` | `/api/cases` | Retrieve all 36 troubleshooting scenarios | `200`, `500` |
| `GET` | `/api/cases/<case_id>` | Retrieve specific case and latest review | `200`, `404` |
| `POST` | `/api/diagnose/<case_id>` | Execute rule engine and AI diagnosis | `200`, `404`, `500` |
| `POST` | `/api/review/<case_id>` | Submit human review (Accept / Edit / Reject) | `200`, `400`, `404`, `422` |
| `GET` | `/api/dashboard/stats` | Retrieve live KPIs and category/severity metrics | `200`, `500` |
| `GET` | `/api/responsible-ai-log` | Retrieve Responsible AI audit trail | `200`, `500` |

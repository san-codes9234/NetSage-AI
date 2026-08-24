# NetSage AI — Presentation & Video Demonstration Script

**Project Title**: NetSage AI — Cisco Packet Tracer Troubleshooting Assistant  
**Target Duration**: 5 to 7 Minutes  
**Audience**: Cisco Project Evaluators, Networking Instructors, Systems Engineers

---

## Part 1: Current Software Demonstration (Development & Test Phase)

*This walkthrough demonstrates the software mechanics, deterministic rule engine, AI reasoning, and human-in-the-loop review workflow using the development dataset.*

### Step 1: System Overview & Architecture (1 Minute)
1. Open the NetSage AI Web Interface (`http://127.0.0.1:5000`).
2. Show the **Development Dataset Notice** and **AI Engine Status** in the header.
3. Explain the multi-layer pipeline:
   - Cisco IOS CLI Evidence -> Deterministic Rule Engine (`backend/rule_checker.py`) -> LLM Reasoning (`backend/ai_engine.py`) -> Evidence Grounding Validation -> Human Review -> SQLite Persistence.

### Step 2: Case Catalog & Filtering (1 Minute)
1. Navigate to the **Case Catalog** tab.
2. Demonstrate domain filtering (VLAN, Gateway, DHCP, DNS, Routing, ACL, NAT, Wireless).
3. Search for `CASE-VLAN-001` and click the card to open the **Diagnostic Console**.

### Step 3: Diagnostic Analysis & Evidence Grounding (2 Minutes)
1. In the **Diagnostic Console**, show the observed symptom, topology context, and Cisco IOS CLI logs in the dark terminal.
2. Click **Run NetSage AI Diagnostics**.
3. Point out the two distinct result sections:
   - **Deterministic Rule Engine**: Flags `RULE-INT-DOWN` on `GigabitEthernet0/0.30` with `verified: True`.
   - **AI Diagnosis**: Analyzes the root cause (Router-on-a-Stick sub-interface disabled), reports Layer 3, computes confidence (96%), and cites verified evidence.
   - **Evidence Grounding Status**: Shows `Grounding: VERIFIED` based on substring and line matching.

### Step 4: Human-in-the-Loop Review Console (1.5 Minutes)
1. Explain Cisco governance requirement: AI suggestions must never be applied autonomously without human sign-off.
2. Demonstrate the three review pathways:
   - **Accept**: Validates diagnosis and records verified remediation.
   - **Edit & Correct**: Pre-populates AI diagnosis into an editor, allowing the operator to adjust root cause or commands and submit a mandatory correction reason.
   - **Reject**: Allows rejection of diagnoses that violate intentional network security policy (e.g. guest Wi-Fi isolation).
3. Click **Accept AI Diagnosis** to record the review.

### Step 5: Responsible AI Audit Trail & Executive Dashboard (1.5 Minutes)
1. Switch to the **Responsible AI Log** tab and show the audit table with clear `[DEMO SEED]` and `[GENUINE]` tags.
2. Switch to the **Executive Dashboard** tab to show live Chart.js analytics:
   - Total cases (36), Synthetic breakdown, Human Agreement Rate, and Domain distribution.

---

## Part 2: Final Validated Demonstration (Reserved for Post-Lab Grounding)

*This section will be recorded once real Cisco Packet Tracer lab captures and `.pkt` files are integrated in Phase 2.*

```text
[Live Screen Split]
Left Window: Cisco Packet Tracer (Live Lab Simulation)
Right Window: NetSage AI Web Interface

1. In Packet Tracer: Demonstrate broken ping between PC-A and Server-B.
2. In Packet Tracer: Run 'show ip interface brief' and 'show interfaces trunk'.
3. In NetSage AI: Run diagnosis on the real captured output.
4. In NetSage AI: Human operator accepts diagnosis.
5. In Packet Tracer: Apply the recommended fix ('no shutdown' on Gig0/0.30).
6. In Packet Tracer: Verify ping succeeds with 100% reply rate.
```

# SWYNEX-Build-agent-workflow

**Agentic AI Development Internship — Task 2: Build Agent Workflow**  
**Project:** Support Triage Agent (Simulated)

This repository implements a **local routing workflow with mock tool outputs** for the simulated Support Triage Agent, building directly on the Task 1 bounded tool contract and baseline outputs.

---

## Workflow Architecture

Defined in [`contracts/workflow_definition.json`](contracts/workflow_definition.json):

```text
Input Record
   │
   ▼
[1_validate_input] ──(missing/empty)──▶ validation_gate (validation_error)
   │ (valid)
   ▼
[2_route_decision]
   ├── password reset + read ticket  ──▶ route_read_only     ──▶ mock_read_ticket (allow read)
   ├── billing question + change plan──▶ route_approval_gate ──▶ mock_request_plan_change_approval (require approval)
   └── unknown / delete / invalid    ──▶ route_deny_policy   ──▶ mock_deny_action (deny)
   │
   ▼
[4_record_trace] ──▶ outputs/workflow_results.json & .csv
```

---

## Repository Structure

```text
SWYNEX-Build-agent-workflow/
├── README.md
├── contracts/
│   ├── tool_contract.json             # Task 1 bounded tool contract
│   └── workflow_definition.json       # Task 2 4-stage routing workflow spec
├── data/
│   ├── original/                      # Untouched supplied inputs (24 records, dictionary, template)
│   ├── baseline/                      # Task 1 baseline output (task1_triage_results.json)
│   └── synthetic/                     # Clearly labeled synthetic edge cases (T01-T03)
├── docs/
│   ├── assumptions_and_decisions.md   # Assumptions, routing rules, and limitations
│   └── changes_explanation.md         # Original-to-output workflow explanation
├── src/
│   ├── __init__.py
│   ├── mock_tools.py                  # Mock tool implementations returning structured payloads
│   └── agent_workflow.py              # 4-stage local routing workflow engine
├── tests/
│   └── test_agent_workflow.py         # Automated validation & baseline continuity tests
└── outputs/
    ├── workflow_results.json          # Full routing + mock tool output + trace (24 records)
    ├── workflow_results.csv           # Tabular workflow output
    ├── validation_results.csv         # Filled validation-template.csv
    └── validation_evidence.log        # Captured execution & test log
```

---

## How to Reproduce

Requires **Python 3.10+** (standard library only).

1. **Run the local routing workflow:**
   ```bash
   python -m src.agent_workflow
   ```
   Expected output: `Workflow processed 24 records: 24/24 matched expected_decision, 24/24 matched Task 1 baseline.`

2. **Run the validation test suite:**
   ```bash
   python -m unittest discover -s tests -v
   ```
   Expected output: `Ran 5 tests ... OK`

---

## Validation Summary

| Test ID | Test Case | Expected | Observed | Status |
| :--- | :--- | :--- | :--- | :--- |
| `T01` | Normal input | `route_read_only` → `allow read` | `allow read`, `pii_redacted=True`, 4-stage trace | PASS |
| `T02` | Missing or empty input | `validation_error` at stage 1 | Stopped at `validation_gate`, rejected missing `intent` | PASS |
| `T03` | Constraint violation | `route_deny_policy` → `deny` | `deny`, `blocked=True`, 4-stage trace | PASS |

See [`docs/assumptions_and_decisions.md`](docs/assumptions_and_decisions.md) for full assumptions and limitations.

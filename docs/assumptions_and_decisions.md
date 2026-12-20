# Input Assumptions & Workflow Decisions

## 1. Continuity from Task 1
- This workflow builds directly on the Task 1 (`SWYNEX-Define-bounded-tools`) tool contract (`contracts/tool_contract.json`) and baseline output (`data/baseline/task1_triage_results.json`).
- Every record evaluated by the Task 2 routing workflow is cross-checked against both `expected_decision` in `practice-data.csv` and the Task 1 baseline decision.

## 2. Input Assumptions
- All 24 records in `data/original/practice-data.csv` are synthetic practice data (`CASE-0001`–`CASE-0024`).
- `case_id` is preserved strictly as text.
- Missing, null, or whitespace-only required fields (`case_id`, `intent`, `requested_action`, `role`) are rejected explicitly at `1_validate_input` without silent replacement.

## 3. Routing & Mock Tool Decisions
- **4-Stage Local Pipeline**: `1_validate_input` → `2_route_decision` → `3_execute_mock_tool` → `4_record_trace`.
- **Route 1 (`route_read_only`)**: `password reset` + `read ticket` → `mock_read_ticket` returns a simulated PII-redacted ticket snapshot (`allow read`, `mutated_state=False`).
- **Route 2 (`route_approval_gate`)**: `billing question` + `change plan` → `mock_request_plan_change_approval` returns a simulated approval queue payload (`APR-CASE-XXXX`, `require approval`, `mutated_state=False`).
- **Route 3 (`route_deny_policy`)**: `unknown request`, `delete account`, or any unrecognized role/intent/action → `mock_deny_action` blocks execution (`deny`, `blocked=True`, `mutated_state=False`).

## 4. Limitations
- **Mock-Only Execution**: Tools are local mock functions (`src/mock_tools.py`); no external ticketing, billing, or LLM APIs are called.
- **Deterministic Routing**: Routing uses explicit policy rules rather than probabilistic LLM classification, ensuring 100% reproducibility in a local sandbox.
- **Single-Record Processing**: Each workflow invocation processes one case at a time with no persistent approval database.

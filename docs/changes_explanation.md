# Original-to-Output Workflow & Changes Explanation

1. **Preserved Original Inputs (`data/original/`)**: Saved `practice-data.csv`, `practice-data.json`, `data-dictionary.csv`, and `validation-template.csv` untouched.
2. **Loaded Preceding Task Baseline (`data/baseline/`, `contracts/`)**: Brought forward `tool_contract.json` and `task1_triage_results.json` from Task 1, and added `contracts/workflow_definition.json` defining the 4-stage routing graph.
3. **Added Synthetic Edge Cases (`data/synthetic/edge-cases.json`)**: Created clearly labeled synthetic inputs for `T01` (normal), `T02` (missing/empty), and `T03` (constraint violation).
4. **Built Local Routing Workflow (`src/mock_tools.py`, `src/agent_workflow.py`)**: Implemented the 4-stage router with mock tool outputs and step-by-step execution traces, writing results to `outputs/workflow_results.json` and `outputs/workflow_results.csv`.
5. **Validated & Captured Evidence (`tests/test_agent_workflow.py`, `outputs/`)**: Verified 24/24 records matched both `expected_decision` and Task 1 baseline, and all 5 unit tests passed.

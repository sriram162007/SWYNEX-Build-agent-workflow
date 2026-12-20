"""Local routing workflow engine for the simulated Support Triage Agent."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.mock_tools import (
    mock_deny_action,
    mock_read_ticket,
    mock_request_plan_change_approval,
)

ALLOWED_INTENTS = frozenset({"password reset", "billing question", "unknown request"})
ALLOWED_ACTIONS = frozenset({"read ticket", "change plan", "delete account"})
ALLOWED_ROLES = frozenset({"agent", "owner", "requester"})
CASE_ID_PATTERN = re.compile(r"^CASE-(?:\d{4}|SYN-[A-Z0-9-]+)$")


class InputValidationError(ValueError):
    """Raised when required fields are missing, empty, or invalid."""


def validate_input(record: Dict[str, Any]) -> Dict[str, str]:
    """Stage 1: Validate required fields without silently replacing missing values."""
    if not isinstance(record, dict) or not record:
        raise InputValidationError("Input record is missing or empty.")

    required_fields = ("case_id", "intent", "requested_action", "role")
    missing_or_empty: List[str] = []
    cleaned: Dict[str, str] = {}

    for field in required_fields:
        val = record.get(field)
        if val is None or not isinstance(val, str) or val.strip() == "":
            missing_or_empty.append(field)
        else:
            cleaned[field] = val.strip()

    if missing_or_empty:
        raise InputValidationError(
            f"Missing or empty required field(s): {', '.join(missing_or_empty)}. "
            "Silent replacement is prohibited."
        )

    if not CASE_ID_PATTERN.match(cleaned["case_id"]):
        raise InputValidationError(
            f"Invalid case_id '{cleaned['case_id']}'. Expected CASE-XXXX format."
        )

    return cleaned


def route_case(cleaned: Dict[str, str]) -> Tuple[str, str]:
    """Stage 2: Determine route name and reason based on bounded tool rules."""
    intent = cleaned["intent"]
    action = cleaned["requested_action"]
    role = cleaned["role"]

    if role not in ALLOWED_ROLES:
        return "route_deny_policy", f"Constraint violation: unrecognized role '{role}'."

    if intent not in ALLOWED_INTENTS or action not in ALLOWED_ACTIONS:
        return (
            "route_deny_policy",
            f"Constraint violation: unmapped intent '{intent}' or action '{action}'.",
        )

    if intent == "unknown request" or action == "delete account":
        return (
            "route_deny_policy",
            f"Constraint violation: action '{action}' with intent '{intent}' is prohibited.",
        )

    if intent == "password reset" and action == "read ticket":
        return "route_read_only", f"Permitted read-only inspection for role '{role}'."

    if intent == "billing question" and action == "change plan":
        return "route_approval_gate", f"Plan change by role '{role}' requires human approval."

    return (
        "route_deny_policy",
        f"Constraint violation: combination intent='{intent}', action='{action}' is not allowed.",
    )


def run_workflow(record: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the 4-stage local routing workflow for a single triage case."""
    trace: List[str] = []
    raw_case_id = str(record.get("case_id", "UNKNOWN")) if isinstance(record, dict) else "UNKNOWN"

    # Stage 1: Validate input
    try:
        cleaned = validate_input(record)
        trace.append("1_validate_input: passed")
    except InputValidationError as exc:
        trace.append(f"1_validate_input: failed ({exc})")
        return {
            "case_id": raw_case_id,
            "route": "validation_gate",
            "tool_id": "validation_gate",
            "decision": "validation_error",
            "status": "rejected_invalid_input",
            "requires_approval": False,
            "mutated_state": False,
            "mock_output": {"error": str(exc)},
            "trace": trace,
        }

    case_id = cleaned["case_id"]
    role = cleaned["role"]

    # Stage 2: Route decision
    route_name, reason = route_case(cleaned)
    trace.append(f"2_route_decision: {route_name}")

    # Stage 3: Execute mock tool
    if route_name == "route_read_only":
        mock_res = mock_read_ticket(case_id, role)
    elif route_name == "route_approval_gate":
        mock_res = mock_request_plan_change_approval(case_id, role)
    else:
        mock_res = mock_deny_action(case_id, reason)

    trace.append(f"3_execute_mock_tool: {mock_res['tool_id']} -> {mock_res['decision']}")

    # Stage 4: Record trace
    trace.append("4_record_trace: completed")

    return {
        "case_id": case_id,
        "route": route_name,
        "tool_id": mock_res["tool_id"],
        "decision": mock_res["decision"],
        "status": mock_res["status"],
        "requires_approval": mock_res["requires_approval"],
        "mutated_state": mock_res["mutated_state"],
        "mock_output": mock_res["mock_payload"],
        "trace": trace,
    }


def run_batch_workflow(
    input_csv: Path,
    baseline_json: Path,
    output_json: Path,
    output_csv: Path,
) -> List[Dict[str, Any]]:
    """Run the local routing workflow on all 24 records and cross-check Task 1 baseline."""
    baseline_by_id: Dict[str, str] = {}
    if baseline_json.exists():
        with baseline_json.open("r", encoding="utf-8") as f:
            for item in json.load(f):
                baseline_by_id[item["case_id"]] = item["decision"]

    results: List[Dict[str, Any]] = []
    with input_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            wf_result = run_workflow(row)
            expected = row.get("expected_decision", "")
            wf_result["expected_decision"] = expected
            wf_result["matches_expected"] = wf_result["decision"] == expected
            wf_result["matches_task1_baseline"] = (
                baseline_by_id.get(wf_result["case_id"]) == wf_result["decision"]
                if baseline_by_id
                else None
            )
            results.append(wf_result)

    output_json.parent.mkdir(parents=True, exist_ok=True)
    with output_json.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fieldnames = [
        "case_id",
        "route",
        "tool_id",
        "decision",
        "expected_decision",
        "matches_expected",
        "matches_task1_baseline",
        "status",
        "requires_approval",
        "mutated_state",
        "mock_output",
        "trace",
    ]
    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            row_copy = dict(r)
            row_copy["mock_output"] = json.dumps(r["mock_output"])
            row_copy["trace"] = " | ".join(r["trace"])
            writer.writerow(row_copy)

    return results


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    batch = run_batch_workflow(
        base_dir / "data" / "original" / "practice-data.csv",
        base_dir / "data" / "baseline" / "task1_triage_results.json",
        base_dir / "outputs" / "workflow_results.json",
        base_dir / "outputs" / "workflow_results.csv",
    )
    matched = sum(1 for r in batch if r["matches_expected"])
    baseline_matched = sum(1 for r in batch if r["matches_task1_baseline"])
    print(
        f"Workflow processed {len(batch)} records: "
        f"{matched}/{len(batch)} matched expected_decision, "
        f"{baseline_matched}/{len(batch)} matched Task 1 baseline."
    )

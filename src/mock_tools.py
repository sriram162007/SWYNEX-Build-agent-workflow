"""Mock tool implementations for the simulated Support Triage Agent workflow."""

from __future__ import annotations

from typing import Any, Dict


def mock_read_ticket(case_id: str, role: str) -> Dict[str, Any]:
    """Mock read-only tool returning simulated ticket metadata."""
    return {
        "tool_id": "triage.read_ticket",
        "mock_mode": True,
        "decision": "allow read",
        "status": "executed_read_only",
        "requires_approval": False,
        "mutated_state": False,
        "mock_payload": {
            "ticket_id": case_id,
            "category": "password reset",
            "viewer_role": role,
            "summary": f"Simulated read-only ticket snapshot for {case_id}",
            "pii_redacted": True,
        },
    }


def mock_request_plan_change_approval(case_id: str, role: str) -> Dict[str, Any]:
    """Mock approval-gate tool queueing a billing plan change for human review."""
    return {
        "tool_id": "triage.request_plan_change_approval",
        "mock_mode": True,
        "decision": "require approval",
        "status": "awaiting_human_approval",
        "requires_approval": True,
        "mutated_state": False,
        "mock_payload": {
            "approval_request_id": f"APR-{case_id}",
            "requested_by_role": role,
            "approver_queue": "billing_admin",
            "execution_state": "paused_pending_approval",
        },
    }


def mock_deny_action(case_id: str, reason: str) -> Dict[str, Any]:
    """Mock hard-boundary tool blocking destructive or policy-violating actions."""
    return {
        "tool_id": "triage.deny_action",
        "mock_mode": True,
        "decision": "deny",
        "status": "blocked_by_policy",
        "requires_approval": False,
        "mutated_state": False,
        "mock_payload": {
            "ticket_id": case_id,
            "blocked": True,
            "policy_reason": reason,
        },
    }

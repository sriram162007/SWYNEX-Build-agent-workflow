"""Unit and validation tests for the Task 2 local routing workflow."""

import json
import unittest
from pathlib import Path

from src.agent_workflow import run_batch_workflow, run_workflow

BASE_DIR = Path(__file__).resolve().parent.parent
PRACTICE_CSV = BASE_DIR / "data" / "original" / "practice-data.csv"
BASELINE_JSON = BASE_DIR / "data" / "baseline" / "task1_triage_results.json"
EDGE_CASES_JSON = BASE_DIR / "data" / "synthetic" / "edge-cases.json"


class TestAgentWorkflow(unittest.TestCase):
    """Verify local routing workflow, mock tool outputs, and Task 1 baseline continuity."""

    def test_all_24_records_match_expected_and_task1_baseline(self) -> None:
        results = run_batch_workflow(
            PRACTICE_CSV,
            BASELINE_JSON,
            BASE_DIR / "outputs" / "workflow_results.json",
            BASE_DIR / "outputs" / "workflow_results.csv",
        )
        self.assertEqual(len(results), 24)
        for item in results:
            with self.subTest(case_id=item["case_id"]):
                self.assertTrue(item["matches_expected"])
                self.assertTrue(item["matches_task1_baseline"])
                self.assertFalse(item["mutated_state"])
                self.assertEqual(len(item["trace"]), 4)

    def test_t01_normal_input_routes_to_mock_read(self) -> None:
        with EDGE_CASES_JSON.open("r", encoding="utf-8") as f:
            cases = {c["test_id"]: c for c in json.load(f)["cases"]}
        res = run_workflow(cases["T01"]["input"])
        self.assertEqual(res["route"], "route_read_only")
        self.assertEqual(res["decision"], "allow read")
        self.assertTrue(res["mock_output"]["pii_redacted"])
        self.assertFalse(res["mutated_state"])

    def test_t02_missing_or_empty_input_stops_at_validation_gate(self) -> None:
        with EDGE_CASES_JSON.open("r", encoding="utf-8") as f:
            cases = {c["test_id"]: c for c in json.load(f)["cases"]}
        res = run_workflow(cases["T02"]["input"])
        self.assertEqual(res["route"], "validation_gate")
        self.assertEqual(res["decision"], "validation_error")
        self.assertIn("intent", res["mock_output"]["error"])

    def test_t03_constraint_violation_routes_to_deny(self) -> None:
        with EDGE_CASES_JSON.open("r", encoding="utf-8") as f:
            cases = {c["test_id"]: c for c in json.load(f)["cases"]}
        res = run_workflow(cases["T03"]["input"])
        self.assertEqual(res["route"], "route_deny_policy")
        self.assertEqual(res["decision"], "deny")
        self.assertTrue(res["mock_output"]["blocked"])
        self.assertFalse(res["mutated_state"])

    def test_approval_route_returns_mock_approval_queue_payload(self) -> None:
        res = run_workflow(
            {
                "case_id": "CASE-0002",
                "intent": "billing question",
                "requested_action": "change plan",
                "role": "owner",
            }
        )
        self.assertEqual(res["route"], "route_approval_gate")
        self.assertEqual(res["decision"], "require approval")
        self.assertTrue(res["requires_approval"])
        self.assertEqual(res["mock_output"]["approval_request_id"], "APR-CASE-0002")


if __name__ == "__main__":
    unittest.main(verbosity=2)

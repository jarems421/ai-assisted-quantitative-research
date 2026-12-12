"""Architecture exposure ledger: append, chain, reuse and report."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError, exposure_v1 as X


def _hash(label):
    return hashlib.sha256(label.encode()).hexdigest()


def _event(*, event_id, task="task-a", source="source-a", protected=None,
           freshness="WORKFLOW_HELD_OUT", component="PROMPT", decision="ADOPTED"):
    return {
        "schema": X.SCHEMA, "event_id": event_id,
        "created_at": "2026-12-12T12:00:00+00:00",
        "cohort_id": "COHORT-1", "programme_id": "PROG-1",
        "change": {"component": component, "from_version": "v1",
                   "to_version": "v2", "reason": "reduce missing fields"},
        "versions": {
            "commit": "a" * 40, "code_schema": "V001",
            "model_registry": "REGISTRY-V001",
            "prompt_sha256s": [_hash("prompt")],
            "policy_sha256s": [_hash("policy")],
            "source_manifest_sha256s": [_hash("manifest")],
        },
        "comparison": {
            "baseline": "v1", "challenger": "v2", "design": "PAIRED",
            "unit": "objective", "endpoint": "joint_ready",
            "protected_tasks": [protected or _hash("protected")],
            "equal_budget": True, "practical_margin": "0.10",
        },
        "exposure": {
            "task_hashes": [_hash(task)], "source_hashes": [_hash(source)],
            "outcomes_visible": False, "prior_results_visible": False,
            "actors": ["AI_CONTEXT_A"], "contexts": ["MASKED"],
            "freshness_claim": freshness,
        },
        "decision": {"status": decision, "basis": "predeclared comparison",
                     "reversal_condition": "new family with lower cost"},
        "alternatives": [{"version": "v0", "reason_dropped": "higher cost"}],
        "previous_sha256": X.GENESIS,
    }


class ExposureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "exposure.jsonl"

    def test_append_two_rows_and_verify_chain(self):
        first = X.append(self.path, _event(event_id="AX-1"))
        second = X.append(self.path, _event(event_id="AX-2", task="task-b",
                                            source="source-b"))
        self.assertEqual(first["status"], "APPENDED")
        self.assertEqual(second["records"], 2)
        checked = X.verify(self.path)
        self.assertEqual(checked["status"], "VALID")
        self.assertEqual(checked["records"], 2)
        rows = X._read(self.path)
        self.assertEqual(rows[1]["previous_sha256"], rows[0]["record_sha256"])

    def test_tamper_is_refused(self):
        X.append(self.path, _event(event_id="AX-1"))
        rows = X._read(self.path)
        rows[0]["decision"]["status"] = "REJECTED"
        self.path.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_RECORD_CHANGED"):
            X.verify(self.path)

    def test_duplicate_event_id_is_refused(self):
        X.append(self.path, _event(event_id="AX-1"))
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_DUPLICATE"):
            X.append(self.path, _event(event_id="AX-1", task="task-b"))

    def test_reused_protected_task_is_refused(self):
        protected = _hash("protected")
        # The first row exposes this task in a different comparison.
        X.append(self.path, _event(event_id="AX-1", protected=_hash("other"),
                                   task="protected"))
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_PROTECTED_TASK"):
            X.append(self.path, _event(event_id="AX-2", protected=protected,
                                       task="task-b"))

    def test_genuine_forward_claim_cannot_reuse_a_task(self):
        X.append(self.path, _event(event_id="AX-1", task="task-a"))
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_REUSED_NOT_FRESH"):
            X.append(self.path, _event(event_id="AX-2", task="task-a",
                                       freshness="GENUINE_FORWARD_UNSEEN"))

    def test_report_counts_alternatives_and_reuse(self):
        X.append(self.path, _event(event_id="AX-1", task="task-a"))
        X.append(self.path, _event(event_id="AX-2", task="task-a",
                                   freshness="DEVELOPMENT", decision="DEFERRED"))
        report = X.report(self.path)
        self.assertEqual(report["records"], 2)
        self.assertEqual(len(report["alternatives"]), 2)
        self.assertIn(_hash("task-a"), report["reused_tasks"])
        self.assertTrue(report["warnings"])

    def test_missing_and_unknown_fields_are_refused(self):
        value = _event(event_id="AX-1")
        del value["decision"]
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_FIELDS_MISSING"):
            X.append(self.path, value)
        value = _event(event_id="AX-2")
        value["unknown"] = "no"
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_FIELDS_EXTRA"):
            X.append(self.path, value)

    def test_a_missing_ledger_is_not_a_valid_empty_audit(self):
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_LEDGER_MISSING"):
            X.verify(self.path.parent / "missing.jsonl")
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_LEDGER_MISSING"):
            X.report(self.path.parent / "missing.jsonl")

    def test_unreadable_chain_is_refused(self):
        X.append(self.path, _event(event_id="AX-1"))
        rows = X._read(self.path)
        rows[0]["previous_sha256"] = "b" * 64
        self.path.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(IntelligenceError, "EXPOSURE_CHAIN|EXPOSURE_RECORD_CHANGED"):
            X.append(self.path, _event(event_id="AX-2", task="task-b"))


if __name__ == "__main__":
    unittest.main()

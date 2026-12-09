"""Synthetic campaign conductor tests. No live data or authority."""
import hashlib
import json
import random
import tempfile
import unittest
from pathlib import Path

from src.research.search_v1 import contract as C, controller as S
from src.research.search_v1.__main__ import main


def make_data(root):
    rng = random.Random(53)
    rows = ["x1,outcome"]
    for _ in range(220):
        x = rng.gauss(0, 1)
        rows.append(f"{x:.10f},{10 + 2 * x + rng.gauss(0, 1):.10f}")
    raw = ("\n".join(rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def spec(sha, direction="POSITIVE"):
    return {
        "schema": "CRUCIBLE_INVESTIGATION_SPEC_V001", "investigation_id": "INV-SRCH-001",
        "fixture": "SYNTHETIC", "question": "Does x1 associate with outcome?",
        "mode": "EXPLORATORY", "design": "CROSS_SECTIONAL",
        "hypothesis": {"direction": direction, "statement": "Positive association.", "falsifier": "Zero or negative."},
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "sample": {"start": None, "end": None, "min_observations": 50, "filters": [],
                    "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None}},
        "variables": {"outcome": "outcome", "predictors": ["x1"], "primary": "x1", "controls": [],
                       "cluster": None, "time": None, "entity": None},
        "model": {"estimator": "OLS", "intercept": True, "standardize": False},
        "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05, "correction": "NONE", "family": ["x1"]},
        "missing": "COMPLETE_CASE", "placebo": None, "power": None,
        "notes": "Synthetic test fixture only.",
    }


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        sha = make_data(self.root)
        for name, direction in (("pass", "POSITIVE"), ("fail", "NEGATIVE")):
            path = self.root / f"{name}.json"
            path.write_text(json.dumps(spec(sha, direction)) + "\n", encoding="utf-8")
        self.manifest = {
            "schema": C.MANIFEST_SCHEMA, "campaign_id": "SRCH-TEST-001",
            "question": "Does the synthetic association survive the declared stages?",
            "hypotheses": [
                {"id": "HYP-PASS", "rationale": "Known synthetic positive association.", "tags": ["synthetic"],
                 "stages": [{"stage": "CRUCIBLE", "spec": "pass.json"}]},
                {"id": "HYP-FAIL", "rationale": "Declared opposite direction to force a stage stop.", "tags": ["synthetic"],
                 "stages": [{"stage": "CRUCIBLE", "spec": "fail.json"}]},
            ],
            "rules": {"max_stage_runs": 10, "stop_on_candidate": False},
        }
        self.manifest_path = self.root / "manifest.json"
        self.manifest_path.write_text(json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8")

    def test_campaign_runs_continues_after_failure_and_records_memory(self):
        summary = S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(summary["candidate_count"], 1)
        self.assertEqual([h["status"] for h in summary["hypotheses"]], ["CANDIDATE", "STOPPED_AT_STAGE"])
        self.assertTrue((self.root / "out" / "armoury.jsonl").is_file())
        self.assertEqual(summary["authorises"], [])
        again = S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(again, summary)

    def test_deleted_summary_recomputes_candidate_count(self):
        first = S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "out" / "summary.json").unlink()
        again = S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(again["candidate_count"], first["candidate_count"])
        self.assertEqual(again["hypotheses"], first["hypotheses"])

    def test_changed_manifest_and_lock_safety(self):
        S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.manifest["campaign_id"] = "SRCH-OTHER-001"
        self.manifest_path.write_text(json.dumps(self.manifest) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(C.SearchError, "SUMMARY_IDENTITY_MISMATCH"):
            S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "out" / "summary.json").unlink()
        with self.assertRaisesRegex(C.SearchError, "MANIFEST_CHANGED"):
            S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertFalse((self.root / "out" / "campaign.lock").exists())

    def test_status_and_unknown_field(self):
        self.assertEqual(S.status(self.root / "out")["status"], "INCOMPLETE")
        self.manifest["unknown"] = True
        self.manifest_path.write_text(json.dumps(self.manifest) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(C.SearchError, "unknown fields"):
            S.run(self.manifest_path, self.root / "out2", "SYNTHETIC_FIXTURE")

    def test_stage_budget_is_enforced_inside_a_hypothesis(self):
        self.manifest["hypotheses"] = [
            {"id": "HYP-BUDGET", "rationale": "Two stages with one allowed run.",
             "tags": ["synthetic"],
             "stages": [{"stage": "CRUCIBLE", "spec": "pass.json"},
                        {"stage": "CRUCIBLE", "spec": "pass.json"}]},
        ]
        self.manifest["rules"]["max_stage_runs"] = 1
        self.manifest_path.write_text(json.dumps(self.manifest) + "\n", encoding="utf-8")
        summary = S.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(summary["stage_runs"], 1)
        self.assertEqual(summary["hypotheses"][0]["status"], "BUDGET_EXHAUSTED")

    def test_cli_refuses_bad_manifest(self):
        self.manifest["rules"]["max_stage_runs"] = 0
        self.manifest_path.write_text(json.dumps(self.manifest) + "\n", encoding="utf-8")
        self.assertEqual(main(["run", "--manifest", str(self.manifest_path), "--out", str(self.root / "cli"), "--owner", "SYNTHETIC_FIXTURE"]), 2)


if __name__ == "__main__":
    unittest.main()

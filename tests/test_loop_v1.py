"""Synthetic closed-loop tests. No provider, real data or authority."""
import hashlib
import json
import math
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.loop_v1 import contract as C, runner as R


def make_data(root):
    rng = random.Random(91)
    rows = ["date,entity,target,price,x1,x2,outcome"]
    start = date(2022, 1, 1)
    state = {f"E{i:02d}": [0.0, 100.0] for i in range(24)}
    for day in range(120):
        when = (start + timedelta(days=day)).isoformat()
        for entity, (old, price) in state.items():
            x1 = 0.8 * old + rng.gauss(0, 0.35)
            x2 = rng.gauss(0, 1)
            target = 0.010 * x1 + rng.gauss(0, 0.002)
            next_price = max(1.0, price * (1 + target))
            outcome = 10 + 2.0 * x1 + 0.4 * x2 + rng.gauss(0, 0.8)
            rows.append(f"{when},{entity},{target:.10f},{price:.8f},{x1:.10f},{x2:.10f},{outcome:.10f}")
            state[entity] = [x1, next_price]
    raw = ("\n".join(rows) + "\n").encode()
    (root / "panel.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def spec_templates():
    folds = []
    for index in range(4):
        test_start = date(2022, 2, 20) + timedelta(days=15 * index)
        folds.append({"train_start": "2022-01-01",
                      "train_end": (test_start - timedelta(days=3)).isoformat(),
                      "test_start": test_start.isoformat(),
                      "test_end": (test_start + timedelta(days=9)).isoformat()})
    crucible = {
        "schema": "CRUCIBLE_INVESTIGATION_SPEC_V001", "investigation_id": "INV-TEMPLATE",
        "fixture": "SYNTHETIC", "question": "Template question.",
        "mode": "EXPLORATORY", "design": "CROSS_SECTIONAL",
        "hypothesis": {"direction": "POSITIVE", "statement": "x1 is positive.",
                       "falsifier": "x1 is zero or negative."},
        "dataset": {"path": "panel.csv", "format": "CSV",
                    "sha256": "0" * 64},
        "sample": {"start": None, "end": None, "min_observations": 50, "filters": [],
                   "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None,
                                     "decision_time": None}},
        "variables": {"outcome": "outcome", "predictors": ["x1", "x2"], "primary": "x1",
                      "controls": [], "cluster": None, "time": None, "entity": None},
        "model": {"estimator": "OLS", "intercept": True, "standardize": False},
        "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05,
                      "correction": "HOLM", "family": ["x1", "x2"]},
        "missing": "COMPLETE_CASE", "placebo": {"permutations": 99, "seed": 11},
        "power": None, "notes": "Synthetic template only.",
    }
    whetstone = {
        "schema": "WHETSTONE_EVALUATION_SPEC_V001", "evaluation_id": "WHT-TEMPLATE",
        "fixture": "SYNTHETIC", "question": "Template question.",
        "dataset": {"path": "panel.csv", "format": "CSV", "sha256": "0" * 64},
        "variables": {"time": "date", "entity": "entity", "target": "target",
                      "features": ["x1", "x2"]},
        "sample": {"min_train_rows": 400, "min_test_rows": 80},
        "validation": {"folds": folds, "embargo_days": 2},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.02, "minimum_skill": 0.0},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        "notes": "Synthetic template only.",
    }
    temper = {
        "schema": "TEMPER_BACKTEST_SPEC_V001", "backtest_id": "TMP-TEMPLATE",
        "fixture": "SYNTHETIC", "question": "Template question.",
        "dataset": {"path": "panel.csv", "format": "CSV", "sha256": "0" * 64},
        "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
        "sample": {"start": None, "end": None, "min_entities": 10, "min_dates": 20},
        "portfolio": {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0, "rebalance_days": 1,
                      "weighting": "EQUAL", "volatility_lookback": None},
        "costs": {"commission_bps": 1.0, "slippage_bps": 1.0, "short_borrow_bps_per_year": 20.0},
        "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
        "notes": "Synthetic template only.",
    }
    return crucible, whetstone, temper


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sha = make_data(self.root)
        crucible, whetstone, temper = (self.root / "crucible.json",
                                       self.root / "whetstone.json",
                                       self.root / "temper.json")
        specs = spec_templates()
        for path, spec in zip((crucible, whetstone, temper), specs):
            spec["dataset"]["sha256"] = self.sha
            path.write_text(json.dumps(spec) + "\n", encoding="utf-8")
        self.manifest = {
            "schema": C.MANIFEST_SCHEMA, "loop_id": "LOOP-TEST-001",
            "question": "Does the synthetic x1 signal survive the complete offline chain?",
            "fixture": "SYNTHETIC",
            "dataset": {"path": "panel.csv", "format": "CSV", "sha256": self.sha},
            "templates": {"crucible": "crucible.json", "whetstone": "whetstone.json",
                          "temper": "temper.json"},
            "experiments": [
                {"id": "HYP-FAIL", "rationale": "A costly portfolio should stop.",
                 "tags": ["loop", "cost"],
                 "model_variants": [{"primary": "RIDGE", "params": {"alpha": 1.0},
                                     "tune": {"alpha": [0.1, 1.0]}}],
                 "portfolio_variants": [{"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0,
                                         "rebalance_days": 1, "weighting": "EQUAL",
                                         "volatility_lookback": None}],
                 "costs_variants": [{"commission_bps": 500.0, "slippage_bps": 500.0,
                                     "short_borrow_bps_per_year": 1000.0},
                                    {"commission_bps": 1.0, "slippage_bps": 1.0,
                                     "short_borrow_bps_per_year": 20.0}]},
                {"id": "HYP-PASS", "rationale": "A cheap portfolio should pass.",
                 "tags": ["loop", "signal"],
                 "model_variants": [{"primary": "RIDGE", "params": {"alpha": 1.0},
                                     "tune": {"alpha": [0.1, 1.0]}}],
                 "portfolio_variants": [{"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0,
                                         "rebalance_days": 1, "weighting": "EQUAL",
                                         "volatility_lookback": None}],
                 "costs_variants": [{"commission_bps": 1.0, "slippage_bps": 1.0,
                                     "short_borrow_bps_per_year": 20.0}]},
            ],
            "rules": {"max_experiments": 2, "max_stage_runs": 8, "maximum_pbo": 0.5,
                      "pbo_blocks": 4, "max_signal_age_days": 5, "min_inner_periods": 1,
                      "stop_on_candidate": False, "require_jev": True},
            "notes": "Synthetic only.",
        }
        self.manifest_path = self.root / "loop.json"
        self.write()

    def write(self):
        self.manifest_path.write_text(json.dumps(self.manifest) + "\n", encoding="utf-8")

    def run_it(self):
        plan = R.check(self.manifest_path)
        return R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE", plan["plan_sha256"])

    def test_closed_loop_handoff_hpo_and_adaptive_failure(self):
        result = self.run_it()
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(result["executed_experiments"], 2)
        self.assertEqual(len(result["experiments"]), 2)
        self.assertTrue(all(e.get("temper") for e in result["experiments"]))
        self.assertTrue(all(e.get("tuning") for e in result["experiments"]))
        self.assertTrue(all(e["tuning"]["outer_test_used"] is False for e in result["experiments"]))
        self.assertTrue(all(len(e["tuning"]["chosen_by_fold"]) == 4 for e in result["experiments"]))
        self.assertTrue(all(len(e["whetstone"]["model"]["per_fold"]) == 4 for e in result["experiments"]))
        self.assertIn(result["pbo_screen"]["status"], {"PASS", "FAIL"})
        self.assertIsInstance(result["pbo"].get("pbo"), float)
        self.assertEqual(result["candidates"], ["HYP-FAIL-E01"])
        self.assertEqual(result["experiments"][0]["id"], "HYP-FAIL")
        self.assertEqual(result["experiments"][1]["parent"], "HYP-FAIL")
        self.assertEqual(result["failures"][0]["stage"], "TEMPER")
        self.assertEqual(result["jev"]["status"], "OFFLINE_BASELINE")
        self.assertFalse(result["jev"]["provider_activated"])
        self.assertEqual(result["human_gates_after_approval"], 0)
        self.assertEqual(R.status(self.root / "out")["status"], "COMPLETE")
        handoff = self.root / "out" / "experiments" / "HYP-FAIL-E01" / "temper" / "handoff.csv"
        self.assertTrue(handoff.is_file())
        self.assertIn("available_at", handoff.read_text().splitlines()[0])
        self.assertTrue((self.root / "out" / "pbo" / "returns.csv").is_file())

    def test_one_approval_is_required(self):
        plan = R.check(self.manifest_path)
        with self.assertRaisesRegex(C.LoopError, "APPROVAL_REQUIRED"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE", "wrong")
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE", plan["plan_sha256"])
        self.assertEqual(result["plan_sha256"], plan["plan_sha256"])

    def test_live_is_refused_before_approval(self):
        self.manifest["fixture"] = "LIVE"
        self.write()
        with self.assertRaisesRegex(C.LoopError, "LIVE_INPUT"):
            R.check(self.manifest_path)

    def test_changed_dataset_is_refused_by_check(self):
        raw = (self.root / "panel.csv").read_bytes()
        (self.root / "panel.csv").write_bytes(raw + b"x")
        self.addCleanup((self.root / "panel.csv").write_bytes, raw)
        with self.assertRaisesRegex(C.LoopError, "DATASET_HASH_MISMATCH"):
            R.check(self.manifest_path)

    def test_changed_stage_result_is_not_reported_complete(self):
        result = self.run_it()
        self.assertEqual(result["status"], "COMPLETE")
        path = self.root / "out" / "experiments" / "HYP-FAIL" / "crucible" / "result.json"
        value = json.loads(path.read_text())
        value["classification"] = "NO_SUPPORTED_ASSOCIATION"
        path.write_text(json.dumps(value) + "\n", encoding="utf-8")
        changed = R.status(self.root / "out")
        self.assertEqual(changed["status"], "ARTIFACT_CHANGED")
        self.assertIn("CRUCIBLE_RESULT_CHANGED", changed["reason"])

    def test_tampered_summary_is_not_reported_complete(self):
        result = self.run_it()
        self.assertEqual(result["status"], "COMPLETE")
        path = self.root / "out" / "summary.json"
        summary = json.loads(path.read_text())
        summary["pbo_screen"]["status"] = "FAIL"
        path.write_text(json.dumps(summary) + "\n", encoding="utf-8")
        value = R.status(self.root / "out")
        self.assertEqual(value["status"], "ARTIFACT_CHANGED")
        self.assertIn("SUMMARY_ARTIFACT_CHANGED", value["reason"])


if __name__ == "__main__":
    unittest.main()

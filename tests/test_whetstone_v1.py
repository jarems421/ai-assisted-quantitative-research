"""Synthetic Whetstone tests. No real panel, returns or trading."""
import hashlib
import json
import random
import tempfile
import unittest
from pathlib import Path

from src.research.whetstone_v1 import contract as C, runner as R
from src.research.whetstone_v1.__main__ import main


def make_panel(root, *, signal=True, n_days=80, n_entities=30):
    rng = random.Random(31)
    rows = [["date", "entity", "target", "x1", "x2"]]
    from datetime import date, timedelta
    start = date(2021, 1, 1)
    for day in range(n_days):
        when = (start + timedelta(days=day)).isoformat()
        for entity in range(n_entities):
            x1, x2 = rng.gauss(0, 1), rng.gauss(0, 1)
            target = (1.5 * x1 + 0.2 * x2 if signal else 0) + rng.gauss(0, 1.2)
            rows.append([when, f"E{entity:02d}", f"{target:.12f}", f"{x1:.12f}", f"{x2:.12f}"])
    raw = ("\n".join(",".join(row) for row in rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def folds():
    from datetime import date, timedelta
    start = date(2021, 1, 1)
    out = []
    for i in range(4):
        test_start = start + timedelta(days=40 + 10 * i)
        out.append({"train_start": start.isoformat(),
                    "train_end": (test_start - timedelta(days=3)).isoformat(),
                    "test_start": test_start.isoformat(),
                    "test_end": (test_start + timedelta(days=9)).isoformat()})
    return out


def make_spec(sha):
    return {
        "schema": C.SPEC_SCHEMA, "evaluation_id": "WHT-TEST-001", "fixture": "SYNTHETIC",
        "question": "Do the features predict the synthetic target out of sample?",
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "variables": {"time": "date", "entity": "entity", "target": "target", "features": ["x1", "x2"]},
        "sample": {"min_train_rows": 500, "min_test_rows": 100},
        "validation": {"folds": folds(), "embargo_days": 2},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.02, "minimum_skill": 0.0},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        "notes": "Synthetic test fixture only.",
    }


class WhetstoneTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sha = make_panel(self.root)
        self.spec = make_spec(self.sha)
        self.spec_path = self.root / "spec.json"
        self.write()

    def write(self):
        self.spec_path.write_text(json.dumps(self.spec, indent=2) + "\n", encoding="utf-8")

    def run_it(self):
        R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")
        return R.run_plan(self.root / "out" / "plan.json", self.root / "out")

    def run_at(self, name):
        R.plan(self.spec_path, self.root / name, "SYNTHETIC_FIXTURE")
        result, _ = R.run_plan(self.root / name / "plan.json", self.root / name)
        return result

    def test_signal_detected_and_reproduced(self):
        result, path = self.run_it()
        self.assertEqual(result["classification"], "INCREMENTAL_SKILL_SUPPORTED")
        self.assertGreater(result["analysis"]["metrics"]["mean_rank_ic"], 0.1)
        self.assertEqual(R.verify(path)["status"], "VERIFIED")
        self.assertEqual(R.verify(path, rerun=True)["status"], "REPRODUCED")
        self.assertEqual(result["authorises"], [])

    def test_noise_has_no_supported_skill(self):
        self.sha = make_panel(self.root, signal=False)
        self.spec["dataset"]["sha256"] = self.sha
        self.write()
        result, _ = self.run_it()
        self.assertEqual(result["classification"], "NO_INCREMENTAL_SKILL")

    def test_embargo_violation_is_refused(self):
        self.spec["validation"]["folds"][0]["train_end"] = "2021-02-09"
        self.spec["validation"]["folds"][0]["test_start"] = "2021-02-10"
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "EMBARGO"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_test_overlap_is_refused(self):
        first = self.spec["validation"]["folds"][0]
        second = self.spec["validation"]["folds"][1]
        second["test_start"] = first["test_end"]
        second["train_end"] = "2021-02-16"
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "OVERLAP"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_dataset_tamper_is_refused(self):
        R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "data.csv").write_bytes((self.root / "data.csv").read_bytes() + b"x")
        with self.assertRaisesRegex(C.WhetstoneError, "DATASET_CHANGED"):
            R.run_plan(self.root / "out" / "plan.json", self.root / "out")

    def test_target_horizon_purge_excludes_crossing_labels(self):
        self.spec["validation"]["target_horizon_days"] = 3
        self.write()
        result, _ = self.run_it()
        first = result["analysis"]["folds"][0]
        self.assertEqual(first["target_horizon_days"], 3)
        self.assertEqual(first["purged_rows"], 30)
        self.assertLess(first["train_rows"], first["train_rows_before_purge"])

    def test_linear_baseline_is_declared_and_used(self):
        self.spec["metrics"]["baseline"] = "LINEAR"
        self.write()
        result, _ = self.run_it()
        self.assertEqual(result["analysis"]["metrics"]["baseline"], "LINEAR")
        self.assertEqual(result["analysis"]["folds"][0]["baseline"], "LINEAR")
        self.assertIsNotNone(result["analysis"]["metrics"]["skill_vs_baseline"])

    def test_hac_ic_inference_is_deterministic(self):
        self.spec["metrics"]["ic_inference"] = {"method": "HAC", "lags": 2}
        self.write()
        first = self.run_at("hac1")
        second = self.run_at("hac2")
        self.assertIsNotNone(first["analysis"]["metrics"]["ic_t_stat_hac"])
        self.assertEqual(first["analysis"]["metrics"]["ic_t_stat_hac"],
                         second["analysis"]["metrics"]["ic_t_stat_hac"])
        self.assertAlmostEqual(first["analysis"]["metrics"]["ic_p_value_hac"],
                               second["analysis"]["metrics"]["ic_p_value_hac"])

    def test_block_bootstrap_ic_inference_is_deterministic(self):
        self.spec["metrics"]["ic_inference"] = {"method": "BLOCK_BOOTSTRAP", "block_length": 5, "draws": 200}
        self.write()
        first = self.run_at("block1")
        second = self.run_at("block2")
        self.assertIsNotNone(first["analysis"]["metrics"]["ic_ci_95_block"])
        self.assertEqual(first["analysis"]["metrics"]["ic_ci_95_block"],
                         second["analysis"]["metrics"]["ic_ci_95_block"])

    def test_per_fold_parameters_are_applied_by_fold(self):
        self.spec["model"]["per_fold"] = [{"alpha": 0.1} for _ in range(4)]
        self.write()
        R.plan(self.spec_path, self.root / "first", "SYNTHETIC_FIXTURE")
        first, _ = R.run_plan(self.root / "first" / "plan.json", self.root / "first")
        self.spec["model"]["per_fold"][3] = {"alpha": 100.0}
        self.write()
        R.plan(self.spec_path, self.root / "second", "SYNTHETIC_FIXTURE")
        second, _ = R.run_plan(self.root / "second" / "plan.json", self.root / "second")
        cutoff = self.spec["validation"]["folds"][0]["test_end"]
        first_predictions = [x for x in first["analysis"]["predictions"] if x["date"] <= cutoff]
        second_predictions = [x for x in second["analysis"]["predictions"] if x["date"] <= cutoff]
        self.assertTrue(first_predictions)
        self.assertEqual(first_predictions, second_predictions)

    def test_cli_demo_is_synthetic_only(self):
        out = self.root / "demo"
        self.assertEqual(main(["demo", "--out", str(out)]), 0)
        result = json.loads((out / "result.json").read_text())
        self.assertEqual(result["fixture"], "SYNTHETIC")
        self.assertEqual(result["evidential_status"], "SYNTHETIC_ONLY")
        self.assertEqual(result["authorises"], [])


if __name__ == "__main__":
    unittest.main()

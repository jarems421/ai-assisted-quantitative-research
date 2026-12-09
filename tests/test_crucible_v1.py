"""Synthetic Crucible tests. No real data, campaign or downstream authority."""
import hashlib
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from src.research.crucible_v1 import contract as C, runner as R
from src.research.crucible_v1.__main__ import main


def make_rows(n=240, *, slope=2.0, binary=False, cluster=False):
    rng = random.Random(17)
    rows = []
    for i in range(n):
        x1 = rng.gauss(0, 1)
        x2 = rng.gauss(0, 1)
        noise = rng.gauss(0, 1.5)
        y = 10 + slope * x1 + 0.4 * x2 + noise
        if binary:
            y = 1 if y + rng.gauss(0, 0.5) > 10 else 0
        rows.append({
            "x1": x1, "x2": x2, "outcome": y,
            "period": f"2020-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}",
            "available_at": f"2020-{(i % 12) + 1:02d}-{(i % 26) + 2:02d}T00:00:00+00:00",
            "cluster": f"C{i % 25:02d}" if cluster else "",
        })
    return rows


def write_csv(root, rows):
    names = ["x1", "x2", "outcome", "period", "available_at", "cluster"]
    raw = (",".join(names) + "\n" + "\n".join(
        ",".join("" if r[n] == "" else f"{r[n]:.12f}" if isinstance(r[n], float) else str(r[n]) for n in names)
        for r in rows) + "\n").encode()
    path = root / "data.csv"
    path.write_bytes(raw)
    return path, hashlib.sha256(raw).hexdigest()


def make_spec(sha, **overrides):
    spec = {
        "schema": C.SPEC_SCHEMA,
        "investigation_id": "INV-TEST-001",
        "fixture": "SYNTHETIC",
        "question": "Is x1 associated with the synthetic outcome?",
        "mode": "EXPLORATORY",
        "design": "CROSS_SECTIONAL",
        "hypothesis": {"direction": "POSITIVE", "statement": "x1 has a positive coefficient.",
                        "falsifier": "The coefficient is zero or negative."},
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "sample": {"start": None, "end": None, "min_observations": 50, "filters": [],
                    "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None}},
        "variables": {"outcome": "outcome", "predictors": ["x1", "x2"], "primary": "x1", "controls": [],
                       "cluster": None, "time": None, "entity": None},
        "model": {"estimator": "OLS", "intercept": True, "standardize": False},
        "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05,
                       "correction": "HOLM", "family": ["x1", "x2"]},
        "missing": "COMPLETE_CASE",
        "placebo": None,
        "power": None,
        "notes": "Synthetic test fixture only.",
    }
    for key, value in overrides.items():
        if key in spec and isinstance(spec[key], dict) and isinstance(value, dict):
            spec[key].update(value)
        else:
            spec[key] = value
    return spec


class CrucibleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rows = make_rows()
        self.data, self.sha = write_csv(self.root, self.rows)
        self.spec_path = self.root / "spec.json"
        self.write_spec(make_spec(self.sha))

    def write_spec(self, spec):
        self.spec = spec
        self.spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    def run_it(self):
        frozen, _ = R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")
        return R.run_plan(self.root / "out" / "plan.json", self.root / "out")

    def test_supported_association_and_byte_reproduction(self):
        result, path = self.run_it()
        self.assertEqual(result["classification"], "SUPPORTED_ASSOCIATION")
        self.assertAlmostEqual(result["primary"]["coefficient"], 2.0, delta=0.35)
        self.assertEqual(result["claim_scope"], "ASSOCIATION_ONLY_NO_CAUSAL_CLAIM")
        self.assertEqual(result["authorises"], [])
        self.assertEqual(R.verify(path)["status"], "VERIFIED")
        self.assertEqual(R.verify(path, rerun=True)["status"], "REPRODUCED")
        self.assertTrue((self.root / "out" / "result.md").is_file())

    def test_opposite_direction_is_contradicted(self):
        self.rows = make_rows(slope=-2.0)
        self.data, self.sha = write_csv(self.root, self.rows)
        self.write_spec(make_spec(self.sha))
        result, _ = self.run_it()
        self.assertEqual(result["classification"], "CONTRADICTED")

    def test_dataset_tamper_after_plan_is_refused(self):
        R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.data.write_bytes(self.data.read_bytes() + b"0,0,0,2020-01-01,2020-01-02T00:00:00+00:00,\n")
        with self.assertRaisesRegex(C.CrucibleError, "DATASET_CHANGED"):
            R.run_plan(self.root / "out" / "plan.json", self.root / "out")

    def test_rank_deficient_design_is_refused(self):
        for row in self.rows:
            row["x2"] = row["x1"]
        self.data, self.sha = write_csv(self.root, self.rows)
        self.write_spec(make_spec(self.sha))
        with self.assertRaisesRegex(C.CrucibleError, "DESIGN_RANK_DEFICIENT"):
            self.run_it()

    def test_future_information_is_excluded_not_used(self):
        for i, row in enumerate(self.rows):
            row["available_at"] = "2020-06-01T00:00:00+00:00" if i == 0 else "2020-01-01T00:00:00+00:00"
        self.data, self.sha = write_csv(self.root, self.rows)
        spec = make_spec(self.sha)
        spec["sample"]["point_in_time"] = {"mode": "ENFORCED", "available_at": "available_at",
                                            "decision_time": "2020-02-01T00:00:00+00:00"}
        self.write_spec(spec)
        result, _ = self.run_it()
        self.assertEqual(result["sample"]["rows_excluded_future_information"], 1)

    def test_missing_value_refuse_policy(self):
        self.rows[5]["x1"] = ""
        self.data, self.sha = write_csv(self.root, self.rows)
        spec = make_spec(self.sha)
        spec["missing"] = "REFUSE"
        self.write_spec(spec)
        with self.assertRaisesRegex(C.CrucibleError, "MISSING_VALUE"):
            self.run_it()

    def test_result_is_never_overwritten(self):
        self.run_it()
        with self.assertRaisesRegex(C.CrucibleError, "RESULT_EXISTS"):
            R.run_plan(self.root / "out" / "plan.json", self.root / "out")

    def test_logit_profile(self):
        self.rows = make_rows(binary=True)
        self.data, self.sha = write_csv(self.root, self.rows)
        spec = make_spec(self.sha)
        spec["model"] = {"estimator": "LOGIT", "intercept": True, "standardize": False}
        spec["inference"] = {"covariance": "HC3", "hac_lags": None, "alpha": 0.05,
                              "correction": "HOLM", "family": ["x1", "x2"]}
        self.write_spec(spec)
        result, _ = self.run_it()
        self.assertIn(result["classification"], {"SUPPORTED_ASSOCIATION", "NOT_SUPPORTED", "CONTRADICTED"})
        self.assertGreater(result["analysis"]["diagnostics"]["auc"], 0.5)

    def test_difference_in_means_profile(self):
        for row in self.rows:
            row["x1"] = 1.0 if row["x1"] > 0 else 0.0
        self.data, self.sha = write_csv(self.root, self.rows)
        spec = make_spec(self.sha)
        spec["variables"] = {"outcome": "outcome", "predictors": ["x1"], "primary": "x1", "controls": [],
                              "cluster": None, "time": None, "entity": None}
        spec["model"] = {"estimator": "DIFF_IN_MEANS", "intercept": False, "standardize": False}
        spec["inference"] = {"covariance": "CLASSICAL", "hac_lags": None, "alpha": 0.05,
                              "correction": "NONE", "family": ["x1"]}
        self.write_spec(spec)
        result, _ = self.run_it()
        self.assertEqual(result["classification"], "SUPPORTED_ASSOCIATION")
        self.assertEqual(result["analysis"]["estimator"], "DIFF_IN_MEANS")

    def test_unknown_spec_field_is_refused(self):
        spec = make_spec(self.sha)
        spec["unexpected"] = True
        self.write_spec(spec)
        with self.assertRaisesRegex(C.CrucibleError, "unknown fields"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_cli_demo_is_synthetic_only(self):
        out = self.root / "demo"
        code = main(["demo", "--out", str(out)])
        self.assertEqual(code, 0)
        result = json.loads((out / "result.json").read_text())
        self.assertEqual(result["fixture"], "SYNTHETIC")
        self.assertEqual(result["evidential_status"], "SYNTHETIC_ONLY")
        self.assertEqual(result["authorises"], [])


if __name__ == "__main__":
    unittest.main()

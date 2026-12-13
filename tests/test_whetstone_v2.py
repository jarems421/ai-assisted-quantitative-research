"""WP-14 Whetstone V002 tests: row clocks, realised purge, leakage, baselines.

Synthetic panels only. No real data, network, model provider or trading claim.
"""
import csv
import hashlib
import json
import math
import random
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from src.research.whetstone_v1 import contract as C, engine_v2 as E2, runner as R

COLUMNS = ["date", "entity", "target", "x1", "x2", "target_realised_at", "available_at"]


def weekdays(n=60):
    start = date(2021, 1, 4)
    out, day = [], start
    while len(out) < n:
        if day.weekday() < 5:
            out.append(day)
        day += timedelta(days=1)
    return out


def panel(root, *, realised_periods=1, signal=1.5, noise=0.8, seed=7,
          n_days=60, entities=30):
    days = weekdays(max(n_days, 61))
    rng = random.Random(seed)
    rows = []
    for index, when in enumerate(days[:n_days]):
        realised_day = days[min(index + realised_periods, len(days) - 1)]
        if index + realised_periods >= len(days):
            realised_day = when + timedelta(days=realised_periods)
        realised = realised_day.isoformat() + "T21:00:00+00:00"
        available = when.isoformat() + "T18:00:00+00:00"
        for e in range(entities):
            x1, x2 = rng.gauss(0, 1), rng.gauss(0, 1)
            target = signal * x1 - 0.2 * x2 + rng.gauss(0, noise)
            rows.append([when.isoformat(), f"E{e:02d}", f"{target:.10f}",
                         f"{x1:.10f}", f"{x2:.10f}", realised, available])
    raw = (",".join(COLUMNS) + "\n" + "\n".join(",".join(r) for r in rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest(), days


def folds(days):
    out = []
    for i in range(4):
        out.append({"train_start": days[0].isoformat(),
                    "train_end": days[17 + 10 * i].isoformat(),
                    "test_start": days[18 + 10 * i].isoformat(),
                    "test_end": days[27 + 10 * i].isoformat()})
    return out


def spec_for(sha, days, *, horizon=1, holding=None, realised_column="target_realised_at",
             baselines=None, minimum_skill=0.01):
    return {
        "schema": C.SPEC_SCHEMA_V002, "evaluation_id": "WHT-V2-TEST",
        "fixture": "SYNTHETIC",
        "question": "Do x1 and x2 predict the synthetic target out of sample?",
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "variables": {"time": "date", "entity": "entity", "target": "target",
                      "features": ["x1", "x2"],
                      "target_realised_at": realised_column,
                      "decision_at": None, "transform": "NONE"},
        "sample": {"min_train_rows": 400, "min_test_rows": 100},
        "validation": {"folds": folds(days), "embargo_periods": 0,
                       "target_horizon_periods": horizon},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.02,
                    "minimum_skill": minimum_skill,
                    "baselines": baselines or ["TRAIN_MEAN", "ZERO", "PERSISTENCE", "LINEAR"],
                    "ic_inference": {"method": "HAC", "lags": max(1, horizon - 1)}},
        "point_in_time": {"mode": "ENFORCED", "available_at": "available_at",
                          "decision_clock": "ROW_CLOSE", "decision_time": None},
        "portfolio": {"holding_periods": holding or horizon},
        "notes": "Synthetic WP-14 fixture only.",
    }


class WhetstoneV2Tests(unittest.TestCase):
    def test_rank_baselines_have_return_units_and_remove_day_effects(self):
        from types import SimpleNamespace
        from src.research.whetstone_v1 import engine_v2 as engine
        rows = [SimpleNamespace(when=day, target=i * 0.001 + j * 100, features=[i * 1000])
                for j, day in enumerate(self.days[:2]) for i in range(7)]
        for name in ("ONE_FEATURE_SORT", "EQUAL_WEIGHT_COMPOSITE"):
            scores = engine._baseline(name, rows, rows, ["x"])
            self.assertAlmostEqual(scores[-1] - scores[0], 0.006)
            residuals = engine._demean(rows, [r.target for r in rows] - scores)
            self.assertLess(max(abs(residuals)), 1e-10)

    def test_ewc_uses_nonoverlapping_dates_even_across_folds(self):
        self.sha, self.days = panel(self.root, realised_periods=5)
        self.spec = spec_for(self.sha, self.days, horizon=5)
        self.spec["metrics"]["ic_inference"] = {"method": "EWC", "overlap": 4}
        self.write()
        result = self.run_at("spaced")
        metrics = result["analysis"]["metrics"]
        self.assertEqual(metrics["ic_periods_before_spacing"], 40)
        self.assertEqual(metrics["ic_periods"], 8)
        self.assertFalse(metrics["ic_inference_significant"])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sha, self.days = panel(self.root)
        self.spec = spec_for(self.sha, self.days)
        self.spec_path = self.root / "spec.json"
        self.write()

    def write(self):
        self.spec_path.write_text(json.dumps(self.spec, indent=2) + "\n", encoding="utf-8")

    def run_at(self, name):
        R.plan(self.spec_path, self.root / name, "SYNTHETIC_FIXTURE")
        result, _ = R.run_plan(self.root / name / "plan.json", self.root / name)
        return result

    def test_row_clock_keeps_every_enforced_test_date(self):
        result = self.run_at("out")
        analysis = result["analysis"]
        self.assertEqual([f["test_dates"] for f in analysis["folds"]], [10, 10, 10, 10])
        self.assertEqual([f["test_rows"] for f in analysis["folds"]], [300, 300, 300, 300])
        self.assertEqual(analysis["metrics"]["ic_periods"], 40)
        self.assertEqual(analysis["model"]["decision_clock"], "ROW_CLOSE")
        for prediction in analysis["predictions"]:
            self.assertTrue(prediction["decision_at"].endswith("23:59:00+00:00"))

    def test_weekend_crossing_label_is_purged_on_the_realised_clock(self):
        self.sha, self.days = panel(self.root, realised_periods=5)
        self.spec = spec_for(self.sha, self.days, horizon=5)
        self.write()
        result = self.run_at("long")
        fold = result["analysis"]["folds"][0]
        self.assertEqual(fold["purge_clock"], "PANEL_TARGET_REALISED_AT")
        first = datetime.fromisoformat(self.days[18].isoformat() + "T23:59:00+00:00")
        expected = 0
        with (self.root / "data.csv").open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["date"] > self.days[17].isoformat():
                    continue
                if datetime.fromisoformat(row["target_realised_at"]) >= first:
                    expected += 1
        self.assertGreater(expected, 0)
        self.assertEqual(fold["purged_rows"], expected)
        self.assertEqual(fold["target_horizon_periods"], 5)

    def test_negative_skill_floor_is_refused(self):
        self.spec["metrics"]["minimum_skill"] = -0.1
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "MINIMUM_SKILL_POSITIVE"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_zero_ic_floor_is_refused(self):
        self.spec["metrics"]["minimum_ic"] = 0.0
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "MINIMUM_IC_POSITIVE"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_horizon_mismatch_is_refused(self):
        self.spec["portfolio"]["holding_periods"] = 1
        self.spec["validation"]["target_horizon_periods"] = 5
        self.spec["metrics"]["ic_inference"] = {"method": "IID"}
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "HORIZON_MISMATCH"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_non_synthetic_fixture_requires_enforced(self):
        self.spec["fixture"] = "RETROSPECTIVE"
        self.spec["point_in_time"] = {"mode": "RETROSPECTIVE", "available_at": None,
                                      "decision_clock": "ROW_CLOSE", "decision_time": None}
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "POINT_IN_TIME_REQUIRED"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_row_available_after_its_decision_is_refused(self):
        lines = (self.root / "data.csv").read_text(encoding="utf-8").splitlines()
        fields = lines[1].split(",")
        fields[6] = (self.days[0] + timedelta(days=1)).isoformat() + "T00:30:00+00:00"
        lines[1] = ",".join(fields)
        raw = ("\n".join(lines) + "\n").encode()
        (self.root / "data.csv").write_bytes(raw)
        self.spec["dataset"]["sha256"] = hashlib.sha256(raw).hexdigest()
        self.write()
        R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")
        with self.assertRaisesRegex(C.WhetstoneError, "ROW_AVAILABLE_AFTER_DECISION"):
            R.run_plan(self.root / "out" / "plan.json", self.root / "out")

    def test_baseline_selection_is_reported_as_uncalibrated_for_paired_ic(self):
        result = self.run_at("baseline-basis")
        metrics = result["analysis"]["metrics"]
        selection = metrics["baseline_selection"]
        self.assertEqual(selection["selection_basis"], "OUT_OF_SAMPLE_RMSE")
        self.assertEqual(selection["selection_scope"], "EVALUATION_ROWS")
        self.assertFalse(selection["calibrated_for_paired_ic"])
        self.assertIn("not adjusted", selection["warning"])
        self.assertIn(metrics["claim_reading"]["predictive_information"], (True, False))
        self.assertIn(metrics["claim_reading"]["simple_baseline_viability"],
                      {"POSITIVE_RANK_IC_DESCRIPTIVE", "NOT_SUPPORTED"})

    def test_a_declared_comparator_is_fixed_before_evaluation(self):
        self.spec["metrics"]["baseline_selection"] = "FIXED"
        self.spec["metrics"]["primary_baseline"] = "PERSISTENCE"
        self.write()
        metrics = self.run_at("fixed-baseline")["analysis"]["metrics"]
        selection = metrics["baseline_selection"]
        self.assertEqual(selection["paired_comparator"], "PERSISTENCE")
        self.assertEqual(selection["selection_basis"], "DECLARED_BEFORE_EVALUATION")
        self.assertTrue(selection["calibrated_for_paired_ic"])
        self.assertIn(selection["rmse_selected_comparator"], metrics["baselines"])
        self.assertIn("declared before evaluation", selection["warning"])

    def test_a_fixed_comparator_must_be_in_the_declared_suite(self):
        self.spec["metrics"]["baseline_selection"] = "FIXED"
        self.spec["metrics"]["primary_baseline"] = "NOT_DECLARED"
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "BASELINE_PRIMARY"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_a_per_fold_parameter_vector_is_used_verbatim(self):
        # Finding 18: the V002 engine discarded the vector the outer tuner had
        # recorded, so every fold silently used the global params. The recorded
        # receipt and the fitted models must agree.
        alphas = [0.001, 1.0, 100.0, 1000.0]
        self.spec["model"]["per_fold"] = [{"alpha": value} for value in alphas]
        self.write()
        first = self.run_at("per-fold-a")
        analysis = first["analysis"]
        self.assertEqual(analysis["model"]["parameter_basis"], "DECLARED_PER_FOLD")
        self.assertEqual([fold["parameters"]["alpha"] for fold in analysis["folds"]], alphas)
        self.assertEqual([fold["parameter_basis"] for fold in analysis["folds"]],
                         ["DECLARED_PER_FOLD"] * len(alphas))
        # Changing fold 0 must change fold 0's predictions only.
        self.spec["model"]["per_fold"][0] = {"alpha": 1000.0}
        self.write()
        second = self.run_at("per-fold-b")
        first_predictions = {(row["date"], row["entity"]): row["prediction"]
                             for row in analysis["predictions"]}
        second_predictions = {(row["date"], row["entity"]): row["prediction"]
                              for row in second["analysis"]["predictions"]}
        first_fold = folds(self.days)[0]
        changed = [key for key in first_predictions
                   if first_fold["test_start"] <= key[0] <= first_fold["test_end"]]
        unchanged = [key for key in first_predictions
                     if key[0] > first_fold["test_end"]]
        self.assertTrue(changed and unchanged)
        self.assertTrue(any(abs(first_predictions[key] - second_predictions[key]) > 1e-12
                            for key in changed))
        self.assertTrue(all(first_predictions[key] == second_predictions[key]
                            for key in unchanged))

    def test_per_fold_and_internal_tuning_are_ambiguous(self):
        self.spec["model"]["per_fold"] = [{"alpha": 1.0} for _ in folds(self.days)]
        self.spec["model"]["tuning"] = {"grid": {"alpha": [0.1, 10.0]},
                                        "minimum_inner_periods": 2}
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "MODEL_SELECTION_AMBIGUOUS"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_constant_prediction_cannot_produce_a_spread(self):
        rows = [E2.Row(self.days[0], f"E{i:02d}", float(i), [0.0, 0.0],
                       None, datetime(2021, 1, 5, 21, 0, tzinfo=timezone.utc),
                       datetime(2021, 1, 4, 23, 59, tzinfo=timezone.utc))
                for i in range(10)]
        spread = E2._spread(rows, [0.0] * 10)
        self.assertIsNone(spread["mean_top_bottom_quintile"])
        self.assertIsNone(spread["hit_rate"])
        self.assertEqual(spread["tie_fraction"], 1.0)
        self.assertEqual(spread["skipped_tied_dates"], 1)

    def test_scaler_is_fitted_on_training_rows_only(self):
        train = [E2.Row(self.days[i // 30], f"E{i % 30:02d}", 0.0,
                        [float(i), float(i % 7)], None,
                        datetime(2021, 1, 5, 21, 0, tzinfo=timezone.utc),
                        datetime(2021, 1, 4, 23, 59, tzinfo=timezone.utc))
                 for i in range(60)]
        model = E2._fit(self.spec, {"alpha": 1.0}, train)
        train_mean = np.mean([r.features for r in train], axis=0)
        np.testing.assert_allclose(model[0].mean_, train_mean)
        self.assertEqual(self.spec["variables"]["transform"], "NONE")

    def test_cross_sectional_rank_removes_a_common_date_scale(self):
        rows = []
        for day, scale in ((self.days[0], 1.0), (self.days[1], 10.0)):
            for i in range(10):
                rows.append(E2.Row(day, f"E{i:02d}", 0.0, [scale * i, 0.0], None,
                                   datetime(2021, 1, 5, 21, 0, tzinfo=timezone.utc),
                                   datetime(day.year, day.month, day.day, 23, 59,
                                            tzinfo=timezone.utc)))
        E2._transform(rows, "CROSS_SECTIONAL_RANK")
        first = [r.features[0] for r in rows[:10]]
        second = [r.features[0] for r in rows[10:]]
        self.assertEqual(first, second)

    def test_nested_tuning_never_reads_the_outer_test(self):
        self.spec["model"]["tuning"] = {"grid": {"alpha": [0.1, 10.0]},
                                        "minimum_inner_periods": 2}
        self.write()
        first = self.run_at("tune-a")
        chosen_first = first["analysis"]["model"]["tuning"]["by_fold"]
        self.assertFalse(first["analysis"]["model"]["tuning"]["outer_test_used"])
        lines = (self.root / "data.csv").read_text(encoding="utf-8").splitlines()
        for index in range(len(lines) - 1, 0, -1):
            if lines[index].split(",")[0] < self.days[48].isoformat():
                break
            fields = lines[index].split(",")
            fields[2] = f"{float(fields[2]) + 5.0:.10f}"
            lines[index] = ",".join(fields)
        raw = ("\n".join(lines) + "\n").encode()
        (self.root / "data.csv").write_bytes(raw)
        self.spec["dataset"]["sha256"] = hashlib.sha256(raw).hexdigest()
        self.write()
        second = self.run_at("tune-b")
        chosen_second = second["analysis"]["model"]["tuning"]["by_fold"]
        self.assertEqual({k: v["chosen_index_by_fold"] for k, v in chosen_first.items()},
                         {k: v["chosen_index_by_fold"] for k, v in chosen_second.items()})

    def test_baselines_include_persistence_and_report_a_best(self):
        result = self.run_at("out")
        metrics = result["analysis"]["metrics"]
        self.assertIn("PERSISTENCE", metrics["baselines"])
        self.assertIn(metrics["baseline"], metrics["baselines"])
        for name, row in metrics["baselines"].items():
            self.assertTrue(math.isfinite(row["rmse"]), name)

    def test_ewc_spec_uses_the_calibrated_test(self):
        self.spec["metrics"]["ic_inference"] = {"method": "EWC", "overlap": 1}
        # A cross-sectional baseline is required for a paired IC comparison.
        # TRAIN_MEAN and ZERO have no cross-sectional score, so they cannot
        # support an incremental claim even if they have the lowest RMSE.
        self.spec["metrics"]["baselines"] = ["TRAIN_MEAN", "PERSISTENCE",
                                             "EQUAL_WEIGHT_COMPOSITE"]
        self.write()
        result = self.run_at("ewc")
        metrics = result["analysis"]["metrics"]
        self.assertEqual(metrics["ic_inference"], "EWC")
        self.assertGreater(metrics["ic_ewc_nu"], 0)
        self.assertEqual(metrics["ic_ewc_resolution"], "SUPPORTED_ASSOCIATION")
        self.assertIsNotNone(metrics["ic_p_value_ewc"])
        self.assertIsNotNone(metrics["ic_ewc_mde_80"])
        self.assertEqual(result["classification"], "INCREMENTAL_SKILL_SUPPORTED")

    def test_ewc_zero_overlap_is_refused(self):
        self.spec["metrics"]["ic_inference"] = {"method": "EWC", "overlap": 0}
        self.write()
        with self.assertRaisesRegex(C.WhetstoneError, "IC_EWC_OVERLAP"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_ewc_persistence_and_short_series_are_unresolved(self):
        from src.research.lab_v1 import inference_v2 as I2
        rng = np.random.default_rng(3)
        values, level = [], 0.0
        for _ in range(90):
            level = 0.97 * level + float(rng.normal(0, 0.05))
            values.append(level)
        persistent = I2.classify(values, declared_minimum_effect=0.01, overlap=1)
        self.assertEqual(persistent["resolution"], "UNRESOLVED_HIGH_PERSISTENCE")
        short = I2.classify([0.02 + 0.001 * i for i in range(30)],
                            declared_minimum_effect=0.01, overlap=1)
        self.assertEqual(short["resolution"], "UNRESOLVED_INSUFFICIENT_PERIODS")
        metrics = {"ic_periods": 90, "ic_ewc_resolution": "UNRESOLVED_HIGH_PERSISTENCE",
                   "ic_inference_significant": True, "mean_rank_ic": 0.1,
                   "minimum_ic": 0.02, "skill_vs_baseline": 0.1, "minimum_skill": 0.01}
        self.assertEqual(E2._classify(metrics), "UNRESOLVED_HIGH_PERSISTENCE")
        self.assertEqual(E2._classify({**metrics, "ic_ewc_resolution":
                                       "UNRESOLVED_INSUFFICIENT_PERIODS"}),
                         "UNRESOLVED_INSUFFICIENT_PERIODS")

    def test_paired_gate_is_required(self):
        metrics = {"ic_periods": 90, "ic_ewc_resolution": "SUPPORTED_ASSOCIATION",
                   "ic_inference_significant": True, "mean_rank_ic": 0.1,
                   "minimum_ic": 0.02, "skill_vs_baseline": 0.1,
                   "minimum_skill": 0.01}
        no_pair = E2._classify({**metrics, "paired_ic_difference": {
            "basis": "PAIRED_SAME_DATES", "resolution": "NO_ASSOCIATION_DETECTED",
            "significant": False}})
        self.assertEqual(no_pair, "NO_INCREMENTAL_SKILL")
        persistent = E2._classify({**metrics, "paired_ic_difference": {
            "basis": "PAIRED_SAME_DATES", "resolution": "UNRESOLVED_HIGH_PERSISTENCE"}})
        self.assertEqual(persistent, "UNRESOLVED_HIGH_PERSISTENCE")
        no_baseline = E2._classify({**metrics, "paired_ic_difference": {
            "basis": "NO_SHARED_CROSS_SECTIONAL_BASELINE",
            "resolution": "UNRESOLVED_INSUFFICIENT_PERIODS", "significant": False}})
        self.assertEqual(no_baseline, "UNRESOLVED_INSUFFICIENT_PERIODS")
        paired = E2._classify({**metrics, "paired_ic_difference": {
            "basis": "PAIRED_SAME_DATES", "resolution": "SUPPORTED_ASSOCIATION",
            "significant": True}})
        self.assertEqual(paired, "INCREMENTAL_SKILL_SUPPORTED")

    def test_verified_result_reproduces(self):
        R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")
        result, path = R.run_plan(self.root / "out" / "plan.json", self.root / "out")
        self.assertEqual(R.verify(path, rerun=True)["status"], "REPRODUCED")
        self.assertEqual(result["authorises"], [])

    def test_rerun_of_a_different_engine_version_is_refused_by_name(self):
        from src.research.spec import digest
        R.plan(self.spec_path, self.root / "old", "SYNTHETIC_FIXTURE")
        _, path = R.run_plan(self.root / "old" / "plan.json", self.root / "old")
        value = json.loads(path.read_text(encoding="utf-8"))
        value["software"]["engine_version"] = "WHETSTONE_V003"
        value.pop("result_sha256")
        body = {key: item for key, item in value.items()
                if key not in {"result_sha256", "derived_at_utc"}}
        value["result_sha256"] = digest(body)
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(C.WhetstoneError, "ENGINE_VERSION_CHANGED"):
            R.verify(path, rerun=True)

    def test_confirmation_refuses_a_selection_only_per_fold_vector(self):
        from src.research.lab_v1 import LabError
        from src.research.lab_v1 import campaign as CAMP
        record = {"model": {"name": "RIDGE", "params": {"alpha": 1.0},
                            "parameter_basis": "DECLARED_PER_FOLD",
                            "params_by_fold": [{"alpha": 1.0}] * 4}}
        with self.assertRaisesRegex(LabError, "CONFIRMATION_PER_FOLD_UNSUPPORTED"):
            CAMP._confirmation_spec(self.spec_path, self.root / "data.csv", record,
                                    self.days[-1].isoformat())


class CampaignPolicyTests(unittest.TestCase):
    def test_a_v002_baseline_suite_is_accepted(self):
        from src.research.lab_v1 import campaign as CAMP
        loaded = {
            "whetstone": (None, {"metrics": {"ic_inference": {"method": "EWC"},
                                              "baselines": ["TRAIN_MEAN", "PERSISTENCE"]},
                                  "validation": {"folds": [{}, {}, {}]}}),
            "temper": (None, {"portfolio": {"hold_mode": "DRIFT"},
                              "costs": {"fee_bps": 1}}),
        }
        policy = CAMP._policy({"id": "E01"}, loaded)
        self.assertEqual(policy["baseline"], "TRAIN_MEAN")
        self.assertEqual(policy["folds"], 3)


if __name__ == "__main__":
    unittest.main()

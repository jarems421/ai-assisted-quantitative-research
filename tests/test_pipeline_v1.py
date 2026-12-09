"""Synthetic end-to-end pipeline tests. No live data or authority."""
import hashlib
import json
import random
import tempfile
import unittest
from pathlib import Path

from src.research.battle_v1 import ledger as B
from src.research.pipeline_v1 import contract as C, runner as R
from src.research.pipeline_v1.runner import _screen


def make_data(root):
    rng = random.Random(71)
    rows = ["x1,outcome"]
    for _ in range(220):
        x = rng.gauss(0, 1)
        rows.append(f"{x:.10f},{10 + 2 * x + rng.gauss(0, 1):.10f}")
    raw = ("\n".join(rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def make_matrix(root):
    rng = random.Random(72)
    rows = ["date,a,b,c,d"]
    for i in range(120):
        rows.append(f"2020-01-{i % 28 + 1:02d}," + ",".join(f"{rng.gauss(0, 0.01):.10f}" for _ in range(4)))
    raw = ("\n".join(rows) + "\n").encode()
    (root / "returns.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def make_failing_matrix(root):
    import numpy as np
    t = np.arange(240)
    cols = []
    for k in range(4):
        cols.append(np.where(t < 120, 1.0, -1.0) * 0.01 + 0.0005 * k)
        cols.append(np.where(t < 120, -1.0, 1.0) * 0.01 - 0.0005 * k)
    m = np.column_stack(cols)
    lines = ["date," + ",".join(f"s{i}" for i in range(m.shape[1]))]
    for i, row in enumerate(m):
        lines.append(f"2020-{i // 28 + 1:02d}-{i % 28 + 1:02d}," + ",".join(f"{x:.10f}" for x in row))
    raw = ("\n".join(lines) + "\n").encode()
    (root / "failing.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def make_full_panel(root):
    rng = random.Random(93)
    from datetime import date, timedelta
    start = date(2021, 1, 1)
    rows = ["date,entity,price,signal,target,x1,x2"]
    prices = {f"E{i:02d}": 100.0 for i in range(40)}
    previous_x1 = {f"E{i:02d}": 0.0 for i in range(40)}
    for day in range(100):
        when = (start + timedelta(days=day)).isoformat()
        for entity in range(40):
            name = f"E{entity:02d}"
            x1, x2 = rng.gauss(0, 1), rng.gauss(0, 1)
            if day:
                prices[name] *= 1 + 0.01 * previous_x1[name] + rng.gauss(0, 0.004)
            target = 1.5 * x1 + 0.2 * x2 + rng.gauss(0, 1.0)
            rows.append(f"{when},{name},{prices[name]:.10f},{x1:.10f},{target:.10f},{x1:.10f},{x2:.10f}")
            previous_x1[name] = x1
    raw = ("\n".join(rows) + "\n").encode()
    (root / "full.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def whetstone_folds():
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


def crucible_spec(sha):
    return {
        "schema": "CRUCIBLE_INVESTIGATION_SPEC_V001", "investigation_id": "INV-PIPE-001",
        "fixture": "SYNTHETIC", "question": "Does x1 associate with outcome?",
        "mode": "EXPLORATORY", "design": "CROSS_SECTIONAL",
        "hypothesis": {"direction": "POSITIVE", "statement": "Positive association.", "falsifier": "Zero or negative."},
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "sample": {"start": None, "end": None, "min_observations": 50, "filters": [],
                   "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None}},
        "variables": {"outcome": "outcome", "predictors": ["x1"], "primary": "x1", "controls": [],
                      "cluster": None, "time": None, "entity": None},
        "model": {"estimator": "OLS", "intercept": True, "standardize": False},
        "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05, "correction": "NONE", "family": ["x1"]},
        "missing": "COMPLETE_CASE", "placebo": None, "power": None,
        "notes": "Synthetic pipeline fixture only.",
    }


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        sha = make_data(self.root)
        matrix_sha = make_matrix(self.root)
        (self.root / "crucible.json").write_text(json.dumps(crucible_spec(sha)) + "\n", encoding="utf-8")
        search = {
            "schema": "SEARCH_CAMPAIGN_MANIFEST_V001", "campaign_id": "SRCH-PIPE-001",
            "question": "Does the synthetic association survive the pipeline?",
            "hypotheses": [{"id": "HYP-PIPE", "rationale": "Synthetic positive association.",
                            "tags": ["synthetic"], "stages": [{"stage": "CRUCIBLE", "spec": "crucible.json"}]}],
            "rules": {"max_stage_runs": 5, "stop_on_candidate": False},
        }
        (self.root / "search.json").write_text(json.dumps(search) + "\n", encoding="utf-8")
        forecast = {
            "schema": "BATTLE_FORECAST_V001", "forecast_id": "BTL-PIPE-001", "fixture": "SYNTHETIC",
            "subject": "Synthetic pipeline subject", "frozen_at_utc": "2026-12-01T12:00:00+00:00",
            "as_of": "2026-12-01", "horizon_end": "2026-12-02", "forecast": 0.01,
            "source_sha256": "a" * 64, "notes": "Synthetic only.", "authorises": [],
        }
        (self.root / "forecast.json").write_text(json.dumps(forecast) + "\n", encoding="utf-8")
        forecast_sha = hashlib.sha256((self.root / "forecast.json").read_bytes()).hexdigest()
        self.manifest = {
            "schema": C.MANIFEST_SCHEMA, "pipeline_id": "PIPE-TEST-001",
            "question": "Run the synthetic research pipeline end to end.",
            "search": "search.json",
            "pbo": {"matrix": "returns.csv", "blocks": 12, "hypothesis_id": "HYP-PIPE",
                    "matrix_sha256": matrix_sha},
            "forward": {"forecast": "forecast.json", "hypothesis_id": "HYP-PIPE",
                        "forecast_sha256": forecast_sha},
            "rules": {"require_full_chain": False, "maximum_pbo": 1.0},
            "notes": "Synthetic test only.",
        }
        self.manifest_path = self.root / "pipeline.json"
        self.write()

    def write(self):
        self.manifest_path.write_text(json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8")

    def test_full_pipeline_runs_and_resumes(self):
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(result["scope"], "PARTIAL")
        self.assertEqual(result["search"]["candidate_count"], 1)
        self.assertEqual(result["pbo"]["status"], "COMPUTED")
        self.assertEqual(result["pbo_screen"]["status"], "PASS")
        self.assertEqual(result["forward"]["status"], "FROZEN")
        self.assertEqual(result["binding"]["hypothesis_id"], "HYP-PIPE")
        self.assertEqual(result["forward"]["ledger_status"]["pending"], 1)
        self.assertTrue((self.root / "out" / "source.json").is_file())
        self.assertTrue((self.root / "out" / "report.md").is_file())
        self.assertEqual(result["authorises"], [])
        again = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(again, result)

    def test_search_only_pipeline_marks_unrun_parts(self):
        self.manifest["pbo"] = None
        self.manifest["forward"] = None
        self.write()
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(result["pbo"]["status"], "NOT_COMPUTED")
        self.assertEqual(result["pbo_screen"]["status"], "NOT_COMPUTED")
        self.assertEqual(result["forward"]["status"], "NOT_DECLARED")
        self.assertEqual(result["search"]["candidate_count"], 1)

    def test_changed_manifest_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "out" / "summary.json").unlink()
        self.manifest["question"] = "A different question."
        self.write()
        with self.assertRaisesRegex(C.PipelineError, "MANIFEST_CHANGED"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertFalse((self.root / "out" / "pipeline.lock").exists())

    def test_all_three_stages_pass_in_one_pipeline(self):
        sha = make_full_panel(self.root)
        crucible = crucible_spec(sha)
        crucible["investigation_id"] = "INV-PIPE-FULL"
        crucible["dataset"]["path"] = "full.csv"
        crucible["variables"]["outcome"] = "target"
        (self.root / "crucible_full.json").write_text(json.dumps(crucible) + "\n", encoding="utf-8")
        whetstone = {
            "schema": "WHETSTONE_EVALUATION_SPEC_V001", "evaluation_id": "WHT-PIPE-FULL",
            "fixture": "SYNTHETIC", "question": "Do x1 and x2 predict the target out of sample?",
            "dataset": {"path": "full.csv", "format": "CSV", "sha256": sha},
            "variables": {"time": "date", "entity": "entity", "target": "target", "features": ["x1", "x2"]},
            "sample": {"min_train_rows": 500, "min_test_rows": 100},
            "validation": {"folds": whetstone_folds(), "embargo_days": 2},
            "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
            "metrics": {"primary": "RANK_IC", "minimum_ic": 0.02, "minimum_skill": 0.0},
            "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
            "notes": "Synthetic pipeline fixture only.",
        }
        (self.root / "whetstone_full.json").write_text(json.dumps(whetstone) + "\n", encoding="utf-8")
        temper = {
            "schema": "TEMPER_BACKTEST_SPEC_V001", "backtest_id": "TMP-PIPE-FULL",
            "fixture": "SYNTHETIC", "question": "Does the synthetic signal survive costs?",
            "dataset": {"path": "full.csv", "format": "CSV", "sha256": sha},
            "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
            "sample": {"start": None, "end": None, "min_entities": 10, "min_dates": 40},
            "portfolio": {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0, "rebalance_days": 1,
                          "weighting": "EQUAL", "volatility_lookback": None},
            "costs": {"commission_bps": 1.0, "slippage_bps": 2.0, "short_borrow_bps_per_year": 100.0},
            "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
            "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
            "notes": "Synthetic pipeline fixture only.",
        }
        (self.root / "temper_full.json").write_text(json.dumps(temper) + "\n", encoding="utf-8")
        search = {
            "schema": "SEARCH_CAMPAIGN_MANIFEST_V001", "campaign_id": "SRCH-PIPE-FULL",
            "question": "Does the full synthetic chain pass?",
            "hypotheses": [{"id": "HYP-FULL", "rationale": "One declared full chain.", "tags": ["synthetic"],
                            "stages": [{"stage": "CRUCIBLE", "spec": "crucible_full.json"},
                                       {"stage": "WHETSTONE", "spec": "whetstone_full.json"},
                                       {"stage": "TEMPER", "spec": "temper_full.json"}]}],
            "rules": {"max_stage_runs": 3, "stop_on_candidate": False},
        }
        (self.root / "search_full.json").write_text(json.dumps(search) + "\n", encoding="utf-8")
        self.manifest["search"] = "search_full.json"
        self.manifest["rules"]["require_full_chain"] = True
        self.manifest["pbo"]["hypothesis_id"] = "HYP-FULL"
        self.manifest["forward"]["hypothesis_id"] = "HYP-FULL"
        self.write()
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(result["scope"], "FULL_CHAIN")
        self.assertEqual(result["search"]["candidate_count"], 1)
        self.assertEqual(result["search"]["stage_runs"], 3)
        self.assertEqual([h["status"] for h in result["search"]["hypotheses"]], ["CANDIDATE"])

    def test_full_chain_rule_rejects_a_partial_campaign(self):
        self.manifest["rules"]["require_full_chain"] = True
        self.write()
        with self.assertRaisesRegex(C.PipelineError, "FULL_CHAIN_REQUIRED"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_deleted_report_is_repaired(self):
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        report = self.root / "out" / "report.md"
        report.unlink()
        again = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(again, result)
        self.assertTrue(report.is_file())

    def test_missing_pbo_artifact_on_resume_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "out" / "pbo.json").unlink()
        with self.assertRaisesRegex(C.PipelineError, "PBO_ARTIFACT_MISSING"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_bad_forecast_is_refused_before_output(self):
        forecast = json.loads((self.root / "forecast.json").read_text())
        forecast["schema"] = "BAD_SCHEMA"
        (self.root / "forecast.json").write_text(json.dumps(forecast) + "\n", encoding="utf-8")
        self.manifest["forward"]["forecast_sha256"] = hashlib.sha256(
            (self.root / "forecast.json").read_bytes()).hexdigest()
        self.write()
        with self.assertRaisesRegex(B.BattleError, "FORECAST_SCHEMA"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertFalse((self.root / "out").exists())

    def test_unknown_binding_is_refused(self):
        self.manifest["pbo"]["hypothesis_id"] = "HYP-OTHER"
        self.write()
        with self.assertRaisesRegex(C.PipelineError, "PBO_HYPOTHESIS_UNKNOWN"):
            R.check(self.manifest_path)
        self.assertFalse((self.root / "out").exists())

    def test_forward_binding_must_name_a_search_hypothesis(self):
        self.manifest["forward"]["hypothesis_id"] = "HYP-OTHER"
        self.write()
        with self.assertRaisesRegex(C.PipelineError, "FORWARD_HYPOTHESIS_UNKNOWN"):
            R.check(self.manifest_path)
        self.assertFalse((self.root / "out").exists())

    def test_status_reports_stale_input(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "data.csv").write_bytes((self.root / "data.csv").read_bytes() + b"x")
        value = R.status(self.root / "out")
        self.assertEqual(value["status"], "STALE_INPUT")
        self.assertIn("DATASET_HASH_MISMATCH", value["reason"])

    def test_check_is_ready_without_output(self):
        result = R.check(self.manifest_path)
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["pbo"], "COMPUTED")
        self.assertEqual(result["forward"], "DECLARED")
        self.assertFalse((self.root / "out").exists())

    def test_dataset_hash_mismatch_is_refused_before_output(self):
        (self.root / "data.csv").write_bytes((self.root / "data.csv").read_bytes() + b"x")
        with self.assertRaisesRegex(C.PipelineError, "DATASET_HASH_MISMATCH"):
            R.check(self.manifest_path)
        self.assertFalse((self.root / "out").exists())

    def test_screen_logic_can_fail(self):
        self.assertEqual(_screen(1, {"status": "COMPUTED", "pbo": 0.6}, 0.5), "FAIL")
        self.assertEqual(_screen(1, {"status": "COMPUTED", "pbo": 0.6}, 0.6), "PASS")
        self.assertEqual(_screen(1, {"status": "COMPUTED", "pbo": 0.5}, 0.5), "PASS")
        self.assertEqual(_screen(0, {"status": "COMPUTED", "pbo": 0.6}, 0.5), "NOT_APPLICABLE")
        self.assertEqual(_screen(1, {"status": "NOT_COMPUTED"}, 0.5), "NOT_COMPUTED")

    def test_real_pbo_fail_changes_the_reported_state(self):
        failing_sha = make_failing_matrix(self.root)
        self.manifest["pbo"] = {"matrix": "failing.csv", "blocks": 12, "hypothesis_id": "HYP-PIPE",
                               "matrix_sha256": failing_sha}
        self.manifest["rules"]["maximum_pbo"] = 0.5
        self.write()
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(result["pbo"]["status"], "COMPUTED")
        self.assertGreater(result["pbo"]["pbo"], 0.5)
        self.assertEqual(result["pbo_screen"]["status"], "FAIL")
        self.assertEqual(result["search"]["candidate_count"], 1)

    def test_pbo_screen_is_not_applicable_without_a_candidate(self):
        spec = json.loads((self.root / "crucible.json").read_text())
        spec["hypothesis"]["direction"] = "NEGATIVE"
        (self.root / "crucible.json").write_text(json.dumps(spec) + "\n", encoding="utf-8")
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(result["search"]["candidate_count"], 0)
        self.assertEqual(result["pbo"]["status"], "COMPUTED")
        self.assertEqual(result["pbo_screen"]["status"], "NOT_APPLICABLE")

    def test_artifact_helpers_have_one_owner(self):
        from src.research import artifact_v1 as A
        from src.research.search_v1 import controller as S
        from src.research.temper_v1 import pbo as P
        self.assertIs(R.hash_file, A.hash_file)
        self.assertIs(R.out_path, A.out_path)
        self.assertIs(R.read_json, A.read_json)
        self.assertIs(R.write_json_once, A.write_json_once)
        self.assertIs(R.write_once, A.write_once)
        self.assertIs(S.out_path, A.out_path)
        self.assertIs(S.read_json, A.read_json)
        self.assertIs(S.write_json_once, A.write_json_once)
        self.assertIs(P.write_once, A.write_once)

    def test_status_reports_changed_forecast_as_stale_input(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        forecast = json.loads((self.root / "forecast.json").read_text())
        forecast["forecast"] = 0.03
        (self.root / "forecast.json").write_text(json.dumps(forecast) + "\n", encoding="utf-8")
        value = R.status(self.root / "out")
        self.assertEqual(value["status"], "STALE_INPUT")
        self.assertIn("FORECAST_HASH_MISMATCH", value["reason"])

    def test_summary_screen_tamper_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        summary_path = self.root / "out" / "summary.json"
        summary = json.loads(summary_path.read_text())
        summary["pbo_screen"]["status"] = ("FAIL" if summary["pbo_screen"]["status"] == "PASS" else "PASS")
        summary_path.write_text(json.dumps(summary) + "\n", encoding="utf-8")
        value = R.status(self.root / "out")
        self.assertEqual(value["status"], "ARTIFACT_MISSING")
        self.assertIn("PBO_SCREEN_ARTIFACT_CHANGED", value["reason"])

    def test_summary_scope_and_status_tamper_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        summary_path = self.root / "out" / "summary.json"
        original = json.loads(summary_path.read_text())
        for field, value, reason in (("scope", "FULL_CHAIN", "SCOPE_ARTIFACT_CHANGED"),
                                     ("status", "PAUSED", "SUMMARY_STATUS_CHANGED")):
            summary = json.loads(json.dumps(original))
            summary[field] = value
            summary_path.write_text(json.dumps(summary) + "\n", encoding="utf-8")
            result = R.status(self.root / "out")
            self.assertEqual(result["status"], "ARTIFACT_MISSING")
            self.assertIn(reason, result["reason"])

    def test_summary_binding_tamper_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        summary_path = self.root / "out" / "summary.json"
        summary = json.loads(summary_path.read_text())
        summary["binding"]["hypothesis_id"] = "HYP-TAMPERED"
        summary_path.write_text(json.dumps(summary) + "\n", encoding="utf-8")
        value = R.status(self.root / "out")
        self.assertEqual(value["status"], "ARTIFACT_MISSING")
        self.assertIn("BINDING_ARTIFACT_CHANGED", value["reason"])

    def test_screen_uses_the_bound_hypothesis(self):
        second = json.loads((self.root / "crucible.json").read_text())
        second["investigation_id"] = "INV-PIPE-SECOND"
        (self.root / "crucible_second.json").write_text(json.dumps(second) + "\n", encoding="utf-8")
        stopped = json.loads((self.root / "crucible.json").read_text())
        stopped["investigation_id"] = "INV-PIPE-STOPPED"
        stopped["hypothesis"]["direction"] = "NEGATIVE"
        (self.root / "crucible_stopped.json").write_text(json.dumps(stopped) + "\n", encoding="utf-8")
        search = {
            "schema": "SEARCH_CAMPAIGN_MANIFEST_V001", "campaign_id": "SRCH-PIPE-MIXED",
            "question": "Does the screen follow the bound hypothesis?",
            "hypotheses": [
                {"id": "HYP-STOPPED", "rationale": "This one stops.", "tags": ["synthetic"],
                 "stages": [{"stage": "CRUCIBLE", "spec": "crucible_stopped.json"}]},
                {"id": "HYP-CANDIDATE", "rationale": "This one passes.", "tags": ["synthetic"],
                 "stages": [{"stage": "CRUCIBLE", "spec": "crucible_second.json"}]},
            ],
            "rules": {"max_stage_runs": 5, "stop_on_candidate": False},
        }
        (self.root / "search_mixed.json").write_text(json.dumps(search) + "\n", encoding="utf-8")
        self.manifest["search"] = "search_mixed.json"
        self.manifest["pbo"]["hypothesis_id"] = "HYP-STOPPED"
        self.manifest["forward"]["hypothesis_id"] = "HYP-STOPPED"
        self.write()
        result = R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        self.assertEqual(result["search"]["candidate_count"], 1)
        self.assertEqual(result["binding"]["hypothesis_id"], "HYP-STOPPED")
        self.assertEqual(result["pbo"]["status"], "COMPUTED")
        self.assertEqual(result["pbo_screen"]["status"], "NOT_APPLICABLE")

    def test_status_reports_missing_evidence(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "out" / "pbo.json").unlink()
        value = R.status(self.root / "out")
        self.assertEqual(value["status"], "ARTIFACT_MISSING")
        self.assertIn("PBO_ARTIFACT_MISSING", value["reason"])

    def test_changed_forecast_on_resume_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        forecast = json.loads((self.root / "forecast.json").read_text())
        forecast["forecast"] = 0.02
        (self.root / "forecast.json").write_text(json.dumps(forecast) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(C.PipelineError, "FORECAST_HASH_MISMATCH"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_forecast_swap_is_refused_before_output(self):
        forecast = json.loads((self.root / "forecast.json").read_text())
        forecast["forecast_id"] = "BTL-OTHER"
        forecast["subject"] = "A different subject"
        (self.root / "forecast.json").write_text(json.dumps(forecast) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(C.PipelineError, "FORECAST_HASH_MISMATCH"):
            R.check(self.manifest_path)
        self.assertFalse((self.root / "out").exists())

    def test_pbo_matrix_swap_is_refused_before_output(self):
        (self.root / "returns.csv").write_bytes((self.root / "returns.csv").read_bytes() + b"x")
        with self.assertRaisesRegex(C.PipelineError, "PBO_MATRIX_HASH_MISMATCH"):
            R.check(self.manifest_path)
        self.assertFalse((self.root / "out").exists())

    def test_changed_dataset_on_resume_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "data.csv").write_bytes((self.root / "data.csv").read_bytes() + b"x")
        with self.assertRaisesRegex(C.PipelineError, "DATASET_HASH_MISMATCH"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_deleted_manifest_is_refused(self):
        R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")
        (self.root / "out" / "manifest.json").unlink()
        with self.assertRaisesRegex(C.PipelineError, "MANIFEST_ARTIFACT_MISSING"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_missing_pbo_matrix_is_refused(self):
        self.manifest["pbo"]["matrix"] = "missing.csv"
        self.write()
        with self.assertRaisesRegex(C.PipelineError, "PBO_MATRIX"):
            R.run(self.manifest_path, self.root / "out", "SYNTHETIC_FIXTURE")


if __name__ == "__main__":
    unittest.main()

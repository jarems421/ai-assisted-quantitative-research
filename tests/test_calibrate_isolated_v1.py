"""Isolated calibration runner and report checks. Engineering seeds only."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.research.lab_v1 import calibration_worlds as W
from src.research.whetstone_v1 import engine_v2 as E2
from tools import calibrate_isolated as CI
from tools import calibration_report as CR


def _panel(root, world="P1", seed=101, dates=250, entities=12):
    rows, truth = W.world(world, seed, dates=dates, entities=entities)
    path = Path(root) / "panel.csv"
    sha = CI._write_panel(rows, truth["features"], path)
    return path, sha, truth


class ArmTests(unittest.TestCase):
    def test_arms_share_predictions_and_differ_only_in_declared_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            panel, sha, truth = _panel(tmp)
            specs = {arm: CI.arm_spec(arm, truth, panel, sha) for arm in CI.ARMS}
            results = {arm: E2.evaluate(specs[arm], panel) for arm in CI.ARMS}
        self.assertEqual(results["R0"]["predictions"], results["C1"]["predictions"])
        self.assertEqual(results["R0"]["predictions"], results["L1"]["predictions"])
        keys = ("fold", "train_start", "train_end", "test_start", "test_end",
                "test_dates", "parameters", "parameter_basis", "first_test_decision")
        projected = {arm: [{key: fold[key] for key in keys} for fold in result["folds"]]
                     for arm, result in results.items()}
        self.assertEqual(projected["R0"], projected["C1"])
        self.assertEqual(projected["R0"], projected["L1"])
        self.assertNotIn("baseline_selection", specs["R0"]["metrics"])
        self.assertEqual(specs["C1"]["metrics"]["baseline_selection"], "FIXED")
        self.assertEqual(specs["C1"]["metrics"]["primary_baseline"], "PERSISTENCE")
        self.assertEqual(specs["L1"]["metrics"]["ic_inference"],
                         {"method": "HAC", "lags": 1})
        self.assertEqual(specs["C1"]["metrics"]["ic_inference"],
                         {"method": "EWC", "overlap": 1})

    def test_a_short_panel_is_refused_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            panel, sha, truth = _panel(tmp, dates=120, entities=12)
            with self.assertRaisesRegex(ValueError, "CONFIRMATION_TEST_DATES_TOO_FEW"):
                CI.arm_spec("R0", truth, panel, sha)


class SeedTests(unittest.TestCase):
    def test_partitions_never_share_a_seed(self):
        seen = {}
        for partition in ("engineering", "development", "validation", "challenge"):
            values = {CI.seed_for("N0", partition, index) for index in range(50)}
            self.assertEqual(len(values), 50)
            for value in values:
                self.assertNotIn(value, seen)
            seen.update({value: partition for value in values})


class GateTests(unittest.TestCase):
    def test_a_large_dispatch_needs_a_gate_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared = CI.plan("method", "N0", "development", 1001,
                               Path(tmp) / "out.jsonl")
            with self.assertRaisesRegex(ValueError, "THROUGHPUT_GATE_REQUIRED"):
                CI.run(prepared, Path(tmp) / "out.jsonl", 1001)

    def test_engineering_diagnostics_are_capped_at_one_hundred(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared = CI.plan("method", "N0", "engineering", 101,
                               Path(tmp) / "out.jsonl")
            with self.assertRaisesRegex(ValueError, "ENGINEERING_LIMIT"):
                CI.run(prepared, Path(tmp) / "out.jsonl", 101)

    def test_a_completed_gate_report_matches_the_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            small = CI.plan("method", "N0", "engineering", 2,
                            Path(tmp) / "gate.jsonl")
            CI.run(small, Path(tmp) / "gate.jsonl", 2)
            large = CI.plan("method", "N0", "development", 1001,
                            Path(tmp) / "large.jsonl")
            self.assertTrue(CI._gate_ok(Path(tmp) / "gate.jsonl",
                                        large["gate_sha256"]))
            other = CI.plan("method", "D1", "development", 1001,
                            Path(tmp) / "other.jsonl")
            self.assertFalse(CI._gate_ok(Path(tmp) / "gate.jsonl",
                                         other["gate_sha256"]))

    def test_the_wrong_approval_count_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared = CI.plan("method", "N0", "engineering", 2,
                               Path(tmp) / "out.jsonl")
            with self.assertRaisesRegex(ValueError, "APPROVAL_REQUIRED"):
                CI.run(prepared, Path(tmp) / "out.jsonl", 1)


class RunTests(unittest.TestCase):
    def test_a_fatal_assignment_keeps_its_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared = CI.plan("method", "N0", "engineering", 2,
                               Path(tmp) / "out.jsonl")
            original = CI._method_rows
            calls = {"count": 0}

            def crash(*args, **kwargs):
                calls["count"] += 1
                if calls["count"] == 1:
                    raise RuntimeError("synthetic crash")
                return original(*args, **kwargs)

            with mock.patch.object(CI, "_method_rows", side_effect=crash):
                result = CI.run(prepared, Path(tmp) / "out.jsonl", 2)
            self.assertEqual(result["status"], "RECONCILED")
            lines = [json.loads(line) for line in
                     (Path(tmp) / "out.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(lines[0]["kind"], "PLAN")
            self.assertEqual(lines[-1]["kind"], "RECONCILIATION")
            self.assertEqual(lines[-1]["written"], 1)
            self.assertEqual(lines[-1]["fatal"], 1)
            self.assertTrue(any(row["kind"] == "FATAL_ERROR" for row in lines))
            self.assertEqual(lines[-1]["expected"],
                             lines[-1]["written"] + lines[-1]["fatal"])

    def test_a_refit_mismatch_stops_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared = CI.plan("stage", "P1", "engineering", 2,
                               Path(tmp) / "out.jsonl")
            with mock.patch.object(CI, "_refit",
                                   side_effect=CI.RefitMismatch("synthetic")):
                with self.assertRaisesRegex(CI.RefitMismatch, "REFIT_MISMATCH"):
                    CI.run(prepared, Path(tmp) / "out.jsonl", 2)
            lines = [json.loads(line) for line in
                     (Path(tmp) / "out.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertTrue(any(row["kind"] == "FATAL_ERROR" for row in lines))
            self.assertEqual(lines[-1]["kind"], "RECONCILIATION")
            self.assertEqual(lines[-1]["expected"], 2)

    def test_a_failed_gate_does_not_consume_the_challenge(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed_file = Path(tmp) / "challenge_seeds.txt"
            seed_file.write_text("\n".join(f"{index:04x}" for index in range(1001)) + "\n",
                                 encoding="utf-8")
            frozen = hashlib.sha256(seed_file.read_bytes()).hexdigest()
            prepared = CI.plan("method", "D1", "challenge", 1001,
                               Path(tmp) / "out.jsonl",
                               challenge_seed_file=seed_file,
                               validation_report_sha256="a" * 64)
            with mock.patch.object(CI, "CHALLENGE_SEED_SHA256", frozen):
                with self.assertRaisesRegex(ValueError, "THROUGHPUT_GATE_REQUIRED"):
                    CI.run(prepared, Path(tmp) / "out.jsonl", 1001)
            self.assertFalse((Path(tmp) / "CHALLENGE_OPENED.json").exists())

    def test_a_challenge_opens_once_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed_file = Path(tmp) / "challenge_seeds.txt"
            seed_file.write_text("01\n02\n03\n", encoding="utf-8")
            frozen = hashlib.sha256(seed_file.read_bytes()).hexdigest()
            first = CI.plan("method", "D1", "challenge", 1,
                            Path(tmp) / "first.jsonl",
                            challenge_seed_file=seed_file,
                            validation_report_sha256="a" * 64)
            second = CI.plan("method", "D1", "challenge", 1,
                             Path(tmp) / "second.jsonl",
                             challenge_seed_file=seed_file,
                             validation_report_sha256="a" * 64)
            with mock.patch.object(CI, "CHALLENGE_SEED_SHA256", frozen):
                CI.run(first, Path(tmp) / "first.jsonl", 1)
                with self.assertRaisesRegex(ValueError, "CHALLENGE_ALREADY_OPENED"):
                    CI.run(second, Path(tmp) / "second.jsonl", 1)


class ReportTests(unittest.TestCase):
    def test_a_method_log_reports_size_without_false_paired_zeros(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "method.jsonl"
            plan = CI.plan("method", "N0", "engineering", 5, path)
            rows = [plan]
            for index in range(5):
                rows.append({"kind": "METHOD", "arm": "EWC",
                             "assignment_id": f"N0-{index}", "world": "N0",
                             "truth": {"world": "N0", "true_ic": 0.0,
                                       "coverage": False},
                             "reject": index == 0})
            rows.append({"kind": "RECONCILIATION", "expected": 5,
                         "written": 5, "fatal": 0})
            path.write_text("\n".join(json.dumps(row) for row in rows) + "\n",
                            encoding="utf-8")
            arm = CR.report(path)["worlds"]["N0"]["EWC"]
            self.assertEqual(arm["size"]["estimate"], 0.2)
            self.assertEqual(arm["size"]["count"], 5)
            self.assertNotIn("paired_size", arm)
            self.assertNotIn("joint_size", arm)
            self.assertEqual(arm["decision"], "DIAGNOSTIC_ONLY")

    def test_a_fatal_row_and_a_band_failure_are_both_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.jsonl"
            plan = CI.plan("stage", "N0", "engineering", 101,
                           path)
            rows = [plan]
            for index in range(100):
                hit = index < 20
                rows.append({"kind": "STAGE", "arm": "R0", "assignment_id": f"A{index}",
                             "truth": {"world": "N0", "true_ic": 0.0, "coverage": True},
                             "primary_p": 0.01 if hit else 0.5,
                             "paired_p": 0.01 if hit else 0.5,
                             "joint_p": 0.01 if hit else 0.5,
                             "primary_significant": hit,
                             "ci": [-0.1, 0.1]})
            rows.append({"kind": "FATAL_ERROR", "arm": "R0", "assignment_id": "N0-A100",
                         "world": "N0", "status": "FATAL_ERROR"})
            rows.append({"kind": "RECONCILIATION", "expected": 101, "written": 100,
                         "fatal": 1})
            path.write_text("\n".join(json.dumps(row) for row in rows) + "\n",
                            encoding="utf-8")
            result = CR.report(path)
            arm = result["worlds"]["N0"]["R0"]
            self.assertEqual(arm["fatal"], 1)
            self.assertAlmostEqual(arm["size"]["estimate"], 0.2)
            self.assertEqual(arm["decision"], "DIAGNOSTIC_ONLY")
            self.assertGreater(arm["size"]["interval"][0], 0.1)


if __name__ == "__main__":
    unittest.main()

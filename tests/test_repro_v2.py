"""Reproduction V002: known schemas, resolved bindings, recovery trace (WP-19)."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import ledger as L
from src.research.lab_v1 import ops
from src.research.lab_v1 import programme as PR
from src.research.lab_v1 import repro
from src.research.spec import digest
from tests import pit_fixtures_v002 as F


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def plan_for(folder, campaign_id="C1"):
    plan = {"schema": "LAB_CAMPAIGN_PLAN_V002", "campaign_id": campaign_id,
            "dataset": {"manifest": "dataset/manifest.json", "sha256": "a" * 64},
            "experiments": [], "rules": {"max_experiments": 1}}
    write(folder / "plan.json", plan)
    return digest(plan)


class SchemaTests(unittest.TestCase):
    def test_v002_and_v003_are_known(self):
        self.assertIn("LAB_CAMPAIGN_SUMMARY_V002", repro.CAMPAIGN_SUMMARY_SCHEMAS)
        self.assertIn("LAB_CAMPAIGN_SUMMARY_V003", repro.CAMPAIGN_SUMMARY_SCHEMAS)
        self.assertTrue(repro.CAMPAIGN_SUMMARY_SCHEMAS["LAB_CAMPAIGN_SUMMARY_V003"])

    def test_an_unknown_summary_schema_is_a_failure_not_a_skip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write(root / "run" / "summary.json",
                  {"schema": "LAB_CAMPAIGN_SUMMARY_V999", "status": "COMPLETE"})
            result = repro.reproduce(root)
            self.assertEqual(result["status"], "FAILED")
            self.assertTrue(any("REPRO_UNKNOWN_SCHEMA" in item["reason"]
                                for item in result["failures"]), result)

    def test_a_v003_summary_is_recognised_and_not_skipped(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write(root / "run" / "summary.json",
                  {"schema": "LAB_CAMPAIGN_SUMMARY_V003", "campaign_id": "C1",
                   "status": "COMPLETE"})
            result = repro.reproduce(root)
            self.assertEqual(result["status"], "FAILED")
            self.assertFalse(any("REPRO_UNKNOWN_SCHEMA" in item["reason"]
                                 for item in result["failures"]), result)


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a, self.b = self.root / "a", self.root / "b"
        self.a.mkdir()
        self.b.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def summary(self, folder, result_hash, clock):
        write(folder / "summary.json",
              {"schema": "LAB_CAMPAIGN_SUMMARY_V003", "campaign_id": "C1",
               "status": "COMPLETE", "result_path": "work/r.json",
               "result_sha256": result_hash, "created_at_utc": clock})

    def test_a_changed_bound_result_is_detected(self):
        self.summary(self.a, "a" * 64, "x")
        self.summary(self.b, "b" * 64, "y")
        write(self.a / "work" / "r.json", {"value": 1, "created_at_utc": "x"})
        write(self.b / "work" / "r.json", {"value": 2, "created_at_utc": "y"})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_DIFFERENCE", result)
        row = next(item for item in result["files"] if item["path"] == "summary.json")
        self.assertEqual(row["class"], "DIFFERS")

    def test_a_clock_only_bound_result_resolves_to_the_same_content(self):
        self.summary(self.a, "a" * 64, "x")
        self.summary(self.b, "b" * 64, "y")
        write(self.a / "work" / "r.json", {"value": 1, "created_at_utc": "x"})
        write(self.b / "work" / "r.json", {"value": 1, "created_at_utc": "y"})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH", result)
        row = next(item for item in result["files"] if item["path"] == "summary.json")
        self.assertEqual(row["class"], "BINDINGS_ONLY")
        self.assertEqual(row["resolved_bindings"], 1)

    def test_a_changed_bound_dataset_is_detected(self):
        for folder, clock, bound in ((self.a, "x", "a" * 64), (self.b, "y", "b" * 64)):
            write(folder / "summary.json",
                  {"schema": "LAB_CAMPAIGN_SUMMARY_V003", "campaign_id": "C1",
                   "status": "COMPLETE", "dataset_path": "panel.csv",
                   "dataset_sha256": bound, "created_at_utc": clock})
        (self.a / "panel.csv").write_text("date,entity\n2021-01-01,E1\n", encoding="utf-8")
        (self.b / "panel.csv").write_text("date,entity\n2021-01-01,E2\n", encoding="utf-8")
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_DIFFERENCE", result)
        row = next(item for item in result["files"] if item["path"] == "summary.json")
        self.assertEqual(row["class"], "DIFFERS")

    def test_an_unresolvable_binding_is_reported(self):
        self.summary(self.a, "a" * 64, "x")
        self.summary(self.b, "b" * 64, "y")
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH", result)
        row = next(item for item in result["files"] if item["path"] == "summary.json")
        self.assertEqual(row["class"], "BINDINGS_ONLY")
        self.assertEqual(row["resolved_bindings"], 0)


class RuntimePolicyTests(unittest.TestCase):
    def test_the_whitelist_names_only_new_runtime_fields(self):
        self.assertEqual(repro.runtime_policy(("written_at", "host")),
                         ("written_at", "host"))

    def test_an_undeclared_runtime_field_is_refused(self):
        with self.assertRaisesRegex(ValueError, "REPRO_RUNTIME_FIELD"):
            repro.runtime_policy(("written_at", "wall_clock"))

    def test_a_declared_runtime_field_is_ignored_in_a_strict_comparison(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, clock in (("a", "2026-12-10"), ("b", "2026-12-11")):
                write(root / name / "result.json", {"value": 1, "written_at": clock,
                                                    "host": "h1", "pid": 1,
                                                    "elapsed_s": 1.5})
            result = repro.compare(root / "a", root / "b",
                                   runtime_keys=("written_at", "host", "pid", "elapsed_s"))
            self.assertEqual(result["status"], "SUBSTANTIVE_MATCH", result)
            self.assertEqual(result["counts"]["RUNTIME_METADATA_ONLY"], 1)

    def test_an_undeclared_field_is_not_ignored_in_a_strict_comparison(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, value in (("a", 1), ("b", 2)):
                write(root / name / "result.json", {"value": 1, "wall_clock": value})
            result = repro.compare(root / "a", root / "b", runtime_keys=("written_at",))
            self.assertEqual(result["status"], "SUBSTANTIVE_DIFFERENCE", result)


class CampaignReproductionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_v002_campaign_is_structurally_replayed(self):
        folder = self.root / "run"
        folder.mkdir()
        plan_sha = plan_for(folder)
        L.Ledger(folder / "trials.jsonl").append({
            "campaign_id": "C1", "experiment_id": "EXP-1", "family": "F1",
            "stage": "TEMPER", "configuration_id": "EXP-1/temper@1.0",
            "parameters": {}, "status": "PASS", "outcome": "PASS", "trials": 2,
            "result_sha256": None, "parent": None, "failure_class": None,
            "selection": True})
        write(folder / "summary.json", {
            "schema": "LAB_CAMPAIGN_SUMMARY_V002", "campaign_id": "C1",
            "plan_sha256": plan_sha, "status": "COMPLETE",
            "dataset": {"sha256": "a" * 64}, "experiments": [],
            "ledger": {"configurations": 2}, "confirmation": {"status": "NOT_RUN"}})
        result = repro.reproduce(self.root)
        self.assertEqual(result["status"], "REPRODUCED", result["failures"])
        self.assertEqual(result["campaigns"][0]["verification"], "STRUCTURAL_ONLY")

    def test_a_v002_summary_is_not_refused_at_the_schema_gate(self):
        folder = self.root / "run"
        folder.mkdir()
        plan_sha = plan_for(folder)
        write(folder / "summary.json", {
            "schema": "LAB_CAMPAIGN_SUMMARY_V002", "campaign_id": "C1",
            "plan_sha256": plan_sha, "status": "COMPLETE",
            "dataset": {"sha256": "a" * 64}, "experiments": [],
            "ledger": {"configurations": 2}, "confirmation": {"status": "NOT_RUN"}})
        result = C.status(folder)
        self.assertNotIn("SUMMARY_SCHEMA", result.get("reason", ""))
        self.assertNotIn("CONFIRMATION_PROCEDURE_CHANGED", result.get("reason", ""))
        self.assertNotIn("CONFIRMATION_SELECTION_CHANGED", result.get("reason", ""))

    def test_acceptance_mode_refuses_a_dataset_with_no_campaign(self):
        F.build_panel(self.root / "dataset")
        result = repro.reproduce_campaign(self.root)
        self.assertEqual(result["status"], "FAILED")
        self.assertTrue(any(item["reason"] == "NO_CAMPAIGN" for item in result["failures"]),
                        result["failures"])

    def test_an_unchanged_dataset_tree_still_reproduces_in_legacy_mode(self):
        F.build_panel(self.root / "dataset")
        self.assertEqual(repro.reproduce(self.root)["status"], "REPRODUCED")


class RecoveryTraceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def bound_run(self):
        programme = self.root / "programme"
        PR.create(programme, programme_id="P1", owner="owner",
                  question="Does the synthetic signal persist?",
                  claim_grade="EXPLORATORY")
        run = self.root / "run"
        run.mkdir()
        write(run / "plan.json", {"campaign_id": "C1", "plan_sha256": "a" * 64})
        manifest = self.root / "campaign.json"
        write(manifest, {"schema": "LAB_CAMPAIGN_MANIFEST_V002"})
        PR.register_run(programme, run_id="R1", campaign_id="C1",
                        plan_sha256="a" * 64, output_root=run,
                        manifest_path=manifest)
        return programme, run

    def test_recover_writes_abandoned_once(self):
        programme, run = self.bound_run()
        before = len(PR.load(programme)["rows"])
        first = ops.recover(run, programme_root=programme, reason="TEST_RECOVERY")
        self.assertEqual(first["programme"]["status"], "ABANDONED", first)
        self.assertEqual(PR.load(programme)["runs"]["R1"]["status"], "ABANDONED")
        after = len(PR.load(programme)["rows"])
        self.assertEqual(after, before + 1)
        second = ops.recover(run, programme_root=programme, reason="TEST_RECOVERY")
        self.assertEqual(second["programme"]["status"], "ALREADY_ABANDONED")
        self.assertEqual(len(PR.load(programme)["rows"]), after)

    def test_recovery_without_a_programme_writes_nothing(self):
        run = self.root / "run"
        write(run / "plan.json", {"campaign_id": "C1", "plan_sha256": "a" * 64})
        before = sorted(path.name for path in run.iterdir())
        result = ops.recover(run)
        self.assertNotIn("programme", result)
        self.assertEqual(sorted(path.name for path in run.iterdir()), before)

    def test_recovery_with_an_unknown_programme_is_refused(self):
        run = self.root / "run"
        write(run / "plan.json", {"campaign_id": "C1", "plan_sha256": "a" * 64})
        result = ops.recover(run, programme_root=self.root / "absent")
        self.assertEqual(result["status"], "RECOVERY_REFUSED")
        self.assertIn("PROGRAMME_UNKNOWN", result["refused"])


class CleanCheckoutHelperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        spec = importlib.util.spec_from_file_location(
            "clean_checkout_acceptance",
            Path(__file__).resolve().parents[1] / "tools" / "clean_checkout_acceptance.py")
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def tearDown(self):
        self.tmp.cleanup()

    def fake(self, name, value):
        folder = self.root / name
        write(folder / "plan.json", {"campaign_id": "C1",
                                      "dataset": {"manifest": "dataset/manifest.json",
                                                  "sha256": "a" * 64}})
        write(folder / "dataset" / "manifest.json", {"schema": "LAB_DATASET_V002",
                                                        "sha256": "a" * 64})
        write(folder / "summary.json", {"schema": "LAB_CAMPAIGN_SUMMARY_V003",
                                        "campaign_id": "C1", "status": "COMPLETE",
                                        "result_path": "work/r.json"})
        write(folder / "work" / "r.json", {"value": value, "created_at_utc": name})
        return folder

    def test_identical_outputs_match_without_full_verification(self):
        left, right = self.fake("a", 1), self.fake("b", 1)
        result = self.module.compare_outputs(left, right, verify=False)
        self.assertEqual(result["status"], "MATCH", result)

    def test_a_changed_result_is_a_difference(self):
        left, right = self.fake("a", 1), self.fake("b", 2)
        result = self.module.compare_outputs(left, right, verify=False)
        self.assertEqual(result["status"], "DIFFERS", result)
        self.assertIn("work/r.json", result["differing"])


if __name__ == "__main__":
    unittest.main()

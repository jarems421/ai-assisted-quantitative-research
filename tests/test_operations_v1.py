"""Operations: index, locks, recovery and resources. No action changes a run."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src.research.artifact_v1 import write_once
from src.research.lab_v1 import ops


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def complete(root, name="run", plan=False):
    folder = Path(root) / name
    if plan:
        write(folder / "plan.json", {"plan_sha256": "a" * 64})
    write(folder / "summary.json", {"schema": "LAB_CAMPAIGN_SUMMARY_V002", "status": "COMPLETE",
                                    "campaign_id": name, "plan_sha256": "a" * 64,
                                    "confirmation": "CONFIRMED", "experiments": []})
    return folder


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_states_are_distinguished(self):
        complete(self.root, "complete")
        interrupted = self.root / "interrupted"
        write(interrupted / "plan.json", {"plan_sha256": "b" * 64})
        (self.root / "empty").mkdir()
        locked = self.root / "locked"
        locked.mkdir()
        (locked / "writer.lock").write_text("x", encoding="utf-8")
        broken = self.root / "broken"
        broken.mkdir()
        (broken / "summary.json").write_text("{not json", encoding="utf-8")
        result = ops.index(self.root)
        rows = {row["run"]: row for row in result["rows"]}
        self.assertEqual(rows["complete"]["state"], "COMPLETE")
        self.assertEqual(rows["complete"]["kind"], "LAB")
        self.assertEqual(rows["interrupted"]["state"], "INTERRUPTED")
        self.assertEqual(rows["locked"]["state"], "LOCKED")
        self.assertEqual(rows["broken"]["state"], "UNREADABLE")
        # A data folder is not a run and must not appear as an interrupted one.
        self.assertNotIn("empty", rows)
        self.assertEqual(result["runs"], 4)

    def test_the_index_never_raises_on_a_broken_run(self):
        broken = self.root / "broken"
        broken.mkdir()
        (broken / "summary.json").write_text("[]", encoding="utf-8")
        (self.root / "data-folder").mkdir()
        result = ops.index(self.root)
        self.assertEqual(result["status"], "INDEXED")
        self.assertEqual(result["runs"], 1)

    def test_a_hundred_runs_are_indexed_in_one_pass(self):
        for index in range(100):
            folder = self.root / f"run-{index:03d}"
            folder.mkdir()
            write(folder / "summary.json", {"schema": "LAB_CAMPAIGN_SUMMARY_V002",
                                            "status": "COMPLETE",
                                            "campaign_id": f"C{index}",
                                            "plan_sha256": "%064x" % index})
        result = ops.index(self.root)
        self.assertEqual(result["runs"], 100)
        self.assertEqual(result["states"], {"COMPLETE": 100})
        self.assertEqual(result["authorises"], [])

    def test_the_index_counts_bytes_and_can_filter_by_kind(self):
        complete(self.root, "lab")
        pipeline = self.root / "pipeline"
        write(pipeline / "summary.json", {"schema": "RESEARCH_PIPELINE_SUMMARY_V001",
                                          "status": "COMPLETE"})
        everything = ops.index(self.root)
        self.assertEqual(everything["runs"], 2)
        self.assertGreater(everything["bytes"], 0)
        self.assertEqual([row["run"] for row in ops.index(self.root, "PIPELINE")["rows"]],
                         ["pipeline"])


class LockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_lock_is_reported_and_kept(self):
        folder = self.root / "run"
        folder.mkdir()
        lock = folder / "writer.lock"
        lock.write_text("held", encoding="utf-8")
        result = ops.locks(self.root)
        self.assertEqual(result["locks"], 1)
        self.assertEqual(result["rows"][0]["advice"], "RECONCILE_BY_HAND")
        self.assertTrue(lock.is_file())

    def test_recovery_refuses_a_locked_run_and_keeps_the_lock(self):
        folder = self.root / "run"
        folder.mkdir()
        (folder / "dispatch.lock").write_text("held", encoding="utf-8")
        write(folder / "plan.json", {"plan_sha256": "a" * 64})
        result = ops.recover(folder)
        self.assertEqual(result["status"], "RECOVERY_REFUSED")
        self.assertIn("LOCK_REQUIRES_HAND_RECONCILIATION", result["refused"])
        self.assertIn("RESUME_IN_PLACE_FORBIDDEN", result["refused"])
        self.assertTrue((folder / "dispatch.lock").is_file())
        self.assertEqual(result["authorises"], [])


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self, folder):
        return {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(folder.iterdir()) if path.is_file()}

    def test_a_complete_run_is_complete(self):
        folder = complete(self.root)
        result = ops.recover(folder)
        self.assertEqual(result["status"], "COMPLETE")
        self.assertIn("status", result["safe_actions"])

    def test_a_changed_bound_artifact_is_not_certified(self):
        folder = complete(self.root, plan=True)
        row = ops.describe(folder)
        self.assertEqual(row["state"], "ARTIFACT_CHANGED")
        self.assertFalse(row["verified"])
        self.assertTrue(row.get("reason"))
        result = ops.recover(folder)
        self.assertEqual(result["status"], "RECOVERY_REFUSED")
        self.assertIn("ARTIFACT_CHANGED", result["refused"])
        self.assertFalse(result["verified"])

    def test_a_complete_run_with_a_missing_artifact_is_refused(self):
        folder = complete(self.root)
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        summary["experiments"] = [{"id": "EXP-A",
                                   "stages": {"temper": {"result_path": "work/EXP-A/temper/result.json"}}}]
        write(folder / "summary.json", summary)
        result = ops.recover(folder)
        self.assertEqual(result["status"], "RECOVERY_REFUSED")
        self.assertIn("ARTIFACT_MISSING:EXP-A:temper", result["refused"])

    def test_an_interrupted_run_is_not_resumed_in_place(self):
        folder = self.root / "run"
        write(folder / "plan.json", {"plan_sha256": "a" * 64})
        result = ops.recover(folder)
        self.assertEqual(result["status"], "RECOVERY_REFUSED")
        self.assertIn("RESUME_IN_PLACE_FORBIDDEN", result["refused"])
        self.assertEqual(result["safe_actions"],
                         ["RUN_INTO_NEW_OUTPUT_DIR_WITH_THE_SAME_PLAN"])

    def test_a_crash_rehearsal_changes_nothing_and_create_once_still_refuses(self):
        folder = self.root / "run"
        write(folder / "plan.json", {"plan_sha256": "a" * 64})
        ledger = folder / "trials.jsonl"
        ledger.write_text('{"record": {"status": "PASS"}}\n', encoding="utf-8")
        (folder / "writer.lock").write_text("held", encoding="utf-8")
        before = self.snapshot(folder)
        first = ops.recover(folder)
        second = ops.recover(folder)
        self.assertEqual(first, second)
        self.assertEqual(self.snapshot(folder), before)
        self.assertEqual(first["state"], "LOCKED")
        # The append that the lock guards may already be committed, so a second
        # write of different bytes must refuse. Identical bytes are a no-op.
        write_once(ledger, ledger.read_bytes())
        with self.assertRaisesRegex(ValueError, "FILE_EXISTS"):
            write_once(ledger, b'{"record": {"status": "FAIL"}}\n')

    def test_an_empty_run_has_nothing_to_recover(self):
        folder = self.root / "empty"
        folder.mkdir()
        result = ops.recover(folder)
        self.assertEqual(result["status"], "RECOVERY_REFUSED")
        self.assertIn("NOTHING_TO_RECOVER", result["refused"])

    def test_a_missing_run_is_refused(self):
        with self.assertRaisesRegex(ValueError, "RECOVER_RUN_MISSING"):
            ops.recover(self.root / "absent")


class ResourceAndDiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_resources_report_bytes_and_recorded_durations(self):
        complete(self.root, "lab")
        summary = self.root / "lab" / "summary.json"
        value = json.loads(summary.read_text(encoding="utf-8"))
        value["wall_seconds"] = 12.5
        write(summary, value)
        result = ops.resources(self.root)
        self.assertEqual(result["status"], "MEASURED")
        self.assertEqual(result["runs"], 1)
        self.assertGreater(result["bytes"], 0)
        self.assertEqual(result["durations"], [{"run": "lab", "seconds": 12.5}])
        self.assertEqual(result["authorises"], [])

    def test_a_known_refusal_gets_one_next_action(self):
        result = ops.diagnose("OUTPUT_EXISTS:manifest.json")
        self.assertEqual(result["status"], "DIAGNOSED")
        self.assertEqual(result["code"], "OUTPUT_EXISTS")
        self.assertTrue(result["next_action"])

    def test_an_unknown_refusal_is_not_guessed(self):
        result = ops.diagnose("SOMETHING_NEW: detail")
        self.assertEqual(result["status"], "UNKNOWN_CODE")


if __name__ == "__main__":
    unittest.main()

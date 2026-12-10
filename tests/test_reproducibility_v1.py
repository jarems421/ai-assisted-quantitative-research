"""Reproducibility: separate a wall clock from a substantive result."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import repro
from tests import pit_fixtures_v002 as F


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = Path(self.tmp.name) / "a"
        self.b = Path(self.tmp.name) / "b"
        self.a.mkdir()
        self.b.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_identical_bytes(self):
        write(self.a / "result.json", {"value": 1})
        write(self.b / "result.json", {"value": 1})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH")
        self.assertEqual(result["counts"]["IDENTICAL"], 1)

    def test_a_clock_only_is_runtime_metadata(self):
        write(self.a / "result.json", {"value": 1, "created_at_utc": "2026-12-10T00:00:00"})
        write(self.b / "result.json", {"value": 1, "created_at_utc": "2026-12-11T11:11:11"})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH")
        self.assertEqual(result["counts"]["RUNTIME_METADATA_ONLY"], 1)

    def test_a_binding_to_a_clock_bearing_result_is_bindings_only(self):
        write(self.a / "summary.json", {"stages": {"temper": {"result_sha256": "a" * 64}},
                                        "status": "COMPLETE",
                                        "created_at_utc": "2026-12-10T00:00:00"})
        write(self.b / "summary.json", {"stages": {"temper": {"result_sha256": "b" * 64}},
                                        "status": "COMPLETE",
                                        "created_at_utc": "2026-12-11T00:00:00"})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH")
        self.assertEqual(result["counts"]["BINDINGS_ONLY"], 1)

    def test_a_changed_value_is_refused(self):
        write(self.a / "result.json", {"value": 1, "created_at_utc": "x"})
        write(self.b / "result.json", {"value": 2, "created_at_utc": "x"})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_DIFFERENCE")
        self.assertEqual(result["differing"], ["result.json"])
        self.assertEqual(result["counts"]["DIFFERS"], 1)

    def test_a_bindings_only_file_reports_what_survived(self):
        write(self.a / "summary.json", {"campaign_id": "C1", "created_at_utc": "x",
                                         "result_sha256": "a" * 64})
        write(self.b / "summary.json", {"campaign_id": "C1", "created_at_utc": "y",
                                         "result_sha256": "b" * 64})
        left = repro.scan(self.a)
        self.assertEqual(left["files"]["summary.json"]["substantive_fields"], 1)
        self.assertEqual(repro.compare(left, repro.scan(self.b))["counts"]["BINDINGS_ONLY"], 1)

    def test_a_different_checkout_location_is_not_a_difference(self):
        for root, name in ((self.a, "a"), (self.b, "b")):
            write(root / "plan.json", {"dataset": {"path": str(root / "panel.csv")},
                                        "created_at_utc": name})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH", result["differing"])
        self.assertEqual(result["counts"]["RUNTIME_METADATA_ONLY"], 1)

    def test_a_file_on_one_side_is_reported(self):
        write(self.a / "result.json", {"value": 1})
        write(self.b / "result.json", {"value": 1})
        write(self.b / "extra.json", {"value": 2})
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["status"], "SUBSTANTIVE_DIFFERENCE")
        self.assertEqual(result["counts"]["ONLY_RIGHT"], 1)

    def test_a_ledger_line_change_is_refused(self):
        ledger_a = {"record": {"status": "PASS"}, "hash": "1" * 64}
        ledger_b = {"record": {"status": "FAIL"}, "hash": "1" * 64}
        (self.a / "trials.jsonl").write_text(json.dumps(ledger_a) + "\n", encoding="utf-8")
        (self.b / "trials.jsonl").write_text(json.dumps(ledger_b) + "\n", encoding="utf-8")
        self.assertEqual(repro.compare(self.a, self.b)["counts"]["DIFFERS"], 1)

    def test_a_file_with_no_substantive_content_is_not_certified(self):
        left = {"record": {"hash": "1" * 64}, "at": "2026-12-10T00:00:00"}
        right = {"record": {"hash": "2" * 64}, "at": "2026-12-11T00:00:00"}
        (self.a / "only-digests.jsonl").write_text(json.dumps(left) + "\n", encoding="utf-8")
        (self.b / "only-digests.jsonl").write_text(json.dumps(right) + "\n", encoding="utf-8")
        result = repro.compare(self.a, self.b)
        self.assertEqual(result["counts"]["DIFFERS"], 1, result)
        self.assertEqual(result["status"], "SUBSTANTIVE_DIFFERENCE")

    def test_an_empty_tree_is_refused(self):
        with self.assertRaisesRegex(ValueError, "REPRO_EMPTY_TREE"):
            repro.scan(self.a)

    def test_a_comparison_never_authorises(self):
        write(self.a / "result.json", {"value": 1})
        write(self.b / "result.json", {"value": 1})
        self.assertEqual(repro.compare(self.a, self.b)["authorises"], [])


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_record_round_trip_matches_an_unchanged_tree(self):
        write(self.root / "tree" / "result.json", {"value": 1, "created_at_utc": "x"})
        record = self.root / "repro.json"
        repro.record(self.root / "tree", record)
        result = repro.verify_record(self.root / "tree", record)
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH")
        self.assertEqual(result["authorises"], [])

    def test_a_changed_tree_against_a_record_is_refused(self):
        write(self.root / "tree" / "result.json", {"value": 1})
        record = self.root / "repro.json"
        repro.record(self.root / "tree", record)
        write(self.root / "tree" / "result.json", {"value": 2})
        self.assertEqual(repro.verify_record(self.root / "tree", record)["status"],
                         "SUBSTANTIVE_DIFFERENCE")

    def test_a_record_is_written_once(self):
        write(self.root / "tree" / "result.json", {"value": 1})
        record = self.root / "repro.json"
        repro.record(self.root / "tree", record)
        # An identical rewrite is a no-op; a changed tree cannot replace the record.
        repro.record(self.root / "tree", record)
        write(self.root / "tree" / "result.json", {"value": 2})
        with self.assertRaisesRegex(ValueError, "FILE_EXISTS"):
            repro.record(self.root / "tree", record)


class DatasetReproductionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_two_independent_builds_agree_on_every_substantive_file(self):
        first, _ = F.build_panel(self.root / "a")
        second, _ = F.build_panel(self.root / "b")
        self.assertEqual(first["sha256"], second["sha256"])
        result = repro.compare(self.root / "a" / "panel" / "out",
                               self.root / "b" / "panel" / "out")
        self.assertEqual(result["status"], "SUBSTANTIVE_MATCH", result["differing"])
        # The panel and the quality report are byte-identical, not only equivalent.
        self.assertEqual(result["files"][0]["class"], "IDENTICAL")
        counts = result["counts"]
        self.assertEqual(counts["IDENTICAL"], 6)
        self.assertEqual(counts["RUNTIME_METADATA_ONLY"], 1)

    def test_the_manifest_differs_only_in_its_clock(self):
        F.build_panel(self.root / "a")
        F.build_panel(self.root / "b")
        left = json.loads((self.root / "a/panel/out/manifest.json").read_text(encoding="utf-8"))
        right = json.loads((self.root / "b/panel/out/manifest.json").read_text(encoding="utf-8"))
        self.assertNotEqual(left.pop("created_at_utc"), right.pop("created_at_utc"))
        self.assertEqual(left, right)

    def test_a_verified_tree_is_reproduced(self):
        F.build_panel(self.root / "a")
        result = repro.reproduce(self.root / "a")
        self.assertEqual(result["status"], "REPRODUCED", result["failures"])
        self.assertEqual(len(result["datasets"]), 1)
        self.assertEqual(result["authorises"], [])

    def test_a_tampered_panel_fails_reproduction(self):
        F.build_panel(self.root / "a")
        panel = self.root / "a/panel/out/panel.csv"
        before = panel.read_bytes()
        rows = panel.read_text(encoding="utf-8").splitlines()
        header, first = rows[0].split(","), rows[1].split(",")
        # Change the price field itself. A formatted literal can be absent
        # from the fixture, and a text-mode rewrite changes bytes on Windows
        # and not on Linux, so either would pass for the wrong reason.
        column = header.index("price")
        first[column] = str(int(first[column]) + 1)
        rows[1] = ",".join(first)
        panel.write_bytes(("\n".join(rows) + "\n").encode("utf-8"))
        self.assertNotEqual(panel.read_bytes(), before, "the tamper changed nothing")
        result = repro.reproduce(self.root / "a")
        self.assertEqual(result["status"], "FAILED", result["failures"])
        self.assertTrue(result["failures"])


    def test_a_tree_with_nothing_to_verify_is_refused(self):
        (self.root / "empty").mkdir()
        with self.assertRaisesRegex(ValueError, "REPRO_NOTHING_TO_VERIFY"):
            repro.reproduce(self.root / "empty")


if __name__ == "__main__":
    unittest.main()

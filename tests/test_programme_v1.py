"""WP-01 and Phase Zero 4.2/4.3: programme, exposure and verified resume."""
from __future__ import annotations

import ast
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import programme as PR
from src.research.lab_v1.__main__ import demo


class ProgrammeTests(unittest.TestCase):
    def test_spending_counts_incomplete_runs_and_refuses_missing_receipts(self):
        from src.research.lab_v1.driver import _prior_attempts
        home = self.home("spending")
        observed, sha = self.observation(home)
        self.register(home, "R-1", "a" * 64, observed, sha)
        self.register(home, "R-2", "b" * 64)
        manifest = {"programme": {"_root": home / "programme"}, "campaign_id": "R-2"}
        self.assertEqual(_prior_attempts(manifest), (2, 3))
        PR.access_confirmation(home / "programme", "R-1", observed)
        PR.record_confirmation(home / "programme", "R-1", "REJECTED")
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_UNREADABLE"):
            _prior_attempts(manifest)

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.demo = Path(cls.tmp.name) / "demo"
        demo(cls.demo, experiments=3, incremental=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def home(self, name, *, campaign_id="PRG-RUN-001", experiments=None,
             authority=None, programme_id="PROG-TEST-001"):
        target = Path(self.tmp.name) / name
        target.mkdir()
        for folder in ("specs", "selection", "confirmation"):
            shutil.copytree(self.demo / folder, target / folder)
        campaign = json.loads((self.demo / "campaign.json").read_text(encoding="utf-8"))
        campaign["campaign_id"] = campaign_id
        if experiments is not None:
            campaign["experiments"] = [row for row in campaign["experiments"]
                                       if row["id"] in experiments]
        campaign["rules"]["max_experiments"] = len(campaign["experiments"])
        campaign["rules"]["max_stage_runs"] = 40
        campaign["rules"].pop("battle", None)
        campaign["programme"] = {"root": "programme", "programme_id": programme_id}
        PR.create(target / "programme", programme_id=programme_id, owner="TEST",
                  question="Is the programme registry durable?",
                  claim_grade="EXPLORATORY",
                  datasets=[{"sha256": campaign["dataset"]["sha256"],
                             "fixture": "SYNTHETIC",
                             "licence_ref": "SYNTHETIC_ONLY"}],
                  adaptation_authority=authority)
        (target / "campaign.json").write_text(
            json.dumps(campaign, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return target

    def observation(self, home):
        conf = json.loads((home / "confirmation" / "manifest.json").read_text(encoding="utf-8"))
        panel = home / "confirmation" / conf["panel"]
        value = PR.observation(panel, conf["sha256"],
                               {"date": "date", "entity": "entity"})
        return value, conf["sha256"]

    def register(self, home, run_id, plan, observation=None, dataset_sha=None):
        return PR.register_run(
            home / "programme", run_id=run_id, campaign_id=run_id,
            plan_sha256=plan, output_root=str((home / f"run-{run_id}").resolve()),
            manifest_path=str((home / "campaign.json").resolve()),
            confirmation_dataset_sha256=dataset_sha,
            confirmation_observation=observation, trials=3)

    def test_plan_reuse_is_refused(self):
        home = self.home("plan")
        plan = C.check(home / "campaign.json")["plan_sha256"]
        self.register(home, "R-1", plan)
        with self.assertRaisesRegex(LabError, "PROGRAMME_PLAN_REUSED"):
            self.register(home, "R-2", plan)

    def test_confirmation_copy_is_the_same_panel(self):
        home = self.home("copy")
        observed, dataset_sha = self.observation(home)
        conf = json.loads((home / "confirmation" / "manifest.json").read_text(encoding="utf-8"))
        panel = home / "confirmation" / conf["panel"]
        lines = panel.read_text(encoding="utf-8").splitlines()
        copy = home / "confirmation" / "renamed-and-shuffled.csv"
        copy.write_text("\n".join([lines[0] + ",irrelevant"] + list(reversed(lines[1:]))) + "\n",
                        encoding="utf-8")
        changed = PR.observation(copy, dataset_sha, {"date": "date", "entity": "entity"})
        self.assertGreaterEqual(PR.overlap(observed, changed)["containment"], 0.999)
        self.register(home, "R-1", "a" * 64, observed, dataset_sha)
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_REUSED"):
            self.register(home, "R-2", "b" * 64, changed, dataset_sha)

    def test_two_exact_panels_sharing_a_dataset_hash_are_measured(self):
        home = self.home("exact-identity")
        observed, dataset_sha = self.observation(home)
        conf = json.loads((home / "confirmation" / "manifest.json").read_text(
            encoding="utf-8"))
        panel = home / "confirmation" / conf["panel"]
        lines = panel.read_text(encoding="utf-8").splitlines()
        changed = home / "confirmation" / "different-keys.csv"
        changed.write_text("\n".join([lines[0]] + lines[1:-1]
                                     + ["2099-01-01,OTHER"]) + "\n",
                           encoding="utf-8")
        other = PR.observation(changed, dataset_sha,
                               {"date": "date", "entity": "entity"})
        found = PR.overlap(observed, other)
        self.assertEqual(found["basis"], "KEYS")
        self.assertLess(found["containment_upper"], 1.0)
        self.register(home, "R-1", "a" * 64, observed, dataset_sha)
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_UNRESOLVED_IDENTITY"):
            PR.access_confirmation(home / "programme", "R-1", other)

    def test_disjoint_panel_is_not_an_overlap(self):
        home = self.home("disjoint")
        observed, dataset_sha = self.observation(home)
        selection = json.loads(
            (home / "selection" / "manifest.json").read_text(encoding="utf-8"))
        other = PR.observation(home / "selection" / selection["panel"], "c" * 64,
                               {"date": "date", "entity": "entity"})
        self.assertLess(PR.overlap(observed, other)["containment"], 0.9)
        self.register(home, "R-1", "a" * 64, observed, dataset_sha)
        self.register(home, "R-2", "b" * 64, other, "c" * 64)

    def _large_panel(self, home, name, *, days, entities, prefix, sha):
        path = home / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write("date,entity\n")
            for day in range(days):
                for number in range(entities):
                    handle.write(f"2021-{1 + day // 28:02d}-{1 + day % 28:02d},{prefix}{number:05d}\n")
        return PR.observation(path, sha, {"date": "date", "entity": "entity"})

    def test_large_panels_are_adjudicated_exactly_or_fail_closed(self):
        home = self.home("large-overlap")
        # 250 x 201 = 50,250 keys, above the exact-key cap.
        left = self._large_panel(home, "large-a", days=250, entities=201, prefix="A",
                                 sha="a" * 64)
        right = self._large_panel(home, "large-b", days=250, entities=201, prefix="B",
                                  sha="b" * 64)
        self.assertIsNone(left["keys"])
        self.assertEqual(left["keys_status"], "SKETCH_ONLY")
        same_span = PR.overlap(left, right)
        self.assertEqual(same_span["containment"], 1.0)
        self.assertFalse(same_span["resolved"])
        self.assertEqual(same_span["basis"], "SIGNATURE_UNCERTAIN")
        later = self._large_panel(home, "large-c", days=250, entities=201, prefix="C",
                                  sha="c" * 64)
        # A disjoint date range still proves zero containment.
        later = {**later, "start": "2022-01-01", "end": "2022-12-31"}
        disjoint = PR.overlap(left, later)
        self.assertEqual(disjoint["containment"], 0.0)
        self.assertTrue(disjoint["resolved"])

    def test_a_large_panel_cannot_certify_containment(self):
        home = self.home("large-subset")
        large = self._large_panel(home, "large-d", days=250, entities=201, prefix="D",
                                  sha="d" * 64)
        path = home / "exact-subset.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write("date,entity\n")
            for day in range(250):
                for number in range(200):
                    handle.write(f"2021-{1 + day // 28:02d}-{1 + day % 28:02d},D{number:05d}\n")
        small = PR.observation(path, "e" * 64, {"date": "date", "entity": "entity"})
        found = PR.overlap(small, large)
        self.assertEqual(found["containment"], 1.0)
        self.assertEqual(found["containment_upper"], 1.0)
        self.assertEqual(found["containment_lower"], 0.0)
        self.assertFalse(found["resolved"])
        self.assertEqual(found["basis"], "SIGNATURE_UPPER_BOUND")

    def test_access_refuses_an_unresolved_different_large_panel(self):
        home = self.home("large-access")
        dataset_sha = json.loads((home / "campaign.json").read_text(
            encoding="utf-8"))["dataset"]["sha256"]
        left = self._large_panel(home, "access-a", days=250, entities=201,
                                 prefix="A", sha=dataset_sha)
        right = self._large_panel(home, "access-b", days=250, entities=201,
                                  prefix="B", sha=dataset_sha)
        self.assertFalse(PR.overlap(left, right)["resolved"])
        self.register(home, "R-1", "a" * 64, left, dataset_sha)
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_UNRESOLVED_IDENTITY"):
            PR.access_confirmation(home / "programme", "R-1", right)
        PR.access_confirmation(home / "programme", "R-1", left)

    @staticmethod
    def _present(signature):
        """A fast membership check against a hex Bloom signature."""
        raw, bits = bytes.fromhex(signature), 16384

        def found(key):
            value = int(hashlib.sha256(key.encode()).hexdigest()[:16], 16)
            return all(raw[((value >> shift) % bits) // 8]
                       & (1 << (((value >> shift) % bits) % 8))
                       for shift in (0, 7, 13))
        return found

    def test_one_excluded_key_cannot_clear_a_contained_panel(self):
        keys = [f"panel-key-{index:05d}" for index in range(50001)]
        signature = PR._signature(keys)
        present = self._present(signature)
        excluded = next(f"new-key-{index}" for index in range(1000000)
                        if not present(f"new-key-{index}"))
        extra = [excluded] + [f"other-key-{index}" for index in range(4999)]
        exact = {"keys": keys[:45000] + extra, "start": "2021-01-01",
                 "end": "2021-12-31"}
        sketch = {"keys": None, "signature": signature, "start": "2021-01-01",
                  "end": "2021-12-31"}
        found = PR.overlap(exact, sketch)
        self.assertGreaterEqual(found["missing_keys"], 1)
        self.assertGreaterEqual(found["containment_upper"], PR.OVERLAP)
        self.assertFalse(PR.proven_disjoint(found))
        self.assertFalse(PR.may_reuse(found))

    def test_sketch_upper_bound_is_sound(self):
        import random
        for index in range(200):
            rng = random.Random(index)
            sketch_keys = [f"s{index}-{number}" for number in range(3000)]
            signature = PR._signature(sketch_keys)
            size = rng.randint(200, 3000)
            inside = rng.randint(0, size)
            sample = rng.sample(sketch_keys, inside)
            sample += [f"o{index}-{number}" for number in range(size - inside)]
            rng.shuffle(sample)
            exact = {"keys": sample, "start": "2021-01-01", "end": "2021-12-31"}
            sketch = {"keys": None, "signature": signature,
                      "start": "2021-01-01", "end": "2021-12-31"}
            found = PR.overlap(exact, sketch)
            true = inside / size
            self.assertLessEqual(true, found["containment_upper"] + 1e-12)

    def test_all_excluded_keys_prove_disjoint(self):
        sketch_keys = [f"sk-{index}" for index in range(2000)]
        signature = PR._signature(sketch_keys)
        present = self._present(signature)
        absent, candidate = [], 0
        while len(absent) < 50:
            key = f"absent-{candidate}"
            if not present(key):
                absent.append(key)
            candidate += 1
        exact = {"keys": absent, "start": "2021-01-01", "end": "2021-12-31"}
        sketch = {"keys": None, "signature": signature,
                  "start": "2021-01-01", "end": "2021-12-31"}
        found = PR.overlap(exact, sketch)
        self.assertEqual(found["containment_upper"], 0.0)
        self.assertEqual(found["containment_lower"], 0.0)
        self.assertTrue(found["resolved"])
        self.assertTrue(PR.proven_disjoint(found))

    def test_reuse_boundary_is_the_sound_upper_bound(self):
        sketch_keys = [f"bound-{index}" for index in range(20000)]
        signature = PR._signature(sketch_keys)
        present = self._present(signature)
        absent, candidate = [], 0
        while len(absent) < 1100:
            key = f"outside-{candidate}"
            if not present(key):
                absent.append(key)
            candidate += 1

        def found_for(count):
            keys = sketch_keys[:10000 - count] + absent[:count]
            exact = {"keys": keys, "start": "2021-01-01", "end": "2021-12-31"}
            sketch = {"keys": None, "signature": signature,
                      "start": "2021-01-01", "end": "2021-12-31"}
            return PR.overlap(exact, sketch)

        below = found_for(1100)
        self.assertAlmostEqual(below["containment_upper"], 0.89, places=12)
        self.assertTrue(PR.may_reuse(below))
        above = found_for(900)
        self.assertAlmostEqual(above["containment_upper"], 0.91, places=12)
        self.assertFalse(PR.may_reuse(above))

    def test_ninety_percent_contained_panels_are_never_cleared(self):
        import random
        sketch_keys = [f"probe-{index}" for index in range(20000)]
        signature = PR._signature(sketch_keys)
        present = self._present(signature)
        absent, candidate = [], 0
        while len(absent) < 1000:
            key = f"extra-probe-{candidate}"
            if not present(key):
                absent.append(key)
            candidate += 1
        sketch = {"keys": None, "signature": signature,
                  "start": "2021-01-01", "end": "2021-12-31"}
        cleared = 0
        for index in range(200):
            rng = random.Random(index)
            keys = rng.sample(sketch_keys, 9000) + list(absent)
            exact = {"keys": keys, "start": "2021-01-01", "end": "2021-12-31"}
            found = PR.overlap(exact, sketch)
            cleared += int(PR.may_reuse(found))
        self.assertEqual(cleared, 0)

    def test_date_gap_shorter_than_the_horizon_does_not_prove_separation(self):
        left = {"start": "2021-01-01", "end": "2021-01-10"}
        right = {"start": "2021-01-12", "end": "2021-01-20"}
        short = PR.overlap(left, right, horizon_days=5)
        self.assertEqual(short["containment_upper"], 1.0)
        self.assertFalse(short["resolved"])
        long_enough = PR.overlap(left, right, horizon_days=1)
        self.assertEqual(long_enough["containment_upper"], 0.0)
        self.assertTrue(long_enough["resolved"])

    def test_no_code_reads_the_containment_alias(self):
        root = Path(__file__).resolve().parents[1]
        bad = []
        for path in list((root / "src").rglob("*.py")) + list((root / "tools").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
                        and node.slice.value == "containment"):
                    bad.append(f"{path.relative_to(root)}:{node.lineno}")
        self.assertEqual(bad, [], "read containment_lower or containment_upper instead")

    def test_exact_keys_decide_before_a_date_shortcut(self):
        key = "2021-01-05|E1"
        left = {"keys": [key], "start": "2021-01-05", "end": "2021-01-05"}
        right = {"keys": [key], "start": "2021-01-05T09:00:00",
                 "end": "2021-01-05T17:00:00"}
        found = PR.overlap(left, right)
        self.assertEqual(found["containment"], 1.0)
        self.assertEqual(found["basis"], "KEYS")
        self.assertTrue(found["resolved"])

    def test_consumption_survives_a_rejection(self):
        home = self.home("rejected")
        observed, dataset_sha = self.observation(home)
        self.register(home, "R-1", "a" * 64, observed, dataset_sha)
        PR.access_confirmation(home / "programme", "R-1", observed)
        PR.record_confirmation(home / "programme", "R-1", "REJECTED")
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_REUSED"):
            self.register(home, "R-2", "b" * 64, observed, dataset_sha)

    def test_released_reservation_allows_one_new_attempt(self):
        home = self.home("released")
        observed, dataset_sha = self.observation(home)
        self.register(home, "R-A", "a" * 64, observed, dataset_sha)
        PR.abandon(home / "programme", "R-A", "stopped before any outcome was read")
        self.register(home, "R-B", "b" * 64, observed, dataset_sha)
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_REUSED"):
            self.register(home, "R-C", "c" * 64, observed, dataset_sha)

    def test_second_confirmation_record_is_refused(self):
        home = self.home("twice")
        observed, dataset_sha = self.observation(home)
        self.register(home, "R-1", "a" * 64, observed, dataset_sha)
        PR.access_confirmation(home / "programme", "R-1", observed)
        PR.record_confirmation(home / "programme", "R-1", "REJECTED")
        with self.assertRaisesRegex(LabError, "PROGRAMME_CONFIRMATION_RECORDED"):
            PR.record_confirmation(home / "programme", "R-1", "CONFIRMED")
        outcome = next(item for item in PR.load(home / "programme")["exposures"].values())
        self.assertEqual(outcome["outcome"], "REJECTED")

    def test_journal_is_hash_chained(self):
        home = self.home("tamper")
        self.register(home, "R-1", "a" * 64)
        path = home / "programme" / PR.JOURNAL
        path.write_text(path.read_text(encoding="utf-8").replace(
            "RUN_REGISTERED", "RUN_FINISHED"), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "PROGRAMME_CHANGED"):
            PR.load(home / "programme")

    def test_programme_id_must_match_the_declaration(self):
        home = self.home("identity")
        path = home / "campaign.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["programme"]["programme_id"] = "PROG-OTHER-001"
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "PROGRAMME_ID_MISMATCH"):
            C.check(path)

    def test_truncated_programme_manifest_is_refused(self):
        home = self.home("truncated")
        path = home / "campaign.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["rules"]["max_experiments"] = 2
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "CAMPAIGN_TRUNCATED"):
            C.check(path)

    def test_verified_resume_does_not_repeat_completed_work(self):
        home = self.home("resume", campaign_id="PRG-CRASH-001")
        manifest = home / "campaign.json"
        checked = C.check(manifest)
        out = home / "run"
        original = C._run_stage
        calls = {"count": 0}

        def crash_after_seven(stage, spec, work, owner):
            calls["count"] += 1
            if calls["count"] > 7:
                raise KeyboardInterrupt("simulated host failure")
            return original(stage, spec, work, owner)

        with patch.object(C, "_run_stage", side_effect=crash_after_seven):
            with self.assertRaises(KeyboardInterrupt):
                C.run(manifest, out, "TEST", checked["plan_sha256"])
        contract = PR.resume_contract(home / "programme", "PRG-CRASH-001")
        self.assertTrue(contract["resume_allowed"], contract["blockers"])
        self.assertGreaterEqual(len(contract["completed"]), 1)
        self.assertGreaterEqual(len(contract["remaining"]), 1)
        self.assertGreaterEqual(contract["stage_runs_spent"], 1)
        forged = json.loads(manifest.read_text(encoding="utf-8"))
        forged["campaign_id"] = "PRG-CRASH-001-FORGED"
        forged["resume"] = {"run_id": "PRG-CRASH-001",
                            "original_plan_sha256": contract["original_plan_sha256"],
                            "completed": [], "inherited_trials": 0,
                            "stage_runs_inherited": 0, "attempt": 1,
                            "confirmation_available": True}
        (home / "forged.json").write_text(
            json.dumps(forged, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "RESUME_COMPLETED_MISMATCH"):
            C.check(home / "forged.json")
        result = PR.resume_run(home / "programme", "PRG-CRASH-001",
                               home / "resume-run", "TEST")
        self.assertEqual(result["completed_before"], contract["completed"])
        summary = json.loads((home / "resume-run" / "summary.json").read_text(encoding="utf-8"))
        ran = [row["id"] for row in summary["experiments"]]
        self.assertEqual(sorted(ran), sorted(contract["remaining"]))
        self.assertFalse(set(ran) & set(contract["completed"]),
                         "a verified investigation was repeated")
        state = PR.load(home / "programme")
        self.assertEqual(state["runs"]["PRG-CRASH-001"]["status"], "RESUMED")
        resumed = [run for run in state["runs"].values() if run["run_id"] != "PRG-CRASH-001"]
        self.assertEqual(len(resumed), 1)
        self.assertEqual(resumed[0]["status"], "COMPLETE")
        with self.assertRaisesRegex(LabError, "ALREADY_RESUMED"):
            PR.resume_run(home / "programme", "PRG-CRASH-001",
                          home / "resume-again", "TEST")

    def test_abandoned_attempt_remains_visible(self):
        home = self.home("abandon", campaign_id="PRG-ABANDON-001")
        plan = C.check(home / "campaign.json")["plan_sha256"]
        self.register(home, "PRG-ABANDON-001", plan)
        PR.abandon(home / "programme", "PRG-ABANDON-001", "owner stopped the attempt")
        state = PR.load(home / "programme")
        self.assertEqual(state["runs"]["PRG-ABANDON-001"]["status"], "ABANDONED")
        self.assertIn("owner stopped the attempt", state["runs"]["PRG-ABANDON-001"]["reason"])


if __name__ == "__main__":
    unittest.main()

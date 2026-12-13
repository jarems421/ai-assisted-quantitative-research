"""Selection and confirmation V003: one accounting, usable PBO, human M review.

Every fixture is synthetic and temporary. No market data, provider or credential.
"""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import investigation as INV
from src.research.lab_v1.__main__ import demo
from src.research.temper_v1 import pbo as P


class SelectionAndConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.result = demo(cls.root / "demo", incremental=True)
        run = cls.root / "demo" / "run"
        cls.summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        cls.confirmation = json.loads((run / "confirmation.json").read_text(encoding="utf-8"))
        cls.campaign_path = cls.root / "demo" / "campaign.json"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_selection_and_confirmation_share_one_basis(self):
        accounting = self.summary["selection_accounting"]
        basis = self.confirmation["deflation_basis"]
        self.assertEqual(accounting["schema"], "SELECTION_ACCOUNTING_V002")
        self.assertEqual(accounting["trial_count_method"], "DECLARED_SELECTION_FAMILY")
        self.assertGreaterEqual(accounting["trial_count"], len(accounting["trial_ids"]))
        self.assertEqual(accounting["trial_count"], accounting["declared_experiments"])
        self.assertEqual(basis["n"], accounting["trial_count"])
        self.assertEqual(basis["sigma"], accounting["dispersion"])
        self.assertEqual(basis["unit"], accounting["dispersion_unit"])
        self.assertEqual(basis["source"], "SELECTION_ACCOUNTING_V002")
        self.assertEqual(self.confirmation["selection_accounting_sha256"],
                         accounting["record_sha256"])

    def test_confirmation_is_one_use_and_bound_to_its_panel(self):
        self.assertEqual(self.confirmation["schema"], "LAB_CONFIRMATION_V003")
        self.assertTrue(self.confirmation["one_use"])
        self.assertEqual(self.confirmation["claim_grade"], "EXPLORATORY")
        plan = json.loads((self.root / "demo" / "run" / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(self.confirmation["confirmation_dataset_sha256"],
                         plan["rules"]["confirmation"]["sha256"])
        self.assertIn("dsr", self.confirmation)
        self.assertIn(self.confirmation["temper_deflation_basis"],
                      {"DECLARED_TRIAL_DISPERSION", "SINGLE_TRIAL_NO_DEFLATION",
                       "NULL_ESTIMATOR_APPROXIMATION"})

    def test_split_standard_error_is_reported(self):
        computed = [group for group in self.summary["pbo"]["groups"]
                    if group["status"] == "COMPUTED"]
        self.assertTrue(computed)
        for group in computed:
            self.assertEqual(group["schema"], "TEMPER_PBO_V002")
            self.assertGreaterEqual(group["splits"], 200)
            self.assertIsNotNone(group["split_se"])
            self.assertIsNotNone(group["pbo_upper"])
            self.assertGreaterEqual(group["pbo_upper"], group["pbo"])

    def test_status_rederives_the_selection_record(self):
        copy = self.root / "tampered"
        shutil.copytree(self.root / "demo" / "run", copy)
        summary = json.loads((copy / "summary.json").read_text(encoding="utf-8"))
        summary["selection_accounting"]["trial_count"] += 1
        (copy / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        checked = C.status(copy)
        self.assertEqual(checked["status"], "ARTIFACT_CHANGED")
        self.assertIn("SELECTION_ACCOUNTING_CHANGED", checked["reason"])

    def test_maximum_pbo_one_is_refused(self):
        campaign = json.loads(self.campaign_path.read_text(encoding="utf-8"))
        campaign["rules"]["maximum_pbo"] = 1.0
        path = self.root / "demo" / "one.json"
        path.write_text(json.dumps(campaign), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "MAXIMUM_PBO"):
            C.check(path)

    def test_a_loose_gate_needs_a_reason(self):
        campaign = json.loads(self.campaign_path.read_text(encoding="utf-8"))
        campaign["rules"]["maximum_pbo"] = 0.7
        path = self.root / "demo" / "loose.json"
        path.write_text(json.dumps(campaign), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "MAXIMUM_PBO_REASON"):
            C.check(path)

    def test_a_fragile_sensitivity_widens_the_gate(self):
        sensitivity = {"dsr_with_tuning_candidates": 0.98, "dsr_at_declared_experiments": 0.99}
        self.assertFalse(C._sensitivity_pass(sensitivity, programme=True)["pass"])
        for value in (True, 0.8, float("nan"), 1.1):
            sensitivity["dsr_programme_bound"] = value
            self.assertFalse(C._sensitivity_pass(sensitivity, programme=True)["pass"])
        self.assertTrue(C._sensitivity_pass({
            "dsr_with_tuning_candidates": 0.91,
            "dsr_at_declared_experiments": 0.92})["pass"])
        self.assertFalse(C._sensitivity_pass({
            "dsr_with_tuning_candidates": 0.91,
            "dsr_at_declared_experiments": 0.85})["pass"])
        self.assertFalse(C._sensitivity_pass({"dsr_with_tuning_candidates": 0.91})["pass"])
        self.assertEqual(C._sensitivity_pass({})["status"], "NOT_COMPUTED")
        self.assertEqual(C._sensitivity_pass({})["threshold"], 0.90)

    def test_a_weaker_candidate_does_not_pass(self):
        groups = [
            {"group": "g1", "status": "COMPUTED", "screen": "PASS", "pbo": 0.2,
             "experiments": ["A"], "comparison_family": "F"},
            {"group": "g2", "status": "COMPUTED", "screen": "FAIL", "pbo": 0.8,
             "experiments": ["B"], "comparison_family": "F"},
        ]
        candidates = [{"experiment_id": "B", "pbo_group": "g2"}]
        self.assertEqual(C._pbo_screen(groups, candidates), "FAIL")
        C._attach_candidate_pbo({"groups": groups}, candidates)
        self.assertFalse(candidates[0]["pbo_pass"])


class PBOGroupTests(unittest.TestCase):
    def _variants(self, count):
        days = [f"2021-01-{day:02d}" for day in range(1, 21)]
        return [{"id": f"E{index}", "comparison_family": "F",
                 "portfolio": {"side": "LONG_SHORT"}, "costs": {"commission_bps": 1.0},
                 "daily_returns": [{"date": when, "return": 0.001 * (index + 1) + 0.0001 * day}
                                   for day, when in enumerate(days)]}
                for index in range(count)]

    def test_fewer_than_the_minimum_group_is_not_computed(self):
        with tempfile.TemporaryDirectory() as tmp:
            pbo = C._build_pbo(self._variants(3), Path(tmp), 0.5, [],
                               minimum_group=5, claim_grade="EXPLORATORY")
        self.assertEqual(pbo["status"], "NOT_COMPUTED")
        self.assertEqual(pbo["groups"][0]["reason"], "PBO_GROUP_SMALL")
        self.assertEqual(pbo["groups"][0]["screen"], "NOT_COMPUTED")

    def test_dynamic_blocks_keep_at_least_two_rows_each(self):
        picked = P.select_blocks(143, allow_truncate=True)
        self.assertEqual(picked["status"], "OK")
        self.assertGreaterEqual(picked["block_size"], 2)
        self.assertGreaterEqual(picked["splits"], 200)
        self.assertEqual(picked["usable_periods"] % picked["blocks"], 0)


class MeasurementReviewTests(unittest.TestCase):
    def test_a_software_record_cannot_close_a_measurement_check(self):
        records = [{"check": "meaning_and_units", "status": "VERIFIED",
                    "reviewer_kind": "SOFTWARE", "reviewer": "SOFTWARE"}]
        profile = INV.m_profile({"type": "DOCUMENTARY"}, records)
        self.assertTrue(profile["human_review_required"])
        row = next(item for item in profile["checks"] if item["id"] == "meaning_and_units")
        self.assertEqual(row["status"], "NOT_REVIEWED")

    def test_duplicate_review_records_are_refused(self):
        rows = [{"check": "source_meaning", "status": "VERIFIED",
                 "reviewer_kind": "HUMAN", "reviewer": "OWNER NAME"}] * 2
        with self.assertRaisesRegex(LabError, "M_RECORD_DUPLICATE"):
            INV.validate_review_records(rows)

    def test_a_human_reviewer_needs_two_tokens(self):
        rows = [{"check": "source_meaning", "status": "VERIFIED",
                 "reviewer_kind": "HUMAN", "reviewer": "OWNER"}]
        with self.assertRaisesRegex(LabError, "REVIEWER_NAME"):
            INV.validate_review_records(rows)

    def test_a_panel_claim_cannot_rest_on_a_document(self):
        claim = {"type": "REGISTERED_PANEL"}
        evidence = [{"id": "E1", "role": "PREDICTOR", "kind": "DOCUMENT", "status": "AVAILABLE"}]
        with self.assertRaisesRegex(LabError, "TIER_EVIDENCE"):
            INV.validate_claim_evidence(claim, evidence)


if __name__ == "__main__":
    unittest.main()

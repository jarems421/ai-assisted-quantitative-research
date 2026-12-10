"""Dataset eligibility: a verified panel is not an eligible panel."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import LabError, campaign, eligibility, pit
from tests import pit_fixtures_v002 as F


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def assert_refused(self, result, code):
        self.assertEqual(result["status"], "REFUSED", result)
        self.assertIn(code, result["refusals"], result)
        self.assertEqual(result["authorises"], [])

    def test_synthetic_panel_is_demo_grade_only(self):
        _, path = F.build_panel(self.root)
        demo = eligibility.evaluate(path, "DEMO")
        self.assertIn(demo["status"], ("ELIGIBLE", "ELIGIBLE_WITH_WARNINGS"))
        self.assertEqual(demo["evidence_grade"], "SYNTHETIC")
        live = eligibility.evaluate(path, "LIVE_PILOT")
        self.assert_refused(live, "FIXTURE_NOT_ELIGIBLE:SYNTHETIC")
        # The grade names the dataset class, not the requested purpose, and the
        # own-grade report names the strongest purpose this panel can serve.
        self.assertEqual(live["evidence_grade"], "SYNTHETIC")
        self.assertEqual(live["own_grade"], {"purpose": "DEMO", "status": "ELIGIBLE",
                                            "refusals": []})

    def test_public_point_in_time_panel_is_live_eligible(self):
        _, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                licence="PUBLIC_DOMAIN")
        result = eligibility.evaluate(path, "LIVE_PILOT")
        self.assertEqual(result["status"], "ELIGIBLE", result)
        self.assertEqual(result["evidence_grade"], "LIVE")
        self.assertEqual(result["refusals"], [])
        self.assertEqual(result["checks"]["survivorship"], "POINT_IN_TIME")

    def test_a_weaker_purpose_cannot_relabel_a_live_grade_panel(self):
        _, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                licence="PUBLIC_DOMAIN", survivorship="UNKNOWN")
        retrospective = eligibility.evaluate(path, "RETROSPECTIVE_PILOT")
        self.assertIn(retrospective["status"], ("ELIGIBLE", "ELIGIBLE_WITH_WARNINGS"))
        self.assertEqual(retrospective["evidence_grade"], "LIVE")
        self.assertEqual(retrospective["own_grade"]["purpose"], "LIVE_PILOT")
        self.assertEqual(retrospective["own_grade"]["status"], "REFUSED")
        self.assertIn("SURVIVORSHIP_UNKNOWN", retrospective["own_grade"]["refusals"])

    def test_unknown_survivorship_refuses_a_live_pilot(self):
        _, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                licence="PUBLIC_DOMAIN", survivorship="UNKNOWN")
        self.assert_refused(eligibility.evaluate(path, "LIVE_PILOT"), "SURVIVORSHIP_UNKNOWN")
        retrospective = eligibility.evaluate(path, "RETROSPECTIVE_PILOT")
        self.assertIn("SURVIVORSHIP_UNKNOWN", retrospective["warnings"])

    def test_declared_absent_delistings_refuse_a_live_pilot(self):
        _, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                licence="PUBLIC_DOMAIN", delisting="DECLARED_ABSENT")
        self.assert_refused(eligibility.evaluate(path, "LIVE_PILOT"),
                            "DELISTING_POLICY_DECLARED_ABSENT")
        self.assertIn("DELISTING_POLICY_DECLARED_ABSENT",
                      eligibility.evaluate(path, "RETROSPECTIVE_PILOT")["warnings"])

    def test_declared_defect_refuses_a_live_pilot(self):
        _, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                licence="PUBLIC_DOMAIN", defects=["Prices are delayed by one day."])
        self.assert_refused(eligibility.evaluate(path, "LIVE_PILOT"), "KNOWN_DEFECTS_DECLARED")
        self.assertIn("KNOWN_DEFECTS_DECLARED", eligibility.evaluate(path, "DEMO")["warnings"])

    def test_placeholder_licence_is_refused(self):
        _, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                licence="UNKNOWN")
        self.assert_refused(eligibility.evaluate(path, "LIVE_PILOT"), "LICENCE_PLACEHOLDER")

    def test_quality_failure_is_refused_for_every_purpose(self):
        _, path = F.build_panel(self.root, minimum_entities=10)
        for purpose in eligibility.PURPOSES:
            self.assert_refused(eligibility.evaluate(path, purpose), "QUALITY_FAILED")

    def test_legacy_panel_cannot_reach_a_pilot(self):
        _, path = F.legacy_panel(self.root)
        demo = eligibility.evaluate(path, "DEMO")
        self.assertEqual(demo["status"], "ELIGIBLE_WITH_WARNINGS")
        self.assertIn("LEGACY_V001_METADATA_UNBOUND", demo["warnings"])
        self.assert_refused(eligibility.evaluate(path, "RETROSPECTIVE_PILOT"),
                            "LEGACY_V001_METADATA_UNBOUND")

    def test_slice_inherits_the_parent_gates(self):
        _manifest, path = F.build_panel(self.root, fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                                       licence="PUBLIC_DOMAIN")
        dates = F.days()
        _child, sliced = pit.slice_panel(path, dates[2], dates[-3], self.root / "public-slice")
        result = eligibility.evaluate(sliced, "RETROSPECTIVE_PILOT")
        self.assertEqual(result["quality_status"], "PASS")
        self.assertEqual(result["status"], "ELIGIBLE", result)
        self.assertEqual(result["checks"].get("gate_DELISTING_COVERAGE"), "PASS")

    def test_slice_inherits_the_parent_quality(self):
        _manifest, path = F.build_panel(self.root)
        dates = F.days()
        _, sliced = pit.slice_panel(path, dates[2], dates[-3], self.root / "slice")
        ok = eligibility.evaluate(sliced, "RETROSPECTIVE_PILOT")
        self.assertEqual(ok["quality_status"], "PASS", ok)
        self.assertNotIn("QUALITY_FAILED", ok["refusals"])
        _, weak = F.build_panel(self.root / "weak", minimum_entities=10)
        _, weak_slice = pit.slice_panel(weak, dates[2], dates[-3], self.root / "weak-slice")
        self.assert_refused(eligibility.evaluate(weak_slice, "DEMO"), "QUALITY_FAILED")

    def test_feature_claim_needs_a_vintage(self):
        _, path = F.build_panel(self.root, with_fundamentals=False)
        result = eligibility.evaluate(path, "DEMO", requires_features=True)
        self.assert_refused(result, "PIT_FEATURE_ABSENT")

    def test_unknown_purpose_is_refused(self):
        _, path = F.build_panel(self.root)
        with self.assertRaisesRegex(LabError, "ELIGIBILITY_PURPOSE"):
            eligibility.evaluate(path, "PRODUCTION")

    def test_eligibility_is_deterministic(self):
        _, path = F.build_panel(self.root)
        self.assertEqual(eligibility.evaluate(path, "RETROSPECTIVE_PILOT"),
                         eligibility.evaluate(path, "RETROSPECTIVE_PILOT"))

    def test_campaign_refuses_an_ineligible_dataset(self):
        manifest, path = F.build_panel(self.root, minimum_entities=10)
        campaign_path = self.root / "campaign.json"
        campaign_path.write_text(__import__("json").dumps({
            "schema": "LAB_CAMPAIGN_V001", "campaign_id": "LAB-ELIG-001",
            "fixture": "SYNTHETIC", "question": "dummy",
            "dataset": {"manifest": "panel/out/manifest.json",
                        "sha256": manifest["sha256"]},
            "experiments": [{"id": "EXP-A", "hypothesis_id": "H-A", "family": "TREND",
                             "specs": {stage: f"{stage}.json"
                                       for stage in ("crucible", "whetstone", "temper")}}],
            "rules": {"max_experiments": 1, "max_stage_runs": 1},
        }), encoding="utf-8")
        for stage in ("crucible", "whetstone", "temper"):
            (self.root / f"{stage}.json").write_text(
                '{"dataset": {"sha256": "%s"}}' % manifest["sha256"], encoding="utf-8")
        with self.assertRaisesRegex(LabError, "DATASET_NOT_ELIGIBLE:QUALITY_FAILED"):
            campaign.check(campaign_path)

    def test_campaign_plan_records_the_grade(self):
        manifest, path = F.build_panel(self.root)
        (self.root / "crucible.json").write_text('{"dataset": {"sha256": "%s"}}'
                                                 % manifest["sha256"], encoding="utf-8")
        for stage in ("whetstone", "temper"):
            (self.root / f"{stage}.json").write_text('{"dataset": {"sha256": "%s"}}'
                                                     % manifest["sha256"], encoding="utf-8")
        campaign_path = self.root / "campaign.json"
        campaign_path.write_text(__import__("json").dumps({
            "schema": "LAB_CAMPAIGN_V001", "campaign_id": "LAB-ELIG-002",
            "fixture": "SYNTHETIC", "question": "dummy",
            "dataset": {"manifest": "panel/out/manifest.json", "sha256": manifest["sha256"]},
            "experiments": [{"id": "EXP-A", "hypothesis_id": "H-A", "family": "TREND",
                             "specs": {stage: f"{stage}.json"
                                       for stage in ("crucible", "whetstone", "temper")}}],
            "rules": {"max_experiments": 1, "max_stage_runs": 3},
        }), encoding="utf-8")
        manifest_value = campaign._validate(
            __import__("json").loads(campaign_path.read_text(encoding="utf-8")),
            campaign_path.parent)
        manifest_value["_base"] = str(campaign_path.parent)
        value = campaign._plan_value(manifest_value)
        self.assertEqual(value["dataset"]["eligibility"]["status"], "ELIGIBLE")
        self.assertEqual(value["dataset"]["eligibility"]["evidence_grade"], "SYNTHETIC")


if __name__ == "__main__":
    unittest.main()

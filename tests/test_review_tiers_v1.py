"""Three review tiers: what differs, and why a label is not a review."""
from __future__ import annotations

import unittest

from src.research.study_readiness_v1 import gate, tiers


def records(tier, status="VERIFIED", reviewer="HUMAN"):
    return {check: {"status": status, "reviewer_kind": reviewer}
            for check in tiers.required_checks(tier)}


class TierDefinitionTests(unittest.TestCase):
    def test_three_tiers_with_growing_requirements(self):
        matrix = tiers.matrix()
        self.assertEqual([row["tier"] for row in matrix["tiers"]],
                         ["EXPLORATORY_PANEL", "DOCUMENTARY", "CONFIRMATORY"])
        counts = [row["checks"] for row in matrix["tiers"]]
        self.assertEqual(counts, [3, 5, 8])
        self.assertEqual(matrix["authorises"], [])

    def test_exploratory_tier_matches_the_existing_profile(self):
        self.assertEqual(tiers.required_checks("EXPLORATORY_PANEL"),
                         gate.REVIEW_TIERS["EXPLORATORY"])

    def test_confirmatory_tier_keeps_every_check(self):
        self.assertEqual(tiers.required_checks("CONFIRMATORY"), tuple(gate.CHECKS))

    def test_tier_is_derived_from_the_claim_and_the_mode(self):
        self.assertEqual(tiers.tier_for("REGISTERED_PANEL", "EXPLORATORY"), "EXPLORATORY_PANEL")
        self.assertEqual(tiers.tier_for("DOCUMENTARY", "EXPLORATORY"), "DOCUMENTARY")
        self.assertEqual(tiers.tier_for("REFORMULATED", "EXPLORATORY"), "DOCUMENTARY")
        self.assertEqual(tiers.tier_for("REGISTERED_PANEL", "CONFIRMATORY"), "CONFIRMATORY")

    def test_unknown_tier_or_mode_is_refused(self):
        with self.assertRaisesRegex(ValueError, "REVIEW_TIER_UNKNOWN"):
            tiers.spec("SCREENING")
        with self.assertRaisesRegex(ValueError, "STUDY_MODE_REQUIRED"):
            tiers.tier_for("REGISTERED_PANEL", "SCREENING")

    def test_mechanical_and_human_checks_are_disjoint(self):
        for name in tiers.TIERS:
            value = tiers.TIER_SPECS[name]
            self.assertFalse(set(value["mechanical_checks"]) & set(value["human_checks"]))
            self.assertEqual(set(value["checks"]),
                             set(value["mechanical_checks"]) | set(value["human_checks"]))


class TierAssessmentTests(unittest.TestCase):
    def test_a_label_alone_is_not_a_review(self):
        result = tiers.assess("EXPLORATORY_PANEL", {})
        self.assertEqual(result["status"], "TIER_LABEL_ONLY")
        self.assertFalse(result["ready"])
        self.assertEqual(result["authorises"], [])

    def test_mechanical_checks_alone_leave_the_human_check_open(self):
        tier = "EXPLORATORY_PANEL"
        subset = {check: {"status": "PASS", "reviewer_kind": "SOFTWARE"}
                  for check in tiers.TIER_SPECS[tier]["mechanical_checks"]}
        result = tiers.assess(tier, subset)
        self.assertEqual(result["status"], "HUMAN_REVIEW_INCOMPLETE")
        self.assertIn("HUMAN_REVIEW_REQUIRED:source_meaning", result["blockers"])
        self.assertFalse(result["ready"])

    def test_software_cannot_fill_a_human_check(self):
        result = tiers.assess("EXPLORATORY_PANEL", records("EXPLORATORY_PANEL", reviewer="SOFTWARE"))
        self.assertEqual(result["status"], "HUMAN_REVIEW_INCOMPLETE")
        self.assertIn("HUMAN_REVIEW_REQUIRED:source_meaning", result["blockers"])

    def test_a_failed_mechanical_check_stops_the_tier(self):
        rows = records("DOCUMENTARY")
        rows["historical_join"] = {"status": "FAIL", "reviewer_kind": "SOFTWARE"}
        result = tiers.assess("DOCUMENTARY", rows)
        self.assertEqual(result["status"], "MECHANICAL_FAILED")
        self.assertIn("MECHANICAL_NOT_PASSED:historical_join", result["blockers"])

    def test_complete_human_records_still_do_not_approve(self):
        result = tiers.assess("CONFIRMATORY", records("CONFIRMATORY"))
        self.assertEqual(result["status"], "HUMAN_REVIEW_COMPLETE")
        self.assertFalse(result["ready"])
        self.assertFalse(result["verified_by_software"])
        self.assertEqual(result["authorises"], [])
        self.assertEqual(result["execution"], "LEVEL_A_STUDY_PACKET")

    def test_deferred_mechanical_checks_are_named_not_passed(self):
        tier = "DOCUMENTARY"
        rows = {check: {"status": "VERIFIED", "reviewer_kind": "HUMAN"}
                for check in tiers.TIER_SPECS[tier]["human_checks"]}
        result = tiers.assess(tier, rows, mechanical="DEFERRED")
        self.assertEqual(result["status"], "HUMAN_REVIEW_COMPLETE")
        self.assertEqual(result["deferred_checks"],
                         list(tiers.TIER_SPECS[tier]["mechanical_checks"]))
        self.assertEqual(result["mechanical_status"], {})
        self.assertFalse(result["ready"])
        self.assertEqual(result["authorises"], [])

    def test_an_unknown_mechanical_mode_is_refused(self):
        with self.assertRaisesRegex(ValueError, "REVIEW_MECHANICAL_MODE"):
            tiers.assess("DOCUMENTARY", {}, mechanical="SKIP")

    def test_an_unexpected_check_is_refused(self):
        with self.assertRaisesRegex(ValueError, "REVIEW_TIER_CHECK_UNKNOWN"):
            tiers.assess("EXPLORATORY_PANEL", {"m_reaffirmation": {"status": "VERIFIED",
                                                                   "reviewer_kind": "HUMAN"}})

    def test_tier_specs_carry_no_clock(self):
        import json
        for name in tiers.TIERS:
            text = json.dumps(tiers.spec(name), sort_keys=True)
            self.assertNotIn("created_at", text)
            self.assertNotIn("utc", text.lower())


if __name__ == "__main__":
    unittest.main()

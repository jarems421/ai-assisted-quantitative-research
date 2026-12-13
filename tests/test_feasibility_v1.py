"""Deterministic confirmation geometry and PBO family feasibility."""
from __future__ import annotations

import unittest

from src.research.lab_v1 import feasibility as F
from src.research.temper_v1 import pbo as P


class ConfirmationGeometryTests(unittest.TestCase):
    def test_the_250_day_panel_supplies_78_test_days(self):
        self.assertEqual(F.confirmation_test_days(250), 78)
        self.assertEqual(F.confirmation_windows(250)[0], (87, 94))
        self.assertEqual(F.confirmation_windows(250)[-1], (212, 249))

    def test_usable_periods_fall_with_the_horizon(self):
        self.assertEqual(F.usable_ic_periods(250, 1), 78)
        self.assertEqual(F.usable_ic_periods(250, 2), 39)
        self.assertEqual(F.usable_ic_periods(250, 5), 16)
        self.assertEqual(F.usable_ic_periods(250, 20), 4)
        self.assertEqual(F.usable_ic_periods(250, 40), 2)
        self.assertEqual(F.minimum_panel_days(2), 201)

    def test_the_250_day_panel_is_capable_through_two_days_only(self):
        self.assertEqual(F.assess_confirmation(250, 1)["status"],
                         "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED")
        self.assertEqual(F.assess_confirmation(250, 2)["status"],
                         "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED")
        for horizon in (5, 20, 40):
            value = F.assess_confirmation(250, horizon)
            self.assertEqual(value["status"], "STRUCTURALLY_INCAPABLE")
            self.assertGreater(value["shortfall_periods"], 0)

    def test_paired_ewc_is_mandatory_when_primary_inference_is_hac(self):
        value = F.assess_confirmation(250, 5, inference="HAC")
        self.assertEqual(value["status"], "STRUCTURALLY_INCAPABLE")
        self.assertEqual(value["usable_ic_periods"], 78)
        self.assertEqual(value["paired_usable_ic_periods"], 16)
        self.assertIn("PAIRED_EWC_PERIODS", value["reason"])

    def test_actual_test_days_can_make_a_geometrically_capable_design_incapable(self):
        value = F.assess_confirmation(250, 1, test_days=40)
        self.assertEqual(value["status"], "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED")
        value = F.assess_confirmation(250, 1, test_days=35)
        self.assertEqual(value["status"], "STRUCTURALLY_INCAPABLE")

    def test_a_longer_panel_can_supply_36_spaced_periods(self):
        for horizon in (1, 5):
            days = F.minimum_panel_days(horizon)
            self.assertIsNotNone(days)
            self.assertGreaterEqual(F.usable_ic_periods(days, horizon), 36)
            self.assertEqual(F.assess_confirmation(days, horizon)["status"],
                             "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED")
        self.assertGreater(F.minimum_panel_days(5), 900)

    def test_a_declared_effect_below_the_mde_is_labeled_underpowered_design(self):
        value = F.assess_confirmation(250, 1, effect=0.01, sigma=0.10)
        self.assertEqual(value["status"], "STRUCTURALLY_FEASIBLE_UNDERPOWERED")
        self.assertGreater(value["mde_80"], 0.01)

    def test_pbo_families_report_structural_shortfall(self):
        value = F.assess_pbo_families({"A": 5, "B": 4}, minimum_group=5)
        self.assertFalse(value["all_families_structurally_capable"])
        self.assertEqual(value["underfilled"], {"B": 4})
        self.assertEqual(value["survivor_dependency"],
                         "QUALIFICATION_REQUIRES_TEMPER_SURVIVORS")


class PboConventionTests(unittest.TestCase):
    def test_the_centre_rank_is_counted_for_an_odd_family(self):
        self.assertEqual(P.null_rank_rate(2), 0.5)
        self.assertEqual(P.null_rank_rate(3), 2 / 3)
        self.assertEqual(P.null_rank_rate(4), 0.5)
        self.assertEqual(P.null_rank_rate(5), 0.6)

    def test_split_uncertainty_is_labeled_dependent(self):
        import numpy as np
        rng = np.random.default_rng(7)
        matrix = rng.normal(size=(60, 5))
        value = P.compute(matrix, 10)
        self.assertFalse(value["split_uncertainty"]["independent_splits"])
        self.assertTrue(value["split_uncertainty"]["independent_panels_required"])
        self.assertEqual(value["pbo_upper_interpretation"],
                         "DESCRIPTIVE_SPLIT_DISPERSION_NOT_A_CONFIDENCE_BOUND")
        self.assertEqual(value["null_rank_reference"]
                         ["exchangeable_continuous_expected_pbo"], 0.6)


if __name__ == "__main__":
    unittest.main()

"""Generator checks for CALIBRATION_WORLDS_V001. No engine is called."""
from __future__ import annotations

import math
import unittest

import numpy as np

from src.research.lab_v1 import calibration_worlds as W


class GeneratorTests(unittest.TestCase):
    def test_a_common_shift_leaves_the_null_series_identical(self):
        first = W.ic_series("N0", 7, 200, draws=3)
        second = W.ic_series("N1", 7, 200, draws=3)
        self.assertTrue(np.array_equal(first, second))

    def test_the_ar2_world_has_a_zero_lag_one_and_a_high_lag_two(self):
        series = W.ic_series("D2", 11, 20000, draws=1)[0]
        lag1 = np.corrcoef(series[1:], series[:-1])[0, 1]
        lag2 = np.corrcoef(series[2:], series[:-2])[0, 1]
        self.assertLess(abs(lag1), 0.08)
        self.assertGreater(lag2, 0.83)
        self.assertLess(lag2, 0.87)

    def test_the_heterogeneous_null_has_positive_entity_dependence(self):
        result = W.diagnose("N2", 13, dates=120, entities=20)
        self.assertGreater(result["mean_entity_rank_correlation"], 0.1)
        self.assertLess(abs(result["shift_rank_change"]), 1e-9)
        self.assertLess(abs(result["mean_ic"]), 0.1)

    def test_p1_parity_paired_mean_is_centred_on_zero(self):
        x, y, last = W.p1_cross_sections(17, 2000, 20)
        model = W._spearman_rows(x, y)
        baseline = W._spearman_rows(last, y)
        difference = model - baseline
        standard_error = float(np.std(difference, ddof=1) / math.sqrt(len(difference)))
        self.assertLess(abs(float(np.mean(difference))), 3 * standard_error)

    def test_p1_model_ic_matches_the_moran_expectation(self):
        x, y, _ = W.p1_cross_sections(19, 2000, 20)
        values = W._spearman_rows(x, y)
        standard_error = float(np.std(values, ddof=1) / math.sqrt(len(values)))
        expected = W.moran_rank_expectation(0.5, 20)
        self.assertLess(abs(float(np.mean(values)) - expected), 3 * standard_error)

    def test_x1_declared_feature_has_no_measured_association(self):
        rows, truth = W.world("X1", 23, dates=250, entities=20)
        feature = np.asarray([row["z"] for row in rows])
        target = np.asarray([row["target"] for row in rows])
        correlation = float(np.corrcoef(feature, target)[0, 1])
        self.assertLess(abs(correlation), 0.05)
        self.assertEqual(truth["true_ic"], 0.0)

    def test_world_truth_is_not_written_into_any_panel_row(self):
        rows, truth = W.world("P1", 29, dates=20, entities=10)
        self.assertNotIn("truth", rows[0])
        self.assertIn("true_ic", truth)


if __name__ == "__main__":
    unittest.main()

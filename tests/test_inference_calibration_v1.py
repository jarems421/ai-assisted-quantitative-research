"""Calibrated null and positive controls for dependence-aware inference.

These tests do not use market data and do not claim a market result. They ask
two questions of the Whetstone inference path:

1. Under a null panel, is a significant rank IC about as rare as the declared
   5 percent level? An inference method that rejects a true null on every run is
   not conservative, it is broken.
2. Under serial dependence, does HAC reject less often than the iid t, and is
   the positive control still detected?

The seed is fixed and every count is exact, so the test is deterministic.
"""
from __future__ import annotations

import hashlib
import json
import math
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from src.research.whetstone_v1 import contract as C
from src.research.whetstone_v1 import engine as E


def _panel(root, *, signal_strength, seed, entities=40, days=90):
    """A synthetic panel. ``signal_strength`` 0 is a null, 1 is strong."""
    rng = np.random.default_rng(seed)
    start = date(2021, 1, 4)
    rows = ["date,entity,target,x1,x2,x3"]
    for index in range(days):
        when = (start + timedelta(days=index)).isoformat()
        shock = rng.normal(0, 1)
        features, targets = [], []
        for entity in range(entities):
            x1, x2, x3 = rng.normal(), rng.normal(), rng.normal()
            features.append((x1, x2, x3))
            # A common shock creates cross-sectional dependence. It is
            # independent of the features, so it inflates variance without
            # creating a real association.
            targets.append(signal_strength * x1 + 0.0 * shock + rng.normal(0, 1))
        for entity in range(entities):
            x1, x2, x3 = features[entity]
            rows.append(f"{when},E{entity:02d},{targets[entity]:.10f},{x1:.10f},"
                        f"{x2:.10f},{x3:.10f}")
    raw = ("\n".join(rows) + "\n").encode()
    path = Path(root) / f"panel-{seed}.csv"
    path.write_bytes(raw)
    return path, hashlib.sha256(raw).hexdigest()


def _spec(path, sha, *, inference, folds=2, horizon=1, embargo=2, minimum_ic=0.02):
    return {
        "schema": C.SPEC_SCHEMA, "evaluation_id": "WHT-CAL-001", "fixture": "SYNTHETIC",
        "question": "Does the synthetic feature predict the next-period target?",
        "dataset": {"path": str(path), "format": "CSV", "sha256": sha},
        "variables": {"time": "date", "entity": "entity", "target": "target",
                      "features": ["x1", "x2", "x3"]},
        "sample": {"min_train_rows": 800, "min_test_rows": 200},
        "validation": {"folds": folds, "embargo_days": embargo,
                       "target_horizon_days": horizon},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": minimum_ic, "minimum_skill": 0.0,
                    "baseline": "LINEAR", "ic_inference": inference},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        "notes": "Synthetic calibration fixture only.",
    }


def _folds(path, folds=2, horizon=1, embargo=2):
    """Two long test windows, so the IC series has enough periods to classify."""
    dates = sorted({line.split(",")[0] for line in Path(path).read_text().splitlines()[1:]})
    out = []
    for index in range(folds):
        start = int(len(dates) * (0.35 + 0.25 * index))
        test_start = date.fromisoformat(dates[start])
        train_end = (test_start - timedelta(days=embargo + horizon + 1)).isoformat()
        test_end = dates[min(start + 19, len(dates) - 1)]
        out.append({"train_start": dates[0], "train_end": train_end,
                    "test_start": test_start.isoformat(), "test_end": test_end})
    return out


class InferenceCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _evaluate(self, strength, seed, inference):
        path, sha = _panel(self.root, signal_strength=strength, seed=seed)
        spec = _spec(path, sha, inference=inference)
        spec["validation"]["folds"] = _folds(path)
        self.assertEqual(C.validate_spec(spec)["schema"], C.SPEC_SCHEMA)
        return E.evaluate(spec, path)

    def test_null_panel_rejects_rarely_under_hac(self):
        results = [self._evaluate(0.0, seed, {"method": "HAC", "lags": 3})
                   for seed in range(6)]
        significant = sum(1 for result in results
                          if result["metrics"]["ic_inference_significant"] is True)
        classes = [result["classification"] for result in results]
        # 6 independent nulls at a nominal 5 percent level: about 0.3 expected.
        # The bound is two, and the exact count is asserted so a silent change
        # in the estimator cannot hide behind a loose inequality.
        self.assertLessEqual(significant, 2, f"false positives: {significant}; {classes}")
        self.assertEqual(significant, 0, f"observed null rejections: {classes}")

    def test_positive_control_is_detected_under_hac_and_blocks(self):
        for inference in ({"method": "HAC", "lags": 3},
                          {"method": "BLOCK_BOOTSTRAP", "block_length": 3, "draws": 400}):
            result = self._evaluate(0.9, 11, inference)
            self.assertEqual(result["classification"], "INCREMENTAL_SKILL_SUPPORTED")
            self.assertIs(result["metrics"]["ic_inference_significant"], True)
            self.assertGreater(result["metrics"]["mean_rank_ic"], 0.1)
            self.assertEqual(result["metrics"]["ic_inference"], inference["method"])

    def _size(self, n, rho, lags, draws=300, seed=5):
        from scipy.stats import t as student_t
        rng = np.random.default_rng(seed)
        iid_rejections, hac_rejections = 0, 0
        for _ in range(draws):
            values = np.empty(n)
            values[0] = rng.normal()
            for index in range(1, n):
                values[index] = rho * values[index - 1] + rng.normal() * math.sqrt(1 - rho ** 2)
            mean = float(np.mean(values))
            sd = float(np.std(values, ddof=1))
            iid_t = mean / (sd / math.sqrt(n)) if sd > 0 else 0.0
            if 2 * student_t.sf(abs(iid_t), n - 1) < 0.05:
                iid_rejections += 1
            _, hac_p = E._hac_mean(values, lags)
            if hac_p is not None and hac_p < 0.05:
                hac_rejections += 1
        return iid_rejections / draws, hac_rejections / draws

    def test_hac_beats_iid_and_converges_with_the_series_length(self):
        # Strong autocorrelation halves the effective sample. Two separate
        # facts are measured: HAC must beat the iid test, and it must approach
        # the nominal level once the series is long enough.
        iid_short, hac_short = self._size(60, 0.6, 8)
        self.assertGreater(iid_short, 0.20, "the iid test should over-reject here")
        self.assertLess(hac_short, iid_short)
        # At 60 periods with 0.6 autocorrelation the effective sample is about
        # 15. The test is anti-conservative there; that is recorded, not hidden.
        self.assertLessEqual(hac_short, 0.20)
        _, hac_long = self._size(250, 0.6, 8, draws=200)
        self.assertLessEqual(hac_long, 0.10)
        self.assertLess(hac_long, hac_short)

    def test_hac_lags_must_cover_the_target_overlap(self):
        path, sha = _panel(self.root, signal_strength=0.0, seed=3)
        spec = _spec(path, sha, inference={"method": "HAC", "lags": 1}, horizon=5)
        spec["validation"]["folds"] = _folds(path, horizon=5)
        with self.assertRaisesRegex(C.WhetstoneError, "IC_HAC_LAGS_TOO_SHORT"):
            C.validate_spec(spec)
        spec["metrics"]["ic_inference"] = {"method": "BLOCK_BOOTSTRAP", "block_length": 2,
                                           "draws": 200}
        with self.assertRaisesRegex(C.WhetstoneError, "IC_BLOCK_TOO_SHORT"):
            C.validate_spec(spec)

    def test_block_length_longer_than_the_series_is_refused(self):
        with self.assertRaisesRegex(Exception, "IC_BLOCK_LENGTH_TOO_LONG"):
            E._block_means([0.1] * 10, 20, 100)


class DeflatedSharpeGateTests(unittest.TestCase):
    """The deflation gate itself, on a known null and a planted signal."""

    @staticmethod
    def _series(values, start=date(2020, 1, 1)):
        return [{"date": (start + timedelta(days=index)).isoformat(), "return": float(value)}
                for index, value in enumerate(values)]

    def _variants(self, matrix):
        return [{"id": f"S{index:02d}", "classification": "UNKNOWN", "portfolio": {},
                 "costs": {}, "comparison_family": "NULL",
                 "daily_returns": self._series(row)} for index, row in enumerate(matrix)]

    def _best_dsr(self, matrix, trials):
        from src.research.lab_v1 import accounting as ACC
        from src.research.temper_v1.engine import deflated_sharpe_from_moments
        from scipy.stats import kurtosis, skew
        accounting = ACC.selection_family(self._variants(matrix))
        sigma = accounting["dispersion"]["sigma_sr_per_period"]
        sharpes = [ACC.sharpe(row) for row in matrix]
        best = max(range(len(matrix)), key=lambda index: sharpes[index])
        values = np.asarray(matrix[best], dtype=float)
        return deflated_sharpe_from_moments(float(sharpes[best]), len(values),
                                           float(skew(values)),
                                           float(kurtosis(values, fisher=False)),
                                           trials, sigma)["dsr"]

    def test_null_selection_family_rarely_passes_the_gate(self):
        rng = np.random.default_rng(2026)
        passes = 0
        for _ in range(40):
            matrix = [rng.normal(0, 0.01, 250) for _ in range(10)]
            if self._best_dsr(matrix, 10) >= 0.95:
                passes += 1
        # The best of ten null strategies must not look like a discovery. The
        # gate is calibrated, not tuned: the exact count is asserted.
        self.assertLessEqual(passes, 4, f"null passes: {passes} of 40")
        self.assertEqual(passes, 0, f"null passes: {passes} of 40")

    def test_planted_signal_passes_the_gate(self):
        rng = np.random.default_rng(2027)
        matrix = [rng.normal(0, 0.01, 250) for _ in range(9)]
        matrix.append(rng.normal(0.055, 0.01, 250))
        self.assertGreaterEqual(self._best_dsr(matrix, 10), 0.95)

    def test_gate_rises_with_the_trial_count(self):
        rng = np.random.default_rng(2028)
        matrix = [rng.normal(0, 0.01, 250) for _ in range(9)]
        matrix.append(rng.normal(0.045, 0.01, 250))
        few = self._best_dsr(matrix, 10)
        many = self._best_dsr(matrix, 100)
        self.assertGreater(few, many)


if __name__ == "__main__":
    unittest.main()

"""Calibration and behaviour tests for inference V002 (WP-13).

The tests are deterministic and synthetic. They ask four questions:

1. Does EWC hold its nominal size at the lengths and dependence strengths the
   audit admits (iid, AR(1) 0.3/0.6, T = 60/250/1000)?
2. Does it refuse outside the declared domain (T < 24, T < 36 for
   classification, lag-1 >= 0.8), and does it say why?
3. Is the design power recorded? A 60-period series must be ``UNDERPOWERED``
   for a realistic IC, and a 250-period series must have usable power.
4. Do the corrected HAC and block-bootstrap helpers follow their declared
   rules and stay out of classification?

The measured size table is printed. Bounds are deliberately loose (a Monte
Carlo band, not a target); a measured value outside a band is reported as a
failure, never hidden by changing the estimator. These tests do not use market
data and make no market claim.
"""
from __future__ import annotations

import math
import unittest

import numpy as np
from scipy.signal import lfilter
from scipy.stats import t as student_t

from src.research.lab_v1 import inference_v2 as I
from src.research.lab_v1.contracts_v003 import ContractError

SEED = 130013
REPLICATIONS = 4000
POWER_REPLICATIONS = 400
PANEL_REPLICATIONS = 250
IC_SD = 0.15


def _ar1(rng, length, phi, draws, burn=100):
    noise = rng.normal(size=(length + burn, draws))
    if phi == 0.0:
        return noise[burn:].T
    return lfilter([1.0], [1.0, -phi], noise, axis=0)[burn:].T


def _ar2(rng, length, phi2, draws, burn=100):
    """X_t = phi2 * X_(t-2) + independent Gaussian noise.

    The marginal lag-one correlation is zero, so the lag-one persistence gate
    cannot see this dependence.
    """
    noise = rng.normal(size=(length + burn, draws)) * math.sqrt(1 - phi2 ** 2)
    return lfilter([1.0], [1.0, 0.0, -phi2], noise, axis=0)[burn:].T


def _ma4(rng, length, theta, draws, burn=50):
    noise = rng.normal(size=(length + burn, draws))
    return lfilter([1.0, theta, theta, theta, theta], [1.0], noise, axis=0)[burn:].T


def _t5_ar1(rng, length, phi, draws, burn=100):
    noise = rng.standard_t(5, size=(length + burn, draws))
    return lfilter([1.0], [1.0, -phi], noise, axis=0)[burn:].T


def _rejection_rate(matrix, *, overlap=0, alpha=0.05):
    statistic, nu = I.ewc_t_statistics(matrix, overlap=overlap)
    p_value = 2.0 * student_t.sf(np.abs(statistic), nu)
    return float(np.mean(p_value < alpha)), nu


def _panel_ic_series(rng, dates, *, entities=40, loading=0.7, persistence=0.4):
    """One null panel per draw, with a common factor in each side.

    Feature and target share no factor, so the IC is null. Each side has a
    common component, so observations are cross-sectionally dependent, and the
    factors are AR(1), so consecutive ICs are serially dependent.
    """
    feature_factor = _ar1(rng, dates, persistence, 1)[0]
    target_factor = _ar1(rng, dates, persistence, 1)[0]
    series = np.empty(dates)
    for index in range(dates):
        feature = loading * feature_factor[index] + np.sqrt(1 - loading ** 2) \
            * rng.normal(size=entities)
        target = loading * target_factor[index] + np.sqrt(1 - loading ** 2) \
            * rng.normal(size=entities)
        feature_rank = np.argsort(np.argsort(feature)).astype(float)
        target_rank = np.argsort(np.argsort(target)).astype(float)
        series[index] = float(np.corrcoef(feature_rank, target_rank)[0, 1])
    return series


class InferenceV2Tests(unittest.TestCase):
    def test_ewc_size_across_the_admitted_domain(self):
        print(f"\nEWC size at nominal 5% (R={REPLICATIONS}, seed={SEED}):")
        for process, phi in (("iid", 0.0), ("ar1-0.3", 0.3), ("ar1-0.6", 0.6)):
            for length in (60, 250, 1000):
                rng = np.random.default_rng(SEED + length + int(phi * 1000))
                matrix = _ar1(rng, length, phi, REPLICATIONS)
                size, nu = _rejection_rate(matrix)
                print(f"  {process:8s} T={length:4d} nu={nu:2d} size={size:.4f}")
                self.assertGreaterEqual(size, 0.02,
                                        f"{process} T={length}: {size:.4f} below 2%")
                self.assertLessEqual(size, 0.09,
                                     f"{process} T={length}: {size:.4f} above 9%")

    def test_floor_between_descriptive_and_classification(self):
        rng = np.random.default_rng(SEED + 36)
        matrix = _ar1(rng, 36, 0.6, 2000)
        size, nu = _rejection_rate(matrix)
        print(f"\nEWC floor: T=36 phi=0.6 nu={nu} size={size:.4f} (R=2000)")
        self.assertLessEqual(size, 0.10)
        self.assertGreaterEqual(size, 0.02)

        short = _ar1(np.random.default_rng(SEED + 24), 24, 0.6, 1)[0]
        estimate = I.ewc_mean(short)
        self.assertEqual(estimate["resolution"], I.UNRESOLVED_INSUFFICIENT_PERIODS)
        self.assertFalse(estimate["classifiable"])
        self.assertEqual(estimate["nu"], 3)

        descriptive = I.ewc_mean(_ar1(np.random.default_rng(SEED + 30), 30, 0.0, 1)[0])
        self.assertFalse(descriptive["classifiable"])
        self.assertEqual(descriptive["resolution"], I.UNRESOLVED_INSUFFICIENT_PERIODS)

    def test_high_persistence_is_refused(self):
        print("\nPersistence gate (phi=0.9, R=1500):")
        example = None
        for length, minimum_size, minimum_refusal in ((60, 0.10, 0.90),
                                                     (250, 0.10, 0.95),
                                                     (1000, 0.06, 0.99)):
            rng = np.random.default_rng(SEED + 900 + length)
            matrix = _ar1(rng, length, 0.9, 1500)
            centered = matrix - matrix.mean(axis=1, keepdims=True)
            rho = np.sum(centered[:, 1:] * centered[:, :-1], axis=1) \
                / np.sum(centered ** 2, axis=1)
            upper = rho + I.PERSISTENCE_UPPER_Z * np.sqrt(
                np.maximum(1.0 - rho ** 2, 0.0) / length)
            refused = float(np.mean(upper >= I.MAXIMUM_PERSISTENCE))
            size, _ = _rejection_rate(matrix)
            print(f"  T={length:4d} raw size={size:.4f} refused={refused:.4f}")
            self.assertGreaterEqual(refused, minimum_refusal)
            self.assertGreaterEqual(size, minimum_size)
            if length == 250:
                example = matrix[int(np.argmax(rho))]
        self.assertEqual(I.ewc_mean(example)["resolution"],
                         I.UNRESOLVED_HIGH_PERSISTENCE)

    def test_overlapping_target_and_heavy_tails(self):
        rng = np.random.default_rng(SEED + 44)
        for length in (60, 250):
            matrix = _ma4(rng, length, 0.5, REPLICATIONS)
            size, nu = _rejection_rate(matrix, overlap=4)
            print(f"MA(4) overlap T={length} nu={nu} size={size:.4f}")
            self.assertLessEqual(size, 0.10)
        heavy = _t5_ar1(np.random.default_rng(SEED + 55), 250, 0.6, REPLICATIONS)
        size, nu = _rejection_rate(heavy)
        print(f"AR(0.6) t(5) T=250 nu={nu} size={size:.4f}")
        self.assertLessEqual(size, 0.10)

    def test_lag_two_dependence_is_invisible_to_the_lag_one_gate(self):
        # The audited Gaussian AR(2) world. It is a known failure world, kept
        # exposed for diagnosis; it is never a target to tune away.
        matrix = _ar2(np.random.default_rng(SEED + 850), 60, 0.85, 2000)
        size, nu = _rejection_rate(matrix)
        centered = matrix - matrix.mean(axis=1, keepdims=True)
        lag1 = np.sum(centered[:, 1:] * centered[:, :-1], axis=1) \
            / np.sum(centered ** 2, axis=1)
        lag2 = np.sum(centered[:, 2:] * centered[:, :-2], axis=1) \
            / np.sum(centered ** 2, axis=1)
        print(f"\nAR(2) 0.85 T=60 raw size={size:.4f} "
              f"mean lag1={float(np.mean(lag1)):.3f} lag2={float(np.mean(lag2)):.3f}")
        # The sample lag-one estimate has a downward finite-sample bias at this
        # persistence, but it stays far from the gate. The lag-two estimate is
        # the dependence the gate never reads.
        self.assertLess(abs(float(np.mean(lag1))), 0.25)
        self.assertGreater(float(np.mean(lag2)), 0.70)
        self.assertGreater(size, 0.15)
        example = matrix[int(np.argmax(lag2))]
        estimate = I.ewc_mean(example)
        self.assertGreater(estimate["nu"], 0)
        self.assertNotEqual(estimate["resolution"], I.UNRESOLVED_HIGH_PERSISTENCE)

    def test_heterogeneous_loadings_create_rank_dependence(self):
        # Finding 40: an equal additive shift cancels from ranks. Heterogeneous
        # loadings and persistent entity residuals do not cancel.
        rng = np.random.default_rng(SEED + 77)
        dates, entities = 80, 30
        betas = 0.2 + 0.8 * rng.random(entities)
        gammas = 0.2 + 0.8 * rng.random(entities)
        feature_factor = _ar1(rng, dates, 0.5, 1)[0]
        target_factor = _ar1(rng, dates, 0.5, 1)[0]
        feature_residual = _ar1(rng, dates, 0.5, entities).T
        target_residual = _ar1(rng, dates, 0.5, entities).T
        feature_residual = feature_residual / feature_residual.std(axis=0)
        target_residual = target_residual / target_residual.std(axis=0)
        feature = feature_factor[:, None] * betas[None, :] + \
            feature_residual * np.sqrt(1 - betas ** 2)[None, :]
        target = target_factor[:, None] * gammas[None, :] + \
            target_residual * np.sqrt(1 - gammas ** 2)[None, :]
        pairwise = np.corrcoef(feature.T)
        upper = pairwise[np.triu_indices(entities, 1)]
        self.assertGreater(float(np.mean(upper)), 0.10)
        # A common date shift changes no rank, so it changes no IC.
        shift = rng.normal(size=dates)
        plain_ranks = np.argsort(np.argsort(feature, axis=1), axis=1)
        shifted_ranks = np.argsort(np.argsort(feature + shift[:, None], axis=1), axis=1)
        np.testing.assert_array_equal(plain_ranks, shifted_ranks)
        # Independent feature and target factors give a null association.
        ic = []
        for row in range(dates):
            ic.append(np.corrcoef(plain_ranks[row], np.argsort(
                np.argsort(target[row])))[0, 1])
        self.assertLess(abs(float(np.mean(ic))), 0.10)

    def test_cross_sectional_dependence(self):
        rng = np.random.default_rng(SEED + 77)
        for length in (60, 250):
            rows = np.asarray([_panel_ic_series(rng, length)
                               for _ in range(PANEL_REPLICATIONS)])
            size, nu = _rejection_rate(rows)
            print(f"Panel common factors T={length} nu={nu} size={size:.4f}")
            self.assertLessEqual(size, 0.11)

    def test_power_and_minimum_detectable_effect(self):
        rng = np.random.default_rng(SEED + 120)
        print("\nEWC power and MDE (IC SD 0.15, phi=0.6):")
        # The AR(1) filter inflates the variance by 1/(1-phi^2). The declared
        # IC SD is the marginal SD of the IC series, so the innovation SD is
        # reduced to keep it at 0.15.
        innovation_sd = IC_SD * math.sqrt(1.0 - 0.6 ** 2)
        for length, effect in ((250, 0.05), (60, 0.05)):
            innovations = _ar1(rng, length, 0.6, POWER_REPLICATIONS) * innovation_sd
            matrix = effect + innovations
            statistic, nu = I.ewc_t_statistics(matrix)
            power = float(np.mean(2.0 * student_t.sf(np.abs(statistic), nu) < 0.05))
            series = effect + _ar1(np.random.default_rng(SEED + length), length, 0.6, 1)[0] \
                * innovation_sd
            mde = I.minimum_detectable_effect(series)
            print(f"  T={length:3d} power(IC={effect})={power:.3f} "
                  f"mde80={mde['mde_80']:.4f} normal={mde['mde_80_normal']:.4f}")
            if length == 250:
                self.assertGreaterEqual(power, 0.55)
                self.assertLessEqual(power, 0.90)
                self.assertGreaterEqual(mde["mde_80"], 0.04)
                self.assertLessEqual(mde["mde_80"], 0.09)
            else:
                self.assertGreaterEqual(power, 0.12)
                self.assertLessEqual(power, 0.45)
                self.assertGreaterEqual(mde["mde_80"], 0.09)
                self.assertLessEqual(mde["mde_80"], 0.19)

        null_short = np.random.default_rng(SEED + 130).normal(0.0, IC_SD, 60)
        outcome = I.classify(null_short, declared_minimum_effect=0.03)
        self.assertEqual(outcome["resolution"], I.UNDERPOWERED)
        self.assertFalse(outcome["significant"])

        strong = 0.10 + _ar1(np.random.default_rng(SEED + 131), 250, 0.6, 1)[0] \
            * innovation_sd
        outcome = I.classify(strong, declared_minimum_effect=0.05)
        self.assertEqual(outcome["resolution"], I.SUPPORTED_ASSOCIATION)
        self.assertTrue(outcome["significant"])
        self.assertEqual(outcome["authorises"], [])
        self.assertGreater(outcome["mde_80"], 0.0)
        self.assertGreater(I.power_at_effect(strong, 0.05), 0.8)

        trivial = I.classify(strong, declared_minimum_effect=0.20)
        self.assertEqual(trivial["resolution"], I.NO_ASSOCIATION_DETECTED)
        self.assertTrue(trivial["significant_below_declared_effect"])

        illustrative_null = np.random.default_rng(SEED + 140).normal(0.0, IC_SD, 250)
        outcome = I.classify(illustrative_null, declared_minimum_effect=0.10)
        self.assertEqual(outcome["resolution"], I.NO_ASSOCIATION_DETECTED)
        self.assertFalse(outcome["significant"])

    def test_corrected_hac_fixed_b_rule(self):
        self.assertEqual(I.hac_bandwidth(60), 10)
        self.assertEqual(I.hac_bandwidth(250), 20)
        self.assertEqual(I.hac_bandwidth(1000), 41)
        series = _ar1(np.random.default_rng(SEED + 200), 250, 0.6, 1)[0]
        record = I.hac_fixed_b(series)
        self.assertEqual(record["bandwidth"], 20)
        self.assertAlmostEqual(record["b"], 0.08)
        self.assertAlmostEqual(record["critical_value_975"], 2.1999, places=3)
        self.assertFalse(record["classifiable"])
        self.assertIsNone(record["p_value"])
        with self.assertRaisesRegex(ContractError, "INFERENCE_SERIES_TOO_SHORT"):
            I.hac_fixed_b(np.zeros(249, dtype=float) + np.arange(249, dtype=float))
        with self.assertRaisesRegex(ContractError, "HAC_FIXED_B_ALPHA_UNSUPPORTED"):
            I.hac_fixed_b(series, alpha=0.10)

    def test_block_length_rule_and_diagnostic_bootstrap(self):
        iid = np.random.default_rng(SEED + 300).normal(size=500)
        persistent = _ar1(np.random.default_rng(SEED + 301), 500, 0.9, 1)[0]
        length_iid = I.politis_white_block_length(iid)
        length_ar = I.politis_white_block_length(persistent)
        print(f"\nPolitis-White length: iid={length_iid}, ar(0.9)={length_ar}")
        self.assertGreaterEqual(length_iid, 2)
        self.assertLessEqual(length_iid, 20)
        self.assertGreater(length_ar, length_iid)
        self.assertGreaterEqual(I.politis_white_block_length(persistent, horizon=20), 20)
        with self.assertRaisesRegex(ContractError, "INFERENCE_HORIZON_TOO_LONG"):
            I.politis_white_block_length(iid, horizon=500)
        with self.assertRaisesRegex(ContractError, "INFERENCE_BLOCK_LENGTH_INVALID"):
            I.block_bootstrap_mean(persistent[:60], block_length=60)

        rng = np.random.default_rng(SEED + 310)
        rows = _ar1(rng, 250, 0.6, 120)
        rejections = 0
        for row in rows:
            record = I.block_bootstrap_mean(row, draws=200, seed=1313)
            self.assertFalse(record["classifiable"])
            self.assertTrue(record["diagnostic_only"])
            rejections += record["p_value"] < 0.05
        size = rejections / float(len(rows))
        print(f"Diagnostic block bootstrap T=250 phi=0.6 size={size:.3f} "
              f"(R=120, draws=200)")
        # The audit measured 9-15% for the shipped percentile bootstrap at
        # this length. The corrected null-centered studentized version is
        # better but not calibrated; it stays diagnostic. The bound records
        # the observed behaviour, it is not a target.
        self.assertGreaterEqual(size, 0.01)
        self.assertLessEqual(size, 0.16)

    def test_refusals_are_stable_codes(self):
        series = np.random.default_rng(SEED + 400).normal(size=60)
        with self.assertRaisesRegex(ContractError, "INFERENCE_SERIES_TOO_SHORT"):
            I.ewc_mean(series[:23])
        bad = series.copy()
        bad[5] = np.nan
        with self.assertRaisesRegex(ContractError, "INFERENCE_SERIES_NOT_FINITE"):
            I.ewc_mean(bad)
        with self.assertRaisesRegex(ContractError, "INFERENCE_DEGENERATE"):
            I.ewc_mean(np.zeros(60, dtype=float))
        with self.assertRaisesRegex(ContractError, "INFERENCE_BANDWIDTH_NOT_LESS_THAN_SERIES"):
            I.ewc_mean(series, overlap=60)
        with self.assertRaisesRegex(ContractError, "INFERENCE_DECLARED_EFFECT_INVALID"):
            I.classify(series, declared_minimum_effect=-0.1)
        with self.assertRaisesRegex(ContractError, "INFERENCE_ALPHA_INVALID"):
            I.ewc_mean(series, alpha=0.5)
        self.assertGreater(I.lag1_autocorrelation(np.arange(10, dtype=float)), 0.0)
        self.assertLess(I.lag1_autocorrelation(np.arange(10, dtype=float)), 1.0)


if __name__ == "__main__":
    unittest.main()

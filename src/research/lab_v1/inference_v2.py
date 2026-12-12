"""Dependence-aware inference V002 (WP-13).

The shipped rank-IC test is a small-b Newey-West mean with a free lag and a
t(n-1) reference. At the lengths the repository admits it rejects a true null
far too often: 16-20% at 24 periods under iid, 14% at 60 and 9.6% at 250 under
AR(1) 0.6. The circular block bootstrap is worse because its p-value is an
uncentered percentile, not a null test.

This module implements the replacement the audit specifies:

* **EWC** - the equal-weighted cosine test of Lazarus, Lewis, Stock and Watson
  (2018), equation (10). The centered series is projected on Type II cosines,
  the long-run variance is the average squared projection, and the reference is
  t with ``nu = max(1, floor(0.4 * T**(2/3)))`` degrees of freedom.
* **A classification floor of 36 periods.** 24-35 periods return an estimate
  marked descriptive and unresolved. Below 24 the call refuses.
* **A persistence gate.** The one-sided 95% upper bound of the lag-1
  autocorrelation must stay below 0.80 for classification. The point estimate is
  noisy at short T - at 60 periods, 37% of AR(1) 0.9 series have a point estimate
  below 0.8 - so the gate uses `rho + 1.645 * se(rho)`. EWC holds near 5-7%
  below that boundary and fails above it (about 10% at 0.8, 21% at 0.9, T=60). A
  larger bandwidth does not repair the failure, so the method refuses.
* **A minimum detectable effect.** Every result carries the 80% MDE under the
  estimated scale and the exact t reference, plus the normal-approximation MDE
  for comparison. A null below the MDE is ``UNDERPOWERED``, never
  ``NO_ASSOCIATION_DETECTED``.
* **Corrected helpers.** ``hac_fixed_b`` uses the LLSS bandwidth
  ``floor(1.3 * sqrt(T))`` and Kiefer-Vogelsang fixed-b critical values, and it
  refuses below 250 periods. ``block_bootstrap_mean`` uses a Politis-White
  automatic block length, a null-centered and studentized p-value, and is
  labelled diagnostic: it is not admitted to classification.

Claim boundary. These are estimators and refusals, not evidence about a market.
Every record carries ``authorises: []``. The calibration is synthetic; a real
IC series must report its own lag-1, dispersion and cross-sectional dependence.

References. Lazarus, Lewis, Stock & Watson (2018), "HAR Inference: Why Fixed
Smoothing Asymptotics are Useful", Quantitative Economics 9. Kiefer &
Vogelsang (2005), Econometrica 73. Politis & White (2004), Econometrica 72.
Cameron & Miller (2015), Journal of Human Resources 50. The 36-period floor and
the 0.8 persistence gate follow the independent challenge C2, which measured
EWC size at 7.3% at T=24 and 8.1% under MA(4) overlap.
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
from scipy.stats import nct
from scipy.stats import t as student_t

from .contracts_v003 import refuse

EWC_METHOD = "EWC"
HAC_FIXED_B_METHOD = "HAC_FIXED_B"
BLOCK_METHOD = "BLOCK_BOOTSTRAP_STUDENTIZED"

MINIMUM_DESCRIPTIVE_PERIODS = 24
MINIMUM_CLASSIFICATION_PERIODS = 36
MAXIMUM_PERSISTENCE = 0.80
PERSISTENCE_UPPER_Z = 1.6448536269514722
DEFAULT_ALPHA = 0.05
DEFAULT_POWER = 0.80
HAC_FIXED_B_MINIMUM_PERIODS = 250
EWC_BANDWIDTH_COEFFICIENT = 0.4
EWC_BANDWIDTH_EXPONENT = 2.0 / 3.0

SUPPORTED_ASSOCIATION = "SUPPORTED_ASSOCIATION"
NO_ASSOCIATION_DETECTED = "NO_ASSOCIATION_DETECTED"
UNDERPOWERED = "UNDERPOWERED"
UNRESOLVED_INSUFFICIENT_PERIODS = "UNRESOLVED_INSUFFICIENT_PERIODS"
UNRESOLVED_HIGH_PERSISTENCE = "UNRESOLVED_HIGH_PERSISTENCE"

RESOLUTIONS = frozenset({SUPPORTED_ASSOCIATION, NO_ASSOCIATION_DETECTED,
                         UNDERPOWERED, UNRESOLVED_INSUFFICIENT_PERIODS,
                         UNRESOLVED_HIGH_PERSISTENCE})
FINAL_RESOLUTIONS = frozenset({SUPPORTED_ASSOCIATION, NO_ASSOCIATION_DETECTED,
                               UNDERPOWERED})


def _check_alpha(alpha):
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool):
        refuse("INFERENCE_ALPHA_INVALID", str(alpha))
    if not 0.0 < float(alpha) < 0.5:
        refuse("INFERENCE_ALPHA_INVALID", f"{alpha} outside (0, 0.5)")


def _check_power(power):
    if not isinstance(power, (int, float)) or isinstance(power, bool):
        refuse("INFERENCE_POWER_INVALID", str(power))
    if not 0.5 <= float(power) < 1.0:
        refuse("INFERENCE_POWER_INVALID", f"{power} outside [0.5, 1)")


def _series(values, *, minimum=2):
    try:
        array = np.asarray(values, dtype=float).ravel()
    except (TypeError, ValueError):
        refuse("INFERENCE_SERIES_INVALID", "not a numeric sequence")
    if array.size < minimum:
        refuse("INFERENCE_SERIES_TOO_SHORT", f"{array.size} < {minimum}")
    if not np.all(np.isfinite(array)):
        refuse("INFERENCE_SERIES_NOT_FINITE", "a non-finite value is present")
    if float(np.ptp(array)) == 0.0:
        refuse("INFERENCE_DEGENERATE", "a constant series has no variance")
    return array


def lag1_autocorrelation(values):
    """The biased lag-1 autocorrelation, the gate statistic."""
    array = np.asarray(values, dtype=float).ravel()
    if array.size < 3:
        refuse("INFERENCE_SERIES_TOO_SHORT", f"{array.size} < 3")
    centered = array - float(array.mean())
    denominator = float(np.dot(centered, centered))
    if denominator <= 0.0:
        refuse("INFERENCE_DEGENERATE", "a constant series has no autocorrelation")
    return float(np.dot(centered[1:], centered[:-1]) / denominator)


def ewc_bandwidth(n, *, overlap=0):
    """The declared EWC rule: floor(0.4 T^(2/3)), applied to non-overlapping decisions."""
    if not isinstance(n, (int, np.integer)) or isinstance(n, bool) or n < 2:
        refuse("INFERENCE_SERIES_TOO_SHORT", str(n))
    if not isinstance(overlap, (int, np.integer)) or isinstance(overlap, bool) or overlap < 0:
        refuse("INFERENCE_OVERLAP_INVALID", str(overlap))
    nu = int(math.floor(EWC_BANDWIDTH_COEFFICIENT * float(n) ** EWC_BANDWIDTH_EXPONENT))
    nu = max(1, nu)
    if nu >= n or overlap >= n:
        refuse("INFERENCE_BANDWIDTH_NOT_LESS_THAN_SERIES", f"nu={nu}, n={n}")
    return nu


def _cosine_basis(n, nu):
    index = np.arange(n, dtype=float)
    orders = np.arange(1, nu + 1, dtype=float)[:, None]
    return math.sqrt(2.0 / n) * np.cos(np.pi * orders * (index + 0.5) / n)


def _ewc_core(values, *, overlap):
    array = _series(values, minimum=MINIMUM_DESCRIPTIVE_PERIODS)
    n = int(array.size)
    nu = ewc_bandwidth(n, overlap=overlap)
    mean = float(array.mean())
    centered = array - mean
    lambdas = _cosine_basis(n, nu) @ centered
    omega = float(np.mean(lambdas ** 2))
    if not math.isfinite(omega) or omega <= 0.0:
        refuse("INFERENCE_DEGENERATE", "the long-run variance is not positive")
    se = math.sqrt(omega / n)
    return array, n, nu, mean, se, mean / se


def ewc_mean(values, *, overlap=0, alpha=DEFAULT_ALPHA):
    """The EWC mean test, with its floor and persistence resolution.

    Below 24 periods the call refuses: no dependence-aware test is calibrated
    there. From 24 to 35 periods an estimate is returned but marked
    ``UNRESOLVED_INSUFFICIENT_PERIODS``. If the one-sided 95% upper bound of the
    lag-1 autocorrelation reaches 0.80, the result is
    ``UNRESOLVED_HIGH_PERSISTENCE``: the point estimate alone is too noisy at
    short T. Otherwise the record has no method-level resolution and
    ``classify`` decides the scientific outcome.
    """
    _check_alpha(alpha)
    array, n, nu, mean, se, statistic = _ewc_core(values, overlap=overlap)
    rho = float(np.dot((array - mean)[1:], (array - mean)[:-1])
                / float(np.dot(array - mean, array - mean)))
    p_value = float(2.0 * student_t.sf(abs(statistic), nu))
    critical_value = float(student_t.ppf(1.0 - float(alpha) / 2.0, nu))
    se_rho = math.sqrt(max(1.0 - rho * rho, 0.0) / n)
    rho_upper = rho + PERSISTENCE_UPPER_Z * se_rho
    resolution = None
    reasons = []
    if n < MINIMUM_CLASSIFICATION_PERIODS:
        # The short-series refusal comes first: a 30-period trend is both short
        # and persistent, and the actionable reason is that the test has no
        # calibrated power there.
        resolution = UNRESOLVED_INSUFFICIENT_PERIODS
        reasons.append(f"DESCRIPTIVE_ONLY:{n}<{MINIMUM_CLASSIFICATION_PERIODS}")
    elif rho_upper >= MAXIMUM_PERSISTENCE:
        resolution = UNRESOLVED_HIGH_PERSISTENCE
        reasons.append(f"PERSISTENCE_BOUND:{rho_upper:.4f}>={MAXIMUM_PERSISTENCE}")
    return {
        "method": EWC_METHOD,
        "n": n,
        "nu": nu,
        "dof": nu,
        "overlap": int(overlap),
        "mean": mean,
        "se": se,
        "t": float(statistic),
        "p_value": p_value,
        "alpha": float(alpha),
        "critical_value": critical_value,
        "lag1_autocorrelation": rho,
        "lag1_se": se_rho,
        "lag1_upper_bound": rho_upper,
        "minimum_classification_periods": MINIMUM_CLASSIFICATION_PERIODS,
        "maximum_persistence": MAXIMUM_PERSISTENCE,
        "resolution": resolution,
        "reasons": reasons,
        "classifiable": resolution is None,
        "authorises": [],
    }


def ewc_t_statistics(matrix, *, overlap=0):
    """Row-wise EWC t statistics for a calibration matrix of shape (draws, T).

    This exists so the Monte Carlo check uses exactly the production formula.
    It is not a second estimator.
    """
    values = np.asarray(matrix, dtype=float)
    if values.ndim != 2:
        refuse("INFERENCE_MATRIX_INVALID", "a two-dimensional matrix is required")
    if values.shape[1] < MINIMUM_DESCRIPTIVE_PERIODS:
        refuse("INFERENCE_SERIES_TOO_SHORT", str(values.shape[1]))
    if not np.all(np.isfinite(values)):
        refuse("INFERENCE_SERIES_NOT_FINITE", "a non-finite value is present")
    n = int(values.shape[1])
    nu = ewc_bandwidth(n, overlap=overlap)
    centered = values - values.mean(axis=1, keepdims=True)
    lambdas = centered @ _cosine_basis(n, nu).T
    omega = np.mean(lambdas ** 2, axis=1)
    se = np.sqrt(omega / n)
    with np.errstate(divide="ignore", invalid="ignore"):
        statistic = np.divide(values.mean(axis=1), se)
    return statistic, nu


def _power_at(effect, se, dof, alpha):
    if se <= 0.0:
        return 0.0
    critical = float(student_t.ppf(1.0 - float(alpha) / 2.0, dof))
    noncentrality = float(effect) / se
    return float(nct.sf(critical, dof, noncentrality)
                 + nct.cdf(-critical, dof, noncentrality))


def power_at_effect(values, effect, *, overlap=0, alpha=DEFAULT_ALPHA):
    """Power of the EWC test at a declared effect, under the estimated scale."""
    estimate = ewc_mean(values, overlap=overlap, alpha=alpha)
    return _power_at(float(effect), estimate["se"], estimate["dof"], float(alpha))


def minimum_detectable_effect(values, *, overlap=0, alpha=DEFAULT_ALPHA,
                              power=DEFAULT_POWER):
    """The smallest effect the EWC test detects at the declared power.

    ``mde_80`` solves the exact noncentral t power under the EWC se and t_nu
    reference. ``mde_80_normal`` is the audit's normal approximation
    ``(z_{1-alpha/2} + z_power) * sqrt(LRV / T)`` with an AR(1) LRV; it is
    reported for comparison and is not the gate.
    """
    _check_alpha(alpha)
    _check_power(power)
    estimate = ewc_mean(values, overlap=overlap, alpha=alpha)
    se, dof = estimate["se"], estimate["dof"]
    low, high = 0.0, max(se * 8.0, 1e-9)
    for _ in range(80):
        middle = (low + high) / 2.0
        if _power_at(middle, se, dof, float(alpha)) < float(power):
            low = middle
        else:
            high = middle
    array = np.asarray(values, dtype=float)
    rho = estimate["lag1_autocorrelation"]
    bounded = min(max(rho, 0.0), 0.95)
    variance = float(np.var(array, ddof=1))
    long_run = variance * (1.0 + bounded) / (1.0 - bounded)
    multiplier = (NormalDist().inv_cdf(1.0 - float(alpha) / 2.0)
                  + NormalDist().inv_cdf(float(power)))
    normal_mde = multiplier * math.sqrt(max(long_run, 0.0) / array.size)
    return {
        "method": EWC_METHOD,
        "n": estimate["n"],
        "nu": estimate["nu"],
        "alpha": float(alpha),
        "power": float(power),
        "mde_80": float(high),
        "mde_80_normal": float(normal_mde),
        "se": se,
        "dof": dof,
        "lag1_autocorrelation": rho,
        "normal_approximation_is_a_screen": True,
        "authorises": [],
    }


def classify(values, *, declared_minimum_effect, overlap=0, alpha=DEFAULT_ALPHA,
             power=DEFAULT_POWER):
    """Classify one IC series. Association only; never a causal claim.

    The result is one of ``SUPPORTED_ASSOCIATION``, ``NO_ASSOCIATION_DETECTED``,
    ``UNDERPOWERED``, ``UNRESOLVED_INSUFFICIENT_PERIODS`` or
    ``UNRESOLVED_HIGH_PERSISTENCE``. A significant result below the declared
    minimum effect is recorded as ``NO_ASSOCIATION_DETECTED`` with
    ``significant_below_declared_effect: true``; the effect is too small to
    carry the claim even though the test rejects.
    """
    if not isinstance(declared_minimum_effect, (int, float)) \
            or isinstance(declared_minimum_effect, bool):
        refuse("INFERENCE_DECLARED_EFFECT_INVALID", str(declared_minimum_effect))
    if not 0.0 <= float(declared_minimum_effect) <= 1.0:
        refuse("INFERENCE_DECLARED_EFFECT_INVALID",
               f"{declared_minimum_effect} outside [0, 1]")
    estimate = ewc_mean(values, overlap=overlap, alpha=alpha)
    mde = minimum_detectable_effect(values, overlap=overlap, alpha=alpha, power=power)
    significant = bool(estimate["p_value"] < float(alpha) and estimate["mean"] > 0.0)
    below_declared = bool(estimate["mean"] < float(declared_minimum_effect))
    if estimate["resolution"] is not None:
        resolution = estimate["resolution"]
    elif significant and not below_declared:
        resolution = SUPPORTED_ASSOCIATION
    elif mde["mde_80"] > float(declared_minimum_effect):
        resolution = UNDERPOWERED
    else:
        resolution = NO_ASSOCIATION_DETECTED
    return {
        **estimate,
        **{key: value for key, value in mde.items()
           if key not in {"method", "n", "nu", "alpha", "power", "se", "dof",
                          "lag1_autocorrelation", "authorises"}},
        "declared_minimum_effect": float(declared_minimum_effect),
        "significant": significant,
        "significant_below_declared_effect": bool(significant and below_declared),
        "resolution": resolution,
        "classifiable": resolution in FINAL_RESOLUTIONS,
        "claim": "ASSOCIATION_ONLY",
        "authorises": [],
    }


def hac_bandwidth(n):
    """The LLSS rule for a Newey-West bandwidth: floor(1.3 sqrt(T))."""
    if not isinstance(n, (int, np.integer)) or isinstance(n, bool) or n < 2:
        refuse("INFERENCE_SERIES_TOO_SHORT", str(n))
    return max(1, int(math.floor(1.3 * math.sqrt(float(n)))))


def hac_fixed_b(values, *, overlap=0, alpha=0.05):
    """Newey-West with the LLSS bandwidth and a Kiefer-Vogelsang fixed-b test.

    This helper is retained for comparison and for historical runs. It refuses
    below 250 periods, has no free lag, and is never admitted to classification:
    the fixed-b 97.5% critical value is the cubic of Kiefer & Vogelsang (2005,
    Table I) for the Bartlett kernel, so only a 5% decision is defined here.
    """
    _check_alpha(alpha)
    if float(alpha) != 0.05:
        refuse("HAC_FIXED_B_ALPHA_UNSUPPORTED", f"{alpha}; the cubic is for 0.05")
    array = _series(values, minimum=HAC_FIXED_B_MINIMUM_PERIODS)
    n = int(array.size)
    bandwidth = min(max(hac_bandwidth(n), int(overlap)), n - 1)
    mean = float(array.mean())
    centered = array - mean
    variance = float(np.dot(centered, centered) / n)
    for lag in range(1, bandwidth + 1):
        gamma = float(np.dot(centered[lag:], centered[:-lag]) / n)
        variance += 2.0 * (1.0 - lag / float(bandwidth)) * gamma
    if not math.isfinite(variance) or variance <= 0.0:
        refuse("INFERENCE_DEGENERATE", "the HAC variance is not positive")
    se = math.sqrt(variance / n)
    statistic = mean / se
    fraction = bandwidth / float(n)
    critical = (1.9600 + 2.9694 * fraction + 0.4160 * fraction ** 2
                - 0.5324 * fraction ** 3)
    return {
        "method": HAC_FIXED_B_METHOD,
        "n": n,
        "bandwidth": bandwidth,
        "b": fraction,
        "mean": mean,
        "se": se,
        "t": float(statistic),
        "critical_value_975": float(critical),
        "significant": bool(abs(statistic) > critical),
        "p_value": None,
        "alpha": 0.05,
        "minimum_periods": HAC_FIXED_B_MINIMUM_PERIODS,
        "classifiable": False,
        "note": "Fixed-b decision at 5%; no free lag; not admitted to classification.",
        "authorises": [],
    }


def politis_white_block_length(values, *, horizon=1, maximum=None):
    """The Politis-White (2004) flat-top automatic block length.

    The rule is used only by the diagnostic bootstrap. It is raised to the
    target horizon so that overlapping targets are not split inside a block.
    """
    array = _series(values, minimum=8)
    if not isinstance(horizon, (int, np.integer)) or isinstance(horizon, bool) or horizon < 1:
        refuse("INFERENCE_HORIZON_INVALID", str(horizon))
    n = int(array.size)
    if int(horizon) >= n:
        refuse("INFERENCE_HORIZON_TOO_LONG", f"horizon={horizon}, n={n}")
    maximum_lag = min(n - 1, int(math.ceil(math.sqrt(n))) + 1)
    centered = array - array.mean()
    gamma = [float(np.dot(centered[lag:], centered[:n - lag]) / n)
             for lag in range(maximum_lag + 1)]
    window_limit = 2 * maximum_lag

    def window(lag):
        lag = abs(lag)
        if lag <= window_limit / 2:
            return 1.0
        if lag <= window_limit:
            return 2.0 * (1.0 - lag / window_limit)
        return 0.0

    numerator = 2.0 * sum(window(lag) * lag * gamma[lag]
                          for lag in range(1, maximum_lag + 1))
    denominator = (4.0 / 3.0) * (gamma[0] + 2.0 * sum(
        window(lag) * gamma[lag] for lag in range(1, maximum_lag + 1)))
    if denominator <= 0.0 or numerator == 0.0:
        length = int(math.ceil(n ** (1.0 / 3.0)))
    else:
        length = int(math.ceil((2.0 * numerator ** 2 / denominator) ** (1.0 / 3.0)
                               * n ** (1.0 / 3.0)))
    length = max(length, int(horizon), 2)
    ceiling = n - 1 if maximum is None else min(int(maximum), n - 1)
    if ceiling < 2:
        refuse("INFERENCE_BLOCK_LENGTH_INVALID", f"ceiling={ceiling}")
    return min(length, ceiling)


def block_bootstrap_mean(values, *, block_length=None, draws=2000, seed=0,
                         horizon=1, alpha=DEFAULT_ALPHA):
    """Null-centered, studentized moving-block bootstrap of the mean.

    The observed statistic is the EWC t. Each draw resamples contiguous blocks
    of the centered series and recomputes the same EWC statistic. The p-value is
    ``(1 + #{|t*| >= |t|}) / (draws + 1)``. The block length is the
    Politis-White rule unless the caller declares one.

    The result is ``classifiable: False``. The audit found the shipped percentile
    bootstrap uncalibrated at high persistence; this corrected version is a
    diagnostic until a calibration on the licensed panel justifies more.
    """
    _check_alpha(alpha)
    array = _series(values, minimum=MINIMUM_DESCRIPTIVE_PERIODS)
    if not isinstance(draws, (int, np.integer)) or isinstance(draws, bool) or draws < 100:
        refuse("INFERENCE_DRAWS_INVALID", str(draws))
    if not isinstance(seed, (int, np.integer)) or isinstance(seed, bool) or seed < 0:
        refuse("INFERENCE_SEED_INVALID", str(seed))
    n = int(array.size)
    declared_length = block_length
    if block_length is None:
        block_length = politis_white_block_length(array, horizon=horizon)
    if not isinstance(block_length, (int, np.integer)) or isinstance(block_length, bool):
        refuse("INFERENCE_BLOCK_LENGTH_INVALID", str(block_length))
    block_length = int(block_length)
    if not 2 <= block_length < n:
        refuse("INFERENCE_BLOCK_LENGTH_INVALID", f"{block_length} outside [2, {n})")
    target_overlap = max(0, int(horizon) - 1)
    estimate = ewc_mean(array, overlap=target_overlap, alpha=alpha)
    nu = ewc_bandwidth(n, overlap=target_overlap)
    basis = _cosine_basis(n, nu)
    centered = array - array.mean()
    rng = np.random.default_rng(int(seed))
    blocks = int(math.ceil(n / block_length))
    observed = abs(estimate["t"])
    extreme = 0
    for _ in range(int(draws)):
        starts = rng.integers(0, n, size=blocks)
        sample = np.concatenate([np.take(centered, np.arange(start, start + block_length),
                                         mode="wrap") for start in starts])[:n]
        mean = float(sample.mean())
        omega = float(np.mean((basis @ sample) ** 2))
        if omega <= 0.0:
            extreme += 1
            continue
        statistic = mean / math.sqrt(omega / n)
        if abs(statistic) >= observed:
            extreme += 1
    p_value = (1.0 + extreme) / (int(draws) + 1.0)
    return {
        "method": BLOCK_METHOD,
        "n": n,
        "block_length": block_length,
        "block_length_rule": ("DECLARED" if declared_length is not None else "POLITIS_WHITE"),
        "draws": int(draws),
        "seed": int(seed),
        "nu": nu,
        "t_observed": float(estimate["t"]),
        "p_value": float(p_value),
        "alpha": float(alpha),
        "classifiable": False,
        "diagnostic_only": True,
        "note": "Null-centered studentized block bootstrap; not admitted to classification.",
        "authorises": [],
    }

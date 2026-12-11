"""Pre-declared sequential monitoring of a frozen paper strategy.

The design is fixed when the strategy is frozen: the information fractions, the
one-sided alpha, the spending family and the stopping rule. The assessment then
uses the frozen expectation and its frozen standard deviation, so no realised
dispersion is used to set the test. A boundary crossing is a review trigger, not
proof that an economic mechanism failed.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import chi2, norm

from . import BANNER, MONITORING_SCHEMA
from .contract import BattleError, need, strategy_hash
from src.research.spec import digest

GRID = np.linspace(-8.0, 8.0, 2001)
SPENDING_RHO = {"OBRIEN_FLEMING": 3.0, "POCOCK": 1.0}


def spending(fraction, alpha, method):
    """Lan-DeMets power-family spending: ``alpha * t ** rho``.

    ``rho = 3`` is a conservative early-look approximation to O'Brien-Fleming;
    ``rho = 1`` is the Pocock-like uniform spend. The cumulative spend at the
    final look is exactly ``alpha``.
    """
    need(method in SPENDING_RHO, "SPENDING_METHOD")
    need(0.0 < fraction <= 1.0, "INFORMATION_FRACTION")
    need(0.0 < alpha <= 0.5, "ALPHA")
    return float(alpha * fraction ** SPENDING_RHO[method])


def _boundary_from_density(density, target):
    cumulative = np.concatenate(([0.0], np.cumsum((density[1:] + density[:-1]) * 0.5
                                                  * np.diff(GRID))))
    total = float(cumulative[-1])
    need(target < total, "BOUNDARY_INFEASIBLE")
    return float(np.interp(target, cumulative, GRID))


def boundaries(fractions, alpha, method="OBRIEN_FLEMING"):
    """Exact group-sequential critical values for independent increments.

    The joint law of the standardised statistics is multivariate normal with
    ``corr(Z_i, Z_j) = sqrt(t_i / t_j)``. The density recursion below integrates
    that law on a fixed grid with no random component, so the design is
    reproducible byte for byte.
    """
    need(isinstance(fractions, (list, tuple)) and 1 <= len(fractions) <= 10, "FRACTIONS")
    need(all(0 < value <= 1 for value in fractions), "FRACTIONS")
    need(all(right > left for left, right in zip(fractions, fractions[1:])), "FRACTIONS_ORDER")
    need(abs(fractions[-1] - 1.0) <= 1e-12, "FRACTIONS_LAST")
    density = norm.pdf(GRID)
    previous_critical = None
    out = []
    for index, fraction in enumerate(fractions):
        target = 1.0 - spending(fraction, alpha, method)
        if index == 0:
            critical = _boundary_from_density(density, target)
        else:
            rho = math.sqrt(fractions[index - 1] / fraction)
            scale = math.sqrt(1 - rho ** 2)
            conditional = norm.pdf((GRID[:, None] - rho * GRID[None, :]) / scale) / scale
            conditional *= (GRID[1] - GRID[0])
            keep = GRID <= previous_critical
            density = density[keep] @ conditional[:, keep].T
            critical = _boundary_from_density(density, target)
        out.append({"information_fraction": float(fraction),
                    "alpha_spent_cumulative": spending(fraction, alpha, method),
                    "critical_value": critical})
        previous_critical = critical
    return out


def plan(strategy):
    """The pre-declared design, recomputed from the frozen review rules."""
    review = strategy["review"]
    total = review["max_observations"]
    looks = []
    for fraction in review["looks"]:
        observations = int(round(fraction * total))
        if observations < review["min_observations"]:
            continue
        if looks and observations <= looks[-1]["information_observations"]:
            continue
        looks.append({"information_fraction": fraction, "information_observations": observations})
    need(looks, "NO_VALID_LOOK")
    need(looks[-1]["information_observations"] == total, "LAST_LOOK_NOT_FULL")
    fractions = [item["information_fraction"] for item in looks]
    critical = boundaries(fractions, review["alpha"], review["spending"])
    for item, value in zip(looks, critical):
        item.update(value)
    return {"schema": MONITORING_SCHEMA + "_PLAN", "banner": BANNER,
            "strategy_id": strategy["strategy_id"],
            "strategy_state_hash": strategy_hash(strategy),
            "alpha": review["alpha"], "spending": review["spending"],
            "stop_rule": review["stop_rule"], "metric": review["metric"],
            "expectation": review["expectation"], "looks": looks,
            "note": ("One-sided deterioration test of the mean net return against the frozen "
                     "expectation. The boundary controls the family-wise error over the declared "
                     "looks; it is not evidence about an economic mechanism."),
            "authorises": []}


def _dependence(daily):
    """Descriptive dependence diagnostics for the declared test.

    The boundary assumes independent increments and the frozen standard
    deviation. Neither assumption is tested by the boundary itself, so the
    realised series is summarised beside it. A high autocorrelation or a
    realised variance far from the declared one means the nominal alpha is not
    the error rate of this test on this series.
    """
    values = np.asarray(daily, dtype=float)
    n = values.size
    result = {"n": int(n), "lag1_autocorrelation": None, "ljung_box_p": None,
              "ljung_box_lags": None, "ljung_box_statistic": None}
    if n < 4:
        return result
    centered = values - values.mean()
    variance = float(np.dot(centered, centered) / n)
    if variance <= 0:
        return result
    result["lag1_autocorrelation"] = float(np.dot(centered[1:], centered[:-1])
                                           / np.dot(centered, centered))
    lags = max(1, min(5, n // 5))
    statistic, terms = 0.0, 0.0
    for lag in range(1, lags + 1):
        denominator = float(np.dot(centered, centered))
        rho = float(np.dot(centered[lag:], centered[:-lag]) / denominator)
        terms += rho * rho / (n - lag)
    statistic = n * (n + 2) * terms
    result["ljung_box_lags"] = lags
    result["ljung_box_statistic"] = float(statistic)
    result["ljung_box_p"] = float(chi2.sf(statistic, lags))
    return result


def assess(strategy, paper):
    """Evaluate the declared looks once on one forward paper run."""
    need(isinstance(paper, dict) and isinstance(paper.get("daily"), list), "PAPER_RESULT")
    state_hash = strategy_hash(strategy)
    # A paper result must belong to this exact frozen state. Otherwise one
    # strategy's forward path could be monitored and fed to memory as another's.
    need(paper.get("strategy_state_hash") == state_hash, "MONITORING_STRATEGY_MISMATCH")
    review = strategy["review"]
    design = plan(strategy)
    daily = [float(row["net_return"]) for row in paper["daily"]]
    need(len(daily) >= 2, "TOO_FEW_PAPER_DAYS")
    expected = float(review["expectation"]["mean_daily"])
    sd = float(review["expectation"]["sd_daily"])
    look_rows, decision, crossed = [], "NO_DECISION_YET", None
    for item in design["looks"]:
        count = item["information_observations"]
        if count > len(daily):
            look_rows.append({**item, "evaluated": False})
            continue
        mean = float(np.mean(daily[:count]))
        statistic = (mean - expected) / (sd / math.sqrt(count))
        crossed_here = statistic <= -item["critical_value"]
        look_rows.append({**item, "evaluated": True, "observed_mean": mean,
                          "statistic": statistic, "crossed": crossed_here,
                          "unadjusted_one_sided_p": float(norm.cdf(statistic))})
        if crossed_here and crossed is None:
            crossed = item
            decision = "STOP_ACCRUAL" if review["stop_rule"] == "STOP_ACCRUAL" else "REVIEW_ONLY_ALERT"
            break
    evaluated = [row for row in look_rows if row["evaluated"]]
    if evaluated and crossed is None:
        decision = "CONTINUE"
    realised_sd = float(np.std(daily, ddof=1)) if len(daily) > 1 else None
    dependence = _dependence(daily)
    dependence["declared_sd_daily"] = sd
    dependence["realised_sd_daily"] = realised_sd
    dependence["sd_ratio"] = realised_sd / sd if realised_sd is not None else None
    dependence["nominal_alpha_valid_only_under"] = [
        "independent daily increments",
        "the declared standard deviation",
        "the declared observation count",
    ]
    return {"schema": MONITORING_SCHEMA, "banner": BANNER,
            "strategy_id": strategy["strategy_id"],
            "strategy_state_hash": state_hash,
            # S10-F09: a boundary crossing is a declared review alert. It is
            # not a significance test and no alpha is estimated from returns.
            "alert_only": True, "significance": "NOT_CLAIMED",
            "boundary_interpretation": "ALERT_NOT_SIGNIFICANCE",
            "dependence_mode": "DESCRIPTIVE_DEFERRED",
            "paper_strategy_state_hash": paper.get("strategy_state_hash"),
            "paper_result_sha256": paper.get("result_sha256"),
            "declared_alpha": review["alpha"], "declared_spending": review["spending"],
            "declared_stop_rule": review["stop_rule"], "metric": review["metric"],
            "expectation": review["expectation"], "looks": look_rows,
            "looks_evaluated": len(evaluated), "looks_pending": len(look_rows) - len(evaluated),
            "decision": decision,
            "crossed_at": crossed["information_observations"] if crossed else None,
            "realised_mean": float(np.mean(daily)) if daily else None,
            "realised_sd": realised_sd,
            "dependence": dependence,
            "note": ("A crossing is a pre-declared review trigger. It is not proof that the "
                     "mechanism failed, it cannot edit the strategy, and a new configuration "
                     "must be frozen separately with a stated supersession reason. The "
                     "nominal alpha is exact only under the declared independence and "
                     "variance; the dependence diagnostics are descriptive."),
            "authorises": []}


def finalise(assessment):
    """Add the assessment hash without changing the assessment body."""
    body = {key: value for key, value in assessment.items() if key != "assessment_sha256"}
    body["assessment_sha256"] = digest(body)
    return body

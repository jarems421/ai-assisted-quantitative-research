"""Proper scoring, calibration and selective-reporting accounting.

Every score here is a penalty: lower is better. The proper rules are the
continuous ranked probability score (CRPS), the pinball (quantile) score and
the Brier score. Two rules are deliberately asymmetric with the rest of the
repository: no pooled score is reported across different subjects or horizons,
and a family is always reported whole, with its declared size and its
best-minus-mean gap, so a best member cannot stand in for the family.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import kstest, norm

from . import BANNER, FORECAST_SCHEMA_V2, SCOREBOARD_SCHEMA
from .contract import BattleError, need


def pinball(level, quantile, observed):
    """Pinball loss without the factor of two."""
    need(0 < level < 1, "PINBALL_LEVEL")
    return (observed - quantile) * level if observed >= quantile else (quantile - observed) * (1 - level)


def quantile_score(level, quantile, observed):
    """The quantile score, twice the pinball loss. The median equals the MAE."""
    return 2.0 * pinball(level, quantile, observed)


def quantile_grid(quantiles):
    """The probability grid a quantile forecast declares, rounded for identity.

    The grid is part of a forecast's identity: two quantile forecasts on
    different grids define different discrete distributions, and their CRPS
    values are not comparable.
    """
    need(isinstance(quantiles, list) and len(quantiles) >= 3, "QUANTILES_TOO_FEW")
    return tuple(round(float(item["level"]), 12) for item in quantiles)


def quantile_grid_sha256(quantiles):
    """Short stable label for one probability grid."""
    from src.research.spec import digest
    return digest([round(value, 12) for value in quantile_grid(quantiles)])[:16]


def _antiderivative(moment, constant, slope, positive):
    """One branch of ``2 * integral of the pinball loss`` over an interval."""
    t2, t3 = moment * moment, moment * moment * moment
    if positive:
        return 2.0 * (constant * t2 / 2.0 + slope * t3 / 3.0)
    return 2.0 * (constant * t2 / 2.0 - constant * moment + slope * t3 / 3.0
                  - slope * t2 / 2.0)


def _segment(left, right, q_left, q_right, observed):
    """``2 * integral of rho_tau(y - Q(tau)) dtau`` over one linear segment.

    ``Q`` is the piecewise-linear quantile function, so the integrand is a
    piecewise quadratic in the probability level and the integral is exact.
    """
    if right <= left:
        return 0.0
    step = (q_right - q_left) / (right - left)
    constant = observed - q_left + step * left
    slope = -step
    points = [left, right]
    if slope != 0.0:
        crossing = -constant / slope
        if left < crossing < right:
            points = [left, crossing, right]
    total = 0.0
    for low, high in zip(points, points[1:]):
        middle = (low + high) / 2.0
        positive = (constant + slope * middle) >= 0.0
        total += (_antiderivative(high, constant, slope, positive)
                  - _antiderivative(low, constant, slope, positive))
    return total


def crps_quantiles(quantiles, observed):
    """CRPS of the predictive distribution a quantile grid defines.

    The exact identity is ``CRPS = 2 * integral_0^1 rho_tau(y - Q(tau)) dtau``
    over the quantile function ``Q``. A quantile forecast supplies ``Q`` only at
    its declared levels, so ``Q`` is taken as linear between them and flat
    outside them. On each segment the integrand is piecewise quadratic, so the
    integral is evaluated exactly rather than by the equal-weighted sample
    formula ``mean|x_i - y| - sum_ij |x_i - x_j| / (2k^2)``.

    That sample formula treats the quantile values as an equally weighted
    sample of the predictive distribution. They are not one: a quantile at level
    ``tau`` represents the probability interval around ``tau``, and an unequal
    grid represents unequal masses. For equally spaced levels the two agree to
    first order; on a normal grid of 199 levels the difference is about
    1.6e-3 at the median against 5.7e-6 for this integral.
    """
    levels = quantile_grid(quantiles)
    need(all(right > left for left, right in zip(levels, levels[1:])), "QUANTILE_LEVEL_ORDER")
    values = [float(item["value"]) for item in quantiles]
    need(all(right >= left - 1e-12 for left, right in zip(values, values[1:])),
         "QUANTILE_VALUE_ORDER")
    total = _segment(0.0, levels[0], values[0], values[0], observed)
    for index in range(len(levels) - 1):
        total += _segment(levels[index], levels[index + 1], values[index], values[index + 1],
                          observed)
    total += _segment(levels[-1], 1.0, values[-1], values[-1], observed)
    return float(total)


def crps_normal(mean, sd, observed):
    """Closed-form CRPS of a normal forecast (Gneiting et al. 2005)."""
    need(sd > 0 and math.isfinite(sd), "NORMAL_SD")
    z = (observed - mean) / sd
    return float(sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / math.sqrt(math.pi)))


def normal_quantiles(mean, sd, levels):
    return [{"level": float(level), "value": float(norm.ppf(level, loc=mean, scale=sd))}
            for level in levels]


def standard_levels(count=199):
    """Equally spaced levels strictly inside (0, 1). Resolution, not weighting."""
    need(type(count) is int and 9 <= count <= 999, "LEVEL_COUNT")
    return [index / (count + 1) for index in range(1, count + 1)]


def crps_forecast(forecast, observed):
    representation = forecast["representation"]
    if representation == "QUANTILES":
        return crps_quantiles(forecast["quantiles"], observed)
    if representation == "NORMAL":
        return crps_normal(forecast["normal"]["mean"], forecast["normal"]["sd"], observed)
    if forecast.get("quantiles") is not None:
        return crps_quantiles(forecast["quantiles"], observed)
    if forecast.get("normal") is not None:
        return crps_normal(forecast["normal"]["mean"], forecast["normal"]["sd"], observed)
    return None


def brier(probability, outcome):
    need(0 <= probability <= 1, "BRIER_PROBABILITY")
    return float((probability - outcome) ** 2)


def pit_value(forecast, observed):
    """Probability integral transform: the predictive CDF at the observation.

    A calibrated forecast gives values that are uniform on (0, 1). Quantile
    forecasts interpolate it; the tails are clamped rather than extrapolated.
    """
    if forecast.get("normal") is not None:
        return float(norm.cdf(observed, loc=forecast["normal"]["mean"], scale=forecast["normal"]["sd"]))
    if forecast.get("quantiles") is not None:
        values = [float(item["value"]) for item in forecast["quantiles"]]
        levels = [float(item["level"]) for item in forecast["quantiles"]]
        return float(np.interp(observed, values, levels, left=0.0, right=1.0))
    return None


def ks_uniform(values):
    """Kolmogorov-Smirnov distance from Uniform(0, 1) and its p-value."""
    need(len(values) >= 2, "PIT_TOO_FEW")
    result = kstest(values, "uniform")
    return {"statistic": float(result.statistic), "p_value": float(result.pvalue), "n": len(values)}


def coverage(forecast, observed):
    """Empirical coverage of every central interval the forecast can express."""
    pairs = {}
    quantiles = forecast.get("quantiles")
    if quantiles is not None:
        by_level = {round(float(item["level"]), 12): float(item["value"]) for item in quantiles}
        for level in sorted(by_level):
            if level >= 0.5:
                continue
            upper = round(1 - level, 12)
            if upper in by_level:
                pairs[f"{level:.2f}-{upper:.2f}"] = int(by_level[level] <= observed <= by_level[upper])
    elif forecast.get("normal") is not None:
        mean, sd = forecast["normal"]["mean"], forecast["normal"]["sd"]
        for level in (0.05, 0.10, 0.25):
            lower = norm.ppf(level, loc=mean, scale=sd)
            upper = norm.ppf(1 - level, loc=mean, scale=sd)
            pairs[f"{level:.2f}-{1 - level:.2f}"] = int(lower <= observed <= upper)
    return pairs


def spearman(left, right):
    """Spearman rank correlation without assuming a distribution."""
    a, b = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
    need(a.shape == b.shape and a.ndim == 1 and a.size >= 2, "SPEARMAN_SHAPE")
    if np.all(a == a[0]) or np.all(b == b[0]):
        return None
    ranks_a = _ranks(a)
    ranks_b = _ranks(b)
    return float(np.corrcoef(ranks_a, ranks_b)[0, 1])


def _ranks(values):
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    ranks[order] = np.arange(len(values), dtype=float)
    # Average ties so a constant column cannot fake a perfect rank.
    unique, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    sums = np.zeros(len(unique))
    for index, rank in zip(inverse, ranks):
        sums[index] += rank
    averaged = sums / counts
    return averaged[inverse]


def rank_ic(forecast, observation):
    scores = {item["entity"]: float(item["score"]) for item in forecast["ranking"]}
    realized = observation.get("realized_map") or {}
    common = sorted(set(scores) & set(realized))
    need(len(common) >= 2, "RANK_IC_COVERAGE")
    value = spearman([scores[name] for name in common], [realized[name] for name in common])
    return {"ic": value, "n": len(common), "missing_entities": len(set(scores) - set(common))}


def score_forecast(forecast, observation):
    """One forecast against one observed outcome. No pooling happens here."""
    need(isinstance(forecast, dict) and isinstance(observation, dict), "SCORE_OBJECT")
    representation = forecast["representation"] if forecast.get("schema") == FORECAST_SCHEMA_V2 else "POINT"
    if observation.get("status", "OBSERVED") != "OBSERVED":
        return {"representation": representation, "status": "MISSING",
                "reason": observation.get("reason"), "loss": None}
    if representation == "RANKING":
        result = rank_ic(forecast, observation)
        # Negated IC keeps one convention: every reported loss is better when lower.
        loss = None if result["ic"] is None else -result["ic"]
        return {"representation": representation, "status": "OBSERVED", **result, "loss": loss}
    observed = float(observation["realized"])
    if representation == "DIRECTION":
        probability = float(forecast["direction"]["probability"])
        threshold = float(forecast["direction"]["threshold"])
        outcome = 1 if observed > threshold else 0
        return {"representation": representation, "status": "OBSERVED", "outcome": outcome,
                "brier": brier(probability, outcome),
                "hit": int((probability >= 0.5) == bool(outcome)),
                "loss": brier(probability, outcome)}
    point = forecast.get("point")
    if point is None and forecast.get("schema") != FORECAST_SCHEMA_V2:
        point = forecast.get("forecast")
    if point is None and forecast.get("normal") is not None:
        point = forecast["normal"]["mean"]
    if point is None and forecast.get("quantiles") is not None:
        median = min(forecast["quantiles"], key=lambda item: abs(float(item["level"]) - 0.5))
        point = median["value"]
    need(point is not None, "POINT_OR_DISTRIBUTION_REQUIRED")
    error = observed - float(point)
    result = {"representation": representation, "status": "OBSERVED", "error": error,
              "absolute_error": abs(error), "squared_error": error * error,
              "hit": int((float(point) >= 0) == (observed >= 0))}
    crps = crps_forecast(forecast, observed)
    if crps is not None:
        result["crps"] = crps
        result["loss"] = crps
        if representation == "QUANTILES":
            result["crps_basis"] = "QUANTILE_GRID_INTEGRAL"
            result["quantile_levels"] = len(forecast["quantiles"])
        else:
            result["crps_basis"] = "CLOSED_FORM_NORMAL"
    else:
        result["loss"] = abs(error)
    pit = pit_value(forecast, observed)
    if pit is not None:
        result["pit"] = pit
    intervals = coverage(forecast, observed)
    if intervals:
        result["coverage"] = intervals
    return result


def _mean(values):
    values = [value for value in values if value is not None]
    return float(np.mean(values)) if values else None


def _group_key(forecast):
    """Identity of one scorable population.

    The fixture keeps synthetic and live forecasts apart. The subject and
    horizon keep different questions apart. The representation keeps an MAE
    away from a CRPS. The quantile grid keeps two quantile forecasts that
    define different discrete distributions apart, because their CRPS values
    are not comparable and must not be averaged into one number.
    """
    horizon = forecast.get("horizon_days")
    if horizon is None:
        horizon = (np.datetime64(forecast["horizon_end"]) - np.datetime64(forecast["as_of"])).astype(int)
    grid = None
    if forecast.get("representation") == "QUANTILES" and forecast.get("quantiles"):
        grid = quantile_grid_sha256(forecast["quantiles"])
    return (forecast["fixture"], forecast["subject"], int(horizon),
            forecast["representation"], grid)


def scoreboard(pairs, *, fixture=None, strategy_state_hash=None):
    """Score every observed forecast, grouped by fixture, subject and horizon.

    ``strategy_state_hash`` scopes the board to one frozen strategy. A board
    without that scope is refused by ``export.build``, so a document cannot
    borrow another strategy's evidence.
    """
    need(isinstance(pairs, list), "PAIRS")
    groups, items, missing, families = {}, [], [], {}
    for pair in pairs:
        forecast = pair["forecast"]
        if fixture is not None and forecast.get("fixture") != fixture:
            continue
        if strategy_state_hash is not None and forecast.get("strategy_state_hash") != strategy_state_hash:
            continue
        family_name = forecast.get("family_id")
        family = None
        if family_name is not None:
            family = families.setdefault(family_name, {
                "family_id": family_name, "family_kind": forecast.get("family_kind"),
                "declared_size": forecast.get("family_size"), "members": 0, "scored": 0,
                "missing": 0, "losses": [], "representations": set(), "level_sets": set()})
            family["members"] += 1
            family["representations"].add(forecast["representation"])
            if forecast["representation"] == "QUANTILES":
                family["level_sets"].add(tuple(float(item["level"]) for item in forecast["quantiles"]))
        if pair["status"] != "OBSERVED":
            if family is not None:
                family["missing"] += 1
            missing.append({"forecast_id": forecast["forecast_id"], "family_id": family_name,
                            "subject": forecast["subject"], "reason": pair["observation"].get("reason")})
            continue
        scored = score_forecast(forecast, pair["observation"])
        items.append({"forecast_id": forecast["forecast_id"], "family_id": family_name,
                      "family_kind": forecast.get("family_kind"),
                      "family_size": forecast.get("family_size"),
                      "group": list(_group_key(forecast)),
                      "representation": forecast["representation"], "scored": scored})
        if family is not None:
            family["scored"] += 1
            if scored.get("loss") is not None:
                family["losses"].append(scored["loss"])
        groups.setdefault(_group_key(forecast), []).append(scored)
    summaries = []
    for (fixture_name, subject, horizon, representation, grid), rows in sorted(
            groups.items(), key=lambda item: str(item[0])):
        observed = [row for row in rows if row["status"] == "OBSERVED"]
        if not observed:
            continue
        intervals = {}
        for row in observed:
            for name, value in (row.get("coverage") or {}).items():
                intervals.setdefault(name, []).append(value)
        pit_values = [row["pit"] for row in observed if row.get("pit") is not None]
        summary = {
            "fixture": fixture_name, "subject": subject, "horizon_days": horizon,
            "representation": representation,
            "quantile_grid_sha256": (grid if representation == "QUANTILES" else None),
            "n": len(observed), "bias": _mean([row.get("error") for row in observed]),
            "mae": _mean([row.get("absolute_error") for row in observed]),
            "rmse": (math.sqrt(_mean([row.get("squared_error") for row in observed]))
                     if any(row.get("squared_error") is not None for row in observed) else None),
            "crps": _mean([row.get("crps") for row in observed]),
            "hit_rate": _mean([row.get("hit") for row in observed]),
            "brier": _mean([row.get("brier") for row in observed]),
            "mean_ic": _mean([row.get("ic") for row in observed]),
            "coverage": {name: _mean(values) for name, values in sorted(intervals.items())},
            "pit": None,
        }
        if len(pit_values) >= 2:
            summary["pit"] = ks_uniform(pit_values)
        if representation == "RANKING":
            ics = [row["ic"] for row in observed if row.get("ic") is not None]
            if len(ics) >= 2:
                mean_ic = float(np.mean(ics))
                sd = float(np.std(ics, ddof=1))
                summary["mean_ic"] = mean_ic
                summary["ic_t_stat"] = mean_ic / (sd / math.sqrt(len(ics))) if sd > 0 else None
                summary["ic_positive_share"] = float(np.mean([value > 0 for value in ics]))
        if representation == "QUANTILES":
            summary["quantile_levels"] = sorted(
                {row.get("quantile_levels") for row in observed
                 if row.get("quantile_levels") is not None})
        summaries.append(summary)
    family_rows = []
    for family in families.values():
        losses = family.pop("losses")
        representations = sorted(family.pop("representations"))
        level_sets = sorted(family.pop("level_sets"))
        comparable = len(representations) == 1 and (not level_sets or len(level_sets) == 1)
        reason = None
        if not comparable:
            reason = ("REPRESENTATIONS_DIFFER" if len(representations) > 1
                      else "QUANTILE_LEVELS_DIFFER")
        declared = family["declared_size"]
        family_rows.append({
            **family, "representations": representations,
            "quantile_levels": [len(levels) for levels in level_sets] or None,
            "comparable": comparable, "comparability": reason,
            "mean_loss": _mean(losses) if comparable else None,
            "best_loss": min(losses) if losses and comparable else None,
            "worst_loss": max(losses) if losses and comparable else None,
            "best_minus_mean": ((min(losses) - float(np.mean(losses)))
                                if losses and comparable else None),
            "complete": declared is not None and family["members"] == declared})
    pooled = None
    pooled_reason = None
    if len(summaries) == 1:
        pooled = summaries[0]
    elif len(summaries) > 1:
        pooled_reason = "NOT_POOLED_ACROSS_SUBJECTS_OR_HORIZONS"
    return {"schema": SCOREBOARD_SCHEMA, "banner": BANNER,
            "scope": {"fixture": fixture, "strategy_state_hash": strategy_state_hash},
            "groups": summaries, "items": items, "missing": missing,
            "families": sorted(family_rows, key=lambda item: item["family_id"]),
            "pooled": pooled, "pooled_reason": pooled_reason,
            "note": ("Lower loss is better. CRPS, pinball and Brier are proper rules. "
                     "A missing outcome stays counted, never dropped. A family reports a "
                     "gap only when its members share one representation and one "
                     "quantile grid. Quantile CRPS integrates the quantile function "
                     "over the declared probability grid."),
            "authorises": []}

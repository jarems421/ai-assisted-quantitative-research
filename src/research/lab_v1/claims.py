"""Claim grade and programme-level error control (WP-04).

A result states the strongest claim its design can support. The grade is
declared before the run and enters the approved plan hash.

``EXPLORATORY``
    May produce ``EXPLORATORY_CONFIRMED``. It may never produce ``CONFIRMED``.
``CONFIRMATORY``
    Needs a bound Level A packet hash, a power of at least 0.8 at the declared
    minimum detectable effect (MDE), at least 36 IC periods and a one-use
    confirmation. It may produce ``CONFIRMED``.

The MDE is a design quantity, not a result. It is computed before the run from
a declared dispersion and period count, or declared with its basis.
``UNDERPOWERED`` describes an inadequate design (too few periods or missing
design facts), never a small observed effect.

The conductor spends a summable alpha budget over registered attempts.
Benjamini-Hochberg is available for a fixed batch only.

This module grants no authority and drafts no study packet.
"""
from __future__ import annotations

import math
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json

from . import LabError, need

GRADES = ("EXPLORATORY", "CONFIRMATORY")
STATUSES = ("CONFIRMED", "EXPLORATORY_CONFIRMED", "SUPPORTED_BELOW_DECLARED_EFFECT",
            "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE",
            "EVIDENCE_AGAINST_DECLARED_MAGNITUDE", "MAGNITUDE_UNCERTAIN",
            "REJECTED", "UNDERPOWERED", "NOT_COMPUTED")
SUCCESS_STATUSES = ("CONFIRMED", "EXPLORATORY_CONFIRMED")
PACKET_SCHEMAS = ("LEVEL_A_READINESS_V001", "LEVEL_A_STUDY_PACKET_V001")
METHODS = ("BENJAMINI_HOCHBERG", "HIERARCHICAL_GATE", "ALPHA_SPENDING")
DEFAULT_Q = 0.10
MIN_POWER = 0.8
MIN_PERIODS = 36
HASH = 64


def _z(value):
    """Inverse standard-normal CDF for the declared power and alpha."""
    # Acklam's rational approximation, accurate to about 1e-9 over (0, 1).
    if not 0.0 < value < 1.0:
        need(False, "CLAIM_PROBABILITY")
    p = value
    a = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
    b = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00)
    low, high = 0.02425, 1 - 0.02425
    if p < low:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > high:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _normal_cdf(value):
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def mde(sigma, periods, *, power=MIN_POWER, alpha=0.05):
    """The smallest detectable effect for a two-sided one-sample test.

    ``sigma`` is the per-period dispersion of the estimate, in the same units
    as the effect. ``periods`` is the usable period count. The result is a
    design quantity and carries no observed data.
    """
    need(type(periods) is int and periods >= 2, "CLAIM_PERIODS")
    need(type(sigma) in (int, float) and math.isfinite(float(sigma)) and sigma > 0,
         "CLAIM_SIGMA")
    need(type(power) in (int, float) and 0.5 <= float(power) < 1.0, "CLAIM_POWER")
    need(type(alpha) in (int, float) and 0.0 < float(alpha) < 0.5, "CLAIM_ALPHA")
    value = (_z(1 - alpha / 2) + _z(power)) * float(sigma) / math.sqrt(periods)
    return {"metric": "RANK_IC", "value": round(value, 12),
            "basis": "COMPUTED_BEFORE_RUN",
            "sigma": float(sigma), "periods": periods,
            "power": float(power), "alpha": float(alpha)}


def power(effect, sigma, periods, *, alpha=0.05):
    """Approximate power of the same test at a declared effect.

    Used to check a declaration, never to promote a result after the run.
    """
    need(type(effect) in (int, float) and math.isfinite(float(effect)) and effect > 0,
         "CLAIM_EFFECT")
    need(type(sigma) in (int, float) and math.isfinite(float(sigma)) and sigma > 0,
         "CLAIM_SIGMA")
    need(type(periods) is int and periods >= 2, "CLAIM_PERIODS")
    need(type(alpha) in (int, float) and 0.0 < float(alpha) < 0.5, "CLAIM_ALPHA")
    statistic = float(effect) * math.sqrt(periods) / float(sigma)
    return round(_normal_cdf(statistic - _z(1 - alpha / 2)), 12)


def _value(block, where):
    need(isinstance(block, dict), where)
    value = block.get("value")
    need(type(value) in (int, float) and math.isfinite(float(value)) and value > 0,
         f"{where}_VALUE")
    need(isinstance(block.get("basis"), str) and block["basis"].strip(),
         f"{where}_BASIS")
    need(isinstance(block.get("metric"), str) and block["metric"].strip(),
         f"{where}_METRIC")
    return {"metric": block["metric"], "value": float(value),
            "basis": block["basis"].strip()}


def bind_packet(base, packet):
    """Bind one Level A packet by content. A label is not evidence."""
    need(isinstance(packet, dict) and set(packet) == {"path", "sha256"},
         "PACKET_MISSING")
    relative = packet.get("path")
    need(isinstance(relative, str) and relative.strip(), "PACKET_MISSING")
    need(isinstance(packet.get("sha256"), str) and len(packet["sha256"]) == HASH
         and all(character in "0123456789abcdef" for character in packet["sha256"]),
         "PACKET_HASH_MISMATCH")
    from . import contracts_v003 as K
    path = K.safe_relative(Path(base), relative)
    need(path.is_file(), "PACKET_MISSING")
    actual = hash_file(path)
    need(actual == packet["sha256"], "PACKET_HASH_MISMATCH")
    body = read_json(path)
    need(isinstance(body, dict) and body.get("schema") in PACKET_SCHEMAS,
         "PACKET_MISSING:LEVEL_A_SCHEMA")
    return {"path": relative, "sha256": actual, "schema": body["schema"]}


def declaration(rules, base=None):
    """Validate and normalise the declared claim rules.

    A historical manifest without a claim block keeps the exploratory default.
    A confirmatory declaration must bind a packet and declare its design facts.
    """
    need(isinstance(rules, dict), "CLAIM_RULES")
    grade = rules.get("claim_grade", "EXPLORATORY")
    need(grade in GRADES, "CLAIM_GRADE")
    value = {"claim_grade": grade}
    mde_block = rules.get("mde")
    if mde_block is not None:
        value["mde"] = _value(mde_block, "CLAIM_MDE")
    power_value = rules.get("power")
    if power_value is not None:
        need(type(power_value) in (int, float) and math.isfinite(float(power_value))
             and 0.0 < float(power_value) <= 1.0, "CLAIM_POWER")
        value["power"] = float(power_value)
    periods = rules.get("ic_periods")
    if periods is not None:
        need(type(periods) is int and 1 <= periods <= 100000, "CLAIM_PERIODS")
        value["ic_periods"] = periods
    control = rules.get("error_control")
    if control is not None:
        value["error_control"] = _control(control)
    if grade != "CONFIRMATORY":
        return value
    need(base is not None, "PACKET_MISSING")
    value["packet"] = bind_packet(base, rules.get("packet"))
    need(value.get("mde") is not None, "CLAIM_GRADE_UNSUPPORTED:MDE")
    need(value.get("power") is not None and value["power"] >= MIN_POWER,
         "CLAIM_GRADE_UNSUPPORTED:POWER")
    need(value.get("ic_periods") is not None and value["ic_periods"] >= MIN_PERIODS,
         "CLAIM_GRADE_UNSUPPORTED:PERIODS")
    need(value.get("error_control") is not None,
         "CLAIM_GRADE_UNSUPPORTED:FDR_NOT_DECLARED")
    return value


def _control(value):
    need(isinstance(value, dict) and set(value) <= {"method", "q"}, "FDR_NOT_DECLARED")
    method = value.get("method")
    need(method in METHODS, "FDR_NOT_DECLARED")
    q = value.get("q", DEFAULT_Q)
    need(type(q) in (int, float) and 0.0 < float(q) < 0.5, "FDR_NOT_DECLARED")
    return {"method": method, "q": float(q)}


def plan_block(rules):
    """The declared claim facts that enter the approved plan hash.

    Only a declared key is included, so a historical manifest without the block
    keeps its historical hash.
    """
    block = {}
    for key in ("mde", "power", "ic_periods", "packet", "error_control"):
        if rules.get(key) is not None:
            block[key] = rules[key]
    return block


def confirmation_status(grade, stage_pass, observed, mde_value, periods, ci=None):
    """The one status a confirmation may carry under the declared grade.

    A small observed effect never becomes ``UNDERPOWERED``. The design facts
    decide power; the observed estimate decides only whether the confirmed
    claim reaches the declared effect. When a dependence-aware interval is
    supplied, only a lower bound at or above the threshold earns ``CONFIRMED``.
    A point estimate alone is explicitly not confidence support for the
    declared magnitude.
    """
    need(grade in GRADES, "CLAIM_GRADE")
    if not stage_pass:
        return "REJECTED"
    if grade == "EXPLORATORY":
        return "EXPLORATORY_CONFIRMED"
    need(mde_value is not None and type(mde_value) in (int, float) and mde_value > 0,
         "CLAIM_GRADE_UNSUPPORTED:MDE")
    need(type(periods) is int and periods >= MIN_PERIODS,
         "CLAIM_GRADE_UNSUPPORTED:PERIODS")
    if observed is None or not isinstance(observed, (int, float)) or not math.isfinite(observed):
        return "NOT_COMPUTED"
    reading = mde_assessment(observed, mde_value, ci)
    if reading["ci_95"] is None:
        # Historical callers without an interval retain the point-estimate
        # rule; a new campaign passes a dependence-aware interval.
        if abs(float(observed)) < float(mde_value):
            return "SUPPORTED_BELOW_DECLARED_EFFECT"
        return "CONFIRMED"
    if reading["status"] == "CONFIDENCE_SUPPORTED_ABOVE_DECLARED_EFFECT":
        return "CONFIRMED"
    if reading["status"] == "EVIDENCE_AGAINST_DECLARED_EFFECT":
        return "EVIDENCE_AGAINST_DECLARED_MAGNITUDE"
    if reading["status"] == "POINT_ESTIMATE_REACHES_DECLARED_EFFECT":
        return "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE"
    if reading["status"] == "MAGNITUDE_UNCERTAIN":
        return "MAGNITUDE_UNCERTAIN"
    if abs(float(observed)) < float(mde_value):
        return "SUPPORTED_BELOW_DECLARED_EFFECT"
    return "CONFIRMED"


def confirmation_status_v004(grade, stage_pass, observed, mde_value, periods):
    """The historical V004 rule, kept only to re-derive frozen confirmations.

    It labels a passing estimate below the MDE ``UNDERPOWERED``. That is the
    defect the V005 rule corrects; do not use this function for a new run.
    """
    need(grade in GRADES, "CLAIM_GRADE")
    if not stage_pass:
        return "REJECTED"
    if grade == "EXPLORATORY":
        if (mde_value is not None and observed is not None
                and isinstance(observed, (int, float)) and math.isfinite(observed)
                and abs(float(observed)) < float(mde_value)):
            return "UNDERPOWERED"
        return "EXPLORATORY_CONFIRMED"
    need(mde_value is not None and type(mde_value) in (int, float) and mde_value > 0,
         "CLAIM_GRADE_UNSUPPORTED:MDE")
    need(type(periods) is int and periods >= MIN_PERIODS,
         "CLAIM_GRADE_UNSUPPORTED:PERIODS")
    if observed is None or not isinstance(observed, (int, float)) or not math.isfinite(observed):
        return "UNDERPOWERED"
    return "CONFIRMED" if abs(float(observed)) >= float(mde_value) else "UNDERPOWERED"


def mde_assessment(observed, mde_value, ci=None, *, power=None,
                   minimum_power=MIN_POWER):
    """Separate prospective power, point estimate and interval evidence.

    ``mde_value`` is the declared minimum detectable effect, not a minimum
    economically meaningful effect. A point estimate above it is not evidence
    that the underlying effect exceeds it. Only a lower confidence bound above
    the threshold supports that magnitude; an upper bound below it is evidence
    against that magnitude. Prospective power is reported separately and never
    inferred from the observed effect.
    """
    need(type(mde_value) in (int, float) and math.isfinite(float(mde_value))
         and float(mde_value) > 0, "CLAIM_MDE")
    design_power = None
    power_status = "POWER_NOT_COMPUTED"
    if power is not None:
        need(type(power) in (int, float) and math.isfinite(float(power))
             and 0 <= float(power) <= 1, "CLAIM_POWER")
        design_power = float(power)
        power_status = ("UNDERPOWERED_DESIGN" if design_power < float(minimum_power)
                        else "PROSPECTIVELY_POWERED")
    if observed is None or type(observed) not in (int, float) or not math.isfinite(float(observed)):
        return {"status": "UNRESOLVED", "observed": None, "mde": float(mde_value),
                "ci_95": ci, "design_power": design_power,
                "power_status": power_status,
                "effect_threshold_kind": "DECLARED_MINIMUM_DETECTABLE_EFFECT",
                "authorises": []}
    estimate, mde = float(observed), float(mde_value)
    low = high = None
    if isinstance(ci, (list, tuple)) and len(ci) == 2 \
            and all(type(x) in (int, float) and math.isfinite(float(x)) for x in ci):
        low, high = sorted((float(ci[0]), float(ci[1])))
    if low is not None and low >= mde:
        status = "CONFIDENCE_SUPPORTED_ABOVE_DECLARED_EFFECT"
    elif high is not None and high < mde:
        status = "EVIDENCE_AGAINST_DECLARED_EFFECT"
    elif abs(estimate) >= mde:
        status = "POINT_ESTIMATE_REACHES_DECLARED_EFFECT"
    elif high is not None or low is not None:
        status = "MAGNITUDE_UNCERTAIN"
    elif abs(estimate) < mde:
        status = "POINT_ESTIMATE_BELOW_DECLARED_EFFECT"
    else:
        status = "UNRESOLVED"
    return {"status": status, "observed": estimate, "mde": mde,
            "ci_95": [low, high] if low is not None else None,
            "signed_estimate": estimate >= 0, "design_power": design_power,
            "power_status": power_status,
            "effect_threshold_kind": "DECLARED_MINIMUM_DETECTABLE_EFFECT",
            "authorises": []}


def programme_threshold(q, index):
    """The alpha available to registered attempt ``index``."""
    need(type(index) is int and index >= 1, "PROGRAMME_INDEX")
    need(type(q) in (int, float) and 0.0 < float(q) <= DEFAULT_Q,
         "PROGRAMME_ALPHA")
    return float(q) / (index * (index + 1))


def power_at_programme_threshold(effect, sigma, periods, q, index):
    """Prospective power at the alpha this registered attempt will receive."""
    return power(effect, sigma, periods, alpha=programme_threshold(q, index))


def check_status(grade, status):
    """Refuse an exploratory result that claims a confirmatory label."""
    need(status in STATUSES, "CLAIM_STATUS")
    if grade == "EXPLORATORY":
        need(status not in ("CONFIRMED",), "CLAIM_GRADE_UNSUPPORTED:CONFIRMED")
    return status


def bh_adjust(p_values, q=DEFAULT_Q):
    """Benjamini-Hochberg adjusted p-values at one declared q.

    The input order is preserved in ``rows``. Adjusted p-values are monotone and
    capped at 1. A raw p is used as recorded; no value is repaired.
    """
    need(isinstance(p_values, (list, tuple)) and p_values, "FDR_VALUES")
    need(type(q) in (int, float) and 0.0 < float(q) < 0.5, "FDR_NOT_DECLARED")
    raw = []
    for value in p_values:
        need(type(value) in (int, float) and math.isfinite(float(value))
             and 0.0 <= float(value) <= 1.0, "FDR_VALUE")
        raw.append(float(value))
    m = len(raw)
    ordered = sorted(range(m), key=lambda index: (raw[index], index))
    adjusted = [1.0] * m
    running = 1.0
    for rank in range(m, 0, -1):
        index = ordered[rank - 1]
        candidate = raw[index] * m / rank
        running = min(running, candidate)
        adjusted[index] = min(1.0, running)
    rows = [{"raw_p": raw[index], "rank": ordered.index(index) + 1,
             "adjusted_p": round(adjusted[index], 12),
             "rejected": adjusted[index] <= float(q)} for index in range(m)]
    return {"method": "BENJAMINI_HOCHBERG", "q": float(q), "m": m,
            "rejected": sum(1 for row in rows if row["rejected"]),
            "rows": rows}


def programme_control(p_values, q=DEFAULT_Q, method="BENJAMINI_HOCHBERG"):
    """Retrospective fixed-batch diagnostic. Never use for sequential promotion."""
    need(method in METHODS, "FDR_NOT_DECLARED")
    need(method != "ALPHA_SPENDING", "USE_SEQUENTIAL_CONTROL")
    if method == "HIERARCHICAL_GATE":
        need(isinstance(p_values, (list, tuple)) and p_values, "FDR_VALUES")
        rows = []
        for index, value in enumerate(p_values):
            need(type(value) in (int, float) and 0.0 <= float(value) <= 1.0, "FDR_VALUE")
            rows.append({"raw_p": float(value), "adjusted_p": float(value),
                         "rejected": float(value) <= float(q)})
        return {"method": method, "q": float(q), "m": len(rows),
                "rejected": sum(1 for row in rows if row["rejected"]), "rows": rows}
    return bh_adjust(p_values, q)


def sequential_control(raw_p, index, q=DEFAULT_Q):
    """Spend a summable budget in registration order, including failed attempts."""
    need(type(index) is int and index >= 1, "PROGRAMME_INDEX")
    need(type(q) in (float, int) and 0 < q <= DEFAULT_Q, "PROGRAMME_ALPHA")
    need(raw_p is None or (type(raw_p) in (int, float) and 0 <= raw_p <= 1), "FDR_VALUE")
    adjusted = None if raw_p is None else min(1.0, raw_p * index * (index + 1))
    passed = adjusted is not None and adjusted <= q
    return {"method": "ALPHA_SPENDING", "q": q, "m": index, "raw_p": raw_p,
            "threshold": q / (index * (index + 1)), "adjusted_p": adjusted,
            "scope": "REGISTERED_ATTEMPTS", "rejected": int(passed),
            "programme_gate": "PASS" if passed else "FAIL"}


def p_value(result):
    """Read the recorded dependence-aware p-value from a Whetstone result."""
    metrics = ((result or {}).get("analysis") or {}).get("metrics") or {}
    method = metrics.get("ic_inference")
    if isinstance(method, str) and method in ("EWC", "HAC", "BLOCK_BOOTSTRAP"):
        if method == "EWC" and str(metrics.get("ic_ewc_resolution")).startswith("UNRESOLVED"):
            return None
        key = {"EWC": "ic_p_value_ewc", "HAC": "ic_p_value_hac",
               "BLOCK_BOOTSTRAP": "ic_p_value_block"}[method]
        value = metrics.get(key)
        if type(value) not in (float, int) or not 0 <= value <= 1:
            return None
        if method == "BLOCK_BOOTSTRAP":
            # With B draws the smallest positive two-sided bootstrap p is 2/B.
            # A zero tail count is a resolution limit, not infinite precision.
            draws = metrics.get("ic_bootstrap_draws")
            if type(draws) is not int or draws < 2 or float(value) < 2.0 / draws:
                return None
        return float(value)
    for key in ("ic_p_value_hac", "ic_p_value_block"):
        value = metrics.get(key)
        if type(value) in (int, float) and math.isfinite(float(value)):
            return float(value)
    inference = metrics.get("ic_inference")
    if isinstance(inference, dict):
        value = inference.get("p_value")
        if type(value) in (int, float) and math.isfinite(float(value)):
            return float(value)
    value = metrics.get("ic_p_value")
    if type(value) in (int, float) and math.isfinite(float(value)):
        return float(value)
    return None


def paired_p_value(result):
    """Read the paired incremental-skill p-value, fail closed if unresolved."""
    metrics = ((result or {}).get("analysis") or {}).get("metrics") or {}
    resolution = metrics.get("paired_ic_difference_resolution")
    if isinstance(resolution, str) and resolution.startswith("UNRESOLVED"):
        return None
    value = metrics.get("paired_ic_difference_p")
    if type(value) in (int, float) and math.isfinite(float(value)) \
            and 0 <= float(value) <= 1:
        return float(value)
    return None


def joint_p_value(result):
    """Intersection-union p-value for predictive and incremental skill.

    The confirmation claim succeeds only when both one-sided tests succeed.
    ``max(p_primary, p_paired)`` is valid for that intersection when both
    components are valid and test the same direction. A missing component
    fails closed. The programme alpha-spending threshold is unchanged.
    """
    primary = p_value(result)
    paired = paired_p_value(result)
    if primary is None or paired is None:
        return None
    return max(primary, paired)


def effect_ci(result):
    """Return the interval compatible with the declared inference method."""
    metrics = ((result or {}).get("analysis") or {}).get("metrics") or {}
    method = metrics.get("ic_inference")
    if method == "EWC" and isinstance(metrics.get("ic_ci_95_ewc"), (list, tuple)):
        return list(metrics["ic_ci_95_ewc"]), "EWC_T_INTERVAL"
    if method == "BLOCK_BOOTSTRAP" and isinstance(metrics.get("ic_ci_95_block"), (list, tuple)):
        return list(metrics["ic_ci_95_block"]), "BLOCK_BOOTSTRAP"
    if method == "HAC" and isinstance(metrics.get("ic_ci_95_hac"), (list, tuple)):
        return list(metrics["ic_ci_95_hac"]), "HAC_T_INTERVAL"
    if isinstance(metrics.get("ic_ci_95"), (list, tuple)):
        return list(metrics["ic_ci_95"]), "IID_BOOTSTRAP_FALLBACK"
    return None, "NOT_COMPUTED"


def observed_effect(result):
    metrics = ((result or {}).get("analysis") or {}).get("metrics") or {}
    for key in ("mean_rank_ic", "rank_ic"):
        value = metrics.get(key)
        if type(value) in (int, float) and math.isfinite(float(value)):
            return float(value)
    return None


def ic_periods(result):
    metrics = ((result or {}).get("analysis") or {}).get("metrics") or {}
    value = metrics.get("ic_periods")
    return int(value) if type(value) is int else None


__all__ = ["GRADES", "STATUSES", "SUCCESS_STATUSES", "MIN_POWER", "MIN_PERIODS",
           "mde", "power", "declaration", "plan_block", "bind_packet",
           "confirmation_status", "confirmation_status_v004", "mde_assessment",
           "programme_threshold", "power_at_programme_threshold", "check_status",
           "bh_adjust", "programme_control", "p_value", "paired_p_value",
           "joint_p_value", "effect_ci", "observed_effect", "ic_periods"]

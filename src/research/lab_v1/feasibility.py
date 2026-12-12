"""Deterministic feasibility for confirmation and PBO designs.

This module does not simulate a signal and does not estimate power from a
result. It answers two structural questions before a campaign spends any
stage run:

1. How many non-overlapping out-of-sample IC periods can the declared
   confirmation panel supply at a declared horizon?
2. Can every declared comparison family ever meet the PBO minimum?

The confirmation geometry mirrors the V002 conductor: six test windows at
35%, 45%, 55%, 65%, 75% and 85% of the panel, the first five eight dates wide
and the last extending to the panel end. EWC tests use one date per horizon,
so the usable period count is the test-date count divided by the horizon.
"""
from __future__ import annotations

import math

from . import LabError, need

FRACTIONS = (0.35, 0.45, 0.55, 0.65, 0.75, 0.85)
WIDTH = 8
MINIMUM_CONFIRMATION_PERIODS = 36
STATUSES = ("STRUCTURALLY_INCAPABLE", "STRUCTURALLY_FEASIBLE_UNDERPOWERED",
            "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED", "ADEQUATELY_POWERED",
            "UNRESOLVED")


def confirmation_windows(panel_days):
    """The conductor's V002 test windows as half-open date index ranges."""
    need(type(panel_days) is int and panel_days >= 6, "FEASIBILITY_PANEL_DAYS")
    windows, previous_end = [], -1
    for fraction in FRACTIONS:
        start = int(panel_days * fraction)
        if start >= panel_days - 1:
            continue
        end = panel_days - 1 if fraction == 0.85 else min(start + WIDTH - 1,
                                                         panel_days - 1)
        if start >= end or start <= previous_end:
            continue
        windows.append((start, end))
        previous_end = end
    return windows


def confirmation_test_days(panel_days):
    windows = confirmation_windows(panel_days)
    return sum(end - start + 1 for start, end in windows)


def usable_ic_periods(panel_days, horizon, *, inference="EWC"):
    """Non-overlapping IC periods from the declared windows."""
    need(type(horizon) is int and 1 <= horizon <= 2520, "FEASIBILITY_HORIZON")
    days = confirmation_test_days(panel_days)
    if inference != "EWC":
        return days
    return int(math.ceil(days / horizon))


def minimum_panel_days(horizon, *, minimum_periods=MINIMUM_CONFIRMATION_PERIODS,
                       inference="EWC"):
    """The shortest panel whose declared windows supply the period floor."""
    need(type(minimum_periods) is int and minimum_periods >= 2,
         "FEASIBILITY_MINIMUM_PERIODS")
    for days in range(6, 200001):
        if usable_ic_periods(days, horizon, inference=inference) >= minimum_periods:
            return days
    return None


def assess_confirmation(panel_days, horizon, *, inference="EWC",
                       minimum_periods=MINIMUM_CONFIRMATION_PERIODS,
                       effect=None, sigma=None, alpha=0.05, power=0.8):
    """Classify a confirmation design without using any observed outcome."""
    need(inference in {"EWC", "HAC", "BLOCK_BOOTSTRAP", "IID"},
         "FEASIBILITY_INFERENCE")
    days = confirmation_test_days(panel_days)
    usable = usable_ic_periods(panel_days, horizon, inference=inference)
    required_days = minimum_panel_days(horizon, minimum_periods=minimum_periods,
                                       inference=inference)
    value = {
        "panel_days": panel_days, "test_days": days, "horizon": horizon,
        "inference": inference, "usable_ic_periods": usable,
        "minimum_periods": minimum_periods,
        "minimum_panel_days": required_days,
        "target_maturity_days": horizon,
        "windows": confirmation_windows(panel_days),
        "authorises": [],
    }
    if inference == "EWC" and usable < minimum_periods:
        value.update({"status": "STRUCTURALLY_INCAPABLE",
                      "reason": f"USABLE_PERIODS:{usable}<{minimum_periods}",
                      "shortfall_periods": minimum_periods - usable})
        return value
    if effect is None or sigma is None:
        value.update({"status": "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED",
                      "reason": "NO_EFFECT_OR_SIGMA_DECLARED"})
        return value
    from .claims import mde, power as design_power
    try:
        detectable = mde(float(sigma), usable, power=float(power), alpha=float(alpha))
        achieved = design_power(float(effect), float(sigma), usable, alpha=float(alpha))
    except LabError as error:
        value.update({"status": "UNRESOLVED", "reason": str(error)})
        return value
    value.update({"mde_80": detectable["value"], "design_power": achieved,
                  "declared_effect": float(effect), "sigma": float(sigma),
                  "alpha": float(alpha)})
    if float(effect) < detectable["value"]:
        value.update({"status": "STRUCTURALLY_FEASIBLE_UNDERPOWERED",
                      "reason": "DECLARED_EFFECT_BELOW_MDE"})
    else:
        value.update({"status": "ADEQUATELY_POWERED",
                      "reason": "DECLARED_EFFECT_AT_OR_ABOVE_MDE"})
    return value


def assess_pbo_families(groups, *, minimum_group=5):
    """Report which declared families can ever meet the survivor minimum.

    The result is structural. It makes no survival-probability forecast: the
    conductor builds a PBO group from strategies that reached Temper, so a
    sufficiently large declared family is necessary, not sufficient.
    """
    need(isinstance(groups, dict) and groups, "FEASIBILITY_PBO_GROUPS")
    need(type(minimum_group) is int and minimum_group >= 2, "FEASIBILITY_PBO_MINIMUM")
    rows, underfilled = [], {}
    for name, size in sorted(groups.items()):
        need(type(size) is int and size >= 0, "FEASIBILITY_PBO_SIZE")
        capable = size >= minimum_group
        if not capable:
            underfilled[name] = size
        rows.append({"comparison_family": name, "declared": size,
                     "minimum_group": minimum_group,
                     "structurally_capable": capable,
                     "shortfall": max(0, minimum_group - size)})
    return {
        "minimum_group": minimum_group,
        "survivor_dependency": "QUALIFICATION_REQUIRES_TEMPER_SURVIVORS",
        "all_families_structurally_capable": not underfilled,
        "underfilled": underfilled, "families": rows,
        "authorises": [],
    }

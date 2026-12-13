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
from functools import lru_cache

from . import LabError, need

FRACTIONS = (0.35, 0.45, 0.55, 0.65, 0.75, 0.85)
WIDTH = 8
MINIMUM_CONFIRMATION_PERIODS = 36
PAIRED_INFERENCE = "EWC"
# The paired incremental test carries the same classification floor as the
# primary test. A design with 24-35 shared dates can describe a paired IC but
# cannot support the confirmatory claim. Inference V002 keeps its separate
# 24-period floor for a descriptive estimate.
PAIRED_MINIMUM_PERIODS = MINIMUM_CONFIRMATION_PERIODS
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


def usable_periods_from_days(test_days, horizon, *, inference="EWC"):
    """Non-overlapping periods from an actual test-date count."""
    need(type(test_days) is int and test_days >= 0, "FEASIBILITY_TEST_DAYS")
    need(type(horizon) is int and 1 <= horizon <= 2520, "FEASIBILITY_HORIZON")
    if inference != "EWC":
        return test_days
    return int(math.ceil(test_days / horizon)) if test_days else 0


def usable_ic_periods(panel_days, horizon, *, inference="EWC"):
    """Non-overlapping IC periods from the declared windows."""
    return usable_periods_from_days(confirmation_test_days(panel_days), horizon,
                                    inference=inference)


@lru_cache(maxsize=256)
def minimum_panel_days(horizon, *, minimum_periods=MINIMUM_CONFIRMATION_PERIODS,
                       inference="EWC", paired_minimum_periods=PAIRED_MINIMUM_PERIODS):
    """The shortest panel whose declared windows supply every mandatory test."""
    need(type(minimum_periods) is int and minimum_periods >= 2,
         "FEASIBILITY_MINIMUM_PERIODS")
    need(type(paired_minimum_periods) is int and paired_minimum_periods >= 2,
         "FEASIBILITY_PAIRED_MINIMUM")
    for days in range(6, 200001):
        primary = usable_ic_periods(days, horizon, inference=inference)
        paired = usable_ic_periods(days, horizon, inference=PAIRED_INFERENCE)
        if primary >= minimum_periods and paired >= paired_minimum_periods:
            return days
    return None


def assess_confirmation(panel_days, horizon, *, inference="EWC",
                       minimum_periods=MINIMUM_CONFIRMATION_PERIODS,
                       paired_minimum_periods=PAIRED_MINIMUM_PERIODS,
                       test_days=None, effect=None, sigma=None, alpha=0.05, power=0.8):
    """Classify a confirmation design without using any observed outcome.

    The mandatory paired test is always EWC over horizon-spaced dates, even
    when the primary inference is HAC or a block bootstrap. Both tests must be
    capable before the design can run. The 36-period classification floor
    applies to every admitted inference and to the paired EWC test: EWC counts
    spacing-adjusted periods, while HAC and block bootstrap count test days.
    ``test_days`` is the exact union of the generated confirmation test
    windows; the theoretical geometry is a fallback.
    """
    need(inference in {"EWC", "HAC", "BLOCK_BOOTSTRAP", "IID"},
         "FEASIBILITY_INFERENCE")
    need(test_days is None or (type(test_days) is int and test_days >= 0),
         "FEASIBILITY_TEST_DAYS")
    geometry_days = confirmation_test_days(panel_days)
    days = geometry_days if test_days is None else test_days
    usable = usable_periods_from_days(days, horizon, inference=inference)
    paired = usable_periods_from_days(days, horizon, inference=PAIRED_INFERENCE)
    required_days = minimum_panel_days(
        horizon, minimum_periods=minimum_periods, inference=inference,
        paired_minimum_periods=paired_minimum_periods)
    primary_short = usable < minimum_periods
    paired_short = paired < paired_minimum_periods
    value = {
        "panel_days": panel_days, "test_days": days,
        "geometry_test_days": geometry_days, "horizon": horizon,
        "inference": inference, "usable_ic_periods": usable,
        "minimum_periods": minimum_periods,
        "paired_inference": PAIRED_INFERENCE,
        "paired_usable_ic_periods": paired,
        "paired_minimum_periods": paired_minimum_periods,
        "binding_test": ("PAIRED_EWC" if paired <= usable else "PRIMARY"),
        "minimum_panel_days": required_days,
        "target_maturity_days": horizon,
        "baseline_date_basis": "SHARED_CROSS_SECTIONAL_DATES_ASSUMED",
        "windows": confirmation_windows(panel_days),
        "authorises": [],
    }
    if primary_short or paired_short:
        reasons = []
        if primary_short:
            reasons.append(f"USABLE_PERIODS:{usable}<{minimum_periods}")
        if paired_short:
            reasons.append(f"PAIRED_EWC_PERIODS:{paired}<{paired_minimum_periods}")
        shortfall = max(minimum_periods - usable if primary_short else 0,
                        paired_minimum_periods - paired if paired_short else 0)
        value.update({"status": "STRUCTURALLY_INCAPABLE",
                      "reason": ";".join(reasons),
                      "shortfall_periods": shortfall})
        return value
    binding_periods = min(usable, paired) if inference == "EWC" else paired
    if effect is None or sigma is None:
        value.update({"status": "STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED",
                      "reason": "NO_EFFECT_OR_SIGMA_DECLARED"})
        return value
    from .claims import mde, power as design_power
    try:
        detectable = mde(float(sigma), binding_periods, power=float(power), alpha=float(alpha))
        achieved = design_power(float(effect), float(sigma), binding_periods, alpha=float(alpha))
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

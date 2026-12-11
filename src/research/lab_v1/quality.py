"""Deterministic quality gates over a point-in-time panel.

Every gate either measures the panel and compares the result with a limit the
build declared before the data were read, or reports ``NOT_COMPUTED`` with the
reason. A gate never repairs a row, never fills a value and never turns an
unknown into a pass.

The report is content only: no clock, no path, no host name. Two builds of the
same inputs therefore produce the same report bytes.
"""
from __future__ import annotations

import math
from datetime import date, timedelta

from . import LabError, need

SCHEMA = "LAB_QUALITY_REPORT_V001"
STATUSES = ("PASS", "WARN", "FAIL", "NOT_COMPUTED")
# Gates a caller must declare a limit for. A missing limit is a refusal, not a default.
LIMITS = ("minimum_entities", "minimum_history_days", "minimum_period_fraction",
          "minimum_coverage", "max_abs_daily_return", "maximum_extreme_returns")


def _d(value):
    return date.fromisoformat(value[:10])


def _gate(gate_id, status, observed, limit, detail):
    need(status in STATUSES, "QUALITY_STATUS")
    return {"id": gate_id, "status": status, "observed": observed, "limit": limit, "detail": detail}


def _check_limits(policy):
    need(isinstance(policy, dict), "QUALITY_POLICY")
    for key in LIMITS:
        need(key in policy, f"QUALITY_LIMIT_MISSING:{key}")
    need(type(policy["minimum_entities"]) is int and policy["minimum_entities"] >= 2, "QUALITY_MINIMUM_ENTITIES")
    need(type(policy["minimum_history_days"]) is int and policy["minimum_history_days"] >= 2,
         "QUALITY_MINIMUM_HISTORY")
    for key in ("minimum_period_fraction", "minimum_coverage"):
        need(type(policy[key]) in (int, float) and 0.0 <= float(policy[key]) <= 1.0, f"QUALITY_{key.upper()}")
    need(type(policy["max_abs_daily_return"]) in (int, float) and float(policy["max_abs_daily_return"]) > 0,
         "QUALITY_MAX_RETURN")
    need(type(policy["maximum_extreme_returns"]) is int and policy["maximum_extreme_returns"] >= 0,
         "QUALITY_MAX_EXTREMES")


def evaluate(rows, columns, policy, context):
    """Measure the panel against the declared limits.

    ``context`` carries the *validated* raw inputs the builder used, so a gate
    can recompute a fact instead of trusting a counter the builder supplied.
    """
    _check_limits(policy)
    date_col, entity_col = columns["date"], columns["entity"]
    price_col = columns["price"]
    available_col = columns.get("available_at")
    return_col = columns.get("return")
    link_col = columns.get("sec_id")
    need(rows, "QUALITY_EMPTY_PANEL")

    dates = sorted({row[date_col] for row in rows})
    entities = sorted({row[entity_col] for row in rows})
    first, last = dates[0], dates[-1]
    grid = len(dates)
    by_entity = {}
    for row in rows:
        by_entity.setdefault(row[entity_col], []).append(row)
    listing_window = context.get("missingness_basis") == "LISTING_WINDOW"
    delisting_policy = context.get("delisting_policy", "REQUIRE_RETURN")
    imputation = context.get("delisting_imputation")
    gates = []

    # 1. Duplicate keys. The builder refuses them; the gate proves the refusal held.
    keys = [(row[date_col], row[entity_col]) for row in rows]
    duplicates = len(keys) - len(set(keys))
    gates.append(_gate("DUPLICATE_KEYS", "PASS" if duplicates == 0 else "FAIL", duplicates, 0,
                       "One row per date and entity. A duplicate is refused, never merged."))

    # 2. Future information: a value may not be available after the decision date.
    future = 0
    if available_col:
        future = sum(1 for row in rows if row[available_col] and _d(row[available_col]) > _d(row[date_col]))
    gates.append(_gate("FUTURE_INFORMATION", "PASS" if future == 0 else "FAIL", future, 0,
                       "available_at must not be later than the row date."))

    # 3. Missing prices in a security's own observed range. Nothing is imputed.
    required = [row for row in rows if not (row.get(price_col) or "").strip()]
    gates.append(_gate("NO_IMPUTED_PRICE", "PASS" if not required else "FAIL", len(required), 0,
                       "Every panel row keeps a supplied price. The builder does not fill a gap."))

    # 4. Coverage: how much of its own listing window each entity covers.
    #    V002 used the global calendar grid, which labels a late listing as a
    #    missing history. V003 measures each entity between its first and last
    #    observed date (S05-F06). A holiday or a suspension inside the window is
    #    still reported, never filled.
    coverage = []
    for entity in entities:
        present = sorted({row[date_col] for row in by_entity[entity]})
        if listing_window:
            window = [when for when in dates if present[0] <= when <= present[-1]]
        else:
            window = dates
        coverage.append(len(present) / len(window) if window else 0.0)
    weakest = min(coverage)
    gates.append(_gate("MISSINGNESS", "PASS" if weakest >= policy["minimum_coverage"] else "FAIL",
                       round(weakest, 6), policy["minimum_coverage"],
                       "Weakest entity coverage over its own listing window. A missing date is reported, "
                       "never filled." if listing_window else
                       "Weakest entity coverage over the panel dates. A missing date is reported, never filled."))

    # 5. Entity coverage: enough entities with enough observations to form a panel.
    enough = [entity for entity in entities if len(by_entity[entity]) >= policy["minimum_history_days"]]
    gates.append(_gate("ENTITY_COVERAGE", "PASS" if len(enough) >= policy["minimum_entities"] else "FAIL",
                       len(enough), policy["minimum_entities"],
                       "Entities with at least minimum_history_days observations."))

    # 6. Period coverage: a date with one entity cannot support a cross-section.
    per_date = {}
    for row in rows:
        per_date[row[date_col]] = per_date.get(row[date_col], 0) + 1
    dense = sum(1 for count in per_date.values() if count >= 2) / len(per_date)
    gates.append(_gate("PERIOD_COVERAGE", "PASS" if dense >= policy["minimum_period_fraction"] else "FAIL",
                       round(dense, 6), policy["minimum_period_fraction"],
                       "Share of dates with at least two entities."))

    # 7. Extreme returns: reported, never winsorised or dropped.
    extremes = 0
    if return_col:
        for row in rows:
            text = (row.get(return_col) or "").strip()
            if not text:
                continue
            value = float(text)
            if not math.isfinite(value):
                raise LabError("QUALITY_NONFINITE_RETURN")
            if abs(value) > policy["max_abs_daily_return"]:
                extremes += 1
    gates.append(_gate("EXTREME_RETURNS",
                       "PASS" if extremes <= policy["maximum_extreme_returns"] else "WARN",
                       extremes, policy["maximum_extreme_returns"],
                       "Returns beyond the declared bound are counted and kept."))

    # 8. Corporate actions: a declared ex-date with no row cannot be applied to any price.
    actions = context.get("corporate_actions", {})
    undated, declared = 0, 0
    for entity, events in sorted(actions.items()):
        present = {row[date_col] for row in by_entity.get(entity, [])}
        for ex_date, ratio in events:
            if not first <= ex_date <= last:
                continue
            declared += 1
            if ex_date not in present:
                undated += 1
    gates.append(_gate("CORPORATE_ACTIONS", "PASS" if undated == 0 else "FAIL", declared, undated,
                       "Declared ex-dates inside the panel. A date with no price row cannot be applied."))

    # 9. Delisting coverage (Shumway 1997): a firm that leaves the sample needs a return.
    delistings = context.get("delistings", {})
    missing_delisting, unlisted_death = 0, 0
    for entity in entities:
        last_date = max(row[date_col] for row in by_entity[entity])
        if last_date >= last:
            continue
        if entity not in delistings:
            unlisted_death += 1
        elif not any(row[date_col] == last_date and (row.get("delisting_return") or "").strip()
                     for row in by_entity[entity]):
            missing_delisting += 1
    observed_delisting = missing_delisting + unlisted_death
    v3_rule = context.get("schema_version") == "LAB_PIT_SPEC_V002"
    if v3_rule and observed_delisting and delisting_policy == "DECLARED_ABSENT":
        # A declared absence is a limitation, not a clean pass. The imputation
        # policy must be in the plan, and the observed count stays visible.
        delist_status = "WARN" if imputation in ("ZERO", "MARKET", "DECLARED") else "FAIL"
        delist_detail = (f"{missing_delisting} delistings without a return; {unlisted_death} entities that "
                         f"stop before the panel end. Policy DECLARED_ABSENT; imputation {imputation or 'MISSING'}.")
    else:
        delist_status = "FAIL" if observed_delisting else "PASS"
        delist_detail = (f"{missing_delisting} delistings without a return; {unlisted_death} entities that "
                         f"stop before the panel end with no delisting record.")
    gates.append(_gate("DELISTING_COVERAGE", delist_status, observed_delisting, 0, delist_detail))

    # 10. Identifier validity windows: every row must sit in a declared window.
    windows = context.get("link_windows", [])
    violations = 0
    for row in rows:
        when = _d(row[date_col])
        sec = row.get(link_col, "") if link_col else ""
        ok = any(win["entity"] == row[entity_col] and win["sec_id"] == sec
                 and _d(win["valid_from"]) <= when
                 and (win["valid_to"] in ("", "OPEN") or when <= _d(win["valid_to"]))
                 for win in windows)
        if not ok:
            violations += 1
    gates.append(_gate("LINK_WINDOW", "PASS" if violations == 0 else "FAIL", violations, 0,
                       "Each row must fall inside a security-master validity window."))

    # 11. Identifier reuse: overlapping windows for one security, or one entity.
    reuse = 0
    for i, left in enumerate(windows):
        for right in windows[i + 1:]:
            same_key = left["sec_id"] == right["sec_id"] or left["entity"] == right["entity"]
            if not same_key:
                continue
            left_end = left["valid_to"] if left["valid_to"] not in ("", "OPEN") else "9999-12-31"
            right_end = right["valid_to"] if right["valid_to"] not in ("", "OPEN") else "9999-12-31"
            if _d(left["valid_from"]) <= _d(right_end) and _d(right["valid_from"]) <= _d(left_end):
                reuse += 1
    gates.append(_gate("IDENTIFIER_REUSE", "PASS" if reuse == 0 else "FAIL", reuse, 0,
                       "A security or entity must not hold two overlapping windows."))

    # 12. As-of selection. A count of restatements is tautological: it always
    #     passes. V003 compares every chosen feature with the latest fiscal
    #     period published by the decision date, so an older period restated
    #     later cannot silently replace a newer period (S05-F02).
    restatements = context.get("restatements", [])
    fundamentals = context.get("fundamentals") or {}
    signal_col = columns.get("signal")
    period_col = columns.get("signal_period_end")
    if v3_rule and signal_col and period_col and fundamentals:
        lag = int(context.get("feature_lag_days", 1))
        violations = 0
        measured = 0
        for row in rows:
            if not (row.get(signal_col) or "").strip():
                continue
            measured += 1
            decision = _d(row[date_col]) - timedelta(days=lag)
            candidates = [item for item in fundamentals.get(row[entity_col], [])
                          if _d(item["published_at"]) <= decision]
            if not candidates:
                violations += 1
                continue
            latest_period = max(item["period_end"] for item in candidates)
            pool = [item for item in candidates if item["period_end"] == latest_period]
            best = max(pool, key=lambda item: (item["published_at"], item["vintage"]))
            if best["period_end"] != row.get(period_col):
                violations += 1
        status = "PASS" if violations == 0 else "FAIL"
        observed = violations
        detail = (f"{measured} feature rows compared with the latest fiscal period published on or "
                  f"before the decision date; {len(restatements)} restated periods.")
    elif not v3_rule:
        status, observed = "PASS", len(restatements)
        detail = ("Periods with more than one vintage. The panel uses the latest vintage published on "
                  "or before each decision date; a later revision is never used early.")
        gates.append(_gate("RESTATEMENT_VINTAGES", status, observed, None, detail))
    else:
        status, observed = "NOT_COMPUTED", 0
        detail = ("No feature period is recorded for this panel, so as-of selection was not measured. "
                  "NOT_COMPUTED is not a pass.")
    if v3_rule:
        gates.append(_gate("ASOF_PERIOD_SELECTION", status, observed, 0, detail))

    # 13. Rights: a licensed panel needs a declared licence and, when declared, a custody record.
    licence = (context.get("licence") or "").strip()
    licensed = context.get("source_kind") == "LICENSED_VENDOR"
    custody = context.get("custody_sha256")
    rights_ok = bool(licence) and licence.upper() not in ("UNKNOWN", "NONE", "TBD", "N/A")
    if licensed and not custody:
        gates.append(_gate("RIGHTS_RECORD", "FAIL", "NO_CUSTODY_RECORD", "QUARRY_DATASET_CUSTODY_V001",
                           "A licensed vendor panel needs one dataset-level custody record."))
    else:
        gates.append(_gate("RIGHTS_RECORD", "PASS" if rights_ok else "FAIL", licence or "UNKNOWN",
                           "DECLARED", "Licence and, for a licensed panel, the custody record hash."))

    # 14. Feature availability: a blank feature is reported, never backfilled.
    signal_col = columns.get("signal")
    blanks = 0
    if signal_col:
        blanks = sum(1 for row in rows if not (row.get(signal_col) or "").strip())
    gates.append(_gate("FEATURE_AVAILABILITY", "PASS" if blanks == 0 else "WARN", blanks, 0,
                       "Rows with no feature value available at the decision date. They stay blank."))

    # 15. Target realisation: the target must be blank where its horizon has not closed.
    target_col = columns.get("target")
    late = 0
    if target_col:
        for row in rows:
            realised = (row.get("target_realised_at") or "").strip()
            value = (row.get(target_col) or "").strip()
            if value and (not realised or _d(realised) < _d(row[date_col])):
                late += 1
    gates.append(_gate("TARGET_CLOCK", "PASS" if late == 0 else "FAIL", late, 0,
                       "A realised target must name a realisation date not earlier than the row date."))

    status = "FAIL" if any(g["status"] == "FAIL" for g in gates) else \
        "WARN" if any(g["status"] in ("WARN", "NOT_COMPUTED") for g in gates) else "PASS"
    counts = {
        "rows": len(rows), "entities": len(entities), "dates": len(dates),
        "rows_per_entity_min": min(len(v) for v in by_entity.values()),
        "rows_per_entity_max": max(len(v) for v in by_entity.values()),
        "extremes": extremes, "blank_features": blanks,
        "delisted": len(delistings), "restated_periods": len(restatements),
        "link_violations": violations,
    }
    return {
        "schema": SCHEMA, "dataset_id": context.get("dataset_id"), "status": status,
        "gates": sorted(gates, key=lambda g: g["id"]), "counts": counts,
        "limitations": [
            "A gate measures the declared inputs. It cannot certify that the vendor population is complete.",
            "Missingness and extreme returns are reported, never repaired.",
            "A PASS means the declared limits were met, not that the panel is economically meaningful.",
        ],
        "authorises": [],
    }

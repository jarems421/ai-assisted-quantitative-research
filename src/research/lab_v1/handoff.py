"""Turn Whetstone out-of-sample predictions into a causal Temper signal.

This is the scientific handoff that Lab V001 lacked. A prediction dated D is
used on the next available market date and is carried only within the declared
maximum age. The signal row records the prediction's availability time, so
Temper's enforced point-in-time check can use it.

The module never fits a model, invents a signal or changes a prediction.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
from datetime import date
from pathlib import Path

from src.research.artifact_v1 import write_once

from . import LabError, need


def _next_date(dates, value):
    index = bisect.bisect_right(dates, value)
    return dates[index] if index < len(dates) else None


def build(whetstone_result, market_panel, temper_template, out, max_signal_age_days=5):
    """Return a validated Temper spec, the handoff path and its rows."""
    need(isinstance(max_signal_age_days, int) and 0 <= max_signal_age_days <= 365,
         "HANDOFF_MAX_AGE")
    variables = temper_template["variables"]
    date_col, entity_col, price_col = variables["date"], variables["entity"], variables["price"]
    optional = {key: variables[key] for key in
                ("price_adjusted", "distribution", "terminal_return") if key in variables}
    prices, extra, dates = {}, {}, set()
    with Path(market_panel).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        need(reader.fieldnames and date_col in reader.fieldnames and entity_col in reader.fieldnames
             and price_col in reader.fieldnames, "HANDOFF_MARKET_COLUMNS")
        need(all(column in reader.fieldnames for column in optional.values()),
             "HANDOFF_RETURN_COLUMNS: " + ",".join(sorted(optional.values())))
        for row in reader:
            when = (row.get(date_col) or "").strip()
            entity = (row.get(entity_col) or "").strip()
            try:
                price = float(row.get(price_col))
            except (TypeError, ValueError) as error:
                raise LabError("HANDOFF_PRICE") from error
            need(when and entity and price > 0, "HANDOFF_MARKET_ROW")
            prices[(when, entity)] = price
            extra[(when, entity)] = {key: (row.get(column) or "").strip()
                                     for key, column in optional.items()}
            dates.add(when)
    dates = sorted(dates)
    need(len(dates) >= 2, "HANDOFF_MARKET_DATES")
    predictions = whetstone_result.get("analysis", {}).get("predictions")
    need(isinstance(predictions, list) and predictions, "HANDOFF_NO_PREDICTIONS")
    applied = {}
    for item in predictions:
        when, entity = item.get("date"), item.get("entity")
        # The signal row is the first market date on which the prediction can
        # be traded. Its available_at is the origin date, strictly before that
        # row's date, so the enforced point-in-time check is satisfied.
        target_date = _next_date(dates, when)
        if target_date is None or (target_date, entity) not in prices:
            continue
        applied[(target_date, entity)] = (float(item["prediction"]), when)
    need(applied, "HANDOFF_NO_USABLE_PREDICTIONS")
    first = min(key[0] for key in applied)
    # Keep the panel calendar independent of signal eligibility. An expired
    # prediction can no longer open a position, but its price still marks one.
    by_date = {}
    for when, entity in prices:
        by_date.setdefault(when, []).append(entity)
    active, rows = {}, []
    for when in dates:
        if when < first:
            continue
        for (target_date, entity), (signal, origin) in applied.items():
            if target_date == when:
                active[entity] = (signal, origin)
        for entity in sorted(by_date[when]):
            signal, origin = active.get(entity, (None, None))
            eligible = (origin is not None and
                        (date.fromisoformat(when) - date.fromisoformat(origin)).days
                        <= max_signal_age_days)
            row = [when, entity, f"{prices[(when, entity)]:.12f}",
                   f"{signal:.12f}" if eligible else "",
                   f"{origin}T23:59:00+00:00" if eligible else ""]
            for key in optional:
                row.append(extra[(when, entity)][key])
            rows.append(row)
    need(sum(bool(row[3]) for row in rows) >= 4, "HANDOFF_TOO_FEW_ROWS")
    header = ["date", "entity", "price", "signal", "available_at", *optional.values()]
    raw = (",".join(header) + "\n"
           + "\n".join(",".join(row) for row in rows) + "\n").encode()
    out = Path(out)
    path = out / "handoff.csv"
    write_once(path, raw)
    spec = dict(temper_template)
    spec["dataset"] = {"path": str(path), "format": "CSV",
                       "sha256": hashlib.sha256(raw).hexdigest()}
    spec["variables"] = {**variables, "date": "date", "entity": "entity", "price": "price",
                         "signal": "signal"}
    # The handoff already moves the signal to the next market date. The
    # declared execution lag is zero; a positive lag would trade one date later.
    if "execution" in spec:
        spec["execution"] = {"signal_lag_dates": 0}
    spec["point_in_time"] = {"mode": "ENFORCED", "available_at": "available_at"}
    spec["sample"] = {**spec["sample"], "start": min(row[0] for row in rows),
                      "end": max(row[0] for row in rows)}
    spec["question"] = temper_template["question"]
    # The current panel target runs from the observation close. The handoff
    # enters one market date later. These are not the same return window, so
    # the hashed Temper spec records the distinction instead of implying that
    # the predictive target is an executable return.
    note = ("Target alignment: Whetstone target basis OBSERVATION_CLOSE_TO_CLOSE; "
            "execution entry basis NEXT_SESSION_CLOSE; the predictive target is "
            "not an executable-return claim.")
    spec["notes"] = ((str(spec.get("notes") or "").strip() + "\n" + note).strip()
                     if spec.get("notes") else note)
    return spec, path, rows

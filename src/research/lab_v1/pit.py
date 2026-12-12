"""Point-in-time panel builder: vintages, link windows, delistings, actions.

This is the dataset-first layer the evidence review asked for. It reads
explicit local inputs, applies one declared as-of rule, and writes one
analysis panel, one quality report and one manifest. It never completes a
missing value, never moves a restatement backwards in time and never drops a
delisted entity.

The builder is the only place where raw evidence becomes a research panel.
``verify`` re-derives the panel from the retained input copies and refuses any
byte difference, so a dataset version is reconstructable rather than asserted.

No network, vendor call, credential or model call is used here.
"""
from __future__ import annotations

import hashlib
import csv
import io
import json
import math
import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_json_once, write_once

from . import DATASET_SCHEMA, LabError, need
from . import quality as Q

SCHEMA = "LAB_DATASET_V002"
SCHEMA_V003 = "LAB_DATASET_V003"
SPEC_SCHEMA = "LAB_PIT_SPEC_V001"
SPEC_SCHEMA_V002 = "LAB_PIT_SPEC_V002"
POLICIES = ("LAB_PIT_POLICY_V001",)
FIXTURES = {"SYNTHETIC", "PUBLIC", "LICENSED", "RETROSPECTIVE"}
KINDS = {"SYNTHETIC_FIXTURE", "PUBLIC_DOCUMENT", "PUBLIC_MARKET", "LICENSED_VENDOR", "UNKNOWN"}
DELISTING_POLICIES = {"REQUIRE_RETURN", "DECLARED_ABSENT"}
IMPUTATIONS = {"ZERO", "MARKET", "DECLARED"}
CLOCKS = {"AVAILABLE_AT", "INGESTED_AT"}
# The class a fixture can honestly claim. A synthetic panel cannot become a
# public or licensed panel by editing a label (S05-F03).
FIXTURE_CLASS = {"SYNTHETIC": "SYNTHETIC", "RETROSPECTIVE": "RETROSPECTIVE",
                "PUBLIC": "PUBLIC", "LICENSED": "LICENSED_VENDOR"}
PROVENANCE_CLASSES = set(FIXTURE_CLASS.values())
RETURN_BASES = {"TOTAL_RETURN", "PRICE_ONLY"}
LIVE_CLASSES = {"PUBLIC", "LICENSED_VENDOR"}
PROVENANCE_KEYS = {"fixture_class", "licence_ref", "custody_sha256", "vendor",
                  "extract_sha256", "terms_sha256"}
PANEL_COLUMNS = ["date", "entity", "sec_id", "price", "price_adjusted", "return", "signal",
                 "signal_available_at", "delisting_return", "target", "target_realised_at",
                 "available_at"]
# A V003 panel names the distribution that entered the return and the fiscal
# period that supplied the signal. V002 panel bytes stay unchanged.
PANEL_COLUMNS_V003 = ["date", "entity", "sec_id", "price", "price_adjusted", "return",
                      "distribution", "signal", "signal_available_at", "signal_period_end",
                      "delisting_return", "target", "target_realised_at", "available_at"]
PRICE_COLUMNS = ("date", "entity", "sec_id", "price", "available_at", "ingested_at")
MASTER_COLUMNS = ("entity", "sec_id", "symbol", "valid_from", "valid_to")
ACTION_COLUMNS = ("entity", "ex_date", "split_ratio")
DELIST_COLUMNS = ("entity", "delist_date", "delisting_return")
FUNDAMENTAL_COLUMNS = ("entity", "period_end", "published_at", "vintage", "value")
DISTRIBUTION_COLUMNS = ("entity", "ex_date", "distribution")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _date(value, where):
    text = (value or "").strip()
    try:
        return date.fromisoformat(text).isoformat()
    except (ValueError, AttributeError) as error:
        raise LabError(f"{where}: expected YYYY-MM-DD") from error


def _timestamp(value, where, policy):
    """Keep dates distinct from instants. Never infer a zone from the host."""
    text = (value or "").strip()
    if len(text) == 10:
        return _date(text, where)
    try:
        instant = datetime.fromisoformat(text)
        need(instant.tzinfo is not None, f"{where}_OFFSET_REQUIRED")
        zone = ZoneInfo(policy.get("exchange_timezone") or "")
    except (ValueError, TypeError, ZoneInfoNotFoundError) as error:
        raise LabError(f"{where}_TIMESTAMP_OR_EXCHANGE_ZONE") from error
    return instant.astimezone(zone).isoformat(timespec="microseconds")


def _cutoff(day, policy):
    # Per-session clocks handle early closes without guessing an exchange calendar.
    clocks = policy.get("decision_times", {})
    need(isinstance(clocks, dict), "DECISION_TIMES")
    if day not in clocks:
        need(policy.get("feature_lag_days", 1) > 0, "FEATURE_LAG_REQUIRES_CLOCK")
        return day
    value = _timestamp(clocks[day], "DECISION", policy)
    need(len(value) > 10 and value[:10] == day, "DECISION_DATE")
    return value


def _instant(value):
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def _known(value, cutoff):
    if value[:10] != cutoff[:10]:
        return value[:10] < cutoff[:10]
    if len(value) == len(cutoff) == 10:
        return True
    return len(value) > 10 and len(cutoff) > 10 and _instant(value) <= _instant(cutoff)


def _optional_date(value, where):
    text = (value or "").strip()
    if text.upper() in ("", "OPEN", "UNKNOWN"):
        return ""
    return _date(text, where)


def _text(value, where, limit=500):
    need(isinstance(value, str) and value.strip(), f"{where}: required text")
    need(len(value) <= limit, f"{where}: too long")
    return value.strip()


def _float(value, where, *, positive=False):
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise LabError(f"{where}: not numeric") from error
    need(math.isfinite(number), f"{where}: non-finite")
    if positive:
        need(number > 0, f"{where}: must be positive")
    return number


def _num(value, places=12):
    return format(value, f".{places}g")


def _csv_rows(text, where, required, allow_empty=False):
    reader = __import__("csv").DictReader(io.StringIO(text))
    header = reader.fieldnames or []
    need(header, f"{where}: header required")
    need(len(set(header)) == len(header), f"{where}: duplicate header")
    missing = [name for name in required if name not in header]
    need(not missing, f"{where}: missing columns {missing}")
    rows = []
    for index, row in enumerate(reader, 2):
        if not any((value or "").strip() for value in row.values() if isinstance(value, str)):
            continue
        rows.append((index, row))
    if not allow_empty:
        need(rows, f"{where}: no data rows")
    return header, rows


def _is_v3_spec(value):
    return isinstance(value, dict) and value.get("schema") == SPEC_SCHEMA_V002


def _hex(value, where):
    need(value is None or (isinstance(value, str) and len(value) == 64
                           and all(char in "0123456789abcdef" for char in value)), where)
    return value


def _provenance_shape(value, fixture):
    need(isinstance(value, dict), "PROVENANCE_REQUIRED")
    need(set(value) == PROVENANCE_KEYS, "PROVENANCE_REQUIRED")
    need(value.get("fixture_class") in PROVENANCE_CLASSES, "PROVENANCE_REQUIRED")
    if value["fixture_class"] != FIXTURE_CLASS.get(fixture):
        raise LabError("LIVE_LABEL_REFUSED: a fixture cannot claim another provenance class")
    for key in ("licence_ref", "vendor"):
        need(value.get(key) is None or (isinstance(value[key], str) and len(value[key]) <= 500),
             "PROVENANCE_REQUIRED")
    for key in ("custody_sha256", "extract_sha256", "terms_sha256"):
        _hex(value.get(key), f"CUSTODY_HASH:{key}")
    return value


def _spec(value):
    need(isinstance(value, dict), "SPEC_OBJECT")
    need(value.get("schema") in (SPEC_SCHEMA, SPEC_SCHEMA_V002), "SPEC_SCHEMA")
    v3 = value.get("schema") == SPEC_SCHEMA_V002
    need(isinstance(value.get("dataset_id"), str) and value["dataset_id"], "DATASET_ID")
    need(value.get("fixture") in FIXTURES, "FIXTURE")
    source = value.get("source")
    need(isinstance(source, dict), "SOURCE")
    need(source.get("kind") in KINDS, "SOURCE_KIND")
    _text(source.get("name"), "SOURCE_NAME")
    _text(source.get("licence"), "SOURCE_LICENCE")
    _text(source.get("received_at"), "SOURCE_RECEIVED_AT", 40)
    need(source["kind"] != "LICENSED_VENDOR" or source.get("licence", "").upper() not in ("UNKNOWN", ""),
         "LICENSED_VENDOR_LICENCE")
    columns = value.get("columns")
    need(isinstance(columns, dict), "COLUMNS")
    for key in ("date", "entity", "price", "available_at"):
        _text(columns.get(key), f"COLUMNS_{key.upper()}", 80)
    universe = value.get("universe")
    need(isinstance(universe, dict), "UNIVERSE")
    _text(universe.get("description"), "UNIVERSE_DESCRIPTION", 1000)
    need(universe.get("survivorship") in ("POINT_IN_TIME", "UNKNOWN"), "SURVIVORSHIP")
    inputs = value.get("inputs")
    need(isinstance(inputs, dict), "INPUTS")
    for key in ("prices", "security_master"):
        _text(inputs.get(key), f"INPUT_{key.upper()}", 200)
    for key in ("corporate_actions", "delistings", "fundamentals"):
        need(isinstance(inputs.get(key), (str, type(None))), f"INPUT_{key.upper()}")
    policy = value.get("policy")
    need(isinstance(policy, dict), "POLICY")
    need(policy.get("schema", POLICIES[0]) in POLICIES, "POLICY_SCHEMA")
    need(policy.get("decision_clock", "INGESTED_AT") in CLOCKS, "DECISION_CLOCK")
    need(policy.get("delisting", "REQUIRE_RETURN") in DELISTING_POLICIES, "DELISTING_POLICY")
    need(type(policy.get("feature_lag_days", 1)) is int and 0 <= policy.get("feature_lag_days", 1) <= 30,
         "FEATURE_LAG")
    need(type(policy.get("target_horizon_rows", 1)) is int and 1 <= policy.get("target_horizon_rows", 1) <= 60,
         "TARGET_HORIZON")
    need(type(policy.get("adjust_prices", True)) is bool, "ADJUST_PRICES")
    need(isinstance(value.get("known_defects"), list), "KNOWN_DEFECTS")
    need(all(isinstance(item, str) and len(item) <= 500 for item in value["known_defects"]),
         "KNOWN_DEFECT_TEXT")
    for key in Q.LIMITS:
        need(key in policy, f"QUALITY_LIMIT_MISSING:{key}")
    if v3:
        _provenance_shape(value.get("provenance"), value.get("fixture"))
        need(value.get("return_basis") in RETURN_BASES, "RETURN_BASIS")
        need(policy.get("adjust_prices", True) is True or value["return_basis"] == "PRICE_ONLY",
             "PRICE_ADJUSTED_REQUIRED")
        if policy.get("delisting") == "DECLARED_ABSENT":
            need(policy.get("delisting_imputation") in IMPUTATIONS, "DELISTING_POLICY")
        inputs = value.get("inputs") or {}
        need(isinstance(inputs.get("distributions"), (str, type(None))), "INPUT_DISTRIBUTIONS")
        if value["return_basis"] == "TOTAL_RETURN":
            need(bool(inputs.get("distributions")), "RETURN_BASIS:TOTAL_RETURN_NEEDS_DISTRIBUTIONS")
        else:
            need(not inputs.get("distributions"), "RETURN_BASIS:PRICE_ONLY_WITH_DISTRIBUTIONS")
    return value


def _master(header, rows):
    windows, symbols = [], {}
    for index, row in rows:
        entity = _text(row.get("entity"), f"MASTER_ROW_{index}_ENTITY", 80)
        sec_id = _text(row.get("sec_id"), f"MASTER_ROW_{index}_SEC_ID", 80)
        _text(row.get("symbol"), f"MASTER_ROW_{index}_SYMBOL", 40)
        start = _date(row.get("valid_from"), f"MASTER_ROW_{index}_VALID_FROM")
        end = _optional_date(row.get("valid_to"), f"MASTER_ROW_{index}_VALID_TO")
        need(not end or start <= end, f"MASTER_ROW_{index}_WINDOW_ORDER")
        windows.append({"entity": entity, "sec_id": sec_id, "symbol": row["symbol"].strip(),
                        "valid_from": start, "valid_to": end})
        symbols.setdefault(entity, set()).add(sec_id)
    return windows, symbols


def _actions(header, rows):
    out = {}
    for index, row in rows:
        entity = _text(row.get("entity"), f"ACTION_ROW_{index}_ENTITY", 80)
        ex_date = _date(row.get("ex_date"), f"ACTION_ROW_{index}_EX_DATE")
        ratio = _float(row.get("split_ratio"), f"ACTION_ROW_{index}_RATIO", positive=True)
        need(ratio != 1.0, f"ACTION_ROW_{index}_NO_EFFECT")
        events = out.setdefault(entity, {})
        if ex_date in events:
            # Two opposite actions on one ex-date would cancel silently and make
            # the adjusted series depend on row order.
            need(events[ex_date] == ratio, f"ACTION_ROW_{index}_DUPLICATE_CONFLICT")
            continue
        events[ex_date] = ratio
    return {entity: sorted(events.items()) for entity, events in out.items()}


def _delistings(rows):
    out = {}
    for index, row in rows:
        entity = _text(row.get("entity"), f"DELIST_ROW_{index}_ENTITY", 80)
        when = _date(row.get("delist_date"), f"DELIST_ROW_{index}_DATE")
        ret = _float(row.get("delisting_return"), f"DELIST_ROW_{index}_RETURN")
        need(ret >= -1.0 and ret <= 10.0, f"DELIST_ROW_{index}_RETURN_RANGE")
        need(entity not in out, f"DELIST_ROW_{index}_DUPLICATE_ENTITY")
        out[entity] = (when, ret)
    return out


def _fundamentals(rows, policy):
    out = {}
    for index, row in rows:
        entity = _text(row.get("entity"), f"FUND_ROW_{index}_ENTITY", 80)
        period_end = _date(row.get("period_end"), f"FUND_ROW_{index}_PERIOD_END")
        published = _timestamp(row.get("published_at"), f"FUND_ROW_{index}_PUBLISHED_AT", policy)
        vintage = _text(row.get("vintage"), f"FUND_ROW_{index}_VINTAGE", 80)
        value = _float(row.get("value"), f"FUND_ROW_{index}_VALUE")
        need(published >= period_end, f"FUND_ROW_{index}_PUBLISHED_BEFORE_PERIOD_END")
        key = (entity, period_end)
        for other, _vintage, _value in out.get(key, []):
            need(other != published, f"FUND_ROW_{index}_AMBIGUOUS_VINTAGE")
        out.setdefault(key, []).append((published, vintage, value))
    return {key: sorted(events) for key, events in out.items()}


def _distributions(rows):
    """Cash distribution per share by entity and ex-date. Never inferred."""
    out = {}
    for index, row in rows:
        entity = _text(row.get("entity"), f"DIST_ROW_{index}_ENTITY", 80)
        ex_date = _date(row.get("ex_date"), f"DIST_ROW_{index}_EX_DATE")
        amount = _float(row.get("distribution"), f"DIST_ROW_{index}_AMOUNT")
        key = (entity, ex_date)
        need(key not in out, f"DIST_ROW_{index}_DUPLICATE_KEY")
        out[key] = amount
    return out


def _provenance(spec, record_raw, record):
    """Resolve a V003 provenance claim against the custody record.

    The custody record is the evidence. A label alone is refused. The returned
    block is written into the hashed spec and the manifest, so a later edit of
    either the record or the label is visible to ``verify``.
    """
    provenance = dict(spec["provenance"])
    fixture_class = provenance["fixture_class"]
    expected = FIXTURE_CLASS[spec["fixture"]]
    if fixture_class != expected:
        raise LabError("LIVE_LABEL_REFUSED: fixture and provenance class differ")
    if fixture_class != "SYNTHETIC" and spec["source"]["kind"] == "SYNTHETIC_FIXTURE":
        raise LabError("LIVE_LABEL_REFUSED: synthetic bytes cannot carry a live class")
    if record_raw is None or record is None:
        if fixture_class != "SYNTHETIC":
            raise LabError("PROVENANCE_REQUIRED: a non-synthetic class needs a custody record")
        if provenance["custody_sha256"] is not None:
            raise LabError("CUSTODY_HASH: a custody hash has no custody record")
        return provenance
    actual = hashlib.sha256(record_raw).hexdigest()
    if provenance["custody_sha256"] not in (None, actual):
        raise LabError("CUSTODY_HASH: the declared custody hash does not match the record")
    provenance["custody_sha256"] = actual
    if fixture_class == "SYNTHETIC":
        return provenance
    vendor = record.get("vendor") or {}
    licence = record.get("licence") or {}
    receipt = record.get("receipt") or {}
    if provenance["vendor"] not in (None, vendor.get("name")):
        raise LabError("PROVENANCE_REQUIRED: the vendor does not match the custody record")
    provenance["vendor"] = vendor.get("name")
    if provenance["licence_ref"] not in (None, licence.get("name")):
        raise LabError("PROVENANCE_REQUIRED: the licence does not match the custody record")
    provenance["licence_ref"] = licence.get("name")
    if provenance["extract_sha256"] not in (None, receipt.get("sha256")):
        raise LabError("CUSTODY_HASH: the extract hash does not match the receipt")
    provenance["extract_sha256"] = receipt.get("sha256")
    terms = licence.get("terms_sha256")
    if terms not in (None, "UNKNOWN"):
        if provenance["terms_sha256"] not in (None, terms):
            raise LabError("CUSTODY_HASH: the terms hash does not match the record")
        provenance["terms_sha256"] = terms
    if fixture_class in LIVE_CLASSES:
        need(provenance["licence_ref"] and provenance["terms_sha256"] not in (None, "UNKNOWN"),
             "LICENCE_REQUIRED: a live class needs a licence reference and a terms hash")
    return provenance


def _prices(header, rows, columns, spec):
    clock = spec["policy"].get("decision_clock", "INGESTED_AT")
    seen, parsed = {}, []
    for index, row in rows:
        when = _date(row.get(columns["date"]), f"PRICE_ROW_{index}_DATE")
        entity = _text(row.get(columns["entity"]), f"PRICE_ROW_{index}_ENTITY", 80)
        sec_id = _text(row.get(columns.get("sec_id", "sec_id")), f"PRICE_ROW_{index}_SEC_ID", 80)
        price = _float(row.get(columns["price"]), f"PRICE_ROW_{index}_PRICE", positive=True)
        available = _timestamp(row.get(columns["available_at"]), f"PRICE_ROW_{index}_AVAILABLE", spec["policy"])
        ingested = _timestamp(row.get(columns.get("ingested_at", "ingested_at")),
                              f"PRICE_ROW_{index}_INGESTED", spec["policy"])
        need(available[:10] <= when, f"PRICE_ROW_{index}_FUTURE_AVAILABLE")
        need(_known(available, ingested), f"PRICE_ROW_{index}_CLOCK_ORDER")
        key = (when, entity)
        record = {"date": when, "entity": entity, "sec_id": sec_id, "price": price,
                  "available_at": available, "ingested_at": ingested}
        if key in seen:
            need(seen[key] == record, f"PRICE_ROW_{index}_CONFLICTING_DUPLICATE_KEY:{when}:{entity}")
            raise LabError(f"PRICE_ROW_{index}_DUPLICATE_KEY:{when}:{entity}")
        seen[key] = record
        parsed.append(record)
    parsed.sort(key=lambda item: (item["date"], item["entity"]))
    return parsed, clock


def _inputs(spec):
    values = {"prices": spec["inputs"]["prices"], "security_master": spec["inputs"]["security_master"],
              "corporate_actions": spec["inputs"].get("corporate_actions"),
              "delistings": spec["inputs"].get("delistings"),
              "fundamentals": spec["inputs"].get("fundamentals")}
    # A V002 spec keeps its frozen input set. A distributions key is a V003
    # input and must not change a V002 build or replay.
    if spec.get("schema") == SPEC_SCHEMA_V002:
        values["distributions"] = spec["inputs"].get("distributions")
    return values


def _mapping(spec):
    columns = spec["columns"]
    return {"date": columns["date"], "entity": columns["entity"], "price": columns["price"],
            "available_at": columns["available_at"],
            "ingested_at": columns.get("ingested_at", "ingested_at"),
            "sec_id": columns.get("sec_id", "sec_id")}


def _derive(spec, raws):
    """Pure derivation from the spec and the retained input bytes.

    ``raws`` maps input name to bytes. No clock, path or environment is read.

    The V002 rule is frozen: a V002 dataset replays byte for byte. A V003 spec
    uses the corrected as-of selection, listing-window missingness, a declared
    return basis and the delisting return in the forward return.
    """
    spec = _spec(spec)
    v3 = spec["schema"] == SPEC_SCHEMA_V002
    total_return = v3 and spec.get("return_basis") == "TOTAL_RETURN"
    columns = _mapping(spec)
    keep = (set(PRICE_COLUMNS) | set(MASTER_COLUMNS) | set(ACTION_COLUMNS) | set(DELIST_COLUMNS)
            | set(FUNDAMENTAL_COLUMNS) | set(DISTRIBUTION_COLUMNS))
    required = {
        "prices": tuple(columns[key] for key in ("date", "entity", "sec_id", "price",
                                                "available_at", "ingested_at")),
        "security_master": MASTER_COLUMNS, "corporate_actions": ACTION_COLUMNS,
        "delistings": DELIST_COLUMNS, "fundamentals": FUNDAMENTAL_COLUMNS,
    }
    if v3:
        required["distributions"] = DISTRIBUTION_COLUMNS
    ignored = {}
    def table(name, allow_empty=False):
        need(name in raws, f"INPUT_MISSING:{name}")
        header, rows = _csv_rows(raws[name].decode("utf-8-sig"), name.upper(), required[name],
                                 allow_empty=allow_empty)
        extra = sorted(set(header) - keep - set(required[name]))
        if extra:
            ignored[name] = extra
        return header, rows

    windows, _symbols = _master(*table("security_master"))
    actions = _actions(*table("corporate_actions")) if "corporate_actions" in raws else {}
    delistings = _delistings(table("delistings")[1]) if "delistings" in raws else {}
    fundamentals = _fundamentals(table("fundamentals")[1], spec["policy"]) if "fundamentals" in raws else {}
    distributions = (_distributions(table("distributions", allow_empty=True)[1])
                     if v3 and "distributions" in raws else {})
    prices, clock = _prices(*table("prices"), columns, spec)
    policy = spec["policy"]
    lag = timedelta(days=policy.get("feature_lag_days", 1))
    if not lag:
        need(policy.get("decision_times") and policy.get("exchange_timezone"),
             "FEATURE_LAG_REQUIRES_CLOCK")
        need(all(len(item[0]) > 10 for versions in fundamentals.values() for item in versions),
             "FEATURE_LAG_REQUIRES_PUBLICATION_TIME")
    horizon = policy.get("target_horizon_rows", 1)
    adjust = policy.get("adjust_prices", True)
    fund_by_entity = {}
    for (entity, period_end), versions in fundamentals.items():
        for published, vintage, value in versions:
            fund_by_entity.setdefault(entity, []).append((published, vintage, value, period_end))

    # Identifier validity: a price row must sit inside a declared window.
    for row in prices:
        when = date.fromisoformat(row["date"])
        inside = any(win["entity"] == row["entity"] and win["sec_id"] == row["sec_id"]
                     and date.fromisoformat(win["valid_from"]) <= when
                     and (not win["valid_to"] or when <= date.fromisoformat(win["valid_to"]))
                     for win in windows)
        need(inside, f"ENTITY_LINK_WINDOW:{row['entity']}:{row['date']}:{row['sec_id']}")

    # A price after the declared delisting date is a different security.
    for row in prices:
        if row["entity"] in delistings:
            need(row["date"] <= delistings[row["entity"]][0],
                 f"PRICE_AFTER_DELISTING:{row['entity']}:{row['date']}")

    by_entity = {}
    for row in prices:
        by_entity.setdefault(row["entity"], []).append(row)
    sessions = {day: i for i, day in enumerate(sorted({row["date"] for row in prices}))}
    panel_last = max(sessions)

    rows_out = []
    for entity in sorted(by_entity):
        series = sorted(by_entity[entity], key=lambda item: item["date"])
        events = actions.get(entity, [])
        # Standard adjusted-close convention: a split divides the prices that came
        # before its ex-date and leaves the prices after it unchanged. The series is
        # then continuous and the return across the ex-date is the economic return.
        total = math.prod(ratio for _date, ratio in events) if events else 1.0
        cumulative, pointer, adjusted_series = 1.0, 0, []
        for row in series:
            while pointer < len(events) and events[pointer][0] <= row["date"]:
                cumulative *= events[pointer][1]
                pointer += 1
            factor = cumulative / total if adjust else 1.0
            adjusted_series.append(row["price"] * factor)
        # A total-return index compounds each distribution. V002 has no such
        # input; its index is the adjusted price itself, so its bytes do not move.
        index_series = [adjusted_series[0]]
        for position in range(1, len(series)):
            cash = distributions.get((entity, series[position]["date"]), 0.0)
            index_series.append(index_series[-1] * (adjusted_series[position] + cash)
                                / adjusted_series[position - 1])
        delisted = entity in delistings and delistings[entity][0] <= panel_last
        last_index = len(series) - 1
        for index, row in enumerate(series):
            when = row["date"]
            adjusted = adjusted_series[index]
            cash = distributions.get((entity, when), 0.0) if total_return else 0.0
            adjacent = index > 0 and sessions[when] == sessions[series[index - 1]["date"]] + 1
            ret = _num(index_series[index] / index_series[index - 1] - 1.0) if adjacent else ""
            if v3 and delisted and index == last_index and adjacent:
                # The last observed close is followed by the delisting payoff.
                # The forward return from the previous close includes it.
                base_return = index_series[index] / index_series[index - 1] - 1.0
                ret = _num((1.0 + base_return) * (1.0 + delistings[entity][1]) - 1.0)
            target, realised = "", ""
            if (index + horizon < len(series) and
                    sessions[series[index + horizon]["date"]] == sessions[when] + horizon):
                target_row = series[index + horizon]
                if v3 and delisted and index + horizon == last_index:
                    target = _num(index_series[last_index] * (1.0 + delistings[entity][1])
                                  / index_series[index] - 1.0)
                    realised = delistings[entity][0]
                else:
                    target = _num(index_series[index + horizon] / index_series[index] - 1.0)
                    # The target is realised only when the price that defines it was
                    # available under the declared decision clock. A later ingestion
                    # cannot be moved back to the target date.
                    target_clock = (target_row["ingested_at"] if clock == "INGESTED_AT"
                                    else target_row["available_at"])
                    realised = max(target_row["date"], target_row["available_at"], target_clock)
            signal, signal_at, signal_period = "", "", ""
            cutoff = _cutoff(when, policy)
            decision = (date.fromisoformat(when) - lag).isoformat() if lag else cutoff
            candidates = [item for item in fund_by_entity.get(entity, [])
                          if (item[0][:10] <= decision if lag else _known(item[0], decision))]
            best = None
            if candidates:
                if v3:
                    # Latest fiscal period first, then the latest vintage of that
                    # period. A restatement of an older period cannot override a
                    # newer period (S05-F02).
                    latest_period = max(item[3] for item in candidates)
                    pool = [item for item in candidates if item[3] == latest_period]
                    best = max(pool, key=lambda item: (item[0], item[1]))
                else:
                    best = max(candidates, key=lambda item: (item[0], item[1]))
            if best is not None:
                signal, signal_at, signal_period = _num(best[2]), best[0], best[3]
            clock_value = row["ingested_at"] if clock == "INGESTED_AT" else row["available_at"]
            need(_known(clock_value, cutoff), f"ROW_AVAILABLE_AFTER_DECISION:{entity}:{when}")
            row_available = max(clock_value, signal_at)
            # Only a declared record supplies a delisting return. A still-listed
            # entity and an unexplained disappearance stay blank: filling 0 would
            # recreate the exact Shumway bias the gate reports.
            delisting = ""
            if index == last_index and delisted:
                delisting = _num(delistings[entity][1])
            item = {
                "date": when, "entity": entity, "sec_id": row["sec_id"],
                "price": _num(row["price"], 10), "price_adjusted": _num(adjusted, 10),
                "return": ret, "signal": signal, "signal_available_at": signal_at,
                "delisting_return": delisting, "target": target,
                "target_realised_at": realised, "available_at": row_available,
            }
            if v3:
                item["distribution"] = _num(cash, 10) if cash else ""
                item["signal_period_end"] = signal_period
            rows_out.append(item)
    need(rows_out, "PANEL_EMPTY")
    rows_out.sort(key=lambda item: (item["date"], item["entity"]))

    dates = [row["date"] for row in rows_out]
    entities = sorted({row["entity"] for row in rows_out})
    restatements = sorted([entity, period_end, len(versions)]
                          for (entity, period_end), versions in fundamentals.items() if len(versions) > 1)
    context = {
        "dataset_id": spec["dataset_id"], "source_kind": spec["source"]["kind"],
        "licence": spec["source"]["licence"], "corporate_actions": actions, "delistings": delistings,
        "link_windows": windows, "restatements": restatements,
        "custody_sha256": (spec.get("custody") or {}).get("record_sha256"),
        "delisting_policy": policy.get("delisting", "REQUIRE_RETURN"),
        "delisting_imputation": policy.get("delisting_imputation"),
        "schema_version": spec["schema"],
        "missingness_basis": "LISTING_WINDOW" if v3 else "GLOBAL_GRID",
        "return_basis": spec.get("return_basis"),
        "feature_lag_days": policy.get("feature_lag_days", 1),
        "fundamentals": ({entity: [{"published_at": published, "period_end": period_end,
                                    "vintage": vintage, "value": value}
                                   for published, vintage, value, period_end in items]
                         for entity, items in fund_by_entity.items()} if v3 else {}),
    }
    quality_columns = {"date": "date", "entity": "entity", "price": "price",
                       "available_at": "available_at", "return": "return",
                       "sec_id": "sec_id", "signal": "signal", "target": "target"}
    if v3:
        quality_columns["signal_period_end"] = "signal_period_end"
        quality_columns["distribution"] = "distribution"
    report = Q.evaluate(rows_out, quality_columns, policy, context)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=PANEL_COLUMNS_V003 if v3 else PANEL_COLUMNS,
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows_out)
    panel = buffer.getvalue().encode("utf-8")
    facts = {
        "rows": len(rows_out), "entities": len(entities),
        "range": {"start": min(dates), "end": max(dates)},
        "restated_periods": len(restatements), "delisted_entities": len(delistings),
        "vintages": sum(len(versions) for versions in fundamentals.values()),
        "distribution_rows": len(distributions),
        "ignored_columns": ignored,
    }
    return panel, json.dumps(report, indent=2, sort_keys=True, allow_nan=False).encode() + b"\n", facts


def _read_inputs(spec, base):
    raws = {}
    for name, relative in _inputs(spec).items():
        if relative is None:
            continue
        path = (Path(base) / relative).resolve()
        need(path.is_file(), f"INPUT_FILE_MISSING:{name}")
        raws[name] = path.read_bytes()
    return raws


def build(spec_path, out_dir):
    """Write one panel, one quality report and one manifest. Create-once."""
    spec_path, out_dir = Path(spec_path), Path(out_dir)
    spec = _spec(read_json(spec_path))
    v3 = spec["schema"] == SPEC_SCHEMA_V002
    need(not out_dir.exists(), "OUTPUT_EXISTS")
    custody = spec.get("custody") or {}
    custody_path = (spec_path.parent / custody["record"]).resolve() if custody.get("record") else None
    need(spec["source"]["kind"] != "LICENSED_VENDOR" or custody_path is not None,
         "LICENSED_VENDOR_CUSTODY_RECORD")
    record_raw, record = None, None
    if custody_path is not None:
        from src.research.quarry_v1 import dataset_custody as DC
        record_raw = custody_path.read_bytes()
        record = DC.verify(custody_path)
        need(record["dataset_id"] == spec["dataset_id"], "CUSTODY_DATASET_MISMATCH")
        need(record["version"] == str(spec.get("version", "001")), "CUSTODY_VERSION_MISMATCH")
        need(record["licence"]["use"] in ("RESEARCH_NON_COMMERCIAL", "RESEARCH_ANY", "PUBLIC_DOMAIN"),
             "CUSTODY_USE_NOT_PERMITTED")
        spec["custody"] = {"record": "custody.json", "custody_id": record["custody_id"],
                           "record_sha256": hashlib.sha256(record_raw).hexdigest()}
    else:
        spec.pop("custody", None)
    if v3:
        spec["provenance"] = _provenance(spec, record_raw, record)
    raws = _read_inputs(spec, spec_path.parent)
    if v3 and spec["return_basis"] == "TOTAL_RETURN":
        need("distributions" in raws, "RETURN_BASIS:TOTAL_RETURN_NEEDS_DISTRIBUTIONS")
    panel, quality, facts = _derive(spec, raws)
    out_dir.mkdir(parents=True, exist_ok=False)
    (out_dir / "inputs").mkdir()
    for name, raw in sorted(raws.items()):
        write_once(out_dir / "inputs" / f"{name}.csv", raw)
    if record_raw is not None:
        write_once(out_dir / "custody.json", record_raw)
    write_json_once(out_dir / "spec.json", spec)
    write_once(out_dir / "panel.csv", panel)
    write_once(out_dir / "quality.json", quality)
    manifest = {
        "schema": SCHEMA_V003 if v3 else SCHEMA, "dataset_id": spec["dataset_id"],
        "version": _text(str(spec.get("version", "001")), "VERSION", 40),
        "fixture": spec["fixture"], "source": spec["source"],
        "licence": spec["source"]["licence"], "columns": spec["columns"],
        "universe": spec["universe"], "policy": spec["policy"],
        "range": facts["range"], "rows": facts["rows"], "entities": facts["entities"],
        "panel": "panel.csv", "sha256": hashlib.sha256(panel).hexdigest(),
        "quality": "quality.json", "quality_sha256": hashlib.sha256(quality).hexdigest(),
        "quality_status": json.loads(quality.decode("utf-8"))["status"],
        "spec": "spec.json", "spec_sha256": hash_file(out_dir / "spec.json"),
        "inputs": {f"{name}.csv": hashlib.sha256(raw).hexdigest() for name, raw in sorted(raws.items())},
        "vintages": facts["vintages"], "restated_periods": facts["restated_periods"],
        "delisted_entities": facts["delisted_entities"], "ignored_columns": facts["ignored_columns"],
        "custody": ({"custody_id": spec["custody"]["custody_id"],
                     "record_sha256": spec["custody"]["record_sha256"]}
                    if custody_path is not None else None),
        "builder": {"name": "lab_v1.pit", "version": "002" if v3 else "001",
                    "rule": "AS_OF_JOIN_ADJUST_AND_VERIFY_ONLY"},
        "target_contract": {
            "target_basis": "OBSERVATION_CLOSE_TO_CLOSE",
            "entry_basis": "NEXT_SESSION_CLOSE",
            "holding_period_rows": spec["policy"].get("target_horizon_rows", 1),
            "executable_return": False,
            "note": "The target starts at the observation close. Execution "
                    "enters on the next market date, so the target is a "
                    "predictive-information object, not an executable return."},
        "deterministic": True, "known_defects": spec["known_defects"],
        "scope": "PANEL", "created_at_utc": _now(), "authorises": [],
    }
    if v3:
        manifest["provenance"] = spec["provenance"]
        manifest["return_basis"] = spec["return_basis"]
    write_json_once(out_dir / "manifest.json", manifest)
    verify(out_dir / "manifest.json")
    return manifest, out_dir / "manifest.json"


def _schema(value):
    need(isinstance(value, dict), "MANIFEST_OBJECT")
    need(value.get("schema") in (SCHEMA, SCHEMA_V003), "MANIFEST_SCHEMA")


def require_return_panel(manifest_path):
    """Refuse a panel that has no adjusted price for a return study.

    A raw-price-only legacy panel is not a return panel, even if its bytes
    verify. News of this refusal belongs to the consumer; it never edits the
    panel.
    """
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    need(isinstance(manifest, dict) and manifest.get("panel"), "MANIFEST_OBJECT")
    panel_path = manifest_path.parent / manifest["panel"]
    need(panel_path.is_file(), "PANEL_MISSING")
    with panel_path.open("r", encoding="utf-8") as handle:
        header = handle.readline().strip().split(",")
    need("price_adjusted" in header, "PRICE_ADJUSTED_REQUIRED")
    return {"status": "RETURN_READY", "schema": manifest.get("schema"),
            "return_basis": manifest.get("return_basis", "PRICE_ONLY"),
            "columns": header, "authorises": []}


def verify(manifest_path):
    """Recompute the panel and quality report from retained inputs. Read-only."""
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    _schema(manifest)
    root = manifest_path.parent
    panel_path = root / manifest["panel"]
    quality_path = root / manifest["quality"]
    need(panel_path.is_file() and quality_path.is_file(), "ARTIFACT_MISSING")
    need(hash_file(panel_path) == manifest["sha256"], "PANEL_HASH_MISMATCH")
    need(hash_file(quality_path) == manifest["quality_sha256"], "QUALITY_HASH_MISMATCH")
    spec_path = root / manifest["spec"]
    need(spec_path.is_file(), "SPEC_MISSING")
    need(hash_file(spec_path) == manifest["spec_sha256"], "SPEC_HASH_MISMATCH")
    spec = _spec(read_json(spec_path))
    # The manifest is a claim about the spec. Re-derive every identity field
    # instead of trusting the label, so a synthetic panel cannot be renamed
    # public and a licence cannot be swapped after the build.
    if manifest.get("scope") == "SLICE":
        need(manifest["dataset_id"].startswith(spec["dataset_id"] + "-"),
             "MANIFEST_DATASET_ID_CHANGED")
    else:
        need(manifest["dataset_id"] == spec["dataset_id"], "MANIFEST_DATASET_ID_CHANGED")
    need(manifest["fixture"] == spec["fixture"], "MANIFEST_FIXTURE_CHANGED")
    need(manifest["source"] == spec["source"], "MANIFEST_SOURCE_CHANGED")
    need(manifest["licence"] == spec["source"]["licence"], "MANIFEST_LICENCE_CHANGED")
    need(manifest["universe"] == spec["universe"], "MANIFEST_UNIVERSE_CHANGED")
    need(manifest["policy"] == spec["policy"], "MANIFEST_POLICY_CHANGED")
    need(manifest["known_defects"] == spec["known_defects"], "MANIFEST_DEFECTS_CHANGED")
    need(manifest["version"] == str(spec.get("version", "001")), "MANIFEST_VERSION_CHANGED")
    if "target_contract" in manifest:
        need(manifest["target_contract"] == {
            "target_basis": "OBSERVATION_CLOSE_TO_CLOSE",
            "entry_basis": "NEXT_SESSION_CLOSE",
            "holding_period_rows": spec["policy"].get("target_horizon_rows", 1),
            "executable_return": False,
            "note": "The target starts at the observation close. Execution "
                    "enters on the next market date, so the target is a "
                    "predictive-information object, not an executable return."},
            "MANIFEST_TARGET_CONTRACT_CHANGED")
    if manifest.get("schema") == SCHEMA_V003:
        need(manifest.get("provenance") == spec.get("provenance"),
             "MANIFEST_PROVENANCE_CHANGED")
        need(manifest.get("return_basis") == spec.get("return_basis"),
             "MANIFEST_RETURN_BASIS_CHANGED")
    raws = {}
    for name, expected in manifest["inputs"].items():
        path = root / "inputs" / name
        need(path.is_file(), f"INPUT_MISSING:{name}")
        raw = path.read_bytes()
        need(hashlib.sha256(raw).hexdigest() == expected, f"INPUT_CHANGED:{name}")
        raws[name.replace(".csv", "")] = raw
    if manifest.get("scope") == "SLICE":
        parent = manifest.get("parent") or {}
        parent_path = (root / parent.get("manifest", "../manifest.json")).resolve()
        need(parent_path.is_file(), "PARENT_MANIFEST_MISSING")
        parent_verified = verify(parent_path)
        need(parent_verified["sha256"] == parent.get("sha256"), "PARENT_HASH_MISMATCH")
        derived = _slice_bytes(read_json(parent_path), parent_path.parent,
                               manifest["range"]["start"], manifest["range"]["end"])
        need(derived == panel_path.read_bytes(), "SLICE_REDERIVATION_MISMATCH")
        need(json.loads(quality_path.read_text(encoding="utf-8"))["status"] == "NOT_COMPUTED",
             "SLICE_QUALITY_STATUS")
        if manifest.get("custody"):
            record_path = spec.get("custody", {}).get("record")
            need(record_path is not None, "CUSTODY_RECORD_MISSING")
            record_file = (spec_path.parent / record_path).resolve()
            need(record_file.is_file(), "CUSTODY_RECORD_MISSING")
            need(hash_file(record_file) == manifest["custody"]["record_sha256"],
                 "CUSTODY_RECORD_CHANGED")
        base = {"status": "VERIFIED", "schema": manifest["schema"], "scope": "SLICE",
                "dataset_id": manifest["dataset_id"], "sha256": manifest["sha256"],
                "rows": manifest["rows"], "entities": manifest["entities"],
                "range": manifest["range"], "fixture": manifest["fixture"],
                "quality_status": "NOT_COMPUTED", "parent_sha256": parent.get("sha256"),
                "deterministic": True, "authorises": []}
        if manifest.get("schema") == SCHEMA_V003:
            base["return_basis"] = manifest.get("return_basis")
            base["provenance_class"] = (manifest.get("provenance") or {}).get("fixture_class")
        return base
    panel, quality, facts = _derive(spec, raws)
    need(panel == panel_path.read_bytes(), "PANEL_REDERIVATION_MISMATCH")
    need(quality == quality_path.read_bytes(), "QUALITY_REDERIVATION_MISMATCH")
    need(facts["rows"] == manifest["rows"], "ROW_COUNT_MISMATCH")
    need(facts["entities"] == manifest["entities"], "ENTITY_COUNT_MISMATCH")
    need(facts["range"] == manifest["range"], "RANGE_MISMATCH")
    need(facts["restated_periods"] == manifest["restated_periods"], "RESTATEMENT_COUNT_MISMATCH")
    report = json.loads(quality.decode("utf-8"))
    need(report["status"] == manifest["quality_status"], "QUALITY_STATUS_MISMATCH")
    if manifest.get("custody"):
        record_path = spec.get("custody", {}).get("record")
        need(record_path is not None, "CUSTODY_RECORD_MISSING")
        record_root = (spec_path.parent / record_path).resolve()
        need(record_root.is_file(), "CUSTODY_RECORD_MISSING")
        need(hash_file(record_root) == manifest["custody"]["record_sha256"],
             "CUSTODY_RECORD_CHANGED")
    result = {"status": "VERIFIED", "schema": manifest["schema"], "scope": "PANEL",
              "dataset_id": manifest["dataset_id"], "sha256": manifest["sha256"],
              "rows": facts["rows"], "entities": facts["entities"], "range": facts["range"],
              "fixture": manifest["fixture"], "quality_status": report["status"],
              "quality_sha256": manifest["quality_sha256"],
              "gates": {gate["id"]: gate["status"] for gate in report["gates"]},
              "deterministic": True, "authorises": []}
    if manifest.get("schema") == SCHEMA_V003:
        result["return_basis"] = manifest.get("return_basis")
        result["provenance_class"] = (manifest.get("provenance") or {}).get("fixture_class")
        result["custody_sha256"] = (manifest.get("provenance") or {}).get("custody_sha256")
    return result


def _slice_bytes(parent, parent_root, start, end):
    start, end = _date(start, "SLICE_START"), _date(end, "SLICE_END")
    need(start <= end, "SLICE_ORDER")
    panel_path = parent_root / parent["panel"]
    with panel_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [row for row in reader if start <= row["date"] <= end]
    need(rows, "SLICE_EMPTY")
    need(rows[0]["date"] >= start and rows[-1]["date"] <= end, "SLICE_BOUNDS")
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def slice_panel(manifest_path, start, end, out_dir):
    """Write one date slice that re-derives from its verified parent.

    A slice inherits the parent's policy and fixture and records the parent
    panel hash. It is not a new panel: its quality report is NOT_COMPUTED and
    the parent remains the reviewed object.
    """
    manifest_path = Path(manifest_path)
    verified = verify(manifest_path)
    need(verified["scope"] == "PANEL", "SLICE_OF_SLICE_UNSUPPORTED")
    manifest = read_json(manifest_path)
    start, end = _date(start, "SLICE_START"), _date(end, "SLICE_END")
    need(start >= manifest["range"]["start"] and end <= manifest["range"]["end"],
         "SLICE_OUTSIDE_PARENT")
    raw = _slice_bytes(manifest, manifest_path.parent, start, end)
    rows = raw.decode("utf-8").splitlines()[1:]
    dates = [line.split(",", 1)[0] for line in rows]
    entities = {line.split(",")[1] for line in rows}
    out_dir = Path(out_dir)
    need(not out_dir.exists(), "OUTPUT_EXISTS")
    out_dir.mkdir(parents=True, exist_ok=False)
    (out_dir / "inputs").mkdir()
    for name in manifest["inputs"]:
        write_once(out_dir / "inputs" / name, (manifest_path.parent / "inputs" / name).read_bytes())
    spec_copy = read_json(manifest_path.parent / "spec.json")
    if spec_copy.get("custody", {}).get("record"):
        record_source = (manifest_path.parent / spec_copy["custody"]["record"]).resolve()
        need(record_source.is_file(), "CUSTODY_RECORD_MISSING")
        write_once(out_dir / "custody.json", record_source.read_bytes())
        spec_copy["custody"] = {**spec_copy["custody"], "record": "custody.json"}
    write_json_once(out_dir / "spec.json", spec_copy)
    write_once(out_dir / "panel.csv", raw)
    write_json_once(out_dir / "quality.json", {
        "schema": Q.SCHEMA, "dataset_id": manifest["dataset_id"], "status": "NOT_COMPUTED",
        "gates": [], "counts": {"rows": len(rows), "entities": len(entities)},
        "limitations": ["A slice is not a new panel. Quality gates run on the verified parent.",
                        "Rows are a date filter of the parent; no value is recomputed."],
        "parent_quality_sha256": manifest["quality_sha256"], "authorises": [],
    })
    parent_manifest = (manifest_path.parent / "manifest.json").resolve()
    relative = Path(os.path.relpath(parent_manifest, out_dir.resolve())).as_posix()
    child = dict(manifest)
    child.update({
        "dataset_id": f"{manifest['dataset_id']}-{start}-{end}",
        "range": {"start": min(dates), "end": max(dates)}, "rows": len(rows),
        "entities": len(entities), "sha256": hashlib.sha256(raw).hexdigest(),
        "quality_sha256": hash_file(out_dir / "quality.json"), "quality_status": "NOT_COMPUTED",
        "spec_sha256": hash_file(out_dir / "spec.json"),
        "scope": "SLICE", "parent": {"sha256": manifest["sha256"], "manifest": relative},
        "created_at_utc": _now(),
    })
    write_json_once(out_dir / "manifest.json", child)
    verify(out_dir / "manifest.json")
    return child, out_dir / "manifest.json"


__all__ = ["SCHEMA", "SCHEMA_V003", "SPEC_SCHEMA", "SPEC_SCHEMA_V002",
           "build", "verify", "slice_panel", "require_return_panel", "PANEL_COLUMNS",
           "PANEL_COLUMNS_V003"]

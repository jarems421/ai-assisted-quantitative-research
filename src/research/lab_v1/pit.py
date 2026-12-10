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
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_json_once, write_once

from . import DATASET_SCHEMA, LabError, need
from . import quality as Q

SCHEMA = "LAB_DATASET_V002"
SPEC_SCHEMA = "LAB_PIT_SPEC_V001"
POLICIES = ("LAB_PIT_POLICY_V001",)
FIXTURES = {"SYNTHETIC", "PUBLIC", "LICENSED", "RETROSPECTIVE"}
KINDS = {"SYNTHETIC_FIXTURE", "PUBLIC_DOCUMENT", "PUBLIC_MARKET", "LICENSED_VENDOR", "UNKNOWN"}
DELISTING_POLICIES = {"REQUIRE_RETURN", "DECLARED_ABSENT"}
CLOCKS = {"AVAILABLE_AT", "INGESTED_AT"}
PANEL_COLUMNS = ["date", "entity", "sec_id", "price", "price_adjusted", "return", "signal",
                 "signal_available_at", "delisting_return", "target", "target_realised_at",
                 "available_at"]
PRICE_COLUMNS = ("date", "entity", "sec_id", "price", "available_at", "ingested_at")
MASTER_COLUMNS = ("entity", "sec_id", "symbol", "valid_from", "valid_to")
ACTION_COLUMNS = ("entity", "ex_date", "split_ratio")
DELIST_COLUMNS = ("entity", "delist_date", "delisting_return")
FUNDAMENTAL_COLUMNS = ("entity", "period_end", "published_at", "vintage", "value")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _date(value, where):
    text = (value or "").strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except (ValueError, AttributeError) as error:
        raise LabError(f"{where}: expected YYYY-MM-DD") from error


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


def _csv_rows(text, where, required):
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
    need(rows, f"{where}: no data rows")
    return header, rows


def _spec(value):
    need(isinstance(value, dict), "SPEC_OBJECT")
    need(value.get("schema") == SPEC_SCHEMA, "SPEC_SCHEMA")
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
    need(type(policy.get("feature_lag_days", 1)) is int and 0 <= policy["feature_lag_days"] <= 30,
         "FEATURE_LAG")
    need(type(policy.get("target_horizon_rows", 1)) is int and 1 <= policy["target_horizon_rows"] <= 60,
         "TARGET_HORIZON")
    need(type(policy.get("adjust_prices", True)) is bool, "ADJUST_PRICES")
    need(isinstance(value.get("known_defects"), list), "KNOWN_DEFECTS")
    need(all(isinstance(item, str) and len(item) <= 500 for item in value["known_defects"]),
         "KNOWN_DEFECT_TEXT")
    for key in Q.LIMITS:
        need(key in policy, f"QUALITY_LIMIT_MISSING:{key}")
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


def _fundamentals(rows):
    out = {}
    for index, row in rows:
        entity = _text(row.get("entity"), f"FUND_ROW_{index}_ENTITY", 80)
        period_end = _date(row.get("period_end"), f"FUND_ROW_{index}_PERIOD_END")
        published = _date(row.get("published_at"), f"FUND_ROW_{index}_PUBLISHED_AT")
        vintage = _text(row.get("vintage"), f"FUND_ROW_{index}_VINTAGE", 80)
        value = _float(row.get("value"), f"FUND_ROW_{index}_VALUE")
        need(published >= period_end, f"FUND_ROW_{index}_PUBLISHED_BEFORE_PERIOD_END")
        key = (entity, period_end)
        for other, _vintage, _value in out.get(key, []):
            need(other != published, f"FUND_ROW_{index}_AMBIGUOUS_VINTAGE")
        out.setdefault(key, []).append((published, vintage, value))
    return {key: sorted(events) for key, events in out.items()}


def _prices(header, rows, columns, spec):
    clock = spec["policy"].get("decision_clock", "INGESTED_AT")
    seen, parsed = {}, []
    for index, row in rows:
        when = _date(row.get(columns["date"]), f"PRICE_ROW_{index}_DATE")
        entity = _text(row.get(columns["entity"]), f"PRICE_ROW_{index}_ENTITY", 80)
        sec_id = _text(row.get(columns.get("sec_id", "sec_id")), f"PRICE_ROW_{index}_SEC_ID", 80)
        price = _float(row.get(columns["price"]), f"PRICE_ROW_{index}_PRICE", positive=True)
        available = _date(row.get(columns["available_at"]), f"PRICE_ROW_{index}_AVAILABLE")
        ingested = _date(row.get(columns.get("ingested_at", "ingested_at")),
                         f"PRICE_ROW_{index}_INGESTED")
        need(available <= when, f"PRICE_ROW_{index}_FUTURE_AVAILABLE")
        need(ingested >= available, f"PRICE_ROW_{index}_CLOCK_ORDER")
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
    policy = spec["policy"]
    return {"prices": spec["inputs"]["prices"], "security_master": spec["inputs"]["security_master"],
            "corporate_actions": spec["inputs"].get("corporate_actions"),
            "delistings": spec["inputs"].get("delistings"),
            "fundamentals": spec["inputs"].get("fundamentals")}


def _mapping(spec):
    columns = spec["columns"]
    return {"date": columns["date"], "entity": columns["entity"], "price": columns["price"],
            "available_at": columns["available_at"],
            "ingested_at": columns.get("ingested_at", "ingested_at"),
            "sec_id": columns.get("sec_id", "sec_id")}


def _derive(spec, raws):
    """Pure derivation from the spec and the retained input bytes.

    ``raws`` maps input name to bytes. No clock, path or environment is read.
    """
    spec = _spec(spec)
    columns = _mapping(spec)
    keep = set(PRICE_COLUMNS) | set(MASTER_COLUMNS) | set(ACTION_COLUMNS) | set(DELIST_COLUMNS) | set(FUNDAMENTAL_COLUMNS)
    required = {
        "prices": tuple(columns[key] for key in ("date", "entity", "sec_id", "price",
                                                "available_at", "ingested_at")),
        "security_master": MASTER_COLUMNS, "corporate_actions": ACTION_COLUMNS,
        "delistings": DELIST_COLUMNS, "fundamentals": FUNDAMENTAL_COLUMNS,
    }
    ignored = {}
    def table(name):
        need(name in raws, f"INPUT_MISSING:{name}")
        header, rows = _csv_rows(raws[name].decode("utf-8-sig"), name.upper(), required[name])
        extra = sorted(set(header) - keep - set(required[name]))
        if extra:
            ignored[name] = extra
        return header, rows

    windows, _symbols = _master(*table("security_master"))
    actions = _actions(*table("corporate_actions")) if "corporate_actions" in raws else {}
    delistings = _delistings(table("delistings")[1]) if "delistings" in raws else {}
    fundamentals = _fundamentals(table("fundamentals")[1]) if "fundamentals" in raws else {}
    prices, clock = _prices(*table("prices"), columns, spec)
    policy = spec["policy"]
    lag = timedelta(days=policy.get("feature_lag_days", 1))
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
    panel_last = max(row["date"] for row in prices)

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
        for index, row in enumerate(series):
            when = row["date"]
            adjusted = adjusted_series[index]
            ret = "" if index == 0 else _num(adjusted / adjusted_series[index - 1] - 1.0)
            target, realised = "", ""
            if index + horizon < len(series):
                target_row = series[index + horizon]
                target = _num(adjusted_series[index + horizon] / adjusted - 1.0)
                # The target is realised only when the price that defines it was
                # available under the declared decision clock. A later ingestion
                # cannot be moved back to the target date.
                target_clock = (target_row["ingested_at"] if clock == "INGESTED_AT"
                                else target_row["available_at"])
                realised = max(target_row["date"], target_row["available_at"], target_clock)
            signal, signal_at = "", ""
            decision = date.fromisoformat(when) - lag
            best = None
            for published, vintage, value, _period in fund_by_entity.get(entity, []):
                if date.fromisoformat(published) <= decision:
                    if best is None or (published, vintage) > (best[0], best[1]):
                        best = (published, vintage, value)
            if best is not None:
                signal, signal_at = _num(best[2]), best[0]
            clock_value = row["ingested_at"] if clock == "INGESTED_AT" else row["available_at"]
            row_available = max(row["available_at"], clock_value,
                                signal_at or row["available_at"])
            need(row_available <= when, f"ROW_AVAILABLE_AFTER_DECISION:{entity}:{when}")
            # Only a declared record supplies a delisting return. A still-listed
            # entity and an unexplained disappearance stay blank: filling 0 would
            # recreate the exact Shumway bias the gate reports.
            delisting = ""
            if (index == len(series) - 1 and entity in delistings
                    and delistings[entity][0] <= panel_last):
                delisting = _num(delistings[entity][1])
            rows_out.append({
                "date": when, "entity": entity, "sec_id": row["sec_id"],
                "price": _num(row["price"], 10), "price_adjusted": _num(adjusted, 10),
                "return": ret, "signal": signal, "signal_available_at": signal_at,
                "delisting_return": delisting, "target": target,
                "target_realised_at": realised, "available_at": row_available,
            })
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
    }
    report = Q.evaluate(rows_out, {"date": "date", "entity": "entity", "price": "price",
                                   "available_at": "available_at", "return": "return",
                                   "sec_id": "sec_id", "signal": "signal", "target": "target"},
                        policy, context)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=PANEL_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows_out)
    panel = buffer.getvalue().encode("utf-8")
    facts = {
        "rows": len(rows_out), "entities": len(entities),
        "range": {"start": min(dates), "end": max(dates)},
        "restated_periods": len(restatements), "delisted_entities": len(delistings),
        "vintages": sum(len(versions) for versions in fundamentals.values()),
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
    need(not out_dir.exists(), "OUTPUT_EXISTS")
    custody = spec.get("custody") or {}
    custody_path = (spec_path.parent / custody["record"]).resolve() if custody.get("record") else None
    need(spec["source"]["kind"] != "LICENSED_VENDOR" or custody_path is not None,
         "LICENSED_VENDOR_CUSTODY_RECORD")
    record_raw = None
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
    raws = _read_inputs(spec, spec_path.parent)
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
        "schema": SCHEMA, "dataset_id": spec["dataset_id"],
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
        "builder": {"name": "lab_v1.pit", "version": "001",
                    "rule": "AS_OF_JOIN_ADJUST_AND_VERIFY_ONLY"},
        "deterministic": True, "known_defects": spec["known_defects"],
        "scope": "PANEL", "created_at_utc": _now(), "authorises": [],
    }
    write_json_once(out_dir / "manifest.json", manifest)
    verify(out_dir / "manifest.json")
    return manifest, out_dir / "manifest.json"


def _schema(value):
    need(isinstance(value, dict), "MANIFEST_OBJECT")
    need(value.get("schema") == SCHEMA, "MANIFEST_SCHEMA")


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
        return {"status": "VERIFIED", "schema": SCHEMA, "scope": "SLICE",
                "dataset_id": manifest["dataset_id"], "sha256": manifest["sha256"],
                "rows": manifest["rows"], "entities": manifest["entities"],
                "range": manifest["range"], "fixture": manifest["fixture"],
                "quality_status": "NOT_COMPUTED", "parent_sha256": parent.get("sha256"),
                "deterministic": True, "authorises": []}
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
    return {"status": "VERIFIED", "schema": SCHEMA, "scope": "PANEL",
            "dataset_id": manifest["dataset_id"], "sha256": manifest["sha256"],
            "rows": facts["rows"], "entities": facts["entities"], "range": facts["range"],
            "fixture": manifest["fixture"], "quality_status": report["status"],
            "quality_sha256": manifest["quality_sha256"],
            "gates": {gate["id"]: gate["status"] for gate in report["gates"]},
            "deterministic": True, "authorises": []}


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


__all__ = ["SCHEMA", "SPEC_SCHEMA", "build", "verify", "slice_panel", "PANEL_COLUMNS"]

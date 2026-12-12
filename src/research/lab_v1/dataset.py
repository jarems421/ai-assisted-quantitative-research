"""Point-in-time dataset registry and deterministic panel builder.

The builder is the only place where raw rows become an analysis panel. It
refuses duplicate keys, non-finite prices, future-dated availability and an
undeclared licence. It writes the panel and manifest once; a byte change
refuses.

No network, vendor call or credential is used here.
"""
from __future__ import annotations

import csv
import hashlib
import io
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_once

from . import DATASET_SCHEMA, LabError, need

ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,80}$")
FIXTURES = {"SYNTHETIC", "PUBLIC", "LICENSED", "RETROSPECTIVE"}
KINDS = {"SYNTHETIC_FIXTURE", "PUBLIC_DOCUMENT", "PUBLIC_MARKET", "LICENSED_VENDOR", "UNKNOWN"}
FORWARD_TARGET_BUILDER = "lab_v1.dataset.build_forward_target"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _date(value, where):
    text = (value or "").strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError as error:
        raise LabError(f"{where}: expected YYYY-MM-DD") from error


def _text(value, where, limit=500):
    need(isinstance(value, str) and value.strip(), f"{where}: required text")
    need(len(value) <= limit, f"{where}: too long")
    return value.strip()


def _float(value, where):
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise LabError(f"{where}: not numeric") from error
    need(math.isfinite(number), f"{where}: non-finite")
    return number


def _meta(value):
    need(isinstance(value, dict), "META_OBJECT")
    need(value.get("schema") == "LAB_DATASET_META_V001", "META_SCHEMA")
    need(ID.fullmatch(value.get("dataset_id", "")), "DATASET_ID")
    need(value.get("fixture") in FIXTURES, "FIXTURE")
    source = value.get("source")
    need(isinstance(source, dict), "SOURCE")
    need(source.get("kind") in KINDS, "SOURCE_KIND")
    _text(source.get("name"), "SOURCE_NAME")
    _text(source.get("licence"), "SOURCE_LICENCE")
    _text(source.get("received_at"), "SOURCE_RECEIVED_AT", 40)
    columns = value.get("columns")
    need(isinstance(columns, dict), "COLUMNS")
    for key in ("date", "entity", "price"):
        _text(columns.get(key), f"COLUMNS_{key.upper()}", 80)
    universe = value.get("universe")
    need(isinstance(universe, dict), "UNIVERSE")
    _text(universe.get("description"), "UNIVERSE_DESCRIPTION", 1000)
    need(universe.get("survivorship") in {"POINT_IN_TIME", "UNKNOWN"}, "SURVIVORSHIP")
    need(isinstance(value.get("known_defects"), list), "KNOWN_DEFECTS")
    need(all(isinstance(x, str) and len(x) <= 500 for x in value["known_defects"]), "KNOWN_DEFECT_TEXT")
    return value


def build(raw_path, meta_path, out_dir):
    """Validate raw rows, write one canonical panel and its manifest."""
    raw_path, out_dir = Path(raw_path), Path(out_dir)
    meta = _meta(read_json(meta_path))
    columns = meta["columns"]
    date_col, entity_col, price_col = columns["date"], columns["entity"], columns["price"]
    available_col = columns.get("available_at")
    try:
        text = raw_path.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise LabError(f"RAW_READ:{raw_path.name}") from error
    reader = csv.DictReader(io.StringIO(text))
    header = reader.fieldnames or []
    need(header, "RAW_HEADER")
    required = [date_col, entity_col, price_col] + ([available_col] if available_col else [])
    missing = [name for name in required if name not in header]
    need(not missing, f"RAW_COLUMNS:{missing}")
    need(len(set(header)) == len(header), "RAW_DUPLICATE_HEADER")

    rows, seen, entities = [], set(), set()
    for index, row in enumerate(reader, 2):
        when = _date(row.get(date_col), f"ROW_{index}_DATE")
        entity = _text(row.get(entity_col), f"ROW_{index}_ENTITY", 80)
        price = _float(row.get(price_col), f"ROW_{index}_PRICE")
        need(price > 0, f"ROW_{index}_PRICE_NONPOSITIVE")
        if available_col:
            available = _date(row.get(available_col), f"ROW_{index}_AVAILABLE")
            need(available <= when, f"ROW_{index}_FUTURE_AVAILABLE")
        key = (when, entity)
        need(key not in seen, f"ROW_{index}_DUPLICATE_KEY:{when}:{entity}")
        seen.add(key)
        entities.add(entity)
        rows.append(row)

    need(len(rows) >= 20, "PANEL_TOO_SHORT")
    need(len(entities) >= 2, "PANEL_TOO_FEW_ENTITIES")
    rows.sort(key=lambda r: (r[date_col], r[entity_col]))
    out_dir.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    panel = (buffer.getvalue()).encode("utf-8")
    panel_path = out_dir / "panel.csv"
    write_once(panel_path, panel)
    dates = [row[date_col] for row in rows]
    manifest = {
        "schema": DATASET_SCHEMA,
        "dataset_id": meta["dataset_id"],
        "version": _text(meta.get("version", "001"), "VERSION", 40),
        "fixture": meta["fixture"],
        "source": meta["source"],
        "licence": meta["source"]["licence"],
        "columns": columns,
        "universe": meta["universe"],
        "range": {"start": min(dates), "end": max(dates)},
        "rows": len(rows),
        "entities": len(entities),
        "panel": panel_path.name,
        "sha256": hashlib.sha256(panel).hexdigest(),
        "builder": {"name": "lab_v1.dataset", "version": "001", "rule": "SORT_AND_VERIFY_ONLY"},
        "known_defects": meta["known_defects"],
        "created_at_utc": _now(),
        "authorises": [],
    }
    manifest_path = out_dir / "manifest.json"
    write_once(manifest_path, (__import__("json").dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    return manifest, manifest_path


def _panel_facts(header, rows, columns):
    """Validate panel rows and return actual count, entities and date range."""
    date_col, entity_col, price_col = columns["date"], columns["entity"], columns["price"]
    available_col = columns.get("available_at")
    need(header, "PANEL_HEADER")
    required = [date_col, entity_col, price_col] + ([available_col] if available_col else [])
    missing = [name for name in required if name not in header]
    need(not missing, f"PANEL_COLUMNS:{missing}")
    seen, entities, dates = set(), set(), []
    for index, row in enumerate(rows, 2):
        when = _date(row.get(date_col), f"PANEL_ROW_{index}_DATE")
        entity = _text(row.get(entity_col), f"PANEL_ROW_{index}_ENTITY", 80)
        price = _float(row.get(price_col), f"PANEL_ROW_{index}_PRICE")
        need(price > 0, f"PANEL_ROW_{index}_PRICE_NONPOSITIVE")
        if available_col:
            available = _date(row.get(available_col), f"PANEL_ROW_{index}_AVAILABLE")
            need(available <= when, f"PANEL_ROW_{index}_FUTURE_AVAILABLE")
        key = (when, entity)
        need(key not in seen, f"PANEL_ROW_{index}_DUPLICATE_KEY:{when}:{entity}")
        seen.add(key)
        entities.add(entity)
        dates.append(when)
    need(dates, "PANEL_EMPTY")
    return {"rows": len(rows), "entities": len(entities), "start": min(dates), "end": max(dates)}


def verify(manifest_path):
    """Recompute the panel hash and every structural fact. Read-only.

    One registry, two schema versions. A V002 point-in-time manifest is
    verified by its own owner, which re-derives the panel from retained inputs.
    """
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    need(isinstance(manifest, dict), "MANIFEST_OBJECT")
    if manifest.get("schema") in ("LAB_DATASET_V002", "LAB_DATASET_V003"):
        from . import pit
        return pit.verify(manifest_path)
    if manifest.get("schema") == "LAB_FEATURE_DATASET_V001":
        from . import features
        return features.verify(manifest_path)
    if manifest.get("schema") == "LAB_POPULATION_DATASET_V001":
        from . import population
        return population.verify(manifest_path)
    need(manifest.get("schema") == DATASET_SCHEMA, "MANIFEST_SCHEMA")
    panel = manifest_path.parent / manifest["panel"]
    need(panel.is_file(), "PANEL_MISSING")
    need(hash_file(panel) == manifest["sha256"], "PANEL_HASH_MISMATCH")
    with panel.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = list(reader)
    facts = _panel_facts(header, rows, manifest["columns"])
    need(facts["rows"] == manifest["rows"], "ROW_COUNT_MISMATCH")
    need(facts["entities"] == manifest["entities"], "ENTITY_COUNT_MISMATCH")
    need(facts["start"] == manifest["range"]["start"] and facts["end"] == manifest["range"]["end"],
         "RANGE_MISMATCH")
    return {"status": "VERIFIED", "dataset_id": manifest["dataset_id"],
            "sha256": manifest["sha256"], "rows": facts["rows"],
            "entities": facts["entities"], "range": {"start": facts["start"], "end": facts["end"]},
            "fixture": manifest["fixture"], "authorises": []}


def slice_panel(manifest_path, start, end, out_dir):
    """Write one date slice of a verified panel under the same manifest terms.

    This is how a selection period and a confirmation period stay separate but
    traceable. The slice is synthetic or retrospective exactly as its parent.
    """
    parent = read_json(Path(manifest_path))
    if isinstance(parent, dict) and parent.get("schema") in ("LAB_DATASET_V002", "LAB_DATASET_V003"):
        from . import pit
        return pit.slice_panel(manifest_path, start, end, out_dir)
    if isinstance(parent, dict) and parent.get("schema") == "LAB_FEATURE_DATASET_V001":
        from . import features
        return features.slice_panel(manifest_path, start, end, out_dir)
    if isinstance(parent, dict) and parent.get("schema") == "LAB_POPULATION_DATASET_V001":
        from . import population
        return population.slice_panel(manifest_path, start, end, out_dir)
    verified = verify(manifest_path)
    manifest = read_json(Path(manifest_path))
    start, end = _date(start, "SLICE_START"), _date(end, "SLICE_END")
    need(start <= end, "SLICE_ORDER")
    need(start >= verified["range"]["start"] and end <= verified["range"]["end"], "SLICE_OUTSIDE_PARENT")
    panel = Path(manifest_path).parent / manifest["panel"]
    with panel.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [row for row in reader if start <= row[manifest["columns"]["date"]] <= end]
    need(len(rows) >= 10, "SLICE_TOO_SHORT")
    facts = _panel_facts(header, rows, manifest["columns"])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw = buffer.getvalue().encode()
    path = out_dir / "panel.csv"
    write_once(path, raw)
    child = dict(manifest)
    child.update({"dataset_id": f"{manifest['dataset_id']}-{facts['start']}-{facts['end']}",
                  "range": {"start": facts["start"], "end": facts["end"]}, "rows": facts["rows"],
                  "entities": facts["entities"],
                  "panel": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
                  "created_at_utc": _now(), "parent": manifest["sha256"]})
    child_path = out_dir / "manifest.json"
    write_once(child_path, (__import__("json").dumps(child, indent=2, sort_keys=True) + "\n").encode())
    verify(child_path)
    return child, child_path


def build_forward_target(manifest_path, horizon, out_dir, *, target="target",
                         realised="target_realised_at", price=None, date_column=None,
                         entity=None):
    """Rebuild one forward-return target at a declared horizon.

    The decision at date ``t`` uses the price at ``t+1`` and the price at
    ``t+1+horizon``. This is the same rule the synthetic Lab demo uses at
    horizon one, generalised for a longer declared horizon. Rows without
    enough future observations get an empty target, so the consumer's
    complete-case rule drops them.

    This is a deterministic panel transformation. It does not fetch data and
    it does not claim a real execution price or a corporate-action adjustment.
    A real dataset still needs its own target contract.
    """
    if type(horizon) is not int or not 1 <= horizon <= 2520:
        raise LabError("TARGET_HORIZON_RANGE")
    manifest_path = Path(manifest_path)
    verified = verify(manifest_path)
    manifest = read_json(manifest_path)
    need(manifest.get("schema") == DATASET_SCHEMA, "TARGET_BUILDER_SCHEMA")
    columns = manifest["columns"]
    date_column = date_column or columns["date"]
    entity = entity or columns["entity"]
    panel = manifest_path.parent / manifest["panel"]
    with panel.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [dict(row) for row in reader]
    need(target in header and realised in header,
         "TARGET_COLUMNS: target and realised fields are required")
    price = price or ("price_adjusted" if "price_adjusted" in header else columns["price"])
    need(price in header, "TARGET_PRICE_COLUMN")
    grouped = {}
    for row in rows:
        grouped.setdefault(row[entity], []).append(row)
    sessions = {day: i for i, day in enumerate(sorted({r[date_column] for r in rows}))}
    for entity_rows in grouped.values():
        entity_rows.sort(key=lambda item: item[date_column])
        for index, row in enumerate(entity_rows):
            future = index + 1 + horizon
            if (future >= len(entity_rows) or
                    sessions[entity_rows[future][date_column]] - sessions[row[date_column]]
                    != 1 + horizon):
                row[target] = ""
                row[realised] = ""
                continue
            base_price = _float(entity_rows[index + 1].get(price), "TARGET_BASE_PRICE")
            future_price = _float(entity_rows[future].get(price), "TARGET_FUTURE_PRICE")
            need(base_price > 0 and future_price > 0, "TARGET_PRICE_NONPOSITIVE")
            row[target] = f"{future_price / base_price - 1.0:.10f}"
            row[realised] = entity_rows[future][date_column]
    rows.sort(key=lambda item: (item[date_column], item[entity]))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False)
    raw_path = out_dir / "raw.csv"
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw_path.write_text(buffer.getvalue(), encoding="utf-8")
    meta = {
        "schema": "LAB_DATASET_META_V001",
        "dataset_id": f"{manifest['dataset_id']}-H{horizon}",
        "version": manifest.get("version", "001"),
        "fixture": manifest["fixture"],
        "source": manifest["source"],
        "columns": columns,
        "universe": manifest["universe"],
        "known_defects": list(manifest.get("known_defects") or []) + [
            f"Forward target rebuilt deterministically at horizon {horizon}."],
    }
    meta_path = out_dir / "meta.json"
    meta_path.write_text(__import__("json").dumps(meta, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    child, child_path = build(raw_path, meta_path, out_dir / "dataset")
    child["builder"] = {
        "name": FORWARD_TARGET_BUILDER, "version": "001",
        "rule": "NEXT_DECISION_FORWARD_RETURN", "horizon_periods": horizon,
        "target": target, "realised": realised, "price": price,
        "source_sha256": verified["sha256"],
    }
    child_path.write_text(__import__("json").dumps(child, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8")
    verify(child_path)
    return child, child_path


def validate_forward_target(manifest_path, horizon, *, target=None, realised=None):
    """Recompute a built forward target and compare every stored value.

    A HORIZON child may not merely claim a new horizon. The target panel must
    carry the builder receipt, and every non-empty target must equal the
    forward return from the next decision price to the declared horizon. This
    refuses a horizon-one panel relabelled with a horizon-two receipt.
    """
    if type(horizon) is not int or not 1 <= horizon <= 2520:
        raise LabError("TARGET_HORIZON_RANGE")
    manifest_path = Path(manifest_path)
    verify(manifest_path)
    manifest = read_json(manifest_path)
    builder = manifest.get("builder") or {}
    need(builder.get("name") == FORWARD_TARGET_BUILDER, "TARGET_BUILDER_NAME")
    need(builder.get("horizon_periods") == horizon, "TARGET_BUILDER_HORIZON")
    target = target or builder.get("target")
    realised = realised or builder.get("realised")
    price = builder.get("price") or manifest["columns"]["price"]
    date_column = manifest["columns"]["date"]
    entity = manifest["columns"]["entity"]
    need(isinstance(target, str) and target.strip()
         and isinstance(realised, str) and realised.strip(), "TARGET_BUILDER_FIELDS")
    panel = manifest_path.parent / manifest["panel"]
    with panel.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [dict(row) for row in reader]
    need(target in header and realised in header and price in header,
         "TARGET_COLUMNS")
    grouped = {}
    for row in rows:
        grouped.setdefault(row[entity], []).append(row)
    checked = 0
    sessions = {day: i for i, day in enumerate(sorted({r[date_column] for r in rows}))}
    for entity_rows in grouped.values():
        entity_rows.sort(key=lambda item: item[date_column])
        for index, row in enumerate(entity_rows):
            future = index + 1 + horizon
            stored = str(row.get(target) or "").strip()
            stored_date = str(row.get(realised) or "").strip()
            if (future >= len(entity_rows) or
                    sessions[entity_rows[future][date_column]] - sessions[row[date_column]]
                    != 1 + horizon):
                need(stored == "" and stored_date == "", "TARGET_EMPTY_MISMATCH")
                continue
            base_price = _float(entity_rows[index + 1].get(price), "TARGET_BASE_PRICE")
            future_price = _float(entity_rows[future].get(price), "TARGET_FUTURE_PRICE")
            need(base_price > 0 and future_price > 0, "TARGET_PRICE_NONPOSITIVE")
            expected = future_price / base_price - 1.0
            try:
                actual = float(stored)
            except ValueError as error:
                raise LabError("TARGET_VALUE_NOT_NUMERIC") from error
            need(abs(actual - expected) <= 1e-9, "TARGET_VALUE_MISMATCH")
            need(stored_date == entity_rows[future][date_column], "TARGET_REALISED_MISMATCH")
            checked += 1
    return {"status": "VERIFIED", "builder": builder["name"],
            "source_sha256": builder.get("source_sha256"),
            "horizon_periods": horizon, "target": target,
            "rows": len(rows), "target_rows": checked, "authorises": []}


def validate_parent_continuity(child_manifest_path, parent_manifest_path):
    """Require every parent observation to survive unchanged in a horizon child.

    A HORIZON child may rebuild its target, but it may not also replace the
    underlying prices, features or entities. The child must contain the parent
    date range, and every parent row in that range must match on every field
    except the target and its realised date.
    """
    child_path, parent_path = Path(child_manifest_path), Path(parent_manifest_path)
    child_facts = verify(child_path)
    parent_facts = verify(parent_path)
    child = read_json(child_path)
    parent = read_json(parent_path)
    need(child_facts["range"]["start"] <= parent_facts["range"]["start"]
         and child_facts["range"]["end"] >= parent_facts["range"]["end"],
         "TARGET_PARENT_RANGE: the child must contain the parent date range")
    builder = child.get("builder") or {}
    excluded = {builder.get("target") or "target",
                builder.get("realised") or "target_realised_at"}
    child_columns, parent_columns = child["columns"], parent["columns"]
    with (child_path.parent / child["panel"]).open("r", encoding="utf-8", newline="") as handle:
        child_reader = csv.DictReader(handle)
        child_header = child_reader.fieldnames or []
        child_rows = [dict(row) for row in child_reader]
    with (parent_path.parent / parent["panel"]).open("r", encoding="utf-8", newline="") as handle:
        parent_reader = csv.DictReader(handle)
        parent_header = parent_reader.fieldnames or []
        parent_rows = [dict(row) for row in parent_reader]
    need(set(parent_header) <= set(child_header), "TARGET_PARENT_COLUMNS")
    need(child_columns == parent_columns, "TARGET_PARENT_COLUMN_MAPPING")
    # A horizon change cannot switch data sources, even when prices coincide.
    parent_price = (parent.get("builder") or {}).get("price") or (
        "price_adjusted" if "price_adjusted" in parent_header else parent_columns["price"])
    need(builder.get("price") == parent_price, "TARGET_PARENT_PRICE")
    compared = [name for name in parent_header if name not in excluded]
    by_key = {(row[child_columns["entity"]], row[child_columns["date"]]): row
              for row in child_rows}
    checked = 0
    for row in parent_rows:
        when = row[parent_columns["date"]]
        if not parent_facts["range"]["start"] <= when <= parent_facts["range"]["end"]:
            continue
        key = (row[parent_columns["entity"]], when)
        need(key in by_key, f"TARGET_PARENT_ROW_MISSING: {when}:{key[0]}")
        child_row = by_key[key]
        for name in compared:
            need(str(child_row.get(name)) == str(row.get(name)),
                 f"TARGET_PARENT_DATA_CHANGED: {name} at {when}:{key[0]}")
        checked += 1
    need(checked == parent_facts["rows"], "TARGET_PARENT_ROWS")
    return {"status": "VERIFIED", "parent_rows": checked,
            "child_rows": child_facts["rows"], "columns": compared,
            "authorises": []}

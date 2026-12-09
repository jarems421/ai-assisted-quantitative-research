"""Bounded tabular input with strict typing and point-in-time checks.

The engine accepts only flat, scalar columns. Nested JSON, duplicate CSV
headers, non-finite numbers and linked paths are refused. The file is hashed
before and after parsing, so a change during a run cannot be concealed.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .contract import CrucibleError, MAX_BYTES, MAX_ROWS, need

MAX_COLUMNS = 200


@dataclass
class Table:
    columns: dict[str, list]
    n: int
    source: dict


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def read_bytes(path):
    p = Path(path)
    need(p.is_file(), "DATASET_MISSING")
    need(not p.is_symlink() and not (hasattr(p, "is_junction") and p.is_junction()), "DATASET_LINK_REFUSED")
    need(p.stat().st_size <= MAX_BYTES, "DATASET_TOO_LARGE")
    return p, p.read_bytes()


def _flat(value, where):
    need(value is None or type(value) in (str, int, float, bool), f"{where}: scalar value required")
    need(not (isinstance(value, float) and not math.isfinite(value)), f"{where}: finite value required")
    return value


def _csv(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CrucibleError("DATASET_ENCODING: UTF-8 required") from error
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration as error:
        raise CrucibleError("DATASET_EMPTY") from error
    need(header and all(h and h.strip() == h for h in header), "CSV_HEADER")
    need(len(set(header)) == len(header), "CSV_DUPLICATE_HEADER")
    need(len(header) <= MAX_COLUMNS, "DATASET_TOO_MANY_COLUMNS")
    columns = {h: [] for h in header}
    count = 0
    for line, row in enumerate(reader, 2):
        if not row:
            continue
        need(len(row) == len(header), f"CSV_ROW_WIDTH:{line}")
        count += 1
        need(count <= MAX_ROWS, "DATASET_TOO_MANY_ROWS")
        for name, value in zip(header, row):
            columns[name].append(_flat(value, f"CSV_ROW_{line}"))
    return columns, count


def _jsonl(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CrucibleError("DATASET_ENCODING: UTF-8 required") from error
    columns, count = {}, 0
    for line, source in enumerate(text.splitlines(), 1):
        if not source.strip():
            continue
        try:
            row = json.loads(source, object_pairs_hook=_unique_pairs,
                             parse_constant=lambda _: (_ for _ in ()).throw(CrucibleError("JSON_NONFINITE")))
        except json.JSONDecodeError as error:
            raise CrucibleError(f"JSONL_INVALID:{line}") from error
        need(isinstance(row, dict), f"JSONL_OBJECT:{line}")
        count += 1
        need(count <= MAX_ROWS, "DATASET_TOO_MANY_ROWS")
        need(len(row) <= MAX_COLUMNS, "DATASET_TOO_MANY_COLUMNS")
        for key in row:
            need(isinstance(key, str) and key and key.strip() == key, f"JSONL_KEY:{line}")
            columns.setdefault(key, [])
        for key in columns:
            columns[key].append(_flat(row.get(key), f"JSONL_ROW_{line}"))
    need(columns, "DATASET_EMPTY")
    return columns, count


def _unique_pairs(items):
    out = {}
    for key, value in items:
        need(key not in out, "JSON_DUPLICATE_KEY")
        out[key] = value
    return out


def _parquet(path):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as error:  # pragma: no cover - pinned dependency
        raise CrucibleError("PARQUET_LIBRARY_MISSING") from error
    table = pq.read_table(path)
    need(table.num_rows <= MAX_ROWS, "DATASET_TOO_MANY_ROWS")
    need(0 < table.num_columns <= MAX_COLUMNS, "DATASET_COLUMNS")
    columns = {}
    for field in table.schema:
        need(not pa.types.is_nested(field.type), f"PARQUET_NESTED_COLUMN:{field.name}")
        values = table.column(field.name).to_pylist()
        columns[field.name] = [_flat(v, f"PARQUET_COLUMN:{field.name}") for v in values]
    return columns, table.num_rows


def load_table(path, fmt):
    p, raw = read_bytes(path)
    if fmt == "CSV":
        columns, n = _csv(raw)
    elif fmt == "JSONL":
        columns, n = _jsonl(raw)
    elif fmt == "PARQUET":
        columns, n = _parquet(p)
    else:
        raise CrucibleError("DATASET_FORMAT")
    need(n >= 1, "DATASET_EMPTY")
    after, _ = read_bytes(p)
    need(after.read_bytes() == raw, "DATASET_CHANGED_DURING_LOAD")
    return Table(columns, n, {"sha256": sha256(raw), "bytes": len(raw), "rows": n})


def as_number(value, where):
    if value is None or value == "":
        return None
    need(not isinstance(value, bool), f"{where}: boolean is not numeric")
    if isinstance(value, (int, float)):
        result = float(value)
    elif isinstance(value, str):
        need(value.strip() == value and value, f"{where}: numeric text required")
        try:
            result = float(value)
        except ValueError as error:
            raise CrucibleError(f"{where}: numeric value required") from error
    else:
        raise CrucibleError(f"{where}: numeric value required")
    need(math.isfinite(result), f"{where}: finite value required")
    return result


def as_text(value, where):
    if value is None or value == "":
        return None
    need(type(value) in (str, int, float, bool), f"{where}: scalar value required")
    result = str(value)
    need(result.strip() and len(result) <= 500, f"{where}: text value required")
    return result


def as_date(value, where):
    if value is None or value == "":
        return None
    need(isinstance(value, str), f"{where}: ISO date required")
    raw = value.strip()
    try:
        if "T" in raw or " " in raw:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            need(parsed.tzinfo is not None, f"{where}: timezone required")
            return parsed.date()
        return date.fromisoformat(raw)
    except ValueError as error:
        raise CrucibleError(f"{where}: ISO date required") from error


def as_moment(value, where):
    need(isinstance(value, str) and value.strip(), f"{where}: ISO timestamp required")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as error:
        raise CrucibleError(f"{where}: ISO timestamp required") from error
    need(parsed.tzinfo is not None, f"{where}: timezone required")
    return parsed


def require_columns(table, names, where="COLUMNS"):
    missing = sorted(set(names) - set(table.columns))
    need(not missing, f"{where}: missing {missing}")
    return names


def _compare(left, op, right):
    if op == "EQ":
        return left == right
    if op == "NE":
        return left != right
    if op == "IN":
        return left in right
    if left is None or right is None:
        return False
    try:
        a, b = float(left), float(right)
    except (TypeError, ValueError):
        a, b = str(left), str(right)
    return {"GT": a > b, "GE": a >= b, "LT": a < b, "LE": a <= b}[op]


def prepare(table, spec):
    """Apply declared filters, complete-case rules and point-in-time checks."""
    v, s, p = spec["variables"], spec["sample"], spec["sample"]["point_in_time"]
    required = [v["outcome"], *v["predictors"], *v["controls"]]
    for key in ("cluster", "time", "entity"):
        if v[key]:
            required.append(v[key])
    if p["mode"] == "ENFORCED":
        required.append(p["available_at"])
    require_columns(table, required, "DATASET_COLUMNS")
    for i, f in enumerate(s["filters"]):
        need(f["column"] in table.columns, f"FILTER_{i}_COLUMN_MISSING")

    keep = []
    for i in range(table.n):
        if s["filters"] and any(not _compare(table.columns[f["column"]][i], f["op"], f["value"]) for f in s["filters"]):
            continue
        if v["time"]:
            when = as_date(table.columns[v["time"]][i], f"TIME_ROW_{i}")
            need(when is not None, f"TIME_MISSING_ROW_{i}")
            if s["start"] and when < date.fromisoformat(s["start"]):
                continue
            if s["end"] and when > date.fromisoformat(s["end"]):
                continue
        keep.append(i)

    if p["mode"] == "ENFORCED":
        decision = as_moment(p["decision_time"], "POINT_IN_TIME_DECISION")
        kept = []
        for i in keep:
            available = as_moment(table.columns[p["available_at"]][i], f"AVAILABLE_AT_ROW_{i}")
            if available > decision:
                continue  # future information is excluded, never used or relabelled
            kept.append(i)
        excluded_future = len(keep) - len(kept)
        keep = kept
    else:
        excluded_future = 0

    complete = []
    dropped = []
    for i in keep:
        if all(table.columns[name][i] not in (None, "") for name in required):
            complete.append(i)
        elif spec["missing"] == "REFUSE":
            raise CrucibleError(f"MISSING_VALUE_ROW_{int(i) + 2}")
        else:
            dropped.append(i)

    need(len(complete) >= s["min_observations"], "TOO_FEW_OBSERVATIONS")
    return complete, {
        "rows_read": table.n,
        "rows_after_filters_and_pit": len(keep),
        "rows_used": len(complete),
        "rows_dropped_missing": len(dropped),
        "rows_excluded_future_information": excluded_future,
        "missing_policy": spec["missing"],
        "filters": len(s["filters"]),
        "window": {"start": s["start"], "end": s["end"]},
        "point_in_time": p["mode"],
    }


def vectors(table, rows, spec):
    """Return numeric/string columns for the retained rows, with explicit order."""
    v = spec["variables"]
    out = {"outcome": [], "predictors": {}, "controls": {}}

    def number(name):
        return [as_number(table.columns[name][i], f"COLUMN:{name}") for i in rows]

    out["outcome"] = number(v["outcome"])
    for name in v["predictors"]:
        out["predictors"][name] = number(name)
    for name in v["controls"]:
        out["controls"][name] = number(name)
    if v["cluster"]:
        out["cluster"] = [as_text(table.columns[v["cluster"]][i], f"CLUSTER_ROW_{i}") for i in rows]
        need(all(x is not None for x in out["cluster"]), "CLUSTER_MISSING")
        need(len(set(out["cluster"])) >= 2, "CLUSTER_COUNT")
    if v["time"]:
        out["time"] = [as_date(table.columns[v["time"]][i], f"TIME_ROW_{i}") for i in rows]
        need(all(x is not None for x in out["time"]), "TIME_MISSING")
    if v["entity"]:
        out["entity"] = [as_text(table.columns[v["entity"]][i], f"ENTITY_ROW_{i}") for i in rows]
        need(all(x is not None for x in out["entity"]), "ENTITY_MISSING")
    return out

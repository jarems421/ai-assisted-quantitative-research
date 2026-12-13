"""Build a research feature panel from a verified base panel and other sources.

This is the one multi-source join in the system. It answers four questions for
every base row:

1. Which source observation was public at the decision time?
2. Which security identity did it belong to at that time?
3. Which revision was used, and when was it published?
4. What is missing, and why?

A source that names an economic period is selected period-first: the latest
eligible period, then the declared vintage. ``FIRST_AS_OF`` needs a period key
and a declared ``history_complete_from`` date; it is the earliest retained
publication, not a certified genuine first release. ``LATEST_AS_OF`` takes the
latest publication of that period. The selected period is kept beside the
selected publication.

The builder never forward-fills without a declared age limit, never uses a row
published after the decision, never guesses an identity and never repairs a
duplicate key. It writes one panel, one coverage report, one provenance manifest
and one copy of the spec. ``verify`` re-derives every byte.

A feature panel inherits the provenance class of its base. Features do not
upgrade a retrospective panel to a live one.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_once

from . import LabError, need
from . import dataset as D

SCHEMA = "LAB_FEATURE_DATASET_V001"
SPEC_SCHEMA = "LAB_FEATURE_SPEC_V001"
ENGINE_VERSION = "002"
ENGINE_CONTRACT = "PERIOD_FIRST_VINTAGE_AND_COMPLETE_HISTORY_V002"
SCOPE_PANEL = "FEATURE_PANEL"
SCOPE_SLICE = "FEATURE_SLICE"
KINDS = ("TABLE", "DERIVATION")
ALIGNMENTS = ("DIRECT", "SECURITY_MASTER")
MODES = ("PUBLICATION", "OBSERVATION")
REVISIONS = ("LATEST_AS_OF", "FIRST_AS_OF")
NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,60}$")
_HASH = re.compile(r"^[0-9a-f]{64}$")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _iso(value, where):
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as error:
        raise LabError(f"{where}: expected YYYY-MM-DD") from error


def _text(value, where, limit=1000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _hash(value, where):
    need(isinstance(value, str) and _HASH.fullmatch(value), f"{where}_SHA256")
    return value


def _number(value, where):
    try:
        number = float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError) as error:
        raise LabError(f"{where}: not numeric") from error
    need(math.isfinite(number), f"{where}: non-finite")
    return number


def _fraction(value, where, *, minimum=None):
    need(type(value) in (int, float) and math.isfinite(float(value))
         and 0.0 <= float(value) <= 1.0, f"{where}_RANGE")
    if minimum is not None:
        need(float(value) >= minimum, f"{where}_RANGE")
    return float(value)


def _source_entry(value, index, base_header, seen_names):
    where = f"FEATURE_SOURCE_{index}"
    need(isinstance(value, dict), f"{where}_OBJECT")
    allowed = {"name", "kind", "path", "sha256", "derivation", "entity", "time",
               "values", "revision", "missing", "minimum_coverage", "required",
               "history_complete_from"}
    need(set(value) <= allowed, f"{where}_FIELDS")
    for key in ("name", "kind", "entity", "time", "values", "revision", "missing",
                "minimum_coverage", "required"):
        need(key in value, f"{where}_{key.upper()}")
    name = _text(value["name"], f"{where}_NAME", 60)
    need(NAME.fullmatch(name), f"{where}_NAME")
    need(name not in seen_names, f"{where}_NAME_DUPLICATE")
    seen_names.add(name)
    need(value["kind"] in KINDS, f"{where}_KIND")
    if value["kind"] == "TABLE":
        need("path" in value and "derivation" not in value, f"{where}_PATH")
        _text(value["path"], f"{where}_PATH", 500)
        _hash(value["sha256"], f"{where}_SHA256")
    else:
        need("derivation" in value and "path" not in value, f"{where}_DERIVATION")
        derivation = value["derivation"]
        need(isinstance(derivation, dict) and set(derivation) == {"manifest", "table"},
             f"{where}_DERIVATION_FIELDS")
        _text(derivation["manifest"], f"{where}_DERIVATION_PATH", 500)
        _text(derivation["table"], f"{where}_DERIVATION_TABLE", 80)
        if "sha256" in value:
            _hash(value["sha256"], f"{where}_SHA256")
    entity = value["entity"]
    need(isinstance(entity, dict) and set(entity) == {"column", "align"},
         f"{where}_ENTITY_FIELDS")
    _text(entity["column"], f"{where}_ENTITY_COLUMN", 80)
    need(entity["align"] in ALIGNMENTS, f"{where}_ENTITY_ALIGN")
    time = value["time"]
    need(isinstance(time, dict), f"{where}_TIME")
    need(set(time) <= {"column", "mode", "observation_column", "max_lag_days",
                       "max_age_days", "history_complete_from"}, f"{where}_TIME_FIELDS")
    if "history_complete_from" in time:
        _iso(time["history_complete_from"], f"{where}_HISTORY_COMPLETE_FROM")
    _text(time.get("column"), f"{where}_TIME_COLUMN", 80)
    need(time.get("mode") in MODES, f"{where}_TIME_MODE")
    if time["mode"] == "OBSERVATION":
        _text(time.get("observation_column"), f"{where}_OBSERVATION_COLUMN", 80)
        time.setdefault("max_age_days", 0)
    elif "observation_column" in time:
        # Publication mode may also name the economic period. Selection is then
        # period-first, so a late revision of an old period cannot displace a
        # newer period.
        _text(time.get("observation_column"), f"{where}_OBSERVATION_COLUMN", 80)
    for key in ("max_lag_days", "max_age_days"):
        if time.get(key) is not None:
            need(type(time[key]) is int and 0 <= time[key] <= 3650,
                 f"{where}_{key.upper()}")
    values = value["values"]
    need(isinstance(values, dict) and values, f"{where}_VALUES")
    for column, feature in values.items():
        _text(column, f"{where}_VALUE_COLUMN", 80)
        need(column != "price_adjusted", "ADJUSTED_LEVEL_AS_FEATURE")
        _text(feature, f"{where}_FEATURE_NAME", 60)
        need(NAME.fullmatch(feature), f"{where}_FEATURE_NAME")
        need(feature not in base_header, f"{where}_FEATURE_COLLIDES_BASE:{feature}")
        need(f"{feature}__at" not in base_header,
             f"{where}_FEATURE_COLLIDES_BASE:{feature}__at")
        need(f"{feature}__period" not in base_header,
             f"{where}_FEATURE_COLLIDES_BASE:{feature}__period")
        need(feature not in seen_names, f"{where}_FEATURE_DUPLICATE:{feature}")
        need(f"{feature}__at" not in seen_names,
             f"{where}_FEATURE_DUPLICATE:{feature}__at")
        need(f"{feature}__period" not in seen_names,
             f"{where}_FEATURE_DUPLICATE:{feature}__period")
        seen_names.add(feature)
        seen_names.add(f"{feature}__at")
        seen_names.add(f"{feature}__period")
    need(value["revision"] in REVISIONS, f"{where}_REVISION")
    # A first-release claim needs an economic period key and a declared date
    # from which the retained vintage history is complete. The earliest row a
    # vendor retains is not necessarily the genuine first release.
    if value["revision"] == "FIRST_AS_OF":
        need("observation_column" in time, f"{where}_FIRST_RELEASE_REQUIRES_PERIOD")
        need("history_complete_from" in value or "history_complete_from" in time,
             f"{where}_FIRST_RELEASE_REQUIRES_HISTORY")
        complete = value.get("history_complete_from", time.get("history_complete_from"))
        _iso(complete, f"{where}_HISTORY_COMPLETE_FROM")
    need(value["missing"] == "NULL", f"{where}_MISSING: only NULL is supported")
    _fraction(value["minimum_coverage"], f"{where}_MINIMUM_COVERAGE")
    need(type(value["required"]) is bool, f"{where}_REQUIRED")
    return dict(value)


def _spec(value):
    need(isinstance(value, dict), "FEATURE_SPEC_OBJECT")
    need(value.get("schema") == SPEC_SCHEMA, "FEATURE_SPEC_SCHEMA")
    allowed = {"schema", "dataset_id", "version", "base", "sources", "policy",
               "cross_checks", "known_defects"}
    need(set(value) <= allowed, "FEATURE_SPEC_FIELDS")
    for key in ("dataset_id", "base", "sources", "policy"):
        need(key in value, f"FEATURE_SPEC_{key.upper()}")
    _text(value["dataset_id"], "FEATURE_DATASET_ID", 80)
    base = value["base"]
    need(isinstance(base, dict) and set(base) == {"manifest", "sha256"},
         "FEATURE_BASE_FIELDS")
    _text(base["manifest"], "FEATURE_BASE_MANIFEST", 500)
    _hash(base["sha256"], "FEATURE_BASE_SHA256")
    need(isinstance(value["sources"], list) and value["sources"],
         "FEATURE_SOURCES")
    base_path = Path(value["base"]["manifest"])
    if not base_path.is_absolute():
        raise LabError("FEATURE_BASE_MANIFEST: use an absolute path")
    need(base_path.is_file(), "FEATURE_BASE_MISSING")
    base_manifest = read_json(base_path)
    header = _panel_header(base_path, base_manifest)
    seen = set(header)
    for index, source in enumerate(value["sources"]):
        _source_entry(source, index, header, seen)
    policy = value["policy"]
    need(isinstance(policy, dict) and set(policy) <= {
        "minimum_sources", "minimum_rows_fraction", "forbid_future",
        "maximum_refused_fraction"}, "FEATURE_POLICY")
    need({"minimum_sources", "minimum_rows_fraction"} <= set(policy), "FEATURE_POLICY")
    need(type(policy["minimum_sources"]) is int
         and 1 <= policy["minimum_sources"] <= len(value["sources"]),
         "FEATURE_MINIMUM_SOURCES")
    _fraction(policy["minimum_rows_fraction"], "FEATURE_MINIMUM_ROWS")
    _fraction(policy.get("maximum_refused_fraction", 0.0),
              "FEATURE_MAX_REFUSED")
    if "forbid_future" in policy:
        need(policy["forbid_future"] is True, "FEATURE_FORBID_FUTURE")
    checks = value.get("cross_checks") or []
    need(isinstance(checks, list), "FEATURE_CROSS_CHECKS")
    names = {feature for source in value["sources"]
             for feature in source["values"].values()}
    for index, check in enumerate(checks):
        need(isinstance(check, dict), f"FEATURE_CROSS_{index}_OBJECT")
        need(set(check) == {"left", "right", "relative_tolerance",
                            "max_mismatch_fraction"}, f"FEATURE_CROSS_{index}_FIELDS")
        need(check["left"] in names and check["right"] in names,
             f"FEATURE_CROSS_{index}_FEATURE")
        need(check["left"] != check["right"], f"FEATURE_CROSS_{index}_SELF")
        need(type(check["relative_tolerance"]) in (int, float)
             and 0 < float(check["relative_tolerance"]) <= 10, f"FEATURE_CROSS_TOLERANCE")
        _fraction(check["max_mismatch_fraction"], "FEATURE_CROSS_MAX")
    defects = value.get("known_defects", [])
    need(isinstance(defects, list)
         and all(isinstance(item, str) and len(item) <= 500 for item in defects),
         "FEATURE_KNOWN_DEFECTS")
    return value


def _panel_header(base_path, base_manifest):
    panel = Path(base_path).parent / base_manifest["panel"]
    need(panel.is_file(), "FEATURE_BASE_PANEL")
    with panel.open("r", encoding="utf-8", newline="") as handle:
        header = next(csv.reader(handle), None)
    need(header, "FEATURE_BASE_HEADER")
    need(len(header) == len(set(header)), "FEATURE_BASE_DUPLICATE_COLUMN")
    columns = base_manifest.get("columns") or {}
    need(columns.get("date") in header and columns.get("entity") in header,
         "FEATURE_BASE_COLUMNS")
    return header


def _read_table(path, header, entity_column, time_column, observation_column,
                value_columns, where):
    need(path.is_file(), f"{where}_MISSING")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        names = reader.fieldnames or []
        required = {entity_column, time_column} | (set(value_columns)
                                                   | ({observation_column}
                                                      if observation_column else set()))
        missing = sorted(required - set(names))
        need(not missing, f"{where}_COLUMNS:{missing}")
        rows, refused = [], 0
        for index, row in enumerate(reader, 2):
            try:
                entity = _text(row.get(entity_column), f"{where}_ROW_{index}_ENTITY", 80)
                when = _iso(row.get(time_column), f"{where}_ROW_{index}_TIME")
                observed = (_iso(row.get(observation_column),
                                 f"{where}_ROW_{index}_OBSERVATION")
                            if observation_column else when)
                values = {}
                complete = True
                for column, feature in value_columns.items():
                    raw = str(row.get(column) or "").strip()
                    if raw == "":
                        complete = False
                        continue
                    values[feature] = _number(raw, f"{where}_ROW_{index}_{column}")
                if not complete and not values:
                    refused += 1
                    continue
            except LabError:
                refused += 1
                continue
            rows.append({"entity": entity, "time": when, "observed": observed,
                         "values": values})
    rows.sort(key=lambda item: (item["time"], item["entity"]))
    return rows, refused


def _master_windows(base_path, base_manifest, depth=0):
    """Return ``sec_id -> [(from, to, entity)]`` from the base master, if any.

    A feature or population base may itself be derived. Walk the declared
    ``derived_base`` chain to the single PIT base that owns the master.
    """
    need(depth <= 8, "FEATURE_MASTER_DEPTH")
    parent = Path(base_path).parent
    candidates = []
    for name in ((base_manifest.get("inputs") or {}).keys()):
        if str(name).startswith("security_master"):
            candidates.append(parent / "inputs" / name)
    if not candidates:
        candidates = [parent / "inputs" / "security_master.csv",
                      parent / "security_master.csv"]
    path = next((item for item in candidates if item.is_file()), None)
    if path is None and base_manifest.get("derived_base"):
        origin = base_manifest["derived_base"]
        origin_path = Path(origin["manifest"])
        if not origin_path.is_absolute():
            origin_path = (parent / origin_path).resolve()
        need(origin_path.is_file(), "FEATURE_MASTER_BASE_MISSING")
        origin_manifest = read_json(origin_path)
        need(hash_file(origin_path) == origin["sha256"], "FEATURE_MASTER_BASE_CHANGED")
        return _master_windows(origin_path, origin_manifest, depth + 1)
    need(path is not None, "FEATURE_SECURITY_MASTER")
    windows = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        need({"entity", "sec_id", "valid_from", "valid_to"} <= set(reader.fieldnames or []),
             "FEATURE_SECURITY_MASTER_COLUMNS")
        for index, row in enumerate(reader, 2):
            entity = _text(row.get("entity"), f"MASTER_{index}_ENTITY", 80)
            sec_id = _text(row.get("sec_id"), f"MASTER_{index}_SEC_ID", 80)
            start = _iso(row.get("valid_from"), f"MASTER_{index}_FROM")
            end = str(row.get("valid_to") or "").strip()
            end = (_iso(end, f"MASTER_{index}_TO")
                   if end and end.upper() not in ("OPEN", "NONE") else None)
            need(end is None or start <= end, f"MASTER_{index}_ORDER")
            windows.setdefault(sec_id, []).append((start, end, entity))
    return windows


def _resolve_security(windows, sec_id, when):
    matches = [entity for start, end, entity in windows.get(sec_id, [])
               if start <= when and (end is None or when <= end)]
    need(len(matches) <= 1, f"FEATURE_IDENTITY_AMBIGUOUS:{sec_id}:{when}")
    return matches[0] if matches else None


def _eligible(rows, cutoff, mode, observed_day, max_age, revision, name, *,
              period_column=None, history_complete_from=None):
    """Choose the one row that answers this decision. Refuse an ambiguous tie.

    A source that names an economic period establishes each period's declared
    vintage before applying age. ``FIRST_AS_OF`` takes the earliest retained
    publication and is refused unless a complete-history date covers it. If that
    first publication is stale, the period is stale; a later revision never
    becomes the first release. ``LATEST_AS_OF`` takes the latest publication. The
    latest eligible period is then selected. A source without a period key keeps
    the historical publication-time selection for ``LATEST_AS_OF``;
    ``FIRST_AS_OF`` is refused at spec validation.
    """
    if observed_day is None:
        return None
    if mode == "OBSERVATION" and max_age is None:
        return None
    if period_column:
        available = [row for row in rows
                     if row["time"] <= cutoff and row["observed"] <= observed_day]
        if not available:
            return None
        # First-vintage identity is established before any age filter. If the
        # genuine first publication is stale, the period is stale under
        # FIRST_AS_OF; a later revision must never become the first release.
        if revision == "FIRST_AS_OF" and history_complete_from is None:
            return None
        by_period = {}
        for row in available:
            by_period.setdefault(row["observed"], []).append(row)
        candidates = []
        for period, pool in by_period.items():
            if revision == "FIRST_AS_OF":
                best = min(pool, key=lambda row: (row["time"], row["entity"]))
                if best["time"] < history_complete_from:
                    continue
            else:
                best = max(pool, key=lambda row: (row["time"], row["entity"]))
            if max_age is not None:
                age = (observed_day - best["observed"]).days \
                    if mode == "OBSERVATION" else (cutoff - best["time"]).days
                if age > max_age:
                    continue
            candidates.append((period, pool, best))
        if not candidates:
            return None
        latest = max(period for period, _, _ in candidates)
        _, pool, best = next(item for item in candidates if item[0] == latest)
        tied = [row for row in pool if row["time"] == best["time"]]
    else:
        eligible = [row for row in rows if row["time"] <= cutoff]
        if not eligible:
            return None
        # No economic period key: only the latest publication is defined.
        best = max(eligible, key=lambda row: (row["time"], row["entity"]))
        tied = [row for row in eligible if row["time"] == best["time"]]
        if max_age is not None and (cutoff - best["time"]).days > max_age:
            return None
    if len(tied) > 1:
        keys = {tuple(sorted(row["values"].items())) for row in tied}
        need(len(keys) == 1, f"FEATURE_AMBIGUOUS_ASOF:{name}:{best['time']}")
    return best


def _render(spec_path, spec):
    base_path = Path(spec["base"]["manifest"]).resolve()
    verified = D.verify(base_path)
    need(verified["sha256"] == spec["base"]["sha256"], "FEATURE_BASE_CHANGED")
    base_manifest = read_json(base_path)
    base_dir = base_path.parent
    panel_path = base_dir / base_manifest["panel"]
    with panel_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        base_rows = list(reader)
    date_column = base_manifest["columns"]["date"]
    entity_column = base_manifest["columns"]["entity"]
    master = None
    if any(source["entity"]["align"] == "SECURITY_MASTER" for source in spec["sources"]):
        master = _master_windows(base_path, base_manifest)

    prepared, source_facts = [], {}
    feature_order = []
    for source in spec["sources"]:
        name = source["name"]
        if source["kind"] == "TABLE":
            path = (spec_path.parent / source["path"]).resolve()
            need(path.is_file(), f"FEATURE_SOURCE_MISSING:{name}")
            need(hash_file(path) == source["sha256"], f"FEATURE_SOURCE_CHANGED:{name}")
            table_sha = source["sha256"]
        else:
            from . import ingest as I
            derivation_path = (spec_path.parent / source["derivation"]["manifest"]).resolve()
            checked = I.verify(derivation_path)
            need(source["derivation"]["table"] in checked["tables"],
                 f"FEATURE_DERIVATION_TABLE:{name}")
            path = I.table_path(derivation_path, source["derivation"]["table"])
            table_sha = hash_file(path)
            if "sha256" in source:
                need(table_sha == source["sha256"], f"FEATURE_SOURCE_CHANGED:{name}")
        time = source["time"]
        # This join works on daily timestamps only. Intraday publications
        # require the PIT builder's explicit session cutoffs.
        if base_manifest.get("fixture") != "SYNTHETIC":
            need(time.get("max_lag_days", 0) >= 1, "FEATURE_DAILY_LAG_REQUIRED")
        observation = time.get("observation_column")
        rows, refused = _read_table(path, header, source["entity"]["column"],
                                    time["column"], observation, source["values"], name)
        index = {}
        for row in rows:
            index.setdefault(row["entity"], []).append(row)
        refused_denominator = len(rows) + refused
        refused_fraction = refused / refused_denominator if refused_denominator else 1.0
        need(refused_fraction <= spec["policy"].get("maximum_refused_fraction", 0.0),
             f"FEATURE_REFUSED_ROWS:{name}:{refused_fraction:.6f}")
        prepared.append({"source": source, "index": index, "path": path,
                         "sha256": table_sha, "rows": len(rows), "refused": refused,
                         "refused_fraction": refused_fraction})
        feature_order.extend(source["values"].values())
        source_facts[name] = {"path": str(path), "sha256": table_sha,
                              "rows": len(rows), "refused_rows": refused,
                              "refused_fraction": round(refused_fraction, 6),
                              "kind": source["kind"],
                              "revision": source["revision"],
                              "mode": time["mode"],
                              "matched": 0, "missing": 0, "future_excluded": 0,
                              "coverage": 0.0,
                              "feature_coverage": {feature: 0.0 for feature in
                                                   source["values"].values()},
                              "features": list(source["values"].values())}

    out_rows = []
    coverage_counts = {name: {feature: 0 for feature in facts["features"]}
                       for name, facts in source_facts.items()}
    coverage_any = {name: 0 for name in source_facts}
    any_feature = 0
    rows_with_minimum = 0
    minimum_sources = spec["policy"]["minimum_sources"]
    for row in base_rows:
        day = _iso(row.get(date_column), "FEATURE_BASE_DATE")
        entity = row.get(entity_column)
        out = dict(row)
        present_sources = 0
        for item in prepared:
            source, name = item["source"], item["source"]["name"]
            key = entity
            if source["entity"]["align"] == "SECURITY_MASTER":
                # The source names its own identity column; the base names the
                # column whose value is the security id. They need not agree.
                sec_id = row.get(base_manifest["columns"].get("sec_id", "sec_id")) or entity
                mapped = _resolve_security(master, str(sec_id), day)
                if mapped is None or str(mapped) != str(entity):
                    source_facts[name]["missing"] += 1
                    for feature in source["values"].values():
                        out[feature] = ""
                        out[f"{feature}__at"] = ""
                    continue
                key = sec_id
            rows = item["index"].get(str(key), [])
            time = source["time"]
            lag = int(time.get("max_lag_days", 0))
            cutoff = day - timedelta(days=lag)
            chosen = _eligible(rows, cutoff, time["mode"], day,
                               time.get("max_age_days"), source["revision"], name,
                               period_column=time.get("observation_column"),
                               history_complete_from=(
                                   date.fromisoformat(source["history_complete_from"])
                                   if source.get("history_complete_from") else
                                   date.fromisoformat(time["history_complete_from"])
                                   if time.get("history_complete_from") else None))
            if chosen is None:
                if any(item["time"] > day for item in rows):
                    source_facts[name]["future_excluded"] += 1
                source_facts[name]["missing"] += 1
                for feature in source["values"].values():
                    out[feature] = ""
                    out[f"{feature}__at"] = ""
                continue
            supplied = False
            for feature in source["values"].values():
                if feature in chosen["values"]:
                    out[feature] = f"{chosen['values'][feature]:.12g}"
                    out[f"{feature}__at"] = chosen["time"]
                    if time.get("observation_column"):
                        out[f"{feature}__period"] = chosen["observed"]
                    coverage_counts[name][feature] += 1
                    supplied = True
                else:
                    out[feature] = ""
                    out[f"{feature}__at"] = ""
                    if time.get("observation_column"):
                        out[f"{feature}__period"] = ""
            if not supplied and time.get("observation_column"):
                # A period-first source that has no eligible vintage leaves an
                # explicit period marker empty rather than reusing a field from
                # an earlier row.
                pass
            if supplied:
                source_facts[name]["matched"] += 1
                coverage_any[name] += 1
                present_sources += 1
        if present_sources:
            any_feature += 1
        if present_sources >= minimum_sources:
            rows_with_minimum += 1
        out_rows.append(out)
    total = len(base_rows)
    need(total > 0, "FEATURE_BASE_EMPTY")
    for name, facts in source_facts.items():
        facts["coverage"] = round(coverage_any[name] / total, 6)
        facts["feature_coverage"] = {
            feature: round(count / total, 6)
            for feature, count in coverage_counts[name].items()}
        source = next(item["source"] for item in prepared if item["source"]["name"] == name)
        if source["required"]:
            for feature, fraction in facts["feature_coverage"].items():
                need(fraction >= source["minimum_coverage"],
                     f"FEATURE_COVERAGE:{name}:{feature}:{fraction}<{source['minimum_coverage']}")
    supplied_sources = sum(1 for facts in source_facts.values() if facts["matched"] > 0)
    need(rows_with_minimum / total >= spec["policy"]["minimum_rows_fraction"],
         f"FEATURE_MINIMUM_SOURCES:{rows_with_minimum / total:.6f}")
    need(any_feature / total >= spec["policy"]["minimum_rows_fraction"],
         f"FEATURE_MINIMUM_ROWS:{any_feature / total:.6f}")
    # Cross-source checks run before the panel is written.
    checks = []
    for check in spec.get("cross_checks") or []:
        left, right = check["left"], check["right"]
        both = [(row[left], row[right]) for row in out_rows
                if str(row.get(left) or "").strip() and str(row.get(right) or "").strip()]
        mismatch = 0
        for a, b in both:
            x, y = float(a), float(b)
            scale = max(abs(x), abs(y), 1e-12)
            if abs(x - y) > float(check["relative_tolerance"]) * scale:
                mismatch += 1
        fraction = mismatch / len(both) if both else 0.0
        row = {"left": left, "right": right, "compared": len(both),
               "mismatched": mismatch, "mismatch_fraction": round(fraction, 6),
               "max_mismatch_fraction": float(check["max_mismatch_fraction"]),
               "status": "PASS" if both and fraction <= float(check["max_mismatch_fraction"])
               else "FAIL" if both else "NOT_COMPUTED"}
        checks.append(row)
        need(row["status"] != "FAIL", f"FEATURE_CROSS_SOURCE_MISMATCH:{left}:{right}")
    out_rows.sort(key=lambda item: (item[date_column], item[entity_column]))
    period_features = {feature for item in prepared
                       if item["source"]["time"].get("observation_column")
                       for feature in item["source"]["values"].values()}
    output_header = (list(header) + feature_order
                     + [f"{feature}__at" for feature in feature_order]
                     + [f"{feature}__period" for feature in feature_order
                        if feature in period_features])
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=output_header, lineterminator="\n",
                            extrasaction="ignore")
    writer.writeheader()
    writer.writerows(out_rows)
    panel = buffer.getvalue().encode("utf-8")
    dates = [row[date_column] for row in out_rows]
    entities = {row[entity_column] for row in out_rows}
    spec_raw = (json.dumps(spec, indent=2, sort_keys=True) + "\n").encode()
    derived = {"manifest": str(base_path), "sha256": verified["sha256"]}
    manifest = {
        "schema": SCHEMA, "dataset_id": spec["dataset_id"], "derived_base": derived,
        "version": _text(str(spec.get("version", "001")), "FEATURE_VERSION", 40),
        "fixture": base_manifest["fixture"], "source": base_manifest["source"],
        "licence": base_manifest.get("licence"),
        "columns": {**base_manifest["columns"],
                    **{feature: feature for feature in feature_order}},
        "universe": base_manifest.get("universe"),
        "range": {"start": min(dates), "end": max(dates)},
        "rows": len(out_rows), "entities": len(entities),
        "panel": "panel.csv", "sha256": hashlib.sha256(panel).hexdigest(),
        "base": {"manifest": str(base_path), "sha256": verified["sha256"],
                 "dataset_id": base_manifest.get("dataset_id")},
        "spec": "spec.json", "spec_sha256": hashlib.sha256(spec_raw).hexdigest(),
        "sources": source_facts, "cross_checks": checks,
        "coverage": {"base_rows": total, "rows_with_any_feature": any_feature,
                     "fraction": round(any_feature / total, 6),
                     "sources_supplied": supplied_sources},
        "feature_policy": spec["policy"],
        "engine_version": ENGINE_VERSION, "engine_contract": ENGINE_CONTRACT,
        "builder": {"name": "lab_v1.features", "version": "002",
                    "rule": "AS_OF_JOIN_IDENTITY_ALIGN_AND_VERIFY_ONLY"},
        "revision_semantics": {
            "basis": "PERIOD_THEN_VINTAGE",
            "first_release": "EARLIEST_RETAINED_PUBLICATION_WITH_DECLARED_COMPLETE_HISTORY",
            "latest_vintage": "LATEST_PUBLICATION_OF_LATEST_ELIGIBLE_PERIOD",
            "age_basis": "ECONOMIC_OBSERVATION_AGE_IN_OBSERVATION_MODE_"
                         "PUBLICATION_AGE_IN_PUBLICATION_MODE",
            "sources": {name: {"mode": facts["mode"], "revision": facts["revision"],
                               "period_column": next(item["source"]["time"].get(
                                   "observation_column") for item in prepared
                                   if item["source"]["name"] == name),
                               "history_complete_from": next(
                                   (item["source"].get("history_complete_from")
                                    or item["source"]["time"].get("history_complete_from"))
                                   for item in prepared
                                   if item["source"]["name"] == name)}
                        for name, facts in source_facts.items()},
            "note": "The earliest retained vendor record is not certified as a "
                    "genuine first release; FIRST_AS_OF needs a declared "
                    "history_complete_from date."},
        "target_basis": {"feature_availability": "DECISION_CUTOFF",
                         "selected_vintage": "RECORDED_IN_FEATURE_AT",
                         "selected_period": "RECORDED_IN_FEATURE_PERIOD"},
        "scope": SCOPE_PANEL, "known_defects": list(spec.get("known_defects") or []),
        "quality_status": verified.get("quality_status"),
        "gates": verified.get("gates"),
        "created_at_utc": _now(), "authorises": [],
    }
    for key in ("provenance", "return_basis", "policy", "vintages",
                "restated_periods", "delisted_entities"):
        if key in base_manifest:
            manifest[key] = base_manifest[key]
    return manifest, panel, spec_raw


def _absolutise(spec, base):
    """Resolve every declared path once, so a copied spec still verifies."""
    value = json.loads(json.dumps(spec))
    value["base"]["manifest"] = str((base / value["base"]["manifest"]).resolve())
    for source in value["sources"]:
        if source["kind"] == "TABLE":
            source["path"] = str((base / source["path"]).resolve())
        else:
            source["derivation"]["manifest"] = str(
                (base / source["derivation"]["manifest"]).resolve())
    return value


def build(spec_path, out_dir):
    """Write the feature panel once and verify it. Nothing else."""
    spec_path, out_dir = Path(spec_path), Path(out_dir)
    raw = read_json(spec_path)
    need(isinstance(raw, dict), "FEATURE_SPEC_OBJECT")
    spec = _spec(_absolutise(raw, spec_path.parent))
    need(not out_dir.exists(), "OUTPUT_EXISTS")
    manifest, panel, spec_raw = _render(spec_path, spec)
    out_dir.mkdir(parents=True, exist_ok=False)
    write_once(out_dir / "spec.json", spec_raw)
    write_once(out_dir / "panel.csv", panel)
    write_once(out_dir / "manifest.json",
               (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    verify(out_dir / "manifest.json")
    return manifest, out_dir / "manifest.json"


def verify(manifest_path):
    """Re-derive the panel from the spec, base and sources. Read-only."""
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    need(isinstance(manifest, dict) and manifest.get("schema") == SCHEMA,
         "FEATURE_MANIFEST_SCHEMA")
    if manifest.get("scope") == SCOPE_SLICE:
        return _verify_slice(manifest_path, manifest)
    need(manifest.get("scope") == SCOPE_PANEL, "FEATURE_SCOPE")
    # A historical manifest without an engine version was built under an
    # earlier, ambiguous first-vintage rule. Re-rendering it under V002 could
    # silently change the result, so verify the stored bytes and stop there.
    if manifest.get("engine_version") is None:
        spec_path = manifest_path.parent / manifest["spec"]
        need(hash_file(spec_path) == manifest["spec_sha256"], "FEATURE_SPEC_CHANGED")
        panel_path = manifest_path.parent / manifest["panel"]
        need(hashlib.sha256(panel_path.read_bytes()).hexdigest()
             == manifest["sha256"], "FEATURE_PANEL_HASH")
        return {"status": "LEGACY_SEMANTICS_NOT_REPLAYED",
                "dataset_id": manifest["dataset_id"], "sha256": manifest["sha256"],
                "rows": manifest["rows"], "entities": manifest["entities"],
                "range": manifest["range"], "fixture": manifest["fixture"],
                "coverage": manifest.get("coverage"),
                "source_count": len(manifest.get("sources") or {}),
                "quality_status": manifest.get("quality_status"),
                "gates": manifest.get("gates"), "authorises": []}
    need(manifest.get("engine_version") == ENGINE_VERSION,
         "FEATURE_ENGINE_VERSION_MISMATCH")
    need(manifest.get("engine_contract") == ENGINE_CONTRACT,
         "FEATURE_ENGINE_CONTRACT_MISMATCH")
    spec_path = manifest_path.parent / manifest["spec"]
    need(hash_file(spec_path) == manifest["spec_sha256"], "FEATURE_SPEC_CHANGED")
    spec = _spec(read_json(spec_path))
    fresh, panel, _ = _render(spec_path, spec)
    need(hashlib.sha256((manifest_path.parent / manifest["panel"]).read_bytes()).hexdigest()
         == manifest["sha256"], "FEATURE_PANEL_HASH")
    need(hashlib.sha256(panel).hexdigest() == manifest["sha256"], "FEATURE_PANEL_CHANGED")
    need(fresh["sha256"] == manifest["sha256"], "FEATURE_PANEL_CHANGED")
    need(fresh["range"] == manifest["range"] and fresh["rows"] == manifest["rows"]
         and fresh["entities"] == manifest["entities"], "FEATURE_PANEL_FACTS")
    need(fresh["sources"] == manifest["sources"], "FEATURE_SOURCE_FACTS")
    for key in ("base", "derived_base", "columns", "feature_policy", "fixture",
                "engine_version", "engine_contract",
                "source", "licence", "universe", "policy", "provenance",
                "return_basis", "vintages", "restated_periods", "delisted_entities",
                "quality_status", "gates"):
        need(fresh.get(key) == manifest.get(key),
             f"FEATURE_{key.upper()}_CHANGED")
    if "revision_semantics" in manifest:
        need(fresh.get("revision_semantics") == manifest["revision_semantics"],
             "FEATURE_REVISION_SEMANTICS_CHANGED")
    return {"status": "VERIFIED", "dataset_id": manifest["dataset_id"],
            "sha256": manifest["sha256"], "rows": manifest["rows"],
            "entities": manifest["entities"], "range": manifest["range"],
            "fixture": manifest["fixture"], "coverage": manifest["coverage"],
            "source_count": len(manifest["sources"]),
            "quality_status": manifest.get("quality_status"),
            "gates": manifest.get("gates"), "authorises": []}


def slice_panel(manifest_path, start, end, out_dir):
    """Write one date slice of a verified feature panel under the same terms."""
    manifest_path = Path(manifest_path)
    verified = verify(manifest_path)
    manifest = read_json(manifest_path)
    start, end = _iso(start, "FEATURE_SLICE_START").isoformat(), _iso(end, "FEATURE_SLICE_END").isoformat()
    need(start <= end, "FEATURE_SLICE_ORDER")
    need(verified["range"]["start"] <= start and end <= verified["range"]["end"],
         "FEATURE_SLICE_OUTSIDE_PARENT")
    panel_path = manifest_path.parent / manifest["panel"]
    with panel_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [row for row in reader
                if start <= row[manifest["columns"]["date"]] <= end]
    need(rows, "FEATURE_SLICE_EMPTY")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw = buffer.getvalue().encode("utf-8")
    write_once(out_dir / "panel.csv", raw)
    dates = [row[manifest["columns"]["date"]] for row in rows]
    child = dict(manifest)
    child.update({"dataset_id": f"{manifest['dataset_id']}-{start}-{end}",
                  "range": {"start": min(dates), "end": max(dates)},
                  "rows": len(rows),
                  "entities": len({row[manifest["columns"]["entity"]] for row in rows}),
                  "sha256": hashlib.sha256(raw).hexdigest(), "panel": "panel.csv",
                  "scope": SCOPE_SLICE,
                  "parent": {"manifest": str(manifest_path.resolve()),
                             "sha256": manifest["sha256"],
                             "range": manifest["range"]},
                  "created_at_utc": _now()})
    write_once(out_dir / "manifest.json",
               (json.dumps(child, indent=2, sort_keys=True) + "\n").encode())
    _verify_slice(out_dir / "manifest.json", child)
    return child, out_dir / "manifest.json"


def _verify_slice(manifest_path, manifest):
    parent_path = (Path(manifest_path).parent / manifest["parent"]["manifest"]).resolve()
    parent = D.verify(parent_path)
    need(parent["sha256"] == manifest["parent"]["sha256"], "FEATURE_SLICE_PARENT_CHANGED")
    parent_manifest = read_json(parent_path)
    panel_path = parent_path.parent / parent_manifest["panel"]
    with panel_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [row for row in reader
                if manifest["range"]["start"] <= row[parent_manifest["columns"]["date"]]
                <= manifest["range"]["end"]]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    need(hashlib.sha256(buffer.getvalue().encode("utf-8")).hexdigest() == manifest["sha256"],
         "FEATURE_SLICE_HASH")
    need(manifest["rows"] == len(rows), "FEATURE_SLICE_ROWS")
    return {"status": "VERIFIED", "dataset_id": manifest["dataset_id"],
            "sha256": manifest["sha256"], "rows": manifest["rows"],
            "entities": manifest["entities"], "range": manifest["range"],
            "fixture": manifest["fixture"],
            "parent": manifest["parent"]["sha256"], "coverage": manifest.get("coverage"),
            "authorises": []}

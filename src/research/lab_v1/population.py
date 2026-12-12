"""Compile one declared population from a verified parent dataset.

A population is a selection of rows. Selection is where a valid study becomes an
invalid one: a rule applied with hindsight, a missing value quietly dropped, an
entity that disappears because it delisted, or a confirmation window reused to
choose the sample.

This module makes each of those visible:

* every rule names the clock that makes its value known at the decision time, or
  it is declared static with a written justification;
* a missing value is counted, never imputed and never treated as zero;
* each rule and each entity has an exclusion count;
* the total excluded share must sit inside a declared ceiling;
* a protected dataset cannot share one observation with the child;
* a parent that is not point-in-time is inherited as an explicit limitation.

It does not invent a population policy and does not choose a rule. The owner or a
plan name the rule; this module compiles and audits it.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_once

from . import LabError, need
from . import dataset as D

SCHEMA = "LAB_POPULATION_DATASET_V001"
SPEC_SCHEMA = "LAB_POPULATION_SPEC_V001"
SCOPE_PANEL = "POPULATION_PANEL"
SCOPE_SLICE = "POPULATION_SLICE"
OPS = ("EQ", "NE", "GT", "GE", "LT", "LE", "IN", "NOT_IN")
NUMERIC = ("GT", "GE", "LT", "LE")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _date(value, where):
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as error:
        raise LabError(f"{where}: expected YYYY-MM-DD") from error


def _text(value, where, limit=1000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _fraction(value, where):
    need(type(value) in (int, float) and math.isfinite(float(value))
         and 0.0 <= float(value) <= 1.0, f"{where}_RANGE")
    return float(value)


def _spec(value, base):
    need(isinstance(value, dict), "POPULATION_SPEC_OBJECT")
    need(value.get("schema") == SPEC_SCHEMA, "POPULATION_SPEC_SCHEMA")
    allowed = {"schema", "dataset_id", "version", "parent", "rules", "policy",
               "protected", "known_defects"}
    need(set(value) <= allowed, "POPULATION_SPEC_FIELDS")
    for key in ("dataset_id", "parent", "rules", "policy"):
        need(key in value, f"POPULATION_SPEC_{key.upper()}")
    _text(value["dataset_id"], "POPULATION_DATASET_ID", 80)
    parent = value["parent"]
    need(isinstance(parent, dict) and set(parent) == {"manifest", "sha256"},
         "POPULATION_PARENT_FIELDS")
    _text(parent["manifest"], "POPULATION_PARENT", 500)
    need(isinstance(parent["sha256"], str) and len(parent["sha256"]) == 64,
         "POPULATION_PARENT_SHA256")
    parent_path = Path(parent["manifest"])
    if not parent_path.is_absolute():
        parent_path = (Path(base) / parent_path).resolve()
        parent["manifest"] = str(parent_path)
    need(parent_path.is_file(), "POPULATION_PARENT_MISSING")
    policy = value["policy"]
    need(isinstance(policy, dict), "POPULATION_POLICY")
    need(set(policy) <= {"minimum_rows", "minimum_entities",
                         "maximum_excluded_fraction", "static_columns",
                         "require_point_in_time"}, "POPULATION_POLICY_FIELDS")
    for key in ("minimum_rows", "minimum_entities", "maximum_excluded_fraction"):
        need(key in policy, f"POPULATION_POLICY_{key.upper()}")
    for key in ("minimum_rows", "minimum_entities"):
        need(type(policy[key]) is int and policy[key] >= 1,
             f"POPULATION_POLICY_{key.upper()}")
    _fraction(policy["maximum_excluded_fraction"], "POPULATION_MAX_EXCLUDED")
    need(policy["maximum_excluded_fraction"] < 1.0,
         "POPULATION_MAX_EXCLUDED: a population must keep at least one row")
    static = policy.get("static_columns") or {}
    need(isinstance(static, dict), "POPULATION_STATIC_COLUMNS")
    for column, reason in static.items():
        _text(column, "POPULATION_STATIC_COLUMN", 80)
        _text(reason, "POPULATION_STATIC_REASON", 500)
    if "require_point_in_time" in policy:
        need(type(policy["require_point_in_time"]) is bool,
             "POPULATION_REQUIRE_PIT")
    rules = value["rules"]
    need(isinstance(rules, list) and 1 <= len(rules) <= 32, "POPULATION_RULES")
    for index, rule in enumerate(rules):
        where = f"POPULATION_RULE_{index}"
        need(isinstance(rule, dict), f"{where}_OBJECT")
        need(set(rule) <= {"column", "op", "value", "as_of", "static",
                           "on_missing", "reason"}, f"{where}_FIELDS")
        for key in ("column", "op", "value", "reason"):
            need(key in rule, f"{where}_{key.upper()}")
        _text(rule["column"], f"{where}_COLUMN", 80)
        need(rule["op"] in OPS, f"{where}_OP")
        _text(rule["reason"], f"{where}_REASON", 500)
        if rule["op"] in NUMERIC:
            need(type(rule["value"]) in (int, float)
                 and math.isfinite(float(rule["value"])), f"{where}_VALUE")
        elif rule["op"] in ("IN", "NOT_IN"):
            need(isinstance(rule["value"], list) and rule["value"],
                 f"{where}_VALUE")
            need(all(isinstance(item, (str, int, float)) for item in rule["value"]),
                 f"{where}_VALUE")
        else:
            need(isinstance(rule["value"], (str, int, float, bool)), f"{where}_VALUE")
        need(rule.get("on_missing", "EXCLUDE") in ("EXCLUDE", "KEEP"),
             f"{where}_ON_MISSING")
        if rule.get("static") is True:
            need(rule["column"] in static, f"{where}_STATIC_NOT_DECLARED")
            need("as_of" not in rule, f"{where}_STATIC_AS_OF")
        else:
            _text(rule.get("as_of"), f"{where}_AS_OF", 80)
    protected = value.get("protected")
    if protected is not None:
        need(isinstance(protected, dict) and set(protected) == {"manifest", "sha256"},
             "POPULATION_PROTECTED")
        _text(protected["manifest"], "POPULATION_PROTECTED_MANIFEST", 500)
        need(isinstance(protected["sha256"], str) and len(protected["sha256"]) == 64,
             "POPULATION_PROTECTED_SHA256")
    defects = value.get("known_defects", [])
    need(isinstance(defects, list)
         and all(isinstance(item, str) and len(item) <= 500 for item in defects),
         "POPULATION_DEFECTS")
    return value


def _load(parent_path):
    verified = D.verify(parent_path)
    manifest = read_json(parent_path)
    panel = Path(parent_path).parent / manifest["panel"]
    with panel.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = list(reader)
    return verified, manifest, header, rows


def _matches(rule, row, day):
    raw = str(row.get(rule["column"]) or "").strip()
    if raw == "":
        return None
    if rule["op"] in NUMERIC:
        try:
            value = float(raw)
        except ValueError:
            return False
        target = float(rule["value"])
        return {"GT": value > target, "GE": value >= target,
                "LT": value < target, "LE": value <= target}[rule["op"]]
    if rule["op"] in ("IN", "NOT_IN"):
        items = rule["value"]
        if all(type(item) in (int, float) for item in items):
            try:
                found = float(raw) in {float(item) for item in items}
            except ValueError:
                return False
        else:
            found = raw in {str(item) for item in items}
        return found if rule["op"] == "IN" else not found
    if type(rule["value"]) in (int, float):
        try:
            equal = float(raw) == float(rule["value"])
        except ValueError:
            return False
    else:
        equal = raw == str(rule["value"])
    return equal if rule["op"] == "EQ" else not equal


def _render(spec):
    parent_path = Path(spec["parent"]["manifest"])
    verified, parent, header, rows = _load(parent_path)
    need(verified["sha256"] == spec["parent"]["sha256"], "POPULATION_PARENT_CHANGED")
    columns = parent["columns"]
    date_column, entity_column = columns["date"], columns["entity"]
    need(date_column in header and entity_column in header,
         "POPULATION_PARENT_COLUMNS")
    for rule in spec["rules"]:
        need(rule["column"] not in {"price_adjusted", columns.get("price_adjusted")},
             "ADJUSTED_LEVEL_AS_FILTER")
        need(rule["column"] in header,
             f"POPULATION_RULE_COLUMN:{rule['column']}")
        if rule.get("static") is not True:
            need(rule["as_of"] in header, f"POPULATION_RULE_AS_OF:{rule['as_of']}")
    policy = spec["policy"]
    survivorship = (parent.get("universe") or {}).get("survivorship")
    if policy.get("require_point_in_time"):
        need(survivorship == "POINT_IN_TIME",
             "POPULATION_SURVIVORSHIP: the parent does not declare point-in-time")
        need(parent.get("fixture") in ("PUBLIC", "LICENSED"),
             "POPULATION_SURVIVORSHIP: the parent fixture is not live")
    protected = None
    protected_keys = set()
    if spec.get("protected"):
        protected_path = Path(spec["protected"]["manifest"])
        checked = D.verify(protected_path)
        need(checked["sha256"] == spec["protected"]["sha256"],
             "POPULATION_PROTECTED_CHANGED")
        protected_manifest = read_json(protected_path)
        with (protected_path.parent / protected_manifest["panel"]).open(
                "r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                protected_keys.add((row[protected_manifest["columns"]["date"]],
                                    row[protected_manifest["columns"]["entity"]]))
        protected = {"manifest": str(protected_path), "sha256": checked["sha256"],
                     "rows": len(protected_keys)}
    selected, excluded_rows = [], []
    rule_facts = [{"column": rule["column"], "op": rule["op"], "value": rule["value"],
                   "as_of": rule.get("as_of"), "static": rule.get("static") is True,
                   "reason": rule["reason"], "passed": 0, "excluded": 0,
                   "missing_excluded": 0, "missing_kept": 0}
                  for rule in spec["rules"]]
    per_entity = {}
    for row in rows:
        day = _date(row.get(date_column), "POPULATION_ROW_DATE")
        entity = str(row.get(entity_column))
        keep, first_failure = True, None
        for index, rule in enumerate(spec["rules"]):
            facts = rule_facts[index]
            if rule.get("static") is not True:
                available = str(row.get(rule["as_of"]) or "").strip()
                usable = False
                if available:
                    try:
                        usable = _date(available, "POPULATION_AS_OF") <= day
                    except LabError:
                        usable = False
                if not usable:
                    # A value known only after the decision cannot select the row.
                    if rule.get("on_missing") == "KEEP":
                        facts["missing_kept"] += 1
                        continue
                    facts["missing_excluded"] += 1
                    facts["excluded"] += 1
                    keep, first_failure = False, index
                    break
            verdict = _matches(rule, row, day)
            if verdict is None:
                if rule.get("on_missing") == "KEEP":
                    facts["missing_kept"] += 1
                    continue
                facts["missing_excluded"] += 1
                verdict = False
            if verdict:
                facts["passed"] += 1
                continue
            facts["excluded"] += 1
            keep, first_failure = False, index
            break
        if keep:
            if (row[date_column], entity) in protected_keys:
                raise LabError("POPULATION_CONFIRMATION_OVERLAP")
            selected.append(row)
        else:
            per_entity[entity] = per_entity.get(entity, 0) + 1
            excluded_rows.append({"date": row[date_column], "entity": entity,
                                  "rule": spec["rules"][first_failure]["column"]})
    total = len(rows)
    need(total > 0, "POPULATION_PARENT_EMPTY")
    excluded = total - len(selected)
    fraction = excluded / total
    need(fraction <= policy["maximum_excluded_fraction"],
         f"POPULATION_OVER_SELECTION:{fraction:.6f}>{policy['maximum_excluded_fraction']}")
    entities = {row[entity_column] for row in selected}
    need(len(selected) >= policy["minimum_rows"],
         f"POPULATION_TOO_FEW_ROWS:{len(selected)}")
    need(len(entities) >= policy["minimum_entities"],
         f"POPULATION_TOO_FEW_ENTITIES:{len(entities)}")
    selected.sort(key=lambda row: (row[date_column], row[entity_column]))
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(selected)
    panel = buffer.getvalue().encode("utf-8")
    spec_raw = (json.dumps(spec, indent=2, sort_keys=True) + "\n").encode()
    dates = [row[date_column] for row in selected]
    defects = list(spec.get("known_defects") or [])
    if survivorship != "POINT_IN_TIME":
        defects.append("The parent does not declare point-in-time survivorship; "
                       "this population inherits that limitation.")
    manifest = {
        "schema": SCHEMA, "dataset_id": spec["dataset_id"],
        "derived_base": {"manifest": str(parent_path), "sha256": verified["sha256"]},
        "version": _text(str(spec.get("version", "001")), "POPULATION_VERSION", 40),
        "fixture": parent["fixture"], "source": parent["source"],
        "licence": parent.get("licence"), "columns": columns,
        "universe": {**(parent.get("universe") or {}),
                     "description": f"{spec['dataset_id']}: {parent.get('universe', {}).get('description', '')}"[:1000]},
        "range": {"start": min(dates), "end": max(dates)},
        "rows": len(selected), "entities": len(entities),
        "panel": "panel.csv", "sha256": hashlib.sha256(panel).hexdigest(),
        "parent": {"manifest": str(parent_path), "sha256": verified["sha256"],
                   "dataset_id": parent.get("dataset_id"), "rows": parent["rows"]},
        "spec": "spec.json", "spec_sha256": hashlib.sha256(spec_raw).hexdigest(),
        "rules": rule_facts,
        "exclusions": {"rows": excluded, "fraction": round(fraction, 6),
                       "by_entity": dict(sorted(per_entity.items())),
                       "maximum_excluded_fraction": policy["maximum_excluded_fraction"]},
        "protected": protected,
        "survivorship": {"parent": survivorship,
                         "state": ("DECLARED_POINT_IN_TIME"
                                   if survivorship == "POINT_IN_TIME"
                                   else "INHERITED_UNKNOWN")},
        "population_policy": policy,
        "builder": {"name": "lab_v1.population", "version": "001",
                    "rule": "TIME_SAFE_FILTER_COUNT_AND_VERIFY_ONLY"},
        "scope": SCOPE_PANEL, "known_defects": defects,
        "quality_status": parent.get("quality_status"),
        "gates": (verified.get("gates") if isinstance(verified, dict) else None),
        "created_at_utc": _now(), "authorises": [],
    }
    for key in ("provenance", "return_basis", "policy", "vintages",
                "restated_periods", "delisted_entities"):
        if key in parent:
            manifest[key] = parent[key]
    return manifest, panel


def build(spec_path, out_dir):
    """Write the population once and verify it. Nothing else."""
    spec_path, out_dir = Path(spec_path), Path(out_dir)
    raw = read_json(spec_path)
    need(isinstance(raw, dict), "POPULATION_SPEC_OBJECT")
    need(not out_dir.exists(), "OUTPUT_EXISTS")
    spec = _spec(raw, spec_path.parent)
    manifest, panel = _render(spec)
    out_dir.mkdir(parents=True, exist_ok=False)
    write_once(out_dir / "spec.json",
               (json.dumps(spec, indent=2, sort_keys=True) + "\n").encode())
    write_once(out_dir / "panel.csv", panel)
    write_once(out_dir / "manifest.json",
               (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    verify(out_dir / "manifest.json")
    return manifest, out_dir / "manifest.json"


def verify(manifest_path):
    """Re-derive the selection from the parent and spec. Read-only."""
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    need(isinstance(manifest, dict) and manifest.get("schema") == SCHEMA,
         "POPULATION_MANIFEST_SCHEMA")
    if manifest.get("scope") == SCOPE_SLICE:
        return _verify_slice(manifest_path, manifest)
    need(manifest.get("scope") == SCOPE_PANEL, "POPULATION_SCOPE")
    spec_path = manifest_path.parent / manifest["spec"]
    need(hash_file(spec_path) == manifest["spec_sha256"], "POPULATION_SPEC_CHANGED")
    spec = _spec(read_json(spec_path), spec_path.parent)
    fresh, panel = _render(spec)
    stored = (manifest_path.parent / manifest["panel"]).read_bytes()
    need(hashlib.sha256(stored).hexdigest() == manifest["sha256"],
         "POPULATION_PANEL_HASH")
    need(hashlib.sha256(panel).hexdigest() == manifest["sha256"],
         "POPULATION_PANEL_CHANGED")
    need(fresh["rows"] == manifest["rows"] and fresh["entities"] == manifest["entities"]
         and fresh["range"] == manifest["range"], "POPULATION_PANEL_FACTS")
    for key in ("parent", "derived_base", "columns", "population_policy", "rules",
                "exclusions", "protected", "survivorship", "fixture", "source",
                "licence", "universe", "policy", "provenance", "return_basis",
                "vintages", "restated_periods", "delisted_entities",
                "quality_status", "gates"):
        need(fresh.get(key) == manifest.get(key),
             f"POPULATION_{key.upper()}_CHANGED")
    return {"status": "VERIFIED", "dataset_id": manifest["dataset_id"],
            "sha256": manifest["sha256"], "rows": manifest["rows"],
            "entities": manifest["entities"], "range": manifest["range"],
            "fixture": manifest["fixture"], "parent": manifest["parent"]["sha256"],
            "quality_status": manifest.get("quality_status"),
            "gates": manifest.get("gates"),
            "survivorship": manifest["survivorship"]["state"], "authorises": []}


def slice_panel(manifest_path, start, end, out_dir):
    """Write one date slice of a verified population under the same terms."""
    manifest_path = Path(manifest_path)
    verified = verify(manifest_path)
    manifest = read_json(manifest_path)
    start = _date(start, "POPULATION_SLICE_START").isoformat()
    end = _date(end, "POPULATION_SLICE_END").isoformat()
    need(start <= end, "POPULATION_SLICE_ORDER")
    need(verified["range"]["start"] <= start and end <= verified["range"]["end"],
         "POPULATION_SLICE_OUTSIDE_PARENT")
    with (manifest_path.parent / manifest["panel"]).open(
            "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        selected = [row for row in reader
                    if start <= row[manifest["columns"]["date"]] <= end]
    need(selected, "POPULATION_SLICE_EMPTY")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(selected)
    raw = buffer.getvalue().encode("utf-8")
    write_once(out_dir / "panel.csv", raw)
    dates = [row[manifest["columns"]["date"]] for row in selected]
    child = dict(manifest)
    child.update({"dataset_id": f"{manifest['dataset_id']}-{start}-{end}",
                  "range": {"start": min(dates), "end": max(dates)},
                  "rows": len(selected),
                  "entities": len({row[manifest["columns"]["entity"]] for row in selected}),
                  "sha256": hashlib.sha256(raw).hexdigest(), "panel": "panel.csv",
                  "scope": SCOPE_SLICE,
                  "parent": {"manifest": str(manifest_path.resolve()),
                             "sha256": manifest["sha256"],
                             "dataset_id": manifest["dataset_id"],
                             "rows": manifest["rows"]},
                  "slice_parent": {"manifest": str(manifest_path.resolve()),
                                   "sha256": manifest["sha256"]},
                  "rows_excluded_outside_range": manifest["rows"] - len(selected),
                  "created_at_utc": _now()})
    write_once(out_dir / "manifest.json",
               (json.dumps(child, indent=2, sort_keys=True) + "\n").encode())
    _verify_slice(out_dir / "manifest.json", child)
    return child, out_dir / "manifest.json"


def _verify_slice(manifest_path, manifest):
    parent_path = Path(manifest["slice_parent"]["manifest"])
    parent = D.verify(parent_path)
    need(parent["sha256"] == manifest["slice_parent"]["sha256"],
         "POPULATION_SLICE_PARENT_CHANGED")
    parent_manifest = read_json(parent_path)
    with (parent_path.parent / parent_manifest["panel"]).open(
            "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        rows = [row for row in reader
                if manifest["range"]["start"] <= row[parent_manifest["columns"]["date"]]
                <= manifest["range"]["end"]]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    need(hashlib.sha256(buffer.getvalue().encode("utf-8")).hexdigest()
         == manifest["sha256"], "POPULATION_SLICE_HASH")
    need(manifest["rows"] == len(rows), "POPULATION_SLICE_ROWS")
    return {"status": "VERIFIED", "dataset_id": manifest["dataset_id"],
            "sha256": manifest["sha256"], "rows": manifest["rows"],
            "entities": manifest["entities"], "range": manifest["range"],
            "fixture": manifest["fixture"], "parent": manifest["parent"]["sha256"],
            "quality_status": manifest.get("quality_status"),
            "gates": manifest.get("gates"),
            "survivorship": manifest["survivorship"]["state"], "authorises": []}

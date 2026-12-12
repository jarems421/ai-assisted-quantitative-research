"""Append-only architecture exposure ledger.

A ledger records what the research process saw, not only what an experiment
declared. It complements the programme journal and experiment holdouts. It is
not privacy protection, and it cannot make reused history fresh.

Each row binds one architecture comparison to its versions, protected tasks,
evidence exposure and decision. Rows form a SHA-256 chain. A task or source that
appears in more than one comparison is reported as reuse; a claim of
``GENUINE_FORWARD_UNSEEN`` is refused when its task or source hash was already
exposed.

No provider, network, database or credential is used.
"""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.research.spec import digest

from . import IntelligenceError, need

SCHEMA = "ARCHITECTURE_EXPOSURE_V001"
GENESIS = "0" * 64
FRESHNESS = ("GENUINE_FORWARD_UNSEEN", "WORKFLOW_HELD_OUT", "DEVELOPMENT")
DECISIONS = ("PROPOSED", "ADOPTED", "RESTRICTED", "DEFERRED", "REJECTED", "INCONCLUSIVE")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _hash(value, where):
    need(isinstance(value, str) and len(value) == 64
         and all(character in "0123456789abcdef" for character in value), where)
    return value


def _text(value, where, limit=500):
    need(isinstance(value, str) and 0 < len(value.strip()) <= limit, where)
    return value.strip()


def _string_list(value, where):
    need(isinstance(value, list), where)
    for item in value:
        _text(item, where, 500)
    return list(value)


def _hash_list(value, where):
    need(isinstance(value, list), where)
    for item in value:
        _hash(item, where)
    return list(value)


def _requirement():
    return {
        "schema", "event_id", "created_at", "cohort_id", "programme_id",
        "change", "versions", "comparison",         "exposure", "decision",
        "alternatives",
    }


def _validate(event):
    need(isinstance(event, dict), "EXPOSURE_OBJECT")
    required = _requirement()
    missing = sorted(required - set(event))
    extra = sorted(set(event) - required - {"record_sha256", "previous_sha256"})
    need(not missing, f"EXPOSURE_FIELDS_MISSING:{missing}")
    need(not extra, f"EXPOSURE_FIELDS_EXTRA:{extra}")
    need(event.get("schema") == SCHEMA, "EXPOSURE_SCHEMA")
    event_id = _text(event.get("event_id"), "EXPOSURE_EVENT_ID", 200)
    created = _text(event.get("created_at"), "EXPOSURE_CREATED_AT", 80)
    try:
        datetime.fromisoformat(created.replace("Z", "+00:00"))
    except ValueError as error:
        raise IntelligenceError("EXPOSURE_CREATED_AT") from error
    cohort = _text(event.get("cohort_id"), "EXPOSURE_COHORT", 200)
    programme = _text(event.get("programme_id"), "EXPOSURE_PROGRAMME", 200)

    change = event.get("change")
    need(isinstance(change, dict), "EXPOSURE_CHANGE")
    need(set(change) == {"component", "from_version", "to_version", "reason"},
         "EXPOSURE_CHANGE_FIELDS")
    for key in ("component", "from_version", "to_version", "reason"):
        _text(change.get(key), f"EXPOSURE_CHANGE_{key.upper()}", 500)

    versions = event.get("versions")
    need(isinstance(versions, dict), "EXPOSURE_VERSIONS")
    need(set(versions) == {"commit", "code_schema", "model_registry",
                           "prompt_sha256s", "policy_sha256s",
                           "source_manifest_sha256s"}, "EXPOSURE_VERSION_FIELDS")
    _text(versions.get("commit"), "EXPOSURE_COMMIT", 200)
    _text(versions.get("code_schema"), "EXPOSURE_CODE_SCHEMA", 200)
    _text(versions.get("model_registry"), "EXPOSURE_MODEL_REGISTRY", 200)
    _hash_list(versions.get("prompt_sha256s"), "EXPOSURE_PROMPT_HASHES")
    _hash_list(versions.get("policy_sha256s"), "EXPOSURE_POLICY_HASHES")
    _hash_list(versions.get("source_manifest_sha256s"), "EXPOSURE_SOURCE_HASHES")

    comparison = event.get("comparison")
    need(isinstance(comparison, dict), "EXPOSURE_COMPARISON")
    need(set(comparison) == {"baseline", "challenger", "design", "unit", "endpoint",
                             "protected_tasks", "equal_budget", "practical_margin"},
         "EXPOSURE_COMPARISON_FIELDS")
    _text(comparison.get("baseline"), "EXPOSURE_BASELINE", 500)
    _text(comparison.get("challenger"), "EXPOSURE_CHALLENGER", 500)
    _text(comparison.get("design"), "EXPOSURE_DESIGN", 500)
    _text(comparison.get("unit"), "EXPOSURE_UNIT", 500)
    _text(comparison.get("endpoint"), "EXPOSURE_ENDPOINT", 500)
    _hash_list(comparison.get("protected_tasks"), "EXPOSURE_PROTECTED_TASKS")
    need(type(comparison.get("equal_budget")) is bool, "EXPOSURE_EQUAL_BUDGET")
    _text(comparison.get("practical_margin"), "EXPOSURE_PRACTICAL_MARGIN", 500)

    exposure = event.get("exposure")
    need(isinstance(exposure, dict), "EXPOSURE_EVIDENCE")
    need(set(exposure) == {"task_hashes", "source_hashes", "outcomes_visible",
                           "prior_results_visible", "actors", "contexts",
                           "freshness_claim"}, "EXPOSURE_EVIDENCE_FIELDS")
    _hash_list(exposure.get("task_hashes"), "EXPOSURE_TASK_HASHES")
    _hash_list(exposure.get("source_hashes"), "EXPOSURE_EVIDENCE_SOURCES")
    need(type(exposure.get("outcomes_visible")) is bool, "EXPOSURE_OUTCOMES")
    need(type(exposure.get("prior_results_visible")) is bool, "EXPOSURE_PRIOR_RESULTS")
    _string_list(exposure.get("actors"), "EXPOSURE_ACTORS")
    _string_list(exposure.get("contexts"), "EXPOSURE_CONTEXTS")
    need(exposure.get("freshness_claim") in FRESHNESS, "EXPOSURE_FRESHNESS")

    decision = event.get("decision")
    need(isinstance(decision, dict), "EXPOSURE_DECISION")
    need(set(decision) == {"status", "basis", "reversal_condition"},
         "EXPOSURE_DECISION_FIELDS")
    need(decision.get("status") in DECISIONS, "EXPOSURE_DECISION_STATUS")
    _text(decision.get("basis"), "EXPOSURE_DECISION_BASIS", 1000)
    _text(decision.get("reversal_condition"), "EXPOSURE_REVERSAL", 1000)

    alternatives = event.get("alternatives")
    need(isinstance(alternatives, list), "EXPOSURE_ALTERNATIVES")
    for index, item in enumerate(alternatives):
        need(isinstance(item, dict), f"EXPOSURE_ALTERNATIVE_{index}")
        need(set(item) == {"version", "reason_dropped"},
             f"EXPOSURE_ALTERNATIVE_{index}_FIELDS")
        _text(item.get("version"), f"EXPOSURE_ALTERNATIVE_{index}_VERSION", 500)
        _text(item.get("reason_dropped"), f"EXPOSURE_ALTERNATIVE_{index}_REASON", 1000)
    if event.get("previous_sha256") is not None:
        _hash(event.get("previous_sha256"), "EXPOSURE_PREVIOUS")
    return {"event_id": event_id, "created_at": created, "cohort_id": cohort,
            "programme_id": programme}


def _body(event):
    return {key: value for key, value in event.items() if key != "record_sha256"}


def _read(path, *, missing_ok=False):
    path = Path(path)
    if not path.is_file():
        if missing_ok:
            return []
        raise IntelligenceError(f"EXPOSURE_LEDGER_MISSING:{path}")
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        need(line.strip(), f"EXPOSURE_BLANK_LINE:{number}")
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise IntelligenceError(f"EXPOSURE_JSON:{number}") from error
        rows.append(row)
    return rows


def _verify_rows(rows):
    previous = GENESIS
    seen = set()
    for index, row in enumerate(rows):
        need(isinstance(row, dict), f"EXPOSURE_ROW_{index}")
        _validate(row)
        need(row.get("previous_sha256") == previous, f"EXPOSURE_CHAIN:{index}")
        need(row["event_id"] not in seen, f"EXPOSURE_DUPLICATE:{row['event_id']}")
        seen.add(row["event_id"])
        stated = _hash(row.get("record_sha256"), f"EXPOSURE_RECORD_HASH:{index}")
        need(stated == digest(_body(row)), f"EXPOSURE_RECORD_CHANGED:{index}")
        previous = stated
    return {"schema": SCHEMA + "_VERIFICATION", "status": "VALID",
            "records": len(rows), "head_sha256": previous,
            "event_ids": sorted(seen), "authorises": []}


def verify(path):
    return _verify_rows(_read(path))


def _history(rows):
    tasks, sources, protected = {}, {}, {}
    for row in rows:
        exposure = row["exposure"]
        for value in exposure["task_hashes"]:
            tasks.setdefault(value, []).append(row["event_id"])
        for value in exposure["source_hashes"]:
            sources.setdefault(value, []).append(row["event_id"])
        for value in row["comparison"]["protected_tasks"]:
            protected.setdefault(value, []).append(row["event_id"])
    return tasks, sources, protected


def append(path, event):
    """Append one event after checking its schema, chain and freshness claim."""
    path = Path(path)
    rows = _read(path, missing_ok=True)
    _verify_rows(rows)
    clean = json.loads(json.dumps(event, sort_keys=True))
    info = _validate(clean)
    need(not any(row["event_id"] == info["event_id"] for row in rows),
         f"EXPOSURE_DUPLICATE:{info['event_id']}")
    tasks, sources, protected = _history(rows)
    exposure = clean["exposure"]
    if exposure["freshness_claim"] == "GENUINE_FORWARD_UNSEEN":
        reused = sorted(set(exposure["task_hashes"]).intersection(tasks)
                        | set(exposure["source_hashes"]).intersection(sources))
        need(not reused, f"EXPOSURE_REUSED_NOT_FRESH:{reused[:5]}")
    # A protected task is not automatically exposed by being named in this row;
    # it is exposed when it appears in the row's own evidence or an earlier row.
    named = set(clean["comparison"]["protected_tasks"])
    touched = set(exposure["task_hashes"]).intersection(named)
    touched |= set(clean["comparison"]["protected_tasks"]).intersection(tasks)
    need(not touched, f"EXPOSURE_PROTECTED_TASK:{sorted(touched)[:5]}")
    clean["previous_sha256"] = (rows[-1]["record_sha256"] if rows else GENESIS)
    clean["record_sha256"] = digest(_body(clean))
    raw = (json.dumps(clean, sort_keys=True, allow_nan=False,
                      separators=(",", ":")) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return {"status": "APPENDED", "event_id": clean["event_id"],
            "record_sha256": clean["record_sha256"], "records": len(rows) + 1,
            "authorises": []}


def _new_event(*, cohort_id, programme_id, component, from_version, to_version,
               reason, versions, baseline, challenger, design, unit, endpoint,
               protected_tasks, equal_budget, practical_margin, task_hashes,
               source_hashes, outcomes_visible, prior_results_visible, actors,
               contexts, freshness_claim, decision_status, basis,
               reversal_condition, alternatives=(), created_at=None, event_id=None):
    return {
        "schema": SCHEMA,
        "event_id": event_id or f"AX-{uuid.uuid4().hex[:16].upper()}",
        "created_at": created_at or _now(),
        "cohort_id": cohort_id, "programme_id": programme_id,
        "change": {"component": component, "from_version": from_version,
                   "to_version": to_version, "reason": reason},
        "versions": versions, "comparison": {
            "baseline": baseline, "challenger": challenger, "design": design,
            "unit": unit, "endpoint": endpoint,
            "protected_tasks": list(protected_tasks),
            "equal_budget": equal_budget, "practical_margin": practical_margin,
        },
        "exposure": {
            "task_hashes": list(task_hashes), "source_hashes": list(source_hashes),
            "outcomes_visible": outcomes_visible,
            "prior_results_visible": prior_results_visible,
            "actors": list(actors), "contexts": list(contexts),
            "freshness_claim": freshness_claim,
        },
        "decision": {"status": decision_status, "basis": basis,
                     "reversal_condition": reversal_condition},
        "alternatives": list(alternatives),
        "previous_sha256": GENESIS,
    }


def record(path, **kwargs):
    """Build and append one event. The caller supplies declared values only."""
    return append(path, _new_event(**kwargs))


def report(path):
    """Summarise versions, alternatives, exposures and reuse."""
    rows = _read(path)
    verified = _verify_rows(rows)
    tasks, sources, protected = _history(rows)
    reused_tasks = {key: value for key, value in tasks.items() if len(value) > 1}
    reused_sources = {key: value for key, value in sources.items() if len(value) > 1}
    leaked = {key: value for key, value in protected.items() if len(value) > 1}
    freshness = {}
    for row in rows:
        claim = row["exposure"]["freshness_claim"]
        freshness[claim] = freshness.get(claim, 0) + 1
    return {
        "schema": SCHEMA + "_REPORT",
        "status": verified["status"],
        "records": len(rows),
        "cohorts": sorted({row["cohort_id"] for row in rows}),
        "programmes": sorted({row["programme_id"] for row in rows}),
        "components": sorted({row["change"]["component"] for row in rows}),
        "versions": [{"event_id": row["event_id"], "component": row["change"]["component"],
                      "from": row["change"]["from_version"],
                      "to": row["change"]["to_version"],
                      "decision": row["decision"]["status"]} for row in rows],
        "alternatives": [{"event_id": row["event_id"], "version": item["version"],
                          "reason_dropped": item["reason_dropped"]}
                         for row in rows for item in row["alternatives"]],
        "exposed_tasks": len(tasks), "exposed_sources": len(sources),
        "reused_tasks": reused_tasks, "reused_sources": reused_sources,
        "protected_task_reuse": leaked,
        "freshness": freshness,
        "warnings": [
            *([f"REUSED_TASK:{key}" for key in sorted(reused_tasks)]),
            *([f"REUSED_SOURCE:{key}" for key in sorted(reused_sources)]),
            *([f"PROTECTED_TASK_REUSED:{key}" for key in sorted(leaked)]),
        ],
        "limitations": [
            "A ledger records exposure; it is not privacy protection.",
            "A reused task is not a fresh forward observation, whatever the label.",
            "The ledger does not replace the programme journal or experiment holdout.",
        ],
        "authorises": [],
    }

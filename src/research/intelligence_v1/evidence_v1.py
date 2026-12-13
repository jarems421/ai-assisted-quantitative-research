"""First-run cohort evidence projected from existing research artifacts.

This module is deliberately a **projection**, not a second registry. It reads
the session, comparison, campaign, programme, memory and operator records that
already exist, hashes every source it used, and writes one append-once cohort
record. The source artifacts remain canonical; deleting this projection loses
no primary evidence.

The projection follows the first-run worksheet in
``docs/empirical/first_run.md``. It keeps every proposal, including deferred,
dropped, rejected and missing deliveries, and reconciles each stage as

    entered = advanced + stopped_on_evidence + blocked_or_failed + pending.

It never computes a rate from delivered items alone. An input that was not
supplied is ``NOT_RECORDED``, not zero. A model or AI assessment is never
described as an independent human rating.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.spec import canonical, digest

from . import IntelligenceError, need

SCHEMA = "COHORT_EVIDENCE_V001"
STAGES = ("INTAKE", "GENERATION", "HANDOFF", "FREEZE", "EXECUTION",
          "CONFIRMATION", "ADAPTATION", "MEMORY", "OPERATOR", "PROGRAMME")
DISPOSITIONS = ("advanced", "stopped_on_evidence", "blocked_or_failed", "pending")
CARD_FIELDS = ("title", "mechanism", "predictor", "outcome", "units", "falsifier",
               "source_route", "uncertainty", "measurement")
MEASUREMENT_FIELDS = ("source", "field", "join_key", "population", "window",
                      "expected_n", "cheapest_weakening_check", "analyst_hours")


SECRET_KEYS = ("secret", "token", "api_key", "apikey", "password",
               "credential", "authorization", "private_key")


def _redact(value):
    """Keep a caller's credential fields out of the projection and its sidecar."""
    if isinstance(value, dict):
        clean = {}
        for key, item in value.items():
            lowered = str(key).lower()
            clean[key] = ("[REDACTED]" if any(name in lowered for name in SECRET_KEYS)
                          else _redact(item))
        return clean
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    return value


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _value_sha(value):
    return digest(value)


def _read_any(path):
    """Read JSON or JSONL without silently treating an empty file as JSON."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return []
    if path.suffix.lower() == ".jsonl":
        rows = []
        for number, line in enumerate(text.splitlines(), 1):
            need(line.strip(), f"EVIDENCE_JSONL_BLANK:{number}")
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise IntelligenceError(
                    f"EVIDENCE_JSONL_PARSE:{number}:{path}") from error
        return rows
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        rows = []
        for number, line in enumerate(text.splitlines(), 1):
            need(line.strip(), f"EVIDENCE_JSONL_BLANK:{number}")
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise IntelligenceError(
                    f"EVIDENCE_JSONL_PARSE:{number}:{path}") from error
        return rows


def _source(value, role, sources):
    """Return parsed data and record its path or inline digest.

    File sources are re-hashable by ``verify``. An inline object is accepted for
    programmatic use but is explicitly marked ``REHASHABLE: false`` because its
    bytes no longer exist outside this projection.
    """
    if isinstance(value, (str, Path)):
        path = Path(value)
        need(path.is_file(), f"EVIDENCE_SOURCE_MISSING:{role}:{path}")
        raw = path.read_bytes()
        data = _read_any(path)
        sources.append({
            "role": role, "path": str(path.resolve()), "kind": "FILE",
            "sha256": _sha(raw), "bytes": len(raw), "rehashable": True,
        })
        return data
    need(value is not None, f"EVIDENCE_SOURCE_NONE:{role}")
    raw = canonical(value)
    sources.append({
        "role": role, "path": None, "kind": "INLINE",
        "sha256": _sha(raw), "bytes": len(raw), "rehashable": False,
        "limitation": "INLINE_OBJECT_HAS_NO_EXTERNAL_PATH",
    })
    return json.loads(json.dumps(value, sort_keys=True, default=str))


def _many(values, role, sources):
    """Load records and retain the source path that produced each one."""
    if values is None:
        return []
    if isinstance(values, (str, Path)) or isinstance(values, dict):
        values = [values]
    need(isinstance(values, (list, tuple)), f"EVIDENCE_{role}_LIST")
    out = []
    for value in values:
        data = _source(value, role, sources)
        source_path = sources[-1].get("path")
        if isinstance(data, list):
            out.extend((row, source_path) for row in data)
        else:
            out.append((data, source_path))
    return out


def _card_view(card):
    if not isinstance(card, dict):
        return {"sha256": _value_sha(card), "shape": type(card).__name__}
    view = {key: card.get(key) for key in CARD_FIELDS if key in card}
    measurement = card.get("measurement")
    if isinstance(measurement, dict):
        view["measurement"] = {key: measurement.get(key) for key in MEASUREMENT_FIELDS
                               if key in measurement}
    view["sha256"] = _value_sha(card)
    return view


def _cards_view(cards):
    return [_card_view(card) for card in cards] if isinstance(cards, list) else []


def _prompt_view(prompts):
    out = {}
    if isinstance(prompts, dict):
        for key, value in sorted(prompts.items()):
            if isinstance(value, str):
                out[key] = {"sha256": _sha(value.encode("utf-8")), "chars": len(value)}
    return out


def _usage_view(usage):
    usage = usage if isinstance(usage, dict) else {}
    keys = ("provider", "kind", "calls", "prompt_chars", "reply_chars",
            "refused_repeats", "estimated_tokens", "basis", "usd", "cost_usd",
            "latency_ms", "duration_seconds", "compute_seconds")
    out = {key: usage.get(key) for key in keys if key in usage}
    out["cost_known"] = any(isinstance(usage.get(key), (int, float))
                            for key in ("usd", "cost_usd"))
    out["settled"] = bool(out.get("cost_known"))
    return out


def _session_refinement(session, sources):
    """Read the refinement artifact when the session names one."""
    refinement = session.get("refinement")
    if not isinstance(refinement, dict) or not refinement.get("path"):
        return [], None
    path = Path(refinement["path"])
    if not path.is_file():
        return [], {"status": "MISSING_REFINEMENT", "path": str(path)}
    data = _source(path, "REFINEMENT", sources)
    cards = data.get("cards") if isinstance(data, dict) else None
    need(isinstance(cards, list), "EVIDENCE_REFINEMENT_CARDS")
    return cards, {"path": str(path.resolve()), "sha256": _sha(path.read_bytes())}


def _session_view(session, sources, source_path=None):
    need(isinstance(session, dict), "EVIDENCE_SESSION_OBJECT")
    # The batch record holds the six-to-eight stage-one ideas before card
    # screening. It sits beside the session, so it is read from the same run
    # without adding a new artifact or a second registry.
    batch_data = None
    if source_path:
        batch_path = Path(source_path).parent / "batch" / "batch.json"
        if batch_path.is_file():
            batch_data = _source(batch_path, "SCOUT_BATCH", sources)
    ideas = batch_data.get("ideas") if isinstance(batch_data, dict) else []
    rejected = batch_data.get("rejected") if isinstance(batch_data, dict) else []
    ideas = ideas if isinstance(ideas, list) else []
    rejected = rejected if isinstance(rejected, list) else []
    rejected_by_id = {row.get("id"): row.get("reason") for row in rejected
                      if isinstance(row, dict)}
    cards = session.get("cards") if isinstance(session.get("cards"), list) else []
    final = None
    if isinstance(session.get("cards_final"), list):
        final = session["cards_final"]
    elif isinstance(session.get("cards_used"), list):
        final = session["cards_used"]
    refinement_cards, refinement = _session_refinement(session, sources)
    if final is None and refinement_cards:
        final = refinement_cards
    if final is None:
        final = cards
    handoff = session.get("handoff") if isinstance(session.get("handoff"), dict) else {}
    accepted = handoff.get("accepted") if isinstance(handoff.get("accepted"), list) else []
    deferred = handoff.get("deferred") if isinstance(handoff.get("deferred"), list) else []
    dropped = handoff.get("dropped") if isinstance(handoff.get("dropped"), list) else []
    accepted_index = {row.get("card_index"): row for row in accepted
                      if isinstance(row, dict)}
    deferred_index = {row.get("card_index"): row for row in deferred
                      if isinstance(row, dict)}
    dropped_index = {row.get("card_index"): row for row in dropped
                     if isinstance(row, dict) and row.get("card_index") is not None}
    proposals = []
    batch = session.get("batch_id") or "UNKNOWN_BATCH"
    for index, idea in enumerate(ideas):
        idea = idea if isinstance(idea, dict) else {"value": idea}
        idea_id = idea.get("id")
        reason = rejected_by_id.get(idea_id)
        proposals.append({
            "proposal_id": f"{batch}:idea-{index}", "source": "SCOUT_BATCH",
            "status": "REJECTED" if reason is not None else "UNSCREENED",
            "reason": reason or "IDEA_NOT_CARD", "idea_index": index,
            "original": _redact(idea), "final": None,
            "original_sha256": _value_sha(idea), "final_sha256": None,
        })
    for index, card in enumerate(cards):
        if index in accepted_index:
            status, reason = "ACCEPTED", None
        elif index in deferred_index:
            status, reason = "DEFERRED", deferred_index[index].get("reason")
        elif index in dropped_index:
            status, reason = "REJECTED", dropped_index[index].get("reason")
        elif handoff.get("status"):
            status, reason = "UNSCREENED", "HANDOFF_STATUS_WITHOUT_CARD_DISPOSITION"
        else:
            status, reason = "UNSCREENED", "NO_HANDOFF_RECORDED"
        proposals.append({
            "proposal_id": f"{batch}:card-{index}", "source": "SESSION",
            "status": status, "reason": reason, "card_index": index,
            "original": _card_view(card),
            "final": _card_view(final[index]) if index < len(final) else None,
            "original_sha256": _value_sha(card),
            "final_sha256": _value_sha(final[index]) if index < len(final) else None,
        })
    counts = handoff.get("counts") if isinstance(handoff.get("counts"), dict) else {}
    return {
        "source": source_path,
        "schema": session.get("schema"), "lane": session.get("lane"),
        "batch_id": batch, "objective_sha256": session.get("objective_sha256"),
        "status": session.get("status"),
        "plan_sha256": session.get("plan_sha256"),
        "plan_identity_sha256": session.get("plan_identity_sha256"),
        "memory": session.get("memory"),
        "prompts": _prompt_view(session.get("prompts")),
        "provider": {**(session.get("provider") if isinstance(
                          session.get("provider"), dict) else {}),
                     "model": session.get("model") or session.get("model_id"),
                     "returned_model": session.get("model_returned"),
                     "reasoning": session.get("reasoning")},
        "usage": _usage_view(session.get("usage")),
        "usage_marks": session.get("usage_marks") if isinstance(
            session.get("usage_marks"), dict) else {},
        "original_cards": _cards_view(cards),
        "final_cards": _cards_view(final),
        "original_cards_sha256": _value_sha(cards),
        "final_cards_sha256": _value_sha(final),
        "refinement": refinement or session.get("refinement"),
        "critique": ({"hard": len((session.get("critique") or {}).get("hard") or []),
                      "soft": len((session.get("critique") or {}).get("soft") or []),
                      "findings": len((session.get("critique") or {}).get("findings") or [])}
                     if isinstance(session.get("critique"), dict) else None),
        "handoff": {"status": handoff.get("status"), "counts": counts,
                    "accepted": len(accepted), "deferred": len(deferred),
                    "dropped": len(dropped),
                    "deferred_reasons": [{"card_index": row.get("card_index"),
                                          "reason": row.get("reason")}
                                         for row in deferred if isinstance(row, dict)],
                    "experiments": len(handoff.get("experiments") or [])},
        "batch": {"ideas": len(ideas), "rejected": len(rejected),
                  "cards": len(cards), "source": str(source_path) if source_path else None},
        "proposals": proposals,
    }


def _execution_view(execution, sources, source_path=None):
    need(isinstance(execution, dict), "EVIDENCE_EXECUTION_OBJECT")
    items = execution.get("items") if isinstance(execution.get("items"), list) else []
    failures = execution.get("failures") if isinstance(execution.get("failures"), list) else []
    by_arm = execution.get("by_arm") if isinstance(execution.get("by_arm"), dict) else {}
    arms = set(by_arm) | {row.get("arm") for row in items if isinstance(row, dict)} \
        | {row.get("arm") for row in failures if isinstance(row, dict)}
    proposals, slots = [], []
    for arm in sorted(value for value in arms if value):
        delivered = [row for row in items if isinstance(row, dict) and row.get("arm") == arm]
        failed = [row for row in failures if isinstance(row, dict) and row.get("arm") == arm]
        batches = by_arm.get(arm, {}).get("batches") if isinstance(
            by_arm.get(arm), dict) else None
        delivered_batches = {row.get("batch_id") for row in delivered}
        failed_batches = {row.get("batch_id") for row in failed}
        all_batches = delivered_batches | failed_batches
        if isinstance(batches, int):
            need(batches >= len(all_batches), f"EVIDENCE_EXECUTION_BATCH_COUNT:{arm}")
        else:
            batches = len(all_batches)
        for row in delivered:
            card = row.get("card")
            original = row.get("original_card", card)
            proposals.append({
                "proposal_id": f"{arm}:{row.get('batch_id')}:{row.get('card_id')}",
                "source": "COMPARISON", "status": "DELIVERED", "reason": None,
                "arm": arm, "batch_id": row.get("batch_id"),
                "original": _card_view(original), "final": _card_view(card),
                "original_sha256": _value_sha(original),
                "final_sha256": _value_sha(card),
            })
        for row in failed:
            proposals.append({
                "proposal_id": f"{arm}:{row.get('batch_id')}:FAILED",
                "source": "COMPARISON", "status": "MISSING_DELIVERY",
                "reason": row.get("error", "ARM_FAILED"), "arm": arm,
                "batch_id": row.get("batch_id"), "original": None, "final": None,
                "original_sha256": None, "final_sha256": None,
            })
        for batch in sorted(value for value in all_batches if value):
            if batch in failed_batches:
                slot_status, reason = "blocked_or_failed", "ARM_FAILED"
            elif batch in delivered_batches:
                slot_status, reason = "advanced", None
            else:
                slot_status, reason = "pending", "NO_TERMINAL_RECORD"
            slots.append({"unit_id": f"{arm}:{batch}", "arm": arm, "batch_id": batch,
                          "disposition": slot_status, "reason": reason})
        # A declared batch with no observed item or failure remains owed.
        if isinstance(by_arm.get(arm), dict):
            owed = max(0, batches - len(all_batches))
            for index in range(owed):
                slots.append({"unit_id": f"{arm}:pending-{index + 1}", "arm": arm,
                              "batch_id": None, "disposition": "pending",
                              "reason": "ASSIGNED_BATCH_NOT_OBSERVED"})
    return {
        "source": source_path,
        "schema": execution.get("schema"), "status": execution.get("status"),
        "objective_sha256": execution.get("objective_sha256"),
        "counts": execution.get("count"),
        "by_arm": by_arm, "slots": slots, "proposals": proposals,
        "failures": [{"arm": row.get("arm"), "batch_id": row.get("batch_id"),
                      "error": row.get("error")} for row in failures
                     if isinstance(row, dict)],
        "endpoint": execution.get("endpoint"),
    }


def _campaign_view(campaign):
    manifest = campaign.get("manifest") or {}
    plan = campaign.get("plan") or {}
    rows = campaign.get("ledger") or []
    confirmation = campaign.get("confirmation")
    experiments = manifest.get("experiments") if isinstance(
        manifest.get("experiments"), list) else []
    records = {}
    for row in rows:
        record = row.get("record") if isinstance(row, dict) else None
        if isinstance(record, dict):
            records.setdefault(record.get("experiment_id"), []).append(record)
    frozen = bool(plan.get("plan_sha256") or manifest.get("plan_sha256"))
    units, proposals = [], []
    for index, experiment in enumerate(experiments):
        if not isinstance(experiment, dict):
            continue
        experiment_id = experiment.get("id") or f"EXPERIMENT-{index + 1}"
        history = records.get(experiment_id, [])
        errors = [row for row in history if row.get("status") == "ERROR"]
        stops = [row for row in history if row.get("status") in {"FAIL", "SKIP"}]
        passes = [row for row in history if row.get("status") == "PASS"]
        if not frozen:
            disposition = "pending"
            reason = "NOT_FROZEN"
        elif errors:
            disposition, reason = "blocked_or_failed", errors[-1].get("failure_class") or "STAGE_ERROR"
        elif stops:
            disposition, reason = "stopped_on_evidence", stops[-1].get("failure_class") or "STAGE_FAIL"
        elif passes:
            disposition, reason = "advanced", None
        else:
            disposition, reason = "pending", "NO_LEDGER_RECORD"
        assigned = {"unit_id": experiment_id, "disposition": disposition,
                    "reason": reason, "stage": "EXECUTION"}
        units.append(assigned)
        proposals.append({
            "proposal_id": f"CAMPAIGN:{experiment_id}", "source": "CAMPAIGN",
            "status": "FROZEN" if frozen else "PENDING", "reason": reason,
            "campaign_id": manifest.get("campaign_id"), "experiment_id": experiment_id,
            "original": {"hypothesis": experiment.get("hypothesis"),
                         "family": experiment.get("family"),
                         "comparison_family": experiment.get("comparison_family")},
            "final": None, "original_sha256": _value_sha(experiment),
            "final_sha256": None,
        })
    confirmation_status = None
    if isinstance(confirmation, dict):
        confirmation_status = confirmation.get("status")
    return {
        "campaign_id": manifest.get("campaign_id"),
        "fixture": manifest.get("fixture"),
        "schema": manifest.get("schema"),
        "plan_sha256": plan.get("plan_sha256") or manifest.get("plan_sha256"),
        "frozen": frozen,
        "experiments": len(experiments),
        "ledger_records": len(records),
        "rules": manifest.get("rules") if isinstance(manifest.get("rules"), dict) else {},
        "programme": manifest.get("programme"),
        "selection": manifest.get("selection"),
        "confirmation_status": confirmation_status,
        "units": units, "proposals": proposals,
        "sources": campaign.get("sources", []),
    }


def _campaign_records(value, sources):
    """Read one campaign directory, manifest or explicit artifact bundle."""
    if isinstance(value, dict) and set(value) <= {"manifest", "plan", "ledger",
                                                  "confirmation"} \
            and "manifest" in value:
        before = len(sources)
        manifest = _source(value["manifest"], "CAMPAIGN_MANIFEST", sources)
        plan = (_source(value["plan"], "CAMPAIGN_PLAN", sources)
                if value.get("plan") not in (None, {}, []) else {})
        ledger = (_source(value["ledger"], "CAMPAIGN_LEDGER", sources)
                  if value.get("ledger") not in (None, {}, []) else [])
        confirmation = (_source(value["confirmation"], "CONFIRMATION", sources)
                        if value.get("confirmation") not in (None, {}, []) else None)
        return {"manifest": manifest, "plan": plan, "ledger": ledger,
                "confirmation": confirmation, "sources": sources[before:]}
    if isinstance(value, dict):
        data = _source(value, "CAMPAIGN_MANIFEST", sources)
        return {"manifest": data, "plan": {}, "ledger": [], "confirmation": None,
                "sources": [row for row in sources if row.get("role") == "CAMPAIGN_MANIFEST"]}
    path = Path(value)
    need(path.exists(), f"EVIDENCE_CAMPAIGN_MISSING:{path}")
    base = path if path.is_dir() else path.parent
    manifest_path = path if path.is_file() else None
    if manifest_path is None:
        for name in ("campaign.json", "manifest.json"):
            candidate = base / name
            if candidate.is_file():
                manifest_path = candidate
                break
    need(manifest_path is not None, f"EVIDENCE_CAMPAIGN_MANIFEST:{path}")
    before = len(sources)
    manifest = _source(manifest_path, "CAMPAIGN_MANIFEST", sources)
    plan = {}
    if (base / "plan.json").is_file():
        plan = _source(base / "plan.json", "CAMPAIGN_PLAN", sources)
    ledger = []
    if (base / "trials.jsonl").is_file():
        ledger = _source(base / "trials.jsonl", "CAMPAIGN_LEDGER", sources)
    confirmation = None
    if (base / "confirmation.json").is_file():
        confirmation = _source(base / "confirmation.json", "CONFIRMATION", sources)
    return {"manifest": manifest, "plan": plan, "ledger": ledger,
            "confirmation": confirmation, "sources": sources[before:]}


def _stage(name, units, *, recorded=True, reason=None):
    """One reconciled stage. Every unit gets exactly one first disposition."""
    if not recorded:
        return {"status": "NOT_RECORDED", "recorded": False, "reason": reason,
                "entered": 0, **{key: 0 for key in DISPOSITIONS}, "units": []}
    clean = []
    counts = {key: 0 for key in DISPOSITIONS}
    seen = set()
    for index, unit in enumerate(units):
        need(isinstance(unit, dict), f"EVIDENCE_{name}_UNIT_{index}")
        need(unit.get("disposition") in DISPOSITIONS,
             f"EVIDENCE_{name}_DISPOSITION:{unit.get('disposition')}")
        unit_id = unit.get("unit_id")
        need(isinstance(unit_id, str) and unit_id, f"EVIDENCE_{name}_UNIT_ID")
        need(unit_id not in seen, f"EVIDENCE_{name}_UNIT_DUPLICATE:{unit_id}")
        seen.add(unit_id)
        counts[unit["disposition"]] += 1
        clean.append({**unit, "stage": name})
    entered = len(clean)
    need(entered == sum(counts.values()), f"EVIDENCE_{name}_UNRECONCILED")
    return {"status": "RECONCILED", "recorded": True, "reason": reason,
            "entered": entered, **counts, "units": clean}


def _rate(numerator, denominator):
    if not denominator:
        return {"status": "NOT_COMPUTABLE", "value": None,
                "reason": "NO_ASSIGNED_DENOMINATOR"}
    return {"status": "COMPUTED", "value": round(numerator / denominator, 6),
            "numerator": numerator, "denominator": denominator}


def _intake_stage(assigned_slots):
    if assigned_slots is None:
        return _stage("INTAKE", [], recorded=False, reason="NO_INTAKE_SOURCE")
    if isinstance(assigned_slots, int):
        need(assigned_slots >= 0, "EVIDENCE_ASSIGNED_SLOTS")
        units = [{"unit_id": f"slot-{index + 1}", "disposition": "pending",
                  "reason": "COUNT_ONLY_NO_SLOT_STATUS"}
                 for index in range(assigned_slots)]
        return _stage("INTAKE", units,
                      reason="COUNT_ONLY; per-slot status is missing")
    need(isinstance(assigned_slots, (list, tuple)), "EVIDENCE_ASSIGNED_SLOTS")
    units = []
    for index, row in enumerate(assigned_slots):
        need(isinstance(row, dict), f"EVIDENCE_SLOT_{index}")
        status = str(row.get("status") or "PENDING").upper()
        if status in {"ADVANCED", "DELIVERED", "COMPLETE", "COMPLETED"}:
            disposition = "advanced"
        elif status in {"REJECTED", "STOPPED", "DEFERRED", "REFUSED"}:
            disposition = "stopped_on_evidence"
        elif status in {"FAILED", "ERROR", "BLOCKED"}:
            disposition = "blocked_or_failed"
        else:
            disposition = "pending"
        units.append({"unit_id": str(row.get("slot_id") or f"slot-{index + 1}"),
                      "disposition": disposition,
                      "reason": row.get("reason") or status,
                      "difficulty": row.get("difficulty"),
                      "prior_exposure": row.get("prior_exposure")})
    return _stage("INTAKE", units)


def _worksheet_map(*, sessions, executions, campaigns, programme, memory, adaptive,
                   operator):
    def status(flag, automatic="AUTOMATIC", fallback="MISSING"):
        return automatic if flag else fallback
    return [
        {"section": "A. Before the first proposal", "field": "Decision and scope",
         "status": "MISSING", "artifact": "owner declaration",
         "note": "Owner, cohort reason, intended population and exclusion codes need a declared intake record."},
        {"section": "A. Before the first proposal", "field": "Baseline",
         "status": "PARTIAL", "artifact": "configuration + session plan hashes",
         "note": "Commit, environment and active features are derivable when configuration is supplied; the comparator and deadline are not."},
        {"section": "A. Before the first proposal", "field": "Information boundary",
         "status": "PARTIAL", "artifact": "objective knowledge_cutoff + exposure register",
         "note": "The cutoff is recorded when declared; prior exposure and reserved assessments need a separate declaration."},
        {"section": "A. Before the first proposal", "field": "Resource contract",
         "status": "PARTIAL", "artifact": "campaign rules + provider usage",
         "note": "Declared ceilings and observed calls are present; settled dollars and human-minute budgets are often absent."},
        {"section": "A. Before the first proposal", "field": "Independent review",
         "status": "MISSING", "artifact": "human review record",
         "note": "AI assessments and multiple AI contexts are not independent human ratings."},
        {"section": "A. Before the first proposal", "field": "Analysis lock",
         "status": "MISSING", "artifact": "owner analysis plan",
         "note": "Unit, contrast, error family and stopping rule need a separate prospective record."},
        {"section": "B. Before authorising the pilot", "field": "Rights, custody and eligibility",
         "status": "PARTIAL", "artifact": "dataset/custody/eligibility artifacts",
         "note": "Present only when those artifacts are supplied; this projection cannot grant rights."},
        {"section": "B. Before authorising the pilot", "field": "Point-in-time reconstruction",
         "status": "PARTIAL", "artifact": "campaign dataset and source hashes",
         "note": "A manifest hash is not an independent reconstruction of vintages, clocks or exits."},
        {"section": "B. Before authorising the pilot", "field": "Pilot design and comparison groups",
         "status": "PARTIAL", "artifact": "campaign manifest + rules",
         "note": "Declared groups and rules are present; structural feasibility needs the validator, not this ledger."},
        {"section": "C. Capture during work", "field": "Objective or assigned slot",
         "status": status(sessions or executions), "artifact": "session / execution records",
         "note": "Objective, batch, lane and assigned batches are projected; intake eligibility and difficulty need a separate record."},
        {"section": "C. Capture during work", "field": "Call and revision",
         "status": status(sessions or executions), "artifact": "usage, usage_marks, prompts, refinement",
         "note": "Calls, token estimates and prompt hashes are present; requested versus returned model, latency and settled cost may be absent."},
        {"section": "C. Capture during work", "field": "Card, before and after review",
         "status": status(sessions or executions), "artifact": "original/final cards + handoff dispositions",
         "note": "Original and final hashes are retained; human mechanism clustering and independent labels are not."},
        {"section": "C. Capture during work", "field": "Measurement, before outcome inspection",
         "status": "DERIVABLE" if sessions or executions else "MISSING",
         "artifact": "card measurement + dataset artifacts",
         "note": "The proposed plan is projected; coverage, unmatched entities and independent reconstruction are not."},
        {"section": "C. Capture during work", "field": "Campaign and trial",
         "status": status(campaigns), "artifact": "campaign manifest, plan, trials.jsonl",
         "note": "Declared experiments, plan hash and ledger outcomes are present; manual overrides and wait time may be absent."},
        {"section": "C. Capture during work", "field": "Selection and confirmation",
         "status": "PARTIAL" if campaigns else "MISSING", "artifact": "campaign summary, confirmation, programme",
         "note": "Stored outcomes are projected; eligibility losses and unresolved limits need the report and programme journal."},
        {"section": "C. Capture during work", "field": "Learning and follow-up",
         "status": "PARTIAL" if memory or programme else "MISSING", "artifact": "armoury.jsonl, programme, adaptive journal",
         "note": "Memory records and decisions are counted; pre-advice judgement and prospective outcomes need separate records."},
        {"section": "C. Capture during work", "field": "Operator session",
         "status": status(operator), "artifact": "operator events",
         "note": "Only events supplied by the caller are present; the Hall cannot infer human minutes or comprehension."},
        {"section": "D. Close the cohort", "field": "Delivery and denominators",
         "status": "AUTOMATIC" if sessions or executions else "MISSING",
         "artifact": "this projection",
         "note": "Every observed slot is retained, including missing deliveries; no rate uses delivered items alone."},
        {"section": "D. Close the cohort", "field": "Research quality and human review",
         "status": "MISSING", "artifact": "independent review record",
         "note": "This ledger records process evidence, not verified defensible human decisions."},
    ]


def capture(*, cohort_id, out, objective=None, assigned_slots=None, configuration=None,
            sessions=(), executions=(), campaigns=(), programme=None, memory=None,
            adaptive=None, operator_events=(), created_at=None):
    """Build one append-once ``COHORT_EVIDENCE_V001`` artifact.

    Inputs may be paths or already-loaded objects. Paths are preferred because
    only file sources can be re-hashed by ``verify``. The function calls no
    provider, opens no network connection and copies no prompt text.
    """
    need(isinstance(cohort_id, str) and cohort_id.strip(), "EVIDENCE_COHORT_ID")
    need(isinstance(out, (str, Path)), "EVIDENCE_OUT")
    out = Path(out)
    need(not out.exists(), f"EVIDENCE_ALREADY_EXISTS:{out}")
    sources = []
    session_rows = _many(sessions, "SESSION", sources)
    execution_rows = _many(executions, "EXECUTION", sources)
    campaign_rows = []
    if campaigns is not None:
        rows = campaigns if isinstance(campaigns, (list, tuple)) else [campaigns]
        for row in rows:
            campaign_rows.append(_campaign_records(row, sources))
    programme_data = _source(programme, "PROGRAMME", sources) if programme is not None else None
    memory_data = _source(memory, "MEMORY", sources) if memory is not None else None
    adaptive_data = _source(adaptive, "ADAPTIVE", sources) if adaptive is not None else None
    if operator_events:
        if isinstance(operator_events, (str, Path)):
            operator_data = _source(operator_events, "OPERATOR", sources)
        else:
            # Operator events are usually supplied in memory. Write them once as
            # a sidecar source so verify can re-hash every input, not only files
            # that already existed.
            sidecar = out.with_name(out.name + ".operator-events.json")
            need(not sidecar.exists(), f"EVIDENCE_OPERATOR_SIDECAR_EXISTS:{sidecar}")
            raw = (json.dumps(_redact(list(operator_events)), indent=2, sort_keys=True,
                              default=str) + "\n").encode("utf-8")
            sidecar.parent.mkdir(parents=True, exist_ok=True)
            with sidecar.open("xb") as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            operator_data = _source(sidecar, "OPERATOR", sources)
    else:
        operator_data = None

    session_views = [_session_view(row, sources, source_path)
                     for row, source_path in session_rows]
    execution_views = [_execution_view(row, sources, source_path)
                       for row, source_path in execution_rows]
    campaign_views = [_campaign_view(row) for row in campaign_rows]

    proposals = []
    for view in session_views:
        proposals.extend(view["proposals"])
    for view in execution_views:
        proposals.extend(view["proposals"])
    for view in campaign_views:
        proposals.extend(view["proposals"])

    generation_units = []
    handoff_units = []
    for view in session_views:
        if view["status"] in {"READY_FOR_LAB_HANDOFF", "READY"}:
            generation_units.append({"unit_id": view["batch_id"], "disposition": "advanced",
                                     "reason": view["status"]})
        elif view["status"] in {"BLOCKED_NO_ACCEPTED_CARD", "DEFERRED_NO_FROZEN_SPECS"}:
            generation_units.append({"unit_id": view["batch_id"],
                                     "disposition": "stopped_on_evidence",
                                     "reason": view["status"]})
        elif view["status"] in {"ERROR", "FAILED"}:
            generation_units.append({"unit_id": view["batch_id"],
                                     "disposition": "blocked_or_failed",
                                     "reason": view["status"]})
        else:
            generation_units.append({"unit_id": view["batch_id"], "disposition": "pending",
                                     "reason": "NO_TERMINAL_SESSION_STATUS"})
        if view["handoff"]["experiments"]:
            handoff_units.append({"unit_id": view["batch_id"], "disposition": "advanced",
                                  "reason": "ACCEPTED_CARDS"})
        elif view["handoff"]["deferred"]:
            handoff_units.append({"unit_id": view["batch_id"],
                                  "disposition": "stopped_on_evidence",
                                  "reason": "ALL_CARDS_DEFERRED"})
        else:
            handoff_units.append({"unit_id": view["batch_id"], "disposition": "pending",
                                  "reason": "NO_HANDOFF"})

    execution_units = []
    for view in execution_views:
        execution_units.extend(view["slots"])

    freeze_units, campaign_execution_units, confirmation_units = [], [], []
    for view in campaign_views:
        for unit in view["units"]:
            freeze_units.append({"unit_id": f"{view['campaign_id']}:{unit['unit_id']}",
                                 "disposition": "advanced" if view["frozen"] else "pending",
                                 "reason": "FROZEN" if view["frozen"] else "NOT_FROZEN"})
            campaign_execution_units.append({
                "unit_id": f"{view['campaign_id']}:{unit['unit_id']}",
                "disposition": unit["disposition"], "reason": unit["reason"]})
        if view["confirmation_status"]:
            status = view["confirmation_status"]
            if status in {"CONFIRMED", "EXPLORATORY_CONFIRMED"}:
                disposition = "advanced"
            elif status in {"SUPPORTED_BELOW_DECLARED_EFFECT", "REJECTED",
                           "UNDERPOWERED", "NOT_RUN",
                           # Interval readings are scientific results, not
                           # operational failures. They are non-promoting.
                           "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE",
                           "EVIDENCE_AGAINST_DECLARED_MAGNITUDE",
                           "MAGNITUDE_UNCERTAIN"}:
                disposition = "stopped_on_evidence"
            else:
                disposition = "blocked_or_failed"
            confirmation_units.append({"unit_id": f"{view['campaign_id']}:confirmation",
                                       "disposition": disposition, "reason": status})

    memory_units = []
    if isinstance(memory_data, list):
        for index, row in enumerate(memory_data):
            if not isinstance(row, dict):
                continue
            memory_units.append({"unit_id": str(row.get("record_id") or f"memory-{index + 1}"),
                                 "disposition": "advanced",
                                 "reason": row.get("kind") or "RECORDED"})
    elif isinstance(memory_data, dict) and isinstance(memory_data.get("records"), list):
        for index, row in enumerate(memory_data["records"]):
            if isinstance(row, dict):
                memory_units.append({"unit_id": str(row.get("record_id") or f"memory-{index + 1}"),
                                     "disposition": "advanced",
                                     "reason": row.get("kind") or "RECORDED"})

    adaptive_units = []
    if isinstance(adaptive_data, list):
        for index, row in enumerate(adaptive_data):
            if not isinstance(row, dict):
                continue
            status = str(row.get("status") or "").upper()
            if status in {"EXECUTED", "COMPLETE", "COMPLETED"}:
                disposition = "advanced"
            elif status in {"REFUSED", "STOPPED"}:
                disposition = "stopped_on_evidence"
            elif status in {"ERROR", "FAILED"}:
                disposition = "blocked_or_failed"
            else:
                disposition = "pending"
            adaptive_units.append({"unit_id": str(row.get("child_id") or f"adaptive-{index + 1}"),
                                   "disposition": disposition,
                                   "reason": row.get("reason") or status or "NO_STATUS"})
    elif isinstance(adaptive_data, dict):
        for index, row in enumerate(adaptive_data.get("records") or []):
            if isinstance(row, dict):
                status = str(row.get("status") or "").upper()
                adaptive_units.append({"unit_id": str(row.get("child_id") or f"adaptive-{index + 1}"),
                                       "disposition": ("advanced" if status in {"EXECUTED", "COMPLETE"}
                                                       else "stopped_on_evidence" if status in {"REFUSED", "STOPPED"}
                                                       else "pending"),
                                       "reason": row.get("reason") or status or "NO_STATUS"})

    operator_units = []
    if operator_data:
        for index, row in enumerate(operator_data):
            if not isinstance(row, dict):
                continue
            status = str(row.get("status") or "RECORDED").upper()
            operator_units.append({"unit_id": str(row.get("event_id") or f"operator-{index + 1}"),
                                   "disposition": ("blocked_or_failed" if status in {"ERROR", "FAILED"}
                                                   else "advanced"),
                                   "reason": row.get("action") or status})

    programme_units = []
    if isinstance(programme_data, dict):
        runs = programme_data.get("runs")
        if isinstance(runs, dict):
            for run_id, run in sorted(runs.items()):
                status = str((run or {}).get("status") or "").upper()
                if status in {"COMPLETE", "COMPLETED", "VERIFIED"}:
                    disposition = "advanced"
                elif status in {"REFUSED", "STOPPED", "REJECTED"}:
                    disposition = "stopped_on_evidence"
                elif status in {"ERROR", "FAILED"}:
                    disposition = "blocked_or_failed"
                else:
                    disposition = "pending"
                programme_units.append({"unit_id": f"run:{run_id}",
                                        "disposition": disposition,
                                        "reason": status or "NO_STATUS"})

    stages = {
        "INTAKE": _intake_stage(assigned_slots),
        "GENERATION": _stage("GENERATION", generation_units,
                             recorded=bool(session_views),
                             reason=None if session_views else "NO_SESSION_SOURCE"),
        "HANDOFF": _stage("HANDOFF", handoff_units,
                          recorded=bool(session_views),
                          reason=None if session_views else "NO_SESSION_SOURCE"),
        "FREEZE": _stage("FREEZE", freeze_units,
                         recorded=bool(campaign_views),
                         reason=None if campaign_views else "NO_CAMPAIGN_SOURCE"),
        "EXECUTION": _stage("EXECUTION", campaign_execution_units,
                            recorded=bool(campaign_views),
                            reason=None if campaign_views else "NO_CAMPAIGN_SOURCE"),
        "CONFIRMATION": _stage("CONFIRMATION", confirmation_units,
                               recorded=bool(campaign_views),
                               reason=None if campaign_views else "NO_CAMPAIGN_SOURCE"),
        "ADAPTATION": _stage("ADAPTATION", adaptive_units,
                             recorded=adaptive_data is not None,
                             reason=None if adaptive_data is not None else "NO_ADAPTIVE_SOURCE"),
        "MEMORY": _stage("MEMORY", memory_units,
                         recorded=memory_data is not None,
                         reason=None if memory_data is not None else "NO_MEMORY_SOURCE"),
        "OPERATOR": _stage("OPERATOR", operator_units,
                           recorded=operator_data is not None,
                           reason=None if operator_data is not None else "NO_OPERATOR_SOURCE"),
        "PROGRAMME": _stage("PROGRAMME", programme_units,
                            recorded=programme_data is not None,
                            reason=None if programme_data is not None else "NO_PROGRAMME_SOURCE"),
    }

    assigned_batches = sum(len(view["slots"]) for view in execution_views)
    delivered_batches = sum(1 for view in execution_views for unit in view["slots"]
                            if unit["disposition"] == "advanced")
    failed_batches = sum(1 for view in execution_views for unit in view["slots"]
                         if unit["disposition"] == "blocked_or_failed")
    pending_batches = sum(1 for view in execution_views for unit in view["slots"]
                          if unit["disposition"] == "pending")
    declared_campaign = sum(view["experiments"] for view in campaign_views)
    frozen_campaign = sum(view["experiments"] for view in campaign_views if view["frozen"])
    completed_campaign = sum(1 for view in campaign_views for unit in view["units"]
                             if unit["disposition"] == "advanced")
    stopped_campaign = sum(1 for view in campaign_views for unit in view["units"]
                           if unit["disposition"] == "stopped_on_evidence")
    failed_campaign = sum(1 for view in campaign_views for unit in view["units"]
                          if unit["disposition"] == "blocked_or_failed")
    pending_campaign = sum(1 for view in campaign_views for unit in view["units"]
                           if unit["disposition"] == "pending")

    denominators = {
        "intake": {"assigned": len(assigned_slots) if isinstance(assigned_slots, (list, tuple))
                   else assigned_slots if isinstance(assigned_slots, int) else None,
                   "recorded": assigned_slots is not None},
        "generation": {"sessions": len(session_views),
                       "ideas": sum(view["batch"]["ideas"] for view in session_views),
                       "rejected_ideas": sum(view["batch"]["rejected"]
                                              for view in session_views),
                       "original_cards": sum(len(view["original_cards"]) for view in session_views),
                       "final_cards": sum(len(view["final_cards"]) for view in session_views)},
        "handoff": {"accepted": sum(view["handoff"]["accepted"] for view in session_views),
                    "deferred": sum(view["handoff"]["deferred"] for view in session_views),
                    "dropped": sum(view["handoff"].get("dropped", 0) for view in session_views),
                    "entered_cards": sum(len(view["original_cards"]) for view in session_views)},
        "comparison": {"assigned_batches": assigned_batches,
                       "delivered_batches": delivered_batches,
                       "failed_batches": failed_batches,
                       "pending_batches": pending_batches,
                       "delivered_cards": sum(1 for view in execution_views
                                              for proposal in view["proposals"]
                                              if proposal["status"] == "DELIVERED")},
        "campaign": {"declared_experiments": declared_campaign,
                     "frozen_experiments": frozen_campaign,
                     "advanced": completed_campaign,
                     "stopped_on_evidence": stopped_campaign,
                     "blocked_or_failed": failed_campaign,
                     "pending": pending_campaign},
        "confirmation": {"attempted": len(confirmation_units),
                         "confirmed": sum(1 for unit in confirmation_units
                                          if unit["disposition"] == "advanced")},
    }
    def _usage_total(key):
        return sum((view.get("usage") or {}).get(key, 0) or 0 for view in session_views)

    compute_seconds = (_usage_total("compute_seconds")
                       + _usage_total("duration_seconds"))
    effort = {
        "provider_calls": _usage_total("calls"),
        "estimated_tokens": _usage_total("estimated_tokens"),
        "prompt_chars": _usage_total("prompt_chars"),
        "reply_chars": _usage_total("reply_chars"),
        "compute_seconds": compute_seconds,
        "operator_minutes": sum((row.get("minutes") or 0)
                                for row in (operator_data or [])
                                if isinstance(row, dict)),
        "usd_settled": _usage_total("usd") + _usage_total("cost_usd"),
        "cost_status": ("SETTLED_FIELD_PRESENT" if any(
            (view.get("usage") or {}).get("cost_known") for view in session_views)
            else "UNKNOWN_OR_ESTIMATE_ONLY"),
        "duration_status": ("RECORDED" if compute_seconds else "NOT_RECORDED"),
    }
    rates = {
        "generation_session_advance": _rate(stages["GENERATION"]["advanced"],
                                            stages["GENERATION"]["entered"]),
        "handoff_card_acceptance": _rate(denominators["handoff"]["accepted"],
                                         denominators["handoff"]["entered_cards"]),
        "comparison_batch_delivery": _rate(delivered_batches, assigned_batches),
        "campaign_execution_completion": _rate(completed_campaign, declared_campaign),
        "confirmation_success": _rate(denominators["confirmation"]["confirmed"],
                                      denominators["confirmation"]["attempted"]),
    }

    body = {
        "schema": SCHEMA,
        "cohort": {"cohort_id": cohort_id, "created_at_utc": created_at or _now(),
                   "objective": _redact(objective) if isinstance(objective, dict) else {},
                   "configuration": _redact(configuration) if isinstance(configuration, dict) else {}},
        "sources": sources,
        "sessions": session_views,
        "executions": execution_views,
        "campaigns": campaign_views,
        "programme": _redact(programme_data) if isinstance(programme_data, dict) else None,
        "memory": {"records": len(memory_units),
                   "kinds": sorted({unit["reason"] for unit in memory_units if unit["reason"]})},
        "adaptive": {"records": len(adaptive_units),
                     "decisions": adaptive_units},
        "operator": {"events": operator_units},
        "proposals": proposals,
        "denominators": denominators,
        "rates": rates,
        "effort": effort,
        "stages": stages,
        "worksheet_map": _worksheet_map(
            sessions=bool(session_views), executions=bool(execution_views),
            campaigns=bool(campaign_views), programme=programme_data is not None,
            memory=memory_data is not None, adaptive=adaptive_data is not None,
            operator=operator_data is not None),
        "limitations": [
            "This is a projection over existing artifacts, not a new registry. The source artifacts remain canonical.",
            "Missing or unreviewed observations are UNKNOWN, not zero; rates use assigned denominators.",
            "AI assessments and multiple AI contexts are not independent human ratings.",
            "Provider costs are estimates unless a settled invoice field is present.",
            "Prompt text and licensed raw data are not copied; only hashes, lengths and structured card fields are kept.",
            "A stored manifest hash does not establish point-in-time vintages, legal access or independent reconstruction.",
        ],
        "authorises": [],
    }
    body["artifact_sha256"] = digest(body)
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(body, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")
    with out.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return body


def verify(value):
    """Re-hash a cohort artifact and every file source it names.

    Inline objects cannot be re-hashed outside the projection. They are reported
    as ``INLINE_NOT_REHASHABLE`` rather than silently treated as verified.
    """
    if isinstance(value, (str, Path)):
        path = Path(value)
        need(path.is_file(), f"EVIDENCE_ARTIFACT_MISSING:{path}")
        value = _read_any(path)
    need(isinstance(value, dict), "EVIDENCE_ARTIFACT_OBJECT")
    need(value.get("schema") == SCHEMA, "EVIDENCE_ARTIFACT_SCHEMA")
    body = {key: item for key, item in value.items() if key != "artifact_sha256"}
    need(value.get("artifact_sha256") == digest(body), "EVIDENCE_ARTIFACT_CHANGED")
    missing, changed, checked, unverified = [], [], 0, []
    for source in value.get("sources") or []:
        need(isinstance(source, dict), "EVIDENCE_SOURCE_OBJECT")
        path = source.get("path")
        if path is None:
            unverified.append({"role": source.get("role"), "sha256": source.get("sha256"),
                               "reason": "INLINE_NOT_REHASHABLE"})
            continue
        candidate = Path(path)
        if not candidate.is_file():
            missing.append(path)
            continue
        checked += 1
        if _sha(candidate.read_bytes()) != source.get("sha256"):
            changed.append(path)
    need(not missing, "EVIDENCE_SOURCE_MISSING:" + ",".join(missing[:3]))
    need(not changed, "EVIDENCE_SOURCE_CHANGED:" + ",".join(changed[:3]))
    return {
        "schema": SCHEMA + "_VERIFICATION", "status": "VALID",
        "cohort_id": (value.get("cohort") or {}).get("cohort_id"),
        "artifact_sha256": value.get("artifact_sha256"),
        "sources_checked": checked, "sources_missing": 0, "sources_changed": 0,
        "inline_not_rehashable": unverified,
        "authorises": [],
    }

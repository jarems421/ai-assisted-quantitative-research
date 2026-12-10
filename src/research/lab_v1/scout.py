"""Measurement-first Scout V001: diverge, then select for measurability.

Stage 1 asks for 6-8 raw mechanisms. Stage 2 receives them, a deterministic
memory brief and a source catalogue, and writes 2-4 cards with a complete
measurement plan. The provider is supplied by the caller; this module never
calls one.

A card is measurement-ready only when a reviewer could name the source, field,
join key, population, window, expected N and cheapest weakening observation.
That definition comes from the research review (REC-SCOUT-03).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import write_once

from . import LabError, need

SCHEMA = "LAB_SCOUT_BATCH_V001"
MEASURE_FIELDS = ("source", "field", "join_key", "population", "window",
                  "expected_n", "cheapest_weakening_check", "analyst_hours")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _text(value, where, limit=2000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _idea(value, index):
    need(isinstance(value, dict), f"IDEA_{index}_OBJECT")
    return {key: _text(value.get(key), f"IDEA_{index}_{key.upper()}", 1200)
            for key in ("title", "mechanism", "predictor", "outcome", "why_unusual")}


PLACEHOLDERS = {"UNKNOWN", "TBD", "N/A", "NA", "NONE"}


def _measurement(value, index):
    need(isinstance(value, dict), f"CARD_{index}_MEASUREMENT")
    missing = [key for key in MEASURE_FIELDS if key not in value]
    need(not missing, f"CARD_{index}_MEASUREMENT_MISSING:{missing}")
    out = {}
    for key in ("source", "field", "join_key", "population", "window", "cheapest_weakening_check"):
        out[key] = _text(value[key], f"CARD_{index}_{key.upper()}", 1200)
        need(out[key].upper() not in PLACEHOLDERS, f"CARD_{index}_{key.upper()}_PLACEHOLDER")
    try:
        out["expected_n"] = int(value["expected_n"])
        out["analyst_hours"] = float(value["analyst_hours"])
    except (TypeError, ValueError) as error:
        raise LabError(f"CARD_{index}_MEASUREMENT_NUMERIC") from error
    need(out["expected_n"] > 0, f"CARD_{index}_EXPECTED_N")
    need(0 < out["analyst_hours"] <= 24, f"CARD_{index}_ANALYST_HOURS")
    return out


def _card(value, index):
    need(isinstance(value, dict), f"CARD_{index}_OBJECT")
    base = {key: _text(value.get(key), f"CARD_{index}_{key.upper()}", 1600)
            for key in ("title", "mechanism", "predictor", "outcome", "units", "falsifier", "source_route")}
    base["measurement"] = _measurement(value.get("measurement"), index)
    base["uncertainty"] = _text(value.get("uncertainty"), f"CARD_{index}_UNCERTAINTY", 1200)
    base["measurement_ready"] = True
    return base


def plan_prompts(batch, memory_brief=None):
    """Return the two prompts and the frozen batch identity. No provider call."""
    need(isinstance(batch, dict), "BATCH_OBJECT")
    question = _text(batch.get("question"), "QUESTION")
    need(isinstance(batch.get("catalogue"), list) and batch["catalogue"], "CATALOGUE")
    cutoff = _text(batch.get("knowledge_cutoff", "UNKNOWN"), "KNOWLEDGE_CUTOFF", 40)
    brief = memory_brief or {"prior_outcomes": [], "count": 0}
    common = (f"Research question: {question}\n"
              f"Workflow knowledge cutoff: {cutoff}\n"
              "Do not invent sources, fields, values or results. Mark unknown facts UNKNOWN.\n")
    diverge = (common +
               "Stage 1: propose 6-8 distinct economic mechanisms. For each give title, mechanism, "
               "predictor, outcome and why_unusual. Vary the mechanism family; do not repeat a family. "
               "Return strict JSON: {\"ideas\": [...]} and no prose.")
    measure = (common +
               "Stage 2: select 2-4 of the supplied mechanisms that can be measured soonest. For each, "
               "write a full card with title, mechanism, predictor, outcome, units, falsifier, "
               "source_route, uncertainty and a measurement object with source, field, join_key, "
               "population, window, expected_n, cheapest_weakening_check and analyst_hours. "
               "Reject a mechanism with no plausible measurement route; say why in the report.\n"
               f"Source catalogue: {json.dumps(batch['catalogue'], sort_keys=True)}\n"
               f"Memory brief: {json.dumps(brief, sort_keys=True, default=str)}\n"
               f"Ideas: {json.dumps(batch.get('ideas', []), sort_keys=True)}\n"
               "Return strict JSON: {\"cards\": [...], \"rejected\": [...]} and no prose.")
    identity = {"schema": SCHEMA, "question": question, "knowledge_cutoff": cutoff,
                "catalogue": batch["catalogue"], "memory_brief": brief}
    need(isinstance(batch.get("batch_id"), str) and batch["batch_id"], "BATCH_ID")
    identity["batch_id"] = batch["batch_id"]
    return {"schema": SCHEMA, "batch_id": batch["batch_id"], "stage1_prompt": diverge,
            "stage2_prompt": measure, "identity": identity, "provider_calls": 0,
            "authorises": []}


def ingest(batch, stage1, stage2, out):
    """Validate supplied model output and write one immutable batch record."""
    need(isinstance(stage1, dict) and isinstance(stage1.get("ideas"), list), "STAGE1_IDEAS")
    ideas = [_idea(value, index) for index, value in enumerate(stage1["ideas"])]
    need(6 <= len(ideas) <= 8, "STAGE1_COUNT")
    need(isinstance(stage2, dict) and isinstance(stage2.get("cards"), list), "STAGE2_CARDS")
    cards = [_card(value, index) for index, value in enumerate(stage2["cards"])]
    need(2 <= len(cards) <= 4, "STAGE2_COUNT")
    rejected = stage2.get("rejected", [])
    need(isinstance(rejected, list), "STAGE2_REJECTED")
    value = {"schema": SCHEMA, "batch_id": batch.get("batch_id"), "question": batch.get("question"),
             "knowledge_cutoff": batch.get("knowledge_cutoff", "UNKNOWN"),
             "ideas": ideas, "cards": cards, "rejected": rejected,
             "measurement_ready": len(cards), "created_at_utc": _now(),
             "model_identity": "SUPPLIED_BY_CALLER_NOT_VERIFIED", "authorises": []}
    directory = Path(out)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "batch.json"
    write_once(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return {"status": "RECORDED", "path": str(path), "ideas": len(ideas), "cards": len(cards),
            "measurement_ready": len(cards), "authorises": []}


def cohen_kappa(labels_a, labels_b):
    """Agreement beyond chance for two blinded raters on binary labels."""
    need(len(labels_a) == len(labels_b) and labels_a, "KAPPA_LENGTH")
    need(all(isinstance(x, bool) for x in labels_a + labels_b), "KAPPA_BINARY")
    n = len(labels_a)
    agree = sum(a == b for a, b in zip(labels_a, labels_b)) / n
    pa, pb = sum(labels_a) / n, sum(labels_b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    if chance >= 1:
        return {"kappa": 1.0 if agree == 1 else 0.0, "agreement": agree, "n": n}
    return {"kappa": (agree - chance) / (1 - chance), "agreement": agree, "n": n}


def evaluate(cards, scores_a, scores_b):
    """Two-rater measurement-ready evaluation. Labels are supplied by humans."""
    ready_a = [bool(score.get("measurement_ready")) for score in scores_a]
    ready_b = [bool(score.get("measurement_ready")) for score in scores_b]
    need(len(cards) == len(ready_a) == len(ready_b), "EVALUATION_LENGTH")
    agreement = cohen_kappa(ready_a, ready_b)
    need(agreement["kappa"] >= 0.0, "KAPPA_INVALID")
    return {"cards": len(cards), "rater_a_ready": sum(ready_a), "rater_b_ready": sum(ready_b),
            "both_ready": sum(a and b for a, b in zip(ready_a, ready_b)),
            "kappa": round(agreement["kappa"], 6), "agreement": round(agreement["agreement"], 6),
            "note": "Binary measurement-ready endpoint; one rater is not evidence.",
            "authorises": []}

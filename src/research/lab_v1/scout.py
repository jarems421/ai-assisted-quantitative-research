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
    out = {key: _text(value.get(key), f"IDEA_{index}_{key.upper()}", 1200)
           for key in ("title", "mechanism", "predictor", "outcome", "why_unusual")}
    # Stable identity survives screening. Evidence can then join a rejection
    # back to the exact proposal instead of keeping only the surviving cards.
    out["id"] = f"IDEA-{index + 1:03d}"
    return out


def _rejections(rows, ideas):
    """Keep every rejection and bind it to a proposed idea where possible."""
    by_title = {str(item.get("title", "")).strip().lower(): item["id"] for item in ideas}
    out = []
    for index, row in enumerate(rows):
        if isinstance(row, dict):
            item = dict(row)
        else:
            item = {"reason": str(row)}
        item["id"] = str(item.get("id") or by_title.get(
            str(item.get("title") or item.get("idea") or "").strip().lower())
            or f"REJECTED-{index + 1:03d}")
        out.append(item)
    return out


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


def ingest(batch, stage1, stage2, out, *,     lane="FORGE_MEASURE", plan=None):
    """Validate supplied model output and write one immutable batch record.

    ``lane`` and ``plan`` bind the card set to the generation arm and to the
    exact prompts, including the memory-brief hash. A batch without that
    identity cannot support an arm comparison. Only the two-stage lanes pass
    here; a single-call lane uses ``ingest_control``.
    """
    need(lane in TWO_STAGE_LANES, "INGEST_LANE")
    need(isinstance(stage1, dict) and isinstance(stage1.get("ideas"), list), "STAGE1_IDEAS")
    ideas = [_idea(value, index) for index, value in enumerate(stage1["ideas"])]
    need(6 <= len(ideas) <= 8, "STAGE1_COUNT")
    need(isinstance(stage2, dict) and isinstance(stage2.get("cards"), list), "STAGE2_CARDS")
    cards = [_card(value, index) for index, value in enumerate(stage2["cards"])]
    need(2 <= len(cards) <= 4, "STAGE2_COUNT")
    raw_rejected = stage2.get("rejected", [])
    need(isinstance(raw_rejected, list), "STAGE2_REJECTED")
    rejected = _rejections(raw_rejected, ideas)
    value = {"schema": SCHEMA, "lane": lane, "batch_id": batch.get("batch_id"),
             "question": batch.get("question"),
             "knowledge_cutoff": batch.get("knowledge_cutoff", "UNKNOWN"),
             "ideas": ideas, "cards": cards, "rejected": rejected,
             "measurement_ready": len(cards), "created_at_utc": _now(),
             "model_identity": "SUPPLIED_BY_CALLER_NOT_VERIFIED", "authorises": []}
    if plan is not None:
        need(isinstance(plan, dict) and isinstance(plan.get("identity"), dict), "INGEST_PLAN")
        need(plan.get("lane") in (None, lane), "INGEST_PLAN_LANE")
        value["plan_sha256"] = _sha(json.dumps(plan["identity"], sort_keys=True, default=str))
        value["memory_brief_sha256"] = plan["identity"].get("memory_brief_sha256")
    directory = Path(out)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "batch.json"
    write_once(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return {"status": "RECORDED", "path": str(path), "ideas": len(ideas), "cards": len(cards),
            "measurement_ready": len(cards), "authorises": []}


LANES = ("DIRECT_LLM", "FORGE_CONTROL", "FORGE_MEASURE", "FORGE_M")
TWO_STAGE_LANES = ("FORGE_MEASURE", "FORGE_M")
CRITIC_DIMENSIONS = ("SCIENTIFIC", "ECONOMIC", "ADVERSARIAL")
CARD_FIELDS = ("title", "mechanism", "predictor", "outcome", "units", "falsifier",
               "source_route", "uncertainty")


def _brief_json(memory_brief):
    return json.dumps(memory_brief, sort_keys=True, default=str)


def plan_lane(batch, lane="FORGE_MEASURE", memory_brief=None):
    """Return prompts for one declared generation lane. No provider call.

    FORGE_CONTROL is the original single-call, memory-free approach and stays
    the experimental control. FORGE_MEASURE is the two-stage measurement-first
    batch. FORGE_M adds a compact research-memory brief and refuses to run
    without real memory: a lane that only claims to be memory-informed would be
    an uncontrolled comparison.
    """
    need(lane in LANES, "LANE_UNKNOWN")
    if lane == "FORGE_MEASURE":
        return {**plan_prompts(batch, memory_brief), "lane": lane}
    question = _text(batch.get("question"), "QUESTION")
    need(isinstance(batch.get("batch_id"), str) and batch["batch_id"], "BATCH_ID")
    if lane == "DIRECT_LLM":
        # The minimal baseline: one call, no workflow context, no catalogue and
        # no cutoff. It asks for the same card shape so a single contract scores
        # every arm; the measured difference is the process, not the format.
        prompt = (f"Research question: {question}\n"
                  "Propose 2-4 unusual, economically grounded hypotheses. For each give a full card "
                  "with title, mechanism, predictor, outcome, units, falsifier, source_route, "
                  "uncertainty and a measurement object with source, field, join_key, population, "
                  "window, expected_n, cheapest_weakening_check and analyst_hours. "
                  "Return strict JSON: {\"cards\": [...]} and no prose.")
        identity = {"schema": SCHEMA, "lane": lane, "batch_id": batch["batch_id"],
                    "question": question}
        return {"schema": SCHEMA, "lane": lane, "batch_id": batch["batch_id"],
                "stage1_prompt": None, "prompt": prompt, "identity": identity,
                "provider_calls": 0, "authorises": []}
    cutoff = _text(batch.get("knowledge_cutoff", "UNKNOWN"), "KNOWLEDGE_CUTOFF", 40)
    catalogue = batch.get("catalogue") if isinstance(batch.get("catalogue"), list) else []
    common = (f"Research question: {question}\n"
              f"Workflow knowledge cutoff: {cutoff}\n"
              "Do not invent sources, fields, values or results. Mark unknown facts UNKNOWN.\n")
    if lane == "FORGE_CONTROL":
        prompt = (common +
                  "Propose 2-4 unusual, economically grounded hypotheses. For each give a full card "
                  "with title, mechanism, predictor, outcome, units, falsifier, source_route, "
                  "uncertainty and a measurement object with source, field, join_key, population, "
                  "window, expected_n, cheapest_weakening_check and analyst_hours. "
                  "Vary the mechanism family. "
                  f"Source catalogue: {json.dumps(catalogue, sort_keys=True, default=str)}\n"
                  "Return strict JSON: {\"cards\": [...]} and no prose.")
        identity = {"schema": SCHEMA, "lane": lane, "batch_id": batch["batch_id"],
                    "question": question, "knowledge_cutoff": cutoff,
                    "catalogue": catalogue}
        return {"schema": SCHEMA, "lane": lane, "batch_id": batch["batch_id"],
                "stage1_prompt": None, "prompt": prompt, "identity": identity,
                "provider_calls": 0, "authorises": []}
    _check_brief(memory_brief)
    brief = _brief_json(memory_brief)
    need(len(brief) <= 12000, "FORGE_M_BRIEF_TOO_LARGE")
    prompts = plan_prompts(batch, memory_brief)
    memory_rule = ("Memory rules: do not repeat a closed mechanism listed in the brief. Avoid a "
                   "recurring measurement blocker unless the new card names a different source or "
                   "join. Say which prior record a card differs from when it is close.\n")
    compact = {
        "brief_sha256": memory_brief["brief_sha256"],
        "closed": [{"hypothesis_id": row.get("hypothesis_id"),
                    "stage": row.get("stage")} for row in memory_brief.get("closed_mechanisms", [])[:6]],
        "prior_failures": [{"hypothesis_id": row.get("hypothesis_id"),
                            "failure_class": row.get("failure_class"),
                            "measurement_blockers": row.get("measurement_blockers", [])}
                           for row in memory_brief.get("prior_failures", [])[:8]],
        "prior_evidence": [{"hypothesis_id": row.get("hypothesis_id"),
                            "stage": row.get("stage"),
                            "mechanism": row.get("mechanism")}
                           for row in memory_brief.get("prior_evidence", [])[:8]],
        "recurring_blockers": memory_brief.get("recurring_blockers", [])[:5],
        "unresolved": [row.get("hypothesis_id")
                       for row in memory_brief.get("unresolved_questions", [])[:5]],
    }
    compact_text = json.dumps(compact, sort_keys=True, default=str)[:4000]
    prompts["stage1_prompt"] = (memory_rule + "Compact memory brief: " + compact_text + "\n"
                                + prompts["stage1_prompt"])
    prompts["stage2_prompt"] = memory_rule + prompts["stage2_prompt"]
    prompts["lane"] = lane
    prompts["identity"] = {**prompts["identity"], "lane": lane,
                           "memory_brief_sha256": memory_brief["brief_sha256"],
                           "memory_brief_bytes_sha256": _sha(brief)}
    return prompts


def _sha(value):
    import hashlib
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _check_brief(memory_brief):
    """A FORGE_M brief must be a real, complete memory brief."""
    need(isinstance(memory_brief, dict), "FORGE_M_MEMORY_REQUIRED")
    need(isinstance(memory_brief.get("count"), int) and memory_brief["count"] > 0,
         "FORGE_M_REQUIRES_MEMORY: an empty brief is not memory-informed")
    need(memory_brief.get("schema") == "RESEARCH_MEMORY_BRIEF_V001", "FORGE_M_BRIEF_SCHEMA")
    counts = memory_brief.get("brief_sha256")
    need(isinstance(counts, str) and len(counts) == 64
         and all(c in "0123456789abcdef" for c in counts), "FORGE_M_BRIEF_HASH")
    from src.research.spec import digest
    body = {key: value for key, value in memory_brief.items() if key != "brief_sha256"}
    need(digest(body) == counts, "MEMORY_BRIEF_MISMATCH:FORGE_M_BRIEF_HASH_MISMATCH")
    rows = (memory_brief.get("prior_failures") or memory_brief.get("closed_mechanisms")
            or memory_brief.get("prior_evidence"))
    need(isinstance(rows, list) and rows, "FORGE_M_REQUIRES_MEMORY")
    for row in rows:
        need(isinstance(row, dict) and isinstance(row.get("result_sha256"), str)
             and len(row["result_sha256"]) == 64, "FORGE_M_BRIEF_RECORD")


def ingest_control(batch, reply, out, *, lane="FORGE_CONTROL", plan=None):
    """Validate one single-call generation and write one immutable batch."""
    need(lane in ("DIRECT_LLM", "FORGE_CONTROL"), "CONTROL_LANE")
    need(isinstance(reply, dict) and isinstance(reply.get("cards"), list), "CONTROL_CARDS")
    cards = [_card(value, index) for index, value in enumerate(reply["cards"])]
    need(2 <= len(cards) <= 4, "CONTROL_COUNT")
    value = {"schema": SCHEMA, "lane": lane, "batch_id": batch.get("batch_id"),
             "question": batch.get("question"),
             "knowledge_cutoff": batch.get("knowledge_cutoff", "UNKNOWN"),
             "catalogue": batch.get("catalogue", []),
             "ideas": [], "cards": cards, "rejected": [],
             "measurement_ready": len(cards), "created_at_utc": _now(),
             "model_identity": "SUPPLIED_BY_CALLER_NOT_VERIFIED", "authorises": []}
    if plan is not None:
        need(isinstance(plan, dict) and isinstance(plan.get("identity"), dict), "INGEST_PLAN")
        need(plan.get("lane") in (None, lane), "INGEST_PLAN_LANE")
        value["plan_sha256"] = _sha(json.dumps(plan["identity"], sort_keys=True, default=str))
    return _write_batch(value, out)


def _write_batch(value, out):
    directory = Path(out)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "batch.json"
    write_once(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return {"status": "RECORDED", "path": str(path), "lane": value["lane"],
            "ideas": len(value["ideas"]), "cards": len(value["cards"]),
            "measurement_ready": len(value["cards"]), "authorises": []}


def critique_request(cards, dimensions=("SCIENTIFIC", "ECONOMIC")):
    """Two independent criticism prompts over supplied cards. No model call."""
    need(isinstance(cards, list) and cards, "CRITIQUE_CARDS")
    need(all(dimension in CRITIC_DIMENSIONS for dimension in dimensions), "CRITIQUE_DIMENSION")
    body = json.dumps(cards, sort_keys=True)
    prompts = {}
    for dimension in dimensions:
        focus = {"SCIENTIFIC": "measurement validity, identification, inference and the falsifier",
                 "ECONOMIC": "economic meaning, materiality, mechanism coherence and prior knowledge",
                 "ADVERSARIAL": "the strongest reason each card should be rejected or deferred"}[dimension]
        prompts[dimension] = (
            f"You are the independent {dimension.lower()} critic. Assess {focus}. "
            "Use only the supplied cards. For every finding give: dimension, severity (HARD or SOFT), "
            "field, quote (an exact substring of that field), problem and proposed_change. "
            "Do not invent a card, source or fact. Do not rewrite the card. "
            f"Cards: {body}\n"
            "Return strict JSON: {\"findings\": [...]} and no prose.")
    return {"schema": SCHEMA + "_CRITIQUE", "cards": len(cards), "dimensions": list(dimensions),
            "prompts": prompts, "provider_calls": 0, "authorises": []}


def ingest_critique(cards, reply):
    """Validate anchored critic findings. A quote must exist in the named field."""
    need(isinstance(cards, list) and cards, "CRITIQUE_CARDS")
    need(isinstance(reply, dict) and isinstance(reply.get("findings"), list), "CRITIQUE_FINDINGS")
    findings = []
    for index, value in enumerate(reply["findings"]):
        need(isinstance(value, dict), f"FINDING_{index}_OBJECT")
        dimension = _text(value.get("dimension"), f"FINDING_{index}_DIMENSION", 40).upper()
        need(dimension in CRITIC_DIMENSIONS, f"FINDING_{index}_DIMENSION")
        severity = _text(value.get("severity"), f"FINDING_{index}_SEVERITY", 10).upper()
        need(severity in {"HARD", "SOFT"}, f"FINDING_{index}_SEVERITY")
        field = _text(value.get("field"), f"FINDING_{index}_FIELD", 40)
        need(field in CARD_FIELDS + ("measurement",), f"FINDING_{index}_FIELD")
        quote = _text(value.get("quote"), f"FINDING_{index}_QUOTE", 1200)
        matched = None
        for card_index, card in enumerate(cards):
            haystack = card.get(field)
            if field == "measurement":
                haystack = json.dumps(haystack, sort_keys=True)
            if isinstance(haystack, str) and quote in haystack:
                matched = card_index
                break
        need(matched is not None, f"FINDING_{index}_ANCHOR_MISMATCH")
        findings.append({"finding_id": f"F{index + 1:02d}", "card_index": matched,
                         "dimension": dimension, "severity": severity, "field": field,
                         "quote": quote, "problem": _text(value.get("problem"),
                                                           f"FINDING_{index}_PROBLEM", 1200),
                         "proposed_change": _text(value.get("proposed_change"),
                                                   f"FINDING_{index}_CHANGE", 1200)})
    return {"schema": SCHEMA + "_CRITIQUE_RESULT", "findings": findings,
            "hard": sum(row["severity"] == "HARD" for row in findings),
            "soft": sum(row["severity"] == "SOFT" for row in findings),
            "cards": len(cards), "authorises": []}


def refine_cards(cards, critique, revised, out, *, revision=2, re_review=None):
    """Write one revised card set. Every HARD finding needs a recorded response.

    A revised card is a new version. The original card bytes are kept and
    hashed as its parent; nothing is edited in place. A response may retain a
    finding, but it must state why. The falsifier, units and measurement plan
    remain mandatory.
    """
    need(isinstance(cards, list) and cards, "REFINE_CARDS")
    need(isinstance(critique, dict) and isinstance(critique.get("findings"), list),
         "REFINE_CRITIQUE")
    need(isinstance(revised, list) and len(revised) == len(cards), "REFINE_COUNT")
    need(isinstance(revision, int) and revision >= 2, "REFINE_REVISION")
    by_card = {}
    by_id = {}
    for finding in critique["findings"]:
        by_card.setdefault(finding["card_index"], []).append(finding)
        by_id[finding["finding_id"]] = finding
    records = []
    for index, value in enumerate(revised):
        need(isinstance(value, dict), f"REVISED_{index}_OBJECT")
        card = _card(value, index)
        responses = value.get("responses", [])
        need(isinstance(responses, list), f"REVISED_{index}_RESPONSES")
        seen = set()
        for response in responses:
            need(isinstance(response, dict), f"REVISED_{index}_RESPONSE")
            finding_id = _text(response.get("finding_id"), f"REVISED_{index}_FINDING_ID", 20)
            disposition = _text(response.get("disposition"), f"REVISED_{index}_DISPOSITION", 20).upper()
            need(disposition in {"CHANGED", "RETAINED"}, f"REVISED_{index}_DISPOSITION")
            need(response.get("justification") or disposition == "CHANGED",
                 f"REVISED_{index}_RETAINED_REASON")
            _text(response.get("justification", "changed"), f"REVISED_{index}_JUSTIFICATION", 1200)
            finding = by_id.get(finding_id)
            if disposition == "CHANGED":
                need(finding is not None, f"REVISED_{index}_UNKNOWN_FINDING")
                field = finding["field"]
                before = cards[index].get(field)
                after = card.get(field)
                if field == "measurement":
                    before = json.dumps(before, sort_keys=True)
                    after = json.dumps(after, sort_keys=True)
                # Whitespace is not a change. A cosmetic edit cannot satisfy a
                # HARD finding; the named field must change in substance.
                import re as _re
                normalise = lambda value: _re.sub(r"\s+", " ", str(value)).strip()
                need(normalise(before) != normalise(after),
                     f"REFINEMENT_COSMETIC:{index}:{finding_id}")
                if re_review is not None:
                    reviews = [row for row in re_review if row.get("finding_id") == finding_id]
                    need(reviews, f"CRITIC_REVIEW_MISSING:{index}:{finding_id}")
                    verdict = reviews[-1].get("verdict")
                    need(verdict == "RESOLVED",
                         f"CRITIC_REVIEW_NOT_RESOLVED:{index}:{finding_id}")
            seen.add(finding_id)
        required = {finding["finding_id"] for finding in by_card.get(index, [])
                    if finding["severity"] == "HARD"}
        missing = sorted(required - seen)
        need(not missing, f"REVISED_{index}_HARD_UNANSWERED:{missing}")
        unknown = sorted(seen - {finding["finding_id"] for finding in by_card.get(index, [])})
        need(not unknown, f"REVISED_{index}_UNKNOWN_FINDING:{unknown}")
        parent = _sha(json.dumps(cards[index], sort_keys=True))
        records.append({"schema": SCHEMA + "_CARD_VERSION", "card": card, "version": revision,
                        "parent_sha256": parent, "card_sha256": _sha(json.dumps(card, sort_keys=True)),
                        "responses": responses, "authorises": []})
    directory = Path(out)
    directory.mkdir(parents=True, exist_ok=True)
    value = {"schema": SCHEMA + "_REFINEMENT", "revision": revision, "cards": records,
             "re_review": list(re_review) if re_review is not None else None,
             "created_at_utc": _now(), "authorises": []}
    path = directory / ("cards-v%d.json" % revision)
    write_once(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return {"status": "RECORDED", "path": str(path), "revision": revision,
            "cards": len(records),
            "hard_answered": sum(len([f for f in by_card.get(i, []) if f["severity"] == "HARD"])
                                  for i in range(len(cards))),
            "authorises": []}


def account_mechanisms(entered, cards, deferred=(), dropped=()):
    """Every stage-1 mechanism is a card, deferred, or dropped. No silent loss."""
    need(type(entered) is int and entered >= 0, "MECHANISM_ENTERED")
    need(isinstance(cards, list) and isinstance(deferred, (list, tuple))
         and isinstance(dropped, (list, tuple)), "MECHANISM_LISTS")
    total = len(cards) + len(deferred) + len(dropped)
    need(total == entered, f"MECHANISM_UNACCOUNTED: entered={entered} recorded={total}")
    return {"status": "ACCOUNTED", "entered": entered, "cards": len(cards),
            "deferred": len(deferred), "dropped": len(dropped), "authorises": []}


def mechanism_report(cards, prior_cards=(), *, duplicate_threshold=0.8, cluster_threshold=0.55):
    """Mechanism-level duplicate and concentration report. Lexical, not semantic."""
    import re
    words = re.compile(r"[a-z0-9_]{3,}")

    def tokens(card):
        text = " ".join(str(card.get(key) or "") for key in ("title", "mechanism", "outcome"))
        return set(words.findall(text.lower()))

    need(isinstance(cards, list) and cards, "MECHANISM_CARDS")
    sets = [tokens(card) for card in cards]
    pairs = []
    for left in range(len(cards)):
        for right in range(left + 1, len(cards)):
            if not sets[left] or not sets[right]:
                continue
            similarity = len(sets[left] & sets[right]) / len(sets[left] | sets[right])
            if similarity >= duplicate_threshold:
                pairs.append({"left": left, "right": right, "similarity": round(similarity, 6)})
    prior = []
    for card_index, card in enumerate(cards):
        best = None
        for prior_index, old in enumerate(prior_cards):
            other = tokens(old)
            if not other or not sets[card_index]:
                continue
            similarity = len(sets[card_index] & other) / len(sets[card_index] | other)
            if best is None or similarity > best["similarity"]:
                best = {"prior_index": prior_index, "title": old.get("title"),
                        "similarity": round(similarity, 6)}
        if best is not None and best["similarity"] >= duplicate_threshold:
            prior.append({"card": card_index, **best})
    parent = list(range(len(cards)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for left in range(len(cards)):
        for right in range(left + 1, len(cards)):
            if not sets[left] or not sets[right]:
                continue
            if len(sets[left] & sets[right]) / len(sets[left] | sets[right]) >= cluster_threshold:
                parent[find(right)] = find(left)
    groups = {}
    for index in range(len(cards)):
        groups.setdefault(find(index), []).append(index)
    largest = max((len(value) for value in groups.values()), default=0)
    # Two cards with the same mechanism schema are the same mechanism even when
    # their prose differs. A paraphrase is caught here, not by token overlap.
    schema_groups = {}
    for index, card in enumerate(cards):
        mechanism = card.get("mechanism")
        key = (tuple(sorted(mechanism.items())) if isinstance(mechanism, dict)
               else " ".join(str(mechanism or "").lower().split()))
        schema_groups.setdefault(key, []).append(index)
    schema_duplicates = [indices for indices in schema_groups.values() if len(indices) > 1]
    return {"schema": SCHEMA + "_MECHANISM_REPORT", "cards": len(cards),
            "duplicate_pairs": pairs, "prior_duplicates": prior,
            "mechanism_schema_duplicates": schema_duplicates,
            "duplicate_rate": round((len({p["left"] for p in pairs} | {p["right"] for p in pairs})
                                     / len(cards)), 6) if cards else 0.0,
            "distinct_clusters": len(groups),
            "largest_cluster_share": round(largest / len(cards), 6) if cards else 0.0,
            "note": ("Lexical proximity plus mechanism-schema equality. Two different labels can "
                     "share a mechanism and one label can contain distinct mechanisms; a human "
                     "cluster remains necessary."),
            "authorises": []}


def diversity(cards, *, minimum_classes=3, declared_scope=None):
    """Check mechanism-class coverage. A class prior is never a filter."""
    need(isinstance(cards, list) and cards, "DIVERSITY_CARDS")
    classes = []
    for card in cards:
        value = card.get("mechanism_class")
        if value is None and isinstance(card.get("mechanism"), dict):
            value = card["mechanism"].get("actor") or card["mechanism"].get("friction")
        if value is not None:
            classes.append(str(value))
    distinct = sorted(set(classes))
    if not classes:
        status = "NOT_COMPUTED"
    elif len(distinct) >= minimum_classes or declared_scope:
        status = "PASS"
    else:
        status = "FAIL"
    return {"schema": SCHEMA + "_DIVERSITY", "status": status,
            "classes": distinct, "minimum": minimum_classes,
            "declared_scope": declared_scope, "cards": len(cards),
            "note": "Mechanism class is a soft prior. A narrow objective can declare a scope.",
            "authorises": []}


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

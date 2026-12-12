"""Operational comparisons for the intelligence layer.

Three comparisons are declared here, and all three are executable offline with
injected providers:

1. ``GENERATION_LANES``: ``DIRECT_LLM``, ``FORGE_CONTROL``, ``FORGE_MEASURE``,
   ``FORGE_M`` and ``FORGE_M_CRITIQUE``, paired on the same batch.
2. ``INTERPRETATION``: deterministic Jev against the stage-prior baseline.
3. ``MEMORY``: memory-enabled and memory-disabled generation on one objective.

The harness produces artifacts, not results. A primary endpoint that needs human
raters stays ``NOT_RUN`` until those ratings exist. Everything executed with a
fixture is labelled ``OFFLINE_SYNTHETIC_EXECUTION`` and can never be reported as
a measurement of the system.

``demo_loop`` runs two investigations in sequence, so the memory written by the
first changes the prompt supplied to the second. That is the operational claim
this module supports, and it is a demonstration on fixtures only.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.research.armoury_v1 import memory as A
from src.research.artifact_v1 import write_once
from src.research.spec import digest

from . import IntelligenceError, need
from . import adaptation as AD
from . import consumers as CON
from . import evaluation as E
from . import jev as J
from . import knowledge as K
from . import lifecycle as L
from . import operational as O
from . import taxonomy as T

SCHEMA = "INTELLIGENCE_COMPARISON_V001"
DEMO_SCHEMA = "INTELLIGENCE_LOOP_DEMO_V001"

ARMS = ("DIRECT_LLM", "FORGE_CONTROL", "FORGE_MEASURE", "FORGE_M", "FORGE_M_CRITIQUE")
ARM_LANE = {"DIRECT_LLM": "DIRECT_LLM", "FORGE_CONTROL": "FORGE_CONTROL",
            "FORGE_MEASURE": "FORGE_MEASURE", "FORGE_M": "FORGE_M",
            "FORGE_M_CRITIQUE": "FORGE_M"}
ARM_CRITIQUE = {"DIRECT_LLM": False, "FORGE_CONTROL": False, "FORGE_MEASURE": False,
                "FORGE_M": False, "FORGE_M_CRITIQUE": True}

PROTOCOLS = {
    "GENERATION_LANES": {
        "arms": list(ARMS), "primary_endpoint": "measurement_ready",
        "unit": "batch", "paired_by": "batch_id",
        "contrast": "each arm against FORGE_CONTROL",
        "sequence": ["run each arm on the same objective and batch",
                     "seal the cards with a neutral id shuffle",
                     "two independent humans rate every item",
                     "paired bootstrap over batches on the primary endpoint"],
        "tests": ["measurement-first beats direct: FORGE_MEASURE - DIRECT_LLM",
                  "memory adds value: FORGE_M - FORGE_MEASURE",
                  "criticism adds value: FORGE_M_CRITIQUE - FORGE_M"],
        "blocked_by": ["TWO_INDEPENDENT_HUMAN_RATERS", "PROVIDER_ACTIVATION_FOR_REAL_GENERATION"],
    },
    "INTERPRETATION": {
        "arms": ["DETERMINISTIC_JEV", "JEV_WITH_ADVISORY", "STAGE_PRIOR_BASELINE"],
        "primary_endpoint": "diagnosis_quality", "unit": "record",
        "contrast": "top-1 agreement with an independent human failure label",
        "sequence": ["supply recorded stage results",
                     "label each result independently and before reading Jev",
                     "import one advisory reading per result and attach it",
                     "compare top-1 agreement and multi-class kappa"],
        "tests": ["Jev separates an uninformative test from a contradicted mechanism",
                  "the stage prior cannot separate them",
                  "the advisory reading never changes the deterministic label"],
        "blocked_by": ["INDEPENDENT_HUMAN_FAILURE_LABELS"],
    },
    "MEMORY": {
        "arms": ["MEMORY_ENABLED", "MEMORY_DISABLED"],
        "primary_endpoint": "measurement_ready", "unit": "batch",
        "paired_by": "batch_id",
        "contrast": "FORGE_M with a memory brief against FORGE_MEASURE on the same batch",
        "sequence": ["write one prior investigation to memory",
                     "run both arms on the same objective",
                     "record the brief hash and the prompt difference",
                     "check whether the enabled card cites or avoids a prior record"],
        "tests": ["the enabled prompt carries the prior record and the disabled one does not",
                  "the enabled card avoids a closed mechanism or names a prior blocker"],
        "blocked_by": ["TWO_INDEPENDENT_HUMAN_RATERS"],
    },
}


def design(name, *, batches=8, cards_per_batch=2, seed=20261210):
    """Declare one comparison before any generation. It starts nothing."""
    need(name in PROTOCOLS, f"COMPARISON_UNKNOWN:{name}")
    need(isinstance(batches, int) and 1 <= batches <= 200, "COMPARISON_BATCHES")
    need(isinstance(cards_per_batch, int) and 1 <= cards_per_batch <= 8, "COMPARISON_CARDS")
    need(isinstance(seed, int), "COMPARISON_SEED")
    protocol = PROTOCOLS[name]
    body = {"schema": SCHEMA, "protocol": name, "status": "NOT_RUN",
            "arms": protocol["arms"], "primary_endpoint": protocol["primary_endpoint"],
            "unit": protocol["unit"], "contrast": protocol["contrast"],
            "sequence": protocol["sequence"], "tests": protocol["tests"],
            "batches": batches, "cards_per_batch": cards_per_batch,
            "cards_per_arm": batches * cards_per_batch,
            "rating": {"raters_required": 2, "source": "HUMAN",
                       "method": "NEUTRAL_ID_SHUFFLE_KEY_SEPARATE", "seed": seed},
            "executable_offline": True, "blocked_by": protocol["blocked_by"],
            "authorises": [],
            "note": ("A declared protocol generates no evidence. An offline execution with "
                     "fixtures is a completeness check, not a result.")}
    body["design_sha256"] = digest(body)
    return body


def _pick_provider(provider, arm, number):
    if isinstance(provider, dict):
        return provider.get((arm, number)) or provider.get(arm)
    if callable(provider):
        return provider(arm, number)
    return provider


def _slug(value):
    return "".join(character if character.isalnum() else "-" for character in str(value)).strip("-")


def _entry(by_arm, arm):
    return by_arm.setdefault(arm, {"batches": 0, "cards": 0, "failures": 0,
                                   "experiments": 0, "provider_calls": 0,
                                   "prompt_chars": 0, "estimated_tokens": 0,
                                   "assigned_batches": 0, "delivered_batches": 0,
                                   "failed_batches": 0, "delivered_cards": 0,
                                   "assigned_cards": 0, "original_cards": 0})


def _card_hash(card):
    return digest(card)


MAX_CARDS_PER_BATCH = 4


def run_generation(session, provider, out, *, arms=ARMS, batches=1, index=None, specs=None,
                   tags=(), batch_prefix="GEN", cards_per_batch=MAX_CARDS_PER_BATCH):
    """Execute the generation comparison offline and collect its items.

    The item card is the **final** card, after any refinement, because that is
    the treatment the Lab receives. The untreated card is stored beside it as
    ``original_card``. A batch that an arm cannot deliver is recorded as
    ``ARM_FAILED`` and remains in the assigned denominator. It is never dropped,
    because dropping the failures would flatter that arm.
    """
    need(isinstance(session, dict) and session.get("schema") == O.OBJECTIVE_SCHEMA,
         "COMPARISON_SESSION")
    need(isinstance(arms, (list, tuple)) and arms, "COMPARISON_ARMS")
    need(all(arm in ARMS for arm in arms), "COMPARISON_ARM")
    need(isinstance(batches, int) and 1 <= batches <= 200, "COMPARISON_BATCHES")
    need(isinstance(cards_per_batch, int) and 1 <= cards_per_batch <= MAX_CARDS_PER_BATCH,
         "COMPARISON_CARDS")
    out = Path(out)
    items, failures, slots, by_arm = [], [], [], {}
    for arm in arms:
        lane = ARM_LANE[arm]
        for number in range(1, batches + 1):
            # The batch id must be identical across arms: the paired bootstrap
            # joins on (arm, batch_id). An arm-specific id would make every
            # contrast null while still looking like a valid execution.
            batch_id = f"{session['campaign']['campaign_id']}-{batch_prefix}-B{number}"
            target = out / _slug(arm) / f"batch-{number}"
            entry = _entry(by_arm, arm)
            entry["assigned_batches"] += 1
            slot = {"arm": arm, "batch_id": batch_id, "status": "FAILED",
                    "cards_per_batch": cards_per_batch, "assigned_cards": cards_per_batch,
                    "delivered_cards": 0, "original_cards": 0, "reason": None}
            try:
                result = O.run(session, lane, _pick_provider(provider, arm, number), target,
                               index=index, specs=specs, critique=ARM_CRITIQUE[arm],
                               tags=tags, batch_id=batch_id, batch_number=number)
            except (ValueError, OSError) as error:
                failures.append({"status": "ARM_FAILED", "arm": arm,
                                 "batch_id": batch_id, "error": str(error)[:300]})
                entry["batches"] += 1
                entry["failures"] += 1
                entry["failed_batches"] += 1
                slot["reason"] = str(error)[:300]
                slots.append(slot)
                continue
            entry["batches"] += 1
            entry["delivered_batches"] += 1
            # Older session artifacts predate ``cards_final``. Use the original
            # set only as a compatibility fallback; a fresh run always records
            # the final set explicitly.
            final_cards = result.get("cards_final", result.get("cards"))
            original_cards = result.get("cards") or []
            need(isinstance(final_cards, list) and final_cards, "COMPARISON_FINAL_CARDS")
            need(isinstance(original_cards, list), "COMPARISON_ORIGINAL_CARDS")
            entry["cards"] += len(final_cards)
            entry["original_cards"] += len(original_cards)
            entry["delivered_cards"] += len(final_cards)
            entry["experiments"] += len(result["handoff"]["experiments"])
            entry["provider_calls"] += result["usage"]["calls"]
            entry["prompt_chars"] += result["usage"]["prompt_chars"]
            entry["estimated_tokens"] += result["usage"]["estimated_tokens"]
            slot.update({"status": "DELIVERED", "delivered_cards": len(final_cards),
                         "original_cards": len(original_cards),
                         "assigned_cards": len(final_cards),
                         "revision_applied": bool(
                             (result.get("revision_lineage") or {}).get("refinement_applied")),
                         "original_cards_sha256": (result.get("revision_lineage") or {}).get(
                             "original_cards_sha256"),
                         "final_cards_sha256": (result.get("revision_lineage") or {}).get(
                             "final_cards_sha256")})
            slots.append(slot)
            for position, card in enumerate(final_cards):
                original = original_cards[position] if position < len(original_cards) else None
                items.append({"arm": arm, "batch_id": batch_id,
                              "card_id": f"{batch_id}-{_slug(arm)}-{position + 1}",
                              "card": card, "original_card": original,
                              "final_card_sha256": _card_hash(card),
                              "original_card_sha256": (_card_hash(original)
                                                       if original is not None else None),
                              "revision_applied": bool(
                                  (result.get("revision_lineage") or {}).get(
                                      "refinement_applied"))})
    denominators = _denominators({"slots": slots, "cards_per_batch": cards_per_batch})
    for arm, row in by_arm.items():
        row.update({key: denominators.get(arm, {}).get(key, row.get(key))
                    for key in ("assigned_batches", "delivered_batches", "failed_batches",
                                "delivered_cards", "assigned_cards")})
    body = {"schema": SCHEMA + "_EXECUTION", "status": "OFFLINE_SYNTHETIC_EXECUTION",
            "protocol": "GENERATION_LANES", "objective_sha256": session["objective_sha256"],
            "items": items, "count": len(items), "failures": failures, "slots": slots,
            "by_arm": by_arm, "cards_per_batch": cards_per_batch,
            "denominators": denominators,
            "endpoint": {"measurement_ready": "NOT_RUN",
                         "reason": "TWO_INDEPENDENT_HUMAN_RATERS_REQUIRED"},
            "authorises": [],
            "note": ("Fixture replies only. Card counts are completeness evidence, not a "
                     "measurement of any arm. A failed batch remains in the assigned "
                     "denominator as zero; its card count is unknown and uses the declared "
                     "cards_per_batch lower assumption when scoring.")}
    body["execution_sha256"] = digest(body)
    return body


def _denominators(execution):
    """Reconcile assigned batches and assigned cards, including failures.

    Delivered cards are known. A failed batch has an unknown card count, so the
    declared ``cards_per_batch`` is used as the lower assumption for the primary
    denominator. The number is labelled, never presented as observed.
    """
    slots = execution.get("slots") or []
    # A failed batch has an unknown card count. O.run may return two to four
    # cards, so the conservative assigned denominator uses the declared maximum,
    # not the number a successful batch happened to deliver. The lower count is
    # retained as a labelled sensitivity.
    cards_per_batch = min(MAX_CARDS_PER_BATCH,
                          max(int(execution.get("cards_per_batch") or 0),
                              MAX_CARDS_PER_BATCH))
    rows = {}
    for slot in slots:
        arm = slot.get("arm")
        if not arm:
            continue
        row = rows.setdefault(arm, {
            "assigned_batches": 0, "delivered_batches": 0, "failed_batches": 0,
            "delivered_cards": 0, "failed_cards_upper_assumption": 0,
            "failed_cards_lower_assumption": 0,
            "assigned_cards": 0, "assigned_cards_lower": 0,
            "batch_ids": [], "failed_batch_ids": [],
            "assigned_cards_basis":
                "DELIVERED_PLUS_MAX_FOUR_PER_FAILED_BATCH"})
        row["assigned_batches"] += 1
        if slot.get("batch_id"):
            row["batch_ids"].append(slot["batch_id"])
        if slot.get("status") == "DELIVERED":
            row["delivered_batches"] += 1
            row["delivered_cards"] += int(slot.get("delivered_cards") or 0)
        else:
            row["failed_batches"] += 1
            row["failed_cards_upper_assumption"] += cards_per_batch
            row["failed_cards_lower_assumption"] += 2
            if slot.get("batch_id"):
                row["failed_batch_ids"].append(slot["batch_id"])
        row["assigned_cards"] = (row["delivered_cards"]
                                 + row["failed_cards_upper_assumption"])
        row["assigned_cards_lower"] = (row["delivered_cards"]
                                       + row["failed_cards_lower_assumption"])
    return rows


def efficiency(execution):
    """Calls, characters and estimated tokens per card for each arm.

    It measures what the harness spent. It says nothing about whether the extra
    calls produced a better card, which needs the human endpoint.
    """
    need(isinstance(execution, dict) and isinstance(execution.get("by_arm"), dict),
         "COMPARISON_EXECUTION")
    rows = []
    for arm, entry in sorted(execution["by_arm"].items()):
        cards = entry.get("cards") or 0
        calls = entry.get("provider_calls") or 0
        chars = entry.get("prompt_chars") or 0
        rows.append({"arm": arm, "calls": calls, "cards": cards,
                     "failures": entry.get("failures", 0),
                     "calls_per_card": round(calls / cards, 4) if cards else None,
                     "prompt_chars_per_card": round(chars / cards, 1) if cards else None,
                     "estimated_tokens": entry.get("estimated_tokens"),
                     "estimated_tokens_per_card": (round(entry.get("estimated_tokens", 0)
                                                          / cards, 1) if cards else None)})
    two_stage = [row["arm"] for row in rows
                 if ARM_LANE.get(row["arm"]) in ("FORGE_MEASURE", "FORGE_M")]
    return {"schema": SCHEMA + "_EFFICIENCY", "status": "DESCRIPTIVE_OFFLINE",
            "rows": rows,
            "observations": {
                "two_stage_arms_repeat_the_catalogue": bool(two_stage),
                "two_stage_arms": two_stage,
                "critique_calls_per_card": next((row["calls_per_card"] for row in rows
                                                 if row["arm"] == "FORGE_M_CRITIQUE"
                                                 and row["calls_per_card"]), None),
                "generation_calls_per_card": next((row["calls_per_card"] for row in rows
                                                   if row["arm"] == "FORGE_M"
                                                   and row["calls_per_card"]), None),
            },
            "note": ("Every two-stage prompt repeats the catalogue and the memory brief. "
                     "That duplication is a real token cost and is recorded, not removed, "
                     "because a shorter prompt is a new arm."),
            "authorises": []}


def seal(execution, *, seed=20261210):
    """Blind the final items and the paired original cards separately.

    The primary sheet contains the cards the Lab received. A second, separate
    sheet contains the untreated cards so original-versus-revised harm can be
    analysed without mixing the two treatments. The two keys are independent.
    """
    need(isinstance(execution, dict) and isinstance(execution.get("items"), list),
         "COMPARISON_EXECUTION")
    need(execution["items"], "COMPARISON_ITEMS")
    items = [{"arm": row["arm"], "batch_id": row["batch_id"], "card": row["card"]}
             for row in execution["items"]]
    sheet = E.blind(items, seed=seed)
    key = E.key_for(items, seed=seed)
    original_rows = [row for row in execution["items"]
                     if row.get("original_card") is not None]
    original = None
    if original_rows:
        originals = [{"arm": row["arm"], "batch_id": row["batch_id"],
                      "card": row["original_card"]} for row in original_rows]
        try:
            original_sheet = E.blind(originals, seed=seed + 1)
            original = {"sheet": original_sheet,
                        "key": E.key_for(originals, seed=seed + 1),
                        "key_sha256": original_sheet["key_sha256"],
                        "items": len(originals),
                        "note": "Untreated cards; rate separately from the primary sheet."}
        except Exception as error:  # noqa: BLE001 - duplicate cards are a recorded limit
            # A repeated card is a real collision. Keep the paired originals in
            # the execution and report why a second blinded sheet was not made.
            original = {"status": "NOT_SEALED", "items": len(originals),
                        "reason": str(error)[:300],
                        "note": "Originals remain paired in the execution items."}
    return {"schema": SCHEMA + "_SEALED", "sheet": sheet, "key": key,
            "key_sha256": sheet["key_sha256"], "items": len(items),
            "original": original, "authorises": []}


def score(execution, ratings=None, *, key=None, cost_by_arm=None, seed=20261210):
    """Score the primary endpoint when two independent human ratings exist.

    The denominator is assigned batches/cards, not delivered cards. A failed
    batch is zero under the primary intention-to-treat endpoint. When no rating
    exists, the denominator reconciliation is still returned; no score is made.
    """
    need(isinstance(execution, dict) and isinstance(execution.get("items"), list),
         "COMPARISON_EXECUTION")
    denominators = _denominators(execution)
    if not ratings:
        return {"schema": SCHEMA + "_SCORE", "status": "NOT_RUN",
                "reason": "TWO_INDEPENDENT_HUMAN_RATERS_REQUIRED",
                "items": len(execution["items"]),
                "assigned_batches": sum(row["assigned_batches"]
                                        for row in denominators.values()),
                "delivered_batches": sum(row["delivered_batches"]
                                         for row in denominators.values()),
                "failed_batches": sum(row["failed_batches"]
                                      for row in denominators.values()),
                "denominators": denominators, "authorises": [],
                "note": "No rating exists, so no arm has a score. The assigned "
                        "denominator is retained, including failed batches."}
    sealed = seal(execution, seed=seed)
    if key is None:
        key = sealed["key"]
    required = {arm: row["assigned_cards"] for arm, row in denominators.items()}
    batches = {arm: row["batch_ids"] for arm, row in denominators.items()}
    try:
        body = E.evaluate(sealed["sheet"], ratings, key, cost_by_arm=cost_by_arm, seed=seed,
                          required_by_arm=required, required_batches=batches,
                          allow_unresolved=True)
    except IntelligenceError as error:
        if "TWO_RATERS" not in str(error):
            raise
        # One rater supplied no rows at all. There is no two-rater endpoint,
        # but the assigned cohort is not discarded: every assigned card is
        # unresolved, so the honest bounds are zero to one.
        return {"schema": SCHEMA + "_SCORE", "status": "NOT_RUN",
                "reason": "MISSING_RATER", "items": len(execution["items"]),
                "assigned_batches": sum(row["assigned_batches"]
                                        for row in denominators.values()),
                "delivered_batches": sum(row["delivered_batches"]
                                         for row in denominators.values()),
                "failed_batches": sum(row["failed_batches"]
                                      for row in denominators.values()),
                "denominators": denominators,
                "bounds": {arm: {"assigned_cards": row["assigned_cards"],
                                 "unresolved_assigned_cards": row["assigned_cards"],
                                 "measurement_ready_rate_lower": 0.0,
                                 "measurement_ready_rate_upper": 1.0}
                           for arm, row in denominators.items()},
                "authorises": [],
                "note": "A missing rater leaves the cohort unresolved; no score is made."}
    return {**body, "status": "DESCRIPTIVE", "denominators": denominators,
            "assigned_batches": sum(row["assigned_batches"]
                                    for row in denominators.values()),
            "delivered_batches": sum(row["delivered_batches"]
                                     for row in denominators.values()),
            "failed_batches": sum(row["failed_batches"]
                                  for row in denominators.values())}


def run_memory(session, providers, out, *, index, specs=None, tags=()):
    """Run the same objective with and without memory, and compare the inputs."""
    need(isinstance(session, dict) and session.get("schema") == O.OBJECTIVE_SCHEMA,
         "COMPARISON_SESSION")
    need(isinstance(index, K.Index), "COMPARISON_INDEX")
    out = Path(out)
    enabled = O.run(session, "FORGE_M", _pick_provider(providers, "MEMORY_ENABLED", 1),
                    out / "enabled", index=index, specs=specs, critique=False, tags=tags,
                    batch_id=f"{session['campaign']['campaign_id']}-MEM-ON")
    disabled = O.run(session, "FORGE_MEASURE", _pick_provider(providers, "MEMORY_DISABLED", 1),
                     out / "disabled", index=index, specs=specs, critique=False, tags=tags,
                     batch_id=f"{session['campaign']['campaign_id']}-MEM-OFF")
    brief = index.brief({"text": session["question"], "tags": list(tags)}, budget=6)
    prior = [row["hypothesis_id"] for row in brief["prior_failures"]]
    prior += [row["hypothesis_id"] for row in brief["closed_mechanisms"]]
    prior = sorted(set(prior))
    enabled_prompt = " ".join(enabled["prompts"].get(key) or ""
                              for key in ("stage1_prompt", "stage2_prompt"))
    disabled_prompt = " ".join(disabled["prompts"].get(key) or ""
                               for key in ("stage1_prompt", "stage2_prompt"))

    def _mentions(cards, values):
        text = json.dumps(cards, sort_keys=True)
        return [value for value in values if value in text]

    body = {"schema": SCHEMA + "_MEMORY", "status": "OFFLINE_SYNTHETIC_COMPARISON",
            "objective_sha256": session["objective_sha256"],
            "arms": ["MEMORY_ENABLED", "MEMORY_DISABLED"],
            "brief": {"count": brief["count"], "brief_sha256": brief["brief_sha256"],
                      "prior_records": prior[:8],
                      "recurring_blockers": [row["blocker"]
                                             for row in brief["recurring_blockers"]]},
            "prompts": {
                "enabled_chars": len(enabled_prompt),
                "disabled_chars": len(disabled_prompt),
                "enabled_has_prior_record": any(value in enabled_prompt for value in prior),
                "disabled_has_prior_record": any(value in disabled_prompt for value in prior),
                "different": enabled_prompt != disabled_prompt},
            "cards": {"enabled_cites_prior": _mentions(enabled["cards"], prior),
                      "disabled_cites_prior": _mentions(disabled["cards"], prior),
                      "enabled_mentions_prior_record": bool(_mentions(enabled["cards"], prior))},
            "handoff": {"enabled": enabled["handoff"]["status"],
                        "disabled": disabled["handoff"]["status"]},
            "endpoint": {"measurement_ready": "NOT_RUN",
                         "reason": "TWO_INDEPENDENT_HUMAN_RATERS_REQUIRED"},
            "authorises": [],
            "note": ("Fixture replies only. It shows that memory changed the supplied "
                     "information; it does not show that memory improved research.")}
    body["comparison_sha256"] = digest(body)
    return body


def run_interpretation(records, labels=None, advisories=None):
    """Compare deterministic Jev and its assisted form with the stage prior.

    ``advisories`` are imported advisory readings, one per record. The assisted
    arm must produce the same label as the deterministic arm; that equality is
    the boundary, not a performance claim.
    """
    need(isinstance(records, list) and records, "COMPARISON_RECORDS")
    if labels is None:
        return {"schema": SCHEMA + "_INTERPRETATION", "status": "NOT_RUN",
                "reason": "INDEPENDENT_HUMAN_FAILURE_LABELS_REQUIRED",
                "records": len(records), "authorises": []}
    need(isinstance(labels, list) and len(labels) == len(records),
         "COMPARISON_LABELS")
    rows, assisted, changed = [], [], 0
    for record in records:
        diagnosis = J.diagnose(record)
        rows.append({"jev": diagnosis, "baseline": J.baseline(record)})
        assisted.append(diagnosis)
    if advisories is not None:
        need(isinstance(advisories, list) and len(advisories) == len(records),
             "COMPARISON_ADVISORIES")
        for position, advisory in enumerate(advisories):
            used = CON.with_advisory(assisted[position], advisory)
            if used["primary_failure_class"] != assisted[position]["primary_failure_class"]:
                changed += 1
            assisted[position] = used
    comparison = J.compare(rows, labels)
    body = {**comparison, "schema": SCHEMA + "_INTERPRETATION",
            "status": "DESCRIPTIVE_SYNTHETIC_NOT_A_RESULT",
            "arms": ["DETERMINISTIC_JEV", "STAGE_PRIOR_BASELINE"],
            "labels_declared": "SUPPLIED_BY_CALLER",
            "note": ("Descriptive agreement on the supplied labels only. It is not "
                     "calibration and not a ranking claim.")}
    if advisories is not None:
        body["arms"] = ["DETERMINISTIC_JEV", "JEV_WITH_ADVISORY", "STAGE_PRIOR_BASELINE"]
        body["advisory"] = {"records": len(assisted), "changed_labels": changed,
                            "status": ("LABELS_UNCHANGED_BY_ADVISORY" if changed == 0
                                       else "LABEL_CHANGED"),
                            "note": ("An advisory reading cannot move the deterministic "
                                     "label. A change here is a defect, not a result.")}
    return body


# --------------------------------------------------------------------------
# Synthetic multi-investigation demonstration
# --------------------------------------------------------------------------
def _measure(field="contract_renewal_month", join="supplier_id",
             source="synthetic supplier panel", n=400, hours=3):
    return {"source": source, "field": field, "join_key": join,
            "population": "listed manufacturers", "window": "2018-2024",
            "expected_n": n, "cheapest_weakening_check": "Placebo renewal month.",
            "analyst_hours": hours}


def _card_a(falsifier="No positive interaction."):
    return {"title": "Concentration and pass-through timing",
            "mechanism": "Supplier switching costs delay price pass-through after input shocks.",
            "predictor": "customer concentration", "outcome": "gross margin change",
            "units": "ratio and percentage points", "falsifier": falsifier,
            "source_route": "Synthetic supplier panel, contract renewal month.",
            "uncertainty": "Synthetic fixture only; materiality not stated.",
            "measurement": _measure()}


def _card_b():
    return {"title": "Freight surcharge and inventory",
            "mechanism": "Freight surcharges raise inventory days at listed retailers.",
            "predictor": "fuel surcharge", "outcome": "inventory days",
            "units": "days", "falsifier": "No positive slope.",
            "source_route": "Synthetic freight records.",
            "uncertainty": "Synthetic fixture only.",
            "measurement": _measure(field="surcharge", join="carrier_id",
                                    source="synthetic freight panel", n=250, hours=2)}


def _card_c():
    return {"title": "Concentration and pass-through, corrected join",
            "mechanism": ("Buyer concentration slows price pass-through through contract "
                          "renewal timing."),
            "predictor": "buyer concentration index", "outcome": "gross margin change",
            "units": "index and percentage points",
            "falsifier": "The interaction is zero or negative at 1 percentage point.",
            "source_route": "Synthetic buyer panel, invoice-level contract records.",
            "uncertainty": ("Fixture; differs from INV1-E01 by the join key and the "
                            "outcome clock."),
            "measurement": _measure(field="invoice_renewal_quarter", join="buyer_id",
                                    source="synthetic buyer panel", n=520, hours=4)}


def _card_d():
    return {"title": "Freight surcharge and inventory, second sample",
            "mechanism": "Freight surcharges raise inventory days at listed distributors.",
            "predictor": "published surcharge rate", "outcome": "inventory days",
            "units": "days", "falsifier": "No positive slope in the later sample.",
            "source_route": "Synthetic distributor panel.",
            "uncertainty": "Fixture; later sample than card B.",
            "measurement": _measure(field="surcharge_rate", join="distributor_id",
                                    source="synthetic distributor panel", n=300, hours=2)}


def _ideas():
    names = ["switching costs", "freight surcharge", "input hedging", "credit terms",
             "capacity utilisation", "procurement concentration"]
    return {"ideas": [{"title": name,
                       "mechanism": f"A synthetic mechanism about {name}.",
                       "predictor": "synthetic predictor", "outcome": "synthetic outcome",
                       "why_unusual": "Synthetic fixture."} for name in names]}


def _revised_a():
    value = _card_a(falsifier="The interaction is zero or negative at 1 percentage point.")
    value["responses"] = [{"finding_id": "F01", "disposition": "CHANGED",
                           "justification": "Named the sign and the smallest material effect."}]
    return value


def _hard_finding():
    return {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
            "quote": "No positive interaction.",
            "problem": "The falsifier does not name a sign and a threshold.",
            "proposed_change": "Name the sign and the smallest material effect."}


def _soft_finding():
    return {"dimension": "ECONOMIC", "severity": "SOFT", "field": "source_route",
            "quote": "Synthetic freight records.",
            "problem": "Materiality is not stated.", "proposed_change": "State the magnitude."}


def _measure_provider(cards):
    return O.FixtureProvider([
        {"match": "Stage 1:", "reply": _ideas()},
        {"match": "Stage 2:", "reply": {"cards": cards, "rejected": []}},
    ], declared_id="FIXTURE-GENERATION")


def _control_provider(cards):
    return O.FixtureProvider([
        {"match": "Propose 2-4 unusual", "reply": {"cards": cards}},
    ], declared_id="FIXTURE-CONTROL")


def _arm_cards(arm):
    """One distinct card pair per arm.

    The title carries the arm only so the fixture cards are distinct items for
    the blinded sheet. A real comparison has genuinely different cards, and this
    harness never labels a fixture difference as an arm effect.
    """
    return [dict(_card_c(), title=f"{arm}: concentration and pass-through"),
            dict(_card_d(), title=f"{arm}: freight and inventory")]


def _arm_provider(arm, number=1):
    cards = _arm_cards(arm)
    if arm in ("DIRECT_LLM", "FORGE_CONTROL"):
        return _control_provider(cards)
    if arm == "FORGE_MEASURE":
        return _measure_provider(cards)
    if arm == "FORGE_M":
        return O.FixtureProvider([
            {"match": "do not repeat a closed mechanism", "reply": _ideas()},
            {"match": "Stage 2:", "reply": {"cards": cards, "rejected": []}},
        ], declared_id="FIXTURE-ARM-M")
    return O.FixtureProvider([
        {"match": "do not repeat a closed mechanism", "reply": _ideas()},
        {"match": "Stage 2:", "reply": {"cards": [_card_a(), _card_b()], "rejected": []}},
        {"match": "scientific critic", "reply": {"findings": [_hard_finding()]}},
        {"match": "economic critic", "reply": {"findings": [_soft_finding()]}},
        {"match": "adversarial critic", "reply": {"findings": []}},
        {"match": "Revise the supplied cards once",
         "reply": {"cards": [_revised_a(), _card_b()]}},
    ], declared_id="FIXTURE-ARM-CRITIQUE")


def demo_loop(out):
    """Run two investigations so memory from the first reaches the second."""
    out = Path(out)
    need(not out.exists(), "DEMO_EXISTS")
    out.mkdir(parents=True)
    memory_dir = out / "memory"
    memory_dir.mkdir()
    memory = A.Memory(memory_dir / "armoury.jsonl")
    specs = {"crucible": "crucible.json", "whetstone": "whetstone.json",
             "temper": "temper.json"}

    # ---- Investigation 1: measurement-first generation, criticism, refinement.
    inv1 = O.objective(
        "Do supplier switching costs delay price pass-through after input shocks?",
        campaign={"campaign_id": "INV1", "family": "pass_through",
                  "budget": {"max_stage_runs": 9, "max_experiments": 4}},
        catalogue=[{"source": "synthetic supplier panel", "access": "ACCESSIBLE",
                    "fields": ["contract_renewal_month", "gross_margin"]},
                   {"source": "synthetic filings index", "access": "STOPPED",
                    "note": "Recorded host-level stop; do not propose this route."}],
        feasibility=[{"source": "synthetic supplier panel", "status": "ACCESSIBLE",
                      "reason": "Fixture extract with a declared join key."}],
        tags=["pricing"])
    provider1 = O.FixtureProvider([
        {"match": "Stage 1:", "reply": _ideas()},
        {"match": "Stage 2:", "reply": {"cards": [_card_a(), _card_b()], "rejected": []}},
        {"match": "scientific critic", "reply": {"findings": [_hard_finding()]}},
        {"match": "economic critic", "reply": {"findings": [_soft_finding()]}},
        {"match": "adversarial critic", "reply": {"findings": []}},
        {"match": "Revise the supplied cards once",
         "reply": {"cards": [_revised_a(), _card_b()]}},
    ], declared_id="FIXTURE-INV1")
    run1 = O.run(inv1, "FORGE_MEASURE", provider1, out / "inv1", specs=specs,
                 tags=["pricing"])
    handoff1 = run1["handoff"]
    need(handoff1["status"] == "READY_FOR_LAB_HANDOFF", "DEMO_INV1_HANDOFF")
    fp_a = handoff1["declarations"][0]["fingerprint"]
    fp_b = handoff1["declarations"][1]["fingerprint"]

    # ---- Recorded outcomes: two Crucible failures and one Temper cost failure.
    records = [
        {"hypothesis_id": "INV1-E02", "stage": "CRUCIBLE",
         "classification": "NOT_SUPPORTED",
         "mechanism": _card_b()["mechanism"], "predictor": _card_b()["predictor"],
         "outcome_variable": _card_b()["outcome"],
         "lesson": "The declared association was not supported in one sample.",
         "tags": ["freight", "family:pass_through"], "result_sha256": "b1" * 32,
         "fingerprint": fp_b, "at": "2026-11-05T00:00:00+00:00",
         "source_route": "synthetic freight panel"},
        {"hypothesis_id": "INV1-E03", "stage": "TEMPER",
         "classification": "NO_POSITIVE_NET_PERFORMANCE",
         "mechanism": _card_a()["mechanism"], "predictor": _card_a()["predictor"],
         "outcome_variable": _card_a()["outcome"],
         "lesson": "Net performance failed after the declared cost.",
         "tags": ["pricing", "family:pass_through"], "result_sha256": "c1" * 32,
         "fingerprint": fp_a, "at": "2026-11-06T00:00:00+00:00",
         "source_route": "synthetic supplier panel"},
    ]
    (memory_dir / "trials.jsonl").write_text(
        "".join(json.dumps({"record": row}, sort_keys=True) + "\n" for row in records),
        encoding="utf-8")
    e01 = {"hypothesis_id": "INV1-E01", "stage": "CRUCIBLE",
           "classification": "NOT_SUPPORTED", "reason": "JOIN_KEY_MISMATCH",
           "mechanism": _card_a()["mechanism"], "predictor": _card_a()["predictor"],
           "outcome_variable": _card_a()["outcome"],
           "lesson": "The join key did not identify the same contract period.",
           "tags": ["pricing", "family:pass_through"], "result_sha256": "a1" * 32,
           "fingerprint": fp_a, "measurement_blockers": ["valid_join"],
           "analyst_hours": 4,
           "design": {"covariance": "HC3", "entity": "firm", "power": None,
                      "placebo": None, "confirmation": "NOT_RUN"}}
    diagnosis1 = J.diagnose(e01)
    proposal1 = CON.memory_proposal(
        diagnosis1, hypothesis_id="INV1-E01",
        lesson="The join key did not identify the contract period; declare power first.",
        tags=["pricing", "family:pass_through"], fingerprint=fp_a,
        measurement_blockers=["valid_join"])
    recorded = L.record_memory(memory, proposal1)
    index1 = K.Index.from_root(memory_dir)
    diagnosis1 = J.diagnose(e01, index1)
    consumed1 = CON.compose(diagnosis1, index1.brief({"text": inv1["question"],
                                                      "tags": ["pricing"]}))

    # ---- Investigation 2: memory-informed generation reads the first outcome.
    inv2 = O.objective(
        "Which pricing mechanism survives a measurement correction in a second sample?",
        campaign={"campaign_id": "INV2", "family": "pass_through",
                  "budget": {"max_stage_runs": 9, "max_experiments": 4}},
        catalogue=[{"source": "synthetic buyer panel", "access": "ACCESSIBLE",
                    "fields": ["invoice_renewal_quarter", "gross_margin"]}],
        feasibility=[{"source": "synthetic buyer panel", "status": "ACCESSIBLE",
                      "reason": "Fixture extract with an invoice-level join."}],
        tags=["pricing"])
    brief2 = index1.brief({"text": inv2["question"], "tags": ["pricing"]}, budget=6)
    feedback2 = CON.scout_feedback(diagnosis1, brief2)
    provider2 = O.FixtureProvider([
        {"match": "do not repeat a closed mechanism", "reply": _ideas()},
        {"match": "Stage 2:", "reply": {"cards": [_card_c(), _card_d()], "rejected": []}},
        {"match": "scientific critic", "reply": {"findings": []}},
        {"match": "economic critic", "reply": {"findings": []}},
        {"match": "adversarial critic", "reply": {"findings": []}},
    ], declared_id="FIXTURE-INV2")
    run2 = O.run(inv2, "FORGE_M", provider2, out / "inv2", index=index1,
                 feedback=feedback2, specs=specs, tags=["pricing"])
    handoff2 = run2["handoff"]
    need(handoff2["status"] == "READY_FOR_LAB_HANDOFF", "DEMO_INV2_HANDOFF")

    # ---- Bounded adaptation from the Temper cost failure.
    e03 = records[1]
    diagnosis3 = J.diagnose({**e03, "reason": "COST_AFTER_TURNOVER",
                             "design": {"covariance": "IID", "entity": "firm",
                                        "baseline": "TRAIN_MEAN", "pbo": "NOT_COMPUTED",
                                        "confirmation": "NOT_RUN"}})
    parent = {"experiment_id": "INV1-E03", "hypothesis_id": "INV1-H" + fp_a[:12],
              "family": "pass_through", "fingerprint": fp_a,
              "mode": AD.MODE_EXPLORATION, "status": "FAILED", "trials": 1}
    confirm_hash = "e" * 64
    budget_value = AD.budget(max_children=2, max_stage_runs=6, max_cost_descendants=1,
                             max_trials=20)
    v_cost = AD.variant(
        "V-COST-2X", "COST", "Test the same signal at twice the declared cost.",
        addresses=T.PORTFOLIO_COST_FAILURE, specs=specs,
        changes={"cost_multiplier": 2.0}, decomposition="GROSS_NET_TURNOVER")
    v_portfolio = AD.variant(
        "V-EQUAL-WEIGHT", "PORTFOLIO", "Compare inverse volatility with equal weight.",
        addresses=T.PORTFOLIO_COST_FAILURE, specs=specs,
        changes={"weighting": "inverse_volatility_to_equal_weight"})
    v_model = AD.variant(
        "V-MODEL", "MODEL", "Use a simpler model with a stronger baseline.",
        addresses=T.MODEL_FAILURE, specs=specs, changes={"model": "ridge_to_ols"})
    proposal_ok = AD.propose(parent, diagnosis3, [v_cost, v_portfolio, v_model],
                             budget=budget_value, ledger_trials=3,
                             child_dataset_sha256="d" * 64,
                             confirmation={"dataset_sha256": confirm_hash})
    proposal_cost_capped = AD.propose(
        parent, diagnosis3, [v_cost], budget=budget_value, ledger_trials=3,
        child_dataset_sha256="d" * 64, cost_ancestors=1,
        confirmation={"dataset_sha256": confirm_hash})
    proposal_contaminated = AD.propose(
        parent, diagnosis3, [v_cost], budget=budget_value, ledger_trials=3,
        child_dataset_sha256=confirm_hash,
        confirmation={"dataset_sha256": confirm_hash})
    proposal_budget = AD.propose(
        parent, diagnosis3, [v_cost], budget=AD.budget(max_children=0),
        ledger_trials=3, child_dataset_sha256="d" * 64,
        confirmation={"dataset_sha256": confirm_hash})
    adaptation_audit = AD.audit([proposal_ok, proposal_cost_capped,
                                  proposal_contaminated, proposal_budget],
                                 confirmation={"dataset_sha256": confirm_hash})
    ledger_rows = AD.ledger_rows(proposal_ok)

    # ---- Executable comparisons on the same fixtures.
    generation = run_generation(
        inv1, _arm_provider, out / "comparison" / "generation", index=index1,
        specs=specs, tags=["pricing"])
    sealed = seal(generation)
    scored = score(generation)
    memory_comparison = run_memory(
        inv2, {"MEMORY_ENABLED": O.FixtureProvider([
            {"match": "do not repeat a closed mechanism", "reply": _ideas()},
            {"match": "Stage 2:", "reply": {"cards": [_card_c(), _card_d()],
                                            "rejected": []}}], declared_id="FIXTURE-MEM-ON"),
               "MEMORY_DISABLED": _measure_provider([_card_a(), _card_b()])},
        out / "comparison" / "memory", index=index1, specs=specs, tags=["pricing"])
    interpretation_records = [e01, records[0], records[1]]
    advisories = []
    for value in interpretation_records:
        payload = J.prepare_advisory_request(J.diagnose(value))
        advisories.append(J.import_advisory(
            {"advisory_only": True, "payload_sha256": payload["payload_sha256"],
             "claims": [{"claim": "Consider the competing measurement explanation.",
                         "evidence_sha256": payload["context"]["evidence"][0]["sha256"],
                         "confidence": "LOW"}]}, payload))
    interpretation = run_interpretation(
        interpretation_records,
        labels=[T.MEASUREMENT_FAILURE, T.INSUFFICIENT_STATISTICAL_EVIDENCE,
                T.PORTFOLIO_COST_FAILURE],
        advisories=advisories)

    # ---- The demonstration claim, stated narrowly.
    prompt_on = run2["prompts"].get("stage1_prompt") or ""
    prompt_off = run1["prompts"].get("stage1_prompt") or ""
    influence = {
        "prior_record_in_inv2_prompt": "INV1-E01" in prompt_on or "INV1-E03" in prompt_on,
        "prior_record_in_inv1_prompt": "INV1-E01" in prompt_off or "INV1-E03" in prompt_off,
        "brief_records_supplied": run2["memory"]["records"],
        "brief_sha256": run2["memory"]["brief_sha256"],
        "inv2_card_cites_prior": "INV1-E01" in json.dumps(run2["cards"], sort_keys=True),
        "inv1_card_cites_prior": "INV1-E01" in json.dumps(run1["cards"], sort_keys=True),
    }
    need(influence["brief_records_supplied"] > 0, "DEMO_MEMORY_EMPTY")
    need(influence["prior_record_in_inv2_prompt"], "DEMO_MEMORY_NOT_IN_PROMPT")
    summary = {
        "schema": DEMO_SCHEMA, "status": "DEMO_COMPLETE",
        "claim": "OFFLINE_FIXTURE_DEMONSTRATION_ONLY",
        "investigations": ["INV1", "INV2"],
        "memory": {"records": index1.summary()["records"],
                   "fingerprints": index1.summary()["fingerprints"],
                   "appended": recorded["status"],
                   "armoury_seq": recorded["seq"],
                   "brief_records_inv2": brief2["count"],
                   "brief_sha256_inv2": brief2["brief_sha256"]},
        "inv1": {"experiments": len(handoff1["experiments"]),
                 "accepted": handoff1["counts"]["accepted"],
                 "deferred": handoff1["counts"]["deferred"],
                 "hard": handoff1["critique"]["hard"],
                 "provider_calls": run1["usage"]["calls"]},
        "inv2": {"experiments": len(handoff2["experiments"]),
                 "lane": run2["lane"],
                 "provider_calls": run2["usage"]["calls"]},
        "influence": influence,
        "concentration": {"inv1": handoff1["mechanism_concentration"],
                          "inv2": handoff2["mechanism_concentration"]},
        "consumers": {"campaign_report": consumed1["campaign_report"]["headline"],
                      "owner_queue": [row["priority"] for row in
                                      consumed1["owner_queue"]["items"]],
                      "scout_feedback_note": consumed1["scout_feedback"]["prompt_note"][:240],
                      "guard": consumed1["owner_queue_guard"]["status"]},
        "adaptation": {"proposed": proposal_ok["status"],
                       "children": [row["experiment"]["id"]
                                    for row in proposal_ok["children"]],
                       "skipped": proposal_ok["skipped_variants"],
                       "cost_capped": proposal_cost_capped["status"],
                       "contaminated": proposal_contaminated["status"],
                       "budget_exhausted": proposal_budget["status"],
                       "audit": adaptation_audit,
                       "ledger_rows": ledger_rows["count"]},
        "efficiency": efficiency(generation),
        "comparison": {"generation_status": generation["status"],
                       "items": generation["count"],
                       "failures": len(generation["failures"]),
                       "by_arm": generation["by_arm"],
                       "sealed_key": sealed["key_sha256"][:16],
                       "endpoint": scored["status"],
                       "memory_status": memory_comparison["status"],
                       "memory_prompt_differs": memory_comparison["prompts"]["different"],
                       "interpretation_status": interpretation["status"],
                       "interpretation_n": interpretation.get("n"),
                       "interpretation_arms": interpretation.get("arms"),
                       "interpretation_jev_top1": interpretation.get("jev_top1"),
                       "interpretation_baseline_top1": interpretation.get("baseline_top1"),
                       "advisory_changed_labels": (interpretation.get("advisory") or {}
                                                   ).get("changed_labels")},
        "does_not": ["call a provider", "use real data", "claim an improvement",
                     "claim a human rating", "authorise an experiment", "place an order"],
        "authorises": [],
    }
    summary["demo_sha256"] = digest(summary)
    write_once(out / "summary.json",
               (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    write_once(out / "inv1-handoff.json",
               (json.dumps(handoff1, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    write_once(out / "inv2-handoff.json",
               (json.dumps(handoff2, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    write_once(out / "inv2-brief.json",
               (json.dumps(brief2, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    write_once(out / "consumers.json",
               (json.dumps(consumed1, indent=2, sort_keys=True,
                           default=str) + "\n").encode("utf-8"))
    write_once(out / "adaptation.json",
               (json.dumps({"proposed": proposal_ok, "cost_capped": proposal_cost_capped,
                            "contaminated": proposal_contaminated,
                            "budget_exhausted": proposal_budget,
                            "audit": adaptation_audit, "ledger_rows": ledger_rows},
                           indent=2, sort_keys=True) + "\n").encode("utf-8"))
    write_once(out / "comparison.json",
               (json.dumps({"generation": generation, "sealed_key_sha256": sealed["key_sha256"],
                            "sealed_sheet_sha256": digest(sealed["sheet"]),
                            "scored": scored, "memory": memory_comparison,
                            "interpretation": interpretation},
                           indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return summary

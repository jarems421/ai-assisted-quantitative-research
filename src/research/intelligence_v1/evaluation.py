"""Controlled evaluation of the intelligence layer.

The design has three rules:

1. An endpoint is a recorded observation, not a model's opinion. Missing human
   labels produce ``NOT_RUN`` or ``UNKNOWN``, never a synthetic score.
2. Rating is blinded: items carry neutral IDs, the arm key is sealed, and a
   rating that names an arm or a generator is refused.
3. Two independent raters are the minimum. Agreement is reported; a model score
   is at most triage and never the primary endpoint.

The module computes descriptive statistics and a paired bootstrap by batch. It
does not certify a generation arm from a small sample.
"""
from __future__ import annotations

import hashlib
import json
import random

from src.research.spec import digest

from . import need

SCHEMA = "INTELLIGENCE_EVALUATION_V001"

ARMS = ("DIRECT_LLM", "FORGE_CONTROL", "FORGE_MEASURE", "FORGE_M", "FORGE_M_CRITIQUE")
ARM_STATUS = {
    "DIRECT_LLM": "DECLARED_ONLY",
    "FORGE_CONTROL": "IMPLEMENTED",
    "FORGE_MEASURE": "IMPLEMENTED",
    "FORGE_M": "IMPLEMENTED",
    "FORGE_M_CRITIQUE": "COMPOSED_FROM_IMPLEMENTED_STEPS",
}
PRIMARY_ENDPOINT = "measurement_ready"
ENDPOINTS = {
    "measurement_ready": "Both raters agree the card names source, field, join, population, window, N and a weakening check.",
    "source_feasible": "Both raters agree one accessible route or a precise access stop exists.",
    "novelty": "Human novelty rating 1-5 against the archive and known literature.",
    "economic_significance": "Human rating 1-5 of materiality and economic meaning.",
    "mechanism_diversity": "Distinct mechanism clusters per 20 cards after human clustering.",
    "duplicate_rate": "Share of cards flagged as an exact or near duplicate of a prior record.",
    "research_freeze_rate": "Share of cards that became a frozen investigation specification.",
    "investigation_completion_rate": "Share of frozen investigations that completed every declared stage.",
    "diagnosis_quality": "Top-1 agreement of a diagnosis with an independent human failure label.",
    "follow_up_usefulness": "Human rating 0-3 of a proposed follow-up.",
    "retrieval_relevance": "Recall@k and precision@k of memory retrieval against human relevance labels.",
    "value_per_cost": "Measurement-ready cards per declared dollar and analyst hour.",
}


def protocol(*, arms=ARMS, batches_per_arm=20, cards_per_batch=2, seed=20261210):
    """Declare the comparison before any generation. It starts nothing."""
    need(isinstance(arms, (list, tuple)) and 2 <= len(arms) <= len(ARMS), "EVAL_ARMS")
    need(all(arm in ARMS for arm in arms), "EVAL_ARM_UNKNOWN")
    need(len(set(arms)) == len(arms), "EVAL_ARM_DUPLICATE")
    need(isinstance(batches_per_arm, int) and 1 <= batches_per_arm <= 200, "EVAL_BATCHES")
    need(isinstance(cards_per_batch, int) and 1 <= cards_per_batch <= 8, "EVAL_CARDS")
    need(isinstance(seed, int), "EVAL_SEED")
    cards = batches_per_arm * cards_per_batch
    body = {
        "schema": SCHEMA, "status": "NOT_RUN", "arms": list(arms),
        "batches_per_arm": batches_per_arm, "cards_per_batch": cards_per_batch,
        "cards_per_arm": cards, "raters_required": 2, "primary_endpoint": PRIMARY_ENDPOINT,
        "endpoints": ENDPOINTS, "arm_status": ARM_STATUS,
        "blinding": {"method": "NEUTRAL_ID_SHUFFLE_KEY_SEPARATE", "seed": seed},
        "analysis": "PAIRED_BOOTSTRAP_BY_BATCH",
        "power": ("40 cards per arm detects only a large difference; about 80 per arm is "
                  "needed for a 20-point difference at 80% power."),
        "blocked_by": ["TWO_INDEPENDENT_HUMAN_RATERS", "PROVIDER_ACTIVATION_FOR_GENERATION"],
        "authorises": [],
        "note": "Declaring a protocol generates no card and proves nothing.",
    }
    body["protocol_sha256"] = digest(body)
    return body


def _key_rows(items):
    need(isinstance(items, list) and items, "EVAL_ITEMS")
    rows, seen = [], set()
    for index, item in enumerate(items):
        need(isinstance(item, dict), f"EVAL_ITEM_{index}")
        arm = item.get("arm")
        need(arm in ARMS, f"EVAL_ITEM_{index}_ARM")
        need(isinstance(item.get("batch_id"), str) and item["batch_id"],
             f"EVAL_ITEM_{index}_BATCH")
        card = item.get("card")
        need(isinstance(card, dict), f"EVAL_ITEM_{index}_CARD")
        digest_value = hashlib.sha256(
            json.dumps(card, sort_keys=True).encode("utf-8")).hexdigest()
        need(digest_value not in seen, f"EVAL_ITEM_{index}_DUPLICATE_CARD")
        seen.add(digest_value)
        rows.append({"index": index, "arm": arm, "batch_id": item.get("batch_id"),
                     "card_sha256": digest_value})
    return rows


def key_for(items, *, seed=20261210):
    """Build the arm key. Keep it in a separate file from the blinded sheet."""
    need(isinstance(seed, int), "EVAL_SEED")
    rows = _key_rows(items)
    order = list(range(len(items)))
    random.Random(seed).shuffle(order)
    for position, index in enumerate(order):
        rows[index]["item_id"] = f"I{position + 1:04d}"
    for row in rows:
        del row["index"]
    rows.sort(key=lambda row: row["item_id"])
    return rows


def blind(items, *, seed=20261210):
    """Strip arm and batch identity, shuffle, and return only the key hash.

    The key is built separately with ``key_for``. This keeps the blinded sheet
    and the arm key as two artifacts, so a rater cannot see the arm by reading
    the sheet.
    """
    need(isinstance(seed, int), "EVAL_SEED")
    key_rows = key_for(items, seed=seed)
    order = list(range(len(items)))
    random.Random(seed).shuffle(order)
    sheet = []
    for position, index in enumerate(order):
        card = items[index]["card"]
        measurement = card.get("measurement") if isinstance(card.get("measurement"), dict) else {}
        sheet.append({"item_id": f"I{position + 1:04d}",
                      "fields": {"title": card.get("title"),
                                 "mechanism": card.get("mechanism"),
                                 "predictor": card.get("predictor"),
                                 "outcome": card.get("outcome"),
                                 "units": card.get("units"),
                                 "falsifier": card.get("falsifier"),
                                 "source_route": card.get("source_route"),
                                 "uncertainty": card.get("uncertainty"),
                                 "measurement": measurement}})
    return {"items": sheet, "key_sha256": digest(key_rows), "seed": seed,
            "authorises": []}


def ingest_ratings(sealed, ratings, *, allow_unresolved=False):
    """Validate human ratings. No arm, no model-generated flag, two raters.

    ``allow_unresolved`` is for a completed sheet with one missing rater on some
    items. It keeps those items in the assigned denominator and reports them as
    unresolved; it never invents the missing judgement. The default stays
    strict so a caller cannot silently score an incomplete evaluation.
    """
    need(isinstance(sealed, dict) and isinstance(sealed.get("items"), list), "EVAL_SEALED")
    need(isinstance(ratings, list) and ratings, "EVAL_RATINGS")
    item_ids = {row["item_id"] for row in sealed["items"]}
    raters, covered, rows = set(), {item_id: set() for item_id in item_ids}, []
    for index, rating in enumerate(ratings):
        need(isinstance(rating, dict), f"EVAL_RATING_{index}")
        need("arm" not in rating, f"EVAL_RATING_{index}_ARM_LEAK")
        # Only an explicit human source may enter the human endpoint. A new
        # label such as AI, MODEL or SYNTHETIC is refused, not silently counted.
        need(rating.get("source") == "HUMAN", f"EVAL_RATING_{index}_MODEL_SOURCE")
        rater = rating.get("rater")
        need(isinstance(rater, str) and rater.strip(), f"EVAL_RATING_{index}_RATER")
        item_id = rating.get("item_id")
        need(item_id in item_ids, f"EVAL_RATING_{index}_ITEM")
        need(rater not in covered[item_id], f"EVAL_RATING_{index}_DUPLICATE_RATER")
        ready = rating.get("measurement_ready")
        need(isinstance(ready, bool), f"EVAL_RATING_{index}_READY")
        feasible = rating.get("source_feasible")
        need(isinstance(feasible, bool), f"EVAL_RATING_{index}_FEASIBLE")
        for field in ("novelty", "economic_significance"):
            value = rating.get(field)
            need(isinstance(value, int) and 1 <= value <= 5, f"EVAL_RATING_{index}_{field.upper()}")
        follow = rating.get("follow_up_usefulness")
        need(follow is None or (isinstance(follow, int) and 0 <= follow <= 3),
             f"EVAL_RATING_{index}_FOLLOW_UP")
        raters.add(rater)
        covered[item_id].add(rater)
        rows.append({key: rating[key] for key in rating})
    need(len(raters) >= 2, "EVAL_TWO_RATERS_REQUIRED")
    missing = sorted(item for item, seen in covered.items() if len(seen) < 2)
    if not allow_unresolved:
        need(not missing, f"EVAL_ITEMS_NEED_TWO_RATERS:{missing[:5]}")
    return {"schema": SCHEMA + "_RATINGS", "items": len(item_ids), "raters": sorted(raters),
            "rows": rows, "unresolved_items": missing, "authorises": []}


def _kappa(left, right):
    need(len(left) == len(right) and left, "EVAL_KAPPA")
    n = len(left)
    observed = sum(a == b for a, b in zip(left, right)) / n
    labels = sorted(set(left) | set(right))
    expected = sum((left.count(label) / n) * (right.count(label) / n) for label in labels)
    if expected >= 1:
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def _mean(values):
    values = [value for value in values if isinstance(value, (int, float))]
    return sum(values) / len(values) if values else None


def _percentile(values, fraction):
    need(values, "EVAL_PERCENTILE_EMPTY")
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
    return ordered[index]


def evaluate(sealed, ratings, key, *, cost_by_arm=None, seed=None, baseline_arm=None,
             required_by_arm=None, required_batches=None, allow_unresolved=False):
    """Compute per-arm endpoints from two sealed human ratings.

    ``required_by_arm`` is the assigned denominator in cards. It may exceed the
    delivered items when a batch failed; those missing assigned cards are zero
    under the intention-to-treat endpoint and are also reported as an unresolved
    upper bound. The default is the delivered item count, which preserves the
    older callers that have no assignment record.
    """
    need(required_by_arm is None or isinstance(required_by_arm, dict),
         "EVAL_REQUIRED_BY_ARM")
    need(required_batches is None or isinstance(required_batches, dict),
         "EVAL_REQUIRED_BATCHES")
    need(isinstance(sealed, dict) and sealed.get("key_sha256"), "EVAL_SEALED")
    need(isinstance(key, list) and digest(key) == sealed["key_sha256"], "EVAL_KEY_MISMATCH")
    validated = ingest_ratings(sealed, ratings, allow_unresolved=allow_unresolved)
    raters = sorted({row["rater"] for row in validated["rows"]})
    # This endpoint is defined by two independent human raters. A third rater
    # would otherwise enter ``pairs[0]``/``pairs[1]`` by list order and change
    # the primary rate. Keep the sheet's third rater out of this function.
    need(len(raters) == 2, "EVAL_EXACTLY_TWO_RATERS")
    seed = sealed.get("seed") if seed is None else seed
    need(isinstance(seed, int), "EVAL_SEED")
    mapping = {row["item_id"]: row for row in key}
    arms = sorted({row["arm"] for row in key})
    if baseline_arm is None:
        baseline_arm = "FORGE_CONTROL" if "FORGE_CONTROL" in arms else arms[0]
    need(baseline_arm in arms, f"EVAL_BASELINE_ARM:{baseline_arm}")
    by_arm, by_batch = {}, {}
    for item_id, item_key in mapping.items():
        rows = [row for row in validated["rows"] if row["item_id"] == item_id]
        arm = item_key["arm"]
        by_arm.setdefault(arm, []).append(rows)
        by_batch.setdefault((arm, item_key.get("batch_id")), []).append(rows)
    arm_rows = []
    for arm in arms:
        pairs = by_arm.get(arm, [])
        complete = [rows for rows in pairs if len(rows) == 2]
        unresolved_delivered = len(pairs) - len(complete)
        both_ready = [all(row["measurement_ready"] for row in rows) for rows in complete]
        both_feasible = [all(row["source_feasible"] for row in rows) for rows in complete]
        novelty = [row["novelty"] for rows in pairs for row in rows]
        significance = [row["economic_significance"] for rows in pairs for row in rows]
        follow = [row["follow_up_usefulness"] for rows in pairs for row in rows
                  if row.get("follow_up_usefulness") is not None]
        ready_left = [rows[0]["measurement_ready"] for rows in complete]
        ready_right = [rows[1]["measurement_ready"] for rows in complete]
        cost = (cost_by_arm or {}).get(arm) or {}
        cards = len(pairs)
        assigned = int((required_by_arm or {}).get(arm, cards))
        need(assigned >= cards, f"EVAL_DENOMINATOR:{arm}")
        unobserved = assigned - cards
        # One delivered card can have no rater, or one of the two. The lower
        # endpoint treats it as not ready; the upper endpoint lets every
        # unresolved card be ready. Neither endpoint drops the card.
        unresolved = unobserved + unresolved_delivered
        ready_count = sum(both_ready)
        usd = cost.get("usd") if isinstance(cost.get("usd"), (int, float)) else None
        hours = cost.get("analyst_hours") if isinstance(cost.get("analyst_hours"), (int, float)) else None
        value_per = None
        per_hour = None
        if usd is not None and usd > 0 and assigned:
            value_per = round(ready_count / usd, 6)
        if hours is not None and hours > 0 and assigned:
            per_hour = round(ready_count / hours, 6)
        arm_rows.append({
            "arm": arm, "cards": cards, "assigned_cards": assigned,
            "unresolved_assigned_cards": unresolved,
            "unresolved_delivered_cards": unresolved_delivered,
            "complete_two_rater_cards": len(complete),
            "measurement_ready_both": ready_count,
            "measurement_ready_rate": round(ready_count / assigned, 6) if assigned else None,
            "measurement_ready_rate_if_unresolved_ready": (
                round((ready_count + unresolved) / assigned, 6) if assigned else None),
            "measurement_ready_rate_delivered": (round(ready_count / cards, 6)
                                                 if cards else None),
            "source_feasible_rate": round(sum(both_feasible) / assigned, 6) if assigned else None,
            "novelty_mean": round(_mean(novelty), 6) if novelty else None,
            "economic_significance_mean": round(_mean(significance), 6) if significance else None,
            "follow_up_usefulness_mean": round(_mean(follow), 6) if follow else None,
            "rater_kappa": round(_kappa(ready_left, ready_right), 6) if complete else None,
            "usd": usd, "analyst_hours": hours,
            "measurement_ready_per_usd": value_per,
            "measurement_ready_per_hour": per_hour,
            "missing": [name for name, value in (("usd", usd), ("analyst_hours", hours))
                        if value is None],
        })
    comparisons = []
    for arm in arms:
        if arm == baseline_arm:
            continue
        # The contrast unit is an assigned batch, not a delivered batch. A
        # failed or missing batch is zero for that arm; a batch missing in both
        # arms contributes a zero difference but stays visible in the count.
        assigned = set((required_batches or {}).get(baseline_arm) or []) \
            | set((required_batches or {}).get(arm) or [])
        if not assigned:
            assigned = {batch for (name, batch) in by_batch
                        if name in (baseline_arm, arm)}
        diffs, delivered_pairs = [], 0
        for batch in sorted(assigned):
            left = by_batch.get((baseline_arm, batch))
            right = by_batch.get((arm, batch))
            if left and right:
                delivered_pairs += 1
            left_rate = (sum(all(row["measurement_ready"] for row in rows)
                             for rows in left) / len(left)) if left else 0.0
            right_rate = (sum(all(row["measurement_ready"] for row in rows)
                              for rows in right) / len(right)) if right else 0.0
            diffs.append(right_rate - left_rate)
        interval = None
        if len(diffs) >= 2:
            rng = random.Random(seed)
            samples = []
            for _ in range(1000):
                draw = [diffs[rng.randrange(len(diffs))] for _ in diffs]
                samples.append(sum(draw) / len(draw))
            interval = {"low": round(_percentile(samples, 0.025), 6),
                        "high": round(_percentile(samples, 0.975), 6), "resamples": 1000}
        comparisons.append({"baseline": baseline_arm, "arm": arm,
                            "pairs": len(diffs), "delivered_pairs": delivered_pairs,
                            "assigned_pairs": len(assigned),
                            "difference": round(_mean(diffs), 6) if diffs else None,
                            "interval": interval})
    return {"schema": SCHEMA, "status": "DESCRIPTIVE", "items": validated["items"],
            "assigned_cards": sum(row["assigned_cards"] for row in arm_rows),
            "unresolved_assigned_cards": sum(row["unresolved_assigned_cards"]
                                              for row in arm_rows),
            "raters": validated["raters"], "arms": arm_rows, "comparisons": comparisons,
            "primary_endpoint": PRIMARY_ENDPOINT,
            "note": ("Descriptive only. Two raters measure agreement, not truth. A small sample "
                     "supports no ranking claim."),
            "authorises": []}


def retrieval_report(queries, index, *, k=5):
    """Recall@k, precision@k and MRR for memory retrieval against human labels."""
    need(isinstance(queries, list) and queries, "EVAL_QUERIES")
    need(isinstance(k, int) and 1 <= k <= 50, "EVAL_K")
    recalls, precisions, reciprocal = [], [], []
    for number, query in enumerate(queries):
        need(isinstance(query, dict), f"EVAL_QUERY_{number}")
        relevant = query.get("relevant")
        need(isinstance(relevant, list) and relevant, f"EVAL_QUERY_{number}_RELEVANT")
        need(isinstance(query.get("query"), (str, dict)), f"EVAL_QUERY_{number}_TEXT")
        subject = query["query"]
        rows = index.query(subject if isinstance(subject, dict) else {"text": subject}, budget=k)["rows"]
        found = [row["hypothesis_id"] for row in rows]
        hits = sum(value in relevant for value in found)
        recalls.append(hits / len(set(relevant)))
        precisions.append(hits / k)
        rank = next((position + 1 for position, value in enumerate(found) if value in relevant), None)
        reciprocal.append(1.0 / rank if rank else 0.0)
    return {"schema": SCHEMA + "_RETRIEVAL", "queries": len(queries), "k": k,
            "recall_at_k": round(sum(recalls) / len(recalls), 6),
            "precision_at_k": round(sum(precisions) / len(precisions), 6),
            "mrr": round(sum(reciprocal) / len(reciprocal), 6),
            "note": "Human labels are required. There is no model judge.",
            "authorises": []}


def funnel_report(records):
    """Research freeze and completion rates from supplied campaign records."""
    need(isinstance(records, list), "EVAL_FUNNEL")
    total = len(records)
    counts = {"generated": total, "frozen": 0, "completed": 0, "confirmed": 0, "failed": 0}
    for number, record in enumerate(records):
        need(isinstance(record, dict), f"EVAL_FUNNEL_{number}")
        if record.get("frozen"):
            counts["frozen"] += 1
        if record.get("completed"):
            counts["completed"] += 1
        if record.get("confirmation") == "CONFIRMED":
            counts["confirmed"] += 1
        if record.get("failure_class"):
            counts["failed"] += 1
    def rate(key):
        return round(counts[key] / total, 6) if total else None
    return {"schema": SCHEMA + "_FUNNEL", "counts": counts,
            "freeze_rate": rate("frozen"), "completion_rate": rate("completed"),
            "confirmation_rate": rate("confirmed"),
            "note": "Rates describe the supplied records only; they are not a research value claim.",
            "authorises": []}

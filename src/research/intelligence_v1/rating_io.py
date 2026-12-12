"""Blinded rating sheets, closed rating rows and the evaluation analysis.

The sheet carries no arm field and no seed. An item id is
``HMAC(secret, card_sha256)``. Rating rows are closed-schema; free text is
scanned for an arm name and refused. The analysis is intention-to-treat: a
missing required card for a declared arm scores zero.

Nothing here calls a model, opens a file or drafts a human rating.
"""
from __future__ import annotations

import hashlib
import hmac
import math
import random

from . import IntelligenceError, need

SHEET_SCHEMA = "RATING_SHEET_V002"
ROW_SCHEMA = "RATING_ROW_V002"
REPORT_SCHEMA = "RATING_EVALUATION_V002"
ROW_FIELDS = {"schema", "item_id", "rater_id", "score", "ready", "minutes",
              "notes_scanned", "created_at"}
OPTIONAL_FIELDS = {"notes"}


def _error(code):
    raise IntelligenceError(code)


def _hash(value, where):
    need(isinstance(value, str) and len(value) == 64
         and all(character in "0123456789abcdef" for character in value), where)


def item_id(secret, card_sha256):
    """A stable blinded item id. The secret is never written to the sheet."""
    need(isinstance(secret, str) and secret, "RATING_SECRET")
    _hash(card_sha256, "RATING_CARD_SHA256")
    return hmac.new(secret.encode("utf-8"), card_sha256.encode("ascii"),
                    hashlib.sha256).hexdigest()[:32]


def sheet(cards, secret):
    """One blinded sheet. No arm, no seed, and no card text."""
    need(isinstance(cards, list) and cards, "RATING_CARDS")
    items = []
    for index, card in enumerate(cards):
        digest = card.get("card_sha256") if isinstance(card, dict) else None
        if digest is None:
            import json
            digest = hashlib.sha256(json.dumps(card, sort_keys=True).encode()).hexdigest()
        _hash(digest, "RATING_CARD_SHA256")
        items.append({"item_id": item_id(secret, digest)})
    need(len({row["item_id"] for row in items}) == len(items), "RATING_ITEM_DUPLICATE")
    # Sort by the id, never by arm or input order. A seed cannot recover arms
    # because the sheet holds no arm mapping at all.
    items.sort(key=lambda row: row["item_id"])
    return {"schema": SHEET_SCHEMA, "items": items, "scoring": "0-4; ready is boolean",
            "does_not": ["name an arm", "carry a seed", "carry the card text"],
            "authorises": []}


def ingest(rows, *, sheet_value, arms):
    """Validate closed rating rows and refuse an arm leak or a duplicate."""
    need(isinstance(sheet_value, dict) and sheet_value.get("schema") == SHEET_SCHEMA,
         "RATING_SHEET")
    known = {row["item_id"] for row in sheet_value["items"]}
    need(isinstance(rows, list) and rows, "RATING_ROWS")
    arm_names = {str(arm["name"]).lower() for arm in arms}
    arm_names |= {str(arm.get("id", "")).lower() for arm in arms}
    clean, seen = [], set()
    for index, row in enumerate(rows):
        need(isinstance(row, dict), f"RATING_ROW_{index}_OBJECT")
        extra = set(row) - ROW_FIELDS - OPTIONAL_FIELDS
        need(not extra, f"RATING_SCHEMA:{sorted(extra)}")
        missing = ROW_FIELDS - set(row)
        need(not missing, f"RATING_SCHEMA:{sorted(missing)}")
        need(row.get("schema") == ROW_SCHEMA, f"RATING_ROW_{index}_SCHEMA")
        need(row.get("item_id") in known, f"RATING_ITEM_UNKNOWN:{row.get('item_id')}")
        rater = row.get("rater_id")
        need(isinstance(rater, str) and rater.strip(), f"RATING_ROW_{index}_RATER")
        key = (row["item_id"], rater)
        need(key not in seen, f"RATING_ROW_DUPLICATE:{row['item_id']}:{rater}")
        seen.add(key)
        need(type(row.get("score")) is int and 0 <= row["score"] <= 4,
             f"RATING_ROW_{index}_SCORE")
        need(type(row.get("ready")) is bool, f"RATING_ROW_{index}_READY")
        # The 0--4 score and the boolean are two views of the same judgement.
        # A row that says ``score=0, ready=True`` cannot enter a two-rater
        # endpoint: it would let the analysis choose whichever view flatters an
        # arm. 3 is the protocol threshold for a runnable card.
        need((row["score"] >= 3) == row["ready"],
             f"RATING_ROW_{index}_SCORE_READY")
        need(type(row.get("minutes")) in (int, float) and row["minutes"] >= 0,
             f"RATING_ROW_{index}_MINUTES")
        need(type(row.get("notes_scanned")) is bool, f"RATING_ROW_{index}_NOTES")
        notes = row.get("notes")
        if notes is not None:
            need(isinstance(notes, str), f"RATING_ROW_{index}_NOTES")
            lowered = notes.lower()
            leaked = sorted(name for name in arm_names if name and name in lowered)
            need(not leaked, f"RATING_ARM_LEAK:{leaked}")
        clean.append({key: row[key] for key in ROW_FIELDS})
    return {"schema": ROW_SCHEMA + "_SET", "rows": clean, "count": len(clean),
            "authorises": []}


def _kappa(labels_a, labels_b):
    n = len(labels_a)
    if not n:
        return None
    agree = sum(a == b for a, b in zip(labels_a, labels_b)) / n
    pa, pb = sum(labels_a) / n, sum(labels_b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if chance >= 1 and agree == 1 else (agree - chance) / (1 - chance) if chance < 1 else 0.0


def _ac1(labels_a, labels_b):
    """Gwet's AC1 for two raters on binary labels."""
    n = len(labels_a)
    if not n:
        return None
    agree = sum(a == b for a, b in zip(labels_a, labels_b)) / n
    p = (sum(labels_a) + sum(labels_b)) / (2 * n)
    chance = 2 * p * (1 - p)
    return 1.0 if chance >= 1 else (agree - chance) / (1 - chance)


def power(effect, sd, n, alpha=0.05):
    """Approximate two-sided power. Every input is computed, none is written."""
    need(sd > 0 and n > 0, "RATING_POWER_INPUT")
    need(0 < alpha < 1, "RATING_ALPHA")
    z = 1.959963984540054 if alpha == 0.05 else _normal_quantile(1 - alpha / 2)
    delta = effect / (sd / math.sqrt(n))
    return {"power": round(0.5 * (1 + math.erf((delta - z) / math.sqrt(2))), 6),
            "effect": effect, "sd": sd, "n": n, "alpha": alpha, "method": "NORMAL_APPROX"}


def required_n(effect, sd, target_power=0.8, alpha=0.05):
    need(effect > 0 and sd > 0, "RATING_POWER_INPUT")
    z_alpha = 1.959963984540054 if alpha == 0.05 else _normal_quantile(1 - alpha / 2)
    z_power = _normal_quantile(target_power)
    return math.ceil(((z_alpha + z_power) * sd / effect) ** 2)


def _normal_quantile(p):
    # Acklam's rational approximation; adequate for a screening calculation.
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00)
    if p < 0.02425:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - 0.02425:
        return -_normal_quantile(1 - p)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _holm(p_values):
    order = sorted(range(len(p_values)), key=lambda index: p_values[index])
    adjusted = [None] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = round(running, 8)
    return adjusted


def report(evaluation):
    """A compact report over one evaluation. It adds no analysis."""
    need(isinstance(evaluation, dict) and evaluation.get("schema") == REPORT_SCHEMA,
         "RATING_EVALUATION")
    agreement = evaluation.get("agreement") or {}
    return {
        "schema": REPORT_SCHEMA + "_SUMMARY",
        "arms": evaluation.get("arms", {}),
        "agreement": agreement,
        "agreement_gate": agreement.get("gate"),
        "agreement_status": agreement.get("status"),
        "contrasts": evaluation.get("contrasts", []),
        "seed": evaluation.get("seed"),
        "permutations": evaluation.get("permutations"),
        "note": ("A declared contrast above the achieved power is a screen, not a finding. "
                 "The report repeats the stored evaluation; it recomputes nothing."),
        "authorises": [],
    }


def evaluate(rows, *, sheet_value, assignment, arms, contrasts=None, seed=7, permutations=2000):
    """Two-rater intention-to-treat ready rate, agreement, contrasts and Holm.

    The primary endpoint is joint readiness: both primary raters must mark the
    card ready. The first two sorted rater ids are the primary pair, so swapping
    rater names cannot change a rate or a contrast. A third rater is retained
    in the sheet but does not enter the two-rater endpoint.

    A missing required card is a delivery failure and scores zero. A delivered
    card missing one or both primary ratings is ``UNRESOLVED``: the conservative
    rate counts it as not ready, and ``rate_if_unresolved_ready`` gives the
    upper bound. Both are reported; neither silently replaces the other.
    """
    need(isinstance(sheet_value, dict) and sheet_value.get("schema") == SHEET_SCHEMA,
         "RATING_SHEET")
    need(isinstance(assignment, dict) and assignment, "RATING_ASSIGNMENT")
    # Validate again even when the caller already ingested. A hand-built row
    # list must not bypass the closed schema, duplicate or arm-leak rules.
    validated = ingest(rows, sheet_value=sheet_value, arms=arms)
    names = [arm["id"] for arm in arms]
    need(len(names) == len(set(names)), "RATING_ARM_DUPLICATE")
    item_ids = [row["item_id"] for row in sheet_value["items"]]
    need(set(assignment) == set(item_ids), "RATING_ASSIGNMENT_COVERAGE")
    need(set(assignment.values()) <= set(names), "RATING_ASSIGNMENT_ARM")
    by_item = {}
    for row in validated["rows"]:
        by_item.setdefault(row["item_id"], {})[row["rater_id"]] = row
    raters = sorted({row["rater_id"] for row in validated["rows"]})
    need(len(raters) >= 2, "RATING_RATERS")
    primary = raters[:2]
    need(type(permutations) is int and permutations >= 1, "RATING_PERMUTATIONS")
    need(type(seed) is int, "RATING_SEED")

    def item_state(item):
        values = by_item.get(item, {})
        if not values:
            return "MISSING"
        first, second = values.get(primary[0]), values.get(primary[1])
        if first is None or second is None:
            return "UNRESOLVED"
        a, b = bool(first["ready"]), bool(second["ready"])
        if a and b:
            return "READY"
        if a != b:
            return "SPLIT"
        return "NOT_READY"

    ready = {}
    readiness = {}
    for arm_id in names:
        required = [item for item in item_ids if assignment[item] == arm_id]
        states = {item: item_state(item) for item in required}
        counts = {name: sum(value == name for value in states.values())
                  for name in ("READY", "SPLIT", "NOT_READY", "UNRESOLVED", "MISSING")}
        counts["required"] = len(required)
        counts["delivered"] = len(required) - counts["MISSING"]
        counts["jointly_ready"] = counts["READY"]
        upper_ready = counts["READY"] + counts["UNRESOLVED"]
        ready[arm_id] = {
            "required": len(required), "delivered": counts["delivered"],
            "jointly_ready": counts["READY"], "split": counts["SPLIT"],
            "not_ready": counts["NOT_READY"], "unresolved": counts["UNRESOLVED"],
            "missing": counts["MISSING"],
            "ready": counts["READY"],
            "rate": round(counts["READY"] / len(required), 6) if required else None,
            "rate_if_unresolved_ready": (round(upper_ready / len(required), 6)
                                         if required else None),
            "rate_delivered": (round(counts["READY"] / counts["delivered"], 6)
                               if counts["delivered"] else None),
        }
        readiness.update({item: state for item, state in states.items()})

    labels_a, labels_b = [], []
    for item in item_ids:
        values = by_item.get(item, {})
        a, b = values.get(primary[0]), values.get(primary[1])
        if a is not None and b is not None:
            labels_a.append(bool(a["ready"]))
            labels_b.append(bool(b["ready"]))
    kappa = _kappa(labels_a, labels_b)
    ac1 = _ac1(labels_a, labels_b)
    agreement = {"raters": primary, "items": len(labels_a),
                 "kappa": None if kappa is None else round(kappa, 6),
                 "ac1": None if ac1 is None else round(ac1, 6),
                 "gate": 0.6,
                 "status": "PASS" if kappa is not None and kappa >= 0.6 else "FAIL"}

    declared = contrasts or ([{"name": "first_minus_last", "left": names[0], "right": names[-1]}]
                             if len(names) >= 2 else [])
    need(len(declared) <= 3, "RATING_CONTRASTS")
    rng = random.Random(seed)
    results = []
    for contrast in declared:
        left, right = contrast["left"], contrast["right"]
        need(left in ready and right in ready, "RATING_CONTRAST_ARM")
        shared = [item for item in item_ids if assignment[item] in (left, right)]
        left_items = [item for item in shared if assignment[item] == left]
        right_items = [item for item in shared if assignment[item] == right]
        need(left_items and right_items, "RATING_CONTRAST_EMPTY")
        values = {item: 1 if readiness[item] == "READY" else 0 for item in shared}
        left_count, right_count = len(left_items), len(right_items)
        observed = (sum(values[item] for item in left_items) / left_count
                    - sum(values[item] for item in right_items) / right_count)
        extreme = 0
        for _ in range(permutations):
            shuffled = list(shared)
            rng.shuffle(shuffled)
            perm_left = set(shuffled[:left_count])
            perm = (sum(values[item] for item in perm_left) / left_count
                    - sum(values[item] for item in shared if item not in perm_left)
                    / right_count)
            if abs(perm) >= abs(observed) - 1e-12:
                extreme += 1
        p_value = (1 + extreme) / (permutations + 1)
        expected = ready[left]["rate"] - ready[right]["rate"]
        results.append({"name": contrast.get("name"), "left": left, "right": right,
                        "items": len(shared), "left_items": left_count,
                        "right_items": right_count,
                        "observed": round(observed, 6),
                        "rate_difference": round(expected, 6),
                        "p_value": round(p_value, 6)})
    for row, adjusted in zip(results, _holm([row["p_value"] for row in results])):
        row["p_holm"] = adjusted
        row["status"] = "SUPPORTED" if adjusted <= 0.05 else "NOT_SUPPORTED"
    return {"schema": REPORT_SCHEMA, "arms": ready, "agreement": agreement,
            "contrasts": results, "seed": seed, "permutations": permutations,
            "primary_raters": primary,
            "note": ("A declared contrast above the achieved power is a screen, not a finding. "
                     "Both primary raters must agree that a card is ready; missing cards score "
                     "zero and unresolved delivered cards are shown as bounds."),
            "authorises": []}

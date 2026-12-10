"""Declared experiment-selection policies.

FIXED keeps declaration order. ADAPTIVE_UCB1 reorders only the declared
experiments, using the pass/fail history in the trial ledger. It never invents
a hypothesis, feature, model or cost level.

The interface is deliberately small so a later bandit, Bayesian optimiser or
model-guided policy can replace UCB1 without changing the campaign contract.
"""
from __future__ import annotations

import math

from . import LabError, need

POLICIES = {"FIXED", "ADAPTIVE_UCB1"}


def _history_by_family(history):
    stats = {}
    for record in history:
        family = record.get("family") or "UNKNOWN"
        row = stats.setdefault(family, {"n": 0, "passes": 0})
        row["n"] += 1
        if (record.get("outcome") or record.get("status")) == "PASS":
            row["passes"] += 1
    return stats


def _ucb(stats, family, total):
    row = stats.get(family, {"n": 0, "passes": 0})
    if row["n"] == 0:
        return float("inf")
    mean = row["passes"] / row["n"]
    return mean + math.sqrt(2 * math.log(max(total, 2)) / row["n"])


def order(experiments, policy, history=()):
    """Return the declared experiments in the order the campaign will run."""
    need(policy in POLICIES, f"POLICY:{policy}")
    need(isinstance(experiments, list) and experiments, "EXPERIMENTS")
    seen = set()
    for item in experiments:
        need(isinstance(item, dict) and item.get("id"), "EXPERIMENT_ID")
        need(item["id"] not in seen, f"EXPERIMENT_DUPLICATE:{item['id']}")
        seen.add(item["id"])
        need(isinstance(item.get("family", ""), str), "EXPERIMENT_FAMILY")
    if policy == "FIXED":
        return list(experiments)
    stats = _history_by_family(history)
    total = sum(row["n"] for row in stats.values())
    order_index = {item["id"]: index for index, item in enumerate(experiments)}
    return sorted(experiments, key=lambda item: (
        -_ucb(stats, item.get("family") or "UNKNOWN", total), order_index[item["id"]]))


def describe(policy):
    need(policy in POLICIES, f"POLICY:{policy}")
    return {"policy": policy,
            "invents_candidates": False,
            "uses": "TRIAL_LEDGER_PASS_FAIL" if policy != "FIXED" else "DECLARATION_ORDER",
            "note": "A selection policy reorders declared work only. It never changes a hypothesis."}

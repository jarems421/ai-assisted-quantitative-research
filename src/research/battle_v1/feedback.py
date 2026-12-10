"""Feedback from a forward run into research memory.

The classification is descriptive and deliberately narrow. A prospective miss
is not proof that a mechanism failed, and an aligned run is not proof that it
works. The Armoury entry is a system-derived summary; the native Battle ledger
stays the source of truth. No model is called and no provider is opened.
"""
from __future__ import annotations

from src.research.spec import digest

from . import BANNER, DISCREPANCY_SCHEMA
from .contract import need


def classify(strategy, board, paper, assessment):
    observed = sum(group["n"] for group in board["groups"])
    minimum = strategy["review"]["min_observations"]
    if observed < minimum:
        return "PROSPECTIVE_INCONCLUSIVE"
    decision = (assessment or {}).get("decision")
    if decision in {"STOP_ACCRUAL", "REVIEW_ONLY_ALERT"}:
        return "PROSPECTIVE_DETERIORATION_SIGNAL"
    if paper is None:
        return "PROSPECTIVE_OBSERVATIONS_WITHOUT_PAPER"
    if (paper["classification"] == "PAPER_POSITIVE_NET_AND_ABOVE_BENCHMARK"
            and paper["complete"]):
        return "PROSPECTIVE_ALIGNED"
    if paper["metrics"]["total_net_return"] <= 0:
        return "PROSPECTIVE_DISCREPANCY"
    return "PROSPECTIVE_MIXED"


def _lesson(strategy, classification, board, paper, assessment):
    observed = sum(group["n"] for group in board["groups"])
    parts = [f"Prospective run for {strategy['strategy_id']}: {classification}.",
             f"{observed} scored forecast observations."]
    if paper is not None:
        metrics = paper["metrics"]
        parts.append(f"Paper net return {metrics['total_net_return']:.4f} against "
                     f"benchmark {metrics['total_benchmark_return']:.4f} over {metrics['days']} days.")
    if assessment is not None:
        parts.append(f"Monitoring decision {assessment['decision']} at look "
                     f"{assessment.get('crossed_at') or 'none'}.")
    crps = [group["crps"] for group in board["groups"] if group.get("crps") is not None]
    if crps:
        parts.append(f"Mean CRPS {sum(crps) / len(crps):.6f}.")
    parts.append("A prospective discrepancy is not proof of mechanism failure.")
    return " ".join(parts)


def build(strategy, board, paper=None, assessment=None):
    classification = classify(strategy, board, paper, assessment)
    lesson = _lesson(strategy, classification, board, paper, assessment)
    evidence = {"schema": BANNER + "_FEEDBACK", "strategy_id": strategy["strategy_id"],
                "hypothesis_id": strategy["hypothesis_id"],
                "classification": classification, "lesson": lesson,
                "scoreboard_sha256": digest(board),
                "paper_result_sha256": paper.get("result_sha256") if paper else None,
                "monitoring_sha256": assessment.get("assessment_sha256") if assessment else None,
                "authorises": []}
    families = sorted({item["family_id"] for item in board["items"] if item.get("family_id")})
    tags = ["battle", "prospective", strategy["fixture"].lower(),
            strategy["portfolio"]["side"].lower()]
    tags += [name[:60] for name in families][:12]
    entry = {"hypothesis_id": strategy["hypothesis_id"], "stage": "BATTLE",
             "classification": classification, "result_sha256": digest(evidence),
             "lesson": lesson[:2000], "tags": tags, "actor_class": "SYSTEM_DERIVED"}
    return {"classification": classification, "lesson": lesson, "evidence": evidence,
            "armoury_entry": entry}


def discrepancy(strategy, board, paper=None, assessment=None):
    """A deterministic comparison packet for Jev. Data only, never a decision."""
    need(isinstance(board, dict), "SCOREBOARD")
    expectation = strategy["review"]["expectation"]
    horizon = strategy["horizon"]["length"]
    prospective_net = paper["metrics"]["total_net_return"] if paper else None
    prospective_benchmark = paper["metrics"]["total_benchmark_return"] if paper else None
    gaps = [{"name": "mean_daily_return",
             "historical": expectation["mean_daily"],
             "prospective": (paper["metrics"]["total_net_return"] / paper["metrics"]["days"]
                             if paper else None),
             "note": "Historical expectation is frozen; the prospective value is descriptive."}]
    if paper is not None:
        gaps.append({"name": "benchmark_relative",
                     "historical": None,
                     "prospective": paper["metrics"]["total_excess_return"],
                     "note": "The historical stage had no benchmark-relative paper account."})
    calibration = [{"subject": group["subject"], "horizon_days": group["horizon_days"],
                    "pit": group.get("pit"), "coverage": group.get("coverage"),
                    "n": group["n"]}
                   for group in board["groups"]]
    return {"schema": DISCREPANCY_SCHEMA, "banner": BANNER,
            "strategy_id": strategy["strategy_id"],
            "hypothesis_id": strategy["hypothesis_id"],
            "historical": {"confirmation_result_sha256": strategy["confirmation_result_sha256"],
                           "expected_mean_daily": expectation["mean_daily"],
                           "expected_sd_daily": expectation["sd_daily"],
                           "horizon_days": horizon},
            "prospective": {"total_net_return": prospective_net,
                            "benchmark_return": prospective_benchmark,
                            "monitoring_decision": (assessment or {}).get("decision"),
                            "observations": sum(group["n"] for group in board["groups"]),
                            "missing": len(board["missing"])},
            "calibration": calibration, "gaps": gaps,
            "questions": [
                "Is the prospective gap consistent with the declared cost and borrow model?",
                "Does the calibration result show a measurement error or a changed regime?",
                "Which frozen component would a new configuration change, and on what evidence?",
            ],
            "note": "Jev reads this packet offline. It cannot change a record and no provider is called.",
            "authorises": []}


def scout_lesson(strategy, feedback):
    """A classified lesson for Scout. One run is not a general rule."""
    return {"schema": "BATTLE_SCOUT_LESSON_V001", "lesson_class": feedback["classification"],
            "hypothesis_id": strategy["hypothesis_id"],
            "family": strategy["portfolio"]["weighting"],
            "fixture": strategy["fixture"],
            "generality": "SINGLE_PROSPECTIVE_RUN",
            "evidence_sha256": feedback["evidence"]["evidence_sha256"]
            if "evidence_sha256" in feedback["evidence"] else digest(feedback["evidence"]),
            "text": feedback["lesson"], "authorises": []}

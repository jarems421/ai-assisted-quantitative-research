"""Feedback from a forward run into research memory.

The classification is descriptive and deliberately narrow. A prospective miss
is not proof that a mechanism failed, and an aligned run is not proof that it
works. The Armoury entry is a system-derived summary; the native Battle ledger
stays the source of truth. No model is called and no provider is opened.

Three accounting rules keep the feedback honest:

- a scored count never stands in for the declared family, so pending and
  missing members are reported beside it;
- one strategy's board, paper run and monitoring decision are the only inputs;
- the Jev record is the same evidence in the shape Jev's deterministic
  diagnosis consumes, so the intelligence layer needs no Battle-specific code.
"""
from __future__ import annotations

from src.research.spec import digest

from . import BANNER, DISCREPANCY_SCHEMA
from .contract import EVIDENTIAL, need


def coverage(strategy, board, paper=None, assessment=None, pending=0):
    """What the prospective record contains, including what it lacks."""
    scored = sum(group["n"] for group in board["groups"])
    families = board.get("families", [])
    return {
        "scored_observations": scored,
        "missing_observations": len(board.get("missing", [])),
        "pending_forecasts": int(pending),
        "declared_family_members": sum(row["declared_size"] for row in families),
        "family_members_recorded": sum(row["members"] for row in families),
        "families_complete": all(row["complete"] for row in families) if families else None,
        "minimum_observations": strategy["review"]["min_observations"],
        "paper_recorded": paper is not None,
        "monitoring_recorded": assessment is not None,
        "evidential_status": EVIDENTIAL[strategy["fixture"]],
    }


def _bound_hash(strategy, board):
    """The frozen state's hash. A strategy document may not carry it; the board does.

    The ledger record owns the hash, so a paper or a board is the recorded
    place it travels with. A board scoped to a different state is refused here
    rather than reported as one run.
    """
    scope = (board.get("scope") or {}).get("strategy_state_hash")
    state = strategy.get("strategy_state_hash")
    need(not (scope and state and scope != state), "FEEDBACK_STRATEGY_MISMATCH")
    return scope or state


def _families_complete(board):
    families = board.get("families", [])
    return all(row["complete"] for row in families) if families else True


def classify(strategy, board, paper, assessment, *, pending=0):
    """Classify one forward run. The declared sample size is the paper sample.

    ``review.min_observations`` and ``max_observations`` size the monitoring
    test in daily returns, so the paper series is the sample that decides
    whether a conclusion is admissible. The scored-forecast count is reported
    beside it but does not replace it: two forecasts can be scored on a
    30-day forward account without making a 5-day account conclusive.
    """
    observed = sum(group["n"] for group in board["groups"])
    minimum = strategy["review"]["min_observations"]
    sample = paper["metrics"]["days"] if paper is not None else observed
    if sample < minimum:
        return "PROSPECTIVE_INCONCLUSIVE"
    decision = (assessment or {}).get("decision")
    if decision in {"STOP_ACCRUAL", "REVIEW_ONLY_ALERT"}:
        return "PROSPECTIVE_DETERIORATION_SIGNAL"
    if paper is None:
        return "PROSPECTIVE_OBSERVATIONS_WITHOUT_PAPER"
    if (paper["classification"] == "PAPER_POSITIVE_NET_AND_ABOVE_BENCHMARK"
            and paper["complete"] and pending == 0
            and not board.get("missing") and _families_complete(board)):
        return "PROSPECTIVE_ALIGNED"
    if paper["metrics"]["total_net_return"] <= 0:
        return "PROSPECTIVE_DISCREPANCY"
    return "PROSPECTIVE_MIXED"


def _lesson(strategy, classification, board, paper, assessment, pending):
    observed = sum(group["n"] for group in board["groups"])
    missing = len(board.get("missing", []))
    parts = [f"Prospective run for {strategy['strategy_id']}: {classification}.",
             f"{observed} scored forecast observations, {missing} missing, {pending} pending."]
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


def build(strategy, board, paper=None, assessment=None, *, pending=0):
    classification = classify(strategy, board, paper, assessment, pending=pending)
    lesson = _lesson(strategy, classification, board, paper, assessment, pending)
    report = coverage(strategy, board, paper, assessment, pending)
    evidence = {"schema": BANNER + "_FEEDBACK", "strategy_id": strategy["strategy_id"],
                "strategy_state_hash": _bound_hash(strategy, board),
                "hypothesis_id": strategy["hypothesis_id"],
                "fixture": strategy["fixture"],
                "classification": classification, "lesson": lesson,
                "scoreboard_sha256": digest(board),
                "coverage": report,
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
            "coverage": report, "armoury_entry": entry}


def discrepancy(strategy, board, paper=None, assessment=None, *, pending=0):
    """A deterministic comparison packet for Jev. Data only, never a decision."""
    need(isinstance(board, dict), "SCOREBOARD")
    expectation = strategy["review"]["expectation"]
    horizon = strategy["horizon"]["length"]
    prospective_net = paper["metrics"]["total_net_return"] if paper else None
    prospective_benchmark = paper["metrics"]["total_benchmark_return"] if paper else None
    gaps = [{"name": "mean_daily_return",
             "historical": expectation["mean_daily"],
             "prospective": ((assessment or {}).get("realised_mean")
                             if assessment and assessment.get("realised_mean") is not None
                             else (paper["metrics"]["total_net_return"] / paper["metrics"]["days"]
                                   if paper else None)),
             "note": "Historical expectation is frozen; the prospective value is descriptive."}]
    if paper is not None:
        gaps.append({"name": "benchmark_relative",
                     "historical": None,
                     "prospective": paper["metrics"]["total_excess_return"],
                     "note": "The historical stage had no benchmark-relative paper account."})
    calibration = [{"subject": group["subject"], "horizon_days": group["horizon_days"],
                    "representation": group.get("representation"),
                    "quantile_grid_sha256": group.get("quantile_grid_sha256"),
                    "pit": group.get("pit"), "coverage": group.get("coverage"),
                    "n": group["n"]}
                   for group in board["groups"]]
    dependency = (assessment or {}).get("dependence") or {}
    realised_sd = dependency.get("realised_sd_daily")
    follow_up = [
        {"requirement": "COMPLETE_THE_DECLARED_FAMILY",
         "detail": "Every declared family member must be observed or explicitly missing before the "
                   "family is read as complete.",
         "open": (not all(row["complete"] for row in board.get("families", [])))
         if board.get("families") else None},
        {"requirement": "RESOLVE_MISSING_OUTCOMES",
         "detail": "A missing outcome is a data-access question, not a zero.",
         "open": len(board.get("missing", [])) > 0},
        {"requirement": "EXPLAIN_THE_GAP",
         "detail": "A prospective gap needs a decomposition into cost, turnover, exposure and "
                   "measurement before any change to the configuration.",
         "open": prospective_net is not None and prospective_net <= 0},
        {"requirement": "CHECK_MONITORING_ASSUMPTIONS",
         "detail": "The nominal alpha holds only under independent increments and the frozen "
                   "standard deviation.",
         "open": bool(dependency.get("lag1_autocorrelation")
                      and abs(dependency["lag1_autocorrelation"]) > 2 / (dependency.get("n", 2) ** 0.5))},
        {"requirement": "NEW_FROZEN_STATE_FOR_ANY_CHANGE",
         "detail": "A revision supersedes the current state with a stated reason; nothing edits "
                   "this state in place.",
         "open": False},
    ]
    return {"schema": DISCREPANCY_SCHEMA, "banner": BANNER,
            "strategy_id": strategy["strategy_id"],
            "strategy_state_hash": _bound_hash(strategy, board),
            "hypothesis_id": strategy["hypothesis_id"],
            "fixture": strategy["fixture"],
            "evidential_status": EVIDENTIAL[strategy["fixture"]],
            "historical": {"confirmation_result_sha256": strategy["confirmation_result_sha256"],
                           "expected_mean_daily": expectation["mean_daily"],
                           "expected_sd_daily": expectation["sd_daily"],
                           "expectation_source": expectation["source"],
                           "horizon_days": horizon},
            "prospective": {"total_net_return": prospective_net,
                            "benchmark_return": prospective_benchmark,
                            "monitoring_decision": (assessment or {}).get("decision"),
                            "observations": sum(group["n"] for group in board["groups"]),
                            "missing": len(board.get("missing", [])),
                            "pending": int(pending)},
            "coverage": coverage(strategy, board, paper, assessment, pending),
            "uncertainty": {"declared_method": strategy["uncertainty"]["method"],
                            "declared_level": strategy["uncertainty"]["level"],
                            "realised_sd_daily": realised_sd,
                            "declared_sd_daily": dependency.get("declared_sd_daily"),
                            "standalone_t_interval": (
                                None if realised_sd is None or
                                sum(group["n"] for group in board["groups"]) < 2
                                else {"n": sum(group["n"] for group in board["groups"]),
                                      "note": "A descriptive interval, not a calibrated claim."})},
            "deterioration": {"decision": (assessment or {}).get("decision"),
                              "crossed_at": (assessment or {}).get("crossed_at"),
                              "declared_alpha": strategy["review"]["alpha"],
                              "spending": strategy["review"]["spending"],
                              "realised_mean_daily": (assessment or {}).get("realised_mean"),
                              "dependence": dependency,
                              "note": "A crossing is a declared review trigger, not proof of "
                                      "mechanism failure."},
            "calibration": calibration, "gaps": gaps,
            "follow_up_requirements": follow_up,
            "questions": [
                "Is the prospective gap consistent with the declared cost and borrow model?",
                "Does the calibration result show a measurement error or a changed regime?",
                "Which frozen component would a new configuration change, and on what evidence?",
            ],
            "note": "Jev reads this packet offline. It cannot change a record and no provider is called.",
            "authorises": []}


def jev_record(strategy, feedback, assessment=None, *, pending=0, confirmation_status=None):
    """The same evidence in the record shape Jev's deterministic diagnosis reads.

    ``intelligence_v1.jev.diagnose`` classifies one stage outcome. This adapter
    supplies a BATTLE record with the fields that diagnosis uses: the recorded
    classification, the evidence hash, a design block and the lesson. It is data
    for that layer; it never states an interpretation of its own.

    S10-F05: a 64-hex confirmation hash is not a status. The caller must supply
    the status read from the confirmation record. Without it, a strategy that
    carries a confirmation hash is ``UNVERIFIED``, never ``CONFIRMED``.
    """
    evidence = feedback["evidence"]
    dependency = (assessment or {}).get("dependence") or {}
    if confirmation_status is None:
        confirmation = "UNVERIFIED" if strategy.get("confirmation_result_sha256") else "NONE"
    else:
        need(confirmation_status in {"CONFIRMED", "EXPLORATORY_CONFIRMED",
                                     "SUPPORTED_BELOW_DECLARED_EFFECT", "REJECTED",
                                     "UNDERPOWERED", "UNVERIFIED", "NONE",
                                     "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE",
                                     "EVIDENCE_AGAINST_DECLARED_MAGNITUDE",
                                     "MAGNITUDE_UNCERTAIN"},
             "JEV_CONFIRMATION_STATUS")
        confirmation = confirmation_status
    return {
        "stage": "BATTLE",
        "classification": feedback["classification"],
        "result_sha256": digest(evidence),
        "lesson": feedback["lesson"],
        "fixture": strategy["fixture"],
        "hypothesis_id": strategy["hypothesis_id"],
        "dataset_sha256": strategy["measurement"]["dataset_sha256"],
        "spec_sha256": evidence["strategy_state_hash"],
        "design": {
            "folds": None,
            "baseline": strategy["benchmark"]["construction"],
            "target_horizon_days": strategy["horizon"]["length"],
            "embargo_days": 0,
            "pbo": "NOT_APPLICABLE",
            "confirmation": confirmation,
            "covariance": "IID",
            "time": True,
            "entity": True,
            "power": {"minimum_observations": strategy["review"]["min_observations"]},
            "placebo": None,
        },
        "pending_forecasts": int(pending),
        "dependence": dependency,
        "authorises": [],
    }


def scout_lesson(strategy, feedback):
    """A classified lesson for Scout. One run is not a general rule."""
    return {"schema": "BATTLE_SCOUT_LESSON_V001", "lesson_class": feedback["classification"],
            "hypothesis_id": strategy["hypothesis_id"],
            "family": strategy["portfolio"]["weighting"],
            "fixture": strategy["fixture"],
            "generality": "SINGLE_PROSPECTIVE_RUN",
            "evidence_sha256": digest(feedback["evidence"]),
            "text": feedback["lesson"], "authorises": []}

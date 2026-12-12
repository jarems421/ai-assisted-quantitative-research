"""One verified bridge from a confirmed Lab campaign to a Battle V002 state.

The Lab answers a historical question: does a declared configuration survive a
selection period, a grouped PBO screen, a deflation check and one disjoint
confirmation? Battle asks a different question: after the confirmation, does the
same frozen configuration behave as the confirmation claimed?

This module joins them without inventing anything. Every field of the strategy
state is read from a recorded Lab artifact or from a declared review file, and
every source is hashed in the bindings record. The reward of the bridge is not a
forecast: it is that the forward test evaluates the exact configuration that the
campaign confirmed, not a summary number that resembles it.

What it will not do:

- it does not select a candidate, tune a model or choose a portfolio;
- it does not read a forward price and adjust the expectation;
- it does not write a human judgment, an approval or an order;
- it does not relabel a synthetic confirmation as live evidence.

The one derived quantity is the review expectation: the mean and the sample
standard deviation of the confirmation run's own net daily returns, declared as
``HISTORICAL_CONFIRMATION``. That value is the claim under test. It is taken from
the confirmation period only, never from the forward window.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import write_json_once
from src.research.spec import digest

from . import LabError, need

BINDINGS_SCHEMA = "BATTLE_STRATEGY_BINDINGS_V001"
STRATEGY_SCHEMA = "BATTLE_STRATEGY_STATE_V001"
REVIEW_SCHEMA = "BATTLE_REVIEW_DECLARATION_V001"
REVIEW_FIELDS = {"looks", "alpha", "min_observations", "max_observations", "stop_rule", "spending",
                 "metric"}
REVIEW_REQUIRED = REVIEW_FIELDS - {"metric"}


def _read(path, what):
    path = Path(path)
    need(path.is_file(), f"{what}_MISSING")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise LabError(f"{what}_INVALID") from error


def _sha(path, what):
    path = Path(path)
    need(path.is_file(), f"{what}_MISSING")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _slug(value):
    out = re.sub(r"[^A-Za-z0-9_-]+", "-", str(value)).strip("-")
    return out[:80] or "CAMPAIGN"


def strategy_id_for(campaign_id, experiment_id):
    """A stable Battle identifier for one confirmed Lab configuration."""
    return "BTS-" + _slug(f"{campaign_id}-{experiment_id}")


def review_declaration(value):
    """Validate the pre-declared monitoring design supplied by the caller.

    The bridge does not choose looks, alpha, a stopping rule or a sample size.
    Those are a research decision and must arrive as one declared file before
    the forward window is valued.
    """
    need(isinstance(value, dict), "REVIEW_DECLARATION")
    need(value.get("schema") == REVIEW_SCHEMA, "REVIEW_DECLARATION_SCHEMA")
    keys = set(value) - {"schema"}
    need(REVIEW_REQUIRED <= keys and keys <= REVIEW_FIELDS, "REVIEW_DECLARATION_FIELDS")
    return value


def _handoff_path(spec_path, spec, experiment_dir):
    declared = (spec.get("dataset") or {}).get("path")
    candidates = []
    if declared:
        candidates.append(Path(declared))
    candidates.append(Path(experiment_dir) / "temper" / "handoff.csv")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise LabError("HANDOFF_MISSING")


def _signal_rows(handoff, variables):
    date_col, entity_col, signal_col = variables["date"], variables["entity"], variables["signal"]
    out = {}
    with Path(handoff).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        need(reader.fieldnames and all(name in reader.fieldnames
                                       for name in (date_col, entity_col, signal_col)),
             "HANDOFF_COLUMNS")
        for row in reader:
            when = (row.get(date_col) or "").strip()
            entity = (row.get(entity_col) or "").strip()
            if row.get(signal_col) == "":
                continue  # Mark-only row after expiry.
            try:
                signal = float(row.get(signal_col))
            except (TypeError, ValueError) as error:
                raise LabError("HANDOFF_SIGNAL") from error
            need(when and entity and math.isfinite(signal), "HANDOFF_ROW")
            out[(when, entity)] = signal
    return out


def _expectation(result):
    """Mean and sample sd of the confirmation run's own net daily returns."""
    daily = (result.get("analysis") or {}).get("daily_returns")
    need(isinstance(daily, list) and len(daily) >= 2, "CONFIRMATION_RETURN_SERIES")
    returns = [float(row["return"]) for row in daily]
    need(all(math.isfinite(value) for value in returns), "CONFIRMATION_RETURN_FINITE")
    mean = sum(returns) / len(returns)
    variance = sum((value - mean) ** 2 for value in returns) / (len(returns) - 1)
    need(variance > 0, "CONFIRMATION_RETURN_VARIANCE")
    return {"mean_daily": mean, "sd_daily": math.sqrt(variance),
            "source": "HISTORICAL_CONFIRMATION",
            "observations": len(returns),
            "first": daily[0]["date"], "last": daily[-1]["date"]}


def _candidate(summary, experiment_id):
    for candidate in summary.get("candidates", []):
        if candidate.get("experiment_id") == experiment_id:
            return candidate
    raise LabError("CONFIRMATION_CANDIDATE_MISSING")


def _source_check(root, plan, summary, confirmation, *, source_verification,
                  anchor_limitation):
    """S10-F01: a self-declared campaign hash is not a verified source.

    The default path re-verifies the whole campaign with ``campaign.status`` and
    checks the run anchor. A fabricated interface fixture has no ledger and the
    historical V001 plan schema, so it cannot use the fixture path as a
    production campaign. The exception is recorded in the bindings.
    """
    if not source_verification:
        need(plan.get("schema") == "LAB_CAMPAIGN_V001"
             and not (root / "trials.jsonl").exists(), "BATTLE_SOURCE_UNVERIFIED")
        return {"status": "DECLARED_TEST_FIXTURE",
                "anchor": "NOT_REQUIRED_TEST_FIXTURE",
                "limitation": "Interface fixture; not a campaign."}
    from . import campaign as C
    checked = C.status(root)
    need(checked.get("status") == "VERIFIED",
         "BATTLE_SOURCE_UNVERIFIED:" + str(checked.get("reason", checked.get("status")))[:200])
    need(checked.get("plan_sha256") == plan.get("plan_sha256"), "BATTLE_SOURCE_CHANGED")
    need(checked.get("campaign_id") == summary.get("campaign_id"), "BATTLE_SOURCE_CHANGED")
    need(checked.get("confirmation") == confirmation.get("status"), "BATTLE_SOURCE_CHANGED")
    anchor_path = root / "anchor.json"
    manifest_path = root / "root_manifest.json"
    if anchor_path.is_file() and manifest_path.is_file():
        from . import anchor as A
        verdict = A.verify_anchor(manifest_path, anchor_path, run_root=root)
        status = verdict.get("status")
        if status == "ANCHORED":
            return {"status": "VERIFIED", "anchor": "ANCHORED", "limitation": None,
                    "root_sha256": verdict.get("root_sha256")}
        if status == "UNANCHORED":
            need(bool(anchor_limitation), "BATTLE_SOURCE_UNANCHORED")
            return {"status": "VERIFIED", "anchor": "UNANCHORED",
                    "limitation": anchor_limitation, "root_sha256": verdict.get("root_sha256")}
        if status in {"CONTENT_CHANGED", "ROOT_CHANGED"}:
            raise LabError("BATTLE_SOURCE_CHANGED:" + str(verdict.get("reason"))[:200])
        raise LabError("BATTLE_SOURCE_UNVERIFIED:"
                       + str(verdict.get("reason", status))[:200])
    need(bool(anchor_limitation), "BATTLE_SOURCE_UNANCHORED")
    return {"status": "VERIFIED", "anchor": "UNANCHORED", "limitation": anchor_limitation,
            "root_sha256": None}


def build(campaign, *, review, paper_notional, strategy_id=None, frozen_at=None,
          supersedes=None, revision_reason=None, source_verification=True,
          anchor_limitation=None):
    """Return ``(strategy_state, bindings)`` for one confirmed campaign.

    ``campaign`` is the Lab run output directory. No argument can override a
    field that a recorded artifact supplies, and no artifact is edited.
    """
    from src.research.battle_v1 import contract as B

    root = Path(campaign)
    plan = _read(root / "plan.json", "PLAN")
    summary = _read(root / "summary.json", "SUMMARY")
    confirmation = _read(root / "confirmation.json", "CONFIRMATION")
    need(confirmation.get("schema") in {"LAB_CONFIRMATION_V001", "LAB_CONFIRMATION_V003"},
         "CONFIRMATION_SCHEMA")
    # WP-04 separates a confirmatory result from an exploratory pass. A Battle
    # state may come from either, but the claim grade must match the label.
    status = confirmation.get("status")
    need(status in {"CONFIRMED", "EXPLORATORY_CONFIRMED"}, "CONFIRMATION_NOT_CONFIRMED")
    grade = confirmation.get("claim_grade")
    if grade is None:
        # A V001 confirmation predates the claim grade. It can still be the
        # historical source of a Battle state, but never an exploratory pass.
        need(status == "CONFIRMED", "CONFIRMATION_GRADE_MISMATCH")
    elif status == "CONFIRMED":
        need(grade == "CONFIRMATORY", "CONFIRMATION_GRADE_MISMATCH")
    else:
        need(grade == "EXPLORATORY", "CONFIRMATION_GRADE_MISMATCH")
    need(summary.get("plan_sha256") == plan.get("plan_sha256"), "PLAN_SUMMARY_MISMATCH")
    need((summary.get("confirmation") or {}).get("status") == status,
         "SUMMARY_CONFIRMATION_NOT_CONFIRMED")
    source = _source_check(root, plan, summary, confirmation,
                           source_verification=source_verification,
                           anchor_limitation=anchor_limitation)
    experiment_id = confirmation["experiment_id"]
    need((summary.get("confirmation") or {}).get("experiment_id") == experiment_id,
         "CONFIRMATION_EXPERIMENT_MISMATCH")
    candidate = _candidate(summary, experiment_id)
    need(candidate.get("eligible") is True, "CONFIRMATION_CANDIDATE_NOT_ELIGIBLE")
    fixture = confirmation["fixture"]
    need(fixture in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "CONFIRMATION_FIXTURE")

    experiment_dir = root / "confirmation" / experiment_id
    temper_spec_path = experiment_dir / "temper" / "spec.json"
    temper_result_path = experiment_dir / "temper" / "result.json"
    whetstone_spec_path = experiment_dir / "whetstone" / "spec.json"
    whetstone_result_path = experiment_dir / "whetstone" / "result.json"
    temper_spec = _read(temper_spec_path, "TEMPER_SPEC")
    whetstone_spec = _read(whetstone_spec_path, "WHETSTONE_SPEC")
    if source_verification:
        # Re-hash the result body, its stage plan and its spec; the confirmation
        # hash is compared with a derived value, not trusted as a label.
        from . import campaign as C
        temper_result = C._verify_result(temper_result_path,
                                         confirmation["temper_result_sha256"])
        whetstone_result = C._verify_result(whetstone_result_path,
                                           confirmation["whetstone_result_sha256"])
    else:
        temper_result = _read(temper_result_path, "TEMPER_RESULT")
        whetstone_result = _read(whetstone_result_path, "WHETSTONE_RESULT")
        need(temper_result.get("result_sha256") == confirmation.get("temper_result_sha256"),
             "CONFIRMATION_TEMPER_RESULT_MISMATCH")
        need(whetstone_result.get("result_sha256") == confirmation.get("whetstone_result_sha256"),
             "CONFIRMATION_WHETSTONE_RESULT_MISMATCH")
    need(confirmation.get("result_sha256") == temper_result.get("result_sha256"),
         "CONFIRMATION_RESULT_MISMATCH")
    need(temper_spec.get("fixture") == fixture, "CONFIRMATION_FIXTURE_MISMATCH")
    handoff = _handoff_path(temper_spec_path, temper_spec, experiment_dir)
    handoff_sha = _sha(handoff, "HANDOFF")
    need(handoff_sha == confirmation.get("handoff_sha256"), "CONFIRMATION_HANDOFF_MISMATCH")
    need(handoff_sha == (temper_spec.get("dataset") or {}).get("sha256"),
         "TEMPER_DATASET_HANDOFF_MISMATCH")
    need(handoff_sha == (temper_result.get("dataset") or {}).get("sha256"),
         "TEMPER_RESULT_DATASET_MISMATCH")

    holdings = (temper_result.get("analysis") or {}).get("holdings")
    need(isinstance(holdings, list) and holdings, "CONFIRMATION_HOLDINGS")
    last = holdings[-1]
    as_of = last["date"]
    weights = {str(name): float(value) for name, value in last["weights"].items()}
    need(weights, "CONFIRMATION_WEIGHTS")
    variables = temper_spec["variables"]
    signals = _signal_rows(handoff, variables)
    universe = sorted({entity for (when, entity) in signals if when == as_of})
    need(len(universe) >= 2, "CONFIRMATION_UNIVERSE")
    need(set(weights) <= set(universe), "CONFIRMATION_WEIGHTS_OUTSIDE_UNIVERSE")
    signal_vector = {entity: signals[(as_of, entity)] for entity in universe}
    need(all(math.isfinite(value) for value in signal_vector.values()),
         "CONFIRMATION_SIGNAL_FINITE")

    expectation = _expectation(temper_result)
    declared = review_declaration(review)
    review_block = {
        "looks": list(declared["looks"]),
        "alpha": declared["alpha"],
        "metric": declared.get("metric", "MEAN_NET_RETURN_VS_EXPECTATION"),
        "min_observations": declared["min_observations"],
        "max_observations": declared["max_observations"],
        "stop_rule": declared["stop_rule"],
        "spending": declared["spending"],
        "expectation": {key: expectation[key] for key in ("mean_daily", "sd_daily", "source")},
    }

    folds = (whetstone_result.get("analysis") or {}).get("folds") or []
    need(folds, "CONFIRMATION_FOLDS")
    train_start = min(item["train_start"] for item in folds)
    train_end = max(item["train_end"] for item in folds)
    train_rows = sum(int(item.get("train_rows") or 0) for item in folds)
    need(train_rows >= 10, "CONFIRMATION_TRAIN_ROWS")
    window_days = (date.fromisoformat(train_end) - date.fromisoformat(train_start)).days + 1
    need(1 <= window_days <= 3650, "CONFIRMATION_TRAINING_WINDOW")
    model_record = confirmation.get("model") or {}
    need(isinstance(model_record.get("name"), str) and model_record["name"].strip(),
         "CONFIRMATION_MODEL")
    params = dict(model_record.get("params") or {})
    validation = whetstone_spec.get("validation") or {}
    target_horizon = int(validation.get("target_horizon_periods")
                         or validation.get("target_horizon_days") or 1)
    need(1 <= target_horizon <= 2520, "CONFIRMATION_TARGET_HORIZON")
    scaler = str(model_record.get("scaler") or "").upper()
    need(scaler in {"STANDARD_SCALER_TRAIN_ONLY", "NONE"}, "CONFIRMATION_SCALER")
    transform = "ZSCORE" if scaler == "STANDARD_SCALER_TRAIN_ONLY" else "NONE"
    features = []
    for name in whetstone_spec["variables"]["features"]:
        features.append({
            "name": str(name),
            "definition": (f"Cross-sectional feature {name} declared by Whetstone spec "
                           f"{whetstone_spec.get('evaluation_id')}; scaling is "
                           f"{scaler.lower().replace('_', ' ')} before the frozen model is "
                           f"fitted."),
            "transform": transform,
            "lag_days": 1,
        })
    need(features, "CONFIRMATION_FEATURES")
    measurement = {
        "dataset_sha256": handoff_sha,
        "dataset_rows": int(confirmation["handoff_rows"]),
        "frequency": "DAILY",
        "entity_id": str(variables["entity"]),
        "target_definition": (f"Forward simple return of the Whetstone target "
                              f"'{whetstone_spec['variables']['target']}' over "
                              f"{target_horizon} trading day(s), traded at the next close."),
        "units": "SIMPLE_RETURN",
    }
    portfolio = dict(temper_spec["portfolio"])
    costs = dict(temper_spec["costs"])
    frozen = frozen_at or datetime.now(timezone.utc).isoformat(timespec="microseconds")
    campaign_id = summary.get("campaign_id")
    need(isinstance(campaign_id, str) and campaign_id.strip(), "CAMPAIGN_ID")
    strategy = {
        "schema": STRATEGY_SCHEMA,
        "strategy_id": strategy_id or strategy_id_for(campaign_id, experiment_id),
        "fixture": fixture,
        "hypothesis_id": _hypothesis_id(plan, summary, experiment_id),
        "experiment_id": str(candidate.get("configuration_id") or experiment_id),
        "confirmation_result_sha256": digest(confirmation),
        "frozen_at_utc": frozen,
        "as_of": as_of,
        "supersedes": supersedes,
        "revision_reason": revision_reason,
        "model": {
            "name": str(model_record["name"]),
            "version": f"LAB_CONFIRMATION:{confirmation.get('procedure')}",
            "params": params,
            "target": f"{whetstone_spec['variables']['target']} ({target_horizon}-day forward)",
            "training_window": {"start": train_start, "end": train_end, "rows": train_rows},
            "retrain": {"policy": "NONE", "cadence_days": None, "window_days": window_days},
        },
        "features": features,
        "measurement": measurement,
        "signal": {
            "name": "whetstone_prediction",
            "construction": ("Cross-sectional prediction of the frozen Whetstone model for the next "
                             "market date, carried at most max_signal_age_days; the declared "
                             "quantile of the frozen signal is held long (and short)."),
            "direction": "POSITIVE",
            "standardisation": "NONE",
        },
        "portfolio": portfolio,
        "costs": costs,
        "execution": {
            "decision_time": "PREVIOUS_CLOSE", "trade_time": "NEXT_CLOSE",
            "price_field": "close", "fill_model": "CLOSE_WITH_DECLARED_SLIPPAGE",
            "missing_price_policy": "REFUSE", "max_adv_fraction": None,
            "paper_notional": float(paper_notional),
        },
        "horizon": {"unit": "TRADING_DAYS", "length": target_horizon},
        "uncertainty": {"method": "NONE", "level": None},
        "benchmark": {"name": "Equal-weight frozen universe",
                      "construction": "EQUAL_WEIGHT_UNIVERSE", "universe": universe},
        "state": {"as_of": as_of, "universe": universe, "weights": weights,
                  "signal_vector": signal_vector, "adv": None},
        "review": review_block,
        "notes": (f"Frozen from Lab campaign {campaign_id} configuration "
                  f"{candidate.get('configuration_id')} after its one confirmation. "
                  f"Expectation from {expectation['observations']} confirmation daily net "
                  f"returns ({expectation['first']} to {expectation['last']}). The forward "
                  f"test evaluates persistence, not the historical result."),
        "authorises": [],
    }
    strategy["state"]["state_sha256"] = digest(strategy["state"])
    B.validate_strategy(strategy)
    state_hash = B.strategy_hash(strategy)
    bindings = {
        "schema": BINDINGS_SCHEMA,
        "strategy_id": strategy["strategy_id"],
        "strategy_state_hash": state_hash,
        "campaign": {"id": campaign_id, "plan_sha256": digest(plan),
                     "summary_sha256": digest(summary), "confirmation_sha256": digest(confirmation),
                     "claim_grade": confirmation.get("claim_grade"),
                     "claim_sha256": summary.get("claim_sha256") or plan.get("claim_sha256"),
                     "anchor_sha256": source.get("root_sha256"),
                     "configuration_id": candidate.get("configuration_id"),
                     "pbo_screen": candidate.get("pbo", {}).get("screen"),
                     "deflation_basis": (candidate.get("final_evaluation") or {}).get(
                         "deflation_basis"),
                     "selection_family_trials": summary.get("selection_family_trials")},
        "artifacts": [
            {"role": "LAB_PLAN", "path": "plan.json", "sha256": digest(plan)},
            {"role": "LAB_SUMMARY", "path": "summary.json", "sha256": digest(summary)},
            {"role": "LAB_CONFIRMATION", "path": "confirmation.json", "sha256": digest(confirmation)},
            {"role": "WHETSTONE_SPEC", "path": "confirmation/whetstone/spec.json",
             "sha256": digest(whetstone_spec)},
            {"role": "WHETSTONE_RESULT", "path": "confirmation/whetstone/result.json",
             "sha256": digest(whetstone_result)},
            {"role": "TEMPER_SPEC", "path": "confirmation/temper/spec.json",
             "sha256": digest(temper_spec)},
            {"role": "TEMPER_RESULT", "path": "confirmation/temper/result.json",
             "sha256": digest(temper_result)},
            {"role": "TEMPER_HANDOFF", "path": f"confirmation/{experiment_id}/temper/handoff.csv",
             "sha256": handoff_sha},
        ],
        "expectation": expectation,
        "freeze": {"as_of": as_of, "frozen_at_utc": frozen,
                   "lag_days": (date.fromisoformat(frozen[:10]) - date.fromisoformat(as_of)).days},
        "inputs": {"review": declared, "paper_notional": float(paper_notional),
                   "strategy_id": strategy["strategy_id"], "frozen_at": frozen,
                   "supersedes": supersedes, "revision_reason": revision_reason,
                   "source_verification": bool(source_verification),
                   "anchor_limitation": anchor_limitation},
        "checks": {
            "confirmation_status": confirmation["status"],
            "source_verification": source["status"],
            "anchor": source["anchor"],
            "anchor_limitation": source["limitation"],
            "configuration_eligible": True,
            "pbo_screen": candidate.get("pbo", {}).get("screen"),
            "fixture": fixture,
            "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY",
                                  "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                                  "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[fixture],
        },
        "note": ("Every field is read from a recorded Lab artifact or the declared review file. "
                 "The expectation is the confirmation run's own net return series. No forward "
                 "price is read here."),
        "authorises": [],
    }
    bindings["source"] = {
        "campaign_id": campaign_id,
        "claim_sha256": bindings["campaign"]["claim_sha256"],
        "claim_grade": bindings["campaign"]["claim_grade"],
        "anchor_sha256": bindings["campaign"]["anchor_sha256"],
        "result_sha256": temper_result["result_sha256"],
        "strategy_state_hash": state_hash,
        "source_verification": source["status"],
        "anchor": source["anchor"],
        "anchor_limitation": source["limitation"],
    }
    return strategy, bindings


def _hypothesis_id(plan, summary, experiment_id):
    for experiment in plan.get("experiments", []):
        if experiment.get("id") == experiment_id:
            return str(experiment["hypothesis_id"])
    raise LabError("CONFIRMATION_HYPOTHESIS_MISSING")


def verify(campaign, strategy, bindings):
    """Rebuild the state from the same recorded inputs and compare it exactly."""
    from src.research.battle_v1 import contract as B

    need(isinstance(bindings, dict) and bindings.get("schema") == BINDINGS_SCHEMA,
         "BINDINGS_SCHEMA")
    inputs = bindings.get("inputs") or {}
    rebuilt, rebuilt_bindings = build(campaign, review=inputs.get("review"),
                                      paper_notional=inputs.get("paper_notional"),
                                      strategy_id=inputs.get("strategy_id"),
                                      frozen_at=inputs.get("frozen_at"),
                                      supersedes=inputs.get("supersedes"),
                                      revision_reason=inputs.get("revision_reason"),
                                      source_verification=bool(inputs.get(
                                          "source_verification", True)),
                                      anchor_limitation=inputs.get("anchor_limitation"))
    need(B.strategy_hash(rebuilt) == bindings.get("strategy_state_hash"),
         "STRATEGY_STATE_NOT_REDERIVED")
    need(digest(rebuilt) == digest(strategy), "STRATEGY_BYTES_NOT_REDERIVED")
    need(rebuilt_bindings["artifacts"] == bindings.get("artifacts"),
         "STRATEGY_BINDINGS_CHANGED")
    return {"status": "VERIFIED", "strategy_id": rebuilt["strategy_id"],
            "strategy_state_hash": bindings["strategy_state_hash"],
            "configuration_id": bindings["campaign"]["configuration_id"],
            "fixture": rebuilt["fixture"], "authorises": []}


def write(strategy, bindings, out):
    """Write the state and its bindings once. A different byte refuses."""
    from src.research.battle_v1 import contract as B

    B.validate_strategy(strategy)
    need(bindings.get("strategy_state_hash") == B.strategy_hash(strategy),
         "BINDINGS_STATE_MISMATCH")
    root = Path(out)
    root.mkdir(parents=True, exist_ok=True)
    strategy_path = root / "strategy-state.json"
    bindings_path = root / "bindings.json"
    write_json_once(strategy_path, strategy)
    write_json_once(bindings_path, bindings)
    return strategy_path, bindings_path


def freeze(ledger_path, strategy, bindings, *, out=None):
    """Freeze the state in a Battle ledger, once, and record the binding hash.

    ``out`` writes the state and bindings beside the ledger. A revision is a new
    state, so an existing file is not overwritten: the caller chooses a fresh
    output directory per revision and the ledger keeps every state.
    """
    from src.research.battle_v1 import ledger as BL

    path = None
    if out is not None:
        strategy_path, _ = write(strategy, bindings, out)
        path = str(strategy_path)
    Path(ledger_path).parent.mkdir(parents=True, exist_ok=True)
    ledger = BL.Ledger(ledger_path)
    entry = ledger.freeze_strategy(strategy)
    # S10-F01: the ledger record now carries the source binding beside the state.
    # The state stays V001 so a frozen ledger replays byte for byte; the source
    # record is a separate typed record, not a rewrite of the state.
    source = bindings.get("source")
    if source is not None:
        ledger.append({"kind": "STRATEGY_SOURCE",
                       "strategy_state_hash": entry["record"]["strategy_state_hash"],
                       "source": source})
    return {"status": "FROZEN", "strategy_id": strategy["strategy_id"],
            "strategy_state_hash": entry["record"]["strategy_state_hash"],
            "ledger_hash": entry["hash"], "strategy": path,
            "bindings_sha256": digest(bindings), "authorises": []}

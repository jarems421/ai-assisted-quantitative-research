"""One versioned boundary from research evidence to a future execution system.

This module writes a description of a frozen strategy and of the evidence that
exists for it. It never grants approval, capital or an order. The approval
fields are fixed strings, so no caller can set them, and a consumer must refuse
a document that claims execution permission.

The evidence block is re-derived from the ledger rather than trusted. A caller
can pass a scoreboard, but ``build`` recomputes the same board from the recorded
forecasts and observations and refuses a difference. That keeps one strategy's
forecasts, missing outcomes and pending commitments from being replaced by a
hand-written summary.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from src.research.artifact_v1 import read_json, write_json_once
from src.research.spec import digest

from . import BANNER, EXECUTION_SCHEMA
from .contract import BattleError, need

APPROVAL = {"scientific_evidence": "UNREVIEWED", "strategy_approval": "NOT_APPROVED",
            "execution_authorisation": "NOT_GRANTED"}
REQUIRED = ["SCIENTIFIC_REVIEW", "STRATEGY_APPROVAL", "EXECUTION_AUTHORISATION",
            "BROKER_CONNECTIVITY_OUTSIDE_RESEARCH_OS"]


def _board(rows, ledger_module, strategy_hash, fixture):
    from . import forecast as F
    return F.scoreboard(ledger_module.Ledger.pairs(rows), fixture=fixture,
                        strategy_state_hash=strategy_hash)


def build(rows, strategy_state_hash, *, ledger_module, scoreboard):
    # The evidence must describe this strategy only, in its own fixture class.
    # A fixture-wide board would export another strategy's forecasts, so a
    # missing or different scope refuses.
    need(isinstance(scoreboard, dict)
         and scoreboard.get("scope", {}).get("strategy_state_hash") == strategy_state_hash,
         "SCOREBOARD_SCOPE")
    strategy_record = ledger_module.Ledger.strategy(rows, strategy_state_hash)
    strategy = strategy_record["strategy"]
    need(scoreboard.get("scope", {}).get("fixture") == strategy["fixture"],
         "SCOREBOARD_FIXTURE")
    # Re-derive the board and require the exact bytes. A supplied summary cannot
    # add a scored outcome, hide a missing one or move a forecast between groups.
    expected = _board(rows, ledger_module, strategy_record["strategy_state_hash"],
                      strategy["fixture"])
    need(digest(expected) == digest(scoreboard), "SCOREBOARD_NOT_REDERIVED")
    papers = [item for item in ledger_module.Ledger.records(rows, "PAPER_RUN")
              if item["strategy_state_hash"] == strategy_record["strategy_state_hash"]]
    monitoring = [item for item in ledger_module.Ledger.records(rows, "MONITORING")
                  if item["strategy_state_hash"] == strategy_record["strategy_state_hash"]]
    forecasts = [forecast for forecast in ledger_module.Ledger.forecasts(rows)
                 if forecast.get("strategy_state_hash") == strategy_record["strategy_state_hash"]]
    observed = {item["forecast_id"] for item in ledger_module.Ledger.records(rows, "OBSERVATION")}
    scored = [forecast for forecast in forecasts if forecast["forecast_id"] in observed
              and forecast["forecast_id"] not in {row["forecast_id"] for row in scoreboard["missing"]}]
    pending = [forecast for forecast in forecasts if forecast["forecast_id"] not in observed]
    missing = [forecast for forecast in forecasts if forecast["forecast_id"] in
               {row["forecast_id"] for row in scoreboard["missing"]}]
    frozen_at = datetime.fromisoformat(strategy["frozen_at_utc"].replace("Z", "+00:00"))
    as_of = date.fromisoformat(strategy["as_of"])
    body = {
        "schema": EXECUTION_SCHEMA, "banner": BANNER,
        "spec_id": "BTSX-" + strategy["strategy_id"].removeprefix("BTS-"),
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "strategy_state_hash": strategy_record["strategy_state_hash"],
        "strategy_id": strategy["strategy_id"],
        "hypothesis_id": strategy["hypothesis_id"],
        "experiment_id": strategy["experiment_id"],
        "fixture": strategy["fixture"],
        "configuration": {
            "model": strategy["model"], "features": strategy["features"],
            "measurement": strategy["measurement"], "signal": strategy["signal"],
            "portfolio": strategy["portfolio"], "costs": strategy["costs"],
            "execution": strategy["execution"], "horizon": strategy["horizon"],
            "benchmark": strategy["benchmark"], "state": strategy["state"],
        },
        "evidence": {
            "confirmation_result_sha256": strategy["confirmation_result_sha256"],
            "freeze_lag_days": (frozen_at.date() - as_of).days,
            "prospective_forecasts": len(scored),
            "forecasts_frozen": len(forecasts),
            "prospective_groups": len(scoreboard["groups"]),
            "missing_observations": len(missing),
            "pending_forecasts": [{"forecast_id": forecast["forecast_id"],
                                   "family_id": forecast["family_id"],
                                   "representation": forecast["representation"],
                                   "horizon_end": forecast["horizon_end"]}
                                  for forecast in sorted(pending, key=lambda item: item["forecast_id"])],
            "missing_forecast_ids": sorted(forecast["forecast_id"] for forecast in missing),
            "scored_forecast_ids": sorted(forecast["forecast_id"] for forecast in scored),
            "families": [{"family_id": row["family_id"], "declared_size": row["declared_size"],
                          "members": row["members"], "scored": row["scored"],
                          "missing": row["missing"], "complete": row["complete"],
                          "comparable": row["comparable"]}
                         for row in scoreboard["families"]],
            "scoreboard_sha256": digest(scoreboard),
            "paper_runs": [{"result_sha256": item["result_sha256"], "period": item["period"],
                            "complete": item["complete"]} for item in papers],
            "monitoring": [{"decision": item["assessment"]["decision"],
                            "crossed_at": item["assessment"].get("crossed_at"),
                            "assessment_sha256": item["assessment"].get("assessment_sha256")}
                           for item in monitoring],
            "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY",
                                  "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                                  "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[strategy["fixture"]],
        },
        "approval": dict(APPROVAL),
        "required_before_execution": list(REQUIRED),
        "execution_permitted": False,
        "authorises": [],
        "limitations": [
            "This document describes a research configuration and its evidence. It is not an approval.",
            "No capital, order, broker session or credential is created or implied.",
            "A consumer must obtain separate scientific review, strategy approval and execution authorisation.",
            "Prospective paper evidence does not certify executable performance, capacity or borrow.",
            "A pending forecast is an unobserved commitment. It is listed, not scored and never assumed.",
        ],
    }
    return body


def validate(spec):
    need(isinstance(spec, dict) and spec.get("schema") == EXECUTION_SCHEMA, "EXECUTION_SCHEMA")
    need(spec.get("execution_permitted") is False, "EXECUTION_PERMISSION_REFUSED")
    need(spec.get("authorises") == [], "EXECUTION_AUTHORISES")
    need(spec.get("approval") == APPROVAL, "EXECUTION_APPROVAL_FIELDS")
    body = {key: value for key, value in spec.items() if key not in {"spec_sha256", "created_at_utc"}}
    need(isinstance(spec.get("spec_sha256"), str) and spec["spec_sha256"] == digest(body),
         "EXECUTION_SPEC_CHANGED")
    return spec


def write(spec, path):
    need(isinstance(spec, dict) and spec.get("execution_permitted") is False, "EXECUTION_PERMISSION_REFUSED")
    body = {key: value for key, value in spec.items() if key not in {"spec_sha256", "created_at_utc"}}
    value = dict(spec)
    value["spec_sha256"] = digest(body)
    from pathlib import Path
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_json_once(path, value)
    validate(value)
    return value, Path(path)


def load(path):
    value = read_json(path)
    return validate(value)

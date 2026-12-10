"""One versioned boundary from research evidence to a future execution system.

This module writes a description of a frozen strategy and of the evidence that
exists for it. It never grants approval, capital or an order. The approval
fields are fixed strings, so no caller can set them, and a consumer must refuse
a document that claims execution permission.
"""
from __future__ import annotations

from datetime import datetime, timezone

from src.research.artifact_v1 import read_json, write_json_once
from src.research.spec import digest

from . import BANNER, EXECUTION_SCHEMA
from .contract import BattleError, need

APPROVAL = {"scientific_evidence": "UNREVIEWED", "strategy_approval": "NOT_APPROVED",
            "execution_authorisation": "NOT_GRANTED"}
REQUIRED = ["SCIENTIFIC_REVIEW", "STRATEGY_APPROVAL", "EXECUTION_AUTHORISATION",
            "BROKER_CONNECTIVITY_OUTSIDE_RESEARCH_OS"]


def build(rows, strategy_state_hash, *, ledger_module, scoreboard):
    # The evidence must describe this strategy only. A fixture-wide board would
    # export another strategy's forecasts, so a missing or different scope refuses.
    need(isinstance(scoreboard, dict)
         and scoreboard.get("scope", {}).get("strategy_state_hash") == strategy_state_hash,
         "SCOREBOARD_SCOPE")
    strategy_record = ledger_module.Ledger.strategy(rows, strategy_state_hash)
    strategy = strategy_record["strategy"]
    paper_records = [item for item in ledger_module.Ledger.records(rows, "PAPER_RUN")
                     if item["strategy_state_hash"] == strategy_record["strategy_state_hash"]]
    monitoring = [item for item in ledger_module.Ledger.records(rows, "MONITORING")
                  if item["strategy_state_hash"] == strategy_record["strategy_state_hash"]]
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
            "prospective_forecasts": sum(1 for group in scoreboard["groups"]
                                         for _ in range(group["n"])),
            "prospective_groups": len(scoreboard["groups"]),
            "missing_observations": len(scoreboard["missing"]),
            "scoreboard_sha256": digest(scoreboard),
            "paper_runs": [{"result_sha256": item["result_sha256"], "period": item["period"],
                            "complete": item["complete"]} for item in paper_records],
            "monitoring": [{"decision": item["assessment"]["decision"],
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

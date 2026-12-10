"""Battle CLI: freeze a strategy or forecast, observe an outcome, score, monitor,
value a forward paper account, feed memory and export the execution boundary.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.spec import digest

from . import (FORECAST_SCHEMA_V2, MONITORING_SCHEMA, STRATEGY_SCHEMA, contract as C,
               export as X, feedback as F, forecast as S, ledger as L, monitoring as M,
               paper as P)


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False, default=str))
    return code


def _read_json(path):
    return L._loads(Path(path).read_bytes())


def _strategy(ledger, rows, value):
    return ledger.strategy(rows, value)


def _latest_paper(ledger, rows, strategy_state_hash):
    items = [item for item in ledger._kind(rows, "PAPER_RUN")
             if item["strategy_state_hash"] == strategy_state_hash]
    return items[-1] if items else None


def _latest_monitoring(ledger, rows, strategy_state_hash):
    items = [item for item in ledger._kind(rows, "MONITORING")
             if item["strategy_state_hash"] == strategy_state_hash]
    return items[-1]["assessment"] if items else None


def _pending(ledger, rows, strategy_state_hash):
    observed = {item["forecast_id"] for item in ledger._kind(rows, "OBSERVATION")}
    return [forecast for forecast in ledger.forecasts(rows)
            if forecast.get("strategy_state_hash") == strategy_state_hash
            and forecast["forecast_id"] not in observed]


def _paper_for(ledger, rows, strategy_state_hash, paper_sha):
    """Resolve a recorded paper result that belongs to this exact strategy."""
    recorded = [item for item in ledger._kind(rows, "PAPER_RUN")
                if item["result_sha256"] == paper_sha]
    C.need(recorded, "PAPER_RESULT_NOT_RECORDED")
    C.need(recorded[-1]["strategy_state_hash"] == strategy_state_hash,
           "PAPER_RESULT_OTHER_STRATEGY")
    return recorded[-1]


def _board(ledger, rows, fixture=None, strategy_state_hash=None):
    return S.scoreboard(ledger.pairs(rows), fixture=fixture,
                        strategy_state_hash=strategy_state_hash)


def demo(out):
    """One deterministic synthetic forward scenario. No market claim."""
    root = Path(out)
    C.need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    as_of = date(2026, 1, 30)
    forward = []
    when = as_of + timedelta(days=1)
    while len(forward) < 60:
        if when.weekday() < 5:
            forward.append(when)
        when += timedelta(days=1)
    history = []
    when = as_of - timedelta(days=180)
    while len(history) < 120:
        if when.weekday() < 5:
            history.append(when)
        when += timedelta(days=1)
    rng = random.Random(20261210)
    names = [f"E{index:02d}" for index in range(6)]
    # Two names were selected by the historical signal and then underperform.
    drift = {name: (-0.0030 if index < 2 else 0.0015) for index, name in enumerate(names)}
    prices = {name: [100.0] for name in names}
    for _ in forward[1:]:
        for name in names:
            prices[name].append(prices[name][-1] * (1 + drift[name] + rng.gauss(0, 0.004)))
    history_rows = ["date,entity,price"]
    for name in names:
        base = 100.0
        for day in range(len(history)):
            history_rows.append(f"{history[day].isoformat()},{name},{base * (1 + 0.0002 * day):.8f}")
    history_raw = ("\n".join(history_rows) + "\n").encode()
    (root / "history.csv").write_bytes(history_raw)
    panel_rows = ["date,entity,price"]
    for position, day in enumerate(forward):
        for name in names:
            panel_rows.append(f"{day.isoformat()},{name},{prices[name][position]:.8f}")
    panel_raw = ("\n".join(panel_rows) + "\n").encode()
    (root / "panel.csv").write_bytes(panel_raw)
    panel_sha = hashlib.sha256(panel_raw).hexdigest()
    meta = {"schema": "BATTLE_PAPER_PANEL_V001", "fixture": "SYNTHETIC",
            "instrument": "Synthetic six-name equity panel",
            "source": {"name": "Battle demo generator; deterministic fixture", "sha256": panel_sha},
            "columns": {"date": "date", "entity": "entity", "price": "price", "adv": None},
            "corporate_actions": "ADJUSTED_CLOSE", "frequency": "DAILY",
            "known_defects": ["Synthetic random walk; no market claim."], "authorises": []}
    (root / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    confirmation = {"schema": "BATTLE_DEMO_CONFIRMATION_FIXTURE", "classification": "CONFIRMED",
                    "note": "Synthetic fixture only. Not evidence about any real relationship."}
    (root / "confirmation.json").write_text(json.dumps(confirmation, indent=2, sort_keys=True) + "\n",
                                            encoding="utf-8")
    weights = {names[0]: 0.5, names[1]: 0.5}
    signal_vector = {names[0]: 2.1, names[1]: 1.7, names[2]: 0.4, names[3]: -0.2,
                     names[4]: -0.9, names[5]: -1.6}
    state = {"as_of": as_of.isoformat(), "universe": names, "weights": weights,
             "signal_vector": signal_vector, "adv": None}
    state["state_sha256"] = C.digest({key: value for key, value in state.items()
                                      if key != "state_sha256"})
    strategy = {
        "schema": STRATEGY_SCHEMA, "strategy_id": "BTS-DEMO-001", "fixture": "SYNTHETIC",
        "hypothesis_id": "HYP-SYNTH-PROSPECTIVE", "experiment_id": "EXP-SYNTH-001",
        "confirmation_result_sha256": hashlib.sha256(
            (json.dumps(confirmation, indent=2, sort_keys=True) + "\n").encode()).hexdigest(),
        "frozen_at_utc": "2026-01-30T21:00:00+00:00", "as_of": as_of.isoformat(),
        "supersedes": None, "revision_reason": None,
        "model": {"name": "RIDGE", "version": "demo-1",
                  "params": {"alpha": 1.0}, "target": "one-day forward simple return",
                  "training_window": {"start": history[0].isoformat(), "end": history[-1].isoformat(),
                                      "rows": len(history) * len(names)},
                  "retrain": {"policy": "NONE", "cadence_days": None, "window_days": 252}},
        "features": [{"name": "signal", "definition": "Cross-sectional momentum score from the frozen model.",
                      "transform": "RANK", "lag_days": 1}],
        "measurement": {"dataset_sha256": hashlib.sha256(history_raw).hexdigest(),
                        "dataset_rows": len(history) * len(names), "frequency": "DAILY",
                        "entity_id": "entity", "target_definition": "Next close simple return.",
                        "units": "SIMPLE_RETURN"},
        "signal": {"name": "momentum", "construction": "Top two frozen scores, equal weight.",
                   "direction": "POSITIVE", "standardisation": "CROSS_SECTIONAL_RANK"},
        "portfolio": {"side": "LONG_ONLY", "quantile": 0.34, "gross": 1.0, "weighting": "EQUAL",
                      "volatility_lookback": None, "rebalance_days": 5},
        "costs": {"commission_bps": 1.0, "slippage_bps": 2.0, "short_borrow_bps_per_year": 0.0},
        "execution": {"decision_time": "PREVIOUS_CLOSE", "trade_time": "NEXT_CLOSE",
                      "price_field": "close", "fill_model": "CLOSE_WITH_DECLARED_SLIPPAGE",
                      "missing_price_policy": "REFUSE", "max_adv_fraction": None,
                      "paper_notional": 1000000.0},
        "horizon": {"unit": "TRADING_DAYS", "length": 20},
        "uncertainty": {"method": "NORMAL_APPROXIMATION", "level": 0.80},
        "benchmark": {"name": "Equal-weight universe", "construction": "EQUAL_WEIGHT_UNIVERSE",
                      "universe": names},
        "state": state,
        "review": {"looks": [0.25, 0.5, 0.75, 1.0], "alpha": 0.05,
                   "metric": "MEAN_NET_RETURN_VS_EXPECTATION", "min_observations": 5,
                   "max_observations": 20, "stop_rule": "STOP_ACCRUAL",
                   "spending": "OBRIEN_FLEMING",
                   "expectation": {"mean_daily": 0.0008, "sd_daily": 0.004,
                                   "source": "HISTORICAL_SELECTION"}},
        "notes": "Synthetic forward demonstration. The historical selection succeeds and the "
                 "prospective window fails; the failure is retained.",
        "authorises": [],
    }
    ledger = L.Ledger(root / "battle.jsonl")
    frozen = ledger.freeze_strategy(strategy)["record"]
    horizon_end = "2026-03-02"
    base = {"schema": FORECAST_SCHEMA_V2, "family_id": "BTF-DEMO-STRATEGY",
            "family_kind": "PREREGISTERED", "family_size": 3, "fixture": "SYNTHETIC",
            "subject": "Synthetic long-only momentum portfolio", "subject_kind": "STRATEGY",
            "strategy_state_hash": frozen["strategy_state_hash"],
            "frozen_at_utc": "2026-01-30T21:05:00+00:00", "as_of": as_of.isoformat(),
            "horizon_end": horizon_end, "horizon_days": 20,
            "point": None, "quantiles": None, "normal": None, "direction": None, "ranking": None,
            "source_sha256": frozen["strategy_state_hash"],
            "notes": "Synthetic forecast. Not a market claim.", "authorises": []}
    ledger.freeze({**base, "forecast_id": "BTL-DEMO-001", "representation": "STRATEGY_RETURN",
                   "point": 0.018})
    distribution = {"mean": 0.018, "sd": 0.030}
    ledger.freeze({**base, "forecast_id": "BTL-DEMO-002", "representation": "QUANTILES",
                   "point": 0.018, "quantiles": S.normal_quantiles(0.018, 0.030,
                                                                   [0.1, 0.25, 0.5, 0.75, 0.9])})
    ledger.freeze({**base, "forecast_id": "BTL-DEMO-003", "representation": "NORMAL",
                   "point": None, "normal": distribution})
    direction = {**base, "forecast_id": "BTL-DEMO-004", "representation": "DIRECTION",
                 "direction": {"probability": 0.62, "threshold": 0.0},
                 "family_id": "BTF-DEMO-DIRECTION", "family_size": 1}
    ledger.freeze(direction)
    ledger.freeze({**base, "forecast_id": "BTL-DEMO-006", "representation": "PORTFOLIO_RETURN",
                   "family_id": "BTF-DEMO-PORTFOLIO", "family_size": 1, "point": 0.018})
    ranking = {**base, "forecast_id": "BTL-DEMO-005", "representation": "RANKING",
               "ranking": [{"entity": name, "score": signal_vector[name]} for name in names],
               "subject": "Synthetic six-name cross-section", "subject_kind": "MARKET",
               "horizon_end": forward[4].isoformat(), "horizon_days": 4,
               "family_id": "BTF-DEMO-RANKING", "family_size": 1,
               "strategy_state_hash": None}
    ledger.freeze(ranking)
    # One forecast stays pending and one outcome is explicitly missing, so the
    # demonstration shows that neither disappears from the evidence.
    ledger.freeze({**base, "forecast_id": "BTL-DEMO-007", "representation": "STRATEGY_RETURN",
                   "family_id": "BTF-DEMO-OPEN", "family_size": 2, "point": 0.020,
                   "horizon_end": "2026-03-27"})
    ledger.freeze({**base, "forecast_id": "BTL-DEMO-008", "representation": "PORTFOLIO_RETURN",
                   "family_id": "BTF-DEMO-MISSING", "family_size": 1, "point": 0.019})
    panel = C.read_panel(root / "panel.csv", root / "meta.json")
    result, _ = P.run(strategy, panel, root,
                      expected_state_hash=frozen["strategy_state_hash"])
    paper_body, _ = P.write(result, root / "paper.json", root / "paper.md")
    ledger.record_paper(frozen["strategy_state_hash"], panel["sha256"], paper_body["result_sha256"],
                        paper_body["period"], complete=paper_body["complete"])
    window = [row["net_return"] for row in paper_body["daily"][:20]]
    realized = 1.0
    for value in window:
        realized *= 1 + value
    realized -= 1.0
    observed_at = "2026-03-03T12:00:00+00:00"
    for forecast_id in ("BTL-DEMO-001", "BTL-DEMO-002", "BTL-DEMO-003", "BTL-DEMO-004",
                        "BTL-DEMO-006"):
        ledger.observe(forecast_id, realized, observed_at, paper_body["result_sha256"])
    realized_map = {name: prices[name][4] / prices[name][0] - 1 for name in names}
    ledger.observe("BTL-DEMO-005", None, "2026-02-09T12:00:00+00:00",
                   hashlib.sha256(json.dumps(realized_map, sort_keys=True).encode()).hexdigest(),
                   realized_map=realized_map)
    ledger.observe("BTL-DEMO-008", None, observed_at, paper_body["result_sha256"],
                   reason="SOURCE_UNAVAILABLE")
    board = _board(ledger, ledger.load())
    scoped = _board(ledger, ledger.load(), frozen["strategy"]["fixture"],
                    frozen["strategy_state_hash"])
    assessment = M.finalise(M.assess(strategy, paper_body))
    ledger.record_monitoring(frozen["strategy_state_hash"], paper_body["result_sha256"], assessment)
    pending = len(_pending(ledger, ledger.load(), frozen["strategy_state_hash"]))
    feedback = F.build(strategy, scoped, paper_body, assessment, pending=pending)
    from src.research.armoury_v1 import memory as A
    memory = A.Memory(root / "memory.jsonl")
    memory.append(feedback["armoury_entry"])
    packet = F.discrepancy(strategy, scoped, paper_body, assessment, pending=pending)
    (root / "discrepancy.json").write_text(json.dumps(packet, indent=2, sort_keys=True) + "\n",
                                           encoding="utf-8")
    (root / "scout-lesson.json").write_text(
        json.dumps(F.scout_lesson(strategy, feedback), indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    (root / "jev-record.json").write_text(
        json.dumps(F.jev_record(strategy, feedback, assessment, pending=pending), indent=2,
                   sort_keys=True) + "\n", encoding="utf-8")
    spec = X.build(ledger.load(), frozen["strategy_state_hash"], ledger_module=L,
                   scoreboard=scoped)
    spec, _ = X.write(spec, root / "execution-spec.json")
    return {"status": "DEMO_COMPLETE", "ledger": str(root / "battle.jsonl"),
            "strategy_state_hash": frozen["strategy_state_hash"],
            "paper": {"classification": paper_body["classification"],
                      "net_return": paper_body["metrics"]["total_net_return"],
                      "benchmark_return": paper_body["metrics"]["total_benchmark_return"],
                      "complete": paper_body["complete"]},
            "forecasts": len(L.Ledger.forecasts(ledger.load())),
            "score_groups": len(board["groups"]),
            "pending_forecasts": pending,
            "monitoring": {"decision": assessment["decision"],
                           "crossed_at": assessment["crossed_at"]},
            "feedback": feedback["classification"],
            "execution_permitted": spec["execution_permitted"],
            "authorises": []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("freeze"); p.add_argument("--ledger", required=True); p.add_argument("--forecast", required=True)
    p = sub.add_parser("strategy"); p.add_argument("--ledger", required=True); p.add_argument("--state", required=True)
    p = sub.add_parser("observe"); p.add_argument("--ledger", required=True)
    p.add_argument("--forecast-id", required=True); p.add_argument("--observed-at", required=True)
    p.add_argument("--source-sha256", required=True); p.add_argument("--realized", type=float)
    p.add_argument("--realized-map", help="path to a JSON object of entity returns")
    p.add_argument("--missing", metavar="REASON")
    p = sub.add_parser("plan"); p.add_argument("--ledger", required=True); p.add_argument("--strategy", required=True)
    p = sub.add_parser("paper"); p.add_argument("--ledger", required=True); p.add_argument("--strategy", required=True)
    p.add_argument("--panel", required=True); p.add_argument("--meta", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("monitor"); p.add_argument("--ledger", required=True); p.add_argument("--strategy", required=True)
    p.add_argument("--paper", required=True)
    p = sub.add_parser("score"); p.add_argument("--ledger", required=True); p.add_argument("--fixture")
    p.add_argument("--strategy"); p.add_argument("--out")
    p = sub.add_parser("feedback"); p.add_argument("--ledger", required=True); p.add_argument("--strategy", required=True)
    p.add_argument("--paper"); p.add_argument("--memory"); p.add_argument("--out")
    p = sub.add_parser("export"); p.add_argument("--ledger", required=True); p.add_argument("--strategy", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("status"); p.add_argument("--ledger", required=True)
    p = sub.add_parser("demo"); p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            return _print(demo(args.out))
        ledger = L.Ledger(args.ledger)
        if args.command == "freeze":
            value = _read_json(args.forecast)
            entry = ledger.freeze(value)
            return _print({"status": "FROZEN", "hash": entry["hash"],
                           "forecast_id": value["forecast_id"],
                           "schema": value["schema"], "authorises": []})
        if args.command == "strategy":
            value = _read_json(args.state)
            entry = ledger.freeze_strategy(value)
            return _print({"status": "FROZEN", "hash": entry["hash"],
                           "strategy_id": value["strategy_id"],
                           "strategy_state_hash": entry["record"]["strategy_state_hash"],
                           "authorises": []})
        if args.command == "observe":
            realized_map = (_read_json(args.realized_map) if args.realized_map else None)
            entry = ledger.observe(args.forecast_id, args.realized, args.observed_at,
                                   args.source_sha256, reason=args.missing,
                                   realized_map=realized_map)
            return _print({"status": entry["record"]["status"], "hash": entry["hash"],
                           "forecast_id": args.forecast_id, "authorises": []})
        rows = ledger.load()
        if args.command == "plan":
            record = _strategy(ledger, rows, args.strategy)
            design = M.plan(record["strategy"])
            return _print({**design, "strategy_state_hash": record["strategy_state_hash"]})
        if args.command == "paper":
            record = _strategy(ledger, rows, args.strategy)
            panel = C.read_panel(args.panel, args.meta)
            result, _ = P.run(record["strategy"], panel, Path(args.out),
                              expected_state_hash=record["strategy_state_hash"])
            body, _ = P.write(result, Path(args.out) / "paper.json", Path(args.out) / "paper.md")
            existing = [item for item in ledger._kind(rows, "PAPER_RUN")
                        if item["result_sha256"] == body["result_sha256"]]
            if existing:
                return _print({"status": "ALREADY_RECORDED", "result_sha256": body["result_sha256"],
                               "classification": body["classification"], "authorises": []})
            ledger.record_paper(record["strategy_state_hash"], panel["sha256"],
                                body["result_sha256"], body["period"], complete=body["complete"],
                                retrain_required_at=body["retrain_required_at"])
            return _print({"status": body["classification"], "result_sha256": body["result_sha256"],
                           "period": body["period"], "complete": body["complete"],
                           "net_return": body["metrics"]["total_net_return"],
                           "benchmark_return": body["metrics"]["total_benchmark_return"],
                           "authorises": []})
        if args.command == "monitor":
            record = _strategy(ledger, rows, args.strategy)
            paper_value = _read_json(args.paper)
            paper_sha = paper_value.get("result_sha256")
            _paper_for(ledger, rows, record["strategy_state_hash"], paper_sha)
            assessment = M.finalise(M.assess(record["strategy"], paper_value))
            entry = ledger.record_monitoring(record["strategy_state_hash"], paper_sha, assessment)
            return _print({"status": assessment["decision"], "hash": entry["hash"],
                           "looks_evaluated": assessment["looks_evaluated"],
                           "crossed_at": assessment["crossed_at"],
                           "assessment_sha256": assessment["assessment_sha256"],
                           "authorises": []})
        if args.command == "score":
            state_hash = (_strategy(ledger, rows, args.strategy)["strategy_state_hash"]
                          if args.strategy else None)
            board = _board(ledger, rows, args.fixture, state_hash)
            if args.out:
                target = Path(args.out)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((json.dumps(board, indent=2, sort_keys=True) + "\n").encode())
            return _print(board)
        if args.command == "feedback":
            record = _strategy(ledger, rows, args.strategy)
            state_hash = record["strategy_state_hash"]
            board = _board(ledger, rows, record["strategy"]["fixture"], state_hash)
            paper_value = None
            if args.paper:
                paper_value = _read_json(args.paper)
                _paper_for(ledger, rows, state_hash, paper_value.get("result_sha256"))
                C.need(paper_value.get("strategy_state_hash") == state_hash,
                       "PAPER_STRATEGY_STATE_MISMATCH")
            assessment = _latest_monitoring(ledger, rows, state_hash)
            pending = len(_pending(ledger, rows, state_hash))
            feedback = F.build(record["strategy"], board, paper_value, assessment,
                               pending=pending)
            result = {"classification": feedback["classification"],
                      "lesson": feedback["lesson"], "coverage": feedback["coverage"],
                      "armoury_entry": feedback["armoury_entry"], "authorises": []}
            if args.memory:
                from src.research.armoury_v1 import memory as A
                A.Memory(args.memory).append(feedback["armoury_entry"])
                result["armoury"] = "RECORDED"
            if args.out:
                target = Path(args.out)
                target.mkdir(parents=True, exist_ok=True)
                (target / "discrepancy.json").write_bytes(
                    (json.dumps(F.discrepancy(record["strategy"], board, paper_value,
                                              assessment, pending=pending),
                                indent=2, sort_keys=True) + "\n").encode())
                (target / "scout-lesson.json").write_bytes(
                    (json.dumps(F.scout_lesson(record["strategy"], feedback), indent=2,
                                sort_keys=True) + "\n").encode())
                (target / "jev-record.json").write_bytes(
                    (json.dumps(F.jev_record(record["strategy"], feedback, assessment,
                                             pending=pending),
                                indent=2, sort_keys=True) + "\n").encode())
            return _print(result)
        if args.command == "export":
            record = _strategy(ledger, rows, args.strategy)
            board = _board(ledger, rows, record["strategy"]["fixture"], record["strategy_state_hash"])
            spec = X.build(rows, record["strategy_state_hash"], ledger_module=L, scoreboard=board)
            value, path = X.write(spec, args.out)
            return _print({"status": "EXPORTED", "spec": str(path),
                           "spec_sha256": value["spec_sha256"],
                           "execution_permitted": value["execution_permitted"],
                           "approval": value["approval"], "authorises": []})
        return _print(ledger.status())
    except (C.BattleError, ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

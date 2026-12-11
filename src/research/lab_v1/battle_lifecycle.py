"""The prospective research lifecycle from a confirmed Lab configuration.

The chain is fixed and each step reads only what the previous step recorded:

1. build and freeze one strategy state from the campaign's confirmation;
2. freeze one declared forecast family before any forward price is valued;
3. value the frozen state on a forward price panel;
4. record one observation per forecast, after its horizon;
5. score the forecasts, apply the declared monitoring design, classify the
   result, write research memory and the Jev packet;
6. export the execution boundary, which still grants nothing.

Every step refuses a changed input instead of repairing it. A second run of the
same lifecycle cannot overwrite the state, the paper result or the export. The
one thing the lifecycle never does is choose a configuration, tune a model or
read a forward price into the strategy state.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.artifact_v1 import write_json_once
from src.research.spec import digest

from . import LabError, need
from . import battle_bridge as BRIDGE


def _read(path, what):
    path = Path(path)
    need(path.is_file(), f"{what}_MISSING")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise LabError(f"{what}_INVALID") from error


def _forward_panel(path, meta_path):
    from src.research.battle_v1 import contract as B
    return B.read_panel(path, meta_path)


def _last_price(handoff, variables, when, entity):
    """The most recent recorded price at or before ``when`` for one entity."""
    last = None
    with Path(handoff).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if (row.get(variables["entity"]) or "").strip() != entity:
                continue
            stamp = (row.get(variables["date"]) or "").strip()
            if stamp and stamp <= when:
                try:
                    value = float(row.get(variables["price"]))
                except (TypeError, ValueError):
                    continue
                need(math.isfinite(value) and value > 0, "FORWARD_PRICE")
                last = (stamp, value)
    return last


def _short(value, limit=60):
    import re
    return re.sub(r"[^A-Za-z0-9_.:-]+", "-", str(value)).strip("-")[:limit]


def _forecast_family(strategy, state_hash, as_of, horizon_end, horizon_days):
    """Two declared representations of the same frozen expectation.

    The point is the cumulative expected net return over the horizon; the
    quantile grid applies the confirmation's own daily dispersion over the same
    horizon. Both are declared before any forward price is read, and both are
    scored, so a reader sees the whole family rather than the better member.

    The freeze clock is the declared decision instant of the fixture, not the
    wall clock. A synthetic or retrospective reconstruction cannot claim that a
    commitment existed on that date; the fixture label is what keeps it out of
    live evidence, and the export repeats the label.
    """
    from src.research.battle_v1 import forecast as F
    expectation = strategy["review"]["expectation"]
    mean = float(expectation["mean_daily"]) * horizon_days
    sd = float(expectation["sd_daily"]) * math.sqrt(horizon_days)
    levels = [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95]
    base = {
        "schema": "BATTLE_FORECAST_V002", "fixture": strategy["fixture"],
        "subject": "cumulative net return of the frozen strategy",
        "subject_kind": "STRATEGY", "strategy_state_hash": state_hash,
        "frozen_at_utc": f"{as_of}T23:59:00+00:00",
        "as_of": as_of, "horizon_end": horizon_end, "horizon_days": horizon_days,
        "source_sha256": state_hash,
        "notes": ("Declared from the frozen review expectation before any forward price was "
                  "valued. Not a market claim."),
        "authorises": [],
    }
    tag = _short(strategy["strategy_id"])
    point = {**base, "forecast_id": f"BTL-{tag}-P", "family_id": f"BTF-{tag}-POINT",
             "family_kind": "PREREGISTERED", "family_size": 1,
             "representation": "STRATEGY_RETURN", "point": mean,
             "quantiles": None, "normal": None, "direction": None, "ranking": None}
    quantiles = {**base, "forecast_id": f"BTL-{tag}-Q", "family_id": f"BTF-{tag}-DIST",
                 "family_kind": "PREREGISTERED", "family_size": 1,
                 "representation": "QUANTILES", "point": None,
                 "quantiles": F.normal_quantiles(mean, sd if sd > 0 else 1e-9, levels),
                 "normal": None, "direction": None, "ranking": None}
    return [point, quantiles]


def run(campaign, *, review, paper_notional, panel, meta, out, ledger=None, memory=None,
        strategy_id=None, frozen_at=None, supersedes=None, revision_reason=None,
        source_verification=True, anchor_limitation=None):
    """Run the whole prospective chain once for one confirmed campaign."""
    from src.research.armoury_v1 import memory as ARMOURY
    from src.research.battle_v1 import contract as B
    from src.research.battle_v1 import export as X
    from src.research.battle_v1 import feedback as FEEDBACK
    from src.research.battle_v1 import forecast as F
    from src.research.battle_v1 import ledger as BL
    from src.research.battle_v1 import monitoring as MON
    from src.research.battle_v1 import paper as PAPER

    root = Path(out)
    need(not root.exists(), "LIFECYCLE_OUTPUT_EXISTS")
    root.mkdir(parents=True)

    # 1. The frozen state comes from the recorded confirmation, not from a summary
    #    number typed by an operator.
    strategy, bindings = BRIDGE.build(campaign, review=review, paper_notional=paper_notional,
                                      strategy_id=strategy_id, frozen_at=frozen_at,
                                      supersedes=supersedes, revision_reason=revision_reason,
                                      source_verification=source_verification,
                                      anchor_limitation=anchor_limitation)
    BRIDGE.verify(campaign, strategy, bindings)

    # 2. The declared forecast family. The panel supplies dates, never outcomes.
    #    It is read and checked before the state is written or frozen, so a short
    #    or retrospective panel leaves no commitment behind.
    panel_data = _forward_panel(panel, meta)
    dates = panel_data["dates"]
    horizon_days = int(strategy["horizon"]["length"])
    total = int(strategy["review"]["max_observations"])
    need(len(dates) >= max(total, horizon_days) + 1, "LIFECYCLE_PANEL_TOO_SHORT")
    need(dates[0] > strategy["as_of"], "LIFECYCLE_PANEL_NOT_FORWARD")

    BRIDGE.write(strategy, bindings, root)
    ledger_path = Path(ledger) if ledger else root / "battle.jsonl"
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    frozen = BRIDGE.freeze(ledger_path, strategy, bindings)
    ledger = BL.Ledger(ledger_path)
    rows = ledger.load()
    state_hash = frozen["strategy_state_hash"]
    horizon_end = dates[horizon_days]
    forecasts = _forecast_family(strategy, state_hash, strategy["as_of"], horizon_end,
                                 horizon_days)
    for forecast in forecasts:
        ledger.freeze(forecast)

    # 3. One forward paper account, written once.
    result, _ = PAPER.run(strategy, panel_data, root, expected_state_hash=state_hash)
    paper_body, _ = PAPER.write(result, root / "paper.json", root / "paper.md")
    ledger.record_paper(state_hash, panel_data["sha256"], paper_body["result_sha256"],
                        paper_body["period"], complete=paper_body["complete"],
                        retrain_required_at=paper_body["retrain_required_at"])

    # 4. One observation per forecast, after its horizon, with a source hash.
    window = [row["net_return"] for row in paper_body["daily"][:horizon_days]]
    realized = 1.0
    for value in window:
        realized *= 1 + value
    realized -= 1.0
    observed_at = (date.fromisoformat(horizon_end) + timedelta(days=1)).isoformat() + "T12:00:00+00:00"
    now = datetime.now(timezone.utc)
    need(datetime.fromisoformat(observed_at) <= now, "LIFECYCLE_FORWARD_WINDOW_IN_FUTURE")
    for forecast in forecasts:
        ledger.observe(forecast["forecast_id"], realized, observed_at, panel_data["sha256"])
    rows = ledger.load()
    pairs = BL.Ledger.pairs(rows)
    board = F.scoreboard(pairs, fixture=strategy["fixture"], strategy_state_hash=state_hash)

    # 5. Monitoring, memory and the Jev packet.
    assessment = MON.finalise(MON.assess(strategy, paper_body))
    ledger.record_monitoring(state_hash, paper_body["result_sha256"], assessment)
    pending = len([forecast for forecast in BL.Ledger.forecasts(rows)
                   if forecast.get("strategy_state_hash") == state_hash
                   and forecast["forecast_id"] not in {pair["forecast"]["forecast_id"]
                                                       for pair in pairs}])
    feedback = FEEDBACK.build(strategy, board, paper_body, assessment, pending=pending)
    packet = FEEDBACK.discrepancy(strategy, board, paper_body, assessment, pending=pending)
    jev = FEEDBACK.jev_record(strategy, feedback, assessment, pending=pending,
                              confirmation_status=bindings["checks"]["confirmation_status"])
    lesson = FEEDBACK.scout_lesson(strategy, feedback)
    write_json_once(root / "scoreboard.json", board)
    write_json_once(root / "monitoring.json", assessment)
    write_json_once(root / "feedback.json", feedback)
    write_json_once(root / "discrepancy.json", packet)
    write_json_once(root / "jev-record.json", jev)
    write_json_once(root / "scout-lesson.json", lesson)
    if memory:
        ARMOURY.Memory(memory).append(feedback["armoury_entry"])

    # 6. The boundary document. It grants nothing.
    spec = X.build(ledger.load(), state_hash, ledger_module=BL, scoreboard=board)
    value, spec_path = X.write(spec, root / "execution-spec.json")
    summary = {
        "schema": "BATTLE_LIFECYCLE_V001",
        "status": "LIFECYCLE_COMPLETE",
        "strategy_id": strategy["strategy_id"],
        "strategy_state_hash": state_hash,
        "campaign_id": bindings["campaign"]["id"],
        "configuration_id": bindings["campaign"]["configuration_id"],
        "fixture": strategy["fixture"],
        "evidential_status": bindings["checks"]["evidential_status"],
        "as_of": strategy["as_of"],
        "forecasts": [forecast["forecast_id"] for forecast in forecasts],
        "families": [forecast["family_id"] for forecast in forecasts],
        "horizon": {"days": horizon_days, "end": horizon_end},
        "observed_at_utc": observed_at,
        "realized_strategy_return": realized,
        "paper": {"result_sha256": paper_body["result_sha256"],
                  "classification": paper_body["classification"],
                  "total_net_return": paper_body["metrics"]["total_net_return"],
                  "benchmark_return": paper_body["metrics"]["total_benchmark_return"],
                  "complete": paper_body["complete"]},
        "scoreboard": {"groups": len(board["groups"]), "missing": len(board["missing"]),
                       "families": board["families"], "scoreboard_sha256": digest(board)},
        "monitoring": {"decision": assessment["decision"],
                       "crossed_at": assessment["crossed_at"],
                       "realised_sd_daily": assessment["realised_sd"],
                       "declared_sd_daily": strategy["review"]["expectation"]["sd_daily"]},
        "feedback": {"classification": feedback["classification"],
                     "lesson": feedback["lesson"], "coverage": feedback["coverage"]},
        "jev_record_sha256": digest(jev),
        "execution": {"spec": str(spec_path), "execution_permitted": value["execution_permitted"],
                      "approval": value["approval"]},
        "bindings": {"strategy_state_hash": bindings["strategy_state_hash"],
                     "confirmation_sha256": bindings["campaign"]["confirmation_sha256"],
                     "handoff_sha256": [item["sha256"] for item in bindings["artifacts"]
                                        if item["role"] == "TEMPER_HANDOFF"][0]},
        "authorises": [],
    }
    write_json_once(root / "lifecycle.json", summary)
    return summary


def forward_panel(campaign, out, *, days=32, seed=20261210):
    """Build one deterministic synthetic forward panel after the confirmation.

    Prices continue from the last handoff close. Held long names fall and held
    short names rise, so the demonstration shows a deterioration rather than a
    favourable path. The panel is labelled synthetic and no market claim follows.
    """
    root = Path(out)
    root.mkdir(parents=True, exist_ok=True)
    confirmation = _read(Path(campaign) / "confirmation.json", "CONFIRMATION")
    experiment = confirmation["experiment_id"]
    experiment_dir = Path(campaign) / "confirmation" / experiment / "temper"
    spec = _read(experiment_dir / "spec.json", "TEMPER_SPEC")
    need((spec.get("dataset") or {}).get("sha256") == confirmation["handoff_sha256"],
         "FORWARD_HANDOFF_MISMATCH")
    handoff = Path((spec.get("dataset") or {}).get("path") or (experiment_dir / "handoff.csv"))
    if not handoff.is_file():
        handoff = experiment_dir / "handoff.csv"
    need(handoff.is_file(), "FORWARD_HANDOFF_MISSING")
    need(hashlib.sha256(handoff.read_bytes()).hexdigest() == confirmation["handoff_sha256"],
         "FORWARD_HANDOFF_CHANGED")
    variables = spec["variables"]
    result = _read(experiment_dir / "result.json", "TEMPER_RESULT")
    last = result["analysis"]["holdings"][-1]
    as_of = last["date"]
    weights = {name: float(value) for name, value in last["weights"].items()}
    with handoff.open("r", encoding="utf-8-sig", newline="") as handle:
        entities = sorted({(row.get(variables["entity"]) or "").strip()
                           for row in csv.DictReader(handle)})
    entities = [name for name in entities if name]
    need(len(entities) >= 2, "FORWARD_ENTITIES")
    prices = {}
    for entity in entities:
        found = _last_price(handoff, variables, as_of, entity)
        need(found, f"FORWARD_PRICE:{entity}")
        prices[entity] = found[1]
    import random
    generator = random.Random(seed)
    dates, when = [], date.fromisoformat(as_of)
    while len(dates) < days + 1:
        when += timedelta(days=1)
        if when.weekday() < 5:
            dates.append(when.isoformat())
    rows = ["date,entity,price"]
    for index, stamp in enumerate(dates):
        for entity in entities:
            if index > 0:
                drift = -0.004 if weights.get(entity, 0.0) > 0 else (
                    0.004 if weights.get(entity, 0.0) < 0 else 0.0)
                prices[entity] = max(prices[entity] * (1 + drift
                                                      + generator.gauss(0, 0.003)), 1e-6)
            rows.append(f"{stamp},{entity},{prices[entity]:.10f}")
    raw = ("\n".join(rows) + "\n").encode()
    panel_path = root / "panel.csv"
    panel_path.write_bytes(raw)
    meta = {"schema": "BATTLE_PAPER_PANEL_V001", "fixture": confirmation["fixture"],
            "instrument": f"Synthetic forward continuation of {confirmation['campaign_id']}",
            "source": {"name": "battle_demo generator; deterministic synthetic fixture",
                       "sha256": hashlib.sha256(raw).hexdigest()},
            "columns": {"date": "date", "entity": "entity", "price": "price", "adv": None},
            "corporate_actions": "ADJUSTED_CLOSE", "frequency": "DAILY",
            "known_defects": ["Synthetic continuation. No market claim."], "authorises": []}
    meta_path = root / "meta.json"
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return panel_path, meta_path, dates, as_of

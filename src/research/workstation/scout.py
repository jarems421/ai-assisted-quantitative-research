"""Offline Scout adapter. The only inputs to execution are reviewed Lab fixtures."""
from __future__ import annotations

import csv
from secrets import randbits

from src.research.artifact_v1 import read_json, write_json_once
from src.research.intelligence_v1 import operational as op
from src.research.intelligence_v1 import provider_registry_v2 as registry
from src.research.intelligence_v1 import comparison
from src.research.intelligence_v1.provider_budget_v2 import SpendLedger
from src.research.lab_v1 import consumer, init
from src.research.temper_v1 import contract as temper
from src.research.spec import digest

from . import need

SOURCE = "Lab synthetic selection panel"
MODEL = "claude-opus-5-5"  # Registry fixture shape only. No live transport.
ROLES = ("GENERATION", "MEASUREMENT", "CRITIC", "REFINEMENT")
FOCUS = {"proxy": "x1_b", "weak": "x1_weak"}
IDEAS = (
    ("Signal transmission", "x1", "A simulated shock feeds into next-day returns."),
    ("Noisy observation", "x1_b", "Measurement noise dilutes the simulated signal."),
    ("Weak transmission", "x1_weak", "A nearly independent proxy captures residual exposure."),
    ("Demand surprise", "orders", "Backlogs precede production growth."),
    ("Funding pressure", "spread", "Expensive credit delays investment."),
    ("Supply disruption", "delivery", "Inventory shortages constrain sales."),
)


def responses(focus):
    """Deterministic mock replies. Intentionally include an amendable criticism."""
    need(isinstance(focus, str) and focus in FOCUS, "SCOUT_FOCUS")
    ideas = [{"title": title, "predictor": field, "outcome": "target",
              "mechanism": mechanism, "why_unusual": "Synthetic contrast: " + title}
             for title, field, mechanism in IDEAS]
    cards, rejected = [], []
    for idea in ideas:
        field = idea["predictor"]
        if field not in ("x1", FOCUS[focus]):
            rejected.append({"id": field, "reason": "Outside the declared fixture comparison"})
            continue
        cards.append({**idea, "units": "synthetic score", "source_route": SOURCE,
                      "uncertainty": "Synthetic fixture only.",
                      "falsifier": "Weak association." if field == "x1" else "Nonpositive coefficient.",
                      "measurement": {"source": SOURCE, "field": field,
                                      "join_key": "entity,date", "population": "40 synthetic entities",
                                      "window": "2021-01-04 to 2021-06-20", "expected_n": 6720,
                                      "cheapest_weakening_check": "Compare against independent noise.",
                                      "analyst_hours": 1}})
    finding = {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
               "quote": "Weak association.", "problem": "The sign is unspecified.",
               "proposed_change": "Specify the coefficient sign."}
    revised = [{**cards[0], "falsifier": "Nonpositive coefficient.",
                "responses": [{"finding_id": "F01", "disposition": "CHANGED",
                               "justification": "Specified the coefficient sign."}]},
               {**cards[1], "responses": []}]
    return [{"ideas": ideas}, {"cards": cards, "rejected": rejected},
            {"findings": [finding]}, {"findings": []}, {"findings": []}, {"cards": revised}]


def fixture_provider(root, objective, replies, limit):
    route = {"adapter": "TEST_FIXTURE", "model_id": MODEL, "reasoning": "medium",
             "max_output_tokens": 3000, "response_json": True}
    ident = objective["objective_id"]
    ledger = SpendLedger(root / "spend.jsonl", programme_id=ident)
    routing = registry.routing({
        "schema": registry.ROUTING_SCHEMA, "owner": objective["owner"], "programme_id": ident,
        "fixture": True, "routes": {role: dict(route) for role in ROLES},
        "ledger_path": str(ledger.path.resolve()), "credential_envs": {},
        "ceilings": {"max_calls": limit, "max_tokens": 100000, "max_usd": "1.00",
                     "max_retries": 0, "timeout_s": 5}})
    transport = registry.FixtureTransport([{"model_id": MODEL, "json": reply} for reply in replies])
    return registry.ProviderSet(routing, transport=transport, ledger=ledger)


def rehearse(root, objective, focus, limit, *, prior=None, index=None):
    need(type(limit) is int and limit in (6, 10), "SCOUT_CALL_LIMIT")
    replies = responses(focus)
    session = op.objective(
        objective["question"], campaign={"campaign_id": objective["objective_id"],
                                         "family": "synthetic",
                                         "budget": {"max_experiments": 2, "max_stage_runs": 32}},
        catalogue=[{"source": SOURCE, "fields": ["entity", "date", "target", "x1", *FOCUS.values(),
                                                "noise", "signal_rev", "price"],
                    "access": "ACCESSIBLE", "note": "Synthetic fixture only."}],
        tags=["synthetic"], knowledge_cutoff="2021-06-20")
    provider = fixture_provider(root, objective, replies, limit)
    try:
        lane = "FORGE_M" if index is not None else "FORGE_MEASURE"
        result = op.run(session, lane, provider, root / "generation", index=index)
    finally:
        provider.audit(root / "audit.json")
    batch = read_json(root / "generation/batch/batch.json")
    revised = read_json(result["refinement"]["path"])
    cards = [row["card"] for row in revised["cards"]]
    # Preserve refusals. Only the absent-spec deferral can be resolved by compilation.
    deferred = result["handoff"]["deferred"]
    need(len(deferred) == len(cards) and all(row["reason"] == "DEFERRED_NO_FROZEN_SPECS"
                                             for row in deferred), "SCOUT_CARD_BLOCKED")
    need([card["predictor"] for card in cards] == ["x1", FOCUS[focus]], "SCOUT_FEATURE_DRIFT")
    for card in cards:
        measure = card["measurement"]
        need(measure["source"] == SOURCE and measure["field"] == card["predictor"]
             and measure["join_key"] == "entity,date" and card["outcome"] == "target",
             "SCOUT_MEASUREMENT_DRIFT")
    evaluation = None
    if limit == 10:
        evaluation = blind_trial(root, objective, session, replies, limit)
    receipt = SpendLedger(root / "spend.jsonl", programme_id=objective["objective_id"]).verify()
    totals = receipt["totals"]
    need(totals["attempts"] == totals["settlements"] == totals["reservations"] == limit
         and not totals["failed_attempts"], "SCOUT_BUDGET_MISMATCH")
    return {"receipt": receipt, "lane": lane, "memory": result["memory"], "prior": prior,
            "comparison": evaluation, "focus": focus, "objective_sha256": session["objective_sha256"],
            "question": objective["question"], "owner": objective["owner"],
            "objective_id": objective["objective_id"], "batch_id": result["batch_id"],
            "session_sha256": result["session_sha256"], "cards": cards,
            "ideas": batch["ideas"], "rejected": batch["rejected"],
            "findings": result["critique"]["findings"], "responses": revised["cards"][0]["responses"],
            "calls": [record["role"] for record in provider.records], "limit": limit,
            "provider": {"adapter": "TEST_FIXTURE", "model_id": MODEL, "model_returned": MODEL,
                         "reasoning": "medium", "prompt_sha256": provider.records[1]["prompt_sha256"]},
            "fixture": "SYNTHETIC", "authorises": []}


def blind_trial(root, objective, session, replies, limit):
    """Exercise paired blinding with distinct synthetic examples, without scoring."""
    other = next(field for field in FOCUS.values() if field != replies[1]["cards"][1]["predictor"])
    providers = {}
    for arm in ("DIRECT_LLM", "FORGE_CONTROL", "FORGE_MEASURE"):
        payload = replies[:2]
        if arm != "FORGE_MEASURE":
            variants = {
                "DIRECT_LLM": [("Noise placebo", "noise", "Independent noise should be uninformative."),
                               ("Inverted signal", "signal_rev", "Reversing the shock reverses the sign.")],
                "FORGE_CONTROL": [("Price level", "price", "Past shocks accumulate in simulated prices."),
                                  ("Alternative proxy", other, "An alternative mix retains part of the shock.")],
            }
            cards = []
            for base, (title, field, mechanism) in zip(replies[1]["cards"], variants[arm], strict=True):
                cards.append({**base, "title": title, "predictor": field, "mechanism": mechanism,
                              "measurement": {**base["measurement"], "field": field}})
            payload = [{"cards": cards}]
        providers[arm] = fixture_provider(root, objective, payload, limit)
    run = comparison.run_generation(session, providers, root / "comparison",
                                    arms=list(providers))
    for arm, provider in providers.items():
        provider.audit(root / (arm + ".json"))
    write_json_once(root / "comparison.json", run)
    need(not run["failures"] and len(run["items"]) == 6, "SCOUT_COMPARISON_INCOMPLETE")
    sealed = comparison.seal(run, seed=randbits(48))
    write_json_once(root / "blind.json", sealed["sheet"])
    write_json_once(root / "key.json", sealed["key"])
    return {"items": sealed["items"], "arms": run["by_arm"],
            "sheet_sha256": digest(sealed["sheet"]), "score": comparison.score(run)["status"]}


def measurement(card, panel_hash):
    field = card["predictor"]
    return {
        "predictor": {"name": field, "definition": card["mechanism"],
                      "unit": card["units"], "source_fields": [field],
                      "decision_clock": "AVAILABILITY"},
        "outcome": {"name": "target", "definition": "Synthetic next-day return",
                    "horizon_periods": 1, "realisation_clock": "TARGET_REALISATION"},
        "population": {"description": "40 synthetic entities", "universe_rule": "All fixture rows",
                       "survivorship_treatment": "Fixed simulated panel"},
        "join": {"keys": ["entity", "date"], "max_lag_periods": 0},
        "sample": {"expected_n": card["measurement"]["expected_n"],
                   "history_start": "2021-01-04", "min_periods": 36},
        "falsifier": {"stage": "CRUCIBLE", "metric": "coefficient",
                      "comparator": "<=", "threshold": 0.0},
        "mde": {"metric": "rank_ic", "value": 0.01, "basis": "Predeclared synthetic demo threshold"},
        "competing_explanations": ["Both predictors share one simulated latent factor."],
        "cheapest_weakening": card["measurement"]["cheapest_weakening_check"],
        "source_bindings": [{"source_id": SOURCE, "state": "DECLARED_ACCESSIBLE",
                             "evidence_sha256": panel_hash, "fields": [field]}],
    }


def compile_review(root, objective, build_id, review):
    """Use the Lab generator for its panel and folds, never its prebuilt experiments."""
    from src.research.lab_v1 import __main__ as demo

    fixture = root / "fixture"
    demo.demo(fixture, execute=False)
    template = read_json(fixture / "campaign.json")
    folds = read_json(fixture / "specs/whetstone_a.json")["validation"]["folds"]
    dataset = {**template["dataset"], "manifest": "fixture/selection/manifest.json"}
    with (fixture / "selection/panel.csv").open(encoding="utf-8-sig", newline="") as stream:
        data = csv.DictReader(stream)
        fields = set(data.fieldnames or [])
        need({"date", "entity", "target", "available_at", "target_realised_at"} <= fields,
             "SCOUT_PANEL_FIELDS")
        keys = [(row["entity"], row["date"]) for row in data]
    need(len(set(keys)) == len(keys) == 6720, "SCOUT_PANEL_KEYS")
    proposed = [idea["predictor"] for idea in review["ideas"]]
    selected = [card["predictor"] for card in review["cards"]]
    need(len(set(proposed)) == len(proposed)
         and sorted(proposed) == sorted(selected + [row["id"] for row in review["rejected"]]),
         "SCOUT_IDEA_ACCOUNTING")
    need(selected == ["x1", FOCUS[review["focus"]]], "SCOUT_FEATURE_DRIFT")
    experiments = []
    for i, card in enumerate(review["cards"], 1):
        field = card["predictor"]
        need(field in fields and field in ("x1", FOCUS[review["focus"]]), "SCOUT_FIELD_MISSING")
        experiments.append({"id": f"EXP-{i}", "hypothesis_id": "H-" + digest(card)[:12],
                            "family": "SYNTHETIC", "comparison_family": "EW-Q20",
                            "features": [field], "predictor": field, "signal": field,
                            "statement": f"The coefficient on {field} is positive.",
                            "direction": "POSITIVE", "falsifier": card["falsifier"],
                            "outcome": "target", "review_tier": "STANDARD"})
    plan = {"schema": "LAB_INIT_PLAN_V001", "campaign_id": build_id,
            "programme": {"root": "programme", "programme_id": objective["objective_id"]},
            "fixture": "SYNTHETIC", "dataset": dataset, "question": objective["question"],
            "folds": folds, "experiments": experiments,
            "rules": {"max_stage_runs": 32, "confirmation": {
                "enabled": True, "manifest": "fixture/confirmation/manifest.json"}}}
    write_json_once(root / "init.json", plan)
    init.build(root / "init.json", root)
    (root / "campaign.json").rename(root / "scaffold.json")
    scaffold = read_json(root / "scaffold.json")
    # init targets vendor-style delisting_return/distribution columns. Bind the
    # demo's declared total-return mapping in a new spec before hashing the card.
    template_vars = read_json(fixture / "specs/temper_a.json")["variables"]
    bound = []
    for row, card in zip(scaffold["experiments"], review["cards"], strict=True):
        spec = read_json(root / row["specs"]["temper"])
        spec["variables"] = {**template_vars, "signal": card["predictor"]}
        need(set(spec["variables"].values()) <= fields, "SCOUT_RETURN_FIELDS")
        temper.validate_spec(spec)
        row["specs"]["temper"] = f"specs/scout_temper_{row['id']}.json"
        write_json_once(root / row["specs"]["temper"], spec)
        specs = {stage: {"path": path, "sha256": digest(read_json(root / path))}
                 for stage, path in row["specs"].items()}
        claim = {**row, "specs": specs, "hypothesis": card["title"],
                 "claim_sha256": digest({"review": digest(review), "card": card}),
                 "mechanism": {"actor": "Synthetic entities", "friction": card["mechanism"],
                               "information_channel": card["predictor"],
                               "transmission": "Lagged simulation", "sign": "POSITIVE",
                               "horizon": "One day"},
                 "measurement_plan": measurement(card, dataset["sha256"])}
        bound.append({**claim, "card_sha256": digest(claim)})
    handoff = op.handoff_v2(objective_sha256=review["objective_sha256"],
                            lane=review["lane"], batch_id=review["batch_id"],
                            provider=review["provider"], cards=bound,
                            dropped=review["rejected"], entered=len(review["ideas"]))
    path = root / "handoff.json"
    write_json_once(root / "review.json", review)
    write_json_once(path, handoff)
    consumer.build(path, root, campaign_id=build_id, question=plan["question"],
                   dataset=dataset, specs={c["id"]: c["specs"] for c in bound},
                   rules=scaffold["rules"], programme_id=objective["objective_id"],
                   programme_root="programme", fixture="SYNTHETIC")

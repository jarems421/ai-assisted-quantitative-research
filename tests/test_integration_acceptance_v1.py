"""WP-24: one integrated acceptance chain on synthetic fixtures.

The chain is the real implementation at every boundary:

* a point-in-time V003 panel with a declared delisting and a restated period;
* the owner scaffold generates the three stage specs from a declared plan;
* a V002 Scout handoff binds each card, claim, measurement plan and spec hash;
* the consumer writes a programme-bound LAB_CAMPAIGN_V003;
* the campaign runs the real Crucible, Whetstone and Temper engines;
* campaign.status re-derives the summary and reports VERIFIED;
* Jev reads the recorded stage result through the V002 fixture provider;
* the campaign writes typed memory, and a second generation sees the first
  mechanism in its own recorded prompt.

No network, credential, live provider or market data is used.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.artifact_v1 import write_json_once
from src.research.intelligence_v1 import jev as J
from src.research.intelligence_v1 import knowledge as K
from src.research.intelligence_v1 import operational as O
from src.research.intelligence_v1 import provider_registry_v2 as P
from src.research.intelligence_v1.provider_budget_v2 import SpendLedger
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import consumer as CONS
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import init as I
from src.research.lab_v1 import memory as M
from src.research.lab_v1 import pit
from src.research.lab_v1 import programme as PR
from src.research.spec import digest

ENTITIES = ("A", "B", "C", "D", "E", "F")
SIGNAL = {entity: index + 1 for index, entity in enumerate(ENTITIES)}
HEADER = "date,entity,sec_id,price,available_at,ingested_at"
MODEL = "claude-opus-5-5"
PROGRAMME = "PRG-ACCEPTANCE"
MECHANISM = "supplier switching cost delays inventory pass-through"


def days(count=60):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def prices(dates):
    """Six monotone signals and monotone returns; A delists after index 12."""
    lines = [HEADER]
    for entity in ENTITIES:
        step = 1.0 + 0.0012 * (SIGNAL[entity] - 3.5)
        price = 100.0
        for index, when in enumerate(dates):
            lines.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
            # A deterministic wiggle keeps the rank IC from being exactly 1.0,
            # so the dependence-aware t statistic is defined and positive.
            noise = 0.0015 * math.sin((index + 1) * 0.9 + SIGNAL[entity])
            price *= step + noise
    return "\n".join(lines) + "\n"


def master(dates):
    lines = ["entity,sec_id,symbol,valid_from,valid_to"]
    for entity in ENTITIES:
        lines.append(f"{entity},S{entity},{entity},{dates[0]},OPEN")
    return "\n".join(lines) + "\n"


def fundamentals():
    """Signal rises across entities. A restates an OLDER period later."""
    lines = ["entity,period_end,published_at,vintage,value"]
    for entity in ENTITIES:
        lines.append(f"{entity},2020-09-30,2020-11-14,ORIGINAL,0.500000")
        lines.append(f"{entity},2020-12-31,2020-12-31,ORIGINAL,{SIGNAL[entity]:.6f}")
    lines.append("A,2020-09-30,2021-01-10,RESTATED,9.000000")
    return "\n".join(lines) + "\n"


def build_panel(root):
    dates = days()
    folder = root / "panel"
    folder.mkdir(parents=True)
    inputs = {
        "prices": prices(dates),
        "security_master": master(dates),
        "fundamentals": fundamentals(),
        "distributions": "entity,ex_date,distribution\n",
        "delistings": f"entity,delist_date,delisting_return\nA,{dates[-1]},-0.050000\n",
    }
    for name, text in inputs.items():
        (folder / f"{name}.csv").write_text(text, encoding="utf-8")
    limits = {"minimum_entities": 2, "minimum_history_days": 5,
              "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
              "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0,
              "adjust_prices": True, "decision_clock": "INGESTED_AT",
              "delisting": "REQUIRE_RETURN", "feature_lag_days": 1,
              "target_horizon_rows": 1}
    spec = {
        "schema": pit.SPEC_SCHEMA_V002, "dataset_id": "ACC-PANEL", "version": "001",
        "fixture": "SYNTHETIC",
        "source": {"kind": "SYNTHETIC_FIXTURE", "name": "acceptance fixture",
                   "licence": "SYNTHETIC_FIXTURE_ONLY", "received_at": "2026-12-11"},
        "columns": {"date": "date", "entity": "entity", "sec_id": "sec_id",
                    "price": "price", "available_at": "available_at"},
        "universe": {"description": "six synthetic entities",
                     "survivorship": "POINT_IN_TIME"},
        "inputs": {name: f"{name}.csv" for name in inputs},
        "policy": limits, "known_defects": [],
        "provenance": {"fixture_class": "SYNTHETIC", "licence_ref": None,
                       "custody_sha256": None, "vendor": None,
                       "extract_sha256": None, "terms_sha256": None},
        "return_basis": "TOTAL_RETURN",
    }
    write_json_once(folder / "spec.json", spec)
    manifest, manifest_path = pit.build(folder / "spec.json", folder / "dataset")
    return manifest, manifest_path, dates


def scaffold(root, manifest_path, dates):
    base = root / "scaffold"
    base.mkdir()
    (base / "out").mkdir()
    PR.create(base / "out" / "programme", programme_id="PRG-SCAFFOLD", owner="owner",
              question="Scaffold the acceptance campaign.", claim_grade="EXPLORATORY")
    plan = {
        "schema": I.PLAN_SCHEMA, "campaign_id": "ACC-SCAFFOLD",
        "question": "Does supplier switching cost predict inventory returns?",
        "fixture": "SYNTHETIC",
        "dataset": {"manifest": Path(os.path.relpath(manifest_path, base)).as_posix(),
                    "sha256": json.loads(manifest_path.read_text())["sha256"]},
        "programme": {"root": "programme", "programme_id": "PRG-SCAFFOLD"},
        "selection": {"policy": "FIXED"},
        "folds": [
            {"train_start": dates[0], "train_end": dates[4],
             "test_start": dates[5], "test_end": dates[29]},
            {"train_start": dates[0], "train_end": dates[29],
             "test_start": dates[30], "test_end": dates[54]},
        ],
        "experiments": [
            {"id": "ACC-001", "hypothesis_id": "HYP-ACC-1", "family": "TREND",
             "comparison_family": "EW-Q20", "features": ["signal"], "predictor": "signal",
             "signal": "signal", "review_tier": "STANDARD", "tags": [],
             "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
             "baseline": "TRAIN_MEAN", "min_train_rows": 10, "min_test_rows": 2,
             "min_observations": 10, "min_entities": 2, "min_dates": 2},
            {"id": "ACC-002", "hypothesis_id": "HYP-ACC-2", "family": "TREND",
             "comparison_family": "EW-Q20", "features": ["signal"], "predictor": "signal",
             "signal": "signal", "review_tier": "STANDARD", "tags": [],
             "model": {"primary": "OLS", "params": {}},
             "baseline": "LINEAR", "min_train_rows": 10, "min_test_rows": 2,
             "min_observations": 10, "min_entities": 2, "min_dates": 2},
        ],
        "rules": {"max_stage_runs": 40, "cost_multipliers": [1.0],
                  "maximum_pbo": 0.5, "max_signal_age_days": 5},
    }
    plan_path = base / "plan.json"
    write_json_once(plan_path, plan)
    built = I.build(plan_path, base / "out")
    return built, base / "out" / "specs"


def plan_v2():
    return {
        "predictor": {"name": "supplier switching score",
                      "definition": "Declared synthetic switching score.",
                      "unit": "score", "source_fields": ["signal"],
                      "decision_clock": "AVAILABILITY"},
        "outcome": {"name": "next period return",
                    "definition": "Adjusted close-to-close return.",
                    "horizon_periods": 1, "realisation_clock": "TARGET_REALISATION"},
        "population": {"description": "three synthetic entities",
                       "universe_rule": "all listed entities",
                       "survivorship_treatment": "point in time, delisting retained"},
        "join": {"keys": ["entity", "date"], "max_lag_periods": 0},
        "sample": {"expected_n": 40, "history_start": "2021-01-04", "min_periods": 10},
        "falsifier": {"stage": "TEMPER", "metric": "net_sharpe", "comparator": ">",
                      "threshold": 0.0},
        "mde": {"metric": "rank_ic", "value": 0.01, "basis": "declared before the run"},
        "competing_explanations": ["The association is a size effect."],
        "cheapest_weakening": "Shuffle the signal within each date.",
        "source_bindings": [{"source_id": "synthetic acceptance panel",
                             "state": "DECLARED_ACCESSIBLE",
                             "evidence_sha256": "e" * 64, "fields": ["signal"]}],
    }


def cards(specs):
    out = []
    for index, experiment_id in enumerate(("ACC-001", "ACC-002")):
        values = {}
        for stage in ("crucible", "whetstone", "temper"):
            path = specs / f"{stage}_{experiment_id}.json"
            values[stage] = {"path": str(path),
                             "sha256": digest(json.loads(path.read_text(encoding="utf-8")))}
        body = {
            "id": experiment_id, "hypothesis_id": f"HYP-ACC-{index + 1}",
            "hypothesis": f"{MECHANISM} ({experiment_id})",
            "claim_sha256": "d" * 64, "mechanism": {
                "actor": "suppliers", "friction": "switching cost",
                "information_channel": "purchase orders",
                "transmission": "inventory build", "sign": "POSITIVE",
                "horizon": "1 period"},
            "measurement_plan": plan_v2(), "family": "TREND",
            "comparison_family": "EW-Q20", "review_tier": "EXPLORATORY_PANEL",
            "tags": [], "specs": values,
        }
        body["card_sha256"] = digest(body)
        out.append(body)
    return out


def provider_record():
    return {"adapter": "TEST_FIXTURE", "model_id": MODEL, "model_returned": MODEL,
            "reasoning": "medium", "prompt_sha256": "f" * 64}


def generation_provider(replies):
    return O.FixtureProvider(replies, declared_id="FIXTURE-ACCEPTANCE")


def scout_replies(card_values):
    return [
        {"match": "Stage 1:", "reply": {"ideas": [
            {"title": f"idea {index}", "mechanism": "m", "predictor": "p",
             "outcome": "o", "why_unusual": "w"} for index in range(6)]}},
        {"match": "Stage 2:", "reply": {"cards": card_values, "rejected": []}},
        {"match": "scientific critic", "reply": {"findings": []}},
        {"match": "economic critic", "reply": {"findings": []}},
        {"match": "adversarial critic", "reply": {"findings": []}},
    ]


def old_card(title, predictor):
    return {"title": title, "mechanism": "Supplier switching cost delays inventory pass-through.",
            "predictor": predictor, "outcome": "next-day return", "units": "return",
            "falsifier": "The coefficient is zero or negative.",
            "source_route": "Synthetic panel.", "uncertainty": "Synthetic fixture.",
            "measurement": {"source": "synthetic panel", "field": "signal",
                            "join_key": "entity", "population": "synthetic entities",
                            "window": "2021", "expected_n": 40,
                            "cheapest_weakening_check": "Shuffle within each date.",
                            "analyst_hours": 1}}


def jev_providers(home, request):
    routing = P.routing({
        "schema": P.ROUTING_SCHEMA, "owner": "test-owner", "programme_id": PROGRAMME,
        "fixture": True,
        "routes": {"JEV_INTERPRETATION": {
            "adapter": "TEST_FIXTURE", "model_id": MODEL, "reasoning": "medium",
            "max_output_tokens": 1000, "response_json": True,
            "schema": J.RESPONSE_OUTPUT_SCHEMA, "schema_name": "jev_advisory_v2"}},
        "ceilings": {"max_calls": 4, "max_tokens": 10_000, "max_usd": "1.00",
                     "max_retries": 0, "timeout_s": 5},
        "credential_envs": {},
    })
    ledger = SpendLedger(home / "spend.jsonl", programme_id=PROGRAMME)
    reply = {"interpretation": "The recorded result is consistent with a weak association.",
             "competing_explanations": ["The fixture has three entities only."],
             "evidence_refs": [request["evidence_refs"][0]], "confidence": "LOW",
             "limitations": ["Synthetic data only."],
             "suggested_follow_ups": ["Repeat on a licensed panel."],
             "advisory_only": True, "payload_sha256": request["payload_sha256"]}
    transport = P.FixtureTransport([{"model_id": MODEL, "json": reply,
                                     "usage": {"input_tokens": 40, "output_tokens": 30}}])
    return P.ProviderSet(routing, transport=transport, ledger=ledger)


class IntegrationAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_the_full_chain_is_verified_advisory_and_remembered(self):
        manifest, manifest_path, dates = build_panel(self.root)
        self.assertEqual(manifest["quality_status"], "PASS")
        # The slice ends one date before the delisting row. Its last target was
        # computed from the parent and includes the terminal return, so every
        # row the V001 engines read carries a realised target.
        _child, slice_path = D.slice_panel(manifest_path, dates[0], dates[-2],
                                           self.root / "slice")
        slice_manifest = json.loads(slice_path.read_text(encoding="utf-8"))
        panel = (manifest_path.parent / "panel.csv").read_text(encoding="utf-8")
        # A's restated OLDER period did not override the newer period.
        late = [row.split(",") for row in panel.splitlines()
                if row.startswith(f"{dates[6]},A,")]
        header = panel.splitlines()[0].split(",")
        self.assertEqual(float(late[0][header.index("signal")]), 1.0)
        # The delisting return is part of A's final return.
        final = [row.split(",") for row in panel.splitlines()
                 if row.startswith(f"{dates[-1]},A,")][0]
        self.assertEqual(float(final[header.index("delisting_return")]), -0.05)

        _built, specs = scaffold(self.root, slice_path, dates)
        whetstone_spec = json.loads((specs / "whetstone_ACC-001.json").read_text(encoding="utf-8"))
        temper_spec = json.loads((specs / "temper_ACC-001.json").read_text(encoding="utf-8"))
        self.assertEqual(whetstone_spec["schema"], "WHETSTONE_EVALUATION_SPEC_V002")
        self.assertEqual(whetstone_spec["metrics"]["ic_inference"]["method"], "EWC")
        self.assertEqual(temper_spec["return_basis"], "TOTAL_RETURN")
        self.assertEqual(temper_spec["variables"]["terminal_return"], "delisting_return")
        self.assertEqual(temper_spec["execution"]["signal_lag_dates"], 1)
        handoff = O.handoff_v2(
            objective_sha256="c" * 64, lane="FORGE_MEASURE", batch_id="ACC-B1",
            provider=provider_record(), cards=cards(specs), entered=2)
        handoff_path = self.root / "scout" / "handoff.json"
        handoff_path.parent.mkdir()
        write_json_once(handoff_path, handoff)

        out = self.root / "campaign"
        PR.create(out / "programme", programme_id=PROGRAMME, owner="owner",
                  question="Does supplier switching cost predict inventory returns?",
                  claim_grade="EXPLORATORY")
        (out / "memory").mkdir(parents=True)
        built = CONS.build(
            handoff_path, out, campaign_id="ACC-001",
            question="Does supplier switching cost predict inventory returns?",
            dataset={"manifest": str(slice_path), "sha256": slice_manifest["sha256"]},
            specs={card["id"]: {stage: card["specs"][stage]["path"]
                                for stage in ("crucible", "whetstone", "temper")}
                   for card in handoff["cards"]},
            rules={"max_experiments": 2, "max_stage_runs": 40, "maximum_pbo": 0.5,
                   "cost_multipliers": [1.0], "max_signal_age_days": 5},
            programme_id=PROGRAMME, programme_root="programme", memory_root="memory")
        self.assertEqual(built["campaign_status"], "READY", built)
        summary = C.run(out / "campaign.json", out / "run", "SYNTHETIC_FIXTURE",
                        built["plan_sha256"])
        self.assertEqual(summary["status"], "COMPLETE",
                         json.dumps(summary.get("experiments"), default=str)[:4000])
        self.assertEqual(len(summary["experiments"]), 2)
        for experiment in summary["experiments"]:
            self.assertNotIn("SKIPPED", json.dumps(experiment))
            for stage in ("crucible", "whetstone"):
                self.assertIn(stage, experiment["stages"], json.dumps(experiment, default=str))
                self.assertEqual(experiment["stages"][stage]["status"], "COMPLETE",
                                 json.dumps(experiment["stages"][stage], default=str))
                self.assertEqual(len(experiment["stages"][stage]["result_sha256"]), 64)
            # Temper is one base result plus its declared cost variants.
            self.assertIn("temper", experiment,
                          json.dumps({key: experiment.get(key) for key in
                                      ("status", "candidate", "eligible", "stop_reason",
                                       "temper_variants")}, default=str)[:3000])
            self.assertEqual(len(experiment["temper"]["result_sha256"]), 64)
            self.assertTrue(experiment["temper_variants"])
            for variant in experiment["temper_variants"]:
                self.assertEqual(len(variant["result_sha256"]), 64)
                self.assertEqual(variant["classification"],
                                 "POSITIVE_NET_PERFORMANCE_AFTER_COSTS")
        checked = C.status(out / "run")
        self.assertEqual(checked["status"], "VERIFIED", checked)

        experiment = summary["experiments"][0]
        record = {"hypothesis_id": experiment["id"], "stage": "TEMPER",
                  "classification": experiment["temper"]["classification"],
                  "result_sha256": experiment["temper"]["result_sha256"],
                  "dataset_sha256": summary["dataset"]["sha256"],
                  "lesson": "Synthetic signal evaluated after the declared cost.",
                  "tags": [], "design": {"confirmation": "NOT_RUN"}}
        diagnosis = J.diagnose(record)
        request = J.advisory_request(diagnosis)
        advisory = J.run_advisory(diagnosis, jev_providers(self.root, request))
        self.assertEqual(advisory["status"], "ADVISORY_ONLY_NOT_EVIDENCE")
        self.assertFalse(advisory["scientific_conclusion_changed"])
        self.assertEqual(advisory["authorises"], [])

        records = M.load_records(out / "memory")
        self.assertGreaterEqual(len(records), 1)
        index = K.Index.from_root(out / "memory")
        self.assertGreaterEqual(len(index.records), 1)
        question = "Does supplier switching cost predict inventory returns?"
        second = O.run(
            O.objective(question, campaign={"campaign_id": "ACC-002", "family": "TREND",
                                            "budget": {"max_stage_runs": 24,
                                                       "max_experiments": 4}},
                        catalogue=[{"source": "synthetic acceptance panel",
                                    "access": "ACCESSIBLE"}], tags=[]),
            "FORGE_M", generation_provider(scout_replies(
                [old_card("Follow-up", "signal"), old_card("Follow-up 2", "signal_rev")])),
            self.root / "scout-2", index=index,
            specs={"crucible": "c.json", "whetstone": "w.json", "temper": "t.json"})
        self.assertTrue(second["memory"]["used"])
        prompt = json.dumps(second["prompts"])
        self.assertIn("switching cost", prompt)
        self.assertIn("prior_evidence", prompt)


if __name__ == "__main__":
    unittest.main()

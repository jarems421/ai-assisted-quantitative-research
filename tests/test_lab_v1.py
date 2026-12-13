"""Lab V001 tests: dataset, ledger, policy, memory, Scout, campaign, DSR."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import math
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import accounting as ACC
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import init as I
from src.research.lab_v1 import ledger as L
from src.research.lab_v1 import memory as M
from src.research.lab_v1 import policy as P
from src.research.lab_v1 import scout as S
from src.research.lab_v1.__main__ import demo, main


def _meta():
    return {"schema": "LAB_DATASET_META_V001", "dataset_id": "TEST-001", "version": "001",
            "fixture": "SYNTHETIC",
            "source": {"kind": "SYNTHETIC_FIXTURE", "name": "test", "licence": "SYNTHETIC_ONLY",
                       "received_at": "2026-12-09"},
            "columns": {"date": "date", "entity": "entity", "price": "price", "available_at": "available_at"},
            "universe": {"description": "test panel", "survivorship": "UNKNOWN"},
            "known_defects": ["Synthetic test only."]}


def _rows(count=10, entities=3):
    lines = ["date,entity,price,available_at"]
    start = date(2021, 1, 1)
    for day in range(count):
        for entity in range(entities):
            when = (start + timedelta(days=day)).isoformat()
            lines.append(f"{when},E{entity},{100 + day + entity:.4f},{when}")
    return "\n".join(lines) + "\n"


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _build(self, rows=None):
        (self.root / "raw.csv").write_text(rows or _rows(), encoding="utf-8")
        (self.root / "meta.json").write_text(json.dumps(_meta()), encoding="utf-8")
        return D.build(self.root / "raw.csv", self.root / "meta.json", self.root / "out")

    def test_build_and_verify(self):
        manifest, path = self._build()
        result = D.verify(path)
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["rows"], 30)
        self.assertEqual(result["entities"], 3)

    def test_duplicate_key_refused(self):
        rows = _rows() + "2021-01-01,E0,100,2021-01-01\n"
        with self.assertRaisesRegex(LabError, "DUPLICATE_KEY"):
            self._build(rows)

    def test_future_availability_refused(self):
        rows = _rows().replace("2021-01-01,E0,100.0000,2021-01-01", "2021-01-01,E0,100.0000,2021-01-05")
        with self.assertRaisesRegex(LabError, "FUTURE_AVAILABLE"):
            self._build(rows)

    def test_tamper_refused(self):
        _, path = self._build()
        panel = path.parent / "panel.csv"
        panel.write_text(panel.read_text(encoding="utf-8") + "tamper\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "HASH_MISMATCH"):
            D.verify(path)

    def test_slice_after_parent(self):
        manifest, path = self._build()
        child, child_path = D.slice_panel(path, "2021-01-04", "2021-01-08", self.root / "slice")
        self.assertEqual(child["parent"], manifest["sha256"])
        self.assertEqual(child["range"], {"start": "2021-01-04", "end": "2021-01-08"})
        self.assertEqual(D.verify(child_path)["rows"], 15)

    def test_tampered_range_refused(self):
        _, path = self._build()
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["range"] = {"start": "1990-01-01", "end": "1990-01-10"}
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "RANGE_MISMATCH"):
            D.verify(path)

    def test_slice_refuses_tampered_parent(self):
        _, path = self._build()
        panel = path.parent / "panel.csv"
        panel.write_text(panel.read_text(encoding="utf-8") + "tamper\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "HASH_MISMATCH"):
            D.slice_panel(path, "2021-01-04", "2021-01-08", self.root / "slice")


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "trials.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _record(self, **over):
        base = {"campaign_id": "C1", "experiment_id": "E1", "family": "F1", "stage": "CRUCIBLE",
                "configuration_id": "E1/crucible", "parameters": {"a": 1}, "status": "PASS",
                "outcome": "PASS", "trials": 1, "result_sha256": "a" * 64, "parent": None,
                "failure_class": None, "selection": False}
        base.update(over)
        return base

    def test_append_count_and_verify(self):
        ledger = L.Ledger(self.path)
        ledger.append(self._record())
        ledger.append(self._record(stage="TEMPER", status="FAIL", failure_class="COST"))
        self.assertEqual(ledger.count("C1")["configurations"], 2)
        self.assertEqual(ledger.count("C1")["failure_classes"], {"COST": 1})
        self.assertEqual(len(ledger.load()), 2)

    def test_tamper_refused(self):
        ledger = L.Ledger(self.path)
        ledger.append(self._record())
        raw = self.path.read_text(encoding="utf-8").replace("CRUCIBLE", "TEMPER")
        self.path.write_text(raw, encoding="utf-8")
        with self.assertRaisesRegex(LabError, "LEDGER"):
            ledger.load()

    def test_fields_refused(self):
        with self.assertRaisesRegex(LabError, "TRIAL_FIELDS"):
            L.Ledger(self.path).append({"campaign_id": "C1"})


class PolicyTests(unittest.TestCase):
    def test_fixed_preserves_order(self):
        items = [{"id": "B", "family": "f"}, {"id": "A", "family": "g"}]
        self.assertEqual([x["id"] for x in P.order(items, "FIXED")], ["B", "A"])

    def test_adaptive_explores_unseen_first_and_is_deterministic(self):
        items = [{"id": "A", "family": "good"}, {"id": "B", "family": "bad"}]
        history = ([{"family": "good", "outcome": "PASS"}] * 4
                   + [{"family": "bad", "outcome": "FAIL"}] * 4)
        first = [x["id"] for x in P.order(items, "ADAPTIVE_UCB1", history)]
        second = [x["id"] for x in P.order(items, "ADAPTIVE_UCB1", history)]
        self.assertEqual(first, second)
        self.assertEqual(first, ["A", "B"])

    def test_adaptive_ranks_a_passing_family_first(self):
        items = [{"id": "A", "family": "bad"}, {"id": "B", "family": "good"}]
        history = ([{"family": "good", "outcome": "PASS"}] * 4
                   + [{"family": "bad", "outcome": "FAIL"}] * 4)
        self.assertEqual([x["id"] for x in P.order(items, "ADAPTIVE_UCB1", history)],
                         ["B", "A"])

    def test_policy_never_invents(self):
        items = [{"id": "A", "family": "f"}]
        self.assertEqual([x["id"] for x in P.order(items, "ADAPTIVE_UCB1")], ["A"])


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        rows = [
            {"entry": {"hypothesis_id": "H1", "stage": "TEMPER", "classification": "NO_POSITIVE_NET_PERFORMANCE",
                       "lesson": "cost killed the signal", "tags": ["cost", "trend"],
                       "failure_class": "COST", "result_sha256": "b" * 64, "fingerprint": "f" * 64}},
            {"entry": {"hypothesis_id": "H2", "stage": "WHETSTONE", "classification": "INCREMENTAL_SKILL_SUPPORTED",
                       "lesson": "worked", "tags": ["trend"], "result_sha256": "c" * 64}},
        ]
        self.path = self.root / "armoury.jsonl"
        self.path.write_text("\n".join(json.dumps(x) for x in rows) + "\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_query_and_brief(self):
        records = M.load(self.root)
        self.assertEqual(len(records), 2)
        found = M.query(records, "cost", ["trend"])
        self.assertEqual(found["rows"][0]["hypothesis_id"], "H1")
        brief = M.brief(records, "f" * 64, ["trend"])
        self.assertEqual(brief["exact_prior_failures"], 1)
        self.assertEqual(M.duplicates(records, "f" * 64)[0]["hypothesis_id"], "H1")

    def test_fingerprint_is_stable(self):
        a = M.fingerprint("cost pass-through", "gross margin", "price")
        b = M.fingerprint("  Cost   pass-through ", "gross margin", "price")
        self.assertEqual(a, b)


class ScoutTests(unittest.TestCase):
    def _batch(self):
        return {"batch_id": "B1", "question": "q", "knowledge_cutoff": "2026-01-01",
                "catalogue": [{"source": "fixture"}], "ideas": [{"title": "i"}]}

    def _stage1(self):
        return {"ideas": [{"title": f"i{i}", "mechanism": "m", "predictor": "p", "outcome": "o",
                           "why_unusual": "w"} for i in range(6)]}

    def _card(self, **over):
        card = {"title": "c", "mechanism": "m", "predictor": "p", "outcome": "o", "units": "USD",
                "falsifier": "f", "source_route": "s", "uncertainty": "u",
                "measurement": {"source": "s", "field": "f", "join_key": "j", "population": "p",
                                "window": "w", "expected_n": 100,
                                "cheapest_weakening_check": "c", "analyst_hours": 2}}
        card.update(over)
        return card

    def test_prompts_include_memory(self):
        prompts = S.plan_prompts(self._batch(), {"prior_outcomes": [{"hypothesis_id": "H1"}]})
        self.assertIn("H1", prompts["stage2_prompt"])
        self.assertEqual(prompts["provider_calls"], 0)

    def test_ingest_requires_measurement(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(LabError, "MEASUREMENT"):
                S.ingest(self._batch(), self._stage1(),
                         {"cards": [self._card(measurement={})]}, tmp)
            result = S.ingest(self._batch(), self._stage1(),
                              {"cards": [self._card(), self._card()]}, tmp)
            self.assertEqual(result["measurement_ready"], 2)

    def test_ideas_and_rejections_keep_stable_ids(self):
        stage1 = self._stage1()
        title = stage1["ideas"][0]["title"]
        with tempfile.TemporaryDirectory() as tmp:
            S.ingest(self._batch(), stage1,
                     {"cards": [self._card(), self._card()],
                      "rejected": [{"title": title, "reason": "not measurable"}]}, tmp)
            saved = json.loads((Path(tmp) / "batch.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["ideas"][0]["id"], "IDEA-001")
        self.assertEqual(saved["rejected"][0]["id"], "IDEA-001")
        self.assertEqual(saved["rejected"][0]["reason"], "not measurable")

    def test_kappa(self):
        self.assertEqual(S.cohen_kappa([True, False], [True, False])["kappa"], 1.0)
        self.assertLess(S.cohen_kappa([True, False], [False, True])["kappa"], 0)

    def test_placeholder_measurement_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = self._card()
            card["measurement"] = dict(card["measurement"], source="UNKNOWN")
            with self.assertRaisesRegex(LabError, "SOURCE_PLACEHOLDER"):
                S.ingest(self._batch(), self._stage1(), {"cards": [card, self._card()]}, tmp)


class InferenceGuardTests(unittest.TestCase):
    def test_panel_hac_is_refused(self):
        from src.research.crucible_v1 import estimators as E
        spec = {"design": "PANEL", "variables": {"time": "t"},
                "inference": {"covariance": "HAC"}}
        vectors = {"outcome": [1.0, 2.0, 3.0], "predictors": {}, "controls": {},
                   "time": ["a", "b", "c"]}
        with self.assertRaisesRegex(Exception, "HAC_REQUIRES_TIME_SERIES"):
            E._order(vectors, spec)


class DeflatedSharpeTests(unittest.TestCase):
    def test_paper_example(self):
        from src.research.temper_v1 import engine as E
        result = E.deflated_sharpe_from_moments(0.1581, 1250, -3.0, 10.0, 100, math.sqrt(0.002))
        self.assertAlmostEqual(result["sr0_daily"], 0.1132, places=3)
        self.assertAlmostEqual(result["dsr"], 0.9004, places=3)

    def test_unknown_dispersion_is_labelled(self):
        from src.research.temper_v1 import engine as E
        result = E.deflated_sharpe_from_moments(0.1581, 1250, -3.0, 10.0, 100, None)
        self.assertEqual(result["deflation_basis"], "NULL_ESTIMATOR_APPROXIMATION")


class CampaignTests(unittest.TestCase):
    def _group_campaign(self, out, groups, fixture="RETROSPECTIVE"):
        """Build a valid demo campaign with declared group sizes for validation."""
        demo(out)
        base = json.loads((out / "campaign.json").read_text(encoding="utf-8"))
        source = base["experiments"][0]
        experiments = []
        for group_index, size in enumerate(groups):
            for position in range(size):
                experiment_id = f"G{group_index}E{position}"
                paths = {}
                for stage, path in source["specs"].items():
                    target = f"specs/{stage}_{experiment_id}.json"
                    shutil.copy(out / path, out / target)
                    paths[stage] = target
                experiments.append({**source, "id": experiment_id,
                                    "hypothesis_id": f"H-{experiment_id}",
                                    "family": f"ECON-{group_index}",
                                    "comparison_family": f"CMP-{group_index}",
                                    "specs": paths})
        value = {**base, "fixture": fixture, "experiments": experiments}
        value["rules"] = {**base["rules"], "max_experiments": len(experiments),
                          "minimum_pbo_group": 5 if fixture != "SYNTHETIC" else 2}
        value["rules"].pop("confirmation", None)
        value.pop("programme", None)
        value.pop("battle", None)
        path = out / "groups.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return value

    def test_non_synthetic_underfilled_family_is_refused_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            value = self._group_campaign(out, [4, 3, 3])
            with mock.patch.object(C.D, "verify", return_value={
                    "sha256": value["dataset"]["sha256"], "fixture": "RETROSPECTIVE"}), \
                    mock.patch("src.research.lab_v1.eligibility.evaluate",
                               return_value={"status": "ELIGIBLE", "refusals": []}):
                with self.assertRaisesRegex(LabError,
                                            "PBO_GROUP_UNDERFILLED.*CMP-0.*CMP-1.*CMP-2.*minimum=5"):
                    C._validate(value, out)

    def test_non_synthetic_five_plus_five_families_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            value = self._group_campaign(out, [5, 5])
            with mock.patch.object(C.D, "verify", return_value={
                    "sha256": value["dataset"]["sha256"], "fixture": "RETROSPECTIVE"}), \
                    mock.patch("src.research.lab_v1.eligibility.evaluate",
                               return_value={"status": "ELIGIBLE", "refusals": []}):
                checked = C._validate(value, out)
            self.assertEqual(len(checked["experiments"]), 10)

    def test_synthetic_two_plus_two_families_still_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            value = self._group_campaign(out, [2, 2], fixture="SYNTHETIC")
            checked = C._validate(value, out)
            self.assertEqual(len(checked["experiments"]), 4)

    def test_full_family_floor_is_scoped_to_a_fresh_plan(self):
        # A resume manifest lists only the remaining experiments and an
        # adaptive child changes one dimension. Both were validated by their
        # own parent contracts and must not be mistaken for a new 5+5 plan.
        self.assertTrue(C._requires_full_pbo_family({"fixture": "LICENSED"}))
        self.assertFalse(C._requires_full_pbo_family(
            {"fixture": "LICENSED", "resume": {"run_id": "R"}}))
        self.assertFalse(C._requires_full_pbo_family(
            {"fixture": "LICENSED", "adaptive": {"child_id": "C"}}))
        self.assertFalse(C._requires_full_pbo_family({"fixture": "SYNTHETIC"}))

    def test_init_whetstone_enforces_pit_for_non_synthetic(self):
        folds = [{"train_start": "2020-01-01", "train_end": "2020-12-31",
                  "test_start": "2021-01-01", "test_end": "2021-12-31"}]
        experiment = {"id": "A", "features": ["feature"], "target_horizon_days": 3}
        retrospective = I._whetstone({"fixture": "RETROSPECTIVE", "question": "q"},
                                      experiment, folds)
        self.assertEqual(retrospective["fixture"], "RETROSPECTIVE")
        self.assertEqual(retrospective["point_in_time"]["mode"], "ENFORCED")
        self.assertEqual(retrospective["point_in_time"]["available_at"], "available_at")
        synthetic = I._whetstone({"fixture": "SYNTHETIC", "question": "q"},
                                  experiment, folds)
        self.assertEqual(synthetic["point_in_time"]["mode"], "RETROSPECTIVE")
        public = I._whetstone({"fixture": "PUBLIC", "question": "q"}, experiment, folds)
        self.assertEqual(public["fixture"], "LIVE")
        self.assertEqual(public["point_in_time"]["mode"], "ENFORCED")

    def test_init_build_public_plan_checks_with_live_specs(self):
        from tests import pit_fixtures_v002 as F
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "public"
            manifest, manifest_path = F.build_panel(out, fixture="PUBLIC",
                                                    source_kind="PUBLIC_MARKET",
                                                    licence="PUBLIC_DOMAIN")
            experiments = []
            for index in range(10):
                family = "FAM-A" if index < 5 else "FAM-B"
                experiments.append({
                    "id": f"E{index}", "hypothesis_id": f"H{index}", "family": family,
                    "comparison_family": family, "features": ["x1"], "predictor": "x1",
                    "signal": "x1", "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
                    "baseline": "TRAIN_MEAN", "portfolio": {}, "costs": {},
                    "review_tier": "STANDARD", "statement": "Test statement.",
                    "falsifier": "Test falsifier.", "min_train_rows": 10,
                    "min_test_rows": 2, "min_observations": 10,
                    "min_entities": 2, "min_dates": 2})
            from src.research.lab_v1 import programme as PR
            (out / "init").mkdir()
            PR.create(out / "init" / "programme", programme_id="PRG-PUBLIC",
                      owner="TEST", question="Does the public scaffold check?",
                      claim_grade="EXPLORATORY")
            plan = {
                "schema": I.PLAN_SCHEMA, "campaign_id": "PUBLIC-TEST",
                "question": "Does the public scaffold check?", "fixture": "PUBLIC",
                "dataset": {"manifest": "panel/out/manifest.json",
                            "sha256": manifest["sha256"]},
                "programme": {"root": "programme", "programme_id": "PRG-PUBLIC"},
                "selection": {"policy": "FIXED"},
                "folds": [
                    {"train_start": "2021-01-04", "train_end": "2021-01-12",
                     "test_start": "2021-01-13", "test_end": "2021-01-15"},
                    {"train_start": "2021-01-04", "train_end": "2021-01-15",
                     "test_start": "2021-01-18", "test_end": "2021-01-20"}],
                "experiments": experiments, "rules": {"minimum_pbo_group": 5},
            }
            plan_path = out / "plan.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            built = I.build(plan_path, out / "init")
            self.assertEqual(built["status"], "BUILT")
            campaign = json.loads((out / "init" / "campaign.json").read_text(encoding="utf-8"))
            self.assertEqual(campaign["fixture"], "PUBLIC")
            for path in (out / "init" / "specs").glob("whetstone_*.json"):
                spec = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(spec["fixture"], "LIVE")
                self.assertEqual(spec["point_in_time"]["mode"], "ENFORCED")
                self.assertEqual(spec["point_in_time"]["available_at"], "available_at")

    def test_init_maps_public_and_licensed_plans_to_live_stage_specs(self):
        self.assertEqual(I._stage_fixture({"fixture": "PUBLIC"}), "LIVE")
        self.assertEqual(I._stage_profile({"fixture": "PUBLIC"})["point_in_time"],
                         "ENFORCED")
        self.assertEqual(I._stage_fixture({"fixture": "LICENSED"}), "LIVE")
        self.assertEqual(I._stage_fixture({"fixture": "RETROSPECTIVE"}), "RETROSPECTIVE")
        self.assertEqual(I._stage_fixture({"fixture": "SYNTHETIC"}), "SYNTHETIC")

    def test_whetstone_unresolved_stop_is_not_collapsed_to_skill_failure(self):
        self.assertEqual(C.stage_stop("whetstone", "UNRESOLVED_HIGH_PERSISTENCE"),
                         "UNRESOLVED_HIGH_PERSISTENCE")
        self.assertEqual(C.stage_stop("whetstone", "UNRESOLVED_INSUFFICIENT_PERIODS"),
                         "UNRESOLVED_INSUFFICIENT_PERIODS")
        self.assertEqual(C.stage_stop("whetstone", "NO_INCREMENTAL_SKILL"),
                         "NO_INCREMENTAL_SKILL")
        self.assertEqual(C.stage_stop("whetstone", None), "UNKNOWN")
        self.assertEqual(C.stage_stop("whetstone", ""), "UNKNOWN")
        self.assertIsNone(C.stage_stop("whetstone", "INCREMENTAL_SKILL_SUPPORTED"))

    def test_init_defaults_follow_the_same_pbo_floor(self):
        licensed = I._rules({"fixture": "LICENSED", "experiments": [{"id": "A"}]})
        synthetic = I._rules({"fixture": "SYNTHETIC", "experiments": [{"id": "A"}]})
        self.assertEqual(licensed["minimum_pbo_group"], 5)
        self.assertEqual(synthetic["minimum_pbo_group"], 2)
    def test_declared_embargo_and_horizon_reach_the_v002_validation_block(self):
        spec = I._whetstone({"fixture": "SYNTHETIC", "question": "q"},
                            {"id": "EXP-A", "features": ["feature"],
                             "embargo_days": 5, "target_horizon_days": 3},
                            [{"train_start": "2020-01-01", "train_end": "2020-12-31",
                              "test_start": "2021-01-01", "test_end": "2021-12-31"}])
        self.assertEqual(spec["validation"]["embargo_periods"], 5)
        self.assertEqual(spec["validation"]["target_horizon_periods"], 3)
        self.assertEqual(spec["portfolio"]["holding_periods"], 3)

    def test_case_insensitive_duplicate_experiment_id_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            path = out / "campaign.json"
            value = json.loads(path.read_text(encoding="utf-8"))
            value["experiments"][1]["id"] = value["experiments"][0]["id"].lower()
            bad = out / "casefold.json"
            bad.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaisesRegex(LabError, "EXPERIMENT_DUPLICATE"):
                C.check(bad)

    def test_unresolved_whetstone_stop_survives_campaign_and_memory(self):
        real = C._run_stage
        for label in ("UNRESOLVED_HIGH_PERSISTENCE", "UNRESOLVED_INSUFFICIENT_PERIODS"):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "demo"

                def forced(stage, spec_path, work, owner):
                    frozen, result = real(stage, spec_path, work, owner)
                    if stage == "whetstone" and "EXP-C" in str(spec_path):
                        result = dict(result)
                        result["classification"] = label
                        body = {key: value for key, value in result.items()
                                if key not in {"result_sha256", "derived_at_utc"}}
                        result["result_sha256"] = C.digest(body)
                        (work / "result.json").write_text(
                            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                    return frozen, result

                with mock.patch.object(C, "_run_stage", side_effect=forced):
                    demo(out)
                summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
                failed = next(row for row in summary["experiments"] if row["id"] == "EXP-C")
                self.assertEqual(failed["stop_reason"], label)
                self.assertEqual(failed["whetstone"]["classification"], label)
                self.assertEqual(C.status(out / "run")["status"], "VERIFIED")
                records = M.load(out / "run")
                self.assertTrue(any(row["classification"] == label for row in records))

    def test_a_refused_plan_cannot_execute_with_its_plan_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            planned = demo(out, execute=False)
            with mock.patch.object(C, "_design_refusal",
                                   return_value=["CONFIRMATION_STRUCTURALLY_INCAPABLE"]):
                with self.assertRaisesRegex(LabError, "DESIGN_INFEASIBLE"):
                    C.run(out / "campaign.json", out / "run", "TEST", planned["plan"])

    def test_design_refusal_covers_confirmation_and_pbo(self):
        manifest = {"fixture": "RETROSPECTIVE", "resume": None, "adaptive": None}
        design = {"confirmation": {"incapable": [{"experiment_id": "A"}]},
                  "pbo": {"all_families_structurally_capable": False}}
        self.assertEqual(C._design_refusal(manifest, design),
                         ["CONFIRMATION_STRUCTURALLY_INCAPABLE", "PBO_GROUP_UNDERFILLED"])
        design["pbo"]["all_families_structurally_capable"] = True
        self.assertEqual(C._design_refusal({**manifest, "resume": {"run_id": "R"}}, design),
                         ["CONFIRMATION_STRUCTURALLY_INCAPABLE"])

    def test_demo_end_to_end_stops_without_incremental_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            result = demo(out)
            self.assertEqual(result["status"], "DEMO_COMPLETE")
            self.assertEqual([row[0] for row in result["experiments"]], ["EXP-A", "EXP-C", "EXP-B"])
            # The old demo confirmed on a model-versus-constant/naive baseline.
            # The paired gate now asks for a cross-sectional comparison. This
            # single-signal synthetic panel is fully captured by the naive
            # baseline, so the correct outcome is no incremental candidate.
            self.assertGreaterEqual(result["configurations"], 9)
            self.assertEqual(result["confirmation"], "NOT_RUN")
            self.assertEqual(result["battle"], "NOT_RUN")
            summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["status"], "COMPLETE")
            plan = json.loads((out / "run" / "plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["rules"]["confirmation"]["procedure"], "RETUNE_EACH_CONFIRMATION_FOLD")
            report = (out / "run" / "report.md").read_text(encoding="utf-8")
            self.assertIn("Research questions", report)
            self.assertIn("3 experiment records", report)
            self.assertIn("docs/empirical/first_run.md", report)
            entries = (out / "run" / "armoury.jsonl").read_text().splitlines()
            self.assertTrue(entries)
            for line in entries:
                entry = json.loads(line)["entry"]
                self.assertEqual(entry["gate_version"], plan["rules"]["gate_version"])
                self.assertTrue(entry["engine_version"].startswith(entry["stage"]))
            self.assertNotIn("CONFIRMATION", summary["ledger"]["stages"])
            self.assertGreaterEqual(summary["ledger"]["outcomes"].get("FAIL", 0), 1)
            self.assertTrue((out / "run" / "report.md").is_file())
            self.assertEqual(summary["pbo"]["status"], "NOT_COMPUTED")
            self.assertEqual(summary["pbo"]["groups"], [])
            self.assertEqual(summary["selection_family_trials"], 3)
            # The declared count stays visible; no strategy produced a
            # comparable return history, so the survivor-only dispersion is
            # not measurable. It is not replaced by a fabricated value.
            self.assertEqual(summary["trial_accounting"]["declared_experiments"], 3)
            self.assertEqual(summary["trial_accounting"]["measured_strategies"], 0)
            self.assertEqual(summary["trial_accounting"]["not_measured"], 3)
            self.assertEqual(summary["trial_accounting"]["dispersion"]["status"],
                             "NOT_MEASURABLE")
            self.assertEqual(summary["trial_accounting"]["effective_trials"]["status"],
                             "NOT_COMPUTABLE")
            self.assertGreater(summary["budget"]["reserved"]["stage_runs"], 0)
            self.assertLessEqual(summary["budget"]["used"]["stage_runs"],
                                 summary["budget"]["reserved"]["stage_runs"])
            self.assertGreater(summary["budget"]["reserved"]["model_fits"], 0)
            self.assertEqual(summary["candidates"], [])
            for record in summary["experiments"]:
                self.assertFalse(record["candidate"])
                self.assertNotIn("temper", record)
            failed = next(row for row in summary["experiments"] if row["id"] == "EXP-C")
            self.assertEqual(failed["stop_reason"], "NO_INCREMENTAL_SKILL")
            unresolved = next(row for row in summary["experiments"] if row["id"] == "EXP-A")
            self.assertEqual(unresolved["stop_reason"], "UNRESOLVED_INSUFFICIENT_PERIODS")
            tuning_record = next(row for row in summary["experiments"] if row["id"] == "EXP-A")["tuning"]
            # V002 counts the purge in periods: embargo 0 + horizon 1 + 1.
            self.assertEqual(tuning_record["inner_purge_days"], 2)
            whetstone_folds = next(row for row in summary["experiments"] if row["id"] == "EXP-A")["whetstone"]["folds"]
            self.assertTrue(whetstone_folds)
            self.assertTrue(all(fold["target_horizon_periods"] == 1 for fold in whetstone_folds))
            self.assertEqual(C.status(out / "run")["status"], "VERIFIED")
            spec_path = out / "run" / "work" / "EXP-A" / "crucible" / "spec.json"
            tampered = json.loads(spec_path.read_text(encoding="utf-8"))
            tampered["dataset"]["path"] = "tampered.csv"
            spec_path.write_text(json.dumps(tampered), encoding="utf-8")
            self.assertEqual(C.status(out / "run")["status"], "ARTIFACT_CHANGED")
            self.assertTrue((out / "run" / "trials.jsonl").is_file())
            # No candidate means no Temper or confirmation tree. The Whetstone
            # result is retained with its paired-resolution reason.
            self.assertFalse((out / "run" / "work" / "EXP-A" / "temper").exists())
            whetstone = json.loads((out / "run" / "work" / "EXP-A" / "whetstone" /
                                    "spec.json").read_text(encoding="utf-8"))
            self.assertEqual(whetstone["metrics"]["baselines"], ["TRAIN_MEAN", "PERSISTENCE"])
            self.assertIsNone(summary["confirmation"])
            self.assertEqual(summary["confirmation_selection"], C.CONFIRMATION_SELECTION)
            second = demo(Path(tmp) / "demo2")
            self.assertEqual(second["plan"], result["plan"])

    def test_stage_budget_is_refused_before_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            with self.assertRaisesRegex(LabError, "STAGE_BUDGET"):
                demo(out, max_stage_runs=4)
            self.assertFalse((out / "run").exists())

    def test_check_refuses_before_approval_and_signals_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            path = out / "campaign.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            reserve = C.check(path)["reservation"]["stage_runs"]
            manifest["rules"]["max_stage_runs"] = reserve - 1
            path.write_text(json.dumps(manifest), encoding="utf-8")
            checked = C.check(path)
            self.assertEqual(checked["status"], "REFUSED")
            self.assertIn("stage_runs", checked["budget"]["breaches"])
            # A refused plan is not exit 0: a CI job or owner script must see it.
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["check", "--manifest", str(path)]), 2)
            # A valid budget with an unrunnable Crucible spec is refused before
            # the owner can approve a plan hash for it.
            manifest["rules"]["max_stage_runs"] = reserve
            spec = json.loads((out / "specs" / "crucible.json").read_text(encoding="utf-8"))
            spec["model"]["estimator"] = "NOT_A_MODEL"
            (out / "specs" / "crucible_bad.json").write_text(json.dumps(spec), encoding="utf-8")
            manifest["experiments"][0]["specs"]["crucible"] = "specs/crucible_bad.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(LabError, "ESTIMATOR"):
                C.check(path)

    def test_budget_reservation_separates_the_counts(self):
        experiments = [{"id": "E1", "tuning": {"grid": {"alpha": [0.1, 1.0]}}},
                       {"id": "E2"}]
        reservation = ACC.reserve(experiments, [1.0, 2.0, 3.0], True,
                                  lambda experiment: 4, lambda experiment: "LINEAR")
        # E1: crucible + whetstone + tuning + three cost runs = 6.
        # E2: crucible + whetstone + three cost runs = 5.
        self.assertEqual(reservation["stage_runs"], 6 + 5 + 2 + 4)
        self.assertEqual(reservation["cost_stress_runs"], 4)
        self.assertEqual(reservation["tuning_configurations"], 2)
        self.assertEqual(reservation["model_fits"], (1 + 4 + 4 + 2 * 4) + (1 + 4 + 4))
        refused = ACC.budget_verdict(reservation, {"max_stage_runs": 16})
        self.assertEqual(refused["status"], "REFUSED")
        self.assertIn("stage_runs", refused["breaches"])
        self.assertEqual(ACC.budget_verdict(reservation, {"max_stage_runs": 17})["status"],
                         "FEASIBLE")

    def test_hundred_experiment_plan_fits_a_declared_budget(self):
        experiments = [{"id": f"E{index:03d}"} for index in range(100)]
        reservation = ACC.reserve(experiments, [1.0, 2.0, 3.0], True,
                                  lambda experiment: 4, lambda experiment: "TRAIN_MEAN")
        self.assertEqual(reservation["stage_runs"], 100 * 5 + 100 + 4)
        # The old bare 300-run ceiling refused this plan. A declared reservation
        # is exact, so the same plan is feasible once the owner sizes the budget.
        self.assertEqual(ACC.budget_verdict(reservation, {"max_stage_runs": 300})["status"],
                         "REFUSED")
        self.assertEqual(ACC.budget_verdict(reservation, {"max_stage_runs": 700})["status"],
                         "FEASIBLE")

    def test_pbo_groups_follow_the_declared_family_and_policy(self):
        start = date(2021, 1, 1)

        def variant(name, family, portfolio, scale):
            return {"id": name, "classification": "UNKNOWN", "comparison_family": family,
                    "portfolio": portfolio, "costs": {"commission_bps": 0.5},
                    "daily_returns": [{"date": (start + timedelta(days=index)).isoformat(),
                                       "return": scale * 0.001 * math.sin(index * (1.0 + scale))}
                                      for index in range(60)]}

        policy_a, policy_b = {"quantile": 0.2}, {"quantile": 0.3}
        base = [variant("A", "F1", policy_a, 1.0), variant("B", "F1", policy_a, 1.5),
                variant("C", "F2", policy_a, 2.0), variant("D", "F1", policy_b, 2.5)]
        # The group key follows the declared family and the fixed policy, not the
        # order of the members and not the campaign.
        self.assertEqual(C._pbo_key(base[0]), C._pbo_key(base[1]))
        self.assertNotEqual(C._pbo_key(base[0]), C._pbo_key(base[3]))
        with tempfile.TemporaryDirectory() as tmp:
            pbo = C._build_pbo(base, Path(tmp), 0.5, [])
        members = sorted(tuple(group.get("experiments", [])) for group in pbo["groups"])
        self.assertEqual(members, [("A", "B"), ("C",), ("D",)])
        by_member = {group["experiments"][0]: group for group in pbo["groups"]}
        self.assertEqual(by_member["C"]["reason"], "NEEDS_TWO_STRATEGIES")
        # A different portfolio rule is a different group even inside one family.
        self.assertEqual(by_member["D"]["reason"], "NEEDS_TWO_STRATEGIES")
        pair = next(group for group in pbo["groups"] if group.get("experiments") == ["A", "B"])
        self.assertEqual(pair["status"], "COMPUTED")
        self.assertEqual(pair["common_dates"], 60)

    def test_selection_family_is_order_invariant(self):
        start = date(2021, 1, 1)

        def variant(name, scale):
            return {"id": name, "classification": "UNKNOWN", "portfolio": {}, "costs": {},
                    "comparison_family": "F",
                    "daily_returns": [{"date": (start + timedelta(days=index)).isoformat(),
                                       "return": scale * 0.001 * math.sin(index + scale)}
                                      for index in range(40)]}

        first = ACC.selection_family([variant("A", 1.0), variant("B", 2.0)])
        second = ACC.selection_family([variant("B", 2.0), variant("A", 1.0)])
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual(first["trials"], 2)
        self.assertEqual(first["dispersion"]["status"], "MEASURED")
        single = ACC.selection_family([variant("A", 1.0)])
        self.assertEqual(single["dispersion"]["status"], "NOT_MEASURABLE")

    def test_candidate_set_is_invariant_to_execution_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixed = demo(Path(tmp) / "fixed", policy="FIXED")
            adaptive = demo(Path(tmp) / "adaptive", policy="ADAPTIVE_UCB1")
            self.assertNotEqual(fixed["plan"], adaptive["plan"])
            self.assertEqual(fixed["tiers"], adaptive["tiers"])
            first = json.loads((Path(tmp) / "fixed" / "run" / "summary.json").read_text(encoding="utf-8"))
            second = json.loads((Path(tmp) / "adaptive" / "run" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(first["selection_family_trials"], second["selection_family_trials"])
            self.assertEqual(first["trial_accounting"]["sha256"],
                             second["trial_accounting"]["sha256"])
            self.assertEqual(sorted(row["experiment_id"] for row in first["candidates"]),
                             sorted(row["experiment_id"] for row in second["candidates"]))
            self.assertEqual([row["eligible"] for row in first["candidates"]],
                             [row["eligible"] for row in second["candidates"]])

    def test_comparison_family_policy_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            path = out / "campaign.json"
            campaign = json.loads(path.read_text(encoding="utf-8"))
            # EXP-C uses a different quantile, so it cannot join EW-Q20.
            campaign["experiments"][2]["comparison_family"] = "EW-Q20"
            path.write_text(json.dumps(campaign), encoding="utf-8")
            with self.assertRaisesRegex(LabError, "COMPARISON_FAMILY_POLICY"):
                C.check(path)

    def test_campaign_requires_declared_inference_and_hold_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            whetstone = out / "specs" / "whetstone_a.json"
            original = whetstone.read_text(encoding="utf-8")
            spec = json.loads(original)
            spec["metrics"]["ic_inference"] = {"method": "IID"}
            whetstone.write_text(json.dumps(spec), encoding="utf-8")
            with self.assertRaisesRegex(LabError, "INFERENCE_METHOD"):
                C.check(out / "campaign.json")
            whetstone.write_text(original, encoding="utf-8")
            temper = out / "specs" / "temper_a.json"
            original = temper.read_text(encoding="utf-8")
            spec = json.loads(original)
            spec["portfolio"]["hold_mode"] = "FIXED_WEIGHTS"
            temper.write_text(json.dumps(spec), encoding="utf-8")
            with self.assertRaisesRegex(LabError, "HOLD_MODE"):
                C.check(out / "campaign.json")
            temper.write_text(original, encoding="utf-8")
            self.assertEqual(C.check(out / "campaign.json")["status"], "READY")

    def test_status_rejects_changed_trial_accounting(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out, incremental=True)
            path = out / "run" / "summary.json"
            summary = json.loads(path.read_text(encoding="utf-8"))
            summary["trial_accounting"]["dispersion"]["sigma_sr_per_period"] *= 0.5
            path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            self.assertEqual(C.status(out / "run")["status"], "ARTIFACT_CHANGED")

    def test_grouped_pbo_computes_for_comparable_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            days = 60
            start = date(2021, 1, 1)
            variants = {
                "comparison_family": "F1",
                "portfolio": {"side": "LONG_SHORT"},
                "costs": {"commission_bps": 0.5, "slippage_bps": 0.5},
            }
            rows = [
                {"id": "A", **variants, "daily_returns": [
                    {"date": (start + timedelta(days=i)).isoformat(),
                     "return": 0.001 * math.sin(i)} for i in range(days)]},
                {"id": "B", **variants, "daily_returns": [
                    {"date": (start + timedelta(days=i)).isoformat(),
                     "return": 0.001 * math.cos(i)} for i in range(days)]},
            ]
            result = C._build_pbo(rows, Path(tmp), 0.5, [{"id": "A"}])
            self.assertEqual(result["status"], "COMPUTED")
            self.assertEqual(result["groups"][0]["status"], "COMPUTED")
            self.assertIn(result["groups"][0]["screen"], {"PASS", "FAIL"})
            self.assertEqual(len(result["groups"][0]["matrix_sha256"]), 64)
            self.assertEqual(len(result["groups"][0]["result_sha256"]), 64)

    def test_campaign_pbo_screen_is_not_any_pass(self):
        groups = [
            {"group": "g1", "status": "COMPUTED", "screen": "PASS", "pbo": 0.2},
            {"group": "g2", "status": "COMPUTED", "screen": "FAIL", "pbo": 0.8},
        ]
        candidates = [{"experiment_id": "A", "pbo_group": "g1"},
                      {"experiment_id": "B", "pbo_group": "g2"}]
        self.assertEqual(C._pbo_screen(groups, candidates), "FAIL")
        self.assertEqual(C._pbo_screen(groups[:1], candidates[:1]), "PASS")
        self.assertEqual(C._pbo_screen([groups[0], {"group": "g3", "status": "NOT_COMPUTED",
                                                    "screen": "NOT_COMPUTED"}],
                                       candidates + [{"experiment_id": "C", "pbo_group": "g3"}]),
                         "NOT_COMPUTED")
        self.assertEqual(C._pbo_screen([], [{"experiment_id": "D", "pbo_group": "missing"}]),
                         "NOT_COMPUTED")
        self.assertEqual(C._pbo_screen([], []), "NOT_APPLICABLE")

    def test_status_rejects_changed_pbo_result_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out, incremental=True)
            summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
            group = next(row for row in summary["pbo"]["groups"] if row["status"] == "COMPUTED")
            group["pbo"] = -0.1
            group["screen"] = "PASS"
            summary["pbo"]["screen"] = "PASS"
            for candidate in summary["candidates"]:
                candidate["pbo"]["pbo"] = -0.1
                candidate["pbo"]["screen"] = "PASS"
                candidate["pbo_pass"] = True
            (out / "run" / "summary.json").write_text(
                json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            self.assertEqual(C.status(out / "run")["status"], "ARTIFACT_CHANGED")

    def test_status_rejects_swapped_final_evaluation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out, incremental=True)
            summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
            first, second = summary["candidates"]
            first["final_evaluation"] = dict(second["final_evaluation"])
            (out / "run" / "summary.json").write_text(
                json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            self.assertEqual(C.status(out / "run")["status"], "ARTIFACT_CHANGED")

    def test_status_rejects_changed_confirmation_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out, incremental=True)
            path = out / "run" / "confirmation.json"
            confirmation = json.loads(path.read_text(encoding="utf-8"))
            confirmation["confirmation_range"] = {"start": "2000-01-01", "end": "2000-01-02"}
            path.write_text(json.dumps(confirmation, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
            self.assertEqual(C.status(out / "run")["status"], "ARTIFACT_CHANGED")

    def test_pbo_failure_blocks_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            result = demo(out, maximum_pbo=0.0, incremental=True)
            self.assertEqual(result["pbo"], "FAIL")
            self.assertEqual(result["confirmation"], "NOT_RUN")
            summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["confirmation"]["reason"], "NO_ELIGIBLE_CANDIDATE")
            for candidate in summary["candidates"]:
                self.assertFalse(candidate["pbo_pass"])
                self.assertFalse(candidate["eligible"])

    def test_candidate_pbo_group_controls_eligibility(self):
        pbo = {"groups": [
            {"group": "g1", "status": "COMPUTED", "screen": "FAIL", "pbo": 0.7, "experiments": ["A"]},
            {"group": "g2", "status": "COMPUTED", "screen": "PASS", "pbo": 0.2, "experiments": ["B"]},
            {"group": "g3", "status": "NOT_COMPUTED", "screen": "NOT_COMPUTED", "pbo": None,
             "experiments": ["C"]},
        ]}
        candidates = [{"experiment_id": "A", "pbo_group": "g1"},
                      {"experiment_id": "B", "pbo_group": "g2"},
                      {"experiment_id": "C", "pbo_group": "g3"},
                      {"experiment_id": "D", "pbo_group": "missing"}]
        C._attach_candidate_pbo(pbo, candidates)
        self.assertEqual([row["pbo_pass"] for row in candidates], [False, True, False, False])
        self.assertEqual(candidates[2]["pbo"]["screen"], "NOT_COMPUTED")

    def test_confirmation_folds_apply_horizon_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            start = date(2021, 1, 1)
            rows = ["date,entity,price"]
            for day in range(20):
                for entity in range(40):
                    rows.append(f"{(start + timedelta(days=day)).isoformat()},E{entity},{100 + day + entity}")
            panel = Path(tmp) / "panel.csv"
            panel.write_text("\n".join(rows) + "\n", encoding="utf-8")
            spec = {"variables": {"time": "date"},
                    "sample": {"min_train_rows": 40, "min_test_rows": 10},
                    "validation": {"embargo_days": 2, "target_horizon_days": 4}}
            folds = C._confirmation_folds(spec, panel)
            self.assertGreaterEqual(len(folds), 2)
            for fold in folds:
                gap = (date.fromisoformat(fold["test_start"])
                       - date.fromisoformat(fold["train_end"])).days
                self.assertGreater(gap, 6)

    def test_trial_dispersion_is_accepted_by_the_temper_contract(self):
        from src.research.temper_v1 import contract as TC
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            spec = json.loads((out / "specs" / "temper_a.json").read_text(encoding="utf-8"))
            spec["evaluation"]["trial_sharpe_sd"] = 0.1
            self.assertIs(TC.validate_spec(spec), spec)

    def test_panel_hac_is_refused_by_the_contract(self):
        from src.research.crucible_v1 import contract as CC
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            spec = json.loads((out / "specs" / "crucible.json").read_text(encoding="utf-8"))
            spec["design"] = "PANEL"
            spec["variables"].update({"time": "date", "entity": "entity"})
            spec["inference"].update({"covariance": "HAC", "hac_lags": 3})
            with self.assertRaisesRegex(Exception, "HAC_REQUIRES_TIME_SERIES"):
                CC.validate_spec(spec)

    def test_calibration_plan_is_counted_before_dispatch(self):
        from tools import calibrate_campaign as CAL
        prepared = CAL.plan(2, Path("unused.json"), namespace="ENGINEERING")
        self.assertEqual(prepared["jobs"], 12)
        self.assertEqual(set(prepared["jobs_by_control"]), set(prepared["controls"]))
        self.assertEqual(prepared["execution"], "NOT_STARTED")
        self.assertEqual(prepared["policy"], "FIXED")
        self.assertEqual(prepared["seed_namespace"], "ENGINEERING")
        self.assertEqual(prepared["truth"]["contaminated_measurement"]["observable_proxy"],
                         "INVALID_ALL_EXPERIMENTS")
        self.assertEqual(prepared["truth"]["null"]["cross_sectional_truth"], "NULL")
        self.assertEqual(set(prepared["excluded_from_claim"]),
                         {"economically_viable", "predictive_unprofitable"})

    def test_gate_chain_cannot_join_two_experiments(self):
        from tools import calibrate_campaign as CAL
        rows = [
            {"id": "A", "stages": {
                "crucible": {"classification": C.STAGE_SUCCESS["crucible"]},
                "whetstone": {"classification": "NO_INCREMENTAL_SKILL"}}},
            {"id": "B", "stages": {
                "crucible": {"classification": "NO_ASSOCIATION_DETECTED"},
                "whetstone": {"classification": C.STAGE_SUCCESS["whetstone"]}}},
        ]
        gates = CAL._gates(rows, [], {})
        self.assertTrue(gates["crucible"])
        self.assertTrue(gates["whetstone"])
        self.assertFalse(gates["chain"])
        self.assertFalse(gates["any_stage_reached"]["candidate"])
        self.assertEqual(gates["experiments"]["A"]["whetstone"], False)

    @staticmethod
    def _decision_inputs(root):
        campaign = json.loads((root / "campaign.json").read_text(encoding="utf-8"))
        inputs = set()
        for experiment in campaign["experiments"]:
            crucible = json.loads((root / experiment["specs"]["crucible"])
                                  .read_text(encoding="utf-8"))
            inputs.update(crucible["variables"]["predictors"])
            whetstone = json.loads((root / experiment["specs"]["whetstone"])
                                   .read_text(encoding="utf-8"))
            inputs.update(whetstone["variables"]["features"])
        return inputs

    @staticmethod
    def _correlation(left, right):
        mean_left = sum(left) / len(left)
        mean_right = sum(right) / len(right)
        top = sum((a - mean_left) * (b - mean_right) for a, b in zip(left, right))
        bottom = math.sqrt(sum((a - mean_left) ** 2 for a in left)
                           * sum((b - mean_right) ** 2 for b in right))
        return top / bottom if bottom else 0.0

    def test_calibration_assignment_keeps_each_experiment_and_a_fatal_failure(self):
        from tools import calibrate_campaign as CAL
        record = CAL.trial(CAL._jobs(1, namespace="ENGINEERING")[0])
        self.assertTrue(record["assigned"])
        self.assertTrue(record["completed"])
        self.assertTrue(record["experiments"])
        self.assertTrue(all(item["experiment_id"] and "stages" in item
                            for item in record["experiments"]))
        fatal = CAL.trial(("bad:null", 2026121200, "null", {"not_a_parameter": 1}))
        self.assertTrue(fatal["assigned"])
        self.assertFalse(fatal["completed"])
        self.assertEqual(fatal["status"], "FATAL_ERROR")
        self.assertEqual(fatal["experiments"], [])

    def test_contaminated_generator_has_no_measured_decision_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "EXP999"
            demo(out, seed=2026121305, entities=16, signal_scale=0.1,
                 incremental=True, contaminated=True, execute=False)
            inputs = self._decision_inputs(out)
            self.assertTrue(inputs)
            self.assertTrue(all(name.startswith("proxy_invalid_") for name in inputs))
            with (out / "raw.csv").open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            target = [float(row["target"]) for row in rows]
            for name in sorted(inputs):
                values = [float(row[name]) for row in rows]
                self.assertLess(abs(self._correlation(values, target)), 0.05, name)

    def test_contamination_removes_a_candidate_the_clean_twin_finds(self):
        for seed in (2026121300, 2026121301):
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as tmp:
                clean = Path(tmp) / "clean"
                dirty = Path(tmp) / "dirty"
                settings = {"seed": seed, "entities": 40, "signal_scale": 0.5,
                            "incremental": True, "incremental_weight": 0.2,
                            "policy": "FIXED"}
                demo(clean, **settings)
                demo(dirty, **settings, contaminated=True)
                clean_summary = json.loads((clean / "run" / "summary.json")
                                           .read_text(encoding="utf-8"))
                dirty_summary = json.loads((dirty / "run" / "summary.json")
                                           .read_text(encoding="utf-8"))
                self.assertTrue(clean_summary["candidates"])
                self.assertEqual(dirty_summary["candidates"], [])
                with (clean / "raw.csv").open("r", encoding="utf-8", newline="") as handle:
                    clean_rows = list(csv.DictReader(handle))
                with (dirty / "raw.csv").open("r", encoding="utf-8", newline="") as handle:
                    dirty_rows = list(csv.DictReader(handle))
                self.assertEqual(len(clean_rows), len(dirty_rows))
                shared = [key for key in clean_rows[0] if key in dirty_rows[0]]
                self.assertFalse(any(key.startswith("proxy_invalid_") for key in shared))
                self.assertTrue(any(key.startswith("proxy_invalid_") for key in dirty_rows[0]))
                for left, right in zip(clean_rows, dirty_rows):
                    self.assertEqual({key: left[key] for key in shared},
                                     {key: right[key] for key in shared})

    def test_contaminated_manifest_names_no_latent_decision_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "EXP999"
            demo(out, seed=2026121306, entities=16, signal_scale=0.1,
                 incremental=True, contaminated=True, execute=False)
            inputs = self._decision_inputs(out)
            latent = {"signal", "signal_rev", "x1", "x1_b", "x1_weak", "noise"}
            latent.update(f"f{index}" for index in range(10))
            self.assertTrue(inputs.isdisjoint(latent))
            campaign = json.loads((out / "campaign.json").read_text(encoding="utf-8"))
            for experiment in campaign["experiments"]:
                temper = json.loads((out / experiment["specs"]["temper"])
                                    .read_text(encoding="utf-8"))
                # Temper names the dataset column, but the backtest receives the
                # handoff's prior-period model prediction, not the latent
                # signal. It is not a model decision input.
                self.assertEqual(temper["variables"]["signal"], "signal")


if __name__ == "__main__":
    unittest.main()

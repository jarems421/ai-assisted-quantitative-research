"""Lab V001 tests: dataset, ledger, policy, memory, Scout, campaign, DSR."""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import ledger as L
from src.research.lab_v1 import memory as M
from src.research.lab_v1 import policy as P
from src.research.lab_v1 import scout as S
from src.research.lab_v1.__main__ import demo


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
    def test_demo_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            result = demo(out)
            self.assertEqual(result["status"], "DEMO_COMPLETE")
            self.assertEqual([row[0] for row in result["experiments"]], ["EXP-A", "EXP-C", "EXP-B"])
            self.assertGreaterEqual(result["configurations"], 9)
            self.assertEqual(result["confirmation"], "CONFIRMED")
            summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["status"], "COMPLETE")
            self.assertEqual(summary["ledger"]["stages"].get("CONFIRMATION"), 1)
            self.assertEqual(summary["ledger"]["outcomes"].get("FAIL", 0), 2)
            self.assertTrue((out / "run" / "report.md").is_file())
            self.assertEqual(C.status(out / "run")["status"], "VERIFIED")
            spec_path = out / "run" / "work" / "EXP-A" / "crucible" / "spec.json"
            tampered = json.loads(spec_path.read_text(encoding="utf-8"))
            tampered["dataset"]["path"] = "tampered.csv"
            spec_path.write_text(json.dumps(tampered), encoding="utf-8")
            self.assertEqual(C.status(out / "run")["status"], "ARTIFACT_CHANGED")
            self.assertTrue((out / "run" / "trials.jsonl").is_file())
            temper = json.loads((out / "run" / "work" / "EXP-A" / "temper" / "cost-0" / "spec.json").read_text(encoding="utf-8"))
            self.assertEqual(temper["evaluation"]["trials"], 6)
            second = demo(Path(tmp) / "demo2")
            self.assertEqual(second["plan"], result["plan"])

    def test_stage_budget_stops_the_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            result = demo(out, max_stage_runs=2)
            summary = json.loads((out / "run" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(result["confirmation"], "NOT_RUN")
            self.assertLessEqual(sum(summary["ledger"]["stages"].values()), 2)

    def test_grouped_pbo_computes_for_comparable_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            days = 60
            start = date(2021, 1, 1)
            variants = {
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
            self.assertEqual(len(result["groups"][0]["matrix_sha256"]), 64)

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


if __name__ == "__main__":
    unittest.main()

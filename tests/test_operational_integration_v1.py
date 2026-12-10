"""Regression tests for the integrated operational corrections.

These tests cover cross-component fixes that no single workstream owned: the
trial-dispersion basis of the final deflated Sharpe, comparable-family
eligibility, the tuning purge against the outer test window, the manifest
identity binding, and campaign-shaped memory rows.

They use temporary directories only. No network, provider, credential or real
market data is touched.
"""
from __future__ import annotations

import csv
import json
import random
import tempfile
import types
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from src.research.intelligence_v1 import knowledge as K
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import pit
from src.research.lab_v1 import scout as S
from src.research.whetstone_v1 import tuning as TUNE


def _returns(path, rows, names):
    lines = ["date," + ",".join(names)]
    generators = {name: random.Random(20261210 + sum(ord(letter) for letter in name))
                  for name in names}
    for index in range(rows):
        when = (date(2021, 1, 4) + timedelta(days=index)).isoformat()
        values = [f"{generators[name].gauss(0.0015, 0.01):.12f}" for name in names]
        lines.append(when + "," + ",".join(values))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class FinalEvaluationTests(unittest.TestCase):
    def test_group_reports_cross_trial_sharpe_dispersion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            variants = []
            for name in ("EXP-A", "EXP-B", "EXP-C"):
                source = root / f"{name}.csv"
                _returns(source, 48, [name])
                rows = list(csv.DictReader(source.open(encoding="utf-8")))
                variants.append({
                    "id": name, "comparison_family": "F1",
                    "portfolio": {"side": "LONG_SHORT", "quantile": 0.2},
                    "costs": {"commission_bps": 1.0, "slippage_bps": 1.0,
                              "short_borrow_bps_per_year": 50.0},
                    "pbo_group": C._pbo_key({"comparison_family": "F1",
                                            "portfolio": {"side": "LONG_SHORT", "quantile": 0.2},
                                            "costs": {"commission_bps": 1.0, "slippage_bps": 1.0,
                                                      "short_borrow_bps_per_year": 50.0}}),
                    "daily_returns": [{"date": row["date"], "return": float(row[name])}
                                      for row in rows],
                })
            pbo = C._build_pbo(variants, root, 0.9, [{"experiment_id": "EXP-A",
                                                      "pbo_group": variants[0]["pbo_group"]}])
            group = pbo["groups"][0]
            self.assertEqual(group["status"], "COMPUTED")
            self.assertIsNotNone(group["group_trial_sharpe_sd"])
            self.assertGreater(group["group_trial_sharpe_sd"], 0)
            self.assertEqual(group["comparison_family"], "F1")
            candidates = [{"experiment_id": "EXP-A", "pbo_group": variants[0]["pbo_group"]}]
            C._attach_candidate_pbo(pbo, candidates)
            self.assertIn(candidates[0]["pbo_pass"], (True, False))
            self.assertEqual(candidates[0]["pbo"]["experiments"],
                             [item["id"] for item in variants])

    def test_candidate_cannot_use_another_group_pass(self):
        pbo = {"groups": [
            {"group": "g1", "status": "COMPUTED", "screen": "FAIL", "pbo": 0.8,
             "experiments": ["A"], "trial_sharpe_sd": 0.1},
            {"group": "g2", "status": "COMPUTED", "screen": "PASS", "pbo": 0.2,
             "experiments": ["B"], "trial_sharpe_sd": 0.1},
        ]}
        candidates = [{"experiment_id": "A", "pbo_group": "g1"},
                      {"experiment_id": "B", "pbo_group": "g2"}]
        C._attach_candidate_pbo(pbo, candidates)
        self.assertFalse(candidates[0]["pbo_pass"])
        self.assertTrue(candidates[1]["pbo_pass"])
        self.assertEqual(C._pbo_screen(pbo["groups"], candidates), "FAIL")


class TuningPurgeTests(unittest.TestCase):
    def test_inner_training_rows_cannot_reach_the_outer_test(self):
        start = date(2024, 1, 1)
        rows = [types.SimpleNamespace(when=start + timedelta(days=index),
                                      available=None, features=[float(index)],
                                      target=float(index)) for index in range(40)]
        spec = {
            "validation": {"folds": [{"train_start": "2024-01-01", "train_end": "2024-02-04",
                                      "test_start": "2024-02-05", "test_end": "2024-02-10"}],
                           "embargo_days": 0, "target_horizon_days": 5},
            "point_in_time": {"mode": "RETROSPECTIVE"},
            "sample": {"min_train_rows": 1, "min_test_rows": 1},
            "model": {"primary": "OLS", "params": {}},
        }
        seen = []

        def fake_ic(test_rows, predictions):
            seen.extend(test_rows)
            return [{"ic": 0.0, "period": test_rows[0].when.isoformat()}]

        with patch.object(TUNE.E, "_period_ic", side_effect=fake_ic):
            score, periods, purged = TUNE._score(spec, rows, 0)
        self.assertIsNotNone(score)
        self.assertGreater(periods, 0)
        self.assertGreater(purged, 0)
        cutoff = date(2024, 2, 5)
        for row in seen:
            self.assertLess(row.when + timedelta(days=5), cutoff,
                            "an inner row's target reached the outer test window")


class MemoryRowTests(unittest.TestCase):
    def test_campaign_ledger_row_is_indexed(self):
        row = {"campaign_id": "C", "experiment_id": "EXP-A", "hypothesis_id": "HYP-A",
               "family": "TREND", "stage": "TEMPER", "status": "PASS", "outcome": "PASS",
               "parameters": {"classification": "POSITIVE_BUT_NOT_DEFLATED"},
               "result_sha256": "a" * 64, "trials": 1, "tags": ["synthetic"]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trials.jsonl"
            tuning = dict(row, stage="WHETSTONE_TUNE", parameters={}, outcome="PASS")
            path.write_text(json.dumps(tuning) + "\n" + json.dumps(row) + "\n", encoding="utf-8")
            index = K.Index.from_paths([path])
            self.assertEqual(len(index.records), 1)
            self.assertEqual(index.skipped, 1)
            self.assertEqual(index.records[0]["experiment_id"] if "experiment_id" in index.records[0]
                             else index.records[0]["hypothesis_id"], "HYP-A")
            self.assertEqual(index.records[0]["classification"], "POSITIVE_BUT_NOT_DEFLATED")

    def test_recorded_failure_class_cannot_override_the_taxonomy(self):
        row = {"hypothesis_id": "HYP-B", "stage": "WHETSTONE", "classification": "NO_INCREMENTAL_SKILL",
               "failure_class": "MECHANISM_FALSIFIED", "result_sha256": "b" * 64}
        record = K.derive(row)
        self.assertEqual(record["failure_class"], "MODEL_FAILURE")
        self.assertEqual(record["recorded_failure_class"], "MECHANISM_FALSIFIED")
        self.assertTrue(record["failure_class_mismatch"])


class BriefBindingTests(unittest.TestCase):
    def test_forged_brief_hash_is_refused(self):
        brief = {"schema": "RESEARCH_MEMORY_BRIEF_V001", "count": 1,
                 "brief_sha256": "a" * 64,
                 "prior_failures": [{"result_sha256": "c" * 64}]}
        with self.assertRaises(Exception) as caught:
            S._check_brief(brief)
        self.assertIn("FORGE_M_BRIEF_HASH_MISMATCH", str(caught.exception))


class ManifestIdentityTests(unittest.TestCase):
    def test_relabelled_fixture_is_refused(self):
        from src.research.lab_v1 import evidence_demo
        with tempfile.TemporaryDirectory() as tmp:
            evidence_demo.run(Path(tmp) / "demo")
            manifest_path = next(
                path for path in sorted(Path(tmp).rglob("manifest.json"))
                if json.loads(path.read_text(encoding="utf-8")).get("schema") == pit.SCHEMA
                and json.loads(path.read_text(encoding="utf-8")).get("scope") == "PANEL")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["fixture"], "SYNTHETIC")
            manifest["fixture"] = "PUBLIC"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception) as caught:
                pit.verify(manifest_path)
            self.assertIn("MANIFEST_FIXTURE_CHANGED", str(caught.exception))


if __name__ == "__main__":
    unittest.main()

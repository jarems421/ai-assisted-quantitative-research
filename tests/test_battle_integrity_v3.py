"""Battle integrity V003: verified source, race-free ledger, one family, one stop.

Every fixture is synthetic and temporary. No market feed, capital, order or
provider call is used.
"""
from __future__ import annotations

import json
import shutil
import tempfile
import threading
import unittest
from copy import deepcopy
from pathlib import Path

from src.research.battle_v1 import (FORECAST_SCHEMA, MONITORING_SCHEMA,
                                    contract as C, feedback as FB, ledger as L,
                                    monitoring as M)
from src.research.lab_v1 import LabError
from src.research.lab_v1 import battle_bridge as BRIDGE
from src.research.lab_v1.__main__ import demo
from tests.test_battle_lab_bridge import REVIEW, build_campaign
from tests.test_battle_v2 import make_forecast, make_strategy, paper_for


def _v1_forecast(name, point=0.01):
    return {"schema": FORECAST_SCHEMA, "forecast_id": f"BTL-RACE-{name}",
            "fixture": "SYNTHETIC", "subject": "synthetic fixture",
            "frozen_at_utc": "2026-01-30T21:00:00+00:00", "as_of": "2026-01-30",
            "horizon_end": "2026-02-27", "forecast": point,
            "source_sha256": "a" * 64, "notes": "Synthetic fixture only.",
            "authorises": []}


class VerifiedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        demo(cls.root / "demo", incremental=True)
        cls.run_root = cls.root / "demo" / "run"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _build(self, root=None, **overrides):
        options = {"review": deepcopy(REVIEW), "paper_notional": 1_000_000.0}
        options.update(overrides)
        return BRIDGE.build(root or self.run_root, **options)

    def test_a_fabricated_campaign_is_refused_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = build_campaign(Path(tmp) / "campaign")
            with self.assertRaisesRegex(LabError, "BATTLE_SOURCE_UNVERIFIED"):
                self._build(root)

    def test_a_tampered_stage_result_is_refused(self):
        tampered = self.root / "tampered"
        shutil.copytree(self.run_root, tampered)
        result_path = tampered / "confirmation" / "EXP-A" / "temper" / "result.json"
        value = json.loads(result_path.read_text(encoding="utf-8"))
        value["analysis"]["daily_returns"][0]["return"] += 0.25
        result_path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n",
                               encoding="utf-8")
        with self.assertRaisesRegex(LabError, "BATTLE_SOURCE_UNVERIFIED"):
            self._build(tampered, anchor_limitation="Synthetic demo; no owner key in test")

    def test_an_unverified_anchor_needs_a_recorded_limitation(self):
        with self.assertRaisesRegex(LabError, "BATTLE_SOURCE_UNANCHORED"):
            self._build()
        strategy, bindings = self._build(
            anchor_limitation="Synthetic demo; no owner key in test")
        self.assertEqual(bindings["checks"]["source_verification"], "VERIFIED")
        self.assertEqual(bindings["checks"]["anchor"], "UNANCHORED")
        self.assertEqual(bindings["checks"]["anchor_limitation"],
                         "Synthetic demo; no owner key in test")
        self.assertEqual(bindings["inputs"]["source_verification"], True)
        self.assertEqual(BRIDGE.verify(self.run_root, strategy, bindings)["status"],
                         "VERIFIED")

    def test_freeze_records_the_source_binding_beside_the_state(self):
        strategy, bindings = self._build(
            anchor_limitation="Synthetic demo; no owner key in test")
        ledger_path = self.root / "source-ledger" / "battle.jsonl"
        frozen = BRIDGE.freeze(ledger_path, strategy, bindings)
        rows = L.Ledger(ledger_path).load()
        source = next(row["record"]["source"] for row in rows
                      if row["record"].get("kind") == "STRATEGY_SOURCE")
        self.assertEqual(source["campaign_id"], "LAB-DEMO-001")
        self.assertEqual(source["strategy_state_hash"], frozen["strategy_state_hash"])
        self.assertEqual(source["claim_grade"], "EXPLORATORY")
        self.assertEqual(source["anchor"], "UNANCHORED")
        self.assertEqual(source["anchor_limitation"],
                         "Synthetic demo; no owner key in test")


class LedgerIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "battle.jsonl"

    def test_two_threads_append_distinct_sequences(self):
        ledger = L.Ledger(self.path)
        errors = []

        def write(name):
            try:
                ledger.append({"kind": "FORECAST", "forecast": _v1_forecast(name)})
            except Exception as error:  # pragma: no cover - only on a failed race
                errors.append(error)

        threads = [threading.Thread(target=write, args=(name,)) for name in ("A", "B")]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        rows = ledger.load()
        self.assertEqual(sorted(row["seq"] for row in rows), [0, 1])
        self.assertEqual(len(rows), 2)
        self.assertEqual(ledger.status()["pending"], 2)

    def test_a_family_cannot_mix_two_strategy_states(self):
        first = make_strategy()
        second = deepcopy(first)
        second["strategy_id"] = "BTS-TEST-002"
        ledger = L.Ledger(self.path)
        one = ledger.freeze_strategy(first)["record"]["strategy_state_hash"]
        two = ledger.freeze_strategy(second)["record"]["strategy_state_hash"]
        forecast_one = make_forecast(forecast_id="BTL-MIX-1", family_id="BTF-MIX",
                                     family_size=2, strategy_state_hash=one)
        ledger.freeze(forecast_one)
        forecast_two = make_forecast(forecast_id="BTL-MIX-2", family_id="BTF-MIX",
                                     family_size=2, strategy_state_hash=two)
        with self.assertRaisesRegex(C.BattleError, "FAMILY_MIXED"):
            ledger.freeze(forecast_two)
        self.assertNotEqual(C.forecast_family_key(forecast_one),
                            C.forecast_family_key(forecast_two))

    def test_a_revision_after_stop_cannot_resume_accrual(self):
        strategy = make_strategy()
        ledger = L.Ledger(self.path)
        frozen = ledger.freeze_strategy(strategy)
        state_hash = frozen["record"]["strategy_state_hash"]
        ledger.record_monitoring(state_hash, "b" * 64, {
            "schema": MONITORING_SCHEMA, "strategy_state_hash": state_hash,
            "paper_result_sha256": "b" * 64, "decision": "STOP_ACCRUAL",
            "authorises": []})
        revised = deepcopy(strategy)
        revised["supersedes"] = state_hash
        revised["revision_reason"] = "A larger sample would not lift a stop."
        with self.assertRaisesRegex(C.BattleError, "ACCRUAL_STOPPED"):
            ledger.freeze_strategy(revised)


class AdvisoryAndMonitoringTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _feedback(self):
        return {"evidence": {"strategy_state_hash": "a" * 64},
                "classification": "PROSPECTIVE_DETERIORATION_SIGNAL",
                "lesson": "The forward path was worse than the frozen expectation."}

    def test_jev_does_not_infer_confirmed_from_a_hash(self):
        strategy = make_strategy()
        record = FB.jev_record(strategy, self._feedback())
        self.assertEqual(record["design"]["confirmation"], "UNVERIFIED")
        explicit = FB.jev_record(strategy, self._feedback(),
                                 confirmation_status="CONFIRMED")
        self.assertEqual(explicit["design"]["confirmation"], "CONFIRMED")
        for status in ("SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE",
                       "EVIDENCE_AGAINST_DECLARED_MAGNITUDE", "MAGNITUDE_UNCERTAIN"):
            self.assertEqual(FB.jev_record(strategy, self._feedback(),
                                           confirmation_status=status)["design"]["confirmation"],
                             status)
        with self.assertRaisesRegex(C.BattleError, "JEV_CONFIRMATION_STATUS"):
            FB.jev_record(strategy, self._feedback(), confirmation_status="MAYBE")

    def test_a_boundary_crossing_is_an_alert_not_significance(self):
        strategy = make_strategy()
        assessment = M.finalise(M.assess(strategy, paper_for(strategy, days=20)))
        self.assertTrue(assessment["alert_only"])
        self.assertEqual(assessment["significance"], "NOT_CLAIMED")
        self.assertEqual(assessment["boundary_interpretation"], "ALERT_NOT_SIGNIFICANCE")
        self.assertEqual(assessment["dependence_mode"], "DESCRIPTIVE_DEFERRED")
        self.assertEqual(assessment["decision"], "STOP_ACCRUAL")


if __name__ == "__main__":
    unittest.main()

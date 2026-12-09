"""Synthetic forward-ledger tests. No market feed, capital or order."""
import tempfile
import unittest
from pathlib import Path

from src.research.battle_v1 import ledger as L


def forecast():
    return {"schema": L.FORECAST_SCHEMA, "forecast_id": "BTL-TEST-001", "fixture": "SYNTHETIC", "subject": "synthetic subject",
            "frozen_at_utc": "2026-01-01T12:00:00+00:00", "as_of": "2026-01-01", "horizon_end": "2026-01-31",
            "forecast": 0.02, "source_sha256": "a" * 64, "notes": "Synthetic only.", "authorises": []}


class BattleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "ledger.jsonl"

    def test_freeze_elapsed_observation_and_metrics(self):
        ledger = L.Ledger(self.path)
        ledger.freeze(forecast())
        self.assertEqual(ledger.status()["pending"], 1)
        with self.assertRaisesRegex(L.BattleError, "HORIZON_NOT_ELAPSED"):
            ledger.observe("BTL-TEST-001", 0.03, "2026-01-15T12:00:00+00:00", "b" * 64)
        with self.assertRaisesRegex(L.BattleError, "HORIZON_NOT_ELAPSED"):
            ledger.observe("BTL-TEST-001", 0.03, "2026-01-31T23:59:59+00:00", "b" * 64)
        ledger.observe("BTL-TEST-001", 0.03, "2026-02-01T12:00:00+00:00", "b" * 64)
        status = ledger.status()
        self.assertEqual(status["metrics"]["count"], 1)
        self.assertAlmostEqual(status["metrics"]["bias"], 0.01)
        self.assertEqual(status["authorises"], [])

    def test_duplicate_and_backdated_freeze_refused(self):
        ledger = L.Ledger(self.path)
        ledger.freeze(forecast())
        with self.assertRaisesRegex(L.BattleError, "FORECAST_ID_EXISTS"):
            ledger.freeze(forecast())
        bad = forecast(); bad["forecast_id"] = "BTL-TEST-002"; bad["frozen_at_utc"] = "2026-01-02T12:00:00+00:00"
        with self.assertRaisesRegex(L.BattleError, "FROZEN_AFTER_AS_OF"):
            ledger.freeze(bad)

    def test_live_backfill_is_refused(self):
        bad = forecast(); bad["fixture"] = "LIVE"; bad["as_of"] = "2020-01-01"
        bad["frozen_at_utc"] = "2020-01-01T12:00:00+00:00"
        with self.assertRaisesRegex(L.BattleError, "LIVE_FORECAST_NOT_CURRENT"):
            L.Ledger(self.path).freeze(bad)

    def test_tamper_and_second_observation_refused(self):
        ledger = L.Ledger(self.path)
        ledger.freeze(forecast())
        ledger.observe("BTL-TEST-001", 0.03, "2026-02-01T12:00:00+00:00", "b" * 64)
        with self.assertRaisesRegex(L.BattleError, "ALREADY_OBSERVED"):
            ledger.observe("BTL-TEST-001", 0.04, "2026-02-02T12:00:00+00:00", "c" * 64)
        raw = self.path.read_bytes()
        self.path.write_bytes(raw.replace(b"Synthetic only.", b"Synthetic edit."))
        with self.assertRaisesRegex(L.BattleError, "TAMPERED"):
            ledger.load()
        self.path.write_bytes(raw)


if __name__ == "__main__":
    unittest.main()

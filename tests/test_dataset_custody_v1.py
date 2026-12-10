"""Dataset-level custody: one record per source version, create-once, rights."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import pit
from src.research.quarry_v1 import dataset_custody as DC


def record(**over):
    value = {
        "schema": DC.SCHEMA, "custody_id": "PANEL-1@001",
        "dataset_id": "PANEL-1", "version": "001",
        "vendor": {"name": "Vendor", "product": "US daily panel", "delivery": "PUBLIC_FILE"},
        "licence": {"name": "Vendor personal licence", "access": "PERSONAL_SUBSCRIPTION",
                    "use": "RESEARCH_NON_COMMERCIAL", "redistribution": "NOT_PERMITTED",
                    "users": "ONE_NAMED_OWNER", "terms_url": "https://example.invalid/terms",
                    "terms_checked_at": "2026-12-10", "terms_sha256": "UNKNOWN"},
        "coverage": {"start": "1998-01-01", "end": "2026-12-01", "frequency": "DAILY",
                     "entities": 21000, "delisted_included": True,
                     "point_in_time": "AS_REPORTED",
                     "revision_policy": "Vendor publishes one vintage per filing; revisions replace."},
        "receipt": {"received_at": "2026-12-10T09:00:00+00:00", "bytes": 4096,
                    "sha256": "a" * 64, "extract_name": "panel.csv"},
        "limitations": ["Population completeness not established."],
        "authorises": [],
    }
    value.update(over)
    return value


def dates(count=20):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def panel_inputs(days):
    prices = ["date,entity,sec_id,price,available_at,ingested_at"]
    master = ["entity,sec_id,symbol,valid_from,valid_to"]
    for entity in ("A", "B"):
        master.append(f"{entity},S{entity},{entity},{days[0]},OPEN")
        for when in days:
            prices.append(f"{when},{entity},S{entity},100.000000,{when},{when}")
    return {"prices": "\n".join(prices) + "\n", "security_master": "\n".join(master) + "\n"}


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_record_verify_and_rights(self):
        result = DC.create(record(), self.root / "custody.json")
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["custody_id"], "PANEL-1@001")
        self.assertTrue(result["usable"])
        self.assertFalse(result["certifies_vendor_completeness"])
        self.assertEqual(result["record_sha256"], hashlib.sha256(
            (self.root / "custody.json").read_bytes()).hexdigest())

    def test_create_once(self):
        DC.create(record(), self.root / "custody.json")
        with self.assertRaisesRegex(Exception, "CUSTODY_EXISTS"):
            DC.create(record(), self.root / "custody.json")

    def test_non_canonical_bytes_refused(self):
        path = self.root / "custody.json"
        path.write_text(json.dumps(record(), indent=2), encoding="utf-8")
        with self.assertRaisesRegex(Exception, "CUSTODY_CANONICAL_FORM"):
            DC.verify(path)

    def test_prohibited_use_is_recorded_not_hidden(self):
        value = record(licence={**record()["licence"], "use": "NOT_PERMITTED"})
        result = DC.create(value, self.root / "custody.json")
        self.assertFalse(result["usable"])
        self.assertEqual(result["licence"]["use"], "NOT_PERMITTED")

    def test_missing_fields_refused(self):
        for broken in ("vendor", "licence", "coverage", "receipt"):
            value = record()
            value.pop(broken)
            with self.assertRaises(Exception):
                DC.create(value, self.root / f"{broken}.json")

    def test_terms_check_date_required(self):
        value = record(licence={**record()["licence"], "terms_checked_at": "UNKNOWN"})
        with self.assertRaisesRegex(Exception, "TERMS_CHECKED_AT"):
            DC.create(value, self.root / "custody.json")

    def test_custody_id_must_bind_dataset_and_version(self):
        with self.assertRaisesRegex(Exception, "CUSTODY_ID"):
            DC.create(record(custody_id="WRONG@001"), self.root / "custody.json")

    def test_dataset_manifest_binds_the_record(self):
        DC.create(record(), self.root / "custody.json")
        days = dates()
        folder = self.root / "build"
        folder.mkdir()
        for key, text in panel_inputs(days).items():
            (folder / f"{key}.csv").write_text(text, encoding="utf-8")
        spec = {
            "schema": pit.SPEC_SCHEMA, "dataset_id": "PANEL-1", "version": "001",
            "fixture": "LICENSED",
            "source": {"kind": "LICENSED_VENDOR", "name": "Vendor",
                       "licence": "Vendor personal licence", "received_at": "2026-12-10"},
            "columns": {"date": "date", "entity": "entity", "price": "price",
                        "available_at": "available_at"},
            "universe": {"description": "test", "survivorship": "POINT_IN_TIME"},
            "inputs": {key: f"{key}.csv" for key in panel_inputs(days)},
            "custody": {"record": "../custody.json"},
            "policy": {"schema": pit.POLICIES[0], "decision_clock": "INGESTED_AT",
                       "delisting": "DECLARED_ABSENT", "feature_lag_days": 1,
                       "target_horizon_rows": 1, "adjust_prices": True,
                       "minimum_entities": 2, "minimum_history_days": 5,
                       "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
                       "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0},
            "known_defects": ["Synthetic test only."],
        }
        (folder / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        manifest, path = pit.build(folder / "spec.json", folder / "out")
        self.assertEqual(manifest["custody"]["custody_id"], "PANEL-1@001")
        self.assertEqual(pit.verify(path)["status"], "VERIFIED")
        copied = path.parent / "custody.json"
        copied.write_text(copied.read_text(encoding="utf-8").replace("21000", "22000"),
                          encoding="utf-8")
        with self.assertRaisesRegex(LabError, "CUSTODY_RECORD_CHANGED"):
            pit.verify(path)


if __name__ == "__main__":
    unittest.main()

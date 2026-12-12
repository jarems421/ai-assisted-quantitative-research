"""Data source catalogue and bounded acquisition receipts."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.research.lab_v1 import LabError
from src.research.lab_v1 import acquire as A
from src.research.lab_v1 import sources as S


class SourceTests(unittest.TestCase):
    def test_catalogue_is_stable_and_declares_every_field(self):
        first = S.catalogue()
        second = S.catalogue()
        self.assertEqual(first, second)
        self.assertEqual(first["schema"], S.SCHEMA)
        ids = [row["id"] for row in first["sources"]]
        self.assertEqual(ids, sorted(ids))
        for row in first["sources"]:
            self.assertIn(row["access"], S.ACCESS)
            self.assertTrue(row["hosts"] or row["access"] in
                            ("INSTITUTIONAL", "OWNER_EXTRACT", "PERSONAL_PAID"))

    def test_stopped_and_excluded_routes_are_never_usable(self):
        with self.assertRaisesRegex(LabError, "SOURCE_STOPPED"):
            S.require("STOOQ")
        with self.assertRaisesRegex(LabError, "SOURCE_EXCLUDED_UNLICENSED"):
            S.require("YAHOO_FINANCE_CHART")
        self.assertNotIn("STOOQ", S.catalogue()["usable"])
        self.assertNotIn("YAHOO_FINANCE_CHART", S.catalogue()["usable"])

    def test_coverage_names_what_can_supply_a_capability(self):
        report = S.coverage_report(["DELISTING_RETURNS"])
        self.assertTrue(report["complete"])
        self.assertIn("CRSP_WRDS", [row["source_id"] for row in
                                    report["routes"]["DELISTING_RETURNS"]])
        prices = S.coverage_report(["PRICES"])["routes"]["PRICES"]
        self.assertNotIn("STOOQ", [row["source_id"] for row in prices])
        self.assertNotIn("YAHOO_FINANCE_CHART", [row["source_id"] for row in prices])

    def test_owner_extract_is_the_flexible_route(self):
        entry = S.require("OWNER_VENDOR_EXTRACT")
        self.assertEqual(entry["access"], "OWNER_EXTRACT")
        self.assertIn("DELISTING_RETURNS", entry["capabilities"])

    def test_unknown_source_refused(self):
        with self.assertRaisesRegex(LabError, "SOURCE_UNKNOWN"):
            S.get("NOT_A_SOURCE")


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {
            "RESEARCH_OS_CONTACT": "test@example.org", "TEST_KEY": "topsecret"}, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def fetch(self, source, url, body, *, name="out", max_bytes=A.MAX_BYTES, **kw):
        out = self.root / name
        opener = lambda request, timeout: A._Body(
            200, {"Content-Type": "application/json"}, body)
        return A.fetch(source, url, out, opener=opener, max_bytes=max_bytes, **kw)

    def test_receipt_binds_bytes_and_verifies(self):
        body = b'{"ok": true}'
        receipt, path = self.fetch("SEC_EDGAR_API",
                                   A.sec_submissions_url("320193"), body, name="one")
        self.assertEqual(receipt["sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(receipt["bytes"], len(body))
        verified = A.verify(path)
        self.assertEqual(verified["sha256"], receipt["sha256"])
        self.assertNotIn("test@example.org", path.read_text(encoding="utf-8"))
        self.assertTrue(receipt["identity_declared"])

    def test_changed_body_is_refused(self):
        _, path = self.fetch("SEC_EDGAR_API", A.sec_submissions_url("320193"),
                             b"one", name="one")
        (path.parent / "body.bin").write_bytes(b"two")
        with self.assertRaisesRegex(LabError, "ACQUISITION_(BYTES|HASH)"):
            A.verify(path)

    def test_sec_needs_a_contact(self):
        with patch.dict(os.environ, {"RESEARCH_OS_CONTACT": ""}, clear=False):
            with self.assertRaisesRegex(LabError, "UA_CONTACT"):
                self.fetch("SEC_EDGAR_API", A.sec_submissions_url("320193"), b"x")

    def test_host_and_scheme_are_refused(self):
        with self.assertRaisesRegex(LabError, "ACQUISITION_HOST_REFUSED"):
            self.fetch("SEC_EDGAR_API", "https://evil.example/x.json", b"x")
        with self.assertRaisesRegex(LabError, "HTTPS_ONLY"):
            self.fetch("SEC_EDGAR_API", "http://data.sec.gov/x.json", b"x")
        with self.assertRaisesRegex(LabError, "URL_CREDENTIAL"):
            self.fetch("SEC_EDGAR_API", "https://user:pass@data.sec.gov/x.json", b"x")

    def test_stopped_source_is_refused_before_a_call(self):
        called = []
        with self.assertRaisesRegex(LabError, "SOURCE_STOPPED"):
            A.fetch("STOOQ", "https://stooq.com/q/d/l/?s=aaq.us", self.root / "x",
                    opener=lambda *a, **k: called.append(1))
        self.assertEqual(called, [])

    def test_http_error_writes_a_refusal_receipt(self):
        out = self.root / "denied"
        opener = lambda request, timeout: A._Body(403, {}, b"")
        with self.assertRaisesRegex(LabError, "ACQUISITION_HTTP_403"):
            A.fetch("SEC_EDGAR_API", A.sec_submissions_url("320193"), out,
                    opener=opener)
        receipt = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["outcome"], "HTTP_403")
        self.assertIsNone(receipt["body"])

    def test_size_stop_stores_no_body(self):
        out = self.root / "big"
        opener = lambda request, timeout: A._Body(200, {}, b"0123456789")
        with self.assertRaisesRegex(LabError, "ACQUISITION_SIZE_STOP"):
            A.fetch("SEC_EDGAR_API", A.sec_submissions_url("320193"), out,
                    opener=opener, max_bytes=4)
        receipt = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["outcome"], "SIZE_STOP")
        self.assertFalse((out / "body.bin").exists())

    def test_empty_success_body_is_a_refusal(self):
        out = self.root / "empty"
        opener = lambda request, timeout: A._Body(200, {}, b"")
        with self.assertRaisesRegex(LabError, "ACQUISITION_EMPTY_BODY"):
            A.fetch("SEC_EDGAR_API", A.sec_submissions_url("320193"), out,
                    opener=opener)
        receipt = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["outcome"], "EMPTY_BODY")
        self.assertFalse((out / "body.bin").exists())

    def test_verify_rechecks_the_host_and_body_path(self):
        out = self.root / "tamper"
        opener = lambda request, timeout: A._Body(200, {}, b"{}")
        _, path = A.fetch("SEC_EDGAR_API", A.sec_submissions_url("320193"), out,
                          opener=opener)
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt["host"] = "evil.example"
        path.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "ACQUISITION_HOST_MISMATCH"):
            A.verify(path)
        receipt["host"] = "data.sec.gov"
        receipt["body"] = "../body.bin"
        path.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "ACQUISITION_BODY_PATH"):
            A.verify(path)

    def test_secret_query_is_redacted_and_never_recorded(self):
        out = self.root / "alpha"
        opener = lambda request, timeout: A._Body(200, {}, b'{"ok": true}')
        receipt, path = A.fetch("ALPHA_VANTAGE", A.alpha_vantage_url("TEST"), out,
                                opener=opener, credential_env="TEST_KEY",
                                secret_query="apikey")
        self.assertNotIn("topsecret", path.read_text(encoding="utf-8"))
        self.assertIn("REDACTED", receipt["url"])
        self.assertTrue(receipt["credential_sent"])

    def test_missing_credential_refuses_before_a_call(self):
        with patch.dict(os.environ, {"MISSING_KEY": ""}, clear=False):
            with self.assertRaisesRegex(LabError, "CREDENTIAL_MISSING"):
                A.fetch("ALPHA_VANTAGE", A.alpha_vantage_url("TEST"),
                        self.root / "x", credential_env="MISSING_KEY",
                        secret_query="apikey")

    def test_plan_performs_no_call(self):
        plan = A.plan("SEC_EDGAR_API", A.sec_companyconcept_url("320193", "us-gaap", "Revenues"))
        self.assertEqual(plan["method"], "GET")
        self.assertEqual(plan["host"], "data.sec.gov")
        self.assertEqual(plan["limits"]["attempts"], 1)
        self.assertIn("User-Agent", plan["headers"])

    def test_exact_url_builders(self):
        self.assertEqual(A.sec_cik("320193"), "0000320193")
        self.assertEqual(A.sec_submissions_url("320193"),
                         "https://data.sec.gov/submissions/CIK0000320193.json")
        self.assertEqual(A.sec_financial_statement_url(2024, 1),
                         "https://www.sec.gov/files/dera/data/financial-statement-data-sets/2024q1.zip")


if __name__ == "__main__":
    unittest.main()

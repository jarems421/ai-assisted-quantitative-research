"""Deterministic adapters from retained acquisition bytes to declared tables."""
from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from src.research.lab_v1 import LabError
from src.research.lab_v1 import acquire as A
from src.research.lab_v1 import ingest as I


def companyconcept(units):
    return json.dumps({
        "cik": 1, "taxonomy": "us-gaap", "tag": "Revenues", "units": units,
    }).encode()


def fsds_zip(*, tag="Revenues", unit="USD"):
    sub = (
        "adsh\tcik\tname\tform\tperiod\tfiled\taccepted\n"
        "0000000001-24-000001\t1\tTest Co\t10-K\t20231231\t20240301\t20240301160000\n"
        "0000000001-24-000002\t2\tOther Co\t10-Q\t20240331\t20240501\t20240501160000\n"
    )
    num = (
        "adsh\ttag\tversion\tddate\tqtrs\tuom\tvalue\n"
        f"0000000001-24-000001\t{tag}\tus-gaap/2023\t20231231\t4\t{unit}\t1000\n"
        f"0000000001-24-000002\t{tag}\tus-gaap/2024\t20240331\t1\t{unit}\t250\n"
        "0000000001-24-000001\tAssets\tus-gaap/2023\t20231231\t0\tUSD\t5000\n"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("sub.txt", sub)
        archive.writestr("num.txt", num)
    return buffer.getvalue()


ALPHA = json.dumps({
    "Meta Data": {"2. Symbol": "TEST"},
    "Time Series (Daily)": {
        "2024-01-03": {"4. close": "11", "5. adjusted close": "10",
                       "6. volume": "100", "7. dividend amount": "0.50",
                       "8. split coefficient": "1.0"},
        "2024-01-02": {"4. close": "10", "5. adjusted close": "10",
                       "6. volume": "90", "7. dividend amount": "0.0000",
                       "8. split coefficient": "1.0"},
        "2024-01-04": {"4. close": "5", "5. adjusted close": "5",
                       "6. volume": "50", "7. dividend amount": "0.0000",
                       "8. split coefficient": "2.0"},
    },
}).encode()

FRED = json.dumps({"observations": [
    {"date": "2024-01-01", "value": "1.5", "realtime_start": "2024-01-05"},
    {"date": "2024-01-02", "value": ".", "realtime_start": "2024-01-05"},
    {"date": "2024-01-03", "value": "1.7"},
]}).encode()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {
            "RESEARCH_OS_CONTACT": "test@example.org", "TEST_KEY": "topsecret"}, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def receipt(self, source, url, body, name="raw", **kw):
        out = self.root / name
        opener = lambda request, timeout: A._Body(200, {}, body)
        return A.fetch(source, url, out, opener=opener, **kw)[1]

    def sec_receipt(self, body, name="raw"):
        return self.receipt("SEC_EDGAR_API",
                            A.sec_companyconcept_url("1", "us-gaap", "Revenues"),
                            body, name=name)

    def rows(self, manifest, table):
        path = I.table_path(manifest, table)
        lines = path.read_text(encoding="utf-8").splitlines()
        return lines[0].split(","), [line.split(",") for line in lines[1:]]


class CompanyConceptTests(Base):
    def test_vintages_and_restatement_count(self):
        body = companyconcept({"USD": [
            {"end": "2023-12-31", "val": 1000, "accn": "a1", "form": "10-K",
             "filed": "2024-02-01"},
            {"end": "2023-12-31", "val": 1100, "accn": "a2", "form": "10-K/A",
             "filed": "2024-03-01"},
            {"end": "2022-12-31", "val": 900, "accn": "a0", "form": "10-K",
             "filed": "2023-02-01"},
        ]})
        manifest, path = I.derive(self.sec_receipt(body), "SEC_COMPANYCONCEPT_FUNDAMENTALS",
                                  self.root / "one", options={"entity": "CIK0000000001",
                                                              "unit": "USD"})
        self.assertEqual(I.verify(path)["status"], "VERIFIED")
        header, rows = self.rows(path, "fundamentals")
        self.assertEqual(header, ["entity", "period_end", "published_at", "vintage", "value"])
        self.assertEqual(len(rows), 3)
        self.assertEqual(manifest["facts"]["restated_periods"], 1)
        self.assertEqual(rows[0][1], "2022-12-31")
        self.assertEqual(rows[-1][2], "2024-03-02")
        self.assertEqual(manifest["facts"]["published_clock"], "NEXT_DAY_AFTER_FILED")

    def test_conflicting_duplicate_is_refused_not_used(self):
        body = companyconcept({"USD": [
            {"end": "2023-12-31", "val": 1000, "accn": "a1", "filed": "2024-02-01"},
            {"end": "2023-12-31", "val": 1001, "accn": "a2", "filed": "2024-02-01"},
        ]})
        manifest, _ = I.derive(self.sec_receipt(body), "SEC_COMPANYCONCEPT_FUNDAMENTALS",
                               self.root / "two", options={"entity": "CIK0000000001",
                                                           "unit": "USD"})
        codes = [row["code"] for row in manifest["refusals"]]
        self.assertIn("SEC_AMBIGUOUS_VINTAGE", codes)
        self.assertEqual(manifest["facts"]["rows"], 1)

    def test_missing_unit_refused(self):
        with self.assertRaisesRegex(LabError, "INGEST_SEC_UNIT"):
            I.derive(self.sec_receipt(companyconcept({"EUR": []})),
                     "SEC_COMPANYCONCEPT_FUNDAMENTALS", self.root / "three",
                     options={"entity": "E", "unit": "USD"})

    def test_unknown_option_refused(self):
        with self.assertRaisesRegex(LabError, "INGEST_OPTION_UNKNOWN"):
            I.derive(self.sec_receipt(companyconcept({"USD": []})),
                     "SEC_COMPANYCONCEPT_FUNDAMENTALS", self.root / "four",
                     options={"entity": "E", "unit": "USD", "colour": "red"})

    def test_source_mismatch_refused(self):
        alpha = A.alpha_vantage_url("TEST")
        receipt = self.receipt("ALPHA_VANTAGE", alpha, ALPHA, name="alpha",
                               credential_env="TEST_KEY", secret_query="apikey")
        with self.assertRaisesRegex(LabError, "INGEST_SOURCE_MISMATCH"):
            I.derive(receipt, "SEC_COMPANYCONCEPT_FUNDAMENTALS", self.root / "five",
                     options={"entity": "E", "unit": "USD"})

    def test_changed_table_is_refused(self):
        manifest, path = I.derive(self.sec_receipt(companyconcept({"USD": [
            {"end": "2023-12-31", "val": 1, "accn": "a", "filed": "2024-01-01"},
        ]})), "SEC_COMPANYCONCEPT_FUNDAMENTALS", self.root / "six",
            options={"entity": "CIK0000000001", "unit": "USD"})
        table = I.table_path(path, "fundamentals")
        table.write_text("entity,period_end,published_at,vintage,value\nE,2023-12-31,2024-01-01,a,2\n",
                         encoding="utf-8")
        with self.assertRaisesRegex(LabError, "DERIVATION_TABLE_CHANGED"):
            I.verify(path)


class FsdsTests(Base):
    def test_quarter_builds_fundamentals_and_filings(self):
        receipt = self.receipt("SEC_FINANCIAL_STATEMENT_DATASETS",
                               A.sec_financial_statement_url(2024, 1), fsds_zip())
        manifest, path = I.derive(receipt, "SEC_FSDS_FUNDAMENTALS", self.root / "q1",
                                  options={"tag": "Revenues", "unit": "USD", "qtrs": 4})
        self.assertEqual(I.verify(path)["status"], "VERIFIED")
        _, fundamentals = self.rows(path, "fundamentals")
        self.assertEqual(len(fundamentals), 1)
        self.assertEqual(fundamentals[0][2], "2024-03-02")
        self.assertEqual(manifest["facts"]["qtrs"], 4)
        self.assertEqual(manifest["facts"]["published_clock"],
                         "NEXT_DAY_AFTER_ACCEPTANCE")
        _, filings = self.rows(path, "filings")
        self.assertEqual(len(filings), 2)
        self.assertEqual(manifest["facts"]["entities"], 1)

    def test_no_matching_tag_is_a_refusal(self):
        receipt = self.receipt("SEC_FINANCIAL_STATEMENT_DATASETS",
                               A.sec_financial_statement_url(2024, 1),
                               fsds_zip(tag="Other"), name="no-tag")
        with self.assertRaisesRegex(LabError, "INGEST_NO_ROWS"):
            I.derive(receipt, "SEC_FSDS_FUNDAMENTALS", self.root / "none",
                     options={"tag": "Revenues", "unit": "USD", "qtrs": 4})


class AlphaTests(Base):
    def test_prices_splits_and_dividends(self):
        receipt = self.receipt("ALPHA_VANTAGE", A.alpha_vantage_url("TEST"), ALPHA,
                               credential_env="TEST_KEY", secret_query="apikey")
        manifest, path = I.derive(receipt, "ALPHA_VANTAGE_DAILY", self.root / "alpha",
                                  options={"symbol": "TEST", "retrieved_at": "2024-02-01"})
        self.assertEqual(I.verify(path)["status"], "VERIFIED")
        _, prices = self.rows(path, "prices")
        self.assertEqual(len(prices), 3)
        self.assertEqual(prices[0][0], "2024-01-02")
        self.assertEqual(prices[0][3], "10")
        _, actions = self.rows(path, "corporate_actions")
        self.assertEqual(actions, [["TEST", "2024-01-04", "2"]])
        _, dividends = self.rows(path, "distributions")
        self.assertEqual(dividends, [["TEST", "2024-01-03", "0.5"]])
        _, master = self.rows(path, "security_master")
        self.assertEqual(master[0], ["TEST", "TEST", "TEST", "2024-01-02", ""])
        self.assertIn("No delisting date", " ".join(manifest["limitations"]))

    def test_error_message_refused(self):
        body = json.dumps({"Error Message": "invalid API call"}).encode()
        receipt = self.receipt("ALPHA_VANTAGE", A.alpha_vantage_url("TEST"), body,
                               name="bad-alpha", credential_env="TEST_KEY",
                               secret_query="apikey")
        with self.assertRaisesRegex(LabError, "INGEST_ALPHA_REFUSED"):
            I.derive(receipt, "ALPHA_VANTAGE_DAILY", self.root / "bad",
                     options={"symbol": "TEST", "retrieved_at": "2024-02-01"})


class FredTests(Base):
    def test_realtime_clock_used(self):
        receipt = self.receipt("FRED_ALFRED", A.fred_series_url("DGS10"), FRED,
                               credential_env="TEST_KEY", secret_query="api_key")
        manifest, path = I.derive(receipt, "FRED_SERIES", self.root / "fred",
                                  options={"series_id": "DGS10"})
        self.assertEqual(I.verify(path)["status"], "VERIFIED")
        header, rows = self.rows(path, "features")
        self.assertEqual(header, ["date", "entity", "series", "value", "available_at"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][4], "2024-01-06")
        self.assertEqual(rows[1][4], "2024-01-04")
        self.assertTrue(manifest["facts"]["vintage_clock"])

    def test_declared_lag_without_realtime(self):
        body = json.dumps({"observations": [
            {"date": "2024-01-01", "value": "1.5"}]}).encode()
        receipt = self.receipt("FRED_ALFRED", A.fred_series_url("DGS10"), body,
                               name="lag", credential_env="TEST_KEY",
                               secret_query="api_key")
        manifest, path = I.derive(receipt, "FRED_SERIES", self.root / "lag-out",
                                  options={"series_id": "DGS10",
                                           "publication_lag_days": 3})
        _, rows = self.rows(path, "features")
        self.assertEqual(rows[0][4], "2024-01-04")
        self.assertFalse(manifest["facts"]["vintage_clock"])
        self.assertEqual(manifest["facts"]["clock_adjustment_days"], 1)


class AdapterShapeTests(unittest.TestCase):
    def test_every_adapter_is_declared_with_a_source(self):
        value = I.schemas()
        self.assertTrue(value["adapters"])
        for row in value["adapters"]:
            self.assertIn(row["source"], __import__(
                "src.research.lab_v1.sources", fromlist=["SOURCES"]).SOURCES)


if __name__ == "__main__":
    unittest.main()

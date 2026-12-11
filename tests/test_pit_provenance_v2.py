"""PIT dataset V003: bound provenance, corrected as-of join, V003 quality.

The V002 dataset is frozen. These tests build the V003 path and prove the
findings S05-F01..F09 at the dataset layer:

* a synthetic panel cannot be relabelled PUBLIC or LICENSED;
* a non-synthetic class needs a matching custody record;
* a LIVE class needs a licence reference and a terms hash;
* an older period restated later cannot override a newer period;
* DECLARED_ABSENT builds with WARN and a declared imputation policy;
* MISSINGNESS is measured per listing window;
* a total-return panel names the distributions that entered the return;
* the delisting return is part of the forward return and the target;
* a raw-price-only panel is refused for a return study.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import eligibility, pit
from src.research.quarry_v1 import dataset_custody as DC
from tests import pit_fixtures_v002 as F

ENTITIES = ("A", "B", "C")
HEADER = "date,entity,sec_id,price,available_at,ingested_at"
TERMS = "a" * 64
EXTRACT = "b" * 64


def days(count=20):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def prices(dates, *, stop_a=None, starts=None):
    starts = starts or {}
    lines = [HEADER]
    for entity in ENTITIES:
        price = 100.0
        for index in range(starts.get(entity, 0), len(dates)):
            if entity == "A" and stop_a is not None and index > stop_a:
                break
            when = dates[index]
            lines.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
            price *= 1.001
    return "\n".join(lines) + "\n"


def master(dates, *, starts=None):
    starts = starts or {}
    lines = ["entity,sec_id,symbol,valid_from,valid_to"]
    for entity in ENTITIES:
        lines.append(f"{entity},S{entity},{entity},{dates[starts.get(entity, 0)]},OPEN")
    return "\n".join(lines) + "\n"


def fundamentals(*, restated_old=False):
    lines = ["entity,period_end,published_at,vintage,value"]
    for entity in ENTITIES:
        lines.append(f"{entity},2020-09-30,2020-11-14,ORIGINAL,1.000000")
        lines.append(f"{entity},2020-12-31,2020-12-31,ORIGINAL,2.000000")
    if restated_old:
        # A later restatement of an OLDER period. It must not replace the newer
        # 2020-12-31 period once it is published.
        lines.append("A,2020-09-30,2021-01-10,RESTATED,9.000000")
    return "\n".join(lines) + "\n"


def distributions():
    return "entity,ex_date,distribution\n"


def custody_file(folder, *, terms_sha256=TERMS, licence_name="Public Domain Terms",
                 vendor_name="Example Vendor", dataset_id="PIT-V003", version="001"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    value = {
        "schema": DC.SCHEMA, "dataset_id": dataset_id, "version": version,
        "vendor": {"name": vendor_name, "product": "Synthetic public extract",
                   "delivery": "PUBLIC_FILE"},
        "licence": {"name": licence_name, "access": "PUBLIC_DOWNLOAD",
                    "use": "RESEARCH_ANY", "redistribution": "PUBLIC_DOMAIN",
                    "users": "PUBLIC", "terms_url": "https://example.test/terms",
                    "terms_checked_at": "2026-12-10", "terms_sha256": terms_sha256},
        "coverage": {"start": "2020-01-01", "end": "2026-12-31", "frequency": "DAILY",
                     "entities": 3, "delisted_included": True,
                     "point_in_time": "VENDOR_SNAPSHOT",
                     "revision_policy": "One vintage per fiscal period; restatements are dated."},
        "receipt": {"received_at": "2026-12-10T00:00:00+00:00", "bytes": 1024,
                    "sha256": EXTRACT, "extract_name": "extract.csv"},
        "limitations": ["Synthetic custody fixture. It certifies no vendor completeness."],
        "authorises": [], "custody_id": f"{dataset_id}@{version}",
    }
    path = folder / "custody.json"
    DC.create(value, path)
    return path


def provenance(*, fixture_class="SYNTHETIC", licence_ref=None, custody_sha256=None,
               vendor=None, extract_sha256=None, terms_sha256=None):
    return {"fixture_class": fixture_class, "licence_ref": licence_ref,
            "custody_sha256": custody_sha256, "vendor": vendor,
            "extract_sha256": extract_sha256, "terms_sha256": terms_sha256}


def spec(inputs, *, fixture="SYNTHETIC", source_kind="SYNTHETIC_FIXTURE",
         licence="SYNTHETIC_ONLY", prov=None, return_basis="PRICE_ONLY",
         policy=None, custody=False):
    limits = {"minimum_entities": 2, "minimum_history_days": 5,
              "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
              "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0,
              "adjust_prices": True, "decision_clock": "INGESTED_AT",
              "delisting": "REQUIRE_RETURN", "feature_lag_days": 1,
              "target_horizon_rows": 1}
    limits.update(policy or {})
    value = {
        "schema": pit.SPEC_SCHEMA_V002, "dataset_id": "PIT-V003", "version": "001",
        "fixture": fixture,
        "source": {"kind": source_kind, "name": "synthetic fixture", "licence": licence,
                   "received_at": "2026-12-10"},
        "columns": {"date": "date", "entity": "entity", "sec_id": "sec_id",
                    "price": "price", "available_at": "available_at"},
        "universe": {"description": "three synthetic entities", "survivorship": "POINT_IN_TIME"},
        "inputs": {name: f"{name}.csv" for name in inputs},
        "policy": limits,
        "known_defects": [],
        "provenance": prov or provenance(fixture_class=pit.FIXTURE_CLASS[fixture]),
        "return_basis": return_basis,
    }
    if custody:
        value["custody"] = {"record": "custody.json"}
    return value


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, inputs, name="out", *, custody=False, **over):
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        for key, text in inputs.items():
            (folder / f"{key}.csv").write_text(text, encoding="utf-8")
        has_custody = custody is not False
        if has_custody:
            custody_file(folder, **(custody if isinstance(custody, dict) else {}))
        value = spec(tuple(inputs), custody=has_custody, **over)
        if has_custody:
            record = (folder / "custody.json").read_bytes()
            prov = value["provenance"]
            prov["custody_sha256"] = prov["custody_sha256"] or hashlib.sha256(record).hexdigest()
            prov["vendor"] = prov["vendor"] or "Example Vendor"
            prov["extract_sha256"] = prov["extract_sha256"] or EXTRACT
            prov["licence_ref"] = prov["licence_ref"] or "Public Domain Terms"
            terms = custody.get("terms_sha256", TERMS) if isinstance(custody, dict) else TERMS
            prov["terms_sha256"] = prov["terms_sha256"] or (terms if terms != "UNKNOWN" else None)
        (folder / "spec.json").write_text(json.dumps(value), encoding="utf-8")
        return pit.build(folder / "spec.json", folder / "dataset")

    def clean(self, return_basis="PRICE_ONLY", **over):
        dates = days()
        inputs = {"prices": prices(dates), "security_master": master(dates),
                  "fundamentals": fundamentals()}
        if return_basis == "TOTAL_RETURN":
            inputs["distributions"] = distributions()
        return self.build(inputs, return_basis=return_basis, **over)

    def table(self, path):
        rows = (path.parent / "panel.csv").read_text(encoding="utf-8").splitlines()
        header = rows[0].split(",")
        return header, {(row.split(",")[0], row.split(",")[1]): row.split(",")
                        for row in rows[1:]}

    def gates(self, path):
        report = json.loads((path.parent / "quality.json").read_text(encoding="utf-8"))
        return report, {gate["id"]: gate for gate in report["gates"]}


class ProvenanceTests(Base):
    def test_synthetic_v003_builds_and_verifies(self):
        manifest, path = self.clean(return_basis="TOTAL_RETURN")
        self.assertEqual(manifest["schema"], pit.SCHEMA_V003)
        self.assertEqual(manifest["provenance"]["fixture_class"], "SYNTHETIC")
        checked = pit.verify(path)
        self.assertEqual(checked["status"], "VERIFIED")
        self.assertEqual(checked["schema"], pit.SCHEMA_V003)
        self.assertEqual(checked["return_basis"], "TOTAL_RETURN")
        self.assertEqual(checked["provenance_class"], "SYNTHETIC")

    def test_relabelled_synthetic_is_refused_live(self):
        dates = days()
        with self.assertRaisesRegex(LabError, "LIVE_LABEL_REFUSED"):
            self.build({"prices": prices(dates), "security_master": master(dates),
                        "fundamentals": fundamentals()},
                       prov=provenance(fixture_class="PUBLIC"))

    def test_synthetic_bytes_cannot_claim_a_public_class(self):
        dates = days()
        with self.assertRaisesRegex(LabError, "LIVE_LABEL_REFUSED"):
            self.build({"prices": prices(dates), "security_master": master(dates),
                        "fundamentals": fundamentals()},
                       fixture="PUBLIC", source_kind="SYNTHETIC_FIXTURE",
                       licence="PUBLIC_DOMAIN",
                       prov=provenance(fixture_class="PUBLIC"))

    def test_non_synthetic_requires_custody(self):
        dates = days()
        with self.assertRaisesRegex(LabError, "PROVENANCE_REQUIRED"):
            self.build({"prices": prices(dates), "security_master": master(dates),
                        "fundamentals": fundamentals()},
                       fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                       licence="PUBLIC_DOMAIN", prov=provenance(fixture_class="PUBLIC"))

    def test_custody_hash_mismatch_is_refused(self):
        dates = days()
        forged = provenance(fixture_class="PUBLIC", custody_sha256="c" * 64,
                            licence_ref="Public Domain Terms", vendor="Example Vendor",
                            extract_sha256=EXTRACT, terms_sha256=TERMS)
        with self.assertRaisesRegex(LabError, "CUSTODY_HASH"):
            self.build({"prices": prices(dates), "security_master": master(dates),
                        "fundamentals": fundamentals()},
                       fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                       licence="PUBLIC_DOMAIN", prov=forged, custody={})

    def test_live_class_requires_a_terms_hash(self):
        dates = days()
        missing = provenance(fixture_class="PUBLIC",
                             licence_ref="Public Domain Terms", vendor="Example Vendor",
                             extract_sha256=EXTRACT, terms_sha256=None)
        with self.assertRaisesRegex(LabError, "LICENCE_REQUIRED"):
            self.build({"prices": prices(dates), "security_master": master(dates),
                        "fundamentals": fundamentals()},
                       fixture="PUBLIC", source_kind="PUBLIC_MARKET",
                       licence="PUBLIC_DOMAIN", prov=missing,
                       custody={"terms_sha256": "UNKNOWN"})

    def test_public_panel_binds_the_custody_record(self):
        dates = days()
        record = custody_file(self.root / "case")
        prov = provenance(fixture_class="PUBLIC", licence_ref="Public Domain Terms",
                          vendor="Example Vendor", extract_sha256=EXTRACT,
                          terms_sha256=TERMS)
        manifest, path = self.build(
            {"prices": prices(dates), "security_master": master(dates),
             "fundamentals": fundamentals()},
            fixture="PUBLIC", source_kind="PUBLIC_MARKET", licence="PUBLIC_DOMAIN",
            prov=prov, custody=record)
        expected = hashlib.sha256((path.parent / "custody.json").read_bytes()).hexdigest()
        self.assertEqual(manifest["provenance"]["custody_sha256"], expected)
        self.assertEqual(manifest["provenance"]["extract_sha256"], EXTRACT)
        self.assertEqual(manifest["provenance"]["terms_sha256"], TERMS)
        self.assertEqual(pit.verify(path)["status"], "VERIFIED")
        custody = path.parent / "custody.json"
        custody.write_bytes(custody.read_bytes() + b" ")
        with self.assertRaisesRegex(LabError, "CUSTODY_RECORD_CHANGED|CUSTODY_CANONICAL"):
            pit.verify(path)


class AsOfTests(Base):
    def test_older_period_restatement_does_not_override_newer(self):
        dates = days()
        _, path = self.build(
            {"prices": prices(dates), "security_master": master(dates),
             "fundamentals": fundamentals(restated_old=True)},
            name="restated", return_basis="PRICE_ONLY")
        header, table = self.table(path)
        signal = header.index("signal")
        period = header.index("signal_period_end")
        late = table[(dates[6], "A")]
        self.assertEqual(float(late[signal]), 2.0)
        self.assertEqual(late[period], "2020-12-31")
        _, gates = self.gates(path)
        self.assertEqual(gates["ASOF_PERIOD_SELECTION"]["status"], "PASS")
        self.assertEqual(gates["ASOF_PERIOD_SELECTION"]["observed"], 0)

    def test_declared_absent_warns_with_an_imputation_policy(self):
        dates = days()
        manifest, path = self.build(
            {"prices": prices(dates, stop_a=12), "security_master": master(dates),
             "fundamentals": fundamentals()},
            policy={"delisting": "DECLARED_ABSENT", "delisting_imputation": "DECLARED"})
        self.assertEqual(manifest["policy"]["delisting_imputation"], "DECLARED")
        report, gates = self.gates(path)
        self.assertEqual(gates["DELISTING_COVERAGE"]["status"], "WARN")
        self.assertGreaterEqual(gates["DELISTING_COVERAGE"]["observed"], 1)
        self.assertEqual(report["status"], "WARN")
        self.assertEqual(manifest["quality_status"], "WARN")

    def test_declared_absent_without_imputation_is_refused(self):
        dates = days()
        with self.assertRaisesRegex(LabError, "DELISTING_POLICY"):
            self.build({"prices": prices(dates, stop_a=12), "security_master": master(dates),
                        "fundamentals": fundamentals()},
                       policy={"delisting": "DECLARED_ABSENT"})

    def test_missingness_uses_each_listing_window(self):
        dates = days()
        starts = {"A": 10}
        manifest, path = self.build(
            {"prices": prices(dates, starts=starts), "security_master": master(dates, starts=starts),
             "fundamentals": fundamentals()},
            policy={"minimum_coverage": 0.9})
        _, gates = self.gates(path)
        self.assertEqual(gates["MISSINGNESS"]["status"], "PASS")
        self.assertGreaterEqual(gates["MISSINGNESS"]["observed"], 0.9)
        self.assertEqual(manifest["quality_status"], "PASS")

    def test_total_return_uses_the_declared_distribution(self):
        dates = days()
        rows = "entity,ex_date,distribution\nA,%s,1.000000\n" % dates[5]
        _, path = self.build(
            {"prices": prices(dates), "security_master": master(dates),
             "fundamentals": fundamentals(), "distributions": rows},
            return_basis="TOTAL_RETURN")
        header, table = self.table(path)
        adjusted, dist, ret = header.index("price_adjusted"), header.index("distribution"), header.index("return")
        before, on = table[(dates[4], "A")], table[(dates[5], "A")]
        expected = (float(on[adjusted]) + 1.0) / float(before[adjusted]) - 1.0
        self.assertEqual(on[dist], "1")
        self.assertAlmostEqual(float(on[ret]), expected, places=9)
        self.assertNotEqual(table[(dates[6], "A")][dist], "1")

    def test_delisting_return_is_in_the_forward_return_and_target(self):
        dates = days()
        _, path = self.build(
            {"prices": prices(dates, stop_a=12), "security_master": master(dates),
             "fundamentals": fundamentals(),
             "delistings": f"entity,delist_date,delisting_return\nA,{dates[12]},-0.450000\n"})
        header, table = self.table(path)
        ret, target = header.index("return"), header.index("target")
        realised, delisting = header.index("target_realised_at"), header.index("delisting_return")
        last, previous = table[(dates[12], "A")], table[(dates[11], "A")]
        self.assertAlmostEqual(float(last[delisting]), -0.45)
        self.assertAlmostEqual(float(last[ret]), 1.001 * 0.55 - 1.0, places=8)
        self.assertAlmostEqual(float(previous[target]), float(last[ret]), places=9)
        self.assertEqual(previous[realised], dates[12])
        self.assertEqual(last[target], "")

    def test_raw_price_panel_is_refused_for_a_return(self):
        _, legacy = F.legacy_panel(self.root)
        with self.assertRaisesRegex(LabError, "PRICE_ADJUSTED_REQUIRED"):
            pit.require_return_panel(legacy)

    def test_v002_declared_absent_keeps_its_frozen_fail(self):
        # The policy-aware WARN is a V003 rule. A V002 replay must still report
        # FAIL, or its recorded quality bytes would not verify.
        dates = days()
        folder = self.root / "v002"
        folder.mkdir()
        price_lines = [HEADER]
        for entity in ENTITIES:
            price = 100.0
            for index, when in enumerate(dates):
                if entity == "A" and index > 12:
                    break
                price_lines.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
                price *= 1.001
        inputs = {"prices": "\n".join(price_lines) + "\n", "security_master": master(dates),
                  "fundamentals": fundamentals()}
        for key, text in inputs.items():
            (folder / f"{key}.csv").write_text(text, encoding="utf-8")
        value = F.spec(inputs=tuple(inputs), delisting="DECLARED_ABSENT")
        (folder / "spec.json").write_text(json.dumps(value), encoding="utf-8")
        manifest, path = pit.build(folder / "spec.json", folder / "out")
        report, gates = self.gates(path)
        self.assertEqual(manifest["schema"], pit.SCHEMA)
        self.assertEqual(gates["DELISTING_COVERAGE"]["status"], "FAIL")
        self.assertEqual(report["status"], "FAIL")

    def test_raw_price_panel_is_refused_for_a_pilot(self):
        _, legacy = F.legacy_panel(self.root)
        result = eligibility.evaluate(legacy, "RETROSPECTIVE_PILOT")
        self.assertEqual(result["status"], "REFUSED")
        self.assertIn("PRICE_ADJUSTED_REQUIRED", result["refusals"])
        self.assertEqual(result["checks"]["price_adjusted"], "MISSING")

    def test_total_return_requires_adjusted_prices(self):
        dates = days()
        with self.assertRaisesRegex(LabError, "PRICE_ADJUSTED_REQUIRED"):
            self.build({"prices": prices(dates), "security_master": master(dates),
                        "fundamentals": fundamentals(), "distributions": distributions()},
                       return_basis="TOTAL_RETURN", policy={"adjust_prices": False})


class SliceTests(Base):
    def test_v003_slice_keeps_the_provenance_and_return_basis(self):
        dates = days(30)
        inputs = {"prices": prices(dates), "security_master": master(dates),
                  "fundamentals": fundamentals(), "distributions": distributions()}
        _, path = self.build(inputs, return_basis="TOTAL_RETURN")
        child, child_path = D.slice_panel(path, dates[5], dates[20], self.root / "slice")
        checked = D.verify(child_path)
        self.assertEqual(child["schema"], pit.SCHEMA_V003)
        self.assertEqual(checked["scope"], "SLICE")
        self.assertEqual(checked["return_basis"], "TOTAL_RETURN")
        self.assertEqual(checked["provenance_class"], "SYNTHETIC")
        self.assertEqual(checked["parent_sha256"], D.verify(path)["sha256"])


class QualityTests(Base):
    def test_fifteen_gates_have_observed_values(self):
        _, path = self.clean(return_basis="TOTAL_RETURN")
        report, gates = self.gates(path)
        self.assertEqual(len(report["gates"]), 15)
        self.assertIn("ASOF_PERIOD_SELECTION", gates)
        self.assertNotIn("RESTATEMENT_VINTAGES", gates)
        for gate in report["gates"]:
            self.assertIn("observed", gate, gate)
            self.assertIn("limit", gate, gate)
            self.assertNotEqual(gate["status"], "NOT_COMPUTED")

    def test_not_computed_never_counts_as_a_pass(self):
        dates = days()
        _, path = self.build(
            {"prices": prices(dates), "security_master": master(dates)},
            return_basis="PRICE_ONLY")
        report, gates = self.gates(path)
        self.assertEqual(gates["ASOF_PERIOD_SELECTION"]["status"], "NOT_COMPUTED")
        self.assertEqual(report["status"], "WARN")

    def test_live_eligibility_requires_total_return_and_provenance(self):
        dates = days()
        record = custody_file(self.root / "case")
        prov = provenance(fixture_class="PUBLIC", licence_ref="Public Domain Terms",
                          vendor="Example Vendor", extract_sha256=EXTRACT,
                          terms_sha256=TERMS)
        base_inputs = {"prices": prices(dates), "security_master": master(dates),
                       "fundamentals": fundamentals()}
        _, price_only = self.build(base_inputs, name="price-only", fixture="PUBLIC",
                                   source_kind="PUBLIC_MARKET", licence="PUBLIC_DOMAIN",
                                   prov=dict(prov), custody={})
        refused = eligibility.evaluate(price_only, "LIVE_PILOT")
        self.assertEqual(refused["status"], "REFUSED")
        self.assertIn("RETURN_BASIS_NOT_TOTAL", refused["refusals"])
        _, total = self.build({**base_inputs, "distributions": distributions()},
                              name="total", fixture="PUBLIC",
                              source_kind="PUBLIC_MARKET", licence="PUBLIC_DOMAIN",
                              prov=dict(prov), return_basis="TOTAL_RETURN",
                              custody={})
        eligible = eligibility.evaluate(total, "LIVE_PILOT")
        self.assertEqual(eligible["status"], "ELIGIBLE", eligible)
        self.assertEqual(eligible["checks"]["provenance"], "PUBLIC")
        self.assertEqual(eligible["checks"]["return_basis"], "TOTAL_RETURN")


if __name__ == "__main__":
    unittest.main()

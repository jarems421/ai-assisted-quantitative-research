"""Multi-source feature construction and time-safe population compilation."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import features as F
from src.research.lab_v1 import pit
from src.research.lab_v1 import population as P

ENTITIES = ("A", "B", "C")


def dates(count=20):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def pit_base(self, name="base"):
        days = dates()
        root = self.root / name
        root.mkdir()
        lines = ["date,entity,sec_id,price,available_at,ingested_at"]
        for entity in ENTITIES:
            price = 100.0
            for when in days:
                lines.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
                price *= 1.001
        (root / "prices.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (root / "security_master.csv").write_text(
            "entity,sec_id,symbol,valid_from,valid_to\n" +
            "".join(f"{entity},S{entity},{entity},{days[0]},OPEN\n" for entity in ENTITIES),
            encoding="utf-8")
        (root / "fundamentals.csv").write_text(
            "entity,period_end,published_at,vintage,value\n" +
            "".join(f"{entity},2020-09-30,2020-11-14,ORIGINAL,1.0\n" for entity in ENTITIES),
            encoding="utf-8")
        spec = {
            "schema": pit.SPEC_SCHEMA, "dataset_id": f"PIT-{name}", "version": "001",
            "fixture": "SYNTHETIC",
            "source": {"kind": "SYNTHETIC_FIXTURE", "name": "test",
                       "licence": "SYNTHETIC_ONLY", "received_at": "2026-12-10"},
            "columns": {"date": "date", "entity": "entity", "sec_id": "sec_id",
                        "price": "price", "available_at": "available_at"},
            "universe": {"description": "test panel", "survivorship": "POINT_IN_TIME"},
            "inputs": {"prices": "prices.csv", "security_master": "security_master.csv",
                       "corporate_actions": None, "delistings": None,
                       "fundamentals": "fundamentals.csv"},
            "policy": {"schema": pit.POLICIES[0], "decision_clock": "INGESTED_AT",
                       "delisting": "REQUIRE_RETURN", "feature_lag_days": 1,
                       "target_horizon_rows": 1, "adjust_prices": True,
                       "minimum_entities": 2, "minimum_history_days": 5,
                       "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
                       "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0},
            "known_defects": ["Synthetic test only."],
        }
        (root / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        manifest, path = pit.build(root / "spec.json", root / "dataset")
        return path

    def feature_table(self, name="features.csv", *, sec_id=False):
        path = self.root / name
        rows = [
            ["A" if not sec_id else "SA", "2021-01-05", "1.0"],
            ["A" if not sec_id else "SA", "2021-01-08", "2.0"],
            ["A" if not sec_id else "SA", "2021-02-01", "99.0"],
            ["B" if not sec_id else "SB", "2021-01-06", "10.0"],
            ["C" if not sec_id else "SC", "2021-01-04", "5.0"],
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["entity", "published_at", "value"])
            writer.writerows(rows)
        return path

    def spec(self, base, table, *, name="feat", align="DIRECT", revision="LATEST_AS_OF",
             coverage=0.0, cross=None, entity_column="entity", values=None):
        import hashlib
        source = {
            "name": "fund", "kind": "TABLE", "path": str(table),
            "sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
            "entity": {"column": entity_column, "align": align},
            "time": {"column": "published_at", "mode": "PUBLICATION",
                     "max_lag_days": 0},
            "values": values or {"value": "fund_value"},
            "revision": revision, "missing": "NULL",
            "minimum_coverage": coverage, "required": True,
        }
        return {
            "schema": F.SPEC_SCHEMA, "dataset_id": f"FEAT-{name}", "version": "001",
            "base": {"manifest": str(base), "sha256": D.verify(base)["sha256"]},
            "sources": [source], "policy": {"minimum_sources": 1,
                                             "minimum_rows_fraction": 0.1},
            "cross_checks": cross or [], "known_defects": ["Synthetic test only."],
        }


class FeatureTests(Base):
    def test_as_of_vintage_and_availability(self):
        base = self.pit_base()
        table = self.feature_table()
        out = self.root / "features"
        manifest, path = F.build(self._write("spec.json", self.spec(base, table)), out)
        self.assertEqual(F.verify(path)["status"], "VERIFIED")
        self.assertEqual(manifest["rows"], 60)
        with (out / "panel.csv").open(encoding="utf-8", newline="") as handle:
            rows = {(row["entity"], row["date"]): row for row in csv.DictReader(handle)}
        self.assertEqual(rows[("A", "2021-01-04")]["fund_value"], "")
        self.assertEqual(rows[("A", "2021-01-05")]["fund_value"], "1")
        self.assertEqual(rows[("A", "2021-01-07")]["fund_value"], "1")
        self.assertEqual(rows[("A", "2021-01-08")]["fund_value"], "2")
        self.assertEqual(rows[("A", "2021-01-11")]["fund_value"], "2")
        self.assertNotIn("99", {row["fund_value"] for row in rows.values()})
        self.assertEqual(rows[("B", "2021-01-05")]["fund_value"], "")
        self.assertEqual(rows[("B", "2021-01-06")]["fund_value"], "10")
        self.assertEqual(rows[("C", "2021-01-04")]["fund_value"], "5")
        self.assertGreater(manifest["coverage"]["fraction"], 0.9)
        self.assertEqual(manifest["sources"]["fund"]["matched"], 57)
        self.assertEqual(D.verify(path)["rows"], 60)

    def test_first_release_revision(self):
        base = self.pit_base()
        table = self.feature_table()
        out = self.root / "first"
        F.build(self._write("spec.json", self.spec(base, table, name="first",
                                                   revision="FIRST_AS_OF")), out)
        with (out / "panel.csv").open(encoding="utf-8", newline="") as handle:
            rows = {(row["entity"], row["date"]): row for row in csv.DictReader(handle)}
        self.assertEqual(rows[("A", "2021-01-11")]["fund_value"], "1")
        self.assertEqual(rows[("A", "2021-01-11")]["fund_value__at"], "2021-01-05")

    def test_security_master_alignment(self):
        base = self.pit_base()
        table = self.feature_table(sec_id=True)
        out = self.root / "aligned"
        manifest, _ = F.build(self._write("spec.json", self.spec(
            base, table, name="aligned", align="SECURITY_MASTER",
            entity_column="entity")), out)
        self.assertEqual(manifest["sources"]["fund"]["matched"], 57)
        with (out / "panel.csv").open(encoding="utf-8", newline="") as handle:
            rows = {(row["entity"], row["date"]): row for row in csv.DictReader(handle)}
        self.assertEqual(rows[("A", "2021-01-08")]["fund_value"], "2")

    def test_a_malformed_row_is_not_silently_dropped(self):
        base = self.pit_base()
        with self.assertRaises(LabError):
            F._iso("2021-01-05T21:01:00Z", "PUBLICATION")
        with self.assertRaises(LabError):
            P._date("2021-01-05T21:01:00Z", "POPULATION")
        table = self.root / "bad.csv"
        table.write_text("entity,published_at,value\nA,2021-01-05,1\nA,,2\n",
                         encoding="utf-8")
        with self.assertRaisesRegex(LabError, "FEATURE_REFUSED_ROWS"):
            F.build(self._write("spec.json", self.spec(base, table)),
                    self.root / "bad")

    def test_minimum_sources_is_row_wise_not_panel_wide(self):
        import hashlib
        base = self.pit_base()
        left = self.root / "left.csv"
        right = self.root / "right.csv"
        left.write_text("entity,published_at,value\nA,2021-01-05,1\n", encoding="utf-8")
        right.write_text("entity,published_at,value\nB,2021-01-05,2\n", encoding="utf-8")
        spec = self.spec(base, left)
        spec["sources"][0]["values"] = {"value": "left_value"}
        spec["sources"].append({
            "name": "other", "kind": "TABLE", "path": str(right),
            "sha256": hashlib.sha256(right.read_bytes()).hexdigest(),
            "entity": {"column": "entity", "align": "DIRECT"},
            "time": {"column": "published_at", "mode": "PUBLICATION",
                     "max_lag_days": 0},
            "values": {"value": "right_value"}, "revision": "LATEST_AS_OF",
            "missing": "NULL", "minimum_coverage": 0.0, "required": True})
        spec["policy"]["minimum_sources"] = 2
        with self.assertRaisesRegex(LabError, "FEATURE_MINIMUM_SOURCES"):
            F.build(self._write("spec.json", spec), self.root / "row-wise")

    def test_feature_coverage_is_per_feature(self):
        base = self.pit_base()
        table = self.root / "sparse.csv"
        lines = ["entity,published_at,full,sparse"]
        lines += ["A,2021-01-05,1,", "B,2021-01-05,1,1", "C,2021-01-05,1,1"]
        table.write_text("\n".join(lines) + "\n", encoding="utf-8")
        spec = self.spec(base, table)
        spec["sources"][0]["values"] = {"full": "full_value", "sparse": "sparse_value"}
        spec["sources"][0]["minimum_coverage"] = 0.9
        with self.assertRaisesRegex(LabError, "FEATURE_COVERAGE:fund:sparse"):
            F.build(self._write("spec.json", spec), self.root / "sparse-out")

    def test_coverage_floor_is_enforced(self):
        base = self.pit_base()
        table = self.feature_table()
        with self.assertRaisesRegex(LabError, "FEATURE_COVERAGE"):
            F.build(self._write("spec.json", self.spec(base, table, coverage=0.99)),
                    self.root / "low")

    def test_cross_source_mismatch_is_refused(self):
        base = self.pit_base()
        left = self.feature_table("left.csv")
        right = self.root / "right.csv"
        right.write_text("entity,published_at,value\nA,2021-01-05,1.0\n"
                         "B,2021-01-06,8.0\nC,2021-01-04,5.0\n", encoding="utf-8")
        import hashlib
        spec = self.spec(base, left)
        spec["sources"].append({
            "name": "other", "kind": "TABLE", "path": str(right),
            "sha256": hashlib.sha256(right.read_bytes()).hexdigest(),
            "entity": {"column": "entity", "align": "DIRECT"},
            "time": {"column": "published_at", "mode": "PUBLICATION", "max_lag_days": 0},
            "values": {"value": "other_value"}, "revision": "LATEST_AS_OF",
            "missing": "NULL", "minimum_coverage": 0.0, "required": True,
        })
        spec["cross_checks"] = [{"left": "fund_value", "right": "other_value",
                                 "relative_tolerance": 0.01,
                                 "max_mismatch_fraction": 0.0}]
        with self.assertRaisesRegex(LabError, "FEATURE_CROSS_SOURCE_MISMATCH"):
            F.build(self._write("spec.json", spec), self.root / "cross")

    def test_a_derived_panel_cannot_claim_a_different_fixture(self):
        base = self.pit_base()
        table = self.feature_table()
        _, path = F.build(self._write("spec.json", self.spec(base, table)),
                          self.root / "fixture")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["fixture"] = "PUBLIC"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "FEATURE_FIXTURE_CHANGED"):
            F.verify(path)

    def test_changed_source_is_refused_on_verify(self):
        base = self.pit_base()
        table = self.feature_table()
        _, path = F.build(self._write("spec.json", self.spec(base, table)),
                          self.root / "changed")
        table.write_text("entity,published_at,value\nA,2021-01-05,7\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "FEATURE_SOURCE_CHANGED"):
            F.verify(path)

    def test_slice_and_dataset_delegation(self):
        base = self.pit_base()
        table = self.feature_table()
        manifest, path = F.build(self._write("spec.json", self.spec(base, table)),
                                 self.root / "slice-source")
        child, child_path = D.slice_panel(path, "2021-01-05", "2021-01-08",
                                          self.root / "slice")
        self.assertEqual(child["scope"], F.SCOPE_SLICE)
        self.assertEqual(D.verify(child_path)["rows"], 12)
        self.assertEqual(D.verify(child_path)["range"],
                         {"start": "2021-01-05", "end": "2021-01-08"})

    def _write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path


class PopulationTests(Base):
    def legacy_base(self, name="legacy"):
        root = self.root / name
        root.mkdir()
        days = dates(10)
        rows = ["date,entity,price,score,score_at,sector"]
        for entity in ENTITIES:
            for index, when in enumerate(days):
                score = 0 if entity == "A" and index >= 5 else 2
                if entity == "B":
                    score = 2
                score_at = when
                if entity == "C" and index == 5:
                    score_at = (date.fromisoformat(when) + timedelta(days=1)).isoformat()
                rows.append(f"{when},{entity},10.0,{score},{score_at},TECH")
        (root / "raw.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        meta = {
            "schema": "LAB_DATASET_META_V001", "dataset_id": f"LEG-{name}",
            "version": "001", "fixture": "SYNTHETIC",
            "source": {"kind": "SYNTHETIC_FIXTURE", "name": "test",
                       "licence": "SYNTHETIC_ONLY", "received_at": "2026-12-10"},
            "columns": {"date": "date", "entity": "entity", "price": "price"},
            "universe": {"description": "legacy test", "survivorship": "POINT_IN_TIME"},
            "known_defects": ["Synthetic test only."],
        }
        (root / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        manifest, path = D.build(root / "raw.csv", root / "meta.json", root / "dataset")
        return path

    def spec(self, parent, *, rules=None, maximum=0.9, minimum_rows=10,
             minimum_entities=2, protected=None, static=None):
        value = {
            "schema": P.SPEC_SCHEMA, "dataset_id": "POP-TEST", "version": "001",
            "parent": {"manifest": str(parent), "sha256": D.verify(parent)["sha256"]},
            "rules": rules or [{"column": "score", "op": "GE", "value": 1,
                                "as_of": "score_at", "reason": "Material score."}],
            "policy": {"minimum_rows": minimum_rows,
                       "minimum_entities": minimum_entities,
                       "maximum_excluded_fraction": maximum},
            "known_defects": [],
        }
        if static:
            value["policy"]["static_columns"] = static
        if protected is not None:
            value["protected"] = {"manifest": str(protected),
                                  "sha256": D.verify(protected)["sha256"]}
        return value

    def test_time_safe_selection_and_accounting(self):
        parent = self.legacy_base()
        out = self.root / "pop"
        manifest, path = P.build(self._write("spec.json", self.spec(parent)), out)
        self.assertEqual(P.verify(path)["status"], "VERIFIED")
        self.assertEqual(manifest["rows"], 24)
        self.assertEqual(manifest["entities"], 3)
        self.assertEqual(manifest["exclusions"]["rows"], 6)
        self.assertEqual(manifest["exclusions"]["by_entity"], {"A": 5, "C": 1})
        self.assertEqual(manifest["rules"][0]["excluded"], 6)
        self.assertEqual(manifest["rules"][0]["missing_excluded"], 1)
        self.assertEqual(P.verify(path)["survivorship"], "DECLARED_POINT_IN_TIME")

    def test_future_as_of_is_excluded_not_used(self):
        parent = self.legacy_base()
        out = self.root / "future"
        manifest, _ = P.build(self._write("spec.json", self.spec(parent)), out)
        self.assertEqual(manifest["rules"][0]["missing_excluded"], 1)
        with (out / "panel.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertFalse(any(row["entity"] == "C" and row["date"] == dates(10)[5]
                             for row in rows))

    def test_later_rules_do_not_count_rows_already_excluded(self):
        parent = self.legacy_base()
        spec = self.spec(parent, rules=[
            {"column": "score", "op": "GE", "value": 1,
             "as_of": "score_at", "reason": "Material score."},
            {"column": "sector", "op": "EQ", "value": "TECH",
             "static": True, "reason": "Declared sector."},
        ], static={"sector": "The sample sector is fixed."}, maximum=0.9)
        manifest, _ = P.build(self._write("spec.json", spec), self.root / "two-rules")
        self.assertEqual(manifest["rules"][0]["passed"], 24)
        self.assertEqual(manifest["rules"][0]["excluded"], 6)
        self.assertEqual(manifest["rules"][1]["passed"], 24)
        self.assertEqual(manifest["rules"][1]["excluded"], 0)

    def test_oversel_is_refused(self):
        parent = self.legacy_base()
        spec = self.spec(parent, rules=[{"column": "score", "op": "GE", "value": 100,
                                         "as_of": "score_at", "reason": "Impossible."}],
                         maximum=0.1)
        with self.assertRaisesRegex(LabError, "POPULATION_OVER_SELECTION"):
            P.build(self._write("spec.json", spec), self.root / "over")

    def test_too_few_rows_refused(self):
        parent = self.legacy_base()
        with self.assertRaisesRegex(LabError, "POPULATION_TOO_FEW_ROWS"):
            P.build(self._write("spec.json", self.spec(parent, minimum_rows=100)),
                    self.root / "few")

    def test_static_rule_needs_a_written_justification(self):
        parent = self.legacy_base()
        spec = self.spec(parent, rules=[{"column": "sector", "op": "EQ",
                                         "value": "TECH", "static": True,
                                         "reason": "A declared static sector."}])
        with self.assertRaisesRegex(LabError, "STATIC_NOT_DECLARED"):
            P.build(self._write("spec.json", spec), self.root / "static")
        spec["policy"]["static_columns"] = {
            "sector": "A listing sector that does not change in this sample."}
        spec["rules"] = [{"column": "sector", "op": "EQ", "value": "TECH",
                           "static": True, "reason": "A declared static sector."}]
        out = self.root / "static-ok"
        manifest, _ = P.build(self._write("spec-ok.json", spec), out)
        self.assertEqual(manifest["rows"], 30)

    def test_protected_overlap_is_refused(self):
        parent = self.legacy_base()
        spec = self.spec(parent, protected=parent)
        with self.assertRaisesRegex(LabError, "POPULATION_CONFIRMATION_OVERLAP"):
            P.build(self._write("spec.json", spec), self.root / "protected")

    def test_numeric_equality_compares_numbers_not_strings(self):
        self.assertTrue(P._matches({"column": "score", "op": "EQ", "value": 2},
                                   {"score": "2.0"}, date(2021, 1, 4)))
        self.assertTrue(P._matches({"column": "score", "op": "IN", "value": [1, 2]},
                                   {"score": "2"}, date(2021, 1, 4)))
        self.assertFalse(P._matches({"column": "score", "op": "EQ", "value": 2},
                                    {"score": "3"}, date(2021, 1, 4)))

    def test_population_slice_points_at_the_population(self):
        parent = self.legacy_base()
        manifest, path = P.build(self._write("spec.json", self.spec(parent)),
                                 self.root / "slice-parent")
        child, child_path = D.slice_panel(path, "2021-01-04", "2021-01-08",
                                          self.root / "pop-slice")
        checked = P.verify(child_path)
        self.assertEqual(checked["parent"], manifest["sha256"])
        self.assertEqual(checked["rows"], child["rows"])
        self.assertEqual(D.verify(child_path)["parent"], manifest["sha256"])

    def test_changed_spec_is_refused(self):
        parent = self.legacy_base()
        _, path = P.build(self._write("spec.json", self.spec(parent)), self.root / "verify")
        spec = json.loads((path.parent / "spec.json").read_text(encoding="utf-8"))
        spec["rules"][0]["reason"] = "Changed after the build."
        (path.parent / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "POPULATION_SPEC_CHANGED"):
            P.verify(path)

    def _write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path


if __name__ == "__main__":
    unittest.main()

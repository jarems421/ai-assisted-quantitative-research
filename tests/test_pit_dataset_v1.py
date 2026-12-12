"""PIT dataset V002: vintages, link windows, delistings, actions, quality gates."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import pit

ENTITIES = ("A", "B", "C")
HEADER = "date,entity,sec_id,price,available_at,ingested_at"


def dates(count=20):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def prices(days, *, stop_a=None, split=None, entities=ENTITIES):
    lines = [HEADER]
    for entity in entities:
        price = 100.0
        for index, when in enumerate(days):
            if stop_a is not None and entity == "A" and index > stop_a:
                break
            if split is not None and entity == "A" and index == split:
                price = price / 2.0
            lines.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
            price *= 1.001
    return "\n".join(lines) + "\n"


def edit(rows, key, column, value, nth=0):
    """Set one column of the nth line that starts with ``key``."""
    lines = rows.splitlines()
    seen = 0
    for index, line in enumerate(lines):
        if line.startswith(key):
            if seen == nth:
                parts = line.split(",")
                parts[column] = value
                lines[index] = ",".join(parts)
                return "\n".join(lines) + "\n"
            seen += 1
    raise AssertionError(f"row not found: {key}")


def master(days, entities=ENTITIES):
    lines = ["entity,sec_id,symbol,valid_from,valid_to"]
    for entity in entities:
        lines.append(f"{entity},S{entity},{entity},{days[0]},OPEN")
    return "\n".join(lines) + "\n"


def fundamentals(entities=ENTITIES, restated=False):
    lines = ["entity,period_end,published_at,vintage,value"]
    for entity in entities:
        lines.append(f"{entity},2020-09-30,2020-11-14,ORIGINAL,1.000000")
        lines.append(f"{entity},2020-12-31,2020-12-31,ORIGINAL,2.000000")
    if restated:
        lines.append("A,2020-12-31,2021-01-20,RESTATED,3.000000")
    return "\n".join(lines) + "\n"


def spec(inputs, *, policy=None, source=None, fixture="SYNTHETIC"):
    value = {
        "schema": pit.SPEC_SCHEMA, "dataset_id": "PIT-TEST", "version": "001",
        "fixture": fixture,
        "source": {"kind": "SYNTHETIC_FIXTURE", "name": "test", "licence": "SYNTHETIC_ONLY",
                   "received_at": "2026-12-10"},
        "columns": {"date": "date", "entity": "entity", "sec_id": "sec_id", "price": "price",
                    "available_at": "available_at"},
        "universe": {"description": "test panel", "survivorship": "POINT_IN_TIME"},
        "inputs": inputs,
        "policy": {"schema": pit.POLICIES[0], "decision_clock": "INGESTED_AT",
                   "delisting": "REQUIRE_RETURN", "feature_lag_days": 1,
                   "target_horizon_rows": 1, "adjust_prices": True,
                   "minimum_entities": 2, "minimum_history_days": 5,
                   "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
                   "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0},
        "known_defects": ["Synthetic test only."],
    }
    value["policy"].update(policy or {})
    value["source"].update(source or {})
    return value


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, inputs, name="out", **over):
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        for key, text in inputs.items():
            (folder / f"{key}.csv").write_text(text, encoding="utf-8")
        (folder / "spec.json").write_text(json.dumps(spec(
            {key: f"{key}.csv" for key in inputs}, **over)), encoding="utf-8")
        return pit.build(folder / "spec.json", folder / "dataset")

    def clean(self, count=20, inputs=None, **over):
        days = dates(count)
        if inputs is None:
            inputs = {"prices": prices(days), "security_master": master(days),
                      "fundamentals": fundamentals()}
        return self.build(inputs, **over)

    def gates(self, path):
        report = json.loads((path.parent / "quality.json").read_text(encoding="utf-8"))
        return report, {gate["id"]: gate["status"] for gate in report["gates"]}

    def table(self, path):
        rows = (path.parent / "panel.csv").read_text(encoding="utf-8").splitlines()
        header = rows[0].split(",")
        return header, {(row.split(",")[0], row.split(",")[1]): row.split(",") for row in rows[1:]}


class BuildTests(Base):
    def test_after_close_release_waits_until_next_session(self):
        days = dates()
        with self.assertRaisesRegex(LabError, "FEATURE_LAG_REQUIRES_CLOCK"):
            self.clean(name="no-clock", policy={"feature_lag_days": 0})
        policy = {"feature_lag_days": 0, "exchange_timezone": "America/New_York",
                  "decision_times": {day: day + "T16:00:00-05:00" for day in days}}
        panel = prices(days)
        for day in days:
            panel = panel.replace(f",{day},{day}\n", f",{day}T20:00Z,{day}T20:01Z\n")
        releases = fundamentals().replace("2020-11-14,", "2020-11-14T12:00Z,")
        releases = releases.replace("2020-12-31,ORIGINAL", days[2] + "T21:01Z,ORIGINAL")
        _, path = self.clean(policy=policy, inputs={"prices": panel,
                             "security_master": master(days), "fundamentals": releases})
        columns, rows = self.table(path)
        self.assertEqual(rows[days[2], "A"][columns.index("signal")], "1")
        self.assertEqual(rows[days[3], "A"][columns.index("signal")], "2")
        self.assertIn("16:01", rows[days[3], "A"][columns.index("signal_available_at")])

    def test_missing_session_invalidates_return_and_horizon(self):
        days = dates()
        panel = prices(days)
        inputs = {"prices": "\n".join(line for line in panel.splitlines()
                                     if not line.startswith(days[4] + ",A,")) + "\n",
                  "security_master": master(days), "fundamentals": fundamentals()}
        _, path = self.clean(inputs=inputs, policy={"target_horizon_rows": 2})
        columns, rows = self.table(path)
        self.assertEqual(rows[days[5], "A"][columns.index("return")], "")
        for day in days[2:4]:
            self.assertEqual(rows[day, "A"][columns.index("target")], "")
            self.assertEqual(rows[day, "A"][columns.index("target_realised_at")], "")
        self.assertTrue(rows[days[2], "B"][columns.index("target")])

    def test_build_and_verify(self):
        manifest, path = self.clean()
        result = pit.verify(path)
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["rows"], 60)
        self.assertEqual(result["entities"], 3)
        self.assertEqual(result["quality_status"], "PASS")
        self.assertTrue(result["deterministic"])
        self.assertEqual(result["range"], {"start": dates()[0], "end": dates()[-1]})

    def test_rebuild_is_byte_identical(self):
        first, first_path = self.clean(name="one")
        second, second_path = self.clean(name="two")
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual(first["quality_sha256"], second["quality_sha256"])
        self.assertEqual((first_path.parent / "panel.csv").read_bytes(),
                         (second_path.parent / "panel.csv").read_bytes())

    def test_tampered_panel_refused(self):
        _, path = self.clean()
        panel = path.parent / "panel.csv"
        panel.write_text(panel.read_text(encoding="utf-8") + "tamper\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "PANEL_HASH_MISMATCH"):
            pit.verify(path)

    def test_changed_input_refused(self):
        _, path = self.clean()
        raw = path.parent / "inputs" / "prices.csv"
        raw.write_text(edit(raw.read_text(encoding="utf-8"), f"{dates()[3]},A,SA,",
                            3, "123.0"), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "INPUT_CHANGED"):
            pit.verify(path)

    def test_future_availability_refused(self):
        days = dates()
        text = edit(prices(days), f"{days[5]},A,SA,", 4, days[9])
        with self.assertRaisesRegex(LabError, "FUTURE_AVAILABLE"):
            self.build({"prices": text, "security_master": master(days),
                        "fundamentals": fundamentals()})

    def test_clock_order_refused(self):
        days = dates()
        text = edit(prices(days), f"{days[5]},A,SA,", 5, days[0])
        with self.assertRaisesRegex(LabError, "CLOCK_ORDER"):
            self.build({"prices": text, "security_master": master(days),
                        "fundamentals": fundamentals()})

    def test_duplicate_and_conflicting_key_refused(self):
        days = dates()
        base = prices(days)
        line = next(row for row in base.splitlines() if row.startswith(f"{days[3]},A,SA,"))
        with self.assertRaisesRegex(LabError, "DUPLICATE_KEY"):
            self.build({"prices": base + line + "\n", "security_master": master(days),
                        "fundamentals": fundamentals()})
        parts = line.split(",")
        parts[3] = "999.0"
        with self.assertRaisesRegex(LabError, "CONFLICTING_DUPLICATE_KEY"):
            self.build({"prices": base + ",".join(parts) + "\n",
                        "security_master": master(days), "fundamentals": fundamentals()},
                       name="conflict")

    def test_link_window_refused(self):
        days = dates()
        text = edit(prices(days), f"{days[4]},A,SA,", 2, "SZ")
        with self.assertRaisesRegex(LabError, "ENTITY_LINK_WINDOW"):
            self.build({"prices": text, "security_master": master(days),
                        "fundamentals": fundamentals()})

    def test_identifier_reuse_is_detected(self):
        days = dates()
        registry = master(days) + f"A,SA,OLD,{days[0]},OPEN\n"
        manifest, path = self.clean(inputs={"prices": prices(days), "security_master": registry,
                                            "fundamentals": fundamentals()})
        _, gates = self.gates(path)
        self.assertEqual(gates["IDENTIFIER_REUSE"], "FAIL")
        self.assertEqual(manifest["quality_status"], "FAIL")

    def test_price_after_delisting_refused(self):
        days = dates()
        with self.assertRaisesRegex(LabError, "PRICE_AFTER_DELISTING"):
            self.build({"prices": prices(days), "security_master": master(days),
                        "fundamentals": fundamentals(),
                        "delistings": f"entity,delist_date,delisting_return\nA,{days[5]},-0.2\n"})

    def test_missing_price_refused(self):
        days = dates()
        text = edit(prices(days), f"{days[4]},A,SA,", 3, "")
        with self.assertRaisesRegex(LabError, "not numeric"):
            self.build({"prices": text, "security_master": master(days),
                        "fundamentals": fundamentals()})

    def test_ambiguous_and_early_vintage_refused(self):
        days = dates()
        inputs = {"prices": prices(days), "security_master": master(days)}
        with self.assertRaisesRegex(LabError, "AMBIGUOUS_VINTAGE"):
            self.build({**inputs, "fundamentals": fundamentals().rstrip("\n")
                        + "\nA,2020-12-31,2020-12-31,RESTATED,9.000000\n"})
        with self.assertRaisesRegex(LabError, "PUBLISHED_BEFORE_PERIOD_END"):
            self.build({**inputs, "fundamentals": fundamentals().rstrip("\n")
                        + "\nA,2021-03-31,2021-01-01,RESTATED,1.0\n"}, name="early")

    def test_licensed_vendor_needs_custody(self):
        days = dates()
        with self.assertRaisesRegex(LabError, "LICENSED_VENDOR_CUSTODY_RECORD"):
            self.build({"prices": prices(days), "security_master": master(days),
                        "fundamentals": fundamentals()}, fixture="LICENSED",
                       source={"kind": "LICENSED_VENDOR", "licence": "VENDOR_TERMS"})


class AlignmentTests(Base):
    def test_the_pit_target_and_the_executable_entry_start_on_different_sessions(self):
        days = dates(10)
        lines = [HEADER]
        for entity in ENTITIES:
            for index, when in enumerate(days):
                if entity != "A":
                    price = 100.0
                elif index == 0:
                    price = 100.0
                elif index == 1:
                    price = 100.0
                else:
                    price = 120.0
                lines.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
        inputs = {"prices": "\n".join(lines) + "\n",
                  "security_master": master(days), "fundamentals": fundamentals()}
        manifest, path = self.build(inputs, name="alignment")
        self.assertEqual(manifest["target_contract"]["target_basis"],
                         "OBSERVATION_CLOSE_TO_CLOSE")
        self.assertEqual(manifest["target_contract"]["entry_basis"],
                         "NEXT_SESSION_CLOSE")
        self.assertFalse(manifest["target_contract"]["executable_return"])
        with (path.parent / manifest["panel"]).open("r", encoding="utf-8",
                                                     newline="") as handle:
            rows = {(row["entity"], row["date"]): row for row in csv.DictReader(handle)}
        # The model target from day 0 is flat; the handoff enters at day 1 close
        # and would earn the 20% move from day 1 to day 2.
        self.assertAlmostEqual(float(rows[("A", days[0])]["target"]), 0.0, places=9)
        self.assertAlmostEqual(float(rows[("A", days[1])]["target"]), 0.2, places=9)


class AsOfTests(Base):
    def test_restatement_is_not_used_early(self):
        days = dates(30)
        _, path = self.clean(30, inputs={
            "prices": prices(days), "security_master": master(days),
            "fundamentals": fundamentals(restated=True)})
        header, table = self.table(path)
        signal, published = header.index("signal"), header.index("signal_available_at")
        early, later = table[(days[3], "A")], table[(days[24], "A")]
        self.assertEqual(float(early[signal]), 2.0)
        self.assertEqual(early[published], "2020-12-31")
        self.assertEqual(float(later[signal]), 3.0)
        self.assertEqual(later[published], "2021-01-20")

    def test_split_is_removed_from_the_return(self):
        days = dates(30)
        _, path = self.clean(30, inputs={
            "prices": prices(days, split=10), "security_master": master(days),
            "fundamentals": fundamentals(),
            "corporate_actions": f"entity,ex_date,split_ratio\nA,{days[10]},2.0\n"})
        header, table = self.table(path)
        price, adjusted = header.index("price"), header.index("price_adjusted")
        before, after = table[(days[9], "A")], table[(days[10], "A")]
        self.assertAlmostEqual(float(after[price]), float(before[price]) * 1.001 / 2, places=6)
        # The split divides the earlier prices and leaves the later ones unchanged.
        self.assertAlmostEqual(float(before[adjusted]), float(before[price]) / 2, places=6)
        self.assertAlmostEqual(float(after[adjusted]), float(after[price]), places=6)
        expected = float(after[adjusted]) / float(before[adjusted]) - 1
        self.assertAlmostEqual(float(after[header.index("return")]), expected, places=9)
        self.assertGreater(float(after[header.index("return")]), -0.01)

    def test_delisting_return_is_carried_on_the_last_row(self):
        days = dates(30)
        _, path = self.clean(30, inputs={
            "prices": prices(days, stop_a=12), "security_master": master(days),
            "fundamentals": fundamentals(),
            "delistings": f"entity,delist_date,delisting_return\nA,{days[12]},-0.450000\n"})
        header, table = self.table(path)
        column = header.index("delisting_return")
        last = table[(days[12], "A")]
        self.assertAlmostEqual(float(last[column]), -0.45)
        self.assertEqual(table[(days[11], "A")][column], "")

    def test_still_listed_rows_carry_no_delisting_return(self):
        days = dates(30)
        _, path = self.clean(30, inputs={"prices": prices(days), "security_master": master(days),
                                         "fundamentals": fundamentals()})
        header, table = self.table(path)
        column = header.index("delisting_return")
        self.assertTrue(all(row[column] == "" for row in table.values()))

    def test_unexplained_disappearance_is_blank_not_zero(self):
        days = dates(30)
        _, path = self.clean(30, inputs={"prices": prices(days, stop_a=12),
                                         "security_master": master(days),
                                         "fundamentals": fundamentals()})
        header, table = self.table(path)
        column = header.index("delisting_return")
        self.assertEqual(table[(days[12], "A")][column], "")
        self.assertTrue(all(row[column] == "" for row in table.values()))

    def test_target_clock_is_explicit_and_blank_where_unrealised(self):
        days = dates(20)
        _, path = self.clean(20)
        header, table = self.table(path)
        target, realised = header.index("target"), header.index("target_realised_at")
        last, previous = table[(days[-1], "A")], table[(days[-2], "A")]
        self.assertEqual(last[target], "")
        self.assertEqual(last[realised], "")
        self.assertNotEqual(previous[target], "")
        self.assertEqual(previous[realised], days[-1])

    def test_row_availability_never_exceeds_the_decision_date(self):
        _, path = self.clean(20)
        header, table = self.table(path)
        available = header.index("available_at")
        for (when, _entity), row in table.items():
            self.assertLessEqual(row[available], when)


class QualityTests(Base):
    def test_missing_delisting_is_detected_not_repaired(self):
        days = dates(30)
        manifest, path = self.clean(30, inputs={
            "prices": prices(days, stop_a=12), "security_master": master(days),
            "fundamentals": fundamentals()})
        report, gates = self.gates(path)
        self.assertEqual(gates["DELISTING_COVERAGE"], "FAIL")
        self.assertEqual(manifest["quality_status"], "FAIL")
        self.assertEqual(report["status"], "FAIL")
        observed = next(gate["observed"] for gate in report["gates"]
                        if gate["id"] == "DELISTING_COVERAGE")
        self.assertGreaterEqual(observed, 1)

    def test_undated_corporate_action_is_detected(self):
        days = dates(20)
        missing = (date.fromisoformat(days[0]) + timedelta(days=12)).isoformat()
        manifest, path = self.clean(20, inputs={
            "prices": prices(days), "security_master": master(days),
            "fundamentals": fundamentals(),
            "corporate_actions": f"entity,ex_date,split_ratio\nA,{missing},2.0\n"})
        _, gates = self.gates(path)
        self.assertEqual(gates["CORPORATE_ACTIONS"], "FAIL")
        self.assertEqual(manifest["quality_status"], "FAIL")

    def test_weak_coverage_is_detected(self):
        manifest, path = self.clean(policy={"minimum_entities": 4})
        _, gates = self.gates(path)
        self.assertEqual(gates["ENTITY_COVERAGE"], "FAIL")
        self.assertEqual(manifest["quality_status"], "FAIL")

    def test_gate_report_is_content_only(self):
        _, path = self.clean()
        report = json.loads((path.parent / "quality.json").read_text(encoding="utf-8"))
        self.assertNotIn("created_at_utc", report)
        self.assertEqual(report["authorises"], [])
        self.assertNotIn(str(path), json.dumps(report))
        self.assertEqual(report["status"], "PASS")


class SliceTests(Base):
    def test_slice_re_derives_from_parent(self):
        days = dates(30)
        manifest, path = self.clean(30)
        child, child_path = D.slice_panel(path, days[5], days[15], self.root / "slice")
        self.assertEqual(child["scope"], "SLICE")
        self.assertEqual(child["parent"]["sha256"], manifest["sha256"])
        result = D.verify(child_path)
        self.assertEqual(result["scope"], "SLICE")
        self.assertEqual(result["quality_status"], "NOT_COMPUTED")
        self.assertEqual(result["parent_sha256"], manifest["sha256"])

    def test_slice_tamper_refused(self):
        days = dates(30)
        _, path = self.clean(30)
        _, child_path = D.slice_panel(path, days[5], days[15], self.root / "slice")
        panel = child_path.parent / "panel.csv"
        panel.write_text(panel.read_text(encoding="utf-8") + "tamper\n", encoding="utf-8")
        with self.assertRaisesRegex(LabError, "PANEL_HASH_MISMATCH|SLICE_REDERIVATION"):
            D.verify(child_path)

    def test_slice_outside_parent_refused(self):
        _, path = self.clean()
        with self.assertRaisesRegex(LabError, "SLICE_OUTSIDE_PARENT"):
            D.slice_panel(path, "2019-01-01", "2019-02-01", self.root / "slice")


if __name__ == "__main__":
    unittest.main()

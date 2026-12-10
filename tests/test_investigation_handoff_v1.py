"""Machine-readable handoff from hypothesis to an executable investigation."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import investigation as INV
from src.research.lab_v1 import pit

ENTITIES = ("A", "B", "C")


def dates(count=20):
    out, day = [], date(2021, 1, 4)
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def inputs(days):
    prices = ["date,entity,sec_id,price,available_at,ingested_at"]
    master = ["entity,sec_id,symbol,valid_from,valid_to"]
    fundamentals = ["entity,period_end,published_at,vintage,value"]
    for entity in ENTITIES:
        price = 100.0
        master.append(f"{entity},S{entity},{entity},{days[0]},OPEN")
        fundamentals.append(f"{entity},2020-12-31,2020-12-31,ORIGINAL,1.0")
        for when in days:
            prices.append(f"{when},{entity},S{entity},{price:.6f},{when},{when}")
            price *= 1.001
    return {"prices": "\n".join(prices) + "\n", "security_master": "\n".join(master) + "\n",
            "fundamentals": "\n".join(fundamentals) + "\n"}


M_CHECKS = ("distinctive_predictor", "meaning_and_units", "separate_outcome",
            "valid_join", "financial_bridge", "public_time_route")


def human_records(checks, reviewer="OWNER NAME"):
    return [{"check": check, "status": "VERIFIED", "reviewer_kind": "HUMAN",
             "reviewer": reviewer} for check in checks]


def request(dataset, specs, *, evidence=None, mode="EXPLORATORY", claim="REGISTERED_PANEL",
            records=None):
    return {
        "schema": INV.REQUEST_SCHEMA, "investigation_id": "INV-T1", "fixture": "SYNTHETIC",
        "hypothesis": {"hypothesis_id": "H1", "mechanism": "quality persists",
                       "predictor": "as-of value", "outcome": "next return"},
        "claim": {"claim_id": "C1", "type": claim,
                  "statement": "A higher value predicts a higher return.",
                  "falsifier": "The association is zero or negative.",
                  "units": "return per unit", "population": "synthetic entities",
                  "join": "entity and date", "timing": "published before the decision"},
        "measurement": {"predictor": {"field": "signal", "units": "index"},
                        "outcome": {"field": "target", "units": "return"},
                        "expected_n": 50, "cheapest_weakening_check": "noise feature"},
        "evidence": evidence or [
            {"id": "E1", "role": "PREDICTOR", "kind": "DATASET", "status": "AVAILABLE",
             "source": "prices"},
            {"id": "E2", "role": "OUTCOME", "kind": "DATASET", "status": "AVAILABLE",
             "source": "returns"}],
        "dataset": {"manifest": str(dataset), "role": "SELECTION"},
        "review": {"mode": mode, "records": records or []}, "specs": specs,
    }


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.days = dates()
        folder = self.root / "dataset"
        folder.mkdir()
        for key, text in inputs(self.days).items():
            (folder / f"{key}.csv").write_text(text, encoding="utf-8")
        (folder / "spec.json").write_text(json.dumps({
            "schema": pit.SPEC_SCHEMA, "dataset_id": "PIT-T1", "version": "001",
            "fixture": "SYNTHETIC",
            "source": {"kind": "SYNTHETIC_FIXTURE", "name": "test", "licence": "SYNTHETIC_ONLY",
                       "received_at": "2026-12-10"},
            "columns": {"date": "date", "entity": "entity", "price": "price",
                        "available_at": "available_at"},
            "universe": {"description": "test", "survivorship": "POINT_IN_TIME"},
            "inputs": {key: f"{key}.csv" for key in ("prices", "security_master", "fundamentals")},
            "policy": {"schema": pit.POLICIES[0], "decision_clock": "INGESTED_AT",
                       "delisting": "REQUIRE_RETURN", "feature_lag_days": 1,
                       "target_horizon_rows": 1, "adjust_prices": True,
                       "minimum_entities": 2, "minimum_history_days": 5,
                       "minimum_period_fraction": 0.5, "minimum_coverage": 0.5,
                       "max_abs_daily_return": 0.25, "maximum_extreme_returns": 0},
            "known_defects": ["Synthetic test only."],
        }), encoding="utf-8")
        self.manifest, self.manifest_path = pit.build(folder / "spec.json", folder / "out")
        self.sha = self.manifest["sha256"]
        for stage in ("crucible", "whetstone", "temper"):
            (self.root / f"{stage}.json").write_text(json.dumps({
                "schema": f"{stage.upper()}_V001",
                "dataset": {"sha256": self.sha}}), encoding="utf-8")
        self.specs = {stage: f"{stage}.json" for stage in ("crucible", "whetstone", "temper")}

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, name="handoff", **over):
        path = self.root / f"{name}.json"
        path.write_text(json.dumps(request(self.manifest_path, self.specs, **over)),
                        encoding="utf-8")
        return INV.build(path, self.root / name)

    def test_ready_handoff_binds_every_identity(self):
        handoff, path = self.build()
        self.assertEqual(handoff["readiness"], "READY_FOR_LAB")
        self.assertEqual(handoff["dataset"]["sha256"], self.sha)
        self.assertEqual(handoff["hypothesis"]["fingerprint"],
                         __import__("src.research.lab_v1.memory", fromlist=["x"]).fingerprint(
                             "quality persists", "as-of value", "next return"))
        self.assertEqual(handoff["review"]["required_checks"],
                         ["source_meaning", "historical_join", "selection_history"])
        self.assertEqual(handoff["measurement_review"]["requirement"], "PANEL_MEASUREMENT_SCREEN")
        self.assertFalse(handoff["measurement_review"]["distinctive_predictor_required"])
        self.assertEqual(handoff["lab_plan_seed"]["dataset"]["sha256"], self.sha)
        self.assertEqual(INV.verify(path)["status"], "VERIFIED")

    def test_documentary_claim_keeps_the_six_requirements(self):
        handoff, _ = self.build(claim="DOCUMENTARY")
        review = handoff["measurement_review"]
        self.assertEqual(review["requirement"], "MEASUREMENT_GATE_M_FULL")
        self.assertTrue(review["human_review_required"])
        self.assertTrue(all(item["status"] == "NOT_REVIEWED" for item in review["checks"]))
        self.assertEqual(len(review["checks"]), 6)

    def test_confirmatory_requires_eight_checks(self):
        handoff, _ = self.build(mode="CONFIRMATORY")
        self.assertEqual(len(handoff["review"]["required_checks"]), 8)

    def test_missing_evidence_blocks_readiness(self):
        handoff, _ = self.build(evidence=[
            {"id": "E1", "role": "PREDICTOR", "kind": "DATASET", "status": "MISSING",
             "source": "prices"},
            {"id": "E2", "role": "OUTCOME", "kind": "DATASET", "status": "AVAILABLE",
             "source": "returns"}])
        self.assertEqual(handoff["readiness"], "BLOCKED")
        self.assertIn("EVIDENCE_REQUIRED_UNAVAILABLE", handoff["blockers"])
        self.assertIn("EVIDENCE_MISSING:E1", handoff["warnings"])

    def test_failed_dataset_quality_blocks_readiness(self):
        folder = self.root / "weak"
        folder.mkdir()
        for key, text in inputs(self.days).items():
            (folder / f"{key}.csv").write_text(text, encoding="utf-8")
        spec = json.loads((self.manifest_path.parent.parent / "spec.json").read_text())
        spec["policy"] = {**spec["policy"], "minimum_entities": 10}
        (folder / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        _, weak_path = pit.build(folder / "spec.json", folder / "out")
        path = self.root / "weak.json"
        path.write_text(json.dumps(request(weak_path, self.specs)), encoding="utf-8")
        handoff, _ = INV.build(path, self.root / "weak-handoff")
        self.assertEqual(handoff["readiness"], "BLOCKED")
        self.assertIn("DATASET_QUALITY_FAILED", handoff["blockers"])

    def test_spec_bound_to_another_dataset_is_refused(self):
        (self.root / "temper.json").write_text(json.dumps(
            {"schema": "TEMPER_V001", "dataset": {"sha256": "0" * 64}}), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "SPEC_TEMPER_DATASET_MISMATCH"):
            self.build()

    def test_unbound_spec_is_refused(self):
        (self.root / "crucible.json").write_text(
            json.dumps({"schema": "CRUCIBLE_INVESTIGATION_SPEC_V001"}), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "SPEC_CRUCIBLE_DATASET_MISSING"):
            self.build()

    def test_edited_handoff_is_refused(self):
        _, path = self.build()
        value = json.loads(path.read_text(encoding="utf-8"))
        value["readiness"] = "BLOCKED"
        path.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
        with self.assertRaisesRegex(Exception, "HANDOFF_CHANGED"):
            INV.verify(path)

    def test_edited_claim_is_refused(self):
        _, path = self.build()
        value = json.loads(path.read_text(encoding="utf-8"))
        value["claim"]["statement"] = "A different statement."
        path.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
        with self.assertRaisesRegex(Exception, "HANDOFF_CHANGED"):
            INV.verify(path)

    def test_changed_spec_after_handoff_is_detected(self):
        _, path = self.build()
        spec = path.parent / "specs" / "whetstone.json"
        spec.write_text(spec.read_text(encoding="utf-8") + " ", encoding="utf-8")
        with self.assertRaisesRegex(Exception, "HANDOFF_SPEC_CHANGED"):
            INV.verify(path)

    def test_tier_name_and_execution_are_declared(self):
        handoff, _ = self.build()
        self.assertEqual(handoff["review"]["tier"], "EXPLORATORY_PANEL")
        self.assertEqual(handoff["review"]["execution"], "LAB_CAMPAIGN")
        self.assertEqual(handoff["eligibility"]["purpose"], "DEMO")
        self.assertEqual(handoff["eligibility"]["evidence_grade"], "SYNTHETIC")

    def test_documentary_claim_selects_the_documentary_tier(self):
        handoff, _ = self.build(claim="DOCUMENTARY")
        self.assertEqual(handoff["review"]["tier"], "DOCUMENTARY")
        self.assertEqual(len(handoff["review"]["required_checks"]), 5)
        self.assertIn("m_reaffirmation", handoff["review"]["required_checks"])

    def test_confirmatory_claim_selects_the_confirmatory_tier(self):
        handoff, _ = self.build(mode="CONFIRMATORY")
        self.assertEqual(handoff["review"]["tier"], "CONFIRMATORY")
        self.assertEqual(handoff["review"]["execution"], "LEVEL_A_STUDY_PACKET")

    def test_edited_tier_is_refused(self):
        _, path = self.build()
        value = json.loads(path.read_text(encoding="utf-8"))
        value["review"]["tier"] = "CONFIRMATORY"
        path.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
        with self.assertRaisesRegex(Exception, "HANDOFF_CHANGED"):
            INV.verify(path)

    def test_a_tier_label_is_not_a_review(self):
        handoff, _ = self.build(claim="DOCUMENTARY")
        self.assertEqual(handoff["readiness"], "BLOCKED")
        self.assertIn("REVIEW_TIER_INCOMPLETE:TIER_LABEL_ONLY", handoff["blockers"])
        self.assertIn("MEASUREMENT_REVIEW_INCOMPLETE", handoff["blockers"])
        self.assertEqual(handoff["review"]["records"], [])
        self.assertIsNone(handoff["review"]["review_is_human"])

    def test_a_documentary_claim_with_human_records_can_reach_the_lab(self):
        records = human_records(("source_meaning", "m_reaffirmation") + M_CHECKS)
        handoff, path = self.build(claim="DOCUMENTARY", records=records)
        self.assertEqual(handoff["readiness"], "READY_FOR_LAB", handoff["blockers"])
        self.assertEqual(handoff["measurement_review"]["records_supplied"], 6)
        self.assertFalse(handoff["measurement_review"]["human_review_required"])
        self.assertEqual(handoff["review"]["assessment"]["deferred_checks"],
                         ["historical_join", "selection_history", "forge_mapping"])
        self.assertEqual(INV.verify(path)["tier"], "DOCUMENTARY")

    def test_a_software_record_cannot_close_a_human_check(self):
        records = human_records(("source_meaning", "m_reaffirmation") + M_CHECKS)
        records[0] = {**records[0], "reviewer_kind": "SOFTWARE"}
        handoff, _ = self.build(claim="DOCUMENTARY", records=records)
        self.assertEqual(handoff["readiness"], "BLOCKED")
        self.assertIn("REVIEW:HUMAN_REVIEW_REQUIRED:source_meaning", handoff["blockers"])

    def test_a_review_record_needs_a_named_human(self):
        records = human_records(("source_meaning",))
        records[0]["reviewer"] = "UNKNOWN"
        with self.assertRaisesRegex(LabError, "REVIEW_RECORD_0_REVIEWER_PLACEHOLDER"):
            self.build(claim="DOCUMENTARY", records=records)

    def test_a_confirmatory_claim_needs_a_study_packet_not_a_lab_campaign(self):
        records = human_records(("source_meaning", "historical_join"))
        handoff, _ = self.build(mode="CONFIRMATORY", records=records)
        self.assertEqual(handoff["review"]["execution"], "LEVEL_A_STUDY_PACKET")
        self.assertEqual(handoff["readiness"], "BLOCKED")
        self.assertIn("REVIEW_ROUTE_NOT_LAB_CAMPAIGN", handoff["blockers"])

    def test_a_changed_review_record_is_refused(self):
        records = human_records(("source_meaning", "m_reaffirmation") + M_CHECKS)
        _, path = self.build(claim="DOCUMENTARY", records=records)
        value = json.loads(path.read_text(encoding="utf-8"))
        value["review"]["records"][0]["status"] = "FAIL"
        path.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
        with self.assertRaisesRegex(Exception, "HANDOFF_CHANGED"):
            INV.verify(path)

    def test_handoff_never_authorises(self):
        handoff, _ = self.build()
        self.assertEqual(handoff["authorises"], [])
        self.assertEqual(handoff["review"]["authorises"], [])
        self.assertIn("not a scientific finding", " ".join(handoff["limitations"]))


if __name__ == "__main__":
    unittest.main()

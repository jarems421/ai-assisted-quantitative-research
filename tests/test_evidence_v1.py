"""First-run evidence projection: denominators, proposals and source integrity."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError, evidence_v1 as E


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, str):
        path.write_text(value, encoding="utf-8")
    else:
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _card(title, mechanism="A supplier passes a cost shock to customers."):
    return {"title": title, "mechanism": mechanism,
            "predictor": "supplier_cost_shock", "outcome": "gross_margin",
            "units": "ratio", "falsifier": "No margin change after the shock.",
            "source_route": "SEC 10-K", "uncertainty": "Moderate.",
            "measurement": {"source": "SEC", "field": "gross_margin",
                            "join_key": "supplier_id", "population": "US suppliers",
                            "window": "12 months", "expected_n": 400,
                            "cheapest_weakening_check": "Drop the smallest decile.",
                            "analyst_hours": 3}}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def _fixture(self, confirmation_status="EXPLORATORY_CONFIRMED"):
        _write(self.root / "batch" / "batch.json", {
            "schema": "SCOUT_BATCH_V001",
            "ideas": [{"id": "I-1", "title": "Retained idea"},
                      {"id": "I-2", "title": "Dropped idea"}],
            "rejected": [{"id": "I-2", "reason": "NO_MEASUREMENT_ROUTE"}],
        })
        session = _write(self.root / "session.json", {
            "schema": "INTELLIGENCE_OPERATIONAL_SCOUT_V001",
            "lane": "FORGE_MEASURE", "batch_id": "B-001",
            "objective_sha256": "a" * 64, "status": "READY_FOR_LAB_HANDOFF",
            "plan_sha256": "b" * 64,
            "cards": [_card("Original A"), _card("Rejected B", "A weak mechanism."),
                      _card("Rejected C", "No measurement route.")],
            "cards_final": [_card("Revised A"), _card("Rejected B", "A weak mechanism."),
                            _card("Rejected C", "No measurement route.")],
            "prompts": {"prompt": "private prompt text", "stage2_prompt": "private stage two"},
            "critique": {"hard": [], "soft": [], "findings": []},
            "handoff": {"status": "READY_FOR_LAB_HANDOFF",
                        "accepted": [{"card_index": 0}],
                        "deferred": [{"card_index": 1, "reason": "HARD_CRITICISM_RETAINED"}],
                        "dropped": [{"card_index": 2, "reason": "NO_MEASUREMENT_ROUTE"}],
                        "counts": {"cards": 3, "accepted": 1, "deferred": 1,
                                   "dropped": 1},
                        "experiments": [{"experiment": {"id": "E1"}}]},
            "usage": {"provider": "fixture", "kind": "INJECTED_FIXTURE", "calls": 2,
                      "prompt_chars": 120, "reply_chars": 60,
                      "estimated_tokens": 45, "basis": "CHARS_DIV_4"},
        })
        execution = _write(self.root / "execution.json", {
            "schema": "INTELLIGENCE_COMPARISON_V001_EXECUTION",
            "status": "OFFLINE_SYNTHETIC_EXECUTION", "count": 1,
            "items": [{"arm": "ARM_A", "batch_id": "B-1", "card_id": "B-1-1",
                       "card": _card("Delivered card")}],
            "failures": [{"status": "ARM_FAILED", "arm": "ARM_A",
                          "batch_id": "B-2", "error": "PROVIDER_REPLY_EXHAUSTED"}],
            "by_arm": {"ARM_A": {"batches": 3, "cards": 1, "failures": 1,
                                 "experiments": 1, "provider_calls": 2,
                                 "prompt_chars": 100, "estimated_tokens": 25}},
        })
        campaign = self.root / "campaign"
        _write(campaign / "campaign.json", {
            "schema": "LAB_CAMPAIGN_V003", "campaign_id": "C-001",
            "fixture": "SYNTHETIC",
            "experiments": [{"id": "E1", "family": "F1", "comparison_family": "P1"},
                            {"id": "E2", "family": "F2", "comparison_family": "P1"}],
            "rules": {"max_experiments": 2},
        })
        _write(campaign / "plan.json", {"plan_sha256": "c" * 64})
        _write(campaign / "trials.jsonl",
               json.dumps({"record": {"experiment_id": "E1", "stage": "TEMPER",
                                      "status": "PASS", "outcome": "PASS",
                                      "failure_class": None}}))
        _write(campaign / "confirmation.json", {"status": confirmation_status})
        programme = _write(self.root / "programme.json", {
            "runs": {"C-001": {"status": "COMPLETE"}},
            "confirmations": {"C-001": "EXPLORATORY_CONFIRMED"},
        })
        memory = _write(self.root / "memory.jsonl",
                        "\n".join(json.dumps({"record_id": f"m-{index}",
                                              "kind": "CONFIRMATION"})
                                  for index in range(2)) + "\n")
        adaptive = _write(self.root / "adaptive.jsonl",
                          json.dumps({"child_id": "A-1", "status": "EXECUTED",
                                      "reason": "MODEL_CHILD"}) + "\n")
        return session, execution, campaign, programme, memory, adaptive

    def _capture(self, confirmation_status="EXPLORATORY_CONFIRMED"):
        paths = self._fixture(confirmation_status)
        out = self.root / "cohort.json"
        value = E.capture(
            cohort_id="COHORT-001", out=out, assigned_slots=[
                {"slot_id": "S-1", "status": "DELIVERED"},
                {"slot_id": "S-2", "status": "REJECTED", "reason": "NO_MEASUREMENT_ROUTE"}],
            sessions=[paths[0]], executions=[paths[1]], campaigns=[paths[2]],
            programme=paths[3], memory=paths[4], adaptive=paths[5],
            operator_events=[{"event_id": "OP-1", "action": "REVIEWED_BUILD",
                              "minutes": 11}],
            configuration={"commit": "abc123", "policy": "FIXED",
                           "api_key": "should-not-appear"},
            created_at="2026-12-12T10:00:00+00:00")
        return out, value, paths

    def test_capture_reconciles_all_stages_and_keeps_missing_delivery(self):
        out, value, _ = self._capture()
        self.assertTrue(out.is_file())
        self.assertEqual(value["schema"], E.SCHEMA)
        self.assertEqual(value["artifact_sha256"], E.digest(
            {key: item for key, item in value.items() if key != "artifact_sha256"}))
        serialized = json.dumps(value, sort_keys=True)
        self.assertNotIn("should-not-appear", serialized)
        self.assertNotIn("private prompt text", serialized)
        stages = value["stages"]
        self.assertEqual(stages["GENERATION"]["advanced"], 1)
        self.assertEqual(stages["HANDOFF"]["advanced"], 1)
        self.assertEqual(stages["FREEZE"]["advanced"], 2)
        self.assertEqual(stages["EXECUTION"]["advanced"], 1)
        self.assertEqual(stages["EXECUTION"]["pending"], 1)
        self.assertEqual(stages["CONFIRMATION"]["advanced"], 1)
        self.assertEqual(stages["MEMORY"]["entered"], 2)
        self.assertEqual(stages["ADAPTATION"]["advanced"], 1)
        self.assertEqual(stages["OPERATOR"]["advanced"], 1)
        for stage in stages.values():
            self.assertEqual(stage["entered"], sum(stage[key] for key in E.DISPOSITIONS))

        comparison = value["denominators"]["comparison"]
        self.assertEqual(comparison["assigned_batches"], 3)
        self.assertEqual(comparison["delivered_batches"], 1)
        self.assertEqual(comparison["failed_batches"], 1)
        self.assertEqual(comparison["pending_batches"], 1)
        self.assertEqual(value["rates"]["comparison_batch_delivery"]["value"], 0.333333)

    def test_an_inconclusive_scientific_status_is_not_an_operational_failure(self):
        _, value, _ = self._capture("MAGNITUDE_UNCERTAIN")
        stage = value["stages"]["CONFIRMATION"]
        self.assertEqual(stage["stopped_on_evidence"], 1)
        self.assertEqual(stage["blocked_or_failed"], 0)

    def test_all_proposals_and_reasons_are_retained(self):
        _, value, _ = self._capture()
        statuses = {(row["proposal_id"], row["status"]) for row in value["proposals"]}
        self.assertIn(("B-001:card-0", "ACCEPTED"), statuses)
        self.assertIn(("B-001:card-1", "DEFERRED"), statuses)
        self.assertIn(("B-001:card-2", "REJECTED"), statuses)
        self.assertIn(("ARM_A:B-2:FAILED", "MISSING_DELIVERY"), statuses)
        self.assertIn(("CAMPAIGN:E1", "FROZEN"), statuses)
        deferred = next(row for row in value["proposals"]
                        if row["proposal_id"] == "B-001:card-1")
        self.assertEqual(deferred["reason"], "HARD_CRITICISM_RETAINED")
        failed = next(row for row in value["proposals"]
                      if row["proposal_id"] == "ARM_A:B-2:FAILED")
        self.assertEqual(failed["reason"], "PROVIDER_REPLY_EXHAUSTED")

    def test_stage_one_ideas_are_kept_before_screening(self):
        _, value, _ = self._capture()
        generation = value["denominators"]["generation"]
        self.assertEqual(generation["ideas"], 2)
        self.assertEqual(generation["rejected_ideas"], 1)
        statuses = {(row["proposal_id"], row["status"]) for row in value["proposals"]}
        self.assertIn(("B-001:idea-0", "UNSCREENED"), statuses)
        self.assertIn(("B-001:idea-1", "REJECTED"), statuses)

    def test_original_and_final_cards_are_separate(self):
        _, value, _ = self._capture()
        session = value["sessions"][0]
        self.assertEqual(session["original_cards"][0]["title"], "Original A")
        self.assertEqual(session["final_cards"][0]["title"], "Revised A")
        self.assertNotEqual(session["original_cards_sha256"], session["final_cards_sha256"])

    def test_worksheet_map_marks_human_review_missing(self):
        _, value, _ = self._capture()
        rows = {row["field"]: row for row in value["worksheet_map"]}
        self.assertEqual(rows["Independent review"]["status"], "MISSING")
        self.assertEqual(rows["Delivery and denominators"]["status"], "AUTOMATIC")
        self.assertIn("not independent human ratings", " ".join(value["limitations"]))

    def test_verify_rehashes_sources_and_refuses_change(self):
        out, _, paths = self._capture()
        checked = E.verify(out)
        self.assertEqual(checked["status"], "VALID")
        self.assertGreater(checked["sources_checked"], 0)
        original = paths[0].read_text(encoding="utf-8")
        paths[0].write_text(original.replace("Original A", "Tampered A"), encoding="utf-8")
        with self.assertRaisesRegex(IntelligenceError, "EVIDENCE_SOURCE_CHANGED"):
            E.verify(out)

    def test_verify_refuses_a_missing_source(self):
        out, _, paths = self._capture()
        paths[1].unlink()
        with self.assertRaisesRegex(IntelligenceError, "EVIDENCE_SOURCE_MISSING"):
            E.verify(out)


if __name__ == "__main__":
    unittest.main()

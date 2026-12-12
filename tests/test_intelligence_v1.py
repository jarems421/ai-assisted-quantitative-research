"""Synthetic tests for the intelligence layer.

No network, provider, model call, human label or live evidence. All records are
fixtures. Human ratings are written by the test as fictional labels to exercise
the agreement and blinding code.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.research.armoury_v1 import memory as A
from src.research.intelligence_v1 import IntelligenceError
from src.research.intelligence_v1 import comparison as C
from src.research.intelligence_v1 import evaluation as E
from src.research.intelligence_v1 import operational as O
from src.research.intelligence_v1 import jev as J
from src.research.intelligence_v1 import knowledge as K
from src.research.intelligence_v1 import lifecycle as L
from src.research.intelligence_v1 import providers as P
from src.research.intelligence_v1 import taxonomy as T
from src.research.intelligence_v1.__main__ import main
from src.research.lab_v1 import scout as S

FP_A = "a" * 64
FP_B = "b" * 64


def record(**over):
    base = {"hypothesis_id": "EXP-1", "stage": "CRUCIBLE", "classification": "NOT_SUPPORTED",
            "mechanism": "Supplier switching costs delay price pass-through.",
            "predictor": "customer concentration", "outcome_variable": "gross margin change",
            "lesson": "The declared association was not supported.",
            "tags": ["pricing", "family:pass_through"], "result_sha256": "1" * 64,
            "fingerprint": FP_A, "at": "2026-11-01T00:00:00+00:00",
            "source_route": "synthetic-supplier-panel",
            "measurement_blockers": ["independent_outcome"]}
    base.update(over)
    return base


def card(**over):
    base = {"title": "Concentration and pass-through timing",
            "mechanism": "Customer concentration delays price pass-through after input shocks.",
            "predictor": "customer concentration", "outcome": "gross margin change",
            "units": "ratio and percentage points", "falsifier": "No positive interaction.",
            "source_route": "Synthetic supplier records.", "uncertainty": "Synthetic only.",
            "measurement": {"source": "synthetic supplier panel", "field": "contract_renewal_month",
                            "join_key": "supplier_id", "population": "listed manufacturers",
                            "window": "2018-2024", "expected_n": 400,
                            "cheapest_weakening_check": "Placebo renewal month.",
                            "analyst_hours": 3}}
    base.update(over)
    return base


class TaxonomyTests(unittest.TestCase):
    def test_classification_table_maps_known_outcomes(self):
        contradicted = T.classify("CRUCIBLE", "CONTRADICTED")
        self.assertEqual(contradicted["primary"], T.DIRECTION_CONTRADICTED)
        self.assertEqual(contradicted["mechanism_status"], "MECHANISM_NOT_TESTED")
        self.assertTrue(contradicted["direction_contradicted"])
        self.assertFalse(contradicted["mechanism_falsified"])
        gated = T.classify("CRUCIBLE", "CONTRADICTED", falsifier_observed=True)
        self.assertEqual(gated["primary"], T.MECHANISM_FALSIFIED)
        self.assertTrue(gated["mechanism_falsified"])
        weak = T.classify("CRUCIBLE", "NOT_SUPPORTED")
        self.assertEqual(weak["primary"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertEqual(weak["mechanism_status"], "MECHANISM_NOT_TESTED")

    def test_unresolved_stages_keep_the_mechanism_open(self):
        periods = T.classify("WHETSTONE", "UNRESOLVED_INSUFFICIENT_PERIODS")
        self.assertEqual(periods["primary"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertEqual(periods["mechanism_status"], "MECHANISM_NOT_TESTED")
        self.assertFalse(periods["mechanism_falsified"])
        persistent = T.classify("WHETSTONE", "UNRESOLVED_HIGH_PERSISTENCE")
        self.assertEqual(persistent["primary"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertEqual(persistent["mechanism_status"], "MECHANISM_NOT_TESTED")
        self.assertFalse(persistent["mechanism_falsified"])
        deflated = T.classify("TEMPER", "POSITIVE_BUT_NOT_DEFLATED")
        self.assertEqual(deflated["primary"], T.SELECTION_OVERFITTING)
        self.assertFalse(deflated["direction_contradicted"])
        self.assertTrue(T.is_unresolved(deflated))

    def test_named_stage_errors_are_scientific_classes(self):
        measurement = T.classify("CRUCIBLE", "MEASUREMENT_ERROR")
        self.assertEqual(measurement["primary"], T.MEASUREMENT_FAILURE)
        source = T.classify("WHETSTONE", "SOURCE_UNAVAILABLE")
        self.assertEqual(source["primary"], T.SOURCE_UNAVAILABLE)
        self.assertEqual(source["mechanism_status"], "MECHANISM_NOT_TESTED")

    def test_economic_immateriality_is_its_own_class(self):
        label = T.classify("CRUCIBLE", "NOT_SUPPORTED", reason="MATERIAL_EXPOSURE_TOO_SMALL")
        self.assertEqual(label["primary"], T.ECONOMICALLY_IMMATERIAL)
        conditions = T.reconsideration_conditions(label)
        self.assertTrue(any("material" in value.lower() for value in conditions))

    def test_success_has_no_failure_class(self):
        label = T.classify("WHETSTONE", "INCREMENTAL_SKILL_SUPPORTED")
        self.assertEqual(label["primary"], T.NO_FAILURE_RECORDED)
        self.assertEqual(label["failure_classes"], [])
        self.assertTrue(T.is_success("POSITIVE_NET_PERFORMANCE_AFTER_COSTS"))

    def test_reason_code_takes_precedence(self):
        label = T.classify("CRUCIBLE", "ERROR", reason="SOURCE_TIMEOUT")
        self.assertEqual(label["primary"], T.SOURCE_UNAVAILABLE)
        self.assertEqual(label["mechanism_status"], "MECHANISM_NOT_TESTED")

    def test_unknown_classification_is_refused(self):
        with self.assertRaisesRegex(ValueError, "CLASSIFICATION_UNMAPPED"):
            T.classify("CRUCIBLE", "MAYBE_SUPPORTED")
        with self.assertRaisesRegex(ValueError, "STAGE_UNMAPPED"):
            T.classify("FORGE", "SOMETHING")

    def test_reconsideration_conditions_are_concrete(self):
        label = T.classify("CRUCIBLE", "NOT_SUPPORTED")
        conditions = T.reconsideration_conditions(label, {"periods": 120})
        self.assertTrue(any("120" in value for value in conditions))
        self.assertTrue(any("independent" in value for value in conditions))


class KnowledgeTests(unittest.TestCase):
    def _index(self):
        return K.Index([
            record(),
            record(hypothesis_id="EXP-2", stage="TEMPER",
                   classification="NO_POSITIVE_NET_PERFORMANCE",
                   result_sha256="2" * 64, at="2026-11-03T00:00:00+00:00"),
            record(hypothesis_id="EXP-3", stage="CRUCIBLE",
                   classification="SUPPORTED_ASSOCIATION", fingerprint=FP_B,
                   result_sha256="3" * 64, at="2026-11-04T00:00:00+00:00",
                   mechanism="Freight surcharges raise inventory levels.",
                   predictor="fuel surcharge", outcome_variable="inventory days",
                   tags=["logistics", "family:freight"], measurement_blockers=[]),
        ])

    def test_derive_reads_fingerprint_from_tags_and_blockers(self):
        derived = K.derive(record(fingerprint=None, measurement_blockers=[],
                                  tags=["pricing", f"fp:{FP_B}", "blocker:valid_join"]))
        self.assertEqual(derived["fingerprint"], FP_B)
        self.assertEqual(derived["measurement_blockers"], ["valid_join"])

    def test_query_ranks_exact_fingerprint_first(self):
        result = self._index().query({"fingerprint": FP_B, "text": "freight"}, budget=3)
        self.assertEqual(result["rows"][0]["hypothesis_id"], "EXP-3")
        self.assertGreater(result["rows"][0]["score_components"]["exact_fingerprint"], 0)
        self.assertEqual(result["authorises"], [])

    def test_query_returns_score_components(self):
        row = self._index().query({"fingerprint": FP_A}, budget=1)["rows"][0]
        self.assertIn("exact_fingerprint", row["score_components"])
        self.assertAlmostEqual(sum(row["score_components"].values()), row["score"], places=6)

    def test_brief_separates_closed_from_failures(self):
        brief = self._index().brief({"text": "pricing", "tags": ["pricing"]})
        self.assertEqual(brief["count"], 2)
        self.assertEqual(len(brief["closed_mechanisms"]), 0)
        self.assertEqual(len(brief["prior_failures"]), 2)
        self.assertEqual(len(brief["brief_sha256"]), 64)

    def test_failed_experiment_does_not_falsify_mechanism(self):
        brief = self._index().brief({"fingerprint": FP_A})
        self.assertTrue(all(row["mechanism_status"] != "MECHANISM_CONTRADICTED_BY_THIS_TEST"
                            for row in brief["prior_failures"]))
        self.assertIn("does not prove", brief["note"])

    def test_conflicts_detect_success_and_failure_of_same_fingerprint(self):
        index = K.Index([record(), record(hypothesis_id="EXP-9",
                                          classification="SUPPORTED_ASSOCIATION",
                                          result_sha256="9" * 64)])
        conflicts = index.conflicts()
        self.assertEqual(conflicts["count"], 1)
        self.assertEqual(len(conflicts["rows"][0]["success"]), 1)
        self.assertEqual(len(conflicts["rows"][0]["failure"]), 1)

    def test_unresolved_excludes_fingerprint_with_later_success(self):
        index = K.Index([record(), record(hypothesis_id="EXP-9",
                                          classification="SUPPORTED_ASSOCIATION",
                                          result_sha256="9" * 64)])
        self.assertEqual(index.unresolved()["count"], 0)
        alone = K.Index([record()]).unresolved()
        self.assertEqual(alone["count"], 1)
        self.assertTrue(alone["rows"][0]["reconsider_if"])

    def test_source_reliability_needs_three_attempts(self):
        single = K.Index([record()]).source_reliability()["rows"]
        self.assertEqual(single[0]["reliability"], "INSUFFICIENT_COUNT")
        rows = self._index().source_reliability()["rows"]
        self.assertEqual(rows[0]["reliability"], "2/3 failed")

    def test_cross_stage_success_does_not_close_a_cost_failure(self):
        index = K.Index([
            record(classification="SUPPORTED_ASSOCIATION", result_sha256="9" * 64),
            record(hypothesis_id="EXP-2", stage="TEMPER",
                   classification="NO_POSITIVE_NET_PERFORMANCE", result_sha256="2" * 64)])
        self.assertEqual(index.unresolved()["count"], 1)
        self.assertEqual(index.conflicts()["count"], 0)

    def test_brief_omits_unrelated_unresolved_questions(self):
        index = K.Index([
            record(),
            record(hypothesis_id="EXP-F", fingerprint=FP_B, tags=["freight"],
                   mechanism="Freight surcharges raise inventory levels.",
                   predictor="fuel surcharge", outcome_variable="inventory days",
                   result_sha256="f" * 64)])
        brief = index.brief({"text": "pricing", "tags": ["pricing"]})
        ids = [row["hypothesis_id"] for row in brief["unresolved_questions"]]
        self.assertIn("EXP-1", ids)
        self.assertNotIn("EXP-F", ids)

    def test_evidence_standing_is_tentative_with_one_dataset(self):
        index = K.Index([record(classification="SUPPORTED_ASSOCIATION",
                                result_sha256="1" * 64, dataset_sha256="d" * 64)])
        standing = index.evidence_standing()["rows"][0]
        self.assertEqual(standing["standing"], "TENTATIVE_ASSOCIATION")
        replicated = K.Index([
            record(classification="SUPPORTED_ASSOCIATION", result_sha256="1" * 64,
                   dataset_sha256="d" * 64),
            record(hypothesis_id="EXP-2", classification="SUPPORTED_ASSOCIATION",
                   result_sha256="2" * 64, dataset_sha256="e" * 64)]).evidence_standing()["rows"][0]
        self.assertEqual(replicated["standing"], "REPLICATED_ASSOCIATION_IN_DECLARED_SAMPLES")

    def test_load_jsonl_refuses_malformed_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text("{not json}\n", encoding="utf-8")
            with self.assertRaisesRegex(IntelligenceError, "KNOWLEDGE_JSON"):
                K.load_jsonl(path)

    def test_derive_refuses_unmapped_classification(self):
        with self.assertRaisesRegex(IntelligenceError, "KNOWLEDGE_UNMAPPED"):
            K.derive(record(classification="PROBABLY"))


class ScoutLaneTests(unittest.TestCase):
    def _batch(self):
        return {"batch_id": "B1", "question": "Which pricing mechanism survives measurement?",
                "knowledge_cutoff": "2026-12-01", "catalogue": [{"source": "synthetic"}],
                "ideas": [{"title": "i"}]}

    def _brief(self):
        return K.Index([record()]).brief({"text": "pricing", "tags": ["pricing"]})

    def _stage1(self):
        return {"ideas": [{"title": f"i{index}", "mechanism": "m", "predictor": "p",
                           "outcome": "o", "why_unusual": "w"} for index in range(6)]}

    def test_forge_control_is_one_memory_free_call(self):
        plan = S.plan_lane(self._batch(), "FORGE_CONTROL")
        self.assertIsNone(plan["stage1_prompt"])
        self.assertNotIn("Memory brief", plan["prompt"])
        self.assertEqual(plan["lane"], "FORGE_CONTROL")
        self.assertEqual(plan["provider_calls"], 0)

    def test_forge_m_refuses_empty_memory(self):
        with self.assertRaisesRegex(Exception, "FORGE_M_REQUIRES_MEMORY"):
            S.plan_lane(self._batch(), "FORGE_M", {"prior_outcomes": [], "count": 0})

    def test_forge_m_includes_memory_rules(self):
        plan = S.plan_lane(self._batch(), "FORGE_M", self._brief())
        self.assertIn("do not repeat a closed mechanism", plan["stage1_prompt"])
        self.assertIn("Compact memory brief", plan["stage1_prompt"])
        self.assertIn("EXP-1", plan["stage1_prompt"])
        self.assertIn("EXP-1", plan["stage2_prompt"])
        self.assertEqual(len(plan["identity"]["memory_brief_sha256"]), 64)

    def test_ingest_preserves_lane_and_brief_hash(self):
        brief = self._brief()
        plan = S.plan_lane(self._batch(), "FORGE_M", brief)
        with tempfile.TemporaryDirectory() as tmp:
            S.ingest(self._batch(), self._stage1(),
                     {"cards": [card(), card(title="Freight and inventory")]}, tmp,
                     lane="FORGE_M", plan=plan)
            saved = json.loads((Path(tmp) / "batch.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["lane"], "FORGE_M")
            self.assertEqual(saved["memory_brief_sha256"], brief["brief_sha256"])
            self.assertEqual(len(saved["plan_sha256"]), 64)

    def test_changed_response_must_change_the_field(self):
        critique = S.ingest_critique([card()], {"findings": [
            {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
             "quote": "No positive interaction.", "problem": "p", "proposed_change": "c"}]})
        revised = dict(card(), responses=[{"finding_id": "F01", "disposition": "CHANGED",
                                           "justification": "Says it changed."}])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(Exception, "REFINEMENT_COSMETIC"):
                S.refine_cards([card()], critique, [revised], tmp)

    def test_measure_lane_is_two_stage(self):
        plan = S.plan_lane(self._batch(), "FORGE_MEASURE")
        self.assertTrue(plan["stage1_prompt"])
        self.assertTrue(plan["stage2_prompt"])
        self.assertEqual(plan["lane"], "FORGE_MEASURE")

    def test_ingest_control_writes_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            reply = {"cards": [card(), card(title="Freight and inventory")]}
            first = S.ingest_control(self._batch(), reply, Path(tmp) / "batch")
            self.assertEqual(first["cards"], 2)
            with self.assertRaises(Exception):
                S.ingest_control(self._batch(), {"cards": [card(title="Other")]},
                                 Path(tmp) / "batch")

    def test_critique_anchor_must_exist(self):
        reply = {"findings": [{"dimension": "SCIENTIFIC", "severity": "HARD",
                               "field": "falsifier", "quote": "not in the card",
                               "problem": "p", "proposed_change": "c"}]}
        with self.assertRaisesRegex(Exception, "ANCHOR_MISMATCH"):
            S.ingest_critique([card()], reply)

    def test_hard_finding_requires_response(self):
        critique = S.ingest_critique([card()], {"findings": [
            {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
             "quote": "No positive interaction.", "problem": "p", "proposed_change": "c"}]})
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(Exception, "HARD_UNANSWERED"):
                S.refine_cards([card()], critique, [card()], tmp)

    def test_refinement_writes_new_version_and_keeps_parent(self):
        critique = S.ingest_critique([card()], {"findings": [
            {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
             "quote": "No positive interaction.", "problem": "p", "proposed_change": "c"}]})
        revised = dict(card(), falsifier="The interaction is zero or negative.",
                       responses=[{"finding_id": "F01", "disposition": "CHANGED",
                                   "justification": "Named the sign."}])
        with tempfile.TemporaryDirectory() as tmp:
            result = S.refine_cards([card()], critique, [revised], tmp)
            self.assertEqual(result["cards"], 1)
            saved = json.loads((Path(tmp) / "cards-v2.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["cards"][0]["version"], 2)
            self.assertEqual(len(saved["cards"][0]["parent_sha256"]), 64)
            self.assertIn("responses", saved["cards"][0])

    def test_mechanism_report_detects_repeat_and_concentration(self):
        report = S.mechanism_report([card(),
                                     card(title="Concentration and pass-through delay")])
        self.assertGreaterEqual(report["duplicate_rate"], 1.0)
        self.assertEqual(report["distinct_clusters"], 1)
        self.assertEqual(report["largest_cluster_share"], 1.0)


class JevTests(unittest.TestCase):
    def test_abstains_without_result_hash(self):
        result = J.diagnose(record(result_sha256=None, lesson=""))
        self.assertEqual(result["status"], "ABSTAINED")
        self.assertIn("RESULT_HASH_MISSING_OR_INVALID", result["abstain_reasons"])
        self.assertEqual(result["authorises"], [])

    def test_mechanism_falsification_is_not_insufficient_evidence(self):
        result = J.diagnose(record(classification="CONTRADICTED"))
        self.assertEqual(result["primary_failure_class"], T.DIRECTION_CONTRADICTED)
        self.assertTrue(result["failure"]["direction_contradicted"])
        self.assertFalse(result["failure"]["mechanism_falsified"])
        gated = J.diagnose(record(classification="CONTRADICTED", falsifier_observed=True))
        self.assertEqual(gated["primary_failure_class"], T.MECHANISM_FALSIFIED)
        self.assertTrue(gated["failure"]["mechanism_falsified"])
        self.assertIn("MEASUREMENT_ERROR",
                      [row["alternative"] for row in result["alternative_explanations"]])

    def test_measurement_failure_lists_alternatives_and_follow_up(self):
        result = J.diagnose(record(classification="ERROR", reason="JOIN_KEY_MISMATCH"))
        self.assertEqual(result["primary_failure_class"], T.MEASUREMENT_FAILURE)
        self.assertEqual(result["follow_ups"][0]["kind"], "MEASUREMENT")
        self.assertTrue(result["follow_ups"][0]["counts_as_trial"])

    def test_design_weaknesses_detect_weak_baseline_and_embargo(self):
        result = J.diagnose(record(stage="WHETSTONE", classification="NO_INCREMENTAL_SKILL",
                                   design={"baseline": "TRAIN_MEAN", "folds": 2,
                                           "target_horizon_days": 5, "embargo_days": 1,
                                           "power": None, "confirmation": "NOT_RUN"}))
        names = [row["weakness"] for row in result["design_weaknesses"]]
        self.assertIn("WEAK_BASELINE", names)
        self.assertIn("EMBARGO_SHORTER_THAN_HORIZON", names)
        self.assertIn("NO_INDEPENDENT_CONFIRMATION", names)

    def test_diagnosis_never_changes_conclusion(self):
        result = J.diagnose(record(), K.Index([record()]))
        self.assertFalse(result["scientific_conclusion_changed"])
        self.assertTrue(result["advisory_only"])
        self.assertEqual(result["memory"]["status"], "QUERIED")
        self.assertEqual(len(result["diagnosis_sha256"]), 64)

    def test_compare_with_human_labels(self):
        subject = record(classification="CONTRADICTED")
        good = J.diagnose(subject)
        bad = J.baseline(subject)
        self.assertNotEqual(good["primary_failure_class"], bad["primary_failure_class"])
        rows = [{"jev": good, "baseline": bad}, {"jev": good, "baseline": bad}]
        compared = J.compare(rows, [T.DIRECTION_CONTRADICTED, T.DIRECTION_CONTRADICTED])
        self.assertEqual(compared["jev_top1"], 1.0)
        self.assertEqual(compared["baseline_top1"], 0.0)
        self.assertEqual(compared["authorises"], [])

    def test_advisory_import_is_not_evidence(self):
        diagnosis = J.diagnose(record())
        payload = J.prepare_advisory_request(diagnosis)
        reply = {"advisory_only": True, "payload_sha256": payload["payload_sha256"],
                 "claims": [{"claim": "Consider power.", "confidence": "LOW"}]}
        imported = J.import_advisory(reply, payload)
        self.assertEqual(imported["status"], "ADVISORY_ONLY_NOT_EVIDENCE")
        self.assertFalse(imported["scientific_conclusion_changed"])

    def test_baseline_is_label_only(self):
        base = J.baseline(record(classification="CONTRADICTED"))
        self.assertEqual(base["primary_failure_class"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertEqual(base["basis"], "STAGE_ONLY_PRIOR")
        self.assertEqual(base["follow_ups"], [])
        self.assertEqual(base["refinements"], [])


class EvaluationTests(unittest.TestCase):
    def _items(self):
        small = card(title="C")
        small["measurement"] = dict(small["measurement"], expected_n=50)
        smaller = card(title="D")
        smaller["measurement"] = dict(smaller["measurement"], expected_n=50)
        return [
            {"arm": "FORGE_MEASURE", "batch_id": "B1", "card": card(title="A")},
            {"arm": "FORGE_MEASURE", "batch_id": "B2", "card": card(title="B")},
            {"arm": "FORGE_M", "batch_id": "B1", "card": small},
            {"arm": "FORGE_M", "batch_id": "B2", "card": smaller},
        ]

    def _ratings(self, sealed):
        rows = []
        for item in sealed["items"]:
            item_id = item["item_id"]
            expected_n = item["fields"]["measurement"].get("expected_n", 0)
            ready = expected_n >= 300
            for rater in ("R1", "R2"):
                rows.append({"item_id": item_id, "rater": rater, "source": "HUMAN",
                             "measurement_ready": ready,
                             "source_feasible": ready,
                             "novelty": 3, "economic_significance": 3,
                             "follow_up_usefulness": 2})
        return rows

    def test_protocol_requires_two_arms_and_declares_not_run(self):
        plan = E.protocol(arms=("FORGE_CONTROL", "FORGE_M"), batches_per_arm=4)
        self.assertEqual(plan["status"], "NOT_RUN")
        self.assertEqual(plan["raters_required"], 2)
        self.assertEqual(plan["arm_status"]["DIRECT_LLM"], "DECLARED_ONLY")
        self.assertEqual(plan["authorises"], [])
        with self.assertRaises(Exception):
            E.protocol(arms=("FORGE_CONTROL",), batches_per_arm=4)

    def test_blind_hides_arm_and_shuffles_deterministically(self):
        first = E.blind(self._items(), seed=7)
        second = E.blind(self._items(), seed=7)
        self.assertEqual([row["item_id"] for row in first["items"]],
                         [row["item_id"] for row in second["items"]])
        self.assertTrue(all("arm" not in row for row in first["items"]))
        self.assertNotIn("key", first)
        self.assertEqual(first["key_sha256"], E.blind(self._items(), seed=7)["key_sha256"])
        self.assertEqual(len(E.key_for(self._items(), seed=7)), 4)

    def test_blinded_item_contains_the_measurement_plan(self):
        sealed = E.blind(self._items())
        fields = sealed["items"][0]["fields"]
        self.assertIn("measurement", fields)
        self.assertEqual(fields["measurement"]["join_key"], "supplier_id")
        self.assertIn("source_route", fields)

    def test_rating_with_arm_is_refused(self):
        sealed = E.blind(self._items())
        ratings = self._ratings(sealed)
        ratings[0]["arm"] = "FORGE_M"
        with self.assertRaisesRegex(Exception, "ARM_LEAK"):
            E.ingest_ratings(sealed, ratings)

    def test_two_raters_required(self):
        sealed = E.blind(self._items())
        ratings = [row for row in self._ratings(sealed) if row["rater"] == "R1"]
        with self.assertRaisesRegex(Exception, "TWO_RATERS_REQUIRED"):
            E.ingest_ratings(sealed, ratings)

    def test_third_rater_cannot_change_the_two_rater_endpoint(self):
        sealed = E.blind(self._items())
        key = E.key_for(self._items())
        ratings = self._ratings(sealed)
        extra = dict(ratings[0])
        extra["rater"] = "R3"
        with self.assertRaisesRegex(Exception, "EVAL_EXACTLY_TWO_RATERS"):
            E.evaluate(sealed, ratings + [extra], key)

    def test_evaluate_reports_per_arm_and_interval(self):
        sealed = E.blind(self._items())
        key = E.key_for(self._items())
        result = E.evaluate(sealed, self._ratings(sealed), key)
        rates = {row["arm"]: row["measurement_ready_rate"] for row in result["arms"]}
        self.assertEqual(rates["FORGE_MEASURE"], 1.0)
        self.assertEqual(rates["FORGE_M"], 0.0)
        self.assertIsNotNone(result["comparisons"][0]["interval"])
        self.assertEqual(result["status"], "DESCRIPTIVE")

    def test_operational_lineage_keeps_original_and_hands_final_cards_to_lab(self):
        def objective():
            return O.objective(
                "Does concentration delay pass-through?",
                campaign={"campaign_id": "T1", "family": "pass_through",
                          "budget": {"max_stage_runs": 9, "max_experiments": 4}},
                catalogue=[{"source": "synthetic panel", "access": "ACCESSIBLE"}],
                tags=["pricing"])

        original = card()
        second = card(title="Freight and inventory",
                      mechanism="Freight surcharges raise inventory days.",
                      predictor="fuel surcharge", outcome="inventory days")
        finding = {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
                   "quote": "No positive interaction.",
                   "problem": "The falsifier has no threshold.",
                   "proposed_change": "Name the sign and the smallest material effect."}
        revised = dict(original, falsifier="Zero or negative at 1 percentage point.",
                       responses=[{"finding_id": "F01", "disposition": "CHANGED",
                                   "justification": "Named the sign and threshold."}])
        provider = O.FixtureProvider([
            {"match": "Propose 2-4 unusual", "reply": {"cards": [original, second]}},
            {"match": "scientific critic", "reply": {"findings": [finding]}},
            {"match": "economic critic", "reply": {"findings": []}},
            {"match": "adversarial critic", "reply": {"findings": []}},
            {"match": "Revise the supplied cards once",
             "reply": {"cards": [revised, second]}},
        ], declared_id="FIXTURE-LINEAGE")
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_CONTROL", provider, Path(tmp) / "run",
                           specs=None, critique=True, refine=True)
        self.assertEqual(result["cards"][0]["falsifier"], "No positive interaction.")
        self.assertEqual(result["cards_final"][0]["falsifier"],
                         "Zero or negative at 1 percentage point.")
        self.assertTrue(result["revision_lineage"]["refinement_applied"])
        self.assertNotEqual(result["revision_lineage"]["original_cards_sha256"],
                            result["revision_lineage"]["final_cards_sha256"])
        self.assertEqual(len(result["cards_final"]), len(result["cards"]))
        self.assertEqual(result["handoff"]["refinement"]["revision"], 2)

    def test_comparison_rates_final_cards_and_keeps_originals(self):
        session = {"schema": "SCOUT_OBJECTIVE_V001",
                   "campaign": {"campaign_id": "T"}, "objective_sha256": "a" * 64}
        original = {"falsifier": "old", "title": "original"}
        final = {"falsifier": "new", "title": "revised"}
        result = {"cards": [original], "cards_final": [final],
                  "revision_lineage": {"refinement_applied": True},
                  "handoff": {"experiments": []},
                  "usage": {"calls": 1, "prompt_chars": 10, "estimated_tokens": 3}}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(C.O, "run", return_value=result):
            execution = C.run_generation(session, None, Path(tmp), arms=("FORGE_CONTROL",),
                                          batches=1)
        item = execution["items"][0]
        self.assertEqual(item["card"], final)
        self.assertEqual(item["original_card"], original)
        self.assertEqual(item["final_card_sha256"], C._card_hash(final))
        self.assertEqual(item["original_card_sha256"], C._card_hash(original))
        self.assertNotEqual(item["final_card_sha256"], item["original_card_sha256"])
        self.assertEqual(execution["slots"][0]["status"], "DELIVERED")

    def test_a_failed_batch_stays_in_the_assigned_denominator(self):
        session = {"schema": "SCOUT_OBJECTIVE_V001",
                   "campaign": {"campaign_id": "T"}, "objective_sha256": "a" * 64}
        result = {"cards": [{"title": "one"}], "cards_final": [{"title": "one"}],
                  "revision_lineage": {"refinement_applied": False},
                  "handoff": {"experiments": []},
                  "usage": {"calls": 1, "prompt_chars": 10, "estimated_tokens": 3}}
        calls = {"n": 0}

        def fake(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 2:
                raise ValueError("provider failed")
            return result

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(C.O, "run", side_effect=fake):
            execution = C.run_generation(session, None, Path(tmp), arms=("FORGE_CONTROL",),
                                          batches=2, cards_per_batch=2)
        arm = execution["denominators"]["FORGE_CONTROL"]
        self.assertEqual(arm["assigned_batches"], 2)
        self.assertEqual(arm["delivered_batches"], 1)
        self.assertEqual(arm["failed_batches"], 1)
        self.assertEqual(arm["delivered_cards"], 1)
        self.assertEqual(arm["assigned_cards"], 5)
        self.assertEqual(arm["assigned_cards_lower"], 3)
        self.assertEqual(execution["slots"][1]["status"], "FAILED")
        scored = C.score(execution)
        self.assertEqual(scored["status"], "NOT_RUN")
        self.assertEqual(scored["assigned_batches"], 2)
        self.assertEqual(scored["delivered_batches"], 1)
        self.assertEqual(scored["failed_batches"], 1)
        self.assertNotIn("arms", scored)
        sealed = C.seal(execution)
        ratings = []
        for item in sealed["sheet"]["items"]:
            for rater in ("R1", "R2"):
                ratings.append({"item_id": item["item_id"], "rater": rater,
                                "source": "HUMAN", "measurement_ready": True,
                                "source_feasible": True, "novelty": 3,
                                "economic_significance": 3})
        scored = C.score(execution, ratings)
        self.assertEqual(scored["arms"][0]["assigned_cards"], 5)
        self.assertAlmostEqual(scored["arms"][0]["measurement_ready_rate"], 1 / 5, places=6)
        self.assertEqual(scored["arms"][0]["unresolved_assigned_cards"], 4)
        missing_rater = C.score(execution, [row for row in ratings if row["rater"] == "R1"])
        self.assertEqual(missing_rater["status"], "NOT_RUN")
        self.assertEqual(missing_rater["reason"], "MISSING_RATER")
        self.assertEqual(missing_rater["bounds"]["FORGE_CONTROL"]["assigned_cards"], 5)
        self.assertEqual(missing_rater["bounds"]["FORGE_CONTROL"]["measurement_ready_rate_upper"], 1.0)

    def test_one_missing_rater_is_bounded_not_dropped(self):
        key = [{"item_id": "A", "arm": "X", "batch_id": "b1"},
               {"item_id": "B", "arm": "X", "batch_id": "b1"}]
        sealed = {"items": [{"item_id": "A"}, {"item_id": "B"}],
                  "key_sha256": E.digest(key), "seed": 1}
        base = {"source": "HUMAN", "measurement_ready": True,
                "source_feasible": True, "novelty": 3, "economic_significance": 3}
        ratings = [{**base, "item_id": "A", "rater": "R1"},
                   {**base, "item_id": "A", "rater": "R2"},
                   {**base, "item_id": "B", "rater": "R1"}]
        with self.assertRaisesRegex(IntelligenceError, "ITEM.*TWO_RATERS"):
            E.ingest_ratings(sealed, ratings)
        checked = E.evaluate(sealed, ratings, key, allow_unresolved=True)
        arm = checked["arms"][0]
        self.assertEqual(arm["assigned_cards"], 2)
        self.assertEqual(arm["unresolved_delivered_cards"], 1)
        self.assertEqual(arm["measurement_ready_both"], 1)
        self.assertAlmostEqual(arm["measurement_ready_rate"], 0.5, places=6)
        self.assertAlmostEqual(arm["measurement_ready_rate_if_unresolved_ready"], 1.0, places=6)

    def test_retrieval_report_with_labels(self):
        index = K.Index([record(), record(hypothesis_id="EXP-2",
                                          mechanism="Freight surcharges raise inventory levels.",
                                          fingerprint=FP_B)])
        report = E.retrieval_report([{"query": {"text": "pricing pass-through"},
                                      "relevant": ["EXP-1"]}], index, k=2)
        self.assertEqual(report["recall_at_k"], 1.0)
        self.assertEqual(report["authorises"], [])

    def test_funnel_report_rates(self):
        report = E.funnel_report([{"frozen": True, "completed": True},
                                  {"frozen": True, "failure_class": "MODEL_FAILURE"}])
        self.assertEqual(report["freeze_rate"], 1.0)
        self.assertEqual(report["completion_rate"], 0.5)


class ProviderTests(unittest.TestCase):
    def test_prices_match_verified_pages(self):
        self.assertEqual(P.cost_usd("claude-opus-5-5", 1_000_000, 1_000_000)["usd"], "24.000000")
        self.assertEqual(P.cost_usd("gpt-6.1-sol", 1_000_000, 1_000_000)["usd"], "12.000000")
        self.assertEqual(P.cost_usd("gemini-4-argon", 1_000_000, 1_000_000)["usd"], "24.000000")

    def test_batch_cost_is_half_and_rounded_up(self):
        self.assertEqual(P.cost_usd("gpt-6.1-sol", 1_000_000, 0, batch=True)["usd"], "1.000000")
        rounded = P.cost_usd("gpt-6.1-sol", 1, 0)["usd"]
        self.assertEqual(rounded, "0.000002")

    def test_stale_registry_requires_review(self):
        stale = P.resolve("claude-opus-5-5", as_of="2027-06-01")
        self.assertFalse(stale["fresh"])
        self.assertEqual(stale["status"], "PRICE_REVIEW_REQUIRED")
        with self.assertRaisesRegex(Exception, "MODEL_PRICE_STALE"):
            P.cost_usd("claude-opus-5-5", 1, 1, as_of="2027-06-01")

    def test_unknown_model_or_adapter(self):
        with self.assertRaisesRegex(Exception, "MODEL_UNKNOWN"):
            P.resolve("model-not-listed")
        blocked = P.compatible("gemini-4-argon", "ANTIGRAVITY_CONSUMER")
        self.assertFalse(blocked["compatible"])
        self.assertFalse(P.compatible("claude-opus-5-5", "GEMINI_API")["compatible"])

    def test_selection_is_a_declared_arm_not_a_ranking(self):
        chosen = P.select("GENERATION")
        self.assertEqual(chosen["default_model_id"], "claude-opus-5-5")
        self.assertTrue(chosen["owner_activation_required"])
        self.assertFalse(chosen["provider_activation"])


class LifecycleTests(unittest.TestCase):
    def test_demo_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            report = L.demo(out)
            self.assertEqual(report["status"], "DEMO_COMPLETE")
            self.assertTrue(report["lane_uses_memory"])
            self.assertEqual(report["critic_hard"], 1)
            self.assertFalse(report["memory_proposal_written"])
            saved = json.loads((out / "demo.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["declared_experiment"], "EXP-D")

    def test_declaration_matches_lab_experiment_contract(self):
        declared = L.declaration(card(), experiment_id="EXP-D", hypothesis_id="HYP-D",
                                 family="pass_through",
                                 specs={"crucible": "c.json", "whetstone": "w.json",
                                        "temper": "t.json"},
                                 fingerprint=FP_A)
        # ``comparison_family`` is part of the current Lab experiment contract, so
        # the declaration must carry it or a campaign would refuse the handoff.
        self.assertEqual(set(declared["experiment"]),
                         {"id", "hypothesis_id", "family", "comparison_family", "specs",
                          "review_tier", "tags", "hypothesis"})
        self.assertEqual(declared["experiment"]["comparison_family"], "pass_through")
        self.assertFalse(declared["executes"])
        self.assertEqual(declared["authorises"], [])

    def test_declaration_refuses_incomplete_measurement(self):
        broken = card()
        broken["measurement"] = dict(broken["measurement"], join_key="UNKNOWN")
        with self.assertRaisesRegex(Exception, "MEASUREMENT_MISSING"):
            L.declaration(broken, experiment_id="EXP-D", hypothesis_id="HYP-D",
                          family="f", specs={"crucible": "c", "whetstone": "w", "temper": "t"},
                          fingerprint=FP_A)

    def test_memory_entry_is_appendable_by_armoury(self):
        diagnosis = J.diagnose(record())
        proposal = L.memory_entry(diagnosis, hypothesis_id="EXP-1",
                                  lesson="Power was not declared.", tags=["pricing"],
                                  fingerprint=FP_A,
                                  measurement_blockers=["independent_outcome"])
        with tempfile.TemporaryDirectory() as tmp:
            memory = A.Memory(Path(tmp) / "armoury.jsonl")
            first = L.record_memory(memory, proposal)
            self.assertEqual(first["status"], "RECORDED")
            self.assertEqual(L.record_memory(memory, proposal)["status"], "ALREADY_RECORDED")
            entry = memory.load()[0]["entry"]
            self.assertEqual(entry["fingerprint"], FP_A)
            self.assertIn("blocker:independent_outcome", entry["tags"])

    def test_record_memory_requires_proposal(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = A.Memory(Path(tmp) / "armoury.jsonl")
            with self.assertRaisesRegex(Exception, "MEMORY_PROPOSAL"):
                L.record_memory(memory, {"append": None})

    def test_forge_m_generation_requires_matched_memory(self):
        batch = {"batch_id": "B1", "question": "quantum annealing in shipping",
                 "knowledge_cutoff": "2026-12-01", "catalogue": [{"source": "synthetic"}],
                 "tags": ["quantum"]}
        with self.assertRaisesRegex(Exception, "FORGE_M_NO_RELEVANT_MEMORY"):
            L.generation(batch, "FORGE_M", index=K.Index([record()]))

    def test_armoury_brief_places_the_exact_hypothesis_first(self):
        base = {"stage": "CRUCIBLE", "result_sha256": "a" * 64, "lesson": "x",
                "tags": ["rates"], "actor_class": "SYSTEM_DERIVED"}
        with tempfile.TemporaryDirectory() as tmp:
            memory = A.Memory(Path(tmp) / "armoury.jsonl")
            memory.append({"hypothesis_id": "H1", "classification": "NOT_SUPPORTED", **base})
            memory.append({"hypothesis_id": "H2", "classification": "NOT_SUPPORTED",
                           **{**base, "result_sha256": "b" * 64}})
            brief = memory.brief("H2", tags=["rates"])
            self.assertEqual(brief["exact_prior"], 1)
            self.assertEqual(brief["prior_outcomes"][0]["hypothesis_id"], "H2")


class CliTests(unittest.TestCase):
    def test_check_and_taxonomy_exit_zero(self):
        self.assertEqual(main(["check"]), 0)
        self.assertEqual(main(["taxonomy"]), 0)


if __name__ == "__main__":
    unittest.main()

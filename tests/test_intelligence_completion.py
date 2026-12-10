"""Synthetic tests for the intelligence completion layer.

No network, provider, model call, human label or live evidence. Fixture replies
stand in for a provider; labels written in a test are declared synthetic and are
never reported as a human rating.
"""
from __future__ import annotations

import inspect
import json
import re
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import adaptation as AD
from src.research.intelligence_v1 import comparison as C
from src.research.intelligence_v1 import consumers as CON
from src.research.intelligence_v1 import jev as J
from src.research.intelligence_v1 import knowledge as K
from src.research.intelligence_v1 import operational as O
from src.research.intelligence_v1 import taxonomy as T
from src.research.intelligence_v1.__main__ import main
from src.research.lab_v1 import campaign as LC
from src.research.lab_v1 import memory as LM

SPECS = {"crucible": "c.json", "whetstone": "w.json", "temper": "t.json"}
FP = "a" * 64


def measure(**over):
    base = {"source": "synthetic panel", "field": "renewal_month", "join_key": "firm_id",
            "population": "listed firms", "window": "2018-2024", "expected_n": 300,
            "cheapest_weakening_check": "Placebo month.", "analyst_hours": 2}
    base.update(over)
    return base


def card(**over):
    base = {"title": "Concentration and pass-through",
            "mechanism": "Supplier switching costs delay price pass-through.",
            "predictor": "customer concentration", "outcome": "gross margin change",
            "units": "ratio", "falsifier": "No positive interaction.",
            "source_route": "Synthetic panel.", "uncertainty": "Synthetic fixture.",
            "measurement": measure()}
    base.update(over)
    return base


def second_card():
    return card(title="Freight and inventory",
                mechanism="Freight surcharges raise inventory days.",
                predictor="fuel surcharge", outcome="inventory days",
                measurement=measure(field="surcharge", join="carrier_id"))


def ideas():
    return {"ideas": [{"title": f"idea {number}", "mechanism": "m", "predictor": "p",
                       "outcome": "o", "why_unusual": "w"} for number in range(6)]}


def objective(**over):
    base = {"campaign": {"campaign_id": "T1", "family": "pass_through",
                         "budget": {"max_stage_runs": 9, "max_experiments": 4}},
            "catalogue": [{"source": "synthetic panel", "access": "ACCESSIBLE"}],
            "tags": ["pricing"]}
    base.update(over)
    return O.objective(base.pop("question", "Does concentration delay pass-through?"), **base)


def record(**over):
    base = {"hypothesis_id": "PRIOR-1", "stage": "CRUCIBLE",
            "classification": "NOT_SUPPORTED", "reason": "JOIN_KEY_MISMATCH",
            "mechanism": "Supplier switching costs delay price pass-through.",
            "predictor": "customer concentration", "outcome_variable": "gross margin change",
            "lesson": "The join key did not identify the same period.",
            "tags": ["pricing"], "result_sha256": "a1" * 32, "fingerprint": FP,
            "measurement_blockers": ["valid_join"],
            "design": {"covariance": "HC3", "entity": "firm", "power": None,
                       "placebo": None, "confirmation": "NOT_RUN"}}
    base.update(over)
    return base


def hard_finding():
    return {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
            "quote": "No positive interaction.",
            "problem": "The falsifier has no threshold.",
            "proposed_change": "Name the sign and the smallest material effect."}


def generation_provider(cards, *, retained=False):
    revised = []
    for position, value in enumerate(cards):
        responses = []
        if position == 0:
            responses = [{"finding_id": "F01",
                          "disposition": "RETAINED" if retained else "CHANGED",
                          "justification": "Named the sign and the threshold."}]
        updated = dict(value, responses=responses)
        if position == 0 and not retained:
            updated["falsifier"] = "Zero or negative at 1 percentage point."
        revised.append(updated)
    rows = [{"match": "Stage 1:", "reply": ideas()},
            {"match": "Stage 2:", "reply": {"cards": cards, "rejected": []}},
            {"match": "scientific critic", "reply": {"findings": [hard_finding()]}},
            {"match": "economic critic", "reply": {"findings": []}},
            {"match": "adversarial critic", "reply": {"findings": []}}]
    if not retained:
        rows.append({"match": "Revise the supplied cards once",
                     "reply": {"cards": revised}})
    else:
        rows.append({"match": "Revise the supplied cards once",
                     "reply": {"cards": revised}})
    return O.FixtureProvider(rows, declared_id="FIXTURE-TEST")


def quiet_provider(cards):
    return O.FixtureProvider([
        {"match": "Stage 1:", "reply": ideas()},
        {"match": "Stage 2:", "reply": {"cards": cards, "rejected": []}},
        {"match": "scientific critic", "reply": {"findings": []}},
        {"match": "economic critic", "reply": {"findings": []}},
        {"match": "adversarial critic", "reply": {"findings": []}},
    ], declared_id="FIXTURE-QUIET")


def memory_index():
    return K.Index([record()])


def parent(**over):
    base = {"experiment_id": "INV1-E03", "hypothesis_id": "INV1-H1", "family": "pass_through",
            "fingerprint": FP, "mode": AD.MODE_EXPLORATION, "status": "FAILED", "trials": 1}
    base.update(over)
    return base


def cost_variant(**over):
    base = {"variant_id": "V-COST", "dimension": "COST",
            "description": "Test the same signal at twice the declared cost.",
            "addresses": T.PORTFOLIO_COST_FAILURE, "specs": SPECS,
            "changes": {"cost_multiplier": 2.0}, "decomposition": "GROSS_NET_TURNOVER"}
    base.update(over)
    return AD.variant(base.pop("variant_id"), base.pop("dimension"),
                      base.pop("description"), **base)


def cost_diagnosis():
    return J.diagnose({"hypothesis_id": "INV1-E03", "stage": "TEMPER",
                       "classification": "NO_POSITIVE_NET_PERFORMANCE",
                       "result_sha256": "c1" * 32,
                       "lesson": "Net performance failed after the cost.",
                       "design": {"confirmation": "NOT_RUN"}})


def budget_value(**over):
    base = {"max_children": 2, "max_stage_runs": 6, "max_cost_descendants": 1,
            "max_trials": 20}
    base.update(over)
    return AD.budget(**base)


def arm_provider(arm, number=1):
    cards = [card(title=f"{arm} card one"),
             second_card()]
    cards[1]["title"] = f"{arm} card two"
    if arm in ("DIRECT_LLM", "FORGE_CONTROL"):
        return O.FixtureProvider([{"match": "Propose 2-4 unusual",
                                   "reply": {"cards": cards}}], declared_id="FIXTURE-" + arm)
    if arm == "FORGE_MEASURE":
        return O.FixtureProvider([{"match": "Stage 1:", "reply": ideas()},
                                  {"match": "Stage 2:",
                                   "reply": {"cards": cards, "rejected": []}}],
                                 declared_id="FIXTURE-" + arm)
    if arm == "FORGE_M":
        return O.FixtureProvider([{"match": "do not repeat a closed mechanism",
                                   "reply": ideas()},
                                  {"match": "Stage 2:",
                                   "reply": {"cards": cards, "rejected": []}}],
                                 declared_id="FIXTURE-" + arm)
    return generation_provider(cards)


def keys_of(value):
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            found.add(key)
            found |= keys_of(item)
    elif isinstance(value, list):
        for item in value:
            found |= keys_of(item)
    return found


class ObjectiveTests(unittest.TestCase):
    def test_objective_records_the_measurement_context(self):
        value = objective()
        self.assertEqual(value["schema"], O.OBJECTIVE_SCHEMA)
        self.assertEqual(value["measurement_context"]["accessible_sources"],
                         ["synthetic panel"])
        self.assertEqual(value["authorises"], [])
        self.assertEqual(len(value["objective_sha256"]), 64)

    def test_stopped_source_cannot_be_accessible(self):
        with self.assertRaisesRegex(Exception, "OBJECTIVE_SOURCE_STOPPED"):
            objective(catalogue=[{"source": "stopped host", "access": "ACCESSIBLE"}],
                      source_stops=["stopped host"])

    def test_one_catalogue_cannot_declare_a_route_both_ways(self):
        with self.assertRaisesRegex(Exception, "OBJECTIVE_SOURCE_STOPPED"):
            objective(catalogue=[{"source": "host-a", "access": "ACCESSIBLE"},
                                 {"source": "host-a", "access": "STOPPED"}])

    def test_a_feasibility_stop_blocks_an_accessible_route(self):
        with self.assertRaisesRegex(Exception, "OBJECTIVE_SOURCE_STOPPED"):
            objective(catalogue=[{"source": "host-a", "access": "ACCESSIBLE"}],
                      feasibility=[{"source": "host-a", "status": "STOPPED",
                                    "reason": "recorded host stop"}])

    def test_empty_catalogue_is_refused(self):
        with self.assertRaisesRegex(Exception, "OBJECTIVE_CATALOGUE"):
            objective(catalogue=[])

    def test_campaign_budget_is_validated(self):
        with self.assertRaisesRegex(Exception, "OBJECTIVE_MAX_STAGE_RUNS"):
            objective(campaign={"campaign_id": "T1", "family": "f",
                                "budget": {"max_stage_runs": 0, "max_experiments": 4}})

    def test_confirmatory_mode_is_declared(self):
        value = objective(campaign={"campaign_id": "T1", "family": "f",
                                    "mode": "FROZEN_CONFIRMATORY",
                                    "budget": {"max_stage_runs": 3, "max_experiments": 1}})
        self.assertEqual(value["campaign"]["mode"], "FROZEN_CONFIRMATORY")


class ProviderTests(unittest.TestCase):
    def test_fixture_provider_refuses_a_repeat_call(self):
        provider = O.FixtureProvider([{"match": "Stage", "reply": {"x": 1}}])
        provider.complete("Stage 1")
        with self.assertRaisesRegex(Exception, "PROVIDER_REPLY_EXHAUSTED"):
            provider.complete("Stage 1")
        self.assertEqual(provider.usage()["refused_repeats"], 1)

    def test_a_live_provider_is_refused(self):
        class Live:
            kind = "LIVE"
            def complete(self, prompt, *, role="GENERATION"):
                return {}
            def usage(self):
                return {}
        with self.assertRaisesRegex(Exception, "OWNER_AUTHORISATION"):
            O.check_provider(Live())

    def test_usage_estimates_tokens_and_keeps_the_basis(self):
        provider = O.FixtureProvider([{"reply": {"ok": True}}])
        provider.complete("x" * 400)
        usage = provider.usage()
        self.assertEqual(usage["calls"], 1)
        self.assertGreater(usage["estimated_tokens"], 100)
        self.assertEqual(usage["basis"], "CHARS_DIV_4_NOT_AN_INVOICE")


class OperationalScoutTests(unittest.TestCase):
    def test_forge_m_refuses_without_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(Exception, "FORGE_M_NO_RELEVANT_MEMORY"):
                O.run(objective(), "FORGE_M", quiet_provider([card(), second_card()]),
                      Path(tmp) / "run", index=K.Index([]), specs=SPECS)

    def test_plan_forge_m_requires_an_index(self):
        with self.assertRaisesRegex(Exception, "PLAN_FORGE_M_INDEX"):
            O.plan(objective(), "FORGE_M")

    def test_run_produces_a_validated_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           generation_provider([card(), second_card()]),
                           Path(tmp) / "run", specs=SPECS)
            self.assertEqual(result["handoff"]["status"], "READY_FOR_LAB_HANDOFF")
            self.assertEqual(result["handoff_validation"]["status"], "VALID")
            handoff = result["handoff"]
            self.assertEqual(len(handoff["experiments"]), 2)
            self.assertEqual(handoff["counts"]["accepted"], 2)
            self.assertEqual(handoff["counts"]["deferred"], 0)
            self.assertEqual(handoff["authorises"], [])
            for experiment in handoff["experiments"]:
                self.assertTrue(set(experiment) <= O.LAB_EXPERIMENT_FIELDS)
                self.assertEqual(len(experiment["hypothesis_id"]), len("H-") + 12)

    def test_handoff_field_set_matches_the_lab_validator(self):
        source = inspect.getsource(LC._validate)
        block = re.search(r"allowed = \{(.*?)\}", source, re.S).group(1)
        fields = set(re.findall(r'"(\w+)"', block))
        self.assertEqual(fields, set(O.LAB_EXPERIMENT_FIELDS))

    def test_hypothesis_identity_is_stable_across_campaigns(self):
        first = objective()
        second = objective(campaign={"campaign_id": "T2", "family": "pass_through",
                                     "budget": {"max_stage_runs": 9,
                                                "max_experiments": 4}})
        ids = []
        for session, name in ((first, "a"), (second, "b")):
            with tempfile.TemporaryDirectory() as tmp:
                result = O.run(session, "FORGE_MEASURE",
                               quiet_provider([card(), second_card()]),
                               Path(tmp) / name, specs=SPECS)
                ids.append(result["handoff"]["experiments"][0]["hypothesis_id"])
        self.assertEqual(ids[0], ids[1])
        self.assertTrue(ids[0].startswith("H-"))

    def test_handoff_validation_requires_a_plan_for_every_experiment(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           quiet_provider([card(), second_card()]),
                           Path(tmp) / "run", specs=SPECS)
            handoff = json.loads(json.dumps(result["handoff"]))
            handoff["measurement_plans"] = {}
            with self.assertRaisesRegex(Exception, "missing plan"):
                O.validate_handoff(handoff)
            handoff = json.loads(json.dumps(result["handoff"]))
            handoff["counts"]["accepted"] = 0
            with self.assertRaisesRegex(Exception, "counts.accepted"):
                O.validate_handoff(handoff)

    def test_duplicate_and_concentration_control_run_without_criticism(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           quiet_provider([card(), card(title="Same mechanism")]),
                           Path(tmp) / "run", specs=SPECS, critique=False)
            reasons = [row["reason"] for row in result["handoff"]["deferred"]]
            self.assertTrue(any(reason.startswith("BATCH_DUPLICATE_FINGERPRINT")
                                for reason in reasons))
            self.assertEqual(len(result["handoff"]["experiments"]), 1)
            concentration = result["handoff"]["mechanism_concentration"]
            self.assertEqual(concentration["cards"], 2)
            self.assertIn("largest_cluster_share", concentration)

    def test_a_critic_cannot_reassign_its_dimension(self):
        provider = O.FixtureProvider([
            {"match": "Stage 1:", "reply": ideas()},
            {"match": "Stage 2:", "reply": {"cards": [card(), second_card()],
                                            "rejected": []}},
            {"match": "scientific critic",
             "reply": {"findings": [dict(hard_finding(), dimension="ECONOMIC")]}},
        ])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(Exception, "CRITIC_DIMENSION_MISMATCH"):
                O.run(objective(), "FORGE_MEASURE", provider, Path(tmp) / "run",
                      specs=SPECS)

    def test_handoff_validation_refuses_an_unknown_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           generation_provider([card(), second_card()]),
                           Path(tmp) / "run", specs=SPECS)
            handoff = json.loads(json.dumps(result["handoff"]))
            handoff["experiments"][0]["notes"] = "extra"
            with self.assertRaisesRegex(Exception, "HANDOFF_INVALID"):
                O.validate_handoff(handoff)

    def test_retained_hard_criticism_defers_the_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           generation_provider([card(), second_card()], retained=True),
                           Path(tmp) / "run", specs=SPECS)
            handoff = result["handoff"]
            reasons = [row["reason"] for row in handoff["deferred"]]
            self.assertIn("HARD_CRITICISM_RETAINED", reasons)
            self.assertEqual(len(handoff["experiments"]), 1)

    def test_batch_duplicate_fingerprint_is_deferred(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           quiet_provider([card(), card(title="Same mechanism")]),
                           Path(tmp) / "run", specs=SPECS)
            reasons = [row["reason"] for row in result["handoff"]["deferred"]]
            self.assertTrue(any(reason.startswith("BATCH_DUPLICATE_FINGERPRINT")
                                for reason in reasons))
            self.assertEqual(len(result["handoff"]["experiments"]), 1)

    def test_duplicate_of_a_supported_prior_result_is_deferred(self):
        fingerprint = LM.fingerprint(card()["mechanism"], card()["predictor"],
                                     card()["outcome"])
        index = K.Index([record(hypothesis_id="OLD-1",
                                classification="SUPPORTED_ASSOCIATION",
                                fingerprint=fingerprint)])
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           quiet_provider([card(), second_card()]),
                           Path(tmp) / "run", index=index, specs=SPECS)
            reasons = [row["reason"] for row in result["handoff"]["deferred"]]
            self.assertTrue(any(reason.startswith("DUPLICATE_OF_SUPPORTED_RESULT")
                                for reason in reasons))
            self.assertEqual(len(result["handoff"]["experiments"]), 1)

    def test_single_call_lanes_make_one_provider_call(self):
        for lane in ("DIRECT_LLM", "FORGE_CONTROL"):
            with self.subTest(lane=lane), tempfile.TemporaryDirectory() as tmp:
                provider = O.FixtureProvider([{"match": "Propose 2-4 unusual",
                                               "reply": {"cards": [card(), second_card()]}}])
                result = O.run(objective(), lane, provider, Path(tmp) / "run",
                               specs=SPECS, critique=False)
                self.assertEqual(result["usage"]["calls"], 1)
                self.assertEqual(result["lane"], lane)

    def test_forge_m_prompt_carries_the_prior_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            provider = O.FixtureProvider([
                {"match": "do not repeat a closed mechanism", "reply": ideas()},
                {"match": "Stage 2:", "reply": {"cards": [card(), second_card()],
                                                "rejected": []}}])
            result = O.run(objective(), "FORGE_M", provider, Path(tmp) / "run",
                           index=memory_index(), specs=SPECS, critique=False)
            self.assertIn("PRIOR-1", result["prompts"]["stage1_prompt"])
            self.assertGreater(result["memory"]["records"], 0)
            self.assertEqual(len(result["memory"]["brief_sha256"]), 64)

    def test_feasibility_context_reaches_the_prompt_but_not_the_direct_baseline(self):
        session = objective(
            catalogue=[{"source": "synthetic panel", "access": "ACCESSIBLE"},
                       {"source": "closed host", "access": "STOPPED",
                        "note": "recorded stop"}],
            feasibility=[{"source": "synthetic panel", "status": "ACCESSIBLE",
                          "reason": "fixture extract"}])
        note = O.feasibility_note(session)
        self.assertIn("closed host", note)
        planned = O.plan(session, "FORGE_CONTROL")
        self.assertIn("Measurement feasibility", planned["prompt"])
        self.assertTrue(planned["identity"]["feasibility_sha256"])
        direct = O.plan(session, "DIRECT_LLM")
        self.assertNotIn("Measurement feasibility", direct["prompt"])

    def test_prior_near_duplicates_are_recorded_not_rejected(self):
        index = K.Index([record(hypothesis_id="OLD-2", result_sha256="d1" * 32)])
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           quiet_provider([card(), second_card()]),
                           Path(tmp) / "run", index=index, specs=SPECS)
            accepted = result["handoff"]["accepted"]
            self.assertEqual(len(accepted), 2)
            self.assertTrue(any(row["prior_near_duplicates"] for row in accepted))
            self.assertEqual(result["handoff"]["prior_near_duplicates"][0]["card_index"], 0)

    def test_feedback_note_is_prepended_and_hashed(self):
        diagnosis = J.diagnose(record())
        feedback = CON.scout_feedback(diagnosis)
        plan = O.plan(objective(), "FORGE_MEASURE", feedback=feedback)
        self.assertTrue(plan["stage1_prompt"].startswith("Prior evidence note"))
        self.assertTrue(plan["identity"]["feedback_sha256"])
        self.assertNotEqual(plan["plan_sha256"], O.plan(objective(), "FORGE_MEASURE")["plan_sha256"])

    def test_run_is_create_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "run"
            O.run(objective(), "FORGE_MEASURE", quiet_provider([card(), second_card()]),
                  target, specs=SPECS)
            with self.assertRaisesRegex(Exception, "RUN_OUTPUT_EXISTS"):
                O.run(objective(), "FORGE_MEASURE",
                      quiet_provider([card(), second_card()]), target, specs=SPECS)

    def test_ingested_batch_records_the_lane_and_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = O.run(objective(), "FORGE_MEASURE",
                           quiet_provider([card(), second_card()]),
                           Path(tmp) / "run", specs=SPECS)
            saved = json.loads((Path(tmp) / "run" / "batch" / "batch.json").read_text())
            self.assertEqual(saved["lane"], "FORGE_MEASURE")
            self.assertEqual(len(saved["plan_sha256"]), 64)
            self.assertEqual(saved["measurement_ready"], 2)
            self.assertEqual(result["plan_sha256"], saved["plan_sha256"])


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.diagnosis = J.diagnose(record())

    def test_campaign_report_is_advisory_and_keeps_confirmation(self):
        report = CON.campaign_report(self.diagnosis)
        self.assertTrue(report["confirmation_required"])
        self.assertTrue(report["advisory_only"])
        self.assertFalse(report["scientific_conclusion_changed"])
        self.assertEqual(report["authorises"], [])
        self.assertNotIn("classification", keys_of(report))
        self.assertIn("MEASUREMENT_FAILURE", report["headline"])

    def test_scout_feedback_carries_blockers_and_open_questions(self):
        brief = memory_index().brief({"text": "pricing", "tags": ["pricing"]})
        feedback = CON.scout_feedback(self.diagnosis, brief)
        self.assertIn("valid_join", feedback["prompt_note"])
        self.assertIn("PRIOR-1", feedback["open_questions"])
        self.assertEqual(feedback["source"], "ADVISORY_NOT_EVIDENCE")

    def test_owner_queue_uses_the_declared_priority(self):
        queue = CON.owner_queue([self.diagnosis])
        self.assertEqual(queue["items"][0]["priority"], "P1")
        self.assertTrue(queue["items"][0]["requires_human"])
        self.assertTrue(queue["items"][0]["not_an_approval"])

    def test_guard_refuses_a_restated_classification(self):
        with self.assertRaisesRegex(Exception, "CONSUMER_BOUNDARY_VIOLATION"):
            CON.guard({"classification": "SUPPORTED"}, self.diagnosis)

    def test_guard_refuses_weakened_confirmation(self):
        with self.assertRaisesRegex(Exception, "confirmation"):
            CON.guard({"confirmation_required": False}, self.diagnosis)

    def test_guard_refuses_a_mismatched_failure_class(self):
        with self.assertRaisesRegex(Exception, "does not match the record"):
            CON.guard({"failure_class": "MECHANISM_FALSIFIED"}, self.diagnosis)

    def test_guard_refuses_a_false_advisory_flag(self):
        with self.assertRaisesRegex(Exception, "advisory_only"):
            CON.guard({"advisory_only": False}, self.diagnosis)

    def test_guard_refuses_an_unlinked_evidence_hash(self):
        with self.assertRaisesRegex(Exception, "evidence hash"):
            CON.guard({"claims": [{"evidence_sha256": "f" * 64}]}, self.diagnosis)

    def test_guard_accepts_a_linked_evidence_hash(self):
        result = CON.guard({"claims": [{"evidence_sha256": "a1" * 32}]}, self.diagnosis)
        self.assertEqual(result["status"], "ADVISORY_BOUNDARY_HELD")

    def test_guard_refuses_authority(self):
        with self.assertRaisesRegex(Exception, "authority"):
            CON.guard({"authorises": ["campaign change"]}, self.diagnosis)

    def test_with_advisory_keeps_the_deterministic_label(self):
        diagnosis = J.diagnose(record())
        payload = J.prepare_advisory_request(diagnosis)
        advisory = J.import_advisory(
            {"advisory_only": True, "payload_sha256": payload["payload_sha256"],
             "claims": [{"claim": "Consider a measurement alternative.",
                         "evidence_sha256": payload["context"]["evidence"][0]["sha256"],
                         "confidence": "LOW"}]}, payload)
        used = CON.with_advisory(diagnosis, advisory)
        self.assertEqual(used["primary_failure_class"], diagnosis["primary_failure_class"])
        self.assertFalse(used["advisory_changed_label"])
        self.assertEqual(used["advisory"]["status"], "ADVISORY_ONLY_NOT_EVIDENCE")
        self.assertNotIn("classification", keys_of(used))
        self.assertEqual(CON.guard(used, diagnosis)["status"], "ADVISORY_BOUNDARY_HELD")

    def test_with_advisory_refuses_an_unlabelled_reply(self):
        with self.assertRaisesRegex(Exception, "CONSUMER_ADVISORY_STATUS"):
            CON.with_advisory(J.diagnose(record()), {"claims": []})

    def test_compose_guards_every_output(self):
        composed = CON.compose(self.diagnosis)
        for name in ("campaign_report_guard", "scout_feedback_guard", "owner_queue_guard"):
            self.assertEqual(composed[name]["status"], "ADVISORY_BOUNDARY_HELD")
        self.assertEqual(len(composed["consumers_sha256"]), 64)


class AdaptationTests(unittest.TestCase):
    def test_variant_refuses_more_than_one_change(self):
        with self.assertRaisesRegex(Exception, "ADAPT_VARIANT_SINGLE_CHANGE"):
            AD.variant("V1", "MODEL", "Two changes.", addresses=T.MODEL_FAILURE,
                       specs=SPECS, changes={"model": "a", "horizon": "b"})

    def test_variant_refuses_an_inadmissible_dimension(self):
        with self.assertRaisesRegex(Exception, "ADAPT_VARIANT_NOT_ADMISSIBLE"):
            AD.variant("V1", "COST", "Cost for a measurement failure.",
                       addresses=T.MEASUREMENT_FAILURE, specs=SPECS,
                       changes={"cost_multiplier": 2.0},
                       decomposition="GROSS_NET_TURNOVER")

    def test_cost_variant_requires_a_decomposition(self):
        with self.assertRaisesRegex(Exception, "ADAPT_COST_WITHOUT_DECOMPOSITION"):
            AD.variant("V1", "COST", "Cheaper cost.", addresses=T.PORTFOLIO_COST_FAILURE,
                       specs=SPECS, changes={"cost_multiplier": 2.0})

    def test_measurement_variant_requires_a_new_join(self):
        with self.assertRaisesRegex(Exception, "ADAPT_MEASUREMENT_WITHOUT_NEW_JOIN"):
            AD.variant("V1", "MEASUREMENT", "Same field again.",
                       addresses=T.MEASUREMENT_FAILURE, specs=SPECS,
                       changes={"field": "renewal_month"})

    def test_power_variant_requires_an_analysis(self):
        with self.assertRaisesRegex(Exception, "ADAPT_POWER_WITHOUT_ANALYSIS"):
            AD.variant("V1", "POWER", "More periods.", addresses=T.INSUFFICIENT_STATISTICAL_EVIDENCE,
                       specs=SPECS, changes={"periods": 60})

    def test_a_tampered_variant_is_refused(self):
        value = cost_variant()
        value["addresses_failure_class"] = T.MEASUREMENT_FAILURE
        with self.assertRaisesRegex(Exception, "ADAPT_VARIANT_TAMPERED"):
            AD.propose(parent(), cost_diagnosis(), [value], budget=budget_value(),
                       child_dataset_sha256="d" * 64)

    def test_cleared_variant_evidence_is_refused(self):
        value = cost_variant()
        value["evidence"] = {}
        with self.assertRaisesRegex(Exception, "ADAPT_VARIANT_TAMPERED"):
            AD.propose(parent(), cost_diagnosis(), [value], budget=budget_value(),
                       child_dataset_sha256="d" * 64)

    def test_confirmation_untouched_is_unknown_without_a_confirmation(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                             budget=budget_value(), child_dataset_sha256="d" * 64)
        self.assertIsNone(proposal["confirmation_untouched"])
        audit = AD.audit([proposal])
        self.assertIsNone(audit["confirmation_untouched"])

    def test_a_stage_budget_below_one_child_is_refused(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                             budget=budget_value(max_stage_runs=2),
                             child_dataset_sha256="d" * 64)
        self.assertEqual(proposal["status"], "REFUSED")
        self.assertTrue(any("STAGE_BUDGET_TOO_SMALL" in reason
                            for reason in proposal["reasons"]))

    def test_confirmatory_parent_cannot_adapt(self):
        with self.assertRaisesRegex(Exception, "ADAPT_CONFIRMATORY_CANNOT_ADAPT"):
            AD.propose(parent(mode=AD.MODE_CONFIRMATORY), cost_diagnosis(),
                       [cost_variant()], budget=budget_value(),
                       child_dataset_sha256="d" * 64)

    def test_confirmed_parent_has_no_failure_to_adapt(self):
        with self.assertRaisesRegex(Exception, "ADAPT_CONFIRMED_PARENT_HAS_NO_FAILURE"):
            AD.propose(parent(status="CONFIRMED"), cost_diagnosis(), [cost_variant()],
                       budget=budget_value(), child_dataset_sha256="d" * 64)

    def test_operational_parent_is_not_adapted(self):
        with self.assertRaisesRegex(Exception, "ADAPT_OPERATIONAL_PARENT"):
            AD.propose(parent(status="ERROR"), cost_diagnosis(), [cost_variant()],
                       budget=budget_value(), child_dataset_sha256="d" * 64)

    def test_confirmation_contamination_is_refused(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                              budget=budget_value(), child_dataset_sha256="e" * 64,
                              confirmation={"dataset_sha256": "e" * 64})
        self.assertEqual(proposal["status"], "REFUSED")
        self.assertEqual(proposal["children"], [])
        self.assertTrue(any("CONTAMINATION" in reason for reason in proposal["reasons"]))
        self.assertFalse(proposal["confirmation_untouched"])

    def test_cost_ladder_beyond_the_cap_is_refused(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                              budget=budget_value(), child_dataset_sha256="d" * 64,
                              cost_ancestors=1)
        self.assertEqual(proposal["status"], "REFUSED")
        self.assertTrue(any("COST_SEARCH_LIMIT" in reason for reason in proposal["reasons"]))

    def test_budget_exhaustion_is_refused(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                              budget=budget_value(max_children=0),
                              child_dataset_sha256="d" * 64)
        self.assertEqual(proposal["status"], "REFUSED")
        self.assertTrue(any("BUDGET_EXHAUSTED" in reason for reason in proposal["reasons"]))

    def test_an_undeclared_variant_is_skipped_and_the_valid_one_proposed(self):
        model_variant = AD.variant("V-MODEL", "MODEL", "Simpler model.",
                                   addresses=T.MODEL_FAILURE, specs=SPECS,
                                   changes={"model": "ridge_to_ols"})
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant(), model_variant],
                              budget=budget_value(), child_dataset_sha256="d" * 64)
        self.assertEqual(proposal["status"], "PROPOSED")
        self.assertEqual(len(proposal["children"]), 1)
        self.assertTrue(any("V-MODEL" in reason for reason in proposal["skipped_variants"]))

    def test_child_links_the_parent_and_counts_as_a_trial(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                              budget=budget_value(), ledger_trials=4,
                              child_dataset_sha256="d" * 64,
                              confirmation={"dataset_sha256": "e" * 64})
        child = proposal["children"][0]
        self.assertEqual(child["parent"], "INV1-E03")
        self.assertEqual(child["experiment"]["hypothesis_id"], "INV1-H1")
        self.assertTrue(child["counts_as_trial"])
        self.assertIn("parent:INV1-E03", child["experiment"]["tags"])
        self.assertIsNone(child["confirmation_sha256"])
        self.assertTrue(proposal["confirmation_untouched"])
        self.assertEqual(proposal["trial_accounting"]["ledger_trials_before"], 4)

    def test_ledger_rows_declare_the_trial(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                              budget=budget_value(), child_dataset_sha256="d" * 64)
        rows = AD.ledger_rows(proposal)
        self.assertEqual(rows["count"], 1)
        self.assertTrue(rows["rows"][0]["counts_as_trial"])
        self.assertEqual(rows["rows"][0]["parent"], "INV1-E03")

    def test_audit_reports_depth_and_refusals(self):
        ok = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                        budget=budget_value(), child_dataset_sha256="d" * 64)
        refused = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                             budget=budget_value(max_children=0),
                             child_dataset_sha256="d" * 64)
        result = AD.audit([ok, refused], confirmation={"dataset_sha256": "e" * 64})
        self.assertEqual(result["children"], 1)
        self.assertEqual(result["refused_proposals"], 1)
        self.assertEqual(result["max_depth"], 1)
        self.assertTrue(result["confirmation_untouched"])

    def test_audit_refuses_a_contaminated_child(self):
        proposal = AD.propose(parent(), cost_diagnosis(), [cost_variant()],
                              budget=budget_value(), child_dataset_sha256="d" * 64)
        proposal["children"][0]["dataset_sha256"] = "e" * 64
        with self.assertRaisesRegex(Exception, "ADAPT_CONFIRMATION_CONTAMINATION"):
            AD.audit([proposal], confirmation={"dataset_sha256": "e" * 64})


class ComparisonTests(unittest.TestCase):
    def test_designs_are_not_run_and_executable(self):
        for name in ("GENERATION_LANES", "INTERPRETATION", "MEMORY"):
            design = C.design(name)
            self.assertEqual(design["status"], "NOT_RUN")
            self.assertGreaterEqual(len(design["arms"]), 2)
            self.assertTrue(design["blocked_by"])
            self.assertTrue(design["executable_offline"])
            self.assertEqual(design["authorises"], [])

    def test_unknown_protocol_is_refused(self):
        with self.assertRaisesRegex(Exception, "COMPARISON_UNKNOWN"):
            C.design("SOMETHING")

    def test_generation_comparison_runs_every_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = C.run_generation(objective(), arm_provider, Path(tmp) / "gen",
                                      index=memory_index(), specs=SPECS)
            self.assertEqual(result["status"], "OFFLINE_SYNTHETIC_EXECUTION")
            self.assertEqual(sorted(result["by_arm"]), sorted(C.ARMS))
            self.assertEqual(result["count"], len(C.ARMS) * 2)
            self.assertEqual(result["failures"], [])
            self.assertEqual(result["endpoint"]["measurement_ready"], "NOT_RUN")

    def test_an_arm_failure_is_recorded_not_dropped(self):
        def broken(arm, number=1):
            if arm == "FORGE_MEASURE":
                return O.FixtureProvider([{"match": "Stage 1:", "reply": ideas()},
                                          {"match": "Stage 2:", "reply": {"cards": []}}])
            return arm_provider(arm, number)
        with tempfile.TemporaryDirectory() as tmp:
            result = C.run_generation(objective(), broken, Path(tmp) / "gen",
                                      index=memory_index(), specs=SPECS)
            self.assertEqual(result["by_arm"]["FORGE_MEASURE"]["failures"], 1)
            failed = [row for row in result["failures"] if row["arm"] == "FORGE_MEASURE"]
            self.assertEqual(failed[0]["status"], "ARM_FAILED")
            self.assertEqual(result["count"], (len(C.ARMS) - 1) * 2)

    def test_seal_hides_the_arm_and_keeps_a_separate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            execution = C.run_generation(objective(), arm_provider, Path(tmp) / "gen",
                                          index=memory_index(), specs=SPECS)
        sealed = C.seal(execution)
        self.assertTrue(all("arm" not in item for item in sealed["sheet"]["items"]))
        self.assertEqual(len(sealed["key_sha256"]), 64)
        self.assertTrue(all("arm" in row for row in sealed["key"]))
        self.assertEqual({row["arm"] for row in sealed["key"]}, set(C.ARMS))

    def test_score_without_ratings_is_not_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            execution = C.run_generation(objective(), arm_provider, Path(tmp) / "gen",
                                          index=memory_index(), specs=SPECS)
        result = C.score(execution)
        self.assertEqual(result["status"], "NOT_RUN")
        self.assertIn("HUMAN", result["reason"])

    def test_paired_comparison_produces_a_contrast(self):
        with tempfile.TemporaryDirectory() as tmp:
            execution = C.run_generation(objective(), arm_provider,
                                          Path(tmp) / "gen", index=memory_index(),
                                          specs=SPECS)
        sealed = C.seal(execution)
        ratings = []
        for item in sealed["sheet"]["items"]:
            for rater, ready in (("r1", True), ("r2", False)):
                ratings.append({"item_id": item["item_id"], "rater": rater,
                                 "source": "HUMAN", "measurement_ready": ready,
                                 "source_feasible": True, "novelty": 3,
                                 "economic_significance": 3})
        result = C.score(execution, ratings)
        self.assertEqual(result["status"], "DESCRIPTIVE")
        self.assertTrue(result["comparisons"])
        for row in result["comparisons"]:
            self.assertEqual(row["pairs"], 1)
            self.assertIsNotNone(row["difference"])

    def test_score_refuses_a_model_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            execution = C.run_generation(objective(), arm_provider, Path(tmp) / "gen",
                                          index=memory_index(), specs=SPECS)
        with self.assertRaisesRegex(Exception, "MODEL_SOURCE"):
            C.score(execution, ratings=[{"item_id": "I0001", "rater": "r1",
                                         "source": "MODEL", "measurement_ready": True,
                                         "source_feasible": True, "novelty": 3,
                                         "economic_significance": 3}])

    def test_memory_comparison_shows_the_prompt_difference(self):
        def providers(arm, number=1):
            if arm == "MEMORY_ENABLED":
                return O.FixtureProvider([
                    {"match": "do not repeat a closed mechanism", "reply": ideas()},
                    {"match": "Stage 2:", "reply": {"cards": [card(), second_card()],
                                                    "rejected": []}}])
            return O.FixtureProvider([
                {"match": "Stage 1:", "reply": ideas()},
                {"match": "Stage 2:", "reply": {"cards": [card(), second_card()],
                                                "rejected": []}}])
        with tempfile.TemporaryDirectory() as tmp:
            result = C.run_memory(objective(), providers, Path(tmp) / "mem",
                                  index=memory_index(), specs=SPECS)
        self.assertEqual(result["status"], "OFFLINE_SYNTHETIC_COMPARISON")
        self.assertTrue(result["prompts"]["different"])
        self.assertTrue(result["prompts"]["enabled_has_prior_record"])
        self.assertFalse(result["prompts"]["disabled_has_prior_record"])
        self.assertEqual(result["endpoint"]["measurement_ready"], "NOT_RUN")

    def test_interpretation_without_labels_is_not_run(self):
        result = C.run_interpretation([record()])
        self.assertEqual(result["status"], "NOT_RUN")
        self.assertIn("HUMAN", result["reason"])

    def test_interpretation_with_labels_is_descriptive(self):
        result = C.run_interpretation(
            [record(), record(hypothesis_id="PRIOR-2", stage="TEMPER",
                              classification="NO_POSITIVE_NET_PERFORMANCE",
                              reason=None, result_sha256="c1" * 32)],
            labels=[T.MEASUREMENT_FAILURE, T.PORTFOLIO_COST_FAILURE])
        self.assertEqual(result["status"], "DESCRIPTIVE_SYNTHETIC_NOT_A_RESULT")
        self.assertEqual(result["n"], 2)
        self.assertEqual(result["jev_top1"], 1.0)
        self.assertEqual(result["authorises"], [])

    def test_interpretation_reports_the_assisted_arm(self):
        records = [record(), record(hypothesis_id="PRIOR-2", stage="TEMPER",
                                    classification="NO_POSITIVE_NET_PERFORMANCE",
                                    reason=None, result_sha256="c1" * 32)]
        advisories = []
        for value in records:
            payload = J.prepare_advisory_request(J.diagnose(value))
            advisories.append(J.import_advisory(
                {"advisory_only": True, "payload_sha256": payload["payload_sha256"],
                 "claims": [{"claim": "A competing reading.",
                             "evidence_sha256": payload["context"]["evidence"][0]["sha256"],
                             "confidence": "LOW"}]}, payload))
        result = C.run_interpretation(
            records, labels=[T.MEASUREMENT_FAILURE, T.PORTFOLIO_COST_FAILURE],
            advisories=advisories)
        self.assertEqual(result["arms"], ["DETERMINISTIC_JEV", "JEV_WITH_ADVISORY",
                                          "STAGE_PRIOR_BASELINE"])
        self.assertEqual(result["advisory"]["changed_labels"], 0)
        self.assertEqual(result["advisory"]["status"], "LABELS_UNCHANGED_BY_ADVISORY")

    def test_efficiency_reports_calls_and_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            execution = C.run_generation(objective(), arm_provider, Path(tmp) / "gen",
                                          index=memory_index(), specs=SPECS)
        report = C.efficiency(execution)
        self.assertEqual(report["status"], "DESCRIPTIVE_OFFLINE")
        rows = {row["arm"]: row for row in report["rows"]}
        self.assertEqual(rows["FORGE_M_CRITIQUE"]["calls_per_card"], 3.0)
        self.assertEqual(rows["FORGE_M"]["calls_per_card"], 1.0)
        self.assertTrue(report["observations"]["two_stage_arms_repeat_the_catalogue"])


class DemoTests(unittest.TestCase):
    def test_demo_loop_completes_and_shows_memory_influence(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            summary = C.demo_loop(out)
            self.assertEqual(summary["status"], "DEMO_COMPLETE")
            self.assertEqual(summary["claim"], "OFFLINE_FIXTURE_DEMONSTRATION_ONLY")
            self.assertTrue(summary["influence"]["prior_record_in_inv2_prompt"])
            self.assertFalse(summary["influence"]["prior_record_in_inv1_prompt"])
            self.assertTrue(summary["influence"]["inv2_card_cites_prior"])
            self.assertGreater(summary["influence"]["brief_records_supplied"], 0)
            self.assertEqual(summary["adaptation"]["proposed"], "PROPOSED")
            self.assertEqual(summary["adaptation"]["cost_capped"], "REFUSED")
            self.assertEqual(summary["adaptation"]["contaminated"], "REFUSED")
            self.assertEqual(summary["comparison"]["generation_status"],
                             "OFFLINE_SYNTHETIC_EXECUTION")
            self.assertEqual(summary["comparison"]["endpoint"], "NOT_RUN")
            self.assertEqual(summary["comparison"]["advisory_changed_labels"], 0)
            self.assertEqual(summary["authorises"], [])
            for name in ("summary.json", "inv1-handoff.json", "inv2-handoff.json",
                         "inv2-brief.json", "consumers.json", "adaptation.json",
                         "comparison.json"):
                self.assertTrue((out / name).is_file(), name)

    def test_demo_is_create_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            C.demo_loop(out)
            with self.assertRaisesRegex(Exception, "DEMO_EXISTS"):
                C.demo_loop(out)


class CliTests(unittest.TestCase):
    def test_compare_command_exits_zero(self):
        self.assertEqual(main(["compare", "--protocol", "MEMORY"]), 0)

    def test_loop_demo_command_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["loop-demo", "--out", str(Path(tmp) / "demo")]), 0)

    def test_unknown_protocol_exits_two(self):
        self.assertEqual(main(["compare", "--protocol", "SOMETHING"]), 2)

"""WP-11: the Jev advisory path through the V002 provider layer.

Every reply is a fixture or a replay. No network, credential or live provider is
used. The deterministic diagnosis is the record; the advisory reading is data
that can never change it.
"""
from __future__ import annotations

import inspect
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError
from src.research.intelligence_v1 import consumers as CON
from src.research.intelligence_v1 import jev as J
from src.research.intelligence_v1 import provider_registry_v2 as P
from src.research.intelligence_v1.provider_budget_v2 import SpendLedger

MODEL = "claude-opus-5-5"
PROGRAMME = "PRG-JEV"
RESULT_HASH = "a1" * 32
DATASET_HASH = "b2" * 32


def record():
    return {
        "hypothesis_id": "LIVE-1", "stage": "WHETSTONE",
        "classification": "NO_INCREMENTAL_SKILL",
        "mechanism": "A slow fundamental signal predicts the next-month return.",
        "predictor": "fundamental score", "outcome_variable": "next-month return",
        "lesson": "The model did not beat the declared baseline.",
        "tags": ["synthetic", "family:value"],
        "result_sha256": RESULT_HASH, "dataset_sha256": DATASET_HASH,
        "design": {"covariance": "HC3", "entity": "firm", "power": {"mde": 0.01},
                   "placebo": {"kind": "shuffled"}, "confirmation": "NOT_RUN"},
    }


def routing(*, role=True):
    routes = {}
    if role:
        routes["JEV_INTERPRETATION"] = {
            "adapter": "TEST_FIXTURE", "model_id": MODEL, "reasoning": "medium",
            "max_output_tokens": 1000, "response_json": True,
            "schema": J.RESPONSE_OUTPUT_SCHEMA, "schema_name": "jev_advisory_v2",
        }
    else:
        routes["GENERATION"] = {
            "adapter": "TEST_FIXTURE", "model_id": MODEL, "reasoning": "medium",
            "max_output_tokens": 1000, "response_json": True,
            "schema": {"type": "object", "properties": {"answer": {"type": "string"}},
                       "required": ["answer"], "additionalProperties": False},
            "schema_name": "answer_v1",
        }
    return P.routing({
        "schema": P.ROUTING_SCHEMA, "owner": "test-owner", "programme_id": PROGRAMME,
        "fixture": True, "routes": routes,
        "ceilings": {"max_calls": 8, "max_tokens": 100_000, "max_usd": "1.00",
                     "max_retries": 0, "timeout_s": 5},
        "credential_envs": {},
    })


def reply_for(request, **over):
    base = {
        "interpretation": "The model result is consistent with a weak or noisy predictor.",
        "competing_explanations": ["The model class could not represent the relation."],
        "evidence_refs": [request["evidence_refs"][0]],
        "confidence": "LOW",
        "limitations": ["One synthetic record only."],
        "suggested_follow_ups": ["Declare a simpler model and a stronger baseline."],
        "advisory_only": True,
        "payload_sha256": request["payload_sha256"],
    }
    base.update(over)
    return base


class JevLiveTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.diagnosis = J.diagnose(record())

    def tearDown(self):
        self._tmp.cleanup()

    def providers(self, replies, *, routing_value=None, transport=None):
        value = routing_value or routing()
        store = SpendLedger(self.home / "spend.jsonl", programme_id=PROGRAMME)
        transport = transport or P.FixtureTransport(replies)
        return P.ProviderSet(value, transport=transport, ledger=store), store

    def test_a_fixture_advisory_runs_through_the_provider_layer(self):
        request = J.advisory_request(self.diagnosis)
        providers, _ = self.providers([
            {"model_id": MODEL, "json": reply_for(request),
             "usage": {"input_tokens": 40, "output_tokens": 30}}])
        result = J.run_advisory(self.diagnosis, providers)
        self.assertEqual(result["status"], "ADVISORY_ONLY_NOT_EVIDENCE")
        self.assertEqual(result["response"]["schema"], J.RESPONSE_SCHEMA)
        self.assertEqual(result["response"]["record_sha256"],
                         self.diagnosis["diagnosis_sha256"])
        self.assertEqual(result["response"]["evidence_refs"],
                         [self.diagnosis["evidence"][0]["sha256"]])
        self.assertFalse(result["scientific_conclusion_changed"])
        self.assertEqual(result["authorises"], [])
        self.assertEqual(providers.records[0]["status"], "OK")
        self.assertEqual(providers.records[0]["role"], "JEV_INTERPRETATION")

    def test_every_evidence_ref_resolves_to_the_record(self):
        request = J.advisory_request(self.diagnosis)
        response = J.import_advisory_v2(reply_for(request), request)
        known = {row["sha256"] for row in self.diagnosis["evidence"]}
        self.assertTrue(set(response["evidence_refs"]) <= known)

    def test_a_fabricated_evidence_ref_is_refused(self):
        request = J.advisory_request(self.diagnosis)
        with self.assertRaisesRegex(IntelligenceError, "JEV_EVIDENCE_UNKNOWN"):
            J.import_advisory_v2(reply_for(request, evidence_refs=["f" * 64]), request)

    def test_a_changed_classification_is_refused(self):
        request = J.advisory_request(self.diagnosis)
        with self.assertRaisesRegex(IntelligenceError, "JEV_CLASSIFICATION_CHANGE"):
            J.import_advisory_v2(reply_for(request, classification="SUPPORTED"), request)

    def test_a_changed_failure_class_is_refused(self):
        request = J.advisory_request(self.diagnosis)
        with self.assertRaisesRegex(IntelligenceError, "JEV_CLASSIFICATION_CHANGE"):
            J.import_advisory_v2(reply_for(request, failure_class="MECHANISM_FALSIFIED"),
                                 request)

    def test_an_unknown_reply_field_is_refused(self):
        request = J.advisory_request(self.diagnosis)
        reply = reply_for(request)
        reply["confirmation_required"] = False
        with self.assertRaisesRegex(IntelligenceError, "JEV_SCHEMA:unknown_fields"):
            J.import_advisory_v2(reply, request)

    def test_a_false_advisory_flag_is_refused(self):
        request = J.advisory_request(self.diagnosis)
        with self.assertRaisesRegex(IntelligenceError, "JEV_ADVISORY_ONLY"):
            J.import_advisory_v2(reply_for(request, advisory_only=False), request)

    def test_an_authority_claim_is_refused(self):
        request = J.advisory_request(self.diagnosis)
        with self.assertRaisesRegex(IntelligenceError, "JEV_AUTHORITY"):
            J.import_advisory_v2(reply_for(request, authorises=["campaign change"]), request)

    def test_no_call_without_an_authorised_role(self):
        providers, _ = self.providers(
            [{"model_id": MODEL, "json": {"answer": "unused"}}],
            routing_value=routing(role=False))
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_ROLE_NOT_AUTHORISED"):
            J.run_advisory(self.diagnosis, providers)
        self.assertEqual(providers.records, [])

    def test_replay_reproduces_without_a_dispatch(self):
        request = J.advisory_request(self.diagnosis)
        first, _ = self.providers([
            {"model_id": MODEL, "json": reply_for(request),
             "usage": {"input_tokens": 40, "output_tokens": 30}}])
        one = J.run_advisory(self.diagnosis, first)
        identity = first.records[0]["request_sha256"]
        replay = P.ReplayTransport([{"request_sha256": identity, "model_id": MODEL,
                                     "reply": reply_for(request)}])
        second, _ = self.providers([], transport=replay)
        two = J.run_advisory(self.diagnosis, second)
        self.assertEqual(one["response"], two["response"])
        self.assertTrue(second.records[0]["replay"])

    def test_the_v002_response_passes_the_consumer_guard(self):
        request = J.advisory_request(self.diagnosis)
        response = J.import_advisory_v2(reply_for(request), request)
        checked = CON.guard(response, self.diagnosis)
        self.assertEqual(checked["status"], "ADVISORY_BOUNDARY_HELD")

    def test_the_armoury_consumer_is_a_proposal_only(self):
        proposal = CON.armoury_proposal(self.diagnosis, lesson="Synthetic lesson.")
        self.assertTrue(proposal["advisory_only"])
        self.assertFalse(proposal["written"])
        self.assertEqual(proposal["authorises"], [])
        self.assertEqual(proposal["append"]["classification"],
                         self.diagnosis["classification"])

    def test_the_new_layer_never_reads_the_legacy_credential(self):
        source = inspect.getsource(J)
        self.assertNotIn("TYPESAFE", source)
        self.assertEqual(J.LEGACY_PROVIDER_STATUS, "HISTORICAL")


if __name__ == "__main__":
    unittest.main()

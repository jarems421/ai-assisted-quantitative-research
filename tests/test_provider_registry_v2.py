"""WP-09: registry V002, role routing, identity and structured output."""
from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError
from src.research.intelligence_v1 import provider_registry_v2 as P
from src.research.intelligence_v1.provider_budget_v2 import SpendLedger

MODEL = "claude-opus-5-5"
PROMPT = "Return one short JSON object with an answer field."
SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}},
          "required": ["answer"], "additionalProperties": False}


def routing(*, max_calls=4, max_retries=1, max_usd="1.00"):
    return P.routing({
        "schema": P.ROUTING_SCHEMA, "owner": "test-owner", "programme_id": "PRG-TEST",
        "fixture": True,
        "routes": {"GENERATION": {
            "adapter": "TEST_FIXTURE", "model_id": MODEL, "reasoning": "medium",
            "max_output_tokens": 1000, "response_json": True,
            "schema": SCHEMA, "schema_name": "answer_v1"}},
        "ceilings": {"max_calls": max_calls, "max_tokens": 100_000,
                     "max_usd": max_usd, "max_retries": max_retries,
                     "timeout_s": 5},
        "credential_envs": {},
    })


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def providers(self, replies, *, routing_value=None):
        value = routing_value or routing()
        store = SpendLedger(self.home / f"spend-{uuid.uuid4().hex}.jsonl",
                            programme_id="PRG-TEST")
        return P.ProviderSet(value, transport=P.FixtureTransport(replies), ledger=store), store

    def test_verified_registry_facts_carry_a_source(self):
        sol = P.model("gpt-6.2-sol")
        self.assertEqual(sol["status"], "ACTIVE")
        self.assertEqual(sol["price_state"], "VERIFIED")
        self.assertEqual(sol["price_input_usd_per_mtok"], "2.00")
        self.assertEqual(sol["price_output_usd_per_mtok"], "10.00")
        self.assertEqual(sol["knowledge_cutoff"], "2026-06-01")
        self.assertIn("developers.openai.com", sol["source_url"])
        self.assertEqual(sol["verified_at"], P.VERIFIED_AT)
        astra = P.model("gpt-6.2-astra")
        self.assertEqual((astra["price_input_usd_per_mtok"],
                          astra["price_output_usd_per_mtok"]), ("8.00", "40.00"))
        self.assertEqual(astra["knowledge_cutoff"], "2026-05-18")

    def test_carbon_price_is_unverified_and_a_route_is_refused(self):
        carbon = P.model("gemini-4-carbon")
        self.assertEqual(carbon["price_state"], "UNVERIFIED_CONFLICT")
        self.assertIsNone(carbon["price_input_usd_per_mtok"])
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_PRICE_UNVERIFIED"):
            P.routable("gemini-4-carbon", adapter="GEMINI_GENERATE_CONTENT")

    def test_deprecated_argon_is_refused(self):
        argon = P.model("gemini-4-argon")
        self.assertEqual(argon["status"], "DEPRECATED")
        self.assertEqual(argon["routes_to"], "gemini-4-carbon")
        self.assertEqual(argon["shutdown_date"], "2026-12-15")
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_MODEL_DEPRECATED"):
            P.routable("gemini-4-argon", adapter="GEMINI_GENERATE_CONTENT")

    def test_role_is_required(self):
        providers, _ = self.providers([{"model_id": MODEL, "json": {"answer": "ok"}}])
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_ROLE_NOT_AUTHORISED"):
            providers.complete(PROMPT, role="UNKNOWN")
        with self.assertRaises(TypeError):
            providers.complete(PROMPT)

    def test_fixture_is_refused_in_a_production_routing(self):
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_FIXTURE_IN_PRODUCTION"):
            P.routing({
                "schema": P.ROUTING_SCHEMA, "owner": "owner", "programme_id": "PRG",
                "fixture": False,
                "routes": {"GENERATION": {
                    "adapter": "TEST_FIXTURE", "model_id": MODEL,
                    "reasoning": "medium", "max_output_tokens": 100,
                    "response_json": True}},
                "ceilings": {"max_calls": 1, "max_tokens": 1000, "max_usd": "1.00",
                             "max_retries": 0, "timeout_s": 5},
                "credential_envs": {}})

    def test_a_live_transport_cannot_serve_a_fixture_routing(self):
        class Live:
            kind = "LIVE_VENDOR"

        store = SpendLedger(self.home / "spend.jsonl", programme_id="PRG-TEST")
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_FIXTURE_REQUIRED"):
            P.ProviderSet(routing(), transport=Live(), ledger=store)

    def test_routing_is_frozen_by_hash(self):
        value = routing()
        changed = json.loads(json.dumps(value))
        changed["ceilings"]["max_calls"] += 1
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_ROUTING_CHANGED"):
            P.verify_routing(changed)
        rebuilt = P.routing({key: item for key, item in value.items()
                             if key not in {"routing_sha256", "authorises"}})
        self.assertEqual(rebuilt["routing_sha256"], value["routing_sha256"])

    def test_model_mismatch_is_refused_and_recorded(self):
        providers, store = self.providers([
            {"model_id": "gpt-6.2-sol", "json": {"answer": "wrong model"},
             "usage": {"input_tokens": 5, "output_tokens": 5}}])
        with self.assertRaisesRegex(IntelligenceError,
                                    "PROVIDER_FAILED:PROVIDER_MODEL_MISMATCH"):
            providers.complete(PROMPT, role="GENERATION")
        record = providers.records[0]
        self.assertEqual(record["status"], "FAILED")
        self.assertEqual(record["model_returned"], "gpt-6.2-sol")
        self.assertEqual(record["code"], "PROVIDER_MODEL_MISMATCH")
        settlements = [row for row in store.rows() if row["kind"] == "SETTLEMENT"]
        self.assertEqual(settlements[0]["code"], "PROVIDER_MODEL_MISMATCH")

    def test_structured_output_is_validated_and_never_repaired(self):
        providers, _ = self.providers([
            {"model_id": MODEL, "json": {"answer": "ok"},
             "usage": {"input_tokens": 5, "output_tokens": 5}}])
        self.assertEqual(providers.complete(PROMPT, role="GENERATION"), {"answer": "ok"})
        self.assertEqual(providers.records[0]["model_returned"], MODEL)
        self.assertEqual(providers.records[0]["usage_state"], "REPORTED")

        broken, _ = self.providers([
            {"model_id": MODEL, "json": {"other": "no answer"},
             "usage": {"input_tokens": 5, "output_tokens": 5}}])
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_SCHEMA_VIOLATION"):
            broken.complete(PROMPT, role="GENERATION")

        invalid, _ = self.providers([{"model_id": MODEL, "text": "not json"}])
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_INVALID_JSON"):
            invalid.complete(PROMPT, role="GENERATION")

    def test_each_vendor_request_has_its_documented_fields(self):
        anthropic = P.build_request(
            {"adapter": "ANTHROPIC_MESSAGES", "model_id": "claude-opus-5-5",
             "reasoning": "high", "max_output_tokens": 100, "response_json": True,
             "schema": SCHEMA, "schema_name": "answer_v1"}, "hello")
        self.assertEqual(anthropic["model"], "claude-opus-5-5")
        self.assertEqual(anthropic["max_tokens"], 100)
        self.assertEqual(anthropic["output_config"]["effort"], "high")
        self.assertEqual(anthropic["output_config"]["format"]["type"], "json_schema")
        openai = P.build_request(
            {"adapter": "OPENAI_RESPONSES", "model_id": "gpt-6.2-sol",
             "reasoning": "medium", "max_output_tokens": 100, "response_json": True,
             "schema": SCHEMA, "schema_name": "answer_v1"}, "hello")
        self.assertEqual(openai["reasoning"]["effort"], "medium")
        self.assertIs(openai["text"]["format"]["strict"], True)
        gemini = P.build_request(
            {"adapter": "GEMINI_GENERATE_CONTENT", "model_id": "gemini-4-carbon",
             "reasoning": "HIGH", "max_output_tokens": 100, "response_json": True,
             "schema": SCHEMA, "schema_name": "answer_v1"}, "hello")
        self.assertEqual(gemini["generationConfig"]["thinkingConfig"]["thinkingLevel"],
                         "HIGH")
        self.assertEqual(gemini["generationConfig"]["responseSchema"], SCHEMA)

    def test_replay_refuses_a_null_or_different_request(self):
        value = routing()
        request = P.build_request(value["routes"]["GENERATION"], PROMPT)
        store = self.home / "replay"
        P.record_reply(store, adapter="TEST_FIXTURE", request=request, model_id=MODEL,
                       reply={"answer": "ok"}, usage={"input_tokens": 5, "output_tokens": 5})
        replay = P.ReplayTransport(P.replay_rows(store))
        spend = SpendLedger(self.home / "spend.jsonl", programme_id="PRG-TEST")
        providers = P.ProviderSet(value, transport=replay, ledger=spend)
        self.assertEqual(providers.complete(PROMPT, role="GENERATION"), {"answer": "ok"})
        self.assertTrue(providers.records[0]["replay"])

        fresh = P.ReplayTransport(P.replay_rows(store))
        other = P.ProviderSet(value, transport=fresh,
                              ledger=SpendLedger(self.home / "spend2.jsonl",
                                                 programme_id="PRG-TEST"))
        with self.assertRaisesRegex(IntelligenceError, "REPLAY_REQUEST_MISMATCH"):
            other.complete(PROMPT + " changed", role="GENERATION")

        with self.assertRaisesRegex(IntelligenceError, "REPLAY_NULL_HASH"):
            P.ReplayTransport([{"request_sha256": None, "model_id": MODEL,
                                "reply": {"answer": "x"}}])

    def test_live_transport_reads_no_credential_at_construction(self):
        transport = P.LiveTransport({"ANTHROPIC_MESSAGES": "ANTHROPIC_API_KEY"})
        self.assertEqual(transport.kind, "LIVE_VENDOR")
        self.assertEqual(transport.credential_envs["ANTHROPIC_MESSAGES"],
                         "ANTHROPIC_API_KEY")


if __name__ == "__main__":
    unittest.main()

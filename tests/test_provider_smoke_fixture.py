"""WP-12: activation smoke on the fixture, replay and guarded live paths."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError
from src.research.intelligence_v1 import provider_registry_v2 as P
from src.research.intelligence_v1 import smoke as S

MODEL = "claude-opus-5-5"
ASTRA = "gpt-6.2-astra"
PROGRAMME = "PRG-SMOKE"


def fixture_routing(*, model=MODEL, max_usd="1.00"):
    return P.routing({
        "schema": P.ROUTING_SCHEMA, "owner": "test-owner", "programme_id": PROGRAMME,
        "fixture": True,
        "routes": {"GENERATION": {
            "adapter": "TEST_FIXTURE", "model_id": model, "reasoning": "medium",
            "max_output_tokens": 1000, "response_json": True,
            "schema": S.SMOKE_SCHEMA, "schema_name": "provider_smoke_v1"}},
        "ceilings": {"max_calls": 1, "max_tokens": 100_000, "max_usd": max_usd,
                     "max_retries": 0, "timeout_s": 5},
        "credential_envs": {},
    })


def production_routing(home, *, adapter="ANTHROPIC_MESSAGES", model=MODEL,
                       max_usd="1.00", ledger=True):
    return P.routing({
        "schema": P.ROUTING_SCHEMA, "owner": "test-owner", "programme_id": PROGRAMME,
        "fixture": False,
        "ledger_path": (str((home / "spend.jsonl").resolve()) if ledger else None),
        "routes": {"GENERATION": {
            "adapter": adapter, "model_id": model, "reasoning": "medium",
            "max_output_tokens": 256, "response_json": True,
            "schema": S.SMOKE_SCHEMA, "schema_name": "provider_smoke_v1"}},
        "ceilings": {"max_calls": 1, "max_tokens": 100_000, "max_usd": max_usd,
                     "max_retries": 0, "timeout_s": 60},
        "credential_envs": {adapter: "TEST_SMOKE_KEY"},
    })


def authorisation(routing, *, adapter="ANTHROPIC_MESSAGES", model=MODEL):
    return {
        "schema": S.AUTHORISATION_SCHEMA, "owner": "test-owner",
        "programme_id": PROGRAMME, "adapter": adapter, "model_id": model,
        "max_usd": "1.00", "created_at": "2026-12-11T00:00:00+00:00",
        "authorises": [],
    }


def reply(*, model=MODEL, body=None, usage=None):
    return {"model_id": model, "json": body or {"status": "ok", "model": model},
            "usage": usage or {"input_tokens": 12, "output_tokens": 8}}


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_fixture_smoke_passes_with_identity_schema_and_usage(self):
        out = self.home / "receipt.json"
        value = S.smoke(fixture_routing(), replies=[reply()], out=out)
        self.assertEqual(value["status"], "PASS")
        self.assertEqual(value["vendor"], "anthropic")
        self.assertEqual(value["model_returned"], MODEL)
        self.assertEqual(value["usage"]["input_tokens"], 12)
        self.assertTrue(value["fixture"])
        self.assertFalse(value["replay"])
        self.assertTrue(out.is_file())
        raw = out.read_text(encoding="utf-8")
        self.assertNotIn(S.SMOKE_PROMPT, raw)
        self.assertNotIn("Return one JSON object", raw)

    def test_the_receipt_carries_no_body_and_no_credential(self):
        value = S.smoke(fixture_routing(), replies=[reply()])
        raw = json.dumps(value)
        self.assertNotIn("Return one JSON object", raw)
        self.assertNotIn("TEST_SMOKE_KEY", raw)
        self.assertEqual(value["authorises"], [])
        self.assertEqual(set(value["usage"]),
                         {"input_tokens", "output_tokens", "reasoning_tokens",
                          "usage_state"})

    def test_a_missing_credential_refuses_before_dispatch(self):
        routing = production_routing(self.home)
        out = self.home / "receipt.json"
        with self.assertRaisesRegex(IntelligenceError, "SMOKE_CREDENTIAL_MISSING"):
            S.smoke(routing, live=True, authorisation_value=authorisation(routing),
                    environ={}, out=out)
        self.assertFalse(out.exists())
        self.assertFalse((self.home / "spend.jsonl").exists())

    def test_a_one_cent_ceiling_is_refused(self):
        routing = production_routing(self.home, adapter="OPENAI_RESPONSES",
                                     model=ASTRA, max_usd="0.01")
        with self.assertRaisesRegex(IntelligenceError, "SMOKE_CEILING"):
            S.smoke(routing, live=True,
                    authorisation_value=authorisation(routing, adapter="OPENAI_RESPONSES",
                                                      model=ASTRA),
                    environ={"TEST_SMOKE_KEY": "not-a-real-key"})

    def test_a_live_smoke_without_authorisation_is_refused(self):
        routing = production_routing(self.home)
        with self.assertRaisesRegex(IntelligenceError, "SMOKE_NOT_AUTHORISED"):
            S.smoke(routing, live=True, authorisation_value=None,
                    environ={"TEST_SMOKE_KEY": "not-a-real-key"})

    def test_a_production_smoke_requires_the_declared_ledger_path(self):
        routing = production_routing(self.home, ledger=False)
        with self.assertRaisesRegex(IntelligenceError, "SMOKE_LEDGER_REQUIRED"):
            S.smoke(routing, live=True, authorisation_value=authorisation(routing),
                    environ={"TEST_SMOKE_KEY": "not-a-real-key"})

    def test_an_identity_mismatch_is_refused(self):
        with self.assertRaisesRegex(IntelligenceError, "SMOKE_MODEL_MISMATCH"):
            S.smoke(fixture_routing(), replies=[reply(model="gpt-6.2-sol")])

    def test_a_schema_failure_is_refused(self):
        with self.assertRaisesRegex(IntelligenceError, "SMOKE_SCHEMA"):
            S.smoke(fixture_routing(), replies=[reply(body={"status": "ok"})])

    def test_a_replay_smoke_reproduces_without_a_dispatch(self):
        first = S.smoke(fixture_routing(), replies=[reply()])
        request = first["request_sha256"]
        rows = [{"request_sha256": request, "model_id": MODEL,
                 "reply": {"status": "ok", "model": MODEL},
                 "usage": {"input_tokens": 12, "output_tokens": 8}}]
        value = S.smoke(fixture_routing(), replay=rows)
        self.assertTrue(value["replay"])
        self.assertEqual(value["request_sha256"], request)
        self.assertEqual(value["status"], "PASS")

    def test_a_caller_transport_is_refused_on_the_live_path(self):
        routing = production_routing(self.home)
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_TRANSPORT_INJECTED"):
            S.smoke(routing, live=True, authorisation_value=authorisation(routing),
                    environ={"TEST_SMOKE_KEY": "not-a-real-key"},
                    transport=P.FixtureTransport([reply()]))


if __name__ == "__main__":
    unittest.main()

"""WP-10: the spend ledger, retry reservations and cross-process ceilings."""
from __future__ import annotations

import json
import tempfile
import threading
import unittest
from decimal import Decimal
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError
from src.research.intelligence_v1.provider_budget_v2 import SpendLedger, usd
from src.research.intelligence_v1 import provider_registry_v2 as P

MODEL = "claude-opus-5-5"
PROMPT = "Return one short JSON object with an answer field."


def routing(*, fixture=True, max_calls=4, max_retries=1, max_usd="1.00",
            max_tokens=100_000, ledger_path=None):
    return P.routing({
        "schema": P.ROUTING_SCHEMA, "owner": "test-owner", "programme_id": "PRG-TEST",
        "ledger_path": (str(Path(ledger_path).resolve()) if ledger_path else None),
        "fixture": fixture,
        "routes": {"GENERATION": {
            "adapter": "TEST_FIXTURE" if fixture else "ANTHROPIC_MESSAGES",
            "model_id": MODEL, "reasoning": "medium", "max_output_tokens": 1000,
            "response_json": True,
            "schema": {"type": "object", "properties": {"answer": {"type": "string"}},
                       "required": ["answer"], "additionalProperties": False},
            "schema_name": "answer_v1"}},
        "ceilings": {"max_calls": max_calls, "max_tokens": max_tokens,
                     "max_usd": max_usd, "max_retries": max_retries,
                     "timeout_s": 5},
        "credential_envs": {} if fixture else {"ANTHROPIC_MESSAGES": "TEST_ANTHROPIC_KEY"},
    })


def worst():
    entry = P.model(MODEL)
    estimate = (len(PROMPT) + 3) // 4
    return P.worst_case_usd(entry, estimate, 1000)


def ledger(home, name="spend.jsonl"):
    return SpendLedger(Path(home) / name, programme_id="PRG-TEST")


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_second_ledger_object_sees_the_first_reservation(self):
        first = ledger(self.home)
        ceiling = {"max_calls": 10, "max_tokens": 1_000_000, "max_usd": "1.00"}
        first.reserve_batch(role="GENERATION", adapter="TEST_FIXTURE", model_id=MODEL,
                            request_sha256="a" * 64, call_id="call-one",
                            reserved_usd="0.90", attempts_authorised=1,
                            input_tokens_estimate=10, max_output_tokens=1000,
                            ceiling=ceiling)
        second = ledger(self.home)
        self.assertEqual(second.totals()["reserved_usd"], "0.900000")
        with self.assertRaisesRegex(IntelligenceError, "SPEND_USD_CEILING"):
            second.reserve_batch(role="GENERATION", adapter="TEST_FIXTURE",
                                 model_id=MODEL, request_sha256="b" * 64,
                                 call_id="call-two", reserved_usd="0.20",
                                 attempts_authorised=1, input_tokens_estimate=10,
                                 max_output_tokens=1000, ceiling=ceiling)

    def test_retry_reserves_the_whole_worst_case(self):
        routing_value = routing(max_calls=3, max_retries=1)
        transport = P.FixtureTransport([
            {"model_id": MODEL, "code": "RATE_LIMIT"},
            {"model_id": MODEL, "json": {"answer": "ok"},
             "usage": {"input_tokens": 5, "output_tokens": 5}},
        ])
        store = ledger(self.home)
        providers = P.ProviderSet(routing_value, transport=transport, ledger=store)
        self.assertEqual(providers.complete(PROMPT, role="GENERATION"), {"answer": "ok"})
        rows = store.rows()
        reservations = [row for row in rows if row["kind"] == "RESERVATION"]
        attempts = [row for row in rows if row["kind"] == "ATTEMPT"]
        settlements = [row for row in rows if row["kind"] == "SETTLEMENT"]
        self.assertEqual(len(reservations), 1)
        self.assertEqual(Decimal(reservations[0]["reserved_usd"]), worst() * 2)
        self.assertEqual(len(attempts), 2)
        self.assertEqual([row["status"] for row in settlements], ["FAILED", "OK"])
        self.assertEqual(store.totals()["attempts"], 2)

    def test_a_retry_that_exceeds_the_call_ceiling_is_refused(self):
        routing_value = routing(max_calls=1, max_retries=1)
        store = ledger(self.home)
        providers = P.ProviderSet(routing_value,
                                  transport=P.FixtureTransport([
                                      {"model_id": MODEL, "json": {"answer": "ok"}}]),
                                  ledger=store)
        with self.assertRaisesRegex(IntelligenceError, "SPEND_CALL_CEILING"):
            providers.complete(PROMPT, role="GENERATION")
        self.assertEqual(store.totals()["attempts"], 0)

    def test_twenty_threads_stay_within_the_call_ceiling(self):
        routing_value = routing(max_calls=5, max_retries=0)
        store = ledger(self.home)
        replies = [{"model_id": MODEL, "json": {"answer": f"ok-{i}"},
                    "usage": {"input_tokens": 5, "output_tokens": 5}}
                   for i in range(20)]
        providers = P.ProviderSet(routing_value, transport=P.FixtureTransport(replies),
                                  ledger=store)
        outcomes = []
        barrier = threading.Barrier(20)

        def run(index):
            barrier.wait()
            try:
                providers.complete(PROMPT + f" {index}", role="GENERATION")
                outcomes.append("OK")
            except IntelligenceError as error:
                outcomes.append(str(error).split(":")[0])

        threads = [threading.Thread(target=run, args=(index,)) for index in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(outcomes.count("OK"), 5)
        self.assertEqual(store.totals()["attempts"], 5)

    def test_non_finite_and_negative_money_are_refused(self):
        for value in ("Infinity", "NaN", "-1.00", "not-money"):
            with self.assertRaises(IntelligenceError):
                usd(value)
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_MAX_USD_NONFINITE"):
            routing(max_usd="Infinity")

    def test_a_changed_ledger_row_is_refused(self):
        store = ledger(self.home)
        store.reserve_batch(role="GENERATION", adapter="TEST_FIXTURE", model_id=MODEL,
                            request_sha256="c" * 64, call_id="call-one",
                            reserved_usd="0.10", attempts_authorised=1,
                            input_tokens_estimate=10, max_output_tokens=1000,
                            ceiling={"max_calls": 10, "max_tokens": 1_000_000,
                                     "max_usd": "1.00"})
        store.attempt(call_id="call-one", attempt=1)
        store.settle(call_id="call-one", attempt=1, status="OK", code=None,
                     usage_state="REPORTED", input_tokens=5, output_tokens=5,
                     reasoning_tokens=None, actual_usd="0.000120")
        lines = store.path.read_text(encoding="utf-8").splitlines()
        lines[-1] = lines[-1].replace('"OK"', '"NO"')
        store.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(IntelligenceError, "SPEND_ROW_CHANGED"):
            store.verify()

    def test_failed_attempt_is_recorded_and_never_released(self):
        routing_value = routing(max_calls=2, max_retries=0)
        store = ledger(self.home)
        providers = P.ProviderSet(routing_value,
                                  transport=P.FixtureTransport([
                                      {"model_id": MODEL, "code": "TIMEOUT"}]),
                                  ledger=store)
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_FAILED:TIMEOUT"):
            providers.complete(PROMPT, role="GENERATION")
        totals = store.totals()
        self.assertEqual(totals["attempts"], 1)
        self.assertEqual(totals["failed_attempts"], 1)
        self.assertEqual(Decimal(totals["reserved_usd"]), worst())
        self.assertEqual(Decimal(totals["spent_usd"]), worst())

    def test_unreported_usage_charges_the_reservation(self):
        routing_value = routing(max_calls=2, max_retries=0)
        store = ledger(self.home)
        providers = P.ProviderSet(routing_value,
                                  transport=P.FixtureTransport([
                                      {"model_id": MODEL, "json": {"answer": "ok"}}]),
                                  ledger=store)
        providers.complete(PROMPT, role="GENERATION")
        totals = store.totals()
        self.assertEqual(totals["reported_usage_rows"], 0)
        self.assertEqual(Decimal(totals["spent_usd"]), worst())
        self.assertEqual(providers.records[0]["usage_state"], "UNKNOWN")

    def test_settlement_is_written_once(self):
        store = ledger(self.home)
        store.reserve_batch(role="GENERATION", adapter="TEST_FIXTURE", model_id=MODEL,
                            request_sha256="d" * 64, call_id="call-one",
                            reserved_usd="0.10", attempts_authorised=1,
                            input_tokens_estimate=10, max_output_tokens=1000,
                            ceiling={"max_calls": 10, "max_tokens": 1_000_000,
                                     "max_usd": "1.00"})
        store.attempt(call_id="call-one", attempt=1)
        store.settle(call_id="call-one", attempt=1, status="OK", code=None,
                     usage_state="REPORTED", input_tokens=5, output_tokens=5,
                     reasoning_tokens=None, actual_usd="0.000120")
        with self.assertRaisesRegex(IntelligenceError, "SPEND_SETTLEMENT_REPEATED"):
            store.settle(call_id="call-one", attempt=1, status="OK", code=None,
                         usage_state="REPORTED", input_tokens=5, output_tokens=5,
                         reasoning_tokens=None, actual_usd="0.000120")

    def test_a_role_ceiling_is_tighter_than_the_global_one(self):
        base = json.loads(json.dumps(routing(max_calls=10, max_retries=0)))
        body = {key: item for key, item in base.items()
                if key not in {"routing_sha256", "authorises"}}
        body["role_ceilings"] = {"GENERATION": {
            "max_calls": 1, "max_tokens": 100_000, "max_usd": "1.00"}}
        value = P.routing(body)
        store = ledger(self.home)
        providers = P.ProviderSet(value, transport=P.FixtureTransport([
            {"model_id": MODEL, "json": {"answer": "one"}},
            {"model_id": MODEL, "json": {"answer": "two"}}]), ledger=store)
        self.assertEqual(providers.complete(PROMPT, role="GENERATION"), {"answer": "one"})
        with self.assertRaisesRegex(IntelligenceError, "SPEND_SCOPE_CALL_CEILING:role"):
            providers.complete(PROMPT + " again", role="GENERATION")

    def test_audit_holds_metadata_only(self):
        routing_value = routing(max_calls=2, max_retries=0)
        store = ledger(self.home)
        providers = P.ProviderSet(routing_value,
                                  transport=P.FixtureTransport([
                                      {"model_id": MODEL, "json": {"answer": "secret"},
                                       "usage": {"input_tokens": 5, "output_tokens": 5}}]),
                                  ledger=store)
        providers.complete(PROMPT, role="GENERATION")
        path = providers.audit(self.home / "audit.json")
        text = Path(path).read_text(encoding="utf-8")
        self.assertNotIn(PROMPT, text)
        self.assertNotIn("secret", text)
        self.assertIn("request_sha256", text)
        self.assertIn("credential_source", text)


    def test_a_settlement_cannot_exceed_the_reservation(self):
        store = ledger(self.home)
        store.reserve_batch(role="GENERATION", adapter="TEST_FIXTURE", model_id=MODEL,
                            request_sha256="e" * 64, call_id="call-one",
                            reserved_usd="0.020000", attempts_authorised=1,
                            input_tokens_estimate=10, max_output_tokens=1000,
                            ceiling={"max_calls": 10, "max_tokens": 1_000_000,
                                     "max_usd": "1.00"})
        store.attempt(call_id="call-one", attempt=1)
        with self.assertRaisesRegex(IntelligenceError,
                                    "SPEND_SETTLE_EXCEEDS_RESERVATION"):
            store.settle(call_id="call-one", attempt=1, status="OK", code=None,
                         usage_state="REPORTED", input_tokens=5, output_tokens=5,
                         reasoning_tokens=None, actual_usd="1.000000")

    def test_settlement_output_above_the_ceiling_is_refused(self):
        store = ledger(self.home)
        store.reserve_batch(role="GENERATION", adapter="TEST_FIXTURE", model_id=MODEL,
                            request_sha256="f" * 64, call_id="call-one",
                            reserved_usd="0.020000", attempts_authorised=1,
                            input_tokens_estimate=10, max_output_tokens=1000,
                            ceiling={"max_calls": 10, "max_tokens": 1_000_000,
                                     "max_usd": "1.00"})
        store.attempt(call_id="call-one", attempt=1)
        with self.assertRaisesRegex(IntelligenceError, "SPEND_SETTLE_OUTPUT_EXCEEDS"):
            store.settle(call_id="call-one", attempt=1, status="OK", code=None,
                         usage_state="REPORTED", input_tokens=5, output_tokens=1001,
                         reasoning_tokens=None, actual_usd="0.000120")

    def test_a_declared_ledger_path_cannot_be_swapped(self):
        store = ledger(self.home)
        value = routing(ledger_path=store.path)
        reply = [{"model_id": MODEL, "json": {"answer": "ok"}}]
        P.ProviderSet(value, transport=P.FixtureTransport(reply), ledger=store)
        other = SpendLedger(self.home / "other.jsonl", programme_id="PRG-TEST")
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_LEDGER_PATH_MISMATCH"):
            P.ProviderSet(value, transport=P.FixtureTransport(reply), ledger=other)


if __name__ == "__main__":
    unittest.main()

"""Authorised provider pathway: budgets, credentials, replay and audit.

Every transport here is a supplied in-process function. Nothing opens a socket,
reads a real credential, starts a process or spends money.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.research.intelligence_v1 import operational as O
from src.research.intelligence_v1 import provider_transport as PT

MODEL = "claude-opus-5-5"
ADAPTER = "CLAUDE_CLI"


def authorisation(**over):
    base = {"owner": "SYNTHETIC-FIXTURE-OWNER", "adapter": ADAPTER, "model_id": MODEL,
            "max_calls": 2, "max_tokens": 2_000_000, "max_usd": "5.00", "max_retries": 1,
            "timeout_s": 5, "credential_env": "SYNTHETIC_PROVIDER_KEY"}
    base.update(over)
    return PT.authorisation(**base)


def transport(reply, *, failures=(), usage=None, seen=None):
    """A transport that returns ``reply`` after a declared list of failures."""
    state = {"failed": 0}

    def call(prompt, *, timeout_s, credential):
        if seen is not None:
            seen.append({"prompt": prompt, "credential": credential, "timeout_s": timeout_s})
        if state["failed"] < len(failures):
            code = failures[state["failed"]]
            state["failed"] += 1
            raise PT.TransportFailure(code)
        body = {"text": json.dumps(reply)} if isinstance(reply, (dict, list)) else {"text": reply}
        if usage is not None:
            body["usage"] = usage
        return body

    return call


def credential(value="synthetic-not-a-real-key"):
    return {"SYNTHETIC_PROVIDER_KEY": value}


class AuthorisationTests(unittest.TestCase):
    def test_authorisation_is_hash_bound_and_a_change_is_refused(self):
        record = authorisation()
        self.assertEqual(len(record["authorisation_sha256"]), 64)
        PT.verify_authorisation(record)
        record["max_usd"] = "50.00"
        with self.assertRaisesRegex(Exception, "AUTHORISATION_CHANGED"):
            PT.verify_authorisation(record)

    def test_an_unsupported_adapter_or_model_is_refused(self):
        with self.assertRaisesRegex(Exception, "MODEL_ADAPTER_UNSUPPORTED"):
            authorisation(adapter="GEMINI_API", model_id=MODEL)
        with self.assertRaisesRegex(Exception, "AUTHORISATION_ADAPTER"):
            authorisation(adapter="BROWSER_AUTOMATION")
        with self.assertRaisesRegex(Exception, "MODEL_UNKNOWN"):
            authorisation(model_id="gpt-unknown")

    def test_retries_are_bounded_at_declaration(self):
        with self.assertRaisesRegex(Exception, "AUTHORISATION_MAX_RETRIES"):
            authorisation(max_retries=5)


class CredentialTests(unittest.TestCase):
    def test_a_missing_variable_refuses_and_a_present_one_never_prints(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(Exception, "CREDENTIAL_MISSING"):
                PT.credential_from_env("SYNTHETIC_PROVIDER_KEY")
        with patch.dict(os.environ, credential(), clear=True):
            value = PT.credential_from_env("SYNTHETIC_PROVIDER_KEY")
            self.assertIn("REDACTED", repr(value))
            self.assertNotIn("synthetic-not-a-real-key", repr(value))
            with self.assertRaises(TypeError):
                value.__reduce__()

    def test_the_credential_reaches_only_the_transport(self):
        seen = []
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(), transport({"ok": True}, seen=seen))
            provider.complete("Planning prompt", role="GENERATION")
        self.assertEqual(seen[0]["credential"].reveal(), "synthetic-not-a-real-key")
        self.assertNotIn("synthetic-not-a-real-key", json.dumps(provider.usage()))
        self.assertNotIn("synthetic-not-a-real-key", json.dumps(provider.records))


class BudgetTests(unittest.TestCase):
    def test_call_token_and_spend_ceilings_all_refuse(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(max_calls=1),
                                             transport({"ok": True}))
            provider.complete("first")
            with self.assertRaisesRegex(Exception, "PROVIDER_CALL_BUDGET_EXHAUSTED"):
                provider.complete("second")
            tiny = PT.AuthorisedProvider(authorisation(max_tokens=10), transport({"ok": True}))
            with self.assertRaisesRegex(Exception, "PROVIDER_TOKEN_BUDGET_EXHAUSTED"):
                tiny.complete("a" * 400)
            poor = PT.AuthorisedProvider(authorisation(max_usd="0.00"), transport({"ok": True}))
            with self.assertRaisesRegex(Exception, "PROVIDER_SPEND_BUDGET_EXHAUSTED"):
                poor.complete("a" * 40)

    def test_the_worst_case_reservation_is_never_released(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(), transport({"ok": True}))
            provider.complete("a" * 400)
        usage = provider.usage()
        self.assertEqual(usage["actual_usage" if "actual_usage" in usage else "usage_basis"],
                         "REPORTED_OR_RESERVED_NEVER_RELEASED")
        self.assertGreater(float(usage["reserved_usd"]), 0.0)
        self.assertEqual(float(usage["spent_usd"]), float(usage["reserved_usd"]))
        self.assertIn("UNKNOWN", provider.records[0]["actual_usage"])

    def test_a_reported_usage_replaces_the_reservation(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(
                authorisation(), transport({"ok": True},
                                           usage={"input_tokens": 10, "output_tokens": 5}))
            provider.complete("a" * 400)
        self.assertEqual(provider.records[0]["actual_usage"], "REPORTED")
        self.assertEqual(provider.usage()["input_tokens"], 10)

    def test_a_role_outside_the_authorisation_is_refused(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(), transport({"ok": True}))
            with self.assertRaisesRegex(Exception, "PROVIDER_ROLE_NOT_AUTHORISED"):
                provider.complete("prompt", role="CRITIC")


class ReplyTests(unittest.TestCase):
    def test_structured_replies_are_accepted_and_prose_is_refused(self):
        with patch.dict(os.environ, credential(), clear=True):
            ok = PT.AuthorisedProvider(authorisation(), transport({"cards": []}))
            self.assertEqual(ok.complete("prompt"), {"cards": []})
            bad = PT.AuthorisedProvider(authorisation(), transport("Here are some cards"))
            with self.assertRaisesRegex(Exception, "PROVIDER_REPLY_NOT_JSON"):
                bad.complete("prompt")
            scalar = PT.AuthorisedProvider(
                authorisation(),
                lambda prompt, *, timeout_s, credential: {"json": "text"})
            with self.assertRaisesRegex(Exception, "PROVIDER_REPLY_JSON"):
                scalar.complete("prompt")


class FailureTests(unittest.TestCase):
    def test_one_retryable_failure_is_retried_once_and_counted(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(
                authorisation(max_retries=1), transport({"ok": True}, failures=["TIMEOUT"]))
            self.assertEqual(provider.complete("prompt"), {"ok": True})
        self.assertEqual(provider.usage()["attempts"], 2)
        self.assertEqual(provider.usage()["calls"], 1)
        self.assertEqual(provider.records[0]["attempts"], 2)

    def test_a_final_failure_is_classified_recorded_and_never_falls_back(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(
                authorisation(max_retries=1), transport({"ok": True},
                                                        failures=["TIMEOUT", "TIMEOUT"]))
            with self.assertRaisesRegex(Exception, "PROVIDER_FAILED:TIMEOUT"):
                provider.complete("prompt")
        record = provider.records[-1]
        self.assertEqual(record["status"], "FAILED")
        self.assertEqual(record["actual_usage"], "UNKNOWN")
        # The reservation stays, so a failed call cannot look free.
        self.assertGreater(float(provider.usage()["reserved_usd"]), 0.0)

    def test_a_non_retryable_failure_is_not_retried(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(
                authorisation(max_retries=2), transport({"ok": True},
                                                        failures=["AUTHENTICATION"]))
            with self.assertRaisesRegex(Exception, "PROVIDER_FAILED:AUTHENTICATION"):
                provider.complete("prompt")
        self.assertEqual(provider.usage()["attempts"], 1)


class AuditTests(unittest.TestCase):
    def test_the_audit_record_holds_metadata_only(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(), transport({"ok": True}))
            provider.complete("A secret research question about prices")
            with tempfile.TemporaryDirectory() as tmp:
                path = provider.audit(Path(tmp) / "audit.json")
                raw = Path(path).read_text(encoding="utf-8")
        value = json.loads(raw)
        self.assertEqual(value["usage"]["calls"], 1)
        self.assertNotIn("secret research question", raw)
        self.assertNotIn("synthetic-not-a-real-key", raw)
        self.assertEqual(value["calls"][0]["request_sha256"],
                         value["calls"][0]["request_sha256"].lower())


class ReplayTests(unittest.TestCase):
    def test_a_recorded_reply_replays_and_a_changed_prompt_is_refused(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(), transport({"cards": ["a"]}))
            provider.complete("the recorded prompt")
            request_sha = provider.records[0]["request_sha256"]
        with tempfile.TemporaryDirectory() as tmp:
            recorded = PT.record_reply(Path(tmp), "the recorded prompt", {"cards": ["a"]},
                                       model_id=MODEL, adapter=ADAPTER)
            self.assertEqual(recorded["request_sha256"], request_sha)
            replay = PT.ReplayTransport(PT.replay_store(Path(tmp)))
            with patch.dict(os.environ, credential(), clear=True):
                provider = PT.AuthorisedProvider(
                    authorisation(max_calls=2, max_usd="50.00"), replay)
                self.assertEqual(provider.complete("the recorded prompt"), {"cards": ["a"]})
                with self.assertRaisesRegex(Exception, "PROVIDER_FAILED:REPLAY_REQUEST_MISMATCH"):
                    provider.complete("a different prompt")

    def test_an_empty_store_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(Exception, "REPLAY_STORE_EMPTY"):
                PT.replay_store(Path(tmp))


class ScoutBoundaryTests(unittest.TestCase):
    def test_the_scout_still_refuses_an_authorised_provider_without_the_flag(self):
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider(authorisation(), transport({"ok": True}))
        with self.assertRaisesRegex(Exception, "OWNER_AUTHORISATION"):
            O.check_provider(provider)
        self.assertIs(O.check_provider(provider, authorised=True), provider)

    def test_a_tampered_authorisation_is_refused_by_the_scout(self):
        record = authorisation()
        record["max_calls"] = 999
        with patch.dict(os.environ, credential(), clear=True):
            provider = PT.AuthorisedProvider.__new__(PT.AuthorisedProvider)
            provider.kind = PT.KIND
            provider.authorisation = record
            with self.assertRaisesRegex(Exception, "AUTHORISATION_CHANGED"):
                O.check_provider(provider, authorised=True)


if __name__ == "__main__":
    unittest.main()

"""Forgehall live provider, dataset registry and real-data campaign assembly.

Every test is offline. The HTTP transport is exercised with an injected opener
and the Scout runs against a fake live transport that returns recorded vendor
reply shapes. No key is real and no socket is opened.
"""
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from src.research.intelligence_v1 import provider_budget_v2 as budget
from src.research.intelligence_v1 import provider_registry_v2 as registry
from src.research.intelligence_v1.http_transport import (HTTPTransport, PromptTransport,
                                                         endpoint)
from src.research.lab_v1 import __main__ as lab_demo
from src.research.spec import digest
from src.research.workstation import WorkstationError, live, scout
from src.research.workstation.store import Store

REPO = Path(__file__).resolve().parents[1]
MODEL = "claude-sonnet-5-5"
KEY_ENV = "FORGEHALL_TEST_API_KEY"
KEY = "sk-live-test-never-store-this-value"


def anthropic(body, *, usage=(120, 40)):
    return {"model": MODEL, "stop_reason": "end_turn",
            "content": [{"type": "text", "text": json.dumps(body)}],
            "usage": {"input_tokens": usage[0], "output_tokens": usage[1]}}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self, size=-1):
        return json.dumps(self.payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeLive:
    kind = "LIVE_VENDOR"
    fixture = False

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def send(self, request, *, adapter, model_id, timeout_s, shape=None):
        self.calls.append({"request": request, "adapter": adapter, "model": model_id})
        if not self.replies:
            raise registry.ProviderFailure("TRANSPORT")
        return self.replies.pop(0)


class LiveWorkstationTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "hall"
        self.store = Store(root=self.root, repo=REPO)
        self.env = patch.dict(os.environ, {KEY_ENV: KEY})
        self.env.start()
        self.addCleanup(self.env.stop)

    def _config(self, **changes):
        value = {"adapter": "ANTHROPIC_MESSAGES", "model_id": MODEL,
                 "reasoning": "medium", "max_output_tokens": 3000,
                 "credential_env": KEY_ENV,
                 "ceilings": {"max_calls": 6, "max_tokens": 200_000,
                              "max_usd": "2.00", "max_retries": 0, "timeout_s": 90}}
        value.update(changes)
        return value

    def _fixture_dataset(self):
        fixture = self.base / "fixture"
        lab_demo.demo(fixture, execute=False)
        return fixture / "selection" / "manifest.json"

    # -- transport ---------------------------------------------------------
    def test_http_transport_sends_and_never_returns_or_records_the_key(self):
        seen = {}

        def opener(request, timeout=None):
            seen["url"] = request.full_url
            seen["headers"] = dict(request.header_items())
            return FakeResponse({"model": MODEL, "stop_reason": "end_turn",
                                 "content": [{"type": "text", "text": "{\"ok\": true}"}],
                                 "usage": {"input_tokens": 9, "output_tokens": 3}})

        transport = HTTPTransport({"ANTHROPIC_MESSAGES": KEY_ENV}, open_url=opener)
        raw = transport.send({"model": MODEL, "messages": [{"role": "user",
                                                            "content": "hello"}]},
                             adapter="ANTHROPIC_MESSAGES", model_id=MODEL,
                             timeout_s=10)
        self.assertEqual(raw["content"][0]["text"], '{"ok": true}')
        self.assertEqual(seen["headers"]["X-api-key"], KEY)
        self.assertNotIn(KEY, json.dumps(raw))
        self.assertNotIn(KEY, repr(transport))
        self.assertEqual(seen["url"], "https://api.anthropic.com/v1/messages")

    def test_auth_failure_is_classified_and_the_key_is_not_in_the_error(self):
        def opener(request, timeout=None):
            raise urllib.error.HTTPError(request.full_url, 401, "no", {}, None)

        transport = HTTPTransport({"ANTHROPIC_MESSAGES": KEY_ENV}, open_url=opener)
        with self.assertRaises(registry.ProviderFailure) as caught:
            transport.send({"model": MODEL}, adapter="ANTHROPIC_MESSAGES",
                           model_id=MODEL, timeout_s=10)
        self.assertEqual(caught.exception.code, "AUTH")
        self.assertNotIn(KEY, str(caught.exception))

    def test_chat_translation_keeps_text_usage_and_model(self):
        def opener(request, timeout=None):
            payload = json.loads(request.data)
            self.assertEqual(payload["messages"][0]["content"], "hello")
            return FakeResponse({"model": MODEL, "choices": [{"finish_reason": "stop",
                                "message": {"content": "{\"cards\": []}"}}],
                                "usage": {"prompt_tokens": 7, "completion_tokens": 2}})

        transport = HTTPTransport({"OPENAI_RESPONSES": KEY_ENV}, open_url=opener,
                                  openai_mode="chat")
        raw = transport.send({"model": MODEL, "input": "hello",
                              "max_output_tokens": 50},
                             adapter="OPENAI_RESPONSES", model_id=MODEL, timeout_s=5)
        self.assertEqual(raw["output"][0]["content"][0]["text"], '{"cards": []}')
        self.assertEqual(raw["usage"]["input_tokens"], 7)
        parsed = registry.parse_reply("OPENAI_RESPONSES", raw, MODEL)
        self.assertEqual(parsed["model_returned"], MODEL)

    def test_prompt_transport_returns_json_and_classifies_bad_json(self):
        calls = {"n": 0}

        def opener(request, timeout=None):
            calls["n"] += 1
            text = "{\"ideas\": []}" if calls["n"] == 1 else "not json"
            return FakeResponse({"model": MODEL, "stop_reason": "end_turn",
                                 "content": [{"type": "text", "text": text}],
                                 "usage": {"input_tokens": 1, "output_tokens": 1}})

        transport = PromptTransport("ANTHROPIC_MESSAGES", MODEL, open_url=opener)
        from src.research.intelligence_v1.provider_transport import Credential
        credential = Credential(KEY, KEY_ENV)
        self.assertEqual(transport("prompt", timeout_s=5, credential=credential),
                         {"json": {"ideas": []}, "usage": {"input_tokens": 1,
                                                          "output_tokens": 1,
                                                          "reasoning_tokens": None}})
        from src.research.intelligence_v1.provider_transport import TransportFailure
        with self.assertRaises(TransportFailure) as caught:
            transport("prompt", timeout_s=5, credential=credential)
        self.assertEqual(caught.exception.code, "PROVIDER_REPLY_NOT_JSON")

    def test_endpoint_refuses_plain_http_and_private_hosts(self):
        for value in ("http://api.anthropic.com/v1/messages",
                      "https://127.0.0.1/v1/messages",
                      "https://user:pass@api.anthropic.com/v1/messages",
                      "https://evil.example/v1/messages"):
            with self.assertRaises(ValueError):
                endpoint("ANTHROPIC_MESSAGES", value)

    # -- provider settings -------------------------------------------------
    def test_provider_config_refuses_a_secret_and_persists_only_the_name(self):
        with self.assertRaisesRegex(WorkstationError, "PROVIDER_SECRET_FIELD"):
            self.store.save_provider({**self._config(), "api_key": "sk-wrong"})
        saved = self.store.save_provider(self._config())
        self.assertTrue(saved["configured"])
        self.assertTrue(saved["current"]["key_present"])
        self.assertNotIn(KEY, json.dumps(saved))
        raw = (self.base / "forgehall" / "provider.json").read_text(encoding="utf-8")
        self.assertNotIn(KEY, raw)
        self.assertEqual(saved["models"][0]["price_input_usd_per_mtok"] is not None, True)
        with self.assertRaises(WorkstationError):
            self.store.save_provider(self._config(model_id="not-a-model"))
        with self.assertRaises(WorkstationError):
            self.store.save_provider(self._config(adapter="OPENAI_RESPONSES"))

    def test_missing_key_refuses_before_a_call(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective("Does a live signal predict returns?", "James")
        self.store.register_dataset(self._fixture_dataset().as_posix())
        with patch.dict(os.environ, {KEY_ENV: ""}):
            with self.assertRaisesRegex(WorkstationError, "PROVIDER_KEY_MISSING"):
                self.store.live_scout(objective["objective_id"])
        self.assertFalse((self.root / "scout" / objective["objective_id"]
                          / "spend.jsonl").exists())

    def test_budget_refusal_happens_before_transport(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective("Does a live signal predict returns?", "James")
        self.store.register_dataset(self._fixture_dataset().as_posix())
        config = live.load(self.root)
        ledger = budget.SpendLedger(self.root / "tiny.jsonl",
                                    programme_id=objective["objective_id"])
        routing = live.routing(config, owner="James", programme_id=objective["objective_id"],
                               ledger_path=ledger.path,
                               ceilings={"max_calls": 6, "max_tokens": 200000,
                                         "max_usd": "0.000001", "max_retries": 0,
                                         "timeout_s": 10})
        transport = FakeLive([])
        provider = registry.ProviderSet(routing, transport=transport, ledger=ledger)
        with self.assertRaises(Exception):
            provider.complete("prompt", role="GENERATION")
        self.assertEqual(transport.calls, [])

    # -- live Scout --------------------------------------------------------
    def _replies(self):
        base = scout.responses("proxy")
        return [anthropic(base[0]), anthropic(base[1]),
                anthropic({"findings": []}), anthropic({"findings": []}),
                anthropic({"findings": []})]

    def test_live_scout_writes_review_audit_replies_and_replayable_calls(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective(
            "Does the simulated signal predict returns when measured with noise?",
            "James")
        dataset = self._fixture_dataset()
        self.store.register_dataset(dataset.as_posix())
        transport = FakeLive(self._replies())
        review = self.store.live_scout(objective["objective_id"],
                                       transport=transport)
        self.assertEqual(review["fixture"], "LIVE")
        self.assertEqual(review["provider"]["model_id"], MODEL)
        self.assertEqual(len(review["cards"]), 2)
        self.assertEqual(review["calls"], ["GENERATION", "MEASUREMENT", "CRITIC",
                                           "CRITIC", "CRITIC"])
        self.assertEqual(len(transport.calls), 5)
        folder = self.root / "scout" / objective["objective_id"]
        self.assertTrue((folder / "review.json").is_file())
        self.assertTrue((folder / "audit.json").is_file())
        self.assertNotIn(KEY, (folder / "review.json").read_text(encoding="utf-8"))
        self.assertNotIn(KEY, (folder / "audit.json").read_text(encoding="utf-8"))
        self.assertEqual(review["receipt"]["totals"]["attempts"], 5)
        reloaded = self.store.get_objective(objective["objective_id"])
        self.assertEqual(reloaded["scout_mode"], "LIVE")
        with self.assertRaises(WorkstationError):
            self.store.live_scout(objective["objective_id"], transport=FakeLive([]))

    def test_live_scout_refuses_when_no_dataset_supplies_a_catalogue(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective("A live question with no data?", "James")
        with self.assertRaisesRegex(WorkstationError, "LIVE_SCOUT_CATALOGUE"):
            self.store.live_scout(objective["objective_id"], transport=FakeLive([]))

    # -- datasets and campaign assembly ------------------------------------
    def test_dataset_registry_rejects_an_unverified_manifest(self):
        bogus = self.base / "bogus.json"
        bogus.write_text("{}", encoding="utf-8")
        with self.assertRaises(Exception):
            self.store.register_dataset(bogus.as_posix())
        with self.assertRaises(WorkstationError):
            self.store.register_dataset("relative/manifest.json")
        good = self._fixture_dataset()
        item = self.store.register_dataset(good.as_posix())
        self.assertEqual(item["status"], "VERIFIED")
        self.assertIn("x1", item["columns"])
        listed = self.store.datasets()
        self.assertEqual(listed["count"], 1)
        self.assertIn(listed["items"][0]["eligibility"]["DEMO"],
                      {"ELIGIBLE", "ELIGIBLE_WITH_WARNINGS"})
        folds = self.store.dataset_folds(0)
        self.assertEqual(len(folds["folds"]), 3)
        with self.assertRaises(WorkstationError):
            self.store.register_dataset(good.as_posix())

    def test_build_from_live_review_binds_the_selected_dataset(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective(
            "Does the simulated signal predict returns when measured with noise?",
            "James")
        dataset = self._fixture_dataset()
        item = self.store.register_dataset(dataset.as_posix())
        self.store.live_scout(objective["objective_id"], transport=FakeLive(self._replies()))
        folds = self.store.dataset_folds(0)["folds"]
        build = self.store.create_build(objective["objective_id"],
                                        dataset_manifest=dataset.as_posix(),
                                        folds=folds, max_stage_runs=200)
        self.assertEqual(build["fixture"], item["fixture"])
        self.assertEqual(build["dataset_sha256"], item["sha256"])
        self.assertEqual(build["synthetic"], item["fixture"] == "SYNTHETIC")
        self.assertEqual(len(build["experiments"]), 2)
        checked = self.store.check_build(build["build_id"])
        self.assertEqual(checked["status"], "READY")
        bound = self.root / "builds" / build["build_id"] / "review.json"
        self.assertTrue(bound.is_file())
        self.assertEqual(json.loads(bound.read_text(encoding="utf-8"))["review_sha256"],
                         build["scout"]["review_sha256"])
        # seal_build calls this same check before it starts the conductor; the
        # subprocess itself is covered by the workstation process suite.
        campaign = json.loads((self.root / "builds" / build["build_id"]
                               / "campaign.json").read_text(encoding="utf-8"))
        self.assertEqual(campaign["fixture"], item["fixture"])
        self.assertEqual(campaign["dataset"]["sha256"], item["sha256"])
        self.assertEqual([row["hypothesis_id"] for row in campaign["experiments"]][0][:2],
                         "H-")
        with self.assertRaises(WorkstationError):
            self.store.create_build(objective["objective_id"],
                                    dataset_manifest=dataset.as_posix(),
                                    folds=folds, max_stage_runs=200)

    def test_live_build_captures_a_verified_cohort_record(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective(
            "Does the simulated signal predict returns when measured with noise?",
            "James")
        dataset = self._fixture_dataset()
        self.store.register_dataset(dataset.as_posix())
        self.store.live_scout(objective["objective_id"], transport=FakeLive(self._replies()))
        review = self.store.scout_review(self.store.get_objective(objective["objective_id"]))
        self.assertEqual(review["knowledge_cutoff_basis"], "MIN_VERIFIED_DATASET_END")
        self.assertEqual(review["model_training_cutoff"], "UNKNOWN")
        build = self.store.create_build(objective["objective_id"],
                                        dataset_manifest=dataset.as_posix(),
                                        folds=self.store.dataset_folds(0)["folds"],
                                        max_stage_runs=200)
        self.assertEqual(self.store.evidence(build["build_id"])["status"], "NOT_CAPTURED")
        with self.assertRaisesRegex(WorkstationError, "EVIDENCE_RUN_INCOMPLETE"):
            self.store.capture_evidence(build["build_id"])
        captured = self.store.capture_evidence(build["build_id"], allow_partial=True)
        self.assertEqual(captured["status"], "CAPTURED")
        self.assertEqual(captured["verification"]["status"], "VALID")
        # Generation had no frozen specs yet, so its own handoff accepted zero.
        # The campaign then declared two reviewed cards; both stages stay visible.
        self.assertEqual(captured["denominators"]["handoff"]["accepted"], 0)
        self.assertEqual(captured["denominators"]["campaign"]["declared_experiments"], 2)
        self.assertGreater(captured["proposal_count"], 0)
        self.assertTrue((self.root / "builds" / build["build_id"] / "evidence.json").is_file())
        self.assertEqual(self.store.capture_evidence(build["build_id"])["status"], "CAPTURED")

    def test_build_refuses_unknown_feature_and_out_of_range_fold(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective(
            "Does the simulated signal predict returns when measured with noise?",
            "James")
        dataset = self._fixture_dataset()
        self.store.register_dataset(dataset.as_posix())
        self.store.live_scout(objective["objective_id"], transport=FakeLive(self._replies()))
        folds = self.store.dataset_folds(0)["folds"]
        bad = [{**fold} for fold in folds]
        bad[0]["test_end"] = "2999-01-01"
        with self.assertRaises(WorkstationError):
            self.store.create_build(objective["objective_id"],
                                    dataset_manifest=dataset.as_posix(),
                                    folds=bad, max_stage_runs=200)
        self.assertFalse(list((self.root / "builds").glob("*/campaign.json")))
        review_path = self.root / "scout" / objective["objective_id"] / "review.json"
        review = json.loads(review_path.read_text(encoding="utf-8"))
        review["cards"][0]["predictor"] = "not_a_column"
        review_path.write_text(json.dumps(review), encoding="utf-8")
        objective_value = self.store.get_objective(objective["objective_id"])
        objective_value["scout_sha256"] = digest(review)
        (self.root / "objectives" / f"{objective['objective_id']}.json").write_text(
            json.dumps(objective_value), encoding="utf-8")
        with self.assertRaisesRegex(WorkstationError, "DATASET_FIELD_MISSING"):
            self.store.create_build(objective["objective_id"],
                                    dataset_manifest=dataset.as_posix(),
                                    folds=folds, max_stage_runs=200)

    def test_live_review_refuses_a_synthetic_build_without_a_dataset(self):
        self.store.save_provider(self._config())
        objective = self.store.create_objective(
            "Does the simulated signal predict returns when measured with noise?",
            "James")
        self.store.register_dataset(self._fixture_dataset().as_posix())
        self.store.live_scout(objective["objective_id"], transport=FakeLive(self._replies()))
        with self.assertRaisesRegex(WorkstationError, "BUILD_DATASET_REQUIRED"):
            self.store.create_build(objective["objective_id"])

    def test_scripted_path_is_unchanged(self):
        objective = self.store.create_objective(
            "Does noise attenuate prediction?", "James",
            scout_request={"focus": "weak", "limit": 6})
        self.assertEqual(objective["scout"]["fixture"], "SYNTHETIC")
        build = self.store.create_build(objective["objective_id"])
        self.assertTrue(build["synthetic"])
        self.assertEqual(build["fixture"], "SYNTHETIC")
        self.assertEqual(len(build["experiments"]), 2)


if __name__ == "__main__":
    unittest.main()

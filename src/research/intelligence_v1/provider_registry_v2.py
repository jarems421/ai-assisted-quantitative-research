"""Provider registry V002, role routing and the one provider set.

This module replaces the single-authorisation call path with an owner-written
routing table and one ``ProviderSet``.  It keeps the old layer's rules and adds
the missing ones: a role is required, a model entry has a status and a source,
the served model is checked, a retry is a separate billed attempt, and a
production routing cannot use a fixture or a caller-supplied transport.

Model facts below were read on 2026-12-11 from the vendor pages named in each
entry.  ``price_state`` is ``VERIFIED`` only when a price was readable on that
date.  Gemini 4 Carbon's price was not readable (the pricing page returned a
navigation shell); its entry keeps the conflict recorded by the audit and
refuses a production route until activation re-checks it.

No live call is made by this module or its tests.  ``LiveTransport`` is the
unexercised protocol adapter for WP-12 activation; ``FixtureTransport`` is the
only transport the tests use.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from decimal import Decimal
from pathlib import Path

from src.research.artifact_v1 import write_once
from src.research.spec import digest

from . import IntelligenceError, need
from .provider_budget_v2 import SpendLedger, usd

REGISTRY_SCHEMA = "INTELLIGENCE_PROVIDER_REGISTRY_V002"
ROUTING_SCHEMA = "PROVIDER_ROUTING_V002"
CALL_SCHEMA = "PROVIDER_CALL_V002"
AUDIT_SCHEMA = "PROVIDER_CALL_AUDIT_V002"
REPLAY_SCHEMA = "PROVIDER_REPLAY_V002"
VERIFIED_AT = "2026-12-11"
MAX_OUTPUT_CEILING = 128_000

ADAPTERS = ("ANTHROPIC_MESSAGES", "OPENAI_RESPONSES", "GEMINI_GENERATE_CONTENT",
            "TEST_FIXTURE")
LIVE_ADAPTERS = ADAPTERS[:3]
ROLES = ("GENERATION", "CRITIC", "REFINEMENT", "MEASUREMENT", "JEV_INTERPRETATION")
STATUSES = ("ACTIVE", "DEPRECATED", "ALIAS_ROUTED")
PRICE_STATES = ("VERIFIED", "UNVERIFIED_CONFLICT")
REASONING = {
    "ANTHROPIC_MESSAGES": ("low", "medium", "high", "xhigh", "max"),
    "OPENAI_RESPONSES": ("low", "medium", "high", "xhigh", "max"),
    "GEMINI_GENERATE_CONTENT": ("LOW", "MEDIUM", "HIGH"),
    "TEST_FIXTURE": ("NONE",),
}
FAILURE_CLASSES = ("RATE_LIMIT", "TIMEOUT", "TRANSPORT", "SERVER", "AUTH", "REFUSAL",
                   "INVALID_REPLY", "MODEL_MISMATCH", "UNKNOWN", "PROVIDER_INCOMPLETE",
                   "REPLAY_REQUEST_MISMATCH")
RETRYABLE = ("RATE_LIMIT", "TIMEOUT", "TRANSPORT", "SERVER")
MAX_PROMPT_CHARS = 2_000_000

ANTHROPIC_DOC = "https://platform.claude.com/docs/en/models/opus-5-5/overview"
ANTHROPIC_OVERVIEW = "https://platform.claude.com/docs/en/models/overview"
OPENAI_SOL = "https://developers.openai.com/api/docs/models/gpt-6.2-sol"
OPENAI_ASTRA = "https://developers.openai.com/api/docs/models/gpt-6.2-astra"
GEMINI_CARBON = "https://docs.cloud.google.com/gemini/platform/models/gemini/4-carbon"
GEMINI_ARGON = "https://docs.cloud.google.com/gemini/platform/models/gemini/4-argon"
GEMINI_DEPRECATIONS = "https://ai.google.dev/gemini-api/docs/deprecations"

MODELS = {
    "claude-opus-5-5": {
        "model_id": "claude-opus-5-5", "provider": "anthropic", "status": "ACTIVE",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": ANTHROPIC_DOC, "context_tokens": 1_000_000,
        "max_output_tokens": 128_000, "price_input_usd_per_mtok": "4.00",
        "price_output_usd_per_mtok": "20.00", "price_state": "VERIFIED",
        "knowledge_cutoff": "2026-06", "released": "2026-09-22",
        "adapters": ["ANTHROPIC_MESSAGES"], "reasoning_values": REASONING["ANTHROPIC_MESSAGES"],
        "default_reasoning": "medium", "thinking": "adaptive_always_on",
        "structured_output": "output_config.format", "batch_supported": True,
        "note": ("Model ID, price, limits and default effort read on the model page; "
                 "the model is Active (latest)."),
    },
    "claude-fable-5-2": {
        "model_id": "claude-fable-5-2", "provider": "anthropic", "status": "ACTIVE",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": ANTHROPIC_OVERVIEW, "context_tokens": 1_000_000,
        "max_output_tokens": 128_000, "price_input_usd_per_mtok": "8.00",
        "price_output_usd_per_mtok": "40.00", "price_state": "VERIFIED",
        "knowledge_cutoff": "UNKNOWN", "released": "UNKNOWN",
        "adapters": ["ANTHROPIC_MESSAGES"], "reasoning_values": REASONING["ANTHROPIC_MESSAGES"],
        "default_reasoning": "high", "thinking": "adaptive_always_on",
        "structured_output": "output_config.format", "batch_supported": True,
        "note": "Price, limits and default effort read in the models overview table.",
    },
    "claude-sonnet-5-5": {
        "model_id": "claude-sonnet-5-5", "provider": "anthropic", "status": "ACTIVE",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": ANTHROPIC_OVERVIEW, "context_tokens": 1_000_000,
        "max_output_tokens": 128_000, "price_input_usd_per_mtok": "2.00",
        "price_output_usd_per_mtok": "10.00", "price_state": "VERIFIED",
        "knowledge_cutoff": "UNKNOWN", "released": "UNKNOWN",
        "adapters": ["ANTHROPIC_MESSAGES"], "reasoning_values": REASONING["ANTHROPIC_MESSAGES"],
        "default_reasoning": "high", "thinking": "adaptive",
        "structured_output": "output_config.format", "batch_supported": True,
        "note": "Price, limits and default effort read in the models overview table.",
    },
    "claude-haiku-5-5": {
        "model_id": "claude-haiku-5-5", "provider": "anthropic", "status": "ACTIVE",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": ANTHROPIC_OVERVIEW, "context_tokens": 1_000_000,
        "max_output_tokens": 128_000, "price_input_usd_per_mtok": "0.10",
        "price_output_usd_per_mtok": "0.50", "price_state": "VERIFIED",
        "knowledge_cutoff": "UNKNOWN", "released": "UNKNOWN",
        "adapters": ["ANTHROPIC_MESSAGES"], "reasoning_values": REASONING["ANTHROPIC_MESSAGES"],
        "default_reasoning": "medium", "thinking": "adaptive",
        "structured_output": "output_config.format", "batch_supported": True,
        "note": ("The page gives 'From $0.10 / $0.50'; that is the floor, not a "
                 "guaranteed price for every input size."),
    },
    "gpt-6.2-astra": {
        "model_id": "gpt-6.2-astra", "provider": "openai", "status": "ACTIVE",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": OPENAI_ASTRA, "context_tokens": 1_050_000,
        "max_output_tokens": 128_000, "price_input_usd_per_mtok": "8.00",
        "price_output_usd_per_mtok": "40.00", "price_state": "VERIFIED",
        "knowledge_cutoff": "2026-05-18", "released": "UNKNOWN",
        "adapters": ["OPENAI_RESPONSES"], "reasoning_values": REASONING["OPENAI_RESPONSES"],
        "default_reasoning": "medium", "thinking": "reasoning_effort",
        "structured_output": "text.format.json_schema", "batch_supported": True,
        "note": "Model page read: price, limits, cutoff, max input 922,000; 'none' is refused.",
    },
    "gpt-6.2-sol": {
        "model_id": "gpt-6.2-sol", "provider": "openai", "status": "ACTIVE",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": OPENAI_SOL, "context_tokens": 1_050_000,
        "max_output_tokens": 128_000, "price_input_usd_per_mtok": "2.00",
        "price_output_usd_per_mtok": "10.00", "price_state": "VERIFIED",
        "knowledge_cutoff": "2026-06-01", "released": "UNKNOWN",
        "adapters": ["OPENAI_RESPONSES"], "reasoning_values": REASONING["OPENAI_RESPONSES"],
        "default_reasoning": "medium", "thinking": "reasoning_effort",
        "structured_output": "text.format.json_schema", "batch_supported": True,
        "note": "Model page read: price, limits, cutoff; reasoning values from the models page.",
    },
    "gemini-4-carbon": {
        "model_id": "gemini-4-carbon", "provider": "google", "status": "ACTIVE",
        "verification_state": "PARTIAL", "verified_at": VERIFIED_AT,
        "source_url": GEMINI_CARBON, "context_tokens": 1_048_576,
        "max_output_tokens": 65_536, "price_input_usd_per_mtok": None,
        "price_output_usd_per_mtok": None, "price_state": "UNVERIFIED_CONFLICT",
        "knowledge_cutoff": "2026-03", "released": "2026-11-10",
        "adapters": ["GEMINI_GENERATE_CONTENT"],
        "reasoning_values": REASONING["GEMINI_GENERATE_CONTENT"],
        "default_reasoning": "MEDIUM", "thinking": "thinking_level",
        "structured_output": "generationConfig.responseSchema", "batch_supported": True,
        "note": ("Limits, thinking levels, GA date and cutoff read on the model page. "
                 "The pricing page returned no content; the audit records a $2/$10 "
                 "introductory and a $4/$20 later price. A production route is refused "
                 "until WP-12 re-checks the price."),
    },
    "gemini-4-argon": {
        "model_id": "gemini-4-argon", "provider": "google", "status": "DEPRECATED",
        "verification_state": "VERIFIED", "verified_at": VERIFIED_AT,
        "source_url": GEMINI_DEPRECATIONS, "context_tokens": 1_048_576,
        "max_output_tokens": 65_536, "price_input_usd_per_mtok": None,
        "price_output_usd_per_mtok": None, "price_state": "UNVERIFIED_CONFLICT",
        "knowledge_cutoff": "UNKNOWN", "released": "2026-10-13",
        "adapters": ["GEMINI_GENERATE_CONTENT"],
        "reasoning_values": REASONING["GEMINI_GENERATE_CONTENT"],
        "default_reasoning": "MEDIUM", "thinking": "thinking_level",
        "structured_output": "generationConfig.responseSchema", "batch_supported": True,
        "routes_to": "gemini-4-carbon", "shutdown_date": "2026-12-15",
        "note": ("Deprecation page read: requests route to gemini-4-carbon from "
                 "2026-12-15. A new routing refuses this entry."),
    },
}


def model(model_id):
    need(model_id in MODELS, f"MODEL_UNKNOWN:{model_id}")
    return dict(MODELS[model_id])


def routable(model_id, *, adapter, fixture=False):
    """Refuse a model that may not receive a new production route."""
    entry = model(model_id)
    need(entry["status"] == "ACTIVE",
         f"PROVIDER_MODEL_{entry['status']}:{model_id}")
    if fixture:
        need(adapter == "TEST_FIXTURE", "PROVIDER_FIXTURE_ADAPTER")
        return entry
    need(adapter in entry["adapters"], f"MODEL_ADAPTER_UNSUPPORTED:{model_id}:{adapter}")
    need(entry["price_state"] == "VERIFIED",
         f"PROVIDER_PRICE_UNVERIFIED:{model_id}")
    return entry


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------
def _text(value, name, limit=200):
    need(isinstance(value, str) and value.strip() and len(value) <= limit, name)
    return value.strip()


def _credential_name(value):
    need(isinstance(value, str) and value and value.upper() == value
         and value.isidentifier(), "PROVIDER_CREDENTIAL_VARIABLE")
    return value


def _validate_schema_definition(schema, name="PROVIDER_SCHEMA"):
    need(isinstance(schema, dict), name)
    need(schema.get("type") in ("object", "array"), f"{name}_TYPE")
    if schema["type"] == "object":
        need(isinstance(schema.get("properties", {}), dict), f"{name}_PROPERTIES")
        required = schema.get("required", [])
        need(isinstance(required, list) and all(isinstance(item, str) for item in required),
             f"{name}_REQUIRED")
        need(set(required) <= set(schema.get("properties", {})), f"{name}_REQUIRED_UNKNOWN")
    return True


def _validate_routing(body):
    need(isinstance(body, dict), "PROVIDER_ROUTING")
    allowed = {"schema", "owner", "programme_id", "fixture", "routes", "ceilings",
               "credential_envs", "role_ceilings", "provider_ceilings", "ledger_path",
               "note"}
    need(set(body) <= allowed, "PROVIDER_ROUTING_FIELDS")
    need(body.get("schema") == ROUTING_SCHEMA, "PROVIDER_ROUTING_SCHEMA")
    _text(body.get("owner"), "PROVIDER_ROUTING_OWNER")
    _text(body.get("programme_id"), "PROVIDER_ROUTING_PROGRAMME")
    # The ledger path is optional in a fixture routing and required for a
    # production activation. When it is declared, ProviderSet may use only
    # that file; a fresh object at another path cannot reset the ceiling.
    ledger_path = body.get("ledger_path")
    if ledger_path is not None:
        _text(ledger_path, "PROVIDER_LEDGER_PATH")
        need(Path(ledger_path).is_absolute(), "PROVIDER_LEDGER_PATH_ABSOLUTE")
        need(not Path(ledger_path).is_symlink(), "PROVIDER_LEDGER_PATH_LINK")
    need(isinstance(body.get("fixture"), bool), "PROVIDER_ROUTING_FIXTURE")
    routes = body.get("routes")
    need(isinstance(routes, dict) and routes, "PROVIDER_ROUTING_ROUTES")
    fixture = body["fixture"]
    normal_routes = {}
    for role, route in routes.items():
        need(role in ROLES, f"PROVIDER_ROLE_UNKNOWN:{role}")
        need(isinstance(route, dict), f"PROVIDER_ROUTE:{role}")
        need(set(route) <= {"adapter", "model_id", "reasoning", "max_output_tokens",
                            "response_json", "schema", "schema_name"},
             f"PROVIDER_ROUTE_FIELDS:{role}")
        adapter = route.get("adapter")
        need(adapter in ADAPTERS, f"PROVIDER_ADAPTER:{role}")
        if fixture:
            need(adapter == "TEST_FIXTURE", f"PROVIDER_FIXTURE_LEAK:{role}")
        else:
            need(adapter in LIVE_ADAPTERS, f"PROVIDER_FIXTURE_IN_PRODUCTION:{role}")
        model_id = route.get("model_id")
        entry = routable(model_id, adapter=adapter, fixture=fixture)
        reasoning = route.get("reasoning")
        need(reasoning in entry["reasoning_values"],
             f"PROVIDER_REASONING:{role}:{reasoning}")
        max_output = route.get("max_output_tokens")
        need(type(max_output) is int and 1 <= max_output <= entry["max_output_tokens"],
             f"PROVIDER_MAX_OUTPUT:{role}")
        need(isinstance(route.get("response_json"), bool), f"PROVIDER_RESPONSE_JSON:{role}")
        schema = route.get("schema")
        schema_name = route.get("schema_name")
        if schema is not None:
            _validate_schema_definition(schema, f"PROVIDER_SCHEMA:{role}")
            _text(schema_name, f"PROVIDER_SCHEMA_NAME:{role}", 64)
        normal_routes[role] = {
            "adapter": adapter, "model_id": model_id, "reasoning": reasoning,
            "max_output_tokens": max_output, "response_json": route["response_json"],
            "schema": schema, "schema_name": schema_name}
    ceilings = body.get("ceilings")
    need(isinstance(ceilings, dict) and set(ceilings) == {
        "max_calls", "max_tokens", "max_usd", "max_retries", "timeout_s"},
        "PROVIDER_ROUTING_CEILINGS")
    need(type(ceilings["max_calls"]) is int and 1 <= ceilings["max_calls"] <= 10_000,
         "PROVIDER_MAX_CALLS")
    need(type(ceilings["max_tokens"]) is int and 1 <= ceilings["max_tokens"] <= 1_000_000_000,
         "PROVIDER_MAX_TOKENS")
    amount = usd(ceilings["max_usd"], name="PROVIDER_MAX_USD")
    need(amount > 0, "PROVIDER_MAX_USD")
    need(type(ceilings["max_retries"]) is int and 0 <= ceilings["max_retries"] <= 2,
         "PROVIDER_MAX_RETRIES")
    need(type(ceilings["timeout_s"]) in (int, float) and 1 <= ceilings["timeout_s"] <= 3600,
         "PROVIDER_TIMEOUT")
    credential_envs = body.get("credential_envs") or {}
    need(isinstance(credential_envs, dict), "PROVIDER_CREDENTIALS")
    for adapter, name in credential_envs.items():
        need(adapter in ADAPTERS, f"PROVIDER_CREDENTIAL_ADAPTER:{adapter}")
        _credential_name(name)
    if not fixture:
        for role, route in normal_routes.items():
            need(route["adapter"] in credential_envs,
                 f"PROVIDER_CREDENTIAL_MISSING:{role}")
    need(set(credential_envs) <= {route["adapter"] for route in normal_routes.values()}
         or fixture, "PROVIDER_CREDENTIAL_UNUSED")
    role_ceilings = {}
    for role, value in (body.get("role_ceilings") or {}).items():
        need(role in normal_routes, f"PROVIDER_ROLE_CEILING_UNKNOWN:{role}")
        role_ceilings[role] = _partial_ceiling(value, f"PROVIDER_ROLE_CEILING:{role}")
    provider_ceilings = {}
    used_adapters = {route["adapter"] for route in normal_routes.values()}
    for adapter, value in (body.get("provider_ceilings") or {}).items():
        need(adapter in used_adapters, f"PROVIDER_CEILING_UNKNOWN:{adapter}")
        provider_ceilings[adapter] = _partial_ceiling(
            value, f"PROVIDER_CEILING:{adapter}")
    return {"schema": ROUTING_SCHEMA, "owner": body["owner"].strip(),
            "programme_id": body["programme_id"].strip(),
            "ledger_path": (str(Path(ledger_path).resolve())
                            if ledger_path is not None else None), "fixture": fixture,
            "routes": normal_routes,
            "ceilings": {"max_calls": ceilings["max_calls"],
                         "max_tokens": ceilings["max_tokens"],
                         "max_usd": f"{amount}", "max_retries": ceilings["max_retries"],
                         "timeout_s": float(ceilings["timeout_s"])},
            "credential_envs": {key: value for key, value in credential_envs.items()},
            "role_ceilings": role_ceilings, "provider_ceilings": provider_ceilings,
            "note": str(body.get("note", ""))[:500]}


def _partial_ceiling(value, name):
    need(isinstance(value, dict) and set(value) == {"max_calls", "max_tokens", "max_usd"},
         name)
    need(type(value["max_calls"]) is int and 1 <= value["max_calls"] <= 10_000,
         f"{name}_CALLS")
    need(type(value["max_tokens"]) is int and 1 <= value["max_tokens"] <= 1_000_000_000,
         f"{name}_TOKENS")
    amount = usd(value["max_usd"], name=f"{name}_USD")
    need(amount > 0, f"{name}_USD")
    return {"max_calls": value["max_calls"], "max_tokens": value["max_tokens"],
            "max_usd": f"{amount}"}


def routing(value):
    """Validate an owner-written routing table and bind it by hash."""
    body = _validate_routing(value)
    return {**body, "routing_sha256": digest(body), "authorises": []}


def verify_routing(value):
    need(isinstance(value, dict) and value.get("schema") == ROUTING_SCHEMA,
         "PROVIDER_ROUTING_SCHEMA")
    body = {key: item for key, item in value.items()
            if key not in {"routing_sha256", "authorises"}}
    _validate_routing(body)
    need(digest(body) == value.get("routing_sha256"), "PROVIDER_ROUTING_CHANGED")
    need(value.get("authorises") == [], "PROVIDER_ROUTING_AUTHORITY")
    return value


# ---------------------------------------------------------------------------
# Requests and replies
# ---------------------------------------------------------------------------
def _json_text(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def effective_adapter(route):
    """The vendor shape behind a route.  A fixture uses its model's own shape."""
    if route["adapter"] == "TEST_FIXTURE":
        return model(route["model_id"])["adapters"][0]
    return route["adapter"]


def build_request(route, prompt):
    """One vendor request body.  It contains no credential."""
    need(isinstance(prompt, str) and prompt.strip(), "PROVIDER_PROMPT")
    need(len(prompt) <= MAX_PROMPT_CHARS, "PROVIDER_PROMPT_LENGTH")
    adapter = effective_adapter(route)
    if adapter == "ANTHROPIC_MESSAGES":
        body = {"model": route["model_id"], "max_tokens": route["max_output_tokens"],
                "messages": [{"role": "user", "content": prompt}],
                "output_config": {"effort": route["reasoning"]}}
        if route.get("schema"):
            body["output_config"]["format"] = {"type": "json_schema",
                                               "schema": route["schema"]}
        return body
    if adapter == "OPENAI_RESPONSES":
        body = {"model": route["model_id"], "input": prompt,
                "max_output_tokens": route["max_output_tokens"],
                "reasoning": {"effort": route["reasoning"]}}
        if route.get("schema"):
            body["text"] = {"format": {"type": "json_schema",
                                       "name": route["schema_name"],
                                       "strict": True, "schema": route["schema"]}}
        return body
    if adapter == "GEMINI_GENERATE_CONTENT":
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": route["max_output_tokens"],
                                     "thinkingConfig": {"thinkingLevel": route["reasoning"]}}}
        if route.get("schema"):
            body["generationConfig"]["responseMimeType"] = "application/json"
            body["generationConfig"]["responseSchema"] = route["schema"]
        return body
    raise IntelligenceError(f"PROVIDER_ADAPTER_NO_REQUEST:{adapter}")


def request_identity(adapter, request):
    return digest({"adapter": adapter, "request": request})


def prompt_identity(prompt):
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


class ProviderFailure(Exception):
    """A classified failure.  The message is a code, never a key."""

    def __init__(self, code, *, retryable=None, model_returned=None):
        need(isinstance(code, str) and code, "PROVIDER_FAILURE_CODE")
        super().__init__(code)
        self.code = code
        self.retryable = (code in RETRYABLE) if retryable is None else bool(retryable)
        self.model_returned = model_returned


def _usage(input_tokens, output_tokens, reasoning_tokens):
    return {"input_tokens": int(input_tokens), "output_tokens": int(output_tokens),
            "reasoning_tokens": (None if reasoning_tokens is None
                                 else int(reasoning_tokens))}


def parse_reply(adapter, raw, expected_model):
    """Extract text, served model and usage.  It never repairs a reply."""
    need(isinstance(raw, dict), "PROVIDER_REPLY_OBJECT")
    if adapter == "ANTHROPIC_MESSAGES":
        returned = raw.get("model")
        usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
        if raw.get("stop_reason") == "refusal":
            raise ProviderFailure("REFUSAL", model_returned=returned)
        blocks = raw.get("content")
        need(isinstance(blocks, list) and blocks, "PROVIDER_INVALID_REPLY")
        texts = []
        for block in blocks:
            need(isinstance(block, dict), "PROVIDER_INVALID_REPLY")
            if block.get("type") == "refusal":
                raise ProviderFailure("REFUSAL", model_returned=returned)
            if block.get("type") == "text":
                need(isinstance(block.get("text"), str), "PROVIDER_INVALID_REPLY")
                texts.append(block["text"])
        need(texts, "PROVIDER_INVALID_REPLY")
        parsed = _usage(usage.get("input_tokens", 0), usage.get("output_tokens", 0), None)
    elif adapter == "OPENAI_RESPONSES":
        returned = raw.get("model")
        if raw.get("status") == "incomplete":
            raise ProviderFailure("PROVIDER_INCOMPLETE", model_returned=returned)
        outputs = raw.get("output")
        need(isinstance(outputs, list), "PROVIDER_INVALID_REPLY")
        texts = []
        for item in outputs:
            need(isinstance(item, dict), "PROVIDER_INVALID_REPLY")
            for part in item.get("content") or []:
                need(isinstance(part, dict), "PROVIDER_INVALID_REPLY")
                if part.get("type") == "refusal":
                    raise ProviderFailure("REFUSAL", model_returned=returned)
                if part.get("type") == "output_text":
                    need(isinstance(part.get("text"), str), "PROVIDER_INVALID_REPLY")
                    texts.append(part["text"])
        need(texts, "PROVIDER_INVALID_REPLY")
        usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
        detail = usage.get("output_tokens_details") or {}
        parsed = _usage(usage.get("input_tokens", 0), usage.get("output_tokens", 0),
                        detail.get("reasoning_tokens"))
    elif adapter == "GEMINI_GENERATE_CONTENT":
        returned = raw.get("modelVersion")
        feedback = raw.get("promptFeedback") or {}
        if feedback.get("blockReason"):
            raise ProviderFailure("REFUSAL", model_returned=returned)
        candidates = raw.get("candidates")
        need(isinstance(candidates, list) and candidates, "PROVIDER_INVALID_REPLY")
        candidate = candidates[0]
        need(isinstance(candidate, dict), "PROVIDER_INVALID_REPLY")
        if candidate.get("finishReason") in {"SAFETY", "RECITATION", "BLOCKLIST",
                                             "PROHIBITED_CONTENT", "SPII"}:
            raise ProviderFailure("REFUSAL", model_returned=returned)
        parts = ((candidate.get("content") or {}).get("parts") or [])
        texts = [part["text"] for part in parts
                 if isinstance(part, dict) and isinstance(part.get("text"), str)]
        need(texts, "PROVIDER_INVALID_REPLY")
        meta = raw.get("usageMetadata") if isinstance(raw.get("usageMetadata"), dict) else {}
        thoughts = meta.get("thoughtsTokenCount", meta.get("thoughtsTokens"))
        candidate_tokens = int(meta.get("candidatesTokenCount", 0))
        parsed = _usage(meta.get("promptTokenCount", 0),
                        candidate_tokens + (int(thoughts) if thoughts else 0),
                        thoughts)
    else:
        raise IntelligenceError(f"PROVIDER_ADAPTER_NO_PARSER:{adapter}")
    need(isinstance(returned, str) and returned, "PROVIDER_MODEL_MISSING")
    if returned != expected_model:
        raise ProviderFailure("PROVIDER_MODEL_MISMATCH", retryable=False,
                              model_returned=returned)
    text = "\n".join(texts)
    return {"model_returned": returned, "text": text, "usage": parsed}


def validate_output(value, schema):
    """A strict subset of JSON Schema.  No coercion, no repair."""
    need(isinstance(schema, dict), "PROVIDER_SCHEMA")
    kind = schema.get("type")
    if kind == "object":
        need(isinstance(value, dict), "PROVIDER_OUTPUT_OBJECT")
        properties = schema.get("properties", {})
        for key in schema.get("required", []):
            need(key in value, f"PROVIDER_OUTPUT_REQUIRED:{key}")
        for key, item in value.items():
            if key not in properties:
                if schema.get("additionalProperties") is False:
                    raise IntelligenceError(f"PROVIDER_OUTPUT_EXTRA:{key}")
                continue
            validate_output(item, properties[key])
    elif kind == "array":
        need(isinstance(value, list), "PROVIDER_OUTPUT_ARRAY")
        if isinstance(schema.get("items"), dict):
            for item in value:
                validate_output(item, schema["items"])
    elif kind == "string":
        need(isinstance(value, str), "PROVIDER_OUTPUT_STRING")
        if "enum" in schema:
            need(value in schema["enum"], f"PROVIDER_OUTPUT_ENUM:{value}")
    elif kind == "integer":
        need(type(value) is int, "PROVIDER_OUTPUT_INTEGER")
    elif kind == "number":
        need(type(value) in (int, float), "PROVIDER_OUTPUT_NUMBER")
    elif kind == "boolean":
        need(type(value) is bool, "PROVIDER_OUTPUT_BOOLEAN")
    else:
        raise IntelligenceError(f"PROVIDER_SCHEMA_TYPE:{kind}")
    return True


# ---------------------------------------------------------------------------
# Transports
# ---------------------------------------------------------------------------
def _fixture_body(adapter, row):
    usage = row.get("usage") or {}
    if "json" in row and row["json"] is not None:
        text = _json_text(row["json"])
    else:
        text = row.get("text")
    if adapter == "ANTHROPIC_MESSAGES":
        return {"model": row["model_id"],
                "content": [{"type": "text", "text": text}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": usage.get("input_tokens", 0),
                          "output_tokens": usage.get("output_tokens", 0)}}
    if adapter == "OPENAI_RESPONSES":
        return {"model": row["model_id"], "status": "completed",
                "output": [{"type": "message",
                            "content": [{"type": "output_text", "text": text}]}],
                "usage": {"input_tokens": usage.get("input_tokens", 0),
                          "output_tokens": usage.get("output_tokens", 0),
                          "output_tokens_details": {
                              "reasoning_tokens": usage.get("reasoning_tokens")}}}
    if adapter == "GEMINI_GENERATE_CONTENT":
        return {"modelVersion": row["model_id"],
                "candidates": [{"finishReason": "STOP",
                                "content": {"parts": [{"text": text}]}}],
                "usageMetadata": {
                    "promptTokenCount": usage.get("input_tokens", 0),
                    "candidatesTokenCount": usage.get("output_tokens", 0),
                    "thoughtsTokenCount": usage.get("reasoning_tokens") or 0}}
    raise IntelligenceError(f"PROVIDER_ADAPTER_NO_FIXTURE:{adapter}")


class FixtureTransport:
    """A declared reply per call.  Only a fixture routing may use it."""

    kind = "TEST_FIXTURE"
    fixture = True

    def __init__(self, replies):
        need(isinstance(replies, (list, tuple)) and replies, "PROVIDER_FIXTURE_REPLIES")
        self._rows = []
        for index, row in enumerate(replies):
            need(isinstance(row, dict), f"PROVIDER_FIXTURE_ROW:{index}")
            need(isinstance(row.get("model_id"), str) and row["model_id"],
                 f"PROVIDER_FIXTURE_MODEL:{index}")
            need("json" in row or "text" in row or "raw" in row or row.get("code"),
                 f"PROVIDER_FIXTURE_BODY:{index}")
            self._rows.append({**row, "used": False})
        self._lock = __import__("threading").Lock()

    def send(self, request, *, adapter, model_id, timeout_s, shape=None):
        with self._lock:
            # The served model is the row's model_id, not the requested one:
            # a mismatch must reach the identity check rather than be skipped.
            row = None
            for candidate in self._rows:
                if candidate["used"]:
                    continue
                row = candidate
                row["used"] = True
                break
            need(row is not None, "PROVIDER_FIXTURE_EXHAUSTED")
        if row.get("code"):
            raise ProviderFailure(row["code"])
        if isinstance(row.get("raw"), dict):
            return json.loads(_json_text(row["raw"]))
        return _fixture_body(shape or adapter, row)


class ReplayTransport:
    """Replay recorded replies.  A different request or a null hash is refused."""

    kind = "TEST_FIXTURE"
    fixture = True
    replay = True

    def __init__(self, rows):
        need(isinstance(rows, (list, tuple)) and rows, "REPLAY_ROWS")
        self._rows = []
        for index, row in enumerate(rows):
            need(isinstance(row, dict), f"REPLAY_ROW:{index}")
            need(isinstance(row.get("request_sha256"), str)
                 and len(row["request_sha256"]) == 64, "REPLAY_NULL_HASH")
            need(isinstance(row.get("model_id"), str) and row["model_id"],
                 f"REPLAY_MODEL:{index}")
            need(isinstance(row.get("reply"), (dict, list, str)), f"REPLAY_REPLY:{index}")
            self._rows.append({**row, "used": False})
        self._lock = __import__("threading").Lock()

    def send(self, request, *, adapter, model_id, timeout_s, shape=None):
        identity = request_identity(adapter, request)
        with self._lock:
            for row in self._rows:
                if row["used"] or row["request_sha256"] != identity:
                    continue
                if row["model_id"] != model_id:
                    continue
                row["used"] = True
                selected = row
                break
            else:
                raise ProviderFailure("REPLAY_REQUEST_MISMATCH")
        usage = selected.get("usage") or {"input_tokens": 0, "output_tokens": 0}
        return _fixture_body(shape or adapter, {"model_id": selected["model_id"],
                                                "json": selected["reply"], "usage": usage})


def record_reply(store, *, adapter, request, model_id, reply, usage=None):
    """Write one replay record under a content-addressed name."""
    store = Path(store)
    store.mkdir(parents=True, exist_ok=True)
    identity = request_identity(adapter, request)
    raw = _json_text({"schema": REPLAY_SCHEMA, "adapter": adapter,
                      "request_sha256": identity, "model_id": model_id,
                      "reply": reply, "usage": usage or {}})
    name = hashlib.sha256(raw.encode()).hexdigest()
    path = store / f"{name}.json"
    write_once(path, raw.encode() + b"\n")
    return {"path": str(path), "request_sha256": identity,
            "reply_sha256": hashlib.sha256(raw.encode()).hexdigest(), "authorises": []}


def replay_rows(store):
    store = Path(store)
    need(store.is_dir(), "REPLAY_STORE_MISSING")
    rows = []
    for path in sorted(store.glob("*.json")):
        value = json.loads(path.read_text(encoding="utf-8"))
        need(isinstance(value, dict) and value.get("schema") == REPLAY_SCHEMA,
             f"REPLAY_SCHEMA:{path.name}")
        rows.append({"request_sha256": value.get("request_sha256"),
                     "model_id": value.get("model_id"), "reply": value.get("reply"),
                     "usage": value.get("usage"), "path": str(path)})
    need(rows, "REPLAY_STORE_EMPTY")
    return rows


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LiveTransport:
    """Vendor HTTP dispatch for WP-12.  NOT exercised by this module's tests.

    A live call needs an owner routing, a credential variable and a smoke
    receipt.  This class is written, but no test calls ``send`` and no key is
    read at import or construction time.
    """

    kind = "LIVE_VENDOR"
    fixture = False
    ENDPOINTS = {
        "ANTHROPIC_MESSAGES": "https://api.anthropic.com/v1/messages",
        "OPENAI_RESPONSES": "https://api.openai.com/v1/responses",
        "GEMINI_GENERATE_CONTENT": ("https://generativelanguage.googleapis.com/v1beta/"
                                    "models/{model}:generateContent"),
    }
    MAX_REPLY_BYTES = 8 * 1024 * 1024

    def __init__(self, credential_envs):
        need(isinstance(credential_envs, dict), "PROVIDER_CREDENTIALS")
        self.credential_envs = {key: _credential_name(value)
                                for key, value in credential_envs.items()}
        self._opener = urllib.request.build_opener(_NoRedirect)

    def _headers(self, adapter):
        name = self.credential_envs.get(adapter)
        need(name, f"PROVIDER_CREDENTIAL_MISSING:{adapter}")
        value = os.environ.get(name)
        need(isinstance(value, str) and value.strip(), f"PROVIDER_CREDENTIAL_EMPTY:{name}")
        if adapter == "ANTHROPIC_MESSAGES":
            return {"x-api-key": value, "anthropic-version": "2023-06-01",
                    "content-type": "application/json"}
        if adapter == "OPENAI_RESPONSES":
            return {"authorization": f"Bearer {value}",
                    "content-type": "application/json"}
        return {"x-goog-api-key": value, "content-type": "application/json"}

    def send(self, request, *, adapter, model_id, timeout_s, shape=None):
        need(adapter in self.ENDPOINTS, f"PROVIDER_ADAPTER_NO_ENDPOINT:{adapter}")
        url = self.ENDPOINTS[adapter]
        if adapter == "GEMINI_GENERATE_CONTENT":
            url = url.format(model=model_id)
        payload = _json_text(request).encode("utf-8")
        http_request = urllib.request.Request(url, data=payload, method="POST",
                                             headers=self._headers(adapter))
        try:
            with self._opener.open(http_request, timeout=timeout_s) as response:
                raw = response.read(self.MAX_REPLY_BYTES + 1)
        except urllib.error.HTTPError as error:
            code = {401: "AUTH", 403: "AUTH", 429: "RATE_LIMIT"}.get(
                error.code, "SERVER" if 500 <= error.code < 600 else "UNKNOWN")
            raise ProviderFailure(code) from None
        except urllib.error.URLError as error:
            code = "TIMEOUT" if isinstance(error.reason, TimeoutError) else "TRANSPORT"
            raise ProviderFailure(code) from None
        except TimeoutError:
            raise ProviderFailure("TIMEOUT") from None
        need(len(raw) <= self.MAX_REPLY_BYTES, "PROVIDER_REPLY_TOO_LARGE")
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ProviderFailure("INVALID_REPLY") from None
        need(isinstance(value, dict), "PROVIDER_INVALID_REPLY")
        return value


# ---------------------------------------------------------------------------
# The provider set
# ---------------------------------------------------------------------------
def _estimate_input_tokens(prompt):
    return (len(prompt) + 3) // 4


def worst_case_usd(entry, input_tokens, max_output_tokens):
    if entry["price_state"] != "VERIFIED":
        raise IntelligenceError(f"PROVIDER_PRICE_UNVERIFIED:{entry['model_id']}")
    amount = (Decimal(entry["price_input_usd_per_mtok"]) * input_tokens
              + Decimal(entry["price_output_usd_per_mtok"]) * max_output_tokens)
    return usd(amount / Decimal(1_000_000), name="PROVIDER_WORST_CASE")


class ProviderSet:
    """One owner routing, one ledger and one transport, for every role."""

    def __init__(self, routing_value, *, transport, ledger):
        self.routing = verify_routing(routing_value)
        need(isinstance(ledger, SpendLedger), "PROVIDER_LEDGER")
        need(ledger.programme_id == self.routing["programme_id"],
             "PROVIDER_PROGRAMME_MISMATCH")
        # The routing names the one ledger that may be used. A fresh object at
        # another path cannot start a second, empty spend ceiling.
        if self.routing.get("ledger_path") is not None:
            need(Path(ledger.path).resolve()
                 == Path(self.routing["ledger_path"]).resolve(),
                 "PROVIDER_LEDGER_PATH_MISMATCH")
        kind = getattr(transport, "kind", None)
        if self.routing["fixture"]:
            need(kind == "TEST_FIXTURE", "PROVIDER_FIXTURE_REQUIRED")
        else:
            need(kind == "LIVE_VENDOR", "PROVIDER_LIVE_TRANSPORT_REQUIRED")
        self._transport = transport
        self._ledger = ledger
        self.records = []
        self._usage = {"calls": 0, "prompt_chars": 0, "reply_chars": 0,
                       "refused_repeats": 0}

    def _record(self, **body):
        record = {"schema": CALL_SCHEMA, "programme_id": self.routing["programme_id"],
                  **body, "authorises": []}
        self.records.append(record)
        return record

    def complete(self, prompt, *, role):
        need(isinstance(role, str) and role, "PROVIDER_ROLE_REQUIRED")
        need(role in self.routing["routes"], f"PROVIDER_ROLE_NOT_AUTHORISED:{role}")
        route = self.routing["routes"][role]
        entry = model(route["model_id"])
        request = build_request(route, prompt)
        identity = request_identity(route["adapter"], request)
        prompt_sha = prompt_identity(prompt)
        self._usage["calls"] += 1
        self._usage["prompt_chars"] += len(prompt)
        # One execution is one call id, even when the same request is repeated.
        call_id = f"{identity[:16]}-{uuid.uuid4().hex[:12]}"
        input_tokens = _estimate_input_tokens(prompt)
        worst = worst_case_usd(entry, input_tokens, route["max_output_tokens"])
        retries = self.routing["ceilings"]["max_retries"]
        batch = worst * (1 + retries)
        scopes = []
        role_caps = self.routing.get("role_ceilings") or {}
        if role in role_caps:
            scopes.append({"field": "role", "value": role, "ceiling": role_caps[role]})
        provider_caps = self.routing.get("provider_ceilings") or {}
        if route["adapter"] in provider_caps:
            scopes.append({"field": "adapter", "value": route["adapter"],
                           "ceiling": provider_caps[route["adapter"]]})
        self._ledger.reserve_batch(
            role=role, adapter=route["adapter"], model_id=route["model_id"],
            request_sha256=identity, call_id=call_id, reserved_usd=batch,
            attempts_authorised=1 + retries, input_tokens_estimate=input_tokens,
            max_output_tokens=route["max_output_tokens"],
            ceiling=self.routing["ceilings"], scopes=scopes)
        started = time.monotonic()
        last = None
        for attempt in range(1, retries + 2):
            self._ledger.attempt(call_id=call_id, attempt=attempt)
            try:
                shape = effective_adapter(route)
                raw = self._transport.send(request, adapter=route["adapter"], shape=shape,
                                           model_id=route["model_id"],
                                           timeout_s=self.routing["ceilings"]["timeout_s"])
                parsed = parse_reply(shape, raw, route["model_id"])
                value = parsed["text"]
                if route["response_json"]:
                    try:
                        value = json.loads(parsed["text"])
                    except json.JSONDecodeError:
                        raise ProviderFailure("PROVIDER_INVALID_JSON") from None
                    if route.get("schema"):
                        try:
                            validate_output(value, route["schema"])
                        except IntelligenceError as error:
                            raise ProviderFailure(
                                f"PROVIDER_SCHEMA_VIOLATION:{str(error)[:160]}") from error
                usage = parsed["usage"]
                reported = usage["input_tokens"] > 0 or usage["output_tokens"] > 0
                if reported:
                    cost = worst_case_usd(entry, usage["input_tokens"],
                                          usage["output_tokens"])
                    usage_state = "REPORTED"
                else:
                    usage = {"input_tokens": input_tokens,
                             "output_tokens": route["max_output_tokens"],
                             "reasoning_tokens": None}
                    cost, usage_state = worst, "UNKNOWN"
                self._ledger.settle(
                    call_id=call_id, attempt=attempt, status="OK", code=None,
                    usage_state=usage_state, input_tokens=usage["input_tokens"],
                    output_tokens=usage["output_tokens"],
                    reasoning_tokens=usage["reasoning_tokens"], actual_usd=cost)
                elapsed = round(time.monotonic() - started, 3)
                self._usage["reply_chars"] += len(value) if isinstance(value, str) else len(
                    json.dumps(value, separators=(",", ":")))
                self._record(role=role, adapter=route["adapter"],
                             model_id=route["model_id"],
                             model_returned=parsed["model_returned"],
                             request_sha256=identity, prompt_sha256=prompt_sha,
                             reply_sha256=digest(value), attempts=attempt, status="OK",
                             code=None, usage_state=usage_state,
                             input_tokens=usage["input_tokens"],
                             output_tokens=usage["output_tokens"],
                             reasoning_tokens=usage["reasoning_tokens"],
                             reserved_usd=f"{batch}", actual_usd=f"{cost}",
                             elapsed_s=elapsed,
                             credential_source=self.routing["credential_envs"].get(
                                 route["adapter"]),
                             fixture=bool(getattr(self._transport, "fixture", False)),
                             replay=bool(getattr(self._transport, "replay", False)))
                return value
            except ProviderFailure as failure:
                last = failure
                self._ledger.settle(
                    call_id=call_id, attempt=attempt, status="FAILED",
                    code=failure.code, usage_state="UNKNOWN",
                    input_tokens=0, output_tokens=0, reasoning_tokens=None,
                    actual_usd=worst)
                self._record(role=role, adapter=route["adapter"],
                             model_id=route["model_id"],
                             model_returned=failure.model_returned,
                             request_sha256=identity, prompt_sha256=prompt_sha,
                             reply_sha256=None, attempts=attempt, status="FAILED",
                             code=failure.code, usage_state="UNKNOWN",
                             input_tokens=0, output_tokens=0, reasoning_tokens=None,
                             reserved_usd=f"{batch}", actual_usd=f"{worst}",
                             elapsed_s=round(time.monotonic() - started, 3),
                             credential_source=self.routing["credential_envs"].get(
                                 route["adapter"]),
                             fixture=bool(getattr(self._transport, "fixture", False)),
                             replay=bool(getattr(self._transport, "replay", False)))
                if not failure.retryable or attempt > retries:
                    raise IntelligenceError(
                        f"PROVIDER_FAILED:{failure.code}:model={route['model_id']} "
                        f"adapter={route['adapter']} attempts={attempt}") from None
            except IntelligenceError:
                self._ledger.settle(
                    call_id=call_id, attempt=attempt, status="FAILED",
                    code="UNKNOWN", usage_state="UNKNOWN", input_tokens=0,
                    output_tokens=0, reasoning_tokens=None, actual_usd=worst)
                raise
        raise IntelligenceError("PROVIDER_FAILED:UNKNOWN") from last

    def usage(self):
        return {"schema": CALL_SCHEMA, "programme_id": self.routing["programme_id"],
                "routing_sha256": self.routing["routing_sha256"],
                **self._usage,
                "estimated_tokens": sum(row["input_tokens"] + row["output_tokens"]
                                        for row in self.records),
                "ok": sum(1 for row in self.records if row["status"] == "OK"),
                "failed": sum(1 for row in self.records if row["status"] == "FAILED"),
                "ledger": self._ledger.totals(), "authorises": []}

    def audit(self, path):
        write_once(Path(path), (_json_text({
            "schema": AUDIT_SCHEMA, "routing": self.routing, "calls": self.records,
            "usage": self.usage(), "authorises": []}) + "\n").encode())
        return str(path)

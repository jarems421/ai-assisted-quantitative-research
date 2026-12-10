"""Provider-independent model registry.

The registry records what is known, when it was checked and what is not known.
It makes no network call, reads no credential and activates no provider.

Prices and limits were read from the providers' own pages on 2026-12-10:

* Claude Opus 5.5: https://platform.claude.com/docs/en/models/opus-5-5/overview
  $4 input / $20 output per million tokens, 1M context, 128K output,
  training cutoff June 2026, released 2026-09-22.
* GPT-6.1 Sol: https://developers.openai.com/api/docs/models/gpt-6.1-sol
  $2 input / $10 output, 1,050,000 context, 128,000 output, cutoff 2026-04-30.
* Gemini 4 Argon: https://docs.cloud.google.com/gemini/platform/models/gemini/4-argon
  $4 input / $20 output from 2026-12-01 (the $2/$10 introductory price ended
  2026-11-30), 1,048,576 unified input+output tokens. The public page does not
  state a training cutoff.

A price is a list price, not an invoice. Subscription billing, thinking tokens
and the provider's own request accounting stay UNKNOWN here.

Provider compatibility is a repository fact, not a claim about the vendor:

* ``CLAUDE_CLI`` has a fail-closed bounded runner for FORGE generation.
* ``CODEX_CLI`` has a bounded administrative and critic adapter.
* ``GEMINI_API`` has one documented generateContent adapter with spend caps.
* ``ANTIGRAVITY_CONSUMER`` is unavailable by the recorded vendor position.

No live call for any of these is authorised by this module.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_CEILING

from . import IntelligenceError, need

SCHEMA = "INTELLIGENCE_MODEL_REGISTRY_V001"
VERIFIED_AT = "2026-12-10"
MAX_AGE_DAYS = 30

ROLES = ("GENERATION", "CRITIC", "INTERPRETATION")
DEFAULT_ROLE_MODEL = {
    "GENERATION": "claude-opus-5-5",
    "CRITIC": "gpt-6.1-sol",
    "INTERPRETATION": "claude-opus-5-5",
}

MODELS = {
    "claude-opus-5-5": {
        "model_id": "claude-opus-5-5", "provider": "anthropic", "status": "ACTIVE",
        "context_tokens": 1_000_000, "max_output_tokens": 128_000,
        "price_input_usd_per_mtok": 4.0, "price_output_usd_per_mtok": 20.0,
        "knowledge_cutoff": "2026-06", "released": "2026-09-22",
        "batch_supported": True, "verified_at": VERIFIED_AT,
        "adapters": ["CLAUDE_CLI"],
        "capabilities": ["long_context", "reasoning", "tool_use", "text_and_image_input"],
        "source": "platform.claude.com/docs/en/models/opus-5-5/overview",
    },
    "gpt-6.1-sol": {
        "model_id": "gpt-6.1-sol", "provider": "openai", "status": "ACTIVE",
        "context_tokens": 1_050_000, "max_output_tokens": 128_000,
        "price_input_usd_per_mtok": 2.0, "price_output_usd_per_mtok": 10.0,
        "knowledge_cutoff": "2026-04-30", "released": "UNKNOWN",
        "batch_supported": True, "verified_at": VERIFIED_AT,
        "adapters": ["CODEX_CLI"],
        "capabilities": ["long_context", "reasoning", "tool_use", "text_and_image_input"],
        "source": "developers.openai.com/api/docs/models/gpt-6.1-sol",
    },
    "gemini-4-argon": {
        "model_id": "gemini-4-argon", "provider": "google", "status": "ACTIVE",
        "context_tokens": 1_048_576, "max_output_tokens": 65_536,
        "max_output_tokens_long_decode": 1_048_576,
        "unified_input_output_limit": True,
        "price_input_usd_per_mtok": 4.0, "price_output_usd_per_mtok": 20.0,
        "knowledge_cutoff": "UNKNOWN", "released": "2026-10-13",
        "batch_supported": True, "verified_at": VERIFIED_AT,
        "adapters": ["GEMINI_API"],
        "capabilities": ["long_context", "reasoning", "text_image_audio_video_input"],
        "source": "docs.cloud.google.com/gemini/platform/models/gemini/4-argon",
    },
}

UNSUPPORTED = {
    "ANTIGRAVITY_CONSUMER": ("Google does not support wrapping the consumer application in "
                             "third-party software under consumer plans. Always unavailable."),
}


def _as_date(value):
    need(isinstance(value, str) and len(value) == 10, "REGISTRY_DATE")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise IntelligenceError("REGISTRY_DATE") from error


def resolve(model_id, *, as_of=VERIFIED_AT, max_age_days=MAX_AGE_DAYS):
    """Return one model record, or refuse an unknown or stale entry."""
    need(model_id in MODELS, f"MODEL_UNKNOWN:{model_id}")
    need(isinstance(max_age_days, int) and 1 <= max_age_days <= 366, "REGISTRY_AGE")
    then, now = _as_date(MODELS[model_id]["verified_at"]), _as_date(as_of)
    age = (now - then).days
    need(age >= 0, "REGISTRY_AS_OF_BEFORE_VERIFICATION")
    record = {**MODELS[model_id], "age_days": age}
    if age > max_age_days:
        return {**record, "fresh": False, "status": "PRICE_REVIEW_REQUIRED",
                "reason": f"verified {age} days before the requested date"}
    return {**record, "fresh": True}


def cost_usd(model_id, input_tokens, output_tokens, *, as_of=VERIFIED_AT, batch=False):
    """Worst-case list cost, rounded up to one micro-USD."""
    need(isinstance(input_tokens, int) and input_tokens >= 0, "REGISTRY_INPUT_TOKENS")
    need(isinstance(output_tokens, int) and output_tokens >= 0, "REGISTRY_OUTPUT_TOKENS")
    model = resolve(model_id, as_of=as_of)
    if not model["fresh"]:
        raise IntelligenceError(f"MODEL_PRICE_STALE:{model_id}:{model['reason']}")
    factor = Decimal("0.5") if batch else Decimal("1")
    need(not batch or model.get("batch_supported"), "MODEL_BATCH_UNSUPPORTED")
    amount = (Decimal(str(model["price_input_usd_per_mtok"])) * input_tokens
              + Decimal(str(model["price_output_usd_per_mtok"])) * output_tokens)
    amount = (amount / Decimal(1_000_000) * factor).quantize(Decimal("0.000001"),
                                                           rounding=ROUND_CEILING)
    return {"schema": SCHEMA, "model_id": model_id, "usd": str(amount),
            "basis": ("BATCH_HALF_PRICE" if batch else "LIST_PRICE"),
            "input_tokens": input_tokens, "output_tokens": output_tokens,
            "verified_at": model["verified_at"], "authorises": []}


def select(role, *, as_of=VERIFIED_AT):
    """Return the declared default and its alternatives. It does not call out.

    The default is a policy choice for the controlled comparison, not a measured
    ranking. A different model is a new declared arm, never a silent swap.
    """
    need(role in ROLES, f"MODEL_ROLE_UNKNOWN:{role}")
    chosen = DEFAULT_ROLE_MODEL[role]
    need(chosen in MODELS, "MODEL_DEFAULT_UNKNOWN")
    alternatives = []
    for model_id in sorted(MODELS):
        model = resolve(model_id, as_of=as_of)
        alternatives.append({"model_id": model_id, "provider": model["provider"],
                             "fresh": model["fresh"],
                             "price_input_usd_per_mtok": model["price_input_usd_per_mtok"],
                             "price_output_usd_per_mtok": model["price_output_usd_per_mtok"],
                             "knowledge_cutoff": model["knowledge_cutoff"]})
    return {"schema": SCHEMA, "role": role, "default_model_id": chosen,
            "default": resolve(chosen, as_of=as_of), "alternatives": alternatives,
            "provider_activation": False, "owner_activation_required": True,
            "note": ("A default for a controlled arm, not a validated recommendation. "
                     "Every alternative is a new declared arm."),
            "authorises": []}


def compatible(model_id, adapter):
    """Say whether a recorded adapter exists. It proves no live compatibility."""
    need(model_id in MODELS, f"MODEL_UNKNOWN:{model_id}")
    need(isinstance(adapter, str) and adapter, "REGISTRY_ADAPTER")
    if adapter in UNSUPPORTED:
        return {"model_id": model_id, "adapter": adapter, "compatible": False,
                "reason": UNSUPPORTED[adapter], "authorises": []}
    return {"model_id": model_id, "adapter": adapter,
            "compatible": adapter in MODELS[model_id]["adapters"],
            "reason": ("Recorded adapter exists; no live call is verified."
                       if adapter in MODELS[model_id]["adapters"]
                       else "No recorded adapter for this model."),
            "authorises": []}

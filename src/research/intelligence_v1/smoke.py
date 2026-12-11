"""Provider activation smoke: a fixture/replay proof, and a guarded live path.

A smoke proves the pipe, not research quality.  It sends one structured
request, checks the served model, the schema and the usage block, and writes a
receipt that holds hashes and counts only.  No prompt body and no credential is
stored.

The live path is unreachable without an owner authorisation record, a declared
ledger path and a credential in the OS environment.  No test calls it.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json, write_once

from . import IntelligenceError, need
from . import provider_registry_v2 as P
from .provider_budget_v2 import SpendLedger, usd

RECEIPT_SCHEMA = "PROVIDER_SMOKE_RECEIPT_V001"
AUTHORISATION_SCHEMA = "PROVIDER_SMOKE_AUTHORISATION_V001"
SMOKE_MAX_OUTPUT = 256
SMOKE_MAX_USD = "1.00"
SMOKE_PROMPT = (
    'Return one JSON object with exactly two fields: "status" set to "ok", and '
    '"model" set to the model id you are serving. No other text.'
)
SMOKE_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["ok"]},
        "model": {"type": "string"},
    },
    "required": ["status", "model"],
    "additionalProperties": False,
}
AUTHORISATION_FIELDS = {"schema", "owner", "programme_id", "adapter", "model_id",
                        "max_usd", "created_at", "authorises"}


def _text(value, name, limit=300):
    need(isinstance(value, str) and value.strip(), name)
    need(len(value) <= limit, f"{name}_TOO_LONG")
    return value.strip()


def authorisation(value):
    """Validate one owner smoke authorisation.  It is attestation, not a signature."""
    need(isinstance(value, dict), "SMOKE_AUTHORISATION")
    need(set(value) == AUTHORISATION_FIELDS, "SMOKE_AUTHORISATION_FIELDS")
    need(value.get("schema") == AUTHORISATION_SCHEMA, "SMOKE_AUTHORISATION_SCHEMA")
    for key in ("owner", "programme_id", "adapter", "model_id", "created_at"):
        _text(value.get(key), f"SMOKE_AUTHORISATION_{key.upper()}")
    need(value["adapter"] in P.ADAPTERS, "SMOKE_AUTHORISATION_ADAPTER")
    amount = usd(value.get("max_usd"), name="SMOKE_AUTHORISATION_MAX_USD")
    need(amount > 0, "SMOKE_AUTHORISATION_MAX_USD")
    need(value.get("authorises") == [], "SMOKE_AUTHORISATION_AUTHORITY")
    return {**value, "max_usd": f"{amount}"}


def _smoke_routing(routing_value, role):
    """One derived routing with the smoke cap, one attempt and no retry.

    The owner routing stays unchanged; the receipt binds both hashes.  A smoke
    may lower an owner ceiling, never raise it.
    """
    value = P.verify_routing(routing_value)
    route = value["routes"].get(role)
    need(isinstance(route, dict), f"SMOKE_ROLE:{role}")
    need(route.get("response_json") is True, "SMOKE_SCHEMA:JSON_REQUIRED")
    body = {key: item for key, item in value.items()
            if key not in {"routing_sha256", "authorises"}}
    body["routes"] = json.loads(json.dumps(value["routes"]))
    body["routes"][role]["max_output_tokens"] = min(
        SMOKE_MAX_OUTPUT, route["max_output_tokens"])
    body["routes"][role]["response_json"] = True
    body["routes"][role]["schema"] = SMOKE_SCHEMA
    body["routes"][role]["schema_name"] = "provider_smoke_v1"
    body["ceilings"] = dict(value["ceilings"])
    body["ceilings"]["max_retries"] = 0
    body["ceilings"]["max_calls"] = 1
    return P.routing(body)


def _check_live_gate(routing_value, authorisation_value, role, environ, worst):
    route = routing_value["routes"][role]
    need(routing_value.get("ledger_path"), "SMOKE_LEDGER_REQUIRED")
    need(authorisation_value is not None, "SMOKE_NOT_AUTHORISED")
    auth = authorisation_value
    need(auth["programme_id"] == routing_value["programme_id"],
         "SMOKE_AUTHORISATION_PROGRAMME")
    need(auth["adapter"] == route["adapter"], "SMOKE_AUTHORISATION_ADAPTER")
    need(auth["model_id"] == route["model_id"], "SMOKE_AUTHORISATION_MODEL")
    # The authorisation must cover this smoke's worst case, not the whole
    # batch ceiling.  A $1.00 smoke authorisation is valid beside a $25 batch
    # routing; the smoke reservation stays below the authorisation.
    need(usd(auth["max_usd"], name="SMOKE_AUTHORISATION_MAX_USD") >= worst,
         "SMOKE_AUTHORISATION_CEILING")
    names = routing_value.get("credential_envs") or {}
    name = names.get(route["adapter"])
    need(name, f"SMOKE_CREDENTIAL_MISSING:{route['adapter']}")
    source = environ if environ is not None else os.environ
    value = source.get(name)
    need(isinstance(value, str) and value.strip(), f"SMOKE_CREDENTIAL_MISSING:{name}")


def _ceiling_and_reservation(routing_value, role):
    route = routing_value["routes"][role]
    entry = P.model(route["model_id"])
    input_tokens = (len(SMOKE_PROMPT) + 3) // 4
    worst = P.worst_case_usd(entry, input_tokens, route["max_output_tokens"])
    ceiling = usd(routing_value["ceilings"]["max_usd"], name="SMOKE_MAX_USD")
    need(worst <= ceiling, f"SMOKE_CEILING:{worst}>{ceiling}")
    return worst


def _map_failure(error):
    text = str(error)
    if text.startswith("PROVIDER_FAILED:PROVIDER_MODEL_MISMATCH"):
        return IntelligenceError("SMOKE_MODEL_MISMATCH:" + text.split(":", 2)[-1])
    if (text.startswith("PROVIDER_FAILED:PROVIDER_SCHEMA_VIOLATION")
            or text.startswith("PROVIDER_FAILED:PROVIDER_INVALID_JSON")
            or text.startswith("PROVIDER_SCHEMA")):
        return IntelligenceError("SMOKE_SCHEMA:" + text.split(":", 1)[-1][:200])
    return IntelligenceError("SMOKE_PROVIDER_FAILED:" + text[:300])


def receipt(routing_value, record, source_routing_sha256, *, status="PASS",
            limitation="A smoke proves the provider pipe; it does not prove research quality."):
    """One receipt: hashes, usage and cost.  Never a prompt body or a credential."""
    need(record.get("status") == "OK", "SMOKE_RECEIPT_STATUS")
    route = routing_value["routes"][record["role"]]
    entry = P.model(route["model_id"])
    body = {
        "schema": RECEIPT_SCHEMA, "status": status,
        "vendor": entry["provider"], "adapter": route["adapter"],
        "model": route["model_id"], "model_returned": record.get("model_returned"),
        "date": datetime.now(timezone.utc).date().isoformat(),
        "request_sha256": record["request_sha256"],
        "routing_sha256": routing_value["routing_sha256"],
        "source_routing_sha256": source_routing_sha256,
        "usage": {"input_tokens": record["input_tokens"],
                  "output_tokens": record["output_tokens"],
                  "reasoning_tokens": record["reasoning_tokens"],
                  "usage_state": record["usage_state"]},
        "cost_usd": record["actual_usd"],
        "fixture": bool(record.get("fixture")), "replay": bool(record.get("replay")),
        "limitation": limitation, "authorises": [],
    }
    # The audit record must not contain a body or a credential value.
    raw = json.dumps(body, sort_keys=True)
    need("Return one JSON object" not in raw, "SMOKE_RECEIPT_BODY")
    return body


def smoke(routing_value, *, role="GENERATION", replies=None, replay=None,
          live=False, authorisation_value=None, environ=None, out=None,
          transport=None):
    """Run one activation smoke and return a receipt.

    A fixture or replay smoke needs no credential.  A live smoke refuses before
    dispatch when the owner authorisation, the ledger path or the credential is
    missing.  A caller-supplied transport is refused on the live path.
    """
    source = P.verify_routing(routing_value)
    need(isinstance(role, str) and role, "SMOKE_ROLE_REQUIRED")
    need(role in source["routes"], f"SMOKE_ROLE:{role}")
    if live:
        need(source["fixture"] is False, "SMOKE_LIVE_FIXTURE_ROUTING")
        need(transport is None, "PROVIDER_TRANSPORT_INJECTED")
        auth = authorisation(authorisation_value) if authorisation_value is not None else None
    else:
        need(source["fixture"] is True, "SMOKE_FIXTURE_ROUTING_REQUIRED")
        need(replay is None or replies is None, "SMOKE_TRANSPORT_AMBIGUOUS")
        auth = None

    derived = _smoke_routing(source, role)
    worst = _ceiling_and_reservation(derived, role)
    if live:
        _check_live_gate(derived, auth, role, environ, worst)

    # The ledger binds the programme.  A production smoke uses the declared
    # path; a fixture smoke may use a private temporary ledger.
    private = None
    if derived.get("ledger_path"):
        ledger_path = Path(derived["ledger_path"])
    else:
        private = tempfile.TemporaryDirectory()
        ledger_path = Path(private.name) / "spend.jsonl"
    try:
        ledger = SpendLedger(ledger_path, programme_id=derived["programme_id"])
        if transport is not None:
            need(not live, "PROVIDER_TRANSPORT_INJECTED")
        elif replay is not None:
            transport = P.ReplayTransport(replay)
        elif replies is not None:
            transport = P.FixtureTransport(replies)
        elif live:
            transport = P.LiveTransport(derived["credential_envs"])
        else:
            raise IntelligenceError("SMOKE_REPLIES_REQUIRED")
        providers = P.ProviderSet(derived, transport=transport, ledger=ledger)
        try:
            value = providers.complete(SMOKE_PROMPT, role=role)
        except IntelligenceError as error:
            raise _map_failure(error) from None
        _validate_reply(value, derived["routes"][role]["model_id"])
        record = providers.records[-1]
        result = receipt(derived, record, source["routing_sha256"])
        if out is not None:
            write_once(Path(out), (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
        return result
    finally:
        if private is not None:
            private.cleanup()


def _validate_reply(value, model_id):
    try:
        P.validate_output(value, SMOKE_SCHEMA)
    except IntelligenceError as error:
        raise IntelligenceError(f"SMOKE_SCHEMA:{str(error)[:200]}") from None
    need(value.get("model") == model_id, "SMOKE_MODEL_MISMATCH")


def load_replies(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(value, dict):
        value = [value]
    need(isinstance(value, list) and value, "SMOKE_REPLIES")
    return value


def load_replay(path):
    target = Path(path)
    if target.is_dir():
        return P.replay_rows(target)
    value = read_json(target)
    if isinstance(value, dict):
        value = [value]
    need(isinstance(value, list) and value, "SMOKE_REPLAY")
    return value


__all__ = ["RECEIPT_SCHEMA", "AUTHORISATION_SCHEMA", "SMOKE_SCHEMA", "SMOKE_PROMPT",
           "authorisation", "smoke", "receipt", "load_replies", "load_replay"]

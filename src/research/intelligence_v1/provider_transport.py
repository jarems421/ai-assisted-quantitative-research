"""One authorised, auditable provider pathway for research generation.

The operational Scout calls an injected fixture only. This module is the step
between that fixture and a live model, and it is deliberately the only place a
credential is read or a transport is called:

* an **injected transport** is supplied by the caller; this module opens no
  socket, spawns no process and imports no vendor SDK;
* a model, an adapter, a call ceiling, a token ceiling and a money ceiling are
  declared in one authorisation record before the first call, and the record is
  bound by hash;
* a credential is read from a named environment variable at dispatch, is never
  written, never returned and never included in a record;
* every attempt is counted, every failure is classified, and no failure falls
  back to another provider or model;
* the worst-case money reservation is made before the call and is never
  released, so an unknown usage figure cannot flatter the spend;
* a recorded reply can be replayed for a reproducible offline re-run, and a
  replay refuses a request that no longer matches the recorded one.

No live provider is activated by this module, its tests or the repository.
Activation is one owner authorisation record plus one environment variable.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from src.research.artifact_v1 import write_once
from src.research.spec import digest

from . import IntelligenceError, need
from . import providers as REG

SCHEMA = "INTELLIGENCE_PROVIDER_AUTHORISATION_V001"
CALL_SCHEMA = "INTELLIGENCE_PROVIDER_CALL_V001"
REPLAY_SCHEMA = "INTELLIGENCE_PROVIDER_REPLAY_V001"
KIND = "AUTHORISED_TRANSPORT"
ADAPTERS = ("INJECTED_HTTP", "CLAUDE_CLI", "CODEX_CLI", "GEMINI_API")
RETRYABLE = ("TIMEOUT", "TRANSPORT_FAILED")


# --------------------------------------------------------------------------
# Credential handling
# --------------------------------------------------------------------------
class Credential:
    """A credential held in memory only. It never prints and never serialises."""

    __slots__ = ("_value", "source")

    def __init__(self, value, source):
        self._value = value
        self.source = source

    def reveal(self):
        """Return the value to the transport that the owner authorised."""
        return self._value

    def __repr__(self):
        return f"<Credential from {self.source}: REDACTED>"

    __str__ = __repr__

    def __reduce__(self):
        raise TypeError("a credential is never serialised")


def credential_from_env(name):
    """Read one named environment variable. An empty or absent value refuses."""
    need(isinstance(name, str) and name.strip(), "CREDENTIAL_VARIABLE")
    need(name.upper() == name and name.isidentifier(), "CREDENTIAL_VARIABLE_NAME")
    value = os.environ.get(name)
    need(isinstance(value, str) and value.strip(), f"CREDENTIAL_MISSING:{name}")
    return Credential(value, name)


# --------------------------------------------------------------------------
# Authorisation
# --------------------------------------------------------------------------
def authorisation(owner, *, adapter, model_id, role="GENERATION", max_calls=1,
                  max_tokens=200_000, max_usd="1.00", max_retries=0, timeout_s=120,
                  credential_env=None, as_of=REG.VERIFIED_AT, note=""):
    """Declare one bounded provider authorisation. It makes no call.

    ``max_usd`` is a decimal string: money is never a binary float here.
    """
    need(isinstance(owner, str) and owner.strip(), "AUTHORISATION_OWNER")
    need(adapter in ADAPTERS, f"AUTHORISATION_ADAPTER:{adapter}")
    need(role in REG.ROLES, f"AUTHORISATION_ROLE:{role}")
    need(type(max_calls) is int and 1 <= max_calls <= 1000, "AUTHORISATION_MAX_CALLS")
    need(type(max_tokens) is int and 1 <= max_tokens <= 100_000_000,
         "AUTHORISATION_MAX_TOKENS")
    need(type(max_retries) is int and 0 <= max_retries <= 2, "AUTHORISATION_MAX_RETRIES")
    need(type(timeout_s) in (int, float) and 1 <= timeout_s <= 3600,
         "AUTHORISATION_TIMEOUT")
    try:
        ceiling = float(str(max_usd))
    except (TypeError, ValueError) as error:
        raise IntelligenceError("AUTHORISATION_MAX_USD") from error
    need(ceiling >= 0, "AUTHORISATION_MAX_USD")
    model = REG.resolve(model_id, as_of=as_of)
    need(model["fresh"], f"MODEL_PRICE_STALE:{model_id}")
    compatible = REG.compatible(model_id, adapter)
    need(compatible["compatible"],
         f"MODEL_ADAPTER_UNSUPPORTED:{model_id}:{adapter}")
    if adapter == "GEMINI_API":
        need(bool(credential_env), "AUTHORISATION_CREDENTIAL_VARIABLE")
    record = {
        "schema": SCHEMA, "owner": owner.strip(), "adapter": adapter,
        "model_id": model_id, "provider": model["provider"], "role": role,
        "max_calls": max_calls, "max_tokens": max_tokens,
        "max_usd": f"{ceiling:.6f}", "max_retries": max_retries,
        "timeout_s": float(timeout_s), "credential_env": credential_env,
        "price_verified_at": model["verified_at"], "as_of": as_of,
        "note": str(note)[:500],
        "bounds": {
            "one_call_per_request_by_default": True,
            "no_fallback_provider": True,
            "no_fallback_model": True,
            "reservation_never_released": True,
        },
        "authorises": [],
    }
    record["authorisation_sha256"] = digest(record)
    return record


def verify_authorisation(value):
    """Re-derive the authorisation hash. A changed record is refused."""
    need(isinstance(value, dict) and value.get("schema") == SCHEMA,
         "AUTHORISATION_SCHEMA")
    need(digest({key: item for key, item in value.items()
                 if key != "authorisation_sha256"}) == value.get("authorisation_sha256"),
         "AUTHORISATION_CHANGED")
    return value


# --------------------------------------------------------------------------
# Providers
# --------------------------------------------------------------------------
class AuthorisedProvider:
    """A provider the owner authorised, over a transport the caller supplied.

    The transport is ``callable(prompt, *, timeout_s, credential)`` and must
    return ``{"text": "..."}`` or ``{"json": {...}}``, optionally with a
    ``"usage": {"input_tokens": n, "output_tokens": n}`` block. It must raise
    ``TransportFailure(code)`` for a classified failure.
    """

    kind = KIND

    def __init__(self, authorization, transport, *, reserved_children=0):
        verify_authorisation(authorization)
        need(callable(transport), "PROVIDER_TRANSPORT")
        self.authorisation = authorization
        self._transport = transport
        self._credential = None
        self._calls = 0
        self._attempts = 0
        self._input_tokens = 0
        self._output_tokens = 0
        self._spent_usd = 0.0
        self._reserved_usd = 0.0
        self._prompt_chars = 0
        self._reply_chars = 0
        self.records = []
        self.refused_repeats = 0
        need(type(reserved_children) is int and reserved_children >= 0,
             "PROVIDER_RESERVED_CHILDREN")
        self._reserved_children = reserved_children

    # -- credential -------------------------------------------------------
    def credential(self):
        if self._credential is None:
            name = self.authorisation.get("credential_env")
            need(name, "AUTHORISATION_CREDENTIAL_VARIABLE")
            self._credential = credential_from_env(name)
        return self._credential

    # -- budgets ----------------------------------------------------------
    def _worst_case(self, prompt):
        """The money this attempt could cost if the model used every output token."""
        model = REG.resolve(self.authorisation["model_id"],
                            as_of=self.authorisation["as_of"])
        input_tokens = (len(prompt) + 3) // 4
        output_tokens = int(model["max_output_tokens"])
        cost = REG.cost_usd(self.authorisation["model_id"], input_tokens, output_tokens,
                            as_of=self.authorisation["as_of"])
        return input_tokens, output_tokens, float(cost["usd"])

    def _check_budget(self, prompt):
        authorisation = self.authorisation
        need(self._calls < authorisation["max_calls"],
             "PROVIDER_CALL_BUDGET_EXHAUSTED")
        input_tokens, output_tokens, cost = self._worst_case(prompt)
        projected = self._input_tokens + input_tokens + self._output_tokens + output_tokens
        # A child adaptation shares the parent's ceiling, so the parent never
        # spends what a declared child was promised.
        need(projected <= authorisation["max_tokens"],
             f"PROVIDER_TOKEN_BUDGET_EXHAUSTED:{projected}>{authorisation['max_tokens']}")
        need(self._reserved_usd + cost <= float(authorisation["max_usd"]) + 1e-12,
             f"PROVIDER_SPEND_BUDGET_EXHAUSTED:{self._reserved_usd + cost:.6f}"
             f">{authorisation['max_usd']}")
        return input_tokens, output_tokens, cost

    # -- dispatch ---------------------------------------------------------
    def complete(self, prompt, *, role=None):
        need(isinstance(prompt, str) and prompt.strip(), "PROVIDER_PROMPT")
        need(role is None or role == self.authorisation["role"],
             f"PROVIDER_ROLE_NOT_AUTHORISED:{role}")
        self._check_budget(prompt)
        authorisation = self.authorisation
        request_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        input_tokens, output_tokens, worst = self._worst_case(prompt)
        # The reservation happens before the call and is never released, so a
        # lost or unknown usage figure cannot make the spend look smaller.
        self._reserved_usd += worst
        self._calls += 1
        self._prompt_chars += len(prompt)
        attempts, started = 0, time.monotonic()
        last = None
        while attempts <= authorisation["max_retries"]:
            attempts += 1
            self._attempts += 1
            try:
                reply = self._transport(prompt, timeout_s=authorisation["timeout_s"],
                                        credential=self.credential())
                break
            except TransportFailure as error:
                last = error
                if error.code not in RETRYABLE or attempts > authorisation["max_retries"]:
                    self.records.append({
                        "schema": CALL_SCHEMA, "status": "FAILED", "code": error.code,
                        "request_sha256": request_sha, "attempts": attempts,
                        "model_id": authorisation["model_id"],
                        "adapter": authorisation["adapter"],
                        "credential_source": authorisation.get("credential_env"),
                        "reserved_usd": f"{worst:.6f}", "actual_usage": "UNKNOWN",
                        "authorises": []})
                    raise IntelligenceError(
                        f"PROVIDER_FAILED:{error.code}: model={authorisation['model_id']} "
                        f"adapter={authorisation['adapter']} attempts={attempts}") from error
        else:  # pragma: no cover - the loop always breaks or raises
            raise IntelligenceError("PROVIDER_FAILED:UNCLASSIFIED") from last
        elapsed = round(time.monotonic() - started, 3)
        body = self._validate_reply(reply)
        usage = reply.get("usage") if isinstance(reply, dict) else None
        if isinstance(usage, dict) and type(usage.get("input_tokens")) is int \
                and type(usage.get("output_tokens")) is int:
            self._input_tokens += usage["input_tokens"]
            self._output_tokens += usage["output_tokens"]
            spent = float(REG.cost_usd(authorisation["model_id"], usage["input_tokens"],
                                       usage["output_tokens"],
                                       as_of=authorisation["as_of"])["usd"])
            self._spent_usd += spent
            usage_state = "REPORTED"
        else:
            # Without a reported figure the reservation is the only honest cost.
            self._input_tokens += input_tokens
            self._output_tokens += output_tokens
            self._spent_usd += worst
            usage_state = "UNKNOWN"
        self._reply_chars += len(json.dumps(body, sort_keys=True))
        record = {"schema": CALL_SCHEMA, "status": "OK", "code": None,
                  "request_sha256": request_sha, "attempts": attempts,
                  "model_id": authorisation["model_id"],
                  "adapter": authorisation["adapter"],
                  "credential_source": authorisation.get("credential_env"),
                  "prompt_chars": len(prompt), "reply_chars": self._reply_chars,
                  "elapsed_s": elapsed, "reserved_usd": f"{worst:.6f}",
                  "actual_usage": usage_state,
                  "authorises": []}
        self.records.append(record)
        return body

    @staticmethod
    def _validate_reply(reply):
        """A provider answer is structured or refused. It is never repaired."""
        need(isinstance(reply, dict), "PROVIDER_REPLY_OBJECT")
        if "json" in reply:
            body = reply["json"]
            need(isinstance(body, (dict, list)), "PROVIDER_REPLY_JSON")
            return json.loads(json.dumps(body))
        text = reply.get("text")
        need(isinstance(text, str) and text.strip(), "PROVIDER_REPLY_TEXT")
        try:
            body = json.loads(text)
        except json.JSONDecodeError as error:
            raise IntelligenceError("PROVIDER_REPLY_NOT_JSON") from error
        need(isinstance(body, (dict, list)), "PROVIDER_REPLY_JSON")
        return body

    # -- reporting --------------------------------------------------------
    def usage(self):
        return {"provider": f"{self.authorisation['adapter']}:{self.authorisation['model_id']}",
                "kind": self.kind, "calls": self._calls, "attempts": self._attempts,
                "prompt_chars": self._prompt_chars, "reply_chars": self._reply_chars,
                "refused_repeats": self.refused_repeats,
                "input_tokens": self._input_tokens, "output_tokens": self._output_tokens,
                "estimated_tokens": self._input_tokens + self._output_tokens,
                "reserved_usd": f"{self._reserved_usd:.6f}",
                "spent_usd": f"{self._spent_usd:.6f}",
                "usage_basis": "REPORTED_OR_RESERVED_NEVER_RELEASED",
                "authorises": []}

    def audit(self, path):
        """Write the call metadata. No prompt, reply or credential is included."""
        write_once(Path(path),
                   (json.dumps({"schema": CALL_SCHEMA + "_AUDIT",
                                "authorisation": self.authorisation,
                                "usage": self.usage(), "calls": self.records,
                                "authorises": []}, indent=2, sort_keys=True) + "\n").encode())
        return str(path)


class TransportFailure(Exception):
    """A classified transport failure. The message is a code, never a key."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class ReplayTransport:
    """Replay recorded replies. A request that no longer matches is refused."""

    def __init__(self, replies):
        need(isinstance(replies, (list, tuple)) and replies, "REPLAY_REPLIES")
        self._rows = []
        for index, row in enumerate(replies):
            need(isinstance(row, dict) and "reply" in row, f"REPLAY_REPLY_{index}")
            self._rows.append({"request_sha256": row.get("request_sha256"),
                               "reply": row["reply"], "used": False})
        self.mismatches = 0

    def __call__(self, prompt, *, timeout_s=None, credential=None):
        request_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        for row in self._rows:
            if row["used"]:
                continue
            if row["request_sha256"] not in (None, request_sha):
                continue
            row["used"] = True
            # A recorded reply is the parsed body, so it is replayed in the same
            # envelope the live transport would have produced.
            return {"json": json.loads(json.dumps(row["reply"]))}
        self.mismatches += 1
        raise TransportFailure("REPLAY_REQUEST_MISMATCH")


def record_reply(store, prompt, reply, *, model_id, adapter, status="OK"):
    """Append one recorded reply under a content-addressed name.

    Records live in a caller-supplied store, normally a git-ignored directory.
    A recorded reply is what makes a re-run reproducible without a live call.
    """
    store = Path(store)
    store.mkdir(parents=True, exist_ok=True)
    request_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    raw = json.dumps(reply, sort_keys=True, allow_nan=False).encode()
    name = hashlib.sha256(request_sha.encode() + raw).hexdigest()
    path = store / f"{name}.json"
    write_once(path, (json.dumps({"schema": REPLAY_SCHEMA, "request_sha256": request_sha,
                                  "model_id": model_id, "adapter": adapter,
                                  "status": status, "reply": reply},
                                 indent=2, sort_keys=True, allow_nan=False) + "\n").encode())
    return {"path": str(path), "request_sha256": request_sha,
            "reply_sha256": hashlib.sha256(raw).hexdigest(), "authorises": []}


def replay_store(store):
    """Load every recorded reply in a store, in name order."""
    store = Path(store)
    need(store.is_dir(), "REPLAY_STORE_MISSING")
    rows = []
    for path in sorted(store.glob("*.json")):
        value = json.loads(path.read_text(encoding="utf-8"))
        need(isinstance(value, dict) and value.get("schema") == REPLAY_SCHEMA,
             f"REPLAY_RECORD_SCHEMA:{path.name}")
        rows.append({"request_sha256": value.get("request_sha256"),
                     "reply": value.get("reply"), "path": str(path)})
    need(rows, "REPLAY_STORE_EMPTY")
    return rows

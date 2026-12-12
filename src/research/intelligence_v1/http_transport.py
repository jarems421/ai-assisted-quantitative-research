"""One real HTTP transport for a live model, with an injected-opener test seam.

Two shapes are supported:

``HTTPTransport``
    The ``kind = "LIVE_VENDOR"`` transport that ``provider_registry_v2.ProviderSet``
    accepts. It sends the vendor request that ``provider_registry_v2.build_request``
    produced and returns the parsed vendor reply. ``ProviderSet`` keeps the routing,
    the spend ledger, the retry count and the call records; this module only moves
    bytes.

``PromptTransport``
    The callable form that ``provider_transport.AuthorisedProvider`` accepts:
    ``transport(prompt, *, timeout_s, credential)`` returns ``{"json": ...}``.
    It uses the same wire code and the same key rule, and is provided so a live
    adapter never needs a second HTTP implementation.

Rules this module keeps:

* HTTPS only, no proxy, no redirect following. A redirect is a failure, not a
  new destination.
* The key is read from a named environment variable at dispatch. It is never
  stored, logged, returned, recorded or put in an exception.
* The reply is bounded and parsed. It is never repaired.
* ``OPENAI_RESPONSES`` can be spoken as chat completions for a compatible
  gateway (``openai_mode="chat"``). The translation is explicit and lossless for
  text, usage and the served model. It is a wire adaptation, not a fallback.
"""
from __future__ import annotations

import ipaddress
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from . import IntelligenceError, need
from . import provider_registry_v2 as registry
from . import provider_transport as PT

MAX_REPLY_BYTES = 8 * 1024 * 1024
DEFAULT_ENDPOINTS = {
    "ANTHROPIC_MESSAGES": "https://api.anthropic.com/v1/messages",
    "OPENAI_RESPONSES": "https://api.openai.com/v1/responses",
    "OPENAI_CHAT": "https://api.openai.com/v1/chat/completions",
}
ALLOWED_HOSTS = {
    "ANTHROPIC_MESSAGES": {"api.anthropic.com"},
    "OPENAI_RESPONSES": {"api.openai.com"},
    "OPENAI_CHAT": {"api.openai.com"},
}
SUPPORTED = ("ANTHROPIC_MESSAGES", "OPENAI_RESPONSES")
WIRE = ("ANTHROPIC_MESSAGES", "OPENAI_RESPONSES", "OPENAI_CHAT")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401 - protocol hook
        return None


def endpoint(adapter, value=None, *, openai_mode="responses"):
    """Resolve one endpoint. A custom URL must be a public HTTPS address."""
    if adapter == "OPENAI_RESPONSES" and openai_mode == "chat":
        adapter = "OPENAI_CHAT"
    default = DEFAULT_ENDPOINTS.get(adapter)
    if not default:
        raise IntelligenceError(f"TRANSPORT_ADAPTER_UNSUPPORTED:{adapter}")
    text = (value or default).strip()
    parts = urlsplit(text)
    need(parts.scheme == "https", "TRANSPORT_HTTPS_REQUIRED")
    need(parts.hostname, "TRANSPORT_HOST_REQUIRED")
    need(parts.username is None and parts.password is None,
         "TRANSPORT_ENDPOINT_CREDENTIAL")
    need(not parts.fragment, "TRANSPORT_ENDPOINT_FRAGMENT")
    host = parts.hostname.lower()
    need(host not in {"localhost", "127.0.0.1", "::1"}, "TRANSPORT_HOST_PRIVATE")
    need(host in ALLOWED_HOSTS[adapter], f"TRANSPORT_ENDPOINT_HOST:{host}")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        need(not (address.is_private or address.is_loopback or address.is_link_local
                  or address.is_reserved), "TRANSPORT_HOST_PRIVATE")
    return text


def _credential_name(value, where="CREDENTIAL_ENV"):
    need(isinstance(value, str) and value.strip(), where)
    text = value.strip()
    need(text.upper() == text and text.isidentifier(), f"{where}_NAME")
    need("KEY" in text or "TOKEN" in text or "SECRET" in text or "API" in text,
         f"{where}_SUSPICIOUS")
    return text


def _headers(adapter, key):
    if adapter == "ANTHROPIC_MESSAGES":
        return {"x-api-key": key, "anthropic-version": "2023-06-01",
                "content-type": "application/json", "accept": "application/json"}
    if adapter in ("OPENAI_RESPONSES", "OPENAI_CHAT"):
        return {"authorization": f"Bearer {key}", "content-type": "application/json",
                "accept": "application/json"}
    raise IntelligenceError(f"TRANSPORT_ADAPTER_UNSUPPORTED:{adapter}")


def _post(open_url, url, payload, headers, timeout_s):
    """One POST, bounded, no redirect. Vendor errors are classified, never shown."""
    raw = json.dumps(payload, sort_keys=True, allow_nan=False).encode("utf-8")
    request = urllib.request.Request(url, data=raw, method="POST", headers=headers)
    try:
        with open_url(request, timeout=timeout_s) as response:
            body = response.read(MAX_REPLY_BYTES + 1)
    except urllib.error.HTTPError as error:
        code = {401: "AUTH", 403: "AUTH", 429: "RATE_LIMIT"}.get(
            error.code, "SERVER" if 500 <= error.code < 600 else "UNKNOWN")
        raise registry.ProviderFailure(code) from None
    except urllib.error.URLError as error:
        code = "TIMEOUT" if isinstance(error.reason, TimeoutError) else "TRANSPORT"
        raise registry.ProviderFailure(code) from None
    except TimeoutError:
        raise registry.ProviderFailure("TIMEOUT") from None
    need(len(body) <= MAX_REPLY_BYTES, "TRANSPORT_REPLY_TOO_LARGE")
    try:
        value = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise registry.ProviderFailure("INVALID_REPLY") from None
    need(isinstance(value, dict), "TRANSPORT_REPLY_OBJECT")
    return value


def _chat_request(request):
    """Translate one Responses request into a chat-completions request."""
    body = {"model": request["model"],
            "messages": [{"role": "user", "content": request["input"]}],
            "max_tokens": request.get("max_output_tokens")}
    fmt = ((request.get("text") or {}).get("format") or {})
    if fmt.get("type") == "json_schema":
        body["response_format"] = {"type": "json_schema", "json_schema": {
            "name": fmt.get("name") or "reply", "strict": bool(fmt.get("strict")),
            "schema": fmt.get("schema")}}
    elif fmt.get("type") == "json_object":
        body["response_format"] = {"type": "json_object"}
    effort = ((request.get("reasoning") or {}).get("effort")
              if isinstance(request.get("reasoning"), dict) else None)
    if effort:
        body["reasoning_effort"] = effort
    return body


def _chat_reply(raw):
    """Translate one chat-completions reply into the Responses shape.

    ``provider_registry_v2.parse_reply`` remains the only reply parser. This
    adapter changes the wire envelope only, so usage and served model survive.
    """
    choices = raw.get("choices")
    need(isinstance(choices, list) and choices and isinstance(choices[0], dict),
         "TRANSPORT_INVALID_REPLY")
    choice = choices[0]
    if choice.get("finish_reason") in {"content_filter", "safety"}:
        raise registry.ProviderFailure("REFUSAL")
    message = choice.get("message") or {}
    if message.get("refusal"):
        raise registry.ProviderFailure("REFUSAL")
    content = message.get("content")
    need(isinstance(content, str) and content.strip(), "TRANSPORT_INVALID_REPLY")
    usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
    detail = usage.get("completion_tokens_details") or {}
    return {"model": raw.get("model"),
            "output": [{"content": [{"type": "output_text", "text": content}]}],
            "usage": {"input_tokens": usage.get("prompt_tokens", 0),
                      "output_tokens": usage.get("completion_tokens", 0),
                      "output_tokens_details": {
                          "reasoning_tokens": detail.get("reasoning_tokens")}}}


class HTTPTransport:
    """The live vendor transport for ``ProviderSet``.

    ``credential_envs`` maps a vendor adapter to an environment variable name.
    ``open_url`` is injected for tests; the default is ``urllib.request.urlopen``.
    No key is read until ``send`` runs.
    """

    kind = "LIVE_VENDOR"
    fixture = False

    def __init__(self, credential_envs, *, endpoints=None, open_url=None,
                 record_dir=None, openai_mode="responses"):
        need(isinstance(credential_envs, dict) and credential_envs,
             "TRANSPORT_CREDENTIALS")
        self.credential_envs = {
            adapter: _credential_name(name, f"TRANSPORT_{adapter}")
            for adapter, name in credential_envs.items()}
        unknown = sorted(set(self.credential_envs) - set(SUPPORTED))
        need(not unknown, f"TRANSPORT_ADAPTER_UNSUPPORTED:{unknown}")
        need(openai_mode in ("responses", "chat"), "TRANSPORT_OPENAI_MODE")
        self.openai_mode = openai_mode
        supplied = dict(endpoints or {})
        self.endpoints = {}
        for adapter in self.credential_envs:
            self.endpoints[adapter] = endpoint(
                adapter, supplied.get(adapter), openai_mode=openai_mode)
        self.chat_endpoint = None
        if openai_mode == "chat":
            self.chat_endpoint = endpoint(
                "OPENAI_CHAT", supplied.get("OPENAI_CHAT")
                or supplied.get("OPENAI_RESPONSES"))
        self._open = open_url or urllib.request.build_opener(
            _NoRedirect, urllib.request.ProxyHandler({})).open
        self.record_dir = Path(record_dir) if record_dir else None

    def _key(self, adapter):
        name = self.credential_envs.get(adapter)
        need(name, f"TRANSPORT_CREDENTIAL_MISSING:{adapter}")
        value = os.environ.get(name)
        if not isinstance(value, str) or not value.strip():
            raise registry.ProviderFailure("AUTH")
        return value

    def send(self, request, *, adapter, model_id, timeout_s, shape=None):
        need(isinstance(request, dict), "TRANSPORT_REQUEST")
        need(adapter in SUPPORTED, f"TRANSPORT_ADAPTER_UNSUPPORTED:{adapter}")
        url = self.endpoints[adapter]
        payload = request
        wire = adapter
        if adapter == "OPENAI_RESPONSES" and self.openai_mode == "chat":
            payload = _chat_request(request)
            wire = "OPENAI_CHAT"
            url = self.chat_endpoint
        raw = _post(self._open, url, payload, _headers(wire, self._key(adapter)),
                    timeout_s)
        if wire == "OPENAI_CHAT":
            raw = _chat_reply(raw)
        if self.record_dir is not None:
            try:
                registry.record_reply(self.record_dir, adapter=adapter,
                                      request=request, model_id=model_id, reply=raw)
            except (OSError, ValueError, IntelligenceError):
                # A replay record is useful, not authorised evidence. A failed
                # write must not turn a paid reply into a failed call.
                pass
        return raw


class PromptTransport:
    """A callable for ``provider_transport.AuthorisedProvider``.

    ``transport(prompt, *, timeout_s, credential)`` returns ``{"json": ...}``.
    The credential object is the one ``provider_transport`` holds in memory; its
    text never enters a record. This path has no budget ledger of its own, so
    the caller must still use ``ProviderSet`` for generation.
    """

    kind = "INJECTED_HTTP"

    def __init__(self, adapter, model_id, *, endpoint_url=None, open_url=None):
        need(adapter in SUPPORTED, f"TRANSPORT_ADAPTER_UNSUPPORTED:{adapter}")
        need(isinstance(model_id, str) and model_id.strip(), "TRANSPORT_MODEL")
        self.adapter = adapter
        self.model_id = model_id
        self.endpoint = endpoint(adapter, endpoint_url)
        self._open = open_url or urllib.request.build_opener(
            _NoRedirect, urllib.request.ProxyHandler({})).open

    def __call__(self, prompt, *, timeout_s, credential):
        need(isinstance(prompt, str) and prompt.strip(), "TRANSPORT_PROMPT")
        key = None
        if credential is not None:
            key = credential.reveal() if hasattr(credential, "reveal") else str(credential)
        need(isinstance(key, str) and key.strip(), "TRANSPORT_CREDENTIAL")
        request = registry.build_request(
            {"model_id": self.model_id, "max_output_tokens": 4096,
             "reasoning": "medium", "response_json": True,
             "adapter": self.adapter}, prompt)
        raw = _post(self._open, self.endpoint, request,
                    _headers(self.adapter, key), timeout_s)
        try:
            parsed = registry.parse_reply(self.adapter, raw, self.model_id)
        except registry.ProviderFailure as failure:
            raise PT.TransportFailure(failure.code) from None
        except (IntelligenceError, ValueError) as error:
            raise PT.TransportFailure("PROVIDER_INVALID_REPLY") from error
        try:
            body = json.loads(parsed["text"])
        except json.JSONDecodeError as error:
            raise PT.TransportFailure("PROVIDER_REPLY_NOT_JSON") from error
        return {"json": body, "usage": parsed["usage"]}

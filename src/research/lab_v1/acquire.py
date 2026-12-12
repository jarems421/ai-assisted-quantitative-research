"""One bounded HTTPS acquisition of one declared data file.

This is the boundary between a catalogue entry and real bytes. It does not
interpret a file, build a panel or decide eligibility. It:

* refuses a stopped or excluded source, a host the entry does not declare, a
  non-HTTPS URL, a URL that embeds a credential, a redirect and a response over
  the declared byte ceiling;
* sends one GET, with a descriptive identity for an SEC route, and reads the
  body once;
* writes the exact bytes and a receipt that binds source, URL, status, content
  type, byte count and SHA-256;
* stores a credential only in an environment variable and never in the URL, the
  receipt, an exception or a log.

A receipt proves what this process received. It does not prove that the bytes are
correct, licensed for reuse or point-in-time. Those are separate verdicts.

No test and no demo in this module contacts a host: the transport is injectable.
"""
from __future__ import annotations

import hashlib
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from src.research.artifact_v1 import write_once

from . import LabError, need
from . import sources as S

SCHEMA = "DATA_ACQUISITION_RECEIPT_V001"
USER_AGENT_BASE = "ResearchOS-DataAcquisition/1"
IDENTITY_ENV = "RESEARCH_OS_CONTACT"
MAX_BYTES = 64 * 1024 * 1024
REDACTED = "REDACTED"
SEC_HOSTS = {"data.sec.gov", "www.sec.gov"}
_SECRET_QUERY = {"apikey", "api_key", "token", "access_token", "key"}


class _NoRedirect(HTTPRedirectHandler):
    """A redirect is refused and recorded; it is never followed."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _parse_time(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as error:
        raise LabError("ACQUISITION_TIME") from error


def _redact(url):
    """Replace a secret query value with REDACTED for every stored field."""
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    clean = [(name, REDACTED if name.lower() in _SECRET_QUERY else value)
             for name, value in pairs]
    return urlunsplit((parts.scheme, parts.netloc, parts.path,
                       urlencode(clean), parts.fragment))


def _check(source_id, url):
    entry = S.require(source_id)
    need(isinstance(url, str) and url.strip(), "ACQUISITION_URL")
    parts = urlsplit(url)
    need(parts.scheme == "https", "ACQUISITION_HTTPS_ONLY")
    need(not parts.username and not parts.password, "ACQUISITION_URL_CREDENTIAL")
    need(parts.hostname in entry["hosts"], f"ACQUISITION_HOST_REFUSED:{parts.hostname}")
    need(parts.port in (None, 443), "ACQUISITION_PORT_REFUSED")
    need(not parts.fragment, "ACQUISITION_FRAGMENT")
    need(parts.path not in ("", "/"), "ACQUISITION_PATH")
    return entry


def _request_url(url, secret):
    """Add a secret query parameter for dispatch only.

    The stored URL never contains the value. Sources that accept a header
    credential use ``credential_header`` instead.
    """
    if secret is None:
        return url
    name, value = secret
    parts = urlsplit(url)
    pairs = [(key, item) for key, item in parse_qsl(parts.query, keep_blank_values=True)
             if key.lower() != name.lower()]
    pairs.append((name, value))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(pairs), ""))


def _identity(entry):
    """A descriptive identity. SEC requires an operator contact."""
    contact = (os.environ.get(IDENTITY_ENV) or "").strip()
    if any(host in SEC_HOSTS for host in entry["hosts"]):
        need(contact, f"UA_CONTACT: set {IDENTITY_ENV} before an SEC request")
        need("\n" not in contact and "\r" not in contact, "UA_CONTACT: line break")
        return f"{USER_AGENT_BASE} (+{contact})"
    return USER_AGENT_BASE


def plan(source_id, url, *, method="GET", max_bytes=MAX_BYTES, timeout_s=120):
    """Describe exactly what a fetch would send. Performs no network call."""
    entry = _check(source_id, url)
    need(method == "GET", "ACQUISITION_METHOD")
    need(type(max_bytes) is int and 0 < max_bytes <= MAX_BYTES, "ACQUISITION_MAX_BYTES")
    need(type(timeout_s) in (int, float) and 1 <= timeout_s <= 600, "ACQUISITION_TIMEOUT")
    stored = _redact(url)
    return {"schema": "DATA_ACQUISITION_PLAN_V001", "source_id": source_id,
            "url": stored, "host": urlsplit(url).hostname, "method": "GET",
            "headers": {"User-Agent": _identity(entry), "Accept-Encoding": "identity"},
            "limits": {"max_bytes": max_bytes, "timeout_s": float(timeout_s),
                       "attempts": 1, "redirects": "REFUSED", "proxy": "NONE"},
            "licence": entry["licence"], "terms_url": entry["terms_url"],
            "capabilities": list(entry["capabilities"]), "authorises": []}


class _Body:
    """A minimal response object so a test can inject a transport."""

    def __init__(self, status, headers, body):
        self.status = status
        self.headers = dict(headers)
        self._body = body
        self._offset = 0

    def read(self, size=-1):
        if size is None or size < 0:
            chunk = self._body[self._offset:]
        else:
            chunk = self._body[self._offset:self._offset + size]
        self._offset += len(chunk)
        return chunk

    def getheader(self, name, default=None):
        for key, value in self.headers.items():
            if str(key).lower() == str(name).lower():
                return value
        return default

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def default_opener():
    return build_opener(_NoRedirect(), ProxyHandler({}))


def fetch(source_id, url, out_dir, *, opener=None, timeout_s=120, max_bytes=MAX_BYTES,
          credential_env=None, credential_header=None, secret_query=None,
          clock=_now):
    """Fetch one URL into ``out_dir`` and write a create-once receipt.

    ``opener`` is ``callable(request, timeout)`` returning a response with
    ``status``, ``headers`` and ``read(n)``. The default opener performs one
    HTTPS GET through ``urllib`` and refuses every redirect.
    """
    entry = _check(source_id, url)
    need(type(max_bytes) is int and 0 < max_bytes <= MAX_BYTES, "ACQUISITION_MAX_BYTES")
    need(type(timeout_s) in (int, float) and 1 <= timeout_s <= 600, "ACQUISITION_TIMEOUT")
    need(credential_env is None or (isinstance(credential_env, str)
                                    and credential_env.isidentifier()
                                    and credential_env.upper() == credential_env),
         "ACQUISITION_CREDENTIAL_VARIABLE")
    need(credential_header is None or (isinstance(credential_header, str)
                                       and credential_header.strip()),
         "ACQUISITION_CREDENTIAL_HEADER")
    need(secret_query is None or (isinstance(secret_query, str) and secret_query),
         "ACQUISITION_SECRET_QUERY")
    need(not (credential_header and secret_query), "ACQUISITION_ONE_CREDENTIAL")
    token = None
    if credential_env:
        token = (os.environ.get(credential_env) or "").strip()
        need(token, f"CREDENTIAL_MISSING:{credential_env}")
    if secret_query:
        token = (os.environ.get(credential_env or "") or "").strip()
        need(token, "ACQUISITION_SECRET_SOURCE")
    headers = {"User-Agent": _identity(entry), "Accept": "*/*",
               "Accept-Encoding": "identity", "Connection": "close"}
    if credential_env and credential_header:
        headers[credential_header] = token
    dispatch_url = (_request_url(url, (secret_query, token))
                    if secret_query and token else url)
    request = Request(dispatch_url, headers=headers, method="GET")
    out_dir = Path(out_dir)
    started = time.monotonic()
    transport = opener or (lambda req, timeout: default_opener().open(req, timeout=timeout))
    status, reason, content_type, body, failure = None, None, None, b"", None
    try:
        response = transport(request, timeout_s)
        status = int(getattr(response, "status", 200))
        reason = getattr(response, "reason", None)
        content_type = (response.getheader("Content-Type") if hasattr(response, "getheader")
                        else None)
        if status != 200:
            failure = f"HTTP_{status}"
        else:
            chunks, size = [], 0
            while True:
                try:
                    part = response.read(64 * 1024)
                except Exception as error:  # a truncated body is a refusal, not a partial panel
                    failure = "BODY_READ_FAILED"
                    reason = type(error).__name__
                    body = b""
                    break
                if not part:
                    break
                size += len(part)
                if size > max_bytes:
                    failure = "SIZE_STOP"
                    body = b""
                    break
                chunks.append(part)
            body = b"".join(chunks)
            if failure is None and not body:
                failure = "EMPTY_BODY"
                reason = "a 200 response contained no bytes"
    except HTTPError as error:
        status, reason = int(error.code), str(error.reason)[:200]
        failure = f"HTTP_{status}"
    except (URLError, TimeoutError, OSError) as error:
        failure = "TRANSPORT_FAILED"
        reason = type(error).__name__
    elapsed = round(time.monotonic() - started, 3)
    retrieved_at = clock()
    _parse_time(retrieved_at)
    digest = hashlib.sha256(body).hexdigest() if body else None
    out_dir.mkdir(parents=True, exist_ok=True)
    body_path = None
    if body and failure is None:
        target = out_dir / "body.bin"
        write_once(target, body)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise LabError("ACQUISITION_BODY_CHANGED")
        body_path = target.name
    receipt = {
        "schema": SCHEMA, "source_id": source_id, "url": _redact(url),
        "host": urlsplit(url).hostname, "status": status,
        "outcome": "RECEIVED" if failure is None else failure,
        "reason": reason, "content_type": content_type,
        "bytes": len(body) if body else 0, "sha256": digest,
        "retrieved_at": retrieved_at, "elapsed_s": elapsed,
        "identity_declared": bool(os.environ.get(IDENTITY_ENV)),
        "credential_env": credential_env or secret_query and "SECRET_QUERY" or None,
        "credential_sent": bool(token),
        "limits": {"max_bytes": max_bytes, "timeout_s": float(timeout_s),
                   "attempts": 1, "redirects": "REFUSED", "proxy": "NONE"},
        "licence": entry["licence"], "terms_url": entry["terms_url"],
        "evidence": entry["evidence"], "capabilities": list(entry["capabilities"]),
        "limitations": list(entry["limitations"]),
        "body": body_path, "authorises": [],
    }
    # The secret value is proven absent from every stored field.
    serialised = repr(receipt)
    need(not token or token not in serialised, "ACQUISITION_CREDENTIAL_LEAK")
    path = out_dir / "receipt.json"
    write_once(path, (__import__("json").dumps(receipt, indent=2, sort_keys=True) + "\n").encode())
    if failure is not None:
        raise LabError(f"ACQUISITION_{failure}")
    return receipt, path


def verify(receipt_path):
    """Re-check the stored bytes against the receipt. Read-only."""
    receipt_path = Path(receipt_path)
    from src.research.artifact_v1 import read_json
    receipt = read_json(receipt_path)
    need(isinstance(receipt, dict) and receipt.get("schema") == SCHEMA,
         "ACQUISITION_RECEIPT_SCHEMA")
    S.require(receipt.get("source_id"))
    need(receipt.get("outcome") == "RECEIVED", "ACQUISITION_NOT_RECEIVED")
    need(isinstance(receipt.get("url"), str), "ACQUISITION_URL")
    _check(receipt["source_id"], receipt["url"])
    need(receipt.get("host") == urlsplit(receipt["url"]).hostname,
         "ACQUISITION_HOST_MISMATCH")
    name = str(receipt.get("body") or "")
    need(name and Path(name).name == name, "ACQUISITION_BODY_PATH")
    body = receipt_path.parent / name
    need(body.is_file(), "ACQUISITION_BODY_MISSING")
    raw = body.read_bytes()
    need(len(raw) == receipt.get("bytes"), "ACQUISITION_BYTES_MISMATCH")
    need(hashlib.sha256(raw).hexdigest() == receipt.get("sha256"),
         "ACQUISITION_HASH_MISMATCH")
    return {"status": "VERIFIED", "source_id": receipt["source_id"],
            "url": receipt["url"], "sha256": receipt["sha256"],
            "bytes": receipt["bytes"], "retrieved_at": receipt["retrieved_at"],
            "path": str(body.resolve()), "authorises": []}


# ---------------------------------------------------------------------------
# Exact URL builders. A caller can see the route before it spends a request.
# ---------------------------------------------------------------------------
def sec_cik(value):
    digits = "".join(character for character in str(value) if character.isdigit())
    need(digits and len(digits) <= 10, "SEC_CIK")
    return digits.zfill(10)


def sec_submissions_url(cik):
    return f"https://data.sec.gov/submissions/CIK{sec_cik(cik)}.json"


def sec_companyconcept_url(cik, taxonomy, tag):
    need(isinstance(taxonomy, str) and taxonomy.strip(), "SEC_TAXONOMY")
    need(isinstance(tag, str) and tag.strip(), "SEC_TAG")
    return (f"https://data.sec.gov/api/xbrl/companyconcept/CIK{sec_cik(cik)}/"
            f"{taxonomy.strip()}/{tag.strip()}.json")


def sec_financial_statement_url(year, quarter):
    need(type(year) is int and 2009 <= year <= 2100, "SEC_FSDS_YEAR")
    need(type(quarter) is int and 1 <= quarter <= 4, "SEC_FSDS_QUARTER")
    return (f"https://www.sec.gov/files/dera/data/financial-statement-data-sets/"
            f"{year}q{quarter}.zip")


def alpha_vantage_url(symbol):
    need(isinstance(symbol, str) and symbol.strip(), "ALPHA_SYMBOL")
    return ("https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED"
            f"&symbol={symbol.strip().upper()}&outputsize=full&apikey=" + REDACTED)


def fred_series_url(series_id):
    need(isinstance(series_id, str) and series_id.strip(), "FRED_SERIES")
    return ("https://api.stlouisfed.org/fred/series/observations?"
            f"series_id={series_id.strip()}&api_key=" + REDACTED)


def describe(receipt):
    """A short, safe view for an operator or a workstation screen."""
    need(isinstance(receipt, dict), "ACQUISITION_RECEIPT")
    return {"source_id": receipt.get("source_id"), "outcome": receipt.get("outcome"),
            "bytes": receipt.get("bytes"), "sha256": receipt.get("sha256"),
            "retrieved_at": receipt.get("retrieved_at"),
            "url": receipt.get("url"), "authorises": []}

"""Cross-process provider spend accounting.

One append-only JSONL ledger holds every reservation, every attempt and every
settlement.  A reservation is written before dispatch and is never released, so
a lost usage figure, a retry or a crashed process cannot make the spend look
smaller.  Each row is hash-chained to the row before it; a changed row is
refused rather than re-interpreted.

The ledger is not a budget authority by itself.  It reports what is committed;
the caller applies its declared ceilings in :meth:`reserve_batch`, under one
file lock, so two processes cannot both pass the same check.

No network call, credential or provider is touched here.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.research.spec import digest

from . import IntelligenceError, need

SCHEMA = "PROVIDER_SPEND_LEDGER_V001"
ROW_SCHEMA = "PROVIDER_SPEND_ROW_V001"
KINDS = ("RESERVATION", "ATTEMPT", "SETTLEMENT")
MICRO = Decimal("0.000001")


def usd(value, *, name="USD"):
    """A finite, non-negative money amount, quantised up to one micro-USD.

    ``inf``, ``nan``, a negative value and a malformed string are refused.  A
    float is accepted only through its decimal text, never through binary
    arithmetic.
    """
    need(not isinstance(value, bool), f"{name}_BOOL")
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as error:
        raise IntelligenceError(f"{name}_INVALID") from error
    need(amount.is_finite(), f"{name}_NONFINITE")
    need(amount >= 0, f"{name}_NEGATIVE")
    return amount.quantize(MICRO, rounding="ROUND_CEILING")


class _FileLock:
    """One blocking exclusive lock over a byte range of a lock file."""

    def __init__(self, path, timeout_s):
        self.path = Path(path)
        self.timeout_s = float(timeout_s)
        self._handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = open(self.path, "a+b")
        if self._handle.tell() == 0:
            self._handle.write(b"\0")
            self._handle.flush()
        deadline = time.monotonic() + self.timeout_s
        while True:
            try:
                self._acquire()
                return self
            except OSError as error:
                if time.monotonic() >= deadline:
                    self._handle.close()
                    self._handle = None
                    raise IntelligenceError("SPEND_LEDGER_LOCK_TIMEOUT") from error
                time.sleep(0.005)

    def _acquire(self):
        self._handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(self._handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(self._handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def __exit__(self, *exc):
        if self._handle is None:
            return
        self._handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self._handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        finally:
            self._handle.close()
            self._handle = None


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _totals(rows):
    reserved = Decimal("0")
    spent = Decimal("0")
    attempts = 0
    authorised = 0
    reserved_tokens = 0
    committed = 0
    reported = 0
    failed = 0
    reasoning = 0
    for row in rows:
        kind = row["kind"]
        if kind == "RESERVATION":
            reserved += Decimal(row["reserved_usd"])
            authorised += int(row["attempts_authorised"])
            reserved_tokens += ((int(row["input_tokens_estimate"])
                                 + int(row["max_output_tokens"]))
                                * int(row["attempts_authorised"]))
        elif kind == "ATTEMPT":
            attempts += 1
            committed += int(row["input_tokens_estimate"]) + int(row["max_output_tokens"])
        elif kind == "SETTLEMENT":
            spent += Decimal(row["actual_usd"])
            if row["usage_state"] == "REPORTED":
                reported += 1
                reasoning += int(row.get("reasoning_tokens") or 0)
            if row["status"] != "OK":
                failed += 1
    return {
        "schema": SCHEMA, "reservations": sum(1 for row in rows if row["kind"] == "RESERVATION"),
        "attempts": attempts, "authorised_attempts": authorised,
        "settlements": sum(1 for row in rows if row["kind"] == "SETTLEMENT"),
        "reserved_usd": f"{reserved.quantize(MICRO)}", "spent_usd": f"{spent.quantize(MICRO)}",
        "committed_tokens": committed, "reserved_tokens": reserved_tokens,
        "reported_usage_rows": reported,
        "failed_attempts": failed, "reasoning_tokens_reported": reasoning,
        "actual_usage": "REPORTED_OR_RESERVED_NEVER_RELEASED", "authorises": [],
    }


class SpendLedger:
    """One programme's cross-process spend record."""

    def __init__(self, path, *, programme_id, lock_timeout_s=10.0):
        self.path = Path(path)
        need(isinstance(programme_id, str) and programme_id.strip(),
             "SPEND_PROGRAMME_ID")
        need(not self.path.is_symlink(), "SPEND_LEDGER_LINK")
        self.programme_id = programme_id.strip()
        self.lock_timeout_s = float(lock_timeout_s)
        self._lock_path = Path(str(self.path) + ".lock")
        self._thread = threading.RLock()

    # -- reading ---------------------------------------------------------
    def _read(self):
        if not self.path.exists():
            return []
        rows = []
        previous = None
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line, parse_constant=lambda _: (_ for _ in ()).throw(
                    IntelligenceError("SPEND_ROW_NONFINITE")))
            except json.JSONDecodeError as error:
                raise IntelligenceError(f"SPEND_ROW_JSON:{number}") from error
            need(isinstance(row, dict) and row.get("schema") == ROW_SCHEMA,
                 f"SPEND_ROW_SCHEMA:{number}")
            body = {key: value for key, value in row.items() if key != "row_sha256"}
            need(digest(body) == row.get("row_sha256"), f"SPEND_ROW_CHANGED:{number}")
            need(row.get("prev_sha256") == previous, f"SPEND_CHAIN:{number}")
            need(row.get("seq") == number, f"SPEND_SEQUENCE:{number}")
            previous = row["row_sha256"]
            rows.append(row)
        return rows

    def _append(self, body):
        rows = self._read()
        row = {"schema": ROW_SCHEMA, "seq": len(rows) + 1, "at_utc": _now(),
               "prev_sha256": rows[-1]["row_sha256"] if rows else None, **body}
        row["row_sha256"] = digest(row)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return row

    # -- writing ---------------------------------------------------------
    def reserve_batch(self, *, role, adapter, model_id, request_sha256, call_id,
                      reserved_usd, attempts_authorised, input_tokens_estimate,
                      max_output_tokens, ceiling, scopes=()):
        """Reserve the whole worst case for one request, before dispatch.

        ``ceiling`` is ``{"max_calls", "max_tokens", "max_usd"}``.  All three
        checks and the append happen under one lock, so overlapping processes
        cannot both pass.  The reservation is never released.
        """
        amount = usd(reserved_usd, name="SPEND_RESERVATION")
        need(amount > 0, "SPEND_RESERVATION")
        need(isinstance(call_id, str) and call_id, "SPEND_CALL_ID")
        need(isinstance(request_sha256, str) and len(request_sha256) == 64,
             "SPEND_REQUEST_HASH")
        need(type(attempts_authorised) is int and 1 <= attempts_authorised <= 10,
             "SPEND_ATTEMPTS")
        need(type(input_tokens_estimate) is int and input_tokens_estimate >= 0,
             "SPEND_INPUT_TOKENS")
        need(type(max_output_tokens) is int and max_output_tokens >= 1,
             "SPEND_OUTPUT_TOKENS")
        need(isinstance(ceiling, dict), "SPEND_CEILING")
        max_calls = ceiling.get("max_calls")
        max_tokens = ceiling.get("max_tokens")
        max_usd = usd(ceiling.get("max_usd"), name="SPEND_MAX_USD")
        need(type(max_calls) is int and max_calls >= 0, "SPEND_MAX_CALLS")
        need(type(max_tokens) is int and max_tokens >= 0, "SPEND_MAX_TOKENS")
        reservation_tokens = ((input_tokens_estimate + max_output_tokens)
                              * attempts_authorised)
        with self._thread, _FileLock(self._lock_path, self.lock_timeout_s):
            rows = self._read()
            totals = _totals(rows)
            # The call and token ceilings count authorised attempts, not only
            # the attempt rows already written.  Otherwise concurrent callers
            # could all pass the check before any of them dispatches.
            need(totals["authorised_attempts"] + attempts_authorised <= max_calls,
                 f"SPEND_CALL_CEILING:"
                 f"{totals['authorised_attempts']}+{attempts_authorised}>{max_calls}")
            need(totals["reserved_tokens"] + reservation_tokens <= max_tokens,
                 f"SPEND_TOKEN_CEILING:"
                 f"{totals['reserved_tokens'] + reservation_tokens}>{max_tokens}")
            need(Decimal(totals["reserved_usd"]) + amount <= max_usd,
                 f"SPEND_USD_CEILING:"
                 f"{Decimal(totals['reserved_usd']) + amount}>{max_usd}")
            # A role or provider may have a tighter ceiling than the programme.
            for scope in scopes or ():
                field, value = scope["field"], scope["value"]
                need(field in ("role", "adapter"), "SPEND_SCOPE_FIELD")
                part = scope["ceiling"]
                scoped = _totals([row for row in rows if row["kind"] == "RESERVATION"
                                  and row.get(field) == value])
                part_usd = usd(part["max_usd"], name="SPEND_SCOPE_MAX_USD")
                need(scoped["authorised_attempts"] + attempts_authorised
                     <= part["max_calls"],
                     f"SPEND_SCOPE_CALL_CEILING:{field}={value}:"
                     f"{scoped['authorised_attempts']}+{attempts_authorised}"
                     f">{part['max_calls']}")
                need(scoped["reserved_tokens"] + reservation_tokens
                     <= part["max_tokens"],
                     f"SPEND_SCOPE_TOKEN_CEILING:{field}={value}")
                need(Decimal(scoped["reserved_usd"]) + amount <= part_usd,
                     f"SPEND_SCOPE_USD_CEILING:{field}={value}")
            row = self._append({
                "programme_id": self.programme_id, "kind": "RESERVATION",
                "call_id": call_id, "role": role, "adapter": adapter,
                "model_id": model_id, "request_sha256": request_sha256,
                "reserved_usd": f"{amount}", "attempts_authorised": attempts_authorised,
                "input_tokens_estimate": input_tokens_estimate,
                "max_output_tokens": max_output_tokens, "authorises": []})
            return {"row": row, "totals": _totals(self._read())}

    def attempt(self, *, call_id, attempt):
        """Record one dispatch against an existing reservation."""
        need(isinstance(call_id, str) and call_id, "SPEND_CALL_ID")
        need(type(attempt) is int and attempt >= 1, "SPEND_ATTEMPT")
        with self._thread, _FileLock(self._lock_path, self.lock_timeout_s):
            rows = self._read()
            reservation = [row for row in rows
                           if row["kind"] == "RESERVATION" and row["call_id"] == call_id]
            need(len(reservation) == 1, "SPEND_RESERVATION_MISSING")
            authorised = reservation[0]["attempts_authorised"]
            used = [row for row in rows
                    if row["kind"] == "ATTEMPT" and row["call_id"] == call_id]
            need(attempt == len(used) + 1, "SPEND_ATTEMPT_ORDER")
            need(len(used) < authorised, "SPEND_ATTEMPT_CEILING")
            return self._append({
                "programme_id": self.programme_id, "kind": "ATTEMPT",
                "call_id": call_id, "attempt": attempt,
                "role": reservation[0]["role"], "adapter": reservation[0]["adapter"],
                "model_id": reservation[0]["model_id"],
                "request_sha256": reservation[0]["request_sha256"],
                "input_tokens_estimate": reservation[0]["input_tokens_estimate"],
                "max_output_tokens": reservation[0]["max_output_tokens"],
                "reserved_usd": "0.000000", "authorises": []})

    def settle(self, *, call_id, attempt, status, code, usage_state,
               input_tokens, output_tokens, reasoning_tokens, actual_usd):
        """Close one attempt.  It never changes the reservation."""
        need(status in ("OK", "FAILED"), "SPEND_SETTLE_STATUS")
        need(usage_state in ("REPORTED", "UNKNOWN"), "SPEND_SETTLE_USAGE")
        need(type(input_tokens) is int and input_tokens >= 0, "SPEND_SETTLE_INPUT")
        need(type(output_tokens) is int and output_tokens >= 0, "SPEND_SETTLE_OUTPUT")
        need(reasoning_tokens is None
             or (type(reasoning_tokens) is int and reasoning_tokens >= 0),
             "SPEND_SETTLE_REASONING")
        with self._thread, _FileLock(self._lock_path, self.lock_timeout_s):
            rows = self._read()
            matches = [row for row in rows if row["kind"] == "ATTEMPT"
                       and row["call_id"] == call_id and row["attempt"] == attempt]
            need(len(matches) == 1, "SPEND_ATTEMPT_MISSING")
            already = [row for row in rows if row["kind"] == "SETTLEMENT"
                       and row["call_id"] == call_id and row["attempt"] == attempt]
            need(not already, "SPEND_SETTLEMENT_REPEATED")
            reservation = [row for row in rows if row["kind"] == "RESERVATION"
                           and row["call_id"] == call_id]
            need(len(reservation) == 1, "SPEND_RESERVATION_MISSING")
            actual = usd(actual_usd, name="SPEND_ACTUAL")
            settled = sum((Decimal(row["actual_usd"]) for row in rows
                           if row["kind"] == "SETTLEMENT" and row["call_id"] == call_id),
                          Decimal("0"))
            reserved_total = Decimal(reservation[0]["reserved_usd"])
            need(settled + actual <= reserved_total,
                 f"SPEND_SETTLE_EXCEEDS_RESERVATION:"
                 f"{settled + actual}>{reserved_total}")
            need(output_tokens <= int(reservation[0]["max_output_tokens"]),
                 f"SPEND_SETTLE_OUTPUT_EXCEEDS:"
                 f"{output_tokens}>{reservation[0]['max_output_tokens']}")
            return self._append({
                "programme_id": self.programme_id, "kind": "SETTLEMENT",
                "call_id": call_id, "attempt": attempt, "status": status,
                "code": code, "usage_state": usage_state,
                "input_tokens": input_tokens, "output_tokens": output_tokens,
                "reasoning_tokens": reasoning_tokens,
                "actual_usd": f"{actual}", "authorises": []})

    # -- reporting -------------------------------------------------------
    def totals(self):
        with self._thread, _FileLock(self._lock_path, self.lock_timeout_s):
            return _totals(self._read())

    def rows(self):
        with self._thread, _FileLock(self._lock_path, self.lock_timeout_s):
            return self._read()

    def verify(self):
        """Re-read and re-chain the whole file.  A changed row is refused."""
        with self._thread, _FileLock(self._lock_path, self.lock_timeout_s):
            rows = self._read()
        return {"schema": SCHEMA, "programme_id": self.programme_id,
                "rows": len(rows), "head_sha256": rows[-1]["row_sha256"] if rows else None,
                "totals": _totals(rows), "authorises": []}

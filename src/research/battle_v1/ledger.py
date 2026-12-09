"""Hash-chained forward ledger with no rewrite path."""
from __future__ import annotations

import json
import math
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.spec import canonical, digest
from . import BANNER, FORECAST_SCHEMA, VERSION

ID = re.compile(r"BTL-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HEX = re.compile(r"[0-9a-f]{64}")


class BattleError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise BattleError(message)


def _text(value, where):
    need(isinstance(value, str) and value.strip() and len(value) <= 2000, f"{where}: text required")
    return value.strip()


def _number(value, where):
    need(type(value) in (int, float) and not isinstance(value, bool) and math.isfinite(float(value)), f"{where}: finite number")
    return float(value)


def _date(value, where):
    need(isinstance(value, str), f"{where}: ISO date required")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise BattleError(f"{where}: ISO date required") from error


def _moment(value, where):
    need(isinstance(value, str), f"{where}: ISO timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise BattleError(f"{where}: ISO timestamp required") from error
    need(parsed.tzinfo is not None, f"{where}: timezone required")
    return parsed


def _loads(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, "JSON_DUPLICATE_KEY")
            out[k] = v
        return out
    try:
        return json.loads(raw, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(BattleError("JSON_NONFINITE")))
    except json.JSONDecodeError as error:
        raise BattleError("JSON_INVALID") from error


def _path(value):
    p = Path(value).absolute()
    for part in (p, *p.parents):
        need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()), "LINK_REFUSED")
    return p


def validate_forecast(value):
    need(isinstance(value, dict), "FORECAST_OBJECT")
    need(set(value) == {"schema", "forecast_id", "fixture", "subject", "frozen_at_utc", "as_of", "horizon_end", "forecast", "source_sha256", "notes", "authorises"}, "FORECAST_FIELDS")
    need(value["schema"] == FORECAST_SCHEMA, "FORECAST_SCHEMA")
    need(value["fixture"] in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "FIXTURE")
    need(isinstance(value["forecast_id"], str) and ID.fullmatch(value["forecast_id"]), "FORECAST_ID")
    _text(value["subject"], "SUBJECT")
    frozen = _moment(value["frozen_at_utc"], "FROZEN_AT")
    as_of = _date(value["as_of"], "AS_OF")
    horizon = _date(value["horizon_end"], "HORIZON_END")
    need(frozen.date() <= as_of, "FROZEN_AFTER_AS_OF")
    if value["fixture"] == "LIVE":
        need(frozen.date() == as_of, "LIVE_FORECAST_MUST_BE_FROZEN_ON_AS_OF")
        now = datetime.now(timezone.utc)
        need(abs((now - frozen).total_seconds()) <= 2 * 86400, "LIVE_FORECAST_NOT_CURRENT")
    need(as_of <= horizon, "HORIZON_BEFORE_AS_OF")
    _number(value["forecast"], "FORECAST")
    need(isinstance(value["source_sha256"], str) and HEX.fullmatch(value["source_sha256"]), "SOURCE_HASH")
    need(value["notes"] is None or isinstance(value["notes"], str) and len(value["notes"]) <= 4000, "NOTES")
    need(value["authorises"] == [], "AUTHORISES")
    return value


class Ledger:
    def __init__(self, path):
        self.path = _path(path)
        self.lock = self.path.with_suffix(self.path.suffix + ".lock")

    def load(self):
        if not self.path.exists():
            return []
        raw = self.path.read_bytes()
        if not raw:
            return []
        need(raw.endswith(b"\n"), "INCOMPLETE_LEDGER")
        rows, previous = [], "0" * 64
        for seq, line in enumerate(raw.splitlines()):
            e = _loads(line)
            need(set(e) == {"schema", "version", "banner", "seq", "at", "previous", "record", "hash"}, "ENTRY_ENVELOPE")
            need(e["schema"] == VERSION and e["banner"] == BANNER and e["seq"] == seq and e["previous"] == previous, "ENTRY_CHAIN")
            need(digest({k: v for k, v in e.items() if k != "hash"}) == e["hash"], "ENTRY_TAMPERED")
            previous = e["hash"]
            rows.append(e)
        return rows

    def append(self, record):
        rows = self.load()
        core = {"schema": VERSION, "version": VERSION, "banner": BANNER, "seq": len(rows),
                "at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                "previous": rows[-1]["hash"] if rows else "0" * 64, "record": record}
        value = {**core, "hash": digest(core)}
        try:
            fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as error:
            raise BattleError("LEDGER_LOCKED: inspect the interrupted writer; never remove the lock blindly") from error
        try:
            with self.path.open("ab") as handle:
                handle.write(canonical(value) + b"\n")
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
            self.lock.unlink()
        return value

    def freeze(self, value):
        validate_forecast(value)
        rows = self.load()
        need(not any(e["record"].get("kind") == "FORECAST" and e["record"]["forecast"]["forecast_id"] == value["forecast_id"] for e in rows),
             "FORECAST_ID_EXISTS")
        return self.append({"kind": "FORECAST", "forecast": value})

    def observe(self, forecast_id, realized, observed_at_utc, source_sha256):
        need(isinstance(forecast_id, str) and ID.fullmatch(forecast_id), "FORECAST_ID")
        realized = _number(realized, "REALIZED")
        observed = _moment(observed_at_utc, "OBSERVED_AT")
        need(isinstance(source_sha256, str) and HEX.fullmatch(source_sha256), "SOURCE_HASH")
        rows = self.load()
        forecasts = [e for e in rows if e["record"].get("kind") == "FORECAST" and e["record"]["forecast"]["forecast_id"] == forecast_id]
        need(forecasts, "UNKNOWN_FORECAST")
        if any(e["record"].get("kind") == "OBSERVATION" and e["record"]["forecast_id"] == forecast_id for e in rows):
            raise BattleError("FORECAST_ALREADY_OBSERVED")
        forecast = forecasts[0]["record"]["forecast"]
        need(observed.date() > _date(forecast["horizon_end"], "HORIZON_END"), "HORIZON_NOT_ELAPSED")
        return self.append({"kind": "OBSERVATION", "forecast_id": forecast_id, "realized": realized,
                            "observed_at_utc": observed_at_utc, "source_sha256": source_sha256})

    def status(self):
        rows = self.load()
        frozen = [e["record"]["forecast"] for e in rows if e["record"].get("kind") == "FORECAST"]
        observations = {e["record"]["forecast_id"]: e["record"] for e in rows if e["record"].get("kind") == "OBSERVATION"}
        pairs = [{"forecast_id": f["forecast_id"], "forecast": f["forecast"], "realized": observations[f["forecast_id"]]["realized"],
                  "error": observations[f["forecast_id"]]["realized"] - f["forecast"]}
                 for f in frozen if f["forecast_id"] in observations]
        if pairs:
            errors = [p["error"] for p in pairs]
            metrics = {"count": len(pairs), "bias": sum(errors) / len(errors),
                       "mae": sum(abs(e) for e in errors) / len(errors),
                       "rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
                       "hit_rate": sum(1 for p in pairs if (p["forecast"] >= 0) == (p["realized"] >= 0)) / len(pairs)}
        else:
            metrics = {"count": 0, "bias": None, "mae": None, "rmse": None, "hit_rate": None}
        return {"schema": VERSION + "_STATUS", "banner": BANNER, "forecasts": len(frozen),
                "observations": len(observations), "pending": len(frozen) - len(observations),
                "metrics": metrics, "authorises": []}

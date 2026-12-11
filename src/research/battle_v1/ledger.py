"""Hash-chained forward ledger with no rewrite path.

The envelope is stable. Records are typed and versioned, so a V001 ledger
replays unchanged and a V002 forecast is refused by a V001-shaped reader rather
than misread. One writer at a time; a crash lock is never removed here.
"""
from __future__ import annotations

import json
import math
import os
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.spec import canonical, digest
from . import BANNER, FORECAST_SCHEMA, FORECAST_SCHEMA_V2, MONITORING_SCHEMA, VERSION
from . import contract as C
from .contract import BattleError, need

ID = re.compile(r"BTL-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HEX = re.compile(r"[0-9a-f]{64}")


def _text(value, where):
    need(isinstance(value, str) and value.strip() and len(value) <= 2000, f"{where}: text required")
    return value.strip()


def _number(value, where):
    need(type(value) in (int, float) and not isinstance(value, bool) and math.isfinite(float(value)),
         f"{where}: finite number")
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
        need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()),
             "LINK_REFUSED")
    return p


def validate_forecast(value):
    """The V001 scalar forecast, including its clock rule."""
    return C.validate_forecast_v1(value)


def _point_value(forecast):
    """A comparable point for a forecast, or None when it has no point."""
    if forecast.get("schema") != FORECAST_SCHEMA_V2:
        return float(forecast["forecast"])
    if forecast.get("point") is not None:
        return float(forecast["point"])
    if forecast.get("normal") is not None:
        return float(forecast["normal"]["mean"])
    if forecast.get("quantiles") is not None:
        median = min(forecast["quantiles"], key=lambda item: abs(float(item["level"]) - 0.5))
        return float(median["value"])
    return None


def _validate_record(record):
    need(isinstance(record, dict) and isinstance(record.get("kind"), str), "RECORD_KIND")
    kind = record["kind"]
    if kind == "FORECAST":
        need(set(record) == {"kind", "forecast"}, "FORECAST_RECORD")
        forecast = record["forecast"]
        if forecast.get("schema") == FORECAST_SCHEMA_V2:
            C.validate_forecast_v2(forecast, check_clock=False)
        else:
            C.validate_forecast_v1(forecast, check_clock=False)
        return record
    if kind == "STRATEGY":
        need(set(record) == {"kind", "strategy", "strategy_state_hash"}, "STRATEGY_RECORD")
        C.validate_strategy(record["strategy"], check_clock=False)
        need(C.hex_digest(record["strategy_state_hash"], "STRATEGY_STATE_HASH")
             == C.strategy_hash(record["strategy"]), "STRATEGY_STATE_TAMPERED")
        return record
    if kind == "OBSERVATION":
        return C.validate_observation(record)
    if kind == "PAPER_RUN":
        need(set(record) == {"kind", "strategy_state_hash", "panel_sha256", "result_sha256",
                            "period", "complete", "retrain_required_at"}, "PAPER_RECORD")
        C.hex_digest(record["strategy_state_hash"], "PAPER_STRATEGY")
        C.hex_digest(record["panel_sha256"], "PAPER_PANEL")
        C.hex_digest(record["result_sha256"], "PAPER_RESULT")
        period = C.exact(record["period"], {"start", "end"}, "PAPER_PERIOD")
        need(C.iso_date(period["start"], "PAPER_START") <= C.iso_date(period["end"], "PAPER_END"),
             "PAPER_PERIOD_ORDER")
        need(isinstance(record["complete"], bool), "PAPER_COMPLETE")
        need(record["retrain_required_at"] is None
             or isinstance(record["retrain_required_at"], str), "PAPER_RETRAIN")
        return record
    if kind == "STRATEGY_SOURCE":
        need(set(record) == {"kind", "strategy_state_hash", "source"},
             "STRATEGY_SOURCE_RECORD")
        C.hex_digest(record["strategy_state_hash"], "STRATEGY_SOURCE_HASH")
        source = record["source"]
        need(isinstance(source, dict), "STRATEGY_SOURCE")
        need(set(source) == {"campaign_id", "claim_sha256", "claim_grade", "anchor_sha256",
                            "result_sha256", "strategy_state_hash", "source_verification",
                            "anchor", "anchor_limitation"}, "STRATEGY_SOURCE_FIELDS")
        need(source["strategy_state_hash"] == record["strategy_state_hash"],
             "STRATEGY_SOURCE_MISMATCH")
        C.hex_digest(source["result_sha256"], "STRATEGY_SOURCE_RESULT")
        for key in ("claim_sha256", "anchor_sha256"):
            need(source[key] is None or (isinstance(source[key], str)
                                         and HEX.fullmatch(source[key])),
                 f"STRATEGY_SOURCE_{key.upper()}")
        need(source["claim_grade"] in {None, "EXPLORATORY", "CONFIRMATORY"},
             "STRATEGY_SOURCE_CLAIM_GRADE")
        need(source["source_verification"] in {"VERIFIED", "DECLARED_TEST_FIXTURE"},
             "STRATEGY_SOURCE_VERIFICATION")
        need(source["anchor"] in {"ANCHORED", "UNANCHORED", "NOT_REQUIRED_TEST_FIXTURE"},
             "STRATEGY_SOURCE_ANCHOR")
        need(source["anchor_limitation"] is None
             or isinstance(source["anchor_limitation"], str), "STRATEGY_SOURCE_LIMITATION")
        return record
    if kind == "MONITORING":
        need(set(record) == {"kind", "strategy_state_hash", "paper_result_sha256", "assessment"},
             "MONITORING_RECORD")
        C.hex_digest(record["strategy_state_hash"], "MONITORING_STRATEGY")
        C.hex_digest(record["paper_result_sha256"], "MONITORING_PAPER")
        assessment = record["assessment"]
        need(isinstance(assessment, dict), "MONITORING_ASSESSMENT")
        need(assessment.get("schema") == MONITORING_SCHEMA, "MONITORING_SCHEMA")
        need(assessment.get("decision") in {"CONTINUE", "STOP_ACCRUAL", "NO_DECISION_YET",
                                            "REVIEW_ONLY_ALERT"},
             "MONITORING_DECISION")
        need(isinstance(assessment.get("authorises"), list) and assessment["authorises"] == [],
             "MONITORING_AUTHORISES")
        return record
    raise BattleError(f"RECORD_KIND_UNKNOWN:{kind}")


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
            need(set(e) == {"schema", "version", "banner", "seq", "at", "previous", "record", "hash"},
                 "ENTRY_ENVELOPE")
            need(e["schema"] == VERSION and e["banner"] == BANNER and e["seq"] == seq
                 and e["previous"] == previous, "ENTRY_CHAIN")
            need(digest({k: v for k, v in e.items() if k != "hash"}) == e["hash"], "ENTRY_TAMPERED")
            _validate_record(e["record"])
            previous = e["hash"]
            rows.append(e)
        return rows

    def _acquire(self, timeout=10.0):
        """Take the write lock and wait briefly for a competing writer.

        S10-F02: the tail must be read under the same lock as the write. A
        second writer waits instead of computing the same ``seq``; a lock left
        by a crashed process still refuses after the timeout, because a lock is
        reconciled by hand and is never removed by this module.
        """
        deadline = time.monotonic() + float(timeout)
        while True:
            try:
                return os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError as error:
                if time.monotonic() >= deadline:
                    raise BattleError("LEDGER_LOCKED: inspect the interrupted writer; "
                                      "never remove the lock blindly") from error
                time.sleep(0.01)

    def append(self, record, check=None):
        """Append one record atomically: lock, read the tail, check, write.

        ``check`` runs after the tail is read and before the write, so a
        duplicate rule and the ``seq`` it depends on see the same rows.
        """
        _validate_record(record)
        fd = self._acquire()
        try:
            rows = self.load()
            if check is not None:
                check(rows)
            core = {"schema": VERSION, "version": VERSION, "banner": BANNER, "seq": len(rows),
                    "at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                    "previous": rows[-1]["hash"] if rows else "0" * 64, "record": record}
            value = {**core, "hash": digest(core)}
            with self.path.open("ab") as handle:
                handle.write(canonical(value) + b"\n")
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
            self.lock.unlink()
        return value

    # ---- records -------------------------------------------------------

    @staticmethod
    def _kind(rows, kind):
        return [e["record"] for e in rows if e["record"].get("kind") == kind]

    @staticmethod
    def records(rows, kind):
        """Public record view. Other modules must not reach into ``_kind``."""
        return Ledger._kind(rows, kind)

    @classmethod
    def forecasts(cls, rows):
        return [record["forecast"] for record in cls._kind(rows, "FORECAST")]

    @classmethod
    def strategies(cls, rows):
        return cls._kind(rows, "STRATEGY")

    def freeze(self, value):
        need(isinstance(value, dict), "FORECAST_OBJECT")
        if value.get("schema") == FORECAST_SCHEMA_V2:
            C.validate_forecast_v2(value)
            return self.append({"kind": "FORECAST", "forecast": value},
                               check=lambda rows: self._check_family(rows, value))
        validate_forecast(value)
        return self.append({"kind": "FORECAST", "forecast": value},
                           check=lambda rows: need(
                               not any(f["forecast_id"] == value["forecast_id"]
                                       for f in self.forecasts(rows)),
                               "FORECAST_ID_EXISTS"))

    def _check_family(self, rows, value):
        forecasts = self.forecasts(rows)
        need(not any(f["forecast_id"] == value["forecast_id"] for f in forecasts),
             "FORECAST_ID_EXISTS")
        family = [f for f in forecasts if f.get("schema") == FORECAST_SCHEMA_V2
                  and f["family_id"] == value["family_id"]]
        if family:
            first = family[0]
            need(first["family_size"] == value["family_size"], "FAMILY_SIZE_MISMATCH")
            need(first["family_kind"] == value["family_kind"], "FAMILY_KIND_MISMATCH")
            need(first["fixture"] == value["fixture"], "FAMILY_FIXTURE_MISMATCH")
            need(first["subject"] == value["subject"], "FAMILY_SUBJECT_MISMATCH")
            need(first["subject_kind"] == value["subject_kind"], "FAMILY_SUBJECT_KIND_MISMATCH")
            need(first["horizon_days"] == value["horizon_days"], "FAMILY_HORIZON_MISMATCH")
            # S10-F03: a family is about one frozen strategy. Two strategy
            # states in one family are not comparable and must not be pooled.
            need(first.get("strategy_state_hash") == value.get("strategy_state_hash"),
                 "FAMILY_MIXED")
            # A family may mix representations and is then reported as not
            # comparable. Two quantile members must share one grid, because
            # their CRPS values are otherwise not comparable while the family
            # would still print one best-minus-mean gap.
            if first["representation"] == "QUANTILES" == value["representation"]:
                need(C.forecast_family_key(first) == C.forecast_family_key(value),
                     "FAMILY_QUANTILE_GRID_MISMATCH")
        need(len(family) < value["family_size"], "FAMILY_SIZE_EXCEEDED")
        strategy = value.get("strategy_state_hash")
        if strategy is not None:
            states = [s for s in self.strategies(rows) if s["strategy_state_hash"] == strategy]
            need(states, "UNKNOWN_STRATEGY_STATE")
            # A forecast about a strategy is a forecast in that strategy's
            # fixture class. A live strategy cannot borrow a synthetic forecast
            # or the reverse.
            need(states[-1]["strategy"]["fixture"] == value["fixture"],
                 "FORECAST_STRATEGY_FIXTURE_MISMATCH")
            for record in self._kind(rows, "MONITORING"):
                if (record["strategy_state_hash"] == strategy
                        and record["assessment"].get("decision") == "STOP_ACCRUAL"):
                    raise BattleError("STRATEGY_STOPPED_FOR_ACCRUAL")

    def _check_strategy(self, rows, value, state_hash):
        strategies = self.strategies(rows)
        need(not any(item["strategy_state_hash"] == state_hash for item in strategies),
             "STRATEGY_STATE_EXISTS")
        previous = [item for item in strategies
                    if item["strategy"]["strategy_id"] == value["strategy_id"]]
        if value["supersedes"] is None:
            need(not previous, "CONFIGURATION_REVISION_REQUIRES_SUPERSEDES")
        else:
            need(any(item["strategy_state_hash"] == value["supersedes"] for item in previous),
                 "UNKNOWN_SUPERSEDES")
            need(previous[-1]["strategy_state_hash"] == value["supersedes"],
                 "SUPERSEDES_NOT_LATEST")
            # S10-F06: a stopped strategy cannot resume accrual through a new
            # state. A review-only revision does not clear the stop either.
            chain = {item["strategy_state_hash"] for item in previous}
            stopped = [record for record in self._kind(rows, "MONITORING")
                       if record["strategy_state_hash"] in chain
                       and record["assessment"].get("decision") == "STOP_ACCRUAL"]
            need(not stopped, "ACCRUAL_STOPPED")

    def freeze_strategy(self, value):
        C.validate_strategy(value)
        state_hash = C.strategy_hash(value)
        return self.append({"kind": "STRATEGY", "strategy": value,
                            "strategy_state_hash": state_hash},
                           check=lambda rows: self._check_strategy(rows, value, state_hash))

    @classmethod
    def strategy(cls, rows, value):
        """Resolve a strategy by its state hash or its identifier."""
        strategies = cls.strategies(rows)
        by_hash = [item for item in strategies if item["strategy_state_hash"] == value]
        if by_hash:
            return by_hash[-1]
        by_id = [item for item in strategies if item["strategy"]["strategy_id"] == value]
        need(by_id, "UNKNOWN_STRATEGY")
        return by_id[-1]

    def observe(self, forecast_id, realized=None, observed_at_utc=None, source_sha256=None, *,
                reason=None, realized_map=None):
        need(isinstance(forecast_id, str) and ID.fullmatch(forecast_id), "FORECAST_ID")
        observed = _moment(observed_at_utc, "OBSERVED_AT")
        need(isinstance(source_sha256, str) and HEX.fullmatch(source_sha256), "SOURCE_HASH")
        rows = self.load()
        forecasts = [f for f in self.forecasts(rows) if f["forecast_id"] == forecast_id]
        need(forecasts, "UNKNOWN_FORECAST")
        if any(item["kind"] == "OBSERVATION" and item["forecast_id"] == forecast_id
               for item in self._kind(rows, "OBSERVATION")):
            raise BattleError("FORECAST_ALREADY_OBSERVED")
        forecast = forecasts[0]
        need(observed.date() > _date(forecast["horizon_end"], "HORIZON_END"), "HORIZON_NOT_ELAPSED")
        representation = C.forecast_representation(forecast)
        if reason is not None:
            record = {"kind": "OBSERVATION", "forecast_id": forecast_id, "status": "MISSING",
                      "realized": None, "realized_map": None, "reason": reason,
                      "observed_at_utc": observed_at_utc, "source_sha256": source_sha256}
        else:
            if representation == "RANKING":
                need(realized is None and isinstance(realized_map, dict), "RANKING_NEEDS_MAP")
                record = {"kind": "OBSERVATION", "forecast_id": forecast_id, "status": "OBSERVED",
                          "realized": None, "realized_map": realized_map, "reason": None,
                          "observed_at_utc": observed_at_utc, "source_sha256": source_sha256}
            else:
                need(realized_map is None, "SCALAR_NEEDS_REALIZED")
                record = {"kind": "OBSERVATION", "forecast_id": forecast_id, "status": "OBSERVED",
                          "realized": _number(realized, "REALIZED"), "realized_map": None,
                          "reason": None, "observed_at_utc": observed_at_utc,
                          "source_sha256": source_sha256}
        return self.append(record)

    def record_paper(self, strategy_state_hash, panel_sha256, result_sha256, period, *,
                     complete, retrain_required_at=None):
        return self.append({"kind": "PAPER_RUN", "strategy_state_hash": C.hex_digest(strategy_state_hash, "PAPER_STRATEGY"),
                            "panel_sha256": C.hex_digest(panel_sha256, "PAPER_PANEL"),
                            "result_sha256": C.hex_digest(result_sha256, "PAPER_RESULT"),
                            "period": period, "complete": bool(complete),
                            "retrain_required_at": retrain_required_at})

    def record_monitoring(self, strategy_state_hash, paper_result_sha256, assessment):
        need(isinstance(assessment, dict) and assessment.get("schema") == MONITORING_SCHEMA,
             "MONITORING_SCHEMA")
        need(assessment.get("strategy_state_hash") == strategy_state_hash,
             "MONITORING_STRATEGY_MISMATCH")
        need(assessment.get("paper_result_sha256") == paper_result_sha256,
             "MONITORING_PAPER_MISMATCH")
        def check(rows):
            need(not any(item["kind"] == "MONITORING"
                         and item["paper_result_sha256"] == paper_result_sha256
                         for item in self._kind(rows, "MONITORING")),
                 "LOOK_ALREADY_RECORDED")
        return self.append({"kind": "MONITORING",
                            "strategy_state_hash": C.hex_digest(strategy_state_hash, "MONITORING_STRATEGY"),
                            "paper_result_sha256": C.hex_digest(paper_result_sha256, "MONITORING_PAPER"),
                            "assessment": assessment}, check=check)

    # ---- read-only views ----------------------------------------------

    @classmethod
    def pairs(cls, rows):
        """Pair each observation with its forecast. Missing outcomes stay listed."""
        forecasts = {f["forecast_id"]: f for f in cls.forecasts(rows)}
        out = []
        for record in cls._kind(rows, "OBSERVATION"):
            forecast = forecasts[record["forecast_id"]]
            out.append({"forecast": forecast, "observation": record,
                        "status": record.get("status", "OBSERVED")})
        return out

    def status(self):
        rows = self.load()
        forecasts = self.forecasts(rows)
        pairs = self.pairs(rows)
        observed = [p for p in pairs if p["status"] == "OBSERVED"]
        missing = [p for p in pairs if p["status"] == "MISSING"]
        scalar = [p for p in observed if p["observation"].get("realized") is not None
                  and _point_value(p["forecast"]) is not None]
        if scalar:
            errors = [p["observation"]["realized"] - _point_value(p["forecast"])
                      for p in scalar]
            metrics = {"count": len(scalar), "bias": sum(errors) / len(errors),
                       "mae": sum(abs(e) for e in errors) / len(errors),
                       "rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
                       "hit_rate": sum(1 for p in scalar
                                       if (_point_value(p["forecast"]) >= 0)
                                       == (p["observation"]["realized"] >= 0)) / len(scalar)}
        else:
            metrics = {"count": 0, "bias": None, "mae": None, "rmse": None, "hit_rate": None}
        families = {}
        for forecast in forecasts:
            if forecast.get("schema") != FORECAST_SCHEMA_V2:
                continue
            item = families.setdefault(forecast["family_id"], {
                "family_id": forecast["family_id"], "declared_size": forecast["family_size"],
                "family_kind": forecast["family_kind"], "forecasts": 0, "observed": 0,
                "missing": 0, "pending": 0})
            item["forecasts"] += 1
        counts = {}
        for pair in pairs:
            forecast = pair["forecast"]
            if forecast.get("schema") != FORECAST_SCHEMA_V2:
                continue
            counts.setdefault(forecast["family_id"], {"observed": 0, "missing": 0})
            if pair["status"] == "OBSERVED":
                counts[forecast["family_id"]]["observed"] += 1
            else:
                counts[forecast["family_id"]]["missing"] += 1
        for name, item in families.items():
            item["observed"] = counts.get(name, {"observed": 0, "missing": 0})["observed"]
            item["missing"] = counts.get(name, {"observed": 0, "missing": 0})["missing"]
            item["pending"] = item["forecasts"] - item["observed"] - item["missing"]
        strategies = self.strategies(rows)
        return {"schema": VERSION + "_STATUS", "banner": BANNER, "forecasts": len(forecasts),
                "observations": len(observed), "missing": len(missing),
                "pending": len(forecasts) - len(observed) - len(missing),
                "metrics": metrics, "strategies": len(strategies),
                "revisions": sum(1 for item in strategies if item["strategy"]["supersedes"] is not None),
                "families": sorted(families.values(), key=lambda item: item["family_id"]),
                "paper_runs": len(self._kind(rows, "PAPER_RUN")),
                "monitoring": len(self._kind(rows, "MONITORING")),
                "note": "Pooled scalar metrics are descriptive. Use score for per-subject, "
                        "per-horizon and proper-scoring evaluation.",
                "authorises": []}

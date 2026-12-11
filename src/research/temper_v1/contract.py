"""Strict contract for one cross-sectional backtest."""
from __future__ import annotations

import math
import re
from datetime import date
from pathlib import Path

from src.research.spec import canonical, digest
from . import SPEC_SCHEMA, PLAN_SCHEMA, RESULT_SCHEMA

ID = re.compile(r"TMP-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HEX = re.compile(r"[0-9a-f]{64}")
TERM = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,79}")


class TemperError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise TemperError(message)


def text(value, where, *, limit=4000):
    need(isinstance(value, str) and value.strip() and len(value) <= limit, f"{where}: text required")
    need(value.strip().upper() not in {"UNKNOWN", "TBD", "N/A", "NONE"}, f"{where}: unresolved value refused")
    return value.strip()


def exact(value, keys, where):
    need(isinstance(value, dict), f"{where}: object required")
    missing, extra = set(keys) - set(value), set(value) - set(keys)
    need(not missing, f"{where}: missing {sorted(missing)}")
    need(not extra, f"{where}: unknown fields {sorted(extra)}")
    return value


def integer(value, where, *, low=None, high=None):
    need(type(value) is int, f"{where}: integer required")
    need(low is None or value >= low, f"{where}: must be >= {low}")
    need(high is None or value <= high, f"{where}: must be <= {high}")
    return value


def number(value, where, *, low=None, high=None):
    need(type(value) in (int, float) and not isinstance(value, bool), f"{where}: number required")
    need(math.isfinite(float(value)), f"{where}: finite number required")
    need(low is None or value >= low, f"{where}: must be >= {low}")
    need(high is None or value <= high, f"{where}: must be <= {high}")
    return float(value)


def iso(value, where):
    if value is None:
        return None
    need(isinstance(value, str), f"{where}: ISO date required")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise TemperError(f"{where}: ISO date required") from error


def dataset_path(spec, spec_path):
    p = Path(spec["dataset"]["path"])
    if not p.is_absolute():
        p = Path(spec_path).resolve().parent / p
    p = p.resolve()
    need(p.is_file(), "DATASET_MISSING")
    for part in (p, *p.parents):
        need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()),
             "DATASET_LINK_REFUSED")
    return p


VARIABLES = {"date", "entity", "price", "signal"}
VARIABLES_OPTIONAL = {"terminal_return", "price_adjusted", "distribution"}
COST_BASES = {"PER_ONE_WAY_TURNOVER_COMBINED", "PER_SIDE"}


def validate_spec(spec):
    """Validate one Temper spec.

    V002 fields are optional so a frozen V001 spec keeps its exact behaviour and
    hash. They are: ``execution`` (declared signal lag), ``return_basis``,
    ``variables.terminal_return`` / ``price_adjusted`` / ``distribution`` and
    ``costs.cost_basis`` / ``financing_bps_per_year``. A spec without them is
    recorded as legacy same-close, price-only and combined-cost.
    """
    need(isinstance(spec, dict), "SPEC")
    allowed = {"schema", "backtest_id", "fixture", "question", "dataset", "variables", "sample",
               "portfolio", "costs", "evaluation", "point_in_time", "notes",
               "execution", "return_basis"}
    extra = set(spec) - allowed
    need(not extra, f"SPEC: unknown fields {sorted(extra)}")
    missing = allowed - {"execution", "return_basis"} - set(spec)
    need(not missing, f"SPEC: missing {sorted(missing)}")
    need(spec["schema"] == SPEC_SCHEMA, "SPEC_SCHEMA")
    need(isinstance(spec["backtest_id"], str) and ID.fullmatch(spec["backtest_id"]), "BACKTEST_ID")
    need(spec["fixture"] in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "FIXTURE")
    text(spec["question"], "QUESTION")
    d = exact(spec["dataset"], {"path", "format", "sha256"}, "DATASET")
    text(d["path"], "DATASET_PATH")
    need(d["format"] in {"CSV", "JSONL", "PARQUET"}, "DATASET_FORMAT")
    need(isinstance(d["sha256"], str) and HEX.fullmatch(d["sha256"]), "DATASET_SHA256")
    v = spec["variables"]
    need(isinstance(v, dict), "VARIABLES")
    need(set(v) >= VARIABLES, f"VARIABLES: missing {sorted(VARIABLES - set(v))}")
    need(set(v) <= VARIABLES | VARIABLES_OPTIONAL,
         f"VARIABLES: unknown fields {sorted(set(v) - VARIABLES - VARIABLES_OPTIONAL)}")
    for key in ("date", "entity", "price", "signal"):
        need(isinstance(v[key], str) and TERM.fullmatch(v[key]), f"VARIABLE_{key.upper()}")
    for key in VARIABLES_OPTIONAL:
        if key in v:
            need(isinstance(v[key], str) and TERM.fullmatch(v[key]), f"VARIABLE_{key.upper()}")
    basis = spec.get("return_basis", "PRICE_ONLY")
    need(basis in {"PRICE_ONLY", "TOTAL_RETURN"}, "RETURN_BASIS")
    if basis == "TOTAL_RETURN":
        need("price_adjusted" in v,
             "RETURN_BASIS: TOTAL_RETURN requires variables.price_adjusted; a split-only "
             "price series cannot be labelled total return")
    else:
        need("price_adjusted" not in v,
             "RETURN_BASIS: an adjusted price column is declared under PRICE_ONLY")
        need("distribution" not in v, "RETURN_BASIS: distributions require TOTAL_RETURN")
    s = exact(spec["sample"], {"start", "end", "min_entities", "min_dates"}, "SAMPLE")
    start, end = iso(s["start"], "SAMPLE_START"), iso(s["end"], "SAMPLE_END")
    need(start is None or end is None or start <= end, "SAMPLE_WINDOW")
    integer(s["min_entities"], "MIN_ENTITIES", low=2)
    integer(s["min_dates"], "MIN_DATES", low=2)
    need(isinstance(spec["portfolio"], dict), "PORTFOLIO: object required")
    p = dict(spec["portfolio"])
    if "volatility_lookback" not in p:
        # V001 equal-weight specs written before the field existed stay valid,
        # but the caller's object and the frozen spec are not rewritten.
        p["volatility_lookback"] = None
    if "hold_mode" not in p:
        # FIXED_WEIGHTS is the historical V001 behaviour: the target is restored
        # every period at no cost. DRIFT holds the position and trades back only
        # at a rebalance. New campaigns must declare DRIFT.
        p["hold_mode"] = "FIXED_WEIGHTS"
    if "tie_break" not in p:
        p["tie_break"] = "ALPHABETICAL"
    if "tie_limit_share" not in p:
        p["tie_limit_share"] = None
    p = exact(p, {"side", "quantile", "gross", "rebalance_days", "weighting",
                  "volatility_lookback", "hold_mode", "tie_break", "tie_limit_share"},
              "PORTFOLIO")
    need(p["hold_mode"] in {"FIXED_WEIGHTS", "DRIFT"}, "HOLD_MODE")
    need(p["tie_break"] in {"ALPHABETICAL", "HASH"}, "TIE_BREAK")
    if p["tie_limit_share"] is not None:
        number(p["tie_limit_share"], "TIE_LIMIT_SHARE", low=0, high=1)
    need(p["side"] in {"LONG_SHORT", "LONG_ONLY"}, "SIDE")
    number(p["quantile"], "QUANTILE", low=0.01, high=0.5)
    number(p["gross"], "GROSS", low=0.01, high=3.0)
    integer(p["rebalance_days"], "REBALANCE_DAYS", low=1, high=21)
    need(p["weighting"] in {"EQUAL", "INVERSE_VOLATILITY", "RISK_PARITY"}, "WEIGHTING")
    if p["weighting"] == "EQUAL":
        need(p["volatility_lookback"] is None, "VOLATILITY_LOOKBACK_NOT_USED")
    else:
        integer(p["volatility_lookback"], "VOLATILITY_LOOKBACK", low=10, high=252)
        need(p["weighting"] != "RISK_PARITY" or p["side"] == "LONG_ONLY", "RISK_PARITY_LONG_ONLY")
    need(isinstance(spec["costs"], dict), "COSTS")
    c = dict(spec["costs"])
    if "cost_basis" not in c:
        c["cost_basis"] = "PER_ONE_WAY_TURNOVER_COMBINED"
    required = {"commission_bps", "slippage_bps", "short_borrow_bps_per_year"}
    allowed = required | {"cost_basis", "financing_bps_per_year"}
    need(required <= set(c), f"COSTS: missing {sorted(required - set(c))}")
    need(set(c) <= allowed, f"COSTS: unknown fields {sorted(set(c) - allowed)}")
    need(c["cost_basis"] in COST_BASES, "COST_BASIS")
    number(c["commission_bps"], "COMMISSION_BPS", low=0, high=1000)
    number(c["slippage_bps"], "SLIPPAGE_BPS", low=0, high=1000)
    number(c["short_borrow_bps_per_year"], "BORROW_BPS", low=0, high=100000)
    if "financing_bps_per_year" in c:
        number(c["financing_bps_per_year"], "FINANCING_BPS", low=0, high=100000)
    if p["gross"] > 1.0 and "execution" in spec and "financing_bps_per_year" not in c:
        raise TemperError("FINANCING_BPS_REQUIRED: gross above 1 needs a declared "
                          "financing_bps_per_year")
    e = spec["evaluation"]
    need(isinstance(e, dict), "EVALUATION")
    need(set(e) <= {"annualization", "risk_free_rate", "trials", "trial_sharpe_sd"}, "EVALUATION")
    need({"annualization", "risk_free_rate", "trials"} <= set(e), "EVALUATION")
    integer(e["annualization"], "ANNUALIZATION", low=1, high=366)
    number(e["risk_free_rate"], "RISK_FREE", low=-0.2, high=0.3)
    integer(e["trials"], "TRIALS", low=1, high=100000)
    if "trial_sharpe_sd" in e:
        number(e["trial_sharpe_sd"], "TRIAL_SHARPE_SD", low=0, high=100)
    pit = exact(spec["point_in_time"], {"mode", "available_at"}, "POINT_IN_TIME")
    need(pit["mode"] in {"RETROSPECTIVE", "ENFORCED"}, "POINT_IN_TIME_MODE")
    if pit["mode"] == "ENFORCED":
        need(isinstance(pit["available_at"], str) and TERM.fullmatch(pit["available_at"]), "POINT_IN_TIME_COLUMN")
    else:
        need(pit["available_at"] is None, "POINT_IN_TIME_FIELDS")
    if "execution" in spec:
        ex = exact(spec["execution"], {"signal_lag_dates"}, "EXECUTION")
        integer(ex["signal_lag_dates"], "EXECUTION_LAG", low=0, high=10)
    if spec["notes"] is not None:
        text(spec["notes"], "NOTES", limit=8000)
    return spec


def validate_plan(plan):
    exact(plan, {"schema", "spec", "spec_sha256", "dataset", "owner", "created_at_utc", "authorises"}, "PLAN")
    need(plan["schema"] == PLAN_SCHEMA, "PLAN_SCHEMA")
    need(digest(plan["spec"]) == plan["spec_sha256"], "PLAN_SPEC_CHANGED")
    validate_spec(plan["spec"])
    need(isinstance(plan["dataset"]["sha256"], str) and HEX.fullmatch(plan["dataset"]["sha256"]), "PLAN_DATASET")
    text(plan["owner"], "PLAN_OWNER", limit=200)
    need(plan["authorises"] == [], "PLAN_AUTHORISES")
    return plan


def validate_result(result):
    need(isinstance(result, dict) and result.get("schema") == RESULT_SCHEMA, "RESULT_SCHEMA")
    need(isinstance(result.get("result_sha256"), str) and HEX.fullmatch(result["result_sha256"]), "RESULT_HASH")
    body = {k: v for k, v in result.items() if k not in {"result_sha256", "derived_at_utc"}}
    need(digest(body) == result["result_sha256"], "RESULT_CHANGED")
    need(result.get("authorises") == [], "RESULT_AUTHORISES")
    return result

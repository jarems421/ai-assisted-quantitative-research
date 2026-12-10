"""Strict, fail-closed contract validation for one investigation.

No free-form fields are accepted. A typo must refuse the study, not silently
change its meaning. The specification is frozen before the runner reads data.
"""
from __future__ import annotations

import math
import re
from datetime import date, datetime
from pathlib import Path

from src.research.spec import canonical, digest
from . import SPEC_SCHEMA, PLAN_SCHEMA, RESULT_SCHEMA

MAX_ROWS = 2_000_000
MAX_BYTES = 512 * 1024 * 1024
ID = re.compile(r"INV-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HEX = re.compile(r"[0-9a-f]{64}")
TERM = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,79}")


class CrucibleError(ValueError):
    """A refusal with a stable code prefix, suitable for a result record."""


def need(ok, message):
    if not ok:
        raise CrucibleError(message)


def text(value, where, *, limit=4000):
    need(isinstance(value, str) and value.strip() and len(value) <= limit, f"{where}: non-empty text required")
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


def optional_term(value, where):
    if value is None:
        return None
    need(isinstance(value, str) and TERM.fullmatch(value), f"{where}: column name required")
    return value


def iso_date(value, where):
    if value is None:
        return None
    need(isinstance(value, str), f"{where}: ISO date string required")
    try:
        date.fromisoformat(value)
    except ValueError as error:
        raise CrucibleError(f"{where}: ISO date required") from error
    return value


def iso_moment(value, where):
    need(isinstance(value, str), f"{where}: ISO timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise CrucibleError(f"{where}: ISO timestamp required") from error
    need(parsed.tzinfo is not None, f"{where}: timezone required")
    return value


def dataset_path(spec, spec_path):
    p = Path(spec["dataset"]["path"])
    if not p.is_absolute():
        p = Path(spec_path).resolve().parent / p
    p = p.resolve()
    need(p.is_file(), "DATASET_MISSING")
    for part in (p, *p.parents):
        need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()),
             "DATASET_LINK_REFUSED")
    need(p.stat().st_size <= MAX_BYTES, "DATASET_TOO_LARGE")
    return p


def validate_spec(spec):
    """Validate and normalise a spec. Unknown or ambiguous values are refused."""
    exact(spec, {"schema", "investigation_id", "fixture", "question", "mode", "design", "hypothesis",
                 "dataset", "sample", "variables", "model", "inference", "missing", "placebo", "power", "notes"},
          "SPEC")
    need(spec["schema"] == SPEC_SCHEMA, "SPEC_SCHEMA")
    need(isinstance(spec["investigation_id"], str) and ID.fullmatch(spec["investigation_id"]), "INVESTIGATION_ID")
    need(spec["fixture"] in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "FIXTURE")
    text(spec["question"], "QUESTION")
    need(spec["mode"] in {"EXPLORATORY", "CONFIRMATORY"}, "MODE")
    need(spec["design"] in {"CROSS_SECTIONAL", "TIME_SERIES", "PANEL"}, "DESIGN")

    h = exact(spec["hypothesis"], {"direction", "statement", "falsifier"}, "HYPOTHESIS")
    need(h["direction"] in {"POSITIVE", "NEGATIVE", "TWO_SIDED"}, "HYPOTHESIS_DIRECTION")
    text(h["statement"], "HYPOTHESIS_STATEMENT")
    text(h["falsifier"], "FALSIFIER")

    d = exact(spec["dataset"], {"path", "format", "sha256"}, "DATASET")
    text(d["path"], "DATASET_PATH")
    need(d["format"] in {"CSV", "JSONL", "PARQUET"}, "DATASET_FORMAT")
    need(isinstance(d["sha256"], str) and HEX.fullmatch(d["sha256"]), "DATASET_SHA256")

    s = exact(spec["sample"], {"start", "end", "min_observations", "filters", "point_in_time"}, "SAMPLE")
    start, end = iso_date(s["start"], "SAMPLE_START"), iso_date(s["end"], "SAMPLE_END")
    need(start is None or end is None or start <= end, "SAMPLE_WINDOW")
    need(start is None and end is None or spec["variables"]["time"] is not None, "SAMPLE_WINDOW_NEEDS_TIME")
    integer(s["min_observations"], "MIN_OBSERVATIONS", low=2)
    need(isinstance(s["filters"], list) and len(s["filters"]) <= 32, "SAMPLE_FILTERS")
    for i, f in enumerate(s["filters"]):
        exact(f, {"column", "op", "value"}, f"FILTER_{i}")
        exact_term = f["column"]
        need(isinstance(exact_term, str) and TERM.fullmatch(exact_term), f"FILTER_{i}_COLUMN")
        need(f["op"] in {"EQ", "NE", "GT", "GE", "LT", "LE", "IN"}, f"FILTER_{i}_OP")
        if f["op"] == "IN":
            need(isinstance(f["value"], list) and f["value"] and len(f["value"]) <= 100, f"FILTER_{i}_VALUE")
            for v in f["value"]:
                need(_scalar(v), f"FILTER_{i}_VALUE")
        else:
            need(_scalar(f["value"]), f"FILTER_{i}_VALUE")
    pit = exact(s["point_in_time"], {"mode", "available_at", "decision_time"}, "POINT_IN_TIME")
    need(pit["mode"] in {"RETROSPECTIVE", "ENFORCED"}, "POINT_IN_TIME_MODE")
    if pit["mode"] == "ENFORCED":
        need(pit["available_at"] is not None and pit["decision_time"] is not None, "POINT_IN_TIME_FIELDS")
        need(isinstance(pit["available_at"], str) and TERM.fullmatch(pit["available_at"]), "POINT_IN_TIME_COLUMN")
        iso_moment(pit["decision_time"], "POINT_IN_TIME_DECISION")
    else:
        need(pit["available_at"] is None and pit["decision_time"] is None, "POINT_IN_TIME_FIELDS")

    v = exact(spec["variables"], {"outcome", "predictors", "primary", "controls", "cluster", "time", "entity"}, "VARIABLES")
    for key in ("outcome", "primary"):
        need(isinstance(v[key], str) and TERM.fullmatch(v[key]), f"VARIABLE_{key.upper()}")
    need(isinstance(v["predictors"], list) and 1 <= len(v["predictors"]) <= 20, "PREDICTORS")
    need(all(isinstance(x, str) and TERM.fullmatch(x) for x in v["predictors"]), "PREDICTOR_NAME")
    need(len(set(v["predictors"])) == len(v["predictors"]), "PREDICTORS_DUPLICATE")
    need(v["primary"] in v["predictors"], "PRIMARY_NOT_PREDICTOR")
    need(isinstance(v["controls"], list) and len(v["controls"]) <= 30
         and all(isinstance(x, str) and TERM.fullmatch(x) for x in v["controls"]), "CONTROLS")
    need(len(set(v["controls"])) == len(v["controls"]), "CONTROLS_DUPLICATE")
    need(not (set(v["controls"]) & set(v["predictors"])), "CONTROL_IS_PREDICTOR")
    need(v["outcome"] not in set(v["predictors"]) | set(v["controls"]), "OUTCOME_REUSED")
    for key in ("cluster", "time", "entity"):
        optional_term(v[key], f"VARIABLE_{key.upper()}")
    if spec["design"] == "TIME_SERIES":
        need(v["time"] is not None, "TIME_SERIES_NEEDS_TIME")
    if spec["design"] == "PANEL":
        need(v["entity"] is not None and (v["cluster"] is not None or v["time"] is not None), "PANEL_NEEDS_ENTITY_AND_DEPENDENCE")
    if spec["design"] == "CROSS_SECTIONAL":
        need(v["cluster"] is not None or v["time"] is None, "CROSS_SECTIONAL_DEPENDENCE_AMBIGUOUS")

    m = exact(spec["model"], {"estimator", "intercept", "standardize"}, "MODEL")
    need(m["estimator"] in {"OLS", "LOGIT", "DIFF_IN_MEANS"}, "ESTIMATOR")
    need(type(m["intercept"]) is bool and type(m["standardize"]) is bool, "MODEL_FLAGS")
    if m["estimator"] == "DIFF_IN_MEANS":
        need(not m["intercept"] and not m["standardize"] and not v["controls"], "DIFF_IN_MEANS_OPTIONS")

    i = exact(spec["inference"], {"covariance", "hac_lags", "alpha", "correction", "family"}, "INFERENCE")
    need(i["covariance"] in {"CLASSICAL", "HC3", "HAC", "CLUSTER"}, "COVARIANCE")
    if i["covariance"] == "HAC":
        integer(i["hac_lags"], "HAC_LAGS", low=1, high=1000)
        need(v["time"] is not None, "HAC_NEEDS_TIME")
        need(spec["design"] == "TIME_SERIES", "HAC_REQUIRES_TIME_SERIES")
    else:
        need(i["hac_lags"] is None, "HAC_LAGS_ONLY_FOR_HAC")
    if i["covariance"] == "CLUSTER":
        need(v["cluster"] is not None, "CLUSTER_NEEDS_CLUSTER")
    number(i["alpha"], "ALPHA", low=0.001, high=0.2)
    need(i["correction"] in {"HOLM", "BH", "NONE"}, "CORRECTION")
    need(isinstance(i["family"], list) and i["family"] and len(i["family"]) <= 30, "INFERENCE_FAMILY")
    allowed = set(v["predictors"]) | set(v["controls"])
    need(len(set(i["family"])) == len(i["family"]) and set(i["family"]) <= allowed, "INFERENCE_FAMILY_UNKNOWN")
    need(v["primary"] in i["family"], "PRIMARY_NOT_IN_FAMILY")
    if m["estimator"] == "DIFF_IN_MEANS":
        need(i["family"] == [v["primary"]] and i["correction"] == "NONE" and i["covariance"] == "CLASSICAL",
             "DIFF_IN_MEANS_INFERENCE")
    if m["estimator"] == "LOGIT":
        need(i["covariance"] in {"CLASSICAL", "HC3"}, "LOGIT_COVARIANCE")

    need(spec["missing"] in {"COMPLETE_CASE", "REFUSE"}, "MISSING_POLICY")

    p = spec["placebo"]
    if p is not None:
        exact(p, {"permutations", "seed"}, "PLACEBO")
        integer(p["permutations"], "PLACEBO_PERMUTATIONS", low=99, high=5000)
        integer(p["seed"], "PLACEBO_SEED", low=0, high=2**32 - 1)
    power = spec["power"]
    if power is not None:
        exact(power, {"expected_effect", "outcome_sd", "target"}, "POWER")
        number(power["expected_effect"], "POWER_EFFECT")
        need(power["expected_effect"] != 0, "POWER_EFFECT_ZERO")
        number(power["outcome_sd"], "POWER_SD", low=1e-12)
        number(power["target"], "POWER_TARGET", low=0.5, high=0.99)
    if spec["notes"] is not None:
        text(spec["notes"], "NOTES", limit=8000)
    return spec


def _scalar(value):
    return value is None or type(value) in (str, int, float, bool) and not (isinstance(value, float) and not math.isfinite(value))


def validate_plan(plan):
    exact(plan, {"schema", "spec", "spec_sha256", "dataset", "owner", "created_at_utc", "authorises"}, "PLAN")
    need(plan["schema"] == PLAN_SCHEMA, "PLAN_SCHEMA")
    need(isinstance(plan["spec_sha256"], str) and HEX.fullmatch(plan["spec_sha256"]), "PLAN_SPEC_HASH")
    need(digest(plan["spec"]) == plan["spec_sha256"], "PLAN_SPEC_CHANGED")
    validate_spec(plan["spec"])
    d = exact(plan["dataset"], {"path", "sha256", "bytes"}, "PLAN_DATASET")
    need(isinstance(d["sha256"], str) and HEX.fullmatch(d["sha256"]), "PLAN_DATASET_HASH")
    integer(d["bytes"], "PLAN_DATASET_BYTES", low=1)
    text(plan["owner"], "PLAN_OWNER", limit=200)
    iso_moment(plan["created_at_utc"], "PLAN_CREATED")
    need(plan["authorises"] == [], "PLAN_AUTHORISES")
    return plan


def validate_result(result):
    need(isinstance(result, dict) and result.get("schema") == RESULT_SCHEMA, "RESULT_SCHEMA")
    need(isinstance(result.get("result_sha256"), str) and HEX.fullmatch(result["result_sha256"]), "RESULT_HASH")
    body = {k: v for k, v in result.items() if k not in {"result_sha256", "derived_at_utc"}}
    need(digest(body) == result["result_sha256"], "RESULT_CHANGED")
    need(result.get("authorises") == [], "RESULT_AUTHORISES")
    need(result.get("claim_scope") == "ASSOCIATION_ONLY_NO_CAUSAL_CLAIM", "RESULT_CLAIM_SCOPE")
    return result


def public_summary(result):
    """Compact fields safe for a caller's status line; no authority is implied."""
    primary = result["primary"]
    return {
        "schema": result["schema"],
        "investigation_id": result["investigation_id"],
        "fixture": result["fixture"],
        "classification": result["classification"],
        "primary_term": primary["term"],
        "coefficient": primary["coefficient"],
        "p_value": primary["p_value"],
        "ci": [primary["ci_low"], primary["ci_high"]],
        "rows_used": result["sample"]["rows_used"],
        "result_sha256": result["result_sha256"],
        "authorises": [],
    }



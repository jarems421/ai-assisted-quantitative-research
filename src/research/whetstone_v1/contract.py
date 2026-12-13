"""Strict contract for one walk-forward predictive evaluation."""
from __future__ import annotations

import copy
import math
import re
from datetime import date, datetime
from pathlib import Path

from src.research.spec import canonical, digest
from . import SPEC_SCHEMA, SPEC_SCHEMA_V002, PLAN_SCHEMA, RESULT_SCHEMA

ID = re.compile(r"WHT-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HEX = re.compile(r"[0-9a-f]{64}")
TERM = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,79}")


class WhetstoneError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise WhetstoneError(message)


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


def number(value, where, *, low=None, high=None):
    need(type(value) in (int, float) and not isinstance(value, bool), f"{where}: number required")
    need(math.isfinite(float(value)), f"{where}: finite number required")
    need(low is None or value >= low, f"{where}: must be >= {low}")
    need(high is None or value <= high, f"{where}: must be <= {high}")
    return float(value)


def integer(value, where, *, low=None, high=None):
    need(type(value) is int, f"{where}: integer required")
    need(low is None or value >= low, f"{where}: must be >= {low}")
    need(high is None or value <= high, f"{where}: must be <= {high}")
    return value


def iso(value, where):
    need(isinstance(value, str), f"{where}: ISO date required")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise WhetstoneError(f"{where}: ISO date required") from error


def iso_moment(value, where):
    need(isinstance(value, str), f"{where}: ISO timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise WhetstoneError(f"{where}: ISO timestamp required") from error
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
    return p


def validate_spec(spec):
    if isinstance(spec, dict) and spec.get("schema") == SPEC_SCHEMA_V002:
        return validate_spec_v002(spec)
    exact(spec, {"schema", "evaluation_id", "fixture", "question", "dataset", "variables", "sample",
                 "validation", "model", "metrics", "point_in_time", "notes"}, "SPEC")
    need(spec["schema"] == SPEC_SCHEMA, "SPEC_SCHEMA")
    need(isinstance(spec["evaluation_id"], str) and ID.fullmatch(spec["evaluation_id"]), "EVALUATION_ID")
    need(spec["fixture"] in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "FIXTURE")
    text(spec["question"], "QUESTION")
    d = exact(spec["dataset"], {"path", "format", "sha256"}, "DATASET")
    text(d["path"], "DATASET_PATH")
    need(d["format"] in {"CSV", "JSONL", "PARQUET"}, "DATASET_FORMAT")
    need(isinstance(d["sha256"], str) and HEX.fullmatch(d["sha256"]), "DATASET_SHA256")

    v = exact(spec["variables"], {"time", "entity", "target", "features"}, "VARIABLES")
    for key in ("time", "entity", "target"):
        need(isinstance(v[key], str) and TERM.fullmatch(v[key]), f"VARIABLE_{key.upper()}")
    need(isinstance(v["features"], list) and 1 <= len(v["features"]) <= 100, "FEATURES")
    need(all(isinstance(x, str) and TERM.fullmatch(x) for x in v["features"]), "FEATURE_NAME")
    need(len(set(v["features"])) == len(v["features"]), "FEATURES_DUPLICATE")
    need(v["target"] not in v["features"], "TARGET_IN_FEATURES")
    need(v["entity"] not in v["features"] and v["time"] not in v["features"], "IDENTIFIER_IN_FEATURES")

    s = exact(spec["sample"], {"min_train_rows", "min_test_rows"}, "SAMPLE")
    integer(s["min_train_rows"], "MIN_TRAIN_ROWS", low=10)
    integer(s["min_test_rows"], "MIN_TEST_ROWS", low=2)

    val = spec["validation"]
    need(isinstance(val, dict), "VALIDATION: object required")
    need({"folds", "embargo_days"} <= set(val) <= {"folds", "embargo_days", "target_horizon_days"},
         "VALIDATION: unknown fields")
    integer(val["embargo_days"], "EMBARGO_DAYS", low=0, high=3650)
    if "target_horizon_days" in val:
        integer(val["target_horizon_days"], "TARGET_HORIZON_DAYS", low=0, high=3650)
    need(isinstance(val["folds"], list) and 2 <= len(val["folds"]) <= 36, "FOLDS")
    previous_start = None
    previous_end = None
    for i, fold in enumerate(val["folds"]):
        exact(fold, {"train_start", "train_end", "test_start", "test_end"}, f"FOLD_{i}")
        train_start, train_end = iso(fold["train_start"], f"FOLD_{i}_TRAIN_START"), iso(fold["train_end"], f"FOLD_{i}_TRAIN_END")
        test_start, test_end = iso(fold["test_start"], f"FOLD_{i}_TEST_START"), iso(fold["test_end"], f"FOLD_{i}_TEST_END")
        need(train_start <= train_end < test_start <= test_end, f"FOLD_{i}_ORDER")
        need((test_start - train_end).days > val["embargo_days"], f"FOLD_{i}_EMBARGO")
        need(previous_start is None or test_start > previous_start, f"FOLD_{i}_OVERLAP")
        need(previous_end is None or test_start > previous_end, f"FOLD_{i}_TEST_OVERLAP")
        previous_start, previous_end = test_start, test_end

    need(isinstance(spec["model"], dict), "MODEL: object required")
    need({"primary", "params"} <= set(spec["model"]) <= {"primary", "params", "per_fold"},
         "MODEL: unknown fields")
    m = {"primary": spec["model"]["primary"], "params": spec["model"]["params"]}
    need(m["primary"] in {"RIDGE", "ELASTIC_NET", "RANDOM_FOREST", "EXTRA_TREES", "GRADIENT_BOOSTING", "OLS"}, "MODEL")
    allowed = {
        "RIDGE": {"alpha"},
        "ELASTIC_NET": {"alpha", "l1_ratio"},
        "RANDOM_FOREST": {"n_estimators", "max_depth", "min_samples_leaf"},
        "EXTRA_TREES": {"n_estimators", "max_depth", "min_samples_leaf"},
        "GRADIENT_BOOSTING": {"max_iter", "learning_rate", "max_leaf_nodes"},
        "OLS": set(),
    }[m["primary"]]
    need(isinstance(m["params"], dict), "MODEL_PARAMS")
    need(set(m["params"]) <= allowed, f"MODEL_PARAMS_UNKNOWN:{sorted(set(m['params']) - allowed)}")
    if m["primary"] == "RIDGE" and "alpha" in m["params"]:
        number(m["params"]["alpha"], "RIDGE_ALPHA", low=1e-6, high=1e6)
    if m["primary"] == "ELASTIC_NET":
        if "alpha" in m["params"]:
            number(m["params"]["alpha"], "ENET_ALPHA", low=1e-6, high=1e6)
        if "l1_ratio" in m["params"]:
            number(m["params"]["l1_ratio"], "ENET_L1", low=0, high=1)
    if m["primary"] in {"RANDOM_FOREST", "EXTRA_TREES"}:
        if "n_estimators" in m["params"]:
            integer(m["params"]["n_estimators"], "RF_TREES", low=10, high=2000)
        if "max_depth" in m["params"] and m["params"]["max_depth"] is not None:
            integer(m["params"]["max_depth"], "RF_DEPTH", low=1, high=64)
        if "min_samples_leaf" in m["params"]:
            integer(m["params"]["min_samples_leaf"], "RF_LEAF", low=1, high=10000)
    if m["primary"] == "GRADIENT_BOOSTING":
        if "max_iter" in m["params"]:
            integer(m["params"]["max_iter"], "GB_ITER", low=10, high=2000)
        if "learning_rate" in m["params"]:
            number(m["params"]["learning_rate"], "GB_RATE", low=0.001, high=1.0)
        if "max_leaf_nodes" in m["params"]:
            integer(m["params"]["max_leaf_nodes"], "GB_LEAVES", low=2, high=255)

    if "per_fold" in spec["model"]:
        per_fold = spec["model"]["per_fold"]
        need(isinstance(per_fold, list) and len(per_fold) == len(val["folds"]), "MODEL_PER_FOLD")
        for index, params in enumerate(per_fold):
            need(isinstance(params, dict), f"MODEL_PER_FOLD_{index}")
            child = copy.deepcopy(spec)
            child["model"] = {"primary": m["primary"], "params": params}
            validate_spec(child)

    metrics = spec["metrics"]
    need(isinstance(metrics, dict), "METRICS: object required")
    need({"primary", "minimum_ic", "minimum_skill"} <= set(metrics)
         <= {"primary", "minimum_ic", "minimum_skill", "baseline", "ic_inference"}, "METRICS")
    need(metrics["primary"] == "RANK_IC", "PRIMARY_METRIC")
    number(metrics["minimum_ic"], "MINIMUM_IC", low=-1, high=1)
    number(metrics["minimum_skill"], "MINIMUM_SKILL", low=-1, high=1)
    need(metrics.get("baseline", "TRAIN_MEAN") in {"TRAIN_MEAN", "LINEAR"}, "BASELINE")
    if "ic_inference" in metrics:
        inf = metrics["ic_inference"]
        need(isinstance(inf, dict) and "method" in inf, "IC_INFERENCE")
        method = inf["method"]
        need(method in {"IID", "HAC", "BLOCK_BOOTSTRAP"}, "IC_INFERENCE")
        if method == "IID":
            need(set(inf) == {"method"}, "IC_INFERENCE_FIELDS")
        elif method == "HAC":
            need(set(inf) == {"method", "lags"}, "IC_INFERENCE_FIELDS")
            integer(inf["lags"], "IC_HAC_LAGS", low=1, high=252)
            # Consecutive period ICs share a target when the horizon spans more
            # than one period, so the series is autocorrelated to horizon - 1.
            overlap = max(0, int(val.get("target_horizon_days", 0)) - 1)
            need(inf["lags"] >= overlap, "IC_HAC_LAGS_TOO_SHORT_FOR_OVERLAP")
        else:
            need(set(inf) == {"method", "block_length", "draws"}, "IC_INFERENCE_FIELDS")
            integer(inf["block_length"], "IC_BLOCK_LENGTH", low=2, high=252)
            integer(inf["draws"], "IC_DRAWS", low=100, high=20000)
            need(inf["block_length"] >= max(2, int(val.get("target_horizon_days", 0))),
                 "IC_BLOCK_TOO_SHORT_FOR_OVERLAP")

    pit = exact(spec["point_in_time"], {"mode", "available_at", "decision_time"}, "POINT_IN_TIME")
    need(pit["mode"] in {"RETROSPECTIVE", "ENFORCED"}, "POINT_IN_TIME_MODE")
    if pit["mode"] == "ENFORCED":
        need(isinstance(pit["available_at"], str) and TERM.fullmatch(pit["available_at"]), "POINT_IN_TIME_COLUMN")
        iso_moment(pit["decision_time"], "POINT_IN_TIME_DECISION")
    else:
        need(pit["available_at"] is None and pit["decision_time"] is None, "POINT_IN_TIME_FIELDS")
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
    iso_moment(plan["created_at_utc"], "PLAN_CREATED")
    need(plan["authorises"] == [], "PLAN_AUTHORISES")
    return plan


def validate_result(result):
    need(isinstance(result, dict) and result.get("schema") == RESULT_SCHEMA, "RESULT_SCHEMA")
    need(isinstance(result.get("result_sha256"), str) and HEX.fullmatch(result["result_sha256"]), "RESULT_HASH")
    body = {k: v for k, v in result.items() if k not in {"result_sha256", "derived_at_utc"}}
    need(digest(body) == result["result_sha256"], "RESULT_CHANGED")
    need(result.get("authorises") == [], "RESULT_AUTHORISES")
    return result


# --- V002: point-in-time evaluation with a realised-target clock -------------

V002_BASELINES = {"TRAIN_MEAN", "ZERO", "PERSISTENCE", "LINEAR", "RIDGE",
                  "ONE_FEATURE_SORT", "EQUAL_WEIGHT_COMPOSITE"}
_V002_PARAMS = {
    "RIDGE": {"alpha"},
    "ELASTIC_NET": {"alpha", "l1_ratio"},
    "RANDOM_FOREST": {"n_estimators", "max_depth", "min_samples_leaf"},
    "EXTRA_TREES": {"n_estimators", "max_depth", "min_samples_leaf"},
    "GRADIENT_BOOSTING": {"max_iter", "learning_rate", "max_leaf_nodes"},
    "OLS": set(),
}


def _v002_model(model, fold_count):
    need(isinstance(model, dict), "MODEL: object required")
    need({"primary", "params"} <= set(model) <= {"primary", "params", "tuning", "per_fold"},
         "MODEL: unknown fields")
    primary = model["primary"]
    need(primary in _V002_PARAMS, "MODEL")
    allowed = _V002_PARAMS[primary]
    params = model["params"]
    need(isinstance(params, dict), "MODEL_PARAMS")
    need(set(params) <= allowed, f"MODEL_PARAMS_UNKNOWN:{sorted(set(params) - allowed)}")
    if "per_fold" in model:
        per_fold = model["per_fold"]
        need(isinstance(per_fold, list) and len(per_fold) == fold_count,
             "MODEL_PER_FOLD")
        for index, fold_params in enumerate(per_fold):
            need(isinstance(fold_params, dict), f"MODEL_PER_FOLD_{index}")
            need(set(fold_params) <= allowed,
                 f"MODEL_PER_FOLD_UNKNOWN:{index}:{sorted(set(fold_params) - allowed)}")
    if primary == "RIDGE" and "alpha" in params:
        number(params["alpha"], "RIDGE_ALPHA", low=1e-6, high=1e6)
    if primary == "ELASTIC_NET":
        if "alpha" in params:
            number(params["alpha"], "ENET_ALPHA", low=1e-6, high=1e6)
        if "l1_ratio" in params:
            number(params["l1_ratio"], "ENET_L1", low=0, high=1)
    if primary in {"RANDOM_FOREST", "EXTRA_TREES"}:
        if "n_estimators" in params:
            integer(params["n_estimators"], "RF_TREES", low=10, high=2000)
        if "max_depth" in params and params["max_depth"] is not None:
            integer(params["max_depth"], "RF_DEPTH", low=1, high=64)
        if "min_samples_leaf" in params:
            integer(params["min_samples_leaf"], "RF_LEAF", low=1, high=10000)
    if primary == "GRADIENT_BOOSTING":
        if "max_iter" in params:
            integer(params["max_iter"], "GB_ITER", low=10, high=2000)
        if "learning_rate" in params:
            number(params["learning_rate"], "GB_RATE", low=0.001, high=1.0)
        if "max_leaf_nodes" in params:
            integer(params["max_leaf_nodes"], "GB_LEAVES", low=2, high=255)
    tuning = model.get("tuning")
    need(not (tuning is not None and "per_fold" in model), "MODEL_SELECTION_AMBIGUOUS")
    if tuning is not None:
        exact(tuning, {"grid", "minimum_inner_periods"}, "TUNING")
        grid = tuning["grid"]
        need(isinstance(grid, dict) and grid, "TUNING_GRID")
        need(set(grid) <= allowed, f"TUNING_UNKNOWN:{sorted(set(grid) - allowed)}")
        count = 1
        for key, values in grid.items():
            need(isinstance(values, list) and 1 <= len(values) <= 16, "TUNING_VALUES")
            count *= len(values)
        need(count <= 32, "TUNING_TOO_MANY_CANDIDATES")
        integer(tuning["minimum_inner_periods"], "TUNING_INNER_PERIODS", low=1, high=2520)


def validate_spec_v002(spec):
    """The V002 contract makes the clocks explicit and the horizon mandatory.

    It does not reinterpret a V001 spec: a caller must opt in by schema.
    """
    exact(spec, {"schema", "evaluation_id", "fixture", "question", "dataset", "variables",
                 "sample", "validation", "model", "metrics", "point_in_time", "portfolio",
                 "notes"}, "SPEC")
    need(spec["schema"] == SPEC_SCHEMA_V002, "SPEC_SCHEMA")
    need(isinstance(spec["evaluation_id"], str) and ID.fullmatch(spec["evaluation_id"]),
         "EVALUATION_ID")
    need(spec["fixture"] in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "FIXTURE")
    text(spec["question"], "QUESTION")
    d = exact(spec["dataset"], {"path", "format", "sha256"}, "DATASET")
    text(d["path"], "DATASET_PATH")
    need(d["format"] in {"CSV", "JSONL", "PARQUET"}, "DATASET_FORMAT")
    need(isinstance(d["sha256"], str) and HEX.fullmatch(d["sha256"]), "DATASET_SHA256")

    v = exact(spec["variables"], {"time", "entity", "target", "features",
                                  "target_realised_at", "decision_at", "transform"},
              "VARIABLES")
    for key in ("time", "entity", "target", "target_realised_at"):
        need(isinstance(v[key], str) and TERM.fullmatch(v[key]), f"VARIABLE_{key.upper()}")
    need(isinstance(v["features"], list) and 1 <= len(v["features"]) <= 100, "FEATURES")
    need(all(isinstance(x, str) and TERM.fullmatch(x) for x in v["features"]), "FEATURE_NAME")
    need(len(set(v["features"])) == len(v["features"]), "FEATURES_DUPLICATE")
    need(v["target"] not in v["features"], "TARGET_IN_FEATURES")
    need(v["entity"] not in v["features"] and v["time"] not in v["features"],
         "IDENTIFIER_IN_FEATURES")
    need(v["target_realised_at"] not in v["features"], "REALISED_AT_IN_FEATURES")
    need(v["transform"] in {"NONE", "CROSS_SECTIONAL_RANK", "CROSS_SECTIONAL_ZSCORE"},
         "TRANSFORM")
    need(v["decision_at"] is None or (isinstance(v["decision_at"], str)
                                      and TERM.fullmatch(v["decision_at"])),
         "VARIABLE_DECISION_AT")

    s = exact(spec["sample"], {"min_train_rows", "min_test_rows"}, "SAMPLE")
    integer(s["min_train_rows"], "MIN_TRAIN_ROWS", low=10)
    integer(s["min_test_rows"], "MIN_TEST_ROWS", low=2)

    val = exact(spec["validation"], {"folds", "embargo_periods", "target_horizon_periods"},
                "VALIDATION")
    integer(val["embargo_periods"], "EMBARGO_PERIODS", low=0, high=2520)
    integer(val["target_horizon_periods"], "TARGET_HORIZON_PERIODS", low=1, high=2520)
    need(isinstance(val["folds"], list) and 2 <= len(val["folds"]) <= 36, "FOLDS")
    previous_start = previous_end = None
    for i, fold in enumerate(val["folds"]):
        exact(fold, {"train_start", "train_end", "test_start", "test_end"}, f"FOLD_{i}")
        train_start, train_end = iso(fold["train_start"], f"FOLD_{i}_TRAIN_START"), \
            iso(fold["train_end"], f"FOLD_{i}_TRAIN_END")
        test_start, test_end = iso(fold["test_start"], f"FOLD_{i}_TEST_START"), \
            iso(fold["test_end"], f"FOLD_{i}_TEST_END")
        need(train_start <= train_end < test_start <= test_end, f"FOLD_{i}_ORDER")
        need(previous_start is None or test_start > previous_start, f"FOLD_{i}_OVERLAP")
        need(previous_end is None or test_start > previous_end, f"FOLD_{i}_TEST_OVERLAP")
        previous_start, previous_end = test_start, test_end

    _v002_model(spec["model"], len(val["folds"]))

    metrics = spec["metrics"]
    need(isinstance(metrics, dict), "METRICS: object required")
    need({"primary", "minimum_ic", "minimum_skill", "baselines"} <= set(metrics)
         <= {"primary", "minimum_ic", "minimum_skill", "baselines", "ic_inference",
             "baseline_selection", "primary_baseline"},
         "METRICS")
    need(metrics["primary"] == "RANK_IC", "PRIMARY_METRIC")
    minimum_ic = number(metrics["minimum_ic"], "MINIMUM_IC", low=0, high=1)
    need(minimum_ic > 0, "MINIMUM_IC_POSITIVE")
    minimum_skill = number(metrics["minimum_skill"], "MINIMUM_SKILL", low=-1, high=1)
    need(minimum_skill > 0, "MINIMUM_SKILL_POSITIVE: a model must beat the baseline")
    baselines = metrics["baselines"]
    need(isinstance(baselines, list) and 2 <= len(baselines) <= 8, "BASELINES")
    need(all(isinstance(x, str) and x in V002_BASELINES for x in baselines), "BASELINE")
    need(len(set(baselines)) == len(baselines), "BASELINES_DUPLICATE")
    need("TRAIN_MEAN" in baselines, "BASELINE_TRAIN_MEAN_REQUIRED")
    need({"PERSISTENCE", "ZERO"} & set(baselines), "BASELINE_NAIVE_REQUIRED")
    selection = metrics.get("baseline_selection", "SAME_TEST_RMSE")
    need(selection in {"SAME_TEST_RMSE", "FIXED"}, "BASELINE_SELECTION")
    if selection == "FIXED":
        need(metrics.get("primary_baseline") in baselines, "BASELINE_PRIMARY")
    else:
        need("primary_baseline" not in metrics, "BASELINE_PRIMARY_UNUSED")
    if "ic_inference" in metrics:
        inf = metrics["ic_inference"]
        need(isinstance(inf, dict) and "method" in inf, "IC_INFERENCE")
        method = inf["method"]
        need(method in {"IID", "HAC", "BLOCK_BOOTSTRAP", "EWC"}, "IC_INFERENCE")
        if method == "IID":
            need(set(inf) == {"method"}, "IC_INFERENCE_FIELDS")
        elif method == "HAC":
            need(set(inf) == {"method", "lags"}, "IC_INFERENCE_FIELDS")
            integer(inf["lags"], "IC_HAC_LAGS", low=1, high=252)
            need(inf["lags"] >= val["target_horizon_periods"] - 1,
                 "IC_HAC_LAGS_TOO_SHORT_FOR_OVERLAP")
        elif method == "EWC":
            # The EWC bandwidth is derived from the series length; the only
            # declared field is the target overlap the bandwidth must cover.
            need(set(inf) == {"method", "overlap"}, "IC_INFERENCE_FIELDS")
            integer(inf["overlap"], "IC_EWC_OVERLAP", low=1, high=252)
            need(inf["overlap"] >= val["target_horizon_periods"] - 1,
                 "IC_EWC_OVERLAP_TOO_SHORT")
        else:
            need(set(inf) == {"method", "block_length", "draws"}, "IC_INFERENCE_FIELDS")
            integer(inf["block_length"], "IC_BLOCK_LENGTH", low=2, high=252)
            integer(inf["draws"], "IC_DRAWS", low=100, high=20000)
            need(inf["block_length"] >= val["target_horizon_periods"],
                 "IC_BLOCK_TOO_SHORT_FOR_OVERLAP")

    pit = exact(spec["point_in_time"], {"mode", "available_at", "decision_clock",
                                        "decision_time"}, "POINT_IN_TIME")
    need(pit["mode"] in {"RETROSPECTIVE", "ENFORCED"}, "POINT_IN_TIME_MODE")
    need(pit["decision_clock"] in {"ROW_CLOSE", "COLUMN"}, "DECISION_CLOCK")
    if pit["mode"] == "ENFORCED":
        need(isinstance(pit["available_at"], str) and TERM.fullmatch(pit["available_at"]),
             "POINT_IN_TIME_COLUMN")
    else:
        need(pit["available_at"] is None, "POINT_IN_TIME_FIELDS")
    if pit["decision_clock"] == "COLUMN":
        need(isinstance(v["decision_at"], str) and TERM.fullmatch(v["decision_at"]),
             "DECISION_COLUMN_REQUIRED")
    else:
        need(v["decision_at"] is None, "DECISION_COLUMN_UNUSED")
    if pit["decision_time"] is not None:
        iso_moment(pit["decision_time"], "POINT_IN_TIME_DECISION")
    need(pit["mode"] == "ENFORCED" or spec["fixture"] == "SYNTHETIC",
         "POINT_IN_TIME_REQUIRED: a non-synthetic fixture needs ENFORCED")

    portfolio = exact(spec["portfolio"], {"holding_periods"}, "PORTFOLIO")
    integer(portfolio["holding_periods"], "PORTFOLIO_HOLDING", low=1, high=2520)
    need(portfolio["holding_periods"] == val["target_horizon_periods"],
         "HORIZON_MISMATCH: the holding period must equal the target horizon")

    if spec["notes"] is not None:
        text(spec["notes"], "NOTES", limit=8000)
    return spec

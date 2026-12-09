"""Strict contract for one bounded adaptive research loop.

One owner confirmation binds every declared experiment, model variant, portfolio
variant, dataset and template. After that confirmation the loop makes its own
bounded choices; it never asks for another approval.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from src.research.spec import digest
from . import APPROVAL_SCHEMA, MANIFEST_SCHEMA, PLAN_SCHEMA

ID = re.compile(r"LOOP-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HID = re.compile(r"HYP-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HASH = re.compile(r"[0-9a-f]{64}")
MODELS = {"RIDGE", "ELASTIC_NET", "RANDOM_FOREST", "EXTRA_TREES", "GRADIENT_BOOSTING", "OLS"}
PORTFOLIO = {"side", "quantile", "gross", "rebalance_days", "weighting", "volatility_lookback"}


class LoopError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise LoopError(message)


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


def integer(value, where, *, low, high):
    need(type(value) is int and low <= value <= high, f"{where}: integer {low}..{high}")


def _file(root, value, where):
    need(isinstance(value, str) and value.strip(), f"{where}: path required")
    p = (Path(root) / value).resolve()
    need(p.is_file() and not p.is_symlink(), f"{where}: file missing")
    return p


def validate(manifest, root):
    root = Path(root).resolve()
    exact(manifest, {"schema", "loop_id", "question", "fixture", "dataset", "templates",
                     "experiments", "rules", "notes"}, "LOOP")
    need(manifest["schema"] == MANIFEST_SCHEMA, "LOOP_SCHEMA")
    need(isinstance(manifest["loop_id"], str) and ID.fullmatch(manifest["loop_id"]), "LOOP_ID")
    text(manifest["question"], "QUESTION")
    need(manifest["fixture"] in {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}, "FIXTURE")
    dataset = exact(manifest["dataset"], {"path", "format", "sha256"}, "DATASET")
    dataset["_path"] = str(_file(root, dataset["path"], "DATASET_PATH"))
    need(dataset["format"] == "CSV", "LOOP_DATASET_MUST_BE_CSV")
    need(isinstance(dataset["sha256"], str) and HASH.fullmatch(dataset["sha256"]), "DATASET_HASH")
    actual = hashlib.sha256(Path(dataset["_path"]).read_bytes()).hexdigest()
    need(actual == dataset["sha256"], "DATASET_HASH_MISMATCH")
    templates = exact(manifest["templates"], {"crucible", "whetstone", "temper"}, "TEMPLATES")
    for name in ("crucible", "whetstone", "temper"):
        templates[f"_{name}"] = str(_file(root, templates[name], f"{name.upper()}_TEMPLATE"))

    experiments = manifest["experiments"]
    need(isinstance(experiments, list) and 1 <= len(experiments) <= 100, "EXPERIMENTS")
    seen = set()
    for i, exp in enumerate(experiments):
        exact(exp, {"id", "rationale", "tags", "model_variants", "portfolio_variants",
                    "costs_variants"}, f"EXPERIMENT_{i}")
        need(isinstance(exp["id"], str) and HID.fullmatch(exp["id"]), f"EXPERIMENT_{i}_ID")
        need(exp["id"] not in seen, f"EXPERIMENT_{i}_DUPLICATE")
        seen.add(exp["id"])
        text(exp["rationale"], f"EXPERIMENT_{i}_RATIONALE", limit=2000)
        need(isinstance(exp["tags"], list) and len(exp["tags"]) <= 20
             and all(isinstance(x, str) and x.strip() and len(x) <= 60 for x in exp["tags"]),
             f"EXPERIMENT_{i}_TAGS")
        models = exp["model_variants"]
        need(isinstance(models, list) and 1 <= len(models) <= 16, f"EXPERIMENT_{i}_MODELS")
        for j, model in enumerate(models):
            exact(model, {"primary", "params", "tune"}, f"EXPERIMENT_{i}_MODEL_{j}")
            need(model["primary"] in MODELS, f"EXPERIMENT_{i}_MODEL_{j}_PRIMARY")
            need(isinstance(model["params"], dict), f"EXPERIMENT_{i}_MODEL_{j}_PARAMS")
            need(isinstance(model["tune"], dict), f"EXPERIMENT_{i}_MODEL_{j}_TUNE")
            need(all(isinstance(v, list) and 1 <= len(v) <= 16 for v in model["tune"].values()),
                 f"EXPERIMENT_{i}_MODEL_{j}_TUNE_VALUES")
        portfolios = exp["portfolio_variants"]
        need(isinstance(portfolios, list) and 1 <= len(portfolios) <= 16,
             f"EXPERIMENT_{i}_PORTFOLIOS")
        for j, portfolio in enumerate(portfolios):
            exact(portfolio, PORTFOLIO, f"EXPERIMENT_{i}_PORTFOLIO_{j}")
        costs = exp["costs_variants"]
        need(isinstance(costs, list) and 1 <= len(costs) <= 16, f"EXPERIMENT_{i}_COSTS")
        for j, cost in enumerate(costs):
            exact(cost, {"commission_bps", "slippage_bps", "short_borrow_bps_per_year"},
                  f"EXPERIMENT_{i}_COST_{j}")
            need(all(type(v) in (int, float) and not isinstance(v, bool) and v >= 0
                     for v in cost.values()), f"EXPERIMENT_{i}_COST_{j}_VALUE")

    rules = exact(manifest["rules"], {"max_experiments", "max_stage_runs", "maximum_pbo",
                                      "pbo_blocks", "max_signal_age_days", "min_inner_periods",
                                      "stop_on_candidate", "require_jev"}, "RULES")
    integer(rules["max_experiments"], "MAX_EXPERIMENTS", low=1, high=100)
    integer(rules["max_stage_runs"], "MAX_STAGE_RUNS", low=1, high=300)
    need(type(rules["maximum_pbo"]) in (int, float) and not isinstance(rules["maximum_pbo"], bool)
         and 0 <= rules["maximum_pbo"] <= 1, "MAXIMUM_PBO")
    integer(rules["pbo_blocks"], "PBO_BLOCKS", low=4, high=16)
    need(rules["pbo_blocks"] % 2 == 0, "PBO_BLOCKS_EVEN")
    integer(rules["max_signal_age_days"], "MAX_SIGNAL_AGE", low=1, high=60)
    integer(rules["min_inner_periods"], "MIN_INNER_PERIODS", low=1, high=100)
    need(type(rules["stop_on_candidate"]) is bool, "STOP_ON_CANDIDATE")
    need(type(rules["require_jev"]) is bool, "REQUIRE_JEV")
    if manifest["notes"] is not None:
        text(manifest["notes"], "NOTES", limit=8000)
    manifest["_sha256"] = digest({k: v for k, v in manifest.items() if not k.startswith("_")})
    return manifest


def plan(manifest):
    body = {
        "schema": PLAN_SCHEMA,
        "loop_id": manifest["loop_id"],
        "manifest_sha256": manifest["_sha256"],
        "dataset_sha256": manifest["dataset"]["sha256"],
        "template_sha256": {
            name: hashlib.sha256(Path(manifest["templates"][f"_{name}"]).read_bytes()).hexdigest()
            for name in ("crucible", "whetstone", "temper")
        },
        "experiment_ids": [x["id"] for x in manifest["experiments"]],
        "rules": manifest["rules"],
        "authorises": [],
    }
    body["plan_sha256"] = digest(body)
    return body


def validate_approval(value, plan_value):
    exact(value, {"schema", "loop_id", "plan_sha256", "owner", "confirmed_at_utc", "authorises"},
          "APPROVAL")
    need(value["schema"] == APPROVAL_SCHEMA, "APPROVAL_SCHEMA")
    need(value["loop_id"] == plan_value["loop_id"], "APPROVAL_LOOP")
    need(value["plan_sha256"] == plan_value["plan_sha256"], "APPROVAL_PLAN")
    text(value["owner"], "APPROVAL_OWNER", limit=200)
    need(value["authorises"] == [], "APPROVAL_AUTHORISES")
    return value


def clean(manifest):
    out = {k: v for k, v in manifest.items() if not k.startswith("_")}
    out["dataset"] = {k: v for k, v in out["dataset"].items() if not k.startswith("_")}
    out["templates"] = {k: v for k, v in out["templates"].items() if not k.startswith("_")}
    return out

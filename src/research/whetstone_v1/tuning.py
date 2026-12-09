"""Bounded, training-only hyperparameter selection.

The outer test window is never inspected. For each outer fold, the training
rows are split again in time. A candidate is scored only on that inner holdout.
The winning configuration is then used for the ordinary outer evaluation.
"""
from __future__ import annotations

import copy
import itertools
from datetime import timedelta

import numpy as np

from src.research.crucible_v1.data import load_table
from .contract import need, validate_spec
from . import engine as E

MAX_CANDIDATES = 32


def candidates(model, grid):
    """Expand a strict parameter grid. Order is deterministic."""
    need(isinstance(grid, dict), "TUNING_GRID")
    unknown = set(grid) - set(model.get("params", {})) - set(_allowed(model["primary"]))
    need(not unknown, f"TUNING_UNKNOWN:{sorted(unknown)}")
    keys = sorted(grid)
    values = [grid[key] for key in keys]
    need(all(isinstance(v, list) and 1 <= len(v) <= 16 for v in values), "TUNING_VALUES")
    out = []
    for combination in itertools.product(*values):
        params = dict(model.get("params", {}))
        params.update(dict(zip(keys, combination)))
        out.append(params)
        need(len(out) <= MAX_CANDIDATES, "TUNING_TOO_MANY_CANDIDATES")
    return out or [dict(model.get("params", {}))]


def _allowed(primary):
    return {
        "RIDGE": {"alpha"},
        "ELASTIC_NET": {"alpha", "l1_ratio"},
        "RANDOM_FOREST": {"n_estimators", "max_depth", "min_samples_leaf"},
        "EXTRA_TREES": {"n_estimators", "max_depth", "min_samples_leaf"},
        "GRADIENT_BOOSTING": {"max_iter", "learning_rate", "max_leaf_nodes"},
        "OLS": set(),
    }[primary]


def _spec_with(spec, params):
    value = copy.deepcopy(spec)
    value["model"]["params"] = dict(params)
    validate_spec(value)
    return value


def _score(spec, rows, minimum_periods):
    from src.research.crucible_v1.data import as_moment
    scores, periods = [], 0
    for index, fold in enumerate(spec["validation"]["folds"]):
        train = [r for r in rows if fold["train_start"] <= r.when.isoformat() <= fold["train_end"]]
        if spec["point_in_time"]["mode"] == "ENFORCED":
            decision = as_moment(fold["test_start"] + "T00:00:00+00:00", f"TUNING_FOLD_{index}_DECISION")
            train = [r for r in train if r.available <= decision]
        dates = sorted({r.when for r in train})
        need(len(dates) >= 4, f"TUNING_FOLD_{index}_TOO_SHORT")
        split = max(1, int(len(dates) * 0.8))
        validation_dates = dates[split:]
        need(validation_dates, f"TUNING_FOLD_{index}_NO_INNER_VALIDATION")
        cutoff = validation_dates[0] - timedelta(days=spec["validation"]["embargo_days"] + 1)
        inner_train = [r for r in train if r.when <= cutoff]
        inner_test = [r for r in train if r.when >= validation_dates[0]]
        if spec["point_in_time"]["mode"] == "ENFORCED":
            inner_decision = as_moment(validation_dates[0].isoformat() + "T00:00:00+00:00",
                                       f"TUNING_FOLD_{index}_INNER_DECISION")
            inner_train = [r for r in inner_train if r.available <= inner_decision]
            inner_test = [r for r in inner_test if r.available <= inner_decision]
        need(len(inner_train) >= spec["sample"]["min_train_rows"], f"TUNING_FOLD_{index}_TRAIN_TOO_SMALL")
        need(len(inner_test) >= spec["sample"]["min_test_rows"], f"TUNING_FOLD_{index}_TEST_TOO_SMALL")
        x_train = np.asarray([r.features for r in inner_train], dtype=float)
        y_train = np.asarray([r.target for r in inner_train], dtype=float)
        x_test = np.asarray([r.features for r in inner_test], dtype=float)
        model = E._model(spec)
        model.fit(x_train, y_train)
        predictions = np.asarray(model.predict(x_test), dtype=float)
        need(np.all(np.isfinite(predictions)), f"TUNING_FOLD_{index}_NONFINITE")
        ic = E._period_ic(inner_test, predictions.tolist())
        periods += len(ic)
        if ic:
            scores.append(float(np.mean([item["ic"] for item in ic])))
    need(periods >= minimum_periods, "TUNING_INSUFFICIENT_PERIODS")
    return float(np.mean(scores)) if scores else None, periods


def tune(spec, dataset, grid, *, minimum_periods=2):
    """Choose one configuration using only each outer fold's training rows."""
    validate_spec(spec)
    table = load_table(dataset, spec["dataset"]["format"])
    need(table.source["sha256"] == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    rows = E._rows(table, spec)
    parameter_sets = candidates(spec["model"], grid)
    scored = []
    for index, params in enumerate(parameter_sets):
        candidate_spec = _spec_with(spec, params)
        score, periods = _score(candidate_spec, rows, minimum_periods)
        scored.append({"index": index, "params": params, "mean_inner_rank_ic": score,
                       "inner_periods": periods})
    usable = [x for x in scored if x["mean_inner_rank_ic"] is not None]
    need(usable, "TUNING_NO_USABLE_CANDIDATE")
    best = max(usable, key=lambda x: (x["mean_inner_rank_ic"], -x["index"]))
    return {
        "schema": "WHETSTONE_TUNING_V001",
        "basis": "OUTER_TRAIN_ONLY_INNER_TIME_SPLIT",
        "outer_test_used": False,
        "candidates": scored,
        "chosen": best["params"],
        "maximum_candidates": MAX_CANDIDATES,
        "authorises": [],
    }

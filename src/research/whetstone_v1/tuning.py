"""Bounded, training-only hyperparameter selection.

The outer test window is never inspected. For each outer fold, the training
rows are split again in time. A candidate is scored only on that inner holdout,
and each outer fold selects its own configuration. A later training window can
overlap an earlier test window, so a single global selection could contaminate
the earlier evaluation.
"""
from __future__ import annotations

import copy
import itertools
from datetime import date, timedelta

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
    value["model"].pop("per_fold", None)
    validate_spec(value)
    return value


def _score(spec, rows, minimum_periods, only_index=None):
    from src.research.crucible_v1.data import as_moment
    scores, periods, purged_total = [], 0, 0
    v2 = spec.get("schema") == "WHETSTONE_EVALUATION_SPEC_V002"
    horizon = spec["validation"].get("target_horizon_periods" if v2 else "target_horizon_days", 0)
    embargo = spec["validation"].get("embargo_periods" if v2 else "embargo_days", 0)
    for index, fold in enumerate(spec["validation"]["folds"]):
        if only_index is not None and index != only_index:
            continue
        train = [r for r in rows if fold["train_start"] <= r.when.isoformat() <= fold["train_end"]]
        if spec["point_in_time"]["mode"] == "ENFORCED":
            decision = as_moment(fold["test_start"] + "T00:00:00+00:00", f"TUNING_FOLD_{index}_DECISION")
            train = [r for r in train if r.available <= decision]
        # An inner row whose target window reaches the outer test start would let
        # that outer test period choose the parameters. The outer engine purges
        # these rows; tuning must apply the same rule before it splits.
        if horizon:
            outer_start = date.fromisoformat(fold["test_start"])
            before = len(train)
            if v2:
                train = [r for r in train if r.realised.date() < outer_start]
            else:
                train = [r for r in train if r.when + timedelta(days=horizon) < outer_start]
            purged_total += before - len(train)
        dates = sorted({r.when for r in train})
        need(len(dates) >= 4, f"TUNING_FOLD_{index}_TOO_SHORT")
        split = max(1, int(len(dates) * 0.8))
        validation_dates = dates[split:]
        need(validation_dates, f"TUNING_FOLD_{index}_NO_INNER_VALIDATION")
        gap = embargo + horizon + 1
        if v2:
            # A V002 embargo is counted in periods, not calendar days.
            start_index = dates.index(validation_dates[0])
            cutoff = dates[max(0, start_index - gap)]
        else:
            cutoff = validation_dates[0] - timedelta(days=gap)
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
        model = E._model(spec, index)
        model.fit(x_train, y_train)
        predictions = np.asarray(model.predict(x_test), dtype=float)
        need(np.all(np.isfinite(predictions)), f"TUNING_FOLD_{index}_NONFINITE")
        ic = E._period_ic(inner_test, predictions.tolist())
        periods += len(ic)
        if ic:
            scores.append(float(np.mean([item["ic"] for item in ic])))
    need(periods >= minimum_periods, "TUNING_INSUFFICIENT_PERIODS")
    return (float(np.mean(scores)) if scores else None), periods, purged_total


def tune(spec, dataset, grid, *, minimum_periods=2):
    """Choose one configuration for each outer fold from that fold's training rows.

    A later training window can overlap an earlier test window. Choosing one
    global configuration would let that later data influence the earlier
    evaluation. Each fold therefore gets its own selection.
    """
    validate_spec(spec)
    v2 = spec.get("schema") == "WHETSTONE_EVALUATION_SPEC_V002"
    horizon = spec["validation"].get("target_horizon_periods" if v2 else "target_horizon_days", 0)
    embargo = spec["validation"].get("embargo_periods" if v2 else "embargo_days", 0)
    table = load_table(dataset, spec["dataset"]["format"])
    need(table.source["sha256"] == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    if spec.get("schema") == "WHETSTONE_EVALUATION_SPEC_V002":
        from . import engine_v2 as E2
        rows = E2._rows(table, spec)
    else:
        rows = E._rows(table, spec)
    parameter_sets = candidates(spec["model"], grid)
    fold_count = len(spec["validation"]["folds"])
    scored = [{"index": index, "params": params, "fold_scores": [],
               "mean_inner_rank_ic": None, "inner_periods": 0}
              for index, params in enumerate(parameter_sets)]
    chosen_by_fold, chosen_index_by_fold = [], []
    for fold_index in range(fold_count):
        fold_scores = []
        for candidate in scored:
            candidate_spec = _spec_with(spec, candidate["params"])
            score, periods, purged = _score(candidate_spec, rows, minimum_periods,
                                            only_index=fold_index)
            candidate["fold_scores"].append(score)
            candidate["inner_periods"] += periods
            candidate["outer_purged_rows"] = candidate.get("outer_purged_rows", 0) + purged
            fold_scores.append(score)
        usable = [index for index, score in enumerate(fold_scores) if score is not None]
        need(usable, f"TUNING_FOLD_{fold_index}_NO_USABLE_CANDIDATE")
        best_index = max(usable, key=lambda index: (fold_scores[index], -index))
        chosen_by_fold.append(dict(parameter_sets[best_index]))
        chosen_index_by_fold.append(best_index)
    for candidate in scored:
        usable_scores = [x for x in candidate["fold_scores"] if x is not None]
        candidate["mean_inner_rank_ic"] = float(np.mean(usable_scores)) if usable_scores else None
    return {
        "schema": "WHETSTONE_TUNING_V001",
        "basis": "PER_OUTER_FOLD_TRAIN_ONLY_INNER_TIME_SPLIT",
        "outer_test_used": False,
        "candidates": scored,
        "chosen": chosen_by_fold[0],
        "chosen_by_fold": chosen_by_fold,
        "chosen_index_by_fold": chosen_index_by_fold,
        "maximum_candidates": MAX_CANDIDATES,
        "inner_purge_days": embargo + horizon + 1,
        "inner_purge_unit": "PERIODS" if v2 else "DAYS",
        "outer_purge_by_target_horizon": True,
        "authorises": [],
    }

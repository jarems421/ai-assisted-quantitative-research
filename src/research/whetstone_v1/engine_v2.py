"""Whetstone V002: per-row point-in-time evaluation.

The V001 engine is kept unchanged so a frozen V001 result still reproduces.
V002 adds four things the audit requires:

- a per-row decision clock, so every test date is evaluated from the
  information available at that date (S07-F01);
- a purge on the panel's realised-target timestamp, not calendar days
  (S07-F02);
- a positive skill floor and a positive IC floor, so a model that is worse
  than its baseline cannot be called supported (S07-F03);
- a declared target horizon that must equal the portfolio holding period
  (S07-F04), plus a baseline suite and a tie-safe spread (S07-F05/F07).

The realisation clock is supplied data. A wrong clock is not detected here,
and the result says so.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from datetime import datetime, time, timezone

import numpy as np

from src.research.crucible_v1.data import (as_date, as_moment, as_number, as_text,
                                           load_table, require_columns)
from .contract import need
from . import engine as E

MINIMUM_TEST_DATES = 36


@dataclass
class Row:
    when: object
    entity: str
    target: float
    features: list
    available: object
    realised: object
    decision: object


def _rows(table, spec):
    v, pit = spec["variables"], spec["point_in_time"]
    required = [v["time"], v["entity"], v["target"], *v["features"], v["target_realised_at"]]
    if pit["mode"] == "ENFORCED":
        required.append(pit["available_at"])
    if pit["decision_clock"] == "COLUMN":
        required.append(v["decision_at"])
    require_columns(table, required, "DATASET_COLUMNS")
    rows, seen = [], set()
    for i in range(table.n):
        when = as_date(table.columns[v["time"]][i], f"TIME_ROW_{i}")
        entity = as_text(table.columns[v["entity"]][i], f"ENTITY_ROW_{i}")
        target = as_number(table.columns[v["target"]][i], f"TARGET_ROW_{i}")
        need(when is not None and entity is not None and target is not None, f"MISSING_ROW_{i}")
        features = [as_number(table.columns[name][i], f"FEATURE_{name}_ROW_{i}")
                    for name in v["features"]]
        need(all(x is not None for x in features), f"MISSING_FEATURE_ROW_{i}")
        raw_realised = table.columns[v["target_realised_at"]][i]
        try:
            realised = as_moment(raw_realised, f"REALISED_ROW_{i}")
        except ValueError:
            # A V003 panel names the realisation date, not a timestamp. Treat a
            # date-only clock as that date's UTC close; it is the conservative
            # end of the day and keeps the purge from firing early.
            day = as_date(raw_realised, f"REALISED_ROW_{i}")
            need(day is not None, f"MISSING_REALISED_ROW_{i}")
            realised = datetime.combine(day, time(23, 59), tzinfo=timezone.utc)
        available = None
        if pit["mode"] == "ENFORCED":
            available = as_moment(table.columns[pit["available_at"]][i],
                                  f"AVAILABLE_ROW_{i}")
            need(available is not None, f"MISSING_AVAILABLE_ROW_{i}")
        if pit["decision_clock"] == "COLUMN":
            decision = as_moment(table.columns[v["decision_at"]][i], f"DECISION_ROW_{i}")
            need(decision is not None, f"MISSING_DECISION_ROW_{i}")
        else:
            # Row close. The row's own date is the decision, never the fold start.
            decision = datetime.combine(when, time(23, 59), tzinfo=timezone.utc)
        if available is not None:
                    need(available <= decision,
             f"ROW_AVAILABLE_AFTER_DECISION_{i}: a feature cannot be used before it exists")
        if realised <= decision:
            # A row whose target closed before the declared decision is not a
            # forward observation. A confirmation panel carries earlier history
            # as context; it is skipped, never fitted as if it were forward.
            continue
        key = (when, entity)
        need(key not in seen, f"DUPLICATE_TIME_ENTITY_ROW_{i}")
        seen.add(key)
        rows.append(Row(when, entity, target, features, available, realised, decision))
    rows.sort(key=lambda r: (r.when, r.entity))
    return rows


def _transform(rows, kind):
    """Apply a declared per-date transform. A date's cross-section is contemporaneous."""
    if kind == "NONE":
        return
    from scipy.stats import rankdata
    grouped = {}
    for row in rows:
        grouped.setdefault(row.when, []).append(row)
    for group in grouped.values():
        matrix = np.asarray([r.features for r in group], dtype=float)
        for j in range(matrix.shape[1]):
            column = matrix[:, j]
            if kind == "CROSS_SECTIONAL_RANK":
                matrix[:, j] = rankdata(column) / (len(group) + 1)
            else:
                sd = float(np.std(column))
                matrix[:, j] = ((column - float(np.mean(column))) / sd) if sd > 0 else 0.0
        for row, values in zip(group, matrix):
            row.features = [float(x) for x in values]


def _fit(spec, params, train):
    clone = copy.deepcopy(spec)
    clone["model"] = {"primary": spec["model"]["primary"], "params": dict(params)}
    model = E._model(clone, 0)
    x = np.asarray([r.features for r in train], dtype=float)
    y = np.asarray([r.target for r in train], dtype=float)
    need(np.all(np.isfinite(x)) and np.all(np.isfinite(y)), "TRAIN_NONFINITE")
    model.fit(x, y)
    return model


def _candidates(spec):
    model = spec["model"]
    tuning = model.get("tuning")
    if tuning is None:
        return [dict(model["params"])]
    import itertools
    keys = sorted(tuning["grid"])
    out = []
    for combination in itertools.product(*(tuning["grid"][key] for key in keys)):
        params = dict(model["params"])
        params.update(dict(zip(keys, combination)))
        out.append(params)
        need(len(out) <= 32, "TUNING_TOO_MANY_CANDIDATES")
    return out


def _tune(spec, train, fold_index):
    """Select one configuration from this fold's training rows only."""
    tuning = spec["model"].get("tuning")
    if tuning is None:
        return dict(spec["model"]["params"]), None
    dates = sorted({r.when for r in train})
    need(len(dates) >= 4, f"TUNING_FOLD_{fold_index}_TOO_SHORT")
    split = max(1, int(len(dates) * 0.8))
    validation_dates = dates[split:]
    need(validation_dates, f"TUNING_FOLD_{fold_index}_NO_INNER_VALIDATION")
    start = validation_dates[0]
    inner_test = [r for r in train if r.when >= start]
    inner_first = min(r.decision for r in inner_test)
    inner_train = [r for r in train if r.when < start and r.realised < inner_first]
    need(len(inner_train) >= spec["sample"]["min_train_rows"],
         f"TUNING_FOLD_{fold_index}_TRAIN_TOO_SMALL")
    need(len(inner_test) >= spec["sample"]["min_test_rows"],
         f"TUNING_FOLD_{fold_index}_TEST_TOO_SMALL")
    scores, records = [], []
    for index, params in enumerate(_candidates(spec)):
        model = _fit(spec, params, inner_train)
        prediction = np.asarray(model.predict(
            np.asarray([r.features for r in inner_test], dtype=float)), dtype=float)
        ic = E._period_ic(inner_test, prediction.tolist())
        score = float(np.mean([item["ic"] for item in ic])) if ic else None
        records.append({"index": index, "params": params,
                        "inner_periods": len(ic), "mean_inner_rank_ic": score})
        if len(ic) >= tuning["minimum_inner_periods"]:
            scores.append(score)
        else:
            scores.append(None)
    usable = [i for i, score in enumerate(scores) if score is not None]
    need(usable, f"TUNING_FOLD_{fold_index}_NO_USABLE_CANDIDATE")
    best = max(usable, key=lambda i: (scores[i], -i))
    return dict(records[best]["params"]), {
        "basis": "PER_OUTER_FOLD_TRAIN_ONLY_INNER_TIME_SPLIT",
        "outer_test_used": False,
        "chosen_index_by_fold": {str(fold_index): best},
        "candidates": records,
        "inner_purge": "PANEL_TARGET_REALISED_AT_BEFORE_FIRST_INNER_DECISION",
    }


def _fold_parameters(spec, train, fold_index):
    """Use the one declared tuning route for this fold.

    A supplied ``per_fold`` vector is an external, already selected parameter
    set. It must be used verbatim; silently replacing it with the global
    ``params`` would make the recorded tuning receipt false. Internal tuning is
    used only when no vector is supplied.
    """
    model = spec["model"]
    if "per_fold" in model:
        return dict(model["per_fold"][fold_index]), None, "DECLARED_PER_FOLD"
    params, tuning = _tune(spec, train, fold_index)
    return params, tuning, ("INTERNAL_TRAINING_TUNING" if tuning is not None else "FIXED")


def _demean(rows, values):
    """Remove the common return (or score) separately at each decision."""
    groups = {}
    for index, row in enumerate(rows):
        groups.setdefault(row.when, []).append(index)
    result = np.array(values, dtype=float, copy=True)
    for indices in groups.values():
        result[indices] -= result[indices].mean()
    return result


def _return_scale(train, scores, returns, test_scores):
    # Direction is fixed by training IC. Fit only magnitude on training data.
    x = _demean(train, scores)
    y = _demean(train, returns)
    norm = x @ x
    return test_scores * (max(0.0, float(x @ y / norm)) if norm else 0.0)


def _baseline(kind, train, test, names):
    x_train = np.asarray([r.features for r in train], dtype=float)
    y_train = np.asarray([r.target for r in train], dtype=float)
    x_test = np.asarray([r.features for r in test], dtype=float)
    if kind == "TRAIN_MEAN":
        return np.full(len(test), float(np.mean(y_train)))
    if kind == "ZERO":
        return np.zeros(len(test))
    if kind == "PERSISTENCE":
        last, mean = {}, float(np.mean(y_train))
        for row in sorted(train, key=lambda r: r.decision):
            last[row.entity] = row.target
        return np.asarray([last.get(row.entity, mean) for row in test], dtype=float)
    if kind == "LINEAR":
        from sklearn.linear_model import LinearRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        model = make_pipeline(StandardScaler(), LinearRegression())
    elif kind == "RIDGE":
        from sklearn.linear_model import Ridge
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        model = make_pipeline(StandardScaler(), Ridge(alpha=1.0, random_state=0))
    elif kind == "ONE_FEATURE_SORT":
        means = []
        for j in range(x_train.shape[1]):
            ic = E._period_ic(train, x_train[:, j].tolist())
            means.append(float(np.mean([item["ic"] for item in ic])) if ic else 0.0)
        best = int(np.argmax(np.abs(means))) if means else 0
        sign = 1.0 if (means[best] if means else 0.0) >= 0 else -1.0
        return _return_scale(train, sign * x_train[:, best], y_train, sign * x_test[:, best])
    else:  # EQUAL_WEIGHT_COMPOSITE
        signs = []
        for j in range(x_train.shape[1]):
            ic = E._period_ic(train, x_train[:, j].tolist())
            value = float(np.mean([item["ic"] for item in ic])) if ic else 0.0
            signs.append(1.0 if value >= 0 else -1.0)
        mean = np.mean(x_train, axis=0)
        sd = np.std(x_train, axis=0)
        sd = np.where(sd > 0, sd, 1.0)
        z = (x_test - mean) / sd
        weights = np.asarray(signs, dtype=float) / max(1, len(signs))
        return _return_scale(train, ((x_train - mean) / sd) @ weights, y_train, z @ weights)
    model.fit(x_train, y_train)
    return np.asarray(model.predict(x_test), dtype=float)


def _spread(rows, predictions):
    """Top-minus-bottom quintile, ordered by prediction then entity.

    The target never breaks a tie. A date with fewer than two distinct
    predictions is skipped, so a constant prediction cannot produce a spread.
    """
    grouped = {}
    for row, prediction in zip(rows, predictions):
        grouped.setdefault(row.when, []).append((float(prediction), row.entity, row.target))
    values, skipped = [], 0
    for when in sorted(grouped):
        points = sorted(grouped[when], key=lambda x: (x[0], x[1]))
        if len(points) < 10 or len({x[0] for x in points}) < 2:
            skipped += 1
            continue
        k = max(1, len(points) // 5)
        low = sum(x[2] for x in points[:k]) / k
        high = sum(x[2] for x in points[-k:]) / k
        values.append(high - low)
    dates = len(grouped)
    return {"dates": len(values), "skipped_tied_dates": skipped,
            "mean_top_bottom_quintile": float(np.mean(values)) if values else None,
            "hit_rate": float(np.mean([v > 0 for v in values])) if values else None,
            "tie_fraction": (skipped / dates) if dates else None,
            "note": "Gross diagnostic only. Order is prediction, then entity; the target never breaks a tie."}


def _significance(metrics, spec):
    inference = spec["metrics"].get("ic_inference")
    if inference is None:
        return metrics["ic_t_stat"] is not None and metrics["ic_t_stat"] > 2
    if inference["method"] == "IID":
        return metrics["ic_t_stat"] is not None and metrics["ic_t_stat"] > 2
    if inference["method"] == "EWC":
        # The calibrated EWC test is the only admitted classification test in
        # V002. Its own persistence and period gates are applied in _classify.
        return (metrics.get("ic_p_value_ewc") is not None
                and metrics["ic_p_value_ewc"] < 0.05
                and (metrics["mean_rank_ic"] or 0) > 0)
    if inference["method"] == "HAC":
        return (metrics.get("ic_p_value_hac") is not None
                and metrics["ic_p_value_hac"] < 0.05
                and (metrics["mean_rank_ic"] or 0) > 0)
    return (metrics.get("ic_p_value_block") is not None
            and metrics["ic_p_value_block"] < 0.05
            and (metrics["mean_rank_ic"] or 0) > 0)


def _paired_difference(ic_model, ic_baseline):
    """Paired model-minus-baseline IC on the same decision dates.

    The primary test asks whether the model's IC is positive. This asks whether
    its advantage over the strongest baseline is itself supported. A constant
    baseline has no cross-sectional IC, so the model IC against zero is the
    honest paired series for it.
    """
    left = {item["date"]: item["ic"] for item in ic_model}
    right = {item["date"]: item["ic"] for item in ic_baseline}
    dates = sorted(set(left) & set(right))
    # A baseline with no cross-sectional IC on these dates cannot supply a
    # paired incremental comparison. Model IC against zero is the primary test,
    # not evidence that the model beats a baseline.
    if len(dates) < max(2, len(left) // 2):
        return {"periods": len(dates), "mean": None, "p_value": None,
                "resolution": "UNRESOLVED_INSUFFICIENT_PERIODS",
                "basis": "NO_SHARED_CROSS_SECTIONAL_BASELINE",
                "significant": False}
    diffs = [left[when] - right[when] for when in dates]
    if len(diffs) < 2:
        return {"periods": len(diffs), "mean": None, "p_value": None,
                "resolution": "UNRESOLVED_INSUFFICIENT_PERIODS", "basis": "PAIRED_SAME_DATES",
                "significant": False}
    mean = float(np.mean(diffs))
    result = {"periods": len(diffs), "mean": mean, "basis": "PAIRED_SAME_DATES",
              "method": "EWC", "p_value": None,
              "resolution": "UNRESOLVED_INSUFFICIENT_PERIODS"}
    if len(diffs) >= 24:
        from src.research.lab_v1 import inference_v2 as I2
        try:
            value = I2.classify(diffs, declared_minimum_effect=0.0, overlap=0)
        except ValueError:
            return result
        result.update({"p_value": value["p_value"], "resolution": value["resolution"],
                       "significant": bool(value["significant"]),
                       "se": value.get("se"), "method": "EWC"})
    return result


def _classify(metrics):
    if metrics["ic_periods"] < MINIMUM_TEST_DATES:
        return "UNRESOLVED_INSUFFICIENT_PERIODS"
    # The EWC method refuses to classify a short or highly persistent series.
    # That refusal is the result; it is not converted into "no skill".
    if metrics.get("ic_ewc_resolution") == "UNRESOLVED_INSUFFICIENT_PERIODS":
        return "UNRESOLVED_INSUFFICIENT_PERIODS"
    if metrics.get("ic_ewc_resolution") == "UNRESOLVED_HIGH_PERSISTENCE":
        return "UNRESOLVED_HIGH_PERSISTENCE"
    if not metrics["ic_inference_significant"]:
        return "NO_INCREMENTAL_SKILL"
    paired = metrics.get("paired_ic_difference") or {}
    if paired.get("basis") != "PAIRED_SAME_DATES":
        return "UNRESOLVED_INSUFFICIENT_PERIODS"
    if paired.get("resolution") == "UNRESOLVED_HIGH_PERSISTENCE":
        return "UNRESOLVED_HIGH_PERSISTENCE"
    if paired.get("resolution") == "UNRESOLVED_INSUFFICIENT_PERIODS":
        return "UNRESOLVED_INSUFFICIENT_PERIODS"
    if paired.get("resolution") != "SUPPORTED_ASSOCIATION" or paired.get("significant") is not True:
        return "NO_INCREMENTAL_SKILL"
    if (metrics["mean_rank_ic"] is not None
            and metrics["mean_rank_ic"] >= metrics["minimum_ic"]
            and metrics["skill_vs_baseline"] is not None
            and metrics["skill_vs_baseline"] >= metrics["minimum_skill"]):
        return "INCREMENTAL_SKILL_SUPPORTED"
    return "NO_INCREMENTAL_SKILL"


def _diagnostics(spec, models, names, ic):
    tops, vectors = [], []
    for model in models:
        importance = E._importance(model, names)
        rows = importance.get("rows", [])
        tops.append(rows[0]["feature"] if rows else None)
        vectors.append({row["feature"]: row["value"] for row in rows})
    stability = {"top_features_by_fold": tops,
                 "top_feature_stability": (tops.count(tops[0]) / len(tops))
                 if tops and tops[0] is not None else None}
    correlations = []
    from scipy.stats import spearmanr
    for left, right in zip(vectors, vectors[1:]):
        common = sorted(set(left) & set(right))
        if len(common) < 2:
            continue
        rho = spearmanr([left[x] for x in common], [right[x] for x in common]).statistic
        if rho is not None and math.isfinite(float(rho)):
            correlations.append(float(rho))
    stability["fold_rank_correlation"] = (float(np.mean(correlations)) if correlations else None)
    dates = sorted({x["date"] for x in ic})
    regime = {"basis": "MEDIAN_TEST_DATE_SPLIT", "before": None, "after": None,
              "note": "Descriptive only; not a regime test or a causal claim."}
    if len(dates) >= 2:
        cut = dates[len(dates) // 2]
        before = [x["ic"] for x in ic if x["date"] < cut]
        after = [x["ic"] for x in ic if x["date"] >= cut]
        regime["split_date"] = cut
        regime["before"] = float(np.mean(before)) if before else None
        regime["after"] = float(np.mean(after)) if after else None
    return {"stability": stability, "regime": regime,
            "transform": spec["variables"]["transform"]}


def evaluate(spec, dataset):
    table = load_table(dataset, spec["dataset"]["format"])
    need(table.source["sha256"] == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    rows = _rows(table, spec)
    _transform(rows, spec["variables"]["transform"])
    names = spec["variables"]["features"]
    horizon = spec["validation"]["target_horizon_periods"]
    embargo = spec["validation"]["embargo_periods"]
    panel_dates = sorted({r.when for r in rows})
    fold_results, pooled_rows, pooled_prediction = [], [], []
    baselines = spec["metrics"]["baselines"]
    pooled_baseline = {kind: [] for kind in baselines}
    models, fold_importance = [], []
    fold_baseline_preds, fold_targets = [], []
    tuning_by_fold = {}
    for index, fold in enumerate(spec["validation"]["folds"]):
        train = [r for r in rows if fold["train_start"] <= r.when.isoformat() <= fold["train_end"]]
        test = [r for r in rows if fold["test_start"] <= r.when.isoformat() <= fold["test_end"]]
        need(test, f"FOLD_{index}_EMPTY_TEST_WINDOW")
        decisions = sorted({r.decision for r in test})
        need(decisions, f"FOLD_{index}_EMPTY_DECISION_WINDOW")
        first_decision = decisions[0]
        between = sum(1 for d in panel_dates
                      if fold["train_end"] < d.isoformat() < fold["test_start"])
        need(between >= embargo, f"FOLD_{index}_EMBARGO_PERIODS")
        before = len(train)
        train = [r for r in train if r.realised < first_decision]
        purged = before - len(train)
        need(len(train) >= spec["sample"]["min_train_rows"],
             f"FOLD_{index}_TRAIN_TOO_SMALL_AFTER_PURGE" if purged
             else f"FOLD_{index}_TRAIN_TOO_SMALL")
        need(len(test) >= spec["sample"]["min_test_rows"], f"FOLD_{index}_TEST_TOO_SMALL")
        params, tuning, parameter_basis = _fold_parameters(spec, train, index)
        if tuning is not None:
            tuning_by_fold[str(index)] = tuning
        model = _fit(spec, params, train)
        x_test = np.asarray([r.features for r in test], dtype=float)
        prediction = np.asarray(model.predict(x_test), dtype=float)
        need(np.all(np.isfinite(prediction)), f"FOLD_{index}_NONFINITE_PREDICTION")
        this_fold = {}
        for kind in baselines:
            values = _baseline(kind, train, test, names)
            need(np.all(np.isfinite(values)), f"FOLD_{index}_NONFINITE_BASELINE_{kind}")
            pooled_baseline[kind].extend(values.tolist())
            this_fold[kind] = _demean(test, values)
        fold_baseline_preds.append(this_fold)
        fold_targets.append(_demean(test, [r.target for r in test]))
        models.append(model)
        fold_importance.append(E._importance(model, names))
        fold_results.append({
            "fold": index, "train_rows": len(train), "test_rows": len(test),
            "train_rows_before_purge": before, "purged_rows": purged,
            "purge_clock": "PANEL_TARGET_REALISED_AT",
            "target_horizon_periods": horizon, "embargo_periods": embargo,
            "embargo_periods_observed": between,
            "first_test_decision": first_decision.isoformat(),
            "last_predictable_decision": decisions[-1].isoformat(),
            "train_start": fold["train_start"], "train_end": fold["train_end"],
            "test_start": fold["test_start"], "test_end": fold["test_end"],
            "test_dates": len(decisions), "parameters": dict(params),
            "parameter_basis": parameter_basis,
            "training_cutoff": fold["train_end"],
            "rmse": float(np.sqrt(np.mean((fold_targets[-1] - _demean(test, prediction)) ** 2))),
        })
        pooled_rows.extend(test)
        pooled_prediction.extend(prediction.tolist())

    y = np.asarray([r.target for r in pooled_rows], dtype=float)
    pred = np.asarray(pooled_prediction, dtype=float)
    mse = float(np.mean(_demean(pooled_rows, y - pred) ** 2))
    baseline_rows = {}
    for kind in baselines:
        values = np.asarray(pooled_baseline[kind], dtype=float)
        base_mse = float(np.mean(_demean(pooled_rows, y - values) ** 2))
        ic_values = E._period_ic(pooled_rows, values.tolist())
        baseline_rows[kind] = {
            "rmse": math.sqrt(base_mse),
            "rank_ic": float(np.mean([x["ic"] for x in ic_values])) if ic_values else None,
            "skill": (1 - mse / base_mse) if base_mse > 0 else None,
        }
    # A comparator chosen on the same rows as the paired test makes its p-value
    # selection-dependent. The legacy default keeps that rule as an identified
    # audit reference. A frozen proposal declares FIXED and names its comparator
    # before evaluation. The same-test RMSE winner is always reported beside it.
    mode = spec["metrics"].get("baseline_selection", "SAME_TEST_RMSE")
    rmse_best = min(baselines, key=lambda kind: (baseline_rows[kind]["rmse"], kind))
    best = spec["metrics"]["primary_baseline"] if mode == "FIXED" else rmse_best
    best_mse = baseline_rows[best]["rmse"] ** 2
    for fold, targets, preds in zip(fold_results, fold_targets, fold_baseline_preds):
        fold["baseline"] = best
        fold["baseline_rmse"] = float(np.sqrt(np.mean((targets - preds[best]) ** 2)))
        fold["periods"] = fold["test_dates"]
    raw_ic = E._period_ic(pooled_rows, pred.tolist())
    all_ic_periods = len(raw_ic)
    raw_baseline_ic = {kind: E._period_ic(pooled_rows,
                                          np.asarray(pooled_baseline[kind], dtype=float).tolist())
                       for kind in baselines}
    method = (spec["metrics"].get("ic_inference") or {}).get("method")
    stride = horizon if method == "EWC" else 1
    grid = sorted({r.when.isoformat() for r in pooled_rows})
    # Anchor once across folds, before excluding undefined cross-sections.
    if stride > 1:
        scheduled = set(grid[::stride])
        ic = [item for item in raw_ic if item["date"] in scheduled]
        baseline_ic = {kind: [item for item in values if item["date"] in scheduled]
                       for kind, values in raw_baseline_ic.items()}
    else:
        ic, baseline_ic = raw_ic, raw_baseline_ic
    # The paired EWC test must not reuse overlapping target windows. When the
    # primary method already spaced the dates, reuse that series. When it did
    # not (HAC or bootstrap), space the paired series here by the horizon.
    paired_ic, paired_baseline = ic, baseline_ic[best]
    if horizon > 1 and stride == 1:
        paired_scheduled = set(grid[::horizon])
        paired_ic = [item for item in raw_ic if item["date"] in paired_scheduled]
        paired_baseline = [item for item in raw_baseline_ic[best]
                           if item["date"] in paired_scheduled]
    paired = _paired_difference(paired_ic, paired_baseline)
    ics = np.asarray([x["ic"] for x in ic], dtype=float)
    mean_ic = float(np.mean(ics)) if len(ics) else None
    sd_ic = float(np.std(ics, ddof=1)) if len(ics) > 1 else None
    t_stat = mean_ic / (sd_ic / math.sqrt(len(ics))) if mean_ic is not None and sd_ic else None
    from scipy.stats import t as student_t
    p_value = float(2 * student_t.sf(abs(t_stat), len(ics) - 1)) if t_stat is not None else None
    rng = np.random.default_rng(0)
    draws = ([float(np.mean(rng.choice(ics, len(ics), replace=True))) for _ in range(1000)]
             if len(ics) else [])
    inference = spec["metrics"].get("ic_inference")
    hac_t = hac_p = block_ci = block_p = ewc_result = None
    if inference and inference["method"] == "HAC":
        hac_t, hac_p = E._hac_mean(ics, inference["lags"])
    elif inference and inference["method"] == "EWC" and len(ics) >= 24:
        from src.research.lab_v1 import inference_v2 as I2
        try:
            ewc_result = I2.classify(
                ics.tolist(),
                declared_minimum_effect=float(spec["metrics"]["minimum_ic"]),
                overlap=0)
        except ValueError as error:
            need(False, f"IC_EWC_FAILED: {error}")
    elif inference and inference["method"] == "BLOCK_BOOTSTRAP":
        block_draws = E._block_means(ics, inference["block_length"], inference["draws"])
        if block_draws:
            block_ci = [float(np.quantile(block_draws, 0.025)),
                        float(np.quantile(block_draws, 0.975))]
            below = float(np.mean(np.asarray(block_draws) <= 0))
            above = float(np.mean(np.asarray(block_draws) >= 0))
            block_p = min(1.0, 2 * min(below, above))
    metrics = {
        "primary": "RANK_IC", "mean_rank_ic": mean_ic, "rank_ic_sd": sd_ic,
        "ic_ir": mean_ic / sd_ic if mean_ic is not None and sd_ic else None,
        "ic_t_stat": t_stat, "ic_p_value": p_value,
        "ic_ci_95": [float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))]
        if draws else None,
        "ic_periods": len(ics), "ic_periods_minimum": MINIMUM_TEST_DATES,
        "ic_dates": ic, "ic_periods_before_spacing": all_ic_periods,
        "ic_decision_stride": stride, "skill_basis": "WITHIN_DATE_DEMEANED_MSE",
        "rmse": math.sqrt(mse), "baseline": best,
        "baseline_rmse": baseline_rows[best]["rmse"],
        "skill_vs_baseline": (1 - mse / best_mse) if best_mse > 0 else None,
        "skill_basis_paired": "MODEL_MINUS_BASELINE_IC_SAME_DATES",
        "paired_ic_difference": paired,
        "paired_ic_difference_mean": paired.get("mean"),
        "paired_ic_difference_p": paired.get("p_value"),
        "paired_ic_difference_periods": paired.get("periods"),
        "paired_ic_difference_significant": paired.get("significant"),
        "paired_ic_difference_resolution": paired.get("resolution"),
        "baselines": baseline_rows,
        "target_basis": "OBSERVATION_CLOSE_TO_CLOSE",
        "minimum_ic": spec["metrics"]["minimum_ic"],
        "minimum_skill": spec["metrics"]["minimum_skill"],
        "ic_inference": inference["method"] if inference else "IID",
        "ic_inference_source": "DECLARED" if inference else "IID_DEFAULT",
        "top_bottom": _spread(pooled_rows, pred),
        "t_stat_note": "One-sample t over period ICs; it assumes independent periods.",
    }
    if hac_t is not None:
        metrics.update({"ic_t_stat_hac": hac_t, "ic_p_value_hac": hac_p,
                        "ic_hac_lags": inference["lags"]})
        if mean_ic is not None and hac_t != 0:
            se = abs(mean_ic / hac_t)
            critical = float(student_t.ppf(0.975, max(1, len(ics) - 1)))
            metrics["ic_ci_95_hac"] = [mean_ic - critical * se,
                                        mean_ic + critical * se]
    if block_ci is not None:
        metrics.update({"ic_ci_95_block": block_ci, "ic_p_value_block": block_p,
                        "ic_block_length": inference["block_length"],
                        "ic_bootstrap_draws": inference["draws"]})
    if ewc_result is not None:
        metrics.update({
            "ic_t_stat_ewc": ewc_result["t"], "ic_p_value_ewc": ewc_result["p_value"],
            "ic_ewc_nu": ewc_result["nu"], "ic_ewc_overlap": ewc_result["overlap"],
            "ic_ewc_lag1": ewc_result["lag1_autocorrelation"],
            "ic_ewc_lag1_upper": ewc_result["lag1_upper_bound"],
            "ic_ewc_mde_80": ewc_result["mde_80"],
            "ic_ewc_resolution": ewc_result["resolution"],
            "ic_ewc_reasons": ewc_result["reasons"],
        })
        if mean_ic is not None and ewc_result["t"] not in (None, 0):
            se = abs(mean_ic / ewc_result["t"])
            critical = float(student_t.ppf(0.975, max(1, int(ewc_result["nu"]))))
            metrics["ic_ci_95_ewc"] = [mean_ic - critical * se,
                                        mean_ic + critical * se]
    # The significance flag reads the method-specific statistic, so it must be
    # set after that statistic is attached. Before this fix the flag was set
    # first and every declared test fell back to False.
    metrics["ic_inference_significant"] = _significance(metrics, spec)
    rank_baselines = {kind: row["rank_ic"] for kind, row in baseline_rows.items()
                      if row.get("rank_ic") is not None}
    strongest = max(rank_baselines, key=lambda kind: (rank_baselines[kind], kind)) \
        if rank_baselines else None
    declared = mode == "FIXED"
    metrics["baseline_selection"] = {
        "paired_comparator": best,
        "selection_basis": ("DECLARED_BEFORE_EVALUATION" if declared
                            else "OUT_OF_SAMPLE_RMSE"),
        "selection_scope": ("DECLARED_SPEC" if declared else "EVALUATION_ROWS"),
        "calibrated_for_paired_ic": declared,
        "rmse_selected_comparator": rmse_best,
        "same_test_rmse_reference": baseline_rows[rmse_best]["rmse"],
        "strongest_rank_ic_baseline": strongest,
        "strongest_rank_ic": rank_baselines.get(strongest) if strongest else None,
        "simple_baseline_has_positive_rank_ic": bool(
            strongest and rank_baselines[strongest] > 0),
        "warning": ("The comparator was declared before evaluation; no comparator "
                    "selection adjustment is needed." if declared else
                    "The comparator is chosen on the paired test rows; its p-value is "
                    "not adjusted for comparator selection."),
    }
    metrics["claim_reading"] = {
        "predictive_information": bool(metrics["ic_inference_significant"]),
        "incremental_model_value": bool(
            metrics.get("paired_ic_difference_significant")),
        "simple_baseline_viability": ("POSITIVE_RANK_IC_DESCRIPTIVE"
                                       if strongest and rank_baselines[strongest] > 0
                                       else "NOT_SUPPORTED"),
        "note": "Predictive information, incremental model value and simple-baseline "
                "viability are separate claims. A positive baseline IC is descriptive "
                "until the baseline has its own frozen test.",
    }
    classification = _classify(metrics)
    estimator = models[0][-1]
    return {
        "model": {
            "name": spec["model"]["primary"], "params": spec["model"]["params"],
            "tuning": ({"outer_test_used": False, "by_fold": tuning_by_fold}
                       if tuning_by_fold else None),
            "parameter_basis": ("DECLARED_PER_FOLD" if "per_fold" in spec["model"]
                                else ("INTERNAL_TRAINING_TUNING" if tuning_by_fold
                                      else "FIXED")),
            "params_by_fold": [dict(row["parameters"]) for row in fold_results],
            "estimator_class": type(estimator).__name__,
            "decision_clock": spec["point_in_time"]["decision_clock"],
            "transform": spec["variables"]["transform"],
            "fit_on": "TRAIN_ROWS_ONLY", "scaler": "STANDARD_SCALER_TRAIN_ONLY",
            "preprocessing_fit_on": "TRAIN_ROWS_ONLY",
        },
        "rows": len(rows), "folds": fold_results,
        "predictions": [{"date": row.when.isoformat(), "entity": row.entity,
                         "prediction": float(value),
                         "decision_at": row.decision.isoformat(),
                         "available_at": row.available.isoformat() if row.available else None,
                         "realised_at": row.realised.isoformat()}
                        for row, value in zip(pooled_rows, pooled_prediction)],
        "metrics": metrics,
        "feature_importance": fold_importance[0] if fold_importance
        else {"kind": "UNAVAILABLE", "rows": []},
        "diagnostics": _diagnostics(spec, models, names, ic),
        "classification": classification,
    }

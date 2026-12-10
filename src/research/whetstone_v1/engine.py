"""Walk-forward prediction with train-only fitting and explicit embargo.

No target, feature, scaler or hyperparameter is fitted on a test row. A fold
that cannot meet its declared minimum refuses; it is never dropped silently.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

from src.research.crucible_v1.data import (as_date, as_moment, as_number, as_text,
                                            load_table, require_columns)
from .contract import dataset_path, need


@dataclass
class Row:
    when: object
    entity: str
    target: float
    features: list
    available: object


def _model(spec, fold_index=0):
    from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import ElasticNet, LinearRegression, Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    name = spec["model"]["primary"]
    params = spec["model"]["params"]
    per_fold = spec["model"].get("per_fold")
    if per_fold is not None:
        need(fold_index < len(per_fold), "MODEL_PER_FOLD_INDEX")
        params = per_fold[fold_index]
    if name == "RIDGE":
        estimator = Ridge(alpha=params.get("alpha", 1.0), random_state=0)
    elif name == "ELASTIC_NET":
        estimator = ElasticNet(alpha=params.get("alpha", 1.0), l1_ratio=params.get("l1_ratio", 0.5),
                               max_iter=20000, random_state=0)
    elif name in {"RANDOM_FOREST", "EXTRA_TREES"}:
        cls = RandomForestRegressor if name == "RANDOM_FOREST" else ExtraTreesRegressor
        estimator = cls(
            n_estimators=params.get("n_estimators", 300),
            max_depth=params.get("max_depth", None),
            min_samples_leaf=params.get("min_samples_leaf", 5),
            random_state=0, n_jobs=1)
    elif name == "GRADIENT_BOOSTING":
        estimator = HistGradientBoostingRegressor(
            max_iter=params.get("max_iter", 250),
            learning_rate=params.get("learning_rate", 0.05),
            max_leaf_nodes=params.get("max_leaf_nodes", 15),
            random_state=0)
    else:
        estimator = LinearRegression()
    return make_pipeline(StandardScaler(), estimator)


def _rows(table, spec):
    v, pit = spec["variables"], spec["point_in_time"]
    required = [v["time"], v["entity"], v["target"], *v["features"]]
    if pit["mode"] == "ENFORCED":
        required.append(pit["available_at"])
    require_columns(table, required, "DATASET_COLUMNS")
    rows = []
    seen = set()
    for i in range(table.n):
        when = as_date(table.columns[v["time"]][i], f"TIME_ROW_{i}")
        entity = as_text(table.columns[v["entity"]][i], f"ENTITY_ROW_{i}")
        target = as_number(table.columns[v["target"]][i], f"TARGET_ROW_{i}")
        need(when is not None and entity is not None and target is not None, f"MISSING_ROW_{i}")
        features = [as_number(table.columns[name][i], f"FEATURE_{name}_ROW_{i}") for name in v["features"]]
        need(all(x is not None for x in features), f"MISSING_FEATURE_ROW_{i}")
        available = None
        if pit["mode"] == "ENFORCED":
            available = as_moment(table.columns[pit["available_at"]][i], f"AVAILABLE_ROW_{i}")
        key = (when, entity)
        need(key not in seen, f"DUPLICATE_TIME_ENTITY_ROW_{i}")
        seen.add(key)
        rows.append(Row(when, entity, target, features, available))
    rows.sort(key=lambda r: (r.when, r.entity))
    return rows


def _period_ic(rows, predictions):
    from scipy.stats import spearmanr
    grouped = {}
    for row, prediction in zip(rows, predictions):
        grouped.setdefault(row.when, []).append((prediction, row.target))
    out = []
    for when in sorted(grouped):
        values = grouped[when]
        if len(values) < 5:
            continue
        pred = [v[0] for v in values]
        actual = [v[1] for v in values]
        if len(set(pred)) < 2 or len(set(actual)) < 2:
            continue
        rho = spearmanr(pred, actual).statistic
        if rho is not None and math.isfinite(float(rho)):
            out.append({"date": when.isoformat(), "ic": float(rho), "rows": len(values)})
    return out


def _spread(rows, predictions):
    grouped = {}
    for row, prediction in zip(rows, predictions):
        grouped.setdefault(row.when, []).append((prediction, row.target))
    values = []
    for when in sorted(grouped):
        points = sorted(grouped[when])
        if len(points) < 10:
            continue
        k = max(1, len(points) // 5)
        low = sum(x[1] for x in points[:k]) / k
        high = sum(x[1] for x in points[-k:]) / k
        values.append(high - low)
    return {"dates": len(values), "mean_top_bottom_quintile": float(np.mean(values)) if values else None,
            "hit_rate": float(np.mean([v > 0 for v in values])) if values else None,
            "note": "Gross diagnostic only; no costs, sizing, turnover or execution."}


def _importance(model, names):
    estimator = model[-1]
    if hasattr(estimator, "coef_"):
        values = np.asarray(estimator.coef_, dtype=float).ravel()
        kind = "STANDARDIZED_COEFFICIENT"
    elif hasattr(estimator, "feature_importances_"):
        values = np.asarray(estimator.feature_importances_, dtype=float).ravel()
        kind = "IMPURITY_IMPORTANCE"
    else:  # pragma: no cover - current profiles all expose one
        return {"kind": "UNAVAILABLE", "rows": []}
    order = np.argsort(-np.abs(values))
    return {"kind": kind, "rows": [{"feature": names[i], "value": float(values[i])} for i in order[:30]]}


def _baseline(kind, x_train, y_train, x_test):
    if kind == "TRAIN_MEAN":
        return np.full(len(x_test), float(np.mean(y_train)))
    from sklearn.linear_model import LinearRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    model = make_pipeline(StandardScaler(), LinearRegression())
    model.fit(x_train, y_train)
    return np.asarray(model.predict(x_test), dtype=float)


def _hac_mean(ics, lags):
    """Newey-West t-statistic for the mean of the period IC series."""
    n = len(ics)
    if n < 2:
        return None, None
    values = np.asarray(ics, dtype=float)
    mean = float(np.mean(values))
    centered = values - mean
    variance = float(np.dot(centered, centered) / n)
    # The Bartlett weight uses the bandwidth that is actually estimated. Using
    # the declared lag count after truncation would over-weight long lags when
    # the series is shorter than the declared bandwidth.
    effective = min(int(lags), n - 1)
    for lag in range(1, effective + 1):
        gamma = float(np.dot(centered[lag:], centered[:-lag]) / n)
        variance += 2 * (1 - lag / (effective + 1)) * gamma
    se = math.sqrt(max(variance, 0.0) / n)
    if se <= 0:
        return None, None
    t_stat = mean / se
    from scipy.stats import t as student_t
    return t_stat, float(2 * student_t.sf(abs(t_stat), n - 1))


def _block_means(ics, block_length, draws):
    """Deterministic circular block bootstrap of the mean IC."""
    n = len(ics)
    if n < 2:
        return []
    need(block_length < n, "IC_BLOCK_LENGTH_TOO_LONG: blocks must be shorter than the series")
    values = np.asarray(ics, dtype=float)
    rng = np.random.default_rng(0)
    blocks = math.ceil(n / block_length)
    out = []
    for _ in range(draws):
        starts = rng.integers(0, n, size=blocks)
        sample = np.concatenate([np.take(values, np.arange(s, s + block_length), mode="wrap")
                                 for s in starts])
        out.append(float(np.mean(sample[:n])))
    return out


# Below about two dozen periods a dependence-aware test is anti-conservative
# even when it is implemented correctly: at 60 strongly autocorrelated periods
# the measured size is about 14 percent at a nominal 5 percent level, and it
# falls to about 7 percent at 250. The result is left unresolved rather than
# promoted on a test that cannot control its own error rate.
MINIMUM_IC_PERIODS = 24


def _classification(metrics, spec):
    if metrics["ic_periods"] < MINIMUM_IC_PERIODS:
        return "UNRESOLVED_INSUFFICIENT_PERIODS"
    if "ic_inference" in spec["metrics"]:
        significant = metrics.get("ic_inference_significant") is True
    else:
        significant = metrics["ic_t_stat"] is not None and metrics["ic_t_stat"] > 2
    if (metrics["mean_rank_ic"] is not None and metrics["mean_rank_ic"] >= spec["metrics"]["minimum_ic"]
            and significant
            and metrics["skill_vs_baseline"] is not None and metrics["skill_vs_baseline"] >= spec["metrics"]["minimum_skill"]):
        return "INCREMENTAL_SKILL_SUPPORTED"
    return "NO_INCREMENTAL_SKILL"


def evaluate(spec, dataset):
    table = load_table(dataset, spec["dataset"]["format"])
    need(table.source["sha256"] == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    rows = _rows(table, spec)
    names = spec["variables"]["features"]
    fold_results, pooled_rows, pooled_pred, baseline_pred = [], [], [], []
    importance = {"kind": "UNAVAILABLE", "rows": []}
    for index, fold in enumerate(spec["validation"]["folds"]):
        train = [r for r in rows if fold["train_start"] <= r.when.isoformat() <= fold["train_end"]]
        test = [r for r in rows if fold["test_start"] <= r.when.isoformat() <= fold["test_end"]]
        if spec["point_in_time"]["mode"] == "ENFORCED":
            decision = as_moment(fold["test_start"] + "T00:00:00+00:00", f"FOLD_{index}_DECISION")
            global_cutoff = as_moment(spec["point_in_time"]["decision_time"], "POINT_IN_TIME_DECISION")
            if global_cutoff < decision:
                decision = global_cutoff
            train = [r for r in train if r.available <= decision]
            test = [r for r in test if r.available <= decision]
        train_rows_before_purge = len(train)
        horizon = spec["validation"].get("target_horizon_days", 0)
        if horizon:
            test_start_date = date.fromisoformat(fold["test_start"])
            train = [r for r in train if r.when + timedelta(days=horizon) < test_start_date]
        purged_rows = train_rows_before_purge - len(train)
        need(len(train) >= spec["sample"]["min_train_rows"],
             f"FOLD_{index}_TRAIN_TOO_SMALL_AFTER_PURGE" if purged_rows else f"FOLD_{index}_TRAIN_TOO_SMALL")
        need(len(test) >= spec["sample"]["min_test_rows"], f"FOLD_{index}_TEST_TOO_SMALL")
        x_train = np.asarray([r.features for r in train], dtype=float)
        y_train = np.asarray([r.target for r in train], dtype=float)
        x_test = np.asarray([r.features for r in test], dtype=float)
        y_test = np.asarray([r.target for r in test], dtype=float)
        need(np.all(np.isfinite(x_train)) and np.all(np.isfinite(y_train)), f"FOLD_{index}_NONFINITE_TRAIN")
        need(np.all(np.isfinite(x_test)) and np.all(np.isfinite(y_test)), f"FOLD_{index}_NONFINITE_TEST")
        model = _model(spec, index)
        model.fit(x_train, y_train)
        if index == 0:
            importance = _importance(model, names)
        prediction = np.asarray(model.predict(x_test), dtype=float)
        need(np.all(np.isfinite(prediction)), f"FOLD_{index}_NONFINITE_PREDICTION")
        baseline_kind = spec["metrics"].get("baseline", "TRAIN_MEAN")
        baseline = _baseline(baseline_kind, x_train, y_train, x_test)
        need(np.all(np.isfinite(baseline)), f"FOLD_{index}_NONFINITE_BASELINE")
        from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        fold_results.append({
            "fold": index, "train_rows": len(train), "test_rows": len(test),
            "train_rows_before_purge": train_rows_before_purge, "purged_rows": purged_rows,
            "target_horizon_days": horizon, "baseline": baseline_kind,
            "train_start": fold["train_start"], "train_end": fold["train_end"],
            "test_start": fold["test_start"], "test_end": fold["test_end"],
            "rmse": float(math.sqrt(mean_squared_error(y_test, prediction))),
            "mae": float(mean_absolute_error(y_test, prediction)),
            "r2": float(r2_score(y_test, prediction)) if len(y_test) > 1 else None,
            "baseline_rmse": float(math.sqrt(mean_squared_error(y_test, baseline))),
            "periods": len(set(r.when for r in test)),
        })
        pooled_rows.extend(test)
        pooled_pred.extend(prediction.tolist())
        baseline_pred.extend(baseline.tolist())

    y = np.asarray([r.target for r in pooled_rows], dtype=float)
    pred = np.asarray(pooled_pred, dtype=float)
    base = np.asarray(baseline_pred, dtype=float)
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    mse = float(mean_squared_error(y, pred))
    base_mse = float(mean_squared_error(y, base))
    ic = _period_ic(pooled_rows, pred)
    ics = np.asarray([x["ic"] for x in ic], dtype=float)
    mean_ic = float(np.mean(ics)) if len(ics) else None
    sd_ic = float(np.std(ics, ddof=1)) if len(ics) > 1 else None
    t_stat = mean_ic / (sd_ic / math.sqrt(len(ics))) if mean_ic is not None and sd_ic and sd_ic > 0 else None
    # Descriptive dependence diagnostics: the lag-1 autocorrelation and the
    # implied effective number of periods. They explain why a short series must
    # stay unresolved; they do not replace the declared test.
    lag1 = None
    if len(ics) > 2:
        centered = ics - np.mean(ics)
        denominator = float(np.dot(centered, centered))
        if denominator > 0:
            lag1 = float(np.dot(centered[1:], centered[:-1]) / denominator)
    effective = (len(ics) * (1 - lag1) / (1 + lag1)
                 if lag1 is not None and lag1 > 0 else float(len(ics)))
    from scipy.stats import t as student_t
    p_value = float(2 * student_t.sf(abs(t_stat), len(ics) - 1)) if t_stat is not None else None
    rng = np.random.default_rng(0)
    draws = [float(np.mean(rng.choice(ics, len(ics), replace=True))) for _ in range(1000)] if len(ics) else []
    inference = spec["metrics"].get("ic_inference")
    hac_t = hac_p = None
    block_ci = block_p = None
    if inference and inference["method"] == "HAC":
        hac_t, hac_p = _hac_mean(ics, inference["lags"])
    elif inference and inference["method"] == "BLOCK_BOOTSTRAP":
        block_draws = _block_means(ics, inference["block_length"], inference["draws"])
        if block_draws:
            block_ci = [float(np.quantile(block_draws, 0.025)), float(np.quantile(block_draws, 0.975))]
            below = float(np.mean(np.asarray(block_draws) <= 0))
            above = float(np.mean(np.asarray(block_draws) >= 0))
            block_p = min(1.0, 2 * min(below, above))
    if inference is None:
        significant = None
    elif inference["method"] == "IID":
        significant = t_stat is not None and t_stat > 2
    elif inference["method"] == "HAC":
        significant = hac_p is not None and hac_p < 0.05 and mean_ic is not None and mean_ic > 0
    else:
        significant = block_p is not None and block_p < 0.05 and mean_ic is not None and mean_ic > 0
    metrics = {
        "primary": "RANK_IC",
        "mean_rank_ic": mean_ic,
        "rank_ic_sd": sd_ic,
        "ic_ir": mean_ic / sd_ic if mean_ic is not None and sd_ic else None,
        "ic_t_stat": t_stat,
        "ic_p_value": p_value,
        "ic_ci_95": [float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))] if draws else None,
        "ic_periods": len(ics),
        "ic_periods_minimum": MINIMUM_IC_PERIODS,
        "ic_lag1_autocorrelation": lag1,
        "ic_effective_periods": effective,
        "ic_dates": ic,
        "rmse": math.sqrt(mse),
        "mae": float(mean_absolute_error(y, pred)),
        "r2": float(r2_score(y, pred)),
        "baseline": baseline_kind,
        "baseline_rmse": math.sqrt(base_mse),
        "skill_vs_baseline": 1 - mse / base_mse if base_mse > 0 else None,
        "ic_inference": inference["method"] if inference else "IID",
        "ic_inference_significant": significant,
        "top_bottom": _spread(pooled_rows, pred),
        "minimum_ic": spec["metrics"]["minimum_ic"],
        "minimum_skill": spec["metrics"]["minimum_skill"],
        "t_stat_note": "One-sample t over period rank ICs; it assumes independent periods, which may be violated.",
    }
    if hac_t is not None:
        metrics.update({"ic_t_stat_hac": hac_t, "ic_p_value_hac": hac_p,
                        "ic_hac_lags": inference["lags"]})
    if block_ci is not None:
        metrics.update({"ic_ci_95_block": block_ci, "ic_p_value_block": block_p,
                        "ic_block_length": inference["block_length"],
                        "ic_bootstrap_draws": inference["draws"]})
    classification = _classification(metrics, spec)
    return {
        "model": {"name": spec["model"]["primary"], "params": spec["model"]["params"],
                  "per_fold": spec["model"].get("per_fold"),
                  "fit_on": "TRAIN_ROWS_ONLY", "scaler": "STANDARD_SCALER_TRAIN_ONLY"},
        "rows": len(rows), "folds": fold_results,
        "predictions": [{"date": row.when.isoformat(), "entity": row.entity,
                         "prediction": float(prediction)}
                        for row, prediction in zip(pooled_rows, pooled_pred)],
        "metrics": metrics,
        "feature_importance": importance,
        "classification": classification,
    }

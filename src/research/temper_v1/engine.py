"""One transparent cross-sectional backtest.

Weights are equal, inverse-volatility or long-only risk parity, fixed between
rebalances and never fitted to forward returns. The only data look-ahead guard
is the declared signal date plus an optional availability date. Delistings,
borrow availability and capacity are not certified; a missing return for a held
entity refuses rather than fills.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from src.research.crucible_v1.data import as_date, as_moment, as_number, as_text, load_table, require_columns
from .contract import need


@dataclass
class Row:
    when: object
    entity: str
    price: float
    signal: float
    available: object


def _rows(table, spec):
    v, pit = spec["variables"], spec["point_in_time"]
    required = [v["date"], v["entity"], v["price"], v["signal"]]
    if pit["mode"] == "ENFORCED":
        required.append(pit["available_at"])
    require_columns(table, required, "DATASET_COLUMNS")
    rows, seen = [], set()
    for i in range(table.n):
        when = as_date(table.columns[v["date"]][i], f"DATE_ROW_{i}")
        entity = as_text(table.columns[v["entity"]][i], f"ENTITY_ROW_{i}")
        price = as_number(table.columns[v["price"]][i], f"PRICE_ROW_{i}")
        signal = as_number(table.columns[v["signal"]][i], f"SIGNAL_ROW_{i}")
        need(when is not None and entity is not None, f"IDENTIFIER_ROW_{i}")
        need(price is not None and price > 0, f"PRICE_ROW_{i}")
        need(signal is not None, f"SIGNAL_ROW_{i}")
        start, end = spec["sample"]["start"], spec["sample"]["end"]
        if start and when < as_date(start, "SAMPLE_START"):
            continue
        if end and when > as_date(end, "SAMPLE_END"):
            continue
        available = as_moment(table.columns[pit["available_at"]][i], f"AVAILABLE_ROW_{i}") if pit["mode"] == "ENFORCED" else None
        seen.add((when, entity))
        rows.append(Row(when, entity, price, signal, available))
    need(len(seen) == len(rows), "DUPLICATE_DATE_ENTITY")
    rows.sort(key=lambda r: (r.when, r.entity))
    return rows


def _returns(rows):
    by_entity = {}
    for row in rows:
        by_entity.setdefault(row.entity, []).append(row)
    forward = {}
    for entity, series in by_entity.items():
        series.sort(key=lambda r: r.when)
        for left, right in zip(series, series[1:]):
            forward[(left.when, entity)] = right.price / left.price - 1
    return forward


def _trailing_values(series, entity, when, lookback):
    values = [ret for date, ret in series.get(entity, []) if date < when][-lookback:]
    need(len(values) >= lookback, f"INSUFFICIENT_VOLATILITY_HISTORY:{when.isoformat()}:{entity}")
    return np.asarray(values, dtype=float)


def _trailing_volatility(series, entity, when, lookback):
    values = _trailing_values(series, entity, when, lookback)
    sd = float(np.std(values, ddof=1))
    need(sd > 0 and math.isfinite(sd), f"ZERO_VOLATILITY:{when.isoformat()}:{entity}")
    return sd


def _leg_weights(rows, total, series, when, lookback):
    inverse = []
    for row in rows:
        inverse.append(1.0 / _trailing_volatility(series, row.entity, when, lookback))
    denominator = sum(inverse)
    need(denominator > 0, "ZERO_INVERSE_VOLATILITY")
    return {row.entity: total * weight / denominator for row, weight in zip(rows, inverse)}


def _risk_parity_weights(rows, total, series, when, lookback):
    """Long-only equal risk contribution from a trailing covariance matrix."""
    from scipy.optimize import root

    names = [row.entity for row in rows]
    values = np.column_stack([_trailing_values(series, name, when, lookback) for name in names])
    covariance = np.atleast_2d(np.cov(values, rowvar=False, ddof=1))
    need(np.all(np.isfinite(covariance)), "RISK_PARITY_NONFINITE_COVARIANCE")
    largest = float(np.max(np.abs(covariance)))
    need(largest > 0, "RISK_PARITY_ZERO_COVARIANCE")
    need(float(np.min(np.linalg.eigvalsh(covariance))) > 1e-12 * largest,
         "RISK_PARITY_SINGULAR_COVARIANCE")
    n = len(names)
    budget = np.full(n, 1.0 / n)

    def equations(log_y):
        y = np.exp(log_y)
        return covariance @ y - budget / y

    start = 1.0 / np.sqrt(np.diag(covariance))
    solved = root(equations, np.log(start), method="hybr", options={"xtol": 1e-12, "maxfev": 4000})
    need(solved.success and np.all(solved.x < 40), "RISK_PARITY_SOLVER")
    y = np.exp(solved.x)
    raw = y / y.sum()
    contributions = raw * (covariance @ raw)
    need(np.all(contributions >= -1e-12), "RISK_PARITY_NEGATIVE_CONTRIBUTION")
    need(float(np.max(contributions) - np.min(contributions)) <= 1e-6 * max(largest, 1e-12),
         "RISK_PARITY_NOT_CONVERGED")
    return {name: total * weight for name, weight in zip(names, raw)}


def _weights(rows_at_date, spec, series, when):
    # Risk parity is long-only; its covariance comes from prior returns only.
    eligible = [r for r in rows_at_date if r.signal == r.signal]
    eligible.sort(key=lambda r: (-r.signal, r.entity))
    n = len(eligible)
    need(n >= spec["sample"]["min_entities"], "TOO_FEW_ENTITIES_AT_REBALANCE")
    k = max(1, int(math.floor(n * spec["portfolio"]["quantile"])))
    if spec["portfolio"]["side"] == "LONG_SHORT":
        k = min(k, n // 2)
    need(k >= 1, "NO_HOLDINGS")
    long = eligible[:k]
    short = eligible[-k:] if spec["portfolio"]["side"] == "LONG_SHORT" else []
    gross = spec["portfolio"]["gross"]
    weights = {}
    if spec["portfolio"]["weighting"] == "EQUAL":
        if short:
            for row in long:
                weights[row.entity] = (gross / 2) / k
            for row in short:
                weights[row.entity] = -(gross / 2) / k
        else:
            for row in long:
                weights[row.entity] = gross / k
    else:
        lookback = spec["portfolio"]["volatility_lookback"]
        if spec["portfolio"]["weighting"] == "RISK_PARITY":
            weights.update(_risk_parity_weights(long, gross, series, when, lookback))
        elif short:
            weights.update(_leg_weights(long, gross / 2, series, when, lookback))
            weights.update({k_: -v for k_, v in _leg_weights(short, gross / 2, series, when, lookback).items()})
        else:
            weights.update(_leg_weights(long, gross, series, when, lookback))
    return weights, {"entities": n, "long": len(long), "short": len(short)}


def _turnover(previous, current):
    keys = set(previous) | set(current)
    return 0.5 * sum(abs(current.get(k, 0) - previous.get(k, 0)) for k in keys)


def _drawdown(equity):
    peak = np.maximum.accumulate(equity)
    return float(np.min(equity / peak - 1))


def deflated_sharpe_from_moments(sr, periods, skewness, kurt, trials, sigma_sr=None):
    """Bailey/Lopez de Prado (2014) DSR from per-period moments.

    ``sigma_sr`` is the standard deviation of the Sharpe ratios across the
    trials actually inspected, in the same per-period units as ``sr``. When it
    is missing, the null standard error of the Sharpe estimator is used and the
    result is labelled as an approximation, not a trial-calibrated DSR.
    """
    from scipy.stats import norm
    need(periods > 2, "TOO_FEW_RETURN_DAYS")
    need(math.isfinite(float(sr)) and math.isfinite(float(skewness)) and math.isfinite(float(kurt)),
         "NONFINITE_MOMENT")
    need(isinstance(trials, int) and trials >= 1, "TRIAL_COUNT")
    variance = (1 - skewness * sr + (kurt - 1) / 4 * sr ** 2) / (periods - 1)
    if variance <= 0:
        return {"status": "UNDEFINED_VARIANCE", "dsr": None, "sr_daily": sr}
    euler = 0.5772156649015329
    basis = "DECLARED_TRIAL_DISPERSION"
    if trials <= 1:
        sr0 = 0.0
        basis = "SINGLE_TRIAL_NO_DEFLATION"
        used_sigma = 0.0
    else:
        bracket = ((1 - euler) * norm.ppf(1 - 1 / trials)
                   + euler * norm.ppf(1 - 1 / (trials * math.e)))
        used_sigma = float(sigma_sr) if sigma_sr is not None and math.isfinite(float(sigma_sr)) else 0.0
        if used_sigma <= 0:
            used_sigma = math.sqrt((1 + 0.5 * sr ** 2) / (periods - 1))
            basis = "NULL_ESTIMATOR_APPROXIMATION"
        sr0 = used_sigma * bracket
    dsr = float(norm.cdf((sr - sr0) / math.sqrt(variance)))
    return {"status": "COMPUTED", "sr_daily": float(sr), "sr0_daily": float(sr0), "dsr": dsr,
            "skew": float(skewness), "kurtosis": float(kurt), "trials": trials,
            "sigma_sr_daily": used_sigma, "deflation_basis": basis,
            "note": "Bailey/Lopez de Prado deflated Sharpe; PBO is not computed here."}


def _deflated_sharpe(returns, trials, sigma_sr=None):
    from scipy.stats import kurtosis, skew
    need(len(returns) > 2, "TOO_FEW_RETURN_DAYS")
    mean, sd = float(np.mean(returns)), float(np.std(returns, ddof=1))
    if sd <= 0:
        return {"status": "UNDEFINED_CONSTANT_RETURN", "dsr": None, "sr_daily": None}
    sr = mean / sd
    return deflated_sharpe_from_moments(sr, len(returns), float(skew(returns)),
                                        float(kurtosis(returns, fisher=False)), trials, sigma_sr)


def _benchmark_metrics(daily, benchmark, annual, rf_daily):
    """Equal-weight eligible universe, compared with the strategy."""
    values = [value for value in benchmark if value is not None]
    if len(values) < 2 or len(values) != len(benchmark):
        return {"status": "NOT_COMPUTED", "reason": "INCOMPLETE_BENCHMARK"}
    values = np.asarray(values, dtype=float)
    excess = values - rf_daily
    sd = float(np.std(excess, ddof=1))
    equity = np.cumprod(1 + values)
    difference = np.asarray(daily, dtype=float) - values
    tracking = float(np.std(difference, ddof=1))
    return {
        "status": "COMPUTED",
        "kind": "EQUAL_WEIGHT_ELIGIBLE_UNIVERSE",
        "total_return": float(equity[-1] - 1),
        "sharpe": float(np.mean(excess) / sd * math.sqrt(annual)) if sd > 0 else None,
        "max_drawdown": _drawdown(equity),
        "mean_difference": float(np.mean(difference)),
        "information_ratio": (float(np.mean(difference) / tracking * math.sqrt(annual))
                              if tracking > 0 else None),
        "note": ("Descriptive comparison with the equal-weight eligible universe. It is not an "
                 "alpha benchmark, a factor model or an investable index."),
    }


def _metrics(daily, equity, spec, turnover, exposure, benchmark=None):
    from scipy.stats import skew
    need(len(daily) >= 2, "TOO_FEW_RETURN_DAYS")
    annual = spec["evaluation"]["annualization"]
    rf_daily = spec["evaluation"]["risk_free_rate"] / annual
    excess = np.asarray(daily) - rf_daily
    sd = float(np.std(excess, ddof=1))
    mean = float(np.mean(excess))
    downside = np.minimum(excess, 0)
    downside_sd = float(math.sqrt(np.mean(downside ** 2)))
    total = float(equity[-1] - 1)
    years = len(daily) / annual
    cagr = float(equity[-1] ** (1 / years) - 1) if years > 0 and equity[-1] > 0 else None
    return {
        "days": len(daily),
        "total_return": total,
        "cagr": cagr,
        "annualized_volatility": sd * math.sqrt(annual),
        "sharpe": mean / sd * math.sqrt(annual) if sd > 0 else None,
        "sortino": mean / downside_sd * math.sqrt(annual) if downside_sd > 0 else None,
        "max_drawdown": _drawdown(equity),
        "hit_rate": float(np.mean(np.asarray(daily) > 0)),
        "skew": float(skew(daily)),
        "turnover_per_rebalance": float(np.mean(turnover)) if turnover else None,
        "turnover_annualized": (float(np.mean(turnover)) * annual
                                / spec["portfolio"]["rebalance_days"]) if turnover else None,
        "gross_exposure_mean": float(np.mean([x["gross"] for x in exposure])) if exposure else None,
        "net_exposure_mean": float(np.mean([x["net"] for x in exposure])) if exposure else None,
        "short_exposure_mean": float(np.mean([x["short"] for x in exposure])) if exposure else None,
        "hold_mode": spec["portfolio"].get("hold_mode", "FIXED_WEIGHTS"),
        "benchmark": (_benchmark_metrics(daily, benchmark, annual, rf_daily)
                      if benchmark is not None else {"status": "NOT_COMPUTED"}),
        "capacity": {"status": "UNKNOWN",
                     "reason": "no advance, volume, participation or borrow-locate input is declared"},
        "deflated_sharpe": _deflated_sharpe(np.asarray(daily), spec["evaluation"]["trials"],
                                            spec["evaluation"].get("trial_sharpe_sd")),
        "pbo": "NOT_COMPUTED",
    }


def backtest(spec, dataset):
    table = load_table(dataset, spec["dataset"]["format"])
    need(table.source["sha256"] == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    rows = _rows(table, spec)
    need(len({r.when for r in rows}) >= spec["sample"]["min_dates"], "TOO_FEW_DATES")
    need(len({r.entity for r in rows}) >= spec["sample"]["min_entities"], "TOO_FEW_ENTITIES")
    forward = _returns(rows)
    series = {}
    for (date, entity), ret in forward.items():
        series.setdefault(entity, []).append((date, ret))
    for entity in series:
        series[entity].sort()
    # The final cross-section has no forward return and cannot be held.
    dates = sorted({when for when, _ in forward})
    warmup_dates = 0
    if spec["portfolio"]["weighting"] != "EQUAL":
        warmup_dates = spec["portfolio"]["volatility_lookback"]
        need(len(dates) > warmup_dates, "INSUFFICIENT_VOLATILITY_WARMUP")
        dates = dates[warmup_dates:]
        need(len(dates) >= spec["sample"]["min_dates"], "TOO_FEW_DATES_AFTER_WARMUP")
    by_date = {}
    for row in rows:
        if spec["point_in_time"]["mode"] == "ENFORCED":
            # The signal is used at the close of its date. Require the value to
            # have been available strictly before that date, not at 23:59 of it.
            if row.available.date() >= row.when:
                continue
        by_date.setdefault(row.when, []).append(row)

    mode = spec["portfolio"].get("hold_mode", "FIXED_WEIGHTS")
    target, prior_target, drifted = {}, {}, {}
    daily, turnover, exposure, benchmark = [], [], [], []
    holdings = []
    for index, when in enumerate(dates):
        rebalance = index % spec["portfolio"]["rebalance_days"] == 0
        if rebalance:
            current_rows = [r for r in by_date.get(when, []) if (when, r.entity) in forward]
            need(current_rows, f"NO_ELIGIBLE_ROWS:{when.isoformat()}")
            target, info = _weights(current_rows, spec, series, when)
            # Trade from the weights actually held at the previous close, not
            # from the previous target. Under DRIFT those differ, and trading
            # the difference is what a real rebalance costs.
            turnover.append(_turnover(drifted if mode == "DRIFT" else prior_target, target))
            prior_target = dict(target)
            held = dict(target)
            holdings.append({"date": when.isoformat(), **info,
                             "weights": {name: round(weight, 12) for name, weight in sorted(target.items())}})
        else:
            held = dict(drifted) if mode == "DRIFT" else dict(target)
        gross_return = 0.0
        for entity, weight in held.items():
            ret = forward.get((when, entity))
            need(ret is not None, f"MISSING_RETURN:{when.isoformat()}:{entity}")
            gross_return += weight * ret
        cost = 0.0
        if rebalance and turnover:
            cost += turnover[-1] * (spec["costs"]["commission_bps"] + spec["costs"]["slippage_bps"]) / 10000
        short = sum(abs(w) for w in held.values() if w < 0)
        cost += short * spec["costs"]["short_borrow_bps_per_year"] / 10000 / spec["evaluation"]["annualization"]
        net = gross_return - cost
        need(net > -1, "NET_RETURN_BELOW_MINUS_ONE")
        daily.append(net)
        exposure.append({"gross": sum(abs(w) for w in held.values()), "net": sum(held.values()),
                         "short": short})
        if mode == "DRIFT" and held:
            growth = 1.0 + gross_return
            drifted = ({name: weight * (1.0 + forward[(when, name)]) / growth
                        for name, weight in held.items()} if growth > 0 else dict(held))
        else:
            drifted = dict(target)
        universe = [forward[(when, row.entity)] for row in by_date.get(when, [])
                    if (when, row.entity) in forward]
        benchmark.append(float(np.mean(universe)) if universe else None)

    equity = np.cumprod(1 + np.asarray(daily))
    metrics = _metrics(daily, equity, spec, turnover, exposure, benchmark)
    if metrics["total_return"] > 0 and metrics["deflated_sharpe"]["dsr"] is not None and metrics["deflated_sharpe"]["dsr"] >= 0.95 and metrics["sharpe"] > 0:
        classification = "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"
    elif metrics["total_return"] > 0:
        classification = "POSITIVE_BUT_NOT_DEFLATED"
    else:
        classification = "NO_POSITIVE_NET_PERFORMANCE"
    return {
        "rows": len(rows), "dates": len(dates), "warmup_dates": warmup_dates,
        "rebalances": len(turnover),
        "holdings": holdings,
        "daily_returns": [{"date": when.isoformat(), "return": float(value)}
                          for when, value in zip(dates, daily)],
        "metrics": metrics, "classification": classification,
        "costs": spec["costs"], "portfolio": spec["portfolio"],
        "accounting_note": (
            "FIXED_WEIGHTS: the target is restored every period at no cost; no borrow-locate or "
            "capacity model." if mode == "FIXED_WEIGHTS" else
            "DRIFT: held weights move with realised returns and are traded back to target only "
            "at a rebalance; no borrow-locate or capacity model."),
    }

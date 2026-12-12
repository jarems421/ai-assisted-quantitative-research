"""One transparent cross-sectional backtest.

Weights are equal, inverse-volatility or long-only risk parity, fixed between
rebalances or drifted, and never fitted to forward returns.

V002 additions are opt-in and never rewrite a frozen V001 spec:

* ``execution.signal_lag_dates`` separates the signal date from the trade date.
  A signal observed at the close of date ``s`` is traded at the close of the
  lag-th later panel date. Without the block the historical same-close (lag 0)
  convention is kept and labelled ``EXECUTION_LAG_UNDECLARED``.
* ``return_basis`` is ``PRICE_ONLY`` or ``TOTAL_RETURN``. A total-return label
  requires an adjusted price column, so a split-only price cannot be relabelled.
* A terminal (delisting) return on an entity's last row is part of the forward
  return. A held name that stops trading without one refuses the run.
* ``costs.cost_basis`` declares whether the bps cover the combined round trip or
  one side. Cost stress is derived from the recorded gross and cost series.
* The benchmark is reported against a side-aware reference; the historical
  universe return stays as a labelled descriptive series.

Delistings, borrow availability and capacity are not certified. A missing
return for a held entity refuses rather than fills.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

import numpy as np

from src.research.crucible_v1.data import (
    as_date, as_moment, as_number, as_text, load_table, require_columns,
)
from .contract import need

_MISSING = object()


@dataclass
class Row:
    when: object
    entity: str
    price: float
    signal: float | None
    available: object
    adjusted: float | None = None
    terminal: float | None = None
    distribution: float | None = None


def _lag(spec):
    return int((spec.get("execution") or {}).get("signal_lag_dates", 0))


def _declared_lag(spec):
    return "execution" in spec


def _basis(spec):
    return spec.get("return_basis", "PRICE_ONLY")


def _price(row, spec):
    if _basis(spec) == "TOTAL_RETURN":
        return float(row.adjusted)
    return float(row.price)


def _rows(table, spec):
    v, pit = spec["variables"], spec["point_in_time"]
    required = [v["date"], v["entity"], v["price"], v["signal"]]
    for key in ("price_adjusted", "terminal_return", "distribution"):
        if v.get(key):
            required.append(v[key])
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
        adjusted = (as_number(table.columns[v["price_adjusted"]][i], f"ADJUSTED_PRICE_ROW_{i}")
                    if v.get("price_adjusted") else None)
        if _basis(spec) == "TOTAL_RETURN":
            need(adjusted is not None and adjusted > 0, f"ADJUSTED_PRICE_ROW_{i}")
        terminal = (as_number(table.columns[v["terminal_return"]][i], f"TERMINAL_RETURN_ROW_{i}")
                    if v.get("terminal_return") else None)
        need(terminal is None or -1 < terminal <= 1000, f"TERMINAL_RETURN_ROW_{i}")
        distribution = (as_number(table.columns[v["distribution"]][i],
                                  f"DISTRIBUTION_ROW_{i}")
                       if v.get("distribution") else None)
        start, end = spec["sample"]["start"], spec["sample"]["end"]
        if start and when < as_date(start, "SAMPLE_START"):
            continue
        if end and when > as_date(end, "SAMPLE_END"):
            continue
        available = (as_moment(table.columns[pit["available_at"]][i], f"AVAILABLE_ROW_{i}")
                    if pit["mode"] == "ENFORCED" and signal is not None else None)
        seen.add((when, entity))
        rows.append(Row(when, entity, price, signal, available, adjusted, terminal,
                        distribution))
    need(len(seen) == len(rows), "DUPLICATE_DATE_ENTITY")
    rows.sort(key=lambda r: (r.when, r.entity))
    return rows


def _paths(rows, spec):
    """Forward returns, terminal returns and each entity's last panel date.

    A terminal return on the last row before the panel end is the delisting
    return for the holding period that ends there. A terminal value on any other
    row is refused: it would silently change a period that has a next price.
    """
    by_entity = {}
    for row in rows:
        by_entity.setdefault(row.entity, []).append(row)
    dates = sorted({row.when for row in rows})
    following = dict(zip(dates, dates[1:]))
    forward, terminal, last_date = {}, {}, {}
    for entity, series in by_entity.items():
        series.sort(key=lambda r: r.when)
        for left, right in zip(series, series[1:]):
            if following[left.when] != right.when:
                continue  # No daily price, hence no daily return.
            p0, p1 = _price(left, spec), _price(right, spec)
            cash = float(right.distribution or 0.0) if right.distribution is not None else 0.0
            forward[(left.when, entity)] = (p1 + cash) / p0 - 1
        for position, row in enumerate(series):
            if row.terminal is not None and position != len(series) - 1:
                need(False, f"TERMINAL_NOT_LAST:{row.when.isoformat()}:{entity}")
        last = series[-1]
        last_date[entity] = last.when
        if last.terminal is not None:
            terminal[(last.when, entity)] = float(last.terminal)
    return forward, terminal, last_date


def _returns(rows):
    """Backward-compatible V001 helper: consecutive price ratios, no terminal."""
    return _paths(rows, {})[0]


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


def _tie_key(spec, when):
    if spec["portfolio"].get("tie_break", "ALPHABETICAL") == "HASH":
        return lambda r: (-r.signal,
                          hashlib.sha256(f"{when.isoformat()}|{r.entity}".encode()).hexdigest())
    return lambda r: (-r.signal, r.entity)


def _weights(rows_at_date, spec, series, when):
    eligible = [r for r in rows_at_date if r.signal is not None]
    eligible.sort(key=_tie_key(spec, when))
    n = len(eligible)
    need(n >= spec["sample"]["min_entities"], "TOO_FEW_ENTITIES_AT_REBALANCE")
    k = max(1, int(math.floor(n * spec["portfolio"]["quantile"])))
    if spec["portfolio"]["side"] == "LONG_SHORT":
        k = min(k, n // 2)
    need(k >= 1, "NO_HOLDINGS")
    boundary_tie = k < n and eligible[k - 1].signal == eligible[k].signal
    tied_names = (sum(1 for r in eligible if r.signal == eligible[k - 1].signal)
                  if boundary_tie else 0)
    limit = spec["portfolio"].get("tie_limit_share")
    if limit is not None and n and tied_names / n > limit:
        need(False, f"TIED_BOUNDARY:{when.isoformat()}:{tied_names}/{n}")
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
            weights.update({name: -value for name, value in
                            _leg_weights(short, gross / 2, series, when, lookback).items()})
        else:
            weights.update(_leg_weights(long, gross, series, when, lookback))
    return weights, {"entities": n, "long": len(long), "short": len(short),
                     "boundary_tie": bool(boundary_tie), "tied_names": tied_names}


def _turnover(previous, current):
    keys = set(previous) | set(current)
    return 0.5 * sum(abs(current.get(k, 0) - previous.get(k, 0)) for k in keys)


def _drawdown(equity):
    """Drawdown from the initial NAV, not from the first observed value."""
    values = np.concatenate(([1.0], np.asarray(equity, dtype=float)))
    peak = np.maximum.accumulate(values)
    return float(np.min(values / peak - 1))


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


def _side_aware(daily, benchmark, spec, annual):
    """The reference the finding asks for: zero for a neutral book, gross x universe."""
    values = [value for value in benchmark if value is not None]
    if len(values) < 2 or len(values) != len(benchmark):
        return {"status": "NOT_COMPUTED", "reason": "INCOMPLETE_BENCHMARK"}
    universe = np.asarray(values, dtype=float)
    gross = float(spec["portfolio"]["gross"])
    if spec["portfolio"]["side"] == "LONG_SHORT":
        reference = np.zeros_like(universe)
        kind = "ZERO_FOR_A_DOLLAR_NEUTRAL_BOOK"
    else:
        reference = gross * universe
        kind = "GROSS_TIMES_EQUAL_WEIGHT_UNIVERSE"
    difference = np.asarray(daily, dtype=float) - reference
    tracking = float(np.std(difference, ddof=1))
    return {
        "status": "COMPUTED", "kind": kind,
        "total_return": float(np.prod(1 + reference) - 1),
        "mean_difference": float(np.mean(difference)),
        "information_ratio": (float(np.mean(difference) / tracking * math.sqrt(annual))
                              if tracking > 0 else None),
        "note": ("Side-aware reference for this book. Descriptive only; it is not a factor "
                 "model, an alpha test or an investable benchmark."),
    }


def _cost_sensitivity(gross, cost, financing):
    """Derived stress: net_t(m) = gross_t - m x cost_t - financing_t.

    This is a fixed-path sensitivity. In DRIFT mode a full rerun can
    change subsequent weights because costs change NAV. Break-even is the multiplier
    that zeroes the compounded net return.
    """
    g = np.asarray(gross, dtype=float)
    c = np.asarray(cost, dtype=float)
    f = np.asarray(financing, dtype=float)

    def total(multiplier):
        return float(np.prod(1.0 + g - multiplier * c - f) - 1.0)

    base = total(1.0)
    body = {
        "gate_multiplier": 2.0,
        "multipliers": {f"{m:g}": total(m) for m in (1.0, 2.0, 3.0)},
        "base_total_return": base,
        "cost_sensitive": bool(base > 0 and total(2.0) <= 0),
        "break_even_multiplier": None,
        "note": ("Derived from the recorded gross and cost series. Equal to a real rerun "
                 "with every cost field multiplied, because neither the weights nor the "
                 "gross return depend on the multiplier."),
    }
    if base > 0 and float(np.sum(c)) > 0:
        high = 1.0
        while total(high) > 0 and high < 1024.0:
            high *= 2.0
        if total(high) <= 0:
            low = 0.0
            for _ in range(200):
                middle = (low + high) / 2.0
                if total(middle) > 0:
                    low = middle
                else:
                    high = middle
            body["break_even_multiplier"] = (low + high) / 2.0
        else:
            body["break_even_multiplier"] = None
            body["break_even_note"] = "NO_FINITE_BREAK_EVEN"
    return body


def _metrics(daily, equity, spec, turnover, exposure, benchmark, gross, cost, financing,
             terminal_exits, ties, declared_lag, lag):
    from scipy.stats import skew
    need(len(daily) >= 2, "TOO_FEW_RETURN_DAYS")
    annual = spec["evaluation"]["annualization"]
    rf_daily = spec["evaluation"]["risk_free_rate"] / annual
    net = np.asarray(daily, dtype=float)
    gross_series = np.asarray([item["gross"] for item in exposure], dtype=float)
    if spec["portfolio"]["side"] == "LONG_ONLY":
        excess = net - rf_daily * gross_series
        sharpe_basis = "NET_MINUS_RF_TIMES_GROSS"
    else:
        excess = net
        sharpe_basis = "NET_SELF_FINANCING"
    sd = float(np.std(excess, ddof=1))
    mean = float(np.mean(excess))
    downside = np.minimum(excess, 0)
    downside_sd = float(math.sqrt(np.mean(downside ** 2)))
    total = float(equity[-1] - 1)
    years = len(daily) / annual
    cagr = float(equity[-1] ** (1 / years) - 1) if years > 0 and equity[-1] > 0 else None
    benchmark_metrics = (_benchmark_metrics(daily, benchmark, annual, rf_daily)
                         if benchmark is not None else {"status": "NOT_COMPUTED"})
    if benchmark_metrics["status"] == "COMPUTED":
        benchmark_metrics["side_aware"] = _side_aware(daily, benchmark, spec, annual)
    stress = _cost_sensitivity(gross, cost, financing)
    dsr = _deflated_sharpe(excess, spec["evaluation"]["trials"],
                           spec["evaluation"].get("trial_sharpe_sd"))
    refuse_lag = not declared_lag
    # Under an enforced point-in-time mode every surviving row was available
    # strictly before its trade date, so lag 0 is not a same-close assumption.
    cap_lag = declared_lag and lag == 0 and spec["point_in_time"]["mode"] != "ENFORCED"
    if total > 0 and dsr["dsr"] is not None and dsr["dsr"] >= 0.95 and mean > 0:
        classification = "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"
    elif total > 0:
        classification = "POSITIVE_BUT_NOT_DEFLATED"
    else:
        classification = "NO_POSITIVE_NET_PERFORMANCE"
    if cap_lag and classification.startswith("POSITIVE"):
        classification = "POSITIVE_SAME_CLOSE_UNCERTIFIED"
    reasons = []
    if refuse_lag:
        reasons.append("EXECUTION_LAG_UNDECLARED")
    elif lag == 0:
        reasons.append("SAME_CLOSE_UNCERTIFIED")
    if stress["cost_sensitive"]:
        reasons.append("COST_SENSITIVE")
    eligibility = {
        "eligible": classification == "POSITIVE_NET_PERFORMANCE_AFTER_COSTS" and not reasons,
        "reasons": reasons,
        "note": "Selection eligibility is advisory to the campaign. It never authorises a claim.",
    }
    return {
        "days": len(daily),
        "total_return": total,
        "cagr": cagr,
        "annualized_volatility": sd * math.sqrt(annual),
        "sharpe": mean / sd * math.sqrt(annual) if sd > 0 else None,
        "sortino": mean / downside_sd * math.sqrt(annual) if downside_sd > 0 else None,
        "max_drawdown": _drawdown(equity),
        "hit_rate": float(np.mean(net > 0)),
        "skew": float(skew(net)) if float(np.std(net, ddof=1)) > 0 else 0.0,
        "turnover_per_rebalance": float(np.mean(turnover)) if turnover else None,
        "turnover_annualized": (float(np.mean(turnover)) * annual
                                / spec["portfolio"]["rebalance_days"]) if turnover else None,
        "gross_exposure_mean": float(np.mean([x["gross"] for x in exposure])) if exposure else None,
        "net_exposure_mean": float(np.mean([x["net"] for x in exposure])) if exposure else None,
        "short_exposure_mean": float(np.mean([x["short"] for x in exposure])) if exposure else None,
        "hold_mode": spec["portfolio"].get("hold_mode", "FIXED_WEIGHTS"),
        "sharpe_basis": sharpe_basis,
        "classification": classification,
        "benchmark": benchmark_metrics,
        "capacity": {"status": "UNKNOWN",
                     "reason": "no advance, volume, participation or borrow-locate input is declared"},
        "deflated_sharpe": dsr,
        "cost_sensitivity": stress,
        "selection_eligibility": eligibility,
        "execution": {
            "signal_lag_dates": lag,
            "declared": declared_lag,
            "same_close_uncertified": cap_lag,
            "note": ("A signal observed at the close of its date is traded at the close of the "
                     "lag-th later panel date." if declared_lag else
                     "Legacy V001 convention: the signal close is also the trade close. A campaign "
                     "must declare execution.signal_lag_dates before treating this as net performance."),
        },
        "return_basis": _basis(spec),
        "cost_basis": spec["costs"].get("cost_basis", "PER_ONE_WAY_TURNOVER_COMBINED"),
        "terminal_exits": terminal_exits,
        "tie_stats": ties,
        "pbo": "NOT_COMPUTED",
    }


def backtest(spec, dataset):
    table = load_table(dataset, spec["dataset"]["format"])
    need(table.source["sha256"] == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    rows = _rows(table, spec)
    all_dates = sorted({r.when for r in rows})
    need(len(all_dates) >= spec["sample"]["min_dates"], "TOO_FEW_DATES")
    need(len({r.entity for r in rows}) >= spec["sample"]["min_entities"], "TOO_FEW_ENTITIES")
    forward, terminal, last_date = _paths(rows, spec)
    panel_end = all_dates[-1]
    series = {}
    for (date, entity), ret in forward.items():
        series.setdefault(entity, []).append((date, ret))
    for entity in series:
        series[entity].sort()

    lag = _lag(spec)
    declared_lag = _declared_lag(spec)
    position = {date: index for index, date in enumerate(all_dates)}
    trade_dates = all_dates[:-1]
    # At the final close no further cross-section is observable. Settle
    # terminal payoffs on the incoming position, never buy only the names
    # whose terminal outcome happens to be known.
    final_payoffs = {entity: payoff for (when, entity), payoff in terminal.items()
                     if when == panel_end}
    for entity, payoff in final_payoffs.items():
        key = (all_dates[-2], entity)
        if key in forward:
            forward[key] = (1 + forward[key]) * (1 + payoff) - 1
    trade_dates = [date for date in trade_dates if position[date] - lag >= 0]
    warmup_dates = 0
    if spec["portfolio"]["weighting"] != "EQUAL":
        warmup_dates = spec["portfolio"]["volatility_lookback"]
        need(len(trade_dates) > warmup_dates, "INSUFFICIENT_VOLATILITY_WARMUP")
        trade_dates = trade_dates[warmup_dates:]
        need(len(trade_dates) >= spec["sample"]["min_dates"], "TOO_FEW_DATES_AFTER_WARMUP")
    need(len(trade_dates) >= 2, "TOO_FEW_DATES")

    by_date = {}
    for row in rows:
        if row.signal is None:
            continue
        if spec["point_in_time"]["mode"] == "ENFORCED":
            # The signal is used at the close of its date. Require the value to
            # have been available strictly before that date, not at 23:59 of it.
            if row.available.date() >= row.when:
                continue
        by_date.setdefault(row.when, []).append(row)
    need(by_date, "NO_ELIGIBLE_ROWS")
    row_index = {(row.when, row.entity) for row in rows}

    mode = spec["portfolio"].get("hold_mode", "FIXED_WEIGHTS")
    target, prior_target, drifted = {}, {}, {}
    daily, gross_series, cost_series, financing_series = [], [], [], []
    turnover, exposure, benchmark = [], [], []
    holdings, terminal_exits = [], []
    ties = {"rebalances_with_boundary_tie": 0, "tied_boundary_names": 0}
    stale_signal_exclusions = 0
    censored_at_end = 0
    for index, when in enumerate(trade_dates):
        signal_date = all_dates[position[when] - lag]
        rebalance = index % spec["portfolio"]["rebalance_days"] == 0
        if rebalance:
            current_rows = []
            for row in by_date.get(signal_date, []):
                if (when, row.entity) not in row_index:
                    stale_signal_exclusions += 1
                    continue
                current_rows.append(row)
            if current_rows:
                target, info = _weights(current_rows, spec, series, when)
            else:
                # A scheduled rebalance during a gap in forecast coverage
                # liquidates the book, including its turnover cost.
                need(not by_date.get(signal_date), f"NO_ELIGIBLE_ROWS:{when.isoformat()}")
                target, info = {}, {"entities": 0, "long": 0, "short": 0,
                                    "boundary_tie": False, "tied_names": 0}
            # Trade from the weights actually held at the previous close, not
            # from the previous target. Under DRIFT those differ, and trading
            # the difference is what a real rebalance costs.
            turnover.append(_turnover(drifted if mode == "DRIFT" else prior_target, target))
            prior_target = dict(target)
            held = dict(target)
            ties["rebalances_with_boundary_tie"] += int(info["boundary_tie"])
            ties["tied_boundary_names"] += int(info["tied_names"])
            holdings.append({"date": when.isoformat(), **info,
                             "weights": {name: round(weight, 12)
                                         for name, weight in sorted(target.items())}})
        else:
            held = dict(drifted) if mode == "DRIFT" else dict(target)

        gross_return = 0.0
        realised = {}
        newly_dead = set()
        for entity, weight in held.items():
            value = forward.get((when, entity), _MISSING)
            if value is _MISSING:
                value = terminal.get((when, entity), _MISSING)
                if value is _MISSING:
                    if last_date.get(entity) == when and when < panel_end:
                        need(False, f"UNDECLARED_TERMINAL_RETURN:{when.isoformat()}:{entity}")
                    need(False, f"MISSING_RETURN:{when.isoformat()}:{entity}")
                newly_dead.add(entity)
                terminal_exits.append({"date": when.isoformat(), "entity": entity,
                                       "return": float(value), "weight": float(weight)})
            if when == all_dates[-2] and entity in final_payoffs:
                terminal_exits.append({"date": panel_end.isoformat(), "entity": entity,
                                       "return": final_payoffs[entity], "weight": float(weight)})
            realised[entity] = float(value)
            gross_return += weight * value
        for entity in newly_dead:
            target.pop(entity, None)
            prior_target.pop(entity, None)
            held.pop(entity, None)
        short = sum(abs(weight) for weight in held.values() if weight < 0)
        gross_exposure = sum(abs(weight) for weight in held.values())
        trade_cost = 0.0
        if rebalance and turnover:
            per_side = 2.0 if spec["costs"].get("cost_basis") == "PER_SIDE" else 1.0
            trade_cost = (turnover[-1] * (spec["costs"]["commission_bps"]
                                          + spec["costs"]["slippage_bps"]) / 10000.0 * per_side)
        borrow = short * spec["costs"]["short_borrow_bps_per_year"] / 10000.0 / spec["evaluation"]["annualization"]
        cost = trade_cost + borrow
        financing = 0.0
        if gross_exposure > 1.0:
            financing = ((gross_exposure - 1.0) * spec["costs"].get("financing_bps_per_year", 0.0)
                         / 10000.0 / spec["evaluation"]["annualization"])
        net = gross_return - cost - financing
        need(net > -1, "NET_RETURN_BELOW_MINUS_ONE")
        daily.append(net)
        gross_series.append(gross_return)
        cost_series.append(cost)
        financing_series.append(financing)
        # A terminal exit between rebalances leaves proceeds as cash earning
        # nothing until the next rebalance. Report that cash, so the drop in
        # gross exposure is visible instead of implicit.
        held_value = sum(held.values())
        cash = max(0.0, 1.0 - held_value) if short == 0 else None
        exposure.append({"gross": gross_exposure, "net": held_value,
                         "cash": cash, "short": short})
        if mode == "DRIFT" and held:
            growth = 1.0 + net
            drifted = ({name: weight * (1.0 + realised[name]) / growth
                        for name, weight in held.items()} if growth > 0 else dict(held))
        else:
            drifted = dict(target)
        universe = []
        for row in by_date.get(when, []):
            value = forward.get((when, row.entity), _MISSING)
            if value is _MISSING:
                value = terminal.get((when, row.entity), _MISSING)
            if value is not _MISSING:
                universe.append(float(value))
        benchmark.append(float(np.mean(universe)) if universe else None)

    equity = np.cumprod(1 + np.asarray(daily))
    metrics = _metrics(daily, equity, spec, turnover, exposure, benchmark,
                       gross_series, cost_series, financing_series, terminal_exits,
                       ties, declared_lag, lag)
    return {
        "rows": len(rows), "dates": len(trade_dates), "warmup_dates": warmup_dates,
        "rebalances": len(turnover),
        "holdings": holdings,
        "daily_returns": [{"date": when.isoformat(), "return": float(value)}
                          for when, value in zip(trade_dates, daily)],
        "daily_gross_returns": [{"date": when.isoformat(), "return": float(value)}
                                for when, value in zip(trade_dates, gross_series)],
        "daily_cost_returns": [{"date": when.isoformat(), "return": float(value)}
                               for when, value in zip(trade_dates, cost_series)],
        "daily_financing_returns": [{"date": when.isoformat(), "return": float(value)}
                                    for when, value in zip(trade_dates, financing_series)],
        "metrics": metrics, "classification": metrics["classification"],
        "costs": spec["costs"], "portfolio": spec["portfolio"],
        "stale_signal_exclusions": stale_signal_exclusions,
        "censored_at_panel_end": censored_at_end,
        "accounting_note": (
            "FIXED_WEIGHTS: the target is restored every period at no cost; no borrow-locate "
            "or capacity model." if mode == "FIXED_WEIGHTS" else
            "DRIFT: held weights move with realised returns and are traded back to target only "
            "at a rebalance; no borrow-locate or capacity model."),
    }

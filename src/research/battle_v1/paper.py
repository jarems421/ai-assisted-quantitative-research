"""Forward paper account for one frozen strategy state.

This is not a second historical backtest. It refuses a panel that reaches back
to or before the freeze date, and it holds the frozen weights rather than
recomputing them, so its only job is to value a declared configuration on new
prices. A missing price, an unadjusted series, a retrain boundary or a declared
liquidity cap refuses the run instead of being filled or ignored.
"""
from __future__ import annotations

import math

import numpy as np

from . import BANNER, PAPER_RESULT_SCHEMA
from .contract import BattleError, EVIDENTIAL, need, strategy_hash
from src.research.artifact_v1 import write_json_once, write_once
from src.research.spec import digest

ANNUALIZATION = 252


def _window(strategy, panel):
    as_of = strategy["as_of"]
    dates = panel["dates"]
    need(dates, "PANEL_EMPTY")
    need(all(when > as_of for when in dates), "FORWARD_WINDOW_ONLY")
    retrain = strategy["model"]["retrain"]
    required_at = None
    if retrain["policy"] == "SCHEDULE":
        from datetime import date, timedelta
        boundary = (date.fromisoformat(as_of) + timedelta(days=retrain["cadence_days"])).isoformat()
        if dates[-1] >= boundary:
            raise BattleError(f"RETRAIN_REQUIRED:{boundary}")
        required_at = boundary
    need(panel["meta"]["fixture"] == strategy["fixture"], "PANEL_FIXTURE_MISMATCH")
    need(panel["meta"]["corporate_actions"] != "UNADJUSTED", "PANEL_UNADJUSTED_REFUSED")
    execution = strategy["execution"]
    need(execution["decision_time"] == "PREVIOUS_CLOSE" and execution["trade_time"] == "NEXT_CLOSE",
         "PAPER_EXECUTION_UNSUPPORTED")
    return required_at


def _price(panel, when, entity):
    value = panel["rows"].get((when, entity))
    need(value is not None, f"MISSING_PRICE:{when}:{entity}")
    return value


def _returns(panel, when, previous, entities):
    out = {}
    for entity in entities:
        now, before = _price(panel, when, entity), _price(panel, previous, entity)
        out[entity] = now / before - 1
    return out


def _drawdown(equity):
    peak = np.maximum.accumulate(equity)
    return float(np.min(equity / peak - 1))


def _metrics(daily, equity, benchmark, attribution, costs, exposure, turnover):
    need(len(daily) >= 2, "TOO_FEW_PAPER_DAYS")
    net = np.asarray([row["net_return"] for row in daily], dtype=float)
    excess = np.asarray([row["net_return"] - row["benchmark_return"] for row in daily])
    sd = float(np.std(net, ddof=1))
    years = len(net) / ANNUALIZATION
    total = float(equity[-1] - 1)
    benchmark_total = float(benchmark[-1] - 1)
    excess_sd = float(np.std(excess, ddof=1))
    return {
        "days": int(len(net)),
        "total_net_return": total,
        "cagr": float(equity[-1] ** (1 / years) - 1) if years > 0 and equity[-1] > 0 else None,
        "annualized_volatility": sd * math.sqrt(ANNUALIZATION),
        "sharpe": float(np.mean(net) / sd * math.sqrt(ANNUALIZATION)) if sd > 0 else None,
        "max_drawdown": _drawdown(equity),
        "hit_rate": float(np.mean(net > 0)),
        "total_benchmark_return": benchmark_total,
        "total_excess_return": total - benchmark_total,
        "mean_daily_excess": float(np.mean(excess)),
        "tracking_error": excess_sd * math.sqrt(ANNUALIZATION),
        "information_ratio": (float(np.mean(excess) / excess_sd * math.sqrt(ANNUALIZATION))
                              if excess_sd > 0 else None),
        "mean_turnover": float(np.mean(turnover)) if turnover else 0.0,
        "gross_exposure_mean": float(np.mean([row["gross"] for row in exposure])) if exposure else None,
        "net_exposure_mean": float(np.mean([row["net"] for row in exposure])) if exposure else None,
        "short_exposure_mean": float(np.mean([row["short"] for row in exposure])) if exposure else None,
        "max_abs_weight": float(np.max([row["max_abs"] for row in exposure])) if exposure else None,
        "costs": costs,
        "attribution": attribution,
    }


def run(strategy, panel, out, *, expected_state_hash=None):
    """Value one frozen strategy on a forward panel and write the result once.

    The result binds ``strategy_state_hash``. ``expected_state_hash`` is the
    ledger record's hash; when it is supplied, a strategy whose recomputed hash
    differs is refused, so a result can never be filed under another frozen
    state.
    """
    need(isinstance(strategy, dict) and isinstance(panel, dict), "PAPER_INPUT")
    state_hash = strategy_hash(strategy)
    if expected_state_hash is not None:
        need(state_hash == expected_state_hash, "PAPER_STRATEGY_STATE_MISMATCH")
    out_path = out
    retrain_required_at = _window(strategy, panel)
    state = strategy["state"]
    weights = {name: float(value) for name, value in state["weights"].items()}
    benchmark = list(strategy["benchmark"]["universe"])
    dates = panel["dates"]
    held = sorted(weights)
    required = sorted(set(held) | set(benchmark))
    missing = [name for name in required if (dates[0], name) not in panel["rows"]]
    if missing:
        raise BattleError(f"MISSING_PRICE:{dates[0]}:{missing[0]}")
    target = weights
    costs = {"commission": 0.0, "slippage": 0.0, "borrow": 0.0}
    # Establish the frozen positions at the first forward close. The cost is
    # paid once and is carried in the first daily net return, so the equity
    # curve starts at one and includes every charge.
    initial_turnover = 0.5 * sum(abs(value) for value in target.values())
    initial_cost = initial_turnover * (strategy["costs"]["commission_bps"]
                                       + strategy["costs"]["slippage_bps"]) / 10000
    costs["commission"] += initial_turnover * strategy["costs"]["commission_bps"] / 10000
    costs["slippage"] += initial_turnover * strategy["costs"]["slippage_bps"] / 10000
    equity = 1.0
    daily, exposure, turnover_rows, contributions = [], [], [], {}
    max_adv = strategy["execution"].get("max_adv_fraction")
    paper_notional = float(strategy["execution"]["paper_notional"])
    if max_adv is not None:
        for name, weight in target.items():
            available = panel["adv"].get((dates[0], name))
            need(available is not None, f"ADV_MISSING:{dates[0]}:{name}")
            notional = abs(weight) * paper_notional
            need(notional <= max_adv * available + 1e-9,
                 f"LIQUIDITY_LIMIT:{dates[0]}:{name}:{notional:.2f}>{max_adv * available:.2f}")
    current = dict(target)
    for position in range(1, len(dates)):
        when, previous = dates[position], dates[position - 1]
        returns = _returns(panel, when, previous, required)
        # The weights that earned this day's return are the weights held at the
        # previous close, before any rebalance. Attribution uses the same series.
        earned = dict(current)
        gross_return = sum(earned[name] * returns[name] for name in held)
        need(1 + gross_return > 0, f"PORTFOLIO_INSOLVENT:{when}")
        drifted = {name: earned[name] * (1 + returns[name]) / (1 + gross_return) for name in held}
        rebalance = position % strategy["portfolio"]["rebalance_days"] == 0
        turnover = 0.0
        if rebalance:
            keys = set(drifted) | set(target)
            turnover = 0.5 * sum(abs(target.get(name, 0.0) - drifted.get(name, 0.0)) for name in keys)
            if max_adv is not None:
                for name in keys:
                    delta = abs(target.get(name, 0.0) - drifted.get(name, 0.0))
                    notional = delta * equity * paper_notional
                    available = panel["adv"].get((when, name))
                    need(available is not None, f"ADV_MISSING:{when}:{name}")
                    need(notional <= max_adv * available + 1e-9,
                         f"LIQUIDITY_LIMIT:{when}:{name}:{notional:.2f}>{max_adv * available:.2f}")
            current = dict(target)
        else:
            current = drifted
        commission = turnover * strategy["costs"]["commission_bps"] / 10000
        slippage = turnover * strategy["costs"]["slippage_bps"] / 10000
        short = sum(abs(value) for value in current.values() if value < 0)
        borrow = short * strategy["costs"]["short_borrow_bps_per_year"] / 10000 / ANNUALIZATION
        costs["commission"] += commission
        costs["slippage"] += slippage
        costs["borrow"] += borrow
        net_return = gross_return - commission - slippage - borrow - (initial_cost if position == 1 else 0.0)
        need(net_return > -1, f"NET_RETURN_BELOW_MINUS_ONE:{when}")
        equity *= 1 + net_return
        benchmark_return = float(np.mean([returns[name] for name in benchmark]))
        for name in held:
            contributions[name] = contributions.get(name, 0.0) + earned[name] * returns[name]
        daily.append({"date": when, "gross_return": gross_return, "net_return": net_return,
                      "benchmark_return": benchmark_return,
                      "commission": commission, "slippage": slippage, "borrow": borrow,
                      "turnover": turnover})
        exposure.append({"date": when, "gross": sum(abs(value) for value in current.values()),
                         "net": sum(current.values()), "short": short,
                         "max_abs": max([abs(value) for value in current.values()] or [0])})
        turnover_rows.append(turnover)
    need(daily, "TOO_FEW_PAPER_DAYS")
    equity_curve = np.cumprod(np.asarray([1 + row["net_return"] for row in daily]))
    benchmark_curve = np.cumprod(np.asarray([1 + row["benchmark_return"] for row in daily]))
    attribution_rows = sorted(({"entity": name, "contribution": value}
                               for name, value in contributions.items()),
                              key=lambda item: (-abs(item["contribution"]), item["entity"]))
    gross_sum = float(np.sum([row["gross_return"] for row in daily]))
    attributed = float(np.sum([row["contribution"] for row in attribution_rows]))
    attribution = {"rows": attribution_rows[:20], "total_gross_return": gross_sum,
                   "attributed_gross_return": attributed, "residual": gross_sum - attributed}
    metrics = _metrics(daily, equity_curve, benchmark_curve, attribution, costs, exposure,
                       turnover_rows)
    complete = len(daily) >= strategy["horizon"]["length"]
    if metrics["total_net_return"] > 0 and metrics["total_excess_return"] > 0:
        classification = "PAPER_POSITIVE_NET_AND_ABOVE_BENCHMARK"
    elif metrics["total_net_return"] > 0:
        classification = "PAPER_POSITIVE_BUT_BELOW_BENCHMARK"
    else:
        classification = "PAPER_NON_POSITIVE"
    body = {
        "schema": PAPER_RESULT_SCHEMA, "banner": BANNER,
        "strategy_id": strategy["strategy_id"],
        "strategy_state_hash": state_hash,
        "fixture": strategy["fixture"],
        "evidential_status": EVIDENTIAL[strategy["fixture"]],
        "claim_scope": "FORWARD_PAPER_ONLY_NO_EXECUTION",
        "period": {"start": dates[0], "end": dates[-1]},
        "complete": complete,
        "horizon_days": strategy["horizon"]["length"],
        "retrain_required_at": retrain_required_at,
        "panel": {"sha256": panel["sha256"], "corporate_actions": panel["meta"]["corporate_actions"],
                  "source": panel["meta"]["source"]["name"]},
        "portfolio": strategy["portfolio"], "costs": strategy["costs"],
        "benchmark": strategy["benchmark"], "execution": strategy["execution"],
        "daily": daily, "exposure": exposure, "metrics": metrics,
        "classification": classification,
        "limitations": [
            "A paper account values a frozen configuration on supplied new prices; it is not an execution system.",
            "Slippage is the declared constant. No order book, queue, market impact or fill uncertainty is modelled.",
            "Borrow availability, locate fees and corporate actions beyond the declared panel adjustment are not certified.",
            "The frozen weights are held by rule. Any retrain or rebalance-policy change needs a new frozen state.",
            "Synthetic or retrospective prices cannot become live evidence by relabelling.",
        ],
        "authorises": [],
    }
    return body, out_path


def write(result, path, markdown_path=None):
    """Write the result once. Identical bytes are accepted; different bytes refuse."""
    body = dict(result)
    body["result_sha256"] = digest(result)
    from pathlib import Path
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_json_once(path, body)
    if markdown_path is not None:
        Path(markdown_path).parent.mkdir(parents=True, exist_ok=True)
        write_once(markdown_path, markdown(body).encode("utf-8"))
    return body, Path(path)


def _fmt(value, digits=4):
    if value is None:
        return "-"
    return f"{value:.{digits}g}" if isinstance(value, float) else str(value)


def markdown(result):
    metrics = result["metrics"]
    out = [f"# Forward paper account: {result['strategy_id']}", "", f"> {result['banner']}", "",
           f"**Period.** {result['period']['start']} to {result['period']['end']} "
           f"({metrics['days']} daily observations; complete: {result['complete']})", "",
           f"**Classification.** `{result['classification']}`  ",
           f"**Evidential status.** `{result['evidential_status']}`", "",
           "| Metric | Value |", "|---|---:|",
           f"| Total net return | {_fmt(metrics['total_net_return'])} |",
           f"| Benchmark return | {_fmt(metrics['total_benchmark_return'])} |",
           f"| Total excess return | {_fmt(metrics['total_excess_return'])} |",
           f"| Annualised volatility | {_fmt(metrics['annualized_volatility'])} |",
           f"| Sharpe | {_fmt(metrics['sharpe'])} |",
           f"| Information ratio | {_fmt(metrics['information_ratio'])} |",
           f"| Maximum drawdown | {_fmt(metrics['max_drawdown'])} |",
           f"| Mean turnover | {_fmt(metrics['mean_turnover'])} |", "",
           f"Costs: commission {_fmt(metrics['costs']['commission'])}, "
           f"slippage {_fmt(metrics['costs']['slippage'])}, borrow {_fmt(metrics['costs']['borrow'])}.", "",
           "## Limitations", ""] + [f"- {value}" for value in result["limitations"]] + [
           "", f"Result `{result.get('result_sha256', 'unsealed')}`. No forecast, advice or authority is granted.", ""]
    return "\n".join(out)

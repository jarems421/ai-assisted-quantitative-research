# Temper V001: cost-aware cross-sectional backtest

**2026-12-09. IMPLEMENTED OFFLINE; NO FORECAST OR INVESTMENT ADVICE.**

Temper V001 takes a declared signal, ranks a cross-section, forms equal-weight long and short legs, applies commissions, slippage and short borrow, and reports net historical performance. It is the fifth stage of Research OS.

It answers one question: **does the declared signal survive a transparent, costed historical simulation?** It does not prove that the signal will persist, that the portfolio is optimal or that the data are free of survivorship bias.

## Commands

```sh
python -m src.research.temper_v1 plan --spec spec.json --out runs/TMP-001 --owner "Owner name"
python -m src.research.temper_v1 run  --spec spec.json --out runs/TMP-001 --owner "Owner name"
python -m src.research.temper_v1 verify --result runs/TMP-001/result.json
python -m src.research.temper_v1 verify --result runs/TMP-001/result.json --rerun
python -m src.research.temper_v1 demo --out /tmp/temper-demo
```

## Specification

`TEMPER_BACKTEST_SPEC_V001` declares:

| Field | Meaning |
|---|---|
| `backtest_id` | Stable `TMP-...` identifier |
| `fixture` | `SYNTHETIC`, `RETROSPECTIVE` or `LIVE` |
| `dataset` | Date, entity, price and signal columns; path, format and SHA-256 |
| `sample` | Optional window, minimum entities and minimum dates |
| `portfolio` | `LONG_SHORT` or `LONG_ONLY`; quantile; gross; rebalance days; `EQUAL`, `INVERSE_VOLATILITY` or `RISK_PARITY`; volatility lookback; `hold_mode` (`DRIFT` or `FIXED_WEIGHTS`) |
| `costs` | Commission, slippage and annual short borrow, in basis points |
| `evaluation` | Annualisation, risk-free rate and the number of trials |
| `point_in_time` | `RETROSPECTIVE`, or `ENFORCED` with an availability column |

The backtest uses close-to-close returns from the supplied prices. The signal on date `t` selects holdings whose return is measured from `t` to the next available price. A signal with an availability timestamp after `t` is excluded when point-in-time enforcement is on.

## Mechanics

- The cross-section is ranked by signal. The top quantile is long. In long-short mode the bottom quantile is short.
- With `EQUAL`, weights are equal inside each leg. With `INVERSE_VOLATILITY`, each weight is proportional to `1 / trailing volatility`, normalised inside its leg. With `RISK_PARITY`, long-only weights use the trailing covariance matrix and equalise each holding's risk contribution. Gross exposure is the declared value; long-short mode splits it equally between long and short.
- Inverse volatility and risk parity use only returns strictly before the rebalance date, over the declared lookback. A global warmup prefix is dropped and reported as `warmup_dates`; the effective sample must still meet `min_dates`. A late-starting held entity with too little history, a zero volatility, a singular covariance or a failed risk-parity solve refuses the backtest. Risk parity is long-only. Its lookback must be greater than the number of selected holdings; otherwise the covariance is singular and the backtest refuses.
- `hold_mode` decides what happens between rebalances. `DRIFT` holds the position: each weight moves with its own realised return, and a rebalance trades the difference between the drifted weight and the new target. `FIXED_WEIGHTS` restores the target every period at no cost; it is the historical V001 behaviour and is accepted only for a direct single backtest. A Lab campaign requires `DRIFT`.
- Turnover is one-way: `0.5 × Σ |w_target − w_held|`, measured against the weights actually held. Commission and slippage apply to turnover at a rebalance. `turnover_annualized` is the mean one-way turnover per rebalance scaled by `annualization / rebalance_days`.
- Short borrow accrues daily on the absolute short exposure.
- A held entity without a next price refuses the backtest. The engine does not fill, interpolate or drop the position.
- The last cross-section has no forward return and is not traded.

## Output

- The effective `dates`, the dropped `warmup_dates` and the rebalance count.
- Total net return, CAGR, annualised volatility, Sharpe, Sortino, maximum drawdown and hit rate.
- Mean turnover per rebalance, annualised turnover, mean gross, net and short exposure.
- `benchmark`: the equal-weight eligible universe over the same dates, with its total return, Sharpe, maximum drawdown, mean daily difference and information ratio. It is a descriptive comparison, not an alpha benchmark or an investable index.
- `capacity: UNKNOWN`, because no advance, volume, participation or borrow-locate input is declared.
- `hold_mode`, so a reader can see whether the result used drift or restored weights.
- A deflated Sharpe ratio using the declared trial count, skew and kurtosis. The multiple-testing benchmark is the expected maximum Sharpe under independent trials.
- `PBO: NOT_COMPUTED`. A single backtest has no configuration matrix. Use `python -m src.research.temper_v1.pbo --returns matrix.csv` with the real compared configurations.
- A classification: `POSITIVE_NET_PERFORMANCE_AFTER_COSTS`, `POSITIVE_BUT_NOT_DEFLATED` or `NO_POSITIVE_NET_PERFORMANCE`.

`POSITIVE_NET_PERFORMANCE_AFTER_COSTS` requires positive net return, positive Sharpe and a deflated Sharpe at or above 0.95. It is a historical statement, not a forecast or an edge claim.

Every result carries `claim_scope: NET_HISTORICAL_PERFORMANCE_NO_FORECAST`, an evidential status and `authorises: []`.

## Limits

- Close-to-close returns and a simple linear cost model are approximations. Market impact, borrow availability, locate fees, taxes and capacity are absent. `DRIFT` removes the free daily restore, but it is not an execution simulator.
- The benchmark is the equal-weight eligible universe. It is not a factor model, a tradable index or a capacity-aware alternative.
- The declared trial count must include every configuration inspected. Understating it inflates the deflated Sharpe.
- Survivorship, delisting returns, corporate actions and exact execution prices are not certified.
- A positive historical result can be the product of selection, a regime, a data error or a cost underestimate.
- No live trading, capital, order or provider call is made.

## Tests

`python -m unittest discover -s tests -p "test_temper_v1.py" -v` uses synthetic panels. It checks a positive signal, a reversed signal, high costs, inverse-volatility ordering, risk-parity contributions and an end-to-end run, gross short exposure, prior-only volatility, the warmup sample minimum, an old equal-weight spec, duplicate rows, unknown fields and byte reproduction.

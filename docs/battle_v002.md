# Battle V002: frozen strategy state and prospective evidence

**2026-12-10. IMPLEMENTED OFFLINE; NO TRADING, MARKET FEED OR PROVIDER CALL.**

Battle asks one question that the historical stages cannot answer. After a research configuration is frozen, what happens when genuinely new information arrives?

Crucible, Whetstone and Temper describe a declared historical design. Battle records a forward commitment and the later observation. A forward observation is still not proof: it is one sample from one period, and it can confirm or contradict a historical result without showing why.

V002 replaces the V001 scalar forecast with a frozen strategy state and typed forecasts. The V001 ledger envelope and its scalar forecast are unchanged, so an old ledger replays byte for byte. The record payloads are versioned separately.

## 1. Commands

| Command | Purpose |
|---|---|
| `strategy --ledger L --state S` | Freeze one strategy configuration, or one declared revision |
| `freeze --ledger L --forecast F` | Freeze a V001 scalar or a V002 typed forecast |
| `observe --ledger L --forecast-id ID --observed-at T --source-sha256 H (--realized X \| --realized-map F \| --missing REASON)` | Record the one outcome, or an explicit missing outcome |
| `plan --ledger L --strategy S` | Print the pre-declared monitoring design; reads no outcome |
| `paper --ledger L --strategy S --panel P --meta M --out D` | Value the frozen strategy on a forward price panel |
| `monitor --ledger L --strategy S --paper R` | Apply the declared looks to one recorded paper run |
| `score --ledger L [--fixture F] [--strategy S] [--out P]` | Proper scores and calibration, grouped by fixture, subject and horizon |
| `feedback --ledger L --strategy S [--paper R] [--memory M] [--out D]` | Classify the forward result, write Armoury memory and a Jev packet |
| `export --ledger L --strategy S --out P` | Write the versioned execution boundary document |
| `status --ledger L` | Counts, families, missing outcomes and pending forecasts |
| `demo --out D` | One deterministic synthetic end-to-end case |

`--strategy` accepts the strategy identifier or the `strategy_state_hash`.

## 2. Strategy state

`BATTLE_STRATEGY_STATE_V001` binds the configuration that a forward test evaluates:

| Field | Meaning |
|---|---|
| `strategy_id` | `BTS-...`, stable across declared revisions |
| `fixture` | `SYNTHETIC`, `RETROSPECTIVE` or `LIVE` |
| `hypothesis_id`, `experiment_id` | Links to the campaign that selected the configuration |
| `confirmation_result_sha256` | The confirmation result this configuration came from; required for `LIVE` |
| `frozen_at_utc`, `as_of` | Freeze clock and decision date; a `LIVE` freeze must be current and dated on `as_of` |
| `supersedes`, `revision_reason` | The prior state this one replaces, and why |
| `model` | Name, version, parameters, target, training window and the declared retrain policy |
| `features` | Name, definition, transform and lag for every input |
| `measurement` | Dataset hash and row count, frequency, entity key, target definition and units |
| `signal` | Construction, direction and standardisation |
| `portfolio` | Side, quantile, gross, weighting, volatility lookback and rebalance days |
| `costs` | Commission, slippage and annual short borrow, in basis points |
| `execution` | Decision time, trade time, price field, fill model, missing-price policy and optional ADV cap |
| `horizon` | Trading-day horizon |
| `uncertainty` | Declared method and level |
| `benchmark` | Name, construction and universe |
| `state` | Universe, frozen weights, frozen signal vector, optional ADV and `state_sha256` |
| `review` | Looks, alpha, metric, minimum and maximum observations, stopping rule, spending family and the frozen expectation |
| `notes`, `authorises` | Free text, and an empty authority list |

Rules:

- `strategy_state_hash` hashes the whole configuration except the freeze clock and notes. The same configuration always hashes the same; a real change always hashes differently.
- `state.state_sha256` hashes the weights and signal vector. A changed weight refuses the record.
- Equal-weight states must have equal magnitudes. The gross exposure must equal `portfolio.gross`, and a long-short state must have balanced legs. A weight that disagrees with its own rule is refused.
- A configuration with an existing `strategy_id` cannot be frozen again without `supersedes` and a reason. A revision must supersede the latest state.
- A retrain policy is declared, not executed. `SCHEDULE` sets a hard boundary: a paper run that crosses `as_of + cadence_days` is refused. A new frozen state is the only way past it.

## 3. Forecast representations

`BATTLE_FORECAST_V002` declares exactly one representation and its payload:

| Representation | Payload | The question it answers |
|---|---|---|
| `POINT` | `point` | One number for one subject |
| `QUANTILES` | `quantiles` | A predictive distribution by quantile |
| `NORMAL` | `normal: {mean, sd}` | A two-parameter predictive distribution |
| `DIRECTION` | `direction: {probability, threshold}` | The probability that the outcome exceeds a threshold |
| `RANKING` | `ranking: [{entity, score}]` | The cross-sectional order |
| `PORTFOLIO_RETURN` | `point`, optional distribution | The net portfolio return over the horizon |
| `STRATEGY_RETURN` | `point`, optional distribution | The cumulative net return of the frozen strategy |

A forecast belongs to one family. `family_size` is declared at the first freeze and must match for the rest of the family. A new member after the declared size is refused. All members must share one subject, subject kind, horizon and fixture. Every member is retained and scored, and a family reports its declared size, its members, its scored and missing counts and whether it is complete.

The cap stops growth inside a declared family. It does not stop many small families, so `status` lists every family and a report must show them. A family with one representation and one quantile grid also reports a best-minus-mean gap. A mixed family reports `comparable: false` and no gap, because an MAE and a CRPS are not comparable.

`PORTFOLIO_RETURN` and `STRATEGY_RETURN` must name a frozen `strategy_state_hash` that exists in the ledger.

## 4. Observations

- One observation per forecast. A second is refused.
- An observation is refused before `horizon_end` and accepted only after it.
- An observation with a future clock is refused, with a five-minute tolerance for clock skew. The caller supplies `observed_at_utc` and `source_sha256`; the ledger does not authenticate them.
- A `RANKING` forecast takes a `realized_map` of entity returns. Every other representation takes one scalar.
- A missing outcome is recorded with a reason, for example `DELISTED_NO_PRICE` or `SOURCE_UNAVAILABLE`. It stays counted as missing. It never becomes a zero, a fill or a silent drop.
- A forecast is never edited. A revision is a new forecast with a new identifier.

## 5. Scoring

`score` returns a `BATTLE_SCOREBOARD_V001`. Every loss is better when lower.

| Forecast | Score |
|---|---|
| `POINT`, `PORTFOLIO_RETURN`, `STRATEGY_RETURN` | Error, absolute error, squared error and sign hit |
| `QUANTILES` | Pinball loss, CRPS from the quantile sample estimator, interval coverage, PIT |
| `NORMAL` | CRPS in closed form, interval coverage, PIT |
| `DIRECTION` | Brier score and hit rate |
| `RANKING` | Spearman rank IC per cross-section, its mean and its descriptive t-statistic |

- `CRPS` is the continuous ranked probability score. The normal form is `sd * (z * (2 * Phi(z) - 1) + 2 * phi(z) - 1 / sqrt(pi))`. The quantile form is the standard sample estimator `mean|x_i - y| - 1/(2k^2) * sum_ij |x_i - x_j|`.
- `PIT` is the predictive CDF at the observation. A calibrated forecast gives uniform values. The report gives the Kolmogorov-Smirnov distance and its p-value, not a pass mark.
- Scores are grouped by `(fixture, subject, horizon, representation)`. `--strategy` scopes a board to one frozen strategy, and `export` refuses a board without that scope. A pooled score is reported only when there is one group. Two subjects, two fixtures or two strategies are never pooled into one calibration number.
- A family row reports `declared_size`, `members`, `scored`, `missing`, `complete` and `comparable`. `complete` is true only when every declared member is recorded, so a family cannot look finished while members are absent. `mean_loss` and `best_minus_mean` are null when the family is not comparable.
- A missing outcome is listed, never scored.

## 6. Sequential monitoring

The design is frozen with the strategy, before any outcome is seen:

- `looks` are information fractions of `max_observations`. Their last value must be `1.0`.
- `alpha` is one-sided. `spending` is the Lan-DeMets power family: `rho = 3` approximates O'Brien-Fleming, `rho = 1` approximates Pocock. The cumulative spend at the final look is exactly `alpha`.
- The critical values are computed from the joint normal law of the standardised statistics with `corr(Z_i, Z_j) = sqrt(t_i / t_j)`. The density recursion is deterministic. The tests check the family-wise error by simulation, and the boundary region was checked once against an independent multivariate-normal evaluation (recorded in `reports/battle_v002/VERIFICATION.md`).
- The test is one-sided against the frozen expectation: `Z_k = (mean(r_1..r_n) - mean_daily) / (sd_daily / sqrt(n_k))`. The mean and the standard deviation come from the frozen review rule, never from the observed series.
- `STOP_ACCRUAL` blocks a new forecast for that strategy. `REVIEW_ONLY` records an alert and blocks nothing.

A crossing is a review trigger. It is not proof that the economic mechanism failed. `monitor` writes one assessment per paper result and never edits the strategy.

## 7. Forward paper account

`paper` values one frozen strategy on a supplied forward price panel.

- The panel must start strictly after `as_of`. A panel that reaches the freeze date is refused. This is what keeps the paper account forward, not a second backtest.
- Positions are established at the first forward close at the frozen weights. Between rebalances the weights drift with returns. On a rebalance date they return to the frozen weights.
- Costs are the declared commission and slippage on one-way turnover, plus daily short borrow on the short exposure. The initial trade is charged in the first daily net return, so the equity curve starts at one and includes every charge.
- A held entity without a price refuses the run. There is no fill, interpolation or drop.
- An unadjusted price panel is refused: a split or distribution would appear as a return.
- A retrain boundary refuses the run.
- A declared ADV cap refuses a trade above the limit. The panel `adv` column and the declared `execution.paper_notional` are in the same currency unit, so the cap compares a trade notional with an ADV notional. `paper_notional` sizes the paper account for this check only; it is not capital. Without an ADV column the run refuses rather than assuming liquidity.
- The paper engine supports `decision_time: PREVIOUS_CLOSE` with `trade_time: NEXT_CLOSE`. A frozen strategy with another declared pair refuses the paper run with `PAPER_EXECUTION_UNSUPPORTED`. Such a configuration can still be described by the execution boundary.
- The benchmark is the declared equal-weight universe on the same prices. The result reports relative return, tracking error, information ratio, exposures, drawdown and per-entity contribution.
- The output is create-once. The same inputs give the same `result_sha256`. The ledger binds the result hash, the panel hash and the period.

The paper account is indicative. It does not model an order book, queue position, market impact, locate availability or fills. It does not certify that a strategy is executable.

## 8. Research memory

- `feedback` writes one Armoury entry with `stage: BATTLE` and `actor_class: SYSTEM_DERIVED`. The classification is one of `PROSPECTIVE_ALIGNED`, `PROSPECTIVE_MIXED`, `PROSPECTIVE_DISCREPANCY`, `PROSPECTIVE_DETERIORATION_SIGNAL`, `PROSPECTIVE_INCONCLUSIVE` or `PROSPECTIVE_OBSERVATIONS_WITHOUT_PAPER`.
- The lesson text is built from recorded numbers. It always says that a prospective discrepancy is not proof of mechanism failure.
- The Jev packet (`BATTLE_DISCREPANCY_V001`) lists historical expectations, prospective values, calibration by subject and horizon, and the gaps between them. It is data. No model or provider is called.
- The Scout lesson is one classified record with `generality: SINGLE_PROSPECTIVE_RUN`. One run is not a rule.

## 9. Execution boundary

`export` writes `BATTLE_EXECUTION_SPEC_V001`. See `battle_execution_boundary_v001.md` for the contract and the consumer rules. The document always carries `execution_permitted: false` and fixed `NOT_APPROVED` / `NOT_GRANTED` approval fields. No caller can set them.

## 10. Lab integration requirements

Battle does not modify the Lab. When the Lab owner integrates it, these fields must travel from the confirmed campaign to the strategy state:

- `hypothesis_id`, `experiment_id` and the confirmation `result_sha256`;
- the selected model name, version and parameters, and the training window;
- the dataset hash and row count, entity key, target definition and units;
- the feature definitions and their transforms;
- the portfolio rule, gross, quantile, weighting and rebalance days;
- the cost assumptions and the execution convention;
- the frozen weights or signal vector and the ADV data when a cap is declared;
- the benchmark and its universe;
- the review rules and the expectation from the confirmation run.

The Lab supplies the numbers. Battle does not fit a model, choose a strategy or derive the expectation from the outcome.

## 11. Demonstration

`python -m src.research.battle_v1 demo --out D` builds a deterministic synthetic case. A historically selected long-only strategy is frozen, six forecasts in four families are recorded, a 60-date forward panel is valued, five scalar outcomes and one cross-sectional outcome are observed, and the strategy is scored, monitored, fed to memory and exported.

In the recorded run the strategy loses 16.9% net while its equal-weight benchmark is flat. The monitoring design crosses at the second look and records `STOP_ACCRUAL`. The feedback class is `PROSPECTIVE_DETERIORATION_SIGNAL`. The failure is retained in every output.

## 12. Limits

- A forward observation is one sample. It does not identify a mechanism, a regime or a cause.
- The ledger proves what was written and what the writer says about time. It is not an external timestamp authority.
- The monitoring test assumes independent increments and a pre-declared variance. Autocorrelation, heteroskedasticity or a wrong variance make the nominal alpha inaccurate.
- The paper account is close-to-close with constant costs. Capacity, borrow, taxes, corporate actions and real fills are not certified. The liquidity check depends on the declared paper size.
- Synthetic and retrospective results stay labelled. Renaming them does not make them live evidence.
- No capital, order, broker session or provider call is made. `authorises` is always empty.

## Tests

`python -m unittest tests.test_battle_v1 tests.test_battle_v2 -v` covers the V001 replay, the strategy contract, family accounting, missing outcomes, proper scores against the normal closed form, PIT calibration, rank IC, the group-sequential boundary by simulation, the paper account, monitoring, memory feedback, the execution boundary and the demonstration.

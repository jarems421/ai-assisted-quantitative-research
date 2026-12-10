# Battle V002: frozen strategy state and prospective evidence

**2026-12-10. IMPLEMENTED OFFLINE; NO TRADING, MARKET FEED OR PROVIDER CALL.**

The completion pass and the Lab bridge are recorded in `reports/battle_v002/COMPLETION_V001.md` and `battle_lab_integration_v001.md`.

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
| `confirmation_result_sha256` | Canonical hash of the confirmation record this configuration came from, including its procedure, model, tuning, ranges and stage result hashes; required for `LIVE` |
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
- A `LIVE` state must be frozen on its decision date, within two days of the clock. A `SYNTHETIC` or `RETROSPECTIVE` state is a reconstruction and may be frozen later; the export reports the lag. The label, not the clock, keeps it out of live evidence.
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

A forecast belongs to one family. `family_size` is declared at the first freeze and must match for the rest of the family. A new member after the declared size is refused. All members must share one subject, subject kind, horizon and fixture. Two `QUANTILES` members must also share one probability grid, because CRPS values on different grids are not comparable while the family would still report one gap. Every member is retained and scored, and a family reports its declared size, its members, its scored and missing counts and whether it is complete. `complete` is true only when every declared member has a recorded outcome, so a frozen but unobserved member keeps the family incomplete.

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
| `QUANTILES` | Pinball loss, CRPS from the declared quantile grid, interval coverage, PIT |
| `NORMAL` | CRPS in closed form, interval coverage, PIT |
| `DIRECTION` | Brier score and hit rate |
| `RANKING` | Spearman rank IC per cross-section, its mean and its descriptive t-statistic |

- `CRPS` is the continuous ranked probability score. The normal form is `sd * (z * (2 * Phi(z) - 1) + 2 * phi(z) - 1 / sqrt(pi))`.
- The quantile form is computed from the identity `CRPS = 2 * integral_0^1 rho_tau(y - Q(tau)) dtau`. The declared quantile values define `Q` at their levels, so `Q` is linear between them and flat outside them. On each segment the integrand is piecewise quadratic and the integral is evaluated exactly. The earlier equal-weighted sample estimator `mean|x_i - y| - 1/(2k^2) * sum_ij |x_i - x_j|` treated the quantile values as a sample of the predictive distribution; they are not one, because a quantile at level `tau` stands for the probability interval around `tau`. On a normal grid of 199 levels the sample estimator was off by about 1.6e-3 at the median and the integral by about 5.7e-6. The difference is largest on unequal grids.
- `PIT` is the predictive CDF at the observation. A calibrated forecast gives uniform values. The report gives the Kolmogorov-Smirnov distance and its p-value, not a pass mark.
- Scores are grouped by `(fixture, subject, horizon, representation, quantile grid)`. `--strategy` scopes a board to one frozen strategy, and `export` refuses a board without that scope. A pooled score is reported only when there is one group. Two subjects, two fixtures, two strategies or two quantile grids are never pooled into one calibration number. Each quantile group reports its `quantile_grid_sha256`.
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

The assessment carries the strategy state hash and the paper result's state hash, and refuses a paper result from another state. It also reports dependence diagnostics of the realised series: lag-1 autocorrelation, a Ljung-Box p-value, the realised standard deviation against the declared one, and the explicit statement that the nominal alpha is valid only under independent daily increments and the declared variance. The diagnostics are descriptive. They do not adjust the boundary, and a boundary that crosses on a dependent series is not a calibrated test result.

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
- The result binds `strategy_state_hash`, the panel hash and the period. A caller can supply the ledger record's hash as `expected_state_hash`; a strategy whose recomputed hash differs is refused, so a result cannot be filed under another frozen state. The output is create-once. The same inputs give the same `result_sha256`.

The paper account is indicative. It does not model an order book, queue position, market impact, locate availability or fills. It does not certify that a strategy is executable.

## 8. Research memory

- `feedback` writes one Armoury entry with `stage: BATTLE` and `actor_class: SYSTEM_DERIVED`. The classification is one of `PROSPECTIVE_ALIGNED`, `PROSPECTIVE_MIXED`, `PROSPECTIVE_DISCREPANCY`, `PROSPECTIVE_DETERIORATION_SIGNAL`, `PROSPECTIVE_INCONCLUSIVE` or `PROSPECTIVE_OBSERVATIONS_WITHOUT_PAPER`.
- The lesson text is built from recorded numbers. It always says that a prospective discrepancy is not proof of mechanism failure.
- The packet reports coverage beside every count: scored forecasts, missing outcomes, pending forecasts, declared family members and whether every family is complete. A positive paper result cannot be classified `PROSPECTIVE_ALIGNED` while a declared member is pending.
- `jev_record` is the same evidence in the record shape `intelligence_v1.jev.diagnose` reads. The intelligence taxonomy has a `BATTLE` row, so a prospective classification is mapped without a Battle-specific branch. A deterioration signal maps to `INSUFFICIENT_STATISTICAL_EVIDENCE`, never to `MECHANISM_FALSIFIED`.
- The Jev packet (`BATTLE_DISCREPANCY_V001`) lists historical expectations, prospective values, calibration by subject and horizon, the gaps between them, the declared and realised uncertainty, the deterioration decision, its dependence diagnostics and the follow-up requirements. It is data. No model or provider is called.
- The Scout lesson is one classified record with `generality: SINGLE_PROSPECTIVE_RUN`. One run is not a rule.

## 9. Execution boundary

`export` writes `BATTLE_EXECUTION_SPEC_V001`. See `battle_execution_boundary_v001.md` for the contract and the consumer rules. The document always carries `execution_permitted: false` and fixed `NOT_APPROVED` / `NOT_GRANTED` approval fields. No caller can set them.

The export re-derives the scoreboard from the ledger and refuses a supplied board with different bytes, so the evidence block cannot add a scored outcome, hide a missing one or move a forecast between groups. It records the scored, missing and pending forecasts by identifier, the family counts, the paper runs, the monitoring decisions, the freeze lag and the evidential status. A pending forecast is listed as an unobserved commitment and is never scored or assumed.

## 10. Lab integration

The bridge is implemented in `src/research/lab_v1/battle_bridge.py` and the lifecycle in `src/research/lab_v1/battle_lifecycle.py`. The exact contract, commands and field mapping are in `battle_lab_integration_v001.md`. In short:

- `python -m src.research.lab_v1 battle-strategy` reads one completed campaign, checks the confirmation, the stage results and the handoff hash, and writes `BATTLE_STRATEGY_STATE_V001` plus a bindings record.
- `battle-strategy-verify` re-derives the state from the same artifacts and compares every byte.
- `battle-lifecycle` freezes the state, declares a forecast family, values the forward panel, observes, scores, monitors, writes memory and exports.
- `battle-demo` runs one synthetic campaign and the whole forward chain.

The state carries the campaign and configuration identifiers, the confirmation record hash, the selected model and its frozen parameters, the training window, the feature definitions, the dataset hash and row count, the entity key, the target definition and units, the portfolio and cost rules, the execution convention, the frozen weights and signal vector, the benchmark and the review rule. The Lab supplies every number. Battle does not fit a model, choose a strategy or derive the expectation from a forward outcome. The expectation is the confirmation run's own mean and sample standard deviation of net daily returns, declared as `HISTORICAL_CONFIRMATION`.

## 11. Demonstration

`python -m src.research.battle_v1 demo --out D` builds a deterministic synthetic case. A historically selected long-only strategy is frozen, eight forecasts in six families are recorded, a 60-date forward panel is valued, five scalar outcomes and one cross-sectional outcome are observed, one outcome is recorded as missing and one forecast stays pending, and the strategy is scored, monitored, fed to memory and exported. The export lists the missing and pending forecasts.

`python -m src.research.lab_v1 battle-demo --out D` runs one synthetic Lab campaign to a confirmation, builds the strategy state from that confirmation, and runs the whole forward chain. The confirmation is `CONFIRMED`, the forward paper account loses 12.0% while its equal-weight benchmark is flat, the monitoring design crosses at the fifth daily observation and records `STOP_ACCRUAL`, and the feedback class is `PROSPECTIVE_DETERIORATION_SIGNAL`. The paper, export, feedback and lifecycle summary carry `SYNTHETIC_ONLY`; the strategy state carries `fixture: SYNTHETIC`.

In the recorded run the strategy loses 16.9% net while its equal-weight benchmark is flat. The monitoring design crosses at the second look and records `STOP_ACCRUAL`. The feedback class is `PROSPECTIVE_DETERIORATION_SIGNAL`. The failure is retained in every output.

## 12. Limits

- A forward observation is one sample. It does not identify a mechanism, a regime or a cause.
- The ledger proves what was written and what the writer says about time. It is not an external timestamp authority.
- The monitoring test assumes independent increments and a pre-declared variance. Autocorrelation, heteroskedasticity or a wrong variance make the nominal alpha inaccurate. The assessment reports the realised autocorrelation, a Ljung-Box p-value and the realised-to-declared standard-deviation ratio, but it does not adjust the boundary. In a simulation of 20,000 AR(1) paths with first-order autocorrelation 0.6, the declared 5% boundary crosses at 23.2%, not 5%. The alpha is therefore never described as exact outside the tested assumptions.
- The strategy-state freeze clock of a non-`LIVE` state may lag its decision date. It is a reconstruction, and the export reports the lag in days.
- The paper account is close-to-close with constant costs. Capacity, borrow, taxes, corporate actions and real fills are not certified. The liquidity check depends on the declared paper size.
- Synthetic and retrospective results stay labelled. Renaming them does not make them live evidence.
- No capital, order, broker session or provider call is made. `authorises` is always empty.

## Tests

`python -m unittest tests.test_battle_v1 tests.test_battle_v2 tests.test_battle_lab_bridge -v` covers the V001 replay, the strategy contract and its freeze clock, family accounting and the one-grid rule, missing and pending outcomes, quantile CRPS against the normal closed form, PIT calibration, rank IC, the group-sequential boundary by simulation and its loss of calibration under autocorrelation, the state-bound paper account, monitoring, memory feedback, the Jev record, the re-derived execution boundary, the demonstration, and the confirmed-strategy bridge with its lifecycle.

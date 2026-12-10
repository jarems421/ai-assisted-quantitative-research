# Battle: reconciled research and implementation backlog

**2026-12-10. Baseline `accc25d` plus `development/forward-validation`. Status of every Battle item in the research review, plus what this change found.**

## 1. Reconciliation of the original review

The review at `reports/research_review_2026-12-09/04_portfolio_orchestration.md` described Battle as a clean ledger with a weak forecast object. The disposition register (`D-33`) rated it `EXTEND`. That assessment was correct for the code at `9dc234a`. Four specific defects were named. Each is now closed or counted.

| Original finding | Current status | Evidence |
|---|---|---|
| The forecast is one scalar with no distribution or interval | **CLOSED** | `BATTLE_FORECAST_V002`: point, quantiles, normal, direction, ranking, portfolio return and strategy return |
| `status` pools different subjects, horizons and scales into one calibration number | **CLOSED** | `score` groups by `(subject, horizon, representation)`; `pooled` is `null` when more than one group exists |
| There is no link to the Temper candidate's portfolio | **CLOSED** | `BATTLE_STRATEGY_STATE_V001` binds model, features, measurement, signal, portfolio, costs, execution, horizon, benchmark and weights; `strategy_state_hash` links every strategy forecast |
| Multiple forecasts for one subject can coexist and are not counted as trials | **CLOSED** | A family declares `family_size` at its first freeze; excess members are refused, and every member is scored and reported with the best-minus-mean gap |
| A forecast can be edited before it is written; only the written bytes are proven | **UNCHANGED, LABELLED** | The freeze clock and the source hash are caller claims. The document says so. A `LIVE` freeze must be current and dated on `as_of` |

## 2. Defects found in this change

These were not in the review. They are recorded because the forward layer depended on them.

| Finding | Why it matters | Status |
|---|---|---|
| A missing outcome could not be recorded at all | A delisted entity or an unavailable source had no representation, so a researcher could leave it pending forever or drop it silently | **FIXED**: `MISSING` with a reason, counted in `status` and listed in `score` |
| `observe` accepted an `observed_at_utc` in the future | A writer could claim an outcome before it existed | **FIXED**: a future clock refuses the record |
| A V001 forecast could have `horizon_end == as_of` | A zero-length horizon is not a forward observation | **FIXED** for V002: `as_of < horizon_end` |
| The V001 status could mix a direction probability with a return | Pooled error metrics over different units are meaningless | **FIXED**: `status` keeps its legacy summary, labelled descriptive; `score` is the real view |
| No paper account existed for a frozen strategy | Temper is a historical backtest; it cannot value a forward window | **FIXED**: forward-only paper account with drift, rebalance, costs, borrow, benchmark, attribution |
| No pre-declared stopping rule existed | Monitoring after a bad month is optional stopping | **FIXED**: looks, alpha, spending, expectation and stop rule are frozen with the strategy |
| No research-memory path existed for a forward result | A forward failure would live only in a file | **FIXED**: Armoury `BATTLE` stage, Jev packet and Scout lesson |
| No boundary to a future execution system existed | The owner plans a separate execution system | **FIXED**: `BATTLE_EXECUTION_SPEC_V001`, fixed approval fields, `execution_permitted: false` |
| `feedback` and `export` used one fixture-wide scoreboard | One strategy could carry another strategy's forecasts into its classification and its exported document | **FIXED**: boards are scoped by `strategy_state_hash`; the export refuses an unscoped board |
| A synthetic and a live forecast of one subject could pool | Pooled calibration across fixture classes would describe no single population | **FIXED**: the fixture is part of the group key |
| The ADV cap compared a weight with a raw panel number | The same trade passed or failed with the ADV units | **FIXED**: the trade notional uses the declared `execution.paper_notional` and the ADV is in the same currency |
| Panel dates were compared as strings | A non-ISO date could sort wrongly and break the forward-only rule | **FIXED**: every panel date must be a canonical ISO date |
| A family could mix subjects, horizons or representations | A best-minus-mean gap could compare an MAE with a CRPS | **FIXED**: a family shares subject, subject kind, horizon and fixture; a mixed family reports no gap |

## 3. Review recommendations

| Recommendation | Status | Where |
|---|---|---|
| `REC-PORT-8`: Battle freezes strategy state, not one number | **DONE** | `strategy` contract, `strategy_state_hash`, frozen weights and signal vector |
| `REC-PORT-8`: a distribution or quantiles | **DONE** | `QUANTILES` and `NORMAL` representations |
| `REC-PORT-8`: score per subject and horizon | **DONE** | `forecast.scoreboard` |
| `REC-PORT-8`: pre-register the forecast set | **DONE** | declared family size and kind; one subject, horizon and fixture per family; completeness and a gap only for a comparable family |
| `REC-PORT-8`: a kill rule | **DONE** | declared looks, alpha, spending, `STOP_ACCRUAL` or `REVIEW_ONLY` |
| `R-18` forward plan for a confirmed candidate | **PARTIAL** | The object, the observation rule, the paper account and the boundary exist and are tested. No real confirmed candidate has used them |
| `D-33` keep the hash chain and horizon refusal | **DONE** | The V001 envelope is unchanged; V001 ledgers replay byte for byte |

## 4. Open items and blockers

| Item | Owner | Why it is open | Next step |
|---|---|---|---|
| B-19 Real forward price panel | Owner | No licensed or public panel is registered for forward use | Register one dataset manifest and its licence; the paper panel contract already accepts it |
| B-20 Paper fill model | Execution system | Battle must not model a broker order book | Defer to the separate execution system; export the specification only |
| B-21 Regime attribution | Research owner | One forward run cannot identify a regime | Needs several frozen strategies and a declared regime definition |
| B-22 Effective trial count for correlated forecasts | Research owner | `family_size` counts members but assumes independence | Needs a declared correlation model; do not understate trials before it exists |
| B-23 Jev provider call | Owner | A live Jev request needs its own exact-payload approval | Unchanged. The discrepancy packet is offline data |
| B-24 Lab wiring | Lab owner | Battle must not modify the Lab's active files | The required fields are listed in `docs/battle_v002.md` §10 |
| B-25 Real confirmation source | Owner | The strategy needs a confirmation result hash from a real campaign | Run one confirmed campaign, then freeze the strategy |

## 5. Deliberately out of scope

- Portfolio optimisation, factor risk models and capacity models.
- CPCV path returns and path-based PBO.
- Intraday execution, market impact and queue models.
- A second experiment tracker, data-versioning tool or workflow server.
- Any provider call, credential, capital allocation or order.

## 6. What the forward layer now establishes, and what it does not

**Establishes:** a frozen configuration can be described exactly; a forecast family is counted; an outcome is accepted once and only after its horizon; a missing outcome stays visible; scores are proper and grouped; a monitoring design is fixed before the outcome; a paper account values the frozen strategy forward without becoming a backtest; a forward failure reaches research memory; an export cannot claim approval.

**Does not establish:** that any strategy works, that a forward run generalises, that a paper result is executable, or that a monitoring alert identifies a mechanism.

## 7. Completion pass (2026-12-10, branch `completion/battle-integration`)

The review's remaining findings are closed or counted. The record is `COMPLETION_V001.md`; the reassessment is `READINESS_V002.md`.

| Item | Disposition | Where |
|---|---|---|
| Quantile CRPS equal weighting | **CLOSED**: exact integration of the declared grid | `forecast.crps_quantiles` |
| Family grouping and quantile-level identity | **CLOSED**: one grid per quantile family; the grid is a score-group key | `contract.forecast_family_key`, `forecast._group_key` |
| Paper state binding | **CLOSED**: the result binds and checks the state hash | `paper.run` |
| Monitoring and score-board binding | **CLOSED**: plan and assessment carry the hash; a paper result and a board are checked; the export re-derives the board | `monitoring`, `export` |
| Pending forecast export | **CLOSED**: scored, missing and pending identifiers are listed | `export.build` |
| Cross-strategy contamination | **CLOSED** on the paper, monitor, feedback and export paths | `PAPER_RESULT_OTHER_STRATEGY`, `MONITORING_STRATEGY_MISMATCH`, `SCOREBOARD_NOT_REDERIVED` |
| Synthetic versus prospective separation | **CLOSED**: a strategy forecast shares the state's fixture; every output names the evidential status; the freeze lag is reported | `ledger._check_family`, `export` |
| B-24 Lab wiring | **CLOSED**: a confirmed configuration becomes a strategy state through a verified bridge; the lifecycle runs end to end on a synthetic campaign | `lab_v1/battle_bridge.py`, `lab_v1/battle_lifecycle.py` |

Still open, and not closable by code alone: B-19 (licensed forward panel), B-21 (regime attribution), B-22 (effective trial count under correlation), B-23 (live Jev approval), B-25 (real confirmed campaign). B-20 stays with the separate execution system.

The monitoring boundary is not corrected under dependence. It is measured: at phi 0.6 the declared 5% boundary crosses at 23.2% in simulation, and every assessment reports the realised autocorrelation, a Ljung-Box p-value and the realised-to-declared standard-deviation ratio. The alpha is never described as exact outside independent increments and the declared variance.

# Battle V002 completion: findings closed and confirmed-strategy integration

**2026-12-10. Branch `completion/battle-integration`, baseline `b993142` (`development/operational-v1`). Synthetic and retrospective fixtures only. No market feed, capital, order, provider call or live evidence.**

This record closes the known Battle findings in the Opus handover, reconciles the remaining backlog against the code, and records the new Lab-to-Battle interface and its synthetic lifecycle.

## 1. The known findings

| Finding | Was | Now | Evidence |
|---|---|---|---|
| Quantile CRPS weighting | The sample formula `mean abs - sum abs / 2k^2` treated quantile values as an equally weighted sample | **FIXED**: exact integration of `2 * integral rho_tau(y - Q(tau)) dtau` over the declared grid, with `Q` linear between levels and flat outside | Normal grid of 199 levels at the median: error 5.7e-6 against 1.6e-3. A three-level grid at y=1.5 gives 0.3541667 by hand and by independent quadrature. A constant grid is exact. Unequal grids carry their own probability mass |
| Forecast family grouping and quantile-level identity | A family could hold two quantile grids; the scoreboard grouped by representation only | **FIXED**: a second `QUANTILES` member of a family with a different grid is refused; the group key includes the grid, and each group reports `quantile_grid_sha256` | `FamilyTests.test_family_quantile_grid_must_match`, `ScoringTests.test_quantile_grids_are_separate_score_groups` |
| Paper portfolio state binding | The result carried `strategy_state_hash: null` | **FIXED**: the result binds the recomputed state hash; `expected_state_hash` refuses a different state | `BoundPaperTests.test_paper_result_binds_the_strategy_state` |
| Monitoring state binding | The plan and assessment carried a null state hash; any recorded paper result could be monitored for any strategy | **FIXED**: both carry the state hash; `assess` refuses a paper result from another state; the CLI and `feedback` refuse a paper record from another strategy | `MonitoringTests.test_monitoring_refuses_another_strategys_paper`, `PAPER_RESULT_OTHER_STRATEGY` |
| Score-board state binding | A caller could pass any board to `export` | **FIXED**: `export` re-derives the board from the ledger and refuses different bytes; the scope fixture must equal the strategy fixture | `SCOREBOARD_NOT_REDERIVED`, `SCOREBOARD_FIXTURE` |
| Pending forecast export | Pending forecasts were invisible in the boundary document | **FIXED**: the evidence lists scored, missing and pending identifiers, family counts and the freeze lag | `test_export_lists_pending_and_missing_forecasts` |
| Cross-strategy contamination | Fixed for boards before this change; the paper and monitoring paths still accepted another strategy's record | **FIXED** on those paths as well | `PAPER_RESULT_OTHER_STRATEGY`, `MONITORING_STRATEGY_MISMATCH` |
| Synthetic versus prospective evidence separation | Fixture was in the group key and the panel had to match the state | **STRENGTHENED**: a strategy forecast must share the state's fixture; the export and every feedback document name the evidential status; a non-`LIVE` state may be frozen after its decision date, and the export reports the lag | `FORECAST_STRATEGY_FIXTURE_MISMATCH`, `freeze_lag_days` |

Two further defects were found while closing these:

| Finding | Why it mattered | Fix |
|---|---|---|
| `feedback` used the forecast count against `review.min_observations`, which sizes the daily monitoring sample | A 30-day forward account with two scored forecasts was called inconclusive while its monitoring test had run | The declared sample is the paper series; the scored-forecast count is reported beside it |
| A family reported `complete: true` with a frozen but unobserved member | A reader could think a family was finished while a declared commitment was pending | Completeness counts recorded outcomes; the export lists pending members separately, so the three states are visible together |

## 2. What the change adds

- `src/research/battle_v1/forecast.py`: exact quantile CRPS; the grid in the group key; the grid label on each quantile group.
- `src/research/battle_v1/contract.py`: the non-`LIVE` freeze-clock rule; `forecast_family_key`.
- `src/research/battle_v1/ledger.py`: one grid per quantile family; a strategy forecast must match the state's fixture.
- `src/research/battle_v1/paper.py`: state-hash binding and the expected-hash refusal.
- `src/research/battle_v1/monitoring.py`: state and paper bindings; dependence diagnostics.
- `src/research/battle_v1/export.py`: re-derivation, pending and missing identifiers, families, freeze lag.
- `src/research/battle_v1/feedback.py`: coverage, pending, uncertainty, follow-up requirements and the Jev record adapter.
- `src/research/battle_v1/__main__.py`: bound paper and monitor paths; a pending and a missing forecast in the demo.
- `src/research/intelligence_v1/taxonomy.py`: `INTELLIGENCE_FAILURE_TAXONOMY_V002`, an additive `BATTLE` row. A prospective deterioration maps to `INSUFFICIENT_STATISTICAL_EVIDENCE`, never to a mechanism falsification.
- `src/research/lab_v1/battle_bridge.py`: the confirmed-campaign-to-state interface and its verification.
- `src/research/lab_v1/battle_lifecycle.py`: the full prospective chain and the synthetic forward panel generator.
- `src/research/lab_v1/__main__.py`: `battle-strategy`, `battle-strategy-verify`, `battle-lifecycle`, `battle-demo`.
- `docs/battle_v002.md`, `docs/battle_lab_integration_v001.md`, this record and `READINESS_V002.md`.

## 3. Mathematical checks

| Check | Implementation | Reference | Result |
|---|---|---|---|
| CRPS of a standard normal at 0 | 0.2336949773 | Closed form | < 1e-12 |
| CRPS from 199 normal quantiles at the median | 0.2337006898 | Closed form 0.2336949773 | 5.7e-6 |
| Same grid, previous sample formula | 0.2320620019 | Closed form | 1.6e-3 |
| CRPS from 199 normal quantiles at y = 2.5 | 1.93957990 | Closed form 1.93981869 | 2.4e-4 (sample formula: 7.0e-3) |
| CRPS of the grid 0/1/2 at levels 0.25/0.5/0.75, y = 1.5 | 0.3541666667 | Hand integral and independent quadrature | < 1e-9 |
| Constant quantile grid | `abs(y - c)` | Degenerate distribution | Exact |
| Group-sequential boundaries, `rho = 3`, four equal looks | `[3.1629, 2.5229, 2.0812, 1.7068]` | Independent multivariate normal evaluation 0.94994 for 0.95 | 5e-5 |
| Family-wise error under independent increments | 0.0508 in one 20,000-path simulation (seed 7) | Nominal 0.05 | Within simulation error |
| Family-wise error under AR(1), phi = 0.6, 20,000 paths | **0.232** | Nominal 0.05 | The declared alpha is not the error rate under dependence |
| PIT of a calibrated normal forecast | uniform by KS | Definition | Reported, not thresholded |

The dependence result is the important one. The assessment now reports lag-1 autocorrelation, a Ljung-Box p-value and the realised-to-declared standard-deviation ratio beside every decision. The boundary is not adjusted, because no dependence model is declared. A crossing on a dependent series is a review trigger, not a calibrated test.

## 4. Integrity checks

| Fixture | Result |
|---|---|
| Two quantile members of one family on different grids | Refused: `FAMILY_QUANTILE_GRID_MISMATCH` |
| Two quantile forecasts on different grids in one ledger | Separate score groups, no pooled score |
| A paper result filed under another state | Refused: `PAPER_STRATEGY_STATE_MISMATCH` |
| A paper record from another strategy, via CLI or feedback | Refused: `PAPER_RESULT_OTHER_STRATEGY` |
| A paper result from another state, monitored | Refused: `MONITORING_STRATEGY_MISMATCH` |
| A seeded or edited scoreboard in an export | Refused: `SCOREBOARD_NOT_REDERIVED` |
| A board scoped to another fixture | Refused: `SCOREBOARD_FIXTURE` |
| A live strategy forecast in a synthetic fixture | Refused: `FORECAST_STRATEGY_FIXTURE_MISMATCH` |
| A `LIVE` state frozen after its decision date | Refused: `FROZEN_AFTER_AS_OF` |
| A `RETROSPECTIVE` state frozen after its decision date | Accepted, with `freeze_lag_days` in the export |
| A family with a frozen but unobserved member | `complete: false`; the member appears in `pending_forecasts` |
| An unconfirmed campaign | Refused: `CONFIRMATION_NOT_CONFIRMED` |
| An ineligible candidate | Refused: `CONFIRMATION_CANDIDATE_NOT_ELIGIBLE` |
| A changed handoff | Refused: `CONFIRMATION_HANDOFF_MISMATCH` |
| A changed state document that still carries its bindings | Refused: `STRATEGY_BYTES_NOT_REDERIVED` |
| A second freeze of one state | Refused: `STRATEGY_STATE_EXISTS` |
| A revision without `supersedes` | Refused: `CONFIGURATION_REVISION_REQUIRES_SUPERSEDES` |
| A second lifecycle run into one directory | Refused: `LIFECYCLE_OUTPUT_EXISTS` |
| A forward panel that reaches the decision date | Refused: `LIFECYCLE_PANEL_NOT_FORWARD` |

## 5. The confirmed-strategy interface

`battle_bridge.build` reads one completed campaign and writes one `BATTLE_STRATEGY_STATE_V001`. The full field map is in `docs/battle_lab_integration_v001.md`. The properties that matter here:

- The state's `as_of` is the last holding date of the confirmation run; the weights are that holding; the signal vector is the handoff signal at that date for every entity the confirmation could hold.
- The expectation is the confirmation run's own mean and sample standard deviation of net daily returns, declared as `HISTORICAL_CONFIRMATION`. No forward price is read.
- `confirmation_result_sha256` is the canonical hash of the whole confirmation record, so it binds the procedure, the fitted model, the tuning, both ranges and both stage result hashes. A re-run of the campaign produces a new confirmation clock and therefore a new state; the bindings record explains it.
- `battle-strategy-verify` re-derives the state from the same artifacts and compares the state hash and every byte. Editing the state document breaks verification.
- A revision is a new state with `supersedes` and a reason; the state files for a revision are written to a fresh directory.

## 6. The synthetic lifecycle

`python -m src.research.lab_v1 battle-demo --out D` runs one 3-experiment synthetic campaign to `CONFIRMED`, builds the state, and runs the forward chain on a synthetic continuation of the confirmation panel.

| Quantity | Recorded value |
|---|---|
| Campaign confirmation | `CONFIRMED` for `EXP-A/temper@1.0` |
| Strategy | `BTS-LAB-DEMO-001-EXP-A`, 40-name universe, 16 frozen weights, gross 1.0 |
| Model | RIDGE, alpha 0.001, retuned per confirmation fold |
| Expectation | mean 0.005166/day, sd 0.005947/day from 47 confirmation days |
| Forward paper net return | −0.11992 |
| Forward benchmark return | +0.00191 |
| Realised 1-day strategy return | −0.002713 |
| Monitoring | `STOP_ACCRUAL` at the fifth daily observation |
| Realised versus declared daily sd | 0.000782 versus 0.005947 |
| Feedback class | `PROSPECTIVE_DETERIORATION_SIGNAL` |
| `execution_permitted` | `false` |
| Evidential status | `SYNTHETIC_ONLY` |

The two declared forecast representations are scored and retained: the quantile grid has CRPS 0.0049866, the point has absolute error 0.007879. Neither is presented as a market result.

## 7. Commands and results

| Command | Result |
|---|---|
| `python -m unittest tests.test_battle_v1 tests.test_battle_v2 tests.test_battle_lab_bridge tests.test_armoury_v1` | 66 tests, OK |
| `python -m unittest tests.test_intelligence_v1` | 59 tests, OK |
| `python -m unittest tests.test_lab_v1 tests.test_loop_v1 tests.test_pipeline_v1 tests.test_search_v1` | 76 tests, OK |
| `python -m src.research.offline_checks --inventory` | 127 modules, OK |
| `python -m src.research.battle_v1 demo --out <temp>` | `DEMO_COMPLETE`, 8 forecasts, 1 missing, 1 pending |
| `python -m src.research.lab_v1 battle-demo --out <temp>` | `DEMO_COMPLETE`, full chain |
| `python -m src.research.docs_index build` and `check` | recorded in the final message |

The full repository acceptance suite was not run here. That is the integration agent's step, as instructed.

## 8. Remaining backlog

| Item | Status after this change |
|---|---|
| B-19 Real forward price panel | **OPEN, EXTERNAL**. The panel contract and the lifecycle accept a licensed panel; none is registered |
| B-20 Paper fill model | **DEFERRED** to the separate execution system |
| B-21 Regime attribution | **OPEN**. One forward run cannot identify a regime |
| B-22 Effective trial count for correlated forecasts | **OPEN**. `family_size` counts declared members, not an effective independent count |
| B-23 Jev provider call | **OPEN, EXTERNAL**. The packet and the record are offline data; no provider is called |
| B-24 Lab wiring | **CLOSED**. `battle_bridge`, `battle_lifecycle` and the four commands are implemented and tested |
| B-25 Real confirmation source | **OPEN, EXTERNAL**. No real confirmed campaign exists |
| R-18 | **PARTIAL → still PARTIAL**: the confirmed strategy is now frozen and scored, on synthetic and retrospective fixtures only |
| Monitoring under dependence | **DOCUMENTED AND MEASURED**, not corrected. The inflation is reported, never hidden |

## 9. What is not claimed

- No real prospective evidence. Every forward number here is synthetic.
- No profitability, edge, forecast or calibrated probability for any market.
- No calibrated sequential error rate outside independent increments and the declared variance.
- No execution authority. Every export carries `execution_permitted: false` and `authorises: []`.
- No approval. The approval fields are fixed constants and no named human has reviewed anything.

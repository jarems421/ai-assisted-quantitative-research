# Scientific assessment

**This document states what the evidence supports, what it does not, and which scientific claims the system may make after the implementation.**

## 1. The standard

A scientific claim is not a label. It is a statement with:

1. a defined population and measurement;
2. a declared estimand;
3. a stated uncertainty;
4. a selection accounting that covers every trial that could have produced the result;
5. an independent test on data that did not inform the selection;
6. a prospective test that has not yet been read.

Research OS currently has the first three in places, the fourth incorrectly at two boundaries, the fifth incompletely, and the sixth not at all.

## 2. Association (Crucible)

- The estimators are standard, but the dependence treatment is not calibrated. The shipped HAC rejects 16.1% at 24 periods at the test's lag 8 (20.1% at a longer lag) and 9.6% at 250. EWC holds 5–7% for φ≤0.6 but fails at φ≥0.8.
- `PANEL` is pooled OLS with a panel label. A correlated entity effect moves β from 0.5 to 1.295; a within estimator gives 0.522.
- Cluster covariance uses `n-k` df and admits two clusters. With G=5 the code gives p=0.013 where t(4) gives 0.067.
- The correct output is an association, with a cluster-robust or EWC interval, an MDE and an explicit "no association detected" when the estimate is below the MDE.
- The correct wording is "X is associated with Y in this sample", never "X drives Y" or "X causes Y".

**After WP-13:** EWC default, T≥36, ν≥overlap, persistence <0.8, MDE, cluster G−1, within estimator. The result is `SUPPORTED_ASSOCIATION`, `NO_ASSOCIATION_DETECTED`, `UNDERPOWERED` or `UNRESOLVED`.

## 3. Prediction (Whetstone)

- The fold contract and train-only fitting are sound. The point-in-time mode is not: `ENFORCED` collapsed a two-fold daily panel to one date per fold; the purge used calendar days and ignored `target_realised_at`; the horizon was optional; a negative `minimum_skill` still returned `INCREMENTAL_SKILL_SUPPORTED`.
- The model registry is broad but not justified at the feature scale. The train mean and a simple linear model are the baselines that matter. A complex model must beat them on the declared metric, out of sample, across folds.
- The horizon must equal the holding period. A 21-day model scored on a 1-day rebalance is not the same prediction problem.

**After WP-14:** `ROW_CLOSE`, realised-target purge, required horizon, 36+ test dates, positive skill, baseline suite. The result is predictive association, not a portfolio.

## 4. Portfolio (Temper)

- The arithmetic is sound: an independent reference matches to 4e-13 for fixed weights and about 5e-6 per day for drift.
- The engine cannot express a delisting or a total return. A held delisting aborts the run or is dropped. `delisting_return` is never consumed.
- The execution lag is implicit. A same-close bounce signal gives Sharpe 10.8; a one-day lag gives −2.4.
- The cost model is constant, undeclared in units and uses 0.5 + 0.5 bp in campaign templates. Cost-stress runs are exactly derivable and do not gate.
- The benchmark is long-only for a dollar-neutral book.

**After WP-15/16:** declared lag, terminal return, total-return basis, declared cost units, derived 2× gate, side-aware benchmark, drawdown including 1.0. The result is a cost-aware historical simulation with `capacity: UNKNOWN`; it is not executable.

## 5. Selection (DSR and PBO)

- The DSR formula is correct. The applied accounting is not.
- Candidate discovery used an order-dependent ledger count (N 6/11/16 against 3). A marginal strategy can be suppressed before the final rerun.
- Confirmation used the ledger count and `NULL_ESTIMATOR_APPROXIMATION`, not the declared family count and dispersion. The record omitted the basis and `status` verified it.
- PBO used six blocks and 20 splits. The split-level standard error is about 0.11; a PBO of 0.4 is not distinguishable from 0.5. There is no minimum group size; a two-member group could pass.

**After WP-17:** one `SELECTION_ACCOUNTING_V002` read by candidate and confirmation; dynamic PBO with ≥200 splits and a reported SE; minimum family 5/20; gate 0.5 exploratory and 0.2 confirmatory; `maximum_pbo` capped; one-use confirmation.

## 6. Confirmation

- The confirmation panel is disjoint in time and written once within one output directory. That is necessary, not sufficient.
- No programme registry existed. A second campaign with the same selection and confirmation panels returned `CONFIRMED`.
- A failed confirmation could disappear by choosing a new output directory.
- The confirmation is underpowered at 250 days and has no MDE.

**After WP-01/04/17:** one-use per programme; the selection accounting; a declared MDE; `EXPLORATORY_CONFIRMED` for the pilot; `CONFIRMED` only for a confirmatory grade with a bound Level A packet and adequate power.

## 7. Prospective validation (Battle)

- The state, score, paper and export path are real.
- The bridge trusts a self-declared stage hash. A tampered body becomes a frozen strategy.
- The ledger race produced two `seq 0`.
- The family key omits `strategy_state_hash`.
- A review-only revision resumed accrual after `STOP_ACCRUAL`.
- The 23.2% AR(1) crossing is design-specific. The test accepts 0.09–0.30.

**After WP-18:** the bridge re-derives the result and calls `status`; the ledger locks before reading the tail; the family includes the state; a stop cannot be resumed; monitoring is descriptive, with lag-1, Ljung-Box and sd ratio. A crossing is an alert, not significance.

## 8. Multiple testing

The system now counts distinct base Temper configurations. That is the right primary unit for a single campaign, but it is not the whole selection process:

- Crucible and Whetstone gating is itself selection.
- Tuning configurations are inspected.
- Cost-stress variants are inspected.
- Families are declared, and a family can be split or merged after results.
- A dataset can be reused across campaigns.
- Adaptive ordering adds trials.

The correct response is:

1. Count every inspected base configuration; report tuning and stress separately with a sensitivity.
2. Declare the family before results; hash it.
3. Register the programme and make a confirmation panel one-use.
4. Control error at the programme level with BH or a hierarchical gate.
5. Report the expected false discoveries, not only the p-values.

## 9. What the system may claim after the implementation

| Claim | Allowed | Not allowed |
| --- | --- | --- |
| Association | "X is associated with Y, EWC p=..., MDE=..." | "X causes Y" |
| Prediction | "The model has incremental rank IC out of sample" | "The model forecasts returns" |
| Portfolio | "The simulated strategy had a net return after declared costs" | "The strategy is profitable" |
| Selection | "The candidate survives PBO ≤0.2 and DSR ≥0.95 in its declared family" | "The candidate is a discovery" |
| Confirmation | "The candidate reproduced on a disjoint panel at exploratory grade" | "The candidate is confirmed" (unless confirmatory grade) |
| Prospective | "The frozen forecast was scored after its horizon" | "The strategy works" |
| Memory | "A mechanism was supported/contradicted in this sample" | "The mechanism is true/false forever" |

## 10. The honest limitation

The audit measured calibration on synthetic processes. It did not measure a real IC series. A real panel may have dependence, missingness and corporate-action structures that no synthetic fixture reproduces. The first real campaign must report the calibration of its own IC series, not only the synthetic table.

No result in this package is evidence about markets. The package is evidence about the software.

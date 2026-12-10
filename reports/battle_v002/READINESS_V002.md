# Battle readiness V002: prospective validation after the integration

**2026-12-10. Reassessment after `COMPLETION_V001.md`. Synthetic and retrospective fixtures only. A synthetic pass is not prospective evidence.**

This replaces the per-criterion table in `BATTLE_READINESS.md` for the current branch. The earlier record stays as history.

## 1. R-18

| ID | Criterion | Status | Evidence | Limit |
|---|---|---|---|---|
| R-18 | Forward plan: Battle is linked to the campaign candidate | **PARTIAL** | `battle_bridge` freezes the exact confirmed configuration: campaign and configuration identifiers, the confirmation record hash, the model and frozen parameters, the training window, the features, the measurement, the portfolio, the costs, the execution convention, the frozen weights and signal vector, the benchmark, the horizon and the review rule. `battle_lifecycle` scores, monitors, feeds memory and exports from that state | The chain has run on synthetic and retrospective fixtures only. No real confirmed campaign and no licensed forward panel exist |

R-18 stays `PARTIAL`. The interface asks the right question of the right object; it has no real evidence yet.

## 2. Criteria

| ID | Criterion | Status | Evidence | Limit |
|---|---|---|---|---|
| P-01 | A frozen strategy state is exact and tamper-evident | **PASS** | Path-independent `strategy_state_hash`; equal-weight and leg rules; changed weight or signal refuses; the bridge re-derives every byte | The writer's clock is a claim; a non-`LIVE` state may be frozen after its decision date and the export reports the lag |
| P-02 | A revision is distinct and traceable | **PASS** | `supersedes` plus a reason, latest state only, the old state and its records stay; a revision writes to its own directory | The record shows a revision, not the motive |
| P-03 | Every supported subject has a typed forecast | **PASS** | Seven representations; payload must agree with the representation | A distribution needs a declared method; `uncertainty: NONE` is honest rather than invented |
| P-04 | Forecast families are counted and closed | **PASS** | Declared size and kind; one subject, kind, horizon and fixture; one quantile grid per quantile family; every member retained; completeness counts recorded outcomes | The count covers declared families, not every family a researcher may open |
| P-05 | Missing and pending outcomes are explicit | **PASS** | `MISSING` with a reason; pending forecasts listed in `status` and in the export; neither is scored, filled or dropped | A reason is a caller string, not verified evidence |
| P-06 | Scores are proper and grouped | **PASS** | Normal CRPS in closed form; quantile CRPS by exact integration of the declared grid (5.7e-6 at the median on 199 levels, a three-level case exact against quadrature); pinball, Brier, PIT with KS, rank IC; groups by fixture, subject, horizon, representation and grid | Rank-IC inference is iid; no multiplicity correction inside a family; samples are small |
| P-07 | Monitoring is pre-declared | **PASS** | Looks, alpha, spending, expectation and stop rule frozen; boundaries from the exact density recursion; family-wise error 0.0508 in one 20,000-path simulation under independent increments | Under AR(1) with phi 0.6 the same boundary crosses at 23.2%. The nominal alpha is not exact under dependence |
| P-08 | A forward paper account values the frozen strategy | **PASS** | Forward-only window; drift and rebalance; commission, slippage, borrow; benchmark, exposure, drawdown, contribution; create-once result bound to the state hash | Close-to-close prices and constant costs; no order book, impact, locate, tax or corporate action |
| P-09 | A forward result reaches research memory | **PASS** | Armoury `BATTLE` entry, Jev packet with coverage and follow-ups, Jev record classified by taxonomy V002, Scout lesson | One run is not a rule; the classification is descriptive |
| P-10 | An export cannot claim approval | **PASS** | Fixed `UNREVIEWED` / `NOT_APPROVED` / `NOT_GRANTED`; `execution_permitted: false`; `authorises: []`; the board is re-derived from the ledger | A consumer can still misuse the data; the boundary proves only the document |
| P-11 | The Lab converts a confirmed configuration | **PASS on fixtures** | `battle-strategy` and `battle-strategy-verify`; every field read from a record; bindings hashed; the lifecycle runs end to end | No real campaign has used it |
| P-12 | A real forward price panel is registered | **EXTERNALLY BLOCKED** | The panel contract, the lifecycle and its refusals exist | Needs a licensed dataset and an owner decision |
| P-13 | A real confirmed candidate is frozen | **EXTERNALLY BLOCKED** | Depends on P-11 and P-12 | Needs one real confirmed campaign |
| P-14 | Selective reporting is blocked | **PASS** | A positive paper result cannot be `PROSPECTIVE_ALIGNED` while a declared member is pending or missing; every family is reported whole; the export lists every identifier | A researcher can still open many small families; `status` lists them |
| P-15 | Uncertainty is reported, not invented | **PASS** | The state declares `NONE` when the confirmation supplies no distribution; the packet carries the declared and realised dispersion and the dependence diagnostics | The diagnostics are descriptive |
| P-16 | A live freeze happens on the decision date | **PASS** | A `LIVE` state must be frozen on `as_of` and within two days; the demo's synthetic forecast clock is the declared decision instant, never presented as live | Operational scheduling is outside this repository |

Summary: **PASS 13** (P-01 to P-11, P-14 to P-16), **PARTIAL 1** (R-18), **EXTERNALLY BLOCKED 2** (P-12, P-13).

Engineering readiness for a controlled forward pilot is **PASS on fixtures**. Scientific readiness for a market claim is **NOT ESTABLISHED**.

## 3. What must not be said

- That a confirmed configuration is likely to persist forward.
- That a paper account is executable or profitable.
- That the monitoring alpha is exact under dependence.
- That a forecast family count equals the effective number of tests.
- That a synthetic lifecycle is live evidence.

## 4. Gate to a real forward pilot

1. Register one licensed, delisting-inclusive forward panel and its manifest.
2. Run one campaign to a real `CONFIRMED` confirmation and freeze the state on the decision date.
3. Declare the review file and the forecast families before the first forward price.
4. Record every outcome, including missing ones, and run to the declared end.
5. Report the family scores, the monitoring decision, the dependence diagnostics and the paper attribution together.
6. Keep the export unreviewed until a separate, named human approval exists.

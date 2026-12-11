# Pilot: 10-experiment protocol

**Claim grade: EXPLORATORY. The pilot tests the system on real data. It does not establish a market law.**

## 1. Purpose

The pilot has two objectives.

**Objective A — system.** Show that ten real hypotheses travel from a reviewed card to a campaign, a selection, one confirmation and a memory record without losing the claim, the accounting or the evidence.

**Objective B — intelligence.** Collect the first real cards and outcomes for the intelligence evaluation. Do not run the full evaluation in the pilot.

The pilot is **not** designed to find a profitable strategy. A profitable result is not evidence. A well-recorded null is a success.

## 2. Preregistration

Before any run, write and hash:

1. The objective and the ten cards, each with a measurement plan.
2. The two comparison families (five base configurations each).
3. The dataset and confirmation ranges.
4. The stage specs.
5. The budget and the stage-run reservation.
6. The gates and the MDE.
7. The analysis and the stopping rules.
8. The programme id and the output root.

The plan hash is the preregistration. A change after the first result is a new programme, not an edit.

## 3. Hypotheses

- Ten cards, at least three mechanism classes.
- Two comparison families of five comparable base configurations. Five is the minimum for a PBO group; a smaller family is `NOT_COMPUTED` and cannot confirm.
- A card must name: actor, friction, information channel, transmission, sign, horizon, predictor, outcome, population and the cheapest weakening observation.
- A card that repeats a known factor without a new mechanism is allowed only if it is a deliberate replication with a declared independent sample. It counts as a trial.
- No card may be added after the first result.

## 4. Data

| Requirement | Pilot |
| --- | --- |
| Universe | US common stocks, survivorship-free |
| Selection | at least 20 years of daily data |
| Confirmation | at least 3 years, disjoint, fixed before selection |
| Clocks | observation, availability, ingestion, target realisation |
| Delisting | date, reason, return where available; a declared imputation if absent |
| Fundamentals | fiscal period, publication date, vintage |
| Prices | adjusted total-return series; raw price not used for returns |
| Licence | written, with local storage and derived research permitted |

A panel that fails a structural gate stops the pilot. Do not lower a limit.

## 5. Stage design

| Stage | Design | Gate |
| --- | --- | --- |
| Crucible | The declared association, with EWC and a cluster-robust check | `SUPPORTED_ASSOCIATION` or `NO_ASSOCIATION_DETECTED`; never "effect" |
| Whetstone | Walk-forward, `ROW_CLOSE`, horizon 21 trading days, 36+ IC periods, purge on `target_realised_at` | Incremental skill against the train mean and OLS at the declared metric |
| Temper | DRIFT, 21-day hold, signal lag 1, cost basis declared, 2× cost gate | Net > 0 at 2× cost; otherwise `COST_SENSITIVE` |
| Selection | Five base configurations per family, DSR with the family count, PBO with ≥200 splits | PBO ≤ 0.2 for confirmation; ≤ 0.5 for a candidate |
| Confirmation | One run, disjoint, one use, retune on its own training rows | `EXPLORATORY_CONFIRMED` or `REJECTED` |

A 21-day horizon with daily data gives overlapping targets. The effective number of independent periods is lower than the row count. Report the overlap and the effective T.

## 6. Power and MDE

The pilot must compute the MDE before the run, with the implemented function. The formula is:

`MDE = (t_{1-α/2} + t_{power}) × sd(IC) / sqrt(T_eff)`

`T_eff` is reduced by the target overlap. For a 21-day horizon and a 20-year daily sample, the effective count is about 240 non-overlapping periods, not 5,000. At that count the MDE for a rank IC is large (roughly 0.15–0.18 on an iid approximation). **A small IC will not be detectable.** The pilot must say so and must not call a null result evidence of absence.

The confirmation period is shorter. It is more underpowered than selection. This is why the pilot output is `EXPLORATORY_CONFIRMED`, not `CONFIRMED`.

## 7. Budget

The `check` command prices the plan before the run:

- 10 experiments × 3 stages = 30 base stage runs.
- Tuning: up to 2 configurations per Whetstone experiment = 20 fits.
- Cost stress: 0 extra runs (derived in V002).
- Confirmation: 1 run per eligible candidate, at most 5.
- Repairs and repeats: reserve 20%.

A reserve of 60 stage runs and 60 model fits is a reasonable first declaration. The exact number is computed from the specs; do not raise a ceiling to fit a larger plan.

## 8. Gates

| Gate | Threshold | If it fails |
| --- | --- | --- |
| Data quality | No structural `FAIL`; warnings read | Stop |
| Inference calibration | Size 3.5–7.5% in the acceptance profile | Stop |
| Claim binding | Every experiment equals its card | Stop |
| Confirmation basis | Selection N/σ == confirmation N/σ | Stop |
| PBO | ≥200 splits; SE reported | `NOT_COMPUTED`, no confirmation |
| Cost | Net > 0 at 2× | `COST_SENSITIVE` |
| Power | MDE reported | `UNDERPOWERED`, no absence claim |
| Programme | One use per confirmation panel | Refuse a reuse |

## 9. Analysis

1. Per experiment: IC series, estimate, p, MDE, classification; DSR and PBO; net and gross returns; turnover; 2× stress; drawdown; benchmark.
2. Per family: family size, dispersion, PBO, best candidate, selection bias.
3. Programme: ten trials, raw p, BH-adjusted p at q=0.10, confirmed count.
4. Confirmation: basis, DSR, status, and a plain statement of what it supports.
5. Memory: one record per experiment and per confirmation, with the mechanism and `reconsider_if`.
6. Report: a 10-experiment report with a null section and a limitations section.

## 10. Stopping rules

Stop the pilot if:

- a structural data gate fails;
- calibration is outside the band;
- a claim binding fails;
- the budget is exhausted;
- an anchor or status check fails;
- a provider fault leaves no record.

A stopped pilot is a result. Record it.

## 11. Success criteria

The pilot succeeds if:

- every experiment is the reviewed card;
- every trial is in the ledger and the programme;
- selection and confirmation use one accounting;
- the confirmation is one-use;
- the report separates association, prediction, portfolio and confirmation;
- a negative result is recorded and usable;
- the next Scout prompt contains a mechanism from the pilot.

It does not succeed because a Sharpe ratio is high.

## 12. Deliverables

- `programme.json` and the run index.
- Ten stage spec sets and ten results.
- One selection accounting and one confirmation per eligible candidate.
- A report with the gates and the limitations.
- Ten memory records.
- A decision: run the 100 campaign, fix a defect, or stop.

## 13. What remains external

The licence, the data, the provider credentials, the raters and the owner's approval. The pilot cannot start without them.

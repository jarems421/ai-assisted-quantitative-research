# Verification and acceptance plan

**This plan is executed by the implementation programme. The audit does not execute it.**

## 1. Principles

1. A test must fail before the fix and pass after it. A test that passes on the old code is not a regression test for the finding.
2. A test must assert a substantive value, not a label. "Status is VERIFIED" is not enough; the test must assert which outcomes and hashes were re-derived.
3. A negative control is mandatory for every calibration and every security assertion.
4. A fixture must not make the scientific success trivial. A synthetic signal must be strong enough to be detectable and weak enough that a broken method fails.
5. No test calls a real provider, reads a credential, acquires data or drafts a human record.
6. `python -s` is required on Windows. The offline guard is not weakened. Exclusions stay declared.
7. The reviewed inventory must equal the test code exactly. A skip, a missing result or a guard violation is a failure.
8. A pass is not a scientific result. It is evidence that the code does what the test says.

## 2. Test layers

| Layer | Scope | Runtime target | When |
| --- | --- | --- | --- |
| Unit | One function or schema | < 1 min | every change |
| Targeted module | One component | < 3 min | every work package |
| Calibration | Monte Carlo size and power | ≤ 10 min | WP-13, WP-18 |
| Leakage | Synthetic panels with known labels | < 2 min | WP-14 |
| Security regression | Paths, injection, budget, identity | < 3 min | WP-09/10/21/22 |
| Integrated lifecycle | Objective to memory to a second generation | ≤ 5 min | WP-24 |
| Rehearsal 10 | Real components, synthetic data | ≤ 5 min | WP-24 |
| Rehearsal 50 | Real components, synthetic data | ≤ 15 min | WP-24 |
| Rehearsal 100 | Real components, synthetic data | ≤ 30 min | WP-24 |
| Clean checkout | Fresh clone, 10 experiments | ≤ 10 min | WP-24 |
| Guarded acceptance | 56 modules, full guard per shard | recorded baseline | WP-24 |
| Public checks | Synthetic public suite | recorded baseline | WP-24 |

The guarded and public suites are run once on the final commit, not during every work package. The work package runs its own module plus the modules it can break.

## 3. Mathematical reference tests

### 3.1 Deflated Sharpe

- Golden case: SR0 0.1132, DSR 0.9004, reproduced independently.
- Null control: 40 replications, 0 eligible.
- A `NULL_ESTIMATOR_APPROXIMATION` cannot make a candidate eligible.
- The confirmation `n` and `sigma` equal the selection accounting.
- A weaker candidate flips from `CONFIRMED` to `REJECTED` when the basis changes.

### 3.2 PBO

- Split-by-split reference on a small matrix.
- `splits >= 200` where possible; `split_se` reported.
- A mixed family is refused.
- A two-member group is `NOT_COMPUTED`.
- `maximum_pbo=1.0` is refused.
- A 0.4 PBO is not reported as a pass when the split SE is 0.11.

### 3.3 Dependence

Calibration profile: AR(1) φ ∈ {0, 0.3, 0.6, 0.9}; MA(h−1) overlap; t(5); GARCH(1,1); a regime shift. T ∈ {36, 60, 120, 250}. 1,000 replications in CI, 4,000 in the acceptance profile. Seeds fixed and recorded.

| Method | Nominal | Required size band | Required power at IC 0.05, T=60 |
| --- | --- | --- | --- |
| EWC | 0.05 | 0.035–0.075 | report; not a pass criterion |
| HAC | 0.05 | report | report |
| Block bootstrap | 0.05 | 0.035–0.075 if claimed as a test | report |

The tolerance is stated before the run. A method that misses the band is not "tuned"; it is rejected or restricted.

### 3.4 Temperature and portfolio reference

- Independent dollar-accounting reference for FIXED_WEIGHTS and DRIFT.
- A held delisting at −35% flows into the portfolio return.
- A split-only series cannot be labelled `TOTAL_RETURN`.
- Derived 2× cost equals a real 2× run to 1e-12.
- A candidate with net(2×) ≤ 0 is `COST_SENSITIVE`.
- Drawdown on `[0.95, 0.97, 1.0]` is −5%.
- The same-close bounce signal is capped; the lagged signal is not.

### 3.5 Battle scoring

- Quantile CRPS against independent numerical quadrature, including tails outside the grid.
- Pinball and Brier against a reference.
- Pending and missing forecasts remain counted.
- A family with one representation and one grid reports a gap; a mixed family reports `comparable: false`.
- A 5% boundary under AR(1) φ=0.6 is a descriptive alert. The measured range is recorded with the design; no exact alpha claim.

## 4. Leakage and point-in-time tests

1. A training label that overlaps the test start is purged, including a weekend and a holiday.
2. `ENFORCED` retains every test date in a two-fold daily panel; the test asserts more than one IC period per fold.
3. A scaler is fit on training dates only. A test row cannot change a scaler, model or hyperparameter.
4. A confirmation fold cannot see selection information.
5. The horizon is required and equals the holding period.
6. Per-date cross-sectional transforms do not mix dates.
7. Rank IC handles ties by prediction, not target; missing values do not create a false cross-section.
8. A raw price cannot reach Temper or Whetstone.
9. A future-dated availability is refused; a target is blank until realised.
10. A restatement of an older fiscal period does not change an earlier decision.

## 5. Security regressions

| Test | Asserts |
| --- | --- |
| Anchor | Edit a result and recompute the chain → `CONTENT_CHANGED` |
| Status | Flip a stage outcome → `LEDGER_OUTCOME_MISMATCH` |
| Programme | Same plan twice refused; same confirmation panel twice refused |
| Provider role | `role=None` refused; a missing role refused |
| Provider identity | A reply from another model refused and recorded |
| Provider transport | A caller transport refused in production; a fixture labelled |
| Budget | `max_retries=2` reserves three calls; 20 threads stay within `max_calls` |
| Spend | A second process sees the same ledger |
| Credential | A disallowed variable refused; no value in a log or audit |
| Path | `../`, `C:\`, UNC, a junction and `E01/e01` refused |
| Create-once | A crash leaves no manifest; a partial file is removed |
| Injection | An instruction inside a document cannot change an output schema |
| Disclosure | Licensed data without a recorded owner decision refused |
| Ledger race | Two threads append one `seq` each |
| Export | `execution_permitted: false`, `authorises: []` |

## 6. Integrated lifecycle

`tests/test_research_lifecycle_v1.py` is extended, not replaced with a manufactured result.

The test must run:

1. A declared objective.
2. Scout with an injected fixture (and the replay transport) producing a `SCOUT_TO_LAB_HANDOFF_V002`.
3. The consumer compiling specs from the measurement plan.
4. A campaign on a synthetic panel with a held delisting, a restatement and a known weak signal.
5. Crucible, Whetstone, Temper, selection, PBO and one confirmation.
6. Jev over the recorded result, with a fixture advisory and evidence validation.
7. A memory record with the mechanism, the outcome class and a reconsideration condition.
8. A second generation whose prompt contains the first mechanism, while the first prompt contained none.
9. A programme record that binds the run and the confirmation.
10. An anchor over the run.

The test asserts the claim hash in the summary equals the handoff card, the confirmation basis equals the selection accounting, and the second prompt contains the mechanism text.

## 7. Controlled scenarios

| Scenario | Expected behaviour |
| --- | --- |
| Pure null | No candidate; `NO_ASSOCIATION_DETECTED` or `UNDERPOWERED`, never `SUPPORTED` |
| Weak mechanism | Detected only above the MDE; otherwise underpowered |
| Strong mechanism | Candidate; confirmation depends on cost and PBO |
| Dependent observations | EWC size in band; φ≥0.8 unresolved |
| Correlated strategies | PBO family; effective count reported |
| Small sample | `UNRESOLVED_INSUFFICIENT_PERIODS`; no confirmation |
| Measurement error | Attenuation recorded; no overclaim |
| Temporal leakage | Purge test fails the leak |
| Regime change | Stability report; no confirmation from one regime |
| Cost-sensitive | `COST_SENSITIVE`; no confirmation |
| Failed confirmation | `REJECTED`; recorded; retry refused by the programme |
| Prospective deterioration | `ALERT`; memory; not permanent disproof |

## 8. Rehearsals

### 10 experiments

- A declared programme with two families of five.
- One confirmation panel, disjoint.
- All stages run; no manufactured result.
- The report carries the claim grade `EXPLORATORY`.
- The reservation covers every stage and tuning configuration.

### 50 experiments

- Five families of ten.
- Programme FDR declared.
- Runtime and storage recorded.
- A failed confirmation remains visible.

### 100 experiments

- Ten families of ten, or five of twenty.
- The reservation is exact for the declared specs.
- No stage run is added to make the budget pass.
- The run completes inside the declared time; the report names every trial.

For each rehearsal: `run == planned`, no skip, no missing result, no `ARTIFACT_CHANGED`.

## 9. Clean checkout and recovery

### Clean checkout

1. Clone the final commit into a new directory.
2. Create a fresh environment from the pinned requirements.
3. Run the 10-experiment rehearsal with a fixed seed.
4. Compare plan hash, dataset hash, summary and every stage result.
5. Expect 0 `DIFFERS`; runtime metadata may vary; a binding may differ only if it resolves to the same hash.

The test fails if no campaign was verified. A dataset-only tree is not a reproduction.

### Recovery

| State | Expected |
| --- | --- |
| Interrupted run | `INTERRUPTED` in the programme; no silent restart |
| Active lock | Refuse a write; owner reconciles |
| Stale lock | Refuse; owner reconciles; software does not remove |
| Partial artifact | No manifest; `ARTIFACT_MISSING` |
| Duplicate execution | Refused by the programme plan hash |
| Tampered result | `CONTENT_CHANGED` or `LEDGER_OUTCOME_MISMATCH` |
| Provider interruption | `FAILED` or `TIMEOUT` record; no fabricated reply |

`ops.recover` never resumes in place, never deletes and never removes a lock.

## 10. CI acceptance

- Ubuntu and Windows.
- Python 3.13.
- Offline guard with the reviewed inventory.
- The full guarded suite as separate modules with the full guard.
- The public synthetic suite.
- The docs index check.
- No skip, no unknown result, no guard violation.
- Actions pinned by SHA; least privilege.

The acceptance record binds the final commit, the test counts, the runtimes, the CI run IDs and the exact commands.

## 11. What remains external

- Three real provider smoke receipts.
- Two human raters and an adjudicator.
- A named human M review.
- A signed Level A packet with trust outside the checkout.
- A licensed panel and a custody record.
- Real experiments and a closed prospective horizon.

The implementation programme must not fake any of these. A fixture that stands in for one is labelled `FIXTURE`, never `LIVE`.

## 12. Acceptance threshold

| Gate | Criterion |
| --- | --- |
| G0 | Schemas registered; no unregistered schema constant |
| G1 | All P0 WPs pass their named tests; 0 open CRITICAL |
| G2 | All P1 WPs pass; 0 open HIGH; calibration in band |
| G3 | Integrated lifecycle, 10/50/100 rehearsals, clean checkout |
| G4 | Guarded suite, public suite, CI green on the final commit |
| G5 | Every readiness criterion has evidence; external ones stay external |

A gate is not "mostly green". It is `run == planned`, `0 differing`, `0 open`.

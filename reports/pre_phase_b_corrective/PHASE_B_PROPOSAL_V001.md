# Phase B calibration proposal V001

Status: **FROZEN AS A PROPOSAL. NOT AUTHORISED. NO RUN STARTED.**

Date: 13 December 2026. Source at freeze: the corrective commit that adds this
file. The proposal does not approve spend, data access, provider use, a real
campaign or a production policy change. It defines the smallest comparison that
can change a decision, and the evidence that would stop it.

## 1. Scope

An isolated, synthetic, one-day, fixed-policy, cross-sectional predictive
calibration. The question is whether the corrected gate path measures what it
declares, not whether a strategy earns money.

In scope:

- rank-IC prediction with a frozen simple comparator;
- EWC as a method under test, not as certified inference;
- the V005 joint claim and status vocabulary;
- paired model-minus-comparator IC on the same dates;
- per-fold parameter receipt;
- null, parity, incremental and contaminated-measurement controls;
- deterministic synthetic EXP999 fixtures in temporary directories.

Out of scope and not implied by any result:

- economic viability, net return, capacity, borrow or fills;
- real data, historical outcomes, PIT/vintage evidence or executable returns;
- PBO, DSR, nomination, selection or programme independence;
- adaptive children, Battle, forward monitoring or owner-only confirmation;
- causal identification or a market claim.

The predictive-only restriction stays. One day is provisional. Two days is a
thin sensitivity, not a second primary design.

## 2. Frozen alternatives

All integrity constraints are common. Only the named policy changes.

| Arm | Policy | Comparator | Permitted reading |
|---|---|---|---|
| R0 reference | Current production defaults, including legacy same-test RMSE comparator. | Selected on evaluation rows; labelled uncalibrated. | Audit reference. A positive paired p is not a calibrated incremental claim. |
| C1 corrected | `baseline_selection: FIXED`, `primary_baseline: PERSISTENCE`; one frozen ridge alpha; V005 labels; 36-period paired floor. | Frozen before evaluation. | Candidate for a calibrated incremental claim inside the admitted domain. |
| L1 lean challenger | HAC(1) primary with the paired EWC test retained. | Same as C1. | Explicitly unvalidated method comparator. It cannot supply a certified truth label. |

R0 and C1 use the same predictions, dates, folds and thresholds. L1 changes only
the primary inference method. No production default is switched by this
proposal.

## 3. Estimands and decision rules

| Estimand | Definition | Decision use |
|---|---|---|
| Raw size | Two-sided rejection rate at alpha .05 under a labelled null. | Admit a method only inside its measured domain. |
| Power | Rejection rate at a declared IC effect and period count. | Report per world; never infer from one realisation. |
| Interval coverage | Fraction of nominal 95% intervals that contain the true effect, all assignments and conditional on gating. | Require at least .93 at the frozen count for a formal coverage claim. |
| Paired size | Rejection rate of the paired model-minus-comparator test under predictive parity. | Require no worse than the primary test's band. |
| Joint size | False-positive rate of `max(p_primary, p_paired)` at the programme threshold. | Require at most the allocated alpha. |
| Stage reachability | Whether each declared truth reaches Crucible, Whetstone, Temper and confirmation. | Detect a gate that stops the wrong world. |
| Assignment accounting | Expected assignments equal attempted plus refused plus missing with reason. | A missing assignment cannot leave the denominator. |

Predeclared bands for size at alpha .05: fail if the estimate is outside
`[0.02, 0.09]` with 4,000 or more draws. For the primary null worlds at 7,300
draws, the decision band is `[0.038, 0.062]`. These bands are measurement rules,
not targets. A method outside the band is restricted or refused; the estimator
is not tuned to re-enter it.

A method is **supported for formal use** only when:

1. every admitted world passes its size band;
2. all-assignment coverage is at least .93 in the supported domain;
3. the paired test has no larger false-positive rate than the primary test in
   the parity world;
4. the joint test does not exceed its allocated alpha;
5. the parameter receipt and assignment accounting reconcile exactly.

Otherwise the method is `DIAGNOSTIC_ONLY` and may not supply a certified claim.

## 4. Worlds and truth

Truth is declared outside the engine input. `UNKNOWN`, `UNMEASURED`,
`STRUCTURALLY_IMPOSSIBLE` and `INVALID` are separate states.

| World | Latent mechanism | Observable proxy | Cross-sectional truth | Intended failure | Permitted claim |
|---|---|---|---|---|---|
| N0 | None | Valid | Null | None | No predictive information |
| N1 | Independent feature and target factors | Valid | Null | Common date shift only | No predictive information |
| N2 | Heterogeneous positive loadings with persistent entity residuals | Valid | Null | Cross-sectional rank dependence | No predictive information |
| P1 | Signal captured by persistence | Valid | Positive, parity | No incremental model value | Predictive-only, non-promoting |
| P2 | Signal needs both features | Valid | Positive | None | Incremental synthetic association |
| X1 | Signal exists; proxy is noise | Invalid | Positive but unmeasured | Measurement contamination | No measured association |
| D1 | AR(1) .6 innovations | Valid | Null | Admitted serial dependence | Domain boundary |
| D2 | AR(2) .85, marginal lag-one zero | Valid | Null | Lag-two dependence, lag-one gate blind | Development stress; no formal claim |

D2 is exposed by the audit. It is development-only and may not be used as an
independent challenge case. Economic controls in the harness
(`economically_viable`, `predictive_unprofitable`) are excluded from this
proposal's claim; they may run only as labelled integration checks.

Each world must show realised rank covariance, within-group dependence, temporal
persistence and marginal null direction before it is used to judge size. A
generator that cannot show the intended dependence cannot validate the method.

## 5. Design

- Horizon: 1 day. Two-day sensitivity only after the one-day tranche is stable.
- Policy: fixed order; no adaptive selection.
- Folds: four declared time folds, train purge by realised target, no test reuse.
- Periods: at least 36 paired dates per confirmation assignment.
- Comparator: `PERSISTENCE` for C1 and L1. R0 keeps the same-test RMSE rule.
- Model: ridge with one frozen alpha. A selection-stage `per_fold` vector is a
  diagnostic only: the confirmation schedule differs, and a vector cannot reach
  confirmation without a declared, frozen mapping rule. Internal tuning is a
  separate arm and is not mixed with `per_fold`.
- Inference: EWC primary for R0/C1, HAC(1) for L1, paired EWC in every arm.
- Seeds: paired arms share the same innovations and folds.
- Data: temporary EXP999 synthetic files. No real panel is read.

## 6. Development, validation and challenge

| Partition | Share | Use | Rule |
|---|---|---|---|
| Development | 50% | Debug generators, locate obvious failures, measure setup cost. | May be inspected freely. |
| Validation | 25% | One frozen evaluation of R0/C1/L1. | No policy change after opening. |
| Held-back challenge | 25% | Created by a separate frozen script and seed list; opened once. | An exposed case is never reused. |

All three partitions use the same generator version and declared truth. The
audit's AR(2) cases belong to development and cannot be reused as challenge.

## 7. Counts, precision and budget

The first authorised tranche, if any, is **40,000 isolated replications and zero
reduced or full campaigns**:

| Block | Replications | Purpose |
|---|---:|---|
| N0 iid null | 7,300 | Primary size, 98% chance that a one-sided 95% upper limit is below .06 at true .05 |
| N2 heterogeneous null | 7,300 | Rank-dependence size |
| D1 AR(1) .6 null | 7,300 | Admitted serial dependence |
| D2 AR(2) .85 null | 7,300 | Development stress, no formal claim |
| P1/P2 power and coverage | 6,000 | Power at declared effects, interval coverage |
| X1 contamination | 4,800 | Invalid-measurement control |
| **Total** | **40,000** | |

This sits inside the proposed 250,000 isolated / 2,000 reduced / 200 full caps.
It requests no reduced or full campaign. Runtime is unknown until measured.
The first 1,000 assignments must report setup time, per-assignment time, worker
memory and contention before the rest is dispatched. The 72-hour, 8-worker
ceiling is a maximum, not a target. No extreme-tail certification follows from
ordinary draws.

## 8. Stop and failure rules

Stop and report, without tuning, if:

- an assignment fails to write one output row;
- expected and attempted counts do not reconcile;
- a size estimate leaves its predeclared band;
- all-assignment coverage is below .90 in an admitted world;
- a comparator or fold receipt differs from the frozen vector;
- a run reads a non-synthetic file, a provider, a real outcome or a protected
  confirmation panel;
- a policy change is proposed after validation opens.

A stopped result stays in the record. A failed world is not deleted, pooled or
relabelled as a bug unless the generator itself is shown invalid by an
independent check.

## 9. What would widen the scope

Each of these needs a separate decision and the named preparation:

| Destination | Missing preparation |
|---|---|
| Reduced comparative campaign | Steps 06–10: PIT/label safety, accounting, exact exposure, PBO/DSR diagnostics, integrated source-to-confirmation route |
| Full instrumented campaign | Reduced evidence plus programme independence and selection replay |
| Real historical study | Data rights, dated source denominator, PIT identity, executable target, external review (step 13) |
| Forward or learning claim | Step 13–14 and genuinely future observations |

## 10. Reproducibility

The harness is `tools/calibrate_campaign.py`. A plan is printed by
`--dry-run`. A real dispatch needs `--approve-jobs` and a new output path. The
first authorised tranche will freeze its generator version, seed list, world
matrix and output SHA before dispatch. This document grants no execution.

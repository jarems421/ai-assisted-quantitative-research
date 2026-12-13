# Scientific claims and estimands, V001

This document fixes what each Research OS gate may claim. It is a Phase A
proposal for independent review. It changes no threshold by itself.

## The claim ladder

A result may move up one rung only with the evidence named on that rung.

| Claim | Estimand | Null | Unit and dependence | Gate | Label | Not implied |
|---|---|---|---|---|---|---|
| Economic association | Association between the measured predictor and outcome | No association | Entity or time cluster; declared covariance | Crucible | `SUPPORTED_ASSOCIATION` | Prediction, mechanism, profit |
| Predictive information | Mean out-of-sample rank information coefficient (IC) | Mean IC <= 0 | Non-overlapping decision dates, EWC | Whetstone primary test | `PREDICTIVE_INFORMATION_SUPPORTED` (conceptual) | Incremental value, net return |
| Incremental predictive skill | Mean paired IC difference, model minus strongest baseline | Mean paired difference <= 0 | Same dates as the primary test, EWC | Whetstone paired gate | Native `INCREMENTAL_SKILL_SUPPORTED` only when both Whetstone tests pass | Economic value, causal mechanism |
| Economic viability | Net portfolio return after declared costs | Expected net return <= 0 | Daily returns, dependence-aware Sharpe deflation | Not admitted under the current path; Temper is diagnostic | `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` is a native diagnostic label, not a supported economic claim | Abnormal return, investment value |
| Investment value | Risk-adjusted abnormal return against a declared benchmark | No abnormal return | Strategy return series and benchmark | Not implemented | None | Any current label |
| Programme success | No unsupported claim is promoted across registered attempts | All registered nulls are true | Attempt stream, alpha spending | Programme gate | `CONFIRMED` only under the declared guarantee | Market alpha, causal mechanism |

The Whetstone native label `INCREMENTAL_SKILL_SUPPORTED` follows two tests: the
primary positive-IC test and the paired model-minus-baseline test. A primary
pass alone is predictive information, not incremental skill. The confirmation
programme gate uses `p_joint = max(p_primary, p_paired)` for that joint claim;
a missing paired test fails closed. This intersection-union rule is conservative
and does not change the alpha-spending threshold. Temper's
`POSITIVE_NET_PERFORMANCE_AFTER_COSTS` label is not admitted as economic
viability while the PIT target starts one market period before the executable
entry (`reports/phase_a_scientific_correctness/PHASE_A_REPORT.md`, section 4).

## Exploratory and confirmatory claims

`EXPLORATORY` work may produce `EXPLORATORY_CONFIRMED`. It never produces
`CONFIRMED`. Exploratory work records selection and exposure, and it cannot be
relabelled after a result.

`CONFIRMATORY` work needs a bound Level A packet, a design power of at least
0.8 at the declared minimum detectable effect (MDE), at least 36 usable IC
periods and a one-use confirmation panel. It produces one of:

- `CONFIRMED` only when the lower bound of the dependence-aware 95% interval is
  at or above the declared MDE (a historical caller with no interval retains
  the point-estimate rule, and the basis is recorded).
- `SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE` when the point estimate reaches
  the MDE but its interval does not establish the magnitude.
- `SUPPORTED_BELOW_DECLARED_EFFECT` when the test passes but the estimate is
  smaller than the MDE.
- `EVIDENCE_AGAINST_DECLARED_MAGNITUDE` when the interval upper bound is below
  the MDE.
- `MAGNITUDE_UNCERTAIN` when the interval crosses the MDE.
- `REJECTED` when the test fails.
- `UNDERPOWERED` only when the design is inadequate. A small observed effect
  is not an underpowered design; prospective power is reported separately.
- `NOT_COMPUTED` or `UNRESOLVED` when no usable estimate exists.

`mde_assessment` labels are `CONFIDENCE_SUPPORTED_ABOVE_DECLARED_EFFECT`,
`POINT_ESTIMATE_REACHES_DECLARED_EFFECT`, `EVIDENCE_AGAINST_DECLARED_EFFECT`,
`MAGNITUDE_UNCERTAIN`, `POINT_ESTIMATE_BELOW_DECLARED_EFFECT` and `UNRESOLVED`.
The declared MDE is a minimum detectable effect, not a minimum economically
meaningful effect. The two must not be treated as the same quantity.

The paired test has two comparator modes. `SAME_TEST_RMSE` keeps the legacy
rule and is reported as an identified audit reference: the comparator is chosen
on the evaluation rows, so its p-value is not adjusted for comparator selection.
`FIXED` names one declared comparator in the spec; it is selected before
evaluation and needs no comparator-selection adjustment. The production default
stays `SAME_TEST_RMSE`. A frozen calibration proposal may use `FIXED` with a
deployable simple rule; it may not switch the production gate silently. A simple
ranking baseline can carry predictive information even when the complex model
adds no incremental value. A positive baseline rank IC is descriptive until the
baseline has its own frozen test; Whetstone reports predictive information,
incremental model value and simple-baseline viability separately. Feature panels
now declare `engine_version`; historical panels without it are reported as
`LEGACY_SEMANTICS_NOT_REPLAYED`, not silently rebuilt.

## Errors and families

The programme gate spends a summable alpha budget over registered attempts:
`alpha_i = q / (i * (i + 1))`. It controls the family-wise error rate for the
sequence of predictive tests under the declared dependence assumptions. It does
not control an economic-viability or investment-value family.

`BENJAMINI_HOCHBERG` is a fixed-batch diagnostic with a false-discovery-rate
interpretation. It is not a substitute for sequential family-wise control.

## What a p-value does not buy

A predictive p-value does not establish that:

- the model beats a simple baseline;
- the strategy earns a positive net return;
- the return is abnormal against a benchmark;
- the proposed economic mechanism is correct;
- a different population, period or cost model will behave the same way.

Each statement needs its own estimand, design and evidence.

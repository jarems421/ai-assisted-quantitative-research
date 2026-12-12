# Phase A report: scientific correctness and structural feasibility

Date: 2026-12-12. Baseline: `main` at `b6b05ed`. This pass is offline only. No
provider call, credential, market data, real campaign or owner approval was used.
All synthetic fixtures are temporary.

This report is the Phase A exit checkpoint. It asks for independent review
before Phase B spends calibration compute.

## 1. What was inspected

- `src/research/lab_v1/features.py`, `pit.py`, `handoff.py`, `dataset.py`,
  `campaign.py`, `claims.py`, `driver.py`, `init.py`, `programme.py`.
- `src/research/temper_v1/pbo.py`, `engine.py`, `contract.py`.
- `src/research/whetstone_v1/engine_v2.py`, `contract.py`.
- `tools/calibrate_campaign.py`, `docs/empirical/*`, the pilot protocols and the
  existing calibration report.
- The working tree, branch and remote. The tree was clean and on `main` at
  `b6b05ed` with no local changes.

## 2. Findings by class

| Class | Finding | Disposition |
|---|---|---|
| Confirmed defect | `FIRST_AS_OF` selected an entity's earliest publication, not the latest economic period's first vintage. Observation mode ignored the revision policy. | Corrected and tested |
| Confirmed defect | A passing result below the declared MDE was labelled `UNDERPOWERED`. | Corrected under campaign gate version V005; V004 re-derives its frozen rule |
| Confirmed defect | New V005 plans stamped their stage results `LAB_GATES_V004`, so Armoury recorded the wrong gate generation. | Stage runners now stamp V005; frozen V004 results keep their bytes |
| Confirmed weakness | The old synthetic demo confirmed a model that was compared only with constant or naive baselines; the paired gate could pass through `MODEL_IC_VS_ZERO_BASELINE`. | The paired gate now needs a shared cross-sectional baseline and an EWC resolution of `SUPPORTED_ASSOCIATION`. The legacy demo stops; a separate multi-signal positive control confirms |
| Confirmed defect | PBO's split standard error and upper bound were presented as if the splits were independent. | Relabelled as dependent split dispersion; independent-panel requirement recorded |
| Confirmed defect | Whetstone's incremental gate used a point-estimate MSE improvement, not a paired test of model-minus-baseline IC. | Paired EWC test added and made part of the classification |
| Material mismatch | The prediction target and the executable return start one market period apart. | Made explicit; supported domain restricted; executable-target builder deferred to a versioned dataset change |
| Structural limitation | A 250-day confirmation panel is mathematically incapable of 36 EWC periods at horizons of 5, 20 or 40 days. | Deterministic feasibility check added; non-synthetic preflight refuses |
| Structural limitation | A declared five-member PBO family needs five Temper survivors. One correct upstream rejection can make the family unassessable. | Preflight diagnostic added; no policy change without evidence and review |
| Statistical weakness | PBO counts the centre rank for odd families, so a five-strategy null is 60%, not 50%. | Recorded in every PBO result |
| Statistical weakness | Extreme programme thresholds (`1e-4` and below) are not calibrated by ordinary simulation. | Restricted domain stated; Phase B must use analytical or rare-event methods |
| External dependency | No verified point-in-time market dataset, licence or provider access. | Recorded in `docs/empirical/data_readiness_v001.md` |
| Unverified | Live SEC, FRED, ALFRED and Alpha Vantage responses; real campaign behaviour. | Not claimed |

## 3. A1: feature revision semantics

### Corrected rule

A source that declares an `observation_column` is selected period-first:

1. Keep rows published at or before the decision cutoff and observed at or
   before the decision date.
2. Apply the declared age limit to the economic observation in observation
   mode, or to the publication in publication mode.
3. Select the latest eligible economic period.
4. For `FIRST_AS_OF`, take the earliest retained publication of that period.
   For `LATEST_AS_OF`, take the latest publication of that period.
5. Keep the selected publication in `feature__at` and the selected period in
   `feature__period`.

A late revision of January cannot displace February. Before February's first
release, January remains the latest eligible period.

`FIRST_AS_OF` is refused at spec validation unless the source declares both a
period column and `history_complete_from`. Before that date, a first-release
request is missing, not filled with a retained record. The label is
`EARLIEST_RETAINED_PUBLICATION_WITH_DECLARED_COMPLETE_HISTORY`; the builder does
not certify that the retained record is the genuine first release. A missing
original value with only a later revision is indistinguishable from a genuine
first release without an external release calendar; the declared history date
is the only attestation, and it is recorded in the manifest.

The supported V001 contract is one row clock and one economic-period key per
source. It does not represent a withdrawal or correction flag, field-level
availability timestamps, or one feature calculated from several observation
periods. Those designs are refused or out of domain, not inferred.

### Reference cases

| Case | Expected | Result |
|---|---|---|
| January 100/105, February 110/115; decision 25 March | `FIRST_AS_OF` 110, `LATEST_AS_OF` 115 | Pass |
| Late January revision on 22 March | February 110, not January 108 | Pass |
| Decision 5 March, before February's first release | January 100 | Pass |
| First release before declared complete history | Missing | Pass |
| Conflicting vintages at one timestamp | Refused | Pass |
| Delayed publication after the decision | Missing | Pass |
| Field missing, other fields present | Field-level gap only | Pass |
| Observation age exceeded | Missing | Pass |
| Manifest re-derivation | Byte-identical or refused | Pass |

Regression cases also cover future vintages, duplicate timestamps, publication
and observation modes, quarterly periods and ALFRED-style multiple vintages.
Tests: `tests/test_features_population_v1.py`. The old test that locked in the
stale `FIRST_AS_OF` value was replaced.

The builder version is now 002. A feature panel built before this pass with
observation mode or `FIRST_AS_OF` does not re-derive byte for byte under the
new rule; `verify` refuses it instead of silently reinterpreting it. Rebuild
such a panel under the new spec rather than editing the old bytes.

## 4. A2: target and execution alignment

The lifecycle in the current code is:

| Step | Code | Window or clock |
|---|---|---|
| PIT target | `pit.py` `_derive` | Close at observation date `t` to close at `t + h` |
| Forward-target rebuild | `dataset.py` `build_forward_target` | Close at `t + 1` to close at `t + 1 + h` |
| Handoff | `handoff.py` `build` | Prediction dated `t` is placed on the next market date `t + 1` |
| Temper execution | `temper_v1/engine.py` | Signal is used at the close of its row; with lag 0, entry is close `t + 1`; the first earned return is `t + 1` to `t + 2` |

For a one-day horizon, the model learns `t` to `t + 1`, but the strategy can
only earn `t + 1` to `t + 2`. This is a material mismatch, not a label choice.
The forward-target builder already uses the executable window, but the
production handoff uses the PIT target.

### Decision

The current predictive target is not silently called an executable return:

- The PIT manifest now carries `target_contract` with
  `target_basis: OBSERVATION_CLOSE_TO_CLOSE`, `entry_basis:
  NEXT_SESSION_CLOSE` and `executable_return: false`.
- The handoff writes the same distinction into the hashed Temper spec notes.
- A confirmation records `target_alignment`. A predictive target is labelled
  `PREDICTIVE_TARGET_NOT_EXECUTABLE_RETURN`.

### Restriction

Until a versioned dataset provides an executable target, Research OS may claim
predictive information only from this path. It may not claim economic viability
or investment value. Temper remains a diagnostic, not an economic verdict.

The required next change is a new dataset schema that adds an executable target
(or a declared entry rule) without changing frozen V002/V003 bytes. It needs an
independent return-accounting reference and the full alignment matrix before the
restriction can be lifted.

## 5. A3: confirmation geometry

The V002 conductor builds six test windows at 35%, 45%, 55%, 65%, 75% and 85%
of the panel. The first five are eight dates wide; the last reaches the panel
end. For a complete 250-day panel this gives 78 test dates.

EWC uses one date per horizon. The exact usable counts are:

| Horizon | Test dates | Usable EWC periods | 36-period floor | Minimum panel days |
|---:|---:|---:|---|---:|
| 1 | 78 | 78 | Pass | 74 |
| 5 | 78 | 16 | Fail | 901 |
| 20 | 78 | 4 | Fail | 4,401 |
| 40 | 78 | 2 | Fail | 9,067 |

The minimum panel column assumes every date is available, every fold meets its
training and test row minimum, and no target maturity or missingness loss
occurs. Real panels need more. The preflight is a complete-panel upper bound:
missing dates, `min_train_rows`, `min_test_rows` and purge can only reduce the
actual folds, so a READY result does not guarantee that execution will find two
folds. It refuses only structural incapacity. Prospective power is unresolved
unless an effect and dispersion are declared; the preflight does not guess
them, and it cannot use the programme alpha before an attempt index exists. `tools/feasibility_check.py` prints the exact
geometry. `campaign.check` computes it from the declared confirmation panel and
refuses a non-synthetic plan with a structurally incapable experiment.

### Consequence for the pilot

The documented 250-day pilot can support a 1-day horizon. It cannot support 5,
20 or 40-day horizons, regardless of signal strength. This is a design fact, not
a result.

## 6. A4: PBO comparison-family survival

The conductor builds a PBO group only from strategies that reached Temper. A
real campaign needs at least five comparable survivors per family. The preflight
now reports each family's declared size and structural capability.

Illustrative independent survival, not a forecast:

| Probability one hypothesis reaches Temper | All five survive | At least one of two families qualifies |
|---:|---:|---:|
| 30% | 0.243% | 0.49% |
| 50% | 3.125% | 6.15% |
| 70% | 16.807% | 30.79% |
| 80% | 32.768% | 54.80% |
| 90% | 59.049% | 83.23% |

A family with one strong signal, three reasonable signals and one correctly
rejected null can be unassessable. That is a structural property of the current
selection-dependent PBO, not evidence about the strong signal.

No policy change is made in Phase A. The Phase B/E work must compare the current
design against larger predeclared families, independent admissible strategy
histories, and PBO as a diagnostic. The arithmetic minimum of two strategies is
not evidence of a usable PBO.

## 7. A5: PBO uncertainty and finite-family ties

`temper_v1/pbo.py` still reports `split_se` and `pbo_upper` for compatibility,
but every result now states:

- `split_uncertainty.basis = DEPENDENT_SPLIT_REUSE`;
- `independent_splits = false`;
- `independent_panels_required = true`;
- `pbo_upper_interpretation =
  DESCRIPTIVE_SPLIT_DISPERSION_NOT_A_CONFIDENCE_BOUND`.

The rank convention is recorded as `OMEGA=RANK/(N+1); COUNT LAMBDA<=0; CENTRE
RANK INCLUDED`. The exchangeable continuous null rate is:

| Family size | 2 | 3 | 4 | 5 | 6 | 7 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Null PBO | 0.500 | 0.667 | 0.500 | 0.600 | 0.500 | 0.571 | 0.500 |

A fixed threshold therefore has a different meaning for odd and even families.
Ties in the selected out-of-sample rank are counted and reported. Independent
panels, not more splits from one panel, are needed to estimate PBO uncertainty.

## 8. A6: claims and estimands

`docs/scientific_claims_v001.md` fixes the claim ladder: association,
predictive information, incremental predictive skill, economic viability,
investment value and programme success. Each has its own estimand, null, unit,
gate and non-claims.

The current programme budget consumes a Whetstone predictive p-value. It does
not control an economic-viability or investment-value family. A predictive
p-value cannot certify incremental skill, net return or abnormal return.

## 9. A7: MDE and power semantics

`claims.py` now separates:

- `mde` and `power`: prospective design quantities, with the actual alpha as an
  argument.
- `mde_assessment`: the observed estimate against the declared MDE, with its
  confidence interval.
- `confirmation_status`: the claim label.

A small observed effect is no longer `UNDERPOWERED`. A confirmatory pass below
the MDE is `SUPPORTED_BELOW_DECLARED_EFFECT`. `UNDERPOWERED` now means an
inadequate design. The historical rule is preserved as
`confirmation_status_v004` and is used only to re-derive a frozen V004
confirmation. New plans use `LAB_GATES_V005`.

`power_at_programme_threshold` computes power at `q / (i(i+1))`, not at 5%. A
design powered at 5% can be badly underpowered at the fifth registered attempt.

This label change is a scientific policy change. It is implemented and tested,
but a real confirmatory campaign still needs owner approval of the policy.

## 10. A8: Whetstone incremental skill

The primary test asks whether mean rank IC is positive. The classification now
also requires a paired test of `d_t = IC_model,t - IC_baseline,t` on the same
decision dates, using EWC on the difference series. A baseline with no
cross-sectional information falls back to the model IC against zero and records
that basis.

New metrics: `paired_ic_difference_mean`, `paired_ic_difference_p`,
`paired_ic_difference_periods`, `paired_ic_difference_significant`,
`paired_ic_difference_resolution`, `skill_basis_paired`.

A point-estimate MSE improvement is no longer enough. The paired EWC series is
spaced by the prediction horizon when the primary method did not already space
it, so overlapping targets are not reused as independent paired periods. The
real scaffold already declares `ONE_FEATURE_SORT` and
`EQUAL_WEIGHT_COMPOSITE`; the synthetic scaffold still uses weaker baselines, so
synthetic calibration must add the real suite before it can claim representative
incremental-skill behaviour.

Unresolved statistical point: the comparator is the baseline with the smallest
out-of-sample RMSE, chosen on the same evaluation rows that form the paired test.
That selection makes the model's task harder, but the paired p-value is not
adjusted for comparator selection. It is not a calibrated incremental-skill
p-value until Phase C measures this selection effect or a predeclared comparator
is used.

Unresolved: the paired test has not been calibrated at programme thresholds or
under heavy dependence. That is Phase C work. No policy yet lets a validated
`ONE_FEATURE_SORT` or `EQUAL_WEIGHT_COMPOSITE` become the candidate when added
complexity adds no evidence. That is a Phase E architecture question; it is not
changed here.

## 11. A9: regression checks

- `statsmodels 0.14.6` is installed in this environment. The seven earlier
  dependency errors are not an environment blocker now.
- 122 targeted tests pass across features, claims, selection/confirmation,
  Whetstone V002, PIT datasets and PIT signals.
- 8 feasibility and PBO-convention tests pass.
- 57 Lab tests pass. The legacy single-signal synthetic demo now stops at
  Whetstone with `UNRESOLVED_INSUFFICIENT_PERIODS` because its paired baseline
  has no cross-sectional IC. That is the corrected gate's expected result, not
  a regression. A separate `incremental=True` synthetic positive control with
  two cross-sectional signals reaches exploratory confirmation, PBO pass and a
  frozen Battle forecast.
- 20 Whetstone V002 tests pass, including the paired-baseline fail-closed case.
- 49 campaign, continuity, evidence, integration and operational tests pass.
- The final focused run of features, claims, feasibility and PIT alignment is
  84 tests, all passing.
- `python -m src.research.offline_checks --inventory` passes with 176 reviewed
  test modules; `python -m src.research.docs_index check` passes with 316
  documents.
- The full offline suite ran 2,571 tests in 2,754 s: 11 skipped, 1 failure and
  3 errors. The failure was the old demo expectation, replaced above. The three
  errors were a stale inventory (fixed), a SEC archive concurrency test that
  passed alone, and the workstation positive-control fixture (fixed). Each
  affected test passes alone after the fix. A clean full rerun is left to CI;
  it was not repeated after the final fixture edits.

Not checked in this pass: live providers, real market data, Forge Hall live
workflow, and a full calibration run. Synthetic acceptance is not market
evidence.

## 12. Supported operating domain after Phase A

| Capability | Verdict |
|---|---|
| Software correctness of the corrected paths | Verified on synthetic fixtures |
| Vintage selection | Verified within the declared period-plus-history contract |
| Temporal alignment | Known material mismatch; predictive claims only |
| Accounting | Implemented, not independently reconciled in this pass |
| Confirmation geometry | Verified; 250-day panel limited to a 1-day horizon |
| PBO family design | Diagnostic only; survivor-dependent |
| PBO uncertainty | Dependent; no independent-panel estimate yet |
| Programme error control | Mathematical spending rule implemented; tail unverified |
| Incremental skill | Paired test implemented; not calibrated |
| Real-data readiness | Externally blocked |
| Economic or investment claim | Not supported |

## 13. Revised pilot feasibility

The current ten-experiment, two-family, five-survivor design has three
constraints:

1. Each family must declare at least five comparable strategies. That is
   necessary but not sufficient, because qualification needs survivors.
2. A 250-day confirmation panel supports only a 1-day horizon.
3. The PBO and DSR path needs enough surviving, comparable return histories.

A defensible revised pilot is therefore one of:

- **Narrow pilot:** ten 1-day-horizon experiments, 5+5 declared families, a
  250-day confirmation panel. Preflight checks the declared family size only.
  If fewer than five survive at runtime, that family is unassessable and its
  candidates cannot become eligible. It is never pooled with another family.
- **Longer-horizon pilot:** a 5-day horizon only with at least 901 complete
  confirmation dates, plus missingness and training reserve. This is about 3.6
  years of trading dates.
- **No pilot yet:** if the available data cannot supply the panel or the
  families cannot be declared in advance.

The 20-day and 40-day horizons need 4,401 and 9,067 confirmation dates. They are
outside the proposed pilot.

## 14. Proposed Phase B protocol and budget

The protocol is `docs/empirical/calibration_protocol_v001.md`. It uses ADEMP,
four independent worlds, a staged factorial design, separate development,
validation and challenge partitions, and prespecified numerical acceptance.

Proposed ceilings for review:

| Work | Ceiling |
|---|---|
| Isolated gate replications | 250,000 |
| Reduced pipeline campaigns | 2,000 |
| Full instrumented campaigns | 200 |
| Wall clock | 72 hours on 8 workers |

These are planning values. They are not approved by this report.

## 15. Decisions requested at the checkpoint

1. Approve or reject `SUPPORTED_BELOW_DECLARED_EFFECT` and the V005 MDE rule.
2. Approve the predictive-only restriction until an executable target exists.
3. Approve the pilot shape: narrow 1-day, longer 5-day, or no pilot yet.
4. Approve the Phase B acceptance criteria and compute ceilings.
5. Approve or reject the PBO investigation plan, including independent oracle
   histories and a possible diagnostic-only role.
6. Name the data route or confirm that real-data work stays externally blocked.

No Phase C or D calibration should start before these decisions.

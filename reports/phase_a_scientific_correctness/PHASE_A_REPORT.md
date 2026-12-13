# Phase A report: scientific correctness and structural feasibility

Date: 2026-12-12. Baseline: `main` at `b6b05ed`. This pass is offline only. No
provider call, credential, market data, real campaign or owner approval was used.
All synthetic fixtures are temporary.

This report is the Phase A exit checkpoint. It asks for independent review
before Phase B spends calibration compute.

A bounded corrective pass followed the independent checkpoint. It fixed the
stale-first-release defect, made confirmation feasibility mandatory at
execution, made the paired EWC test part of every feasibility calculation,
reported the uncalibrated comparator explicitly, added the joint programme
p-value, separated effect and design labels, versioned the feature engine, and
split the calibration harness controls. Sections below record the corrected
state, not the pre-review state.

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
2. For each economic period, establish its declared vintage first: the earliest
   retained publication for `FIRST_AS_OF`, or the latest publication for
   `LATEST_AS_OF`. This step is independent of publication age.
3. Apply the declared age limit to the selected vintage: the economic
   observation in observation mode, or the publication in publication mode.
   For `FIRST_AS_OF`, the selected vintage is the first publication. If it is
   stale, the period is stale; a later revision never becomes the first release.
4. Select the latest eligible economic period from the periods that pass steps
   2 and 3.
5. Keep the selected publication in `feature__at` and the selected period in
   `feature__period`.

A late revision of January cannot displace February. Before February's first
release, January remains the latest eligible period.

`FIRST_AS_OF` is refused at spec validation unless the source declares both a
period column and `history_complete_from`. A first publication before that
date is missing, not filled with a retained record. A period that ends before
the declared history date can still have a valid first publication after it.
The label is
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
| February 110 on 10 March, 115 on 20 March; decision 25 March, 10-day publication age | `FIRST_AS_OF` missing; `LATEST_AS_OF` 115 | Pass |
| Late January revision on 22 March | February 110, not January 108 | Pass |
| Decision 5 March, before February's first release | January 100 | Pass |
| First publication before declared complete history | Missing | Pass |
| Period before history, first publication after history | Valid first release | Pass |
| Conflicting vintages at one timestamp | Refused | Pass |
| Delayed publication after the decision | Missing | Pass |
| Field missing, other fields present | Field-level gap only | Pass |
| Observation age exceeded | Missing | Pass |
| Manifest re-derivation | Byte-identical or refused | Pass |

Regression cases also cover future vintages, duplicate timestamps, publication
and observation modes, quarterly periods and ALFRED-style multiple vintages.
Tests: `tests/test_features_population_v1.py`. The old test that locked in the
stale `FIRST_AS_OF` value was replaced.

The builder version is now 002 and every new manifest declares
`engine_version: 002` and `engine_contract:
PERIOD_FIRST_VINTAGE_AND_COMPLETE_HISTORY_V002`. A historical manifest without
those fields returns `LEGACY_SEMANTICS_NOT_REPLAYED` after its stored panel hash
is checked. It is not re-rendered under the new rule. This is an explicit
legacy-compatibility limit, not a silent scientific contract change. Rebuild a
legacy panel under the new spec rather than editing its bytes.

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

| Horizon | Test dates | Usable EWC periods | 36-period primary floor | 24-period paired floor | Minimum panel days |
|---:|---:|---:|---|---|---:|
| 1 | 78 | 78 | Pass | Pass | 74 |
| 2 | 78 | 39 | Pass | Pass | 201 |
| 5 | 78 | 16 | Fail | Fail | 901 |
| 20 | 78 | 4 | Fail | Fail | 4,401 |
| 40 | 78 | 2 | Fail | Fail | 9,067 |

The mandatory paired test is EWC even when the primary inference is HAC or a
block bootstrap. A five-day HAC design on 250 test dates can have 78 primary
periods but only 16 paired periods, so it is refused. Feasibility now reports
both counts and the binding test. The execution guard counts the exact
test-date union of the confirmation folds that will run; it does not reuse the
selection folds, whose range is disjoint. Every admitted inference must supply
the 36-period primary floor, not only EWC. The count is an upper bound, because
the engine drops rows without a present target. Shared cross-sectional baseline
dates and field-level missingness remain an explicit optimistic assumption
until a rendered panel is available.

The minimum panel column assumes every date is available, every fold meets its
training and test row minimum, and no target maturity or missingness loss
occurs. Real panels need more. The preflight is a complete-panel upper bound:
missing dates, `min_train_rows`, `min_test_rows` and purge can only reduce the
actual folds. Execution now calls the same feasibility and refusal rule before
the first runner; a refused plan hash cannot execute. Prospective power is
unresolved unless an effect and dispersion are declared. `tools/feasibility_check.py`
prints the exact geometry.

### Consequence for the pilot

The documented 250-day pilot can support 1-day and, with little margin, 2-day
horizons. It cannot support 5, 20 or 40-day horizons, regardless of signal
strength. This is a design fact, not a result. The 2-day design leaves 39 usable
periods against a 36-period floor; any missingness or unusable fold removes the
margin.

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

The confirmation claim requires both predictive information and incremental
skill. The programme budget now consumes the intersection-union p-value
`p_joint = max(p_primary, p_paired)` over registered attempts. A missing paired
component fails closed. This is conservative for the joint claim and preserves
the existing alpha-spending threshold; it does not control an economic-viability
or investment-value family. A predictive p-value cannot certify net return or
abnormal return.

## 9. A7: MDE and power semantics

`claims.py` now separates:

- `mde` and `power`: prospective design quantities, with the actual alpha as an
  argument.
- `mde_assessment`: the observed estimate, the declared minimum detectable
  effect, the dependence-aware interval and the prospective power status.
- `confirmation_status`: the claim label.

Labels now distinguish a point estimate that reaches the threshold from
confidence support for that magnitude. A confirmatory claim is `CONFIRMED` only
when the lower bound of the interval is at or above the declared MDE. A point
estimate above the threshold with an interval that crosses it is
`SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE`; an upper bound below the threshold
is `EVIDENCE_AGAINST_DECLARED_MAGNITUDE`; a crossing interval is
`MAGNITUDE_UNCERTAIN`. `mde_assessment` returns the matching
`CONFIDENCE_SUPPORTED_ABOVE_DECLARED_EFFECT`,
`POINT_ESTIMATE_REACHES_DECLARED_EFFECT`, `EVIDENCE_AGAINST_DECLARED_EFFECT`,
`MAGNITUDE_UNCERTAIN` or `UNRESOLVED` label plus a separate
`power_status` of `UNDERPOWERED_DESIGN`, `PROSPECTIVELY_POWERED` or
`POWER_NOT_COMPUTED`.

The declared MDE is a minimum detectable effect, not a minimum economically
meaningful effect. The report and claim vocabulary do not equate them. The
confirmation driver now uses the interval compatible with the declared
inference: an EWC t interval, a HAC t interval or a block-bootstrap interval,
with the IID bootstrap only as an explicitly labelled fallback.

A small observed effect is no longer `UNDERPOWERED`. The historical rule is
preserved as `confirmation_status_v004` and is used only to re-derive a frozen
V004 confirmation. New plans use `LAB_GATES_V005`.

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

The comparator is still the baseline with the smallest out-of-sample RMSE,
chosen on the same evaluation rows that form the paired test. Every result now
reports `baseline_selection` with `selection_basis: OUT_OF_SAMPLE_RMSE`,
`selection_scope: EVALUATION_ROWS`, `calibrated_for_paired_ic: false` and the
warning that the p-value is not adjusted for comparator selection. The result
also reports the strongest ranking baseline and whether a simple baseline has
positive rank IC. The claim readings are separate: predictive information,
incremental model value and simple-baseline viability. No policy yet promotes a
simple baseline when added complexity adds no evidence; that remains an
architecture experiment, not a silent relabel.

Unresolved: the paired test has not been calibrated at programme thresholds or
under heavy dependence, and comparator selection is not yet calibrated. Phase B
must compare a predeclared ranking baseline, a training-only-selected baseline,
superiority against every required comparable baseline, and the current RMSE
comparator. No production gate is relaxed before that evidence exists.

## 11. A9: regression checks

- `statsmodels 0.14.6` is installed in this environment. The seven earlier
  dependency errors are not an environment blocker now.
- 122 targeted tests pass across features, claims, selection/confirmation,
  Whetstone V002, PIT datasets and PIT signals.
- 8 feasibility and PBO-convention tests pass.
- 59 Lab tests pass. The legacy single-signal synthetic demo now stops at
  Whetstone with `UNRESOLVED_INSUFFICIENT_PERIODS` because its paired baseline
  has no cross-sectional IC. That is the corrected gate's expected result, not
  a regression. A separate `incremental=True` synthetic positive control with
  two cross-sectional signals reaches exploratory confirmation, PBO pass and a
  frozen Battle forecast. The confirmation now records joint predictive and
  paired p-values.
- 20 Whetstone V002 tests pass, including the paired-baseline fail-closed case
  and the uncalibrated-comparator report.
- 49 campaign, continuity, evidence, integration and operational tests pass.
- The final focused run of features, claims, feasibility and Whetstone is 82
  tests, all passing. A separate 59-test Lab run passes.
- `python -m src.research.offline_checks --inventory` passes with 176 reviewed
  test modules; `python -m src.research.docs_index check` passes with 316
  documents.
- The full offline suite ran 2,583 tests in 3,421 s: 11 skipped, 0 failures
  and 0 errors, before the execution-guard repair below. The earlier run's one
  failure and three errors were the stale demo expectation, a stale inventory,
  a SEC archive concurrency test that passed alone, and the workstation
  positive-control fixture; all are fixed.
- After the execution-guard repair, `test_feasibility_v1` passes 13 tests and
  `test_lab_v1` passes 59. `campaign.check` on the incremental demo reports 70
  actual confirmation test days and `READY`, not 0 and `STRUCTURALLY_INCAPABLE`.
  The subsequent hosted checks are recorded below.
- The seven repaired downstream modules also pass under the guarded runner
  (`offline_checks`): 81 planned, 81 run, no forbidden operation.
- The CI `Offline verification` job failed for `f07d142` and `4e99f85` on both
  Ubuntu and Windows: 6 failures and 9 errors over seven downstream modules.
  The cause was fixtures that still used the stopping demo, plus `status` not
  re-deriving the corrected V005 confirmation. These are the same repairs
  recorded in section 15. `Public synthetic checks` passed at both commits.
- Local guarded-run limitation: on this Windows host the unmodified guarded
  runner refuses a read of the user-site package metadata
  (`glcontext-3.1.0.dist-info`) because that path is outside `sys.prefix`.
  Run it with `PYTHONNOUSERSITE=1`; the guarded run above then passes. This is
  a host environment difference, not a code defect.

### Hosted verification closeout

On 13 December 2026, I verified that both GitHub Actions push workflows passed on
[`ec33ce8d84d9d6d205e091edb89cb2316b30e770`](https://github.com/jarems421/ai-assisted-quantitative-research/commit/ec33ce8d84d9d6d205e091edb89cb2316b30e770).
[Offline verification](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49057207157)
passed on Ubuntu and Windows.
[Public synthetic checks](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49057207060)
passed on Windows. The 2,583-test count above belongs to the earlier local run.

This closes the outstanding CI check. The [independent audit](../independent_system_audit/FINAL_AUDIT.md)
identified additional issues at this commit, including a paired EWC classification
floor of 36 where feasibility still accepts 24. Use the
[implementation handoff](../independent_system_audit/IMPLEMENTATION_PLAN.md)
for the remaining scientific work. Phase B remains subject to separate approval.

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
| Confirmation geometry | Verified; 250-day panel capable at 1-day and 2-day horizons, with a small 2-day margin; every mandatory test is included |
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
2. A 250-day confirmation panel supports 1-day and, with little margin, 2-day
   horizons. It does not support 5-day or longer horizons.
3. The PBO and DSR path needs enough surviving, comparable return histories.

A defensible revised pilot is therefore one of:

- **Narrow pilot:** ten 1-day-horizon experiments, 5+5 declared families, a
  250-day confirmation panel. Preflight checks the declared family size and
  every mandatory confirmation test. If fewer than five survive at runtime,
  that family is unassessable and its candidates cannot become eligible. It is
  never pooled with another family.
- **Two-day sensitivity:** a 2-day horizon is theoretically feasible on the same
  panel, with 39 usable periods against the 36-period floor. It is not the
  primary pilot because any missingness removes the margin.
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

These are planning values and staged maximums, not approved spend. The staged
allocation is 40,000/300/10 for screening, 85,000/700/40 for interactions,
75,000/600/70 for independent validation and 50,000/400/80 for held-back
challenge. Even 200 null full campaigns leave a two-sided 95% upper bound near
1.83% when none is false; full campaigns establish integration and attrition
behaviour, while precision comes mainly from isolated and reduced simulations.
No real campaign is authorised.

## 15. Corrective pass disposition

| Review finding | Disposition |
|---|---|
| A stale first release could be replaced by a fresh revision | Fixed. First-vintage identity is chosen per period before age filtering. The 25 March counterexample returns missing for `FIRST_AS_OF` and 115 for `LATEST_AS_OF`. |
| Feasibility was checked at preflight but not execution | Fixed. `driver.run` recomputes the same design and calls `_design_refusal` before budget or any runner. An adversarial test supplies a plan hash under a mocked refusal. |
| Paired EWC was omitted from feasibility when primary inference was HAC or bootstrap | Fixed. Feasibility reports primary and paired counts; the 36-period primary floor applies to every admitted inference. The paired EWC floor was 24 periods in this pass; the 13 December implementation follow-up raised it to the same 36-period classification floor (section 17). HAC on a 250-day, 5-day design is refused. The execution guard counts the exact union of the generated confirmation test windows. |
| RMSE-selected comparator was not distinguished from a calibrated ranking comparator | Reported, not hidden. `baseline_selection` states the evaluation-row RMSE basis, `calibrated_for_paired_ic: false`, the strongest ranking baseline and a simple-baseline viability reading. Phase B must test the four comparator policies; no production gate is relaxed. |
| Programme error control used only the primary p-value | Fixed. `p_joint = max(p_primary, p_paired)` is used for the confirmation claim; a missing paired component fails closed. The alpha-spending threshold is unchanged. |
| MDE, observed effect and confidence-supported effect were conflated | Fixed. Labels separate point-estimate, interval-supported and evidence-against readings. The confirmation driver uses an EWC, HAC or block interval matching the declared inference. Prospective power is a separate `power_status`. |
| Historical feature-manifest reproducibility was not versioned | Fixed by `engine_version: 002` and `engine_contract`. A manifest without them returns `LEGACY_SEMANTICS_NOT_REPLAYED` after stored-byte verification; it is not silently re-rendered. |
| Calibration harness used one positive control and one scale | Fixed. It now has separate null, predictive non-incremental, incremental positive, economically viable and predictively unprofitable controls. |
| Acceptance criteria could pass an investigation with negligible realistic power | Fixed in the protocol. Investigation completion is separate from scientific readiness, and a minimum useful operating domain is required. |
| Execution feasibility counted the selection spec's folds against the confirmation panel, whose dates are disjoint, so every non-synthetic plan was refused | Fixed. The guard generates the folds the confirmation will run, on the confirmation panel, and counts their exact test-date union. The 36-period primary floor applies to every admitted inference. A synthetic demo reports 70 days and `READY`; a non-synthetic 250-day, 2-day plan is executable, and a 30-day HAC plan is refused before execution. |
| Downstream status, selection, adaptive, Battle and lifecycle fixtures still used the stopping demo, and status did not re-derive the corrected confirmation | Fixed. The affected suites now run `demo(..., incremental=True)`, the declared two-signal positive control. `campaign.status` re-derives the V005 dependence-aware interval and joint p-value, so a clean positive control is `VERIFIED`. The adaptive model-failure fixture now supplies a cross-sectional baseline; a constant baseline fails closed as insufficient periods, not as a model failure. |

## 16. Decisions requested at the checkpoint

1. Approve or reject the corrected V005 MDE rule: interval-supported labels,
   separate prospective power, and `SUPPORTED_BELOW_DECLARED_EFFECT` as a
   non-promoting result.
2. Approve the predictive-only restriction until an executable target exists.
3. Confirm the one-day wide-universe pilot as provisional, with two-day
   feasibility sensitivity and no real execution.
4. Approve the amended Phase B acceptance criteria, staged allocation and
   compute ceilings.
5. Approve or reject the PBO investigation plan, including independent oracle
   histories and a possible diagnostic-only role.
6. Name the data route or confirm that real-data work stays externally blocked.

No Phase C or D calibration should start before these decisions.

## 17. Post-checkpoint implementation note (2026-12-13)

A bounded pre-Phase B corrective pass followed this checkpoint. It does not
change the Phase A evidence above. Current records are
`reports/pre_phase_b_corrective/`:

- Paired EWC feasibility now uses the 36-period classification floor. A
  250-day, 3-day design has 26 paired periods and is refused before execution.
- The V002 engine uses a declared `per_fold` parameter vector verbatim. It
  previously discarded the vector and used the global parameters on every fold.
- A frozen comparator policy (`FIXED`) selects one declared baseline before
  evaluation. The legacy same-test RMSE selection remains the production default
  and is reported as an uncalibrated audit reference.
- The three interval-controlled claim labels are accepted by the ledger,
  contract, programme, status and memory paths. An unknown label is refused.
- A block-bootstrap p-value below its 2/B resolution limit fails closed.
- Large confirmation panels no longer use a saturated sketch to claim zero
  overlap. Exact keys are used when available; a large panel without exact keys
  is unresolved and blocks reuse. A disjoint date range still proves zero.
- The calibration harness now declares six controls, keeps truth outside the
  engine, preserves one output per assignment, and requires an explicit job
  count before dispatch. No main calibration was run.

The implementation register and readiness assessment in that directory list
the remaining W3/W4 findings. Reduced, full, real and forward studies remain
blocked. The predictive-only restriction is unchanged. Phase B still needs a
separate owner decision.

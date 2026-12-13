# Pre-Phase B corrective progress log

Start: 13 December 2026. Branch `main`. Source at start: `b7536eb`.
Audited source: `ec33ce8`. Audit package: `e762a07`. The audit directory and its
`evidence/checks.py` are unchanged.

Working rule: reproduce first, then repair, then add an independent assertion.
The audit script is a measurement catalogue. Its exit code is not a scientific
pass. The 516-test audit run and the earlier 2,583-test Phase A run stay
separate evidence sets.

## Step 00 — baseline and scope

Commands from the repository root on `b7536eb`:

```text
git status --short --branch          -> main...origin/main, clean except audit work
git rev-parse HEAD                   -> b7536eb
git diff --stat ec33ce8..HEAD        -> 9 files, audit package and Phase A closeout
python -m src.research.offline_checks --inventory   -> pass, 176 reviewed modules
python -Bu reports/independent_system_audit/evidence/checks.py -> exit 0
```

The audit script printed these observations at the baseline. A non-zero problem
appears as an observation, not as a failing assertion:

| Observation | Baseline result | Meaning |
|---|---|---|
| Three V005 interval labels | `CONFIRMATION_STATUS` | Writer and validator refused labels the claim module can emit (finding 22). |
| Large-panel overlap | 50,001 keys gave containment 1.0 from a saturated sketch; a 50,000 subset gave 0.0 from a span fallback (finding 23). | The sketch could not adjudicate large panels. |
| Lag-two null | 543/2,000 raw two-sided rejections at T=60; lag-one diagnostic near zero (finding 14). | EWC is not validated under this dependence. |
| Fold parameters | `[1.0, 1.0, 1.0, 1.0]` for four declared alphas (finding 18). | The V002 engine discarded `per_fold`. |
| HAC/block feasibility | 78 test days, 26 paired periods, `STRUCTURALLY_FEASIBLE_POWER_UNRESOLVED` (finding 20). | The 24-period paired floor admitted a 26-pair design. |
| Rank dependence | Same IC with and without the common factor (finding 40). | The old panel test used an equal additive shift. |
| Comparator | Lowest same-test RMSE chosen, warning only (finding 12). | No predeclared comparator route. |

After the repairs, the same immutable audit script prints:

| Observation | After result | Reading |
|---|---|---|
| Three V005 interval labels | `accepted` for all three | The writer and validator now agree with the claim module. |
| Large-panel overlap | 1.0 with `SIGNATURE_UNCERTAIN, resolved: false`; the subset gives 1.0 with `SIGNATURE_CANDIDATE_CONTAINS_EXACT, resolved: false` | No sketch claim. An unresolved pair blocks reuse. |
| Lag-two null | Still 543/2,000 raw rejections; lag-one gate still blind | Unchanged method. The test now locks the failure; EWC is restricted. |
| Fold alpha | `_tune` still prints `[1.0, 1.0, 1.0, 1.0]`; `same forecasts as fixed` is now `False` | The script calls the internal tuner directly. The engine now uses the declared vector, so its predictions differ from the fixed-parameter fit. |
| HAC/block feasibility | `STRUCTURALLY_INCAPABLE` | The 26-pair design is refused. |

`checks.py` is preserved as the audit wrote it. Its `_tune` line measures the
internal tuner, not the engine's declared-vector path. The independent expected
value for that path is in `test_whetstone_v2`.

Scope decision: Steps 01–05, 11 and 12 are in this pass. Steps 06–10 are
deferred by the plan's own destination table. They are required for reduced,
full, real or programme/selection claims, not for an isolated synthetic method
calibration. The proposed first study is one-day, fixed-policy, cross-sectional,
predictive-only, with a frozen simple comparator and synthetic EXP999 fixtures.
No real data, provider, confirmation access, trade or economic verdict is in
scope. Findings 13–14 and 41 (W6) stay conditional future work.

## Repairs and evidence

### Step 01 — scientific states end to end (findings 22, 37, 39)

- `claims.STATUSES` is the canonical vocabulary. `ledger.write_confirmation`,
  the `LAB_CONFIRMATION_V003` and exposure enums, `programme.record_confirmation`,
  `campaign.status` and `memory.confirmation_record` now consume it.
- Memory mappings are explicit: point-only support is `SUPPORTED`; evidence
  against the declared magnitude is `UNINFORMATIVE` with
  `DECLARED_MAGNITUDE_NOT_SUPPORTED`; an uncertain magnitude is `UNRESOLVED`
  with `MAGNITUDE_UNCERTAIN`. None is `CONFIRMED`.
- An unknown label raises `MEMORY_CONFIRMATION_STATUS`; it can no longer fall
  into `OPERATIONAL_FAILURE` by default.
- Tests: `test_claim_grade_v1.ConfirmationVocabularyTests`,
  `test_memory_record_v2.OutcomeTests`, `test_status_rederivation_v1`.
- Limit: the Forge Hall badge layout was not changed or browser-reviewed. Raw
  detail remains available.

### Step 02 — truth before gates (findings 38, 40)

- `tools/calibrate_campaign.py` now declares six controls. The sixth,
  `contaminated_measurement`, keeps the target mechanism but replaces the
  observable proxy with noise.
- `TRUTH` is declared outside the engine. Unknown, excluded, not applicable and
  not tested are separate states.
- Each assignment returns one record. It contains the seed, generator version,
  truth, gate reachability, confirmation status and a list with one entry per
  experiment: identity, parent, stage classifications, stop reason and Whetstone
  metrics. A raised exception returns a `FATAL_ERROR` row with the same
  assignment identity. It does not disappear from the denominator.
- `--dry-run` prints the job count and truth table without dispatch. A real run
  needs `--approve-jobs` equal to the computed count and a new output path.
- The demo accepts `contaminated=True` without changing its default bytes.
- Tests: `test_lab_v1.test_calibration_plan_is_counted_before_dispatch`,
  `test_calibration_assignment_keeps_each_experiment_and_a_fatal_failure`,
  `test_contaminated_measurement_reaches_no_candidate`.
- A heterogeneous panel generator test now checks positive cross-sectional rank
  dependence, exact invariance to a common date shift, and a null association
  from independent feature and target factors.
- Limit: no main calibration was run. There is no independent net-viability
  oracle; economic controls are excluded from the proposed scope.

### Step 03 — clocks, folds and inference capacity (findings 15, 20, 21)

- `feasibility.PAIRED_MINIMUM_PERIODS` is now the 36-period classification floor,
  not 24. The descriptive 24-period floor in `inference_v2` is unchanged.
- A 250-day, 3-day confirmation has 78 test days and 26 paired periods. HAC and
  block primary methods now refuse it. A 36-pair design remains feasible.
- Boundary tests cover 23, 24, 35 and 36 paired dates and the 78/26 case.
- Limit: a complete licensed-shape multi-entity contract panel is still absent.

### Step 04 — fitting and comparator selection (findings 12, 18)

- The engine version is `WHETSTONE_V004`. A V003 run with a `per_fold` vector
  silently used the global parameters, so the same input bytes had a different
  scientific meaning. Old results and plans remain byte-checkable under their
  own version. A rerun under V004 is refused with `ENGINE_VERSION_CHANGED`; it
  is never reported as a generic reproduction mismatch.
- `engine_v2._fold_parameters` uses a declared `per_fold` vector verbatim. It
  records the parameter basis, realised parameters and training cutoff. Internal
  tuning runs only when no vector is supplied.
- A spec that declares both `per_fold` and `tuning` is refused with
  `MODEL_SELECTION_AMBIGUOUS`.
- Confirmation refuses a selection-stage `per_fold` vector with
  `CONFIRMATION_PER_FOLD_UNSUPPORTED`. The confirmation fold schedule is
  different, and no frozen rule maps one vector to the other. A selection run
  that uses the declared tuning procedure still retunes confirmation and records
  that vector for the confirmation folds.
- `metrics.baseline_selection: FIXED` with `primary_baseline` selects a
  deployable comparator before evaluation. The same-test RMSE winner is still
  reported as an audit reference. The legacy default is unchanged and remains
  flagged as uncalibrated.
- Simple-baseline viability is now `POSITIVE_RANK_IC_DESCRIPTIVE`, not a
  supported claim.
- Tests: `test_whetstone_v2.test_a_per_fold_parameter_vector_is_used_verbatim`,
  `test_per_fold_and_internal_tuning_are_ambiguous`,
  `test_confirmation_refuses_a_selection_only_per_fold_vector`,
  `test_rerun_of_a_different_engine_version_is_refused_by_name`,
  `test_a_declared_comparator_is_fixed_before_evaluation`,
  `test_a_fixed_comparator_must_be_in_the_declared_suite`.
- The incremental demo still reaches `EXPLORATORY_CONFIRMED`; its confirmation
  now records `DECLARED_PER_FOLD` parameters.

### Step 05 — scope of statistical claims (findings 11, 14, 19, 29, 30)

- A block-bootstrap p-value below 2/B now returns unresolved. It cannot enter the
  joint claim.
- The AR(2) 0.85 failure is locked by a deterministic test. It is a known
  invalid world for EWC, not a target. Formal EWC claims are restricted pending
  dependence validation.
- Joint `max(p_primary, p_paired)`, missing-component refusal and programme
  spending remain unchanged.
- Limit: a test against an economic margin and calibrated EWC/HAC tails are
  still absent. Formal wording stays at positive prediction.

### Step 09 — exposure identity (finding 23, partial)

- `observation` records `keys_status: EXACT` or `SKETCH_ONLY`.
- Large panels never use a sketch to claim zero overlap. Two sketches, or an
  exact set against a sketch, return `resolved: false` and block reuse. A
  disjoint date range proves zero containment.
- Tests: `test_programme_v1.test_large_panels_are_adjudicated_exactly_or_fail_closed`,
  `test_a_large_panel_cannot_certify_containment`.
- Limit: exact intersection above the key cap still needs manual disjoint
  calendar reservation. Finding 24 (single-writer atomicity) remains open.

## Step 11 — frozen comparison proposal

`reports/pre_phase_b_corrective/PHASE_B_PROPOSAL_V001.md` is the versioned
proposal. It freezes the reference, corrected comparator policy, one lean
challenger, six controls, development/validation/challenge separation, decision
rules, stop rules and a first-tranche count. It does not execute simulations.

## Step 12 — verification and exit

`reports/pre_phase_b_corrective/READINESS_ASSESSMENT.md` holds the exit table and
the answers to the six Phase A questions. The recommendation is an isolated
synthetic calibration tranche only. Reduced, full, real and forward studies stay
blocked.

Local verification on the corrective tree:

| Check | Result |
|---|---|
| `test_claim_grade_v1`, `test_feasibility_v1`, `test_inference_v2`, `test_whetstone_v2` | 76 tests, OK, 15 s |
| `test_features_population_v1`, `test_pit_provenance_v2`, `test_temper_v2`, `test_programme_v1`, `test_selection_v3` | 98 tests, OK, 59 s |
| `test_status_rederivation_v1`, `test_integration_acceptance_v1`, `test_lab_v1`, `test_contracts_v003`, `test_memory_record_v2`, `test_evidence_v1`, `test_battle_integrity_v3` | 124 tests, OK, 246 s |
| `test_offline_checks.GuardTests` | 7 tests, OK |
| `python -m src.research.offline_checks --inventory` | pass, 176 reviewed modules |
| `git diff --check` | clean |
| `python -m src.research.public_checks` | 545 tests, OK (2 skips), 768 s, on the tree before the audit follow-up |
| `tools/guarded_shards.py --jobs 4` | delegated to the exact-SHA hosted workflow; local focused and guard runs above |

The full offline suite was not repeated locally in this pass. The hosted
`Offline verification` workflow ran the guarded shards on the exact commit. A
CI result for a different SHA does not close this record. The earlier 2,583-test
Phase A run stays a separate evidence set.

Exact-SHA record:

| Item | Value |
|---|---|
| First implementation commit | `0251527` |
| Corrected implementation commit | `13045cc` |
| Offline verification | [run 49122816252](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49122816252), ubuntu-latest success, windows-latest success |
| Public synthetic checks | [run 49122816241](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49122816241), success |
| Local public checks | 545 tests, OK (2 skips), 768 s |
| Local focused checks | 76 + 98 + 124 tests, all OK; GuardTests 7, OK |
| Inventory and diff | pass; `git diff --check` clean |

The second commit closes the independent audit findings: exact panel identity
for sketch-only exposure, exact keys before a date shortcut, confirmation
refusal for a selection-only `per_fold` vector, evidence and Jev acceptance of
the three interval states, and per-experiment harness records. CI passed on
`13045cc`. Any later report-only commit does not change the tested code.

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

## Review follow-up

Source reviewed: `76877db` (implementation `13045cc`). This section records the
three findings F1–F3 in the owner's review plan. Rule followed: reproduce first,
repair second, add an independent assertion third. No Phase B run, real data,
provider, confirmation panel, Battle action or trading occurred.

### F2 — overlap bounds (first)

- Reproduction: an exact 50,000-key panel with one key absent from a
  50,001-key sketch returned `containment 0.0, resolved true`. At that fill,
  almost every passing key is a false positive, so one excluded key cannot
  clear a panel.
- Repair: `overlap` returns `containment_lower` and `containment_upper`;
  `resolved` requires equality. Exact against sketch gives lower 0 and upper
  `(n − m) / n` under `SIGNATURE_UPPER_BOUND`. `may_reuse` uses the upper bound;
  `proven_disjoint` requires zero. Both adaptive sites migrated. A date proof
  needs a gap of at least the declared horizon in calendar days.
  `register_run` and `access_confirmation` carry the horizon; access also needs
  `containment_lower >= 0.9` and identical panel bytes when keys are absent.
- Probe: 200 constructions with 90% true containment cleared 0. The 50,001-key
  one-excluded-key construction is blocked. An AST test refuses a direct
  `containment` read in `src/` or `tools/`.
- Audit check observation: `checks.py` printed `overlap 50001 50001` with
  `containment 1.0`, `containment_upper 1.0`, `resolved False` and
  `basis SIGNATURE_UNCERTAIN`, and `overlap 50000 0` with
  `containment_upper 1.0`, `resolved False` and `missing_keys 0`. Large panels
  stay unresolved.
- Limit: a sketch is bound-only. Real independent panels above the cap still
  need a manual disjoint calendar reservation or a future exact sorted-merge
  store (audit step 09.2). That store is not built.
- Tests: `test_programme_v1` overlap cases, `test_adaptive_dimensions_v1`
  replication and confirmation overlap refusals.

### F3 — contamination and positive control

- Reproduction: contaminated mode replaced only experiment A with the
  `noise` column, which is half the signal. The clean incremental twin found no
  candidate on seeds 2026121200–05, so the old test had no contrast.
- Repair: contaminated mode adds one independent proxy per experiment, drawn
  from `random.Random(f"{seed}:invalid:{entity}:{name}")`. Crucible and all
  Whetstone specs use those columns. Shared columns stay byte-identical. The
  clean twin's second incremental weight is 0.2, the generator is
  `LAB_DEMO_M2`, and the control uses 40 entities at signal scale 0.5. No gate,
  threshold, floor or estimator changed.
- Engineering diagnostic (seeds 2026121300–1307, clean incremental): candidates
  1, 1, 1, 0, 1, 2, 2, 1. Reach is 7 of 8 (87.5%), above the predeclared 80%
target. Contaminated seeds 2026121300–1303: 0, 0, 0, 0 candidates.
- Per-experiment detail, seed 2026121300 (clean | contaminated): EXP-A
  NO_INCREMENTAL_SKILL, mean IC 0.420, EWC p 2.7e-7, paired p 0.372 |
  ASSOCIATION_NOT_SUPPORTED. EXP-B INCREMENTAL_SKILL_SUPPORTED, mean IC 0.419,
  EWC p 9.3e-8, paired p 0.0030 | ASSOCIATION_NOT_SUPPORTED. EXP-C
  UNRESOLVED_INSUFFICIENT_PERIODS, mean IC 0.108, EWC p 3.5e-4 |
  ASSOCIATION_NOT_SUPPORTED. Seed 2026121301 has the same pattern (EXP-B mean IC
  0.420, paired p 0.0106; contaminated all unsupported). The clean candidate is
  EXP-B, not a cross-experiment join.
- Paired test: seeds 2026121300 and 2026121301. The clean twin has a candidate;
  the contaminated twin has none; every shared column is byte-identical.
- Harness: `trial()` passes `policy="FIXED"` and records it. `_gates` is now a
  per-experiment chain. `any_stage_reached` is diagnostic only. A hand-built
  summary with A passing Crucible only and B passing Whetstone only has
  `chain: false`.
- Truth: `contaminated_measurement.observable_proxy` is
  `INVALID_ALL_EXPERIMENTS`.
- Dry run: `--pairs 2` produced 12 jobs, `policy FIXED`, six controls and
  `generator_version LAB_DEMO_M2`. No assignment ran.
- Limit: the positive control is an integration check, not a power estimate.
  The reach rate uses engineering seeds only.

### F1 — executable runner and proposal V002

- Added `src/research/lab_v1/calibration_worlds.py`
  (`CALIBRATION_WORLDS_V001`): N0, N1, N2, P1, P2, X1 panels, D1/D2 IC series,
  the Moran expectation and a conditional P1 truth for coverage.
- Added `tools/calibrate_isolated.py`: method and stage layers, R0/C1/L1 arms,
  deterministic partition seeds, a frozen challenge seed file, one-open
  challenge marker, a 1,000-assignment throughput gate, an independent refit
  check, `FATAL_ERROR` rows and a reconciliation line.
- Added `tools/calibration_report.py`: JSONL only, Clopper–Pearson intervals,
  all-assignment and conditional coverage, fatal rows counted, and the
  predeclared `SUPPORTED_FOR_FORMAL_USE` / `DIAGNOSTIC_ONLY` decision.
- Engineering stage smoke: one P1 assignment, three arms, 13.75 s serial. EWC
  primary p 2.96e-10; paired p 0.293; mean IC 0.514; conditional truth 0.512
  inside the 95% interval [0.4906, 0.5384]. This is a mechanics check, not a
  calibration result.
- Acceptance dispatch: 20 P1 engineering assignments, 60 rows, 0 fatal, 6.58 s
  per assignment serial, plan hash
  `e9500a54194779029eddb3de5bd46c4bf2e804bfec26b4bb59ac55a5c82dfd10`, exact
  reconciliation. All-assignment coverage: R0 0.85, C1 0.85, L1 0.95 over 20
  draws. The report labels every arm `DIAGNOSTIC_ONLY` because fewer than 4,000
  draws and C1/R0 coverage is below .93. That is the intended fail-closed
  reading, not a pass. No threshold moved.
- Proposal: `PHASE_B_PROPOSAL_V002.md` supersedes V001. V001 is unchanged.
  Counts are 29,200 method assignments and 18,600 stage assignments, zero
  reduced and zero full campaigns. Challenge seed hash is
  `ad673cd553878a7d3d1e640eb523fa6701e320f3abff660bbb2bc4993cb29acb`.
- Limit: no development, validation or challenge partition ran. Runtime for the
  full tranche is unknown until a gate report exists. EWC remains diagnostic
  under unvalidated dependence.
- Tests: `test_calibration_worlds_v1`, `test_calibrate_isolated_v1`.

### Audit fixups

An independent audit of the follow-up found four worthwhile defects. All were
reproduced before repair.

- F2 identity: two exact panels with different keys and the same dataset hash
  returned a resolved 1.0 from the dataset shortcut. Exact keys now decide
  before the dataset hash, and confirmation access needs full exact-key
  containment or identical panel bytes. A panel 7,999/8,000 contained is now
  refused, while a byte-copy with the same keys still passes. Test:
  `test_two_exact_panels_sharing_a_dataset_hash_are_measured`.
- F1 gate: the gate compared the dispatched plan hash, which includes the
  count and output path, so a 1,000-run gate could never approve a larger run.
  It now compares `gate_sha256` over the study only and checks the gate count,
  exact reconciliation and timing fields. Engineering runs are capped at 100.
- F1 challenge: the one-open marker was written before the gate, so a failed
  gate consumed the challenge. The marker is written after the checks with an
exclusive create. Tests: `test_a_failed_gate_does_not_consume_the_challenge`,
  `test_a_completed_gate_report_matches_the_study`.
- F1 report: the method layer stored `size` as a tuple and crashed at the
  planned draw count; absent paired and joint tests were reported as zero
  failures. Both are repaired and the method log has its own test. Coverage is
  now declared only for P1 and X1, as V002 states.
- Remaining limit: the refit checks the declared fold alpha and the slope sign,
  not a full coefficient vector, because the frozen engine exposes alpha only.

Commit: the review-follow-up commits end at `d9393d5` (F2 `5ff8f96`, F3
`bdebe81`, F1 `75435e9`, audit fixups `d9393d5`). Hosted evidence on `d9393d5`:
Offline verification run
[49139983671](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49139983671)
succeeded on ubuntu-latest and windows-latest; Public synthetic checks run
[49139983569](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49139983569)
succeeded. A later report-only commit records this and changes no tested code.

# Pre-Phase B review follow-up: implementation plan

Date: 13 December 2026. Source reviewed: `76877db` (implementation `13045cc`).
Status: **PLAN ONLY. No code changed, no calibration run, no spend authorised.**

An independent review of the corrective pass found three defects that must be
closed before the owner can approve `PHASE_B_PROPOSAL_V001.md`. The pass is
otherwise sound: CI runs 49122816252 and 49122816241 are green on `13045cc`, and
the register's OPEN and DEFERRED rows stand. This plan does not reopen them.

| # | Defect | Severity | Blocks |
|---|---|---|---|
| F1 | The frozen proposal cannot be executed by any tool in the repository | High | Approval of the 40,000-replication tranche |
| F2 | `programme.overlap` returns a resolved zero from a single sketch-excluded key | High (fail-open) | Any programme reuse or adaptive independence claim above the key cap |
| F3 | The contaminated-measurement control is predictive, and the clean positive control has no power at harness settings | Medium | Any stage-reachability reading from `calibrate_campaign.py` |

**Recommended order: F2 → F3 → F1.** F2 is small and independent. F3 repairs the
campaign harness that F1's proposal cites for integration checks. F1 is the
largest and ends with a new proposal version that cites both.

## Rules for the implementing agent

- Follow `AGENTS.md`. Synthetic EXP999 fixtures in temporary directories only.
  No real data, provider, confirmation panel, Battle or owner-only action.
- **Do not run the main calibration.** Engineering diagnostics may use at most
  100 assignments per world and only seeds from a dedicated `ENGINEERING`
  namespace. Never draw from the development, validation or challenge seed
  namespaces during engineering.
- Reproduce first. Commit a failing test (or record the failing output in the
  progress log) before each repair.
- Do not change a threshold, floor, estimator, PBO minimum or production
  default to make a test pass. Generator signal strength may be set in
  development (F3 step 5) and must be frozen before validation.
- `PHASE_B_PROPOSAL_V001.md` and the audit directory are immutable. Amendments go
  into a new `PHASE_B_PROPOSAL_V002.md`.
- Log each step in `PROGRESS_LOG.md` under a new heading "Review follow-up":
  source SHA, finding, failing reproduction, files, resolution, tests and counts,
  remaining limit and commit. Register every new test in
  `tests/offline_inventory.json`.

---

## F2 · Overlap must not clear a panel from one excluded key

### Evidence

`src/research/lab_v1/programme.py:296-300`. When an exact panel (≤ 50,000 keys)
is compared with a sketch-only panel (> 50,000 keys), one key absent from the
Bloom signature returns `{"containment": 0.0, "resolved": True}`.

At 50,001 keys the signature's bit fill is 0.99994. In a probe, 126 of 200
exact panels that were 90% contained in a registered 50,001-key panel came back
as resolved zero, usually with `missing_keys: 1`.

Three call sites act on that value:

| Caller | Rule | Effect of the defect |
|---|---|---|
| `programme._blocking_overlap` (`:391`) | block when `containment >= 0.9` | A 90%+ reused panel registers as new |
| `adaptive.py:468` | refuse unless `containment == 0.0` | A sliced parent passes as an independent replication |
| `adaptive.py:561` | refuse unless `containment == 0.0` | A child dataset sharing protected rows passes |

`access_confirmation` (`:485`) is safe because it already requires identical
`panel_sha256` whenever the pair is unresolved.

### What is mathematically allowed

A Bloom signature has no false negatives. With `n` exact keys, `m` of them
provably absent and `n ≤ |sketch|`, the true containment `c` satisfies
`0 ≤ c ≤ (n − m) / n`. The upper bound is sound, but the lower bound stays at
zero because passing keys can be false positives, and at this fill almost all
of them are. Therefore:

- "Below the reuse threshold" is proven when the upper bound is below 0.9.
- "Disjoint" is proven only when `m == n`.
- "Same panel" is never proven by the sketch.

### Steps

1. **Failing tests first** in `tests/test_programme_v1.py`. Build keys
   deterministically, so the SHA-256 positions and the result are fixed:
   - `test_one_excluded_key_cannot_clear_a_contained_panel`: an exact panel of
     45,000 keys from a 50,001-key sketch panel plus 5,000 new keys. Pick the
     construction so that at least one new key is excluded, and assert that in
     the test. Expect: not proven disjoint, and the upper bound ≥ 0.9 blocks reuse.
   - `test_sketch_upper_bound_is_sound`: 200 seeded constructions with true
     containment spread over [0, 1]. Assert `true ≤ upper` in every case.
   - `test_all_excluded_keys_prove_disjoint`: an exact panel whose keys are all
     excluded resolves to zero.
   - Reuse boundary: constructed `m` giving upper bounds of 0.89 and 0.91. The
     first registers; the second is blocked.
   - Adaptive: a replication child that is 95% contained in a sketch-only
     parent is refused with `ADAPTIVE_REPLICATION_OVERLAPS_PARENT`, and the same
     for `ADAPTIVE_CONFIRMATION_OVERLAP`.
2. **Return bounds, not one number.** Every return path of `overlap()` gains
   `containment_lower` and `containment_upper`, plus `resolved = (lower == upper)`.
   - Exact keys: both bounds equal the measured value.
   - Identical `panel_sha256`: both 1.0.
   - Disjoint date range: both 0.0 (see step 5).
   - Exact against sketch: lower 0.0, upper `(n − m) / n`.
   - Sketch against sketch, `DATASET_SHA256_UNCERTAIN` and `UNMEASURED`:
     lower 0.0, upper 1.0.

   Keep the existing `containment` key equal to the **upper** bound. That is
   the conservative value for the two blocking callers. Remove the
   `SIGNATURE_EXCLUDES_EXACT` basis and use `SIGNATURE_UPPER_BOUND`.
3. **Add two helpers to `programme.py` and migrate every caller.**
   - `may_reuse(found, threshold=OVERLAP)` is true when
     `found["containment_upper"] < threshold`.
   - `proven_disjoint(found)` is true when `found["containment_upper"] == 0.0`.
   - `_blocking_overlap` uses `not may_reuse(...)`. Both adaptive sites use
     `proven_disjoint(...)`. `access_confirmation` keeps its current
     `panel_sha256` rule and additionally requires `containment_lower >= OVERLAP`.
   - Run `grep -rn "overlap(" src tools` and migrate every reader. No caller may
     read `containment` directly afterwards. Add a test that fails if one does,
     for example by scanning the source with `ast` in the inventory style.
4. **Do not change `_signature` or `observation` bytes.** Stored exposures
   already hold signatures. The weak hash positions (shifts 0, 7, 13 of one
   64-bit value) matter less once the sketch is never used as proof. Record that
   as a known limit rather than migrating stored state.
5. **Date-disjoint is not label-independent for horizons above one.** Add an
   optional `horizon_days` argument to `overlap()`, defaulting to 1. A
   date-range proof requires a gap of at least `horizon_days` calendar days
   between ranges (calendar days are conservative against market days).
   Otherwise fall through to the key and sketch paths. Callers that know the
   declared horizon pass it. Test with a 5-day horizon and panels separated by
   2 days: not proven disjoint.
6. **Operational consequence, written down.** At the cap, the upper bound is
   about 1 for almost any large comparison, so exact-against-sketch pairs will
   nearly always block. That is the intended fail-closed behaviour. Update
   register row 23: "PARTIAL → sketch is bound-only; real panels above the cap
   need manual disjoint calendar reservation or a future exact sorted-merge
   store (audit step 09.2)". Do not build that store in this pass.

### Accept

```text
python -m unittest tests.test_programme_v1 tests.test_adaptive_v1 tests.test_adaptive_dimensions_v1 -v
python -Bu reports/independent_system_audit/evidence/checks.py   # observation only; record the new output
```

The audit script's large-panel lines must still print unresolved. The probe
"90%-contained panels cleared" must be 0/200; port the probe into the
soundness test from step 1.

---

## F3 · Make the contamination control invalid and the positive control capable

### Evidence

From `src/research/lab_v1/__main__.py:95-125` and `:200-225`:

- In incremental mode the target is
  `0.008 · signal_scale · (signal[d] + 0.5 · noise[d]) + ε`. The column named
  `noise` is **half the signal**.
- `contaminated=True` changes only experiment A, to `features = ["noise"]`, a
  predictive column.
- Experiment B keeps `["x1_b", "noise"]` with `x1_b = 0.6·signal + 0.4·noise`.
  Experiment C keeps `x1_weak = 0.05·signal + 0.95·noise`, which is strongly
  predictive in incremental mode. Crucible still tests `x1`.
- So `TRUTH["contaminated_measurement"] = NO_MEASURED_ASSOCIATION` is false for
  every experiment.
- At the harness settings (16 entities, signal 0.1, incremental), the **clean**
  twin produced 0 candidates on seeds 2026121200–05, identical to the
  contaminated twin. `test_contaminated_measurement_reaches_no_candidate`
  therefore passes without contrast.
- Likely cause, to confirm in step 4 below: the incremental baseline menu
  includes `EQUAL_WEIGHT_COMPOSITE` of `[x1, noise]`, which nearly matches the
  true `x1 + 0.5·noise`. The model's paired increment is then about zero, and
  every experiment stops with `NO_INCREMENTAL_SKILL`.
- Separately, `trial()` runs the demo with its default `ADAPTIVE_UCB1` policy,
  while the proposal requires fixed order. `_gates` aggregates with `any()`
  across experiments, so A passing Crucible and B passing Whetstone looks like
  one candidate that passed both.

### Steps

1. **Failing generator-truth test** (`tests/test_lab_v1.py`): for each harness
   control, derive the population correlation between every declared decision
   column of every spec and the target directly from the generator equations,
   not from the engine. For `contaminated_measurement`, assert that all are
   zero. This fails today.
2. **Build an invalid proxy that never enters the target.** When
   `contaminated=True` only:
   - Add one independent column per experiment (`proxy_invalid_a`, `_b`, `_c`
     and `proxy_invalid_x{i}`). Use distinct columns so that identical specs do
     not trip clone refusal.
   - Draw them from a separate stream, `random.Random(f"{seed}:invalid:{entity}")`,
     so every existing column is byte-identical to the clean twin.
   - Point every Whetstone spec's `features` and Crucible's `predictors` and
     `primary` at these columns.
   - With `contaminated=False`, the demo's default bytes must not change.
3. **Column-role guard.** A test asserts that in contaminated mode no spec in
   the written manifest names `signal`, `signal_rev`, `x1`, `x1_b`, `x1_weak`,
   `noise` or `f*` as a decision input. Confirm and record that Temper's
   `signal` is the handoff's prior-period model prediction
   (`handoff.py:95-105`, `driver.py:723`), not the latent column.
4. **Diagnose the positive control.** Use ≤ 100 `ENGINEERING` seeds with the new
   per-experiment records. Tabulate for each experiment: stop reason, paired
   comparator, `rmse_selected_comparator`, paired mean and p, primary IC and p.
   Confirm or refute the `EQUAL_WEIGHT_COMPOSITE` explanation and record the
   table in the progress log.
5. **Set the generator so the clean twin can pass, in development only.**
   - Predeclare a reach target before looking: the clean `incremental_positive`
     twin reaches a candidate in at least 80% of engineering seeds.
   - Allowed levers: `signal_scale`, `entities`, and the generator's
     incremental structure, for example making the second feature's weight
     unequal so that an equal-weight composite is not near-oracle.
   - Not allowed: removing a baseline from the menu, changing any gate,
     threshold, floor or estimator, or changing the comparator rule.
   - Freeze the chosen values in `CONTROLS` and bump `GENERATOR_VERSION` to
     `LAB_DEMO_M2`. If no allowed setting reaches 80% within 2× the current
     per-assignment runtime, stop and report that instead of loosening.
6. **Paired, discriminating test.** Replace
   `test_contaminated_measurement_reaches_no_candidate` with
   `test_contamination_removes_a_candidate_the_clean_twin_finds`. On two fixed
   seeds taken from the engineering namespace, the clean twin has at least one
   candidate and the contaminated twin has none. Assert byte equality of the
   shared columns between the twins. Keep it to two seeds (about 15 s each);
   mark it slow in the inventory if the suite's budget requires.
7. **Harness policy and per-candidate join** (`tools/calibrate_campaign.py`):
   - Pass `policy="FIXED"` in `trial()` and record `policy` in the plan and in
     every row.
   - Replace `_gates` with a per-experiment chain: Crucible, Whetstone,
     candidate, PBO, sensitivity, eligible and confirmed, all for the **same**
     experiment ID. A world "reaches" a gate only if one experiment's chain
     does. Keep the old `any()` values as `any_stage_reached` for diagnostics
     only.
   - Test with a hand-built summary where A passes Crucible only and B passes
     Whetstone only. The chain must be false.
8. **Update truth.** `TRUTH["contaminated_measurement"]` gets
   `observable_proxy: INVALID_ALL_EXPERIMENTS`. Re-run `--dry-run` and record
   the new plan JSON.

### Accept

```text
python -m unittest tests.test_lab_v1 tests.test_integration_acceptance_v1 -v
python tools/calibrate_campaign.py --pairs 2 --output <tmp> --dry-run
```

Also record the engineering diagnostic table from step 4 and the reach rate from
step 5 in the progress log. The integration acceptance test must still pass
unchanged. If it depends on demo bytes, step 2 has broken the "default bytes
unchanged" rule.

---

## F1 · Build the runner the proposal describes, and amend the proposal to match it

### Evidence

`PHASE_B_PROPOSAL_V001.md` freezes 8 worlds (N0, N1, N2, P1, P2, X1, D1, D2),
three arms (R0 same-test RMSE with EWC, C1 FIXED `PERSISTENCE` with EWC, L1
FIXED with HAC), fixed order, coverage against a true effect, and a 50/25/25
development/validation/challenge split.

`tools/calibrate_campaign.py` instead runs six demo controls through the full
campaign with an adaptive policy. It has no arms, no N1/N2/D1/D2 generators,
no numeric truth (so coverage is incomputable) and no partitions. The N2
generator exists only inside `test_inference_v2`. No other runner exists.
`--approve-jobs` therefore approves a different study.

V001 also leaves "HAC(1)" ambiguous. `inference_v2.hac_fixed_b` refuses below
250 periods and is never admitted to classification. Whetstone's `HAC` route is
the older `_hac_mean(ics, lags)` (`engine_v2.py:551`). L1 must name the latter
explicitly, and label it an unvalidated comparator.

### Design

Two layers, one tool:

| Layer | Worlds | Engine path | Estimands |
|---|---|---|---|
| **Method** (vectorised, no fitting) | N0, N2, D1, D2 | IC series straight into `inference_v2.ewc_t_statistics` / `ewc_mean`, and Whetstone's `_hac_mean(·, 1)` | Raw size of EWC and HAC(1) at T = 78 (1-day) and T = 39 (2-day sensitivity) |
| **Stage** (real Whetstone path) | N0-panel, P1, P2, X1 | `whetstone_v1.engine_v2.evaluate` once per arm (R0, C1, L1) on the same panel file | Primary size, paired size, joint size (`claims.joint_p_value`), power, all-assignment and conditional coverage, comparator receipt |

N1 (common additive shift) is a deterministic invariance test, not a
replication block: identical IC series to N0 on the same innovations.

Campaign stage reachability (Crucible → Temper → confirmation) stays in the
repaired `calibrate_campaign.py` from F3, as a labelled integration check that
makes no claim and is not counted in the tranche.

### World equations

These are proposed for V002 and need owner approval before validation. Each
date has `n` entities with a cross-section that is i.i.d. unless stated.

- **N0** — `x ~ N(0,1)`, `y ~ N(0,1)` independent. True IC 0.
- **N2** — factor loadings `β_i, γ_i ~ U(0.2, 1)`. Independent AR(1) 0.5
  feature and target factors, persistent AR(1) 0.5 entity residuals scaled to
  unit variance (moved from `test_inference_v2`). True IC 0.
- **D1 / D2** — method layer only. The IC series is AR(1) with φ = 0.6 (D1), or
  AR(2) with `X_t = 0.85·X_{t−2} + √(1 − 0.85²)·e_t` (D2). True mean 0. D2 is
  development-only, as in V001.
- **P1 parity** — entity effect `μ_i ~ N(0,1)` fixed over the panel.
  - Target: `y_{i,t} = a·μ_i + e_{i,t}`.
  - Feature: `x_{i,t} = a·μ_i + u_{i,t}`, where `u` and `e` are i.i.d.
    `N(0, σ²)` and independent.
  - PERSISTENCE predicts the entity's last training target, `a·μ_i + e_{i,last}`.
    That is the same distribution as the model's proxy, so the expected
    model-minus-comparator IC is exactly 0.
  - True model IC is the Moran expectation of Spearman's rho for a bivariate
    normal with `ρ = a² / (a² + σ²)`:
    `E[r_s] = 6/(π(n+1)) · [arcsin ρ + (n−2) · arcsin(ρ/2)]`.
- **P2 incremental** — `y = b₁·x₁ + b₂·x₂ + e`, with `x₁` and `x₂` independent,
  `b₂/b₁ = 0.5`, features `[x₁, x₂]` and no entity effect. PERSISTENCE carries no
  information, so the increment is positive. Used for power only. Coverage is
  not claimed here, because the fitted combination is not the oracle.
- **X1 invalid measurement** — latent `s` drives `y`, and the declared feature
  `z` is independent of both. The truth for the measured relation is null; the
  latent is present.

**Why coverage truth is exact in P1 and X1.** These worlds have one feature,
and the transform is a cross-sectional rank. A positive fitted slope therefore
leaves the model's rank prediction equal to the feature's rank, so the true IC
is the analytic value above. The runner refits each fold's model **outside**
the engine on the same training rows to get the slope sign. It then sets
`truth = sign × E[r_s]` and compares the refitted parameters with the engine's
`params_by_fold`. A mismatch is a stop condition (proposal §8).

### Steps

1. **Generators module.** Create `src/research/lab_v1/calibration_worlds.py`
   with pure functions `world(name, seed, *, dates, entities) -> (panel_rows, truth)`
   and `ic_series(name, seed, T, draws) -> ndarray` for the method layer.
   - Truth is a separate dict, never written into the panel file.
   - Include the Moran formula and a `GENERATOR_VERSION = "CALIBRATION_WORLDS_V001"`.
   - Register the module in `tests/offline_inventory.json`.
2. **Generator diagnostics (proposal §4).** Add a `diagnose(name, seed)`
   function returning realised cross-sectional rank covariance, within-group
   dependence, IC lag-1 and lag-2 autocorrelation, and marginal null direction.
   Tests in `tests/test_calibration_worlds_v1.py`:
   - N2 shows positive rank dependence and an unchanged ranking under a common
     shift.
   - N1 gives an IC series identical to N0's.
   - D2's lag-1 autocorrelation is ≈ 0 and lag-2 ≈ 0.85.
   - P1's Monte Carlo paired mean is within 3 SE of 0 over 2,000 draws.
   - P1's Monte Carlo model IC is within 3 SE of the Moran value.
   - X1's feature–target correlation is 0.

   These are generator checks, run with `ENGINEERING` seeds.
3. **Arm specs.** Add `arm_spec(arm, world_meta) -> Whetstone V002 spec`:
   - R0: production default (`SAME_TEST_RMSE`, baselines `[TRAIN_MEAN, PERSISTENCE]`, EWC).
   - C1: `baseline_selection: FIXED`, `primary_baseline: PERSISTENCE`, EWC.
   - L1: as C1 but `ic_inference: {"method": "HAC", "lags": 1}`.
   - All three use RIDGE with one alpha (declare 1.0 in V002), 1-day horizon,
     and folds generated by the existing confirmation-fold code for a 250-date
     panel. Do not hand-code folds. Assert 78 test dates and at least 36 paired
     dates, or refuse the assignment.
   - Test that all three specs validate and differ only in the declared fields.
4. **Runner** `tools/calibrate_isolated.py`, modelled on the existing harness's
   gates:
   - `--layer {method,stage}`, `--world`, `--partition {engineering,development,validation,challenge}`,
     `--count`, `--output`, `--dry-run`, `--approve-jobs N`.
   - Seeds are `int(sha256(f"{GENERATOR_VERSION}|{world}|{partition}|{i}")[:8], 16)`.
     They are deterministic and partition-disjoint by construction.
   - **Challenge** additionally needs `--challenge-seed-file` whose SHA-256
     equals the value frozen in V002. It refuses if any challenge output already
     exists, so it opens once. It also refuses unless a validation report hash
     is supplied.
   - **Stage layer**: write each assignment's panel to a temp CSV, run
     `evaluate` once per arm, and wrap the result into the shape
     `claims.p_value` / `paired_p_value` / `joint_p_value` / `effect_ci` expect.
     Use those functions; do not re-implement them.
   - **Output**: one JSONL row per (assignment, arm) with assignment id, world,
     partition, seed, generator and engine versions, spec SHA, numeric truth,
     arm, IC and paired periods, mean IC, primary p, CI and basis, paired p,
     joint p, classification, chosen and RMSE-selected comparator, engine
     `params_by_fold`, independent refit check, elapsed seconds and peak RSS.
   - Any exception writes a `FATAL_ERROR` row for every arm of that assignment.
   - The first line is the plan, the last line is a reconciliation record
     (expected = written + fatal).
5. **Throughput gate.** A real dispatch above 1,000 assignments refuses unless
   `--gate-report` points to a report from a completed ≤ 1,000-assignment
   development run of the same plan hash. That report must show exact
   reconciliation, per-assignment time, setup time, peak memory per worker and
   contention at the declared worker count.
6. **Report tool** `tools/calibration_report.py`, which reads JSONL only and
   never re-runs anything:
   - Per world, arm and estimand: estimate, Clopper–Pearson 95% interval,
     count, and the V002 band decision (`SUPPORTED_FOR_FORMAL_USE` or
     `DIAGNOSTIC_ONLY`, by proposal §3 rules 1–5).
   - All-assignment and conditional coverage are reported separately.
   - Missing or fatal rows count against the world and are never dropped.
   - Test on a hand-built JSONL with a known answer, including one fatal row
     and one band failure.
7. **Proposal V002** (`reports/pre_phase_b_corrective/PHASE_B_PROPOSAL_V002.md`).
   V001 stays unchanged; V002 states what it supersedes:
   - Layers and the runner by name and source SHA.
   - The world equations above, and L1 defined as Whetstone `_hac_mean` with
     lags 1, an unvalidated comparator.
   - Fixed order made explicit (there is no campaign policy at the stage layer).
   - Coverage only in P1 and X1. Stage reachability moved to the F3 integration
     check.
   - The seed rule and challenge seed-file hash.
   - Counts restated per layer. Suggested starting point for the owner:
     - Method layer: 4 × 7,300. This is cheap; the count is set by the size
       band, not by cost.
     - Stage layer: N0-panel 7,300, P1 7,300, P2 2,000, X1 2,000, each × 3 arms.

     Total cost is driven by the 18,600 stage assignments. Estimate CPU hours
     from the gate report, not in advance.
8. **Wire-up and records.**
   - Update `READINESS_ASSESSMENT.md`. The exit row "Frozen alternatives …"
     goes back to PASS only once V002 and the runner exist, and the
     "Isolated EWC size/power calibration" verdict cites `calibrate_isolated.py`.
   - Add the review findings (F1–F3) to `IMPLEMENTATION_REGISTER.md` as new
     rows R1–R3, with status.
   - Update the `AGENTS.md` pre-Phase B section's harness sentence to name the
     runner that executes the proposal.

### Accept

```text
python -m unittest tests.test_calibration_worlds_v1 tests.test_calibrate_isolated_v1 -v
python tools/calibrate_isolated.py --layer stage --world P1 --partition engineering --count 20 --output <tmp> --dry-run
python tools/calibrate_isolated.py --layer stage --world P1 --partition engineering --count 20 --output <tmp> --approve-jobs 20
python tools/calibration_report.py <tmp>
```

`test_calibrate_isolated_v1` must cover:

- R0, C1 and L1 share predictions and dates and differ only in comparator or
  inference.
- A crash keeps its rows.
- Partitions never share a seed.
- A second challenge open is refused.
- A dispatch over 1,000 without a gate report is refused.
- An independent refit mismatch stops the run.

No development, validation or challenge partition is run in this pass.

---

## Release and stop

After each fix: focused tests, inventory, `git diff --check`, staged-diff review,
one logical commit, then push. After all three, run the corrective pass's
release path (`READINESS_ASSESSMENT.md` §6) plus the new modules. Record hosted
results for the exact final implementation SHA.

**Stop for the owner decision on V002.** The rough engineering estimate is
1 day for F2, 1–2 days for F3 and 3–5 days for F1. Re-estimate after F3 step 4.

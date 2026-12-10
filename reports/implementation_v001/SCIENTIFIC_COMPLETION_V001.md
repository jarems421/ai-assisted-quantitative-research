# Scientific completion: trial accounting, PBO families, inference and campaign budget

**2026-12-10. Branch `completion/scientific-optimisation`, based on `development/operational-v1` (`b993142`). Every result below is synthetic. No market data, model call, order or capital is used.**

This report answers one question: why did the 10-experiment and 50-experiment rehearsals produce 53 and 238 configurations with zero eligible candidates, and what must change before the independent audit?

The short answer is that the zero was mostly an accounting fault, not a scientific refusal. The campaign counted stage executions as if they were competing strategies. It then paired that count with a dispersion measured over a different, much smaller set. The result was not conservative or liberal. It was incoherent, and it moved the verdict by a wide margin in both directions.

Four defects caused it. Each is fixed. The 100-experiment campaign now runs.

## 1. Measurements

I ran the same synthetic generator at three sizes before and after the change. The generator is bimodal by construction: strong signals (annualised Sharpe above 20) and weak signals (annualised Sharpe near 0.1). It cannot test the boundary between pass and fail. It does test the accounting.

| Campaign | Strategies (new count) | Ledger configurations (old count) | Candidates | Eligible before | Eligible after | Confirmation |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 3 | 24 | 2 | 2 | 2 | `CONFIRMED` EXP-A |
| 10 | 10 | 59 | 6 | 0 | 3 | `CONFIRMED` EXP-A |
| 50 | 45 | 241 | 25 | 0 | 1 | `CONFIRMED` EXP-005 |
| 100 | 85 | 461 | 54 | refused (`MAX_STAGE_RUNS`) | 2 | `CONFIRMED` EXP-005 |

The 100-experiment run completed in about 7.5 minutes while two other rehearsals ran in parallel on the same host. That time is indicative, not a benchmark.

### What the old count did

`selection_family_trials` was the sum of every ledger record's `trials`: Crucible runs, Whetstone runs, tuning candidates, every cost variant. For the 50-experiment run that gave 238. Only 45 of those were distinct strategies. The campaign then took `trial_sharpe_sd` from the candidate's PBO group, which held 30 strategies. A count of 238 was paired with a dispersion measured over 30. Neither number describes the same set.

The deflated Sharpe is a function of both. For the best strategy in the 50-experiment run, the same return series gives:

| Convention | N | Dispersion source | DSR | Verdict |
| --- | --- | --- | --- | --- |
| Old campaign convention | 241 | within-family (30 strategies) | 0.728 | refused |
| Cost stress also counted | 90 | selection family | 0.877 | refused |
| **Declared selection family** | **45** | **same 45 strategies** | **0.981** | **eligible** |

The old convention refused every candidate in every campaign. That is why the 10-experiment and 50-experiment rehearsals returned zero. It was not the scientific gate doing its job; it was a count that had no consistent meaning.

The 10-experiment run shows the same effect: EXP-B gives DSR 0.878 under the old convention, 0.918 if cost stress is counted, and 0.994 under the declared selection family.

### Two conventions the count must not hide

The primary count is the strategies that produced a measured return series: 85 of 100 in the largest run. A declared hypothesis that stops at Crucible or Whetstone produced no Sharpe ratio, so it could not be selected. The accounting still records it: `declared_experiments` (100), `not_measured` (15) and, for each candidate, `dsr_at_declared_experiments`. Counting all 100 hypotheses gives EXP-005 a DSR of 0.952 instead of 0.963. No verdict changes, and the conservative number is recorded rather than argued.

Correlated trials: the family is not 85 independent bets. The participation ratio `(sum of eigenvalues)^2 / sum of squared eigenvalues` of the trial return correlation matrix is 4.75 in the 100-experiment run, 4.31 at 50 and 3.74 at 10. A real campaign should expect a value well below its strategy count. The number is descriptive only: using it to lower N would lower the threshold, which is the anti-conservative direction, so the gate keeps the raw count and reports the effective one beside it.

### What was a correct refusal

- The weak strategies never pass under any convention. Their base Sharpe is about 0.006 per day. The deflation needs about 0.8 per day at N=10.
- PBO passed every computed group (0.0 to 0.4). Selection overfitting inside a declared family was not the binding constraint; the deflated Sharpe was.
- Under a pure null, the gate almost never passes. A calibrated test of ten null strategies over 250 periods passes 0 of 40 replications (section 4).
- Raising N lowers the DSR of the same strategy. The same synthetic experiment is measured at N=45 in the 50-experiment campaign and at N=85 in the 100-experiment campaign. Its DSR falls from 0.981 to 0.963. The correction grows with the campaign, which is the intended behaviour.

So the earlier zero was a mixture: correct for the weak majority, wrong for the strong minority.

## 2. R-05: PBO and selection families

R-05 was `FAIL`. The legacy loop still formed one matrix across cost and portfolio variants. The integrated Lab grouped by `portfolio` and `costs` only, so two unrelated mechanisms with the same portfolio rule entered one PBO matrix.

Changes:

1. **The comparison family is declared.** Each experiment carries `comparison_family` in the manifest. It is part of `plan_sha256`. A family is fixed before any result.
2. **A family must be coherent.** `check` refuses a family whose members use different portfolio or cost policies (`COMPARISON_FAMILY_POLICY`). Unrelated mechanisms cannot be pooled by accident, and a family cannot be split after performance is seen.
3. **All completed base variants enter.** A failing variant stays in its group. The screen is not built from winners only.
4. **Candidate-specific screening is enforced.** A candidate needs its own group `PASS`. `FAIL` and `NOT_COMPUTED` block confirmation. The campaign screen is `PASS` only when every candidate group passes.
5. **Degenerate groups refuse.** A group needs two distinct return columns, 30 common dates (6 blocks, at least 5 periods per block) and a non-degenerate matrix. Otherwise it is `NOT_COMPUTED`.
6. **The label is honest.** `LAB_PBO_V003` records `family_basis: DECLARED`, the family name, the common date count and the within-family dispersion. That dispersion is informational; the deflated Sharpe no longer borrows it.

In the demo this changes the science. EXP-C (a different mechanism and a different quantile) used to share a matrix with two trend experiments. It now has its own family, which has one member. One member cannot estimate PBO, so the group is `NOT_COMPUTED` and EXP-C can never borrow a pass. That is the correct outcome.

Verification: `tests/test_pbo_v1.py` (independent split-by-split reference, noise near one half, planted edge), `tests/test_lab_v1.py` grouped-PBO tests, an independent recomputation of the group key and the 30-date rule (`test_pbo_groups_follow_the_declared_family_and_policy`), the family-mismatch refusal, the order-invariance test, and three tamper tests that `status` refuses.

## 3. R-09: dependence-aware inference

R-09 was `PARTIAL`: HAC and block-bootstrap code existed, the campaign used HAC, but nobody had measured whether the test controls its own error rate, and the baseline policy was a default.

Changes:

1. **A campaign must declare a dependence-aware test.** `metrics.ic_inference` must be `HAC` or `BLOCK_BOOTSTRAP`. A silent iid test is refused at `check`. `metrics.baseline` must be declared explicitly.
2. **The bandwidth must cover the target overlap.** A horizon of `h` periods makes consecutive ICs share a target. The contract now requires `hac lags >= h - 1` and `block_length >= h`. The engine also refuses a block longer than the series, and the HAC Bartlett weight now uses the bandwidth that is actually estimated rather than the declared one after truncation.
3. **A short series stays unresolved.** Below 24 IC periods the result is `UNRESOLVED_INSUFFICIENT_PERIODS`. The old threshold was 10, which is far below the point where the test can control its size.
4. **The dependence is recorded.** Every Whetstone result now carries `ic_lag1_autocorrelation` and `ic_effective_periods`.
5. **The size is measured.** `tests/test_inference_calibration_v1.py` measures the rejection rate on an AR(1) series with coefficient 0.6:

| Periods | iid t | HAC (8 lags) |
| --- | --- | --- |
| 60 | 0.33 | 0.14 |
| 250 | — | 0.07 |

The nominal level is 0.05. HAC is anti-conservative at 60 periods and approaches the nominal level as the series grows. That is recorded as a limit, not hidden.

6. **Null and positive controls.** Six independent null panels give 0 significant rank ICs under HAC. A strong signal is detected under HAC and under a circular block bootstrap.

Baseline policy: `TRAIN_MEAN` is the null-skill baseline for a level forecast. `LINEAR` is the baseline when the claim is that the model adds skill over a linear predictor. The campaign requires one of them to be declared, records it, and reports `skill_vs_baseline` against that choice. The readiness file no longer describes the baseline as "the training mean" by default.

## 4. The deflation gate on a known null

A separate test asks whether a candidate can become eligible through the null approximation.

- 40 replications of ten independent null strategies over 250 periods: **0 passed** the 0.95 gate.
- A planted strategy with a true mean of 0.055 per period (about 5.5 Sharpe points above the null) passes under N=10.
- The same planted strategy fails at N=100. The gate rises with the trial count.

This closes the question in the handover: "Can a candidate be eligible through the null approximation?" Under a measured dispersion, no.

## 5. Campaign budget

The review cap was 300 stage runs. The 100-experiment plan reserves 605: 100 × (Crucible + Whetstone + 3 cost runs) + 1 tuning run + 100 final evaluations + 4 confirmation runs. It reserves 516 model fits. The cap was not a scientific limit. It was a bare number, and the same number was reused as the trial count.

The new contract separates five counts:

| Count | Meaning | 100-experiment reservation |
| --- | --- | --- |
| experiments | declared hypotheses | 100 |
| strategies | distinct base Temper configurations | up to 100 |
| stage runs | runner invocations | 605 |
| model fits | Crucible 1 + Whetstone folds × (1 + linear baseline) + tuning candidates × folds | 516 |
| cost stress | higher-cost reruns | 200 |
| tuning configurations | product of each declared grid | 3 |

`check` computes this reservation exactly from the manifest and the specs, and refuses a plan that does not fit its declared budget. A run cannot exceed its own reservation. `rules.max_stage_runs` may now be up to 2000, and `max_model_fits`, `max_tuning_configurations` and `max_cost_stress_runs` are optional extra ceilings. All are in the plan hash, so the owner approves them with the plan.

The 100-experiment run used 513 stage runs against a reservation of 605 and a declared ceiling of 808. There was no mid-run budget stop. The trial count is unchanged by the ceiling. A refused `check` now exits 2, and `check` validates the Crucible spec as well as the other two stages, so an owner cannot approve a plan hash that cannot execute.

## 6. Portfolio realism

The research review asked for drift, turnover, benchmark, capacity and target semantics. The reconciliation:

| Item | State before | Change |
| --- | --- | --- |
| Drift | none; weights restored every period at no cost | `portfolio.hold_mode: DRIFT` holds the position and trades back only at a rebalance. Turnover is measured against the weights actually held. A campaign requires `DRIFT`; a direct backtest may still declare `FIXED_WEIGHTS`. |
| Turnover | one-way at rebalance | unchanged in definition, now against drifted weights, plus `turnover_annualized` |
| Benchmark | none | equal-weight eligible universe with total return, Sharpe, drawdown, mean difference and information ratio. Labelled descriptive, not alpha |
| Capacity | absent | `capacity: UNKNOWN` in every result, with the missing inputs named |
| Target semantics | one string field | `target_semantics` records that the target is the next-period forward total return and the signal is the prior-period prediction applied on the next date |
| Predictive handoff | Whetstone predictions to next-date signal with `available_at` | unchanged; the handoff hash is bound in the plan and re-verified |
| Costs | commission, slippage, daily short borrow | unchanged; still linear, still not an execution model |

Battle keeps its own contract. The Lab freeze after confirmation is unchanged. The Lab does not read a Battle result, and a Battle fault cannot change a confirmation. The interface for the Battle workstream is the confirmed candidate record and the frozen forecast; no new coupling was added.

## 7. Defects found after the first draft and fixed

The independent review of the first draft found five defects. All are fixed and covered by tests.

1. **`check` exited 0 when it refused.** A plan that breached its budget printed `REFUSED` and still returned success, so a CI job could treat it as ready. The CLI now exits 2 on `REFUSED`; `test_check_refuses_before_approval_and_signals_it` checks the code.
2. **`check` did not validate the Crucible spec.** An unknown estimator could be approved into a plan hash and fail after approval. `_load_specs` now validates all three stages before the hash is computed, and a stage error becomes a campaign refusal naming the experiment.
3. **The tuning sensitivity used the campaign-wide tuning count.** A candidate that declared no tuning recorded another experiment's candidates. Each candidate now records its own count and its own `dsr_with_tuning_candidates`.
4. **The budget table first said 604 stage runs and 616 model fits.** The 100-experiment plan reserves 605 and 516. The table and both other documents are corrected.
5. **One sentence compared two campaigns as if it compared one campaign.** It now names the N of each.

## 8. Verification record

Focused suite, Windows, `python -s`, 2026-12-10:

```text
tests.test_lab_v1                               44 tests
tests.test_temper_v1                            16 tests
tests.test_whetstone_v1                         11 tests
tests.test_pbo_v1                                6 tests
tests.test_inference_calibration_v1              8 tests
tests.test_operational_integration_v1            7 tests
tests.test_intelligence_v1                      59 tests
tests.test_pit_dataset_v1                       27 tests
tests.test_docs_index                            6 tests
------------------------------------------------------------
combined                                       184 tests, OK, 215 s
```

`python -s -m src.research.offline_checks --inventory` accepts 127 modules and 756 declared additional tests. `python -s -m src.research.docs_index check` passes with 291 documents. The full guarded offline suite and the public suite are left to the central integration agent, as instructed.

Rehearsals:

| Command | Result |
| --- | --- |
| `demo --out <t>` | 3 of 3 declared measured, 2 eligible, `CONFIRMED`, `FROZEN`, `status VERIFIED` |
| `demo --experiments 10` | 10 of 10 measured, 6 candidates, 3 eligible, `CONFIRMED` EXP-A |
| `demo --experiments 50` | 45 of 50 measured, 25 candidates, 1 eligible, `CONFIRMED` EXP-005 |
| `demo --experiments 100` | 85 of 100 measured, 54 candidates, 2 eligible, `CONFIRMED` EXP-005 |
| `status` on each | `VERIFIED` |
| `tools/campaign_diagnostics.py --run <run>` | reproduces the counts and both DSR conventions |

The documents index must be rebuilt after this file is added: `python -s -m src.research.docs_index build`.

## 10. What is not established

- No real market data, licence or vendor panel is used. Every number above is synthetic.
- The synthetic generator is bimodal. It cannot locate the pass/fail boundary. A calibrated continuous-strength generator is the next step for a real pilot.
- The Deflated Sharpe remains a single-test diagnostic. It does not model dependence between strategies beyond the measured dispersion.
- HAC is anti-conservative below about 120 periods. The campaign now refuses to classify a short series, but a real pilot with short folds will produce unresolved results.
- The PBO estimate uses 6 blocks and 20 splits. It is coarse at 30 to 50 common dates.
- Capacity, market impact, borrow locate and execution are absent. The benchmark is descriptive.
- Two eligible candidates in the 100-experiment run share one synthetic mechanism family. A real campaign must show that its declared families are economically distinct.
- A passing candidate is still not an edge, a forecast or an order.

## 11. Integration requirements

1. Merge `completion/scientific-optimisation` into `development/operational-v1` with a merge commit. Do not squash: `status` binds the plan, not the commit, but the evaluation record names the branch.
2. Accept the schema breaks. `LAB_CAMPAIGN_V001` manifests are refused; the template is now `LAB_CAMPAIGN_V002`. `LAB_PBO_V002` becomes `LAB_PBO_V003` and `LAB_CAMPAIGN_SUMMARY_V002` becomes `LAB_CAMPAIGN_SUMMARY_V003`. No committed run artifact uses the old schemas.
3. Set `comparison_family` on every experiment, and `hold_mode: DRIFT` on every Temper spec. `check` refuses a manifest without them.
4. Declare `budget` ceilings from the reservation printed by `check`. Do not raise `max_stage_runs` without checking the reservation.
5. Rebuild `docs/INDEX.md` and re-run the guarded offline suite in CI.
6. Keep the independent audit's question open: the next check is a real PIT panel (R-01, R-03), not a larger synthetic campaign.

## 12. Reproduction

```sh
python -s -m src.research.lab_v1 demo --out /tmp/lab-3
python -s -m src.research.lab_v1 demo --out /tmp/lab-10 --experiments 10
python -s -m src.research.lab_v1 demo --out /tmp/lab-50 --experiments 50
python -s -m src.research.lab_v1 demo --out /tmp/lab-100 --experiments 100
python -s -m src.research.lab_v1 status --out /tmp/lab-100/run
python -s tools/campaign_diagnostics.py --run /tmp/lab-100/run
python -s -m unittest tests.test_lab_v1 tests.test_temper_v1 tests.test_whetstone_v1 \
  tests.test_pbo_v1 tests.test_inference_calibration_v1
```

`python -s` is required on this Windows host because a user-site package (`glcontext`) sits outside the reviewed runtime. The guard is unchanged.

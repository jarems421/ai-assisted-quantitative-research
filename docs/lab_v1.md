# Lab V001: one bounded campaign with durable accounting

**2026-12-10. IMPLEMENTED OFFLINE; NO ACQUISITION, PROVIDER CALL, ORDER OR AUTHORITY.**

`src/research/lab_v1/` is the operational layer above Crucible, Whetstone and Temper. It adds the four objects the stages did not own: a verified dataset manifest, a complete trial ledger, a declared experiment-selection policy and one campaign record with a confirmation run.

It does not acquire data, call a model, place an order, approve a study or promote a result. It runs only on a dataset the caller already has the right to use.

## Commands

```sh
python -m src.research.lab_v1 doctor
python -m src.research.lab_v1 dataset-build --raw raw.csv --meta meta.json --out data/dataset
python -m src.research.lab_v1 dataset-verify --manifest data/dataset/manifest.json
python -m src.research.lab_v1 dataset-slice --manifest data/dataset/manifest.json --start 2020-01-01 --end 2022-12-31 --out data/selection
python -m src.research.lab_v1 check --manifest campaign.json
python -m src.research.lab_v1 run --manifest campaign.json --out runs/001 --owner "NAME" --confirm <plan_sha256>
python -m src.research.lab_v1 status --out runs/001
python -m src.research.lab_v1 report --out runs/001
python -m src.research.lab_v1 ledger --path runs/001/trials.jsonl --campaign LAB-001
python -m src.research.lab_v1 memory --root .research --text "cost" --tag trend
python -m src.research.lab_v1 demo --out /tmp/lab-demo
```

`check` is read-only and returns the exact `plan_sha256`. `run` refuses any other value. `status` re-reads the ledger and refuses a count mismatch. `report` prints the campaign report.

## Dataset custody

A dataset is one raw file plus one metadata file. The builder reads the metadata, refuses an undeclared licence, validates every row and writes `panel.csv` and `manifest.json` once.

Metadata schema `LAB_DATASET_META_V001`:

```json
{
  "schema": "LAB_DATASET_META_V001",
  "dataset_id": "US-EQUITY-PANEL",
  "version": "001",
  "fixture": "PUBLIC",
  "source": {"kind": "PUBLIC_MARKET", "name": "vendor or file",
             "licence": "exact terms", "received_at": "2026-12-09"},
  "columns": {"date": "date", "entity": "entity", "price": "price", "available_at": "available_at"},
  "universe": {"description": "listed US common stock", "survivorship": "POINT_IN_TIME"},
  "known_defects": ["vendor revision policy unknown"]
}
```

The builder refuses:

- a duplicate `(date, entity)` key;
- a non-finite or non-positive price;
- an `available_at` later than the row date;
- a missing licence, source kind or universe description;
- fewer than 20 rows or fewer than 2 entities.

It does **not** certify the vendor, delisting completeness or restatement policy. Those stay in `universe`, `known_defects` and the licence. A dataset is evidence about bytes, not about the world.

`verify` re-reads every row, not only the hash. It refuses a changed price, a duplicate key, a future availability date, a row outside the declared range, and a range that is narrower or wider than the actual dates. `slice` calls `verify` on its parent before it reads a row and calls `verify` on the child it wrote, so a tampered parent cannot be laundered into a clean slice. A confirmation slice is created before the selection run, so the confirmation period is fixed before any result is seen.

The daily PIT builder defaults to one day of feature lag. Intraday inputs require offsets and an IANA `policy.exchange_timezone`. Zero lag also needs a timestamp for each publication and a `policy.decision_times` mapping from each session date to its offset-aware cutoff, including early closes. The separate daily feature join refuses intraday values and requires positive lag on real panels. Keep back-adjusted levels out of predictors and population filters.

## Campaign plan

`LAB_CAMPAIGN_V002` binds:

- one dataset manifest and its exact hash;
- one Crucible, one Whetstone and one Temper spec per experiment;
- one review tier per experiment (`STANDARD` or `HIGH`);
- one **declared comparison family** per experiment (`comparison_family`);
- one selection policy, one stage-run budget with optional model-fit, tuning-configuration and cost-stress ceilings, and one maximum PBO;
- one optional confirmation dataset, strictly later than the selection range;
- one fixture label. The dataset fixture must match.

A V001 manifest is refused, not reinterpreted: it cannot promise a comparison family declared before results or a budget that covers the whole plan.

The campaign also enforces four spec policies before it prices the plan. The Whetstone spec must declare a dependence-aware `metrics.ic_inference` (`EWC` by default, with legacy `HAC` and `BLOCK_BOOTSTRAP` options) and an explicit baseline or V002 baseline suite. The Temper spec must declare `portfolio.hold_mode: DRIFT`, so held weights move with returns between rebalances instead of being restored every period at no cost.

The plan also binds the frozen confirmation procedure and the confirmation manifest hash and range. The review tier records declared review intent. It does not change the execution gates in this version, so a tier label is not evidence that a separate review happened.

See `config/lab_campaign_template.json`. The stage specs are ordinary `CRUCIBLE_INVESTIGATION_SPEC_V001`, `WHETSTONE_EVALUATION_SPEC_V001` and `TEMPER_BACKTEST_SPEC_V001`. The campaign replaces their dataset path and hash with the verified panel, so the same spec cannot silently point at another dataset.

The campaign runs each experiment in Crucible → Whetstone → Temper order. A failed association or a non-success Whetstone result stops that experiment with the classifier's own label. `NO_INCREMENTAL_SKILL`, `UNRESOLVED_INSUFFICIENT_PERIODS` and `UNRESOLVED_HIGH_PERSISTENCE` stay distinct; an unresolved test is not reported as a failed model. Every executed stage is appended to the ledger; a refused stage is appended as `ERROR`, not dropped.

The plan uses the declared relative paths, the dataset hash, the spec hashes and the confirmation hash and range. It does not use a machine-local absolute path, so the same tree in another checkout gives the same `plan_sha256`.

### Budget contract

`check` prices the whole plan before the first runner call and refuses an undersized budget. The reservation is exact, not a guess:

```text
stage runs      = per experiment (Crucible 1 + Whetstone 1 + tuning 1 if declared
                  + one run per cost multiplier)
                  + one final evaluation per experiment (upper bound)
                  + confirmation (4 if declared)
model fits      = Crucible 1 + Whetstone folds x (1 model + 1 linear baseline when
                  declared) + tuning candidates x folds
cost stress     = (cost multipliers - 1) per experiment
tuning configs  = product of the declared grid sizes
```

`rules.max_stage_runs` is the operational ceiling and may be up to 2000. `rules.max_model_fits`, `rules.max_tuning_configurations` and `rules.max_cost_stress_runs` are optional additional ceilings. All four are part of the plan hash, so the owner approves them with the rest of the plan.

A 100-experiment plan with three cost levels and one confirmation needs 604 stage runs before tuning. The old hard cap of 300 refused it. The cap was a bare number, not a scientific limit: it counted stage executions and used the same value as the trial count. The reservation separates the two. The trial count is unaffected by the ceiling.

The summary records `budget.reserved` and `budget.used`, with `stage_runs`, `final_evaluations`, `cost_stress_runs`, `tuning_configurations` and `model_fits` (`model_fits_basis: RESERVED_UPPER_BOUND`). A run cannot exceed its own reservation.

## Selection policies

`FIXED` runs in declaration order. `ADAPTIVE_UCB1` reorders only the declared experiments using pass/fail history from the ledger. A record carries its experiment family and a `PASS`/`FAIL`/`ERROR` outcome; a completed stage that fails its scientific criterion is `FAIL`, not `PASS`. The campaign reads the ledger again before each selection, so the order can change after real results. The demo proves this: EXP-A passes, then the untried VALUE family moves ahead of the tried TREND family, giving EXP-A → EXP-C → EXP-B.

It never invents a hypothesis, feature, model, portfolio or cost level. The interface is one function:

```python
order(experiments, policy, history) -> list[experiment]
```

A later bandit, Bayesian optimiser or model-guided policy can replace UCB1 without changing the campaign contract. The constraint is scientific: a policy may choose the order of declared work, never the content of a hypothesis or the truth of a result.

## Trial ledger and confirmation

`trials.jsonl` is hash-chained. Every record carries campaign, experiment, family, stage, configuration id, parameters, execution status, outcome, result hash, parent, failure class and a selection flag. `count()` returns the full ledger count. That count includes errors, repeats, tuning candidates, cost variants and the confirmation run, so it is a **work** count, not the multiple-testing count.

Only `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` is a **candidate**. `POSITIVE_BUT_NOT_DEFLATED` is recorded as a failure: the Sharpe is positive but the deflation gate refused it. Its stop reason is its own classification, not a generic negative-performance label.

### Trial accounting

`accounting.py` owns one definition, used by the final evaluation, the summary and `status`:

```text
selection unit = DISTINCT_BASE_TEMPER_CONFIGURATION
strategies     = one base (multiplier 1.0) Temper configuration per experiment that
                 reached Temper. This set supplies the measured Sharpe dispersion.
primary count  = DECLARED_SELECTION_FAMILY: every declared experiment in the
                 selection family, including one that stopped before Temper.
```

Cost stress is excluded: a higher cost multiplier cannot be selected as the strategy. Tuning candidates are excluded: each is chosen inside an outer training window before the outer test is read. Crucible and Whetstone runs are excluded: they produce no comparable Sharpe ratio. All three are counted and reported beside the selection family.

The count is deliberately larger than the measured set when a hypothesis stopped. Counting only survivors would lower the deflation threshold. The record labels `measured_strategies`, `family_complete` and `selection_scope`; dispersion is measured on the strategies that produced returns, and the declared-count sensitivity is reported. This is conservative for the count, not a claim that the two sets are identical. `status` re-derives the accounting from the recorded base results and refuses a summary that disagrees.

`trial_accounting.dispersion` is `MEASURED` only with at least two strategies and a non-zero spread. A candidate whose dispersion is `NOT_MEASURABLE` keeps the null-estimator approximation and cannot qualify.

The primary count is the declared hypotheses, not the measured survivors: a hypothesis that stops at Crucible or Whetstone produced no Sharpe ratio and could not be selected, but it was still searched over. The record keeps both (`declared_experiments`, `not_measured`) and each candidate records `sensitivity.dsr_at_declared_experiments`. `trial_accounting.effective_trials.participation_ratio` reports how many independent bets the correlated family contains; it is descriptive and never used for the gate, because a lower count would lower the threshold.

Each candidate records a `sensitivity`: the deflated Sharpe if every tuning candidate were also counted. It is reported so a reader can see the effect of a different defensible convention; the campaign never switches convention silently.

### Grouped PBO

The campaign groups completed base cost variants by the experiment's **declared** `comparison_family` together with its portfolio and cost policy. The family is declared in the manifest before any result and is part of the plan hash. Two experiments in one family must use the same portfolio and cost policy; `check` refuses a family that mixes them. Unrelated economic mechanisms therefore cannot be pooled just because they happen to share a portfolio rule, and a family cannot be split after performance is seen.

A different portfolio rule is a different comparable family, not a member that can borrow another family's result. Every completed variant enters its group, including a variant whose base classification is not a candidate. A group needs at least two distinct return columns and at least 200 symmetric splits (10 or 12 even blocks with at least two common periods each, allowing tail truncation). Two is the arithmetic computation floor. A non-synthetic campaign must declare at least five experiments in every comparison family at preflight; a smaller family is refused as `PBO_GROUP_UNDERFILLED` before execution. The campaign runs CSCV on the aligned returns and stores the matrix hash, the PBO result hash, the family basis and the within-family Sharpe dispersion. That within-family dispersion is informational; the deflated Sharpe uses the campaign-wide selection family above.

`status` rechecks both hashes, the PBO result body (group, comparison family, family basis, status, screen, PBO, experiments, common dates, matrix hash and within-family dispersion) and the plan-bound maximum. A group screen is `PASS` only when `PBO <= maximum_pbo`; otherwise it is `FAIL`. A group that is too small, ragged, degenerate or invalid is `NOT_COMPUTED`.

Candidate eligibility is candidate-specific. A candidate must have its own group screen `PASS`. A global `PASS` from another group does not make it eligible. `FAIL` and `NOT_COMPUTED` both block confirmation. The campaign screen is `PASS` only when every candidate group passes; it is not an any-pass summary.

### Final candidate trial count

The first candidate Temper run uses the trial count known at that point. That count is order-dependent, so it is not the final DSR count. After all selection-stage work ends, the campaign reruns each candidate's base Temper configuration with `trials = trial_accounting.trials` and `trial_sharpe_sd = trial_accounting.dispersion.sigma_sr_per_period`. The count covers declared hypotheses. Dispersion uses only measured returns. The additional programme sensitivity includes prior reserved stage runs and current tuning, with a per-period dispersion floor of `1 / sqrt(T - 1)`. This iid reference cannot recover the unmeasured distribution or correct arbitrary serial dependence. The final rerun is a derived evaluation of an existing configuration; it is not appended to the selection ledger. Every candidate therefore sees the same count and dispersion, independent of run order.

Without a measured dispersion the deflated Sharpe is only the null-estimator approximation, and `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` would overstate the evidence. Eligibility requires `deflation_basis` to be `DECLARED_TRIAL_DISPERSION` (or `SINGLE_TRIAL_NO_DEFLATION` when only one strategy exists) as well as a positive deflated result and the candidate's own PBO pass. A single-strategy campaign has no PBO group, so it cannot qualify.

`status` re-reads the final spec and result, binds the spec to the approved selection configuration after normalising only `backtest_id` and `trials`, rechecks the trial count, the dispersion and the accounting hash, and re-derives the accounting from the recorded base results.

### Confirmation

`CONFIRMATION_PROCEDURE = RETUNE_EACH_CONFIRMATION_FOLD` is frozen in the plan. For a tuned candidate, the confirmation Whetstone spec retunes its declared grid inside each confirmation fold using only that fold's training rows. It records `chosen_by_fold` and writes those parameters to `model.per_fold`; it does not reuse the first selection-fold parameters. A fixed-model candidate keeps its declared model. When the Whetstone spec is `ENFORCED`, the confirmation spec replaces the selection decision time with the confirmation range end; otherwise the global cap would filter every later row. Each fold still binds to its own test start, and every row used must be available before that start. `status` re-reads the confirmation range against the plan and the selection range against the campaign dataset. The confirmation tuning record, Whetstone run, Temper run and final confirmation record are appended to the ledger. One confirmation run on the disjoint dataset writes `confirmation.json` once with the grade-specific confirmation, rejection or underpowered verdict. It records both date ranges. A second write refuses. If several candidates are eligible, the first in declared experiment order is confirmed (`FIRST_ELIGIBLE_IN_DECLARED_ORDER`); the plan binds that rule. Other eligible candidates remain `NOT_RUN`.

### Dependence-aware inference

Current V002 campaigns default to [equal-weighted cosine inference](https://stock.scholars.harvard.edu/sites/g/files/omnuum5911/files/stock/files/lazarus_lewis_stock_watson_har_inference_recommendations_for_practice_jbes_2018.pdf). For an h-period target, Whetstone takes every h-th distinct out-of-sample date from the first across folds, before excluding undefined ICs. The cosine count depends on the resulting sample size. The overlap declaration never increases it. Fewer than 36 usable dates or excessive persistence leaves the question unresolved. Legacy HAC and block bootstrap remain separate methods.

V002 skill compares prediction errors after removing the cross-sectional mean on each date. One-feature and composite scores use a training-only scale in return units. The real scaffold includes both. This measures relative prediction error, without implying a statistically significant improvement in ranking over the sort.

New plans bind the gate version, registration index and previous reservations. Attempt t spends `q / (t * (t + 1))` with q capped at 0.10. This sums to at most q over the programme. With valid null p-values the union bound controls the probability of any false rejection. Adaptive choices still need valid conditional tests. Repeated fixed-batch BH has no role in promotion. Missing EWC evidence cannot fall back to an iid test. Prior failures still consume their slots. See the [online testing overview](https://bioconductor.org/packages/release/bioc/vignettes/onlineFDR/inst/doc/theory.html).

The [calibration record](empirical/calibration.md) distinguishes individual test size from the probability that a whole campaign promotes any candidate. Each campaign report includes research questions. Native results and Armoury entries carry engine and gate versions. Preserve old records when rescoring, and compare a new evaluation against the original hash and plan.

### Portfolio realism

A campaign requires `portfolio.hold_mode: DRIFT`. Expired forecasts leave price marks in the handoff. Missing prices across a panel session invalidate affected returns and labels. A held position without a valid payoff stops the simulation. The panel itself cannot detect a session absent for every name. At panel end a terminal payoff settles against the incoming book. Drift uses net NAV growth. Cost multiplier diagnostics hold the path fixed. Held weights are traded back to target only at a rebalance, so turnover is measured against the weights actually held. The campaign reports, for each Temper result, the equal-weight benchmark comparison, annualised turnover and `capacity: UNKNOWN`. It does not claim an execution model, a capacity model or an alpha benchmark.

### Target-horizon purge

Whetstone purges outer training rows whose target window reaches the test start. Inner tuning applies the same purge before it splits the remaining training rows, then uses `embargo_days + target_horizon_days + 1` days between inner training and inner validation, and records `inner_purge_days` and `outer_purge_by_target_horizon`. Confirmation folds use the same gap. The contract requires the outer fold order and embargo; the engine also applies the target-horizon purge. The demo checks the outer horizon field, the inner purge value and the confirmation fold gaps.

## Memory

`memory.py` builds a derived, read-only index over Armoury entries and ledgers. Ranking is lexical, tag-based and recency-based. `brief()` returns prior failures and blockers by hypothesis fingerprint. `duplicates()` finds an exact repeat.

The index never rewrites a record. A future Jev, retrieval or knowledge-graph layer may read this interface. It cannot change the facts or choose the next experiment.

## Scout V001 in this package

`scout.py` is provider-agnostic. It builds two prompts: diverge to 6–8 mechanisms, then select 2–4 with a complete measurement plan. The plan needs source, field, join key, population, window, expected N, cheapest weakening check and analyst hours. Ingest refuses an incomplete plan.

`cohen_kappa()` and `evaluate()` support two blinded human raters on a binary measurement-ready endpoint. This is an evaluation tool, not evidence that the current prompt is good. No model is called.

## Programme, hypothesis compilation and adaptive children

`programme` is the durable journal beside a campaign. `programme --action init`
creates one programme with an owner, a question and a claim grade. A
programme-bound campaign registers its run before the first result and writes
`COMPLETE` only after the summary. `resume_run` re-verifies the plan, every
result hash and the ledger; it never repeats a verified investigation.

`init` compiles a declared hypothesis into the three stage specs. The plan can
declare `direction`, `design`, `estimator`, `controls`, `time`, `entity`,
`cluster`, `covariance`, `hac_lags`, `placebo`, `power`, `statement`, `falsifier`,
`outcome` and `filters`. The compiler checks the combination before it writes a
spec: `TIME_SERIES` needs a time column, `PANEL` needs an entity, `DIFF_IN_MEANS`
needs classical or robust covariance, `LOGIT` refuses clustered covariance, and
`HAC` needs time and a positive lag count. The declared `falsifier` and outcome
enter Crucible and Whetstone, so a result is tested against the statement that
was made before the run.

For a non-synthetic plan, the generated Whetstone V002 spec uses
`point_in_time.mode = ENFORCED` and names the `available_at` column. A synthetic
plan keeps the retrospective default. `PUBLIC` and `LICENSED` plans keep that
source class on the campaign but map to the stage contracts' `LIVE` fixture.
Campaign V002 accepts those source classes; a `PUBLIC` scaffold is checked
together with its `LIVE`, `ENFORCED` specs. The scaffold does not invent
availability evidence: a panel without a usable `available_at` column is refused
at the stage, not relabelled as point-in-time.

A failed parent may propose one adaptive child. The child changes exactly one
dimension and always runs through the same conductor and ledger. All eight
dimensions have a declared compiler path. Execution also needs an admissible
parent failure and, for a sample-dependent dimension, a verified child dataset:

| Dimension | Declared change | Refusal boundary |
| --- | --- | --- |
| `MODEL` | one declared model to another | the parent model must equal `from` |
| `MEASUREMENT` | predictor, outcome or join | a verified child dataset and `new_source_or_join` are required |
| `COST` | one cost field, higher only | a cost child may not weaken the cost assumption |
| `PORTFOLIO` | quantile, side, gross, rebalance, weighting | `hold_mode: DRIFT` stays fixed |
| `HORIZON` | target or holding period | Rebuild the target and Whetstone realisation dates with `lab_v1.dataset.build_forward_target`. Verify the receipt, retain the parent price basis, column mapping and every non-target observation, and cover the parent date range. A longer horizon also requires a later sample end and a new test window starting after the parent range. |
| `POWER` | a larger verified sample | more observations and a declared power analysis are required |
| `POPULATION` | a verified sample with declared filters | a materiality basis and a filter list in the Crucible contract form are required |
| `REPLICATION` | a genuinely independent sample | Require zero observation overlap with the parent and new folds with both training and test dates inside the child range. The synthetic demonstration uses a disjoint date slice. |

A child never uses the confirmation panel. `compile` refuses a child dataset
that overlaps an unreleased confirmation exposure. A repeated child id is
refused: one id is one declaration. A child outside the programme's declared
dimension list needs the owner to pass the exact child plan hash.

## Limitations

- The demo is synthetic. A passing demo is software evidence, not market evidence.
- PBO is computed only for a group with at least two completed, distinct, aligned return series. A single strategy has no PBO.
- The final DSR rerun uses the complete selection-family count and the family's cross-trial Sharpe dispersion. The null-estimator approximation is recorded but cannot qualify a candidate. Confirmation is a separate evaluation and remains a single pre-declared test.
- Target-horizon purge is implemented in Whetstone outer evaluation, inner tuning and confirmation folds. It is not a substitute for correct point-in-time labels from the data supplier.
- PBO covers the declared comparable families. A strategy with a different portfolio or cost rule is a different family; its result cannot be pooled with another family.
- The dataset builder validates bytes, not economic meaning or vendor completeness.
- A confirmation run is one pre-declared test, not a guarantee and not a forecast. If several candidates are eligible, only the first in declared order is confirmed.
- No order, capital allocation or downstream authority follows from any output.

## Extension points

| Future capability | Interface that stays stable |
| --- | --- |
| Adaptive scheduling, bandits, Bayesian optimisation | `policy.order()` and the trial ledger |
| Multi-agent or retrieval-augmented generation | `scout.plan_prompts()` and `scout.ingest()` |
| Jev research assistance | `memory.query()` and `memory.brief()` |
| Licensed or alternative data | dataset metadata and one builder |
| Forward validation | confirmation record and Battle V001 |

These are hooks, not promises. Each needs its own tests and evidence before it enters a campaign.

# Statistics and machine learning: Crucible and Whetstone

**2026-12-09. Research review only. No production code changed. Baseline commit `d5228607da0ae7f410a7440422db62aa6b680ef7`.**

## 1. Scope and evidence

This report covers Crucible (statistical investigation), Whetstone (walk-forward prediction) and their use by Research Loop V001. It does not cover Scout, portfolio construction or PBO.

I read `docs/crucible_v001.md`, `docs/whetstone_v001.md`, `docs/loop_v001.md`, `docs/strategy/next_frontier_review.md`, the Crucible and Whetstone source (`estimators.py`, `data.py`, `contract.py`, `engine.py`, `tuning.py`, `runner.py`), the loop runner, both test files and `requirements-research.txt`. Installed versions are numpy 2.2.6, scipy 1.15.3, statsmodels 0.14.6 and scikit-learn 1.9.1.

The working tree has staged changes by the concurrent engineering agent in Whetstone engine, contract, tuning and runner, and in the loop runner. I reviewed the staged diff but did not edit it. I did not run the test suite or any experiment.

## 2. Verified current state

### 2.1 Crucible

**Core.** One strict spec binds a question, a dataset hash, a design (`CROSS_SECTIONAL`, `TIME_SERIES`, `PANEL`), one estimator (`OLS`, `LOGIT`, `DIFF_IN_MEANS`) and one inference declaration. The plan is hashed before estimation; the result is written once. This is a sound reproducible spine.

**OLS** uses `statsmodels.OLS` with classical, HC3, HAC or cluster covariance. HAC uses the declared lag and a finite-sample correction. Cluster covariance uses the declared cluster column. **Logit** uses classical or HC3 only; separation, non-convergence and one-class outcomes are refused. **Difference in means** uses Welch's test and Cohen's d, refuses controls, and labels the result observational.

**Multiple testing** applies Holm or Benjamini-Hochberg to the declared family; `NONE` is allowed only for a single term. This is correct within its declared scope, but it does not cover undeclared specifications, outcomes or subsamples.

**Diagnostics** include Breusch-Pagan, Jarque-Bera, VIF, condition number, Cook's distance, leverage and lag-1 residual autocorrelation. **Placebo** permutes the outcome and reports an empirical p-value. **Power** uses a two-sided normal approximation with a predeclared effect and SD, and marks `post_hoc_is_evidence: false`.

**Refusals.** `data.py::prepare` applies declared filters, the time window, the point-in-time rule and complete-case handling. Future rows are excluded and counted. Duplicate headers, non-finite values, linked paths, rank deficiency and oversized files are refused.

**Documentation and code conflicts.** These matter because the documentation is the operating contract.

| Documentation claim | Code behaviour | Consequence |
|---|---|---|
| "HAC is accepted only for a single ordered time series" | `contract.py::validate_spec` allows HAC whenever `variables.time` is set, including `PANEL`. `estimators.py::_order` checks unique times only for `TIME_SERIES`. | A pooled panel with duplicate dates can run HAC over pooled rows. The lag counts rows, not periods, so the standard errors are invalid. This is a real defect. |
| "clustering without enough clusters" is refused | `data.py::vectors` refuses fewer than two clusters; `_diagnostics` only warns below 20. | Small-cluster inference can run with, for example, five clusters. |
| "an ill-conditioned design" is refused | `_design` refuses rank deficiency; `_diagnostics` only warns above a condition number of `1e10`. | Near-collinear designs can run. |
| `POINT_IN_TIME: ENFORCED` "fails closed" on future information | Future rows are excluded and counted. | Safe behaviour, inaccurate wording. |
| `UNRESOLVED` is a possible classification | `_primary` never emits it. | Reserved value, not a live branch. |

**The panel gap.** A `PANEL` design requires an entity and either a cluster or a time column. It does not require entity fixed effects, time effects, a within transformation or Fama-MacBeth. In practice `PANEL` is pooled OLS with optional clustered errors. The label suggests more than the code does. If the first campaign includes panel questions, omitted entity heterogeneity is a first-order bias.

**Logit covariance.** A panel binary outcome with repeated entities will understate dependence because only classical or HC3 is allowed. I did not verify whether the pinned statsmodels supports cluster-robust covariance for `Logit`, so I do not recommend enabling it without a test.

### 2.2 Whetstone

**Core.** `WHETSTONE_EVALUATION_SPEC_V001` declares explicit folds, a calendar embargo, a fixed model and fixed parameters (or a per-fold list). Each fold fits a `StandardScaler` and the estimator on training rows only. The baseline is the training-row mean. The result is written once and can be re-derived byte for byte.

**Fold contract.** `train_start <= train_end < test_start <= test_end`; the gap is strictly greater than `embargo_days`; test windows are ordered and non-overlapping. Training windows may overlap earlier test windows. That is normal expanding-window walk-forward, but pooled test periods are then serially dependent, and a later model can train on an earlier test period.

**No target horizon.** The contract has no `target_horizon_days` and no label-end column. An embargo of five days cannot purge a training row whose 20-day forward target ends inside the test window. The documentation admits this, but the contract does not force the user to declare a horizon, so the leak is possible by construction. This is the most serious statistical gap.

**Tuning at HEAD versus staged.** At HEAD, `tuning.py::tune` scores each candidate over all outer folds and selects one global configuration. Because a later training window can include an earlier test period, that choice can let earlier test data influence the earlier evaluation through model selection. The staged change selects one configuration per outer fold on an inner 80/20 time split with an inner embargo, and the loop passes `chosen_by_fold` as `per_fold`. That is the correct fix. It is staged, not in the baseline commit.

**Metrics.** `_period_ic` computes Spearman rank IC per date with at least five entities, then the mean, SD, information ratio, one-sample t-statistic, p-value and a 1,000-draw iid bootstrap interval. The classification requires at least ten periods, mean IC above the declared minimum, `t > 2` and skill above the declared minimum.

**The t-statistic is the weak point.** It assumes independent periods. Financial IC series are autocorrelated and heteroskedastic. The iid bootstrap makes the same assumption, so the interval is too narrow. The documentation says this, but the classification still uses the t-statistic as a pass condition. With six model families, parameter grids and 100 experiments, `t > 2` will produce false positives. The stage does not correct for the number of models or specifications inspected; it delegates that to a campaign ledger that does not yet exist for Whetstone.

**Skill versus baseline.** `1 - MSE / baselineMSE` is pooled over all test rows, against the training mean. It mixes cross-sectional and time-series variation. A model can have positive rank IC and negative pooled R², or the reverse. Rank IC is primary; pooled MSE is a secondary diagnostic that can mislead.

**Model registry.** OLS, Ridge, Elastic Net, Random Forest, Extra Trees and HistGradientBoosting, all deterministic with `random_state=0` and `n_jobs=1`. This is the right breadth for tabular cross-sectional data. The absence of neural networks is not a weakness.

**Feature importance.** First fold only, either standardized coefficients or impurity importance. It is a diagnostic, but impurity importance is biased toward continuous and high-cardinality features.

**Tests.** Whetstone tests cover signal detection, noise rejection, embargo and overlap refusal, tamper refusal, per-fold parameter application and the demo. They do not test that tuning leaves the outer test window untouched. Crucible tests cover supported and contradicted associations, rank deficiency, future exclusion, missing refusal, logit, difference in means and overwrite refusal. They do not test HAC on a panel, small clusters, placebo or power.

### 2.3 Loop integration

`loop_v1/runner.py` runs Crucible, then Whetstone with optional tuning, then builds a Temper dataset from Whetstone predictions. `_handoff` applies each prediction to the next market date, carries it within `max_signal_age_days`, and writes `available_at`. The summary states `handoff_assumption: WHETSTONE_TARGET_IS_NEXT_PERIOD_FORWARD_RETURN`.

That assumption is not checked. Whetstone accepts any target column. A monthly target applied to the next trading date can misalign the signal and the outcome. The loop should declare the target horizon in the Whetstone spec and refuse a mismatch.

`configurations_inspected` counts tuning candidates, or one for an untuned run. It does not count every model, portfolio and cost variant as one selection family. Temper's deflated Sharpe gets `max(trials)` from this count. Better than nothing, but not a campaign-level trial ledger.

## 3. Gap to the product vision

The vision is credible, reproducible evidence and the refusal of unsupported claims. The existing spine is well aligned: strict contracts, hashed plans, write-once results, train-only fitting, explicit refusals and honest labels. The gaps are not estimator breadth. They are inference under dependence and selection.

For one experiment the stack is adequate. For 100 experiments, three things change:

1. **The selection family is large.** Every model, parameter grid, feature set, outcome definition and subsample is a trial. A per-result `t > 2` rule cannot control false discoveries.
2. **Dependence matters more.** Overlapping targets, expanding training windows, clustered entities and autocorrelated ICs narrow the effective sample.
3. **The benchmark must be strong.** "Beat the training mean" is a low bar.

These are targeted fixes, not a redesign. Panel fixed effects, purging by horizon, HAC inference on the IC series, a strong baseline and a campaign trial ledger would materially improve credibility without a new modelling paradigm.

## 4. External research

| Source | Date | Finding | Relevance | Limitation | Evidence |
|---|---|---|---|---|---|
| Harvey, Liu & Zhu, "… and the Cross-Section of Expected Returns", *RFS* 29(1), 5–68. [DOI](https://doi.org/10.1093/rfs/hhv059) | 2016 | A new factor should clear `t > 3.0` after multiple testing. | A single Whetstone `t > 2` is not a finding. A family hurdle is needed. | Calibrated for factor discovery; a heuristic, not a law. | Empirical |
| Bailey & López de Prado, "The Deflated Sharpe Ratio", *JPM* 40(5), 94–107. [DOI](https://doi.org/10.3905/jpm.2014.40.5.094) | 2014 | The best Sharpe from N trials is inflated; DSR uses the trial count and cross-trial variance. | Temper's trial count must include every configuration inspected. | Needs an effective independent N; correlated trials need care. | Methodological |
| López de Prado, *Advances in Financial Machine Learning*, ch. 7. [Publisher](https://www.wiley.com/en-us/Advances+in+Financial+Machine+Learning-p-9781119482086) | 2018 | Purging removes training samples whose label interval overlaps the test; an embargo removes samples after it. | Whetstone has an embargo but no label interval, so it cannot purge. | Needs a known label end; barrier labels complicate it. | Methodological |
| Gu, Kelly & Xiu, "Empirical Asset Pricing via Machine Learning", *RFS* 33(5), 2223–2273. [DOI](https://doi.org/10.1093/rfs/hhaa009) | 2020 | Trees and neural networks beat linear models; gains come from nonlinear interactions. A neural-network decile spread has an annualized Sharpe of 1.35 value-weighted versus 0.61 for OLS in their sample. | Supports keeping nonlinear tree models; does not justify neural networks at Research OS scale. | About 30,000 stocks, 1957–2016, roughly 900 covariates. Not transferable. | Empirical |
| Kelly & Xiu, "Financial Machine Learning", *Foundations and Trends in Finance* 13(3–4), 205–363. [NBER WP 31502](https://www.nber.org/papers/w31502) | 2023 | Survey of ML in financial markets, model comparison and inference. | Supports a small disciplined model set, not a zoo. | A survey, not a benchmark for this repository. | Survey |
| Cawley & Talbot, "On Over-fitting in Model Selection…", *JMLR* 11, 2079–2107. [JMLR](https://www.jmlr.org/papers/v11/cawley10a.html) | 2010 | Non-nested evaluation is optimistic when the same data tune and evaluate; the bias was significant in 11 of 13 benchmarks. | The per-fold tuning change is the right direction. | Classifier benchmarks; principle transfers, magnitude does not. | Empirical |
| Petersen, "Estimating Standard Errors in Finance Panel Data Sets", *RFS* 22(1), 435–480. [Article](https://academic.oup.com/rfs/article/22/1/435/1595671) | 2009 | Firm dependence needs firm clustering; time dependence needs Fama-MacBeth or time clustering; both need a combination. | Directly relevant to `PANEL`. Pooled OLS with HC3 is not enough. | Depends on the source of dependence, which must be justified. | Empirical |
| Abadie, Athey, Imbens & Wooldridge, "When Should You Adjust Standard Errors for Clustering?", *QJE* 138(1), 1–35. [DOI](https://doi.org/10.1093/qje/qjac038) | 2023 | Cluster when the sampling or assignment design creates population clusters, not because the errors differ. | The contract should require a clustering rationale, not just a column. | Design-based; observational finance rarely has a clean assignment. | Methodological |
| Romano & Wolf, "Stepwise Multiple Testing as Formalized Data Snooping", *Econometrica* 73(4), 1237–1282. | 2005 | Stepwise procedures control FWER and are more powerful than single-step methods. | Campaign-level comparison of many models needs this or SPA. | Needs a bootstrap, a benchmark and preserved dependence. | Methodological |
| Diebold & Mariano, "Comparing Predictive Accuracy", *JBES* 13(3), 253–263. | 1995 | Equal expected loss between two forecasts, using a HAC variance of the loss differential. | Whetstone should compare against a strong baseline, not only a skill ratio. | Compares forecasts, not models. | Methodological |
| Chernozhukov et al., "Double/debiased machine learning…", *Econometrics Journal* 21(1), C1–C68. [DOI](https://doi.org/10.1111/ectj.12097) | 2018 | Neyman-orthogonal scores with cross-fitting give valid inference with ML nuisance models. | Only relevant if Research OS asks a causal question. | Needs a treatment and an identification strategy. | Methodological |

## 5. Alternatives compared

| Approach | What it buys | Cost | Main risk | Verdict |
|---|---|---|---|---|
| Entity/time fixed effects in Crucible | Removes omitted heterogeneity bias | Medium | Can absorb the predictor of interest | **Essential** if panels are in scope; refuse absorbed predictors |
| Fama-MacBeth slopes | Robust to cross-sectional correlation | Small | Needs enough periods; ignores time autocorrelation | **High value** as an alternative |
| Two-way clustering | Handles entity and time dependence | Small | Few clusters in one dimension | **High value**; require a minimum |
| Driscoll-Kraay | Handles both dependences in panels | Small | Bandwidth choice; conservative | **Optional** for long panels |
| Purging by horizon | Removes label overlap leakage | Small | Shrinks samples; may refuse folds | **Essential** |
| Combinatorial purged CV | Distribution of OOS paths | Large | Complex to configure | **Defer** |
| Diebold-Mariano | Tests equal forecast accuracy | Small | Compares forecasts, not models | **High value** as a secondary test |
| Romano-Wolf / SPA | Controls data snooping across models | Medium | Family definition; bootstrap cost | **High value** at campaign level |
| Conformal prediction | Prediction intervals under exchangeability | Medium | Exchangeability doubtful in markets | **Defer** |
| Double ML / IV / DiD | Causal estimates with flexible nuisances | Large | Identification assumptions | **Defer**; Crucible is association-only |
| Neural networks | Nonlinear interactions, representation learning | Large | Overfitting on small samples | **Defer** |
| Ensemble of linear and tree | Reduces selection variance | Small | Can hide a failing component | **Optional** robustness variant |
| Robust regression / winsorisation | Limits outlier influence | Small | Can hide genuine extremes | **High value as a declared sensitivity** |

## 6. Recommendations

### 6.1 P0: before the first campaign

**REC-STAT-01 — Purge training rows by the declared target horizon.**
*Disposition:* EXTEND. *Affects:* Whetstone contract, engine, tuning, loop handoff.
Add `target_horizon_days` (or a label-end column) to the spec. For each fold, drop training rows whose label interval `[date, date + horizon]` overlaps the test window. Require `embargo_days >= target_horizon_days` or a documented exception. Refuse a fold that falls below its minimum after purging; never drop the fold.
*Evidence:* López de Prado (2018), ch. 7; the documentation already admits the gap.
*Benefit:* Removes the most plausible leakage path. *Cost:* Small to medium.
*Risk:* Fewer runnable experiments. That is honest.
*Validation:* A synthetic panel with a 10-day target and a planted future signal. The test must fail if a training label crosses into the test window. A 1-day embargo must be refused when the horizon is 10 days.

**REC-STAT-02 — Refuse HAC unless the design is a single ordered time series.**
*Disposition:* SIMPLIFY / FIX. *Affects:* Crucible contract and `_order`.
Enforce `design == "TIME_SERIES"` and unique times for HAC, or implement a panel HAC (Driscoll-Kraay) with a declared bandwidth. Do not leave the permissive path.
*Evidence:* Newey & West (1987); Petersen (2009).
*Benefit:* Prevents invalid standard errors. *Cost:* Small.
*Risk:* Existing panel-HAC specs are refused. That is the point.
*Validation:* A `PANEL` + `HAC` spec is refused; a `TIME_SERIES` with duplicate times is refused.

**REC-STAT-03 — Add entity/time fixed effects, or rename `PANEL` to `POOLED_PANEL`.**
*Disposition:* EXTEND. *Affects:* Crucible contract and estimators.
Implement a within transformation with correct degrees of freedom. Refuse if the primary predictor is absorbed. Record the transformation and the number of effects. If this is not done before the campaign, rename the design so the label does not overpromise.
*Evidence:* Petersen (2009); Abadie et al. (2023).
*Benefit:* Removes a first-order omitted-variable bias. *Cost:* Medium.
*Risk:* Fixed effects can absorb the economic variation of interest. The refusal rule and a within-vs-between decomposition are essential.
*Validation:* A synthetic panel with a correlated entity effect. Pooled OLS must be biased; fixed effects must recover the true slope. A time-invariant predictor must be refused.

**REC-STAT-04 — Create a campaign-level trial ledger and a selection hurdle.**
*Disposition:* EXTEND. *Affects:* Search, Armoury, Loop, Whetstone, Temper.
Append every model, parameter grid, feature set, outcome, subsample and portfolio/cost variant to one ledger before or when it runs, including failed and unresolved attempts. Use it for a campaign-level correction: at minimum a Harvey-Liu-Zhu `t > 3` screen; better, a Romano-Wolf or SPA stepdown against a declared benchmark. Do not let a single `t > 2` be final.
*Evidence:* Harvey et al. (2016); Bailey & López de Prado (2014); Romano & Wolf (2005).
*Benefit:* Makes the 100-experiment programme interpretable. *Cost:* Medium.
*Risk:* Undercounting defeats the purpose. The runner must write the ledger, not the researcher after seeing results. Harvey warns that `t > 3` can itself encourage mining.
*Validation:* Simulate 100 null models. The campaign procedure must keep false discovery near its declared level; the per-result rule will not. The ledger must count tuning candidates and failed runs.

**REC-STAT-05 — Use HAC or a block bootstrap for rank-IC inference.**
*Disposition:* OPTIMISE. *Affects:* Whetstone `_period_ic` and `evaluate`.
Replace the iid bootstrap with a stationary or moving-block bootstrap, or compute a Newey-West standard error for the mean IC with a declared lag. Report IC autocorrelation. Keep the t-statistic as descriptive. With ten periods, use a small-sample correction and state that inference is fragile.
*Evidence:* Newey & West (1987); Diebold & Mariano (1995).
*Benefit:* More honest uncertainty; fewer spurious passes. *Cost:* Small.
*Risk:* HAC with few periods is itself unreliable.
*Validation:* An autocorrelated IC series. The iid interval must under-cover; the block/HAC interval must be closer to nominal.

**REC-STAT-06 — Compare against the strongest simple baseline.**
*Disposition:* EXTEND. *Affects:* Whetstone engine and contract.
Add at least two baselines: the training mean and a one-feature linear model or the previous period's target. Report incremental skill and rank IC against each. If the model cannot beat the strongest simple baseline, `INCREMENTAL_SKILL_SUPPORTED` should not be available.
*Evidence:* Gu, Kelly & Xiu (2020) use a three-characteristic OLS benchmark because it is strong; Diebold & Mariano (1995).
*Benefit:* Prevents a weak model from passing against a naive baseline. *Cost:* Small to medium.
*Risk:* Many current passes may become nulls. That is a scientific gain, but campaign yield expectations must change.
*Validation:* A weak signal plus a strong one-feature predictor. The model must fail against the strong baseline even if it beats the mean.

### 6.2 P1: high value before or during validation

| ID | Recommendation | Disposition | Change and benefit | Cost | Risk | Validation |
|---|---|---|---|---|---|---|
| REC-STAT-07 | Cross-sectional R² or within-date MSE | OPTIMISE | Aligns accuracy with the rank-IC question; avoids contradictory pooled R² | Small | More metrics invite cherry-picking; declare one primary | Common time effect with no cross-sectional signal: pooled R² positive, within-date near zero |
| REC-STAT-08 | Predeclared robustness set | EXTEND | Winsorisation, outlier exclusion, alternative covariance, subsample; report all | Small–medium | Multiplies trials; the ledger must count them | One influential outlier; both base and winsorised results reported, no silent switch |
| REC-STAT-09 | Studentized placebo | OPTIMISE | Uses the declared covariance; respects dependence | Small | More compute; logit permutations fail often | Heteroskedastic errors: raw placebo over-rejects, studentized closer to nominal |
| REC-STAT-10 | Simulation-based power, or label the current check a lower bound | OPTIMISE | Stops a predeclared number being read as a guarantee | Small–medium | Simulation assumptions may be wrong; report them | Clustered design where normal approximation says 200 rows but simulation says 800 |
| REC-STAT-11 | Tests for tuning leakage | OPTIMISE | Planted outer-test signal must not change chosen parameters | Small | A synthetic test can miss a real-data path; review the code too | The test fails if `tune` reads outer test rows |
| REC-STAT-12 | Declare target semantics in the loop handoff | OPTIMISE | Horizon, frequency and construction; refuse a mismatch | Small | New manifest field; versioned contract change | A monthly target must be refused by the loop |

### 6.3 P2 and P3

| ID | Recommendation | Disposition | Priority | Why not now |
|---|---|---|---|---|
| REC-STAT-13 | Fama-MacBeth slopes | EXTEND | P2 | Fixed effects are the first fix; FM is a second estimator |
| REC-STAT-14 | Diebold-Mariano as a standard paired test | EXTEND | P2 | Useful only after a strong baseline exists |
| REC-STAT-15 | Campaign SPA/stepdown | EXTEND | P2 | Needs the trial ledger first; `arch` 7.2 provides SPA and StepM if needed |
| REC-STAT-16 | Conformal prediction intervals | DEFER | P3 | Rank IC is the decision metric; exchangeability is doubtful |
| REC-STAT-17 | Double ML / IV / DiD | DEFER | P3 | Crucible claims association only; no identification strategy |
| REC-STAT-18 | Quantile regression or Bayesian hierarchical models | DEFER | P3 | No predeclared distributional or pooling question |

### 6.4 Machine learning

**REC-ML-01 — Keep the six-model registry.** *Disposition:* KEEP. *Priority:* P0.
OLS, Ridge, Elastic Net, Random Forest, Extra Trees and HistGradientBoosting cover linear, regularised, bagged and boosted tabular models. Do not add neural networks, autoencoders or reinforcement learning. Gu, Kelly and Xiu's gains come from large feature sets and nonlinear interactions; Research OS does not yet have that scale. *Validation:* a bake-off on the first 10 experiments. If linear and tree models are indistinguishable after the campaign correction, reduce the registry rather than expand it.

**REC-ML-02 — Add one interaction-aware linear variant only for small feature sets.** *Disposition:* EXTEND. *Priority:* P2.
For at most about ten features, add Ridge or OLS with declared pairwise interactions. This tests the main reason trees beat linear models without automatic interaction search. *Risk:* more parameters and a larger family. *Validation:* a pure interaction target; the linear model fails, the interaction model recovers it.

**REC-ML-03 — Add declared, train-only feature transformations.** *Disposition:* EXTEND. *Priority:* P1.
Add a `transforms` block with fixed choices: winsorise at declared quantiles, cross-sectional rank, log, difference. Fit any data-dependent transform on training rows only, inside each fold. Record the transform hash in the plan. *Risk:* every transform is a researcher choice; the ledger must count it. *Validation:* a transform fitted on the full panel must be refused or produce a different hash; test rows must not influence it.

**REC-ML-04 — Tighten tuning minimums.** *Disposition:* OPTIMISE. *Priority:* P1.
The staged per-fold selection is correct. Add a minimum number of inner validation periods (not two), a minimum number of inner entities per period, and the inner IC dispersion. *Validation:* a no-signal panel should show chosen parameters varying randomly across folds, not a stable false winner.

**REC-ML-05 — Replace single-fold impurity importance with fold-averaged permutation importance.** *Disposition:* OPTIMISE. *Priority:* P2.
Impurity importance is biased and comes from one fold. Average permutation importance over test folds, or report standardized coefficients for linear models and label tree importance unstable. *Validation:* a duplicated feature; impurity splits credit, permutation shows substitution.

**REC-ML-06 — Keep the ensemble as a robustness variant, not a registry entry.** *Disposition:* EXTEND. *Priority:* P2.
Average the best linear and best tree prediction within each fold. Do not make it a tuning dimension. *Validation:* a linear-correct synthetic dataset; the ensemble should not materially beat the linear model.

**REC-ML-07 — Defer regime models until the label is point-in-time.** *Disposition:* DEFER. *Priority:* P2.
A simple declared interaction is enough. A full hidden Markov model or regime classifier adds leakage and interpretation risk. *Validation:* a full-sample regime label must be refused by the point-in-time check.

**REC-ML-08 — Defer online learning, neural networks and reinforcement learning.** *Disposition:* DEFER. *Priority:* P3.
They add compute, tuning and failure modes without a demonstrated question. The repository's advantage is auditability, not model complexity.

## 7. Essential, optional and over-engineering

**Essential for the first 100 experiments**

1. Correct panel inference: fixed effects or an explicit pooled label; covariance matched to the dependence.
2. Purging by target horizon, with refusal when a fold is too small.
3. A campaign-level trial ledger and selection hurdle. `t > 2` on one result is not enough.
4. A strong simple baseline and a paired comparison.
5. HAC or block-bootstrap uncertainty for rank IC.
6. Reproducible transforms and the existing train-only fitting.
7. The six-model registry, unchanged.

**High value, not blocking**

Fama-MacBeth; Diebold-Mariano; a predeclared robustness set; a studentized placebo; simulation-based power; fold-averaged permutation importance; a simple ensemble.

**Over-engineering for this stage**

Neural networks, autoencoders, reinforcement learning; full combinatorial purged CV before the single-path purge works; conformal intervals for a rank decision; Double ML, IV or DiD without a causal question; Bayesian hierarchical models or model averaging; automatic feature or interaction search; online learning; a large model zoo with per-model tuning.

The test is simple: does the addition change a research decision in the first 100 experiments? If it only changes the sophistication of the output, defer it.

## 8. Uncertainties

- I did not run the tests or any experiment. Behavioural claims come from reading the code and tests.
- The concurrent agent may change the staged tuning code before it is committed.
- I did not verify cluster-robust covariance for `Logit` on statsmodels 0.14.6, so I do not recommend enabling it without a test.
- The Harvey-Liu-Zhu `t > 3` threshold is a factor-literature calibration, not a universal rule. Harvey warns that treating it as a target can increase data mining.
- The Gu-Kelly-Xiu Sharpe comparison is from their sample and design. It is not an expected Research OS result.
- A campaign-level false-discovery procedure needs a well-defined family. The trial ledger is the prerequisite; until it exists, any correction is only as good as the declared family.
- Purging and fixed effects will reduce the number of runnable experiments. The campaign plan should expect that.

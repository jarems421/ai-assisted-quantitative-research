# S06 — Crucible and statistical inference

**2026-12-10. Commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Audit only: no production change. Synthetic evidence only; no market claim.**

Scope: `src/research/crucible_v1/`, the rank-IC inference in `src/research/whetstone_v1/engine.py`, the inference parts of `src/research/lab_v1/accounting.py`, the campaign inference gate, and `tests/test_inference_calibration_v1.py`. The assignment names `src/research/whetstone_v1/inference.py`; that module does not exist at this commit. The IC inference lives in `engine.py` (`_hac_mean` at line 152, `_block_means` at line 176).

## 0. Summary

R-09 should be **PARTIAL**, not PASS. The code has a declared dependence-aware test, but the shipped tests do not control their size at the lengths the system admits. At a nominal 5%, the current HAC test rejects a true null 19–20% of the time at 24 periods even with iid data (20.0% measured, 4,000 replications), 25.8% at 24 periods with AR(1) φ = 0.6, and 14.3% at 60 periods. The recorded 0.07 at 250 periods is not reproducible: 4,000 replications give 0.096 (Monte Carlo SE 0.0047); the acceptance test uses 200 draws. The circular block bootstrap is worse: 15.5% at 60 periods, 9.8% at 250, 28.8% at φ = 0.9. The 24-period floor is the worst-calibrated point, not a safe floor.

The equal-weighted cosine (EWC) test of Lazarus, Lewis, Stock and Watson (2018) is implementable from the repository and controls size at 5.2–6.7% for φ ≤ 0.6 at 24–250 periods, and at 4.7–7.2% under MA overlap, heavy tails, GARCH and a persistence regime shift. It fails at φ ≥ 0.8 (8–21%), so a high-persistence gate is also required. At 60 periods its power for an IC of 0.05 (SD 0.15) is 0.25; for 0.03 it is 0.12. At 250 periods the values are 0.73 and 0.34. A 60-period fold cannot support a realistic IC conclusion.

Crucible still has two live defects. `PANEL` is pooled OLS with a panel label: a correlated entity effect moves a true β = 0.5 to 1.295 (within estimator 0.522). Cluster covariance uses n − k degrees of freedom, not G − 1: with 5 clusters the code uses df 198, and an illustrative t = 2.5 gives p = 0.013 instead of 0.067. HAC on a panel is now correctly refused. The power check uses row counts for dependent designs, and `NOT_SUPPORTED` can be an underpowered null.

The single most important recommendation: replace the default IC test with EWC (ν = floor(0.4 T^(2/3)), t_ν critical values), add a high-persistence and minimum-detectable-effect gate, make inference mandatory in Whetstone, correct the 0.07 record, and fix cluster and panel inference in Crucible. Keep the strict contracts, the horizon purge, the lag-overlap rule and the refusals.

## 1. Purpose, current implementation and consumers

### 1.1 Crucible

Crucible runs one frozen investigation: a strict `CRUCIBLE_INVESTIGATION_SPEC_V001`, a hashed dataset, one estimator and one declared inference procedure. It answers an association question under a model; it does not answer a causal or economic question. The runner writes one result and can re-derive it (`docs/crucible_v001.md`).

The estimation profiles are:

| Profile | Covariance allowed | Notes |
| --- | --- | --- |
| OLS | CLASSICAL, HC3, HAC, CLUSTER | HAC requires `TIME_SERIES` and unique times (`contract.py:182`, `estimators.py:48`). Cluster uses `use_correction=True` (`estimators.py:259`). |
| LOGIT | CLASSICAL, HC3 | Separation, non-convergence and one-class outcomes are refused (`contract.py:197`). |
| DIFF_IN_MEANS | CLASSICAL only | Welch two-group test, Cohen's d, no controls (`contract.py:195`). |

Multiple testing applies Holm or Benjamini–Hochberg to the declared family (`estimators.py:18`, `_family`). The primary classification uses the adjusted p-value (`_primary`, line 180). The optional power check uses a two-sided normal approximation (`_power`, line 199). The optional placebo permutes the outcome (`_placebo`). Diagnostics include Breusch–Pagan, Jarque–Bera, VIF, condition number, Cook's distance, leverage and lag-1 residual autocorrelation (`_diagnostics`, line 93). The result is association-only, with `authorises: []`.

The consumer is the Lab campaign (`lab_v1/driver.py`), and the historical Search/Loop paths. No live data, provider or order is in the path.

### 1.2 Whetstone

Whetstone runs a walk-forward evaluation with explicit folds, a calendar embargo, train-only scaling and fitting, a declared model and a rank-IC metric (`docs/whetstone_v001.md`). The target horizon is declared (`validation.target_horizon_days`, `contract.py:113–117`) and training rows whose target reaches the test start are purged. The test is never used to fit a scaler, model or hyperparameter.

The rank-IC series is one Spearman correlation per test date with at least five entities and at least two distinct values (`engine.py:89`). The mean IC and its sample SD drive the t-statistic. Three inference paths exist:

| Declared `metrics.ic_inference` | Test | Reference | Code |
| --- | --- | --- | --- |
| `IID` | One-sample t over period ICs | t(n − 1) | `engine.py:290–292`, `317–318` |
| `HAC` | Newey–West mean with Bartlett weights and the declared lag | t(n − 1) | `engine.py:152–174`, `317` |
| `BLOCK_BOOTSTRAP` | Circular block bootstrap of the mean; p = 2 × min(share ≤ 0, share ≥ 0) | bootstrap percentile | `engine.py:176–196`, `305–315` |

If `ic_inference` is absent, the classification uses `ic_t_stat > 2` (`engine.py:205–208`). The campaign refuses that path (`lab_v1/campaign.py:83–85`), but a direct Whetstone run does not.

The classification has a hard floor of 24 IC periods (`MINIMUM_IC_PERIODS = 24`, `engine.py:199`). Below it the result is `UNRESOLVED_INSUFFICIENT_PERIODS`. Above it, the result is `INCREMENTAL_SKILL_SUPPORTED` only if the mean IC is at least the declared minimum, the declared test is significant, and skill versus the baseline is at least the declared minimum. Every result records the lag-1 autocorrelation and the implied effective periods (`engine.py:290–296`, `331`).

### 1.3 The campaign gate

`lab_v1/campaign.py::_policy` requires `metrics.ic_inference.method` to be `HAC` or `BLOCK_BOOTSTRAP`, requires an explicit baseline (`TRAIN_MEAN` or `LINEAR`), and requires Temper `hold_mode: DRIFT` (lines 83–90). The contract requires HAC lags ≥ horizon − 1 and block length ≥ horizon (`whetstone_v1/contract.py:197–204`). This closes the silent-iid path inside a campaign. It does not calibrate the two methods it admits.

The campaign also records the method and baseline in its policy. The accounting owner (`lab_v1/accounting.py`) treats tuning and cost stress separately from the selection count; that is S09's scope and is not re-audited here.

### 1.4 What is not there

There is no EWC or fixed-b critical-value path. There is no power or minimum-detectable-effect record in the Whetstone result. There is no cluster-minimum policy in Crucible beyond the diagnostic warning. There is no entity fixed effect or within transformation. There is no test that calibrates the block bootstrap or the 24-period floor. The calibration test has eight tests and two size points (60 and 250 periods).

## 2. Prior research and implementation

| Prior recommendation | Implemented? | Faithful? | This audit's challenge |
| --- | --- | --- | --- |
| REC-STAT-01: purge training rows by target horizon; refuse a fold that falls below its minimum after purging | Yes. `validation.target_horizon_days` (`contract.py:113–117`); purge in `engine.py` before fitting; confirmation and tuning apply the same rule | Yes | Keep. S07 owns the leakage tests. |
| REC-STAT-02: refuse HAC unless the design is a single ordered time series | Yes. `contract.py:182`, `estimators.py:48`, unique-time check | Yes | Keep. This removed a real panel-HAC defect. |
| REC-STAT-03: add entity/time fixed effects or rename `PANEL` to `POOLED_PANEL` | **No.** `PANEL` still requires an entity and a cluster or time column (`contract.py:167`), but `_matrix` ignores `entity` and `_design` adds only a constant | Not faithful to the label | This is a first-order omitted-variable bias. A correlated entity effect moves β = 0.5 to 1.295 in the diagnostic. Implement within effects or rename. |
| REC-STAT-04: campaign trial ledger and a selection hurdle | Implemented in `lab_v1` (accounting, ledger) | Partly | The per-result t > 2 path still exists outside a campaign (`engine.py:205–208`). S09 owns the campaign count. |
| REC-STAT-05: HAC or block bootstrap for mean rank IC; report IC autocorrelation | Yes. Both methods, lag-overlap and block-length rules, lag-1 and effective periods recorded | Implemented, but **not calibrated** | The measured size is 0.14 at 60 periods and 0.096 at 250, not 0.07; the block is worse. Replace or gate. |
| REC-STAT-06: compare against the strongest simple baseline | Yes. `TRAIN_MEAN` or `LINEAR`; campaign requires a declaration | Partly | The comparison is a pooled skill ratio, not a Diebold–Mariano test; S07. |
| REC-STAT-07: cross-sectional R² or within-date MSE | Not implemented | — | Pooled R² can still contradict rank IC. S07. |
| REC-STAT-10: simulation-based power or label the normal check a lower bound | Not implemented | — | `_power` uses row count and a normal approximation (`estimators.py:199–220`). It is labelled `TWO_SIDED_NORMAL_APPROXIMATION_PREDECLARED`, but not as a lower bound for dependent designs. |
| REC-STAT-11: test tuning leakage | Added by the scientific completion | — | S07. |
| REC-STAT-12: declare target semantics in the loop handoff | Yes. Horizon field and purge | Yes | Keep. |
| B-04 (review): refuse HAC outside a single ordered series; panel FE or rename | HAC refused; panel FE not done | Partly | Same as REC-STAT-03. |
| B-26 (review): HAC or stationary block bootstrap; report IC autocorrelation | Done as HAC/circular block; autocorrelation reported | Partly | The circular block is not studentized; the p-value is a percentile, not a null test. |

The pattern is that the prior programme's structural recommendations were implemented, but the statistical calibration recommendation was implemented as a *capability* and then accepted as a *validity claim*. The readiness record moved R-09 to PASS on the strength of a 200-draw measurement at one size, not on a calibration that covers the admitted range.

## 3. Independent research

### 3.1 HAR inference: why the shipped HAC fails at short T

The shipped estimator is Newey–West (1987) with a declared truncation lag, Bartlett weights, and a t(n − 1) reference:

\[
\hat\sigma^2_{NW} = \hat\gamma_0 + 2\sum_{j=1}^{L}\left(1-\frac{j}{L+1}\right)\hat\gamma_j,
\qquad t=\frac{\bar x}{\sqrt{\hat\sigma^2_{NW}/T}}.
\]

This is the small-b asymptotic approximation: L grows with T but L/T → 0. The approximation ignores the bias and variance of the variance estimator. At short T the estimator is biased downward and highly variable, so the t-statistic has heavier tails than t(T − 1). The problem is worst when the bandwidth is a large fraction of the sample, which is exactly the 24–60 period region.

Kiefer and Vogelsang (2005) replace small-b with fixed-b asymptotics: M = bT with b fixed. The t-statistic has a nonstandard limiting distribution that depends on the kernel and b. They provide a cubic critical-value function for the Bartlett kernel. This audit used their 97.5% coefficients from Table I:

\[
cv_{0.975}(b) = 1.9600 + 2.9694b + 0.4160b^2 - 0.5324b^3.
\]

Lazarus, Lewis, Stock and Watson (2018) give the practical rule used here: for Newey–West, \(S=\lfloor1.3\sqrt{T}\rfloor\) with fixed-b critical values; for a single restriction, the EWC test is better. The EWC estimator projects the centered series on type II cosines:

\[
\hat\lambda_j=\sqrt{\frac{2}{T}}\sum_{t=1}^{T} e_t\cos\left(\frac{\pi j(t-1/2)}{T}\right),\quad
\hat\Omega_{EWC}=\frac{1}{\nu}\sum_{j=1}^{\nu}\hat\lambda_j^2,
\quad
t_{EWC}=\frac{\bar e}{\sqrt{\hat\Omega_{EWC}/T}},
\]

with \(\nu=\lfloor0.4T^{2/3}\rfloor\) and a \(t_\nu\) reference. Under fixed-b asymptotics the reference is \(t_\nu\) (Müller 2004; LLSS 2018; the ForeComp implementation uses exactly this formula and bandwidth). For iid normal data the construction is exact: the K projections are independent N(0, σ²), so the statistic is t_K. The simulation at φ = 0 confirms this: 0.0555 at T = 24 and 0.0503 at T = 60.

The measured size table (4,000 replications, seed 20261210, nominal 5%) is the core evidence:

| φ | T | iid t | NW(8), shipped | NW, LLSS fixed-b | EWC |
| --- | --- | --- | --- | --- | --- |
| 0.0 | 24 | 0.055 | **0.201** | 0.064 | 0.056 |
| 0.3 | 24 | 0.154 | **0.218** | 0.088 | 0.058 |
| 0.6 | 24 | 0.337 | **0.258** | 0.119 | 0.067 |
| 0.9 | 24 | 0.689 | **0.485** | 0.349 | 0.228 |
| 0.0 | 60 | 0.054 | **0.099** | 0.056 | 0.050 |
| 0.3 | 60 | 0.150 | **0.116** | 0.064 | 0.054 |
| 0.6 | 60 | 0.341 | **0.143** | 0.078 | 0.061 |
| 0.9 | 60 | 0.686 | **0.355** | 0.243 | 0.213 |
| 0.0 | 250 | 0.049 | **0.059** | 0.050 | 0.052 |
| 0.3 | 250 | 0.161 | **0.076** | 0.057 | 0.056 |
| 0.6 | 250 | 0.332 | **0.096** | 0.065 | 0.058 |
| 0.9 | 250 | 0.662 | **0.270** | 0.148 | 0.148 |

Monte Carlo SE is at most 0.008. A corrected prewhitened diagnostic (separate run, seed 777001, 4,000 replications) gives 0.110 at φ = 0.6, T = 60; 0.056 at T = 250; and 0.094 at φ = 0.9, T = 250. It is not a full grid and is not recommended at 60. An earlier version of that diagnostic had a scaling error and is discarded.

Three conclusions follow. First, the shipped HAC is not valid at 24 periods under any dependence, and is invalid at 60 under moderate dependence. Second, fixed-b with the LLSS bandwidth is an improvement but still misses the 0.075 tolerance at 24–60 periods for φ = 0.6 (0.078 at 60 is marginal; 0.119 at 24 is not). Third, EWC is the only method in this comparison that meets the tolerance across the moderate-dependence grid.

The EWC boundary is not unlimited. At φ = 0.7, T = 60, size is 0.079; at φ = 0.75 it is 0.091; at φ = 0.8 it is 0.101; at φ = 0.85 it is 0.144. At T = 250 the values are 0.058, 0.067, 0.082 and 0.099. Increasing ν does not fix this: at φ = 0.9, T = 60, ν = 6 gives 0.216, ν = 12 gives 0.371, ν = 15 gives 0.426. A larger ν lowers the t_ν critical value and adds variance. The principled response is a persistence gate, not a larger bandwidth.

### 3.2 The bootstrap is not a safety net

The circular block bootstrap (Künsch 1989; Politis and Romano 1994) is a valid way to approximate the sampling distribution of a statistic under weak dependence, but only if the statistic is studentized or the bootstrap is centered at the null. The shipped code resamples the observed series and computes the share of bootstrap means at or below zero. That is a percentile p-value of an *uncentered* distribution. It is not a test of H0: mean = 0; it is a statement about where zero falls in the bootstrap distribution. It also does not studentize, so it inherits the variance-estimation problem.

Measured size (1,000 replications; 400 block draws; 200 stationary draws; seed 20261210):

| Process | T | Circular block, L = 8 | Stationary, mean block 8 |
| --- | --- | --- | --- |
| AR(1) φ = 0.6 | 60 | **0.155** | **0.185** |
| AR(1) φ = 0.6 | 120 | **0.112** | **0.129** |
| AR(1) φ = 0.6 | 250 | **0.098** | **0.111** |
| AR(1) φ = 0.9 | 250 | **0.288** | **0.230** |

Longer blocks help but do not repair the test: at φ = 0.6, T = 250, L = 16 gives 0.113 and L = 24 gives 0.105; at φ = 0.9, L = 16 gives 0.183 and L = 24 gives 0.165. The block bootstrap is therefore not an equivalent alternative to EWC. The campaign currently accepts it as one.

The Politis–White (2004) automatic block-length rule and the Patton–Politis–White (2009) correction are the right way to choose L if a block method is retained. They do not fix the unstudentized p-value. A studentized bootstrap-t, or a null-centered bootstrap of the mean, is required.

### 3.3 Panels, clusters and the unit of inference

Petersen (2009) shows that the correct standard error depends on the source of dependence. A firm effect needs firm clustering; a time effect needs Fama–MacBeth (1973) or time clustering; both need a combination. Pooled OLS with HC3 is not enough. Cameron, Gelbach and Miller (2011) and Cameron and Miller (2015) show that the cluster-robust variance estimator is downward biased when the number of clusters G is small; the minimum practice is a t(G − 1) reference, and G below about 20–30 needs a wild cluster bootstrap or a refusal. MacKinnon and Webb (2023) document the failure modes with few treated or control clusters. Ibragimov and Müller (2010) give a t-statistic based on few independent groups, which is a useful conservative fallback.

The Crucible code does not implement any of this. `data.py:295` requires only two clusters. `estimators.py:325` adds a `FEW_CLUSTERS` warning below 20. The covariance uses `use_correction=True` (`estimators.py:259`), but statsmodels reports `df_resid = n − k`, not G − 1. The diagnostic confirms it: with G = 5 and 200 rows, `df_resid = 198`. An illustrative t = 2.5 gives p = 0.013 with df 198 and p = 0.067 with df 4. The code would call the first significant and the second not. That is a material difference for a weak effect.

The panel label is a separate problem. `PANEL` requires an entity and a cluster or time column (`contract.py:167`), but `_matrix` (`estimators.py:29`) only collects the predictors and controls; `_design` (`estimators.py:58`) adds a constant. There is no within transformation, no entity dummy, no time effect and no Fama–MacBeth. A synthetic panel with a correlated entity effect shows the consequence: true β = 0.5, pooled β = 1.295, within β = 0.522. The label `PANEL` promises a panel method the code does not run. The prior review flagged this (REC-STAT-03) and it is still open.

`DIFF_IN_MEANS` and `LOGIT` also ignore declared dependence. The contract accepts a `PANEL` design with `DIFF_IN_MEANS` and a declared cluster column, provided the covariance is `CLASSICAL` and the family is the single term (`contract.py:195`). The Welch test then treats all rows as independent. A crafted spec with `design = PANEL`, `variables.cluster = entity` and `DIFF_IN_MEANS` passes validation. Logit accepts only classical or HC3 (`contract.py:197`); statsmodels 0.14.6 does support cluster covariance for Logit, but it has the same n − k reference, so enabling it without the G − 1 fix would repeat the defect.

### 3.4 Multiple testing and researcher degrees of freedom

Holm (1979) controls the family-wise error rate under arbitrary dependence. Benjamini–Hochberg (1995) controls the false discovery rate under independence or positive regression dependence on a subset; Benjamini–Yekutieli (2001) controls it under arbitrary dependence at a higher cost. The Crucible contract allows `BH` without a dependence assumption (`estimators.py:18`, `_family`). For a small declared family of 2–30 terms, Holm is the safer default. If BH is retained, the specification should declare the dependence rationale or use BY; the result should record which. This is a small but real specification degree of freedom.

The HAC lag is another. The contract allows any integer 1–252 above the overlap (`contract.py:190–198`). The lag changes the verdict: at φ = 0, T = 24, size runs from 0.086 at lag 2 to 0.279 at lag 12; at φ = 0.6, T = 60, from 0.145 at lag 5 to 0.188 at lag 2. A researcher who wants a smaller p-value can choose a lag, and the result records the choice but not a rule. The same is true of the block length and the choice between HAC and block bootstrap. These are selection degrees of freedom that the campaign's trial count does not see. The fix is to make the test a declared rule (EWC, or LLSS fixed-b with a fixed bandwidth rule), not a free parameter.

The placebo has a similar issue. `_placebo` permutes the outcome and refits (`estimators.py:_placebo`). Under serial dependence, a permutation destroys the dependence and the placebo null is not the null of the HAC test. The code labels the placebo as not causal, but not as invalid under dependence. Restrict it to cross-sectional designs or use a block permutation.

### 3.5 Power, effect sizes and the pilot

Harvey, Liu and Zhu (2016) argue that a new factor should clear a t-statistic near 3 after multiple testing. Gu, Kelly and Xiu (2020), Hou, Xue and Zhang (2020), Jensen, Kelly and Pedersen (2023) and McLean and Pontiff (2016) show that most published cross-sectional effects are small, fragile or decayed. A realistic rank IC in an equity cross-section is typically a few hundredths, not a tenth. The exact value depends on the universe, the horizon and the period; this audit uses 0.03 and 0.05 with an IC SD of 0.15 as an *illustrative* range, not a market estimate. The observed IC SD and lag-1 autocorrelation should replace these values in any real design.

Under AR(1) φ = 0.6 and IC SD 0.15, the simulated power of EWC is:

| T | IC 0.03 | IC 0.05 |
| --- | --- | --- |
| 60 | 0.12 | 0.25 |
| 120 | 0.16 | 0.40 |
| 250 | 0.34 | 0.73 |
| 500 | 0.59 | 0.95 |

The shipped HAC has higher power because it over-rejects: 0.23/0.40 at 60, 0.47/0.81 at 250, 0.69/0.97 at 500. The LLSS fixed-b test is between: 0.15/0.28 at 60, 0.36/0.73 at 250, 0.59/0.95 at 500. The higher power of the anti-conservative tests is not a virtue; it is the other side of the size distortion.

The normal-approximation minimum detectable effect at 80% power is \(2.8016\sqrt{LRV/T}\), with \(LRV=\sigma^2(1+\rho)/(1-\rho)\) under AR(1). At IC SD 0.15:

| φ | T = 24 | T = 60 | T = 250 | T = 500 |
| --- | --- | --- | --- | --- |
| 0.0 | 0.086 | 0.054 | 0.027 | 0.019 |
| 0.3 | 0.117 | 0.074 | 0.036 | 0.026 |
| 0.6 | 0.172 | 0.109 | 0.053 | 0.038 |
| 0.9 | 0.374 | 0.236 | 0.116 | 0.082 |

These are screens, not guarantees; the EWC power at 60 is lower than the normal approximation because the t_ν critical value is larger. The implication is robust: a 60-period IC series cannot detect an IC of 0.03 at any credible power, and cannot detect 0.05 at 80% power. A 250-period series can detect about 0.05 at 73% power under EWC. A 500-period series can detect about 0.04. The 10-experiment pilot must therefore either use long test windows, pool contiguous IC periods across folds with a dependence-aware method, or accept `UNRESOLVED_UNDERPOWERED` results. It must not report a null as evidence of no effect.

### 3.6 Non-AR(1) processes

The assignment asks for MA overlap, heavy tails, GARCH and a regime shift. The results (3,000 replications; block 800 rows, 300 draws; seed 424242) are:

| Process | T | NW(8) | EWC | Block L = 8 |
| --- | --- | --- | --- | --- |
| MA(4), θ = 0.5 (overlapping-target-like) | 60 | 0.117 | 0.053 | 0.136 |
| MA(4), θ = 0.5 | 250 | 0.081 | 0.054 | 0.084 |
| AR(1) φ = 0.6, t(5) innovations | 60 | 0.145 | 0.069 | 0.149 |
| AR(1) φ = 0.6, t(5) innovations | 250 | 0.090 | 0.061 | 0.111 |
| GARCH(1,1), ω = 0.05, α = 0.10, β = 0.85 | 60 | 0.091 | 0.047 | 0.113 |
| GARCH(1,1) | 250 | 0.053 | 0.049 | 0.044 |
| Regime φ = 0.2 → 0.8 at mid-sample | 60 | 0.169 | 0.072 | 0.219 |
| Regime φ = 0.2 → 0.8 | 250 | 0.128 | 0.062 | 0.143 |

EWC is the only method that stays near 0.05–0.07 across these processes. The block bootstrap is anti-conservative in every dependent process at 60 periods. HAC is borderline under GARCH at 60 (0.091) and fails under MA and the regime shift. These are synthetic processes, not market IC series; they test the inference method, not a market.

### 3.7 What this study does not establish

The evidence is synthetic. It does not establish the dependence structure of a real IC series, the true distribution of ICs, or the economic magnitude of any effect. The GARCH process has no leverage or regime component; the regime shift is a single change in persistence, not a market regime. The power calculations assume a normal mean model and an AR(1) dependence; a real IC series may have cross-sectional dependence, time-varying variance and jumps. The 0.03–0.05 IC range is illustrative. The EWC result is consistent with the published Monte Carlo evidence in LLSS (2018), but this audit did not reproduce their full ARMA/GARCH design; it used a smaller grid. No real data, provider or campaign was run.

## 4. Findings

### S06-F01 — The shipped HAC rank-IC test is anti-conservative at short and moderate lengths

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** REPLACE · **Effort** M
- **Component** Whetstone IC inference · **Readiness** R-09 · **WP** S06-WP01
- **Locations** `src/research/whetstone_v1/engine.py:152` (`_hac_mean`), `:317` (significance), `src/research/whetstone_v1/contract.py:190–198`, `tests/test_inference_calibration_v1.py:141–152`
- **Current behaviour** Newey–West with the declared lag, Bartlett weights and a t(n − 1) reference. At a nominal 5% it rejects 20.1% at 24 periods under iid, 25.8% at 24 with φ = 0.6, 14.3% at 60 with φ = 0.6, and 9.6% at 250 with φ = 0.6.
- **Evidence** `VERIFIED-RUN`: 4,000 replications per cell, seed 20261210, `python -s` script in scratch; MC SE ≤ 0.008. `VERIFIED-CODE`: the formula and reference. The EWC control gives 0.056/0.067/0.061/0.058 at the same cells. `REPORTED`: LLSS 2018 recommend fixed-b or EWC because small-b HAC over-rejects at short T.
- **Root cause** Small-b asymptotics with a bandwidth that is a large fraction of T; downward-biased and variable variance estimator; t(n − 1) reference; a free lag that is not tied to a rule.
- **Recommendation** Make EWC the default: ν = floor(0.4 T^(2/3)), t_ν reference, record the method and ν. If Newey–West is retained, use S = floor(1.3√T) and fixed-b critical values, and refuse it below 250 periods. Refuse the free-lag path or require a declared rule.
- **Alternatives** Fixed-b only (0.078 at 60, 0.119 at 24 for φ = 0.6; misses the tolerance); prewhitened NW (0.110 at 60, 0.056 at 250; not enough at 60); block bootstrap (worse, F03); effective-n t (heuristic, not a valid test).
- **References** Newey & West 1987; Andrews 1991; Kiefer & Vogelsang 2005; Lazarus, Lewis, Stock & Watson 2018; Müller 2004.
- **Expected benefit** Size near nominal; fewer false IC passes; one declared rule instead of a free parameter.
- **Scientific risks** Lower power at short T; some current `INCREMENTAL_SKILL_SUPPORTED` results become `UNRESOLVED`. That is the correct direction.
- **Dependencies** S07 (purge/handoff), S09 (campaign counts), S04 (MDE screen).
- **Verification** A new calibration test asserts size ≤ 0.075 for the selected method at T = 24, 60, 250 and φ ≤ 0.6, and ≤ 0.08 at φ = 0.7; the same test fails for the old method. A result records `ic_inference_method: EWC`, `ic_inference_nu`, `ic_lag1_autocorrelation` and `ic_effective_periods`.

### S06-F02 — The 24-period floor is the worst-calibrated point and has no power screen

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** REPLACE · **Effort** M
- **Component** Whetstone classification · **Readiness** R-09 · **WP** S06-WP01, S06-WP04
- **Locations** `src/research/whetstone_v1/engine.py:199–208`, `tests/test_inference_calibration_v1.py`
- **Current behaviour** Below 24 periods the result is unresolved. At 24 periods, the shipped HAC rejects 20–26% under iid/moderate dependence; the block bootstrap at 60 rejects 15.5%. The floor was chosen from a size measurement at 60, not at 24. The 24-period MDE at φ = 0.6 is about 0.172 IC units (SD 0.15), so the test cannot detect a realistic IC.
- **Evidence** `VERIFIED-RUN`: the size table; the MDE table. `VERIFIED-CODE`: `MINIMUM_IC_PERIODS = 24` and the classification. `RECORDED`: `docs/whetstone_v001.md:59` still says ten periods and t > 2, which no longer matches the code.
- **Root cause** The floor is a size-only gate, applied to methods that are not calibrated at the floor, and there is no power gate.
- **Recommendation** Use a method-specific minimum: EWC 24 for size, but classify at 24 only if the declared minimum effect is at or above the observed MDE; otherwise `UNRESOLVED_UNDERPOWERED`. For any retained HAC with fixed-b critical values, require T ≥ 250; for any retained block bootstrap, T ≥ 250 and a studentized/null-centered p-value. Add the MDE and the power at the declared effect to every result. Correct the documentation.
- **Alternatives** Raise the floor to 60 or 120 (simple but discards short, valid EWC results); no floor and always report the MDE (less protective); a sequential test (not justified at this scale).
- **References** LLSS 2018; Harvey, Liu & Zhu 2016; the power arithmetic in §3.5.
- **Expected benefit** No result is called `NO_INCREMENTAL_SKILL` when the design could not detect a plausible effect.
- **Scientific risks** More unresolved results; a smaller apparent campaign yield. That is honest.
- **Dependencies** S04 (falsifier/MDE), S09 (campaign yield), S07.
- **Verification** A 24-period null under EWC has size ≤ 0.075; a 24-period weak signal is `UNRESOLVED_UNDERPOWERED`, not `NO_INCREMENTAL_SKILL`; a 60-period IC 0.05 result is unresolved. The MDE is printed in the result and the report.

### S06-F03 — The circular block-bootstrap p-value is uncalibrated and is not a null test

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** REPLACE · **Effort** M
- **Component** Whetstone block inference · **Readiness** R-09 · **WP** S06-WP01
- **Locations** `src/research/whetstone_v1/engine.py:176–196` (`_block_means`), `:305–315` (p-value), `contract.py:199–204`
- **Current behaviour** Circular block bootstrap of the mean, p = 2 × min(share ≤ 0, share ≥ 0). The bootstrap is uncentered and unstudentized. Size: 0.155 at 60, 0.112 at 120, 0.098 at 250 for φ = 0.6; 0.288 at φ = 0.9, T = 250. Longer blocks (24) still give 0.105/0.165.
- **Evidence** `VERIFIED-RUN`: 1,000 replications, 400 draws; a second run with 800 replications and 300 draws agrees qualitatively. `VERIFIED-CODE`: the percentile formula. `REPORTED`: Künsch 1989; Politis & Romano 1994; the studentized bootstrap is required for better accuracy.
- **Root cause** A percentile p-value of an uncentered distribution; no studentization; the dependence is only partially captured by the block mean.
- **Recommendation** Do not accept `BLOCK_BOOTSTRAP` as an equivalent method until it passes calibration. Replace it with EWC, or implement a studentized/null-centered block bootstrap with a predeclared block-length rule (Politis–White, Patton–Politis–White) and T ≥ 250. Record the p-value construction.
- **Alternatives** Keep the block as a descriptive interval only (label it, do not use it for classification); a wild bootstrap; a subsampling p-value.
- **References** Künsch 1989; Politis & Romano 1994; Politis & White 2004; Patton, Politis & White 2009.
- **Expected benefit** Removes a method that looks dependence-aware but over-rejects more than the HAC it replaces.
- **Scientific risks** Fewer classification paths; some experiments become unresolved.
- **Dependencies** S06-F01, S12 (campaign gate).
- **Verification** A calibration test for the replacement (or the removal) at T = 60, 120, 250 and φ = 0.6/0.9; the old method fails the ≤ 0.075 criterion; the new result records the p-value construction.

### S06-F04 — The recorded 0.07 size at 250 periods is a small-sample artefact

- **Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** OPTIMISE · **Effort** S
- **Component** Calibration record · **Readiness** R-09 · **WP** S06-WP02
- **Locations** `AGENTS.md:22`, `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md:82–88`, `tests/test_inference_calibration_v1.py:151–152`
- **Current behaviour** The record says the HAC size is 0.07 at 250 periods. The acceptance test uses 200 draws and asserts only ≤ 0.10. A 4,000-draw replication gives 0.096 (MC SE 0.0047); 0.07 is about 1.3 standard errors below that at 200 draws.
- **Evidence** `VERIFIED-RUN`: 4,000 draws, seed 20261210; `VERIFIED-CODE`: the test's `draws=200` and `assertLessEqual(hac_long, 0.10)`. `RECORDED`: the two documents state 0.07.
- **Root cause** A small Monte Carlo sample reported as a point estimate; a test tolerance that is wide relative to the MC error; no MC SE in the record.
- **Recommendation** Correct the record to "about 0.10 (4,000 draws; 95% interval 0.087–0.105)" or run more draws. Increase the test to at least 2,000 draws and assert a band that includes MC error. Record the seed and the number of draws in the test and the report.
- **Alternatives** Keep 200 draws but report the interval and do not quote a point; use a deterministic exact calculation (not available for this statistic).
- **References** This audit's Appendix A; the existing test.
- **Expected benefit** The readiness record and AGENTS.md no longer overstate the calibration.
- **Scientific risks** None; the correction is conservative.
- **Dependencies** S06-WP01, S14 (record/test discipline).
- **Verification** The corrected record matches a 4,000-draw run; the test fails if the reported size is outside the band; the READINESS table cites the draw count.

### S06-F05 — Whetstone inference is optional; a direct run can still pass on the iid t-test

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** EXTEND · **Effort** S
- **Component** Whetstone contract/classification · **Readiness** R-09 · **WP** S06-WP01
- **Locations** `src/research/whetstone_v1/contract.py:180–204`, `engine.py:205–208`, `lab_v1/campaign.py:83–85`
- **Current behaviour** `validate_spec` accepts a spec with no `metrics.ic_inference`. `_classification` then uses `ic_t_stat > 2`. The campaign refuses the path, but a direct `python -m src.research.whetstone_v1 run` does not. `docs/whetstone_v001.md:59` still describes ten periods and t > 2.
- **Evidence** `VERIFIED-RUN`: a spec with no `ic_inference` passed `validate_spec` (scratch diagnostic). `VERIFIED-CODE`: the classification branch. A direct result can therefore be `INCREMENTAL_SKILL_SUPPORTED` on an iid test.
- **Root cause** The inference field was added as optional to preserve V001 compatibility; the campaign gate was added later, but the direct path was not closed.
- **Recommendation** Make `ic_inference` mandatory in `WHETSTONE_EVALUATION_SPEC_V002`. If `IID` is allowed for a descriptive run, label the result `IID_INFERENCE_UNCALIBRATED`, cap the classification at `NO_INCREMENTAL_SKILL` or `UNRESOLVED`, and refuse it in a campaign. Update the docs and the contract version.
- **Alternatives** Keep V001 for historical reproduction and refuse it for new runs; a separate `descriptive` mode.
- **References** The campaign policy; the prior review's R-09 finding.
- **Expected benefit** No direct Whetstone result can claim incremental skill on an iid test.
- **Scientific risks** V001 specs must be re-versioned; historical results remain readable.
- **Dependencies** S12 (campaign), S14 (inventory), S07.
- **Verification** A V002 spec without inference is refused; a V001 result is readable but not classifiable as supported; a direct `IID` run is labelled and capped.

### S06-F06 — `PANEL` is pooled OLS with a panel label

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** EXTEND · **Effort** L
- **Component** Crucible panel estimator · **Readiness** R-09 (and R-02/R-04 aspects) · **WP** S06-WP03
- **Locations** `src/research/crucible_v1/contract.py:167` (panel requires entity and dependence), `estimators.py:29` (`_matrix` ignores entity), `estimators.py:58` (`_design` adds a constant), `estimators.py:273` (`fit`)
- **Current behaviour** A `PANEL` design requires an entity column and a cluster or time column, but the estimator is pooled OLS. There is no within transformation, entity dummy, time effect or Fama–MacBeth. `variables.entity` is validated and then unused.
- **Evidence** `VERIFIED-CODE`: the matrix and design path. `VERIFIED-RUN`: synthetic panel with 200 entities × 10 periods, a correlated entity effect and true β = 0.5 gives pooled β = 1.295 and within β = 0.522. The prior review flagged this as REC-STAT-03; it is still open.
- **Root cause** `PANEL` was added as a design label with cluster/time validation; the estimator was not extended. The label overpromises.
- **Recommendation** Implement entity fixed effects with a within transformation, correct degrees of freedom and a refusal when the primary predictor is absorbed. Record the transformation and the number of effects. Alternatively, rename the design to `POOLED_PANEL` and refuse entity-level claims in a new spec version. Time effects or Fama–MacBeth should be a separate declared option, not implied.
- **Alternatives** Rename only (fast, honest, but leaves the bias); add entity dummies (equivalent to within, more memory); add a `PANEL_FE` estimator (clear but a new profile).
- **References** Petersen 2009; Fama & MacBeth 1973; Abadie et al. 2023.
- **Expected benefit** A panel coefficient is not contaminated by time-invariant entity heterogeneity.
- **Scientific risks** Fixed effects can absorb the economic variation of interest; the absorbed-predictor refusal and a within/between decomposition are required.
- **Dependencies** S09 (interpretation), S04 (claim), S05 (panel data).
- **Verification** A correlated entity effect recovers β = 0.5 under the new path; the pooled path is labelled; a time-invariant predictor is refused; a panel result records the transformation.

### S06-F07 — Clustered inference uses n − k degrees of freedom and admits two clusters

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 · **Disposition** OPTIMISE · **Effort** M
- **Component** Crucible cluster covariance · **Readiness** R-09 · **WP** S06-WP03
- **Locations** `src/research/crucible_v1/data.py:295` (≥ 2 clusters), `estimators.py:259` (`use_correction=True`), `estimators.py:325` (`FEW_CLUSTERS` warning below 20), `contract.py` cluster acceptance
- **Current behaviour** The cluster covariance is computed, but statsmodels reports `df_resid = n − k`, not G − 1. With G = 5 and 200 rows, df = 198. An illustrative t = 2.5 gives p = 0.013 (df 198) versus 0.067 (df 4). The contract accepts two clusters; the only signal is a warning below 20.
- **Evidence** `VERIFIED-RUN`: statsmodels 0.14.6, G = 5/10/30; `df_resid` 198/398/1198; p-values as above. `VERIFIED-CODE`: the `FEW_CLUSTERS` warning and the two-cluster floor. `REPORTED`: Cameron & Miller 2015; MacKinnon & Webb 2023; Petersen 2009.
- **Root cause** The covariance correction is not a reference-distribution correction; the contract has no small-cluster policy.
- **Recommendation** Refuse G < 20 (or 30) for classification, or use a t(G − 1) reference and a wild cluster bootstrap for G < 30. Record G and the reference distribution. Apply the same policy to Logit if cluster covariance is enabled; statsmodels supports it but uses n − k. Add a small-cluster null test.
- **Alternatives** Always use t(G − 1) (simple, conservative); Ibragimov–Müller grouping (few groups); wild cluster bootstrap (better size, more code).
- **References** Petersen 2009; Cameron, Gelbach & Miller 2011; Cameron & Miller 2015; MacKinnon & Webb 2023; Ibragimov & Müller 2010.
- **Expected benefit** A weak cluster-level effect is not called significant on an n − k reference.
- **Scientific risks** More refusals; some cluster designs become unresolved.
- **Dependencies** S05 (cluster labels), S04 (claim), S13 (no security impact).
- **Verification** G = 5 is refused or uses t(4); a G = 5 null rejects ≤ 0.075; a G = 30 weak effect is classified with the correct reference; the result records G and the reference.

### S06-F08 — Power uses row counts for dependent designs, and `NOT_SUPPORTED` can be an underpowered null

- **Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** EXTEND · **Effort** M
- **Component** Crucible power/classification · **Readiness** R-09 · **WP** S06-WP03
- **Locations** `src/research/crucible_v1/estimators.py:199–220` (`_power`), `:180–197` (`_primary`), `contract.py` power fields
- **Current behaviour** `_power` uses n rows, even for a PANEL or CLUSTER design where the effective sample is the number of clusters or periods. A 1,000-row, 10-cluster design can meet `required_n` while being underpowered. `_primary` returns `NOT_SUPPORTED` whenever the adjusted p-value exceeds alpha, regardless of power. The docs say `NOT_SUPPORTED` is not proof of no effect, but the label is used as a result.
- **Evidence** `VERIFIED-CODE`: the formula and the n argument. `VERIFIED-RUN`: the cluster diagnostic shows the effective n is G, not rows. `RECORDED`: the power check is labelled `TWO_SIDED_NORMAL_APPROXIMATION_PREDECLARED` and `post_hoc_is_evidence: false`, which is good, but the n is wrong for dependent designs.
- **Root cause** The power helper was written for a cross-sectional sample; the design information is not passed to it.
- **Recommendation** Pass the effective n (G for cluster, T for time series, n_eff for HAC) and require a declared minimum effect. Add `UNRESOLVED_UNDERPOWERED` when the MDE exceeds the declared effect or the target power is not met. Record the MDE and the power basis. Keep `NOT_SUPPORTED` for an adequately powered null.
- **Alternatives** Remove the power check (worse); always report the normal approximation as a lower bound (better than now but not design-aware).
- **References** The power arithmetic in §3.5; Harvey, Liu & Zhu 2016; LLSS 2018.
- **Expected benefit** A null result states whether it could have detected the declared effect.
- **Scientific risks** More unresolved results; the owner must declare an effect size before the run.
- **Dependencies** S04 (falsifier/MDE), S06-F02, S09.
- **Verification** A 10-cluster design with a small effect is `UNRESOLVED_UNDERPOWERED`; a well-powered null is `NOT_SUPPORTED`; the result records n_eff and MDE.

### S06-F09 — A calibrated test at 60 periods still cannot detect plausible ICs

- **Severity** HIGH · **Confidence** CONFIRMED · **Priority** P0 for the pilot · **Disposition** EXTEND · **Effort** M
- **Component** Research design / Whetstone · **Readiness** R-09, R-10, R-15 · **WP** S06-WP04
- **Locations** `src/research/whetstone_v1/engine.py:290–340`, `docs/pilot_10_experiment_v001.md`, the Whetstone→Temper handoff in `lab_v1/driver.py`
- **Current behaviour** The campaign can classify an IC result at 24 periods, and a typical fold produces 20–60 test periods. The EWC power at 60 periods is 0.12 for IC 0.03 and 0.25 for IC 0.05 (SD 0.15, φ = 0.6). The MDE at 80% is about 0.109 for IC units at 60 periods and 0.053 at 250.
- **Evidence** `VERIFIED-RUN`: 1,500 replications per power cell, seed 20261210; the MDE table. `REPORTED`: the factor literature shows small, fragile effects (Harvey et al. 2016; Gu et al. 2020; Hou et al. 2020; Jensen et al. 2023; McLean & Pontiff 2016). The 0.03–0.05 range is illustrative, not a market estimate.
- **Root cause** Fold lengths are chosen for model training and data availability, not for IC power; the result has no MDE or power record.
- **Recommendation** Require an MDE/power record in every Whetstone result and campaign summary. If the declared minimum effect is below the MDE, mark `UNRESOLVED_UNDERPOWERED` and do not count it as a failed hypothesis. Design the 10-experiment pilot with longer test windows (or pooled contiguous IC periods with a dependence-aware method) and state the expected IC SD and lag-1. Do not require a profitable result; require a powered design.
- **Alternatives** Shorter horizons with more cross-sectional breadth (reduces IC noise but not serial dependence); monthly rather than daily ICs (fewer periods, different dependence); a larger universe (more entities per date).
- **References** Harvey, Liu & Zhu 2016; Gu, Kelly & Xiu 2020; Hou, Xue & Zhang 2020; Jensen, Kelly & Pedersen 2023; McLean & Pontiff 2016; LLSS 2018.
- **Expected benefit** The pilot does not spend trials on designs that cannot detect the declared effect; a null is interpretable.
- **Scientific risks** Longer windows reduce the number of independent experiments; the owner must choose the trade-off explicitly.
- **Dependencies** S09 (pilot protocol), S04 (claim/MDE), S05 (data coverage), S15 (owner workflow).
- **Verification** A 60-period IC 0.05 synthetic experiment is `UNRESOLVED_UNDERPOWERED`; a 500-period IC 0.04 experiment can be classified; the 10-experiment protocol prints the MDE per experiment.

### S06-F10 — Researcher degrees of freedom in bandwidth, correction and placebo; dependence-ignoring profiles

- **Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Disposition** OPTIMISE · **Effort** M
- **Component** Crucible specification · **Readiness** R-09 · **WP** S06-WP03
- **Locations** `src/research/crucible_v1/contract.py:185–204`, `estimators.py:18` (BH), `:43–56` (`_order`), `:247–260` (`_fit_ols`), `:320–330` (few clusters), `_placebo`
- **Current behaviour** The HAC lag is free (1–252, above the overlap); the lag changes size from 0.086 to 0.279 at φ = 0, T = 24. BH is allowed without a dependence assumption. The placebo permutes the outcome, which destroys serial dependence. A `PANEL` design with `DIFF_IN_MEANS` and a declared cluster column is accepted, and the Welch test ignores the dependence.
- **Evidence** `VERIFIED-RUN`: the lag-sensitivity table; a crafted `PANEL` + `DIFF_IN_MEANS` spec passed `validate_spec`. `VERIFIED-CODE`: BH mapping, placebo permutation, the DIFF_IN_MEANS covariance restriction. `REPORTED`: Benjamini & Yekutieli 2001; Holm 1979.
- **Root cause** The contract exposes statistical choices as free fields without a rule; the dependence-aware profiles do not cover every estimator.
- **Recommendation** Predeclare a bandwidth rule (EWC or LLSS fixed-b) and record it; default Holm and allow BH only with a declared dependence rationale or use BY; restrict the placebo to cross-sectional designs or use a block permutation; refuse `DIFF_IN_MEANS` and `LOGIT` on declared dependent designs unless a cluster-robust version with the G ≥ 20 policy is used.
- **Alternatives** Remove the placebo (loses a diagnostic); allow the free choices but record them in the trial count (S09); a single `ROBUST` profile.
- **References** Holm 1979; Benjamini & Hochberg 1995; Benjamini & Yekutieli 2001; Petersen 2009.
- **Expected benefit** The specification no longer contains a menu that can be searched after seeing the result.
- **Scientific risks** Some existing specs are refused; they must be re-versioned.
- **Dependencies** S09 (trial count), S04 (falsifier), S07.
- **Verification** A spec with an arbitrary HAC lag is refused or flagged; a BH family without a rationale is refused; a time-series placebo is refused; a panel diff-in-means is refused.

## 5. Readiness R-09 assessment

**Status: PARTIAL (was PASS).**

| Dimension | Assessment |
| --- | --- |
| Engineering capability | HAC and block-bootstrap code exist; the campaign requires one; lag-overlap and block-length rules exist; the 24-period floor and lag-1/effective-period records exist. There is no EWC, no fixed-b critical value, no MDE/power record, no small-cluster policy and no panel fixed effect. |
| Internal mathematical verification | The shipped tests are anti-conservative at the admitted lengths; the 0.07 record is not reproducible at 4,000 draws; the block p-value is uncentered and unstudentized; the cluster reference is n − k; the panel label is pooled OLS. |
| Synthetic operational evidence | The calibration test has eight tests but only two size points (60 and 250), 300/200 draws, and no EWC, block-bootstrap size, cluster or panel calibration. The existing null and positive controls pass, but they do not measure size at 24 periods or the block-bootstrap size; the null test uses six seeds and a bound of two. |
| External empirical evidence | None. No real IC series, no real dependence structure, no licensed panel. The synthetic AR(1)/MA/GARCH/regime evidence is the only calibration. |

**Internally resolvable deficiencies:** F01–F08 and F10 through WP01–WP03; F09 through WP04. **Genuine external dependencies:** a real IC series to estimate the actual lag-1, IC SD and cross-sectional dependence; a human statistical review of the chosen method; no provider or spend is needed for this work.

**Closure conditions:** a calibration suite that reports size ≤ 0.075 for the selected method across φ ≤ 0.6 (and ≤ 0.08 at φ = 0.7) and T = 24, 60, 250, with MC error and a fixed seed; a power/MDE record in every result; a campaign that records the method, ν/lag, MDE and lag-1; a corrected record; a clean replication on a second checkout. Until then, R-09 is PARTIAL, even though the code path exists.

## 6. Work packages

### S06-WP01 — Rank-IC inference V002: EWC by default, gates, mandatory declaration

**Objective.** Replace the uncalibrated default with a test that controls size at the admitted lengths, and make the inference declaration mandatory.

**Resolves.** S06-F01, S06-F02 (method part), S06-F03, S06-F05.

**Files.** `src/research/whetstone_v1/engine.py`, `src/research/whetstone_v1/contract.py`, `src/research/lab_v1/campaign.py`, `docs/whetstone_v001.md`, new/extended tests.

**Design.** Add `EWC` to `metrics.ic_inference` with no free parameters except the derived ν; implement `_ewc_mean`:

\[
\hat\lambda_j=\sqrt{2/T}\sum_t e_t\cos(\pi j(t-1/2)/T),\quad
\hat\Omega=\nu^{-1}\sum_{j=1}^{\nu}\hat\lambda_j^2,\quad
t=\bar e/\sqrt{\hat\Omega/T},\quad \nu=\lfloor0.4T^{2/3}\rfloor.
\]

Reference: t_ν. Store `ic_inference_method`, `ic_inference_nu`, `ic_p_value_ewc`, `ic_lag1_autocorrelation`, `ic_effective_periods`, `ic_mde_80pct`, `ic_power_at_declared_effect`. Add a high-persistence gate: if `ic_lag1_autocorrelation >= 0.7` (provisional; re-calibrate), classify `UNRESOLVED_HIGH_PERSISTENCE` and do not promote. Make `ic_inference` mandatory in `WHETSTONE_EVALUATION_SPEC_V002`; a V001 spec remains readable but is not classifiable as supported. Remove the uncentered block p-value from classification (keep it as a descriptive interval, if desired) until a studentized version passes calibration. The campaign gate accepts `EWC`; it refuses `IID` and uncalibrated block inference.

**Refusal behaviour.** `IC_INFERENCE_REQUIRED`, `IC_EWC_TOO_SHORT` (T < 24), `IC_HIGH_PERSISTENCE`, `IC_BLOCK_UNCALIBRATED`, `IC_SPEC_VERSION`.

**Tests.** `test_ewc_size_24_60_250`: size ≤ 0.075 for φ ≤ 0.6 and ≤ 0.08 at φ = 0.7 at 4,000 draws (or a precomputed exact fixture); `test_ewc_positive_control`: a strong signal is detected; `test_high_persistence_gate`: φ = 0.85 is `UNRESOLVED_HIGH_PERSISTENCE`; `test_inference_required`: a spec without it is refused; `test_block_not_used_for_classification`: a block-only result is not `INCREMENTAL_SKILL_SUPPORTED`; `test_v001_readable_not_classifiable`.

**Acceptance.** The calibration table passes; a campaign with EWC runs; a V001 spec is refused for a new run; the result records the method, ν, MDE and lag-1; the docs match.

**Non-goals.** No change to the purge, the model registry or the Temper handoff. No provider call. No real data.

### S06-WP02 — Calibration suite and record correction

**Objective.** Make the calibration a regression test with declared tolerances, MC error and a fixed seed; correct the 0.07 record.

**Resolves.** S06-F04, the test-effectiveness part of F02.

**Files.** `tests/test_inference_calibration_v1.py` (or a new `tests/test_inference_calibration_v2.py`), `tests/offline_inventory.json`, `AGENTS.md`, `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md`, `reports/implementation_v001/READINESS.md`, `docs/whetstone_v001.md`.

**Design.** Add a deterministic calibration table with processes AR(1) φ ∈ {0, 0.3, 0.6, 0.9}, MA(4), t(5), GARCH(1,1) and a regime shift; T ∈ {24, 60, 250}; methods: old HAC, EWC, fixed-b, block. Use 4,000 draws for the size cells and 1,500 for power; a fixed seed; report MC SE. Assert the selected method's size ≤ 0.075 for φ ≤ 0.6, ≤ 0.08 at φ = 0.7 and T ≥ 24, and ≤ 0.10 for φ = 0.9 (or mark it unresolved). Assert the old method fails the same bound. Replace the 200-draw 0.07 claim with "about 0.10 (0.087–0.105)" or increase the draws. The runtime must stay within the reviewed budget (target ≤ 90 seconds for the module; the scratch grid ran in 11 seconds).

**Tests.** `test_calibration_table_matches_recorded_values`; `test_old_hac_fails_tolerance`; `test_ewc_passes_tolerance`; `test_mc_error_reported`; `test_record_cites_draws_and_seed`.

**Acceptance.** The test module passes in the guarded suite; the inventory is updated with a real reason; the record matches the test; no threshold is loosened to make the old method pass.

**Non-goals.** No new production estimator (WP01 owns it); no full 100-experiment suite.

### S06-WP03 — Crucible inference hardening

**Objective.** Fix the panel, cluster, power and specification-menu defects in Crucible.

**Resolves.** S06-F06, S06-F07, S06-F08, S06-F10.

**Files.** `src/research/crucible_v1/contract.py`, `estimators.py`, `runner.py`, `docs/crucible_v001.md`, tests.

**Design.** Introduce `CRUCIBLE_INVESTIGATION_SPEC_V002` for the changed semantics:

1. `PANEL` is either `PANEL_FE` (within transformation, entity effects, absorbed-predictor refusal, recorded effects) or `POOLED_PANEL` (honest label, no entity claim). The old `PANEL` alias is refused for new specs; V001 results remain readable.
2. Cluster: require G ≥ 20 for classification; use t(G − 1) for the p-value and CI; offer a wild cluster bootstrap for G < 30; record G and the reference. Refuse G < 20 unless the owner explicitly accepts `CLUSTER_SMALL_G_DESCRIPTIVE` (no classification).
3. Power: pass n_eff (G for cluster, T for time series, n_eff for HAC) and record the MDE; add `UNRESOLVED_UNDERPOWERED`; keep `NOT_SUPPORTED` for an adequately powered null.
4. HAC: require a bandwidth rule (LLSS S = floor(1.3√T) with fixed-b critical values, or EWC); remove the free lag for new specs; keep the old lag only in V001.
5. Multiple testing: default Holm; BH only with a declared dependence rationale or use BY; record the choice.
6. Placebo: restrict to cross-sectional designs or use a block permutation for time series.
7. `DIFF_IN_MEANS` and `LOGIT`: refuse a declared dependent design unless a cluster-robust version with the G policy is used; logit cluster covariance is supported by statsmodels 0.14.6 but needs the t(G − 1) fix.

**Refusal behaviour.** `PANEL_FE_ABSORBED_PREDICTOR`, `CLUSTER_TOO_FEW`, `CLUSTER_REFERENCE_REQUIRED`, `HAC_BANDWIDTH_RULE_REQUIRED`, `BH_NEEDS_DEPENDENCE_ASSUMPTION`, `PLACEBO_TIME_SERIES_UNSUPPORTED`, `DEPENDENT_DIFF_IN_MEANS`, `DEPENDENT_LOGIT_WITHOUT_CLUSTER`.

**Tests.** `test_panel_fe_recovers_correlated_effect` (β = 0.5); `test_pooled_panel_is_labelled`; `test_cluster_g5_refused_or_t4`; `test_cluster_null_g5_size`; `test_power_uses_effective_n`; `test_underpowered_not_supported`; `test_free_hac_lag_refused_v002`; `test_bh_without_rationale_refused`; `test_time_series_placebo_refused`; `test_panel_diff_in_means_refused`.

**Acceptance.** The diagnostics reverse; the cluster G = 5 case is refused or uses t(4); the panel bias is removed; a well-powered null is `NOT_SUPPORTED`, an underpowered one is `UNRESOLVED_UNDERPOWERED`; the docs and contract version match.

**Non-goals.** No causal inference, no IV/DML, no new estimator family beyond FE; no real data.

### S06-WP04 — MDE and power integration with the campaign and handoff

**Objective.** Make every IC result state what effect it could detect, and stop the pilot from treating an underpowered null as a failed hypothesis.

**Resolves.** S06-F02 (power part), S06-F09, S06-F08 (interface).

**Files.** `src/research/whetstone_v1/engine.py`, `src/research/lab_v1/campaign.py`, `src/research/lab_v1/driver.py`, `src/research/lab_v1/investigation.py` (interface with S04), `docs/pilot_10_experiment_v001.md`, tests.

**Design.** Add `metrics.minimum_effect` (declared before the run) and result fields `ic_mde_80pct`, `ic_power_at_minimum_effect`, `ic_lag1_autocorrelation`, `ic_effective_periods`, `ic_power_basis`. The MDE uses the observed IC SD and lag-1:

\[
MDE_{80} = 2.8016\sqrt{\frac{\hat\sigma^2_{IC}(1+\hat\rho)}{(1-\hat\rho)T}}
\]

when \(\hat\rho>0\), else \(2.8016\hat\sigma_{IC}/\sqrt{T}\). Label it `SCREEN_NOT_GUARANTEE`. If `minimum_effect < MDE`, return `UNRESOLVED_UNDERPOWERED` and record it. The campaign summary counts these separately from `NO_INCREMENTAL_SKILL`. The investigation handoff (S04) carries the MDE and the declared effect; a card whose declared effect is below the MDE is deferred with a reason, not rejected. The pilot protocol prints the MDE per experiment.

**Tests.** `test_mde_from_observed_sd_and_lag1`; `test_underpowered_result_is_not_no_skill`; `test_campaign_counts_underpowered_separately`; `test_handoff_carries_mde`; `test_pilot_protocol_prints_mde`.

**Acceptance.** A 60-period IC 0.05 result is `UNRESOLVED_UNDERPOWERED`; a 500-period IC 0.04 result can be classified; the campaign report shows the MDE; the pilot protocol includes the arithmetic and the required IC length.

**Non-goals.** No guarantee of 80% power; no real data; no change to the financial claim.

## 7. External dependencies

- A licensed point-in-time panel with a long enough IC series to estimate the real lag-1, IC SD and cross-sectional dependence. Without it, the calibration is synthetic.
- A named human statistical review of the chosen method and the 0.7 persistence gate. The owner is a mathematics student; this can be the owner's own review, but it must be recorded as a human judgment, not an assistant claim.
- No provider, spend, credential or data acquisition is required for the code work in WP01–WP04. The external panel is needed only for the empirical calibration and the pilot.

## 8. Preserve

- HAC is refused for `PANEL`; the `TIME_SERIES` unique-time rule is correct.
- The lag-overlap rule and the block-length ≥ horizon rule.
- The 24-period floor as a *floor* (never remove it; add a power gate on top).
- Deterministic seeds and exact reproduction of the calibration fixtures.
- Strict spec validation, write-once results, `authorises: []` and the association-only wording.
- Horizon purge, train-only scaling, the explicit baseline, the refusal of test-fold tuning.
- Logit separation and non-convergence refusals; Welch's observational label.
- The placebo and power `post_hoc_is_evidence: false` labels.
- The existing null and positive controls; the EWC replacement must keep them.

## 9. Cross-component notes

- **S07 (Whetstone/ML):** The EWC change must not alter the purge or the handoff. The new result fields (`ic_mde`, `ic_power`, `ic_lag1`) flow to the Lab driver and the Temper handoff. The rank-IC primary metric stays; the pooled skill ratio remains secondary. Coordinate the spec version with S07.
- **S09 (selection/confirmation):** EWC will turn some false positives into nulls, so the campaign trial count and the DSR/PBO family change. The 10-experiment power arithmetic in this report is an input to the Objective A protocol. The 0.07 record correction must reach the readiness table before the pilot.
- **S04 (Investigation/M gate):** The MDE/power screen should become a mechanical check in the investigation handoff; a card whose declared effect is below the MDE is deferred, not rejected. The `UNRESOLVED_UNDERPOWERED` label must not be counted as a failed hypothesis by the M profile.
- **S05 (PIT/data):** The real IC series length and the delisting universe determine the achievable MDE. A panel with 60 test dates per fold is not enough for IC 0.03; the data plan must include enough history.
- **S12 (conductor):** The campaign gate currently accepts `BLOCK_BOOTSTRAP`; it must accept `EWC` and either fix or refuse the uncalibrated block path. The campaign summary must carry the method, ν, MDE and lag-1.
- **S14 (verification):** The new calibration tests add runtime and need inventory entries with real reasons. The 11-second scratch grid is a target; the guarded suite must not grow by minutes. The corrected record is a documentation change, not a test weakening.
- **S13 (security):** The free HAC lag and the method menu are specification-manipulation risks, not security vulnerabilities. No credential, provider or filesystem path is involved.

## Appendix A — Diagnostics performed

All scripts ran with `python -s` on Windows, from the repository root; they wrote only to `C:\Users\runni\AppData\Local\Temp\`. No repository file was written by a diagnostic. The scripts are not committed (scratch only); the formulas and seeds are given here so the results can be reproduced.

1. `s06_mc.py` (seed 20261210; 4,000 rows per size cell; 1,500 per power cell; 10.6 s). Generated AR(1) series, computed iid t, shipped NW(8), LLSS NW (S = floor(1.3√T)) with the Kiefer–Vogelsang 97.5% Bartlett critical value, EWC (ν = floor(0.4T^(2/3)), t_ν), and corrected prewhitened NW. Also ran a circular block bootstrap (1,000 rows, 400 draws) and a stationary bootstrap (1,000 rows, 200 draws, mean block 8), and the MDE table.
2. `s06_focus.py` (seed 777001; 4,000 rows). Lag sensitivity (2, 3, 5, 8, 12), corrected prewhitening, EWC ν variants (0.4/0.8/1.0/1.5 T^(2/3)), block lengths 8/16/24 (800 rows, 300 draws).
3. `s06_boundary.py` (seed 314159; 4,000 rows). EWC size at φ = 0.7, 0.75, 0.8, 0.85; statsmodels cluster `df_resid` and p-values at G = 5, 10, 30 (40 rows per cluster).
4. `s06_processes.py` (seed 424242; 3,000 rows; 800 rows/300 draws for the block). MA(4) θ = 0.5, AR(1) φ = 0.6 with t(5) innovations, GARCH(1,1) (ω = 0.05, α = 0.10, β = 0.85), and a persistence regime shift 0.2 → 0.8 at mid-sample. An earlier version of this script standardized each row and forced the mean to zero; it was discarded and the script was rerun without demeaning.
5. `s06_contract.py` (seed 9). Panel bias: 200 entities × 10 periods, correlated entity effect, true β = 0.5; pooled OLS vs within. `WC.validate_spec` on a spec with no `ic_inference`; `CC.validate_spec` on a `PANEL` + `DIFF_IN_MEANS` spec with a cluster column.
6. `python -s` Logit cluster check (statsmodels 0.14.6): `cov_type='cluster'` works, `df_resid = 398` for 400 rows and 20 clusters, so the n − k reference defect applies if Logit cluster is enabled.

Key outputs are in the tables above. The measured 0.14 at 60 periods reproduces the record; the measured 0.096 at 250 does not reproduce the recorded 0.07. The Monte Carlo SE is reported with each cell in the JSON outputs; the tables round to three decimals.

## Appendix B — References

- Andrews, D. W. K. (1991). Heteroskedasticity and autocorrelation consistent covariance matrix estimation. *Econometrica* 59(3), 817–858.
- Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate. *Journal of the Royal Statistical Society: Series B* 57(1), 289–300.
- Benjamini, Y., & Yekutieli, D. (2001). The control of the false discovery rate in multiple testing under dependency. *Annals of Statistics* 29(4), 1165–1188.
- Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2011). Robust inference with multiway clustering. *Journal of Business & Economic Statistics* 29(2), 238–249.
- Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. *Journal of Human Resources* 50(2), 317–372.
- Fama, E. F., & MacBeth, J. D. (1973). Risk, return, and equilibrium: empirical tests. *Journal of Political Economy* 81(3), 607–636.
- Gu, S., Kelly, B., & Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies* 33(5), 2223–2273.
- Harvey, C. R., Liu, Y., & Zhu, H. (2016). … and the cross-section of expected returns. *Review of Financial Studies* 29(1), 5–68.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2), 65–70.
- Hou, K., Xue, C., & Zhang, L. (2020). Replicating anomalies. *Review of Financial Studies* 33(5), 2019–2133.
- Ibragimov, R., & Müller, U. K. (2010). t-statistic based correlation and heterogeneity robust inference. *Journal of Business & Economic Statistics* 28(4), 453–468.
- Jensen, T. I., Kelly, B., & Pedersen, L. H. (2023). Is there a replication crisis in finance? *Journal of Finance* 78(5), 2463–2519.
- Kiefer, N. M., & Vogelsang, T. J. (2005). A new asymptotic theory for heteroskedasticity–autocorrelation robust tests. *Econometric Theory* 21(6), 1130–1164.
- Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics* 17(3), 1217–1241.
- Lazarus, E., Lewis, D. J., Stock, J. H., & Watson, M. W. (2018). HAR inference: recommendations for practice. *Journal of Business & Economic Statistics* 36(4), 541–559.
- MacKinnon, J. G., & Webb, M. D. (2023). Cluster-robust inference: a guide to empirical practice. *Journal of Econometrics* (2023).
- McLean, R. D., & Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance* 71(1), 5–32.
- Müller, U. K. (2004). A theory of robust long-run variance estimation. Working paper, Princeton University; the EWC reference in Lazarus et al. (2018).
- Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica* 55(3), 703–708.
- Patton, A., Politis, D. N., & White, H. (2009). Correction to “Automatic block-length selection for the dependent bootstrap” by D. N. Politis and H. White. *Econometric Reviews* 28(4), 372–375.
- Petersen, M. A. (2009). Estimating standard errors in finance panel data sets: comparing approaches. *Review of Financial Studies* 22(1), 435–480.
- Politis, D. N., & Romano, J. P. (1994). The stationary bootstrap. *Journal of the American Statistical Association* 89(428), 1303–1313.
- Politis, D. N., & White, H. (2004). Automatic block-length selection for the dependent bootstrap. *Econometric Reviews* 23(1), 53–70.
- Romano, J. P., & Wolf, M. (2005). Stepwise multiple testing as formalized data snooping. *Econometrica* 73(4), 1237–1282.
- Dou, L. (2024). Optimal HAR inference. *Quantitative Economics* 15(4), 1107–1149. The paper links the EWC choice of ν to the maximal persistence and adjusts the critical value.
- ForeComp (2026). *ForeComp: An R Package for Comparing Predictive Accuracy Using Fixed-Smoothing Asymptotics*. Working paper; documents the EWC bandwidth B = floor(0.4 P^(2/3)) and the Bartlett fixed-b critical-value function used here. Accessed 2026-12-10.

**Access date for all web sources:** 2026-12-10. Bibliographic details not independently re-checked are marked in the text; the numerical findings are this audit's own Monte Carlo, not a claim about the cited paper.

# Portfolio research, validation and adaptive orchestration

**2026-12-09. READ-ONLY RESEARCH REVIEW. NO PRODUCTION CHANGE, NO LIVE DATA, NO TRADING.**

Baseline: commit `d5228607da0ae7f410a7440422db62aa6b680ef7` (2026-12-09). The working tree also holds staged concurrent work by another agent (15 files, including `src/research/loop_v1/runner.py`, `src/research/whetstone_v1/*` and `src/research/temper_v1/runner.py`). I read the working-tree versions. I did not modify `src/`, `docs/`, `tests/` or `experiments/`.

This report covers Temper, PBO/CSCV, Battle, Search V001, Pipeline V001 and the Research Loop V001. It answers three questions:

1. Is the current bounded enumeration the right foundation for about 100 experiments?
2. What minimum portfolio realism is needed before the first campaign?
3. What would make a PBO or deflated-Sharpe result credible rather than decorative?

## 1. Scope and evidence

I read the governing documents, the Temper engine, PBO, loop, Search, Pipeline, Battle and the relevant tests. I ran one numerical check of the deflated-Sharpe function. I did not run a real backtest or the full test suite.

## 2. Verified current state

### 2.1 Temper: a clean screen with an optimistic cost model

What works:

- The signal ranks the cross-section. The top quantile is long; the bottom is short. Quantile size, gross, side and rebalance interval are declared and validated.
- `EQUAL`, `INVERSE_VOLATILITY` and long-only `RISK_PARITY` weights are implemented. Trailing volatility and covariance use only returns strictly before the rebalance date. A zero volatility, singular covariance or failed risk-parity solve refuses the backtest.
- Turnover is one-way: `0.5 * sum(|w_t - w_{t-1}|)`. Commission and slippage apply at a rebalance. Short borrow accrues daily on the absolute short exposure.
- The point-in-time check is strict: a signal is used only when `available.date() < signal date`.
- A held entity without a next price refuses the run. The engine does not fill, interpolate or drop it.

What is weak:

1. **Weights do not drift.** `weights = previous` on non-rebalance days, so the next rebalance computes turnover from target weights, not the drifted portfolio. This understates turnover and costs, especially with high volatility or long rebalance intervals.
2. **Costs are flat basis points.** Commission, slippage and borrow are constants. There is no spread that varies with stock size, no market impact and no capacity limit. Frazzini, Israel and Moskowitz (2018) find live institutional costs vary strongly with stock characteristics and trade size. Novy-Marx and Velikov (2016) find most anomalies with less than 50% monthly turnover survive costs, while few with higher turnover do. A 1 basis point assumption is a best case, not a base case.
3. **No survivorship or delisting handling.** A universe built from current constituents is biased, and the engine cannot detect it. This must be a source requirement.
4. **No factor neutrality, benchmark or capacity filter.** A long-short quantile portfolio can load on market, size, value or momentum, and equal weight ignores ADV. A signal concentrated in small names can look profitable at infinite capacity.
5. **Close-to-close execution.** The signal is known before the date, and the return runs from that close to the next price. This is feasible only if the manager can trade at the close. It is an approximation, not an execution model.

### 2.2 Deflated Sharpe: a unit error that disables the candidate class

This is the most consequential finding in this review.

`_deflated_sharpe` in `src/research/temper_v1/engine.py` computes:

```text
sr0 = (1 - gamma) * Z^-1(1 - 1/N) + gamma * Z^-1(1 - 1/(N*e))
dsr = Phi((sr - sr0) / sqrt(variance))
```

The published deflated Sharpe ratio (Bailey and López de Prado, 2014) is:

```text
SR0 = sqrt(V[SR_n]) * ((1 - gamma) * Z^-1(1 - 1/N) + gamma * Z^-1(1 - 1/(N*e)))
DSR = Phi((SR - SR0) * sqrt(T - 1) / sqrt(1 - skew*SR + (kurt - 1)/4 * SR^2))
```

The code omits `sqrt(V[SR_n])`, the standard deviation of the trial Sharpe ratios. It therefore sets that standard deviation to 1.0 in **daily Sharpe units**. One daily Sharpe unit is about 15.9 annualised units. The benchmark becomes enormous.

I reproduced the paper's numerical example (N = 100, V = 0.002, T = 1250, skew = -3, kurtosis = 10, annualised SR = 2.5):

| Version | SR0 (daily) | DSR |
|---|---:|---:|
| Published formula | 0.1132 | 0.9004 |
| Temper code | 2.5306 | 0.0000 |

This is not a small approximation error. It is a different statistic. For N = 2, the code's SR0 is 0.5198 daily, about 8.25 annualised. For N = 100, it is 2.5306 daily, about 40 annualised. A real equity strategy with an annualised Sharpe of 1–2 can never clear that hurdle.

Consequences:

- `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` is effectively unreachable for realistic strategies. The loop's candidate path is almost dead.
- `POSITIVE_BUT_NOT_DEFLATED` becomes the default label for any positive result. That label is honest, but the deflation is not being computed correctly.
- The tests do not catch this: the synthetic signal is near-deterministic, and the test accepts either positive class.

### 2.3 PBO: a faithful CSCV, fed the wrong matrix by the loop

The CSCV implementation in `src/research/temper_v1/pbo.py` matches the paper:

- The period axis is split into `S` contiguous, equal blocks; `S` is even.
- Every choice of `S/2` blocks is in-sample; the rest is out-of-sample.
- The best in-sample Sharpe is selected; its out-of-sample rank becomes `omega = rank / (N + 1)` and `lambda = log(omega / (1 - omega))`.
- PBO is the share of splits with `lambda <= 0`.
- The test compares the result with an independent split-by-split reference. Noise sits near 0.5; a real edge lowers PBO. That is the right regression test.

Ties count in favour of the selected configuration, which lowers PBO slightly. The split-count guard limits `S` to 16 or less, which is enough.

The serious problem is the input the Research Loop builds. `_matrix` in `src/research/loop_v1/runner.py` takes every completed Temper result and puts its daily returns into one matrix. Those results can come from **different cost and portfolio variants**. The loop's own PBO document says the columns must share one data policy and one cost model. They do not. A column with 1 basis point costs and a column with 500 basis points costs are not comparable configurations. CSCV will tend to select the cheap-cost column in-sample and may report a low PBO. That low PBO then looks like evidence about the signal. It is evidence about the cost assumption.

This is a contract violation inside the loop, not a flaw in `pbo.py`.

### 2.4 The Research Loop: good binding, weak scientific selection

What works:

- `check` validates the manifest, the dataset bytes, the three stage templates, every model/portfolio/cost variant and the rules. It returns the exact `plan_sha256`.
- `run` requires that exact hash. The plan binds the dataset hash, template hashes, experiment IDs, variants and budget. That is a real one-approval binding, not a prompt.
- `_verify_summary` re-hashes the dataset and verifies every stage result, handoff, PBO artifact and the event chain. Tampering returns `ARTIFACT_CHANGED`.
- The Whetstone-to-Temper handoff is explicit: out-of-sample predictions become the next-date signal with an `available_at` timestamp. Signal age is capped.
- Tuning uses an inner time split of each outer training window; each outer fold selects its own parameters. `outer_test_used` is false.

What is weak:

1. **Cost variants are a search dimension.** A Temper failure moves to the next cost variant, then the next portfolio variant, then the next model. The loop can produce a candidate by trying a cheaper cost assumption. That is specification search, not a scientific improvement. The loop test does exactly this: 500 basis points fails, the 1 basis point child passes and becomes a candidate.
2. **Portfolio variants are also a search dimension.** Trying quantiles, sides or weightings until one passes is specification search. Use it for robustness, not selection.
3. **The trial count is incomplete.** `trials` counts tuning candidates or one per experiment; it does not count each Temper portfolio or cost variant. `configurations_inspected` understates the search and weakens the deflated Sharpe.
4. **There is no untouched confirmation period.** Whetstone produces out-of-sample predictions on its folds. Temper then trades those predictions on the same sample. The loop selects the first candidate on that same sample. No later period is held back for a single confirmation run.
5. **`stop_on_candidate` is misleading.** The code breaks at the first candidate whether the flag is true or false. The flag only changes `stopped_by_budget`.
6. **The handoff assumes target semantics.** A Whetstone prediction is applied to the next market date. That is correct only if the target is the next-period forward return. The summary records `handoff_assumption`, but the assumption is not enforced; a different horizon would misalign the signal.
7. **A one-period forecast becomes a multi-day signal.** `active` keeps the last prediction per entity until it is replaced or exceeds `max_signal_age_days`. Temper does not declare that holding-period assumption.
8. **LIVE refusal: checked, present.** An earlier reading of the staged diff suggested the refusal had moved out of `run`. The lead re-checked the current tree: `loop_v1/runner.py` refuses a `LIVE` manifest inside both `check` (line 320) and `run` (line 334). Treat the earlier concern as unconfirmed, not a defect. Any merge must keep both refusals.

Verdict: the loop is a good **execution and provenance spine**. It is not yet a sound **experiment-selection** procedure. The binding is strong; the inference is not.

### 2.5 Search and Pipeline: a solid spine with one missing check

Search V001 is a deterministic conductor. It validates and freezes the manifest, writes a hash-chained journal, runs each declared stage write-once, records result hashes, stops a hypothesis at its first failed stage, records Armoury outcomes and writes a summary. It is resumable and lock-protected. 

Two gaps:

- Search does **not** enforce the canonical stage order. A manifest can declare Temper first, or skip Crucible. Pipeline V001's `require_full_chain` enforces `CRUCIBLE, WHETSTONE, TEMPER` for every hypothesis. A campaign that uses Search alone can bypass that check.
- `search_v1.status` returns the stored summary without re-verifying the event chain or result hashes. Loop and Pipeline status are stricter.

Pipeline V001 is stronger. It validates stage specs, dataset hashes, the PBO matrix hash and the forecast before output. It binds PBO and forward to a hypothesis ID, enforces full-chain order when required, screens the bound hypothesis and revalidates the source root on status. The screen `PASS/FAIL/NOT_COMPUTED/NOT_APPLICABLE` is honest.

One trust boundary remains: the PBO matrix is caller-supplied. The pipeline checks its hash, not that its columns match Search configurations. Because the caller is the owner, this is an attestation. For a campaign, derive the matrix from Search or require an explicit column mapping.

### 2.6 Battle: a clean ledger for a weak forecast object

Battle V001 does the hard integrity work well. A forecast is frozen once. An observation is refused before `horizon_end` and accepted once. Entries are hash-chained; a changed byte refuses the ledger. A crash lock refuses a new write and is never removed automatically. A LIVE forecast must be frozen on its `as_of` date and within two days of the clock.

The forecast object is too thin for strategy validation:

- It is one scalar. There is no distribution, interval or quantile set. It cannot express uncertainty.
- `status` pools all paired forecasts into one bias, MAE, RMSE and hit rate. Different subjects, horizons and scales are mixed; that is not calibration.
- There is no link to the Temper candidate's portfolio. A single number cannot validate a cross-sectional strategy. It should freeze the strategy state (weights or signal vector) or a portfolio-return forecast, with a hash of the exact state.
- Multiple forecasts for the same subject and horizon can coexist. The ledger does not count them as trials. A researcher can freeze many forecasts and report the best. That is a selection channel.

### 2.7 What the tests prove, and what they hide

The tests prove useful behaviour: CSCV against an independent reference, noise near 0.5, an edge lowering PBO, risk-parity contributions, inverse-vol ordering, prior-only volatility, cost sensitivity, duplicate refusal, hash-chain tamper detection, one-approval refusal, stage-result tamper detection and summary tamper detection.

They do not prove:

- That the deflated Sharpe matches the published formula. There is no golden test.

- That the loop refuses a mixed-cost PBO matrix. It does not.
- That `run` refuses a LIVE manifest. The staged change removed that check.
- That turnover reflects drifted weights. It does not.

## 3. Gap to the product vision

Research OS separates discovery, measurement, prediction, portfolio evaluation and forward observation, and keeps null and negative results. Temper is honest in its labels (`claim_scope: NET_HISTORICAL_PERFORMANCE_NO_FORECAST`, `authorises: []`), but `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` sounds stronger than the evidence. It means "positive net return under a simple cost model and a fixed-weight approximation", not "a strategy that survives implementation".

The loop adapts on **failure stage**, not on **evidence**. It does not ask whether a failure came from costs, a weak signal, a bad model or a data problem. For about 100 experiments, a fixed ladder is defensible and reproducible. It is not the same as choosing the next experiment by expected value of information.

Armoury stores outcomes, not the full selection history. The loop summary stores the parent chain and failures. A campaign-level trial ledger is missing. Without it, research knowledge accumulates as records, not as a calibrated understanding of what was tried.

## 4. External research

| Source | Finding or pattern | Relevance | Limitation | Evidence |
|---|---|---|---|---|
| Bailey, Borwein, López de Prado and Zhu, *The Probability of Backtest Overfitting*, Journal of Computational Finance 20(4), 39–69, 2017, [DOI](https://doi.org/10.21314/JCF.2016.322) | CSCV estimates PBO from a T×N matrix; PBO is the share of splits where the in-sample winner ranks at or below the out-of-sample median. | Temper's `pbo.py` follows this procedure. The loop's matrix composition is the problem. | Assumes comparable configurations and a reasonably stationary sample; it is a selection diagnostic. | Peer-reviewed theory and simulation. |
| Bailey and López de Prado, *The Deflated Sharpe Ratio*, Journal of Portfolio Management 40(5), 94–107, 2014, [paper](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) | The expected maximum Sharpe under N independent zero-skill trials is `sqrt(V[SR_n])` times a Gaussian-order-statistic bracket; DSR deflates for that maximum and for skew and kurtosis. | Temper omits `sqrt(V[SR_n])`. The fix is small; a golden test is mandatory. | Assumes independent trials; correlated trials need an effective trial count. | Peer-reviewed method with a numerical example. |
| López de Prado, *Advances in Financial Machine Learning*, Wiley, 2018, chapter 12; [skfolio CPCV docs](https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html) | CPCV produces many out-of-sample paths with purging and embargo, instead of one walk-forward path. | Whetstone uses explicit folds and an embargo. CPCV would give a distribution of Sharpe ratios and reduce path dependence. | CPCV trains on data later than some test blocks; it is not a forward simulation. | Book method plus maintained implementation. |
| *Backtest overfitting in the machine learning era*, 2024, [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0950705124011110) | In a synthetic controlled study, CPCV had lower PBO and better DSR behaviour than walk-forward. | Supports adding CPCV as a P1 validation path for model selection. | Synthetic environment; no live performance. | Empirical simulation. |
| Harvey, Liu and Zhu, *…and the Cross-Section of Expected Returns*, Review of Financial Studies 29(1), 5–68, 2016, [article](https://academic.oup.com/rfs/article/29/1/5/1843824) | After multiple testing, a new factor needs a t-statistic above about 3.0. | Whetstone's t > 2 threshold is a single-test threshold. A campaign that inspects many models needs a higher hurdle or a formal adjustment. | The 3.0 threshold is a historical calibration, not a universal law. | Peer-reviewed empirical and methodological. |
| Frazzini, Israel and Moskowitz, *Trading Costs*, working paper, 2018 draft, [PDF](https://spinup-000d1a-wp-offload-media.s3.amazonaws.com/faculty/wp-content/uploads/sites/3/2021/08/Trading-Cost.pdf) | Live institutional costs vary with stock characteristics and trade size; the authors' costs are much lower than some TAQ-based estimates. | A flat 1–2 bp assumption is a best case. Costs must vary with the universe and be stressed. | One large manager with patient execution; not a universal cost curve. | Empirical, proprietary live-trade data. |
| Novy-Marx and Velikov, *A Taxonomy of Anomalies and Their Trading Costs*, Review of Financial Studies 29(1), 104–147, 2016, [NBER](https://www.nber.org/system/files/working_papers/w20721/w20721.pdf) | Most anomalies with less than 50% monthly turnover generate significant net spreads; few with higher turnover do. | Temper's turnover and cost model should make high-turnover strategies fail, not pass at 1 bp. | Cost estimates depend on period and universe. | Peer-reviewed empirical. |
| DeMiguel, Garlappi and Uppal, *Optimal Versus Naive Diversification*, Review of Financial Studies 22(5), 1915–1953, 2009, [article](https://academic.oup.com/rfs/article/22/5/1915/1592901) | Out of sample, none of 14 optimised portfolios consistently beats 1/N on Sharpe, certainty-equivalent return or turnover. | Equal-weight quantile legs are a defensible baseline. A sophisticated optimiser is not the first priority. | Monthly, long-only datasets; not universal. | Peer-reviewed empirical and analytical. |
| Li et al., *R&D-Agent-Quant*, arXiv:2505.15155, May 2025; NeurIPS 2025, [paper](https://arxiv.org/abs/2505.15155) | A two-armed contextual bandit with linear Thompson sampling chooses between factor and model work; the paper reports it beats random and LLM scheduling in an A-share backtest. | A scheduler is a real option, but not at 100 experiments. The ablation is confounded by more loops for the bandit. | Historical A-share backtest; not live; different loop counts. | Empirical, peer-reviewed workshop track. |
| Li, Jamieson, DeSalvo, Rostamizadeh and Talwalkar, *Hyperband*, JMLR 18(185), 2018, [paper](https://jmlr.org/papers/volume18/16-558/16-558.pdf) | Successive halving allocates more resources to promising configurations and stops weak ones early. | Useful only if an experiment is expensive. Temper runs are cheap. | Multi-fidelity early stopping assumes a fidelity signal that correlates with final performance. | Peer-reviewed empirical. |

## 5. Alternatives compared

The recommendations choose equal-weight quantile legs over an optimiser (1/N is hard to beat out of sample), CPCV over one path for model selection (P1), a fixed confirmation period over a single path (P0), and enumeration over a bandit at 100 experiments (P2). A scalar forward forecast is replaced by a distribution plus strategy state (P0/P1).

## 6. Recommendations

### P0 — before the first campaign

**REC-PORT-1 — Fix the deflated Sharpe scaling. OPTIMISE.**
Current: `sr0` omits `sqrt(V[SR_n])`.
Change: multiply the bracket by the cross-trial Sharpe standard deviation, estimated from the trial ledger or, when only N is known, from the null variance of the Sharpe estimator. Add a golden test that reproduces the paper's example (SR0 = 0.1132 daily, DSR = 0.9004).
Benefit: the candidate class becomes reachable and meaningful.
Cost: small.
Risk: many historical results will become `POSITIVE_BUT_NOT_DEFLATED`. That is the correct outcome.
Validation: the paper example plus a synthetic case with annualised SR 2 over five years and N = 10 produces a plausible DSR, not zero.

**REC-PORT-2 — One campaign trial ledger. EXTEND.**
Current: `trials` counts tuning candidates and experiments; portfolio and cost variants are not counted. `configurations_inspected` understates.
Change: write every inspected configuration to one append-only ledger, including model tunes, portfolio variants, cost variants, failed runs, invalid runs and repeats. Feed its count to Temper's `trials` and to the summary. Record the ledger hash in the result.
Benefit: honest multiple-testing control.
Cost: small.
Risk: a caller can still understate by not declaring variants; automate the count from the manifest and executed results.
Validation: a loop with 2 models × 2 portfolios × 3 costs reports 12 configurations, not 2.

**REC-PORT-3 — One PBO matrix per fixed cost and portfolio rule. OPTIMISE.**
Current: `_matrix` mixes cost and portfolio variants and violates the PBO document.
Change: group results by `(costs, portfolio)`; build one matrix per group; report PBO for the group that contains the candidate. Refuse a mixed matrix. Record the group key and the dropped dates.
Benefit: PBO measures selection over signals and models, not over cost assumptions.
Cost: small.
Risk: fewer columns; PBO may be `NOT_COMPUTED` more often. That is honest.
Validation: a loop test with two cost variants returns `NOT_COMPUTED` or two separate matrices; a mixed matrix is refused.

**REC-PORT-4 — An untouched confirmation period. EXTEND.**
Current: Whetstone OOS predictions and Temper selection use the same sample; the first candidate stops the loop.
Change: split each campaign into a selection period and a later confirmation period. The loop may select on the selection period. A candidate is confirmed only by one pre-declared run on the confirmation period. Until then, label it `SELECTED_NOT_CONFIRMED`.
Benefit: removes the largest selection bias.
Cost: medium (new contract fields, a period split and a confirmation stage).
Risk: less data for selection; confirmation can fail. Preserve the failure.
Validation: a synthetic signal that passes selection but fails confirmation is not a candidate.

**REC-PORT-5 — Cost realism and stress. OPTIMISE.**
Current: flat commission, slippage and borrow.
Change: declare a cost model tied to the universe (for example, a spread floor plus a size-dependent spread plus a simple impact term), and run every candidate at base, 2× and 3× costs. Do not treat a cheaper cost variant as an adaptive success.
Benefit: avoids false positives from 1 bp costs.
Cost: small to medium.
Risk: the cost model is still an assumption. State it and stress it.
Validation: a strategy that passes at 1 bp and fails at 20 bp is reported as cost-sensitive, not a candidate.

**REC-PORT-6 — Drifted turnover, capacity and delistings. OPTIMISE.**
Current: turnover from target weights; no ADV cap; no delisting returns.
Change: compute weights at the rebalance from the drifted portfolio, apply a participation cap as a fraction of ADV, and require a frozen point-in-time universe with delisting returns or explicit refusals.
Benefit: correct costs and a survivorship-free sample.
Cost: medium.
Risk: more refusals and a smaller sample.
Validation: a synthetic panel with a large price jump shows higher turnover than the target-weight calculation; a delisted name with no return refuses.

**REC-PORT-7 — Benchmark and factor exposure. EXTEND.**
Current: no benchmark and no exposure report.
Change: add a 1/N long-short benchmark and a factor-neutral benchmark. Report market, size, value and momentum exposures and the alpha versus each benchmark.
Benefit: separates signal from factor beta.
Cost: medium (factor data).
Risk: factor definitions are choices; pre-declare them.
Validation: a pure momentum signal shows momentum exposure and no alpha against a momentum benchmark.

**REC-PORT-8 — Battle freezes strategy state, not one number. EXTEND.**
Current: a scalar forecast with pooled calibration.
Change: allow a forecast object with a distribution or quantiles, and a strategy-state hash (weights or signal vector). Score per subject and per horizon. Pre-register the forecast set and a kill rule.
Benefit: forward validation of the actual strategy, not a proxy number.
Cost: medium.
Risk: a more complex ledger. Keep the hash chain and write-once rules.
Validation: a frozen forecast with quantiles and a strategy hash; a second forecast for the same subject/horizon is counted, not hidden.

### P1 — during initial validation

**REC-PORT-9 — CPCV for Whetstone and path-based PBO. EXTEND.** Use purged, embargoed combinatorial folds to produce a distribution of out-of-sample paths. Build PBO from path returns, not one path. Keep walk-forward for the historical narrative. Cost: medium. Risk: CPCV is not a forward simulation; label it. Validation: compare PBO on CPCV paths and one walk-forward path on synthetic data.

**REC-PORT-10 — Risk model and factor neutrality. DEFER to P2.** A covariance factor model and an optimiser are useful after the first campaign. They add estimation error and complexity. Keep equal weight until the signal survives costs and a benchmark.

**REC-PORT-11 — Performance attribution. EXTEND.** Report return by factor, sector and signal quantile. This is a reading aid, not a new authority.

### P2/P3 — after initial results

**REC-PORT-12 — Scheduler (bandit or Bayesian optimisation). DEFER.** The current fixed ladder is reproducible and easy to audit. A bandit needs a stationary reward, many comparable trials and a way to avoid adaptive selection bias. RD-Agent(Q) reports a gain, but its bandit also completed more loops (44 vs 33), so the comparison is confounded. At 100 experiments, enumeration plus a trial ledger is enough.

**REC-PORT-13 — Portfolio optimiser and risk model. DEFER.** Use 1/N and factor-neutral baselines first. Add an optimiser only when a signal survives them and the campaign needs a capacity-aware portfolio.

**REC-PORT-14 — Market impact and intraday execution. DEFER.** A daily close-to-close model is enough for a research screen. An impact model belongs to the forward paper stage.

## 7. Direct answers

### Is the current bounded enumeration the right foundation for about 100 experiments?

**Yes for execution, no for scientific selection.** Keep Search V001 and the one-approval binding: they give reproducible, resumable, hash-bound runs. Do not treat the adaptive ladder as a scientific scheduler. It adapts on failure stage, not evidence, and it searches over cost and portfolio assumptions that should be fixed or stressed. Before the campaign, add a trial ledger, one PBO matrix per fixed cost/portfolio rule, a confirmation period and a correct deflated Sharpe. A bandit or Hyperband is not justified at 100 cheap experiments; the bottleneck is data quality and design.

### What minimum portfolio realism is needed before the first campaign?

1. A frozen point-in-time universe with delisting returns, or explicit refusals.
2. Turnover from drifted weights.
3. Universe-dependent costs: spread, commission and a simple impact term, plus 2× and 3× stress.
4. A capacity or ADV participation cap.
5. Short borrow availability and cost, not just a borrow rate.
6. A 1/N benchmark and a factor-neutral benchmark, with exposure and alpha reports.
7. A close-to-close execution convention that is stated and tested against the signal's availability clock.

Equal-weight quantile legs are a good base. Inverse-vol and long-only risk parity are useful sensitivities. A full optimiser is not required for the first campaign.

### What would make a PBO or deflated-Sharpe result credible rather than decorative?

1. **Correct arithmetic.** The DSR must match the published formula and the paper's numerical example. A DSR of zero for every realistic strategy is a broken instrument.
2. **A complete trial count.** Count every configuration inspected, including failures and cost/portfolio variants. Correlated trials need an effective N or a stated independence assumption.
3. **A clean PBO matrix.** Columns must be real, comparable configurations on the same sample, cost model and portfolio rule. A mixed matrix is not a PBO.
4. **A block-count sensitivity check.** PBO with S = 8, 12 and 16 should not swing wildly. If it does, the sample is too short or non-stationary.
5. **A confirmation run.** PBO and DSR are selection diagnostics. A candidate needs one pre-declared run on data not used for selection.
6. **A named selection process.** Report the variant order, the stop rule and the candidate count. A low PBO with an undisclosed search path is not credible.

## 8. Uncertainties and limits

- I did not run a real backtest or use market data. The DSR defect is confirmed by a direct call to `_deflated_sharpe` and by reproducing the paper's formula, not by an end-to-end real-data run.
- The working tree has staged concurrent changes. The loop and Whetstone code I read may change before the campaign. The `LIVE` refusal is present in the current tree, but a merge could still move it; re-check after the staging branch lands.
- PBO is correct against the paper and an independent reference, but CSCV assumes a reasonably stationary sample. A low PBO on a regime-shifting sample is not proof of robustness.
- The RD-Agent(Q) bandit evidence is a historical A-share backtest, not live evidence. Its ablation is confounded by a different number of loops. The CPCV evidence is a synthetic controlled study; it supports a P1 path, not a guarantee.

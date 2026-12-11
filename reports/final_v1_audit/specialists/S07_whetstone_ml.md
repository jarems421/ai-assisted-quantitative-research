# S07 — Whetstone and machine learning

**Independent specialist audit. Commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. 2026-12-10. Read-only; no production change. Synthetic diagnostics only.**

Scope: `src/research/whetstone_v1/` (contract, engine, tuning, runner), the Whetstone→Temper handoff and confirmation-fold construction in `src/research/lab_v1/`, and the related tests. S06 owns inference calibration; S08 owns Temper accounting; S09 owns selection and confirmation. Cross-references are marked.

---

## 0. Summary

Whetstone's fold contract, train-only scaler and estimator, per-fold tuning, deterministic models and write-once result are sound. Eleven targeted tests pass. The stage is nevertheless not a point-in-time evaluator. In `ENFORCED` mode every test window is filtered to the rows whose features were available by the **test start**, so a two-fold, ten-day window with same-day availability retained 30 rows and one IC period per fold (2 periods, `UNRESOLVED_INSUFFICIENT_PERIODS`), against 300 rows and 20 periods in `RETROSPECTIVE`. The label purge uses calendar days and ignores the panel's `target_realised_at`, so a five-trading-day target over a weekend kept a training row whose label reached the first test date. A model with negative RMSE skill can still be labelled `INCREMENTAL_SKILL_SUPPORTED`, and the handoff never checks that the model's target horizon matches the portfolio's holding period. Four findings are HIGH, five are MEDIUM and one is LOW. Five work packages are specified. **R-08 is PARTIAL, not PASS.** The single most important recommendation is a Whetstone V002 with a per-row decision clock and a realisation-clock purge, with `ENFORCED` required for every non-synthetic campaign.

**Top findings**

| ID | Finding | Severity |
| --- | --- | --- |
| S07-F01 | `ENFORCED` collapses each test window to its first dates; real point-in-time evaluation is impossible | HIGH |
| S07-F02 | Purge uses calendar days and ignores `target_realised_at`; training labels can overlap the test label | HIGH |
| S07-F03 | Negative `minimum_skill` still yields `INCREMENTAL_SKILL_SUPPORTED` | HIGH |
| S07-F04 | Target horizon and portfolio holding period are never aligned in the handoff | HIGH |
| S07-F08 | No regression test covers any of the four failures above | MEDIUM |

---

## 1. Purpose, current implementation and consumers

Whetstone tests whether declared features carry incremental information about a declared target in periods the model did not train on. It reports predictive association only; it builds no portfolio and applies no cost. `docs/whetstone_v001.md:1-8`.

### 1.1 Contract

`WHETSTONE_EVALUATION_SPEC_V001` (`src/research/whetstone_v1/contract.py:70-226`) declares an evaluation id, fixture (`SYNTHETIC`, `RETROSPECTIVE`, `LIVE`), question, dataset path/format/SHA-256, variables, sample minima, explicit folds with an embargo, a fixed model and fixed parameters, `RANK_IC` metrics, and a point-in-time mode. A fold must satisfy `train_start <= train_end < test_start <= test_end`; the gap in days must be **strictly greater** than `embargo_days`; test windows must be ordered and non-overlapping (`contract.py:113-130`). Training windows may overlap earlier test windows. `target_horizon_days` is optional (`contract.py:116-117`). `ic_inference` is optional and may be `IID`, `HAC` or `BLOCK_BOOTSTRAP`; HAC lags must be at least `horizon - 1`, and block length at least `horizon` (`contract.py:185-204`). The model registry is OLS, Ridge, Elastic Net, Random Forest, Extra Trees and Gradient Boosting (`contract.py:139-146`); parameters are restricted to a declared set per model.

### 1.2 What is fitted

`engine._model` builds a `StandardScaler` plus the declared estimator; the scaler and estimator are fitted on the training rows of each fold only (`engine.py:28-61`, `engine.py:270-273`). Tree models use `random_state=0` and `n_jobs=1`. `GradientBoosting` is implemented as `HistGradientBoostingRegressor`, not `GradientBoostingRegressor` (`engine.py:53-60`). The baseline is the training mean, or a train-only linear model (`engine.py:141-150`). The result records `fit_on: TRAIN_ROWS_ONLY` and `scaler: STANDARD_SCALER_TRAIN_ONLY` (`engine.py:354-357`).

### 1.3 Metrics and classification

`_period_ic` groups test rows by date, requires at least five entities and at least two distinct predictions and targets, and uses `scipy.stats.spearmanr` (`engine.py:89-106`). The mean, standard deviation, information ratio, one-sample t-statistic, a 1,000-draw iid bootstrap interval and the per-date IC series are reported (`engine.py:300-340`). `_spread` reports the top-minus-bottom quintile gross spread with a minimum of ten entities per date (`engine.py:109-123`). `_classification` requires at least `MINIMUM_IC_PERIODS = 24` IC periods, a mean IC at or above `minimum_ic`, a significant IC (HAC/block p-value or iid `t > 2`), and `skill_vs_baseline` at or above `minimum_skill` (`engine.py:199-214`). `INCREMENTAL_SKILL_SUPPORTED` is the campaign's stage-success label (`src/research/lab_v1/campaign.py:35-36`).

### 1.4 Tuning

`tuning.tune` selects one configuration per outer fold from that fold's training rows. It splits the outer training dates 80/20, uses `gap = embargo + target_horizon_days + 1`, refits the scaler and model on the inner training rows, scores candidates by mean inner rank IC, and applies the chosen parameters to that outer fold (`tuning.py:60-120`). Each outer fold selects its own configuration; a global selection is avoided because a later training window can include an earlier test period. The candidate grid is capped at 32 (`tuning.py:18-45`). The tuning record is written once and every candidate is recorded (`lab_v1/driver.py:309-345`).

### 1.5 Handoff and confirmation

`lab_v1/handoff.build` strips the Whetstone result to predictions, maps a prediction dated `D` to the next market date, carries the last signal forward for at most `max_signal_age_days`, writes `available_at = D T23:59:00+00:00`, and creates a Temper spec with `ENFORCED` point-in-time (`handoff.py:23-96`). Temper then accepts a signal only when `row.available.date() < row.when`, i.e. strictly before the trade date (`temper_v1/engine.py:304-310`). Confirmation folds are built at six fractions of the confirmation panel, each with a four-date test window and a `train_end = test_start - (embargo + horizon + 1)` gap (`lab_v1/campaign.py:423-460`). Confirmation may re-tune each fold on its own training rows (`driver.py:196-210`).

### 1.6 Consumers

`lab_v1/driver._temper_block` consumes the result; `lab_v1/driver._confirmation` consumes the selection model and re-runs the stage on the confirmation panel; `lab_v1/battle_bridge.py:230` reads the confirmation Whetstone spec's `target_horizon_days` to set the forward strategy horizon. `lab_v1/campaign.py` records `handoff_assumption: WHETSTONE_TARGET_IS_NEXT_PERIOD_FORWARD_RETURN` and a `target_semantics` block (`driver.py:548-556`), but no code checks that assumption.

---

## 2. Prior research and its implementation

| Prior item | Recommendation | Implemented? | Faithful? | S07 challenge |
| --- | --- | --- | --- | --- |
| D-24 (`reports/research_review_2026-12-09/09_disposition_register.md:32`) | Purge by target horizon; HAC/block IC inference; add a strong baseline; enforce target semantics | Partly | `target_horizon_days` and outer/inner purge exist; HAC/block exist; `LINEAR` baseline exists | The horizon is optional and calendar-based; the realisation clock is ignored; the baseline can still be `TRAIN_MEAN` with `minimum_skill = 0`; target semantics remain an assumption, not a check |
| D-25 (`:33`) | Keep and test per-fold tuning | Yes | `tuning.py` selects per outer fold on a train-only inner split | The implementation is correct on the probe I ran; the missing piece is a named test that changing outer-test labels does not change the chosen parameters (probe E confirms it does not) |
| D-26 (`:34`) | Keep six deterministic tabular models; no neural networks | Yes | `_model` has the six; no network | Breadth is right. The registry lacks a mandatory strong regularised-linear comparator as the **baseline**, not merely another model. The complexity literature does not justify a network at this scale |
| Prior review (`03_statistics_machine_learning.md:47`) | "No target horizon" is the most serious statistical gap | Partly | `target_horizon_days` was added | The gap is narrowed, not closed: optional, calendar-day, no realisation clock, and the handoff does not use it |
| Prior review (`:53`) | The one-sample t-statistic is anti-conservative under dependence | Partly | HAC and block bootstrap added | S06 measures 14.3% size at 60 periods and 9.6% at 250 for HAC, and 15.5% at 60 for the block bootstrap (`S06_findings.json`; recorded, not re-run here). Whetstone's pass label inherits that size |
| Prior review (`:61`) | Tests do not show tuning leaves the outer test untouched | No | No such test | Probe E supplies the positive control; WP05 makes it a named regression test |

The prior review's judgement that estimator breadth is not the gap remains correct. The gap is the temporal semantics of the evaluation and the strength of the comparison.

---

## 3. Independent research

### 3.1 Temporal validation and leakage

**Sources.** Kaufman, Rosset, Perlich and Stitelman, "Leakage in Data Mining: Formulation, Detection, and Avoidance", *ACM Transactions on Knowledge Discovery from Data* 6(4), article 15, 2012, DOI 10.1145/2382577.2382579 (`REPORTED`, verified). López de Prado, *Advances in Financial Machine Learning*, Wiley, 2018, ch. 7 (`REPORTED`; the standard purged K-fold and embargo reference). Bergmeir and Benítez, "On the use of cross-validation for time series predictor evaluation", *Information Sciences* 191:192-213, 2012 (`REPORTED`). Cerqueira, Torgo and Mozetič, "Evaluating time series forecasting models: an empirical study on performance estimation methods", *Machine Learning* 109:1997-2028, 2020 (`REPORTED`).

**What they establish.** Leakage is not only a test row in training. It includes any training label whose label interval overlaps the test period, any preprocessing fitted on data that includes the test period, and any selection decision that uses test-period information. The label interval, not the observation date, is the unit of purge. An embargo after the training window is necessary but not sufficient when the label spans the embargo. Time-series cross-validation needs explicit blocking; random K-fold is invalid under dependence.

**Limits.** These are methodological results, not estimates for a particular market. López de Prado's purged K-fold assumes a known label end; barrier labels can be path-dependent. Kaufman et al. give a taxonomy, not a test for every feature pipeline.

**Alternatives compared.** (i) A fixed calendar embargo only: simple, but under-purges a long or delayed label (the current design). (ii) A declared horizon in days: better, but wrong across weekends and holidays. (iii) A declared horizon in trading periods: closer, but still an assumption. (iv) The panel's `target_realised_at`: exact if the clock is trustworthy, which is the point-in-time design already present in the Lab.

**Implication.** Whetstone should purge on the panel's realised-target clock where it exists, and otherwise on a declared number of **trading periods** derived from the panel's own date index. A calendar-day horizon is not an acceptable default for a real panel.

### 3.2 Model complexity at this feature scale

**Sources.** Gu, Kelly and Xiu, "Empirical Asset Pricing via Machine Learning", *Review of Financial Studies* 33(5):2223-2273, 2020, DOI 10.1093/rfs/hhaa009 (`REPORTED`, verified). Avramov, Cheng and Metzker, "Machine Learning vs. Economic Restrictions: Evidence from Stock Return Predictability", *Management Science* 69(5):2587-2619, 2023, DOI 10.1287/mnsc.2022.4449 (`REPORTED`, verified). Kelly, Malamud and Zhou, "The Virtue of Complexity in Return Prediction", *Journal of Finance* 79(1):459-503, 2024, DOI 10.1111/jofi.13298 (`REPORTED`, verified). Buncic, "Simplified: A Closer Look at the Virtue of Complexity in Return Prediction", SSRN 5239006, 2025 (`REPORTED`, verified). "Seemingly Virtuous Complexity in Return Prediction", BFI Working Paper 2025-104, 2025 (`REPORTED`, verified).

**What they establish.** Gu et al. find that trees and neural networks can outperform linear models on a large cross-section of characteristics, but the out-of-sample explanatory power is small and the comparison is against a linear model with the same information. Avramov et al. find that machine-learning return predictability is concentrated in hard-to-arbitrage stocks and is sensitive to economic restrictions; the apparent gain is not a free lunch. Kelly et al. prove that complexity can help in a low signal-to-noise environment with the right shrinkage, but Buncic re-runs the same data and code and finds the result depends on a zero-intercept restriction and an unconventional aggregation; a simple expanding-window linear model with mild shrinkage has a higher Sharpe ratio (0.699) than the preferred complex model (0.485), . The BFI paper finds the random-feature construction mechanically resembles volatility-timed momentum.

**Limits.** These are market-timing studies on monthly U.S. equity returns, not cross-sectional daily panels. Their disagreement is about a specific implementation; it does not prove that every complex model is worthless. Gu et al. use a large characteristic set and a long sample; a small panel with a few features is a different problem.

**Alternatives compared.** (i) Add a neural network: no evidence at this feature scale justifies the cost, the leakage surface or the tuning burden; the prior review's D-26 is right to exclude it. (ii) Keep the six-model registry and make a regularised linear model with an intercept the mandatory baseline: consistent with both the positive and the negative complexity evidence. (iii) Force the simplest model: too restrictive; trees can capture interactions, and the campaign should be allowed to compare. 

**Implication.** Keep the registry. Add a strong regularised-linear baseline (`Ridge` with an intercept and a declared alpha, or `LINEAR`) and require the model to beat it, not the train mean. Do not treat "more complex" as evidence of better.

### 3.3 Baselines, multiple testing and economic restrictions

**Sources.** Harvey, Liu and Zhu, "…and the Cross-Section of Expected Returns", *Review of Financial Studies* 29(1):5-68, 2016 (`REPORTED`). Chen and Zimmermann, "Open Source Cross-Sectional Asset Pricing", *Critical Finance Review* 11(2), 2022 (`REPORTED`). Hou, Xue and Zhang, "Replicating Anomalies", *Review of Financial Studies* 33(5):2019-2133, 2020 (`REPORTED`). Jensen, Kelly and Pedersen, "Is There a Replication Crisis in Finance?", *Journal of Finance* 78(5), 2023 (`REPORTED`). McLean and Pontiff, "Does Academic Research Destroy Stock Return Predictability?", *Journal of Finance* 71(1):5-32, 2016 (`REPORTED`).

**What they establish.** A single `t > 2` is not a discovery in a search over many models and specifications; Harvey et al. recommend a hurdle near 3.0 for a new factor. The factor zoo contains many fragile results; replication depends on construction choices and microcaps. Published predictability decays after publication. Multiple testing must count the models, features and specifications inspected, not only the final backtest.

**Limits.** These are cross-sectional factor studies, not predictive-model evaluations. A `t > 3` hurdle is a heuristic, not a theorem. The appropriate count depends on the campaign's declared family.

**Implication.** Whetstone's `INCREMENTAL_SKILL_SUPPORTED` must not be read as a finding. The campaign must count every model, baseline, tuning candidate and feature set inspected, and it must require an economic effect floor, not only a statistical threshold. S09 owns the selection count; S07 must supply the model-level count and the baseline count.

### 3.4 Cross-sectional transforms and rank IC

**Sources.** Spearman, "The Proof and Measurement of Association between Two Things", *American Journal of Psychology* 15(1):72-101, 1904 (`ESTABLISHED-THEORY`). Grinold and Kahn, *Active Portfolio Management*, 2nd ed., McGraw-Hill, 2000 (`REPORTED`). Freyberger, Neuhierl and Weber, "Dissecting Characteristics Nonparametrically", *Review of Financial Studies* 33(5):2326-2377, 2020 (`REPORTED`).

**What they establish.** Rank IC is invariant to any strictly monotone transform applied within a date. A pooled scaler across dates and entities is not a cross-sectional transform; it mixes time-series level shifts with cross-sectional differences. Characteristics can have non-linear and interaction effects; flexible models can capture them, but the comparison must be within-date.

**Limits.** A per-date rank transform discards level information, which may be economically relevant (e.g., a size effect). A per-date z-score keeps the level but is sensitive to outliers. Neither is universally better.

**Implication.** Add an optional, declared per-date transform (`CROSS_SECTIONAL_RANK` or `CROSS_SECTIONAL_ZSCORE`) and report it. Fit it on each date's cross-section only; a test date's cross-section is contemporaneous and available at that date, so it is not future information. Keep the pooled scaler as `NONE` for compatibility. The baseline must use the same transform.

### 3.5 Stability, regime sensitivity and interpretability

**Sources.** Nogueira, Sechidis and Brown, "On the Stability of Feature Selection Algorithms", *Journal of Machine Learning Research* 18(174):1-54, 2018 (`REPORTED`). Ang and Timmermann, "Regime Changes and Financial Markets", *Annual Review of Financial Economics* 4:313-337, 2012 (`REPORTED`). Lundberg and Lee, "A Unified Approach to Interpreting Model Predictions", NeurIPS 2017 (`REPORTED`). Molnar, *Interpretable Machine Learning*, 2nd ed., 2022 (`REPORTED`).

**What they establish.** Feature importance is unstable across resamples and folds, especially with correlated features. Financial relationships vary by regime. Post-hoc attribution is not causal identification.

**Limits.** Stability measures depend on the resampling design; regime definitions are researcher choices. Interpretability methods can disagree.

**Implication.** Report fold-level IC dispersion, the sign and rank stability of the top features across folds, and a regime split (e.g., high/low volatility or pre/post a declared date) as descriptive diagnostics. Do not use feature importance as a causal claim or as a selection criterion outside the training window.

### 3.6 Adaptive model discovery

**Sources.** Dwork, Feldman, Hardt, Pitassi, Reingold and Roth, "The reusable holdout: Preserving validity in adaptive data analysis", *Science* 349(6248):636-638, 2015 (`REPORTED`). Russo and Zou, "Controlling Bias in Adaptive Data Analysis Using Information Theory", AISTATS 2016 (`REPORTED`). White, "A Reality Check for Data Snooping", *Econometrica* 68(5):1097-1126, 2000 (`REPORTED`). Hansen, "A Test for Superior Predictive Ability", *Journal of Business and Economic Statistics* 23(4):365-380, 2005 (`REPORTED`).

**What they establish.** Repeated adaptive use of the same data invalidates naive inference; a reusable holdout or a noise-aware mechanism is needed. Model selection is a selection event and must be counted. Reality-check and SPA tests compare a set of models against a benchmark while controlling for data snooping.

**Limits.** The reusable-holdout results are general but require a mechanism; the financial application is not automatic. SPA and reality-check tests require a declared set of models and a benchmark, which the campaign can supply.

**Implication.** Adaptive model-family discovery is allowed only inside each outer training window, with every family and configuration counted in the ledger. The confirmation panel must remain untouched. A model family that is added after seeing a selection result is a new trial, not a free extension.

### 3.7 Cost at 100 experiments

The campaign reserves model fits before a run (`src/research/lab_v1/accounting.py:204-220`). The 100-experiment rehearsal reserves 516 model fits (`AGENTS.md`; recorded in the acceptance report). Each Whetstone fold fits one scaler and one estimator; a tuning pass adds `candidates × folds` fits, and the 32-candidate cap is what makes the worst case 128 fits per experiment. Ridge, OLS and ElasticNet fits are negligible at this scale; 300-tree forests and HistGradientBoosting dominate. A baseline suite must therefore not add one model fit per feature: compute each one-feature sort's rank IC directly from the training cross-section in O(TN), count it as a baseline inspection, and reserve model fits only for the composite and the declared estimators. The 100-experiment rehearsal completed in about 268 s (S12, recorded), so a vectorised baseline suite is affordable; a per-feature model fit would not be. The dominant scientific cost is not compute but the number of trials the baseline suite adds to the selection account (S09).

---

## 4. Findings

### S07-F01 — `ENFORCED` collapses each test window to its first dates

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P0.
- **Component:** Whetstone point-in-time evaluation.
- **Locations:** `src/research/whetstone_v1/engine.py:226-232` (`evaluate`), `src/research/whetstone_v1/tuning.py:68-71` (`_score`), `src/research/whetstone_v1/contract.py:206-214` (`POINT_IN_TIME`).
- **Current behaviour:** In `ENFORCED` mode the decision clock is `min(fold.test_start, spec.point_in_time.decision_time)`. Every training and test row is kept only if `row.available <= decision`. With a daily panel whose `available_at` is the row date, only the rows on `test_start` survive in each test window. The engine then reports one IC period per fold. A campaign requires at least 24 periods, so it returns `UNRESOLVED_INSUFFICIENT_PERIODS` (or refuses `FOLD_TEST_TOO_SMALL` when the test minimum is larger than one date's cross-section).
- **Evidence:** VERIFIED-RUN. A 40-day, 30-entity synthetic panel with `available_at = dateT00:00:00+00:00` and two folds of ten test days gave `test_rows = [30, 30]` and `ic_periods = 2`, `classification = UNRESOLVED_INSUFFICIENT_PERIODS`. The same panel in `RETROSPECTIVE` gave `test_rows = [300, 300]` and `ic_periods = 20`. Script: `/tmp/s07_probe.py` (scratch; command in Appendix A). VERIFIED-CODE: the filter is at `engine.py:231-232`.
- **Root cause:** The decision clock is fold-level, not row-level. The design treats the whole test window as if every prediction were made at its start, so later rows' features are excluded and the surviving rows use stale features.
- **References:** López de Prado (2018) ch. 7; Kaufman et al. (2012); Bergmeir and Benítez (2012).
- **Alternatives considered:** (i) Keep the fold-level clock and document that `ENFORCED` is only for features lagged by the window length: unusable for daily data and hides the defect. (ii) Use the global `decision_time` as a later cap: the code already takes the minimum, so it cannot extend the window. (iii) Keep `RETROSPECTIVE` for campaigns: abandons the point-in-time guarantee. (iv) Per-row decision clock: the correct option.
- **Recommended solution:** Add `point_in_time.decision_clock: ROW_CLOSE | FOLD_START` in a V002 spec. For `ROW_CLOSE`, a row at date `t` is eligible when `available_at <= t` (or `t` close, as declared); training rows are eligible when `available_at <= train_end`; the fold's `decision_time` is an upper bound, not a per-row cutoff. For `FOLD_START`, preserve the current semantics only for compatibility and refuse it in a campaign. Require `ENFORCED` for every non-SYNTHETIC campaign. Carry the prediction's actual `available_at` into the handoff instead of a fixed 23:59.
- **Expected benefit:** A point-in-time evaluation that uses all test dates, with each prediction made from information available at that date.
- **Scientific risks:** A feature whose timestamp is wrong will now be used; the timestamp is supplied data, not certified. A test row with a missing availability is refused, not silently dropped.
- **Effort:** M. **Dependencies:** S05 (panel availability semantics), S12 (campaign policy), S08 (handoff/trade timing).
- **Verification:** A ten-day test window with same-day availability retains all ten dates and at least 20 periods over two folds. A feature available after its row date is refused. A point-in-time campaign runs end-to-end and its handoff signal timestamp is the prediction's actual availability, strictly before the trade date.
- **Disposition:** REPLACE (the mode's semantics, not the whole stage). **Readiness:** R-08.

### S07-F02 — The label purge uses calendar days and ignores the realised-target clock

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P0.
- **Component:** Whetstone purge and target semantics.
- **Locations:** `src/research/whetstone_v1/engine.py:234-237` (outer purge), `src/research/whetstone_v1/tuning.py:63-77` (inner purge), `src/research/whetstone_v1/contract.py:113-117` (`target_horizon_days` optional), `src/research/lab_v1/campaign.py:81-92` (`_policy`), `src/research/lab_v1/campaign.py:423-460` (`_confirmation_folds`).
- **Current behaviour:** The outer purge keeps a training row when `row.when + timedelta(days=horizon) < test_start`, where `horizon = target_horizon_days` (default 0). The field is optional; a campaign's policy requires HAC/block and a baseline but not a horizon. The engine never reads the panel's `target_realised_at`, even though the Lab panel carries it (`lab_v1/pit.py:39-40`). A target whose realisation is delayed by publication or restatement can therefore overlap the test start even when the declared horizon looks sufficient.
- **Evidence:** VERIFIED-RUN for the calendar case. With business days, `train_end = 2021-02-05` (Friday), `test_start = 2021-02-08` (Monday), `horizon = 5`, the last kept training row is `2021-02-02`; five business days later is `2021-02-09`, **after** the test start. Its 5-trading-day target includes the first test day's return. The purge condition is at `engine.py:237`. VERIFIED-CODE for the realisation clock: `_rows` requires only `time`, `entity`, `target` and the features (`engine.py:63-87`); `target_realised_at` is not read anywhere in `whetstone_v1`.
- **Root cause:** The purge is a calendar-day arithmetic approximation of a label interval, and the exact clock already present in the panel is not part of the contract or the engine. The horizon is optional, so the default is no purge.
- **References:** López de Prado (2018) ch. 7 (purge the label interval); Kaufman et al. (2012); `docs/evidence_infrastructure_v001.md` (four clocks; a realised target is blank until its horizon closes).
- **Alternatives considered:** (i) Keep calendar days and document the limitation: still leaks across weekends and holidays. (ii) Use calendar days but require a larger horizon: over-purges and does not fix delayed realisation. (iii) Use trading periods from the panel's date index: better, but still an assumption. (iv) Use `target_realised_at` when present, trading periods otherwise: the exact and fallback design.
- **Recommended solution:** Add `variables.target_realised_at` (optional column) and `validation.target_horizon_periods` (integer). If the realisation column is present, purge a training row unless `target_realised_at < test_start`. Otherwise purge by the number of distinct panel dates between the row date and the test start, not calendar days. For a non-SYNTHETIC fixture, require one of the two. The campaign policy must require either a realisation column or `target_horizon_periods >= 1`. HAC lags and block length are expressed in periods, not days. The handoff reads the same horizon (see F04).
- **Expected benefit:** The training label cannot contain the test label; a long or delayed target is handled exactly, and a missing declaration is refused before a run.
- **Scientific risks:** The realisation clock is supplied data; a wrong clock is worse than a declared horizon because it looks exact. The result must label the clock source (`PANEL_REALISED_AT` vs `DECLARED_PERIODS`).
- **Effort:** M. **Dependencies:** S05 (panel schema), S04 (claim measurement), S09 (trial accounting), S12 (policy).
- **Verification:** A weekend-gap panel with a five-trading-day target purges every row whose label reaches the test start, checked against an independent reference. A panel with `target_realised_at` one day after the horizon purges the extra row. A campaign without a horizon or realisation column is refused.
- **Disposition:** EXTEND. **Readiness:** R-08.

### S07-F03 — A negative `minimum_skill` still yields `INCREMENTAL_SKILL_SUPPORTED`

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1.
- **Component:** Whetstone classification and campaign gate.
- **Locations:** `src/research/whetstone_v1/contract.py:179-184` (`minimum_skill` may be -1), `src/research/whetstone_v1/engine.py:202-214` (`_classification`), `src/research/lab_v1/campaign.py:35-36` (stage success).
- **Current behaviour:** `minimum_skill` is accepted in `[-1, 1]`. `_classification` compares `skill_vs_baseline >= minimum_skill` and labels the result `INCREMENTAL_SKILL_SUPPORTED` if the IC condition also holds. A model with a significant IC but a worse RMSE than the baseline can therefore be called a supported incremental skill. The campaign treats that label as stage success and proceeds to Temper.
- **Evidence:** VERIFIED-RUN. `_classification` with `ic_periods = 40`, `mean_rank_ic = 0.05`, `ic_t_stat = 3.0`, `skill_vs_baseline = -0.20`, `minimum_ic = 0.02`, `minimum_skill = -1.0` returned `INCREMENTAL_SKILL_SUPPORTED`. The call is in `/tmp/s07_probe.py`; the code is at `engine.py:202-214`.
- **Root cause:** The label conflates a significant rank association with an improvement over the baseline, and the threshold is caller-declared without a floor.
- **References:** Gu et al. (2020) (rank IC and economic performance are different); Avramov et al. (2023); Harvey et al. (2016).
- **Alternatives considered:** (i) Require `minimum_skill >= 0`: minimal and correct for the current label. (ii) Rename the label to `PREDICTIVE_ASSOCIATION_SUPPORTED` and report skill separately: more honest, but the campaign gate still needs a skill condition. (iii) Require both a positive IC and a positive skill with a declared economic floor: best.
- **Recommended solution:** In V002, `minimum_skill` must be `>= 0` for `INCREMENTAL_SKILL_SUPPORTED`; `minimum_ic` must be `> 0`; add `minimum_skill` as a required declared field with a documented economic floor. If either condition is not met, the label is `NO_INCREMENTAL_SKILL` or `UNRESOLVED_UNDERPOWERED`, never `SUPPORTED`. Add a negative-control test.
- **Expected benefit:** A model that is worse than the baseline cannot pass the stage, and the label means what it says.
- **Scientific risks:** A positive IC with negative RMSE can be economically interesting in a portfolio context even if it is not a better point forecast; the result should still report the IC, but not call it incremental skill.
- **Effort:** S. **Dependencies:** S09 (campaign gate), S06 (inference).
- **Verification:** The negative-skill case is refused. A weak but positive-skill case passes. A noise panel with 40 periods does not pass at the declared floor.
- **Disposition:** OPTIMISE. **Readiness:** R-08, R-17 (evaluation semantics).

### S07-F04 — The target horizon and the portfolio holding period are never aligned

- **Severity:** HIGH. **Confidence:** PLAUSIBLE (code path; no end-to-end run with a long-horizon target). **Priority:** P1.
- **Component:** Whetstone→Temper handoff.
- **Locations:** `src/research/lab_v1/handoff.py:23-96` (`build`), `src/research/lab_v1/driver.py:25-45` (`_temper_block`), `src/research/lab_v1/driver.py:528-536` (`target_semantics` summary), `src/research/temper_v1/engine.py:304-310` (trade-date filter).
- **Current behaviour:** The handoff maps a prediction dated `D` to the next market date and carries it for at most `max_signal_age_days` (default 5). It does not read the Whetstone spec's `target_horizon_days` and does not compare it with the Temper spec's `portfolio.rebalance_days` or a declared holding period. The campaign summary states `WHETSTONE_TARGET_IS_NEXT_PERIOD_FORWARD_RETURN` and `PERIOD_FORWARD_TOTAL_RETURN_OF_THE_NEXT_PERIOD` as assumptions. A model trained on a 5-day or 21-day target is used as a 1-day signal if the Temper spec rebalances daily. The Temper result then evaluates a different horizon from the one the model was trained to predict.
- **Evidence:** VERIFIED-CODE. `handoff.build` receives only `whetstone_result` (predictions), the market panel, the Temper template and the max age; the Whetstone spec is not an argument. `grep` finds no read of `target_horizon_days` in `handoff.py` or `driver._temper_block`. `battle_bridge.py:230` uses the Whetstone target horizon for the forward strategy, while the confirmation Temper may use a different rebalance period, so the forward and historical horizons can differ.
- **Root cause:** The handoff was designed for a next-period return and the campaign records that assumption instead of enforcing it.
- **References:** `docs/research_lifecycle_v001.md` (the handoff is causal); `docs/battle_lab_integration_v001.md` (the state's horizon is the confirmation holding); Gu et al. (2020) (the prediction target defines the economic question).
- **Alternatives considered:** (i) Keep the assumption and require all Whetstone targets to be next-period: simple but restricts the research question and is not checked. (ii) Let the handoff carry any horizon and document the mismatch: a silent invalidation. (iii) Require the Temper rebalance/holding period to equal the Whetstone target horizon, and record both: the correct option. (iv) Allow a mismatch only with an explicit `HORIZON_MISMATCH` label and no supported portfolio claim: a fallback.
- **Recommended solution:** Pass the Whetstone spec (or its horizon) to `handoff.build`. Require `portfolio.rebalance_days` (or a new `signal_holding_periods`) to equal the target horizon in periods, or refuse with `HANDOFF_HORIZON_MISMATCH`. Set `max_signal_age_days >= holding_periods`. Record the horizon source and the holding period in the handoff and the campaign summary. Align the Battle bridge with the same value.
- **Expected benefit:** Temper evaluates the horizon the model was trained on; the forward state uses the same horizon as the confirmation.
- **Scientific risks:** A monthly target with a monthly rebalance has few independent periods; the sample-size and inference limits become more severe. The campaign must not treat a long-horizon result as if it had daily observations.
- **Effort:** M. **Dependencies:** S08 (Temper holding), S09 (confirmation), S10 (Battle horizon), S12 (driver).
- **Verification:** A 5-period target with a 1-day Temper rebalance is refused. The same target with a 5-period holding passes and the handoff records both. The campaign summary's horizon equals the Temper holding and the Battle state's horizon.
- **Disposition:** EXTEND. **Readiness:** R-08, R-12 (integration).

### S07-F05 — The top/bottom spread breaks prediction ties using the target

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2.
- **Component:** Whetstone diagnostic.
- **Locations:** `src/research/whetstone_v1/engine.py:109-123` (`_spread`).
- **Current behaviour:** For each date, `points = sorted(grouped[when])` where each point is `(prediction, target)`. Ties in prediction are ordered by the realised target. The top quintile is then taken from the sorted list. A model with constant predictions is ranked by the target, so the "top" quintile contains the highest realised outcomes and the "bottom" the lowest. The reported spread is positive even though the model has no information.
- **Evidence:** VERIFIED-RUN. Ten rows on one date with targets `1..10` and ten constant predictions `0.0` gave `mean_top_bottom_quintile = 8.0`, `hit_rate = 1.0`. `_period_ic` skips a constant prediction, but `_spread` does not. The call is in `/tmp/s07_probe.py`; the code is at `engine.py:109-123`.
- **Root cause:** Tuple sorting uses the second element as a tie-breaker; the code treats a prediction tie as a target order.
- **References:** Spearman (1904); Grinold and Kahn (2000).
- **Alternatives considered:** (i) Sort by prediction only and keep the target order arbitrary: still biased if the sort is stable. (ii) Skip dates with fewer than five distinct predictions: simple and conservative. (iii) Average the boundary quantiles over all tied members: more informative but more code.
- **Recommended solution:** Rank by prediction only; for a tied boundary, average the target over all tied members admitted to the quintile, or skip the date if the number of distinct predictions is below the quintile size. Report the tie fraction. Add a test with a constant prediction.
- **Expected benefit:** A diagnostic cannot be positive for an uninformative model.
- **Scientific risks:** Skipping tied dates reduces the diagnostic sample; that is honest.
- **Effort:** S. **Dependencies:** none.
- **Verification:** Constant predictions give `None` or a spread of zero with a tie fraction of 1.0. A monotone signal still gives a positive spread.
- **Disposition:** OPTIMISE. **Readiness:** R-08.

### S07-F06 — No per-date cross-sectional transform; the pooled scaler mixes time and cross-section

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2.
- **Component:** Whetstone preprocessing.
- **Locations:** `src/research/whetstone_v1/engine.py:28-61` (`_model`), `engine.py:270-273` (fit), `engine.py:141-150` (`_baseline`).
- **Current behaviour:** The only transform is `StandardScaler` fitted on all training rows across all dates and entities. Features are not ranked or standardised within a date. For a cross-sectional return target, a pooled scaler can let market-wide level shifts dominate the coefficients, and the model's RMSE is a mixture of time-series and cross-sectional variation.
- **Evidence:** VERIFIED-CODE. `make_pipeline(StandardScaler(), estimator)` is fitted on `x_train` (`engine.py:270-273`); no per-date grouping exists in `engine.py` or `tuning.py`.
- **Root cause:** The stage treats a panel as a tabular regression, not a cross-sectional prediction problem.
- **References:** Freyberger et al. (2020); Grinold and Kahn (2000); Gu et al. (2020) (cross-sectional characteristic models).
- **Alternatives considered:** (i) Leave the pooled scaler: simple but not cross-sectionally comparable. (ii) Always rank within date: loses level information and changes the economic question. (iii) Declare a transform per spec: the right option.
- **Recommended solution:** Add `variables.transform: NONE | CROSS_SECTIONAL_RANK | CROSS_SECTIONAL_ZSCORE` in V002. Apply it within each date, on training and test dates separately; a test date's cross-section is contemporaneous, not future. Apply the same transform to every baseline. Report the transform and the number of entities per date.
- **Expected benefit:** The model compares like with like across entities, and the baseline is comparable.
- **Scientific risks:** A rank transform changes the target-model relationship; a level effect may be lost. The spec must declare the choice, and the campaign must keep it fixed across the comparison family.
- **Effort:** M. **Dependencies:** S09 (comparison family), S08 (signal interpretation).
- **Verification:** A panel with a time-varying common scale produces the same within-date ranks under the rank transform; a level-only signal is unchanged under `NONE` and altered under `RANK`. The transform is recorded in the result.
- **Disposition:** EXTEND. **Readiness:** R-08.

### S07-F07 — The baseline suite and the economic effect floor are too weak

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P1.
- **Component:** Whetstone metrics and campaign policy.
- **Locations:** `src/research/whetstone_v1/contract.py:179-184`, `src/research/whetstone_v1/engine.py:141-150`, `src/research/lab_v1/campaign.py:81-92`.
- **Current behaviour:** The only baselines are `TRAIN_MEAN` and a train-only `LINEAR` model. A campaign can declare `TRAIN_MEAN`, `minimum_skill = 0` and `minimum_ic = 0.02`. There is no one-feature sort baseline, no equal-weight feature composite, and no minimum economic effect or power screen. A model that beats a constant by a negligible amount can pass if the IC test is significant.
- **Evidence:** VERIFIED-CODE. `metrics.baseline` is restricted to `TRAIN_MEAN` or `LINEAR` (`contract.py:184`); `minimum_skill` may be -1 (`:183`); the campaign policy checks the presence of a baseline but not its strength (`campaign.py:86-87`). The prior review recommended a strong baseline (D-24); only the linear option was added.
- **Root cause:** The baseline was treated as a label rather than a comparator set, and the effect floor was left to the caller.
- **References:** Gu et al. (2020); Avramov et al. (2023); Harvey et al. (2016); Chen and Zimmermann (2022).
- **Alternatives considered:** (i) Require `LINEAR` only: stronger than train mean but still one comparator. (ii) Add a factor-model baseline: requires a factor library the repository does not have. (iii) Add one-feature sort and equal-weight composite baselines: implementable from the declared features and directly relevant.
- **Recommended solution:** Add `metrics.baselines` as a list from `TRAIN_MEAN`, `LINEAR`, `RIDGE`, `ONE_FEATURE_SORT` and `EQUAL_WEIGHT_FEATURE_COMPOSITE`. Fit each on training rows only; report RMSE, rank IC and skill for each; the classification uses the **best** baseline. Add a declared `minimum_effect` (the smallest IC worth investigating) and a power screen based on the number of periods; label an underpowered result `UNRESOLVED_UNDERPOWERED`. Count the baseline fits in the ledger.
- **Expected benefit:** A model must beat a meaningful comparator set, not a constant; the campaign cannot pass an underpowered or economically trivial result.
- **Scientific risks:** More baselines mean more trials; the ledger must count them. A one-feature sort can overfit the training period; it must be fitted per fold and not on test data.
- **Effort:** M. **Dependencies:** S09 (trial count), S06 (power), S12 (policy).
- **Verification:** A noise panel does not pass against the best baseline. A model that beats train mean but not the linear baseline is not supported. The best baseline is reported for every result.
- **Disposition:** EXTEND. **Readiness:** R-08, R-17.

### S07-F08 — No regression test covers the point-in-time, purge, tie or label failures

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P1.
- **Component:** Whetstone tests.
- **Locations:** `tests/test_whetstone_v1.py:1-178`; `tests/offline_inventory.json` (the reviewed inventory).
- **Current behaviour:** The 11 tests cover signal detection, noise rejection, embargo refusal, test overlap, dataset tamper, a 3-day purge count, the linear baseline, HAC and block determinism, per-fold parameters, and the demo. They do not cover `ENFORCED` mode, a weekend/trading-day horizon, a delayed `target_realised_at`, a negative-skill label, the top/bottom tie artefact, tuning isolation from the outer test window, or a confirmation fold boundary. All 11 pass (`python -s -m unittest tests.test_whetstone_v1`, 10.791 s).
- **Evidence:** VERIFIED-RUN (11 tests, OK) and VERIFIED-CODE (test file). Probe E is a positive control: changing only the last fold's outer-test targets left every chosen alpha unchanged (`outer_test_used: false`). That behaviour has no test.
- **Root cause:** Tests were written for the happy path and one purge count; the new point-in-time and selection semantics arrived without negative controls.
- **References:** Kaufman et al. (2012) (leakage detection); López de Prado (2018).
- **Alternatives considered:** (i) Add tests only for the fixes: risks leaving the current behaviour untested. (ii) Add one end-to-end synthetic campaign: expensive and does not isolate the boundary. (iii) Named unit tests for each failure: the right option.
- **Recommended solution:** Add `tests/test_whetstone_leakage_v1.py` with the named tests in WP05; update `tests/offline_inventory.json` with a real review reason. Each test must fail on the current commit where the behaviour is defective and pass after the fix.
- **Expected benefit:** The defects cannot return silently; the audit's probes become permanent controls.
- **Scientific risks:** None; the tests are synthetic.
- **Effort:** S. **Dependencies:** S07-WP01–WP04, S14 (inventory).
- **Verification:** The new module fails before the fixes and passes after; the inventory equals the test code exactly.
- **Disposition:** EXTEND. **Readiness:** R-08, R-13.

### S07-F09 — The period floor and the stated calibration do not match the code

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2.
- **Component:** Whetstone documentation and result text.
- **Locations:** `src/research/whetstone_v1/engine.py:190-199` (comment and `MINIMUM_IC_PERIODS`), `src/research/whetstone_v1/runner.py:114-124` (`_limitations`), `docs/whetstone_v001.md:59-74`.
- **Current behaviour:** `MINIMUM_IC_PERIODS` is 24. The documentation says the classification requires "at least ten test periods". `_limitations` appends "Fewer than ten test periods" whenever `ic_periods < 24`, so a 12-period result is told it has fewer than ten. The engine comment says HAC size "falls to about 7 percent at 250"; S06 measures 9.6% at 250 (`S06_findings.json`, recorded, not re-run here).
- **Evidence:** VERIFIED-RUN. `MINIMUM_IC_PERIODS = 24`; a 12-period result is `UNRESOLVED_INSUFFICIENT_PERIODS` and its limitations list contains "Fewer than ten test periods"; a 24-period result is `INCREMENTAL_SKILL_SUPPORTED` at the probe thresholds. Output in Appendix A.
- **Root cause:** The floor was raised from ten to 24 without updating the text or the comment.
- **References:** `docs/whetstone_v001.md`; S06 calibration.
- **Alternatives considered:** (i) Change the text to 24: minimal. (ii) Make the floor a declared spec field: flexible but invites threshold shopping. (iii) Derive the floor from the declared inference method: best long-term, but S06 owns the calibration.
- **Recommended solution:** Use one constant in the code, the result and the documentation. Say "fewer than 24", not "fewer than ten". Replace the stale 7% claim with the measured value and a reference to the calibration report. If S06 changes the method, the floor and text change with it.
- **Expected benefit:** A reader is not misled about why a result is unresolved.
- **Scientific risks:** None.
- **Effort:** S. **Dependencies:** S06.
- **Verification:** A 12-period result says 24; a 23-period result says 24; the doc and the code agree.
- **Disposition:** OPTIMISE. **Readiness:** R-08.

### S07-F10 — Model-fit diagnostics are missing and `GRADIENT_BOOSTING` is a different estimator

- **Severity:** LOW. **Confidence:** CONFIRMED. **Priority:** P2.
- **Component:** Whetstone model layer and reporting.
- **Locations:** `src/research/whetstone_v1/engine.py:28-61` (`_model`), `src/research/whetstone_v1/runner.py:126-128` (tree caveat), `src/research/whetstone_v1/engine.py:109-123` (`_spread`).
- **Current behaviour:** `GRADIENT_BOOSTING` is `HistGradientBoostingRegressor`, with `early_stopping='auto'`; the result records the declared `max_iter` but not the actual iteration count or whether early stopping fired. `ElasticNet` uses `max_iter=20000` but the result does not report convergence. `_limitations` warns about tree importance for `RANDOM_FOREST` and `GRADIENT_BOOSTING` but not `EXTRA_TREES`, which is also a tree.
- **Evidence:** VERIFIED-CODE at the cited lines. The docs call the model "Gradient Boosting", which is a different scikit-learn estimator from `HistGradientBoostingRegressor`; the specification name and the implementation name differ.
- **Root cause:** The registry name was kept while the estimator was changed for speed; fit diagnostics were not part of the result contract.
- **References:** Friedman (2001) (gradient boosting); scikit-learn `HistGradientBoostingRegressor` documentation (`REPORTED`); Molnar (2022) (interpretability caveats).
- **Alternatives considered:** (i) Switch to `GradientBoostingRegressor`: slower and not clearly better at this scale. (ii) Keep `HistGradientBoostingRegressor` and rename the registry entry: honest. (iii) Report `n_iter_`, `converged` and the early-stopping setting: required either way.
- **Recommended solution:** Record `estimator_class`, `n_iter_`, `early_stopping` and `converged` in the result. Rename the registry entry to `HIST_GRADIENT_BOOSTING` or document the mapping. Add `EXTRA_TREES` to the tree-importance caveat. Refuse a fit that did not converge.
- **Expected benefit:** A reader can tell which estimator ran and whether it converged; the importance caveat is not selectively missing.
- **Scientific risks:** Refusing non-converged fits may make some configurations fail; that is honest.
- **Effort:** S. **Dependencies:** none.
- **Verification:** The result records the class and iteration count; a deliberately tiny `max_iter` ElasticNet fit is reported as non-converged or refused; the ExtraTrees caveat appears.
- **Disposition:** OPTIMISE. **Readiness:** R-08.

---

## 5. Readiness criterion R-08 (purge by target horizon)

**Status: PARTIAL** (the official record says PASS; that is not supported).

| Dimension | Assessment |
| --- | --- |
| Engineering capability | `target_horizon_days`, outer and inner purge, and confirmation folds with `embargo + horizon + 1` exist. The field is optional and the campaign policy does not require it. `ENFORCED` mode exists but is unusable on a daily panel. |
| Internal mathematical verification | The purge uses calendar days, not trading periods; `target_realised_at` is ignored; a weekend gap under-purges a five-trading-day target; `ENFORCED` retains only the first dates of a window. The tests check one count, not the boundary. |
| Synthetic operational evidence | 11 Whetstone tests pass. No campaign rehearsal uses `ENFORCED`; the synthetic demonstrations I inspected use `RETROSPECTIVE` Whetstone specs (`lab_v1/evidence_demo.py`, `lab_v1/__main__.py`). No test covers a delayed realisation, a weekend horizon or a negative-skill label. |
| External empirical evidence | No real point-in-time panel, no vendor timestamps, no licensed data. |

**Internally resolvable deficiencies:** F01, F02, F03, F04, F05, F06, F07, F08, F09, F10 — all except the external data.

**Legitimate closure conditions:** A V002 point-in-time panel with a 24+ period test window runs under `ENFORCED` with every test date retained; a five-trading-day target over a weekend and a delayed `target_realised_at` are both purged exactly against an independent reference; a negative-skill result is refused; the handoff refuses a horizon mismatch; the new tests fail before and pass after; the reviewed inventory is updated; a clean synthetic campaign records `claim_scope` and `authorises: []`.

---

## 6. Proposed work packages

### S07-WP01 — Point-in-time decision semantics V002

- **Objective:** Make `ENFORCED` usable and exact on a daily panel: every test row is predicted from information available at that row's decision time, and no test window collapses.
- **Resolves:** S07-F01.
- **Files:** `src/research/whetstone_v1/contract.py`, `engine.py`, `tuning.py`, `src/research/lab_v1/handoff.py`, `src/research/lab_v1/campaign.py` (policy), `docs/whetstone_v001.md`, `tests/test_whetstone_leakage_v1.py`.
- **Architecture change:** `WHETSTONE_EVALUATION_SPEC_V002` adds `point_in_time.decision_clock: ROW_CLOSE | FOLD_START` (default `ROW_CLOSE`) and `decision_lag_periods` (default 0). In `ROW_CLOSE`, a row at date `t` is eligible when `available_at <= decision_time(t)`, where `decision_time(t)` is `t` at the declared close (or `t - lag`); training rows use `train_end`. The fold's `decision_time` is a global upper bound. `FOLD_START` preserves V001 for reproduction and is refused by a campaign. `handoff.build` receives the Whetstone spec and writes the prediction's actual `available_at`; Temper's `available.date() < trade_date` check remains.
- **Input/output contract:** The result gains `point_in_time: {mode, decision_clock, decision_lag_periods, rows_used, rows_refused}` and each prediction gains `available_at`. The handoff gains `source_available_at` per row.
- **Errors and refusals:** `POINT_IN_TIME_MISSING_AVAILABILITY`, `POINT_IN_TIME_FUTURE_AVAILABILITY`, `POINT_IN_TIME_CLOCK_UNDECLARED`, `HANDOFF_HORIZON_MISMATCH`.
- **Security:** No credential, provider or network path. Availability timestamps are supplied data and labelled as such.
- **Compatibility:** V001 results replay; V001 specs are refused by the V002 campaign surface, not reinterpreted.
- **Downstream consumers:** `lab_v1/driver`, `handoff`, `battle_bridge`, `docs`.
- **Dependencies:** S05 (panel availability), S12 (campaign policy), S08 (trade timing).
- **Tests:** `test_enforced_retains_every_test_date`; `test_row_available_after_decision_is_refused`; `test_row_available_before_decision_is_used`; `test_fold_start_compatibility`; `test_handoff_carries_actual_availability`.
- **Acceptance:** A two-fold, ten-day synthetic window under `ENFORCED` retains 300 test rows and 20 periods (not 30 and 2); the result replays byte for byte; a campaign with `ENFORCED` completes and the handoff signal is strictly before the trade date.
- **Non-goals:** No intraday timestamp, no vendor certification, no change to the six-model registry.
- **Effort:** M. **Priority:** P0.

### S07-WP02 — Realisation-clock purge and horizon alignment

- **Objective:** Purge every training label that reaches the test start, using the panel's realised-target clock where available and trading periods otherwise; require the portfolio holding period to match the model's target horizon.
- **Resolves:** S07-F02, S07-F04.
- **Files:** `whetstone_v1/contract.py`, `engine.py`, `tuning.py`, `lab_v1/campaign.py`, `lab_v1/handoff.py`, `docs/whetstone_v001.md`, tests.
- **Architecture change:** Add `variables.target_realised_at` and `validation.target_horizon_periods`. If the realisation column exists, a training row is kept only when `target_realised_at < test_start`. Otherwise, count distinct panel dates and keep a row only when its target horizon in periods ends before `test_start`. For a non-SYNTHETIC fixture, require the column or a positive period horizon. HAC lags and block length are in periods. The handoff requires `portfolio.rebalance_days` (or `signal_holding_periods`) to equal the target horizon and sets `max_signal_age_days >= holding_periods`.
- **Input/output contract:** `HORIZON_SOURCE` is `PANEL_REALISED_AT` or `DECLARED_PERIODS`; the result records the per-fold `purged_rows`, `last_kept_date`, `first_test_date` and `horizon_source`. The handoff records `target_horizon_periods`, `holding_periods`, `max_signal_age_days`.
- **Errors and refusals:** `TARGET_HORIZON_UNDECLARED`, `TARGET_REALISED_AT_MISSING`, `HANDOFF_HORIZON_MISMATCH`, `SIGNAL_AGE_TOO_SHORT`.
- **Security:** The realisation clock is an attestation; label it `PANEL_SUPPLIED`.
- **Compatibility:** `target_horizon_days` remains a deprecated alias for V001; it is converted with the panel calendar and the conversion is recorded.
- **Downstream consumers:** `lab_v1/driver`, `handoff`, `battle_bridge`, `campaign` report.
- **Dependencies:** S05 (panel schema), S04 (claim measurement), S09 (trial count), S12 (policy), S10 (horizon).
- **Tests:** `test_weekend_horizon_purges_crossing_label`; `test_target_realised_at_purges_delayed_label`; `test_non_synthetic_requires_horizon`; `test_handoff_horizon_must_match_holding`; `test_hac_lag_uses_periods`.
- **Acceptance:** The probe case (last kept 2021-02-02, five business days to 2021-02-09, test start 2021-02-08) purges the row; a delayed realisation one day after the horizon purges the row; a 5-period target with a 1-day Temper rebalance is refused.
- **Non-goals:** No vendor restatement model, no new data source, no change to Crucible.
- **Effort:** M. **Priority:** P0.

### S07-WP03 — Baseline suite, effect floor and label integrity

- **Objective:** A supported label means the model beats the best declared baseline by a declared minimum, not merely a train mean.
- **Resolves:** S07-F03, S07-F07.
- **Files:** `whetstone_v1/contract.py`, `engine.py`, `lab_v1/campaign.py`, `docs/whetstone_v001.md`, tests.
- **Architecture change:** `metrics.baselines` is a list from `TRAIN_MEAN`, `LINEAR`, `RIDGE`, `ONE_FEATURE_SORT`, `EQUAL_WEIGHT_FEATURE_COMPOSITE`; every baseline is fitted on training rows only and transformed with the same `variables.transform`. The result reports RMSE, mean rank IC, skill and the number of parameters for each; `best_baseline` and `skill_vs_best_baseline` are primary. `minimum_skill >= 0`, `minimum_ic > 0`, and a declared `minimum_effect` are required. A power screen labels `UNRESOLVED_UNDERPOWERED` when the detectable effect exceeds `minimum_effect`. The one-feature sort and composite fits are counted as selection trials.
- **Input/output contract:** `metrics: {primary, minimum_ic, minimum_skill, minimum_effect, baselines, ic_inference}`; result `baselines: [{name, rmse, mean_rank_ic, skill, params}]`, `best_baseline`, `skill_vs_best_baseline`, `power: {n_periods, mde, status}`.
- **Errors and refusals:** `MINIMUM_SKILL_NEGATIVE`, `MINIMUM_IC_NOT_POSITIVE`, `MINIMUM_EFFECT_UNDECLARED`, `BASELINE_UNKNOWN`.
- **Security:** No model provider; all baselines are deterministic local fits.
- **Compatibility:** V001 `baseline: TRAIN_MEAN|LINEAR` is read as a one-element list; a V001 result remains valid but is not relabelled.
- **Downstream consumers:** `lab_v1/driver` (stage gate), `campaign` (trial count), report.
- **Dependencies:** S09 (trial accounting), S06 (power), S12 (policy).
- **Tests:** `test_negative_skill_never_supported`; `test_noise_does_not_beat_best_baseline`; `test_one_feature_sort_is_train_only`; `test_best_baseline_recorded`; `test_underpowered_is_unresolved`.
- **Acceptance:** The probe negative-skill case returns `NO_INCREMENTAL_SKILL`; every supported result names the best baseline and the skill margin; a noise panel with 40 periods does not pass.
- **Non-goals:** No neural network, no factor library, no new data.
- **Effort:** M. **Priority:** P1.

### S07-WP04 — Diagnostics, transforms and reporting

- **Objective:** Remove the tie artefact, add a declared per-date transform, report fit diagnostics and make the period-floor text truthful.
- **Resolves:** S07-F05, S07-F06, S07-F09, S07-F10.
- **Files:** `whetstone_v1/engine.py`, `runner.py`, `contract.py`, `docs/whetstone_v001.md`, tests.
- **Architecture change:** `_spread` ranks by prediction only and skips or averages ties; the result reports `tie_fraction`. `variables.transform` adds `NONE|CROSS_SECTIONAL_RANK|CROSS_SECTIONAL_ZSCORE`, applied within each date. `runner._limitations` uses `MINIMUM_IC_PERIODS` and says "fewer than 24"; the stale 7% comment is replaced by the S06 measurement. The result records `estimator_class`, `n_iter_`, `converged`, `early_stopping`; `EXTRA_TREES` gets the tree-importance caveat.
- **Input/output contract:** `variables: {time, entity, target, features, transform}`; result `diagnostics: {tie_fraction, transform, estimator_class, n_iter, converged, early_stopping}`.
- **Errors and refusals:** `TRANSFORM_UNKNOWN`, `MODEL_NOT_CONVERGED`, `SPREAD_TOO_FEW_DISTINCT`.
- **Security:** None.
- **Compatibility:** `transform` defaults to `NONE`; V001 results are unchanged.
- **Downstream consumers:** report, `campaign`, `battle_bridge` (horizon).
- **Dependencies:** S06 (floor and calibration text), S09 (comparison family).
- **Tests:** `test_constant_predictions_have_no_spread`; `test_per_date_rank_is_within_date`; `test_limitation_text_uses_24`; `test_extra_trees_caveat`; `test_non_converged_elastic_net_refused`.
- **Acceptance:** A constant prediction gives no positive spread; a per-date transform does not use another date's cross-section; a 12-period result says 24; a non-converged fit is refused or flagged.
- **Non-goals:** No model-family expansion, no causal interpretation of importance.
- **Effort:** S. **Priority:** P2.

### S07-WP05 — Leakage regression suite

- **Objective:** Make every probe a named, reviewed regression test and bind it to the offline inventory.
- **Resolves:** S07-F08.
- **Files:** `tests/test_whetstone_leakage_v1.py` (new), `tests/offline_inventory.json`, `docs/verification_performance_v001.md` if the module is sharded.
- **Architecture change:** None in production; the tests use synthetic panels and a temporary root. Each test names the failure it prevents. The inventory entry gives a real review reason, not a label.
- **Input/output contract:** Tests only.
- **Errors and refusals:** A test that does not fail on the defective commit is not accepted as a regression test; the report records the before/after result.
- **Security:** No credential, provider, real data or network.
- **Compatibility:** The guard and inventory rules are unchanged; the module is added to the reviewed set.
- **Downstream consumers:** `offline_checks`, `guarded_shards`, the acceptance record.
- **Dependencies:** WP01–WP04, S14.
- **Tests:** `test_enforced_retains_every_test_date`; `test_weekend_horizon_purges_crossing_label`; `test_target_realised_at_purges_delayed_label`; `test_negative_skill_never_supported`; `test_constant_predictions_have_no_spread`; `test_tuning_ignores_outer_test_labels`; `test_handoff_horizon_must_match_holding`; `test_confirmation_folds_use_no_selection_labels`.
- **Acceptance:** Each named test fails on `a9422d0` for the relevant defect and passes on the implemented branch; the guarded module runs in the standard shard; the inventory equals the test code.
- **Non-goals:** No full-suite run in the audit; no production change in this workstream.
- **Effort:** S. **Priority:** P1.

---

## 7. External dependencies

- A licensed point-in-time panel with feature publication timestamps and a target realisation clock. Without it, the V002 semantics can be tested only on synthetic fixtures.
- A declared trading calendar for the panel. The engine can derive it from the panel's distinct dates; a vendor calendar would be more exact.
- A named human decision on the minimum economic effect for the pilot. The code can enforce a declared floor; it cannot choose the economic threshold.
- No provider, credential, order or capital is needed for any S07 work package.

---

## 8. Preserve

- The fold contract: ordered, non-overlapping test windows, a strict embargo, and a refusal rather than a silently dropped fold.
- Train-only scaler and estimator fitting; deterministic seeds and `n_jobs=1`.
- Per-outer-fold tuning on a train-only inner split, with the `embargo + horizon + 1` gap and a 32-candidate cap.
- The write-once result, the plan/dataset hash checks, `verify --rerun`, and `authorises: []`.
- The causal next-date handoff and Temper's `available_at < trade_date` rule.
- The six-model registry and the no-neural-network decision (D-26).
- The `NO_INCREMENTAL_SKILL` and `UNRESOLVED_INSUFFICIENT_PERIODS` labels; never promote a synthetic or retrospective result.

---

## 9. Cross-component notes for the principal

- **S06:** Whetstone's pass condition is only as good as its IC inference. S06 measures 14.3% HAC size at 60 periods, 9.6% at 250 and 15.5% block-bootstrap size at 60 (recorded). Do not fix this inside Whetstone; adopt S06's EWC and persistence gate, and keep the method and `nu` in the result.
- **S09:** The Whetstone gate is a selection event. Hypotheses stopped at Whetstone produce no Temper result and are excluded from the base-configuration count; the DSR count must include them as inspected hypotheses. The baseline and one-feature-sort fits in WP03 are also trials.
- **S05:** The Lab panel carries `target_realised_at` and four clocks; Whetstone ignores them. S05 should make the realisation clock mandatory for a non-synthetic panel, and S07 should consume it. A hash is identity, not truth; the clock is an attestation.
- **S04:** The investigation request's falsifier and minimum effect must use the same horizon and threshold as the Whetstone spec. A falsifier declared in days and executed in periods is not comparable.
- **S12:** The 100-experiment rehearsal uses `RETROSPECTIVE` Whetstone specs; no campaign exercises `ENFORCED`. The integrated rehearsal must include an `ENFORCED` path after WP01, or the evidence does not cover the real-data mode.
- **S10:** `battle_bridge.py:230` takes the Whetstone target horizon for the forward state, but the confirmation Temper may rebalance at a different period. WP02 aligns them; S10 should assert the Battle strategy horizon equals the confirmation holding period.
- **S08:** The handoff's `available_at` is `D T23:59`, and Temper requires `available.date() < trade_date`. This is consistent for a next-date trade. If WP01 carries the actual availability, S08 must keep the strict inequality and handle a same-day availability refusal.

---

## Appendix A — Diagnostics performed

All commands ran from `C:\Users\runni\quant` with `python -s`. Scratch scripts are in the system temp folder, not the repository.

1. **Existing tests:** `python -s -m unittest tests.test_whetstone_v1 -v` → 11 tests, OK, 10.791 s.
2. **Probe A (ENFORCED collapse):** a 40-day, 30-entity synthetic CSV with `available_at = dateT00:00:00+00:00`, two folds of ten test days, `target_horizon_days = 1`, HAC lags 5. `engine.evaluate` → `test_rows = [30, 30]`, `ic_periods = 2`, `classification = UNRESOLVED_INSUFFICIENT_PERIODS`. The same panel in `RETROSPECTIVE` → `test_rows = [300, 300]`, `ic_periods = 20`.
3. **Probe B (calendar horizon):** business days from 2021-01-04 to 2021-03-26, `train_end = 2021-02-05`, `test_start = 2021-02-08`, horizon 5. Last kept training row `2021-02-02`; five business days later `2021-02-09`, after the test start. The purge expression is `engine.py:237`.
4. **Probe C (tie spread):** ten rows, one date, targets 1..10, ten constant predictions `0.0`. `_spread` → `mean_top_bottom_quintile = 8.0`, `hit_rate = 1.0`.
5. **Probe D (negative skill):** `_classification` with 40 periods, mean IC 0.05, t 3.0, skill -0.20, `minimum_skill = -1.0` → `INCREMENTAL_SKILL_SUPPORTED`.
6. **Probe E (tuning isolation):** four outer folds, 80 business days, 30 entities, Ridge grid `[0.01, 1.0, 100.0]`. Chosen alphas `[0.01, 1.0, 0.01, 0.01]`; changing only the last fold's outer-test targets by +1000 left every chosen alpha unchanged; `outer_test_used: false`.
7. **Probe F (period floor):** `MINIMUM_IC_PERIODS = 24`; a 12-period result → `UNRESOLVED_INSUFFICIENT_PERIODS` and the text "Fewer than ten test periods"; a 24-period result with the same IC/skill → `INCREMENTAL_SKILL_SUPPORTED`.
8. **Probe G (grid cap):** a 33-value grid is refused (`TUNING_VALUES`; per-key limit 16). A multi-key grid that exceeds 32 is refused by `TUNING_TOO_MANY_CANDIDATES`; the cap is present.

---

## Appendix B — References

**Verified in this audit (accessed 2026-12-10):**

1. Shihao Gu, Bryan Kelly and Dacheng Xiu, "Empirical Asset Pricing via Machine Learning", *Review of Financial Studies* 33(5):2223-2273, May 2020, DOI 10.1093/rfs/hhaa009. https://academic.oup.com/rfs/article/33/5/2223/5758276
2. Doron Avramov, Si Cheng and Lior Metzker, "Machine Learning vs. Economic Restrictions: Evidence from Stock Return Predictability", *Management Science* 69(5):2587-2619, May 2023, DOI 10.1287/mnsc.2022.4449. https://pubsonline.informs.org/doi/10.1287/mnsc.2022.4449
3. Bryan T. Kelly, Semyon Malamud and Kangying Zhou, "The Virtue of Complexity in Return Prediction", *Journal of Finance* 79(1):459-503, February 2024, DOI 10.1111/jofi.13298. https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13298
4. Daniel Buncic, "Simplified: A Closer Look at the Virtue of Complexity in Return Prediction", SSRN 5239006, 30 April 2025. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5239006
5. "Seemingly Virtuous Complexity in Return Prediction", BFI Working Paper 2025-104, 12 August 2025. https://bfi.uchicago.edu/wp-content/uploads/2025/08/BFI_WP_2025-104.pdf
6. Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, "Leakage in Data Mining: Formulation, Detection, and Avoidance", *ACM Transactions on Knowledge Discovery from Data* 6(4), article 15, 2012, DOI 10.1145/2382577.2382579. https://dl.acm.org/doi/10.1145/2382577.2382579

**Cited from the established literature (bibliographic details not re-verified in this audit; `REPORTED`):**

7. Marcos López de Prado, *Advances in Financial Machine Learning*, Wiley, 2018, ch. 7 (purged K-fold, embargo).
8. Christoph Bergmeir and José M. Benítez, "On the use of cross-validation for time series predictor evaluation", *Information Sciences* 191:192-213, 2012.
9. Vitor Cerqueira, Luís Torgo and Igor Mozetič, "Evaluating time series forecasting models: an empirical study on performance estimation methods", *Machine Learning* 109:1997-2028, 2020.
10. Campbell R. Harvey, Yan Liu and Heqing Zhu, "…and the Cross-Section of Expected Returns", *Review of Financial Studies* 29(1):5-68, 2016.
11. Andrew Y. Chen and Tom Zimmermann, "Open Source Cross-Sectional Asset Pricing", *Critical Finance Review* 11(2), 2022.
12. Kewei Hou, Chen Xue and Lu Zhang, "Replicating Anomalies", *Review of Financial Studies* 33(5):2019-2133, 2020.
13. Theis I. Jensen, Bryan Kelly and Lasse H. Pedersen, "Is There a Replication Crisis in Finance?", *Journal of Finance* 78(5), 2023.
14. R. David McLean and Jeffrey Pontiff, "Does Academic Research Destroy Stock Return Predictability?", *Journal of Finance* 71(1):5-32, 2016.
15. Joachim Freyberger, Andreas Neuhierl and Michael Weber, "Dissecting Characteristics Nonparametrically", *Review of Financial Studies* 33(5):2326-2377, 2020.
16. Richard Grinold and Ronald Kahn, *Active Portfolio Management*, 2nd ed., McGraw-Hill, 2000.
17. Charles Spearman, "The Proof and Measurement of Association between Two Things", *American Journal of Psychology* 15(1):72-101, 1904.
18. José A. Nogueira, Konstantinos Sechidis and Gavin Brown, "On the Stability of Feature Selection Algorithms", *Journal of Machine Learning Research* 18(174):1-54, 2018.
19. Andrew Ang and Allan Timmermann, "Regime Changes and Financial Markets", *Annual Review of Financial Economics* 4:313-337, 2012.
20. Scott M. Lundberg and Su-In Lee, "A Unified Approach to Interpreting Model Predictions", NeurIPS 2017.
21. Christoph Molnar, *Interpretable Machine Learning*, 2nd ed., 2022.
22. Cynthia Dwork, Vitaly Feldman, Moritz Hardt, Toniann Pitassi, Omer Reingold and Aaron Roth, "The reusable holdout: Preserving validity in adaptive data analysis", *Science* 349(6248):636-638, 2015.
23. Daniel Russo and James Zou, "Controlling Bias in Adaptive Data Analysis Using Information Theory", AISTATS 2016.
24. Halbert White, "A Reality Check for Data Snooping", *Econometrica* 68(5):1097-1126, 2000.
25. Peter R. Hansen, "A Test for Superior Predictive Ability", *Journal of Business and Economic Statistics* 23(4):365-380, 2005.
26. Jerome H. Friedman, "Greedy Function Approximation: A Gradient Boosting Machine", *Annals of Statistics* 29(5):1189-1232, 2001.
27. Leo Breiman, "Random Forests", *Machine Learning* 45(1):5-32, 2001.
28. Hui Zou and Trevor Hastie, "Regularization and variable selection via the elastic net", *Journal of the Royal Statistical Society B* 67(2):301-320, 2005.
29. Whitney K. Newey and Kenneth D. West, "A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix", *Econometrica* 55(3):703-708, 1987.
30. James H. Stock and Mark W. Watson, "Heteroskedasticity-Robust Standard Errors for Fixed Effects Panel Data Regression", *Econometrica* 76(1):155-174, 2008. (Used only as background for the inference note; S06 owns the calibration.)
31. `docs/whetstone_v001.md`, `docs/evidence_infrastructure_v001.md`, `docs/research_lifecycle_v001.md`, `AGENTS.md` at the audited commit.
32. `reports/final_v1_audit/specialists/S06_findings.json` (sibling measurement, recorded not re-run).
33. `reports/research_review_2026-12-09/03_statistics_machine_learning.md` and `09_disposition_register.md` (prior recommendations D-24–D-26).

**Note on the reference list:** entries 7–30 are standard works whose bibliographic details I did not re-open in this session; they are labelled `REPORTED`. Entries 1–6 were checked against the cited publisher records on 2026-12-10. No numerical result in this report is taken from a source without a label; the probe results are my own synthetic runs.

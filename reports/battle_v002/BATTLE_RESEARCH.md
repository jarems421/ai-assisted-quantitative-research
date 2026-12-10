# Battle V002: research notes and design basis

**2026-12-10. Literature and open-source review for the prospective layer. No live evidence.**

The design question is narrow. A frozen research configuration exists. New data arrives. What can be recorded, scored and reviewed without overstating the result?

## 1. What the sources support

| Topic | Source | What it establishes | What it does not establish |
|---|---|---|---|
| Proper scoring rules | Gneiting and Raftery, *Strictly Proper Scoring Rules, Prediction, and Estimation*, JRSS-B 69(2), 243–268, 2007. [Article](https://academic.oup.com/jrsssb/article-abstract/69/2/243/7109375) | A proper rule rewards the honest predictive distribution; CRPS and Brier are strictly proper. | That a score implies economic value. |
| CRPS definition and the sample form | *Proper scoring rules for estimation and forecast evaluation*, arXiv:2504.01781. [Paper](https://arxiv.org/html/2504.01781) | `CRPS(F, y) = E|X - y| - 1/2 E|X - X'|`, and the integral form over the CDF. | A finite-sample calibration guarantee. |
| Quantile score and CRPS | *Forecasting: Principles and Practice* 3rd ed., §5.9. [Text](https://otexts.com/fpp3/distaccuracy.html); `scoringutils` quantile score. [Reference](https://epiforecasts.io/scoringutils/reference/quantile_score.html) | The pinball loss is the quantile score; averaging quantile scores approximates CRPS. | That any quantile set is equally informative. |
| PIT calibration | `scoringrules` theory. [Text](https://scoringrules.readthedocs.io/en/latest/theory.html) | The probability integral transform of a calibrated forecast is uniform. | That calibration on one period persists. |
| Group-sequential monitoring | Lan and DeMets, *Discrete sequential boundaries for clinical trials*, Biometrika 70(3), 659–663, 1983. [Article](https://academic.oup.com/biomet/article-abstract/70/3/659/247777) | An alpha-spending function controls the family-wise error over repeated looks. | That the same error control holds under dependence or a wrong variance. |
| Boundary families | SAS group-sequential summary. [Documentation](https://documentation.sas.com/doc/en/statug/latest/statug_seqdesign_details71.htm); `rpact` examples. [Vignette](https://www.rpact.org/vignettes/planning/rpact_boundary_examples); `gsDesign` introduction. [Vignette](https://cran.r-project.org/web/packages/gsDesign/vignettes/GentleIntroductionToGSD.html) | Pocock spends early; O'Brien-Fleming is conservative early and near the nominal level at the end. | Exact published constants for every design; this implementation uses the power family and verifies its own error rate. |
| Paper trading practice | QuantConnect LEAN paper brokerage. [Documentation](https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/brokerages/quantconnect-paper-trading); reconciliation and look-ahead. [Documentation](https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/reconciliation) | Paper fills are simulated against real-time data; custom data timestamps and look-ahead can make paper and backtest diverge. | That a paper result is executable. |
| Reporting standards | *QFRS: quantitative finance reporting standards for forecasting, evaluation and trading claims*, 2026. [Article](https://link.springer.com/article/10.1007/s10462-026-11664-w) | Chronological splits, an embargo at least as long as the label horizon, and explicit reporting of the evaluation design. | An accepted standard; it is a recent proposal. |
| Multiple testing | Bailey and López de Prado, *The Deflated Sharpe Ratio*, JPM 40(5), 2014. [Paper](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf); Harvey, Liu and Zhu, *…and the Cross-Section of Expected Returns*, RFS 29(1), 2016. [Article](https://academic.oup.com/rfs/article/29/1/5/1843824) | A reported result is conditional on every configuration inspected. | The right trial count when forecasts are correlated. |

## 2. What the sources do not provide

There is no widely adopted standard for **prospective strategy evidence** in the way that group-sequential designs standardise clinical trials. The literature separates into three parts that do not join:

1. forecast evaluation, which assumes a sequence of predictions and outcomes;
2. sequential clinical trials, which assume a known variance and independent increments;
3. backtest overfitting, which assumes a fixed historical sample.

Battle joins them with explicit assumptions rather than inventing a new authority. The monitoring module names its assumption (independent increments, pre-declared variance) and reports the realised dispersion beside it. A reader can reject the test on those grounds without rejecting the record.

## 3. Open-source systems

| System | What it does well | Why it is not a dependency here |
|---|---|---|
| QuantConnect LEAN [repository and docs](https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/brokerages/quantconnect-paper-trading) | Brokerage and fill models, paper brokerage, live reconciliation. | It is an execution system. It needs a broker, a runtime and a data feed. Research OS stays offline and does not place orders. |
| Microsoft Qlib [repository](https://github.com/microsoft/qlib) | Full ML pipeline, backtesting, portfolio and execution components. | It replaces the stage contracts the repository already owns and adds a large dependency surface. Its backtests are still historical. |
| vectorbt / vectorbt PRO [site](https://vectorbt.pro/) | Split-aware rolling, purged and combinatorial validation; fast grid search. | A research engine for historical simulation. It does not freeze a forward commitment or accept a later observation. |
| `scoringrules`, `scoringutils` [docs](https://scoringrules.readthedocs.io/en/latest/theory.html) | Reference implementations of CRPS, pinball and Brier scores. | Useful as cross-checks; the repository needs a small offline implementation with its own refusal rules. The normal closed form and the sample estimator are verified against these definitions in the tests. |
| skfolio CPCV [docs](https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html) | Combinatorial purged cross-validation. | Deferred with the rest of CPCV. It is not a forward observation. |

The design takes ideas, not code: the paper-brokerage separation of simulated fills from execution, the split/embargo discipline, and the proper-scoring definitions.

## 4. Design decisions and their reasons

| Decision | Reason | Cost |
|---|---|---|
| Freeze the strategy state, not one number | A scalar cannot represent a cross-sectional portfolio; a strategy hash binds the actual configuration. | More fields, more refusals. |
| Declare the forecast family size before the first freeze | A researcher can otherwise freeze many forecasts and report the best. | Less freedom after the first freeze. |
| Record a missing outcome with a reason | Silence is the easiest way to hide a failure. | The ledger grows; missing rows stay visible. |
| Group scores by subject and horizon | Pooling different scales produces a meaningless calibration number. | More rows; no single headline metric. |
| Pre-declare looks and spending | Monitoring after a bad month is optional stopping. | Early looks are conservative; a real effect can take longer to cross. |
| One-sided deterioration test against the frozen expectation | The strategy was already selected; the forward question is whether it still matches its claim. | It cannot detect a new, better regime. |
| Paper account refuses pre-freeze dates | Otherwise it becomes a second backtest. | No warm-up inside the paper account. |
| Frozen weights, no retraining | The engine must not fit a model or silently change the configuration. | A retrain needs a new freeze at the declared boundary. |
| Fixed approval fields and `execution_permitted: false` | A research document must not be able to look like an approval. | A separate approval process is required. |

## 5. What would make the prospective layer scientifically weak

- Freezing the strategy after seeing the first forward prices.
- Declaring the forecast family after the forecasts.
- Changing the monitoring looks or alpha after an alert.
- Reporting the best forecast in a family without the others.
- Dropping missing outcomes from the denominator.
- Retraining without a new frozen state.
- Calling a paper result executable.
- Calling a single forward run a regime finding.

Each of these is refused, counted or labelled in the implementation.

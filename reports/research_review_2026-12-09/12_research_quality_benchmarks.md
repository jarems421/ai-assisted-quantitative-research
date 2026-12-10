# Research quality benchmarks

**2026-12-09. How to measure whether the optimised system actually improves research, without letting the system grade itself.**

## 1. Three levels that must not be confused

| Level | Question | Example metric | What it cannot show |
| --- | --- | --- | --- |
| **Engineering** | Does the software do what it claims? | Tests pass; hashes re-derive; runs resume | Scientific value |
| **Scientific validity** | Is the inference correct under the declared design? | False-discovery rate under simulation; calibration of DSR/PBO; leakage tests | Whether the hypothesis matters |
| **Research effectiveness** | Does the process produce more credible, useful results per unit of effort? | Measurement-ready rate; confirmation pass rate; cost per confirmed result | A profitable strategy |

A synthetic test pass is engineering evidence. A null-calibration simulation is scientific-validity evidence. Neither is research effectiveness.

## 2. Primary endpoints

| Endpoint | Definition | Why it matters | How to measure | Initial target |
| --- | --- | --- | --- | --- |
| **Measurement-ready rate** | Share of cards where a reviewer, in 60–90 minutes, can name the exact source and field, join key, population, window, expected N and cheapest weakening observation | The 17.9 vs 22.5 deficit is concentrated here | Two blinded raters; adjudicate disagreements | ≥ 50% of full cards |
| **Freeze rate** | Share of cards that reach a frozen, executable Crucible spec | Tests whether a proposal becomes research | Count from the campaign ledger | ≥ 25% |
| **Completion rate** | Share of frozen experiments that produce a valid stage result | Tests operational capability | Count completed vs refused/errored | ≥ 80% |
| **Null/negative rate** | Share of completed experiments with no supported association or no incremental skill | A zero-null campaign is a warning sign | Count classifications | Report, do not target |
| **Confirmation pass rate** | Share of selected candidates that pass one pre-declared confirmation run | The honest test of selection | Count `SELECTED_NOT_CONFIRMED` → `CONFIRMED` | Report; no target before data |
| **Trial completeness** | Inspected configurations recorded ÷ configurations actually run | Deflated Sharpe and PBO depend on it | Reconcile ledger with run artefacts | 100% |
| **Reproducibility** | Share of results re-derived byte for byte on a clean clone | The repository's core claim | Re-run `verify` on a sample | 100% |
| **Duplicate rate** | Share of new hypotheses with the same fingerprint as a prior card | Wasted review capacity | Memory query at intake | < 10% |
| **Cost per measurement-ready card** | Provider and compute cost ÷ accepted cards | Efficiency | Run log plus provider usage | Report |
| **Analyst minutes per confirmed result** | All human review time ÷ confirmed results | The real bottleneck | Time log | Report |
| **Memory reuse** | Share of new experiments whose design cites a prior memory record | Tests whether memory is active | Query journal | ≥ 30% by experiment 50 |

## 3. Scout evaluation design

### 3.1 Arms

| Arm | Generation | Memory | Measurement pass |
| --- | --- | --- | --- |
| A (control) | Current one-shot `FORGE` | No | No |
| B | Current `FORGE` | No | Two-stage |
| C | `FORGE-M` | Archive brief | Two-stage |
| D (optional) | `FORGE-M` + retrieval | Archive brief + literature | Two-stage |

Run 20 independent batches per arm with the same model, budget, card cap and prompt version. Randomise batch order. Pre-register the arms and endpoints before seeing outputs.

### 3.2 Raters

- Two independent human raters, blind to arm and to each other's scores.
- Randomised item order; no provenance cues.
- Forced pairwise choice when two cards are compared; otherwise the measurement-ready checklist.
- Report Cohen's κ and raw agreement. A κ below 0.6 means the endpoint is not stable enough to support a claim.
- An LLM judge may triage, but its agreement with the human raters is reported and it is never the primary endpoint.

### 3.3 Primary and secondary endpoints

- Primary: measurement-ready rate.
- Secondary: distinct mechanisms per 20 cards after human clustering; external novelty and closest prior work; analyst minutes per measurement-ready card; repeat rate; cost per accepted card; downstream freeze rate.

### 3.4 What would count as success

A pre-declared improvement in measurement-ready rate with a confidence interval that excludes zero, stable across two batches, without a material fall in distinct mechanisms. A higher novelty score alone is not success.

## 4. Statistical validity benchmarks

### 4.1 Null calibration

Simulate 100 null hypotheses with the same design matrix shape, dependence and missingness as the real panel. Run the full campaign procedure. Measure:

- false discovery rate at the declared level;
- the distribution of deflated Sharpe under the null (should be centred well below 0.95);
- PBO under the null (should sit near 0.5);
- the share of `SUPPORTED_ASSOCIATION` and `INCREMENTAL_SKILL_SUPPORTED` results.

A procedure that reports more than the declared false-discovery rate is not ready.

### 4.2 Leakage tests

- Planted future signal in a training label that crosses the test window. The fold must refuse.
- Planted entity effect. Pooled OLS must be biased; fixed effects must recover the slope.
- Planted regime shift in the test window. Walk-forward must not use it.
- Tuning must not change when outer-test rows are altered.

### 4.3 Overfitting diagnostics

- DSR must reproduce the published numerical example.
- PBO on noise must be near 0.5; on a real synthetic edge, lower.
- Block-count sensitivity: PBO with S = 8, 12, 16 should not swing wildly.
- Trial count must equal the ledger count, including failures and variants.

## 5. Ablation studies

| Ablation | Question | Endpoint | Minimum design |
| --- | --- | --- | --- |
| Current Scout vs two-stage | Does a measurement pass improve feasibility? | Measurement-ready rate | 4 arms × 20 batches |
| `FORGE` vs `FORGE-M` | Does memory reduce repeats without killing novelty? | Repeat rate, distinct mechanisms | Paired batches |
| Single-agent vs 3-ideator/3-critic | Is multi-agent worth 7–8 calls? | Measurement-ready rate per dollar | 20 batches per arm |
| Memory on vs off in the loop | Does memory change the next experiment? | Duplicate rate, confirmation pass rate | 50 experiments each |
| Fixed enumeration vs adaptive ladder | Does adaptation improve outcomes or just search harder? | Confirmed results per trial | Pre-registered, equal budget |
| Jev-assisted vs not | Does navigation change a decision? | Analyst minutes, missed prior work | Small user study |
| Simple vs complex model registry | Do tree models add incremental skill after costs? | Confirmation pass rate | Same features, 100 experiments |
| Base cost vs 2×/3× stress | How fragile is the result? | Classification change | Every Temper run |

The fixed-vs-adaptive ablation must count every configuration inspected. Otherwise the adaptive arm wins by searching more, not by choosing better.

## 6. Provider and model comparison

Do this only after B-30 (identity and cutoff recording) and only with a fixed prompt, seed and budget. Compare:

- measurement-ready rate per dollar;
- duplicate rate;
- refusal and format-failure rate;
- latency;
- published training cutoff and known contamination risk.

Do not compare on prose quality or self-rated novelty. Do not assume the most expensive model is best. The specialist report found official pages for the requested models and prices, but no live call has confirmed the returned identity. Re-price before any run.

## 7. Cost and time accounting

Record per experiment:

- provider tokens and cost;
- compute minutes;
- human review minutes by gate;
- source acquisition cost and bytes;
- storage;
- wall-clock time from card to result.

Report cost per stage and per confirmed result. A method that doubles cost for a small feasibility gain may still be worth it at 100 experiments; a method that doubles cost for a novelty score is not.

## 8. Anti-gaming rules

1. Pre-register the arms, endpoints and stopping rule.
2. Keep every arm's raw output, including failures.
3. Use two independent human raters for quality claims.
4. Never let the generating model score its own output as the primary endpoint.
5. Report confidence intervals and agreement, not only means.
6. Count every configuration inspected in every overfitting statistic.
7. Do not select the reported batch after seeing scores.
8. Do not compare a new arm against a deliberately weak baseline.
9. Preserve null and negative results in the campaign report.
10. Separate engineering, validity and effectiveness claims in every report.

## 9. What not to measure as success

- Number of cards generated.
- Average critic score.
- Backtest Sharpe without costs, trials and confirmation.
- Speed of the pipeline alone.
- Number of documents or components.
- A single synthetic demo passing.

## 10. Key external sources used across the reports

The specialist reports contain full citation tables with links, dates and limitations. The most load-bearing sources are:

- Bailey, D. H., and López de Prado, M. (2014). *The Deflated Sharpe Ratio.* Journal of Portfolio Management 40(5), 94–107. [PDF](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf). The expected maximum uses `sqrt(V[SR_n])`.
- Bailey, Borwein, López de Prado and Zhu (2017). *The Probability of Backtest Overfitting.* Journal of Computational Finance 20(4), 39–69. CSCV over comparable configurations.
- Harvey, Liu and Zhu (2016). *… and the Cross-Section of Expected Returns.* Review of Financial Studies 29(1), 5–68. Multiple-testing hurdle.
- López de Prado (2018). *Advances in Financial Machine Learning.* Purging and embargo.
- Gu, Kelly and Xiu (2020). *Empirical Asset Pricing via Machine Learning.* Review of Financial Studies 33(5), 2223–2273.
- Petersen (2009). *Estimating Standard Errors in Finance Panel Data Sets.* Review of Financial Studies 22(1), 435–480.
- Frazzini, Israel and Moskowitz (2018). *Trading Costs.* Cost realism.
- Novy-Marx and Velikov (2016). *A Taxonomy of Anomalies and Their Trading Costs.* Review of Financial Studies 29(1), 104–147.
- DeMiguel, Garlappi and Uppal (2009). *Optimal Versus Naive Diversification.* Review of Financial Studies 22(5), 1915–1953.
- Si, Hashimoto and Yang (2026). *The Ideation–Execution Gap.* ICLR 2026.
- Gottweis et al. (2026). *Accelerating scientific discovery with Co-Scientist.* Nature 655.
- Li et al. (2025). *R&D-Agent-Quant.* arXiv:2505.15155.
- Li et al. (2018). *Hyperband.* JMLR 18(185).

These support method choices. None shows that the method will work on Research OS data. That must be tested here.

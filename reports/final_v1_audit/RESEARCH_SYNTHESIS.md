# Research synthesis

**Every recommendation in this package rests on one of four things: a theorem, an empirical literature, a synthetic experiment run in this audit, or engineering judgement. This document separates them.**

## 1. Hypothesis generation

### What is established

- A language model's intrinsic self-correction without external feedback can degrade an answer (Huang et al., 2023, "Large Language Models Cannot Self-Correct Reasoning Yet", `EMPIRICAL`). The implication is that a critique must be anchored to an external check or an independent critic, not a second pass by the same model.
- Models show self-preference: they recognise and favour their own output (Panickssery et al., 2024, `EMPIRICAL`). A generator should not be the only critic.
- Multi-agent debate can improve factuality on some tasks, but agreement is not independent evidence; models share training data and errors (`EMPIRICAL`, mixed). A vote is not a truth signal.

### What is promising but not established here

- Agentic discovery systems (RD-Agent, AlphaEvolve, FunSearch, The AI Scientist) report gains on tasks with a cheap, deterministic evaluator (a program that runs, a proof that checks, a benchmark that scores). Their gains mix a stronger base model, more attempts, a larger budget, a selector and, in some cases, contamination. A financial hypothesis has no cheap evaluator at generation time. The transferable lesson is the selector, not the number of agents (`ENGINEERING-JUDGEMENT`).
- Measurement-first generation is the most defensible design for this domain: a mechanism that cannot be measured is not an experiment. The prior review recommended it; the audit found the implementation did not bind the measurement plan to the campaign (`SYNTHETIC`, `VERIFIED-RUN`).

### Conflict

The literature on "more agents" is positive on tasks with verifiers and weak on open-ended ideation. Research OS should not import a multi-agent debate architecture on the strength of coding benchmarks. It should build the cheapest honest measurement probe and use it to select.

**Implication.** Keep the two-stage Scout. Add a deterministic probe and a binding. Do not add more critic calls by default. Test the critic panel as an arm.

## 2. Model capability

No public benchmark measures "writes a measurement-ready financial mechanism". General reasoning, coding and science benchmarks are proxies (`UNVERIFIED-HYPOTHESIS` for this task). The verified facts are identifiers, context, output limits, prices and reasoning settings. The stack is provisional until the evaluation.

**Implication.** A per-role allocation with a cross-family critic is defensible as a prior. It is not a finding. The evaluation decides.

## 3. Statistical inference

### Established

- HAC standard errors are unreliable in small samples; fixed-b asymptotics (Kiefer & Vogelsang, 2005) and the equal-weighted cosine estimator of Lazarus, Lewis, Stock & Watson (2018) improve size in simulations (`EMPIRICAL`/`ESTABLISHED-THEORY` for the asymptotic result).
- The moving-block and stationary bootstrap (Politis & Romano, 1994; Politis, Romano & White, 2009 correction) require a block length that reflects dependence; a short block under-covers (`EMPIRICAL`).
- Clustered covariance needs a small-sample correction and enough clusters (Petersen, 2009; Cameron, Gelbach & Miller, 2011); `n-k` degrees of freedom is not the right reference with few clusters (`ESTABLISHED-THEORY`/`EMPIRICAL`).
- Date-level aggregation (Fama & MacBeth, 1973) changes the inference unit and can remove cross-sectional dependence (`ESTABLISHED-THEORY`).

### Measured in this audit

- The shipped HAC rejects 16.1% at T=24 at the test's lag 8 (20.1% at a longer lag) under iid, 25.8% at φ=0.6, 14.3% at T=60 and 9.6% at T=250. The recorded 0.07 is not reproducible (0.096 ± 0.005). The 24-period floor is the worst point (`SYNTHETIC`).
- EWC with `ν = floor(0.4 T^(2/3))` holds 5–7% for φ≤0.6 at T=24–250 and under MA, t(5), GARCH and a regime shift; it fails at φ≥0.8. At T=60, power for IC 0.05 is 0.25 (`SYNTHETIC`).
- The block bootstrap is worse (15.5% at T=60; 28.8% at φ=0.9) because the p-value is uncentred and unstudentised (`SYNTHETIC`).

### Conflict

A challenger found that the 20.1% at T=24 depends on the lag: at lag 8 it is 16.1%. The defect stands; the exact figure is design-specific. Another found that HAC and EWC can disagree on one dataset (p=0.036 vs 0.081). That is not a reason to keep an uncalibrated method; it is a reason to report the method and the MDE.

**Implication.** EWC default, T≥36, ν≥overlap, persistence <0.8, MDE, cluster G−1, within estimator. Do not claim EWC is exact at short samples. Report power.

## 4. Machine learning

### Established

- Machine-learning methods can improve out-of-sample return prediction, but the gains are small in R² and sensitive to the sample, the features and the economic weighting (Gu, Kelly & Xiu, 2020; Avramov, Cheng & Metzker, 2023) (`EMPIRICAL`).
- The "virtue of complexity" claim (Kelly, Malamud & Zhou, 2024) is contested; a complex model can win in one sample and lose in another (`EMPIRICAL`, contested).
- A flexible model needs a strong baseline and a true out-of-sample test; a train-mean and a linear model are the baselines that matter (`ENGINEERING-JUDGEMENT`/`EMPIRICAL`).

### Measured in this audit

- The point-in-time mode collapsed a two-fold daily panel to one date per fold; the purge used calendar days and ignored `target_realised_at`; a negative `minimum_skill` returned `INCREMENTAL_SKILL_SUPPORTED` (`SYNTHETIC`).

**Implication.** Fix the clock and the purge before adding a model. Keep the registry, but require a baseline comparison. Do not add a deep model to a leaking evaluator.

## 5. Portfolio and costs

### Established

- Delisting returns matter: omitting them biases returns upward (Shumway, 1997; Shumway & Warther, 1999) (`EMPIRICAL`).
- Trading costs are large and heterogeneous; constant costs are a first-order approximation (Novy-Marx & Velikov, 2016; Frazzini, Israel & Moskowitz, 2018; Chen & Velikov, 2023) (`EMPIRICAL`).
- Spread estimators from daily data (Roll, 1984; Corwin & Schultz, 2012; Abdi & Ranaldo, 2017) need OHLC or trade data; a close-only panel cannot support them (`EMPIRICAL`/`ENGINEERING-JUDGEMENT`).

### Measured in this audit

- Temper's arithmetic is correct against an independent reference (4e-13 fixed; ~5e-6/day drift). The defects are what it cannot express: delisting, total return, execution lag, cost units (`SYNTHETIC`).
- A same-close bounce signal gives Sharpe 10.8; a one-day lag gives −2.4. That is a 13-point artefact from an undeclared execution assumption (`SYNTHETIC`).

**Implication.** Declare the lag. Consume the delisting return. Derive the cost stress. Gate on 2× cost. Keep capacity `UNKNOWN` until volume and participation exist. Do not claim execution.

## 6. Selection and multiple testing

### Established

- The deflated Sharpe ratio corrects for the number of trials, the non-normality and the dispersion of the trials (Bailey & López de Prado, 2014) (`ESTABLISHED-THEORY`/`EMPIRICAL`).
- CSCV estimates the probability of backtest overfitting from a matrix of configurations (Bailey, Borwein, López de Prado & Zhu, 2014/2017) (`EMPIRICAL`).
- A t-statistic hurdle near 3 is a reasonable response to the factor zoo (Harvey, Liu & Zhu, 2016; Hou, Xue & Zhang, 2020; Jensen, Kelly & Pedersen, 2023) (`EMPIRICAL`).
- Many published anomalies decay after publication (McLean & Pontiff, 2016) and many do not replicate (Chen & Zimmermann, 2022) (`EMPIRICAL`).
- Effective trial counts can be far below the nominal count when strategies are correlated (López de Prado, 2019, ONC) (`EMPIRICAL`/`ENGINEERING-JUDGEMENT`).

### Measured in this audit

- The DSR and CSCV functions are correct. The applied accounting is not: candidate discovery used an order-dependent N; confirmation used the ledger N and the null approximation; PBO used 6 blocks and 20 splits with a 0.11 split SE (`SYNTHETIC`).
- A challenger found the demo's `CONFIRMED` label survives under the correct N=3/σ=0.6559 (DSR 0.9597), but the record reports N=23 and a different basis. The record is invalid; the label is not necessarily wrong (`SYNTHETIC`).

### Conflict

The specialist said the demo label was invalid; the challenger said the label survives under the correct accounting but the record is wrong. The principal accepts the challenger's narrower claim. The defect is the record and the basis, not necessarily the label.

**Implication.** One accounting, recorded and re-derived. Dynamic PBO with a reported SE. Minimum group size. A programme registry. A confirmatory gate of 0.2. A pilot label of `EXPLORATORY_CONFIRMED`.

## 7. Prospective validation

### Established

- Group-sequential boundaries control error only under a declared joint distribution. A Lan-DeMets boundary assumes independent increments; autocorrelated returns violate it (Jennison & Turnbull, 2000) (`ESTABLISHED-THEORY`).
- Sequential monitoring under dependence needs a long-run variance, a self-normalised statistic or a confidence sequence with a martingale structure (Chu, Stinchcombe & White, 1996; Shao & Zhang, 2010) (`ESTABLISHED-THEORY`/`EMPIRICAL`).

### Measured in this audit

- Under AR(1) φ=0.6, a nominal 5% boundary crosses 24.7–26.4% in a four-look simulation. The recorded 23.2% is design-specific. The test accepts 0.09–0.30 (`SYNTHETIC`).
- The bridge trusts a self-declared hash; a tampered result becomes a state (`VERIFIED-RUN`).

**Implication.** Monitoring is descriptive in V1. Report lag-1, Ljung-Box and sd ratio. Do not call a crossing significant. Calibrate a dependence-aware mode before claiming one.

## 8. Memory and retrieval

### Established

- Retrieval-augmented generation helps when the retrieved text is relevant and cited; it can also amplify an irrelevant or poisoned passage (`EMPIRICAL`, mixed).
- Agent-memory designs (Generative Agents, Reflexion, MemGPT) report useful behaviour in their settings; the evidence that they improve scientific research is weak (`EMPIRICAL`, limited).
- A typed record is easier to audit than an embedding alone; lexical retrieval is a reasonable baseline (`ENGINEERING-JUDGEMENT`).

### Measured in this audit

- The campaign writes a seven-field record with a generic lesson. A `CONFIRMED` campaign is recorded as a failure; a single association is a closed mechanism; no campaign calls Jev or a consumer (`VERIFIED-RUN`/`VERIFIED-CODE`).
- The graph has no live consumer and its operator links are trivial (`RECORDED`/`VERIFIED-CODE`).

**Implication.** Type the record. Fix the semantics. Make the consumption automatic. Measure memory on/off. Do not expand the graph.

## 9. Data and provenance

- A point-in-time panel needs four clocks: observation, availability, ingestion, target realisation (`ENGINEERING-JUDGEMENT`, standard practice).
- Survivorship-free data needs delisted names and delisting returns; a current-index list is biased (`EMPIRICAL`).
- As-of fundamentals need fiscal period, publication date and vintage; a restated older period must not override a newer period (`ENGINEERING-JUDGEMENT`, vendor practice).
- A hash proves identity, not provenance. A caller can relabel bytes and recompute a hash (`VERIFIED-RUN`).

**Implication.** Bind provenance to a custody record and a licence. Make `LIVE` require evidence. Consume the delisting return. Do not claim a vendor's completeness.

## 10. Verification and reproducibility

- A test asserts what it checks. A label assertion is not a behavioural test (`ENGINEERING-JUDGEMENT`).
- Reproduction must distinguish runtime metadata from substance; a bindings-only match that does not resolve the binding is not a match (`VERIFIED-RUN`).
- A clean checkout is the only proof that a pipeline is reproducible (`ENGINEERING-JUDGEMENT`).

**Implication.** Build a schema registry, resolve bindings, fail on unknown schemas, and run a 10-experiment clean checkout. Keep the guard. Do not weaken a test to pass.

## 11. The synthesis in one paragraph

The literature supports a small, measurement-grounded Scout, a calibrated inference with a persistence gate, simple baselines before complex models, cost-aware portfolios with declared execution, a trial count that covers the whole selection, a one-use confirmation, and descriptive prospective monitoring. It does not support a larger multi-agent debate, a graph memory, a deep model on a leaking evaluator, or a significance claim under dependence. The audit's synthetic measurements confirm the direction and quantify the defects. None of it is evidence about markets.

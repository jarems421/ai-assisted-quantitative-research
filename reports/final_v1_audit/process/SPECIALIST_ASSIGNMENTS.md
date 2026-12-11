# Final independent audit: specialist assignments

**2026-12-10. Commit `a9422d0`. Each specialist reads `00_AUDIT_BRIEF.md` and its own section below, nothing else of this file.**

Outputs for specialist `<ID>`: `reports/final_v1_audit/specialists/<ID>_<slug>.md` and `<ID>_findings.json` (formats in brief §6–§7). Scratch: `C:\Users\runni\AppData\Local\Temp\claude\c--Users-runni-quant\56f52e0b-e366-4dfb-a533-398f689b47ea\scratchpad\<ID>\`. Web search/fetch tools may be deferred; load them with ToolSearch. Finish with the ≤350-word message (brief §11).

---

## S01A — Scout and Forge: generation architecture (slug `scout_generation_architecture`)

Highest-priority workstream: hypothesis quality bounds the value of the whole engine. Siblings: S01B (models by role, evaluation), S02 (provider facts and transport), S11 (memory internals).

**Scope.** `intelligence_v1/operational.py` (objective, run, critics, refinement, duplicate control, handoff); `lab_v1/scout.py` (lanes `DIRECT_LLM`, `FORGE_CONTROL`, `FORGE_MEASURE`, `FORGE_M`, `FORGE_M_CRITIQUE`, prompts); lane parts of `intelligence_v1/comparison.py`, `lifecycle.py`; the `SCOUT_TO_LAB_HANDOFF_V001` contract. Historical context only (skim): `opportunity_scout/` prompts, schema, `critic_v1/`, `exploratory_v001/`, `prompt_research/`. Docs: `docs/intelligence_layer_v001.md`, `docs/intelligence_loop_v001.md`, `docs/open_source_landscape_v001.md`. Prior: `research_review_2026-12-09/01_scout_hypothesis_generation.md` (fully), `12_research_quality_benchmarks.md`; `implementation_v001/INTELLIGENCE_LOOP_COMPLETION.md`.

**Answer with evidence.**
- A. First-principles critique; do not assume generator→critic→refinement is optimal. Run `python -s -m src.research.intelligence_v1 loop-demo --out <scratch>/loopdemo`, inspect the real prompts, cards, critiques and handoff, measure prompt sizes. For each step state marginal benefit and cost. Does the design encourage generic hypotheses, repetition of the known factor zoo (is anything checked against e.g. Chen–Zimmermann or Hou–Xue–Zhang lists?), superficial novelty, unmeasurable mechanisms, familiar-dataset reliance, overcomplicated explanations, consensus without evidence, premature rejection, over-refinement of weak ideas, tokens without improvement?
- B. Scout side of the provider issue: does one provider object serve generation, criticism and refinement, and what happens against a single-role authorised provider? Specify per-role routing and avoidance of self-critique where self-preference bias is documented.
- C. Alternative strategies compared on evidence (direct, parallel-independent, mechanism-/evidence-/measurement-first, literature-grounded, RAG, memory-informed, generator–critic, adversarial refinement, multi-model debate, propose-and-select, quality-diversity search, analogy/cross-domain transfer, structured decomposition, information-value selection). Verify and assess RD-Agent(Q), AlphaEvolve, FunSearch, AI Scientist (v1/v2), Si et al. 2024 and the 2025 ideation–execution gap follow-up, Huang et al. 2023 on self-correction, debate vs self-consistency at equal compute, self-preference bias (Panickssery et al. 2024), LLM factor mining (Alpha-GPT, AlphaAgent). For each gain ask: reasoning, more calls, budget, iterations, evidence, selection, contamination, leakage, unfair comparison or publication bias?
- D. Diversity without rewarding meaningless novelty: distinguish a new mechanism from a new measurement, a new model on the same predictor, rewording or parameter change. Test the current fingerprint/duplicate logic with crafted cases in scratch. Evaluate embeddings and a typed mechanism schema (actor, friction, information channel, transmission chain, sign, horizon, predictor, outcome, population); coverage as a soft prior, never a filter.
- E. Measurement and falsification awareness by stage (predictors, fields, historical availability, joins, target, population, N, publication delay, plausible effect, competing explanations, cheapest weakening observation, analyst effort, acquisition cost). Say exactly when each constraint becomes mandatory and what a card needs for the Lab (align with the real `LAB_CAMPAIGN_V002` experiment fields; flag fields Scout cannot honestly supply).
- F. An implementable specification (§6): architecture, stages, prompt requirements (inputs, outputs, forbidden content, injection-resistant framing of retrieved text and memory), versioned contracts, critic roles and limits, refinement and stopping rules, diversity mechanism, memory consumption, budgets per batch and per accepted card, arms for S01B, file-by-file changes, acceptance criteria. Simplify or replace parts of Scout if the evidence supports it; keep useful controls.
- G. Readiness R-10.

## S01B — Scout and Forge: model stack and intelligence evaluation (slug `model_stack_evaluation`)

Sibling of S01A. S02 is authoritative for API facts and prices; record prices only as needed and cite S02.

**Scope.** `intelligence_v1/comparison.py`, `evaluation.py`, registry contents of `providers.py`, lanes in `lab_v1/scout.py` as arms; skim `opportunity_scout/` evaluation history (`comparison.py`, `evaluation.py`, `v003.py`, `post_generation/`). Prior: `01_scout_hypothesis_generation.md` (model and evaluation parts), `12_research_quality_benchmarks.md` (fully), `READINESS.md` R-10/R-17.

**Answer with evidence.**
- A. Frontier models for quantitative research generation: GPT-6.2, Claude Opus 5.5, Gemini 4 Argon, plus others with a real advantage (Claude Fable 5.1, Sonnet 5.5; other OpenAI/Google variants; open-weight models for cheap independent diversity). From official docs and credible independent evaluations (dated): developer vs consumer availability; evidence relevant to economics, mathematics, ideation, long-context synthesis, critique; knowledge cutoff and its effect on novelty judgment and anomaly leakage; structured-output reliability; known weaknesses (sycophancy, self-preference, calibration). Largest is not assumed best. No fabricated scores.
- B. Stack by role (mechanism discovery, economic reasoning, mathematical reasoning, evidence interpretation, measurement design, scientific criticism, adversarial criticism, refinement, prioritisation, Jev interpretation, summarisation): provisional model or deterministic replacement, reasoning setting, assignment style (fixed, difficulty-routed, parallel-independent, cross-model critic, reserved). Marginal benefit of extra calls. An economical default and a higher-compute configuration with cost per batch and per usable hypothesis. Provisional until C runs.
- C. Evaluation programme: arms (direct GPT-6.2 if developer-accessible, direct Opus 5.5, direct Gemini 4 Argon, FORGE_CONTROL, measurement-first, FORGE_M, multi-model generation+criticism, research-grounded, S01A alternatives; drop redundant ones with reasons); measures (plausibility, originality, diversity, measurement feasibility, source availability, falsifiability, sample adequacy, investigation completion, duplicates, critique quality, refinement gain, cost per usable hypothesis, time per executable investigation, later usefulness); equal-compute controls; blinding by format normalisation and sealed key; raters, training, anchors; primary endpoint; reliability statistic; power calculation and minimum detectable difference; multiplicity; analysis model; preregistration; LLM judges as triage only (with evidence on their biases); rater-hours and spend; what result changes the stack. No winner without live evaluation.
- D. Audit `comparison.py`/`evaluation.py`: kappa, paired bootstrap pairing and clustering, ties, missing ratings, multiple arms, blinding leaks, and whether human ratings can actually be exported, imported, validated and reported end to end. Test with synthetic ratings in scratch only.
- E. Objective B protocol: is Research OS a better researcher than simpler alternatives (direct prompting, Scout variants, criticism/refinement, model stacks, memory on/off, Jev-assisted vs deterministic interpretation, adaptive vs fixed)? Measures incl. learning curves, throughput, analyst effort, money, tokens. Run inside the 10- and 100-experiment programmes without contaminating the financial research; say which comparisons stop at the card stage.
- F. Readiness R-17; opinion on R-10's evaluation dimension.

## S02 — Model infrastructure and providers (slug `provider_infrastructure`)

Authoritative for provider facts. S13 attacks the provider path; S11 owns what Jev concludes.

**Scope.** `intelligence_v1/providers.py`, `provider_transport.py`, provider use in `operational.py`, `jev.py`, `consumers.py`, `__main__.py`; adapters in `opportunity_scout/automation_v001/` (Codex CLI, Gemini API, Antigravity), `exploratory_v001/` (Claude Code CLI), `claude_subscription.py`, `v004_transport.py`, `post_generation/`, `jev_navigation_v1/`; `docs/jev_navigation_provider_v001.md`, `docs/research_lifecycle_v001.md` §7, `docs/opportunity_scout/automation_v001.md`; provider tests.

**Tasks.**
- A. Confirm or refute with citations: (1) registry has GPT-6.1 Sol, not GPT-6.2; (2) Opus 5.5 and Gemini 4 Argon registered; (3) registration is not live compatibility (what would be?); (4) the authorised wrapper needs a caller-supplied transport; (5) tests use in-process fixtures only; (6) Scout passes one provider through generation, criticism and refinement; (7) the authorised provider checks a single role — show what happens today; (8) Jev prepares/imports advice but has no complete live dispatch.
- B. Official facts with access dates: developer identifiers and availability (GPT-6.2, GPT-6.1 Sol, Claude Opus 5.5 / Fable 5.1 / Sonnet 5.5 / Haiku 5.5, Gemini 4 Argon and siblings); endpoints (OpenAI Responses, Anthropic Messages, Gemini API/Vertex); CLIs (`claude -p` JSON, `codex exec --json`, Gemini CLI); reasoning parameters; structured outputs and limits; context/output limits; thinking-token billing; caching; batch discounts; rate limits; list prices; data retention and zero-retention; terms for automated use, especially whether consumer subscriptions may drive automated CLI calls. Unverifiable → `UNVERIFIED` plus how to verify.
- C. A production-capable architecture: closed set of vendor transports constructed by the provider layer from the authorisation record (or justified reuse of existing adapters, no duplicates); registry with verification dates; explicit per-role routing to authorised (adapter, model, role, reasoning) tuples; reasoning settings; schema-validated structured output with a bounded or no repair policy; pre-dispatch context/token checks; thinking-token accounting; timeouts; bounded idempotent retries; rate-limit handling; money ceilings with worst-case reservation; race-free concurrent accounting; failure classes; Windows credential handling (never in files, logs, audit or replay); request-hash-bound replay; audit records. Prove by design and a named test that dispatched model and role cannot silently differ from authorised ones, including server-side aliasing (check returned model identity). Is a caller-supplied transport a trust-boundary weakness? Specify the fix.
- D. Jev pathway plumbing: verified result → advisory request → authorised interpretation model via the shared layer (no separate proprietary key; check what the legacy path needed) → bounded structured response → evidence-reference validation → classifications untouched → advice → feedback.
- E. Owner activation specification: credentials, identifiers, config fields, reasoning settings, budgets, Windows setup, exact smoke tests (prompts, cost ceilings, what each verifies: identity, schema, token accounting, refusals, replay) and the verification procedure. After implementation only credentials, configuration and a budget approval may remain.
- Diagnostics: existing provider tests; scratch fakes probing role checks, budget races (threads), replay mismatch, audit contents. Never a real endpoint or CLI.

## S03 — Quarry and source acquisition (slug `quarry_source_acquisition`)

S04 owns Discovery/M/Anvil; S05 owns datasets and data-access routes; S13 owns adversarial security.

**Scope.** `quarry_v1/` (boundary with `dataset_custody.py`), `source_v1/`, `source_custody_v1/`, `source_search_v1/`, Quarry steps of `operator/`, source catalogue and access states in `intelligence_v1/operational.py`, tests. Docs: `docs/quarry_v001.md`, `source_retrieval_v001.md`, `source_custody_v001.md`, `source_search_offline_v001.md`, `source_discovery_shared_interface_v001.md`, Quarry parts of `research_operator_v001.md`. Prior: `05_evidence_acquisition.md` (fully). The historical source stops in `AGENTS.md` are evidence of acquisition friction.

**Answer.**
- A. Map acquisition end to end as implemented: candidate → accessibility → bounded retrieval → custody → extraction/inspection → verified evidence → eligible for science. Per transition: record, human act, automation, refusal. List every disconnected pathway (unconsumed records, unreachable states, caller-declared source feasibility in Scout).
- B. Source discovery, including unknown sources: what exists and what should. Assess OpenAlex, Semantic Scholar, Crossref, arXiv, SSRN/RePEc; SEC EDGAR APIs and fair-access limits, XBRL company facts/frames, FRED/ALFRED vintages; extraction tools (GROBID, Docling, pdfplumber, LLM extraction with quote-level provenance). Which belong in V1?
- C. A state machine separating candidate, accessible, retrieved, verified and scientifically eligible evidence, with records, human acts and refusals. Can a caller self-declare `ACCESSIBLE`, `PRIMARY_ORIGINAL` or licence fields? Test with crafted inputs.
- D. Budgets, stops, reuse and feedback: enforcement; how stopped routes deprioritise dependent ideas in Scout and enter memory; reuse across campaigns; whether `source_search_v1` was retired (D-15) and duplicated validators remain.
- E. Work packages. Never recommend bypassing access restrictions, retrying stops or reopening stopped sources.

## S04 — Discovery Lab, Measurement Gate M and Anvil (slug `discovery_measurement_anvil`)

S01A owns Scout output; S03 sources; S05 datasets; S12 the conductor and handoff consumer. Never draft a human record; design the workflow that collects it.

**Scope.** `discovery/`, `study_readiness_v1/` incl. `tiers.py`, `lab_v1/investigation.py`, `evidence_plan.py`, `handoff.py`, tier/route checks in `lab_v1/campaign.py` (`_validate`, `HANDOFF_REVIEW_ROUTE_NOT_LAB`), Anvil parts of `operator/`, related tests. Docs: `docs/strategy/measurement_gate_m.md`, `level_a_integrity_hardening_v001.md`, `docs/evidence_integrity_v001.md`, `operational_completion_v001.md`, `research_lifecycle_v001.md`, `docs/pilot_10_experiment_v001.md`. Prior: `05_evidence_acquisition.md` (Discovery/M/Anvil), D-09–D-11, D-16, `reports/completion_evidence_operations_v001.md`.

**Answer.**
- A. Claim identity (does the claim hash travel into stage specs and results, D-11?), predictor/outcome definitions, falsification criteria, feasibility, populations, joins, clocks, evidence requirements, M, tiers, investigation specs, handoffs. Relationship between `SCOUT_TO_LAB_HANDOFF_V001` and `INVESTIGATION_HANDOFF_V001`: can an experiment reach a campaign through one and skip the other's requirements?
- B. Burdens without scientific protection vs missing requirements (pre-results falsification criterion, declared minimum detectable effect, population and survivorship treatment).
- C. Complete operating procedure per tier from claim to executed study. What consumes a DOCUMENTARY M review? What executes a CONFIRMATORY study after a signed Level A packet — a path or a dead end? Specify the full obtain → validate → consume workflow (honest that a typed name is attestation; what an external trust anchor could add).
- D. Tier integrity: chosen vs derived; relabelling to a cheaper tier; forged or reused review records; `NOT_COMPUTED` qualifying. Note: `docs/pilot_10_experiment_v001.md` says tiers `HIGH`/`STANDARD` are "declared before results", while the evidence-operations design says a tier is "derived, never chosen" with vocabulary `EXPLORATORY_PANEL`/`DOCUMENTARY`/`CONFIRMATORY` — resolve which the code enforces. Test with crafted inputs.
- E. Work packages, including whether the tiered M screen was implemented faithfully and is right.
- F. Readiness R-16 (currently PASS; challenge it).

## S05 — Point-in-time data and external data access (slug `pit_data_access`)

S03 owns document sources and custody; S04 claims and tiers; S06–S09 statistics on the panel.

**Scope.** `lab_v1/pit.py`, `quality.py`, `eligibility.py`, `dataset.py`, `evidence_demo.py`, `quarry_v1/dataset_custody.py`, dataset checks in `lab_v1/campaign.py`, tests. Docs: `docs/evidence_infrastructure_v001.md`, `evidence_integrity_v001.md`, `data_access_v001.md`, `data_access_v002.md`, `pilot_10_experiment_v001.md`. Prior: `05_evidence_acquisition.md` (data plane), `13_initial_campaign_readiness.md`.

**Part 1 (audit).** Observation, availability, ingestion and target-realisation clocks; restatements and vintages; survivorship; delisting returns; corporate actions; identifier history; universe membership; as-of joins; missingness; conflicts; coverage; source identity; licence metadata; reproducibility. Build small synthetic CSVs, run `pit-build`/`pit-verify`/`pit-eligibility` (outputs in scratch), recompute expected panels independently. Can caller declarations misrepresent quality, provenance or timing (restated fundamentals declared available at observation time, typed licence fields, fixture relabelled live, caller-supplied `INGESTED_AT`, recomputing manifest and spec hashes after a relabel)? Hash is identity, not truth: specify how unsuitable datasets are kept from qualifying and which checks can only be attestations. Assess all fifteen quality gates and their limits; delisting treatment vs Shumway (1997), Shumway & Warther (1999) and CRSP conventions; corporate actions; PIT fundamentals conventions; PERMNO/PERMCO/CCM identity history. Separate internal deficiencies from missing vendor data.

**Part 2 (owner data access).** The owner is a second-year Mathematics undergraduate at Loughborough University (UK). With dated official sources: what Loughborough's library lists (WRDS, CRSP, Compustat, LSEG Workspace/Datastream, Bloomberg, FAME, Orbis) and undergraduate eligibility (institutional subscription ≠ personal access); WRDS account classes and sponsorship; CRSP/Compustat academic licensing; public sources (EDGAR/XBRL, FRED/ALFRED, Ken French library, Open Source Asset Pricing); affordable PIT, survivorship-free, delisting-inclusive providers (e.g. Norgate, Sharadar/Nasdaq Data Link, EODHD, Tiingo, Polygon/Massive, Databento, FMP) — what each includes and their storage/derived-data licence terms; verified prices or `UNVERIFIED`. Specify required fields, coverage for 10- and 100-experiment programmes with a disjoint confirmation period, licensing, storage, retention, acquisition steps, permissions and exact owner decisions; separate pre-activation engineering from the external act.

Readiness R-01, R-02 (currently PASS; challenge), R-03.

## S06 — Crucible and statistical inference (slug `crucible_inference`)

S07 owns Whetstone ML and purge; S09 DSR/PBO; S10 Battle monitoring.

**Scope.** `crucible_v1/`, `whetstone_v1/inference.py`, inference parts of `lab_v1/accounting.py` and wherever `UNRESOLVED_INSUFFICIENT_PERIODS` is set, `tests/test_inference_calibration_v1.py`, Crucible tests. Docs: `docs/crucible_v001.md`, inference parts of `docs/whetstone_v001.md`. Prior: `03_statistics_machine_learning.md` (Crucible/inference), `SCIENTIFIC_COMPLETION_V001.md`.

**Answer.**
- A. Verify each estimator (OLS, LOGIT, DIFF_IN_MEANS, panel/clustered variants, HAC): df and small-sample corrections, SE type, t vs normal, logit separation, missingness, sidedness, effect sizes, Holm/BH, "association only" wording. Recompute examples against statsmodels/scipy in scratch.
- B. Dependence: temporal, cross-sectional, heteroskedastic, clustered (Petersen 2009; Thompson 2011; Cameron–Gelbach–Miller 2011), date-level aggregation (Fama–MacBeth-style IC series). Is the unit of inference right with overlapping targets?
- C. Reproduce the reported HAC rank-IC size (≈0.14 at 60 dependent periods, ≈0.07 at 250) against the actual functions with Monte Carlo SEs. Test corrections: fixed-b (Kiefer–Vogelsang), Lazarus–Lewis–Stock–Watson (2018) EWC/NW with fixed-b critical values and bandwidth rules, Andrews/Newey–West bandwidths, moving-block and stationary bootstrap (Politis–Romano; Politis–White as corrected by Patton–Politis–White 2009), effective-sample-size limits. Processes: AR(1) φ ∈ {0, 0.3, 0.6, 0.9}, MA(h−1) from overlapping targets, t(3–5) tails, GARCH, a regime shift; T ∈ {24, 36, 60, 120, 250}. State the tolerance before running (e.g. size ≤ 0.075 at nominal 0.05); report size, power and minimum T per method. No threshold tuning.
- D. Plausible IC/coefficient magnitudes in equity cross-sections (cited); power at realistic T; a minimum-detectable-effect report before each run.
- E. Which robustness checks belong in Crucible; how outputs must word associations.
- F. Work packages: estimator, critical values, bandwidth/block rules, minimum-T rules from your calibration, classification vocabulary, and a calibration regression suite (processes, sizes, seeds, tolerances, runtime budget).
- G. Readiness R-09 (currently PASS; challenge it).

## S07 — Whetstone and machine learning (slug `whetstone_ml`)

S06 owns IC inference; S08 Temper; S09 selection and confirmation.

**Scope.** `whetstone_v1/` (engine, tuning, evaluation, registry, contracts), Whetstone→Temper handoff and confirmation-fold construction in `lab_v1/driver.py`, related tests. Docs: `docs/whetstone_v001.md`, `docs/loop_v001.md` (handoff). Prior: `03_statistics_machine_learning.md` (Whetstone), `SCIENTIFIC_COMPLETION_V001.md`, D-24–D-26.

**Answer.**
- A. Leakage with adversarial synthetic panels: can any inner/outer training target reach the test start; can a test row reach a scaler, model or hyperparameter; can confirmation folds see selection information; is horizon-h overlap purged at both boundaries (`embargo + horizon + 1`, calendar vs trading-day off-by-one); are cross-sectional transforms per date; is per-period rank IC right (ties, missing, minimum cross-section)?
- B. Is the registry (OLS, Ridge, Elastic Net, RF, Extra Trees, GBM) right for the feature scale? Compare with train-mean, linear, regularised, one-feature sort and factor-composite baselines, citing Gu–Kelly–Xiu 2020, Avramov–Cheng–Metzker 2023, the "virtue of complexity" debate (Kelly–Malamud–Zhou 2024 and critiques). Which baseline must be beaten and how is "beat" tested?
- C. Tuning confined to outer training windows; every configuration in the ledger; no silent grid growth. Can adaptive model discovery be added without contaminating confirmation, and with what guardrails?
- D. Handoff: OOS predictions only, `available_at`, next-date alignment, horizon vs holding period, fold gaps, no in-sample prediction reaching a portfolio.
- E. What to measure for stability, regime sensitivity, interpretability; cost at 100 experiments.
- F. Work packages; each leakage probe becomes a named regression test.
- G. Readiness R-08 (currently PASS; challenge it).

## S08 — Temper and portfolio research (slug `temper_portfolio`)

S09 owns DSR/PBO/selection; S07 the signal handoff; S05 delisting/corporate-action data construction.

**Scope.** `temper_v1/engine.py` (not the DSR maths, but what feeds it: return frequency, Sharpe units), Temper contracts/runner, Temper parts of `lab_v1/driver.py` and `campaign.py` (cost stress, benchmark), tests. Docs: `docs/temper_v001.md`. Prior: `04_portfolio_orchestration.md` (Temper), `SCIENTIFIC_COMPLETION_V001.md`, D-27, D-41.

**Answer.**
- A. Write an independent numpy reference backtester from definitions and compare on synthetic panels: DRIFT weights, turnover vs held weights, one-way costs, daily borrow, leg normalisation and gross/net exposure, cash, inverse-vol and risk-parity from prior returns only, refusal on a missing next price, equal-weight benchmark, Sharpe units and annualisation, drawdown. Write the formulas.
- B. Execution timing: is a close-t signal traded at close t? Specify a declared, tested implementation lag.
- C. Costs, liquidity, capacity, borrow: challenge constant costs; assess Roll (1984), Corwin–Schultz (2012), Abdi–Ranaldo (2017), Amihud, ADV caps, Novy-Marx–Velikov (2016), Frazzini–Israel–Moskowitz (2018), Chen–Velikov (2023) for this data scale; unknowns stay `UNKNOWN`; invent nothing.
- D. Benchmarks and attribution: is the equal-weight universe benchmark adequate; factor regression (FF5 + momentum from the public Ken French library, HAC errors) as descriptive check.
- E. Delisting and corporate actions inside held positions; missing delisting returns.
- F. Work packages; the reference comparison becomes a regression test.

## S09 — Selection, DSR, PBO, confirmation; Objective A programme (slug `selection_confirmation`)

S06 per-test inference; S08 return series; S12 conductor and adaptive ordering (you judge their accounting); S10 forward validation.

**Scope.** `temper_v1/pbo.py`, DSR/PSR in `temper_v1/engine.py`, `lab_v1/campaign.py` (`_build_pbo`, `_pbo_screen`, accounting, eligibility, confirmation selection), `driver.py` (confirmation, final rerun), `accounting.py`, `ledger.py`, `policy.py` (selection effects only), `tools/campaign_diagnostics.py`, related tests. Docs: `docs/pbo_v001.md`, `temper_v001.md`, `pilot_10_experiment_v001.md`. Prior: `04_portfolio_orchestration.md` (selection), `13_initial_campaign_readiness.md`, `SCIENTIFIC_COMPLETION_V001.md` (fully), D-28, D-29, D-42.

**Answer.**
- A. Is "distinct base Temper configuration" the true selection unit, with tuning and cost stress outside it? Consider failed configurations; hypotheses stopped by Crucible/Whetstone gates (gating is selection); nested tuning; cost sensitivity; correlated strategies and effective trial counts (e.g. López de Prado 2019 ONC); dispersion estimation from few strategies; unit consistency; skew/kurtosis in PSR; family boundaries; ADAPTIVE_UCB1 and adaptive children; repeated campaigns on one dataset; confirmation-panel reuse after failure.
- B. Verify DSR against Bailey & López de Prado (2014); reproduce SR0 0.1132 / DSR 0.9004 independently; can `NULL_ESTIMATOR_APPROXIMATION` make a candidate eligible?
- C. Grouped CSCV PBO: comparability, declared families, common dates, policies, failed members, block construction, degenerate and small groups, candidate eligibility, coarse vs restrictive grouping, retrospective manipulation (late family declaration, split/merge across campaigns, excluding a failed member). Independent PBO recomputation on small matrices.
- D. Confirmation: separation, boundaries, frozen procedure, training-only retuning, first-eligible rule, one-time use, failed confirmation, adaptive reuse (new campaign on the same or overlapping confirmation panel). Attempt each manipulation with small crafted campaigns (≤10 experiments) and record refusals.
- E. Objective A programme for the 10-experiment pilot and 100-experiment campaign: families, budgets, trial mapping, confirmation design (length, disjointness, embargo), power arithmetic (t ≈ SR·√years), expected false discoveries under realistic base rates (Harvey–Liu–Zhu 2016; Hou–Xue–Zhang 2020; Jensen–Kelly–Pedersen 2023; McLean–Pontiff 2016; Chen–Zimmermann 2022), campaign-level error control, what counts as credible, what a good null campaign looks like, what to preregister.
- F. Work packages with independent regression tests.
- G. Readiness R-04, R-05, R-06, R-07 (all currently PASS; challenge them).

## S10 — Battle and prospective validation (slug `battle_prospective`)

S09 owns confirmation; S08 accounting conventions; S11 feedback content. Battle never confers execution authority.

**Scope.** `battle_v1/`, `lab_v1/battle_bridge.py`, `battle_lifecycle.py`, Battle tests. Docs: `docs/battle_v001.md`, `battle_v002.md`, `battle_lab_integration_v001.md`, `battle_execution_boundary_v001.md`. Prior: `04_portfolio_orchestration.md` (Battle), `reports/battle_v002/COMPLETION_V001.md` (fully), D-33.

**Answer.**
- A. Reproduce the reported 23.2% crossing of a nominal 5% boundary under AR(1) φ = 0.6 against the real monitoring code (with MC SE). Is the alert-only reading enforced in outputs, names, docs, memory and the Jev packet? Assess dependence-aware alternatives: group-sequential alpha spending with a long-run variance; monitoring on non-overlapping horizon returns; self-normalised CUSUM (Shao–Zhang 2010); Chu–Stinchcombe–White (1996); confidence sequences/e-processes and their martingale requirements. Calibrate the credible ones with a tolerance stated first; otherwise specify bounded descriptive monitoring.
- B. Verify quantile CRPS (the pinball-to-CRPS factor; tails outside the grid), pinball, Brier, calibration; forecast-group identity; state bindings; pending and missing forecasts (no flattering exclusion); repeats; cross-strategy contamination; paper accounting vs a scratch reference.
- C. Integrity attacks offline: backdate a forecast, substitute a state, overwrite a result, re-freeze after an outcome, let a Battle fault rewrite a confirmation. Record refused / detected later / undetectable without an external anchor.
- D. Strategy revisions; feeding deterioration to memory without permanent disproof; export contents (grant nothing).
- E. Work packages and calibration experiments.
- F. Readiness R-18 (currently PASS; challenge it).

## S11 — Jev, Armoury and Graph (slug `jev_armoury_graph`)

S02 owns Jev's provider plumbing; S01A how Scout consumes memory; S12 the conductor.

**Scope.** `intelligence_v1/jev.py`, `consumers.py`, `knowledge.py`, `taxonomy.py`, `lab_v1/memory.py`, the `_prior` path in `lab_v1/campaign.py`, `armoury_v1/`, `graph/` (assess value; do not read all of it), `jev_navigation_v1/`, `jev_navigation_integration_v1/`, tests. Docs: `docs/intelligence_layer_v001.md`, `intelligence_loop_v001.md`, `armoury_v001.md`, `jev_navigation_v001.md`, skim `docs/strategy/graph_v1_design.md` and `graph_pilot_r3_results.md`. Prior: `02_jev_armoury_memory.md` (fully), D-17–D-21.

**Answer.**
- A. Trace consumers: run `python -s -m src.research.intelligence_v1 loop-demo --out <scratch>/loopdemo` plus `diagnose`/`brief`. Do findings enter later generation automatically or through hand-built records? Does any Jev output (campaign_report, scout_feedback, owner_queue, Armoury proposal) change a later decision?
- B. Knowledge categories with distinct follow-ups: rejected mechanism, inadequate measurement, missing evidence, insufficient sample, predictive failure, cost-sensitive, operational failure, prospective deterioration. Failures never become permanent disproof; positives never become established knowledge automatically; reconsideration conditions; conflict handling.
- C. Retrieval: is lexical/tag/recency ranking adequate? Compare BM25, embeddings, hybrid, typed records, case-based reasoning, agent-memory work (Generative Agents, Reflexion, MemGPT, 2025–2026 evaluations); recommend only what can be evaluated. Graph value vs simple indexed memory (R3 found graph-operator links trivial): disposition per sub-capability (catalogue, projection, operators, pilot tooling).
- D. Loop integrity: forged brief, mismatched taxonomy, an investigation seeing its own outcome, confirmation outcomes leaking into exploratory generation. Test with crafted inputs.
- E. Jev's role: deterministic diagnosis vs advisory additions (competing explanations, refinements, follow-up sketches), response contract, evidence-reference validation, routes to Scout and owner, classifications untouchable.
- F. Work packages for a complete feedback architecture and an experiment showing whether memory improves research (aligned with S01B's memory arm).
- G. Readiness R-11.

## S12 — Search, Lab and adaptive orchestration (slug `orchestration`)

S09 judges accounting correctness; S11 memory; S01A Scout; S15 product shape.

**Scope.** `lab_v1/campaign.py` (flow, validation, plan hash, check/run/status/report), `driver.py`, `policy.py`, `consumer.py`, `ledger.py`, lifecycle parts of `ops.py`, `__main__.py`, `intelligence_v1/adaptation.py`, `lifecycle.py`; legacy `search_v1/`, `pipeline_v1/`, `loop_v1/`, `operator/`, `campaign_v1/`, `campaign_connected_v1/`, `campaign_evidence_v1/`; tests `test_research_lifecycle_v1.py`, `test_operational_integration_v1.py`. Docs: `docs/research_lifecycle_v001.md`, `lab_v1.md`, `operational_integration_v001.md`, `campaign_continuity_v001.md`. Prior: `04_portfolio_orchestration.md` (orchestration), `08_integration_review.md`, `INTEGRATION_ACCEPTANCE_2026-12-10.md`, `LOOP_REGRESSION_AUDIT.md`, D-30–D-32, D-36, D-37, D-43.

**Answer.**
- A. Trace proposal → feasibility → preparation → execution → interpretation → knowledge → refinement → child construction → authorised child execution → selection accounting → confirmation. Run the integrated test and a small demo. Per arrow: automatic, documented command, or hand-built artifact (name it). What do the demonstrations actually establish?
- B. Today: reordering declared experiments, choosing among declared alternatives, proposing new configurations, or executing justified adaptive investigations? Can an `adaptation.py` child run inside a campaign with its trials in the same selection family?
- C. Scheduling options (enumeration, priority queues, information value, successive halving/Hyperband, bandits and UCB1 assumptions, Bayesian optimisation): is more justified at 10 and 100 experiments? Check ADAPTIVE_UCB1 correctness and its interaction with "first eligible in declared order" and the selection family.
- D. Legacy bypass: can `search_v1`, `pipeline_v1`, `loop_v1`, `operator`, `campaign_v1`, `campaign_connected_v1`, `campaign_evidence_v1` produce results that skip current requirements or be mistaken for supported results (labels, files, Armoury rows, memory ingestion)? Specify how to keep historical reproducibility while preventing masquerade.
- E. Plan binding R-14: path independence and coverage; unbound influences (library versions, BLAS threads, seeds, memory-root changes between check and run, environment, handoff and spec files). Does `consumer.py` copy every field unchanged; can a deferred card vanish?
- F. Stopping rules, budgets, recovery, continuation across campaigns.
- G. One canonical conductor and the end-to-end operating workflow as work packages.
- H. Readiness R-12, R-14.

## S13 — Security and adversarial assessment (slug `security`)

Whole repository and history. Finding IDs `S13-Fnn`, each confirmed vulnerability also titled `SEC-nn: ...`. Never attack external services, read credential stores or untracked local files, or print a secret. The offline guard is not a sandbox.

First state the threat model: one owner on Windows; a public repository; adversaries are malicious documents and web pages, prompt-injected model output, compromised dependencies or CI actions, research or implementation agents exceeding authority, owner error, and motivated scientific manipulation.

**Investigate.**
1. Secrets: hardcoded credentials; tracked files and full history (pattern scans, locations and labels only); leakage through logs, audit, replay, exceptions; environment inheritance by provider CLIs; reads of local auth files; retained responses; secrets in memory; `.gitignore` coverage (`.mcp.json`, `.vscode/`, `.claude/` are untracked and unignored — assess without opening).
2. Providers: authorisation bypass, model substitution, role confusion, budget bypass, token accounting, unsafe retries, reservation races, transport injection, timeouts, replay manipulation, unintended requests.
3. Evidence and AI: prompt injection via sources, research text and memory; untrusted responses; memory poisoning; fabricated evidence references; unsafe parsing; cross-campaign contamination; can model output reach a shell, path, command or code; what stops licensed data from being sent in a prompt?
4. Filesystem and operations: traversal, symlinks, TOCTOU in create-once writes and locks, temp dirs, arbitrary file access, unsafe serialisation (pickle/joblib/eval/exec/yaml), subprocess and Windows quoting, lock manipulation, artifact replacement, partial writes, unsafe recovery.
5. Scientific integrity: relabelled datasets, recomputed hashes hiding changes, false provenance, family manipulation, trial omission, confirmation contamination, outcome substitution, tampered memory, state substitution, forecast backdating, selective reporting (run, discard, rerun until it passes), forged review evidence. Attempt each locally; classify refused / detected later / undetectable without an external trust anchor.
6. Supply chain: OSV/GitHub advisories for each pinned version in `requirements*.txt` (dated); what `nexustrade==1.42.0` is and whether CI needs it; unnecessary dependencies; hash pinning; workflow permissions, triggers, script injection, action pinning (`.github/workflows/*.yml`).

For each confirmed vulnerability: severity, files/functions, safe reproduction, impact, root cause, correction, regression tests. Separate confirmed from theoretical. Every material internally resolvable finding becomes a work package. If you find a possible committed secret, say so first in your final message (location only).

## S14 — Reproducibility, testing and performance (slug `reproducibility_testing`)

S12 owns recovery semantics as lifecycle; you own reproducibility and recovery as acceptance, verification infrastructure and test effectiveness.

**Scope.** `lab_v1/repro.py`, `ops.py`, `offline_checks.py`, `public_checks.py`, `tools/` (`guarded_shards.py`, `dev_checks.py`, `reviewed.py`, timing tools), `tests/offline_inventory.json`, `.github/workflows/*.yml`, the suite. Docs: `docs/verification_performance_v001.md`, `_v002.md`, repro parts of `operational_completion_v001.md`, `INTEGRATION_ACCEPTANCE_2026-12-10.md`, `INTEGRATION_VERIFICATION.md`, `VERIFICATION.md`.

**Permissions beyond the brief.** Do not run the full guarded acceptance locally; instead use the green CI runs 48643359673 and 48643359674 (`gh run view --log` read-only) as the baseline for counts and timings. You may clone into scratch (`git clone --no-local C:/Users/runni/quant <scratch>/clone`, check out `a9422d0`) for clean-checkout tests with ≤10-experiment demos, and mutation probes inside that clone only.

**Answer.**
- A. Clean-checkout reproducibility of dataset identity, plan identity, results, selection accounting, eligibility, confirmation, memory and feedback: run one small campaign in the tree and in the clone, compare with `repro`. Challenge `IDENTICAL / RUNTIME_METADATA_ONLY / BINDINGS_ONLY / DIFFERS`; list fields that must match exactly vs legitimate runtime metadata; specify narrow canonicalisation that cannot hide a substantive change (alter a substantive value → `DIFFERS`; alter a binding → honest class). Determinism sources: BLAS threads, iteration order, summation order, seeds, clocks, absolute paths.
- B. Recovery: interruption, active/stale locks, partial artifacts, duplicate execution, accounting failures, tampering, provider interruptions. Design named acceptance tests with fault injection and expected outcomes.
- C. Verification infrastructure: inventory equality, shard isolation, guard per shard, credential isolation, temp roots, exclusions, duplicate coverage, missing-result refusal, failure propagation, Windows/Ubuntu, concurrency, determinism. Check claims: 978 guarded tests in ≈714.7 s; earlier 33.7 → 4.7 min for 732 tests.
- D. Test effectiveness across the ~20 most consequential scientific modules: tests passing without exercising behaviour, trivial fixtures (bimodal signals), wrong assertions, self-referential expected values, missing negative controls, weak integration coverage, label-only checks. Concrete examples with line numbers; mutation probes in the clone.
- E. Performance gains that keep every safeguard.
- F. A central verification programme for implementation: per-work-package targeted test sets, affected-module map, when the full guarded acceptance runs and who runs it, CI gates, final acceptance.
- G. Readiness R-13; input on R-15 performance.

## S15 — Product architecture and usability (slug `architecture_usability`)

Whole-system shape and the owner's experience. S12 owns conductor mechanics; S14 verification.

**Scope.** `README.md`, `AGENTS.md` (as an operating document: its length and the cost for agents), `docs/research_lifecycle_v001.md`, `docs/INDEX.md`, every `python -m src.research.<package>` entry point (enumerate), live vs historical package layout, hand-built campaign inputs (`specs.json`, `rules.json`, manifests, objective/session files). Prior: `06_architecture_usability.md` (fully), `10_target_architecture.md`, D-34–D-40, `13_initial_campaign_readiness.md`, `docs/pilot_10_experiment_v001.md`.

Known coupling (principal's map): the Scout is split across `intelligence_v1/operational.py` and `lab_v1/scout.py`; `lab_v1/consumer.py` lazily imports `intelligence_v1.operational`, which imports `lab_v1.scout` and `lab_v1.memory` (a package cycle); `lab_v1/campaign.py` and `driver.py` import each other.

**Answer.**
- A. Does every component have a purpose and a consumer? Quantify entry points, active schema versions, documents per component, approvals per campaign; find unnecessary abstractions, duplicate conductors, redundant schemas, documentation load, disconnected subsystems, repeated configuration, needless approvals, repeated computation, missing operational abstractions.
- B. Walk the owner journey with offline fixtures (≤10 experiments): supply an objective; choose a mode; configure providers and data; approve a budget; run everything; inspect progress; understand outcomes; review decisions; continue. Per step: commands, hand-written artifacts (template or generator?), undocumented programming (e.g. calling `operational.run(...)` from Python), approvals.
- C. Simplification: consolidate, archive (never delete) or remove from the live surface; one front door and configuration model; minimal document set; restructuring `AGENTS.md` without rewriting history. No expansion for appearance.
- D. Operability at 100 runs: progress view, failure triage, resumption, run index, cost view, report — what is missing and the smallest implementation.
- E. Packaging: `pyproject.toml`, lock, installer, licence; the minimum for a new machine.
- F. Work packages with acceptance criteria written as an owner-journey test that passes without writing Python.
- G. Readiness R-15; input on R-12.

# F. Prioritised optimisation backlog

**2026-12-09. Each item records the affected components, current state, change, justification, benefit, cost, scientific risk, validation and overlap with the concurrent engineering agent.**

Overlap key: **YES** = the other agent is editing the same file or area; sequence or coordinate. **PARTIAL** = same contract, different file. **NO** = independent.

## P0 — necessary before the first ~100-experiment campaign

| ID | Change | Components | Justification | Benefit | Cost | Scientific risk | Validation | Overlap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **B-01** | Build a dataset registry and one licensed point-in-time panel for US equities, with vintages, delisting returns and a frozen universe | new data plane; Crucible, Whetstone, Temper | No real panel exists; every stage currently consumes a caller-supplied CSV | Makes a real experiment possible | High (access plus 2–4 weeks build) | A biased panel silently invalidates every result | Injected-defect tests: delisting, restatement, split, missing price, entity reuse | NO |
| **B-02** | Add a deterministic dataset builder with quality gates and a manifest hash | data plane | Provenance starts at the stage, not at the raw data | One identity for population and window | Medium | Gate thresholds can hide real defects; keep raw counts | Same input bytes → same output hash; known defects listed | NO |
| **B-03** | Purge training rows by the declared target horizon; require `embargo_days >= target_horizon_days` | Whetstone contract, engine, tuning, loop handoff | A 20-day target with a 5-day embargo leaks across folds | Removes the most plausible leakage path | Medium | Fewer runnable folds; that is honest | Planted future signal in training label; test must fail; short embargo refused | YES |
| **B-04** | Refuse HAC outside a single ordered time series; add panel fixed effects or rename `PANEL` to `POOLED_PANEL` | Crucible contract, estimators | Pooled HAC counts rows, not periods; `PANEL` is pooled OLS | Correct standard errors and an honest label | Medium | Fixed effects can absorb the predictor; refuse absorbed terms | Panel+ HAC refused; FE recovers a known slope; time-invariant predictor refused | YES |
| **B-05** | Replace the deflated Sharpe with the published formula, including `sqrt(V[SR_n])`; add a golden test | Temper engine, tests | The code omits the cross-trial dispersion and works in daily units; realistic strategies can never pass | Makes DSR meaningful | Small | Historical results become `POSITIVE_BUT_NOT_DEFLATED`; correct | Paper example: SR0 0.1132 daily, DSR 0.9004 | YES |
| **B-06** | Build one PBO matrix per fixed cost and portfolio rule; refuse a mixed matrix | Loop, PBO caller | CSCV compares incomparable columns today | PBO measures signal selection, not cost assumptions | Small | More `NOT_COMPUTED` outcomes; honest | Two cost variants → two matrices or refusal | YES |
| **B-07** | One append-only campaign trial ledger counting every configuration, failed run and repeat | Search, Pipeline, Loop, Armoury, Temper | Counts are partial; multiple testing is understated | Honest DSR and campaign correction | Medium | A caller can still omit a variant; generate the count from the runner | 2 models × 2 portfolios × 3 costs reports 12 trials | YES |
| **B-08** | Add a selection/confirmation split; label candidates `SELECTED_NOT_CONFIRMED` until one pre-declared run on the untouched period | Loop, Temper, Search, Pipeline | Selection and confirmation use the same sample | Removes the largest selection bias | Medium | Less selection data; confirmation can fail | A signal that passes selection but fails confirmation is not a candidate | YES |
| **B-09** | Add a strong simple baseline to Whetstone (one-feature linear or previous target) and require incremental skill against it | Whetstone engine, contract | Beating the training mean is a low bar | Stops a weak model from passing | Small | Fewer passes; correct | Weak signal plus strong baseline → `NO_INCREMENTAL_SKILL` | YES |
| **B-10** | Replace the adaptive cost/portfolio ladder with fixed stress levels (base, 2×, 3×); compute turnover from drifted weights; add an ADV cap | Loop, Temper | The loop can manufacture a candidate by choosing a cheaper assumption | Realistic costs and honest failures | Medium | More refusals; that is the point | 1 bp pass and 20 bp fail → cost-sensitive, not candidate | YES |
| **B-11** | Two-stage Scout batch: diverge to 6–8 mechanisms, then a measurement pass selects 2–4 full cards | Scout prompts, schema, runner | The 17.9 vs 22.5 deficit is concentrated in measurement and source feasibility | Fewer unmeasurable cards | Medium | Stage 2 may rationalise stage 1; measure reject rate | Measurement-ready rate under two blinded raters | NO |
| **B-12** | Add `FORGE-M`, a memory-aware lane with closed families, exact verdicts, nearest cards and recurring blockers; keep `FORGE` as control | Scout memory, prompts, archive | The baseline had archive memory and ranked for investigability | Fewer repeats; better feasibility | Medium | Anchoring and reduced novelty; separate arm | Repeat rate, distinct mechanisms, measurement-ready rate | NO |
| **B-13** | Replace single-rater 1–5 scoring with a pre-registered, blinded, two-rater protocol and a 60–90 minute measurement-ready endpoint | Scout evaluation, private comparison record | Same-author pre-execution scores are unstable and biased | A quality signal that predicts execution | Medium | Inter-rater disagreement; report it | Cohen's κ ≥ 0.6; arms compared on the same endpoint | NO |
| **B-14** | One typed campaign memory with a stable hypothesis fingerprint and deterministic `query(subject, budget)`; record every query | Armoury, Scout, Loop, Search | Memory is write-only; `brief()` does not filter by hypothesis | Learning across 100 experiments | Medium | A bad fingerprint splits or merges records; version it | Rebuild equals scan; duplicate check catches a near-duplicate | NO |
| **B-15** | Remove Jev from the loop summary and from campaign decisions | Loop, Jev | The loop writes a report nothing reads | Less code and one less false signal | Small | None; Jev remains available manually | No Jev artefact in a new loop run | YES |
| **B-16** | Add one dispatcher and one campaign entry point (`run/status/report/doctor`) over the existing Loop | CLI, orchestration | 26+ entry points; the legacy CLI hides the new stages | The owner can run a campaign | Medium | Import cycles; lazy imports | Every documented command reachable; clean-clone check | PARTIAL |
| **B-17** | Finish `artifact_v1` adoption in Crucible, Whetstone and Temper runners | artifact core, stage runners | Three local copies can drift from the loop verifier | One hash policy | Small | Error-string changes in tests | Golden hashes before and after | YES |
| **B-18** | Pre-register the campaign: hypotheses, variants, trial budget, confirmation period, kill rules, stopping rule, cost ceiling | new campaign plan | A campaign without a written plan cannot be interpreted after 100 runs | Auditable research | Small | A plan can be gamed after results; freeze the hash | Plan hash binds every run; no run without it | NO |

## P1 — high value before or during initial validation

| ID | Change | Justification | Benefit | Cost | Risk | Validation | Overlap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **B-19** | Battle: distribution or quantile forecast plus strategy-state hash; count multiple forecasts; per-subject scoring | A scalar cannot validate a cross-sectional strategy | Real forward validation | Medium | More complex ledger; keep hash chain | A frozen weights hash and a counted forecast set | NO |
| **B-20** | Tier Measurement Gate M: documentary claims keep the full review; panel factor studies use a measurement-ready checklist | M misfits standard factor work | Throughput without losing measurement control | Medium | A tier could become a loophole; declare the tier before results | Every study names its tier and evidence | NO |
| **B-21** | Dataset-level custody for licensed bulk data; keep per-document claims for original documents | Two or three human records per document cannot scale | Feasible data acquisition | Medium | Weaker per-document provenance; compensate with vendor receipts | One manifest plus vendor receipt per dataset | NO |
| **B-22** | Merge Search, Pipeline and Loop into one conductor with `FIXED`, `PIPELINE`, `ADAPTIVE` modes | About 1,200 duplicated lines and three status models | One status, one recovery path | High | Frozen output formats; use hash-parity tests | Existing tests pass unchanged; identical summary hashes | YES |
| **B-23** | Add a read-only run index, `status --all` and one JSONL run log | No portfolio view; 279 prints | Operability for 100 runs | Medium | Index drift; rebuild and flag stale | Rebuild equals scan | NO |
| **B-24** | Add `pyproject.toml`, a lock, a Makefile and a release tag; owner chooses a licence | No packaging, lock, tag or licence | Onboarding and citability | Small | Editable-install assumptions | Clean clone reaches `make check` on Windows and Linux | NO |
| **B-25** | Archive 67 historical modules under `src/research/archive/` with a mapping to reports and commits | The live surface is unreadable | A legible repository | Small | Import paths in tests | Public suite and inventory pass | NO |
| **B-26** | Use HAC or a stationary block bootstrap for mean rank IC; report IC autocorrelation | The iid t-test and bootstrap assume independent periods | Honest uncertainty | Small | Few periods make HAC unreliable; state it | Autocorrelated IC series: iid under-covers, block closer to nominal | YES |
| **B-27** | Add Diebold-Mariano and a Romano-Wolf or SPA stepdown at campaign level | A single `t > 2` is not a finding | Multiple-testing control | Medium | Family definition; bootstrap cost | 100 null models keep false discovery near the declared level | NO |
| **B-28** | Raise source retrieval limits only through a new version; allow a licensed bulk route via the dataset registry | 16 MiB and 32 requests cannot fetch a panel | Feasible acquisition | Medium | Weaker per-transfer provenance; dataset custody covers it | A licensed extract enters as one dataset with a receipt | NO |
| **B-29** | Configuration scaffolding: `plan --template loop > loop.json`, numbered errors, `doctor` | The owner writes a complex JSON by hand | Fewer setup failures | Small | Templates fossilise; generate from the contract | Clone to `check` pass in under 15 minutes | NO |
| **B-30** | Record the model's published training cutoff separately from the batch cutoff; add an external novelty check before `READY` | `knowledge_cutoff` is a workflow clock, not a model clock | Honest novelty and leakage limits | Small | External checks are incomplete; record `NOT_CHECKED` | Audit of `READY` cards | NO |

## P2 — after initial results

| ID | Change | Justification | Priority note |
| --- | --- | --- | --- |
| **B-31** | Combinatorial purged CV as a validation path, with path-based PBO | A distribution of OOS paths is more informative than one walk-forward path | After purge and confirmation exist |
| **B-32** | Factor benchmarks and exposure reports (market, size, value, momentum) | Separates signal from factor beta | After a signal survives costs |
| **B-33** | Fama-MacBeth slopes as a second panel estimator | Robust to cross-sectional correlation | After fixed effects |
| **B-34** | Bandit or Bayesian scheduler | Chooses experiments by expected value | After 100 measured outcomes |
| **B-35** | Blinded model comparison (same prompt, seeds, budget) | Model choice is currently a preference | After identity and price are verified |
| **B-36** | Retrieval-augmented Scout with query logs and concentration checks | Literature grounding improves novelty and feasibility | After two-stage and `FORGE-M` are measured |
| **B-37** | Failure-taxonomy report across campaigns | Turns records into reusable knowledge | After typed memory exists |

## P3 — longer term or speculative

| ID | Change | Why deferred |
| --- | --- | --- |
| **B-38** | Factor risk model and portfolio optimiser | 1/N is hard to beat; estimation error is high |
| **B-39** | Neural networks, reinforcement learning, online learning | No demonstrated question at this data scale |
| **B-40** | Multi-agent ideation (3 ideators, 3 critics, synthesiser) | Gains are modest and diminish; measure the two-stage design first |
| **B-41** | Graph operator expansion | R3 found all graph connections trivial |
| **B-42** | Forward paper execution adapter | Needs a validated strategy and a certified execution route |

## Sequencing

```text
Week 1-2   B-05, B-06, B-17, B-15        (small, high-value correctness)
Week 2-4   B-03, B-04, B-09, B-26        (inference)
Week 3-6   B-01, B-02, B-07, B-08        (data and selection)
Week 4-8   B-11, B-12, B-13, B-14        (Scout and memory)
Week 6-8   B-16, B-18, B-10              (operations and campaign plan)
Week 8-12  B-19 to B-30                  (validation and usability)
```

These are engineering estimates, not measured durations. B-01 depends on data access, which is the main external risk.

## What not to do

- Do not start a 100-experiment campaign before B-01, B-05, B-06, B-07 and B-08. It would produce 100 results whose inference is not interpretable.
- Do not refactor the whole repository before the campaign. B-22 and B-25 can wait.
- Do not add a scheduler, optimiser or neural network to compensate for weak data or a weak hypothesis.
- Do not weaken provenance or confirmation to increase the pass rate.

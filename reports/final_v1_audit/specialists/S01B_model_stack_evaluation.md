# S01B: Scout and Forge model stack and intelligence evaluation

Audited commit `a9422d0`. Read-only. Diagnostics in scratch `S01B/diag.py` (run with `PYTHONPATH=. python -s`). S02 is authoritative for provider facts; S01A owns generation architecture.

## 0. Summary

**Verdict: R-17 stays PARTIAL, and the evaluation harness is not yet fit to carry a human study.** The statistics are small and mostly sound in form, but four defects would let the first real study mislead:

1. The "blinded" sheet publishes the shuffle seed, so a rater can recover every item's arm (VERIFIED-RUN).
2. Failed (`ARM_FAILED`) batches never reach the scorer, so a failing arm is dropped rather than scored not-ready, contradicting the code comment and AGENTS.md (VERIFIED-CODE).
3. There is no export/import path for rating sheets: no CLI for seal, export, ingest or evaluate.
4. Arms are lanes, not (lane x model x settings), so the model-stack question (Objective B) cannot be asked, and the registry is probably stale (no GPT-6.2).

Also: the power statement in `protocol()` is inconsistent (default 40 cards/arm vs "about 80 needed"; the plain figure for a 20-point gap is about 90 per arm before clustering); kappa is per arm with arbitrary rater alignment; no multiplicity control; free-text rating keys can leak arm identity.

**Single most important recommendation:** replace the harness with a versioned `INTELLIGENCE_EVALUATION_V002` that keeps the secret only in the sealed key, normalises card format, scores failures as not-ready (intention to treat), defines arms as records carrying model identity read from the response, ships `rating-sheet`, `rating-ingest`, `rating-evaluate` commands, and states a power analysis consistent with about 150 cards per arm for the primary contrast. No model-comparison claim should be made before then; the model-stack table below is provisional until the study runs.

## 1. Purpose, current implementation, consumers

`evaluation.py` (335 lines): `protocol()` declares arms/endpoints; `blind()`/`key_for()` shuffle cards into neutral IDs and hash the key; `ingest_ratings()` validates ratings; `evaluate()` computes per-arm rates, a per-arm Cohen kappa and a bootstrap over batch-level differences; plus `retrieval_report` and `funnel_report`. `comparison.py` (759 lines) declares three protocols (GENERATION_LANES, INTERPRETATION, MEMORY) and runs them offline with fixture providers (`run_generation` :133, `seal` :230, `score` :244). Consumers: `__main__.py` `protocol`/`compare` only print a design (`__main__.py:48,56`); tests; `loop-demo`. Nothing consumes a real rating (VERIFIED-CODE).

Arms are lanes: `DIRECT_LLM`, `FORGE_CONTROL`, `FORGE_MEASURE`, `FORGE_M`, `FORGE_M_CRITIQUE` (`comparison.py:42-47`). The `DIRECT_LLM` prompt has no catalogue and no cutoff (`lab_v1/scout.py:168-176`), whereas `FORGE_CONTROL` carries both, so DIRECT vs CONTROL bundles "information supplied" with "process". `evaluation.ARM_STATUS` still says `DIRECT_LLM: DECLARED_ONLY` though the lane exists (`evaluation.py:28`). The provider per arm is chosen by `_pick_provider` (`comparison.py:115`), so a model can differ by arm, but model identity is recorded nowhere in the items or key.

## 2. Prior research and its implementation

| Prior item | Implemented? | Challenge |
| --- | --- | --- |
| 12 s3.1 four arms, 20 independent batches per arm, same model/budget | Partly: five lane arms; default 8 batches (`design`) or 20 (`protocol`) | Two defaults disagree; "same model" is neither enforced nor recorded |
| 12 s3.2 two blind raters, randomised order, kappa, kappa<0.6 unstable | Two raters enforced; kappa reported | No 0.6 gate; kappa per arm on the primary endpoint only |
| 12 s3.2 forced pairwise choice | No | Useful for novelty; not needed for the checklist endpoint |
| 12 s6 model comparison after identity/cutoff recording, per dollar | Not possible: no model field | F03 |
| 12 s8 keep every arm's raw output including failures | Failures recorded, not scored | F02 |
| READINESS R-17 "failed arm recorded ARM_FAILED" | Recorded only | Scorer ignores it (`evaluate` has no failures input) |

## 3. Independent research

Access date 2026-12-10. Third-party aggregators are REPORTED and weak; S02 must re-read primary pages.

**A. Models.** The registry holds Opus 5.5 (cutoff 2026-06), GPT-6.1 Sol (cutoff 2026-04-30) and Gemini 4 Argon (cutoff UNKNOWN) (`providers.py:49-79`). The OpenAI page for GPT-6.1 Sol confirms id, $2/$10, 1.05M context, 128k output, cutoff 2026-04-30, `reasoning.effort` low/medium/high/xhigh/max and structured outputs (REPORTED; developers.openai.com/api/docs/models/gpt-6.1-sol; it does not mention 6.2). Secondary reports (9to5mac 2026-11-17, siliconreport, llmreference) say OpenAI released **GPT-6.2 Astra and GPT-6.2 Sol on 2026-11-17**, ids `gpt-6.2-astra` and `gpt-6.2-sol`, Astra about $8/$40, Sol at the 6.1 Sol rates (REPORTED, secondary; primary announcement not read). So "GPT-6.2" is two models, and the registry's `verified_at: 2026-12-10` for the OpenAI entry is probably wrong (PLAUSIBLE; S02 to verify). Comparison sites list Claude Fable 5.1 at $10/$50 and Gemini 4 Argon at $2/$10 with one saying Argon public API access is a restricted preview; this conflicts with the registry's $4/$20 Argon from 2026-12-01 (UNVERIFIED, conflicting aggregators; S02 resolves). No independent benchmark of quantitative-finance hypothesis quality that I could cite was found; aggregator benchmark figures disagree and are not used. Prices are therefore order-of-magnitude only.

**Judges.** Search results (2026 preprints; I read summaries, not the papers) report that LLM judges agree with the human average about as well as two experts agree with each other (r about 0.56) and agree least on feasibility (Ideation Arena, arXiv 2608.29696); self-preference is real but partly explained by evaluator uncertainty (arXiv 2504.03846). Earlier: Si, Hashimoto and Yang, *The Ideation-Execution Gap* (ICLR 2026): LLM ideas rated more novel but worse after execution (EMPIRICAL, via prior chapter 12). Implication: LLM judges are triage only, from a vendor family different from the generator, never the primary endpoint. This matches the existing design. Class: EMPIRICAL (preprint level for 2026 items).

**What is not established.** Nothing found shows which frontier model generates better measurement-ready quantitative hypotheses. Any "best model" statement is an UNVERIFIED-HYPOTHESIS until the section 8 study runs. Largest is not assumed best.

## 4. Findings

### S01B-F01 Blinding leak: the sheet publishes the shuffle seed (HIGH, CONFIRMED, P0)
`blind()` returns `{"items", "key_sha256", "seed", ...}`. The permutation is `random.Random(seed).shuffle(range(n))` over input order; `run_generation` emits items arm by arm, so original order is arm blocks. A rater with the seed and item count recovers each item's arm. VERIFIED-RUN: 3 arms x 4 batches x 2 cards, seed 7: reconstruction from `sheet["seed"]` recovered every arm (`leak recovered arms exactly: True`). Fix: seed/secret only in the sealed key file; item id from `HMAC(secret, card_sha256)`; test that a sheet plus any seed cannot recover arms above chance. Effort S. Disposition REPLACE.

### S01B-F02 Failed arms are dropped from the scored comparison (HIGH, CONFIRMED, P0)
`run_generation` records `ARM_FAILED` and says such a batch "counts as not measurement-ready" (`comparison.py:133-140`). `score()` passes only `items` to `evaluate`, which builds batches from rated items and skips any batch missing on either side. A failing arm loses its worst batches from the paired contrast and its denominator is cards produced. Fix: intention to treat; missing required cards score 0 over the declared cards per batch; report cards produced per batch separately (an arm returning 1 card instead of 4 finds all-ready easier). Test: half-failed arm scores lower than with failures removed. Effort S.

### S01B-F03 Arms are lanes, not (lane, model, settings) (HIGH, CONFIRMED, P1)
Key rows hold `arm`, `batch_id`, `card_sha256` only (`evaluation.py:_key_rows`). Comparing GPT-6.2 vs Opus 5.5 vs Argon needs the arm to carry `{lane, generator, reasoning, critic}` with `model_returned` from the response (S02, server-side aliasing). Without it a lane difference cannot be separated from a provider difference. Effort M.

### S01B-F04 No end-to-end human rating path (HIGH, CONFIRMED, P1)
`__main__.py:38-61` offers `protocol`, `compare`, `loop-demo`; no command exports a rater sheet, defines a ratings file, imports ratings, opens the key or writes a report. A human cannot take part without writing Python. Fix: `rating-sheet`, `rating-ingest`, `rating-evaluate`, `rating-report`, versioned JSON/CSV schemas, hash-bound create-once files. Effort M.

### S01B-F05 Power statement inconsistent and optimistic (MEDIUM, CONFIRMED, P1)
`protocol()` defaults to 20 batches x 2 cards = 40 cards/arm and says about 80 per arm gives 80% power for a 20-point difference. VERIFIED-RUN (alpha 0.05 two-sided, power 0.8): 30 vs 50% needs 90.3 per arm; 40 vs 60% 94.2; 50 vs 70% 90.3; 20 vs 40% 78.5. The default of 40 detects only about a 30-point gap. Clustering within batch (design effect 1+(m-1)ICC) and rater misclassification (the endpoint needs both raters) enlarge the need. Fix: compute in code; plan 150 per arm. Effort S.

### S01B-F06 Bootstrap anticonservative; no multiplicity; declared contrasts not computable (MEDIUM, CONFIRMED, P1)
`evaluate` resamples batch differences 1000 times and uses `int(round(frac*(n-1)))` order statistics. VERIFIED-RUN: null, 20 batches x 2 cards, p=0.4 in both arms, 400 trials: the 95% interval excluded zero in 7.5% (nominal 5%; MC se about 1.1 points). With the `design` default of 8 batches it is likely worse (UNVERIFIED, not run). Each arm gets an interval against one `baseline_arm`; PROTOCOLS list contrasts such as `FORGE_MEASURE - DIRECT_LLM` that `evaluate` cannot produce. Fix: at most three preregistered confirmatory contrasts; paired sign-flip permutation test; t or BCa interval; Holm. Effort M.

### S01B-F07 Kappa per arm, arbitrary alignment, degenerate at extreme prevalence (MEDIUM, CONFIRMED, P2)
Kappa uses the first two rows per item in input order, while the endpoint uses `all()` over every row. VERIFIED-RUN: a third dissenting rater drove every arm's ready rate to 0.0 while kappa showed only the first two; all-ready ratings return kappa 1.0 (`_kappa`, `expected>=1`). Fix: fixed raters A and B, pooled kappa plus Gwet AC1 plus raw agreement, 0.6 gate, adjudicator. Effort S.

### S01B-F08 Rating rows accept arbitrary keys (MEDIUM, CONFIRMED, P1)
`ingest_ratings` refuses only `arm` and stores every key. VERIFIED-RUN: `notes: "this is the GPT arm"` accepted. Fix: closed schema; notes stored apart and scanned for arm, model and vendor names. Effort S.

### S01B-F09 Blinding by id only; style cues not normalised (MEDIUM, PLAUSIBLE, P1)
`blind()` passes `title`, `mechanism`, `source_route` etc. as generated; `DIRECT_LLM` lacks catalogue identifiers; models differ in vocabulary and length. Raters may guess provider or lane (UNVERIFIED; an arm-guess probe would measure it). Fix: canonical rendering, equal field caps, vendor-name scrub, and a rater guess probe reported against chance. Effort M.

### S01B-F10 Identical card across arms aborts blinding (LOW, CONFIRMED, P2)
`_key_rows` raises `EVAL_ITEM_n_DUPLICATE_CARD` (VERIFIED-RUN). Record as a tie instead. Effort S.

### S01B-F11 Stale declarations and registry model set (LOW, PLAUSIBLE, P1)
`ARM_STATUS["DIRECT_LLM"]="DECLARED_ONLY"` (`evaluation.py:28`); 8 vs 20 batch defaults; registry lacks GPT-6.2 (section 3). Refresh through S02.

### S01B-F12 No item-level time, calibration set or adjudication (MEDIUM, CONFIRMED, P1)
`ENDPOINTS` includes `value_per_cost`, but ratings carry no minutes; costs are caller-supplied arm totals. No anchors, rater training or adjudication record. Analyst hours per ready card, the scarce resource, cannot be measured. WP01/WP03.

### S01B-F13 INFO: strengths
Explicit `HUMAN` source, two raters, model labels refused, key hash verified in `evaluate` (`EVAL_KEY_MISMATCH`), batch pairing by shared `batch_id` (`comparison.py:158-162`), conservative both-raters endpoint, LLM never primary.

## 5. Readiness assessment

**R-17 Independent quality evaluation: PARTIAL (not PASS).**
- Engineering capability: functions exist; no rating I/O, a blinding leak, failure dropping.
- Internal math: kappa and bootstrap correct in form; bootstrap slightly anticonservative; power text wrong.
- Synthetic ops: offline fixtures run only through Python functions.
- External: no human rating exists; every endpoint NOT_RUN.
- Internally resolvable: F01-F06, F08, F09 (code and design).
- Closure: V002 acceptance, then the owner's two raters complete a pre-registered card-stage study. The conclusion is not internally closable.

**R-10 evaluation dimension:** no measurement-ready rate is claimable; EXTERNALLY_BLOCKED on raters and a provider, and additionally blocked internally by F01/F02. R-10's implementation is S01A's.

## 6. Proposed work packages

### S01B-WP01 Evaluation harness V002 (P0, L)
Files: `intelligence_v1/evaluation.py` (new schema `INTELLIGENCE_EVALUATION_V002`; V001 refused, not reinterpreted), `comparison.py`, `__main__.py`, new `rating_io.py`.
1. **Blinding.** Item id = first 8 hex of `HMAC_SHA256(study_secret, card_sha256 || study_id)`, sheet sorted by id. `study_secret` created once, held only in `key.json` (hash in the study manifest; never given to raters). The rater sheet has no seed, batch id, arm or model. Cards rendered through a normaliser (fixed field order, whitespace collapsed, markdown stripped, equal field caps, vendor names scrubbed and logged).
2. **ITT scoring.** `ready_ab = (cards rated ready by both raters) / m`, missing cards count 0, where m is declared cards per batch. Cards produced is a separate endpoint.
3. **Arm identity.** Arm = `{lane, generator:{adapter, model_requested, model_returned, reasoning}, critics:[...], memory}`. A `model_returned` differing from authorised makes the batch `ARM_IDENTITY_MISMATCH`, scored ITT as failed.
4. **Rating IO.** `rating-sheet` writes `sheet.json`/`sheet.csv`; `rating-ingest --rater A|B` validates a closed schema: six checklist booleans (`names_source`, `names_field`, `names_join`, `names_population`, `names_window`, `names_n_and_weakening`), `measurement_ready` derived by code as their AND, `novelty` 1-5, `economic_significance` 1-5, `minutes`, `confidence` 0-2; notes stored apart. `rating-evaluate` opens the key and writes the report. Create-once files.
5. **Reliability.** Raters A and B fixed per study. Pooled Cohen kappa, Gwet AC1 and raw agreement per checklist element and for the derived endpoint. Pooled kappa below 0.6 on `measurement_ready` makes the report `UNSTABLE_ENDPOINT` and suppresses contrasts. Disagreements go to a named adjudicator; the adjudicated label is primary, both-ready is the sensitivity.
6. **Analysis.** At most three confirmatory contrasts fixed at freeze. Test: paired sign-flip permutation on batch-level differences `d_b = ready_Ab - ready_Bb` (exact for <= 20 batches, else 20,000 flips with recorded seed); interval from `mean(d) +- t_{B-1,0.975} sd(d)/sqrt(B)` with BCa as sensitivity; Holm across the family. Secondary endpoints descriptive.
7. **Arm-guess probe.** After rating each rater guesses lane/vendor for 20 random items; accuracy reported against chance.

Tests: `test_sheet_has_no_seed_or_order_leak`; `test_failed_batch_is_scored_zero_not_dropped`; `test_extra_rating_key_refused`; `test_free_text_with_vendor_name_quarantined`; `test_three_raters_refused_without_rule`; `test_kappa_pooled_and_ac1_at_extreme_prevalence`; `test_duplicate_card_across_arms_recorded_as_tie`; `test_identity_mismatch_marks_arm_invalid`; `test_permutation_test_null_size_in_5pct_band` (2,000 reps); `test_end_to_end_synthetic_ratings_via_cli`.
Acceptance: all pass; V001 evaluation documents refused; `authorises: []`; no model call. Non-goals: LLM judge as primary; picking a winner.

### S01B-WP02 Arm definitions and registry alignment (P1, M)
Depends on S02 refresh (GPT-6.2 Astra/Sol, Fable 5.1, Sonnet 5.5, Haiku 5.5 from primary pages with dates) and S01A lane definitions. Arms as data in a study manifest; the memory contrast must be a pair differing only in memory brief; add a catalogue-equipped direct arm.

### S01B-WP03 Rater programme and calibration (P1, S plus owner time)
Workflow, not records: a 12-card anchor set per rater pre-labelled by the owner (never assistant-drafted), a written checklist, a 30-minute calibration session, per-item time log, a named adjudicator.

### S01B-WP04 Objective B protocol (P1, M)
Section 8 as a protocol document (docs index rebuild) and protocol data in `comparison.py`.

## 7. Model stack by role (provisional until the study runs)

Principles (ENGINEERING-JUDGEMENT): generator and primary critic from different vendor families (correlated error and self-preference); deterministic code wherever a check is mechanical (field presence, hashing, duplicate fingerprint, catalogue membership, unit arithmetic); premium models only where an error is costliest (mechanism generation, adversarial critique); every extra call is an arm, not a default.

| Role | Economical default | High-compute | Assignment | Reasoning |
| --- | --- | --- | --- | --- |
| Mechanism discovery | one mid-tier frontier model (Opus 5.5 or GPT-6.2 Sol, chosen by the study) | two vendors in parallel, pooled and deduplicated; Fable 5.1 or GPT-6.2 Astra as a third | fixed / parallel-independent | high |
| Economic reasoning, mechanism criticism | other-vendor mid-tier | plus premium on survivors | cross-model critic | high |
| Mathematical checks (units, N, power) | deterministic arithmetic, model only to flag | add a model check | deterministic first | medium |
| Evidence interpretation (Jev advisory) | deterministic taxonomy; optional mid-tier advisory | premium on contradicted or uninformative edge cases | difficulty-routed | medium |
| Measurement design | mid-tier grounded in the source catalogue | premium plus second vendor | fixed | high |
| Scientific criticism (anchored) | cheap or mid-tier | mid-tier other vendor | fixed | medium |
| Adversarial criticism | other-vendor mid-tier | premium | reserved for finalists | high |
| Refinement | generator's model | same | fixed | medium |
| Prioritisation | deterministic ranking from findings, duplicates, budget | same | deterministic | none |
| Summarisation | cheapest adequate (Haiku 5.5 or smallest OpenAI/Google variant) | same | fixed | low |

Identities are provisional: no live comparison exists, registry facts are partly stale, and prices conflict across sources. Open-weight models may offer cheap independent diversity for criticism and duplicate triage; quality on this task is UNVERIFIED, and they enter only as an arm in the 100-experiment phase.

**Cost model (PROPOSED, assumptions stated, not measured).** One batch = two generation calls + three anchored critics + one refinement = 6-7 calls. At roughly 8k input and 4k output tokens per call and $4/$20 per million (registry list price for Opus 5.5), a call is about $0.11 and a batch $0.70-0.80; Fable 5.1 at $10/$50 (aggregators, UNVERIFIED) about 2.5 times that. Thinking tokens bill as output and may multiply the figure, so these are lower bounds. Cost per usable hypothesis = batch cost / (cards x ready rate); at 4 cards and a hypothetical 40% rate, about $0.45. But analyst time exceeds model cost by orders of magnitude, so the economical default should minimise analyst minutes per ready card, not tokens. Marginal value of extra calls is the ablation's job.

## 8. Evaluation programme (tasks C and E)

**Confirmatory family (card stage, at most three contrasts):**
1. `FORGE_MEASURE` vs a new catalogue-equipped `DIRECT_LLM` (separates process from information). The existing catalogue-less `DIRECT_LLM` stays exploratory.
2. `FORGE_M` vs `FORGE_MEASURE` (memory), differing only in the memory brief.
3. `FORGE_M_CRITIQUE` vs `FORGE_M`, plus an equal-compute control: `FORGE_M` spending the critique budget on extra independent generation with deterministic-only selection.

Exploratory: generator model (Opus 5.5, GPT-6.2 Sol, Argon) with lane fixed; multi-model generation plus criticism; S01A alternatives; research-grounded retrieval. Redundant: `FORGE_CONTROL` vs `DIRECT_LLM` (information, not process), kept as a diagnostic.

**Unit and blinding.** Unit = batch within objective, identical objectives and `batch_id` across arms, order randomised per batch, normalised rendering, raters A and B plus adjudicator, arm-guess probe.

**Primary endpoint.** Adjudicated measurement-ready per required card (ITT) from a six-element checklist.

**Power.** `n = (z_{0.975}+z_{0.80})^2 (p1(1-p1)+p2(1-p2)) / (p1-p2)^2`; about 90 per arm for a 20-point gap (VERIFIED-RUN). With 3 cards per batch and ICC 0.1 the design effect is 1.2, plus about 10% attenuation, so plan about 150 cards (50 batches) per arm: about 80% power for 20 points and a minimum detectable difference of about 16 points unadjusted, about 18 after Holm (PROPOSED planning numbers; replace after the pilot yields ICC and base rate). A paired design may reduce variance if objective effects are large (UNVERIFIED).

**Multiplicity and preregistration.** Holm over three; everything else descriptive. Commit before generation: arm definitions, prompt hashes, authorised models, endpoint, adjudication rule, analysis code hash, stopping rule.

**Raters and spend.** A checklist rating is 5-8 minutes per card (ENGINEERING-JUDGEMENT; the earlier 60-90 minute figure is for a full measurement check). 3 arms x 150 cards x 2 raters x 6 minutes is about 90 rater-hours plus adjudication. Stage it: a pilot of 10 batches per arm (about 20 rater-hours) to estimate ICC, rates and kappa, then decide. Model spend for 450 cards is about 115 batches at $1-3 each in the economical stack, so roughly $100-350 (PROPOSED).

**LLM judges.** Triage only (duplicate and completeness checks), other vendor than the generator, agreement with humans reported, never an endpoint.

**What changes the stack.** A confirmatory contrast whose interval excludes zero for the added component and whose cost per ready card (including analyst minutes) is not worse promotes the component; null contrasts retire the extra call from the default.

**Objective B inside the 10- and 100-experiment programmes.** Card-stage comparisons (lanes, models, critique, memory, multi-model) stop at the card: they use rater hours, not financial data. Comparisons needing the Lab (adaptive vs fixed, Jev-assisted vs deterministic, memory over time) run as prespecified side-analyses with safeguards: the confirmation dataset is never touched by Objective B choices; every configuration inspected counts in trial accounting (an adaptive arm that searches more is not "better"); allocation randomised at objective level before results; learning curves (confirmations per trial vs trials) descriptive; analyst minutes logged per item. Jev interpretation is compared with independent human failure labels written before Jev output is seen (about 60 records for a kappa interval of about +-0.2; UNVERIFIED planning number). Memory on/off needs about 50 objectives per arm, credible only in the 100-experiment phase; in the pilot it is a single feasibility demonstration with no inferential claim.

## 9. External dependencies
Two named raters and an adjudicator with owner-written anchor labels; owner-authorised provider calls and spend; primary-source model identifiers and prices (S02); an owner-held study secret.

## 10. Preserve
HUMAN-only source and refusal of model labels; key hash check in `evaluate`; batch pairing by shared `batch_id`; conservative both-raters endpoint; `authorises: []`; protocols that start nothing.

## 11. Cross-component notes
- S02: registry lacks GPT-6.2 Astra/Sol (reported 2026-11-17); Argon and Fable prices conflict; capture `model_returned`.
- S01A: `DIRECT_LLM` lane has no catalogue; add a catalogue-equipped direct arm.
- S11: the Jev comparison needs independent failure labels made before Jev output is seen.
- S09: Objective B side-analyses must not alter trial counts; adaptive arms must count all inspected configurations.

## Appendix A: diagnostics
`C:\Users\runni\AppData\Local\Temp\claude\c--Users-runni-quant\56f52e0b-e366-4dfb-a533-398f689b47ea\scratchpad\S01B\diag.py`, run `PYTHONPATH=. python -s diag.py` from the repository root. Results: seed leak recovered arms exactly True; identical synthetic raters give kappa 1.0 per arm and 1.0 when all ready; three-rater case ready rate 0.0; missing rating refuses with `EVAL_ITEMS_NEED_TWO_RATERS`; extra `notes` key accepted; duplicate card across arms refuses; power n per arm 90.3 / 94.2 / 90.3 / 78.5; null bootstrap exclusion 0.075 (400 trials). No provider call made.

## Appendix B: references (accessed 2026-12-10)
- OpenAI, GPT-6.1 Sol model page: https://developers.openai.com/api/docs/models/gpt-6.1-sol
- GPT-6.2 Astra/Sol (secondary): https://9to5mac.com/2026/11/17/openai-upgrades-chatgpt-and-codex-with-new-gpt-6-2-astra-and-sol-models/ ; https://www.siliconreport.com/openai-releases-gpt-6-2-astra-and-sol-cutting-astra-api-rates-20 ; https://www.llmreference.com/model-family/gpt-6.2
- Fable 5.1 / Argon aggregator comparison (secondary, conflicting): https://futureagi.com/llm-cost-calculator/compare/claude-fable-5-1-vs-claude-opus-5-5-vs-gemini-4-argon/
- Ideation Arena, arXiv 2608.29696; Do LLM Evaluators Prefer Themselves, arXiv 2504.03846 (search summaries only)
- Si, Hashimoto, Yang (2026), The Ideation-Execution Gap, ICLR 2026 (via prior chapter 12)

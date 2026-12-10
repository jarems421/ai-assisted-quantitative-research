# Scout and hypothesis generation: research review

**2026-12-09. READ-ONLY RESEARCH REVIEW. NO CODE, CONTRACT OR AUTHORITY CHANGED.**

Baseline commit: `d5228607da0ae7f410a7440422db62aa6b680ef7`. The working tree also holds uncommitted changes from the concurrent engineering agent. Those changes touch `artifact_v1`, `crucible_v1`, `loop_v1`, `temper_v1`, `whetstone_v1`, `phase3d`, two test modules and the offline inventory. They do not touch `src/research/opportunity_scout/`. This review describes Scout on the baseline plus the untouched Scout files.

## 1. Scope and evidence

I read the governing documents, Scout design and acceptance records, generation and evaluation code, critic code, and the private comparison record. Main sources: `README.md`, `docs/research_os.md`, `docs/strategy/forging_an_edge_roadmap.md`, `docs/opportunity_scout/` (README, design, operational quality audit, prompt research, agentic design, scan, automation, critic, future learning), `src/research/opportunity_scout/` (`prompts.py`, `schema.py`, `evaluation.py`, `engine.py`, `critic_v1/rubric.py`, `exploratory_v001/runner.py`), and `.research/research-os-vs-claude-baseline-v001/` with `.research/new-opportunity-discovery-v001/`.

The private record is the only completed head-to-head comparison of Research OS hypotheses against independently written hypotheses. It is in ignored `.research/`, not in `docs/` or the public test suite, so a clean clone cannot reproduce it. I treat its numbers as a retained internal record, not as published evidence. I changed no source, test, document or documentation index.

## 2. Verified current state

Scout is a proposal factory with strong records and a thin learning loop.

| Area | What exists, verified in code or tests | Main limit |
|---|---|---|
| Lanes | `RADAR` (source-seeded), `FORGE` (seedless, memory-free), `GAP` (constraint inversion over historical failures), `PLAIN` (baseline) in `prompts.py` | `GAP` has no automated runner. `FORGE` is the only automated generation lane. |
| Card contract | Strict schema with mechanism chain, predictor, units, outcome, source routes, falsifier, next step, uncertainty (`schema.py`) | The fields are present, but their truth is self-declared and mostly `UNVERIFIED`. |
| Archive | Append-only, hash-chained, versioned cards, immutable revisions, frozen prompts (`storage.py`, `engine.py`) | Tamper-evident local records, not authenticated provenance. |
| Throughput | One claimed attempt per generation; `MAX_CARDS = 4`; a 6,000-token batch output budget; 2 cards is the safe maximum per scan | Twenty cards need ten separately confirmed scans. |
| Routing | Automatic routes are only `INCUBATE` or `HUMAN_REVIEW`; `READY` needs a human review and a current human feasibility record | Correct, but human review is the bottleneck. |
| Criticism | Scientific, economic and adversarial critics; ten dimensions; anchored findings; hard/soft separation; exact fatal-claim confirmation | Uncalibrated. No human anchors exist. Critics are advisory and never route. |
| Evaluation | Four frozen conditions (`PLAIN`, `EVIDENCE_ONLY`, `MECHANISM_ONLY`, `HYBRID`), equal-budget checks, partially blinded review, descriptive report | The real four-condition comparison has not run. The only completed comparison is the private 24-vs-20 record. |
| Runner and providers | Fail-closed Claude Code runner; Codex, Gemini API and Antigravity adapters; one attempt per request; spend reservations; raw-byte retention | Live gates remain: owner consent, Gemini key and credit, exact Codex model choice, unobserved CLI profiles. |
| Workflow stack | `exploratory_v001`, `automation_v001`, `scan_v001`, `v003` Claude subscription workflow, `v004`/N1 package, `prompt_research` | At least five overlapping workflows and at least four evaluation protocols. High maintenance and approval cost. |

Two details matter for scientific integrity.

First, the batch field `knowledge_cutoff` is a workflow cutoff. It checks seed and memory timestamps. It does not record or enforce the model's training cutoff. Claude Opus 5.5 has a published cutoff of June 2026; GPT-6.1 Sol has April 30, 2026. A batch with a 2020 cutoff can therefore still use 2026 model knowledge. The code is honest about `UNKNOWN` clocks, but the field name can be misread as a leakage control. It is not one.

Second, a "memory-free" FORGE call is not a knowledge-free call. The model has read the literature. It can reproduce a known mechanism and present it as a fresh combination. Internal archive proximity cannot detect this. External novelty is recorded separately and is often `NOT_CHECKED`; the 24-vs-20 comparison judged novelty against the archives only.

These are not defects in the failure handling. They are limits of what the current design measures.

## 3. The 17.9 vs 22.5 record

The record is `.research/research-os-vs-claude-baseline-v001/RESEARCH_OS_VS_CLAUDE_BASELINE_V001.md` plus `blind-items.json`, `blind-scores.json` and a sealed key.

**Method, as recorded.** Research OS: 24 cards from campaign 30, scans 02–13. Baseline: 20 hypotheses written directly by the assistant. All 44 items were reduced to five fields: title, predictor, outcome, main uncertainty and next question. Items were shuffled with a fixed seed and given neutral IDs. The key stayed sealed until the scores were written. Each item was scored 1–5 on seven criteria: novelty against earlier archives, economic significance, mechanism coherence, measurement feasibility, investability, source feasibility and research value. Maximum total: 35. The evaluator was the assistant that wrote the baseline.

**Results, as recorded.**

| Measure | Research OS (n=24) | Baseline (n=20) |
|---|---:|---:|
| Mean total (median) | 17.9 (17) | 22.5 (23) |
| Items ≥ 22 | 4 (3 distinct mechanisms) | 12 |
| Novelty | 2.62 | 2.90 |
| Economic significance | 2.54 | 2.65 |
| Coherence | 3.21 | 3.75 |
| Measurement feasibility | 2.21 | 3.50 |
| Investability | 2.58 | 3.20 |
| Source feasibility | 2.42 | 3.70 |
| Research value | 2.33 | 2.80 |
| Distinct mechanisms | about 18 of 24 | 20 of 20 |
| Largest family share | 50% maintenance obligation | no family above 25% |

The recorded conclusion is direct: "On these scores, Research OS shows no advantage in idea quality." It also says the system's demonstrated value lies in independent criticism, auditable provenance, one-shot accounting and cost controls.

**What the record actually supports.** The record lists five material limitations:

1. **The evaluator was not independent.** The assistant wrote the baseline and scored both groups. The writing style made the origin recognisable, so the blinding was nominal.
2. **Generation conditions differed.** The baseline author had read the earlier archives, was told to avoid repeats and was told to rank for investigability. FORGE is memory-free and cannot see the archives. Both used the same model, Claude Opus 5.5.
3. **The samples were small** (24 against 20), and the scores were single-rater, uncalibrated judgments.
4. **Only Research OS had external criticism.** The baseline did not go through the critics.
5. **Novelty was judged against the earlier archives only,** not against external literature or commercial data offerings.

My reading is narrower than the headline.

- The total-score gap is **weak evidence of a quality difference**, because the evaluator knew the origin and scored both sides. A same-author comparison is not a clean test.
- The criterion pattern is **stronger evidence of a design problem**. The largest deficits are measurement feasibility (2.21 vs 3.50) and source feasibility (2.42 vs 3.70). Novelty is close (2.62 vs 2.90). This is not a "the model is not creative" result. It is a "the generator is not pointed at measurement" result.
- The diversity result is **corroborated elsewhere**. About 18 distinct mechanisms in 24 cards is not catastrophic, but a 50% share for one family is a concentration problem. The separate novelty-map preparation records the same pattern in earlier FORGE archives: heat pumps twice in nine cards; 4 of 9 maintenance obligation; 3 of 9 liability transfer. That is a repeated-mode problem, not a single bad batch.
- The 4-of-24 versus 12-of-20 "22+" rate (16.7% vs 60%) is a large difference. But it is a threshold count on a single rater's 35-point scale. It should not be quoted as an effect size without the raw items and a second rater.

**Why the pool underperformed, as far as the retained evidence supports.**

1. **Condition.** The baseline had archive memory and an instruction to rank for investigability. The generator had neither an archive brief nor an explicit closed-mechanism list.
2. **Objective.** FORGE rewards unusual mechanisms, cross-industry analogy and second-order transmission. It does not reward a source route, a join key or a cheap check.
3. **Diversity.** The generator repeats families. The archive shows it. The prompt's general request to vary roles and sectors is not a mechanism-level quota.
4. **Evaluation.** The comparison scores proposals before execution and from one rater who wrote half the pool. Both choices inflate the apparent gap and reduce its credibility.
5. **Learning.** Each batch is one attempt with no feedback. The system cannot learn that a family is closed, that a source route failed, or that a card was a near-duplicate.

**Conclusion.** The comparison justifies changing Scout. It does not prove that Research OS generates worse ideas in general. The defensible claim is: under a confounded, single-rater comparison, the Research OS pool was less measurable, less source-feasible and less diverse than a memory-aware, investigability-oriented baseline. Those are the three things to fix.

## 4. The gap to the product vision

The vision is not "generate many interesting ideas". It is to turn unusual economic observations into reproducible, independently evaluated investment research. Scout's output is an input to the Anvil (measurement) and the Crucible (investigation). A proposal that cannot reach a measurement is not a research asset, however novel it sounds.

The current loop is optimised for a different objective. FORGE asks for unusual mechanisms, analogy, constraint inversion and second-order effects. It forbids invented facts. It does not ask for the cheapest discriminating measurement, the closest existing substitute, or the chance that a source route exists. The schema has a `next_step`, but the model fills it with a question and a source hint, not a measurement plan.

The gap has four parts.

1. **Feasibility is a post-hoc filter, not a generation objective.** The generator is rewarded for mechanism novelty. The human and the critic then discover that the outcome sits in private claims, that the publication clock is `UNKNOWN`, or that the source route is `UNTESTED`. The comparison shows this pattern: measurement and source feasibility are the weak criteria.
2. **Memory is excluded from the lane that needs it most.** FORGE is memory-free to protect independence. That is a good instinct for a controlled experiment. It is a bad default for a production hypothesis factory, because the system already knows which mechanism classes are closed, which blockers recur, and which prior cards were near-duplicates. The baseline had that knowledge and scored higher on feasibility.
3. **Diversity is measured by labels, not mechanisms.** Family counts and structural proximity are cheap. They do not tell the owner whether two cards share the same economic transmission. The operational audit says this directly: "Family counts are labels. Different labels can share a mechanism; one label can contain distinct mechanisms."
4. **Evaluation stops before execution.** The only quality signal is a pre-execution judgment. External evidence shows that this signal is a poor predictor of execution outcomes, especially for LLM ideas.

The vision also requires accumulation. Scout accumulates records, not lessons. A failed card produces an outcome label, but the next FORGE call does not see it. The `GAP` lane was designed for exactly this feedback, but it has no automated runner. That is the clearest missing feedback pathway.

## 5. External research

I selected sources that test hypothesis quality against something other than model self-review. "Empirical" means the source reports data; "engineering" means it reports a system and its internal evaluation.

| Source | Finding relevant to Scout | Limit |
|---|---|---|
| **Si, Hashimoto, Yang (2026), "The Ideation–Execution Gap", ICLR 2026.** [PDF](https://proceedings.iclr.cc/paper_files/paper/2026/file/78d84ad7c99601a422301e4bdc4274ce-Paper-Conference.pdf) | 43 experts executed 19 human and 24 LLM ideas; 58 reviewers scored them blind. LLM ideas scored higher before execution but dropped significantly more on every metric. Effectiveness fell from 6.00 to 4.13 for AI ideas, against 4.83 to 4.78 for human ideas. Pre/post correlation was weak and sometimes negative. | NLP ideas, one generation model, 43 projects; not economics. Empirical, peer-reviewed. |
| **Si, Yang, Hashimoto (2025), "Can LLMs Generate Novel Research Ideas?", ICLR 2025.** [arXiv](https://arxiv.org/abs/2409.04109) | Over 100 NLP researchers blind-reviewed ideas. LLM ideas were judged more novel (p<0.05) but slightly weaker on feasibility. The best LLM evaluator reached 53.3% pairwise agreement, below 56.1% inter-human consistency. The paper reports self-evaluation failures and lack of diversity. | NLP, one generation model. Empirical, peer-reviewed. |
| **Gottweis, Natarajan et al. (2026), "Accelerating scientific discovery with Co-Scientist", Nature 655.** [Paper](https://www.nature.com/articles/s41586-026-10644-y) | Multi-agent generate/cluster/reflect/tournament/evolve system. 203 goals; 15 expert-curated; 11 expert-evaluated. Experts preferred its outputs and rated novelty 3.64/5 and impact 3.09/5. The paper states the Elo metric is "auto-evaluated and not based on independent ground truth." | Biomedical, Gemini 2.0-era, small expert samples, model-judged tournament. Empirical, peer-reviewed. |
| **Lu et al. (2024/2026), "The AI Scientist"; Yamada et al. (2025), "AI Scientist-v2".** [Sakana](https://sakana.ai/ai-scientist-first-publication), [critique](https://arxiv.org/html/2502.14297) | One of three AI-generated papers passed an ICLR 2025 workshop review (6, 7, 6). A separate evaluation found an inadequate literature review, false novelty claims, and 42% of proposed experiments failing from coding errors. | ML research, not economics; workshop acceptance is not scientific value. Engineering plus independent critique. |
| **Li et al. (2025), "R&D-Agent-Quant", NeurIPS 2025.** [arXiv](https://arxiv.org/abs/2505.15155) | Research → development → feedback loop with a contextual bandit scheduler. Reports up to about 2× higher annualised return than factor-library and deep-model baselines in a historical real-market backtest, with 70% fewer factors and a cost under $10. | One market, short historical backtest, no live trading. Empirical benchmark. |
| **Baek et al. (2025), "ResearchAgent", NAACL 2025.** [Paper](https://aclanthology.org/2025.naacl-long.342.pdf) | Literature and entity retrieval improve originality and innovativeness. The paper uses both model-based and human evaluation; agreement varies by dimension. | Computer-science papers, small human study. Empirical, peer-reviewed. |
| **Wang et al. (2025), "Nova".** [arXiv](https://arxiv.org/html/2410.14255) | Iterative planning and retrieval produced 3.4× more unique novel ideas and at least 2.5× more top-rated ideas over 170 seed papers. | Computer-science ideas; "unique novel" is author-defined. Empirical preprint. |
| **Ueda et al. (2025), "Exploring the Design of Multi-Agent LLM Dialogues for Research Ideation", SIGDIAL 2025.** [Paper](https://aclanthology.org/2025.sigdial-1.26/) | More agents, deeper interaction and persona heterogeneity increase diversity; critic-side diversity improves feasibility. Gains peak around three critics and three iterations, then diminish. | Ideation benchmark, partly model-based evaluation. Empirical, peer-reviewed. |
| **"The Coin Flip Judge?", ACL 2026; "LLMs instead of Human Judges?", ACL 2025.** [Judge paper](https://aclanthology.org/2026.groundlm-1.64/), [JudgeBench](https://aclanthology.org/2025.acl-short.20.pdf) | Pairwise verdicts flipped on 11–14% of identical re-runs; order bias affected 21–41% of comparisons; about 11 trials were needed to stabilise a verdict. Agreement with humans varies widely by task. | General NLP tasks, not economic hypotheses. Empirical, peer-reviewed. |
| **"Tracing the Influence of Retrieved Literature on Scientific Ideation in LLMs", arXiv:2610.39060 (2026).** [Paper](https://arxiv.org/html/2610.39060v2) | Retrieved literature broadens directions more than it improves average quality or novelty. Models rely on a few papers; attribution varies with presentation position. | Preprint, controlled protocol, not economics. Empirical preprint. |

**The central result.** The ideation–execution gap is the strongest reason to change Scout's quality signal. A pre-execution rating is not a proxy for research value. The gap is largest for LLM ideas, which are exactly the objects Scout produces. This does not mean the ideas are worthless. It means the evaluation must include a measurement or execution step.

**The architecture result.** Co-Scientist shows a workable pattern: generate many, cluster for diversity, critique, compare in pairs, evolve the best, synthesise. Research OS can use the pattern at a much smaller scale. The Elo caveat matters: a model-judged tournament is a selection aid, not ground truth. The AI Scientist result adds a second caution: automation is strongest where a fast verifier exists, and novelty assessment is the weak link.

**The breadth result.** Retrieval and multi-agent dialogue improve diversity and sometimes feasibility. The gains are real but modest, and they diminish. A small design is better justified than a seven- or eight-call default. The retrieved-literature study warns that breadth can concentrate on a few sources.

**The measurement result.** LLM judges are unstable and biased. A single-rater assistant evaluation, like the 17.9 vs 22.5 record, is not a stable measurement. Two independent human raters, randomised order and reported agreement are the minimum for a claim about hypothesis quality.

**Current models and prices.** Verified from official pages on 2026-12-09:

| Model | Release | Context / output | Price per 1M tokens | Published cutoff |
|---|---|---|---|---:|
| Claude Opus 5.5 | 2026-09-22 | 1M / 128K | $4 input, $20 output | June 2026 |
| GPT-6.1 Sol | current | 1.05M / 128K | $2 input, $10 output | 2026-04-30 |
| Gemini 4 Argon | 2026-10-13 | 1M unified / 65K default | $4/$20 from 2026-12-01; $2/$10 before | not stated in the cited page |

Sources: [Claude](https://platform.claude.com/docs/en/models/opus-5-5/overview), [OpenAI](https://developers.openai.com/api/docs/models/gpt-6.1-sol), [Google](https://ai.google.dev/gemini-api/docs/latest-model). The repo's model names are real. The Gemini example price in `automation_v001.md` ($2/$10, as of 2026-10-24) expired on 2026-11-30. Any plan that still carries it must be re-priced or refused. Claude and GPT publish 2026 cutoffs, so a "historical" holdout before 2026 is not unseen to the model. The batch `knowledge_cutoff` does not change that.

**What the external evidence does not establish.** It does not show that these results transfer to economic hypotheses with documentary data. It does not identify the best model or multi-agent design for Research OS. It does not show that more agents, retrieval or compute will produce a measurable gain here. It does not make a model-generated novelty score trustworthy.

## 6. Disposition of the existing architecture

- **Retain:** the strict card schema, lane separation, immutable hash-chained archive, human `READY` and feasibility, preserved source stops, and advisory-only critics. These are the strongest existing decisions.
- **Redesign:** the generation loop. Replace the one-shot memory-free default with a two-stage, memory-aware, measurement-first batch.
- **Simplify:** the workflow and evaluation stack, the critic dimensions, and the per-scan approval.
- **Replace:** single-rater, pre-execution scoring as evidence.
- **Defer:** multi-agent ideation, a model portfolio comparison and adaptive prioritisation.

## 7. Alternatives

| Design | Expected benefit | Cost and risk | Evidence | Verdict |
|---|---|---|---|---|
| A. Current: one memory-free FORGE call, 2–4 cards, per-scan approval | Cheap, independent, auditable | Low throughput; repeated modes; weak feasibility | Internal comparison and novelty map | **OPTIMISE**, not default |
| B. Two-stage: diverge 6–8, then measure and narrow to 2–4 | Targets the weakest criteria; fewer wasted reviews | Two calls; stage 2 may anchor on stage 1 | Co-Scientist; ideation-execution gap | **P0 candidate** |
| C. Memory-aware `FORGE-M`, separate arm | Fewer repeats; better feasibility | Anchoring; reduced independence | Baseline confound; RD-Agent | **P0/P1** |
| D. Retrieval-first generation | Grounding, novelty check, source hints | Licensing; concentration; contamination | ResearchAgent; Nova | **P1** |
| E. 3 ideators + 3 critics + synthesiser | More diversity; better feasibility | 7–8 calls; coordination; review burden | Ueda et al. | **P2**, after B/C |
| F. Large agentic system | Highest breadth ceiling | High compute; circular Elo; hard to audit | Co-Scientist | **DEFER** |
| G. Fine-tuned generator | Possible domain fit | No outcome data; overfitting | None in repo | **DEFER** |
| H. Keep generator, replace evaluation | Cleaner measurement of any change | Does not fix feasibility alone | Si et al.; judge evidence | **P0 alongside B** |

The best choice is **B + C + H**: widen generation, add a memory-and-measurement pass, and evaluate on execution-linked human outcomes. D is secondary. E and F wait until B and C are measured.

## 8. Recommendations

Priorities: **P0** before the first major campaign; **P1** before or during initial validation; **P2** after initial results; **P3** longer term.

| ID | Disposition | Priority | Recommendation | Validation |
|---|---|---|---|---|
| REC-SCOUT-01 | OPTIMISE | P0 | Two-stage batch: diverge to 6–8 raw candidates, then a separate measurement pass selects 2–4 full cards. One owner approval binds the batch. | Share passing a 60–90 minute measurement check; compare with matched single-stage batches. |
| REC-SCOUT-02 | EXTEND | P0 | Add a versioned `FORGE-M` lane with a compact archive brief: closed classes, exact verdicts, nearest cards, recurring blockers. Keep `FORGE` as the control. | Paired comparison on distinct mechanisms, measurement pass rate and repeat rate. |
| REC-SCOUT-03 | REPLACE | P0 | Retire single-rater 1–5 scoring as evidence. Use a pre-registered, blinded, two-rater protocol with paired comparisons and an execution-linked endpoint. | Inter-rater agreement; measurement pass rate; replication. |
| REC-SCOUT-04 | EXTEND | P0 | Record the model's published cutoff separately from the batch cutoff. Add an external novelty check before `READY`. | Audit of `READY` cards; count of known mechanisms found externally. |
| REC-SCOUT-05 | SIMPLIFY | P1 | Consolidate the overlapping workflows and evaluation protocols into one versioned harness for new work. Freeze the historical artifacts. | One path to run, one report format, one approval model. |
| REC-SCOUT-06 | OPTIMISE | P1 | Make `next_step` a mandatory measurement plan: source route, field, join key, window, expected N, failure mode and analyst-hour range. | Share of cards with a complete, human-accepted plan. |
| REC-SCOUT-07 | EXTEND | P1 | Add bounded literature and document retrieval with exact query logs, source timestamps and concentration checks. | Human novelty labels with and without retrieval; source concentration. |
| REC-SCOUT-08 | OPTIMISE | P1 | Measure diversity at the mechanism level: embedding clusters, human clustering, a per-family quota, and distinct mechanisms rather than labels. | Distinct mechanisms per 20 cards; duplicate rate; concentration index. |
| REC-SCOUT-09 | DEFER | P2 | Run a small blinded model comparison: Opus 5.5 vs GPT-6.1 Sol vs Gemini 4 Argon on the same prompt, seeds and budget. | Measurement pass rate; cost per measurement-ready card. |
| REC-SCOUT-10 | DEFER | P2 | Test the 3-ideator / 3-critic / synthesiser design only after B and C are measured. | Same endpoints as REC-SCOUT-01; cost per accepted card. |
| REC-SCOUT-11 | DEFER | P2 | Add adaptive prioritisation only after at least 100 measured outcomes. Start with a family-level pass-rate prior, not a bandit. | Calibration of predicted vs observed pass rates. |
| REC-SCOUT-12 | KEEP | P0 | Keep the strict schema, lane separation, immutable archive, human `READY`, source stops and advisory-only critics. | Existing tests and audit records. |
| REC-SCOUT-13 | REMOVE | P3 | Remove the Antigravity consumer path from active code paths; keep the historical refusal record. | No active references; historical tests pass. |

**REC-SCOUT-01: widen, then measure.** The current batch asks one model call for 2–4 complete cards. That forces divergence, feasibility and formatting into one pass. The result is predictable: interesting mechanisms with thin measurement plans. Stage 1 should ask for 6–8 raw mechanisms with only a title, transmission chain and candidate predictor/outcome. Stage 2 receives those, the archive brief and a source catalogue, rejects the ones with no plausible route, and writes 2–4 full cards with a measurement plan. The batch is still one approval and one archive. The stage-2 call is a generation, so it must be counted and costed. The risk is anchoring: stage 2 may rationalise a weak stage-1 idea. Mitigate with an explicit reject option, a fixed maximum of 4 final cards, and a measured reject rate. If stage 2 rejects almost nothing, it is not a filter.

**REC-SCOUT-02: memory as a separate arm.** The baseline's advantage is confounded, but the confound is informative: it had the archive and was told to avoid repeats. FORGE deliberately lacks the archive and an explicit closed-mechanism list. That is a defensible control, not a defensible production default. Add `FORGE-M` as a new versioned lane. It receives closed classes with the exact verdict, nearest prior cards and why they failed, recurring blockers, and a family quota or exclusion list. Do not change `FORGE`. Run both. If `FORGE-M` reduces repeats but also reduces novelty, the owner can choose a mix, such as 70% `FORGE-M` and 30% `FORGE` for exploration. That is a policy decision, not a code default. The scientific risk is anchoring. The mitigation is the separate arm, the cutoff, and human mechanism clustering. The brief must not contain any card from the current batch.

**REC-SCOUT-03: evaluate after a measurement attempt.** Define a **measurement-ready card** as one where a reviewer, within 60–90 minutes, can name the exact source and field; name the join key and population; state the window and expected number of observations; find at least one accessible record or a precise access stop; and state the cheapest observation that would weaken the mechanism. This endpoint is objective, cheap and directly relevant to the Anvil. Use two independent raters, randomised order, and a forced pairwise choice when two cards are compared. Report agreement. Do not let the assistant score its own output. If an LLM judge is used for triage, report its agreement with the human raters and never use it as the primary endpoint.

## 9. Evaluation design and power

The owner's immediate goal is about 100 controlled experiments. Scout should be evaluated on whether it produces cards that can enter those experiments, not on whether its prose is novel.

**Primary endpoint:** measurement-ready rate, judged by two independent reviewers blind to the generation arm.

**Secondary endpoints:** distinct mechanisms per 20 cards after human clustering; external novelty and closest prior work; analyst minutes per measurement-ready card; repeat rate against the archive and campaign; cost per measurement-ready card; downstream conversion to a frozen Crucible plan and to a non-null result. The last is the only endpoint that connects Scout to research value.

**Design:** arms (A) current `FORGE`; (B) `FORGE` + two-stage measurement pass; (C) `FORGE-M` + two-stage pass; optionally (D) `FORGE` + retrieval. Use 20 independent batches per arm, 2 final cards per batch = 40 cards per arm. Each batch uses a fresh context and the same frozen cutoff. Use two independent human reviewers per card, blinded to arm and to each other, with randomised order. Pre-register the endpoint and analysis. Analyse with a paired bootstrap by batch, because cards within a batch are dependent. Do not report a p-value from 24 cards as definitive.

**Power:** for a two-proportion comparison, 40 cards per arm can detect only a large difference (roughly 30–40 percentage points). A 20-point difference (for example 30% vs 50%) needs about 80 cards per arm at 80% power and alpha 0.05. For a continuous score, a standardised difference of 0.5 needs about 64 per arm. Either accept a large-effect pilot or budget 80 per arm for a definitive answer.

**Cost:** generation is not the constraint. At 2,000 output tokens per card, 80 cards cost about 160k output tokens, a few dollars at current list prices. The binding cost is human review: 80 cards × 2 reviewers × 3 minutes is about 8 hours per arm, before measurement checks. This is why the funnel should generate wide and spend human time narrow.

**Ablations:** one stage vs two; `FORGE` vs `FORGE-M`; no retrieval vs bounded retrieval; one rater vs two raters; pre-execution score vs measurement-ready rate as predictors of downstream Crucible success. The last is the most valuable, because it tests whether Scout's own quality signal is useful.

**Do not measure:** a composite "idea score"; the assistant's own rating as the primary endpoint; a model or prompt "win" from a synthetic fixture or one batch; a failed source route as a failed mechanism.

## 10. Uncertainties and what I could not verify

1. **The private comparison is not reproducible from a clean clone.** I could read the items, scores and key, but I could not verify that the 44 items are the complete campaign output, that the baseline items were written without seeing the Research OS cards, or that the key was sealed before scoring beyond the record's own statement.
2. **The same-author bias is unquantified.** A second rater could shrink, preserve or reverse the gap. The sub-scores for measurement and source feasibility are more credible than the total, but they are still one rater.
3. **The model's live identity is not established for every provider.** Codex may report `REQUESTED_ONLY`; the repo treats that as a fault unless the owner accepts it. The Claude runner checks the reported model, but a canonical ID is not an immutable weights pin.
4. **The effect of memory on anchoring is unknown.** No `FORGE-M` run exists. The expected benefit is an inference from the baseline confound and RD-Agent's knowledge forest, not a measured result in this repo.
5. **The effect of retrieval on economic hypothesis quality is unknown.** ResearchAgent and Nova study computer-science ideas. A bounded pilot is needed.
6. **The cost of human review is not recorded for the comparison.** The record has scores but not minutes. The handoff-per-hour metric is unavailable.
7. **Current prices are list prices.** Actual subscription charges, thinking tokens and provider request counts remain `UNKNOWN` in the runner accounting. The Gemini example price is stale after 2026-11-30.
8. **Critic calibration is not established.** The protocol is proposed, not run. No human anchors exist. The critic's agreement with a human reviewer is unknown.
9. **Downstream conversion is unmeasured.** I found no completed, real Scout→Crucible→Whetstone→Temper chain in the tracked record; the loop is offline and synthetic. The value of a measurement-ready card is a hypothesis, not a demonstrated result.
10. **The "100 experiments" target is not defined in the Scout documents.** I assumed 100 controlled investigations with frozen specifications, not 100 generated cards. If the owner means 100 cards, the throughput and evaluation design change.

## 11. Bottom line

Scout's strongest assets are its records, its schema, its lane separation and its refusal to grant authority to a model. Its weakest asset is the generation loop: one memory-free call, a small card budget, a per-scan approval, and a single-rater pre-execution score.

The 17.9 vs 22.5 comparison is not clean enough to prove that Research OS generates worse ideas. It is clean enough to show where the pool was weak: measurement, source feasibility and diversity. External research agrees that these are the common failure modes of LLM ideation, and that pre-execution ratings are a poor guide to execution value.

The highest-value change is not a bigger model or a larger agent swarm. It is a **two-stage, memory-aware, measurement-first Scout**, evaluated on whether its cards can enter a real investigation. That change is cheap to test, consistent with the repository's scientific rules, and directly serves the first 100-experiment campaign.

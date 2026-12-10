# Jev, Armoury and accumulated research knowledge

**Research review for Research OS. 2026-12-09. READ-ONLY REVIEW; NO CODE OR DECISION CHANGED.**

Baseline: commit `d5228607da0ae7f410a7440422db62aa6b680ef7` (2026-12-09), plus uncommitted work in the tree from the concurrent hardening agent (`whetstone_v1`, `crucible_v1`, `temper_v1`, `loop_v1`, `artifact_v1/runtime.py`). None of that concurrent work changes the files reviewed here, except `loop_v1/runner.py`, which is inspected at its working-tree state.

## 1. Scope and repository evidence

Files read in full or in part:

- `docs/research_os.md`, `docs/jev_navigation_v001.md`, `docs/armoury_v001.md`, `docs/loop_v001.md`, `docs/open_source_landscape_v001.md`.
- `docs/opportunity_scout/jev_post_generation_readiness_v001.md`.
- `docs/strategy/graph_pilot_r3_results.md`, `docs/strategy/graph_pilot_r4_pause_recommendation_v001.md`, `docs/strategy/graph/research_memory_catalogue_v002.json`.
- `src/research/jev_navigation_v1/navigation.py`, `contracts.py`; `src/research/armoury_v1/memory.py`, `__init__.py`; `src/research/loop_v1/runner.py` (Armoury and Jev sections); `src/research/search_v1/controller.py` (Armoury section); `src/research/opportunity_scout/post_generation/` (file list and function map).
- Tests: `tests/test_jev_navigation_v1.py` (459 lines), `tests/test_armoury_v1.py` (53 lines).

Code size: Jev navigation 675 lines, Armoury 224, Graph 7,567, Loop 877, post-generation 353. The Graph is about 34 times the size of the memory component it feeds.

## 2. Verified current state

### 2.1 Jev

Jev V001 is three offline task builders, not a service. `prepare` pins an input manifest, its artifacts, the question set and the code that will read them. `import-response` accepts only a `SYNTHETIC_SCRIPTED_NOT_JEV` response. `report` orders the supplied records. There is no HTTP client, provider SDK, credential reader or model selection in the package (verified by import list and by `contracts.py`).

The three tasks do the following:

| Task | What it actually computes | What it can change |
| --- | --- | --- |
| `EVIDENCE_PROSPECTOR` | Keyword overlap over supplied excerpts, plus optional scripted yes/no/unsure answers used as a ranking tiebreak | Nothing. It returns an inspection queue with citations. |
| `MEMORY_NAVIGATOR` | Calls `graph.build(ledgers=[], catalogue_path=...)` and `operators.search` over the **catalogue only**. The catalogue holds 7 historical investigations (`HIST-F01`, `HIST-SH09`, `HIST-EF06`, `HIST-EF03`, `HIST-F19`, `HIST-F09`, `HIST-F03`). | Nothing. Historical verdicts are reproduced verbatim with their original scope. |
| `WORKFLOW_NAVIGATOR` | Reuses `discovery.review.checklist`, `config/operational_pauses.json`, supplied stop citations and a replayed ledger; an explicit stop always outranks other findings | Nothing. It returns the same deterministic blocker Discovery already reports. |

Three limits matter more than the design:

1. **The memory navigator cannot see current research.** It calls `P.build(ledgers=[], ...)`, so it reads no Discovery ledger. Scout archives, campaign outcomes and every experiment after the catalogue's seven entries are invisible to it. The "memory" is a hand-built catalogue of seven old investigations with cited quotes. That is a valuable curated index, but it is not accumulated research knowledge.
2. **The evidence prospector has never seen a real model answer.** The only import path refuses anything but a synthetic scripted response. The live path needs a separate adapter, owner approval, payload approval and a model pin that is unresolved (the repo records `jev-1.13.0`; the public docs' examples use other names). Cost is `UNKNOWN`.
3. **Nothing consumes the report.** In the loop, `_jev()` builds an `EVIDENCE_PROSPECTOR` input from short failure strings ("Experiment X ended at Y with Z. The next rule is W."), runs the offline baseline and stores `jev/report.json` in the summary. The loop never reads it, and the "documents" are loop metadata, not evidence. The output is a decoration that could be mistaken for evidence gathering.

The documentation is honest about the absence of authority (`authorises: []`). It is less clear that the component currently produces no decision-relevant output at all.

### 2.2 Armoury

Armoury is a hash-chained JSONL log of stage outcomes. Each entry has `hypothesis_id`, `stage`, `classification`, `result_sha256`, a free-text `lesson` (≤2,000 characters), tags, and `actor_class` in `{AGENT_SUMMARY, SYSTEM_DERIVED}`. Reads verify the sequence, the previous-hash link and the entry hash; a corrupt chain refuses the whole read. Writes use an exclusive `.lock`.

Verified consumption:

- `search_v1` writes an `ARMOURY_BRIEF` event with `prior_count` and prior hashes before each hypothesis. It does not use the brief to change the hypothesis or its stages.
- `loop_v1` records `record["prior"]` per experiment and writes every stage result. It does not use prior outcomes to choose the next model, portfolio or cost variant. That choice is a fixed enumeration order.
- No code reads Armoury to alter a plan, a threshold, a model list or a hypothesis.

So Armoury is, in practice, a write-only audit log with a query command. That is a legitimate narrow role, but the documentation's phrase "research memory" invites a stronger expectation than the code meets.

Two implementation findings:

- **`brief()` ignores its `hypothesis_id` argument.** `Memory.brief(hypothesis_id, tags=...)` calls `query(tags=tags, limit=200)` and filters only on classification. It returns every prior failure that matches the tags, regardless of hypothesis. The docstring says "prior outcomes that may inform a new attempt"; the help text and the `search_v1` event imply a per-hypothesis history. This is a documentation–implementation gap, not a security issue, but it makes the "prior_count" in the journal ambiguous.
- **The native investigation ID is overwritten.** `from_result()` sets `hypothesis_id` to the Crucible/Whetstone/Temper `investigation_id`; the loop then sets `value["hypothesis_id"] = exp_id`. The link to the native stage ID survives only through `result_sha256`. Traceability from campaign experiment to native result is therefore indirect.

### 2.3 Graph

The Graph is a deterministic, read-only projection over Discovery ledgers, with a catalogue of 7 cited investigations. R3 closed INCONCLUSIVE: all 10 connections produced by graph operators were judged trivial, all 10 confirmed connections came from analyst reading, and the comparison was potentially unblinded and AI-assisted. R4 is NOT_RUN and the pause recommendation is not adopted. The useful, durable part is the **catalogue with exact quotes and hashes**, not the operator layer.

### 2.4 Jev shadow critic

`post_generation/` still contains the retired shadow-review machinery: label packets, response import, agreement and Brier comparison. It is fixture-tested and never live. It is a separate, heavy path (353 lines plus frozen Scout contracts) for a comparison that the owner has already retired from the active role. It should stay frozen; it should not be resourced.

## 3. Gap to the product vision

The vision is a system where "research knowledge should accumulate over repeated campaigns" and where failures inform later hypothesis generation. The verified position is:

| Intended | Actual |
| --- | --- |
| One institutional memory across campaigns | Each Search or Loop run writes its own `armoury.jsonl` under its output directory. Search accepts `--armoury`, but the default is per-run. Cross-campaign accumulation needs the operator to pass the same path by hand. |
| Failures change the next experiment | The loop changes variants only by declared enumeration. Armoury is recorded, not consulted. |
| Memory informs Scout generation | Scout's FORGE lane is deliberately seedless and memory-free. No retrieval call exists in the generation path reviewed here. |
| Retrieval finds relevant prior work | Substring/tag matching only, over one flat lesson string. No stemming, synonyms or ranking by relevance; no requirement or mechanism fields. |
| Distinguish evidence from opinion | Good: the banner, `actor_class` restriction and hash chain are real. But this protects a record that carries little structured content. |
| Learn which measurements are blocked | Blockers live in Discovery candidate versions and Graph catalogue findings, not in Armoury. Armoury stores a stage classification, not the measurement requirement that failed. |

The user-supplied historical comparison (Discovery Lab mean 17.9 versus independent 22.5; 4/24 versus 12/20 scoring 22+) is not recorded anywhere in this repository (searched for `17.9` and `22.5`: no match). It should be treated as an external observation with unknown sampling and label quality. Even so, it is consistent with the structural gap above: the generator has no access to what the system already learned.

## 4. External research

### 4.1 Memory architectures

| Source | Date | Finding | Relevance | Limitation | Type |
| --- | --- | --- | --- | --- | --- |
| Packer et al., *MemGPT: Towards LLMs as Operating Systems*, [arXiv:2310.08560](https://arxiv.org/abs/2310.08560) | 2023-10 | Tiered main/external memory with self-directed paging; fixed context is treated as a managed resource | Supports separating a small working set from a large cold store; the loop currently has no working-set concept | Evaluated on conversational/document tasks, not scientific research; no economic validity | Empirical (benchmark) plus design |
| Xu et al., *A-MEM: Agentic Memory for LLM Agents*, [arXiv:2502.12110](https://arxiv.org/abs/2502.12110), NeurIPS 2025 | 2025-02 (rev. 2025-10) | Atomic notes with structured attributes, embedding links, and memory evolution; gains over MemGPT/LoCoMo on multi-hop tasks | Supports adding typed attributes and links to each memory record rather than one lesson string | Evaluated on LoCoMo and DialSim; small benchmarks; structure generated by an LLM; no research-task evidence | Empirical, limited |
| Park et al., *Generative Agents*, [DOI 10.1145/3586183.3606763](https://dl.acm.org/doi/fullHtml/10.1145/3586183.3606763), UIST 2023 | 2023-10 | Retrieval score combines recency, importance and relevance, each normalised, equal weights; recency is exponential decay | A directly usable, deterministic ranking rule for research memory: recency, prior failure severity, textual/requirement relevance | Simulation of social behaviour, not research; weights are hand-set and untuned | Empirical (simulation) |
| Edge et al., *From Local to Global: A Graph RAG Approach to Query-Focused Summarization*, [arXiv:2404.16130](https://arxiv.org/abs/2404.16130) | 2024-04 | Graph indexing plus community summaries answers corpus-level questions that passage retrieval misses | Justifies keeping the Graph as a derived index for "what have we tried" questions, not as a discovery operator | Costly indexing; summarisation quality is the product; not evidence about economic connections | Engineering plus empirical |
| Thakur et al., *BEIR*, [arXiv:2104.08663](https://arxiv.org/abs/2104.08663), NeurIPS D&B 2021 | 2021-04 | 18 datasets, 9 task types; lexical BM25 is a strong zero-shot baseline; dense models generalise unevenly | The current substring search is weaker than BM25; BM25 is a cheap, defensible upgrade and must be measured on a labelled set | General web/biomedical corpora, not internal research records | Empirical benchmark |

### 4.2 Evaluation and judgement

| Source | Date | Finding | Relevance | Limitation | Type |
| --- | --- | --- | --- | --- | --- |
| Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*, [arXiv:2306.05685](https://arxiv.org/abs/2306.05685), NeurIPS 2023 | 2023-06 | Strong judges reach >80% agreement with humans, but show position, verbosity and self-enhancement bias | Any model-ranked memory or hypothesis review needs position-swapped, blinded comparison; a single model score is not calibration | Chat preference, not scientific truth | Empirical |
| *Judging the Judges: position bias*, [arXiv:2406.07791](https://arxiv.org/abs/2406.07791) | 2024-06 | 15 judges, >150k comparisons; position bias varies by judge and task and is not random | Reinforces: do not let one model order the research queue without a deterministic baseline and human labels | Exploratory; benchmark tasks only | Empirical |
| Wadden et al., *Fact or Fiction: Verifying Scientific Claims* (SciFact), [ACL Anthology](https://aclanthology.org/2020.emnlp-main.609.pdf) | 2020-10 | Claim verification needs retrieved evidence plus rationale, not a bare label | Supports storing claim–evidence links in memory, with the exact cited sentence | 1.4k claims; scientific abstracts, not finance | Empirical dataset |

### 4.3 Value of negative results

| Source | Date | Finding | Relevance | Limitation | Type |
| --- | --- | --- | --- | --- | --- |
| Turner et al., *Non-publication of large randomized clinical trials*, [BMJ 2013;347:f6104](https://www.bmj.com/content/347/bmj.f6104) | 2013-10 | 23% of large registered trials were neither published nor had registry results a median of 60 months after completion | Direct evidence that unlogged negative results are lost; a research memory must capture failures by default | Clinical trials; different incentive structure | Empirical |
| Hopewell et al., *Publication bias and outcome reporting bias*, [PLoS One 2008;3:e3081](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0003081) | 2008-08 | Significant outcomes had 2.2–4.7× higher odds of being fully reported; 40–62% of trials changed, introduced or omitted a primary outcome | Warns that a memory built from successes alone is biased; capture pre-declared outcomes and deviations | Review of clinical studies | Empirical review |
| Tian et al., *Exploring the scientific impact of negative results*, [J. Informetrics 18(1):101481](https://www.sciencedirect.com/science/article/pii/S1751157723001062) | 2024-02 | Negative results received 38.6% fewer citations after controls | Negative knowledge is under-used even when published; a private memory can correct this | Citation counts are a proxy for use | Empirical |
| *Improving reporting and use of trial results in registries*, [J. Clin. Epidemiol. 2025](https://www.jclinepi.com/article/S0895-4356(25)00234-3/fulltext) | 2025-10 | Only 17% of 201,265 RCTs posted any registry result; users cite mistrust and difficulty locating results | A memory that is hard to query will not be used, regardless of its contents | Survey and registry audit | Empirical |

## 5. Alternatives compared

| Option | Benefit | Cost | Risk | Verdict |
| --- | --- | --- | --- | --- |
| Keep Jev as built, activate TypeSafe | Structured yes/no evidence questions; vendor confidence | New adapter, approval, unresolved model pin, unknown cost | Adds a provider dependency with no measured benefit; LLM judge bias | Reject for now |
| Remove Jev entirely | Less code, fewer concepts | Loses the pinned-citation inspection queue and stop precedence, which are genuinely useful | Deletes a tested offline tool that costs nothing at rest | Too strong |
| **Simplify Jev to deterministic navigation** | Keeps citation checking, blocker precedence and catalogue retrieval; removes provider-shaped ceremony | Small refactor; retire docs | Needs an owner decision to change a frozen component | **Recommended** |
| Keep Armoury as a free-text log | Cheap, tamper-evident | Cannot answer "which measurement blocked us" or "what did we try in this mechanism family" | Repeats work; weak learning | Insufficient |
| **Extend Armoury into typed campaign memory** | Queryable failures, lineage, blockers, trial counts | Schema work, migration of future entries only | Schema churn; must not rewrite old entries | **Recommended** |
| Build a new vector database | Semantic recall | New dependency, index drift, no labelled evaluation | Second authority; unmeasured | Defer |
| Invest further in Graph operators | Potential cross-domain analogies | 7.5k lines already; R3 found operator links trivial | Repeats a demonstrated weak result | Defer |

## 6. Recommendations

### REC-MEM-1 — One campaign-level memory ledger. **EXTEND, P0**

Today each Search/Loop run writes `out/armoury.jsonl`. Make the campaign memory an explicit input, not a per-run default: `--memory <path>` required for a campaign, with the path and head hash recorded in the manifest and summary. Append-only, same hash chain and lock rules. Do not migrate or rewrite old files; new campaigns opt in.

*Why:* cross-campaign accumulation is the stated vision and is currently optional and invisible. *Benefit:* every experiment is retrievable by later runs. *Cost:* small CLI and preflight change. *Risk:* a shared file becomes a contention point; keep the existing lock and single-writer rule. *Validation:* two sequential runs with the same memory; the second must show `prior_count > 0` and the journal must name the entries used.

### REC-MEM-2 — Typed memory records. **EXTEND, P0**

Replace the single free-text `lesson` with a record that keeps the lesson but adds deterministic fields:

```json
{
  "hypothesis": {"id": "...", "version": 1, "mechanism": "...", "predictor": "...",
                 "outcome": "...", "population": "...", "horizon": "..."},
  "stage": "CRUCIBLE|WHETSTONE|TEMPER|CAMPAIGN",
  "classification": "SUPPORTED_ASSOCIATION|NOT_SUPPORTED|...",
  "failure_class": ["SOURCE_UNAVAILABLE","MEASUREMENT_UNIT","IDENTITY_JOIN",
                    "PUBLIC_TIME","STATISTICAL_POWER","NO_INCREMENTAL_SKILL",
                    "COST_TURNOVER","SELECTION_OVERFITTING","EXECUTION_LIQUIDITY"],
  "measurement_blockers": ["distinctive_predictor","meaning_and_units","..."],
  "config": {"model": "...", "portfolio": "...", "cost": "...", "trial_count": 0},
  "result_sha256": "...", "native_id": "...", "parent": "...",
  "tags": ["..."], "lesson": "<= 2000 chars"
}
```

`failure_class` is derived by a fixed table from stage + classification + recorded reason code. No model. Old entries remain valid under their version.

*Why:* a stage label alone cannot answer "which class of failure keeps recurring". *Benefit:* targeted reuse and honest trial accounting. *Cost:* schema and writer changes; tests. *Risk:* a wrong mapping becomes a false lesson; keep the raw classification beside it. *Validation:* replay a synthetic campaign and query every failure class deterministically.

### REC-MEM-3 — Fix `brief()` semantics and keep the native ID. **OPTIMISE, P0**

Filter by hypothesis fingerprint and lineage, not only tags; keep `hypothesis_id` for the campaign seed and add `native_id` for the stage result. The current overwrite loses the link from campaign experiment to native investigation.

*Validation:* a unit test where two hypotheses share a tag but only one has prior failures; `brief()` must return one.

### REC-MEM-4 — One retrieval interface for Scout, Search and Loop. **CONSOLIDATE, P0**

Expose `memory.query(subject, budget) -> [record]` with a declared, deterministic ranking:

1. exact mechanism/predictor/outcome fingerprint match;
2. shared measurement requirement (M) blocker;
3. BM25 over lesson and mechanism text;
4. recency decay, as in Generative Agents.

Return the score components, not just the order. Every consumer writes a `MEMORY_QUERY` event with the query hash, returned record hashes and ranks. That makes memory influence auditable and ablatable.

*Why:* three components each have their own partial retrieval (`Armoury.query`, Graph `operators.search`, Jev `memory`). *Benefit:* one tested path, one evaluation set. *Cost:* moderate. *Risk:* over-trust in ranking; keep caps and labels. *Validation:* labelled retrieval set of past investigations; report recall@10 and nDCG@10 against the current substring baseline.

### REC-MEM-5 — Intake duplicate and near-duplicate check. **EXTEND, P0**

Before a hypothesis enters Search or the Loop, run an exact fingerprint check (mechanism, predictor, outcome, population) and a lexical similarity check. Flag, never auto-reject. Record the nearest prior record and its hash.

*Why:* the vision depends on not repeating unproductive work; Armoury cannot currently detect a near-duplicate. *Benefit:* fewer wasted trials. *Cost:* low. *Risk:* false "duplicate" flags suppress a legitimate reformulation; require a human or recorded rule to proceed. *Validation:* precision/recall on a hand-labelled set of the retained 24 + 20 hypothesis pool; target ≥0.8 precision at the flag threshold.

### REC-MEM-6 — Simplify Jev to deterministic navigation; defer the provider. **SIMPLIFY / DEFER, P1**

Keep: the pinned input bundle, exact citation checking, the stop-precedence workflow query and the catalogue memory query. Fold them into a small `research.navigation` command that reads Discovery and the catalogue directly. Remove the provider-shaped `EVIDENCE_PROSPECTOR` scoring and the synthetic-response layer from the active path; keep the files frozen for history.

Do not activate TypeSafe for this purpose. The repo cannot verify model identity, has no calibration labels and records cost as `UNKNOWN`. The safe claim today is "structured inspection aid", not "research intelligence".

*Validation:* the simplified command must reproduce the three existing demo reports (evidence queue, SH09 memory record, EXP004 stop precedence) byte-for-byte on the fixtures.

### REC-MEM-7 — Remove Jev from the loop summary. **REMOVE, P0**

`_jev()` currently fabricates an evidence-prospector packet from failure strings and stores a report nobody reads. Delete the call from `loop_v1` and the `jev`/`jev_error` summary fields, or replace them with a clear `jev: NOT_RUN` marker. This removes a misleading artefact before 100 experiments make it look like evidence work.

*Why:* an evidence tool over its own summaries is not evidence. *Cost:* small. *Risk:* a summary schema change; version it. *Validation:* loop tests do not reference `jev`.

### REC-MEM-8 — Memory evaluation and ablation. **EXTEND, P1**

Build a frozen, human-labelled retrieval set from the existing record: for each of the 7 catalogue investigations and the completed EXP001–EXP007 records, label which prior records a researcher should inspect for a stated new question. Measure recall@k and nDCG@k for substring, BM25 and the hybrid ranker. Separately, run a bounded memory-on/memory-off comparison in a synthetic or retrospective loop and count repeated experiments, time to falsification and redundant source attempts.

*Why:* without labels, "better memory" is an opinion. *Benefit:* a defensible basis to keep or cut the component. *Cost:* analyst hours. *Risk:* small-sample, designer bias; keep labels sealed and report them.

### REC-MEM-9 — Failure taxonomy and cross-campaign synthesis. **EXTEND, P2**

Once REC-MEM-2 runs for a campaign, add a read-only report that groups failures by `failure_class`, mechanism family and measurement blocker. This is the input to Scout's next generation context and to the owner's campaign decisions. It must state counts, not causal claims.

### REC-MEM-10 — Graph: keep the catalogue, pause the operators. **DEFER, P1**

Do not build new graph operators of the `same-gap`/`revisit` type that R3 judged trivial. Keep the catalogue as cited memory and let the unified retrieval interface query it. Do not reactivate R4 without the owner decision the pause document already requires.

### REC-MEM-11 — Contradiction and evidence weighting. **DEFER, P3**

SciFact-style claim–evidence links would let memory flag a new claim that contradicts a recorded one. This is valuable only after typed records and retrieval evaluation exist. Do not build it now.

## 7. Direct answers

**Should Jev be kept, simplified or removed?** Simplify. The citation discipline and stop precedence are worth keeping; the provider-shaped layer and the synthetic ranking are not. Remove the loop's Jev call now. Defer any hosted activation until there is a labelled evaluation and an owner payload approval.

**What single retrieval interface should Scout and the loop use?** `memory.query(subject, budget)` over one append-only, typed campaign memory (REC-MEM-2/4), with deterministic ranking and a recorded query event. Scout uses it to inject prior failures and blockers into generation; the loop uses it to apply declared rules (skip an exact repeat, prefer an untried family, surface a known blocker). Neither may use a model score to choose the next experiment.

**What memory schema lets 100 experiments learn without repeating work?** The schema in REC-MEM-2, plus: one shared memory path, a stable hypothesis fingerprint, typed failure classes, measurement blockers, configuration and trial counts, native result IDs, lineage, and a query journal. With those, "have we tried this, what blocked it, and what did it cost" becomes a deterministic query. Without them, 100 experiments produce 300 lesson strings and little reusable knowledge.

## 8. Uncertainties

- The 17.9/22.5 hypothesis comparison is not in the repository. Its sampling, blinding and label quality are unknown; it is useful as motivation, not as evidence.
- The Jev/TypeSafe documentation is a vendor claim. No API call was made and no model identity, latency or cost was verified.
- Armoury's practical value to the owner is unmeasured. No usage record shows that `brief` or `query` is read before a real experiment.
- The Graph catalogue is hand-curated and non-authoritative; its seven investigations are not a representative sample of the research corpus.
- The proposed failure-class mapping is untested. It needs a dry run on existing results before it is trusted.
- The concurrent hardening agent may change `loop_v1` while this review is read. The findings here are for the working tree at the stated commit plus local changes.

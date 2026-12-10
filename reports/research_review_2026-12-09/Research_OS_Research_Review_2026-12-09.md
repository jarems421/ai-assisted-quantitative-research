# Research OS: research-led architecture and optimisation review

**2026-12-09. Read-only research package. No production code, contract, dataset or authority was changed.**

Baseline commit: `d5228607da0ae7f410a7440422db62aa6b680ef7`.

---

# Research OS: research-led architecture and optimisation review

**2026-12-09. READ-ONLY RESEARCH PACKAGE. NO PRODUCTION CODE, CONTRACT, DATASET OR AUTHORITY WAS CHANGED.**

Baseline commit: `d5228607da0ae7f410a7440422db62aa6b680ef7` ("Add the one-approval adaptive research loop", 2026-12-09 22:35:48 +0000).

The working tree also holds uncommitted work by the concurrent engineering agent: `artifact_v1/runtime.py`, changes to the Crucible, Whetstone, Temper and Loop runners, `phase3d/proof.py`, `AGENTS.md`, two test modules and `tests/offline_inventory.json`. Every report states which version it read. Where a claim depends on that staged work, the report says so.

No source acquisition, provider call, model call, training run, backtest on real data, order or experiment was started. The repository was treated as read-only. The only files written are in this package.

## What this package is

A research-led answer to one question:

> What is the most scientifically credible, intelligent, efficient and practically executable version of Research OS we can build, given what contemporary research and existing implementations have demonstrated?

It is not a bug list. It is a reconstruction of the product vision, a verified audit of the current system, six specialist research reports, an integration review, a disposition register, a target architecture, a prioritised backlog and an objective readiness test for the first ~100-experiment campaign.

## Package map

| File | Deliverable | Author |
| --- | --- | --- |
| `00_product_vision.md` | A. Product vision reconstruction | Lead |
| `01_scout_hypothesis_generation.md` | C. Scout and hypothesis generation | Agent A |
| `02_jev_armoury_memory.md` | C. Jev, Armoury, Graph and research memory | Agent I |
| `03_statistics_machine_learning.md` | C. Crucible and Whetstone | Agent E/F |
| `04_portfolio_orchestration.md` | C. Temper, PBO, Battle, Search, Pipeline, Loop | Agent G/H |
| `05_evidence_acquisition.md` | C. Quarry, sources, Discovery Lab, Anvil | Agent B/D |
| `06_architecture_usability.md` | C. Architecture, usability, efficiency | Agent K |
| `07_current_state_audit.md` | B. Verified current-state map | Lead |
| `08_integration_review.md` | Cross-component lifecycle and conflicts | Lead |
| `09_disposition_register.md` | D. Component dispositions | Lead |
| `10_target_architecture.md` | E. Research-backed target architecture | Lead |
| `11_optimisation_backlog.md` | F. Prioritised backlog | Lead |
| `12_research_quality_benchmarks.md` | Evaluation framework and ablations | Lead |
| `13_initial_campaign_readiness.md` | G. Objective readiness criteria | Lead |
| `14_executive_synthesis.md` | H. Executive synthesis | Lead |

## Coverage against the requested domains

| Requested domain | Report |
| --- | --- |
| A. Scout and hypothesis generation | `01` |
| B. Quarry and evidence acquisition | `05` |
| C. Jev and research intelligence | `02` |
| D. Forge, Anvil and investigation preparation | `05` (Anvil, Discovery, M) and `01` (Forge) |
| E. Crucible and statistical investigation | `03` |
| F. Whetstone and machine learning | `03` |
| G. Temper, PBO and portfolio research | `04` |
| H. Search, Pipeline and adaptive loop | `04` |
| I. Armoury, Graph and accumulated knowledge | `02` |
| J. Battle and forward validation | `04` (integrity) and `14` (evidence standard) |
| K. Architecture, usability and efficiency | `06` |

## How the work was done

1. Reconstructed the vision from `README.md`, `docs/research_os.md`, `docs/strategy/forging_an_edge_roadmap.md`, `docs/acceleration/master_plan.md`, the frozen owner decisions and seven completed or abandoned experiment records.
2. Read the actual implementation of every live component. Documentation claims were checked against code; where they disagree, the report names the conflict.
3. Delegated six specialist reports. Each agent read the relevant code and documents, performed external research from primary sources and wrote its own report with citations, limits and P-items.
4. Verified the most consequential technical claims myself: the deflated-Sharpe formula, the loop's PBO matrix construction, the cost-variant search, the LIVE refusal, Armoury `brief()`, Jev's ledger input, Scout's batch limits, and the repository counts.
5. Wrote the cross-cutting deliverables and resolved conflicts between specialist recommendations in favour of the whole system, not the local component.

## Evidence labels used throughout

- **Verified**: I read the code or ran a harmless read-only command and saw it.
- **Recorded**: a retained repository record states it; it may be private or unreproducible from a clean clone.
- **Reported**: a specialist agent found it and cited it. Not independently re-run by the lead.
- **Proposed**: a recommendation. No implementation exists.

## Priority key

- **P0**: necessary before the first ~100-experiment campaign.
- **P1**: high value before or during initial validation.
- **P2**: valuable after initial results.
- **P3**: longer term or speculative.

## The shortest version

Research OS has built a credible **provenance and refusal spine** and almost none of a **research factory**. The next version should stop adding governance layers and build four things: one point-in-time data plane, correct inference under selection, a measurement-first Scout, and one conductor with an active memory. Everything else can wait. See `14_executive_synthesis.md`.


---

# A. Product vision reconstruction

**2026-12-09. Reconstruction from the governing documents, owner decisions and completed experiment records. Where documents conflict, the conflict is named rather than resolved silently.**

## 1. What Research OS is trying to become

Research OS is an **evidence-first research operating system for investment hypotheses**. It turns an unusual economic observation into a reproducible, independently evaluated research result. It is not a trading system, a backtest platform or an AI that invents strategies. The owner states this directly in `docs/acceleration/owner_plan_2026-10-12.md`: "This is not a toy backtester and not an 'AI generates trading strategies' project."

The product has three layers:

1. **A research method.** Discovery → evidence and researchability → economic investigation → predictive signal → cost-aware portfolio evaluation → forward observation. Each step answers a different question and has different evidence requirements.
2. **A scientific control system.** Frozen questions, hash-bound inputs, write-once results, counted trials, explicit uncertainty, preserved negative results and human authority at defined gates.
3. **An accumulating research memory.** Hypotheses, sources, failures, blockers and outcomes should make the next investigation cheaper and better.

The differentiator is not model sophistication. It is the claim that **most quantitative research fails before modelling**: the predictor cannot be measured, the outcome is not independent, the join is invalid, the source is not available at the historical time, or the exposure is immaterial. Research OS puts that failure first, records it precisely and refuses to dress it up as an alpha result.

## 2. The intended lifecycle

| Stage | Question | Evidence standard | Authority |
| --- | --- | --- | --- |
| **Forge (Scout)** | Is there an unusual, economically grounded relationship worth investigating? | Proposal card with mechanism, predictor, outcome, units, falsifier, uncertainty, source route | Human `READY`; critics advisory |
| **Anvil / Discovery Lab** | Can we identify the object, measure it and join it to an independent outcome? | Frozen claim, four clocks, units, population, omissions, mechanical blockers, human M review | Human M review for documentary claims |
| **Crucible** | Is there an association, and does it survive competing explanations? | Frozen specification, one estimator, declared inference, diagnostics, placebo, power | Association only; no causal claim |
| **Whetstone** | Was incremental predictive information available before the outcome? | Explicit folds, embargo, train-only fitting, strong baseline, rank IC with uncertainty | Predictive association only |
| **Temper** | Does it survive costs, turnover and portfolio construction? | Frozen backtest, net returns, costs, borrow, deflated Sharpe, PBO over compared configurations | Historical simulation only; no forecast |
| **Battle** | Does the frozen forecast hold as genuinely new information arrives? | Pre-registered forecast, one observation after the horizon | Forward evidence only after elapsed time |

The Armoury is cross-cutting. It is not a seventh gate; it is the memory that should inform every gate.

## 3. How knowledge is meant to accumulate

The target is not a document archive. It is a **queryable scientific memory**:

- which mechanism families are closed, and why;
- which measurement blockers recur;
- which source routes failed, at what cost and with what scope;
- which model and portfolio variants were tried, with how many trials;
- which results were null, negative, abandoned or unresolved;
- what a new hypothesis would have to do differently.

Today this memory is mostly passive records. The vision requires it to change the next experiment. The owner's roadmap says this explicitly: improve candidate-to-claim-to-experiment traceability, then propose "lightweight reconsideration of incubated hypotheses with concrete evidence conditions."

## 4. Where humans are scientifically necessary

Human judgment is necessary for:

- **Scope and authority**: what may be acquired, spent, run or published.
- **Measurement decisions**: whether a source really measures the claimed object, and whether a join is valid.
- **Economic meaning**: whether an association is interesting, trivial, confounded or already known.
- **Final scientific claims**: what may be called supported, null, negative or unresolved.
- **Forward commitment**: freezing a forecast and later accepting an observation.

Human judgment is **not** necessary for:

- hashing, bookkeeping, stage sequencing, file layout and status reporting;
- retrying a failed computation within declared rules;
- counting trials and recomputing diagnostics;
- generating candidate hypotheses, drafting criticism or retrieving prior work (all advisory);
- running a pre-declared bounded campaign after one exact-plan approval.

The current system often confuses the two lists. It asks for a human attestation at transfer and custody boundaries, which are procedural, while leaving the scientific decisions (is this the right baseline? is the trial count complete? is the confirmation sample untouched?) to code defaults.

## 5. What the first operational version must do

The owner's immediate objective is **about 100 controlled research experiments**. The smallest credible version that meets the vision is:

1. One point-in-time panel for one asset class (US listed equities are the natural first choice).
2. One or two documentary or market-based hypothesis families with a known measurement route.
3. Scout generating measurement-ready proposals, not just novel stories, with a memory of closed families and blockers.
4. Crucible association tests with dependence-aware inference.
5. Whetstone walk-forward prediction with purging, embargo, train-only fitting and a strong baseline.
6. Temper cost-aware portfolios with correct deflated Sharpe and a clean PBO matrix.
7. One untouched confirmation period and one forward freeze for the survivors.
8. One conductor, one approval per campaign, one trial ledger and one memory query.
9. Honest reporting of nulls and failures, with no claim of an edge.

Anything that does not change a decision inside those 100 experiments belongs in a later version. That includes portfolio optimisation, factor risk models, neural networks, reinforcement learning, multi-agent ideation, bandit schedulers and a large knowledge graph.

## 6. What belongs in later versions

- Multi-asset and international panels; intraday and event-time data.
- Factor risk models, optimisers, capacity and market-impact models.
- Combinatorial purged cross-validation and path-based overfitting diagnostics.
- Bayesian and causal designs where an identification strategy exists.
- Retrieval-augmented and multi-agent hypothesis generation with calibrated evaluation.
- Adaptive experiment scheduling after at least 100 measured outcomes.
- A forward paper programme with an execution adapter. Live capital is out of scope.

## 7. Documentation conflicts

These are real conflicts between documents and code. They matter because the documents are treated as operating contracts.

| Conflict | Documents say | Code or later record shows | Consequence |
| --- | --- | --- | --- |
| End-to-end status | `README.md` and the roadmap say the funnel is conceptual and "not an operational end-to-end pipeline" | `search_v1`, `pipeline_v1` and `loop_v1` now run an offline chain from predeclared specs to a summary | A reader cannot tell whether the chain exists. It exists offline; it has never run on real research data. |
| Deflated Sharpe and PBO | `docs/research_os.md` says "DSR and PBO/CSCV are deliberately not implemented or claimed" | `temper_v1/engine.py` and `temper_v1/pbo.py` implement both | The architecture document is stale and understates the code. Worse, the implemented DSR is wrong (see `04`). |
| The research loop | `docs/loop_v001.md` says the loop refuses a `LIVE` manifest and runs without a second approval | `loop_v1/runner.py` still refuses `LIVE` in `check` and `run` at the baseline; the one-approval binding is real | No conflict at the baseline. The concurrent staged work must preserve this refusal. |
| Scout model identity | Documents name `Claude Opus 5.5`, `gpt-6.1-sol` and `gemini-4-argon` as the owner-requested configuration | The specialist report found official pages for these names and prices, but no live provider call has ever confirmed the returned identity | Treat the names as requested configuration, not verified runtime identity. Re-price before any live run. |
| Measurement Gate M | `docs/strategy/measurement_gate_m.md` presents M as a universal pre-Level-A gate | It was designed around documentary, claim-like objects (F19, SH09). It misfits a standard factor study with a licensed panel | Applying M to every hypothesis would block the first campaign for no scientific gain. |
| Approval model | `AGENTS.md` calls the `--owner` value "an attestation, not authentication" | Several documents still describe owner records as if they were authenticated signatures | The system is honest in code and inconsistent in prose. |
| "What exists today" | `README.md` table is checked against `main` on 24 October 2026 | The December components (Crucible, Whetstone, Temper, Search, Pipeline, Loop, Armoury, Battle) are absent from that table | The front page undersells the code and misleads a new reader about the live surface. |

## 8. The vision the owner actually holds

Reading the owner decisions together, the consistent intent is:

- **Be ambitious about the research question, conservative about the claim.**
- **Never let a source stop or a missing schedule become a fake result.**
- **Preserve the failure, because the failure is the asset.**
- **Automate the workflow, not the scientific authority.**
- **One approval should bind a bounded campaign, not every file transfer.**

The heavy attestation layer was a response to earlier audit failures, not the product's purpose. It should be simplified where it protects procedure and strengthened where it protects inference. That distinction is the organising principle of this review.


---

# B. Current-state audit

**2026-12-09. Baseline `d5228607`. The working tree also holds the concurrent agent's staged changes. "Verified" means the lead read the code or a read-only command output.**

## 1. Repository scale

| Metric | Value | Method |
| --- | ---: | --- |
| Python files under `src/` | 370 | `find` |
| Lines of Python | 53,766 | `wc` |
| Test files under `tests/` | 117 | `find` |
| Markdown documents in `docs/` | 283 | `find` (282 indexed + `INDEX.md`) |
| Lines of documentation | about 55,000 | agent count |
| `__main__.py` entry points under `src/research` | 26 at depth 2; 32 including deeper packages | `find` |
| argparse subcommands | 184 | agent count |
| Named human-record schemas (approval, attestation, scope, claims, review) | at least 17 | agent count |
| Modules importing `logging` | 0 | agent count |
| `print(` calls | 279 | agent count |
| Top-level modules in `src/research/` | 96, of which 67 are historical campaign code | agent count |
| Licence file / git tags / pyproject | none / 0 / none | agent count |

Documentation lines roughly equal source lines. The written contract is a major product surface, and it has become a coordination cost.

## 2. Component status

| Component | Code | Status | Verified limits |
| --- | --- | --- | --- |
| **Scout cards and archive** | `src/research/opportunity_scout/` | Implemented, tested offline | MAX_CARDS 4 per batch; 6,000-token batch output; `knowledge_cutoff` is a workflow cutoff, not the model's training cutoff; no external novelty check; no automated GAP lane |
| **Scout generation runner** | `exploratory_v001/` | Implemented offline, one attempt per plan | No live run; one claim per attempt; raw bytes private; owner consent and provider setup outstanding |
| **Scout critics** | `critic_v1/` | Implemented offline, advisory | No human anchors; calibration not established; critics never route |
| **Provider adapters** | `automation_v001/` | Implemented offline, draft history | Codex, Gemini API and Antigravity paths; Antigravity is a permanent refusal; no live run; model identity unverified |
| **Discovery Lab** | `src/research/discovery/` | Implemented, tested | Append-only hash-chained ledgers; M review is human; no live campaign this year; no panel builder |
| **Measurement Gate M** | docs + `discovery/review.py` | Implemented as a checklist | Mechanical blockers only; M passes require a human; designed for documentary claims, not standard factor studies |
| **Quarry** | `src/research/quarry_v1/` | Implemented offline | Import/export contracts; no acquisition; V002 custody path |
| **Source Retrieval** | `src/research/source_v1/` | Implemented offline | One exact-URL HTTPS attempt; 16 MiB per response; redirects refused; never run live |
| **Source Custody** | `src/research/source_custody_v1/` | Implemented offline | One receipt → one package; human claims record per document |
| **Source Search** | `src/research/source_search_v1/` | Implemented offline | Inspects supplied bytes; no dispatcher; overlaps Quarry |
| **Graph v1.1** | `src/research/graph/` | Implemented, tested | Derived read-only view; R3 INCONCLUSIVE; R4 NOT_RUN; catalogue is the durable asset |
| **Jev navigation** | `src/research/jev_navigation_v1/` | Implemented offline | Task builders and a local report; no provider; Memory Navigator passes `ledgers=[]` and sees only the 7-item catalogue; the loop's Jev output has no consumer |
| **Armoury** | `src/research/armoury_v1/` | Implemented | Append-only hash chain; `brief()` does not filter by `hypothesis_id`; each run writes its own memory file; no cross-campaign query |
| **Crucible** | `src/research/crucible_v1/` | Implemented, tested | OLS/LOGIT/DIFF_IN_MEANS; HAC is allowed on panels (defect); `PANEL` is pooled OLS; power is a normal approximation |
| **Whetstone** | `src/research/whetstone_v1/` | Implemented, tested | Walk-forward folds, embargo, train-only scaler; no target-horizon purge; rank-IC t-test assumes independent periods; baseline is the training mean; per-fold tuning is correct but staged |
| **Whetstone model registry** | `whetstone_v1/engine.py` | Implemented | OLS, Ridge, Elastic Net, Random Forest, Extra Trees, HistGradientBoosting; deterministic |
| **Temper** | `src/research/temper_v1/` | Implemented, tested | Equal/inverse-vol/long-only risk parity; flat costs; no weight drift; no capacity; deflated Sharpe is mis-scaled (defect) |
| **PBO** | `temper_v1/pbo.py` | Implemented, tested | Faithful CSCV; refuses short/ragged/degenerate matrices; loop feeds it a mixed cost/portfolio matrix (defect) |
| **Search V001** | `src/research/search_v1/` | Implemented offline | Declared stages, hash-chained journal, resumable; does not enforce stage order; `status` does not re-verify hashes |
| **Pipeline V001** | `src/research/pipeline_v1/` | Implemented offline | Preflight, full-chain rule, PBO and forecast binding; caller-supplied PBO matrix |
| **Research Loop V001** | `src/research/loop_v1/` | Implemented offline | One-approval plan binding; automatic handoff; per-fold tuning; adaptive cost/portfolio search (scientific defect); first candidate stops the loop; no confirmation period |
| **Battle V001** | `src/research/battle_v1/` | Implemented offline | One scalar forecast; one observation after horizon; hash chain; pooled calibration mixes subjects; no thread to strategy state |
| **artifact_v1** | `src/research/artifact_v1/` | Implemented | Good owner primitive; the three stage runners keep local `read_json`/`_write_once` copies |
| **Legacy V1 / Nexus** | `src/research/cli.py`, `src/research/nexus.py`, `phase3d/` | Historical, tested on fixtures | 20-command CLI; `python -m src.research` does not expose the new stages; no live Nexus route |
| **Presentation** | `src/presentation/` | Implemented | Generates README tables and EXP001 figures from canonical records |

## 3. What is concurrent work, not baseline

The following are staged changes by the other engineering agent, not committed at `d5228607`:

- `artifact_v1/runtime.py` (new).
- Whetstone `contract.py`, `engine.py`, `runner.py`, `tuning.py`: per-fold tuning selection and related validation.
- Crucible, Temper and Loop runner changes.
- `phase3d/proof.py`.
- `AGENTS.md`, `docs/loop_v001.md`, `docs/whetstone_v001.md`.
- `tests/test_loop_v1.py`, `tests/test_whetstone_v1.py`, `tests/offline_inventory.json`.

The review treats the per-fold tuning change as the correct fix to a real leakage path, but marks it **staged, not shipped**. No recommendation in this package depends on the staged code remaining unchanged.

## 4. What the tests actually prove

The suite is large (1,597 test methods) and strong on refusal and tamper detection. It proves that the code refuses changed bytes, duplicate results, bad folds, future rows, rank-deficient designs and overwrite attempts. It proves that CSCV matches an independent reference and that noise sits near PBO 0.5.

It does **not** prove:

- that the deflated Sharpe matches the published formula (no golden test);
- that the loop refuses a mixed-cost PBO matrix (it does not);
- that turnover reflects drifted weights (it does not);
- that tuning never reads the outer test window (the staged change adds this; the baseline does not test it);
- that a real point-in-time panel can be built (no panel builder exists);
- that any hypothesis has been through the full chain on real data (none has).

A passed test is a software claim. It is not a scientific claim. The repository says this repeatedly, and the review agrees.

## 5. What the completed experiments actually show

| Record | Outcome | What it establishes |
| --- | --- | --- |
| EXP001 | Complete; SPY timing candidate underperformed passive SPY out of sample | A truthful negative result and a working evaluation spine. It does not establish a method failure in general. |
| EXP002 | Abandoned before freeze | Population and omission-as-zero evidence failed feasibility |
| EXP003 | Closed before freeze | Joint source inception/coverage uncertified |
| EXP004 | Paused | 26 execution gaps unresolved; performance NOT_RUN |
| EXP005 | Abandoned before creation | Inference failed synthetic size calibration |
| EXP006 | Abandoned at identity gate | Historical Item 2.02 population/identity unresolved |
| EXP007 | Closed at source gate | House-only repair failed historical source validation |
| Measurement campaign (F19, SH09, eight families) | No original M pass | Missing data and blocked access do not falsify a mechanism |
| Graph R3 | INCONCLUSIVE, two pairs, potentially unblinded | No graph improvement and no graph null |
| Scout 24 vs 20 comparison | 17.9 vs 22.5 mean | A confounded, single-rater signal that measurement and source feasibility are the weak criteria |

The pattern is consistent: **the repository is good at stopping and bad at finishing**. Six of the seven legacy experiments stopped before a real performance result; EXP001 is the only completed one, and it is an honest negative. That is a good scientific habit, but it is not yet a research system.

## 6. The gap, stated plainly

| Vision need | Current state | Gap |
| --- | --- | --- |
| Generate measurable hypotheses | One memory-free call, 2–4 cards, novelty-oriented | No measurement pass, no archive brief, no failure feedback |
| Acquire real evidence | Document custody with heavy attestations | No panel, no vintages, no delisting returns, no bulk licensed data path |
| Investigate | Correct-looking estimators with a few defects | HAC on panels, pooled "PANEL", weak baseline |
| Predict | Walk-forward with embargo | No purge by label horizon, optimistic IC inference, weak baseline |
| Evaluate portfolios | Quantile backtests with flat costs | DSR bug, mixed PBO matrix, cost-variant search, no confirmation sample |
| Remember | Append-only logs and a Graph | No query, no cross-campaign learning, no effect on Scout |
| Operate | 26+ entry points, three conductors, no logs | No single interface, no portfolio status, no run index |
| Accumulate trust | Many refusals and hashes | No licence, no tags, no packaging, no live evidence |

## 7. Maturity verdict

Research OS is a **well-instrumented prototype of a research method**, not an operational research system. Its scientific controls are stronger than its research throughput. Its documentation is stronger than its data. Its ability to say "no" is stronger than its ability to produce a result worth saying yes to.

That is a solvable position. The next section identifies exactly which parts to keep and which to change.


---

# Cross-component integration review

**2026-12-09. This review asks whether the parts form a research system, not whether each part is good alone.**

## 1. The lifecycle, traced through the actual code

| Handoff | Interface today | What survives | What is lost | Verdict |
| --- | --- | --- | --- | --- |
| **Scout → Anvil** | A versioned card in a private archive; `next_step` is free prose | Mechanism, predictor, outcome, source route, uncertainty | A machine-readable measurement plan: exact field, join key, window, expected N, analyst hours | **Broken**. The Anvil re-derives the plan by hand. |
| **Anvil → Crucible** | Two different objects: a Discovery claim/ledger and a Crucible CSV + spec | The question and dataset bytes | The claim identity, units and clocks do not travel into the Crucible result | **Missing interface**. No result records which frozen claim it tested. |
| **Crucible → Whetstone** | None | Nothing automatic | The estimated association, functional form, controls and sample do not inform the prediction design | **Missing**. A human re-specifies the same hypothesis. |
| **Whetstone → Temper** | Loop `_handoff`: OOS predictions become a next-date signal with `available_at` | Predictions, dates, entities, signal age | Target semantics are assumed, not enforced; a one-period forecast becomes a multi-day holding rule | **Partial**. Works only if the target is next-period forward return. |
| **Temper → PBO** | Loop `_matrix` over all completed Temper results | Daily net returns | The requirement that columns share one cost and portfolio rule | **Violated**. The matrix mixes incomparable configurations. |
| **PBO → Pipeline** | Caller-supplied CSV plus its SHA-256 | Byte identity | That the columns are the Search configurations, not an edited or mixed set | **Attestation only**. Acceptable for an owner, weak for an autonomous campaign. |
| **Loop → Armoury** | Append-only entries with result hash and lesson | Outcomes | Nothing is read back; `brief()` does not filter by hypothesis | **Write-only memory**. |
| **Armoury → Scout** | None | Nothing | Closed families, blockers, near-duplicates, failure classes | **Missing feedback**. The GAP lane has no automated runner. |
| **Temper → Battle** | None | Nothing | Portfolio weights, signal vector or strategy state to freeze | **Missing**. Battle freezes a scalar that cannot validate a cross-sectional strategy. |
| **Search ↔ Pipeline ↔ Loop** | Three conductors, three status vocabularies | Each run's own event chain | One campaign view, one status model, one resumable state | **Duplication**. A hypothesis can pass one path and fail another. |
| **Docs → code** | Index and search | Historical records | A generated "live surface" stating what runs today | **Drift**. The front page is dated 24 October and omits the December components. |

## 2. Missing interfaces, ranked by scientific damage

1. **Dataset identity is not carried through the chain.** Crucible hashes a CSV; Whetstone hashes a CSV; Temper hashes a CSV; the loop hashes one CSV. Nothing guarantees they are the same population, the same window, or the same entity set. A result can be reproducible and still not be about the same thing.
2. **No claim-to-result link.** A Crucible result does not name the frozen Anvil claim it tests. The Armoury records a `hypothesis_id` from Scout, but not the claim version or the measurement definitions.
3. **No trial ledger.** The loop counts some tuning candidates; it does not count every model, portfolio, cost, feature set, outcome definition and failed run as one selection family. PBO and DSR then understate the search.
4. **No confirmation boundary.** Selection and confirmation use the same sample. The first candidate stops the loop. There is no untouched period.
5. **No memory query.** Scout cannot ask "have we tried this, what blocked it, what did it cost".
6. **No forward link.** Battle has no strategy state, so a forward observation cannot validate the Temper candidate.

## 3. Duplicated processing

| Duplicate | Where | Cost |
| --- | --- | --- |
| Create-once and strict JSON | `artifact_v1` plus local `read_json`/`_write_once` in Crucible, Whetstone and Temper runners | Hash-policy drift between a stage result and the loop verifier |
| Canonical JSON | `spec.py`, `custom_signals.py`, `sec_pilot/parsing.py`, `graph/ai_review.py` | Four serialisers for one concept |
| Stage sequencing and summary writing | Search, Pipeline, Loop (about 1,200 lines) | Three status models, three event formats, three recovery paths |
| Preflight and dataset hashing | Pipeline and Loop | Two definitions of "same input" |
| Hypothesis archive and memory | Scout archive, Discovery ledgers, Armoury, Graph catalogue | Four stores of research knowledge with no shared key |

## 4. Scientific circularity and selection bias

These are the paths by which the system can produce a confident-looking result that is not evidence.

| Path | Mechanism | Where | Severity |
| --- | --- | --- | --- |
| **Cost-variant search** | A Temper failure moves to the next, cheaper cost assumption; the first pass becomes a candidate | `loop_v1/runner.py` (`cost_index += 1`) | High. The loop test turns a 500 bp failure into a 1 bp candidate. |
| **Portfolio-variant search** | The same failure ladder tries quantiles, sides and weightings | `loop_v1/runner.py` | High. This is specification search, not robustness. |
| **Mixed PBO matrix** | CSCV compares columns with different costs and portfolio rules | `loop_v1/runner.py::_matrix` | High. A low PBO may measure the cheapest column. |
| **Same-sample confirmation** | Selection and the only evaluation use the same folds | Loop | High. No untouched period. |
| **Incomplete trial count** | Deflated Sharpe receives a partial count | Loop, Temper | High. Overstates significance. |
| **Iterated forecasting** | Multiple Battle forecasts per subject and horizon are allowed and not counted as trials | Battle | Medium. A best-of-many forward claim. |
| **Self-scored hypothesis quality** | The assistant that wrote the baseline scored both pools | Private comparison | Medium. The 17.9 vs 22.5 gap is confounded. |
| **Unblinded graph adjudication** | Owner saw arm-identifying exports | Graph R3 | Medium. R3 is descriptive only. |
| **Model knowledge of historical holdouts** | Modern models know pre-2026 literature and outcomes | Scout, Whetstone, Temper | Medium. A historical holdout is not unseen to the model. |
| **Tuning on a later training window** | A later window can overlap an earlier test period | Whetstone baseline; staged fix | High at baseline, fixed in staged work. |

## 5. Human intervention: where it helps and where it does not

| Gate | What it protects | Frequency today | Verdict |
| --- | --- | --- | --- |
| Scout per-scan approval | Spend and scope | Every 2–4 cards | **Too frequent**. Bind a batch of scans to one plan. |
| Card `READY` review | Scientific relevance | Per card | **Necessary**, but should use a measurement-ready test. |
| M review | Measurement validity | Per documentary claim | **Necessary for documentary claims**; tier it. |
| Level A eight signed checks | Confirmatory study integrity | Per study | **Necessary for confirmatory work**; exploratory work needs three. |
| Quarry claims plus inspection plus custody | Provenance of a document | Two or three records per document | **Too heavy for bulk licensed data**; use dataset-level custody. |
| Stop attestation per snapshot | Source safety | Per retrieval campaign | **Simplify** to an event-driven record. |
| Campaign plan hash | Scope of one bounded run | Once per campaign | **Correct model**. Extend it to the whole campaign. |
| Test and paper confirmations | Irreversible evaluation | Per experiment | **Necessary**. Never automate. |

The rule should be: **one human approval per campaign plan, one human judgment per scientific claim, and no human prompt for a file transfer that a machine can record.**

## 6. Bottlenecks

1. **Data**. There is no path from a public URL or a licensed vendor to a point-in-time panel. Every downstream stage is theoretical without it.
2. **Measurement review**. The M gate and document custody require a human per object. At 100 experiments this is the binding constraint.
3. **Sequential execution**. The loop runs one stage at a time, with no parallel campaigns and no run index.
4. **No confirmation sample**. Selection consumes the only sample, so a candidate cannot be confirmed without new data.
5. **Interface knowledge**. 26+ entry points and 283 documents mean the owner must remember which command is current.

## 7. Shared infrastructure worth building once

- **Artifact core**: `artifact_v1` for every new write, with golden hashes.
- **Dataset registry**: one manifest per dataset with vintage, universe, delisting policy, hash and builder version.
- **Trial ledger**: one append-only record per inspected configuration, written by the runner.
- **Status model**: `READY / RUNNING / STALE_INPUT / ARTIFACT_MISSING / ARTIFACT_CHANGED / STOPPED / COMPLETE`.
- **Memory query**: deterministic `query(subject, budget)` over one campaign memory.
- **Run log**: one JSONL record per command.
- **CLI dispatcher**: one front door, lazy imports.

## 8. Conflicts between specialist recommendations, resolved

| Conflict | Positions | Resolution for Research OS |
| --- | --- | --- |
| Is M a universal gate? | Evidence agent: M misfits factor studies and should be a novelty screen. Other reports assume M stays. | **Tier it.** M-style documentary review for claim-based hypotheses; a lighter measurement-ready check for panel-based factor studies. Do not delete M; do not apply it to everything. |
| Keep or remove Jev? | Memory agent: simplify to deterministic navigation and remove from the loop. Other docs treat Jev as a navigation layer. | **Keep deterministic navigation. Remove the provider path from the campaign.** Jev is a reading aid, not a decision maker. |
| Keep or pause the Graph? | Memory agent: keep the catalogue, pause the operators. Graph R3 supports only the catalogue. | **Keep the catalogue and the derived view; pause new graph investment.** |
| CPCV now or later? | Portfolio agent: P1. Statistics agent: defer. | **P1 validation path, not P0.** Purge and confirmation come first. |
| Bandit scheduler now? | Portfolio agent: defer. The open-source note calls it the next addition. | **After 100 measured outcomes.** Fixed enumeration plus a trial ledger first. |
| Portfolio optimiser now? | Portfolio agent: defer. Riskfolio/skfolio are attractive. | **Defer.** 1/N and factor-neutral benchmarks first. |
| One conductor now? | Architecture agent: P1. Campaign readiness needs it. | **Thin dispatcher and one campaign entry point P0; full merge P1.** Do not block the campaign on a refactor. |
| Two-stage Scout or one call? | Scout agent: two-stage P0. Simplicity argues for one call. | **Two-stage P0**, because the deficit is measurement feasibility, not prose quality. |
| Model comparison now? | Scout agent: P2. | **P2.** Verify identity and price first; do not spend the campaign budget on a model bake-off. |

## 9. Global verdict

The components are individually reasonable and collectively incoherent. The system can freeze, hash, refuse and report with unusual discipline. It cannot yet answer the only question that matters: **did a hypothesis become a credible result, and what did we learn if it did not?**

The integration fix is not another component. It is four shared objects — dataset, trial, claim link, memory — and one conductor that writes them.


---

# D. Component disposition register

**2026-12-09. Every major component gets one disposition and a priority. Dispositions are KEEP, OPTIMISE, EXTEND, SIMPLIFY, CONSOLIDATE, REPLACE, REMOVE or DEFER. Priority is P0–P3.**

## 1. Register

| ID | Component | Disposition | Priority | Why | Evidence |
| --- | --- | --- | --- | --- | --- |
| D-01 | Scout card schema and hash-chained archive | **KEEP** | P0 | Strict, versioned, auditable proposals. This is a genuine asset. | `opportunity_scout/schema.py`, `storage.py`; Scout report |
| D-02 | Scout generation lane (one memory-free FORGE call, 2–4 cards) | **OPTIMISE** | P0 | Generates novelty, not measurement. Add a two-stage diverge-then-measure batch. | 17.9 vs 22.5 record; measurement feasibility 2.21 vs 3.50 |
| D-03 | Scout memory exclusion | **EXTEND** | P0 | The baseline had archive memory and ranked for investigability. Add a separate `FORGE-M` lane; keep `FORGE` as control. | Comparison confound is informative; GAP lane unautomated |
| D-04 | Scout evaluation (single-rater 1–5 scores) | **REPLACE** | P0 | Same-author, pre-execution scoring is not evidence. Use two blinded raters and a measurement-ready endpoint. | Private record limitations; LLM-judge instability literature |
| D-05 | Critic V1 (scientific, economic, adversarial) | **OPTIMISE** | P1 | Useful advisory criticism, but uncalibrated and too many dimensions. Calibrate against human anchors; reduce to the dimensions that predict measurement readiness. | `critic_v1/rubric.py`; no calibration record |
| D-06 | Scout provider adapters (Codex, Gemini, Antigravity) | **CONSOLIDATE** | P1 | Three paths, one live need. Keep one fail-closed adapter with a verified identity and price. | `automation_v001/providers.py`; no live call |
| D-07 | Antigravity consumer path | **REMOVE** | P3 | Permanent refusal by design; keep only the historical record and test. | Provider docs and code |
| D-08 | Scout workflow stack (`v003`, `v004`, N1, `scan_v001`, `automation_v001`) | **CONSOLIDATE** | P1 | At least five overlapping workflows and four evaluation protocols. Freeze historical artifacts; one harness for new work. | Architecture report |
| D-09 | Discovery Lab ledgers and claims | **KEEP** | P0 | The best measurement record in the repository. Append-only, replayed, honest. | `discovery/`; tests |
| D-10 | Measurement Gate M as a universal gate | **SIMPLIFY** | P1 | Correct for documentary claims, wrong for a standard factor study. Tier the review. | `measurement_gate_m.md`; evidence report |
| D-11 | Discovery Lab → Crucible interface | **EXTEND** | P0 | The frozen claim does not travel into the investigation result. Add a claim hash to the Crucible spec and result. | Integration review §1 |
| D-12 | Quarry contracts and custody | **KEEP** | P1 | Strong byte custody and native verification. Keep for documents. | `quarry_v1/`, `source_custody_v1/` |
| D-13 | Per-document claims and inspection records | **SIMPLIFY** | P1 | Two or three human records per document cannot scale to 100 experiments. Use dataset-level custody for bulk licensed data. | Evidence report |
| D-14 | Source Retrieval V001 | **KEEP** | P1 | A bounded, receipted transfer primitive is useful. Raise caps only through a new version. | `source_v1/` |
| D-15 | Source Search V001 | **REMOVE** | P2 | Inspects supplied bytes and duplicates Quarry's import/export. Fold any unique validator into Quarry. | `source_search_v1/`; no dispatcher |
| D-16 | Study Readiness / Anvil signed packet | **KEEP** | P2 | Necessary for confirmatory studies. Do not make it the default for exploratory work. | `study_readiness_v1/` |
| D-17 | Graph v1.1 operators | **DEFER** | P1 | R3 found all ten graph-operator connections trivial. The catalogue is the durable asset. Pause new operator work. | `graph_pilot_r3_results.md` |
| D-18 | Graph catalogue and derived view | **KEEP** | P1 | Cited memory of prior work; useful retrieval aid. | Catalogue V002; R3 |
| D-19 | Jev navigation (three tasks) | **SIMPLIFY** | P1 | Task builders and a local report; no consumer. Keep deterministic navigation; retire the provider ambition from the campaign path. | `jev_navigation_v1/`; Memory Navigator passes `ledgers=[]` |
| D-20 | Jev in the research loop | **REMOVE** | P0 | The loop writes a Jev report that nothing reads. Remove it from the campaign summary. | `loop_v1/runner.py::_jev`; no consumer |
| D-21 | Armoury append-only log | **EXTEND** | P0 | Turn it into one campaign-level, typed memory with a deterministic query and a stable hypothesis fingerprint. | `armoury_v1/memory.py`; `brief()` does not filter |
| D-22 | Crucible estimators | **OPTIMISE** | P0 | Good reproducible spine. Fix panel HAC, add fixed effects or rename `PANEL`, add a strong baseline. | `crucible_v1/estimators.py`, `contract.py` |
| D-23 | Crucible multiple testing | **KEEP** | P0 | Holm/BH within a declared family is correct. Campaign-level correction belongs in the trial ledger. | `_family` |
| D-24 | Whetstone walk-forward | **OPTIMISE** | P0 | Purge by target horizon; use HAC/block-bootstrap IC inference; add a strong baseline; enforce target semantics. | `whetstone_v1/engine.py` |
| D-25 | Whetstone per-fold tuning (staged) | **KEEP** | P0 | The correct fix to a real selection-leakage path. Merge it and test it. | Staged `tuning.py` |
| D-26 | Whetstone model registry | **KEEP** | P0 | Six deterministic tabular models are the right breadth. Do not add neural networks. | `_model` |
| D-27 | Temper portfolio construction | **OPTIMISE** | P0 | Quantile legs and inverse-vol are a good baseline. Fix weight drift and add cost stress. | `temper_v1/engine.py` |
| D-28 | Temper deflated Sharpe | **REPLACE** | P0 | The formula omits `sqrt(V[SR_n])` and uses daily units. It is a different statistic. | Verified at `engine.py:167–187`; paper formula |
| D-29 | PBO / CSCV | **KEEP** | P0 | Faithful implementation with a good independent test. Fix only the matrix it receives. | `pbo.py`; tests |
| D-30 | Search V001 conductor | **KEEP** | P1 | Good deterministic spine. Add stage-order enforcement and status re-verification. | `search_v1/controller.py` |
| D-31 | Pipeline V001 | **CONSOLIDATE** | P1 | Strong preflight; duplicates Loop sequencing. Merge into one conductor. | `pipeline_v1/` |
| D-32 | Research Loop V001 | **OPTIMISE** | P0 | Keep the one-approval binding and handoff. Remove cost/portfolio search, add a trial ledger and a confirmation period. | `loop_v1/runner.py` |
| D-33 | Battle V001 | **EXTEND** | P1 | Keep the hash chain and horizon refusal. Add a distribution and a strategy-state hash; count multiple forecasts. | `battle_v1/` |
| D-34 | Legacy V1 / Nexus experiment controls | **DEFER** | P2 | Historical and much heavier than the new stack. Archive it from the live surface; do not delete. | `cli.py`, `nexus.py`, `phase3d/` |
| D-35 | `artifact_v1` | **KEEP** | P0 | The right owner for hashing, strict JSON and create-once. Finish adoption in the three stage runners. | `artifact_v1/` |
| D-36 | Three conductors and three status vocabularies | **CONSOLIDATE** | P1 | About 1,200 duplicated lines and incompatible status names. One engine, three modes. | Architecture report |
| D-37 | 26+ CLI entry points | **CONSOLIDATE** | P0 | One dispatcher: `run`, `status`, `report`, `doctor`, plus component groups. | Architecture report |
| D-38 | 67 historical top-level campaign modules | **DEFER** | P1 | Keep the bytes for reproduction; move to `src/research/archive/` and remove from the live namespace. | Architecture report |
| D-39 | Observability (0 loggers, 279 prints) | **EXTEND** | P1 | One JSONL run log per command. No OpenTelemetry at this scale. | Architecture report |
| D-40 | Packaging, lock, licence, tags | **EXTEND** | P1 | No `pyproject`, lock, licence or tag. Needed for a second operator and citability. Licence is an owner act. | Repository root |
| D-41 | Portfolio optimiser / factor risk model | **DEFER** | P2 | 1/N is hard to beat; estimation error is high. Add only after a signal survives costs and a benchmark. | DeMiguel et al. 2009 |
| D-42 | CPCV / path-based PBO | **DEFER** | P1 | Valuable after purge and confirmation exist. Not a substitute for an untouched sample. | López de Prado 2018 |
| D-43 | Bandit / Bayesian experiment scheduler | **DEFER** | P2 | Needs many comparable trials and a stationary reward. Enumeration is defensible at 100 cheap experiments. | RD-Agent(Q); Hyperband |
| D-44 | Neural networks, RL, online learning | **DEFER** | P3 | No demonstrated question, high overfitting risk, large cost. | Gu-Kelly-Xiu scale mismatch |
| D-45 | MLflow / DVC / Dagster / Prefect / Temporal | **DEFER** | P3 | Each adds a second authority or an operational surface. Revisit at multiple operators or hosts. | Architecture report |
| D-46 | Live trading / order execution | **REMOVE from scope** | P3 | Out of product scope. Forward paper observation only. | README; roadmap |

## 2. What should be simplified or removed before the campaign

The shortest list:

1. **Remove Jev from the loop.** No consumer, no decision value.
2. **Remove cost and portfolio variants as adaptive success dimensions.** They become stress tests.
3. **Remove per-scan Scout approval.** One plan should bind a batch.
4. **Remove per-document custody records for bulk licensed data.** Use a dataset manifest.
5. **Simplify M** into a tiered measurement screen.
6. **Remove `source_search_v1`** after folding any unique validator into Quarry.
7. **Archive the 67 historical modules** from the live namespace.
8. **Collapse the three conductors** into one engine with modes.
9. **Collapse 26+ entry points** into one dispatcher.
10. **Delete no historical bytes.** Archive, do not erase.

## 3. What must not be simplified

- Write-once result files and hash binding.
- The refusal to fill, interpolate or drop a missing price or fold.
- The separation of `authorises: []` from scientific findings.
- Human Test and paper confirmations.
- Preserved negative and abandoned results.
- Source stops and the refusal to reopen them.


---

# E. Research-backed target architecture

**2026-12-09. A target design for the first ~100-experiment campaign and the path beyond it. It keeps the existing scientific controls and removes duplicated orchestration.**

## 1. Principles

1. **One dataset object, one identity.** Every stage consumes the same dataset manifest and hash. A result names the dataset, the claim and the experiment.
2. **One conductor, three modes.** Fixed enumeration, pipeline order and adaptive selection share preflight, stage execution, event chain, summary and status.
3. **One trial ledger.** Every inspected configuration is written before or when it runs. The ledger, not a counter, feeds deflated Sharpe and campaign correction.
4. **One confirmation boundary.** Selection and confirmation use disjoint periods. A candidate is `SELECTED_NOT_CONFIRMED` until one pre-declared confirmation run.
5. **One memory query.** Scout and the conductor read the same typed memory. Model opinions never choose the next experiment.
6. **One front door.** `python -m src.research run|status|report|doctor` and a small number of component groups.
7. **Refuse, do not repair.** Keep the write-once and no-fill rules.

## 2. Layers

```mermaid
flowchart TB
    subgraph U["Interface"]
        CLI["one dispatcher<br/>run · status · report · doctor"]
        IDX["read-only run index<br/>status --all"]
    end
    subgraph C["Conductor"]
        PLAN["campaign plan<br/>one owner hash"]
        EXEC["execution engine<br/>FIXED · PIPELINE · ADAPTIVE"]
        TRIAL["trial ledger<br/>every configuration"]
        CONF["confirmation split<br/>SELECTED_NOT_CONFIRMED"]
    end
    subgraph S["Science core"]
        CRU["Crucible<br/>association"]
        WHE["Whetstone<br/>prediction"]
        TEM["Temper + PBO<br/>portfolio and selection"]
        BAT["Battle<br/>forward freeze"]
    end
    subgraph D["Data plane"]
        REG["dataset registry<br/>vintage · universe · delisting"]
        BUILD["deterministic builder"]
        HASH["dataset hash + manifest"]
    end
    subgraph M["Memory"]
        ARM["campaign memory<br/>typed append-only"]
        Q["deterministic query<br/>subject · budget"]
        CAT["catalogue + graph view<br/>read-only"]
    end
    subgraph A["Artifact core"]
        ART["artifact_v1<br/>hash · strict JSON · create-once"]
    end
    SCOUT["Scout<br/>diverge → measure"]

    SCOUT -->|"measurement-ready card"| PLAN
    PLAN --> EXEC
    REG --> BUILD --> HASH
    HASH --> CRU & WHE & TEM & BAT
    EXEC --> CRU --> WHE --> TEM --> BAT
    EXEC --> TRIAL
    TRIAL --> TEM
    CONF --> EXEC
    CRU & WHE & TEM & BAT --> ARM
    ARM --> Q
    Q --> SCOUT
    Q --> EXEC
    CAT --> Q
    ARM --> ART
    CLI --> EXEC
    CLI --> IDX
    IDX --> ART
```

## 3. Component responsibilities

### 3.1 Data plane (new)

- **Dataset registry**: one JSON manifest per dataset. Fields: dataset id, version, vendor or source, licence, universe, date range, frequency, entity identifier, vintage policy, delisting policy, restatement policy, builder version, SHA-256, known defects.
- **Deterministic builder**: reads raw vintages and writes one analysis panel. It records the mapping from raw file to output row count and rejects unknown columns.
- **Point-in-time layer**: each row carries `available_at` and `vintage`. The builder refuses to use a later vintage for an earlier decision time.
- **Quality gates**: row counts, duplicate keys, missingness by period, entity coverage, extreme returns, split/dividend reconciliation, and a small set of injected defects that the tests must catch.

The data plane is the highest-value addition. Without it, every other improvement is a claim about code.

### 3.2 Research objects

| Object | Owner | Key fields |
| --- | --- | --- |
| Hypothesis | Scout archive | id, version, mechanism, predictor, outcome, units, falsifier, source route, measurement plan, model cutoff |
| Claim | Discovery Lab | claim id, version, object, units, clocks, population, join, omissions, M review |
| Experiment | Campaign manifest | experiment id, hypothesis id, claim id, dataset id, stage specs, variants, trial budget, confirmation period |
| Result | Stage runner | result hash, classification, diagnostics, limitations, `authorises: []` |
| Trial | Trial ledger | configuration id, stage, parameters, status, result hash, parent, failure class |
| Memory record | Armoury | hypothesis fingerprint, stage, classification, failure class, blocker, cost, lineage |

The **hypothesis fingerprint** is the join key across all six. It should be a hash of the mechanism and predictor/outcome definitions, not the prose title.

### 3.3 Science core

Unchanged in role, corrected in detail:

- **Crucible**: one estimator, declared inference, diagnostics, placebo, power. Add panel fixed effects (or rename `PANEL`), refuse HAC outside a single ordered series, add a strong baseline, record the claim hash.
- **Whetstone**: explicit folds, purge by target horizon, embargo, train-only transforms and fitting, per-fold tuning, strong baseline, HAC or block-bootstrap IC inference.
- **Temper + PBO**: quantile portfolios, cost stress, weight drift, capacity cap, correct DSR, one PBO matrix per fixed cost/portfolio rule, complete trial count.
- **Battle**: distribution or quantile forecast plus strategy-state hash, per-subject scoring, counted forecast sets, kill rule.

### 3.4 Conductor

One engine with three modes:

- `FIXED`: run a list of predeclared hypotheses in order (Search behaviour).
- `PIPELINE`: run the full chain, then PBO, then an optional forecast freeze (Pipeline behaviour).
- `ADAPTIVE`: run the loop's declared variants, with a trial ledger and a confirmation split (Loop behaviour, corrected).

Shared responsibilities: manifest validation, dataset hash, stage execution, result verification, event chain, summary, report, status, lock and recovery. One status vocabulary:

`READY · RUNNING · SELECTED_NOT_CONFIRMED · CONFIRMED · STALE_INPUT · ARTIFACT_MISSING · ARTIFACT_CHANGED · STOPPED · COMPLETE · FAILED`

### 3.5 Memory

- **One campaign memory**, typed and append-only. Records carry a stable hypothesis fingerprint, failure class, blocker type, configuration, trial count, cost and lineage.
- **Deterministic query**: `memory.query(fingerprint, tags, budget)` returns prior outcomes, blockers, near-duplicates and closed families. Ranking is lexical plus recency plus requirement overlap. No model score.
- **Query journal**: every query is recorded, so a later reviewer can see what the generator knew.
- **Catalogue and graph**: read-only, cited, no decisions.
- **Jev**: optional deterministic reading aid. Not in the campaign loop. No provider in the default path.

### 3.6 Interface and operations

- One dispatcher with lazy imports.
- `status --all` from a rebuildable run index.
- `doctor` checks Python, dependencies, dataset hashes, writable paths and the offline guard.
- One JSONL run log per command.
- `report` generates the campaign report from canonical records, including nulls, failures and trial counts.

## 4. Data flows

### 4.1 A single experiment

```text
dataset manifest + hash
  → Crucible spec (claim hash, estimator, inference)
  → result (association, diagnostics, limitations)
  → Whetstone spec (features from the claim, target horizon, folds)
  → result (OOS predictions, rank IC, uncertainty, baseline)
  → Temper spec (portfolio rule, costs, borrow, confirmation flag)
  → result (net returns, turnover, DSR, PBO group key)
  → trial ledger entry per configuration
  → memory record
```

### 4.2 A campaign

```text
campaign plan (hypotheses, variants, budget, confirmation period)
  → one owner hash
  → conductor selects the next experiment by declared rule
  → trial ledger grows
  → memory query informs the next selection
  → candidates are marked SELECTED_NOT_CONFIRMED
  → one confirmation run per candidate on the untouched period
  → confirmed results may freeze one Battle forecast
```

### 4.3 Feedback

```text
failures and blockers → memory → Scout brief → next generation
confirmed results → memory → campaign report → owner decision
Battle observation → memory → calibration report
```

## 5. What this architecture deliberately does not include

- A scheduler, bandit or Bayesian optimiser before 100 measured outcomes.
- A portfolio optimiser or factor risk model before a signal survives costs and a benchmark.
- Neural networks, reinforcement learning or online learning.
- A live trading adapter.
- A second experiment tracker, data-versioning tool or workflow server.
- A graph operator expansion before the catalogue proves useful.
- A provider call inside the conductor.

## 6. Migration path

| Step | Change | Risk control |
| --- | --- | --- |
| 1 | Build the dataset registry and one PIT panel | Injected-defect tests; no production result until they pass |
| 2 | Fix DSR, PBO grouping and trial ledger | Golden tests from the papers; old results remain labelled |
| 3 | Add purge, strong baseline and confirmation split | Synthetic leakage tests; preserve old result hashes |
| 4 | Add the thin dispatcher and one campaign mode | Lazy imports; keep component entry points |
| 5 | Add typed memory and query | Append-only; query journal; no model ranking |
| 6 | Add Scout two-stage and `FORGE-M` | Separate arms; blinded two-rater evaluation |
| 7 | Merge conductors | Hash-parity tests; defer if it delays the campaign |
| 8 | Archive historical modules | Import-path tests; no deletion |

The first campaign can start after steps 1–4 and 6. Step 5 is needed for learning across the campaign. Steps 7–8 improve operability and can run in parallel with the campaign.

## 7. Why this is the right size

Every added layer must change a decision inside the 100 experiments. The data plane changes whether an experiment is possible. Correct inference changes whether a result is believable. The trial ledger changes which result survives multiple testing. The confirmation split changes whether a candidate is real. The memory query changes the next hypothesis. The dispatcher changes whether the owner can run the campaign at all.

Portfolio optimisation, CPCV, bandits, factor models and multi-agent ideation do not change a decision at this stage. They are valuable later, and the architecture leaves room for them.


---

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


---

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


---

# G. Initial campaign readiness assessment

**2026-12-09. Objective criteria, not a percentage-complete estimate. Each criterion has a pass condition, required evidence and current status at the baseline.**

## 1. Readiness criteria

| ID | Criterion | Pass condition | Required evidence | Status |
| --- | --- | --- | --- | --- |
| **R-01** | Point-in-time dataset | One licensed panel with frozen universe, vintages, delisting returns and a SHA-256 manifest | Dataset manifest; vendor receipt; row counts by period | **FAIL**. No panel exists. |
| **R-02** | Dataset builder correctness | Injected delisting, restatement, split and missing-price defects are all caught | Builder test report with defect list | **FAIL**. No builder exists. |
| **R-03** | Data-license clarity | The owner confirms the licence permits the intended research use | Written record from the owner | **FAIL**. Access is unknown. |
| **R-04** | Correct deflated Sharpe | The function reproduces the published numerical example | Golden test in the suite | **FAIL**. The formula omits `sqrt(V[SR_n])`. |
| **R-05** | Clean PBO matrix | A mixed cost/portfolio matrix is refused; one matrix per fixed rule | Refusal test and a real grouped matrix | **FAIL**. The loop mixes columns. |
| **R-06** | Complete trial ledger | Every inspected configuration is recorded; count equals the run artefacts | Reconciliation report over a full campaign | **FAIL**. Counts are partial. |
| **R-07** | Untouched confirmation period | Selection and confirmation use disjoint periods; a candidate is confirmed once | Campaign plan plus a confirmation run | **FAIL**. No split exists. |
| **R-08** | Purge by target horizon | A training label that crosses the test window is refused | Leakage test with a planted future signal | **FAIL**. No horizon field. |
| **R-09** | Dependence-aware inference | Panel HAC is refused; IC inference uses HAC or a block bootstrap; the baseline is strong | Tests plus a declared inference choice | **FAIL**. HAC is allowed on panels; IC is iid. |
| **R-10** | Measurement-ready Scout | ≥ 50% of full cards pass the 60–90 minute measurement check, judged by two blinded raters | Evaluation report with κ | **FAIL**. No such evaluation exists. |
| **R-11** | Active memory | Scout and the conductor query one typed memory; duplicates are caught at intake | Query journal and a duplicate test | **FAIL**. Memory is write-only. |
| **R-12** | One campaign entry point | `run`, `status`, `report` and `doctor` work from a clean clone | CLI test and onboarding run | **FAIL**. 26+ entry points; no dispatcher. |
| **R-13** | Reproducibility | Every campaign result is re-derived byte for byte on a clean clone | `verify` report over the campaign | **PARTIAL**. Stage `verify` exists; no campaign has run. |
| **R-14** | Campaign pre-registration | Hypotheses, variants, trial budget, confirmation period, kill rule and cost ceiling are frozen under one owner hash | Campaign plan JSON plus the owner's exact hash | **FAIL**. The loop binds a plan, but no full campaign plan exists. |
| **R-15** | Operability at 100 runs | A run index, one status model and one log answer "what is stale, failed, waiting or complete" | `status --all` output on a synthetic 100-run campaign | **FAIL**. No index or log. |
| **R-16** | Review tiering | Each hypothesis is assigned a declared review tier before results | Campaign plan field plus evidence per tier | **FAIL**. M is treated as universal. |
| **R-17** | Independent quality evaluation | Two human raters, blind to arm, with reported agreement | Evaluation protocol and scores | **FAIL**. The only comparison is same-author. |
| **R-18** | Forward plan | A frozen forecast object and one observation rule exist for a confirmed candidate | Battle spec plus strategy-state hash | **PARTIAL**. Battle exists; the object is a scalar. |

## 2. Current verdict

**0 of 18 criteria fully pass. 2 are partial. 16 fail.**

The two partial criteria (`R-13`, `R-18`) show what is strong: stage-level reproducibility and a forward ledger. They do not make a campaign ready, because no result has gone through the chain and the forecast object cannot represent a strategy.

## 3. What must be true before experiment 1

The minimum set is R-01, R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12 and R-14. R-03 is an owner prerequisite. R-15, R-16 and R-17 can be true at experiment 1 or shortly after, but must be true before the campaign report is interpreted.

If the owner cannot obtain a licensed panel, the campaign cannot start in the intended form. The fallback is a smaller, public, explicitly retrospective panel with the same manifest and defect tests, labelled `RETROSPECTIVE` and never described as live evidence.

## 4. Readiness gates in sequence

```text
Gate 1  DATA        R-01, R-02, R-03
Gate 2  INFERENCE   R-04, R-05, R-07, R-08, R-09
Gate 3  SELECTION   R-06, R-14
Gate 4  GENERATION  R-10, R-17
Gate 5  MEMORY      R-11
Gate 6  OPERATIONS  R-12, R-15, R-13
Gate 7  FORWARD     R-18
```

A later gate cannot compensate for an earlier failure. A perfect Scout cannot rescue a biased panel. A correct DSR cannot rescue a mixed PBO matrix.

## 5. Campaign shape once ready

| Parameter | Recommended value | Reason |
| --- | --- | --- |
| Hypotheses | 100 pre-registered | The owner's target |
| Hypothesis families | 2–3 | Enough diversity, enough depth |
| Models per hypothesis | 1–3 | Avoid a model zoo |
| Portfolio rules | 1 primary, 2 sensitivities | Equal-weight quantile primary |
| Cost levels | Base, 2×, 3× | Stress, not selection |
| Confirmation | One pre-declared period, disjoint from selection | Honest test |
| Trial budget | Declared and counted | Multiple testing |
| Stopping rule | Budget exhaustion, not first success | Avoid early stopping on noise |
| Forward freezes | At most one per confirmed candidate family | Avoid forecast shopping |
| Human approvals | One for the plan; one per scientific claim | Throughput and authority |
| Expected valid results | 60–80 completed experiments; 10–20 selected; 2–5 confirmed | Planning range, not a promise |

The expected counts are planning assumptions. They are not evidence and should be revised after the first 20 experiments.

## 6. What would make the campaign scientifically weak even if it runs

- A panel that omits delisted firms or uses restated fundamentals at the original date.
- A trial ledger that counts experiments but not variants.
- A confirmation period that overlaps selection.
- A cost model with a single optimistic level.
- A hypothesis set generated after seeing the data.
- A report that lists successes and omits nulls.
- A forward freeze chosen after observing the outcome.
- A quality claim scored by the model that generated the hypotheses.

Any one of these turns 100 experiments into 100 anecdotes.

## 7. Effort estimate

| Work | Estimate | Dependency |
| --- | --- | --- |
| Dataset access and licence | Unknown; owner action | Vendor or public route |
| Dataset builder and tests | 2–4 weeks | Access |
| Inference fixes and tests | 2–3 weeks | None |
| Trial ledger and confirmation split | 2–3 weeks | Inference contract |
| Scout two-stage and evaluation | 3–4 weeks | Two raters |
| Memory and query | 2 weeks | None |
| Dispatcher and run index | 2–3 weeks | None |
| Campaign plan and dry run | 1 week | All above |
| **Total** | **About 12–16 weeks** | Data access is the critical path |

These are engineering estimates. They assume one experienced developer and no external delays. They are not measured.

## 8. The honest readiness statement

Research OS is **not ready** for the 100-experiment campaign today. It is ready to begin the twelve-to-sixteen weeks of work that would make it ready, and the most valuable first step is not more Scout or more statistics. It is the dataset.


---

# H. Executive synthesis

**2026-12-09. Baseline `d5228607`. Read-only research package. No production change.**

## 1. The answer in one page

Research OS has built an unusually strong **scientific control system** and an unusually weak **research engine**. It can hash, freeze, refuse, preserve and report with real discipline. It cannot yet take a hypothesis from a real public or licensed source to a credible result. The binding constraint is no longer caution. It is data, inference correctness and hypothesis feasibility.

The most credible, intelligent and executable version of Research OS is **smaller** than the current repository:

- one point-in-time panel with one manifest;
- one measurement-first Scout;
- three corrected stages (association, prediction, portfolio);
- one conductor with one approval;
- one trial ledger and one confirmation period;
- one typed memory that Scout and the conductor actually read;
- one interface.

Everything else — portfolio optimisers, factor models, bandits, neural networks, multi-agent ideation, graph operators, a second tracker — should wait. None of it changes a decision in the first 100 experiments.

## 2. Strongest existing decisions

1. **Write-once, hash-bound plans and results.** A changed dataset or spec is refused. `verify --rerun` re-derives a result byte for byte. This is the repository's real moat.
2. **The stage separation.** Association, prediction, historical portfolio performance and forward observation are distinct claims with distinct labels and `authorises: []`. Most quant repositories blur them.
3. **Train-only fitting and per-fold tuning.** The staged per-fold selection is the correct fix to a real leakage path. The baseline already refuses to fit a scaler or model on a test row.
4. **Parsimony in models and portfolios.** Six deterministic tabular models and equal-weight quantile legs match the evidence at this data scale better than a model zoo or an optimiser.
5. **Honest negative results and preserved stops.** EXP001 is reported as a failure. Six of the seven historical experiments stopped before performance. Source stops are not reopened. This is rare and valuable.

## 3. Weakest existing decisions

1. **No data plane.** There is no point-in-time panel, no vintage, no delisting return and no builder. Every downstream result is a claim about code, not about markets.
2. **Invalid selection arithmetic.** The deflated Sharpe omits `sqrt(V[SR_n])`; the loop mixes cost and portfolio variants into one PBO matrix; the loop searches cheaper costs until a candidate appears; the trial count is partial; there is no untouched confirmation period.
3. **Scout optimises the wrong thing.** It generates novel mechanisms, not measurable ones. The 17.9 vs 22.5 record is confounded, but its criterion pattern is informative: measurement feasibility 2.21 vs 3.50 and source feasibility 2.42 vs 3.70, while novelty is close (2.62 vs 2.90).
4. **Governance throughput.** At least 17 human-record schemas, 283 documents, 26+ entry points, three conductors and three status vocabularies. The new stack has never run a real campaign. The controls protect procedure more than inference.
5. **Memory is write-only.** Armoury appends; nothing reads it back into Scout or the loop. `brief()` does not filter by hypothesis. Jev's Memory Navigator passes `ledgers=[]`. A hundred experiments would produce hundreds of lessons and little reusable knowledge.

## 4. The five highest-value improvements

| Rank | Improvement | Why it dominates | Effort |
| --- | --- | --- | --- |
| 1 | **Point-in-time data plane** (registry, builder, vintages, delisting, quality gates) | Nothing else can produce a credible result without it | High |
| 2 | **Inference integrity package** (DSR fix, PBO grouping, trial ledger, confirmation split, purge by horizon) | The current selection diagnostics are wrong or incomplete; 100 experiments would be uninterpretable | Medium |
| 3 | **Scout v2** (two-stage diverge→measure, `FORGE-M` memory lane, measurement-ready evaluation with two blinded raters) | Feasibility is the weakest criterion and the highest-leverage fix | Medium |
| 4 | **One campaign conductor and one front door** (dispatcher, one status model, run index, one log) | The owner cannot operate 100 experiments across 26 entry points and three conductors | Medium |
| 5 | **Typed memory and deterministic query** (stable fingerprint, failure classes, blockers, ruled-out families) | Turns 100 experiments into learning rather than 100 records | Medium |

Notice what is not on the list: no new estimator, no new model class, no scheduler, no optimiser, no graph work, no provider comparison.

## 5. What to simplify or remove

- **Remove Jev from the loop.** It writes a report nothing reads. Keep deterministic navigation as an optional reading aid.
- **Remove per-scan Scout approval.** One plan should bind a batch of scans.
- **Remove the adaptive cost/portfolio ladder.** Make costs and portfolio rules fixed stress levels.
- **Remove per-document custody records for bulk licensed data.** Use a dataset manifest and a vendor receipt.
- **Simplify M** into a tiered measurement screen, not a universal gate.
- **Retire `source_search_v1`** after folding any unique validator into Quarry.
- **Archive 67 historical modules** from the live namespace. Do not delete them.
- **Collapse the three conductors and 26+ entry points** into one engine and one dispatcher.
- **Do not delete a single historical byte.** Archive and label.

## 6. The optimal initial hypothesis-generation approach

**Two stages, one batch, one approval.**

1. **Diverge:** 6–8 raw mechanisms with a title, transmission chain and candidate predictor/outcome. No full cards yet.
2. **Measure:** a second call receives the raw mechanisms, a compact archive brief (closed families, exact verdicts, nearest cards, recurring blockers) and a source catalogue. It rejects what has no plausible route and writes 2–4 full cards with a mandatory measurement plan: exact source, field, join key, population, window, expected N, cheapest weakening observation and analyst-hour range.
3. **One strong reasoning model plus one independent critic.** No multi-agent ideation until the two-stage design is measured. Critics stay advisory.
4. **Evaluate on measurement-ready rate,** judged by two blinded human raters, not on novelty prose. Report agreement. An LLM judge may triage, never decide.
5. **Keep `FORGE` as a control arm** and run `FORGE-M` beside it. If memory reduces repeats but also novelty, choose a mix by policy.

This directly targets the measured deficit and preserves the independence that makes the comparison meaningful.

## 7. The optimal initial research loop

**Bounded enumeration with honest selection, not a bandit.**

- Pre-declare 100 hypotheses, 2–3 families, 1–3 models, one primary portfolio rule and three cost levels.
- One owner hash binds the plan, budget, confirmation period, kill rule and stopping rule.
- The conductor runs in order. It does not stop at the first success; it runs to the declared budget.
- Every configuration goes to the trial ledger before or when it runs.
- Whetstone out-of-sample predictions feed Temper with a declared target horizon and `available_at`.
- Candidates are `SELECTED_NOT_CONFIRMED`. One pre-declared run on a disjoint period confirms or rejects them.
- Memory informs the order of equivalent experiments and blocks exact repeats. It never chooses by model score.
- PBO is computed per fixed cost/portfolio rule. DSR uses the full trial count.
- At most one Battle freeze per confirmed candidate family.

A bandit, Hyperband or Bayesian optimiser is a later addition. At 100 cheap experiments, reproducibility and a complete trial count matter more than adaptive allocation.

## 8. Boundaries of the first operational version

| In scope | Out of scope |
| --- | --- |
| US listed equities, daily data | Multi-asset, intraday, options |
| One PIT panel with delisting and vintages | A general expression engine |
| 2–3 hypothesis families | Open-ended factor mining |
| OLS, Ridge, Elastic Net, RF, Extra Trees, HistGradientBoosting | Neural nets, RL, online learning |
| Equal-weight quantile portfolios, inverse-vol and long-only risk-parity sensitivities | Mean-variance or Black-Litterman optimisation |
| Flat-plus-stress cost model, ADV cap | Full market-impact model |
| 100 pre-registered experiments | Unlimited search |
| One confirmation period | CPCV as the primary design |
| Read-only memory and deterministic query | A general knowledge graph |
| At most one forward freeze per family | Live trading or order routing |

## 9. Remaining scientific uncertainties

1. **Data access.** It is unknown whether the owner has WRDS, CRSP, Compustat or another licensed PIT source. Without it, the campaign must use a smaller, explicitly retrospective panel.
2. **The 17.9 vs 22.5 comparison.** It is same-author, single-rater and confounded by different generation conditions. The direction is plausible; the effect size is not established.
3. **Whether measurement-ready rate predicts research value.** It is a good proxy, not a validated endpoint. It must be tracked against freeze and confirmation rates.
4. **Whether tree models add incremental value** at the feature scale Research OS can support. Gu, Kelly and Xiu's gains come from a much larger feature set.
5. **Whether the data biases can be corrected** with the available sources. Delisting, restatement and link-table errors are large and easy to miss.
6. **Whether the campaign will find anything.** The base rate for new anomalies is low. A well-run campaign that finds nothing is a success of method and a null result, not a failure.
7. **Model identity and price.** The specialist report found official pages for the requested models, but no live call has confirmed the returned identity. Re-verify before any provider run.

## 10. What would change this recommendation

- **If a clean PIT panel already exists privately**, the data plane drops from first to third priority and Scout becomes the critical path.
- **If 20 real experiments show no measurement bottleneck**, the two-stage Scout is unnecessary and the effort should move to inference and operations.
- **If the campaign is explicitly exploratory**, a single confirmation period may be enough; a full CPCV protocol is premature.
- **If model prices or access change**, the provider choice changes, but the architecture does not.
- **If the owner wants a public demonstration before a campaign**, build the dispatcher and one honest end-to-end retrospective result first; do not skip the dataset.

## 11. Confidence

| Claim | Confidence | Basis |
| --- | --- | --- |
| Deflated Sharpe is mis-scaled | **High** | Code read; published formula and numerical example checked |
| Loop mixes cost/portfolio variants in PBO | **High** | `_matrix` read; no grouping by rule |
| Loop searches cheaper costs and stops at first candidate | **High** | `cost_index` ladder and `break` read |
| No point-in-time data plane exists | **High** | No builder, registry or panel found |
| Memory is write-only in practice | **High** | `brief()` and Jev `ledgers=[]` read |
| Scout's deficit is feasibility, not novelty | **Medium** | The private record's criterion pattern; confounded |
| Two-stage Scout will improve outcomes | **Medium** | External evidence; not tested here |
| Readiness estimate of 12–16 weeks | **Low** | Engineering judgment; data access unknown |
| Licensed data access exists | **Unknown** | Owner action required |

## 12. Parallel development

This package is read-only and does not compete with the hardening agent. The backlog marks every item that touches the same files: B-03, B-04, B-05, B-06, B-07, B-08, B-09, B-10, B-15, B-17, B-22 and B-26. Sequence those after the hardening branch lands, or coordinate the exact contract change.

The research recommendation does not require a rewrite. It requires four shared objects and one honest selection procedure. That is compatible with the hardening work and much cheaper than another platform layer.

## 13. Final judgement

Research OS does not need more architecture. It needs a dataset, a correct deflated Sharpe, a clean PBO matrix, a trial ledger, a confirmation period, a measurement-first Scout and a memory that is read.

If the owner builds those seven things and resists the temptation to add an eighth, the first 100 experiments will be worth running — even if every one of them is null.


---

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


---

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


---

# Statistics and machine learning: Crucible and Whetstone

**2026-12-09. Research review only. No production code changed. Baseline commit `d5228607da0ae7f410a7440422db62aa6b680ef7`.**

## 1. Scope and evidence

This report covers Crucible (statistical investigation), Whetstone (walk-forward prediction) and their use by Research Loop V001. It does not cover Scout, portfolio construction or PBO.

I read `docs/crucible_v001.md`, `docs/whetstone_v001.md`, `docs/loop_v001.md`, `docs/strategy/next_frontier_review.md`, the Crucible and Whetstone source (`estimators.py`, `data.py`, `contract.py`, `engine.py`, `tuning.py`, `runner.py`), the loop runner, both test files and `requirements-research.txt`. Installed versions are numpy 2.2.6, scipy 1.15.3, statsmodels 0.14.6 and scikit-learn 1.9.1.

The working tree has staged changes by the concurrent engineering agent in Whetstone engine, contract, tuning and runner, and in the loop runner. I reviewed the staged diff but did not edit it. I did not run the test suite or any experiment.

## 2. Verified current state

### 2.1 Crucible

**Core.** One strict spec binds a question, a dataset hash, a design (`CROSS_SECTIONAL`, `TIME_SERIES`, `PANEL`), one estimator (`OLS`, `LOGIT`, `DIFF_IN_MEANS`) and one inference declaration. The plan is hashed before estimation; the result is written once. This is a sound reproducible spine.

**OLS** uses `statsmodels.OLS` with classical, HC3, HAC or cluster covariance. HAC uses the declared lag and a finite-sample correction. Cluster covariance uses the declared cluster column. **Logit** uses classical or HC3 only; separation, non-convergence and one-class outcomes are refused. **Difference in means** uses Welch's test and Cohen's d, refuses controls, and labels the result observational.

**Multiple testing** applies Holm or Benjamini-Hochberg to the declared family; `NONE` is allowed only for a single term. This is correct within its declared scope, but it does not cover undeclared specifications, outcomes or subsamples.

**Diagnostics** include Breusch-Pagan, Jarque-Bera, VIF, condition number, Cook's distance, leverage and lag-1 residual autocorrelation. **Placebo** permutes the outcome and reports an empirical p-value. **Power** uses a two-sided normal approximation with a predeclared effect and SD, and marks `post_hoc_is_evidence: false`.

**Refusals.** `data.py::prepare` applies declared filters, the time window, the point-in-time rule and complete-case handling. Future rows are excluded and counted. Duplicate headers, non-finite values, linked paths, rank deficiency and oversized files are refused.

**Documentation and code conflicts.** These matter because the documentation is the operating contract.

| Documentation claim | Code behaviour | Consequence |
|---|---|---|
| "HAC is accepted only for a single ordered time series" | `contract.py::validate_spec` allows HAC whenever `variables.time` is set, including `PANEL`. `estimators.py::_order` checks unique times only for `TIME_SERIES`. | A pooled panel with duplicate dates can run HAC over pooled rows. The lag counts rows, not periods, so the standard errors are invalid. This is a real defect. |
| "clustering without enough clusters" is refused | `data.py::vectors` refuses fewer than two clusters; `_diagnostics` only warns below 20. | Small-cluster inference can run with, for example, five clusters. |
| "an ill-conditioned design" is refused | `_design` refuses rank deficiency; `_diagnostics` only warns above a condition number of `1e10`. | Near-collinear designs can run. |
| `POINT_IN_TIME: ENFORCED` "fails closed" on future information | Future rows are excluded and counted. | Safe behaviour, inaccurate wording. |
| `UNRESOLVED` is a possible classification | `_primary` never emits it. | Reserved value, not a live branch. |

**The panel gap.** A `PANEL` design requires an entity and either a cluster or a time column. It does not require entity fixed effects, time effects, a within transformation or Fama-MacBeth. In practice `PANEL` is pooled OLS with optional clustered errors. The label suggests more than the code does. If the first campaign includes panel questions, omitted entity heterogeneity is a first-order bias.

**Logit covariance.** A panel binary outcome with repeated entities will understate dependence because only classical or HC3 is allowed. I did not verify whether the pinned statsmodels supports cluster-robust covariance for `Logit`, so I do not recommend enabling it without a test.

### 2.2 Whetstone

**Core.** `WHETSTONE_EVALUATION_SPEC_V001` declares explicit folds, a calendar embargo, a fixed model and fixed parameters (or a per-fold list). Each fold fits a `StandardScaler` and the estimator on training rows only. The baseline is the training-row mean. The result is written once and can be re-derived byte for byte.

**Fold contract.** `train_start <= train_end < test_start <= test_end`; the gap is strictly greater than `embargo_days`; test windows are ordered and non-overlapping. Training windows may overlap earlier test windows. That is normal expanding-window walk-forward, but pooled test periods are then serially dependent, and a later model can train on an earlier test period.

**No target horizon.** The contract has no `target_horizon_days` and no label-end column. An embargo of five days cannot purge a training row whose 20-day forward target ends inside the test window. The documentation admits this, but the contract does not force the user to declare a horizon, so the leak is possible by construction. This is the most serious statistical gap.

**Tuning at HEAD versus staged.** At HEAD, `tuning.py::tune` scores each candidate over all outer folds and selects one global configuration. Because a later training window can include an earlier test period, that choice can let earlier test data influence the earlier evaluation through model selection. The staged change selects one configuration per outer fold on an inner 80/20 time split with an inner embargo, and the loop passes `chosen_by_fold` as `per_fold`. That is the correct fix. It is staged, not in the baseline commit.

**Metrics.** `_period_ic` computes Spearman rank IC per date with at least five entities, then the mean, SD, information ratio, one-sample t-statistic, p-value and a 1,000-draw iid bootstrap interval. The classification requires at least ten periods, mean IC above the declared minimum, `t > 2` and skill above the declared minimum.

**The t-statistic is the weak point.** It assumes independent periods. Financial IC series are autocorrelated and heteroskedastic. The iid bootstrap makes the same assumption, so the interval is too narrow. The documentation says this, but the classification still uses the t-statistic as a pass condition. With six model families, parameter grids and 100 experiments, `t > 2` will produce false positives. The stage does not correct for the number of models or specifications inspected; it delegates that to a campaign ledger that does not yet exist for Whetstone.

**Skill versus baseline.** `1 - MSE / baselineMSE` is pooled over all test rows, against the training mean. It mixes cross-sectional and time-series variation. A model can have positive rank IC and negative pooled R², or the reverse. Rank IC is primary; pooled MSE is a secondary diagnostic that can mislead.

**Model registry.** OLS, Ridge, Elastic Net, Random Forest, Extra Trees and HistGradientBoosting, all deterministic with `random_state=0` and `n_jobs=1`. This is the right breadth for tabular cross-sectional data. The absence of neural networks is not a weakness.

**Feature importance.** First fold only, either standardized coefficients or impurity importance. It is a diagnostic, but impurity importance is biased toward continuous and high-cardinality features.

**Tests.** Whetstone tests cover signal detection, noise rejection, embargo and overlap refusal, tamper refusal, per-fold parameter application and the demo. They do not test that tuning leaves the outer test window untouched. Crucible tests cover supported and contradicted associations, rank deficiency, future exclusion, missing refusal, logit, difference in means and overwrite refusal. They do not test HAC on a panel, small clusters, placebo or power.

### 2.3 Loop integration

`loop_v1/runner.py` runs Crucible, then Whetstone with optional tuning, then builds a Temper dataset from Whetstone predictions. `_handoff` applies each prediction to the next market date, carries it within `max_signal_age_days`, and writes `available_at`. The summary states `handoff_assumption: WHETSTONE_TARGET_IS_NEXT_PERIOD_FORWARD_RETURN`.

That assumption is not checked. Whetstone accepts any target column. A monthly target applied to the next trading date can misalign the signal and the outcome. The loop should declare the target horizon in the Whetstone spec and refuse a mismatch.

`configurations_inspected` counts tuning candidates, or one for an untuned run. It does not count every model, portfolio and cost variant as one selection family. Temper's deflated Sharpe gets `max(trials)` from this count. Better than nothing, but not a campaign-level trial ledger.

## 3. Gap to the product vision

The vision is credible, reproducible evidence and the refusal of unsupported claims. The existing spine is well aligned: strict contracts, hashed plans, write-once results, train-only fitting, explicit refusals and honest labels. The gaps are not estimator breadth. They are inference under dependence and selection.

For one experiment the stack is adequate. For 100 experiments, three things change:

1. **The selection family is large.** Every model, parameter grid, feature set, outcome definition and subsample is a trial. A per-result `t > 2` rule cannot control false discoveries.
2. **Dependence matters more.** Overlapping targets, expanding training windows, clustered entities and autocorrelated ICs narrow the effective sample.
3. **The benchmark must be strong.** "Beat the training mean" is a low bar.

These are targeted fixes, not a redesign. Panel fixed effects, purging by horizon, HAC inference on the IC series, a strong baseline and a campaign trial ledger would materially improve credibility without a new modelling paradigm.

## 4. External research

| Source | Date | Finding | Relevance | Limitation | Evidence |
|---|---|---|---|---|---|
| Harvey, Liu & Zhu, "… and the Cross-Section of Expected Returns", *RFS* 29(1), 5–68. [DOI](https://doi.org/10.1093/rfs/hhv059) | 2016 | A new factor should clear `t > 3.0` after multiple testing. | A single Whetstone `t > 2` is not a finding. A family hurdle is needed. | Calibrated for factor discovery; a heuristic, not a law. | Empirical |
| Bailey & López de Prado, "The Deflated Sharpe Ratio", *JPM* 40(5), 94–107. [DOI](https://doi.org/10.3905/jpm.2014.40.5.094) | 2014 | The best Sharpe from N trials is inflated; DSR uses the trial count and cross-trial variance. | Temper's trial count must include every configuration inspected. | Needs an effective independent N; correlated trials need care. | Methodological |
| López de Prado, *Advances in Financial Machine Learning*, ch. 7. [Publisher](https://www.wiley.com/en-us/Advances+in+Financial+Machine+Learning-p-9781119482086) | 2018 | Purging removes training samples whose label interval overlaps the test; an embargo removes samples after it. | Whetstone has an embargo but no label interval, so it cannot purge. | Needs a known label end; barrier labels complicate it. | Methodological |
| Gu, Kelly & Xiu, "Empirical Asset Pricing via Machine Learning", *RFS* 33(5), 2223–2273. [DOI](https://doi.org/10.1093/rfs/hhaa009) | 2020 | Trees and neural networks beat linear models; gains come from nonlinear interactions. A neural-network decile spread has an annualized Sharpe of 1.35 value-weighted versus 0.61 for OLS in their sample. | Supports keeping nonlinear tree models; does not justify neural networks at Research OS scale. | About 30,000 stocks, 1957–2016, roughly 900 covariates. Not transferable. | Empirical |
| Kelly & Xiu, "Financial Machine Learning", *Foundations and Trends in Finance* 13(3–4), 205–363. [NBER WP 31502](https://www.nber.org/papers/w31502) | 2023 | Survey of ML in financial markets, model comparison and inference. | Supports a small disciplined model set, not a zoo. | A survey, not a benchmark for this repository. | Survey |
| Cawley & Talbot, "On Over-fitting in Model Selection…", *JMLR* 11, 2079–2107. [JMLR](https://www.jmlr.org/papers/v11/cawley10a.html) | 2010 | Non-nested evaluation is optimistic when the same data tune and evaluate; the bias was significant in 11 of 13 benchmarks. | The per-fold tuning change is the right direction. | Classifier benchmarks; principle transfers, magnitude does not. | Empirical |
| Petersen, "Estimating Standard Errors in Finance Panel Data Sets", *RFS* 22(1), 435–480. [Article](https://academic.oup.com/rfs/article/22/1/435/1595671) | 2009 | Firm dependence needs firm clustering; time dependence needs Fama-MacBeth or time clustering; both need a combination. | Directly relevant to `PANEL`. Pooled OLS with HC3 is not enough. | Depends on the source of dependence, which must be justified. | Empirical |
| Abadie, Athey, Imbens & Wooldridge, "When Should You Adjust Standard Errors for Clustering?", *QJE* 138(1), 1–35. [DOI](https://doi.org/10.1093/qje/qjac038) | 2023 | Cluster when the sampling or assignment design creates population clusters, not because the errors differ. | The contract should require a clustering rationale, not just a column. | Design-based; observational finance rarely has a clean assignment. | Methodological |
| Romano & Wolf, "Stepwise Multiple Testing as Formalized Data Snooping", *Econometrica* 73(4), 1237–1282. | 2005 | Stepwise procedures control FWER and are more powerful than single-step methods. | Campaign-level comparison of many models needs this or SPA. | Needs a bootstrap, a benchmark and preserved dependence. | Methodological |
| Diebold & Mariano, "Comparing Predictive Accuracy", *JBES* 13(3), 253–263. | 1995 | Equal expected loss between two forecasts, using a HAC variance of the loss differential. | Whetstone should compare against a strong baseline, not only a skill ratio. | Compares forecasts, not models. | Methodological |
| Chernozhukov et al., "Double/debiased machine learning…", *Econometrics Journal* 21(1), C1–C68. [DOI](https://doi.org/10.1111/ectj.12097) | 2018 | Neyman-orthogonal scores with cross-fitting give valid inference with ML nuisance models. | Only relevant if Research OS asks a causal question. | Needs a treatment and an identification strategy. | Methodological |

## 5. Alternatives compared

| Approach | What it buys | Cost | Main risk | Verdict |
|---|---|---|---|---|
| Entity/time fixed effects in Crucible | Removes omitted heterogeneity bias | Medium | Can absorb the predictor of interest | **Essential** if panels are in scope; refuse absorbed predictors |
| Fama-MacBeth slopes | Robust to cross-sectional correlation | Small | Needs enough periods; ignores time autocorrelation | **High value** as an alternative |
| Two-way clustering | Handles entity and time dependence | Small | Few clusters in one dimension | **High value**; require a minimum |
| Driscoll-Kraay | Handles both dependences in panels | Small | Bandwidth choice; conservative | **Optional** for long panels |
| Purging by horizon | Removes label overlap leakage | Small | Shrinks samples; may refuse folds | **Essential** |
| Combinatorial purged CV | Distribution of OOS paths | Large | Complex to configure | **Defer** |
| Diebold-Mariano | Tests equal forecast accuracy | Small | Compares forecasts, not models | **High value** as a secondary test |
| Romano-Wolf / SPA | Controls data snooping across models | Medium | Family definition; bootstrap cost | **High value** at campaign level |
| Conformal prediction | Prediction intervals under exchangeability | Medium | Exchangeability doubtful in markets | **Defer** |
| Double ML / IV / DiD | Causal estimates with flexible nuisances | Large | Identification assumptions | **Defer**; Crucible is association-only |
| Neural networks | Nonlinear interactions, representation learning | Large | Overfitting on small samples | **Defer** |
| Ensemble of linear and tree | Reduces selection variance | Small | Can hide a failing component | **Optional** robustness variant |
| Robust regression / winsorisation | Limits outlier influence | Small | Can hide genuine extremes | **High value as a declared sensitivity** |

## 6. Recommendations

### 6.1 P0: before the first campaign

**REC-STAT-01 — Purge training rows by the declared target horizon.**
*Disposition:* EXTEND. *Affects:* Whetstone contract, engine, tuning, loop handoff.
Add `target_horizon_days` (or a label-end column) to the spec. For each fold, drop training rows whose label interval `[date, date + horizon]` overlaps the test window. Require `embargo_days >= target_horizon_days` or a documented exception. Refuse a fold that falls below its minimum after purging; never drop the fold.
*Evidence:* López de Prado (2018), ch. 7; the documentation already admits the gap.
*Benefit:* Removes the most plausible leakage path. *Cost:* Small to medium.
*Risk:* Fewer runnable experiments. That is honest.
*Validation:* A synthetic panel with a 10-day target and a planted future signal. The test must fail if a training label crosses into the test window. A 1-day embargo must be refused when the horizon is 10 days.

**REC-STAT-02 — Refuse HAC unless the design is a single ordered time series.**
*Disposition:* SIMPLIFY / FIX. *Affects:* Crucible contract and `_order`.
Enforce `design == "TIME_SERIES"` and unique times for HAC, or implement a panel HAC (Driscoll-Kraay) with a declared bandwidth. Do not leave the permissive path.
*Evidence:* Newey & West (1987); Petersen (2009).
*Benefit:* Prevents invalid standard errors. *Cost:* Small.
*Risk:* Existing panel-HAC specs are refused. That is the point.
*Validation:* A `PANEL` + `HAC` spec is refused; a `TIME_SERIES` with duplicate times is refused.

**REC-STAT-03 — Add entity/time fixed effects, or rename `PANEL` to `POOLED_PANEL`.**
*Disposition:* EXTEND. *Affects:* Crucible contract and estimators.
Implement a within transformation with correct degrees of freedom. Refuse if the primary predictor is absorbed. Record the transformation and the number of effects. If this is not done before the campaign, rename the design so the label does not overpromise.
*Evidence:* Petersen (2009); Abadie et al. (2023).
*Benefit:* Removes a first-order omitted-variable bias. *Cost:* Medium.
*Risk:* Fixed effects can absorb the economic variation of interest. The refusal rule and a within-vs-between decomposition are essential.
*Validation:* A synthetic panel with a correlated entity effect. Pooled OLS must be biased; fixed effects must recover the true slope. A time-invariant predictor must be refused.

**REC-STAT-04 — Create a campaign-level trial ledger and a selection hurdle.**
*Disposition:* EXTEND. *Affects:* Search, Armoury, Loop, Whetstone, Temper.
Append every model, parameter grid, feature set, outcome, subsample and portfolio/cost variant to one ledger before or when it runs, including failed and unresolved attempts. Use it for a campaign-level correction: at minimum a Harvey-Liu-Zhu `t > 3` screen; better, a Romano-Wolf or SPA stepdown against a declared benchmark. Do not let a single `t > 2` be final.
*Evidence:* Harvey et al. (2016); Bailey & López de Prado (2014); Romano & Wolf (2005).
*Benefit:* Makes the 100-experiment programme interpretable. *Cost:* Medium.
*Risk:* Undercounting defeats the purpose. The runner must write the ledger, not the researcher after seeing results. Harvey warns that `t > 3` can itself encourage mining.
*Validation:* Simulate 100 null models. The campaign procedure must keep false discovery near its declared level; the per-result rule will not. The ledger must count tuning candidates and failed runs.

**REC-STAT-05 — Use HAC or a block bootstrap for rank-IC inference.**
*Disposition:* OPTIMISE. *Affects:* Whetstone `_period_ic` and `evaluate`.
Replace the iid bootstrap with a stationary or moving-block bootstrap, or compute a Newey-West standard error for the mean IC with a declared lag. Report IC autocorrelation. Keep the t-statistic as descriptive. With ten periods, use a small-sample correction and state that inference is fragile.
*Evidence:* Newey & West (1987); Diebold & Mariano (1995).
*Benefit:* More honest uncertainty; fewer spurious passes. *Cost:* Small.
*Risk:* HAC with few periods is itself unreliable.
*Validation:* An autocorrelated IC series. The iid interval must under-cover; the block/HAC interval must be closer to nominal.

**REC-STAT-06 — Compare against the strongest simple baseline.**
*Disposition:* EXTEND. *Affects:* Whetstone engine and contract.
Add at least two baselines: the training mean and a one-feature linear model or the previous period's target. Report incremental skill and rank IC against each. If the model cannot beat the strongest simple baseline, `INCREMENTAL_SKILL_SUPPORTED` should not be available.
*Evidence:* Gu, Kelly & Xiu (2020) use a three-characteristic OLS benchmark because it is strong; Diebold & Mariano (1995).
*Benefit:* Prevents a weak model from passing against a naive baseline. *Cost:* Small to medium.
*Risk:* Many current passes may become nulls. That is a scientific gain, but campaign yield expectations must change.
*Validation:* A weak signal plus a strong one-feature predictor. The model must fail against the strong baseline even if it beats the mean.

### 6.2 P1: high value before or during validation

| ID | Recommendation | Disposition | Change and benefit | Cost | Risk | Validation |
|---|---|---|---|---|---|---|
| REC-STAT-07 | Cross-sectional R² or within-date MSE | OPTIMISE | Aligns accuracy with the rank-IC question; avoids contradictory pooled R² | Small | More metrics invite cherry-picking; declare one primary | Common time effect with no cross-sectional signal: pooled R² positive, within-date near zero |
| REC-STAT-08 | Predeclared robustness set | EXTEND | Winsorisation, outlier exclusion, alternative covariance, subsample; report all | Small–medium | Multiplies trials; the ledger must count them | One influential outlier; both base and winsorised results reported, no silent switch |
| REC-STAT-09 | Studentized placebo | OPTIMISE | Uses the declared covariance; respects dependence | Small | More compute; logit permutations fail often | Heteroskedastic errors: raw placebo over-rejects, studentized closer to nominal |
| REC-STAT-10 | Simulation-based power, or label the current check a lower bound | OPTIMISE | Stops a predeclared number being read as a guarantee | Small–medium | Simulation assumptions may be wrong; report them | Clustered design where normal approximation says 200 rows but simulation says 800 |
| REC-STAT-11 | Tests for tuning leakage | OPTIMISE | Planted outer-test signal must not change chosen parameters | Small | A synthetic test can miss a real-data path; review the code too | The test fails if `tune` reads outer test rows |
| REC-STAT-12 | Declare target semantics in the loop handoff | OPTIMISE | Horizon, frequency and construction; refuse a mismatch | Small | New manifest field; versioned contract change | A monthly target must be refused by the loop |

### 6.3 P2 and P3

| ID | Recommendation | Disposition | Priority | Why not now |
|---|---|---|---|---|
| REC-STAT-13 | Fama-MacBeth slopes | EXTEND | P2 | Fixed effects are the first fix; FM is a second estimator |
| REC-STAT-14 | Diebold-Mariano as a standard paired test | EXTEND | P2 | Useful only after a strong baseline exists |
| REC-STAT-15 | Campaign SPA/stepdown | EXTEND | P2 | Needs the trial ledger first; `arch` 7.2 provides SPA and StepM if needed |
| REC-STAT-16 | Conformal prediction intervals | DEFER | P3 | Rank IC is the decision metric; exchangeability is doubtful |
| REC-STAT-17 | Double ML / IV / DiD | DEFER | P3 | Crucible claims association only; no identification strategy |
| REC-STAT-18 | Quantile regression or Bayesian hierarchical models | DEFER | P3 | No predeclared distributional or pooling question |

### 6.4 Machine learning

**REC-ML-01 — Keep the six-model registry.** *Disposition:* KEEP. *Priority:* P0.
OLS, Ridge, Elastic Net, Random Forest, Extra Trees and HistGradientBoosting cover linear, regularised, bagged and boosted tabular models. Do not add neural networks, autoencoders or reinforcement learning. Gu, Kelly and Xiu's gains come from large feature sets and nonlinear interactions; Research OS does not yet have that scale. *Validation:* a bake-off on the first 10 experiments. If linear and tree models are indistinguishable after the campaign correction, reduce the registry rather than expand it.

**REC-ML-02 — Add one interaction-aware linear variant only for small feature sets.** *Disposition:* EXTEND. *Priority:* P2.
For at most about ten features, add Ridge or OLS with declared pairwise interactions. This tests the main reason trees beat linear models without automatic interaction search. *Risk:* more parameters and a larger family. *Validation:* a pure interaction target; the linear model fails, the interaction model recovers it.

**REC-ML-03 — Add declared, train-only feature transformations.** *Disposition:* EXTEND. *Priority:* P1.
Add a `transforms` block with fixed choices: winsorise at declared quantiles, cross-sectional rank, log, difference. Fit any data-dependent transform on training rows only, inside each fold. Record the transform hash in the plan. *Risk:* every transform is a researcher choice; the ledger must count it. *Validation:* a transform fitted on the full panel must be refused or produce a different hash; test rows must not influence it.

**REC-ML-04 — Tighten tuning minimums.** *Disposition:* OPTIMISE. *Priority:* P1.
The staged per-fold selection is correct. Add a minimum number of inner validation periods (not two), a minimum number of inner entities per period, and the inner IC dispersion. *Validation:* a no-signal panel should show chosen parameters varying randomly across folds, not a stable false winner.

**REC-ML-05 — Replace single-fold impurity importance with fold-averaged permutation importance.** *Disposition:* OPTIMISE. *Priority:* P2.
Impurity importance is biased and comes from one fold. Average permutation importance over test folds, or report standardized coefficients for linear models and label tree importance unstable. *Validation:* a duplicated feature; impurity splits credit, permutation shows substitution.

**REC-ML-06 — Keep the ensemble as a robustness variant, not a registry entry.** *Disposition:* EXTEND. *Priority:* P2.
Average the best linear and best tree prediction within each fold. Do not make it a tuning dimension. *Validation:* a linear-correct synthetic dataset; the ensemble should not materially beat the linear model.

**REC-ML-07 — Defer regime models until the label is point-in-time.** *Disposition:* DEFER. *Priority:* P2.
A simple declared interaction is enough. A full hidden Markov model or regime classifier adds leakage and interpretation risk. *Validation:* a full-sample regime label must be refused by the point-in-time check.

**REC-ML-08 — Defer online learning, neural networks and reinforcement learning.** *Disposition:* DEFER. *Priority:* P3.
They add compute, tuning and failure modes without a demonstrated question. The repository's advantage is auditability, not model complexity.

## 7. Essential, optional and over-engineering

**Essential for the first 100 experiments**

1. Correct panel inference: fixed effects or an explicit pooled label; covariance matched to the dependence.
2. Purging by target horizon, with refusal when a fold is too small.
3. A campaign-level trial ledger and selection hurdle. `t > 2` on one result is not enough.
4. A strong simple baseline and a paired comparison.
5. HAC or block-bootstrap uncertainty for rank IC.
6. Reproducible transforms and the existing train-only fitting.
7. The six-model registry, unchanged.

**High value, not blocking**

Fama-MacBeth; Diebold-Mariano; a predeclared robustness set; a studentized placebo; simulation-based power; fold-averaged permutation importance; a simple ensemble.

**Over-engineering for this stage**

Neural networks, autoencoders, reinforcement learning; full combinatorial purged CV before the single-path purge works; conformal intervals for a rank decision; Double ML, IV or DiD without a causal question; Bayesian hierarchical models or model averaging; automatic feature or interaction search; online learning; a large model zoo with per-model tuning.

The test is simple: does the addition change a research decision in the first 100 experiments? If it only changes the sophistication of the output, defer it.

## 8. Uncertainties

- I did not run the tests or any experiment. Behavioural claims come from reading the code and tests.
- The concurrent agent may change the staged tuning code before it is committed.
- I did not verify cluster-robust covariance for `Logit` on statsmodels 0.14.6, so I do not recommend enabling it without a test.
- The Harvey-Liu-Zhu `t > 3` threshold is a factor-literature calibration, not a universal rule. Harvey warns that treating it as a target can increase data mining.
- The Gu-Kelly-Xiu Sharpe comparison is from their sample and design. It is not an expected Research OS result.
- A campaign-level false-discovery procedure needs a well-defined family. The trial ledger is the prerequisite; until it exists, any correction is only as good as the declared family.
- Purging and fixed effects will reduce the number of runnable experiments. The campaign plan should expect that.


---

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


---

# Evidence acquisition and investigation preparation: research review

**2026-12-09. RESEARCH REVIEW; READ-ONLY. NO ACQUISITION, MODEL CALL OR STUDY.** Scope: Quarry, Source Retrieval V001, Source Custody V001, Source Search V001, Discovery Lab, Measurement Gate M, the Anvil handoff and the Level A readiness gate. Weight about 10%.

Baseline: `d5228607da0ae7f410a7440422db62aa6b680ef7` (2026-12-09). The working tree also holds uncommitted changes by the parallel engineering agent in `whetstone_v1`, `temper_v1`, `crucible_v1`, `loop_v1` and `artifact_v1/runtime.py`. Those files are outside this report. No production file was changed.

---

## 1. Scope and evidence

Read in full or in part:

- Docs: `docs/quarry_v001.md`, `docs/source_retrieval_v001.md`, `docs/source_custody_v001.md`, `docs/strategy/discovery_lab_design.md`, `docs/strategy/measurement_gate_m.md`, `docs/strategy/measurement_gate_campaign_report.md`, `docs/open_source_landscape_v001.md`.
- Code: `quarry_v1/{contracts,acquisition,evidence,io}.py`, `source_v1/{contracts,retrieve,stops,store,transport}.py`, `source_custody_v1/custody.py`, `discovery/review.py`, `study_readiness_v1/{gate,approval}.py`.
- Tests: the seven focused suites for these modules.

The parallel agent's work on leakage, tuning and recovery does not overlap this review. I did not re-audit the historical EXP004/EXP006/EXP007 reports line by line; I use their recorded opening verdicts and the repository summaries. Section 9 restates that limit.

The seven modules hold about 6,600 lines of Python and about 3,700 lines of focused tests:

| Module | Lines |
| --- | ---: |
| `source_v1` | 1,400 |
| `quarry_v1` | 671 |
| `source_custody_v1` | 230 |
| `discovery` | 1,997 |
| `study_readiness_v1` | 543 |
| `source_search_v1` | 466 |
| `sec_pilot` | 1,282 |

This is real engineering. The question is whether it buys research throughput.

---

## 2. Verified current state

### 2.1 What the components do

| Component | Verified behaviour | Verified limit |
| --- | --- | --- |
| Source Retrieval V001 | One exact-URL HTTPS GET per request, DNS pinning, no redirects, identity encoding only, receipt per response, immutable derived result. | Tested offline and on a loopback TLS server only. No owner scope, stop attestation or live attempt exists. |
| Quarry V001 | Create-only custody of an explicitly supplied local file; exports a text inspection record and the Jev input. | `import-file` refuses `QUARRY_SUPPLY_V002`. No acquisition dispatcher. |
| Source Custody V001 | Turns one verified receipt into one Quarry package, with a named human's claims record. | Synthetic fixtures only. No real custody exists. |
| Source Search V001 | Inspects bytes that are already supplied. | No dispatcher, HTTP client, subprocess or writer. It is not a search engine. |
| Discovery Lab | Append-only hash-chained ledgers; a mechanical M checklist that reports blockers and never passes; append-only dispositions. | No live campaign. The SH09 control was built with knowledge of the answer. |
| Study Readiness V001 | Builds a review request with eight `PENDING` checks; `verify` needs an SSH signature and trust file outside the checkout. | Emits no readiness. A real review needs a human who inspected the exact study. |
| `sec_pilot` | Accession-specific SEC ingestion and replay from the earlier phase. | Source-specific allowlists. Historical, not a general route. |

### 2.2 Hard limits in the contracts

- `MAX_BYTES = 16 * 1024 * 1024` per response; at most 8 attempts, 256 requests and 128 MiB per scope; at most 32 exact URLs per request.
- Redirects and non-identity encodings are refused.
- The stop snapshot must be `COMPLETE` and fresh. A new `*stop*.json` in a scanned directory makes it stale until a human rebuilds and re-attests it.

The SEC `companyfacts.zip` archive and a Compustat extract are far larger than 16 MiB, and vendor CDNs often redirect. The component cannot fetch the cheapest primary-source panels even if an owner wanted it to.

### 2.3 The chain from a public URL to a usable dataset does not exist

I traced every hop. The chain stops before a dataset:

1. **Source Retrieval** fetches one document and verifies the transfer.
2. **Source Custody** turns the receipt into a Quarry package, with a human claims record.
3. **Quarry export** extracts quoted byte ranges for human inspection and Jev.
4. **Discovery Lab** records an observation only if a human supplies the value, units, entity, period and four clocks. The Level A packet accepts a value by `JSON_POINTER` from UTF-8, or by `HUMAN_PASSAGE`.
5. **Search, Pipeline and Loop** take a caller-supplied dataset file and a declared SHA-256. `pipeline_v1/runner.py` only checks that the file exists and matches the hash.

No component parses a filing into a numeric panel, joins it to prices, or writes a research dataset. That work is manual and outside the repository. For about 100 experiments, this is the binding constraint, not the number of gates.

### 2.4 Human-authored records in the path

The custody path holds six human records. Two are per document; the rest are per scope or snapshot:

| # | Record | Author | Frequency |
| --- | --- | --- | --- |
| 1 | Quarry route registry | Owner | Scope |
| 2 | Quarry acquisition scope | Owner | Scope |
| 3 | Source Retrieval owner scope | Named human | Scope |
| 4 | Stop attestation | Named human | Snapshot (re-attested when stops change) |
| 5 | Quarry retrieval claims | Named human | Per receipt (per document) |
| 6 | Human inspection record | Named human | Per handoff |
| 7 | M review (six judgments) and `M_PASSED` disposition | Named human | Per candidate version |
| 8 | Level A review: eight signed checks plus external trust | Named human | Per packet |

A campaign of 100 hypotheses that each needs one primary document therefore needs about 200 per-document records, four scope-level records, 100 M reviews and a Level A review for any study that proceeds. That is not a 100-experiment system. It is a 10-document system with a 100-document ambition.

Some of this is deliberate and good: a named human must attest identity claims, and a human must judge M. The problem is the ratio of records to scientific decisions, and the fact that most records concern transfer and identity, not the economic object.

### 2.5 Where the controls do not reach

The controls are strongest on transfer provenance and weakest on the biases that break panel research:

- No dataset builder, so no as-of join, vintage column or delisting-return handling in code.
- No link-table validity check across a panel. Level A checks one join path for one study.
- No revision or restatement history. A value is "verified" against one source version.
- No automated coverage or missingness report over a panel.

These are the failure modes that Shumway (1997), Banz and Breen (1986) and Lyle, Siano and Yohn (2024) document. The design spends most of its effort on the document and little on the panel.

---

## 3. Why past investigations stopped

The repository preserves the reasons. They cluster into three groups.

| Record | Recorded stop | Group |
| --- | --- | --- |
| EXP004 (price momentum) | 26 execution gaps; exact-date provider-class/session-opening bars not certified; no no-fill policy | Execution and identity |
| EXP006 (SEC Item 2.02) | Historical population, acceptance-date provenance and cover-page identity failed | Population and identity |
| EXP007 (congressional purchases) | House-only original-source gate failed | Source coverage |
| SH09 (offshore predecessor cleanup) | Lease, excluded-asset and financial-support schedules omitted; two 403 denials; original motion not acquired | Document availability |
| F19 (assessment credits) | No same-state/cohort predictor–outcome join; annual, long-duration economics | Measurement join |
| Measurement campaign (8 families) | 0 of 8 original claims passed M; EF06 v2 passed only as a different, gross-book reformulation and was rejected for investment priority | Distinctive predictor |

The source and execution gates did their job: they stopped unsupported claims. The deeper pattern is that each hypothesis was investigated as a single documentary object, from a standing start, with no reusable panel behind it. Four of eight families could not produce one original field. The bottleneck is upstream evidence supply, not the strictness of the final gate.

The measurement campaign's own table makes this explicit: 19 original-source starts, 17 browser searches, 9.44 MiB downloaded, 0 full M passes, and a recommendation of zero further acquisition. That is honest. It also shows that the acquisition method cannot reach the research object at an acceptable rate.

---

## 4. Gap to the product vision

The vision is a system that conducts about 100 controlled experiments and accumulates knowledge. The current evidence layer is built for a smaller, different task: proving that one unusual document is what it claims to be.

| Vision need | Current state |
| --- | --- |
| Many hypotheses per unit time | One exact URL per attempt; 16 MiB cap; six human records |
| Reusable panel | No dataset builder, panel registry or vintage handling |
| Search for evidence | `source_search_v1` inspects supplied bytes only; no search dispatcher |
| Cheap primary source route | SEC APIs and bulk files exist but exceed transfer limits and are not wired |
| Licensed data | No licensing register; no route for WRDS, Sharadar or similar |
| Automated quality checks | None over datasets; manual review per document |
| Reproducible dataset versions | Pipeline hashes a supplied file; nothing builds or versions it |

Two governing assumptions are in tension. Measurement Gate M assumes a *distinctive documentary predictor*: one unusual field that makes the claim different. That is right for novelty hypotheses such as F19 or SH09. It is a poor fit for a factor study whose predictor is a known accounting or price field. Applying M to every hypothesis turns a novelty screen into a universal tax.

The second tension is between custody and science. Source Custody protects identity and transfer. It cannot tell you whether the number is right for the period, whether the security existed, or whether the field was later restated. Those are the questions a 100-experiment campaign asks.

---

## 5. External research

All sources were opened on 2026-12-09. Evidence type: **empirical**, **official** or **standard**.

| Source | Finding | Relevance and limitation | Type |
| --- | --- | --- | --- |
| [SEC EDGAR APIs](https://www.sec.gov/edgar/sec-api-documentation) (2025-04-08) | No key; submissions and XBRL JSON; nightly bulk ZIPs; typically under a minute behind filings. | Cheapest primary route. `frames` aligns facts to calendar periods; the SEC warns that reporting dates differ. Not point-in-time. | Official |
| [SEC fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) (2021-03-23) | Max 10 requests/second; declared User-Agent; unclassified bots refused. | Sets a safe ingestion limit. Does not license redistribution. | Official |
| [Banz and Breen (1986)](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1986.tb04548.x) | Standard Compustat adds look-ahead and ex-post-selection bias; portfolio returns differ from an unbiased database. | Supports point-in-time data. US sample; mechanism still applies. | Empirical |
| [Shumway (1997)](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1997.tb03818.x) | Missing delisting returns average about −30%; most negative delists are surprises. | A panel without them overstates returns. CRSP-specific. | Empirical |
| [Elton, Gruber and Blake (1996)](https://academic.oup.com/rfs/article-abstract/9/4/1097/1580100) | Funds that disappear do so after poor performance; survivorship bias is measurable. | Same logic for any universe that drops failures. Mutual funds, not equities. | Empirical |
| [Ince and Porter (2006)](https://onlinelibrary.wiley.com/doi/10.1111/j.1475-6803.2006.00189.x) | Naive Datastream use changes inferences; explicit screens restore CRSP-like results. | Cleaning rules must be explicit and versioned. International focus. | Empirical |
| [Lyle, Siano and Yohn (2024)](https://business.columbia.edu/sites/default/files-efs/imce-uploads/ADP/Fall%202024/Lyle%20Siano%20Yohn%202024.pdf) | Compustat re-standardisation adds look-ahead bias; variability about 100–144% of the prior figure; earnings sign flips about 14%. | Strongest recent case for vintage-aware fundamentals. Working paper. | Empirical |
| [Rewriting CRSP's History](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/rewriting-crsps-history-impact-of-altered-monthly-returns-on-asset-pricing/FBA15C0054A0B4A27D983E307A64149F) (2026-11) | Old and new CRSP tapes differ through reinvestment, revisions and IPO backfilling; unconditional premia barely move. | Record the tape version. Monthly returns. | Empirical |
| [WRDS Compustat Point in Time](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence) (2026-12-05) | `comp_pit` covers 1980-02 to 2026-11, updated quarterly. | Ready PIT fundamentals if access exists. Subscription; not verified here. | Official |
| [WRDS CRSP–Compustat link](https://wrds-www.wharton.upenn.edu/pages/wrds-research/database-linking-matrix/linking-crsp-with-compustat) | CCM is a separate product; link validity runs from `linkdt` to `linkenddt`. | Linking needs validity windows, not CUSIP matching. Subscription. | Official |
| [Sharadar terms](https://sharadar.com/terms) | Personal-use licence only; professional and institutional use are not permitted. | Cheap delisted-inclusive prices may not be usable. Terms change. | Official |
| [Sharadar prices](https://sharadar.com/prices) | 21,000 stocks and 10,000 funds, listed and delisted, from 1997; $9–$69 per month. | Possible low-cost panel. Not PIT fundamentals; licence restriction. | Official |
| [Alpha Vantage](https://www.alphavantage.co/support) | Free tier 25 requests/day; full history premium. | Too small for a campaign panel. | Official |
| [yfinance](https://github.com/ranaroussi/yfinance) | Unofficial; not affiliated with Yahoo; Yahoo's API is for personal use only. | Smoke tests only. No PIT guarantee; adjusted prices change. | Official |
| [OpenAlex API](https://help.openalex.org/api/authentication) (2026-11-29) | No key; free key gives 10× budget; 10/s keyless, 30/s with key; CC0 metadata. | Practical literature discovery. Imperfect coverage labels. | Official |
| [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication) | No signup; polite pool; 10 DOI lookups/s and 3 queries/s; most metadata CC0. | Reliable DOI and retraction metadata. Some abstracts copyrighted. | Official |
| [W3C PROV-O](https://www.w3.org/TR/prov-o/) (2013-04-30) | Standard vocabulary for entities, activities and agents. | Portable provenance shape; needs a profile. | Standard |
| [RO-Crate 1.3.0](https://zenodo.org/records/20720080) (2026-06-22) | JSON-LD packaging of data, code, context and reuse terms. | Inspectable outside this repository; heavier than JSON. | Standard |
| [FAIR principles](https://pmc.ncbi.nlm.nih.gov/articles/PMC4792175) (2016-03-15) | Findable, accessible, interoperable, reusable data with provenance and licences. | A checklist, not an implementation. | Standard |
| [Peng (2011)](https://www.science.org/doi/10.1126/science.1213847) | Reproducibility means data and code are available for re-analysis. | Dataset and build script belong in the artifact. Short perspective. | Empirical |

### What the evidence says together

For 100 experiments, the largest scientific risks are:

1. **Delisting and survivorship.** A panel that drops failed firms overstates returns (Shumway; Elton et al.).
2. **Look-ahead through restated fundamentals.** The value you see today was not public then, at sign-flip magnitude for some items (Lyle et al.; Banz and Breen).
3. **Link errors.** CUSIP reuse and link windows break joins silently (WRDS CCM).
4. **Tape and revision differences.** Results move when a vendor rewrites its own history (JFQA 2026).

None of the four is fixed by a better document custody record. All four are fixed in a dataset builder with vintages, delisting returns, link windows and versioned tapes. That is the central finding of this review.

---

## 6. Alternatives

| | A. Current document custody | B. Dataset-first, document-second | C. Automated crawler |
| --- | --- | --- | --- |
| Scientific validity | High on identity; low on panel bias | High on both if the builder checks vintages and delistings | Low without controls; silent errors likely |
| Cost per experiment | High: six records, manual extraction | Low: one build, reused | Low per page; high maintenance and legal risk |
| Time to 100 experiments | Not reachable | Reachable | Reachable but unsafe |
| Reproducibility | Strong per document | Strong per dataset version | Weak without extra work |
| Fit to vision | Poor | Good | Poor |

**Recommendation: B.** Keep the document path for the distinctive variable. Put the panel underneath it.

---

## 7. Recommendations

Priorities: P0 before the first campaign, P1 before or during initial validation, P2 after first results, P3 later.

**REC-EVID-1 — Dataset registry and manifest. EXTEND. P0.**
One `DATASET_MANIFEST_V001` per version: schema, row count, keys, as-of rule, source, retrieval date, licence, known gaps, build-script hash, file hashes. One owner approval binds the manifest, not each URL. The pipeline already binds a dataset by hash but records nothing about it. Benefit: one approval covers thousands of rows. Cost: about 200 lines and one schema. Risk: a weak manifest can launder a bad dataset. Validation: rebuild twice and require identical hashes; a deleted row must be refused.

**REC-EVID-2 — One licensed point-in-time panel. EXTEND. P0.**
Use CRSP/Compustat via WRDS if institutional access exists; otherwise SEC XBRL plus a licensed price source. Record the licence. Do not use yfinance or the Alpha Vantage free tier for campaign data. Benefit: removes the per-hypothesis acquisition start. Cost: subscription and setup; access unknown. Risk: terms may forbid redistribution, so data stays private. Validation: for 20 random firm-quarters, compare the stored value with the filing as of that date.

**REC-EVID-3 — Build the dataset builder first. EXTEND. P0.**
A deterministic builder for link windows, as-of joins, delisting returns, share adjustments and vintage selection, with a build report on coverage, missingness and exclusions. This is where the measured biases live. Benefit: the highest validity gain per line of code. Cost: 500–1,000 lines and a test panel. Risk: subtle join bugs. Validation: inject a delisting and a restatement; the builder must show the delisting return and the old value on the old date.

**REC-EVID-4 — Dataset-level custody for bulk data. SIMPLIFY. P1.**
Keep `QUARRY_RETRIEVAL_CLAIMS_V001` for a hand-read document. For a licensed panel, accept one dataset-level record with vendor, version and licence. A vendor panel's identity is not in doubt; its version is. Benefit: removes hundreds of records. Cost: one schema variant. Risk: less per-document scrutiny. Validation: a changed vendor version must be refused.

**REC-EVID-5 — Event-driven stop attestation. SIMPLIFY. P1.**
Attest the stop inputs once per scope and re-attest only when a new stop record appears. Keep software stops additive and never removable by software. The current rule re-attests when any new `*stop*.json` appears, even when unrelated, which turns a safety rule into a recurring tax. Benefit: fewer interruptions. Cost: a small change in `stops.py`. Risk: a stale snapshot. Validation: an unrelated stop file must not block; an affected host must still refuse.

**REC-EVID-6 — Add an authorised search route. EXTEND. P1.**
A bounded search over EDGAR full text (since 2001), OpenAlex and Crossref, with a query budget and recorded results. Search results are candidates, not evidence. Scout and Discovery cannot find sources today; `source_search_v1` only inspects supplied bytes, so every past campaign used browser search outside the system. Benefit: cheaper discovery and a real audit trail. Cost: moderate. Risk: drift and rate limits. Validation: replay a fixed query set and require the same candidates.

**REC-EVID-7 — Automatic dataset quality gates. EXTEND. P1.**
Checks on every version: schema, duplicate keys, coverage by period, missingness, restatement count, delisting coverage, link-window violations. Human review of documents does not scale; mechanical checks do. Benefit: catches expensive errors early. Cost: low to moderate. Risk: false confidence if checks are shallow. Validation: seed each defect in a fixture; every one must fail.

**REC-EVID-8 — Cap the document path at one primary source per hypothesis. OPTIMISE. P1.**
Use Source Retrieval and Quarry for the distinctive variable only, with a per-hypothesis document budget. The path is good at what it does but too expensive to be general. Benefit: keeps the strongest control where it matters. Cost: none. Risk: a claim may need two documents. Validation: track documents per completed experiment.

**REC-EVID-9 — Tier the Level A review by mode. SIMPLIFY. P2.**
`EXPLORATORY` studies need three signed checks: source meaning, historical join, selection history. `CONFIRMATORY` studies keep all eight plus external trust. Eight checks are proportionate for a result treated as evidence, not for a labelled exploratory association that cannot authorise anything. Benefit: makes the first campaign possible without weakening confirmatory standards. Cost: a small gate change. Risk: over-reading exploratory output; the label and `authorises: []` already guard this. Validation: three checks verify an exploratory packet and refuse a confirmatory one.

**REC-EVID-10 — M as a novelty screen, not a universal gate. OPTIMISE. P2.**
Exempt hypotheses on a registered panel with known fields from the distinctive-predictor requirement. Keep all six for documentary and reformulated claims. M was created for unusual economic objects. Benefit: removes a false blocker. Cost: a rules version and a test. Risk: a weak hypothesis could pass as "standard". Validation: a panel claim must still pass units, outcome, join, timing and materiality.

**REC-EVID-11 — Fold `source_search_v1` into Quarry, or retire it. CONSOLIDATE or REMOVE. P2.**
Its only capability is inspecting supplied bytes, which Quarry export also does with stricter provenance. Two paths invite drift. Benefit: less code. Cost: low. Risk: historical tests change. Validation: the public suite passes with one path.

**REC-EVID-12 — Rights and licence register. EXTEND. P2.**
Record access, use and redistribution rights per source, with the exact terms and date checked. Sharadar excludes professional use; WRDS restricts redistribution; SEC content is public but not a blanket licence. Benefit: avoids a legal problem after the science. Cost: low. Risk: terms change. Validation: the builder refuses a dataset without a rights record.

**REC-EVID-13 — Portable provenance export. EXTEND. P3.**
Add a PROV/RO-Crate-compatible export next to the JSON. The current records are excellent but readable only by this code. Benefit: easier external audit. Cost: moderate. Risk: a second format to keep correct. Validation: an external RO-Crate validator accepts a synthetic package.

---

## 8. The smallest credible evidence pipeline for 100 experiments

**Answer.** Four components, in this order:

1. **Dataset registry and builder.** One licensed panel, one manifest, one deterministic build, automatic quality checks, a rights record. Built once, reused by every experiment.
2. **Experiment binder.** Each hypothesis binds a dataset version, as-of rule, predictor, outcome, baseline and falsifier. Crucible, Whetstone and Temper already do this. No new gate is needed.
3. **Primary-document path.** Source Retrieval, Custody and Quarry, used once per hypothesis where a distinctive variable needs an original. One claims record, one inspection.
4. **Tiered review.** Mechanical checks plus M for documentary claims; three signed checks for exploratory studies; eight plus trust for confirmatory studies.

Everything else is optional for the first campaign.

**Keep unchanged.** Named-human claims for hand-read documents. Software stops that are additive and never removed by software. The hash-chained ledger. The refusal to fabricate missing values. The separation of `PASS`, `FAIL` and `NOT_COMPUTED`.

**Simplify or remove.**

| Control | Verdict | Reason |
| --- | --- | --- |
| Per-receipt claims for bulk licensed data | Simplify | Identity is a vendor question |
| Stop attestation per snapshot | Simplify | Event-driven attestation gives the same protection |
| 16 MiB and 32-request limits for dataset transfer | Replace | They fit single documents, not panels |
| Redirect refusal for vendor downloads | Review | Legitimate CDNs redirect; handle allowlisted hosts |
| M as a universal gate | Optimise | It is a novelty screen |
| Eight signed checks for exploratory work | Tier | Proportionate only for confirmatory results |
| `source_search_v1` | Consolidate or remove | Duplicates Quarry inspection without adding search |

**Must not be removed.** The ban on fabricating missing outcomes; the distinction between missing data and a falsified mechanism; human authority over M and dispositions; the refusal to let an assistant sign.

---

## 9. Uncertainties

- **No live retrieval has run.** The transport is tested on a loopback TLS server. Real DNS, CDNs, rate limits and robots.txt behaviour are unverified.
- **Access is unknown.** I cannot tell whether the owner has WRDS, CRSP or Compustat access. REC-EVID-2 depends on it.
- **Licence terms change.** Sharadar's terms and prices were read on 2026-12-09. They may differ later.
- **Historical reports were read in summary.** The EXP004 26-gap detail, EXP006 provenance chain and EXP007 House gate were not re-audited line by line. Their verdicts classify the stop type; they do not re-open it.
- **No throughput measurement exists.** The record count is derived from the contracts and documented flow, not a timed live run. The 100-experiment estimate assumes one document per hypothesis.
- **The dataset-first design is untested here.** Its validity claim rests on the cited empirical work and on where the biases occur. It needs the PIT audit in REC-EVID-2 and the defect tests in REC-EVID-3 and REC-EVID-7.

**Bottom line.** The evidence controls are well built and honestly documented. They protect the wrong layer for a 100-experiment campaign. Move the scientific safeguards to the dataset: vintages, delisting returns, link windows, versioned builds and mechanical quality checks. Keep the document path for the one unusual field that makes a hypothesis different. That change, not another gate, is what makes the campaign possible.


---

# Architecture, usability and operational efficiency

**Research OS review · 2026-12-09 · baseline `d5228607da0ae7f410a7440422db62aa6b680ef7` · read-only review**

This report covers component boundaries, duplication, operational cost and the interface the owner must use. It proposes a smaller front door and one artefact owner. It does not propose a rewrite.

The tree also holds uncommitted work by the concurrent engineering agent: `artifact_v1/runtime.py`, changes to the Crucible, Whetstone, Temper and Loop runners, `tests/offline_inventory.json` and `AGENTS.md`. All measurements describe that tree at about 23:00 on 2026-12-09, not a clean commit.

## 1. Measurements

| Metric | Value | Method |
| --- | ---: | --- |
| Python files under `src/` | 370 | `find` |
| Lines of Python | 53,766 | `wc` |
| Mean file size | 145 lines | computed |
| Test files / lines / declared methods | 117 / 21,923 / 1,597 | `find`, `grep` |
| Markdown documents in `docs/` | 283 | 282 indexed + `INDEX.md` |
| Lines of documentation | 55,042 | computed |
| Doc lines per source line | 1.02 | computed |
| CLI entry points (`__main__.py`) | 32 | `find` |
| `argparse` subcommand definitions | 184 | `grep add_parser` |
| Distinct quoted `*_Vnnn` schemas | at least 32 | `grep` |
| Human-record schemas (approval, attestation, scope, claims, review) | at least 17 | `grep` |
| Files importing `hashlib` | 109 | `grep -rl` |
| Exclusive-create sites | 66 | `grep` |
| `.lock` references | 54 | `grep` |
| Canonical-JSON definitions or `sort_keys` calls | 45 | `grep` |
| Modules importing `logging` | 0 | `grep -rl` |
| `print(` calls | 279 | `grep` |
| Top-level modules in `src/research/` | 96 | `ls` |
| Those matching a historical campaign family | 67 | `grep -cE` |
| Commits in 90 days / authors | 376 / 1 | `git log` |
| Git tags / licence file | 0 / none | `git tag`, `ls` |
| Packaging files (`pyproject`, `setup`, `Makefile`) | none | `ls` |
| Import: `src.research.cli` / `loop_v1` / `temper_v1` | 0.51 / 0.82 / 0.39 s | `time` |
| One test module (`tests.test_crucible_v1`) | 5.8 s | `time` |

Two ratios matter. Documentation equals code: 55k doc lines against 54k source lines. The written contract, not the code, is the main product. And the interface has grown faster than its users: 32 entry points for one author. That is the central usability finding.

## 2. Verified current state

### 2.1 The artefact owner is good

`src/research/artifact_v1/__init__.py` is small and strict. `out_path` refuses symlinks, junctions and private directories. `read_json` refuses duplicate keys, non-finite numbers and invalid JSON. `write_once` uses exclusive create, checks byte equality on repeat and calls `fsync`. `hash_file` streams. `runtime.py` gives a subprocess-free platform label.

This is the scientific spine in code: one byte identity per artefact, one refusal if the bytes differ.

### 2.2 Adoption is partial, and that is the main duplication risk

`artifact_v1` is imported by the Crucible, Whetstone, Temper, Loop, Pipeline, Search and PBO runners and by `phase3d/proof.py`. But the three stage runners import only `artifact_v1.runtime.platform_label`. They keep local copies:

| File | Local helpers | Lines |
| --- | --- | --- |
| `crucible_v1/runner.py` | `read_json`, `_write_once` | 41, 48 |
| `whetstone_v1/runner.py` | `read_json`, `_write_once` | 35, 50 |
| `temper_v1/runner.py` | `read_json`, `_write_once` | 36, 51 |

`AGENTS.md` says shared create-once writes, hashing and strict JSON reads live in `artifact_v1`, and that Search, PBO and the pipeline must use that owner. That is true for the conductors, not for the stages they call.

The copies are similar but not identical: each uses its own error class and its own strict-JSON wrapper. A change to newline normalisation, key order or duplicate-key policy can drift between the stage that writes `result.json` and the loop that re-verifies it. That is a hash-integrity risk, not style.

### 2.3 Four orchestration layers, three status vocabularies

1. **Legacy experiment CLI.** `src/research/cli.py` has 20 commands. `python -m src.research` runs this path. Its help does not list Crucible, Whetstone, Temper, Search, Pipeline or Loop.
2. **Operator V001.** `src/research/operator/` is 2,496 lines; `profile.py` alone is 915.
3. **Search and Pipeline.** Search runs declared hypotheses. Pipeline calls Search, then PBO, then a Battle freeze. Together 570 lines of runner plus 304 of contract.
4. **Loop V001.** 672 lines. It calls the three stages directly and does not call Search.

The three conductors total about 1,200 lines of runner code. Pipeline and Loop both reproduce preflight, stage sequencing, summary writing, report writing and event binding. Their status names differ: `STALE_INPUT` and `ARTIFACT_MISSING` versus `ARTIFACT_CHANGED`, plus lock errors in Armoury and Battle. A portfolio of 100 runs needs one status model.

### 2.4 Entry points and verbs are inconsistent

| Component | Verbs |
| --- | --- |
| Crucible, Whetstone, Temper | `plan`, `run`, `verify`, `demo` |
| Search | `run`, `status` |
| Pipeline, Loop | `check`, `run`, `status` |
| Battle | `freeze`, `observe`, ledger checks |
| Armoury | `append`, `brief`, `verify` |
| Scout scan | `configure`, `scan` |
| Operator | `plan`, `run`, `continue`, `status`, `report` |

A user cannot guess the verb. They must read eight documents.

### 2.5 Observability is absent

There is no logging module in `src/` and no event log outside per-run artefacts. Output is 279 `print` calls. Each conductor writes its own `events.jsonl`, with different formats and no cross-run query. Per-run `status` is good. It cannot answer: which runs are stale, which failed, which wait on a horizon, and what the last 20 experiments cost.

### 2.6 Onboarding is under-engineered

A clean clone needs Python 3.11+, four requirements files in the right order, and repo-root execution (`python -m src.research...`). Two runners add `tests/` to `sys.path` directly. The full suite needs ignored private originals. Direct dependencies are pinned; there is no transitive lock. The hashes protect the science, but the environment that produced a hash is not itself locked.

For one owner on one Windows host this cost is low. It becomes high for a second operator, a reviewer or an agent.

### 2.7 Positive findings

- Layer direction is mostly clean: `src/research` imports `src.nexus` six times and `src.presentation` once, inside a `cli.py` branch. No stage/presentation cycle.
- The offline guard is strong: an audit hook denies network, subprocess, private reads and writes outside scratch. 918 selected tests pass on Windows and 893 on Linux, per `docs/offline_ci_hardening.md`.
- The artefact and lock design is honest. It refuses rather than repairs.

## 3. Duplication and complexity

**F1. Three create-once implementations and 45 canonical-JSON sites.** `canonical()` is defined in `spec.py`, `custom_signals.py` and `sec_pilot/parsing.py`; `graph/ai_review.py` has its own `canonical_sha256`. `docs/offline_ci_hardening.md` warns against one global serialiser because line endings are context-specific. That is reasonable for the Graph closure, whose implementation hash depends on its bytes. It does not justify four live copies of the same primitive. Rule: one canonicaliser for new artefacts; frozen copies only where a hash depends on old bytes.

**F2. Three conductors, about 1,200 lines.** Pipeline calls `search_v1.controller`; Loop has its own `_stage()` that plans, runs and verifies a module. Both write `summary.json`, `report.md`, an event chain and a source record. Both validate a manifest and refuse a changed dataset. The split is not accidental — fixed order versus adaptive — but they share most of their preflight and output contract, and they already use different status names.

**F3. Ninety-six top-level modules, 67 historical.** `exp004_*` (19), `item202_*` (18), `congress_*` (5), `house_*` (4), plus FDA, procurement, merger and phase scripts. These are frozen evidence code and must not be deleted: they produced hash-bound reports and some tests use them. They still sit in the live namespace and make "what is live?" a research question.

**F4. Largest files.** `graph/pilot.py` 1,348; `graph/ai_review.py` 1,005; `operator/profile.py` 915; `automation_v001/pipeline.py` 751; `source_v1/retrieve.py` 725; `loop_v1/runner.py` 672; `exploratory_v001/runner.py` 629; `graph/operators.py` 614. Eight files exceed 600 lines.

I did not compute cognitive complexity. Measure only these eight first. The metric is contested: a 2023 empirical study found it predicts understandability about as well as traditional measures. File size and change frequency are cheaper and more honest.

**F5. Configuration debt.** The loop manifest binds a dataset hash, three stage templates, model variants with tune grids, portfolio variants, cost variants and seven rules. The owner writes this JSON by hand. `check` returns a plan hash, but it does not scaffold a missing field or explain a type error in the owner's terms.

**F6. Approval surface.** At least 17 named human-record schemas exist, each with its own validator and document. Many are frozen and hash-bound, so they cannot be merged now. But the owner must learn a different record per gate. One envelope with a `kind` field is a P2 change, after the campaign.

**F7. Documentation is a coordination cost.** 283 documents, 15 areas, 33 owner-decision documents. The index and search are good. But "what is live?" returns 282 summaries, many saying PROPOSED, NOT ACTIVE or unauthorised. The repo needs one generated "live surface" page, not more prose.

## 4. Gap to the vision

| Vision need | Current state | Gap |
| --- | --- | --- |
| One approval per campaign | Loop has one hash confirmation | Works, but only for Loop; other paths have their own gates |
| 100 experiments | Loop caps at `max_experiments` and runs sequentially | No portfolio view, scheduler, parallel run or cost roll-up |
| Reproducible evidence | Byte hashes, create-once, verify | Partial: stage writers bypass the shared owner |
| Accumulated memory | Armoury JSONL, Graph, docs | Per-run memory; no cross-run query |
| Efficient operation | 32 entry points, 3 status vocabularies, 0 logs | High manual cost per campaign |
| External credibility | No licence, no tags, no packaging | FAIR R1.1 (licence) fails today |

## 5. External research

| Source | Date | Finding | Relevance | Limitation | Type |
| --- | --- | --- | --- | --- | --- |
| Sculley et al., [Hidden Technical Debt in ML Systems](https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf) | 2015-12 | Names glue code, pipeline jungles, configuration debt, dead experimental paths | Matches 96 modules, four conductors, hand-written JSON | Google-scale experience, no controlled study | Industry experience |
| Sculley et al., [High-Interest Credit Card of Technical Debt](https://research.google.com/pubs/archive/43146.pdf) | 2014-11 | Obsolete experimental paths interact; re-examine and remove | Supports quarantining historical modules | Same | Industry experience |
| Sandve et al., [Ten Simple Rules](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285) | 2013-10-24 | Record how each result was produced; archive tool versions; version scripts | Confirms hash-and-verify; flags the missing environment lock | Guidance | Methodology |
| Wilson et al., [Good Enough Practices](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1005510) | 2017-06-22 | One driver script; eliminate duplication; keep raw data | Supports one dispatcher and the archive split | Small-team scope | Guidance |
| Wilkinson et al., [FAIR Principles](https://www.nature.com/articles/sdata201618) | 2016-03-15 | R1.1 licence, R1.2 provenance, F1 persistent identifier | Provenance strong; licence and persistent IDs absent | Not enforced | Standard |
| [DVC Data Pipelines](https://doc.dvc.org/start/data-pipelines/data-pipelines) | accessed 2026-12-09 | `dvc.yaml`/`dvc.lock` give reproducible stages and caching | Confirms declared pipelines and locks | Another source of truth | Tool docs |
| [Kedro + DVC](https://docs.kedro.org/en/stable/integrations-and-plugins/dvc) | accessed 2026-12-09 | Each dataset must be added by hand; code and parameters not tracked explicitly | Shows DVC would not replace byte binding | Vendor docs | Tool docs |
| [Prefect](https://docs.prefect.io/orchestration) | accessed 2026-12-09 | State tracking, retries, resume from last success | The missing operational layer for 100 runs | Server/cloud surface | Tool docs |
| [ZenML: Dagster vs Prefect](http://www.zenml.io/blog/dagster-vs-prefect) | 2026-07-22 | Dagster is asset-first with lineage and staleness | Asset/stale model matches artefacts | Vendor comparison | Secondary |
| Winters et al., [Software Engineering at Google, ch. 16](https://abseil.io/resources/swe-book/html/ch16.html) and [21](https://abseil.io/resources/swe-book/html/ch21.html) | 2020 | One Version; monorepo; dependency policy | Supports one pinned dependency set | Google-scale | Industry experience |
| Campbell, [Cognitive Complexity](https://www.sonarsource.com/docs/CognitiveComplexity.pdf) | 2023-08-30, v1.7 | Measures control-flow understandability | Useful for the eight large files | Definition, not validation | Metric spec |
| [Empirical evaluation of Cognitive Complexity](https://www.sciencedirect.com/science/article/abs/pii/S0164121222002370) | 2023-03 | Predicts understandability about as well as traditional measures | Argues against a new gate on faith | One study | Empirical |
| [Hypothesis](https://hypothesis.readthedocs.io/) | accessed 2026-12-09 | Property-based tests with shrinking | Fits canonical JSON, hashing and matrix invariants | Learning cost; slower | Tool docs |
| [Property-Based Testing in Practice](https://dl.acm.org/doi/10.1145/3597503.3639581) | 2024-04 | Strong on complex code; writing properties is hard | Use on core primitives only | One company, interviews | Empirical |
| [mutmut](https://github.com/boxed/mutmut) | accessed 2026-12-09 | Mutation testing; Windows starts a process per mutant | Scoped use on `artifact_v1` | Slow; equivalent mutants | Tool docs |
| [Workflow-ready software](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009823) | 2022-03-24 | Byte-level reproducibility via checksums and consistent serialisation | Supports the existing hash design | Guidance | Methodology |

## 6. Alternatives

| Option | Benefit | Cost | Verdict |
| --- | --- | --- | --- |
| Dagster, Prefect or Temporal | Durable state, retries, lineage UI, scheduling | Server or cloud surface, second authority, new failure modes | **DEFER.** Revisit at more than one operator or host, or parallel campaigns. |
| DVC | Standard data and pipeline versioning | Manual tracking; duplicates byte hashes | **REJECT.** Current binding is stronger here. |
| MLflow or W&B | Tracking UI and metric comparison | Second authority; schema mismatch | **REJECT** now. A read-only index gives most of the value. |
| Click or Typer | Less CLI boilerplate | New dependency; project rule | **REJECT.** Use `argparse` with one dispatcher. |
| Keep 32 entry points | No migration risk | 32 mental models; hard to document | **REJECT.** |
| Keep three conductors | Each matches a contract | Drift and duplicated sequencing | **REJECT** long term; migrate with hash-parity tests. |
| Read-only run index | One status view; portfolio queries | 3–5 days | **ACCEPT.** |
| Packaging and one lock | Onboarding and environment reproduction | 1–2 days | **ACCEPT**, minimally. |

## 7. Recommendations

Priorities: **P0** before the 100-experiment campaign; **P1** before or during initial validation; **P2** after first results; **P3** later.

### REC-ARCH-1 — One command surface (P0)

**Current.** 32 entry points; `python -m src.research` runs the legacy 20-command CLI.
**Proposed.** One dispatcher with groups `run`, `status`, `report`, `doctor`, `scout`, `source`, `memory`, `experiment`. Stage modules keep their entry points for tests. The documented path is:

```text
python -m src.research run     --plan campaign.json --out runs/X --owner NAME --confirm <hash>
python -m src.research status  --out runs/X
python -m src.research status  --all
python -m src.research report  --out runs/X
python -m src.research doctor
```

**Benefit.** One interface to learn and document. **Cost.** 3–5 days. **Risk.** Import cycles if the dispatcher loads every stage eagerly; use lazy imports. **Validation.** A test that every entry point is reachable through the dispatcher.

### REC-ARCH-2 — Finish `artifact_v1` adoption in the three stages (P0)

**Current.** Local `read_json` and `_write_once` in Crucible, Whetstone and Temper.
**Proposed.** Use `artifact_v1.read_json` and `write_json_once`, with a thin wrapper for stage error types. Keep frozen Graph canonicalisation where its hash depends on the bytes.
**Benefit.** One newline, duplicate-key and symlink policy; removes hash drift between stage result and Loop verifier. **Cost.** 1–2 days. **Risk.** Exact error strings in tests. **Validation.** Golden hash fixtures before and after; byte equality.

### REC-ARCH-3 — One conductor with three modes (P1)

**Current.** Search, Pipeline and Loop each sequence stages and write a summary.
**Proposed.** One engine with `FIXED`, `PIPELINE` and `ADAPTIVE` modes. Shared preflight, manifest validation, stage execution, event chain, summary, report and status.
**Benefit.** Removes about 1,200 lines of duplicated sequencing and three status vocabularies. **Cost.** 1–2 weeks. **Risk.** Frozen output formats; use hash-parity fixtures, and defer until after the first campaign if time is short. **Validation.** Existing Pipeline and Loop tests pass unchanged; identical summary hashes on synthetic fixtures.

### REC-ARCH-4 — Read-only run index and `status --all` (P1)

**Current.** Per-run status only.
**Proposed.** A derived SQLite or JSONL index: run id, mode, approval hash, stage, last event, stale/missing flag, horizon, trial count. It is never authoritative and can be rebuilt.
**Benefit.** The operational answer for 100 runs. **Cost.** 3–5 days. **Risk.** Index drift; rebuild from artefacts and flag a stale index. **Validation.** Rebuild equals scanned result; tampering shows `STALE_INPUT`.

### REC-ARCH-5 — Configuration scaffolding (P1)

**Current.** Hand-written manifest, three templates and variant lists.
**Proposed.** `research plan --template loop > loop.json` with explicit `UNKNOWN` fields; `check` reports missing fields as a numbered list, not a trace.
**Benefit.** Cuts the most common failure mode. **Cost.** 2–3 days. **Risk.** Templates fossilise; generate them from the live contract. **Validation.** Clone to `check` pass in under 15 minutes.

### REC-ARCH-6 — Quarantine historical campaign code (P1)

**Current.** 67 of 96 top-level modules are historical.
**Proposed.** Move them to `src/research/archive/` with a README mapping each family to its report and commit. Keep reproduction commands. Do not delete or rewrite.
**Benefit.** About 30 live top-level modules; a legible surface. **Cost.** 1 day plus test updates. **Risk.** Import paths in tests and reports. **Validation.** Public suite and offline inventory pass.

### REC-ARCH-7 — Minimal packaging and environment lock (P1)

**Current.** No `pyproject.toml`, lock or tag; four requirements files; repo-root only.
**Proposed.** Add `pyproject.toml` (metadata, Python floor, tool config), a generated lock, and a `Makefile` with `setup`, `check`, `test`, `docs`, `demo`, `clean`. Tag the campaign baseline.
**Benefit.** Reproducible onboarding for a second operator or agent. **Cost.** 1–2 days. **Risk.** Editable-install assumptions; keep `python -m` working. **Validation.** Clean clone reaches `make check` on Windows and Linux.

### REC-ARCH-8 — Licence decision and release tags (P1, owner act)

**Current.** No `LICENSE`; 0 tags; README says public visibility grants no redistribution rights.
**Proposed.** The owner chooses a licence and tags the baseline. FAIR R1.1 requires a clear licence, and an untagged commit cannot be cited reliably.
**Benefit.** Legal clarity and citability. **Cost.** Hours. **Risk.** This is an owner legal decision; assistants must not choose a licence. **Validation.** `LICENSE` exists and is linked; `git tag` lists the baseline.

### REC-ARCH-9 — One structured run log (P1)

**Current.** 0 logging modules, 279 prints, per-run formats.
**Proposed.** The dispatcher appends one JSONL record per command: timestamp, command, argument hash, run id, exit, duration, artefact hashes. No secrets.
**Benefit.** Observability and cost accounting without OpenTelemetry. **Cost.** 2 days. **Risk.** Sensitive paths; reuse the private-path refusal. **Validation.** Every command emits one record; a scan finds no key material.

### REC-ARCH-10 — Property-based tests for core invariants (P2)

**Current.** 1,597 example-based tests.
**Proposed.** Add Hypothesis as a dev-only dependency for `canonical`, `write_once`, `read_json` and the PBO matrix validator. Add a scheduled, scoped mutmut run on `artifact_v1`.
**Benefit.** Finds edge cases in the code that protects every hash. **Cost.** 2–3 days. **Risk.** Slow tests; keep them in the dev suite. **Validation.** Mutation score above an agreed floor; no runtime dependency added.

### REC-ARCH-11 — Complexity budget for eight files (P2)

**Current.** Eight files over 600 lines, largest 1,348.
**Proposed.** Measure the eight once with `radon` or a cognitive-complexity linter. Set a ratchet: no new file over 600 lines and no new function over 80 lines without a recorded reason. Do not add a SonarQube gate.
**Benefit.** Stops the next `pilot.py`. **Cost.** Half a day. **Risk.** Metric theatre; the 2023 JSS study shows weak predictive power. Use it as a conversation aid. **Validation.** Report checked in CI as information only.

### REC-ARCH-12 — Record the decision not to adopt orchestration tools (P3)

**Proposed.** Record trigger conditions: more than one operator, more than one host, parallel campaigns, or scheduled runs. Until then keep the hand-rolled conductor and file-and-hash store.
**Benefit.** Avoids a second authority. **Cost.** None. **Risk.** Revisiting too late; the triggers handle it. **Validation.** A decision record with triggers and a review date.

## 8. Target layout

```text
src/research/
  core/        # artifact_v1, hashing, canonical JSON, locks, ids, errors, status
  stages/      # crucible, whetstone, temper (+ pbo)
  memory/      # armoury, battle, graph, discovery
  scout/       # generation, critic, evaluation, quarantine
  sources/     # retrieval, custody, quarry
  campaigns/   # one conductor: FIXED | PIPELINE | ADAPTIVE
  archive/     # frozen exp002–EXP007 code, read-only
  cli/         # one dispatcher, lazy imports
```

This is a move, not a rewrite. Contracts stay. Only the front door and the shared primitives change.

## 9. Before the first campaign

**P0:** one dispatcher (REC-ARCH-1); finish `artifact_v1` adoption (REC-ARCH-2).
**P1:** one conductor with modes (REC-ARCH-3); one status model and portfolio index (REC-ARCH-4); configuration scaffolding (REC-ARCH-5); quarantine historical code (REC-ARCH-6); packaging, lock and tag (REC-ARCH-7); licence decision (REC-ARCH-8); structured run log (REC-ARCH-9).

**Do not delete** frozen campaign modules, hash-bound documents, the Operator, the legacy experiment CLI or the Nexus adapter. Quarantine or leave them. Deleting frozen evidence code is not an optimisation.

**Do not add** Dagster, Prefect, Temporal, DVC, MLflow, SonarQube or a second database authority. None solves a problem the system has today.

## 10. The one interface

The owner should use five verbs for a campaign: `run`, `status`, `status --all`, `report`, `doctor`. `run` consumes the one approval hash. `status` is read-only. `status --all` is the portfolio view. `report` regenerates the human summary. `doctor` checks Python, dependencies, private paths, locks and the index.

Everything else is a power-user path. The design target is five commands for the owner and one artefact owner for the system.

## 11. Uncertainties

- I did not run the full suite; 5.8 s is one module. Total runtime is unknown.
- I did not compute cognitive complexity or coverage. The live/dead split among the 67 campaign modules comes from names and docs, not import analysis.
- The concurrent agent may change the stage runners after this snapshot. Recheck `git status` before acting on F1.
- Licence, tag and packaging choices are owner decisions.
- The 17 approval schemas are a lower bound from quoted schema names.
- The “80% shared preflight” claim is inspection-based, not a measured diff.


---

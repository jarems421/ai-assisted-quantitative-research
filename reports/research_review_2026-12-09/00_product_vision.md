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

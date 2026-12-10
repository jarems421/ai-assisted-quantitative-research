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

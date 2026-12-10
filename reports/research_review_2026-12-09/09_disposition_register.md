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

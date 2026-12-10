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

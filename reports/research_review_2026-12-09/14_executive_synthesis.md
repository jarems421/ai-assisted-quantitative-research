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

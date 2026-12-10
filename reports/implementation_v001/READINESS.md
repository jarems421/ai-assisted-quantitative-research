# Research OS readiness reassessment

**2026-12-10. Integrated branch `development/operational-v1`. Synthetic and offline evidence only. No real data, provider call, order or authority.**

This reassessment replaces the per-workstream tables. It uses the original 18 criteria and then separates six different questions that a single percentage would hide.

## 1. The 18 criteria

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** | `LAB_DATASET_V002` builds one panel from retained inputs with observation, availability, ingestion and target clocks. It is verified by re-derivation. No licensed PIT panel exists. |
| R-02 | Dataset builder correctness | **PASS** | Duplicate keys, future availability, clock-order errors, non-finite prices, unlicensed sources, conflicting corporate actions and a manifest that disagrees with its hashed spec are refused. A caller who rewrites both the manifest and the spec and recomputes the spec hash can change a label; identity is not provenance. Synthetic defect fixtures include delisting, restatement and split cases. |
| R-03 | Data-licence clarity | **EXTERNALLY BLOCKED** | No licence record exists for a real panel. `docs/data_access_v001.md` lists routes and conditions. Only the owner can grant a licence or spend. |
| R-04 | Correct deflated Sharpe | **PASS** | The golden test reproduces SR0 0.1132 and DSR 0.9004. The final candidate uses the complete selection-family count and the family's cross-trial Sharpe dispersion. The null-estimator approximation is recorded but cannot qualify a candidate. |
| R-05 | Clean PBO matrix | **PARTIAL** | Grouped CSCV over all completed base variants with identical portfolio and cost rules, including failed variants. Each candidate needs its own group pass. Synthetic groups pass. No real comparable family has been tested, and cost-level variants are not in the matrix. |
| R-06 | Complete trial ledger | **PASS** | Hash-chained ledger records every executed stage, tuning candidate, cost variant, error and the confirmation run. The final trial count is fixed before final evaluation. Legacy Search/Pipeline paths are unchanged. |
| R-07 | Untouched confirmation period | **PASS** | The confirmation panel is fixed before the run, starts after the selection range, is written once and retunes each fold on its own training rows. Both ranges are bound in the plan and rechecked. |
| R-08 | Purge by target horizon | **PASS** | Outer folds purge training rows whose target reaches the test start. Inner tuning applies the same purge, then `embargo + horizon + 1`. Confirmation folds use the same gap. |
| R-09 | Dependence-aware inference | **PARTIAL** | PANEL + HAC is refused. Rank-IC inference remains iid, and the Whetstone baseline is still the training mean. |
| R-10 | Measurement-ready Scout | **PARTIAL** | The measurement plan is mandatory, the brief is hash-bound and criticism is anchored. `intelligence_v1/operational.py` now runs one objective through a lane, three critics, one refinement and a handoff validated against the exact Lab field set, and defers a card with a named reason instead of declaring it. The generation and memory endpoints are executable but `NOT_RUN`: no two-rater human evaluation exists, so no measurement-ready rate can be claimed. |
| R-11 | Active memory | **PARTIAL** | A campaign can declare a memory root, reads a brief before each experiment, records the brief hash and writes a fingerprint. The intelligence index reads campaign ledger rows. `intelligence_v1/operational.py` records the brief hash in the batch identity, and `consumers.scout_feedback` turns a diagnosis into prompt guidance. The fixture demo shows a prior record in the next prompt and card. No real campaign has consumed the handoff, and no campaign writes a `MEMORY_QUERY` journal entry itself; both remain owner actions. |
| R-12 | One campaign entry point | **PARTIAL** | `lab_v1` is the canonical conductor and the only one extended. Search, Pipeline and Loop V001 remain for historical artifacts, so an operator can still choose a legacy path. |
| R-13 | Reproducibility | **PARTIAL** | Stage `verify`, dataset re-derivation, ledger re-derivation and `status` artifact checks exist. A whole campaign has not been re-derived byte for byte in a second clean checkout. |
| R-14 | Campaign pre-registration | **PASS** | One path-independent `plan_sha256` binds the dataset, spec hashes, tiers, policy, budgets, maximum PBO, confirmation procedure and range, optional handoff and optional memory root. Run refuses any other hash. |
| R-15 | Operability at 100 runs | **PARTIAL** | `lab_v1 index` reports status across Lab runs. A 100-experiment campaign has not run, and there is no cross-component index. |
| R-16 | Review tiering | **PARTIAL** | `STANDARD` and `HIGH` are declared before results and bound in the plan. The investigation seed now carries the tier. Execution gates are still identical, so a tier label is not evidence of a separate review. |
| R-17 | Independent quality evaluation | **PARTIAL** | The blinded harness requires explicit human sources and two raters. Three operational comparisons are now declared and executable offline: generation lanes, deterministic interpretation against the stage prior, and memory enabled against disabled. An arm that cannot deliver a batch is recorded as `ARM_FAILED`. No human has rated anything and no provider was activated, so every score is still `NOT_RUN`. |
| R-18 | Forward plan | **PARTIAL** | A confirmed candidate can freeze one scalar `BATTLE_FORECAST_V001` in a Battle ledger. Battle V002 strategy-state scoring, paper accounting and monitoring are not fed by the Lab. |

Summary: **PASS 6** (R-02, R-04, R-06, R-07, R-08, R-14), **PARTIAL 11** (R-01, R-05, R-09, R-10, R-11, R-12, R-13, R-15, R-16, R-17, R-18), **FAIL 0**, **EXTERNALLY BLOCKED 1** (R-03). Total 18.

## 2. Six different questions

| Dimension | Assessment | What supports it |
| --- | --- | --- |
| 1. Engineering completeness | **Substantial** | Four workstreams are merged, all focused suites pass, the reviewed inventory validates, the docs index rebuilds, and one campaign runs end to end on synthetic data. The intelligence loop now runs an objective to a validated handoff, gives Jev four consumers, records the brief hash in the batch identity and proposes bounded adaptive children with parent links and trial accounting. Gaps: the campaign does not yet consume the handoff itself, no campaign writes a `MEMORY_QUERY` journal entry, and the Lab does not create a Battle strategy state. |
| 2. Mathematical and scientific validity | **Verified in the tested paths; not proven in general** | DSR and CSCV reproduce published examples. Target-horizon purge is tested at inner and outer boundaries. Confirmation never uses confirmation outcomes. The trial count is order-independent. Corrections removed a real inner-tuning leak, a misleading DSR basis and an unusable PIT confirmation clock. Remaining: iid rank-IC inference, a mean baseline, and no real-data dependence test. |
| 3. Operational readiness | **Pilot-ready offline; not owner-ready** | One command surface, one plan hash, a run index, create-once artifacts and clear refusal messages. Caveat: the 10-experiment rehearsal produced no eligible candidate under the declared dispersion, so the design needs either a stronger mechanism or a larger evidence base before a real pilot can confirm anything. No installer, no clean-environment CI result yet, and no recovery rehearsal for a crash lock on a real run. |
| 4. Real-data readiness | **Externally blocked** | No licence, no vendor extract, no WRDS or Loughborough confirmation, no custody record for a real panel. `docs/data_access_v001.md` gives the routes and the exact owner actions. |
| 5. Empirical research effectiveness | **Not established** | Every result is synthetic. The demo shows the software can confirm a strong synthetic signal and refuse a weak one. It says nothing about markets. |
| 6. Prospective validation | **Not started** | One scalar forecast can be frozen. No horizon has closed, no observation exists, and no Battle V002 strategy state has been scored. |

A single "percent complete" would mix these. The honest statement is: the engineering and the offline scientific method are substantially complete; real-data readiness, empirical effectiveness and prospective validation are not.

## 3. Conditions for the 10-experiment pilot

1. A licensed, delisting-inclusive, point-in-time panel and a named licence.
2. Owner approval of the data spend, with a recorded budget.
3. A custody record for the exact extract.
4. Ten predeclared hypotheses and three dataset-bound stage specs each.
5. A verified later, disjoint confirmation panel fixed before the run.
6. An owner-approved `plan_sha256`.
7. Storage and retention terms.
8. No live provider, order or capital authority in the path.

Items 1–3 and 7 are external. Items 4, 5 and 6 are preparation the owner and the operator can do with the current code. Item 8 is already true.

## 4. Conditions for a 100-experiment campaign

The 10-experiment conditions, plus:

- a run index that covers every artifact root, not only Lab;
- tier-specific review evidence, not only a tier label;
- a real Battle strategy state and a scored prospective observation;
- a memory query that demonstrably changes the next declared experiment in a real campaign, not only in the fixture demonstration;
- a clean-environment verification on Ubuntu and Windows CI;
- a byte-for-byte campaign re-derivation.

None of these is demonstrated at 100-run scale in this branch.

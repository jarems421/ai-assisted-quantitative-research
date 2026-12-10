# Research OS readiness reassessment

**2026-12-10. Integrated branch `development/operational-v1`. Synthetic and offline evidence only. No real data, provider call, order or authority.**

This reassessment replaces the per-workstream tables. It uses the original 18 criteria and then separates six different questions that a single percentage would hide.

## 1. The 18 criteria

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** | `LAB_DATASET_V002` builds one panel from retained inputs with observation, availability, ingestion and target clocks. It is verified by re-derivation. No licensed PIT panel exists. |
| R-02 | Dataset builder correctness | **PASS** | Duplicate keys, future availability, clock-order errors, non-finite prices, unlicensed sources, conflicting corporate actions and a manifest that disagrees with its hashed spec are refused. A caller who rewrites both the manifest and the spec and recomputes the spec hash can change a label; identity is not provenance. Synthetic defect fixtures include delisting, restatement and split cases. |
| R-03 | Data-licence clarity | **EXTERNALLY BLOCKED** | No licence record exists for a real panel. `docs/data_access_v001.md` lists routes and conditions. Only the owner can grant a licence or spend. |
| R-04 | Correct deflated Sharpe | **PASS** | The golden test reproduces SR0 0.1132 and DSR 0.9004. The final candidate uses one complete selection-family count and the dispersion of the **same** strategies, in the same per-period units. Cost stress and tuning candidates are reported beside it, never added silently, and a sensitivity is recorded. The null-estimator approximation cannot qualify a candidate. A null control passes 0 of 40 replications. |
| R-05 | Clean PBO matrix | **PASS** | Grouped CSCV over all completed base variants in a **declared** comparison family with identical portfolio and cost rules, including failed variants. A mixed family is refused; a family is part of the plan hash, so it cannot be split after results. Each candidate needs its own group pass, and a group under two strategies or 30 common dates is `NOT_COMPUTED`. Checked against an independent split-by-split reference. Limit: cost-level variants stay out of the matrix by design (they cannot be selected), and only synthetic families have been tested. |
| R-06 | Complete trial ledger | **PASS** | Hash-chained ledger records every executed stage, tuning candidate, cost variant, error and the confirmation run. The final trial count is fixed before final evaluation. Legacy Search/Pipeline paths are unchanged. |
| R-07 | Untouched confirmation period | **PASS** | The confirmation panel is fixed before the run, starts after the selection range, is written once and retunes each fold on its own training rows. Both ranges are bound in the plan and rechecked. |
| R-08 | Purge by target horizon | **PASS** | Outer folds purge training rows whose target reaches the test start. Inner tuning applies the same purge, then `embargo + horizon + 1`. Confirmation folds use the same gap. |
| R-09 | Dependence-aware inference | **PASS** | A campaign must declare `HAC` or `BLOCK_BOOTSTRAP`, and the baseline must be declared explicitly. The bandwidth must cover the target overlap. Size is measured on AR(1) data: 0.33 (iid) against 0.14 (HAC) at 60 periods, and 0.07 at 250. Below 24 IC periods a result stays `UNRESOLVED_INSUFFICIENT_PERIODS`. Null and positive controls exist for both the IC test and the deflation gate. Limit: HAC is anti-conservative under about 120 periods. |
| R-10 | Measurement-ready Scout | **PARTIAL** | The measurement plan is mandatory, the brief is hash-bound and criticism is anchored. No two-rater human evaluation has run. |
| R-11 | Active memory | **PARTIAL** | A campaign can declare a memory root, reads a brief before each experiment, records the brief hash and writes a fingerprint. The intelligence index reads campaign ledger rows. Scout does not build the brief automatically from an archive root in one command. |
| R-12 | One campaign entry point | **PARTIAL** | `lab_v1` is the canonical conductor and the only one extended. Search, Pipeline and Loop V001 remain for historical artifacts, so an operator can still choose a legacy path. |
| R-13 | Reproducibility | **PARTIAL** | Stage `verify`, dataset re-derivation, ledger re-derivation and `status` artifact checks exist. A whole campaign has not been re-derived byte for byte in a second clean checkout. |
| R-14 | Campaign pre-registration | **PASS** | One path-independent `plan_sha256` binds the dataset, spec hashes, tiers, policy, budgets, maximum PBO, confirmation procedure and range, optional handoff and optional memory root. Run refuses any other hash. |
| R-15 | Operability at 100 runs | **PARTIAL** | `lab_v1 index` reports status across Lab runs. A 100-experiment campaign has not run, and there is no cross-component index. |
| R-16 | Review tiering | **PARTIAL** | `STANDARD` and `HIGH` are declared before results and bound in the plan. The investigation seed now carries the tier. Execution gates are still identical, so a tier label is not evidence of a separate review. |
| R-17 | Independent quality evaluation | **PARTIAL** | The blinded harness requires explicit human sources and two raters. No humans have rated anything, so every endpoint is `NOT_RUN`. |
| R-18 | Forward plan | **PARTIAL** | A confirmed candidate can freeze one scalar `BATTLE_FORECAST_V001` in a Battle ledger. Battle V002 strategy-state scoring, paper accounting and monitoring are not fed by the Lab. |

Summary: **PASS 8** (R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-14), **PARTIAL 9** (R-01, R-10, R-11, R-12, R-13, R-15, R-16, R-17, R-18), **FAIL 0**, **EXTERNALLY BLOCKED 1** (R-03). Total 18.

R-05 and R-09 moved from PARTIAL to PASS on 2026-12-10. The evidence is in `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md`.

## 2. Six different questions

| Dimension | Assessment | What supports it |
| --- | --- | --- |
| 1. Engineering completeness | **Substantial** | Four workstreams are merged, all focused suites pass, the reviewed inventory validates, the docs index rebuilds, and one campaign runs end to end on synthetic data. Gaps: Scout generation is not orchestrated into a campaign, Jev has no automatic consumer, the Lab does not create a Battle strategy state. |
| 2. Mathematical and scientific validity | **Verified in the tested paths; not proven in general** | DSR and CSCV reproduce published examples. Target-horizon purge is tested at inner and outer boundaries. Confirmation never uses confirmation outcomes. The trial count, the dispersion and the PBO family are now one declared set, and a swapped or reordered run gives the same family hash. Corrections removed a real inner-tuning leak, a misleading DSR basis, an unusable PIT confirmation clock and a trial count that mixed stage runs with strategies. Remaining: the dependence-aware test is anti-conservative under about 120 periods, and no real-data dependence structure has been tested. |
| 3. Operational readiness | **Pilot-ready offline; not owner-ready** | One command surface, one plan hash, a run index, a reserved budget, create-once artifacts and clear refusal messages. A 100-experiment plan now prices at 604 stage runs and 616 model fits, and the 100-experiment rehearsal completed in about 7.5 minutes. The 10-experiment rehearsal yields 3 eligible candidates and 1 confirmation; the 50-experiment and 100-experiment rehearsals yield 1 and 2. No installer, no clean-environment CI result yet, and no recovery rehearsal for a crash lock on a real run. |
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
- a memory query that demonstrably changes the next declared experiment;
- a clean-environment verification on Ubuntu and Windows CI;
- a byte-for-byte campaign re-derivation.

The stage-run budget, the trial accounting and a full 100-experiment synthetic run are now demonstrated. The remaining items are review evidence, a real Battle strategy state, a real memory-driven decision and clean-environment CI. They are not accounting problems.

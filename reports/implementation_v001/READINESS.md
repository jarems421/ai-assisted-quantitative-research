# Research OS readiness reassessment

**2026-12-10. Integrated branch `development/operational-v1`. Synthetic and offline evidence only. No real data, provider call, order or authority.**

This reassessment replaces the per-workstream tables. It uses the original 18 criteria, then separates six different questions that a single percentage would hide. It is written after the four completion workstreams were merged, corrected and run as one lifecycle. Every claim below names the artifact that supports it; where the remaining gap is evidence that software cannot produce, it says so.

## 1. The 18 criteria

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** | `LAB_DATASET_V002` builds one panel from retained inputs with observation, availability, ingestion and target-realisation clocks, and `pit-verify` re-derives it. It is now graded (`eligibility.py`), gated at `NOT_COMPUTED`, and refused by a campaign when the purpose does not fit the fixture. No licensed PIT panel exists. |
| R-02 | Dataset builder correctness | **PASS** | Duplicate keys, future availability, clock-order errors, non-finite prices, unlicensed sources and conflicting corporate actions are refused; a manifest that disagrees with its hashed spec is refused. A caller who rewrites both the manifest and the spec and recomputes the hash can change a label: identity is not provenance. Synthetic defect fixtures cover delisting, restatement and split cases. |
| R-03 | Data-licence clarity | **EXTERNALLY BLOCKED** | No licence record exists for a real panel. `docs/data_access_v002.md` lists the routes, fields, retention terms and the owner actions. Only the owner can accept a licence or spend. |
| R-04 | Correct deflated Sharpe | **PASS** | The golden test reproduces SR0 0.1132 and DSR 0.9004. The final candidate uses one complete selection-family count and the dispersion of the **same** strategies in per-period units. Cost stress and tuning candidates are reported beside it, never added silently, with a sensitivity. The null-estimator approximation cannot qualify a candidate; a null control passes 0 of 40 replications. |
| R-05 | Clean PBO matrix | **PASS** | Grouped CSCV over every completed base variant in a **declared** comparison family with identical portfolio and cost rules, including failed variants. A mixed family is refused; the family is in the plan hash, so it cannot be split after results. Each candidate needs its own group pass; a group under two strategies or 30 common dates is `NOT_COMPUTED`. Checked against a split-by-split reference. Limit: cost-level variants stay out by design (they cannot be selected), and only synthetic families are tested. |
| R-06 | Complete trial ledger | **PASS** | A hash-chained ledger records every executed stage, tuning candidate, cost variant, error and the confirmation run. The trial count is fixed before final evaluation. |
| R-07 | Untouched confirmation period | **PASS** | The confirmation panel is fixed before the run, starts after the selection range, is written once and retunes each fold on its own training rows. |
| R-08 | Purge by target horizon | **PASS** | Outer folds purge training rows whose target reaches the test start. Inner tuning applies the same purge, then `embargo + horizon + 1`. Confirmation folds use the same gap. |
| R-09 | Dependence-aware inference | **PASS** | A campaign must declare `HAC` or `BLOCK_BOOTSTRAP` with an explicit baseline; the bandwidth must cover the target overlap. Measured size on AR(1) data: 0.33 (iid) against 0.14 (HAC) at 60 periods, 0.07 at 250. Below 24 IC periods a result stays `UNRESOLVED_INSUFFICIENT_PERIODS`. Limit: HAC is anti-conservative under about 120 periods; this is recorded, not hidden. |
| R-10 | Measurement-ready Scout | **PARTIAL** | `intelligence_v1/operational.py` runs one objective through a lane, three anchored critics, one refinement with explicit responses, duplicate control and a handoff validated against the exact Lab field set. `lab_v1/consumer.py` (new) turns that handoff into a `LAB_CAMPAIGN_V002` manifest without changing a field, and the integrated test runs the resulting campaign. A provider pathway exists and needs one authorisation record plus one environment variable. The remaining gap is human: no two-rater evaluation has run, so no measurement-ready rate can be claimed. |
| R-11 | Active memory | **PARTIAL** | A campaign declares a memory root, reads a brief before each experiment, records the brief hash and writes a fingerprint. `tests/test_research_lifecycle_v1.py` shows the recorded outcome of one investigation reaching the next generation's own prompt while the first investigation's context is provably empty. The gap is evidence, not a code path: no real-data campaign has consumed it. |
| R-12 | One campaign entry point | **PARTIAL** | `lab_v1` is the only extended conductor, and it is now the consumer of the Scout handoff, so the intelligence layer reaches a campaign instead of stopping at a file. `pipeline_v1`, `loop_v1` and `search_v1` remain executable for historical reproduction with their older schemas; `docs/research_lifecycle_v001.md` labels them historical. They are not extended, and they do not satisfy the current scientific requirements. |
| R-13 | Reproducibility | **PARTIAL** | Stage `verify`, dataset re-derivation, ledger re-derivation, `status` artifact checks and `reproduce`/`repro-record`/`repro-verify` exist, with an adversarial test that alters a substantive value and requires a refusal. A whole campaign has still not been re-derived byte for byte in a second clean checkout on the final commit. |
| R-14 | Campaign pre-registration | **PASS** | One path-independent `plan_sha256` binds the dataset, spec hashes, tiers, policy, budgets, maximum PBO, confirmation procedure and range, optional investigation handoff and optional memory root. `run` refuses any other hash. |
| R-15 | Operability at 100 runs | **PARTIAL** | The 100-experiment campaign completes on the integrated implementation inside its declared budget, and `lab_v1 index` reports every run root by kind. The 10-, 50- and 100-experiment rehearsals and their accounting are in `reports/implementation_v001/INTEGRATION_ACCEPTANCE_2026-12-10.md`. The gap is that all three are synthetic and single-process. |
| R-16 | Review tiering | **PASS** | Three tiers now differ in the evidence they require and in their execution route: `EXPLORATORY_PANEL` runs a Lab campaign, `DOCUMENTARY` needs a named human M review first, `CONFIRMATORY` needs a Level A study packet. A confirmatory handoff is refused by a campaign as `HANDOFF_REVIEW_ROUTE_NOT_LAB`. That refusal is the correct boundary, not a missing integration: a signed packet is a human act, and the packet reviewer (`study_readiness_v1 inspect|verify`) is the route. A tier label alone never qualifies. |
| R-17 | Independent quality evaluation | **PARTIAL** | The blinded harness requires explicit human sources and two raters; five arms, three interpretation comparisons and memory on/off are declared and executable offline, and a failed arm is recorded as `ARM_FAILED`. No human has rated anything, so every endpoint stays `NOT_RUN`. |
| R-18 | Forward plan | **PASS** | A confirmed configuration becomes one hash-bound Battle V002 strategy state (hypothesis, dataset, specs, model, tuning, signal, portfolio, costs, confirmation provenance, benchmark, horizon). `battle-lifecycle` freezes it, values it on a forward panel, records one observation after the horizon, scores it, applies the declared monitoring design, writes memory and the Jev packet, and exports the execution boundary, which grants nothing. A second run cannot overwrite state, result or export. The forward evidence itself does not exist: this is engineering, and the synthetic rehearsal keeps an adverse outcome (`STOP_ACCRUAL`, `PROSPECTIVE_DETERIORATION_SIGNAL`, permission false). |

Summary: **PASS 10** (R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-14, R-16, R-18), **PARTIAL 7** (R-01, R-10, R-11, R-12, R-13, R-15, R-17), **FAIL 0**, **EXTERNALLY BLOCKED 1** (R-03). Total 18.

Moved to PASS on 2026-12-10 by integration: R-16 and R-18. R-05 and R-09 moved under the scientific completion. Every remaining PARTIAL has a named external or evidence residue; none is a missing code path that this repository can complete alone, except the clean-checkout campaign re-derivation in R-13, which is engineering and is listed as the next internal task.

## 2. Six different questions

| Dimension | Assessment | What supports it |
| --- | --- | --- |
| 1. Engineering completeness | **Substantial** | Four workstreams are merged, the reviewed inventory validates, the docs index rebuilds, one canonical lifecycle runs end to end (Scout to campaign to Jev to memory to a second generation), and the Battle V002 strategy lifecycle runs from a real confirmation. Remaining: no installer, no clean-environment CI result on the final commit. |
| 2. Mathematical and scientific validity | **Verified in the tested paths; not proven in general** | DSR and CSCV reproduce published examples. Purge is tested at inner and outer boundaries. Confirmation never uses confirmation outcomes. The trial count, the dispersion and the PBO family are one declared set, and a reordered run gives the same family hash. Corrections removed an inner-tuning leak, a misleading DSR basis, an unusable PIT confirmation clock and a trial count that mixed stage runs with strategies. Remaining: HAC is anti-conservative under about 120 periods, and no real-data dependence structure has been tested. |
| 3. Operational readiness | **Pilot-ready offline; not owner-ready** | One command surface, one plan hash, a run index, a reserved budget, create-once artifacts, refusal messages and a recovery path. The 100-experiment rehearsal completes inside its reservation. No installer and no Ubuntu/Windows CI result against the final commit yet. |
| 4. Real-data readiness | **Externally blocked** | No licence, no vendor extract, no library confirmation, no custody record for a real panel. `docs/data_access_v002.md` gives the routes and the exact owner actions. |
| 5. Empirical research effectiveness | **Not established** | Every result is synthetic. The demo shows the software can confirm a strong synthetic signal and refuse a weak one. It says nothing about markets. |
| 6. Prospective validation | **Not started** | The prospective chain is implemented and rehearsed. No real horizon has closed, no real observation exists, and no human has read a monitoring decision. |

A single "percent complete" would mix these. The honest statement is: the engineering and the offline scientific method are substantially complete; real-data readiness, empirical effectiveness and prospective validation are not.

## 3. Conditions for the 10-experiment pilot

1. A licensed, delisting-inclusive, point-in-time panel and a named licence.
2. Owner approval of the data spend, with a recorded budget.
3. A custody record for the exact extract.
4. Ten hypotheses with a declared comparison family and three dataset-bound stage specs each.
5. A verified later, disjoint confirmation panel fixed before the run.
6. An owner-approved `plan_sha256`.
7. Storage and retention terms.
8. No live provider, order or capital authority in the path.

Items 1–3 and 7 are external. Items 4, 5 and 6 are preparation the owner and the operator can do with the current code (`docs/pilot_10_experiment_v001.md`). Item 8 is already true.

## 4. Conditions for a 100-experiment campaign

The 10-experiment conditions, plus:

- a licensed panel wide enough for 100 declared experiments and one comparison family;
- a declared policy for which experiments receive full intelligence treatment;
- a recorded owner decision on the spend and the storage.

The stage-run budget, the trial accounting, the family construction, the memory accumulation and the 100-experiment synthetic run are demonstrated. What remains is data, money and a decision, not software.

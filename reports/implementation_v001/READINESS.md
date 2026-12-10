# Campaign readiness reassessment

**2026-12-10. The 18 criteria from the research review, reassessed after the scientific-correction branch. A synthetic pass is not campaign readiness.**

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** | Registry, builder, manifest and slice are implemented and tested. No licensed PIT panel is acquired; access is an owner action. |
| R-02 | Dataset builder correctness | **PARTIAL** | Duplicate keys, future availability, non-finite price and tamper are refused. Delisting, restatement and split defect fixtures are not yet present. |
| R-03 | Data-license clarity | **EXTERNALLY BLOCKED** | No licence record exists for a real panel. Only the owner can grant it. |
| R-04 | Correct deflated Sharpe | **PASS** | Golden test reproduces the paper's SR0 0.1132 and DSR 0.9004. Each final candidate is rerun with `trials = selection_family_trials` after all selection work. In the demo both candidates use 18, independent of run order. The contract accepts an optional trial-Sharpe dispersion. |
| R-05 | Clean PBO matrix | **PASS** | The campaign groups completed base variants by identical portfolio and cost policy. Every completed variant enters its group, including a failed candidate. It stores the matrix hash, PBO result hash and a per-group screen. The campaign screen is PASS only when every candidate group passes. `status` re-reads the result body and candidate group membership. The demo group has EXP-A, EXP-B and failed EXP-C; PBO 0.4, screen PASS. This is synthetic evidence only. |
| R-06 | Complete trial ledger | **PASS** | Complete for Lab V001 campaigns, including errors, repeats and the confirmation run. The legacy loop still uses partial counters. |
| R-07 | Untouched confirmation period | **PASS** | Confirmation dataset is fixed before the run, must start after the verified selection range, and is written once. `verify` re-reads every date, so a declared range cannot hide overlapping rows. The frozen procedure retunes each confirmation fold and selects the first eligible candidate in declared order. `status` binds both ranges. Demo confirms one candidate and records the run in the ledger. |
| R-08 | Purge by target horizon | **PASS** | Whetstone purges outer training rows whose target window reaches the test start. Inner tuning uses `embargo + horizon + 1` days and records `inner_purge_days`; confirmation folds use the same gap. The demo records 4 days and checks the outer horizon field, inner purge and confirmation gaps. The contract still requires fold order and embargo. |
| R-09 | Dependence-aware inference | **PARTIAL** | PANEL + HAC is now refused. Rank-IC inference is still iid; the baseline is still the training mean. |
| R-10 | Measurement-ready Scout | **PARTIAL** | Measurement plan is mandatory and ingest refuses an incomplete one. No two-rater human evaluation has run. |
| R-11 | Active memory | **PARTIAL** | Deterministic derived query, brief and duplicate check exist. Scout does not yet receive the brief automatically from an archive root. |
| R-12 | One campaign entry point | **PARTIAL** | `python -m src.research.lab_v1` runs check/run/status/report/demo. The legacy entry points remain. |
| R-13 | Reproducibility | **PARTIAL** | Stage `verify` and ledger re-derivation exist. A whole campaign has not been re-derived byte for byte after the fact. |
| R-14 | Campaign pre-registration | **PASS** | One path-independent plan hash binds dataset, spec hashes, review tiers, policy, budgets, maximum PBO, the frozen confirmation procedure and selection rule, and the confirmation manifest hash and range. Run refuses any other hash. |
| R-15 | Operability at 100 runs | **FAIL** | No `status --all`, run index or cross-run log. |
| R-16 | Review tiering | **PARTIAL** | Each experiment declares `STANDARD` or `HIGH`; the plan binds it and the summary counts tiers. Execution gates are still identical, so a tier label is not evidence of a separate review. |
| R-17 | Independent quality evaluation | **PARTIAL** | Kappa tool and endpoint exist. No independent raters or scores. |
| R-18 | Forward plan | **FAIL** | Battle is not linked to the campaign candidate. |

## Summary

- **PASS: 6** (R-04, R-05, R-06, R-07, R-08, R-14)
- **PARTIAL: 9** (R-01, R-02, R-09, R-10, R-11, R-12, R-13, R-16, R-17)
- **FAIL: 2** (R-15, R-18)
- **EXTERNALLY BLOCKED: 1** (R-03)

## What this means

The campaign can run a bounded, reproducible, fully counted synthetic or retrospective chain with one approval, adaptive declared-order selection, grouped PBO, complete selection-family DSR accounting and one per-fold confirmation. It is **not** ready for a real 10-experiment claim about markets.

The next changes, in order, are:

1. A real point-in-time panel, its licence and owner spend approval (R-01, R-03). Everything else is secondary.
2. Real-data PBO and dependence checks: more than one comparable group, non-iid rank-IC inference and a stronger baseline (R-05, R-09).
3. Operability at 10-100 runs: run index, tier-specific review evidence and a Battle link (R-15, R-16, R-18).

R-15, R-16 and R-18 do not block a 10-run pilot, but they do block a 100-run claim. No synthetic result may be described as a market edge.

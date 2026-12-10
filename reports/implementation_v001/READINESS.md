# Campaign readiness reassessment

**2026-12-09. The 18 criteria from the research review, reassessed after Lab V001. A synthetic pass is not campaign readiness.**

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** | Registry, builder, manifest and slice are implemented and tested. No licensed PIT panel is acquired; access is an owner action. |
| R-02 | Dataset builder correctness | **PARTIAL** | Duplicate keys, future availability, non-finite price and tamper are refused. Delisting, restatement and split defect fixtures are not yet present. |
| R-03 | Data-license clarity | **EXTERNALLY BLOCKED** | No licence record exists for a real panel. Only the owner can grant it. |
| R-04 | Correct deflated Sharpe | **PASS** | Golden test reproduces the paper's SR0 0.1132 and DSR 0.9004. The campaign sets Temper `trials` to at least the declared experiment count, and the contract accepts an optional trial-Sharpe dispersion. |
| R-05 | Clean PBO matrix | **FAIL** | The new campaign does not compute PBO. The legacy loop still forms one matrix across cost and portfolio variants. |
| R-06 | Complete trial ledger | **PASS** | Complete for Lab V001 campaigns, including errors, repeats and the confirmation run. The legacy loop still uses partial counters. |
| R-07 | Untouched confirmation period | **PASS** | Confirmation dataset is fixed before the run, must start after the verified selection range, and is written once. `verify` re-reads every date, so a declared range cannot hide overlapping rows. Demo confirms one candidate and records the run in the ledger. |
| R-08 | Purge by target horizon | **FAIL** | Whetstone still has no label-end field or horizon purge. |
| R-09 | Dependence-aware inference | **PARTIAL** | PANEL + HAC is now refused. Rank-IC inference is still iid; the baseline is still the training mean. |
| R-10 | Measurement-ready Scout | **PARTIAL** | Measurement plan is mandatory and ingest refuses an incomplete one. No two-rater human evaluation has run. |
| R-11 | Active memory | **PARTIAL** | Deterministic derived query, brief and duplicate check exist. Scout does not yet receive the brief automatically from an archive root. |
| R-12 | One campaign entry point | **PARTIAL** | `python -m src.research.lab_v1` runs check/run/status/report/demo. The legacy entry points remain. |
| R-13 | Reproducibility | **PARTIAL** | Stage `verify` and ledger re-derivation exist. A whole campaign has not been re-derived byte for byte after the fact. |
| R-14 | Campaign pre-registration | **PASS** | One path-independent plan hash binds dataset, spec hashes, policy, budgets and the confirmation manifest hash and range. Run refuses any other hash. |
| R-15 | Operability at 100 runs | **FAIL** | No `status --all`, run index or cross-run log. |
| R-16 | Review tiering | **FAIL** | M remains a single gate; no declared tier per hypothesis. |
| R-17 | Independent quality evaluation | **PARTIAL** | Kappa tool and endpoint exist. No independent raters or scores. |
| R-18 | Forward plan | **FAIL** | Battle is not linked to the campaign candidate. |

## Summary

- **PASS: 4** (R-04, R-06, R-07, R-14)
- **PARTIAL: 8** (R-01, R-02, R-09, R-10, R-11, R-12, R-13, R-17)
- **FAIL: 5** (R-05, R-08, R-15, R-16, R-18)
- **EXTERNALLY BLOCKED: 1** (R-03)

## What this means

The campaign can now run a bounded, reproducible, fully counted synthetic or retrospective chain with one approval, adaptive declared-order selection and one confirmation. It is **not** ready for a 100-experiment claim about markets.

The next three changes, in order, are:

1. A real PIT panel and its licence (R-01, R-03). Everything else is secondary.
2. PBO grouped by fixed cost/portfolio rule, plus complete trial counts (R-05).
3. Purge by target horizon and a strong baseline (R-08, R-09).

R-15, R-16 and R-18 are needed for a 100-run campaign but do not block a 10-run pilot.

# Readiness reassessment after Evidence Infrastructure V001

**2026-12-10. Supersedes the R-01, R-02, R-03 and R-16 rows of `reports/implementation_v001/READINESS.md`; the other rows are unchanged and restated here so one table is authoritative. A synthetic pass is not campaign readiness.**

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** | `pit-build` now implements vintages, as-of joins, link windows, delisting returns, split adjustment, the target clock, deterministic re-derivation and a manifest. No licensed panel exists. |
| R-02 | Dataset builder correctness | **PASS** (synthetic) | Twelve seeded defects are each refused or reported: future availability, duplicate and conflicting keys, link window, identifier reuse, price after delisting, ambiguous vintage, vintage before period end, missing price, licensed data without custody, undated action, missing delisting return, thin coverage. Restatement, split and delisting fixtures now exist. |
| R-03 | Data-license clarity | **EXTERNALLY BLOCKED** | Two viable routes are documented with exact terms (`docs/data_access_v001.md`). No real licence record exists; only the owner can obtain one. |
| R-04 | Correct deflated Sharpe | **PASS** | Unchanged. |
| R-05 | Clean PBO matrix | **FAIL** | Unchanged; owned by the scientific-engine workstream. |
| R-06 | Complete trial ledger | **PASS** | Unchanged. |
| R-07 | Untouched confirmation period | **PASS** | Unchanged. The synthetic demonstration confirms the selection and confirmation slices do not overlap. |
| R-08 | Purge by target horizon | **FAIL** | Unchanged; Whetstone is owned elsewhere. The PIT builder does support a realised-target clock, which is a prerequisite. |
| R-09 | Dependence-aware inference | **PARTIAL** | Unchanged. |
| R-10 | Measurement-ready Scout | **PARTIAL** | Unchanged. The handoff now carries the measurement definitions and their status. |
| R-11 | Active memory | **PARTIAL** | Unchanged. The hypothesis fingerprint is the join key for reuse. |
| R-12 | One campaign entry point | **PARTIAL** | Unchanged. |
| R-13 | Reproducibility | **PARTIAL** | Dataset-level: a whole panel and its quality report re-derive byte for byte, and the handoff re-verifies every copied spec. Campaign-level re-derivation is still outstanding. |
| R-14 | Campaign pre-registration | **PASS** | Unchanged. |
| R-15 | Operability at 100 runs | **FAIL** | Unchanged; the dataset path is now one record per version rather than one per row, which removes the main scaling cost. |
| R-16 | Review tiering | **PASS** | A tier is declared in the handoff and checked by `approval.verify(..., mode=)`; the eight-check default is unchanged. Measurement review is tiered too (`PANEL_MEASUREMENT_SCREEN` versus `MEASUREMENT_GATE_M_FULL`). |
| R-17 | Independent quality evaluation | **PARTIAL** | Unchanged. |
| R-18 | Forward plan | **FAIL** | Unchanged. |

## Evidence-layer criteria (new)

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| E-01 | Deterministic panel reconstruction | **PASS** | Two builds in different directories give identical panel and quality hashes; `pit-verify` refuses any changed input or panel. |
| E-02 | Automated defect detection | **PASS** (synthetic) | 15 gates, each with a declared limit, plus refusal at build time for structural defects. |
| E-03 | Dataset-level custody | **PASS** (synthetic) | Create-once record, rights check, manifest binding, portable path. |
| E-04 | Machine-readable handoff | **PASS** | Claim hash, evidence status, dataset binding, spec hashes, tier, M profile, plan seed. |
| E-05 | Review tier declared before results | **PASS** | Tier is in the handoff; the verifier refuses a later change. |
| E-06 | Real evidence processed | **FAIL** | No vendor extract, no licensed panel, no real study. This is the only criterion that matters for a claim about markets. |

## Summary

- **PASS: 6** (R-02, R-04, R-06, R-07, R-14, R-16) plus five of six new evidence criteria
- **PARTIAL: 8** (R-01, R-09, R-10, R-11, R-12, R-13, R-17)
- **FAIL: 4** (R-05, R-08, R-15, R-18) plus E-06
- **EXTERNALLY BLOCKED: 1** (R-03)

## What this means

The evidence layer is no longer the bottleneck in code. A hypothesis can now be carried through a declared claim, a measured definition, a documented source route, a verified point-in-time panel, a frozen design and a Lab plan without manual reconstruction, and every step is checked rather than asserted.

What remains is not engineering the owner can do alone:

1. **R-03 / E-06.** Confirm institutional access or accept a personal licence. Until then every panel is synthetic.
2. **R-05, R-08.** Group the PBO matrix and purge by target horizon. Both are in the scientific-engine workstream and both are needed before a 100-run claim.
3. **R-15, R-18.** Run operability and a linked forward plan, which need the first real campaign to be worth building.

A 10-experiment pilot is blocked only by R-03. A 100-experiment campaign is blocked by R-03, R-05 and R-08.

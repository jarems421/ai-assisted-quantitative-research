# Readiness reassessment after Evidence Infrastructure V001

**2026-12-10. Supersedes the R-01, R-02, R-03 and R-16 rows of `reports/implementation_v001/READINESS.md`; the other rows are unchanged and restated here so one table is authoritative. A synthetic pass is not campaign readiness.**

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| R-01 | Point-in-time dataset | **PARTIAL** (internally complete) | Every internally resolvable aspect is now in code: vintages, as-of joins, link windows, delisting returns, split adjustment, four clocks, deterministic re-derivation, a manifest, and purpose-based eligibility that refuses a panel whose bytes verify but whose evidence does not, with an intrinsic grade and an `own_grade` report so a weaker purpose cannot relabel a live panel (`docs/evidence_integrity_v001.md`). No licensed panel exists, so the criterion itself is not met. |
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
| R-12 | One campaign entry point | **PASS** | `python -m src.research.lab_v1` exposes check, run, status, report, doctor, index, locks, recover, resources, diagnose, dataset-custody and the evidence commands. A clean checkout was exercised on 2026-12-10 (`reports/completion_evidence_operations_v001.md`). |
| R-13 | Reproducibility | **PASS** (substantive) | Dataset and campaign level. Two independent executions of the declared synthetic chain produce 107 files with 0 substantive differences, the same approved `plan_sha256`, and a full replay. Raw stage bytes cannot match, because a result carries a write clock; that distinction is declared, measured and reported, not hidden (`docs/operational_completion_v001.md` §2). |
| R-14 | Campaign pre-registration | **PASS** | Unchanged. |
| R-15 | Operability at 100 runs | **PARTIAL** | One run index across Lab, Pipeline and Search; one state model (`COMPLETE`, `INTERRUPTED`, `EMPTY`, `LOCKED`, `ARTIFACT_CHANGED`, `UNREADABLE`); the index re-verifies a Lab run that has a plan, so a changed artifact is not certified; lock and resource reporting; refusal diagnosis; `recover` returns an action plan and refuses unsafe recovery. A 100-run index rehearsal is measured. No per-command JSONL log yet. |
| R-16 | Review tiering | **PASS** | Three named tiers (`EXPLORATORY_PANEL` 3 checks, `DOCUMENTARY` 5, `CONFIRMATORY` 8) with mechanical and human checks separated, per-tier execution eligibility, and a derived tier. `assess` refuses a tier label or a software review as a completed review. A tier now gates readiness: a documentary claim without records is blocked, a confirmatory claim is refused by the campaign as outside the Lab route, and the handoff defers the study-packet mechanical checks instead of passing them. The eight-check default is unchanged; measurement review stays tiered. |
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

- **PASS: 9** (R-02, R-04, R-06, R-07, R-12, R-13, R-14, R-16) plus five of six new evidence criteria
- **PARTIAL: 6** (R-01, R-09, R-10, R-11, R-15, R-17)
- **FAIL: 2** (R-05, R-08) plus E-06
- **EXTERNALLY BLOCKED: 1** (R-03)

Seven of the nine passes are synthetic or structural. Only R-03 and E-06 need a real dataset, and
neither can be reached by code alone.

## What this means

The evidence layer is no longer the bottleneck in code. A hypothesis can now be carried through a declared claim, a measured definition, a documented source route, a verified point-in-time panel, a frozen design and a Lab plan without manual reconstruction, and every step is checked rather than asserted.

What remains is not engineering the owner can do alone:

1. **R-03 / E-06.** Confirm institutional access or accept a personal licence. Until then every panel is synthetic. `docs/data_access_v002.md` is the exact request list; `pit-eligibility` enforces the consequence in code.
2. **R-05, R-08.** Group the PBO matrix and purge by target horizon. Both are in the scientific-engine workstream and both are needed before a 100-run claim.
3. **R-15, R-18.** Run operability and a linked forward plan, which need the first real campaign to be worth building.

A 10-experiment pilot is blocked only by R-03. A 100-experiment campaign is blocked by R-03, R-05 and R-08.

# Workstream E — Portfolio, point-in-time data and selection

## Mission

Make a real return panel usable without survivorship bias, make the backtest declare its execution and costs, and make selection and confirmation one accounting. This workstream has two phases: E1 (Temper and PIT) in wave 1, E2 (selection and confirmation) in wave 2.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-15, WP-16, WP-17.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §4, §9, §10, §12.
- `../specialists/S08_temper_portfolio.md` and `../specialists/S08_findings.json`.
- `../specialists/S05_pit_data_access.md` (findings are in the report; no separate digest).
- `../specialists/S09_selection_confirmation.md` and `../specialists/S09_findings.json`.
- `../challenges/C2_inference_selection.md`.
- `../specialists/S04_findings.json` (F02, F03, F05) and `../specialists/S04_discovery_measurement_anvil.md`.
- `src/research/temper_v1/`, `src/research/lab_v1/pit.py`, `quality.py`, `eligibility.py`, `dataset.py`, `accounting.py`, `campaign.py`, `driver.py`, `study_readiness_v1/tiers.py`, `lab_v1/investigation.py`.

## Branch and ownership

Branch `impl/v1-portfolio`, cut after G0.

You own:

- `src/research/temper_v1/`;
- `src/research/lab_v1/pit.py`, `quality.py`, `eligibility.py`, `dataset.py`;
- `src/research/lab_v1/accounting.py` (selection fields; coordinate with D for inference fields);
- `src/research/lab_v1/campaign.py` only `_build_pbo`, `_pbo_screen`, `_confirmation`, `_validate` selection parts (A owns `run`/`status`);
- `src/research/lab_v1/driver.py`;
- `src/research/study_readiness_v1/tiers.py`;
- `src/research/lab_v1/investigation.py`;
- new `tests/test_temper_v2.py`, `tests/test_pit_provenance_v2.py`, `tests/test_selection_v3.py`.

You must not edit `campaign.status`, `programme.py`, `anchor.py`, `whetstone_v1/`, `crucible_v1/`, `battle_v1/` or `__main__.py`.

## Phase E1 — WP-15 and WP-16

### WP-15 — Temper V002

- `execution.signal_lag_dates` required, default 1. `RETROSPECTIVE` lag 0 only with `SAME_CLOSE_UNCERTIFIED` and a classification cap.
- Eligibility from the decision date. A missing next price stops a held entity; never silently drop it.
- Terminal return on the last pre-end row. Without it, `UNDECLARED_TERMINAL_RETURN`.
- `return_basis` `TOTAL_RETURN` or `PRICE_ONLY`; a split-only series cannot be `TOTAL_RETURN`.
- Cost basis declared. Derived stress `net(m) = gross − m × cost`; report 2×, 3× and break-even; `net(2×) ≤ 0` → `COST_SENSITIVE`; remove the stress stage runs.
- Side-aware benchmark; drawdown includes 1.0; one Sharpe basis.

### WP-16 — PIT provenance V002

- `LAB_DATASET_V003` provenance fields in the hashed spec and manifest.
- A non-synthetic class requires a matching custody record; `LIVE` requires a licence and terms hash.
- As-of fundamentals: latest fiscal period published by the decision, then latest vintage. A restatement of an old period cannot override a newer one.
- `DECLARED_ABSENT` builds with `WARN` and a declared imputation policy.
- `MISSINGNESS` per listing window.
- `price_adjusted` required for returns; delisting return enters the forward return and target.

## Phase E2 — WP-17

- `SELECTION_ACCOUNTING_V002` shared by candidate and confirmation.
- `CONFIRMATION_V003` with `deflation_basis`; `status` re-derives.
- `NULL_ESTIMATOR_APPROXIMATION` cannot make a candidate eligible.
- PBO dynamic S, ≥200 splits where possible, `split_se`, gate 0.5 exploratory / 0.2 confirmatory, minimum family 5 (pilot) / 20 (100), `maximum_pbo=1.0` refused.
- Confirmation one-use via the programme (Workstream A); disjoint start after selection + embargo; retune only on confirmation-fold training rows; first eligible in declared order.
- M records: HUMAN only, unique known ids, claim hash and date, any non-`VERIFIED` blocks.
- `REGISTERED_PANEL` requires all evidence `DATASET` and panel fields.
- Campaign `review_tier` derived from the handoff.

## Tests

Temper: reference match; −35% delisting flows through; missing terminal return refused; derived 2× equals real 2× to 1e-12; cost-sensitive not eligible; drawdown −5%; lag 0 capped.
PIT: relabelled synthetic refused for LIVE; custody mismatch refused; restatement does not change an older decision; `DECLARED_ABSENT` WARN; survivorship-free panel passes missingness; raw price refused.
Selection: same N/σ in confirmation; weaker candidate flips; reused panel refused; split SE; `maximum_pbo=1.0` refused; SOFTWARE M refused; duplicate record blocked.

Each test must fail on the base commit.

## Acceptance — G1-E then G2-E

- E1: S08-F01–F07 and S05-F01–F09 reverse.
- E2: S09-F01–F05 and S04-F02/F03/F05 reverse.
- The 100-experiment reservation drops the stress runs.
- No change to `campaign.status` or the programme.

## Prohibited

- An imputation that is not declared and labelled.
- A cost model that looks calibrated but has no data.
- A confirmation that reuses the selection panel.
- A PBO gate that can be disabled.
- Editing `campaign.status`, `programme.py` or `anchor.py`.

## Report

State the two phases separately: files, tests, findings closed, the reference arithmetic, the reservation change, and the contract items Workstreams A and B must consume.

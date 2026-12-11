# Workstream I — Central integration

## Mission

Own the final system-wide acceptance. Resolve cross-workstream inconsistencies. Run the integrated lifecycle, the 10/50/100 rehearsals, the clean checkout and the full guarded suite on one commit. Correct the official records that the audit found false. Do not add capability.

## Read first

- The whole audit package, especially `../EXECUTIVE_SUMMARY.md`, `../READINESS_REASSESSMENT.md`, `../FINDINGS_REGISTER.md`, `../FINAL_IMPLEMENTATION_SPECIFICATION.md` (WP-04, WP-12, WP-24), `../VERIFICATION_AND_ACCEPTANCE_PLAN.md`, `../WORKSTREAM_DEPENDENCIES.md`.
- Every workstream PR and its evidence.
- `../freebuff_handoff/TRACKING_REGISTER.md` and `ACCEPTANCE_CHECKLIST.md`.

## Branch and ownership

Branch `impl/v1-integration`, cut from `development/v1-implementation` after G3.

You own integration fixes, `tests/offline_inventory.json`, `docs/INDEX.md`, `docs/**` correction notes, `README.md` final review, and the correction of `reports/implementation_v001/READINESS.md` and `AGENTS.md` statements that the audit found false. You may edit any file only with a recorded reason and a named workstream notification.

## Tasks

### WP-04 — Claim grade and error control

- Implement `EXPLORATORY` / `CONFIRMATORY`, `EXPLORATORY_CONFIRMED`, `UNDERPOWERED`.
- `CONFIRMED` requires a confirmatory grade, a bound packet, power ≥0.8 at the MDE, ≥36 IC periods and a one-use confirmation.
- Programme BH at q=0.10 or a declared hierarchical gate.

### WP-12 — Provider activation

- Confirm the fixture smoke tests.
- Accept the owner's three real receipts if provided. Do not make a live call.
- Confirm the config and the credential names.

### WP-24 — Integration acceptance

1. Extend `tests/test_research_lifecycle_v1.py`: objective → Scout fixture → handoff V002 → consumer → campaign with a held delisting and a restatement → Jev → memory → second generation. Assert the claim hash, the confirmation basis and the mechanism in the second prompt.
2. Run the 10, 50 and 100 rehearsals. Assert `run == planned`, 0 skip, 0 missing.
3. Run the clean checkout: clone, fresh environment, 10 experiments, 0 differing.
4. Run the recovery scenarios.
5. Run the guarded suite and the public suite on Ubuntu and Windows.
6. Rebuild `docs/INDEX.md`; update `tests/offline_inventory.json`.
7. Correct the false records with a dated note and a link to the evidence. Do not rewrite history.
8. Produce the final acceptance record binding the commit, the test counts, the runtimes, the CI run IDs and the exact commands.

## Acceptance — G4/G5

- 0 open CRITICAL, 0 open HIGH.
- Every checklist item has a command, an output and a commit.
- Every readiness criterion has an evidence file and an honest status; R-03 stays external.
- The execution boundary still grants nothing.
- No test was weakened, skipped or deleted.

## Prohibited

- A manufactured intermediate result in the lifecycle test.
- A PASS label without its closure condition.
- A silent correction of a historical record.
- A merge to `main`.
- A live provider, dataset, credential or human record.

## Report

State the final commit, the acceptance table, the findings still open with a reason, the readiness table, the records corrected and the exact external acts that remain for the owner. If G4 or G5 cannot be met, stop and report which item fails.

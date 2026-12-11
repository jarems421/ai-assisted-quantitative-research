# Workstream G — Verification, reproduction and the front door

## Mission

Make reproduction cover the current schema, make recovery leave a trace, and let the owner complete the journey with commands and JSON. No new conductor.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-19 and WP-20.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §2 and §16.
- `../specialists/S14_repro_testing.md` and `../specialists/S14_findings.json`.
- `../specialists/S15_architecture_usability.md` and `../specialists/S15_findings.json`.
- `../VERIFICATION_AND_ACCEPTANCE_PLAN.md`, §8–§10.
- `src/research/lab_v1/repro.py`, `ops.py`, `__main__.py`; `README.md`; `docs/INDEX.md`.

## Branch and ownership

Branch `impl/v1-ops`, cut after A, C, D, E and F merge (wave 3).

You own `src/research/lab_v1/repro.py`, `ops.py` (repro parts only), `__main__.py`, new `src/research/lab_v1/init.py`, `README.md`, `docs/LIVE_SURFACE.md`, and new `tests/test_repro_v2.py`, `tests/test_owner_journey_v1.py`.

You must not edit `campaign.py`, `programme.py`, `anchor.py`, `driver.py`, the engines or `battle_v1/`.

## Tasks

### WP-19 — Repro and recovery

- `CAMPAIGN_SUMMARY_SCHEMAS = {V002, V003}` with per-schema substantive fields.
- Unknown schema is `REPRO_UNKNOWN_SCHEMA` (fail, not skip).
- `BINDINGS_ONLY` resolves the stripped binding and compares the resolved hash.
- Runtime whitelist: `written_at`, `elapsed_s`, `host`, `pid`.
- `reproduce` verifies a campaign, not only a dataset. A dataset-only tree is `NO_CAMPAIGN`, exit 1.
- `reproduce-demo` exits non-zero unless a campaign is verified.
- `recover` writes an `ABANDONED` programme record before offering a new root.
- Add `tools/clean_checkout_acceptance.py`.

### WP-20 — Front door and scaffold

- `lab_v1 init` from a verified dataset and `plan.json` → specs, rules, campaign, check. Deterministic; every default in the plan hash.
- `lab_v1 objective`, `scout`, `interpret`, `progress`, `next`, `programme`. Each calls the existing validated function. No new logic.
- `docs/LIVE_SURFACE.md` classifies all 34 entry points `LIVE`, `HISTORICAL` or `FROZEN`. A test fails on an unclassified entry.
- `README.md` starts with the seven-command owner path.
- The live Scout refuses without an authorisation; the fixture and replay lanes work.

## Tests

- Tampered V003 → `DIFFERS`.
- Different bound dataset → `DIFFERS`.
- Unknown schema fails.
- `reproduce-demo` exit code.
- Clean checkout: 10 experiments, 0 differing.
- Owner journey via `main(argv)` with no direct import of `operational`.
- `init` output equals the demo spec bytes for the same plan.
- LIVE_SURFACE completeness.
- A live Scout without authorisation refuses.

Each test must fail on the base commit.

## Acceptance — G3

- S14-F01/F02/F04 and S15-F01/F02 reverse.
- The owner can go from clone to `check` with four commands.
- No module move, no new dispatcher, no second conductor.
- `docs/INDEX.md` rebuilt after docs edits.

## Prohibited

- Treating a dataset-only tree as a reproduction.
- A new dispatcher over the 34 entry points.
- A CLI verb that reimplements a stage.
- Moving a hash-bound module.

## Report

State the files, the tests, the exact owner commands, the clean-checkout result, the entry-point classification, and what the integration agent must run.

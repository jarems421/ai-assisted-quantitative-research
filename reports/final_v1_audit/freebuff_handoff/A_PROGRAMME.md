# Workstream A — Programme integrity

## Mission

Make a run accountable to a programme, anchor it against a re-hashed tamper, and make `status` re-derive the substantive outcomes. A result that cannot be anchored must say `UNANCHORED`, never `VERIFIED`.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-01, WP-02, WP-03.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §2, §3, §11 of `READINESS_REASSESSMENT.md`.
- `../specialists/S09_selection_confirmation.md` and `../specialists/S09_findings.json` (F02, F03).
- `../specialists/S13_security_adversarial.md` (F01, F02).
- `../challenges/C3_security_adaptation.md` (C3-F01, C3-F02).
- `src/research/lab_v1/campaign.py` (`run`, `status`), `ledger.py`, `ops.py`, `artifact_v1/`.

## Branch and ownership

Branch `impl/v1-programme`, cut from `development/v1-implementation` after G0.

You own:

- new `src/research/lab_v1/programme.py`;
- new `src/research/lab_v1/anchor.py`;
- `src/research/lab_v1/campaign.py` — only `run`, `status`, `report` and the programme/claim fields;
- `src/research/lab_v1/ledger.py` — only the adaptive declaration row;
- `src/research/lab_v1/ops.py` — only the abandoned-attempt record;
- new `tests/test_programme_registry_v1.py`, `tests/test_anchor_v1.py`, `tests/test_status_rederivation_v1.py`.

You must not edit `driver.py`, `accounting.py`, `pbo.py`, `study_readiness_v1/`, `__main__.py` or any Battle module. Workstream E owns selection. Workstream G owns the CLI.

## Tasks

### WP-01 — Programme registry

- Implement `RESEARCH_PROGRAMME_V001` exactly as the contract. Create-once file plus a hash-chained journal.
- `register_run` refuses a reused `plan_sha256` and a reused confirmation dataset for a confirmed claim.
- Every attempt remains: `FAILED`, `INTERRUPTED`, `ABANDONED`.
- `max_experiments` must equal the declared length unless `partial: true` with a reason.
- Accept a ledger row `kind: ADAPTIVE_DECLARATION` with a parent id. Do not count it as a stage run; count its child trials.
- `recover` records `ABANDONED` before it offers a new root.

### WP-02 — Run anchor

- Write `RUN_ROOT_MANIFEST_V001` over every artifact under the run root.
- Sign it with an Ed25519 or SSH key that lives outside the checkout. The trust file is outside the checkout.
- Without a key or trust, write `status: UNANCHORED`. Never write `VERIFIED`.
- `verify_anchor` recomputes the root and verifies the signature.

### WP-03 — Status re-derivation

- Recompute the plan hash from spec **content**, the dataset hashes, the ledger chain, every stage outcome against its result body, the candidate set, and the anchor.
- A mismatch is `ARTIFACT_CHANGED` with the field list.
- A flipped stage outcome is `LEDGER_OUTCOME_MISMATCH`.
- A failed confirmation is `CONFIRMATION_FAILED`, not `NOT_RUN`.
- `status` must not trust a stored candidate list or a stored outcome.

## Tests

- Same plan twice → `PROGRAMME_PLAN_REUSED`.
- Same confirmation panel twice, including from a second output directory → `PROGRAMME_CONFIRMATION_REUSED`.
- Failed attempt visible; `recover` writes `ABANDONED`.
- `max_experiments=1` with three experiments → `CAMPAIGN_TRUNCATED`.
- Edited journal → `PROGRAMME_CHANGED`.
- Edit a result → `CONTENT_CHANGED`.
- Edit a result and recompute the chain → `CONTENT_CHANGED`.
- Missing trust → `UNANCHORED`.
- Flip `TEMPER FAIL` to `PASS` → `LEDGER_OUTCOME_MISMATCH`.
- Edit a source spec → `PLAN_CONTENT_CHANGED`.
- Missing result → `ARTIFACT_MISSING`.

Each test must fail on the base commit. Record the failure output in the PR.

## Acceptance — G1-A

- Every test passes.
- A signed run reports `ANCHORED`; an unsigned run reports `UNANCHORED`.
- The C3-F01 probe returns a refusal.
- The programme refuses a second campaign on the same confirmation panel.
- No new conductor. No change to selection accounting.

## Prohibited

- Signing every artifact.
- Storing a private key in the repository.
- Deleting a failed attempt.
- Trusting a self-declared hash.
- Editing `driver.py` or `__main__.py`.

## Report

State the files, the tests and their output, the findings closed (S09-F02, S13-F01/F02, S14-F03, C3-F01), the contract deviations, and what Workstream E and G must call.

# Workstream F — Battle integrity

## Mission

A Battle state may come only from a verified confirmation. The ledger must not race. A family must not mix strategies. A monitoring crossing is an alert, not a significance test.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-18.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §13.
- `../specialists/S10_battle_prospective.md` and `../specialists/S10_findings.json`.
- `../challenges/C3_security_adaptation.md` (integration section).
- `docs/battle_v002.md`, `battle_lab_integration_v001.md`, `battle_execution_boundary_v001.md`.
- `src/research/battle_v1/`, `src/research/lab_v1/battle_bridge.py`, `battle_lifecycle.py`.

## Branch and ownership

Branch `impl/v1-battle`, cut after A and E1 merge (wave 2).

You own `src/research/battle_v1/`, `src/research/lab_v1/battle_bridge.py`, `battle_lifecycle.py`, and new `tests/test_battle_integrity_v3.py`.

You must not edit `campaign.py`, `programme.py`, `anchor.py`, `temper_v1/` or `__main__.py`.

## Tasks

1. **Bridge.** Call `campaign.status`; re-derive `result_sha256` from the confirmation body; refuse unless `VERIFIED` and `ANCHORED` (or `UNANCHORED` with a recorded limitation). Ignore a self-declared hash.
2. **State.** Bind `campaign_id`, `claim_sha256`, `anchor_sha256`, `claim_grade`, `strategy_state_hash`.
3. **Family.** Include `strategy_state_hash` in the family key. A mixed family is refused. One representation and one grid report a gap; a mixed family reports `comparable: false`.
4. **Ledger.** Take the lock before reading the tail and hold it through the write. A concurrent append gets a distinct `seq`.
5. **Revision.** A revision after `STOP_ACCRUAL` cannot resume accrual. A review-only revision does not reset the stop.
6. **Jev record.** Read the real state hash and the real confirmation status. A 64-hex string is not evidence.
7. **Monitoring.** Descriptive only: lag-1 autocorrelation, Ljung-Box p, realised/declared sd ratio. A crossing is `ALERT`. No alpha claim. Remove the 23.2% claim from the record; replace it with the measured range and its design.
8. **Pending and missing.** Remain counted. Export grants nothing.

## Tests

- A tampered stage result is refused.
- Two threads append one `seq` each.
- A mixed family is refused.
- A revision after `STOP_ACCRUAL` is refused.
- A fake hash cannot produce `CONFIRMED`.
- Pending forecasts are counted.
- A paper record from another state is refused.

Each test must fail on the base commit.

## Acceptance — G2-F

- S10-F01–F06 reverse.
- The bridge refuses a result that `campaign.status` does not verify.
- The ledger is race-free under two writers.
- The monitoring output never says "significant".
- `execution_permitted: false` and `authorises: []` in every export.

## Prohibited

- Trusting a self-declared hash.
- A second state door that bypasses the bridge.
- A dependence-aware significance claim without calibration.
- Changing a historical confirmation on a Battle fault.

## Report

State the files, the tests, the findings closed, the measured crossing range with its design, and the exact refusal for a tampered result.

# Battle execution boundary V001

**2026-12-10. CONTRACT ONLY; NO EXECUTION, CAPITAL OR APPROVAL.**

Research OS will not place orders. A separate execution system may one day consume a research strategy specification. This document defines that boundary. It describes what a consumer receives and what it must still obtain.

## 1. What the document is

`export` writes one `BATTLE_EXECUTION_SPEC_V001` file, create-once:

| Field | Meaning |
|---|---|
| `spec_id` | `BTSX-...`, derived from the strategy identifier |
| `spec_sha256` | Hash of every field except the hash and the creation clock |
| `strategy_state_hash` | The exact frozen configuration |
| `strategy_id`, `hypothesis_id`, `experiment_id` | Research lineage |
| `fixture` | `SYNTHETIC`, `RETROSPECTIVE` or `LIVE` |
| `configuration` | Model, features, measurement, signal, portfolio, costs, execution, horizon, benchmark and frozen state |
| `evidence` | Confirmation hash, prospective groups and counts, missing observations, paper runs, monitoring decisions and the evidential status |
| `approval` | Fixed strings: `UNREVIEWED`, `NOT_APPROVED`, `NOT_GRANTED` |
| `required_before_execution` | Scientific review, strategy approval, execution authorisation and broker connectivity outside Research OS |
| `execution_permitted` | Always `false` |
| `authorises` | Always `[]` |
| `limitations` | The scope of the document |

## 2. What the document is not

- It is not a strategy approval, a risk approval or an execution authorisation.
- It is not a forecast. It carries evidence, not a prediction.
- It is not a credential, a session, a broker instruction or an order.
- It is not a claim that the paper result is executable.

## 3. Consumer rules

A consumer must:

1. Recompute `spec_sha256` and refuse a mismatch.
2. Refuse any document with `execution_permitted` other than `false` or a non-empty `authorises`.
3. Refuse a `SYNTHETIC` or `RETROSPECTIVE` document for any execution decision.
4. Require its own scientific review, strategy approval and execution authorisation, recorded outside this document.
5. Keep its own order, risk, capital and reconciliation records.

## 4. Why the fields are fixed

The approval fields are constants in code. No argument, environment variable or input file can set them. A reviewer can therefore read one document and know that Research OS made no approval claim.

A future approval must be a separate record with a named human, the exact `spec_sha256` and a date. That record does not exist today, and this module cannot create it.

## 5. Versioning

A new field, a new meaning or a new consumer requirement needs a new schema version. The V001 document is never edited in place. A consumer that does not know a version refuses it.

## Tests

`tests/test_battle_v2.py` checks the fixed approval fields, the refusal of `execution_permitted: true`, and hash detection after a change.

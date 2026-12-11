# Engineering V1

**This is the final engineering V1 package for the Research OS. It is not a
release candidate, a live-readiness claim or a market result.**

The independent audit (`reports/final_v1_audit/`) found 183 original findings
and Phase Zero requirements. The implementation closes them at the status their
evidence supports. The detailed register is `FINDING_CLOSURE_REGISTER.md`.

## Current state

| Area | State |
| --- | --- |
| Work packages WP-00 to WP-24 | Implemented and tested |
| Phase Zero PZ-01 to PZ-07 | Implemented and exercised |
| V002 Whetstone and calibrated inference | Scaffold and demo default |
| V002 Temper | Total-return, terminal-return and execution fields default |
| Run anchor | Ed25519, sealed by the conductor, verified by `status` |
| Programme, resume and adaptive research | Implemented and tested |
| Literature discovery and Level A execution | Fixture-tested; live and signed approval external |
| 183 findings | 80 directly tested, 87 covered by a work-package test, 9 no action, 4 external, 2 deferred, 1 documented limitation |
| Live providers, licensed data, human ratings | Not present; external |

## Read in this order

1. `PROGRAMME_STATE.md` — position, evidence and external blockers.
2. `MASTER_IMPLEMENTATION_REGISTER.md` — work packages and dispositions.
3. `FINDING_CLOSURE_REGISTER.md` — every original finding and Phase Zero item.
4. `WP24_ACCEPTANCE.md` — exact commands, results and corrections.
5. `RECORD_CORRECTIONS.md` — dated corrections to older claims.

## Verify

```bash
python -s -m unittest tests.test_integration_acceptance_v1
python -s -m unittest tests.test_lab_v1 tests.test_owner_journey_v1 \
  tests.test_temper_v2 tests.test_whetstone_v2 tests.test_repro_v2 \
  tests.test_run_anchor_v1 tests.test_programme_v1 tests.test_level_a_execution
python -s tools/interrupted_recovery.py --experiments 10 --json
python -s tools/interrupted_recovery.py --experiments 100 --json
python -s tools/clean_checkout_acceptance.py --mode git --experiments 10
python -s tools/guarded_shards.py --jobs 8
python -s -m src.research.public_checks
```

## What this package does not claim

- No live provider call, credential, spend or vendor receipt.
- No licensed dataset, real market history or forward record.
- No human rating, human M review or real owner signature.
- No causal, actionable or capacity claim.
- No merge into `main`.

A synthetic test proves that software behaviour is present. It is not evidence
that a research method works on markets.

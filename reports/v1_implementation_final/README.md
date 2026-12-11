# V1 implementation package

**This is the working package for the V1 completion programme. It is not a release
candidate and it does not change the audit's readiness position.**

The independent audit (`reports/final_v1_audit/`) found 0 PASS, 17 PARTIAL and
1 EXTERNALLY BLOCKED, with 183 findings and 25 work packages. This package starts the
implementation from that baseline.

## What is complete

| Item | Status | Evidence |
| --- | --- | --- |
| WP-00 shared contracts | Implemented and tested | `tests/test_contracts_v003.py` |
| WP-01 programme registry | Implemented and tested | `tests/test_programme_v1.py` |
| Phase Zero 4.1 adaptive execution | Implemented for the MODEL dimension | `tests/test_adaptive_v1.py` |
| Phase Zero 4.2 confirmation consumption | Implemented and tested | copy, rejection and release tests |
| Phase Zero 4.3 verified resume | Implemented and tested at 3 experiments | interrupted-run test |
| Phase Zero 4.4–4.7 | Specified only | `PHASE_ZERO_AMENDMENTS.md` |

Everything else in the 25-work-package programme is `NOT_STARTED`. The register names
each one, its findings and its dependency.

## Read in this order

1. `PROGRAMME_STATE.md` — where the programme stands and how to resume.
2. `PHASE_ZERO_AMENDMENTS.md` — the frozen decisions, including the statistical
   corrections.
3. `MASTER_IMPLEMENTATION_REGISTER.md` — every work package and finding disposition.
4. `ACCEPTANCE_WP00_WP01.md` — exact commands, results and limitations.

## Verify

```bash
python -s -m unittest tests.test_contracts_v003 tests.test_programme_v1 tests.test_adaptive_v1
```

The regression modules for the conductor change are `tests.test_lab_v1`,
`tests.test_operational_integration_v1`, `tests.test_campaign_continuity_v1` and
`tests.test_research_lifecycle_v1`.

## What this package does not claim

- No provider call, credential, licensed dataset or human review.
- No real experiment and no market claim.
- No clean-checkout reproduction, 10/50/100 campaign, guarded full suite or remote CI.
- No independent challenger review of this wave.
- No readiness upgrade.

A synthetic test proves that software behaviour is present. It is not evidence that a
research method works on markets.

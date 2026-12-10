# Integration acceptance record: 2026-12-10

**Branch `development/operational-v1` (draft PR #50). Offline and synthetic evidence only. No real data, provider call, order or authority.**

This record states exactly what was run, against which source, with which result. Every number below was observed on this machine, not copied from an earlier report. Where a command was not run, the record says so.

## 1. Accepted source state

- Accepted commit: `9ba29e9` (`Fix the Battle hold-mode contract, the reproduce-demo minimum and the run index schema`), plus `02b7469`, which changes one test assertion and no production code.
- The acceptance runs below were executed against `02b7469`.
- Integration base: `b993142`, the head of `development/operational-v1` before this pass.
- Merge order: `completion/scientific-optimisation` -> `completion/evidence-operations` -> `completion/intelligence-loop` -> `completion/battle-integration`.
- Environment: Windows 10/11 host, CPython 3.13.15, 12 CPUs, AMD64. `python -s` is used for every guarded run, as before.
- Any commit after this record changes documentation only, and its message says so.

## 2. Merge and correction record

| Step | Result |
| --- | --- |
| Merge `completion/scientific-optimisation` | Clean |
| Merge `completion/evidence-operations` | One conflict, `tests/offline_inventory.json`, resolved by rebuilding the inventory from the merged test code |
| Merge `completion/intelligence-loop` | Three conflicts: `docs/INDEX.md` (regenerated), `reports/implementation_v001/READINESS.md` (rewritten later in this pass), `tests/offline_inventory.json` (rebuilt) |
| Merge `completion/battle-integration` | Three conflicts: `docs/INDEX.md` (regenerated), `tests/offline_inventory.json` (rebuilt), `src/research/lab_v1/__main__.py` (both parser blocks kept; demo default `None`, battle parsers added) |

Defects found by running the merged branches together, and their corrections:

| Defect | Symptom | Correction | Coverage |
| --- | --- | --- | --- |
| V001 campaign fixtures against `LAB_CAMPAIGN_V002` | `tests/test_pit_eligibility_v1.py` failed with `MANIFEST_SCHEMA` | Fixtures migrated; the grade test now builds a schema-faithful campaign from the Lab demo and replaces only the dataset binding | Same test file, 16 tests |
| Handoff experiment lacked `comparison_family` | `test_handoff_field_set_matches_the_lab_validator` failed | Field declared in `lifecycle.declaration`, carried by `operational._experiment`, required by `validate_handoff` and listed in the field set | `tests/test_intelligence_completion.py` |
| Older declaration test asserted the old field set | `tests/test_intelligence_v1.py` failed inside guarded shard 1 | Assertion updated to the current contract, with the comparison family checked explicitly | `tests/test_intelligence_v1.py` |
| No campaign consumer for the handoff | Intelligence produced a handoff that no campaign read | `lab_v1/consumer.py` and `lab_v1 campaign-from-handoff` | `tests/test_research_lifecycle_v1.py` |
| No provider path beyond a fixture | Only an injected fixture could run | `intelligence_v1/provider_transport.py` | `tests/test_provider_transport_v1.py` |
| Battle refused the campaign's `hold_mode` | `lab_v1 battle-demo` exited 2 with `PORTFOLIO: unknown fields ['hold_mode']` | `battle_v1/contract.py` records the declared hold mode and accepts only `DRIFT`, because the paper engine drifts between rebalances | New contract test in `tests/test_battle_v2.py`; 60 Battle tests pass |
| `reproduce-demo` default below the demo floor | Exited 2 with `DEMO_EXPERIMENTS` | Default raised to 3 | Reproduction demo run below |
| Run index did not know `LAB_CAMPAIGN_SUMMARY_V003` | Every campaign was indexed as kind `UNKNOWN`, so the index's own artifact re-verification never ran | `ops.KINDS` maps V003 to `LAB`; the index now reports `verified: true` | `tests/test_operations_v1.py` |

## 3. Surgical tests

| Suite | Result |
| --- | --- |
| `tests/test_research_lifecycle_v1.py` (new) | 6 tests, OK. Runs the real Scout workflow on an injected fixture, the real consumer, a real campaign on the Lab synthetic dataset, Jev over the recorded result, memory, and a second generation. |
| `tests/test_provider_transport_v1.py` (new) | 18 tests, OK. Authorisation, credential, budget, retry, reply, audit and replay behaviour with an in-process transport. |
| `tests/test_battle_v2.py` + `tests/test_battle_lab_bridge.py` | 60 tests, OK |
| `tests/test_lab_v1.py` + `tests/test_operational_integration_v1.py` + `tests/test_inference_calibration_v1.py` | 59 tests, OK |
| `tests/test_operations_v1.py`, `test_pit_eligibility_v1`, `test_review_tiers_v1`, `test_reproducibility_v1`, `test_investigation_handoff_v1` | 87 tests, OK |
| `tests/test_intelligence_completion.py` | 80 tests, OK |
| `tests/test_loop_v1.py` | 6 tests, OK (legacy path unchanged) |

## 4. Guarded offline acceptance

Command: `python -s tools/guarded_shards.py --jobs 6 --write-summary <tmp>/acceptance.json`

| Item | Value |
| --- | --- |
| Result | `PASS` |
| Declared test methods | 989 |
| Declared exclusions | 11 |
| Planned (static, from the reviewed inventory) | 978 |
| Executed | 978 |
| Failures / errors / skips | 0 / 0 / 0 |
| Forbidden operations | 0 |
| Modules | 66 reviewed modules, all run |
| Shards | 7 (6 parallel plus the contention module `tests/test_sec_pilot_acquisition.py`) |
| Guard | Full guard in every shard, own readable set and own temporary root |
| Wall time | 604.5 s |
| Summed shard time | 1694.6 s |
| Driver problems | none |

The driver's own equivalence proof is part of the run: the union of the shards must equal the sequential plan computed from `tests/offline_inventory.json`, or the driver fails. The exit status was 0.

The first acceptance attempt failed in shard 1 on `tests/test_intelligence_v1.py`, which is the older declaration test listed in section 2. That failure is why the source moved from `9ba29e9` to `02b7469`.

## 5. Public suite

Command: `python -s -m src.research.public_checks`

**521 tests, OK, 606 s.** No skips, no failures.

## 6. Campaign rehearsals

All three use the repository's own synthetic generator with a fixed seed, and reserve their own stage-run budget (`8 * experiments + 8`).

| Experiments | Wall time | Ledger configurations | Selection-family members | Candidates | Eligible | PBO groups (screen, size) | Confirmation |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 10 | 46 s | 59 | 10 | 6 | 3 | PASS 7, PASS 3 | CONFIRMED |
| 50 | 104 s | 241 | 45 | 25 | 1 | PASS 30, PASS 15 | CONFIRMED |
| 100 | 268 s | 461 | 85 | 54 | 2 | PASS 57, PASS 28 | CONFIRMED |

The 100-experiment run declares 808 stage runs and reserves 516 model fits, 200 cost-stress runs, 4 confirmation runs and 100 final evaluations. It finishes well inside its reservation. The decline in eligible candidates from 3 of 10 to 1 of 45 and 2 of 85 is the deflation working as intended: the same synthetic signal is judged against more correlated strategies.

A zero-candidate outcome would also have been acceptable. These runs demonstrate accounting and coherence; they say nothing about markets.

## 7. Battle V002 forward lifecycle

Command: `python -m src.research.lab_v1 battle-demo --out <tmp>/battle`

| Item | Value |
| --- | --- |
| Status | `DEMO_COMPLETE` |
| Paper net return | -11.99% |
| Benchmark return | +0.19% |
| Monitoring | `STOP_ACCRUAL` at observation 5 |
| Research feedback | `PROSPECTIVE_DETERIORATION_SIGNAL` |
| Execution permitted | `false` |
| Evidential status | `SYNTHETIC_ONLY` |

The adverse outcome is retained. The historical confirmation is unchanged by the forward failure.

## 8. Other component demonstrations

| Command | Result |
| --- | --- |
| `lab_v1 doctor` | OK, dependencies OK |
| `lab_v1 pit-demo` | `DEMO_COMPLETE`, defects detected and measured |
| `lab_v1 reproduce-demo` | `REPRODUCED`, 0 differing files |
| `lab_v1 index --root <lab10>` | 1 run, `COMPLETE`, `verified: true` |
| `lab_v1 locks --root ...` | No lock removal; advisory only |
| `lab_v1 status/recover` | `CONFIRMED`, read-only recovery note |
| `intelligence_v1 loop-demo` | `DEMO_COMPLETE` |
| `intelligence_v1 check` | OK, 9 failure classes |
| `docs_index check` | OK, 298 documents |
| `compileall src tools` | OK |

## 9. What was not run

- No live provider call, no credential read, no network request. The provider pathway was exercised only with an in-process transport and a fictional credential.
- No licensed dataset, no vendor extract, no custody record for a real panel.
- No human rating, so no measurement-ready rate.
- The sequential guarded runner (`python -s -m src.research.offline_checks`) was not run end to end on this commit; the sharded driver proves equivalence to its plan instead.
- No remote CI result is recorded in this file. The workflow result for the pushed commit is reported on draft PR #50, and it is the only source for that claim.
- No whole campaign was re-derived byte for byte in a second clean checkout.

## 10. Reproduce this record

```sh
python -m src.research.docs_index check
python -m src.research.offline_checks --inventory
python -m unittest tests.test_research_lifecycle_v1 tests.test_provider_transport_v1
python -s tools/guarded_shards.py --jobs 6 --write-summary <tmp>/acceptance.json
python -s -m src.research.public_checks
python -m src.research.lab_v1 demo --out <tmp>/lab10 --experiments 10
python -m src.research.lab_v1 demo --out <tmp>/lab50 --experiments 50
python -m src.research.lab_v1 demo --out <tmp>/lab100 --experiments 100
python -m src.research.lab_v1 battle-demo --out <tmp>/battle
python -m src.research.lab_v1 reproduce-demo --out <tmp>/repro
```

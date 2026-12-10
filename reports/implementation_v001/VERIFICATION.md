# Lab V001 implementation: verification report

**2026-12-09. Baseline `1d3b8f0` plus this change. No live data, provider call, order or campaign authority.**

## What was implemented

| Area | File | Evidence |
| --- | --- | --- |
| Dataset registry, builder, slice | `src/research/lab_v1/dataset.py` | 7 tests: build/verify, duplicate key, future availability, tamper, range tamper, slice, tampered-parent slice |
| Hash-chained trial ledger | `src/research/lab_v1/ledger.py` | 3 tests: append/count, tamper, field refusal |
| Selection policy interface (FIXED, ADAPTIVE_UCB1) | `src/research/lab_v1/policy.py` | 4 tests: order, determinism, passing-family rank, no invention |
| Derived cross-campaign memory | `src/research/lab_v1/memory.py` | 2 tests: query/brief/duplicates, stable fingerprint |
| Measurement-first Scout V001 | `src/research/lab_v1/scout.py` | 3 tests: prompts with memory, measurement refusal, kappa |
| One campaign conductor and confirmation | `src/research/lab_v1/campaign.py` | End-to-end demo test: adaptive reorder, counted confirmation, portable plan, contract reachability |
| One command surface | `src/research/lab_v1/__main__.py` | Demo and CLI |
| Deflated Sharpe correction | `src/research/temper_v1/engine.py` | Paper example golden test: SR0 0.1132, DSR 0.9004 |
| HAC panel guard | `src/research/crucible_v1/{contract,estimators}.py` | Unit test (PANEL + HAC refused) |
| Operating document | `docs/lab_v1.md` | Indexed |
| Repository rule | `AGENTS.md` | New section |

## Commands run

```sh
python -m unittest tests.test_lab_v1 tests.test_temper_v1 tests.test_crucible_v1 tests.test_whetstone_v1
```

Result: **58 tests, OK** (17.1 s). The lab module has 26 of them; the other 32 are the existing Temper, Crucible and Whetstone suites.

```sh
python -m src.research.lab_v1 demo --out <temp>/labdemo
```

Result:

```text
status DEMO_COMPLETE
plan 6ab6f6fb3ed474939339f3b7a6583fceae8b789f16b10d82620de64684d3e6a7
EXP-A COMPLETE candidate=true
EXP-C COMPLETE candidate=false  stop=NO_POSITIVE_NET_PERFORMANCE
EXP-B COMPLETE candidate=false  stop=NO_POSITIVE_NET_PERFORMANCE
confirmation CONFIRMED
configurations 10
ledger stages {CRUCIBLE: 3, WHETSTONE: 3, TEMPER: 3, CONFIRMATION: 1}
ledger outcomes {PASS: 8, FAIL: 2}
```

The order is adaptive, not declaration order. After EXP-A passes, the untried VALUE family (EXP-C) moves ahead of the tried TREND family (EXP-B). Both reversed-signal experiments pass the association and prediction stages and fail at the costed portfolio stage, as they should. The confirmation run is a tenth counted configuration, not an unrecorded extra.

```sh
python -m src.research.lab_v1 status --out <temp>/labdemo/run
```

Result: `VERIFIED`.

## What the checks establish

- The dataset bytes, trial chain and confirmation record are write-once and tamper-evident.
- A changed range and a tampered parent panel are both refused; a child slice re-verifies its own rows.
- A campaign cannot run on a changed dataset, a changed spec or a wrong plan hash; the plan hash is the same when the same tree is built in another directory.
- Every executed stage and the confirmation run are counted; an error is recorded, not dropped.
- The selection policy reorders declared experiments from real ledger outcomes but cannot create one; the demo's order changes after EXP-A.
- Only a deflated after-cost positive result is a candidate. An undeflated positive result is a recorded failure.
- Temper receives `trials = max(declared, declared experiments)`, and the contract accepts an optional trial-Sharpe dispersion.
- A candidate is confirmed once on a later, disjoint dataset.
- The deflated Sharpe matches the published formula's numerical example.

## What they do not establish

- No real market data was used. The demo is synthetic.
- No PIT vendor panel, delisting return, restatement vintage or security master was tested.
- No human rated any Scout card; kappa is a tool, not a result.
- No PBO was computed for the campaign.
- No purge by target horizon, strong-baseline requirement or IC dependence correction was added.
- The full offline gate was not completed locally before this report. A full run reported errors in `tests.test_campaign_continuity_v1`; that module passes alone (18 tests, OK, 261.8 s), so the full-gate result is unresolved and is not claimed as green.
- No forward Battle observation was linked to the candidate.
- CI has not yet run this change. The local suite is the only evidence.

## Reproduction

```sh
python -m src.research.lab_v1 doctor
python -m src.research.lab_v1 demo --out /tmp/lab-demo
python -m src.research.lab_v1 status --out /tmp/lab-demo/run
```

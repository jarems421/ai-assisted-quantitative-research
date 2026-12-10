# Research OS integration and verification

**2026-12-10. Branch `development/operational-v1`. Every result below is offline, synthetic or retrospective. No result is evidence of a market edge, a forecast or an investable strategy.**

## 1. What was integrated

| Workstream | Source branch | Merge commit |
| --- | --- | --- |
| A, scientific engine | `work/lab-scientific-corrections-v2` (`8db3538`) | `a9d0cb1`, `bc2d03d` |
| C, evidence infrastructure | `development/evidence-infrastructure` (`0857786`) | `6d0a2e4` |
| D, forward validation | `development/forward-validation` (`b48cdda`) | `d1f5b8d` |
| B, research intelligence | `work/intelligence-layer-v1` (`b022a1a`) | `90c77f3` |

The integration worktree is `C:/Users/runni/quant-operational-v1`. `main` was restored to a clean tree; only unrelated untracked files remain there. No branch was deleted, reset or force-pushed. Legacy Search, Pipeline and Loop V001 code is preserved and not extended.

Shared-file conflicts were resolved by re-deriving the reviewed inventory from merged source (126 entries, 1,799 declared tests), regenerating `docs/INDEX.md` (291 documents) and keeping the richer Lab inventory metadata. `AGENTS.md` received one Lab, one intelligence and one integration section rather than one side's version.

## 2. Audits and corrections

Five read-only audits ran: mathematical, point-in-time evidence, Battle, intelligence and integration. They inspected code and reproduced calculations. Findings that changed code:

| # | Finding | Fix | Evidence |
| --- | --- | --- | --- |
| 1 | Inner tuning saw rows whose target reached the outer test start | Purge before the inner split; record `outer_purge_by_target_horizon` | `test_whetstone_v1` inner purge test; demo field |
| 2 | Confirmation `ENFORCED` used the selection decision time, so every later row was filtered out | Confirmation spec uses the confirmation range end as its clock; folds still bind their own test start | Confirmation in the demo is `CONFIRMED` rather than an empty evaluation |
| 3 | Final deflated Sharpe used a null-estimator approximation as its sample-size basis | Final rerun declares the family's cross-trial Sharpe dispersion; eligibility requires `DECLARED_TRIAL_DISPERSION`; the approximation is recorded but cannot qualify | Demo EXP-A: 0.999 under the approximation, 0.61 under the declared dispersion, correctly refused in that earlier state |
| 4 | Final spec was not fully bound to the approved candidate | Compare after normalising only `backtest_id` and `trials`; `status` rechecks | `test_operational_integration_v1` binding test |
| 5 | PIT manifest could be relabelled; ingestion clock was ignored; target realisation pre-dated the price; duplicate corporate actions were accepted; slice custody was not copied; parent quality was only a warning | Re-derive identity from the hashed spec; enforce `INGESTED_AT`; realise targets no earlier than the price's clock; refuse conflicting duplicate actions; copy and verify the parent custody record; a failed parent blocks the handoff | New PIT tests and the relabelled-manifest regression |
| 6 | Intelligence index treated a Temper `PASS` as unmappable; stored failure classes overrode the taxonomy | Read `parameters.classification`; skip unclassified tuning rows; keep `recorded_failure_class` with a mismatch flag | `test_intelligence_v1` index tests |
| 7 | `FORGE_M` accepted a forged brief hash; Jev crashed on abstention; ratings accepted `AI`; long family tags overflowed | Recompute the hash; accept abstention and score it as a top-1 miss; require `source: HUMAN`; bound the derived tag | Intelligence regression tests |
| 8 | An investigation handoff was not validated before use; a Battle fault could erase a completed confirmation; Battle directory creation failed when absent | Validate the handoff and bind its hash; isolate the Battle step; create the directory | Handoff and demo tests |
| 9 | The demo had no Lab→Battle edge | Freeze one scalar forecast after `CONFIRMED`, with `as_of` after the freeze clock | Demo `battle: FROZEN` |
| 10 | Paper attribution used post-trade weights; long-only sign was checked only for equal weights | Attribute with pre-trade weights; enforce the side sign for every weighting | Battle suite |

The mathematical audit confirmed the Deflated Sharpe formula and the PBO CSCV calculation against published numerical examples (`SR0 0.1132`, `DSR 0.9004`). It also found the inner-tuning leak and the confirmation clock defect, both now fixed.

## 3. Open findings, not fixed

These are recorded as limitations. None is hidden by a passing test.

1. **Battle quantile CRPS** treats forecast quantile values as an equal-weighted sample. Scores are computed from 199 declared levels, so the induced distribution differs from the declared one. Not corrected.
2. **Battle PBO group key** omits the quantile-level set, so two forecasts with different level grids could be pooled if other fields match. The Lab demo does not exercise this.
3. **Monitoring, paper and board state-hash bindings** are weaker than the contract's own standard.
4. **Battle export omits pending forecasts**, so an export is not a full snapshot.
5. **Legacy V001 dataset manifest** does not bind its source metadata. V002, the evidence path, does. The V001 builder remains for the simple demo.
6. **Quality `NOT_COMPUTED` and restatement gates** are weaker than a real-data pilot needs: a missing quality report is a warning in some paths.
7. **No automatic consumer** for Scout generation, Jev advice or Battle V002 strategy states, as listed in `docs/operational_integration_v001.md`.
8. **Scout, Search, Pipeline and Loop V001 remain separate command surfaces.** They are not removed, and an operator can still choose a legacy path.

## 4. End-to-end rehearsals

All runs used `python -s` on Windows, with a temporary output root outside the repository.

| Rehearsal | Experiments | Configurations | Result | Duration |
| --- | --- | --- | --- | --- |
| Demo, positive and negative paths | 3 | 24 | PBO PASS 0.4 on EXP-A/EXP-B; EXP-C `NOT_COMPUTED` group and not a candidate; confirmation `CONFIRMED`; Battle `FROZEN` | ~10 s |
| Pilot-scale rehearsal | 10 | 53 | PBO PASS 0.3 on 7 columns and 0.0 on 3; 6 candidates; 0 eligible (`POSITIVE_BUT_NOT_DEFLATED`); no confirmation | 25 s |
| Scale rehearsal | 50 | 238 | 50 terminal experiments; PBO PASS 0.0 on 30 and 15 columns; 25 candidates; 0 eligible (`POSITIVE_BUT_NOT_DEFLATED`); no confirmation | 155 s |
| 100-experiment attempt | 100 | — | Refused `MAX_STAGE_RUNS`: the reviewed cap is 300 stage runs and 100 experiments need at least 300 before tuning or cost variants | 10 s |

The 50-experiment run is the largest complete campaign in this branch. The 100-experiment campaign is **not demonstrated**. The cap is a declared budget, not a bug. Raising it needs an owner decision and a review of the stage-run accounting.

The 3-experiment demo also covers a weak strategy (`EXP-C`), a separate family, an adaptive selection order, three cost levels, confirmation, memory retrieval and now a frozen forward record. It does not cover every failure mode in the mission list: a measured artifact tamper, interrupted execution and budget exhaustion are covered by unit tests, not by one single demo run.

## 5. Recorded verification

Acceptance run on commit `89c8c74`, Windows, `python -s`, 2026-12-10:

| Command | Result | Wall time |
| --- | --- | --- |
| `python -s -m src.research.offline_checks` | **732 tests, OK**, 0 failures, 0 skipped, 11 declared exclusions, 0 forbidden operations | 2021.6 s |
| `python -s tools/guarded_shards.py --jobs 8` (final state) | **732 planned, 732 run, OK**, 11 exclusions, 0 skips, 0 forbidden operations, full guard per shard | **281.6 s** |
| `python -s -m src.research.public_checks` | **521 tests, OK** | 625.8 s |
| Focused 13-module suite (before the final demo change) | 222 tests, OK | 107.1 s |
| Inventory validation (`--inventory`) | exit 0, 126 entries, 1,799 declared tests | ~1 s |
| Docs index | 291 documents | ~1 s |
| Demo | exit 0, `CONFIRMED`, `FROZEN` | ~10 s |
| 50-experiment rehearsal | exit 0, 238 configurations | 155 s |

The 732 run count and the 11 exclusions equal the 743 declared `additional` tests. The guard was not changed. The guarded shard run used the same modules, exclusions and guard logic, in separate processes. The full public suite passed at `89c8c74` before the performance note was added; the documentation-index test was rerun after the index rebuild to 291 documents, and the public suite will run again on the final commit in CI.

Performance work after this acceptance run adds development tooling only. It does not change the guarded suite. The timing and the before/after record are in `docs/verification_performance_v001.md`.

## 6. Environment discrepancy

On this Windows host the default `python` imports a user-site `glcontext` package. The offline guard correctly reports 18 `ForbiddenOperation` violations for that entry point. `python -s` disables only the per-user site directory, so the guard sees the clean interpreter. The guard was not changed, and CI runners do not have the package. Every recorded command uses `python -s`.

## 7. What can and cannot be claimed

**Can be claimed.** The declared synthetic chain is reproducible and fully counted. The reviewed guard passes on a clean interpreter. Grouped PBO, trial accounting, target-horizon purge, confirmation independence, dataset identity and artifact verification are implemented and tested at the boundaries that the audits probed.

**Cannot be claimed.** A real-market association, a forecast, an investable strategy, a calibrated probability, a human-rated measurement plan, a licensed dataset, institutional access, or a live prospective result. The 100-experiment campaign and the Battle V002 strategy path are not demonstrated end to end.

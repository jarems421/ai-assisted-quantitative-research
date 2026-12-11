# WP-24 integration acceptance

**Date:** 2026-12-11.
**Branch:** `development/v1-implementation`.
**Source:** working tree, uncommitted at the time of this record; the commit that
contains this file is the tested source.
**Claim boundary:** synthetic fixtures only. No provider call, credential, licensed
dataset, human rating, order, capital or market claim.

## 1. What was run

| Check | Command | Result |
| --- | --- | --- |
| Integrated chain | `python -s -m unittest tests.test_integration_acceptance_v1 -v` | 1 test, OK, 3.2 s |
| Acceptance suite | `python -s -m unittest tests.test_lab_v1 tests.test_selection_v3 tests.test_memory_record_v2 tests.test_jev_live_v1 tests.test_claim_grade_v1 tests.test_battle_integrity_v3 tests.test_scout_handoff_v2 tests.test_owner_journey_v1 tests.test_whetstone_v2 tests.test_rating_cli_v1 tests.test_integration_acceptance_v1` | 146 tests, OK |
| 10-experiment rehearsal | `python -s tools/acceptance_rehearsal.py --experiments 10 --json` | PASS: 10 planned, 10 ran, 0 missing, 4 recorded scientific stops, 55 ledger rows, 19.19 s |
| 50/100 rehearsal | `python -s tools/acceptance_rehearsal.py --experiments 50,100 --json` | PASS: 50 planned/50 ran, 25 recorded stops, 0 missing, 106.09 s; 100 planned/100 ran, 46 recorded stops, 0 missing, 215.63 s |
| Inventory equality | AST scan of every `tests/test_*.py` against `tests/offline_inventory.json` | 164 modules, 164 entries, every declared method matches |
| Docs index | `python -s -m src.research.docs_index build` | 301 documents |
| Clean checkout | `python -s tools/clean_checkout_acceptance.py` | not run at 10 experiments in this pass; WP-19 ran a 3-experiment copy with plan, dataset, summary and stage results all MATCH |

## 2. The integrated chain

`tests/test_integration_acceptance_v1.py` uses the real implementation at every
boundary and a synthetic fixture only for the data and the model replies.

1. A V003 point-in-time panel is built with six entities, a restatement of an
   older fiscal period, a distribution file and a declared terminal return.
2. A verified slice ends one date before the delisting row, so the V001 engines
   read a realised target on every row while the last target still includes the
   terminal return.
3. `lab_v1.init` generates the three stage specs from a declared plan.
4. `operational.handoff_v2` binds each card, claim hash, measurement plan and
   three spec hashes.
5. `consumer.build` writes a `LAB_CAMPAIGN_V003` bound to a programme root.
6. The campaign runs Crucible, Whetstone and Temper v1.0.
7. `campaign.status` re-derives the summary and reports `VERIFIED`.
8. Jev runs `ADVISORY_REQUEST_V002` through the V002 fixture provider and
   returns `ADVISORY_ONLY_NOT_EVIDENCE` with an unchanged classification.
9. The campaign writes typed `MEMORY_RECORD_V002` records.
10. A second `FORGE_M` generation reads that index and its recorded prompt
    contains the first mechanism and `prior_evidence`.

The test asserts that no stage is skipped, every stage result hash is present,
the restatement did not override the newer period, and the delisting return is
in the panel's final return.

## 3. What the acceptance proves

- The Scout card the Lab runs is the reviewed card: claim, measurement plan,
  mechanism, comparison family and all three spec content hashes are bound.
- A campaign can be registered in a programme, so an attempt and its
  confirmation panel have one-use identity.
- `status` re-derives the result rather than trusting the summary.
- Jev is advisory and cannot change the deterministic record.
- Memory carries the mechanism to a later generation.

It does not prove a market mechanism, a forecast, a cost model calibrated to a
real venue, a licensed dataset, a human review or an executable strategy.

## 4. Acceptance suite

The suite was run on the integrated tree. One first run found a real
cross-package defect after WP-04 changed the confirmation label to
`EXPLORATORY_CONFIRMED`: the Battle bridge still required `CONFIRMED`. The
bridge now accepts either label, requires a matching claim grade, and keeps V001
confirmations readable without a grade. `tests.test_battle_integrity_v3` and
`tests.test_battle_lab_bridge` then passed (17 tests). The final suite then ran
146 tests with OK.

The first run failed; the final run passed. Do not quote the final count without
the correction above.

A later end-review pass found one more real defect: `engine_v2` computed
`ic_inference_significant` before the HAC, block-bootstrap or EWC p-value was
attached to the metrics, so every declared inference method in V002 was treated
as not significant. The flag is now computed after the statistic is attached.
That pass also wired EWC into a V002 Whetstone spec and added the four rating
shell verbs. The suite above was rerun after those fixes.

A final independent review then reproduced eight defects. All eight are fixed:

1. A V002 Whetstone spec was refused by `campaign._policy` because it declares a
   baseline suite, not one `baseline` string. The policy now records
   `TRAIN_MEAN` when the suite declares it.
2. `campaign.status` refused a V002 summary at the schema gate and then at the
   V003 confirmation-procedure fields. It now accepts V002 and V003, keeps the
   V002 checks, and skips only the V003 procedure, selection and split-SE
   checks.
3. `campaign.status` counted review tiers from the V002 vocabulary, so a V003
   `EXPLORATORY_PANEL` record failed its own status. The tier set now follows
   the summary schema, the driver counts all V003 tiers, and the consumer keeps
   the handoff tier instead of mapping it to `STANDARD`.
4. `jev.import_advisory_v2` dropped unknown reply fields. It now refuses them,
   so a weakened `confirmation_required` or a false `headline` cannot enter the
   record without a trace.
5. The driver called programme-wide error control with one p-value, so `m` was
   always 1. It now reads every prior confirmation in the programme and
   records the scope.
6. Four new schema names were not registered, and the schema test scanned only
   four modules. The names are registered and the scan covers the new modules.
7. A refused V001 consumer build left `campaign.json`. The refused manifest is
   now removed; the binding stays as the visible refusal.
8. One acceptance paragraph still said 125 tests. It now matches the table.
9. `LAB_CONFIRMATION_V003` refused the status and `error_control` field that
   the driver writes. The schema now accepts `EXPLORATORY_CONFIRMED`,
   `UNDERPOWERED`, `error_control`, `power`, `ic_periods` and
   `observed_effect`.
10. A programme load failure fell back to an empty state and `m=1`. It now
    refuses the confirmation, and a corrupt prior confirmation is not skipped.

The V002 status path is accepted at the schema gate and passes the V003-only
procedure fields, but no full V002 campaign fixture exercises it end to end.
That is a residual limitation, not a claim that V002 replay is verified.

## 5. Readiness reassessment

The audit's 18 criteria are reassessed against the closure conditions in
`READINESS_REASSESSMENT.md`. A PASS here means the stated closure condition is
met on synthetic evidence. It is not a market or external-data claim.

| Criterion | Status | Evidence |
| --- | --- | --- |
| R-01 point-in-time dataset | PASS (synthetic) | V003 as-of, delisting target, relabelling refusal; `tests/test_pit_provenance_v2.py`; integrated chain |
| R-02 dataset builder | PASS | provenance bound to the hashed spec and custody record; relabelled synthetic refused |
| R-03 licence clarity | EXTERNALLY BLOCKED | no licence, custody record or owner spend decision |
| R-04 deflated Sharpe | PASS | selection accounting and confirmation share one N and sigma; `tests/test_selection_v3.py` |
| R-05 clean PBO matrix | PASS | dynamic splits, split SE, minimum group, `maximum_pbo=1.0` refused |
| R-06 complete trial ledger | PASS | status re-derives outcomes; adaptive row accepted; `tests/test_status_rederivation_v1.py` |
| R-07 untouched confirmation | PASS | programme one-use panel; second campaign refused |
| R-08 target-horizon purge | PASS | realised-target purge and per-row clock; `tests/test_whetstone_v2.py` |
| R-09 dependence-aware inference | PARTIAL | EWC is calibrated and tested, but the conductor still builds V001 Whetstone specs and uses the V001 HAC test |
| R-10 measurement-ready Scout | PASS (synthetic) | V002 handoff, measurement probe, critics, refinement and evaluation |
| R-11 active memory | PASS | typed record, one retrieval, second prompt carries the mechanism |
| R-12 one campaign entry point | PASS | consumer V003 and the owner front door route through `lab_v1` |
| R-13 reproducibility | PARTIAL | V003 reproduction and binding resolution exist; the clean-checkout 10-experiment run has not been executed |
| R-14 pre-registration | PASS | programme id, handoff hash, claim hash and spec hashes enter the plan |
| R-15 operability at 100 runs | PARTIAL | 10/50/100 rehearsals ran every planned experiment with 4/25/46 recorded scientific stops and 0 missing results; interruption and resume at 100 are not exercised |
| R-16 review tiering | PASS | HUMAN two-token M review, duplicate and unknown ids refused, panel evidence checked |
| R-17 independent quality evaluation | PASS (harness) | HMAC item ids, blinded sheet, ITT, kappa and permutation tests; no human rating exists |
| R-18 forward plan | PASS (synthetic) | verified source, race-free ledger, family key, stop accrual, advisory status |

Counts: 14 PASS, 3 PARTIAL, 1 EXTERNALLY BLOCKED. The audit's previous 0 PASS
was a statement that no path produced the claimed property. That is no longer
true for the synthetic paths above. The readiness claim still excludes real
data, provider activation, human review and market evidence.

## 6. Residual limitations

1. `lab_v1.init` still scaffolds V001 Whetstone specs, and Temper V002 is a set
   of optional fields. A campaign that is given a V002 Whetstone spec now runs
   EWC (the engine records p, nu, persistence and MDE), but a new scaffolded
   campaign does not use it yet. R-09 stays PARTIAL.
2. The integrated chain uses a V003 slice because the V001 engines require a
   realised target on every row. The terminal return enters the target at the
   slice edge; it is not a Temper terminal-exit run.
3. The 10/50/100 rehearsal is mechanical and some experiments stop at a scientific gate. Those stops are recorded, not skipped. Resume at 100 experiments is not run.
4. The clean-checkout 10-experiment acceptance is not run in this pass.
5. No remote CI run, no guarded full-tree suite and no public-suite run across
   the integrated tree.
6. No live provider, credential, licensed panel, human rating or signature.
7. The Battle state payload stays `BATTLE_STRATEGY_STATE_V001`; the V003 source
   binding is a typed ledger record beside it so frozen states replay.
8. The rating CLI is wired (`rating-sheet`, `rating-ingest`, `rating-evaluate`,
   `rating-report`). No human rating exists, so only the harness is verified.
9. The provider ledger path is required by the smoke path, not by every direct
   `ProviderSet` construction.

The acceptance is real for the synthetic paths and honest about what it cannot
show. External criteria stay external.

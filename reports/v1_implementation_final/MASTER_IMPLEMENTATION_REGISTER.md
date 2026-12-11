# Master implementation register

**Programme:** Research OS V1 completion.
**Baseline:** `0e404f4` (audit package on `audit/final-v1-specification`).
**Waves recorded:** 0 contracts; 1 integrity and engines; 2 connection; 3 surface,
security and acceptance; 4 WP-24 integrated acceptance.
**Claim boundary:** synthetic fixtures only. No provider call, credential, licensed
dataset, human rating, signature, order, capital or market claim.

## Status vocabulary

| Status | Meaning |
| --- | --- |
| `IMPLEMENTED_TESTED` | Code exists, the named tests pass, and an acceptance record names the command. |
| `IMPLEMENTED` | Code and targeted tests exist, but an independent challenger has not reviewed the exact change. |
| `SPECIFIED` | Design is frozen; no production code in this wave. |
| `NOT_STARTED` | No design change and no code. |
| `EXTERNALLY_BLOCKED` | Needs a credential, licence, human record or real data the programme may not create. |

## Work packages

| WP | Scope | Resolves | Status | Evidence or blocker |
| --- | --- | --- | --- | --- |
| WP-00 | Schema registry, canonical hash, refusals, safe paths, create-once write | Cross-cutting | `IMPLEMENTED_TESTED` | `tests/test_contracts_v003.py`; `tests/test_paths_v2.py` |
| WP-01 | Programme registry, confirmation exposure, verified resume | S09-F02, S13-F02, S14-F03, S12-F04/F06/F10 | `IMPLEMENTED_TESTED` | `tests/test_programme_v1.py`; CLI verbs in WP-20 |
| PZ-01 | Adaptive child compiles and executes | New requirement | `IMPLEMENTED_TESTED` (MODEL only) | `tests/test_adaptive_v1.py`; MEASUREMENT and COST refused |
| PZ-02 | Confirmation identity is content-based and permanent | New requirement | `IMPLEMENTED_TESTED` | `test_confirmation_copy_is_the_same_panel`, `test_consumption_survives_a_rejection` |
| PZ-03 | Verified resume does not repeat work | S12-F10 | `IMPLEMENTED_TESTED` (3 experiments) | `test_verified_resume_does_not_repeat_completed_work`; 10/100 resume not run |
| WP-02 | Run anchor | S13-F01, C3-F01 | `IMPLEMENTED_TESTED` | `tests/test_run_anchor_v1.py`; HMAC, not Ed25519; conductor does not seal an anchor |
| WP-03 | Status re-derivation | C3-F01, S12-F05/F08 | `IMPLEMENTED_TESTED` | `tests/test_status_rederivation_v1.py`; summary, results, ledger, PBO, confirmation and budget counters re-derived |
| WP-04 | Claim grade and programme error control | S09-F10, C2 | `IMPLEMENTED_TESTED` | `tests/test_claim_grade_v1.py`; `EXPLORATORY_CONFIRMED` and `UNDERPOWERED` are distinct; programme-wide BH helper exists |
| WP-05 | Scout handoff V002 and consumer | S01A-F01/F09, S04-F01/F04, S12-F01/F02/F07 | `IMPLEMENTED_TESTED` | `tests/test_scout_handoff_v2.py`; V003 campaign binds programme, handoff and three spec hashes |
| WP-06 | Measurement plan V002 and probe | S01A-F03/F05, S03-F01, S04-F07/F08 | `IMPLEMENTED_TESTED` | `tests/test_measurement_plan_v2.py`; eight observed probe rows; `NOT_COMPUTED` never passes |
| WP-07 | Critic, refinement, diversity, evaluation | S01A-F04/F07/F10/F11/F12, S01B-F01–F09 | `IMPLEMENTED_TESTED` | `tests/test_critique_refinement_v2.py`, `tests/test_evaluation_v2.py`, `tests/test_rating_cli_v1.py`; four rating shell verbs; no human rating |
| WP-08 | Memory record V002 | S11-F01/F02/F05/F08, S12-F03 | `IMPLEMENTED_TESTED` | `tests/test_memory_record_v2.py`; confirmed/supported are not failures; one retrieval; confirmation record written by the driver |
| WP-09 | Provider registry V002 and transports | S02-F01–F04/F09/F10/F14, S13-F04 | `IMPLEMENTED_TESTED` | `tests/test_provider_registry_v2.py`; fixture and replay only; Gemini Carbon price `UNVERIFIED_CONFLICT` |
| WP-10 | Provider budget, concurrency, audit | S02-F05–F08/F15, S13-F03 | `IMPLEMENTED_TESTED` | `tests/test_provider_budget_v2.py`; cross-process ledger, retry reservation, settlement cap |
| WP-11 | Jev live path | S02-F12, S11-F03/F04 | `IMPLEMENTED_TESTED` (fixture/replay) | `tests/test_jev_live_v1.py`; advisory only, evidence refs resolve, legacy path HISTORICAL |
| WP-12 | Provider activation and smoke | S02-F11/F13 | `EXTERNALLY_BLOCKED` (code/doc part implemented) | `tests/test_provider_smoke_fixture.py`, `docs/provider_activation_v001.md`; three live receipts need owner credentials and spend |
| WP-13 | Inference V002 | S06-F01–F10 | `IMPLEMENTED_TESTED` | `tests/test_inference_v2.py`, `tests/test_whetstone_v2.py`; EWC, floor, gate, MDE; a V002 Whetstone spec classifies with EWC; `init` still scaffolds V001 |
| WP-14 | Whetstone V002 | S07-F01–F10 | `IMPLEMENTED_TESTED` (opt-in V002) | `tests/test_whetstone_v2.py`; V001 specs and results untouched |
| WP-15 | Temper V002 | S08-F01–F09, S05-F01/F07 | `IMPLEMENTED_TESTED` (optional fields) | `tests/test_temper_v2.py`; V001 defaults preserved |
| WP-16 | PIT provenance V002 | S05-F01–F09 | `IMPLEMENTED_TESTED` | `tests/test_pit_provenance_v2.py`; V003 provenance, as-of fix, listing-window missingness, 15 gates |
| WP-17 | Selection and confirmation V003 | S09-F01–F11, S04-F02/F03/F05/F06 | `IMPLEMENTED_TESTED` | `tests/test_selection_v3.py`; one accounting record, dynamic PBO, one-use panel, HUMAN M review |
| WP-18 | Battle integrity V003 | S10-F01–F10 | `IMPLEMENTED_TESTED` | `tests/test_battle_integrity_v3.py`; verified source, race-free ledger, family key, stop accrual |
| WP-19 | Repro registry and recovery | S14-F01–F04, S12-F10 | `IMPLEMENTED_TESTED` | `tests/test_repro_v2.py`; V002/V003 schemas, binding resolution, `recover` writes ABANDONED |
| WP-20 | Front door and scaffold | S15-F01/F02, S12-F06 | `IMPLEMENTED_TESTED` | `tests/test_owner_journey_v1.py`; seven-command path, deterministic scaffold, live Scout refused |
| WP-21 | Filesystem and path hardening | S13-F07, C3-F03 | `IMPLEMENTED_TESTED` | `tests/test_paths_v2.py`; traversal, drive/UNC, case collision, junction, crash-safe create-once |
| WP-22 | Prompt injection and disclosure | S13-F06, S11-F06 | `IMPLEMENTED_TESTED` | `tests/test_injection_disclosure.py`; untrusted wrapper, model path refused, disclosure gate |
| WP-23 | Supply chain and CI | S13-F09/F14/F15, S03-F02 | `IMPLEMENTED_TESTED` | `tests/test_supply_chain.py`; SHA-pinned actions, hash lock, AGENTS split, UA contact |
| WP-24 | Integration acceptance | All | `IMPLEMENTED_TESTED` (synthetic) | `tests/test_integration_acceptance_v1.py`, `tools/acceptance_rehearsal.py`, `WP24_ACCEPTANCE.md`; R-09/R-13/R-15 PARTIAL, R-03 external |

## New requirements

| ID | Requirement | Status | Evidence |
| --- | --- | --- | --- |
| PZ-01 | A failed parent produces a compiled child that runs through the conductor | `IMPLEMENTED_TESTED` | MODEL dimension; parent summary unchanged |
| PZ-02 | Confirmation identity is content-based and consumption is permanent | `IMPLEMENTED_TESTED` | Renamed, reordered and widened copy blocked |
| PZ-03 | Resume keeps verified work and does not reopen a consumed panel | `IMPLEMENTED_TESTED` | 3 experiments |
| PZ-04 | Evaluation protocol is statistically defensible | `IMPLEMENTED_TESTED` (synthetic) | `test_evaluation_v2.py` |
| PZ-05 | Error control has a defined family and valid inputs | `IMPLEMENTED_TESTED` (synthetic) | `test_claim_grade_v1.py` |
| PZ-06 | Literature and evidence discovery pathway | `IMPLEMENTED` (offline lane) | `test_measurement_plan_v2.py`; no live discovery |
| PZ-07 | Level A packet is consumable by a real execution path | `PARTIAL` | Packet binding exists; no signed packet exists |

## Finding dispositions

| Finding | Severity | Correction | Test | Status |
| --- | --- | --- | --- | --- |
| S09-F02 | Critical | Programme journal, one-use plan, one-use panel | `tests/test_programme_v1.py` | `IMPLEMENTED` |
| S13-F02 | Critical | Create-once programme declaration and hash chain | same | `IMPLEMENTED` |
| C3-F01 | Critical | `status` re-derives every outcome | `tests/test_status_rederivation_v1.py` | `IMPLEMENTED` |
| S13-F01 | Critical | Root manifest and keyed anchor outside the tree | `tests/test_run_anchor_v1.py` | `IMPLEMENTED` |
| S06-F01–F10 | Critical | EWC, floor, persistence gate, MDE | `tests/test_inference_v2.py` | `IMPLEMENTED`; campaign wiring partial |
| S07-F01–F10 | Critical | Per-row clock, realised-target purge, horizon alignment, baselines | `tests/test_whetstone_v2.py` | `IMPLEMENTED`; opt-in |
| S09-F01–F05 | Critical/High | One selection accounting, dynamic PBO, group minimum | `tests/test_selection_v3.py` | `IMPLEMENTED` |
| S10-F01–F03 | Critical/High | Verified source, locked ledger, family key | `tests/test_battle_integrity_v3.py` | `IMPLEMENTED` |
| S01A-F01/F03/F12 | High | Bound handoff, measurement probe, re-review of a hard finding | `tests/test_scout_handoff_v2.py`, `test_measurement_plan_v2.py`, `test_critique_refinement_v2.py` | `IMPLEMENTED` |
| S04-F02/F03/F05 | High | HUMAN M review, derived tier, duplicate refusal | `tests/test_selection_v3.py` | `IMPLEMENTED` |
| S05-F01–F09 | High | V003 provenance, as-of fix, delisting return, missingness, adjusted price | `tests/test_pit_provenance_v2.py` | `IMPLEMENTED` |
| S08-F01–F09 | High | Terminal return, total return, cost basis, stress, drawdown | `tests/test_temper_v2.py` | `IMPLEMENTED`; V001 defaults kept |
| S11-F01/F02/F05 | High | Typed memory, success semantics, one retrieval | `tests/test_memory_record_v2.py` | `IMPLEMENTED` |
| S12-F01/F02/F05/F06/F10 | High | Bound handoff, V003 plan, status, partial rule, resume | `test_scout_handoff_v2.py`, `test_status_rederivation_v1.py`, `test_programme_v1.py` | `IMPLEMENTED` |
| S13-F06/F07/F09/F14 | High/Medium | Disclosure gate, path hardening, SHA pins, hash lock | `test_injection_disclosure.py`, `test_paths_v2.py`, `test_supply_chain.py` | `IMPLEMENTED` |
| S14-F01/F04 | High/Medium | V003 repro, binding resolution | `tests/test_repro_v2.py` | `IMPLEMENTED` |
| S15-F01/F02 | High | Seven-command front door and deterministic scaffold | `tests/test_owner_journey_v1.py` | `IMPLEMENTED` |
| S02-F01–F15 | High/Medium | Registry V002, roles, identity, budget, smoke | `test_provider_registry_v2.py`, `test_provider_budget_v2.py`, `test_provider_smoke_fixture.py` | `IMPLEMENTED`; live receipts external |

`IMPLEMENTED` means the code and the named tests exist and the acceptance record
names the command. It does not mean an independent auditor has verified the
exact change or that a real market claim is true.

## Contract note (2026-12-11)

`CONFIRMATION_EXPOSURE_V001` gained two compatible `outcome` values:
`EXPLORATORY_CONFIRMED` and `UNDERPOWERED`. No field changed, no old row is
rewritten, and every old value still validates. The reason is WP-04: an
exploratory pass is not a confirmatory `CONFIRMED`, and an underpowered test is
not a `REJECTED`. `consumer.build` also gained an optional `programme_root`
argument so a V003 campaign can bind the programme it belongs to; without it the
campaign had a programme id but no registry, so the one-use panel could not be
enforced at run time. `battle_bridge` now accepts `EXPLORATORY_CONFIRMED` with
claim grade `EXPLORATORY` and keeps V001 confirmations readable without a grade.

## Audits that ran

- First wave: four integrity defects reproduced and corrected (confirmation
  rewrite, repeated resume, forged resume, duplicate child).
- Second wave: three failures reproduced and corrected (budget counters,
  ledger path swap, settlement over reservation). Two further corrections:
  anchor trust pins and Temper cash reporting.
- WP-24 integration pass found one cross-package defect: the Battle bridge
  required `CONFIRMED` after WP-04 introduced `EXPLORATORY_CONFIRMED`. It now
  accepts either label with a matching claim grade and keeps V001 confirmations
  readable.
- Final independent audit: run once at the end of the programme. It reproduced
  ten defects: V002 baseline refusal, V002 status refusal, V003 tier mismatch,
  dropped Jev reply fields, `m=1` error control, unregistered schemas, a refused
  V001 build that left its manifest, a stale test count, a confirmation schema
  that refused its own written status, and a programme-load fallback that
  restored `m=1`. All ten are fixed and recorded in `WP24_ACCEPTANCE.md`
  section 4.

## What is still not done

- `lab_v1.init` scaffolds V001 Whetstone specs. A campaign given a V002 spec
  runs EWC, but a new scaffolded campaign does not use it yet (R-09).
- The Battle payload remains `BATTLE_STRATEGY_STATE_V001`; the V003 binding is a
  typed ledger record beside it so frozen states replay.
- The clean-checkout 10-experiment run and the 50/100 rehearsal are acceptance
  tools; only the counts actually printed are evidence.
- No remote CI run, guarded full-tree suite or public-suite run across the
  integrated tree.
- No live provider, credential, licensed data, human review, signature, order
  or capital.
- WP-12 live receipts and WP-24 external criteria remain external.

## Readiness

`WP24_ACCEPTANCE.md` reassesses the 18 criteria: 14 PASS on synthetic evidence,
3 PARTIAL (R-09, R-13, R-15) and 1 EXTERNALLY BLOCKED (R-03). This is not a
market-readiness claim. The audit's original 0 PASS remains the historical
position at `a9422d0`.

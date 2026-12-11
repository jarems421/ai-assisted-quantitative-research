# Master implementation register

**Programme:** Research OS V1 completion.
**Baseline:** `0e404f4` (audit package on `audit/final-v1-specification`).
**Waves recorded:** WP-00/WP-01 and Phase Zero 4.1–4.3; then WP-02, WP-03, WP-09,
WP-10, WP-13, WP-14 and WP-15.
**Claim boundary:** synthetic fixtures only. No provider call, real dataset, human review,
capital or market claim.

## Status vocabulary

| Status | Meaning |
| --- | --- |
| `IMPLEMENTED_TESTED` | Code exists, the named tests pass, and the acceptance record names the command. |
| `IMPLEMENTED` | Code exists and targeted tests pass, but an independent challenger has not reviewed it. |
| `SPECIFIED` | Design frozen in `PHASE_ZERO_AMENDMENTS.md`; no production code. |
| `NOT_STARTED` | No design change and no code in this wave. |
| `EXTERNALLY_BLOCKED` | Needs a credential, licence, human record or real data that the programme may not create. |

## Work packages

| WP | Wave | Scope | Resolves | Status | Evidence or blocker |
| --- | --- | --- | --- | --- | --- |
| WP-00 | 0 | Schema registry, canonical hash, refusals, safe paths, create-once write | Cross-cutting | `IMPLEMENTED_TESTED` | `tests/test_contracts_v003.py`, 12 tests |
| WP-01 | 1 | Programme registry, confirmation exposure, verified resume | S09-F02, S13-F02, S14-F03, S12-F04/F06/F10 | `IMPLEMENTED_TESTED` | `tests/test_programme_v1.py`, 11 tests; CLI verbs belong to WP-20 |
| PZ-01 | 1 | Adaptive child compiles and executes (Phase Zero 4.1) | New requirement | `IMPLEMENTED_TESTED` (MODEL only) | `tests/test_adaptive_v1.py`, 4 tests |
| PZ-02 | 1 | Confirmation consumption by content (Phase Zero 4.2) | New requirement | `IMPLEMENTED_TESTED` | `test_confirmation_copy_is_the_same_panel`, `test_consumption_survives_a_rejection` |
| PZ-03 | 1 | Verified resume of an interrupted run (Phase Zero 4.3) | S12-F10 | `IMPLEMENTED_TESTED` (3 experiments) | `test_verified_resume_does_not_repeat_completed_work`; 10/100 scale not run |
| WP-02 | 1 | Run anchor | S13-F01, C3-F01 | `IMPLEMENTED_TESTED` | `tests/test_run_anchor_v1.py`, 20 tests; HMAC, not Ed25519; trust and owner pins; not sealed by the conductor yet |
| WP-03 | 1 | Status re-derivation | C3-F01, S12-F05/F08 | `IMPLEMENTED_TESTED` | `tests/test_status_rederivation_v1.py`, 11 tests; summary, result, ledger, confirmation, PBO and all four budget-counter mutations refused |
| WP-04 | 3 | Claim grade and programme error control | S09-F10, C2 | `SPECIFIED` | Phase Zero 4.5 |
| WP-05 | 2 | Scout handoff V002 | S01A-F01/F09, S04-F01/F04, S12-F01/F02/F07 | `NOT_STARTED` | Contract in the audit specification |
| WP-06 | 2 | Measurement plan V002 and probe | S01A-F03/F05, S03-F01, S04-F07/F08 | `NOT_STARTED` | Depends on Phase Zero 4.6 for discovery |
| WP-07 | 2 | Critic, refinement, diversity, evaluation | S01A-F04/F07/F10/F11/F12, S01B-F01–F09 | `SPECIFIED` | Phase Zero 4.4 |
| WP-08 | 2 | Memory record V002 | S11-F01/F02/F05/F08, S12-F03 | `NOT_STARTED` | Contract in the audit specification |
| WP-09 | 1 | Provider registry V002 and transports | S02-F01–F04/F09/F10/F14, S13-F04 | `IMPLEMENTED_TESTED` | `tests/test_provider_registry_v2.py`, 12 tests; fixture and replay only; Gemini Carbon price `UNVERIFIED_CONFLICT` |
| WP-10 | 1 | Provider budget, concurrency, audit | S02-F05–F08/F15, S13-F03 | `IMPLEMENTED_TESTED` | `tests/test_provider_budget_v2.py`, 14 tests; settlement capped by the reservation; ledger path binding; no live call |
| WP-11 | 2c | Jev live path | S02-F12, S11-F03/F04 | `NOT_STARTED` | Depends on WP-08 and WP-09 |
| WP-12 | 3 | Provider activation and smoke | S02-F11/F13 | `EXTERNALLY_BLOCKED` | Owner credentials and spend; the registry and budget are ready to smoke |
| WP-13 | 1 | Inference V002 | S06-F01–F10 | `IMPLEMENTED_TESTED` (standalone) | `tests/test_inference_v2.py`, 9 tests; EWC, floor, gate, MDE; wiring belongs to WP-17 |
| WP-14 | 1 | Whetstone V002 | S07-F01–F10 | `IMPLEMENTED_TESTED` (opt-in V002) | `tests/test_whetstone_v2.py`, 13 tests; the conductor still builds V001 specs |
| WP-15 | 1 | Temper V002 | S08-F01–F09, S05-F01/F07 | `IMPLEMENTED_TESTED` (optional fields) | `tests/test_temper_v2.py`, 13 tests; V001 specs keep their defaults |
| WP-16 | 1 | PIT provenance V002 | S05-F01–F09 | `NOT_STARTED` | Needs the WP-15 terminal and adjusted-price contract |
| WP-17 | 2a | Selection and confirmation V003 | S09-F01–F11, S04-F02/F03/F05/F06 | `NOT_STARTED` | Depends on WP-13, WP-15, WP-16 |
| WP-18 | 2a | Battle integrity V003 | S10-F01–F10 | `NOT_STARTED` | Depends on WP-17 |
| WP-19 | 3 | Repro registry and recovery | S14-F01–F04, S12-F10 | `NOT_STARTED` | Resume core exists in WP-01; repro registry open |
| WP-20 | 3 | Front door and scaffold | S15-F01/F02, S12-F06 | `NOT_STARTED` | Adds the CLI verbs; must make the programme block mandatory |
| WP-21 | 1 | Filesystem and path hardening | S13-F07, C3-F03 | `NOT_STARTED` | WP-00 supplies `safe_relative` and `atomic_write_once` |
| WP-22 | 1 | Prompt injection and disclosure | S13-F06, S11-F06 | `NOT_STARTED` | No code in this wave |
| WP-23 | 1 | Supply chain and CI | S13-F09/F14/F15, S03-F02 | `NOT_STARTED` | No code in this wave |
| WP-24 | 4 | Integration acceptance | All | `NOT_STARTED` | Needs the waves above |

## Finding dispositions recorded so far

| Finding | Severity | Original failure | Correction | Test | Status |
| --- | --- | --- | --- | --- | --- |
| S09-F02 | Critical | A second campaign reset the trial count and could re-use a confirmation panel | A programme journal counts every attempt; a plan hash is one-use; a panel is one-use | `test_plan_reuse_is_refused`, `test_consumption_survives_a_rejection`, `test_second_confirmation_record_is_refused` | `IMPLEMENTED` for a programme-bound campaign; an unbound campaign is still possible until WP-20 |
| S13-F02 | Critical | No programme-level identity or attempt history | Create-once declaration plus hash-chained journal | `test_journal_is_hash_chained` | `IMPLEMENTED` |
| S14-F03 | High | A failed attempt could disappear from the record | `RUN_ABANDONED` and `RUN_FINISHED` stay in the journal | `test_abandoned_attempt_remains_visible` | `IMPLEMENTED` |
| S12-F04 | High | No resume; the whole plan was repeated | Verified resume contract and a new attempt with an immutable link | `test_verified_resume_does_not_repeat_completed_work` | `IMPLEMENTED` |
| S12-F06 | High | Recovery offered a directory, not a plan | Resume names completed and remaining ids before it runs | same | `IMPLEMENTED` |
| S12-F10 | High | Interrupted work was not distinguished from tampered work | Result-hash and ledger verification before any id is called complete | same | `IMPLEMENTED` |
| S13-F01 | Critical | Self-consistent bytes were accepted as authentic | Root manifest plus an anchor MAC with a key outside the run tree; content, chain and authenticity reported separately | `test_self_consistent_chain_is_not_authentic`, `test_tampered_result_is_detected` | `IMPLEMENTED` |
| C3-F01 | Critical | A derived outcome could be edited in the summary | `status` re-derives classification, candidates, PBO membership, confirmation basis and artifact identities from the artifacts | `tests/test_status_rederivation_v1.py` | `IMPLEMENTED` |
| S02-F01–F04 | High | Provider registry and transports were a fixture stub | ProviderSet, role routing, structured outputs, model identity, source-dated verification metadata | `tests/test_provider_registry_v2.py` | `IMPLEMENTED`; Gemini Carbon price unverified |
| S02-F05–F08 | High | Spend could reset through a new object or process | Cross-process hash-chained ledger with an OS lock; reservations never released | `tests/test_provider_budget_v2.py` | `IMPLEMENTED` |
| S06-F01–F10 | Critical | HAC and bootstrap were not calibrated for the declared dependence | EWC with overlap-aware ν, a 36-period floor, a persistence gate and an MDE; refusals outside the domain | `tests/test_inference_v2.py` | `IMPLEMENTED`; integration in WP-17 |
| S07-F01–F10 | Critical | Decision clocks and purge used calendar approximations | V002 spec with per-row clocks, realised-target purge, explicit horizon, nested tuning, baselines | `tests/test_whetstone_v2.py` | `IMPLEMENTED`; the conductor still builds V001 specs |
| S08-F01–F09 | High | Temper dropped held entities, mixed price bases and had no cost basis | Terminal returns, adjusted-price total return, lag, cost basis, derived stress and benchmark | `tests/test_temper_v2.py` | `IMPLEMENTED`; V001 defaults preserved |

`IMPLEMENTED` here means the code and the named tests exist. Independent verification is
scheduled in the final challenge programme (WP-24). No finding is marked `VERIFIED` in
this wave.

## Independent audit of the first wave

The first wave was reviewed by a separate auditor after its first commit. It reproduced
four integrity failures. All four are corrected and each has a regression test:

| Defect | Failure | Correction | Test |
| --- | --- | --- | --- |
| Confirmation rewrite | A second `CONFIRMATION_RECORDED` row could replace `REJECTED` with `CONFIRMED` | `record_confirmation` refuses a non-`PENDING` outcome | `test_second_confirmation_record_is_refused` |
| Repeated resume | A second resume repeated the remaining investigations | `resume_contract` refuses `ALREADY_RESUMED` unless the declared child is the one being validated | inside `test_verified_resume_does_not_repeat_completed_work` |
| Forged resume | A hand-written `completed: []` block was accepted | `campaign._validate` re-derives the plan, completed set, remaining set and both spent counters from the registry | inside `test_verified_resume_does_not_repeat_completed_work` |
| Child re-declaration | A duplicate `ADAPTIVE_DECLARED` reset the executed flag and the child budget | `adaptive.execute` refuses an existing child id; `_state` never clears an executed flag | inside `test_failed_parent_produces_an_executing_child` |

Resume spending now uses stage-run invocations for the `max_stage_runs` ceiling and trial
configurations for the inherited trial count. `atomic_write_once` retries a short write.

The programme block is still optional. WP-20 must make it mandatory; forcing it now would
break historical campaigns that must stay reproducible.

## Second wave: what was delivered and what is not wired

| Area | Delivered | Not wired yet |
| --- | --- | --- |
| Anchor | `lab_v1/anchor.py`; manifest, MAC, trust file, separate verdicts | `driver` does not seal at the end of a run; `status` does not report the anchor verdict |
| Status | `campaign.status` re-derives the summary from the artifacts | It does not yet consume the anchor |
| Providers | Registry V002, `ProviderSet`, budget ledger, fixture/replay transports | The V001 provider path, Scout and Jev are not migrated; `LiveTransport` is unexercised |
| Inference | `lab_v1/inference_v2.py` with calibration | Whetstone and selection still use the old estimator |
| Whetstone | V002 engine, spec, baselines, purge | The conductor builds V001 specs; V002 stays opt-in and still classifies with the V001 HAC/block p-values |
| Temper | V002 optional fields, terminal returns, total return, stress | The conductor uses V001 defaults; WP-17 must require the new fields |

## Independent audit of the second wave

A separate auditor reproduced three failures. All three are corrected, with tests:

| Failure | Correction | Test |
| --- | --- | --- |
| `status` trusted four of the six budget counters | `stage_runs`, `final_evaluations` and `cost_stress_runs` are re-derived from the ledger and artifacts; `model_fits` must equal the reservation and carry `RESERVED_UPPER_BOUND` | four `BUDGET_ACCOUNTING_CHANGED` cases |
| A second spend ledger at a new path authorised a second call | A routing may declare one `ledger_path`; `ProviderSet` refuses any other file | `test_a_declared_ledger_path_cannot_be_swapped` |
| A settlement could exceed its reservation | `settle` refuses actual spend above the batch reservation and output above the reserved maximum | two settlement tests |

Two further corrections: trust-hash and owner pins in `verify_anchor`, and a reported cash
leg in Temper after a terminal exit. The ledger path remains optional in a fixture
routing; WP-12 must require it for a production activation.

## New requirements

| ID | Requirement | Status | Evidence |
| --- | --- | --- | --- |
| PZ-01 | A failed parent produces a compiled child that executes through the conductor | `IMPLEMENTED_TESTED` | MODEL dimension; parent summary unchanged |
| PZ-02 | Confirmation identity is content-based and consumption is permanent | `IMPLEMENTED_TESTED` | Renamed, reordered and widened copy blocked |
| PZ-03 | Resume keeps verified work and does not reopen a consumed panel | `IMPLEMENTED_TESTED` | 3-experiment demonstration |
| PZ-04 | Evaluation protocol is statistically defensible | `SPECIFIED` | Phase Zero 4.4 |
| PZ-05 | Error control has a defined family and valid inputs | `SPECIFIED` | Phase Zero 4.5 |
| PZ-06 | Literature and evidence discovery pathway | `SPECIFIED` | Phase Zero 4.6 |
| PZ-07 | Level A packet is consumable by a real execution path | `SPECIFIED` | Phase Zero 4.7 |

## What these waves did not do

- WP-04, WP-05, WP-06, WP-07, WP-08, WP-11, WP-12, WP-16, WP-17, WP-18, WP-19, WP-20,
  WP-21, WP-22, WP-23 and WP-24 are still open. The 25 work packages are not complete.
- No provider, credential, dataset, licence, human rating or signature was touched.
- No 10-, 50- or 100-experiment campaign was run.
- No guarded full suite, remote CI or independent challenger ran across the whole tree.
- No readiness criterion is upgraded. The audit's 0 PASS / 17 PARTIAL / 1 EXTERNALLY
  BLOCKED remains the current readiness position until WP-24 reassesses it.

## Next work, in dependency order

1. WP-21, WP-22 and WP-23, because they are independent of the scientific waves and close
   security findings before the front door is built.
2. WP-16, because WP-15 and WP-17 need the point-in-time and total-return contract.
3. WP-17, then WP-18, with WP-13 and WP-15 required by the campaign.
4. WP-05, WP-06, WP-07, WP-08, then WP-11.
5. WP-19, WP-20, WP-04, WP-12, WP-24.

The order follows the audit's ownership rules: A owns `campaign.py` before H, D owns the
inference fields before E, E2 owns selection before B, B finishes memory before C, and G
owns the CLI before I.

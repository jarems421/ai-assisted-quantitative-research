# Programme state

**Read this file first. It is the resume entry point. It is not a readiness claim.**

Last updated: 2026-12-11.

## Position

| Item | State |
| --- | --- |
| Baseline audit package | `0e404f4`, preserved unchanged |
| Integration branch | `development/v1-implementation`, from the audit baseline |
| Tested source | the commit that contains this file; see `WP24_ACCEPTANCE.md` for the exact tested tree |
| Gate G0 (contracts) | Passed |
| Gate G1 (integrity and engines) | Passed for the synthetic tests |
| Gate G2 (connection) | Passed for the synthetic tests |
| Gate G3 (surface and acceptance) | Passed with the residuals in section 6 |
| Gate G4 (CI) | Not run; local suites only |
| Gate G5 (readiness) | 14 PASS / 3 PARTIAL / 1 EXTERNALLY BLOCKED on synthetic evidence |
| Completed work packages | WP-00 to WP-24, with the qualifications below |
| WP-12 | Code and fixture smoke implemented; three live receipts external |
| Completed Phase Zero items | 4.1 (MODEL only), 4.2, 4.3, 4.4, 4.5, 4.6 (offline), 4.7 (binding only) |
| Active subagents | None |
| Failed tests | None in the recorded acceptance runs |
| Independent audit | First and second waves audited; the final review reproduced ten defects, all fixed with regression tests where reachable (see `WP24_ACCEPTANCE.md` section 4) |
| External blockers | Provider credentials, licensed data, human rating, signed Level A packet, real experiments |

## What exists

### Contracts and integrity

- `lab_v1/contracts_v003.py`: one schema registry, canonical hashes, strict
  refusals, `safe_relative`, crash-safe `atomic_write_once`.
- `lab_v1/programme.py`: create-once programme, hash-chained journal, one-use
  plan and confirmation panel, verified resume. `EXPLORATORY_CONFIRMED` and
  `UNDERPOWERED` are distinct outcomes.
- `lab_v1/anchor.py`: root manifest, HMAC anchor and trust file outside the run
  tree. Content, chain and authenticity are separate. The conductor does not
  seal an anchor.
- `lab_v1/adaptive.py`: one MODEL child per declaration; MEASUREMENT and COST
  are refused.
- `lab_v1/campaign.py`: V002 and V003 plans, status re-derivation, selection
  accounting, PBO V004, confirmation V003, claim grade, budget counters.
- `lab_v1/claims.py`: grade, packet binding, MDE, power, Benjamini–Hochberg.

### Data and science

- `lab_v1/pit.py`: V002 and V003 panels; V003 provenance, as-of join, listing
  windows, total return, terminal return, 15 quality gates.
- `lab_v1/inference_v2.py`: EWC with a 36-period floor, persistence gate and MDE.
- `whetstone_v1/engine_v2.py`: per-row clock, realised-target purge, nested
  tuning, baselines, stability.
- `temper_v1/engine.py`: declared lag, total return, terminal exits, cost basis,
  derived cost stress, drawdown basis.
- `lab_v1/accounting.py`: one `SELECTION_ACCOUNTING_V002` record for the
  candidate and the confirmation.

### Connection

- `intelligence_v1/operational.py`: V001 and V002 handoffs, measurement plans,
  critic roles, refinement and diversity controls.
- `lab_v1/consumer.py`: V002 handoff to `LAB_CAMPAIGN_V003`, with a programme
  root, claim hash, spec hashes and measurement binding.
- `lab_v1/memory.py` and `intelligence_v1/knowledge.py`: typed
  `MEMORY_RECORD_V002`, one retrieval, mechanism-aware briefs.
- `intelligence_v1/jev.py`: advisory V002 through the provider layer; the
  deterministic classification is read-only.
- `battle_v1/` and `lab_v1/battle_bridge.py`: verified source, locked ledger,
  family key with `strategy_state_hash`, stop accrual.

### Providers and security

- `provider_registry_v2.py`, `provider_budget_v2.py`: routes, model identity,
  structured output, cross-process spend ledger, retry reservation.
- `disclosure.py`: untrusted wrapper and licensed-data gate.
- `source_v1/transport.py`: contact-bearing User-Agent, no redirect or private
  address.
- `.github/workflows`: SHA-pinned actions and a hash-locked offline requirement
  set.

### Surface

- `lab_v1/init.py` and `lab_v1/__main__.py`: seven-command owner path, strict
  objective, offline Scout lane, interpretation, progress and next action.
- `docs/LIVE_SURFACE.md`: every module and Lab verb classified.
- `tools/acceptance_rehearsal.py`: 10/50/100 experiment mechanical rehearsal.
- `tools/clean_checkout_acceptance.py`: clean-copy comparison.

## Frozen contracts

Do not change these without a new version and a migration note:

- `RESEARCH_PROGRAMME_V001`, `PROGRAMME_JOURNAL_V001`, `CONFIRMATION_EXPOSURE_V001`
- `PROGRAMME_RESUME_V001`, `ADAPTIVE_CHILD_V001`
- `RUN_ROOT_MANIFEST_V001`, `RUN_ANCHOR_V001`, `RUN_ANCHOR_TRUST_V001`
- The optional `programme`, `resume` and `adaptive` blocks of `LAB_CAMPAIGN_V002`
- The V001/V002 stage specs and their frozen results

The ABI is `validate`, `content_sha256`, `refuse`, `safe_relative`,
`atomic_write_once`. Later work imports these; it does not re-implement them.

## Residual limitations

1. `lab_v1.init` still scaffolds V001 Whetstone specs. A campaign given a V002
   Whetstone spec now runs the calibrated EWC test, but a new scaffolded
   campaign does not use it yet, so R-09 is PARTIAL.
2. The integrated acceptance uses a V003 slice because the V001 engines require
   a realised target on every row. The terminal return enters the target at the
   slice edge; it is not a Temper terminal-exit run.
3. The 10/50/100 rehearsal is mechanical. Resume at 100 experiments is not run.
4. The clean-checkout 10-experiment acceptance is not run. WP-19 ran a
   3-experiment copy with plan, dataset, summary and stage results all MATCH.
5. The Battle payload stays `BATTLE_STRATEGY_STATE_V001`; the V003 source binding
   is a typed ledger record beside it so frozen states replay.
6. The rating harness is wired as four shell verbs; no human rating exists.
7. No remote CI, guarded full-tree suite or public-suite run across the
   integrated tree.
8. No live provider, credential, licensed data, human rating, signature, order
   or capital.
9. WP-12 live receipts and the external parts of WP-24 remain external.

## How to resume

1. Read this file, then `MASTER_IMPLEMENTATION_REGISTER.md` and
   `WP24_ACCEPTANCE.md`.
2. Run the targeted suite:

   `python -s -m unittest tests.test_contracts_v003 tests.test_programme_v1 tests.test_adaptive_v1 tests.test_run_anchor_v1 tests.test_status_rederivation_v1 tests.test_provider_registry_v2 tests.test_provider_budget_v2 tests.test_inference_v2 tests.test_whetstone_v2 tests.test_temper_v2 tests.test_pit_provenance_v2 tests.test_selection_v3 tests.test_repro_v2 tests.test_owner_journey_v1 tests.test_paths_v2 tests.test_injection_disclosure tests.test_supply_chain tests.test_scout_handoff_v2 tests.test_measurement_plan_v2 tests.test_critique_refinement_v2 tests.test_evaluation_v2 tests.test_memory_record_v2 tests.test_jev_live_v1 tests.test_claim_grade_v1 tests.test_battle_integrity_v3 tests.test_provider_smoke_fixture tests.test_integration_acceptance_v1`

3. Run the integrated campaign regression:

   `python -s -m unittest tests.test_lab_v1 tests.test_operational_integration_v1 tests.test_campaign_continuity_v1 tests.test_research_lifecycle_v1 tests.test_battle_lab_bridge`

4. Run the rehearsal:

   `python -s tools/acceptance_rehearsal.py --experiments 10`

5. Add any new test module to `tests/offline_inventory.json` with a real review
   reason. Run the AST equality check. The file has 164 reviewed modules.
6. Edit docs and rebuild with `python -s -m src.research.docs_index build`.

## Commands and environment

- Windows host. Use `python -s`; a user-site `glcontext` breaks the offline guard.
- Every test uses a temporary directory and a synthetic fixture. No network.
- The rehearsal and the integration test are mechanical; they are not market
  evidence.

## Rules that must not be relaxed

- `lab_v1` is the only conductor. `adaptive.execute` calls `campaign.run`.
- A confirmation panel is consumed at first access, whatever the result. One
  panel has one outcome.
- A resume is re-derived from the registry and happens once per attempt.
- A child changes one dimension and is declared once.
- A self-consistent hash chain is not authenticity.
- Every record keeps `authorises: []`.
- A failing test is fixed by correcting the cause, never by weakening the
  assertion.

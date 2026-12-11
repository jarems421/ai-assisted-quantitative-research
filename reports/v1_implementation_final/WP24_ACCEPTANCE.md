# WP-24 integration acceptance: engineering V1

**Date:** 2026-12-11.
**Branch:** `development/v1-implementation`, not merged into `main`.
**Source:** the exact commit that contains this file; `git clean-checkout` mode
uses that commit, not the working tree.
**Claim boundary:** synthetic fixtures only. No provider call, credential,
licensed dataset, human rating, real signature, order, capital or market claim.

## 1. Checks

| Check | Command | Result |
| --- | --- | --- |
| Focused V1 suite | `python -s -m unittest tests.test_lab_v1 tests.test_owner_journey_v1 tests.test_temper_v2 tests.test_whetstone_v2 tests.test_repro_v2 tests.test_integration_acceptance_v1 tests.test_run_anchor_v1 tests.test_programme_v1 tests.test_level_a_execution` | 142 tests, OK, 221.0 s |
| Historical V002 chain | `python -s -m unittest tests.test_integration_acceptance_v1` | 1 test, OK; V002 Whetstone, EWC, total-return Temper, `status` VERIFIED |
| Held-asset terminal return | `python -s -m unittest tests.test_temper_v2.TemperV2Tests.test_handoff_keeps_a_held_asset_terminal_return` | 1 test, OK; held name exits at `-0.35` |
| Level A execution | `python -s -m unittest tests.test_level_a_execution` | 3 tests, OK; signed synthetic packet consumed, no network/spend |
| 10-experiment rehearsal | `python -s tools/acceptance_rehearsal.py --experiments 10 --json` | PASS; 10 planned/10 ran, 0 missing, 49 ledger rows, 20.2 s |
| Interrupted recovery, 10 | `python -s tools/interrupted_recovery.py --experiments 10 --hard --json` | PASS; child process exits abruptly; 2 completed, 8 remaining, 8 ran, 0 repeated, 0 missing |
| Interrupted recovery, 100 | `python -s tools/interrupted_recovery.py --experiments 100 --hard --json` | PASS; child process exits abruptly; 9 completed, 91 remaining, 91 ran, 0 repeated, 0 missing, anchor UNANCHORED |
| Clean-checkout copy, 10 | `python -s tools/clean_checkout_acceptance.py --mode copy --experiments 10` | MATCH; plan, dataset, summary and stage results; replay REPRODUCED |
| Clean-checkout git, 10 | `python -s tools/clean_checkout_acceptance.py --mode git --experiments 10` | MATCH on source commit `9c23556`; plan, dataset, summary and stage results all MATCH; replay REPRODUCED; 34 identical, 173 bindings-only, 60 runtime-metadata, 0 differs; `clean_checkout_final.json` |
| Guarded reviewed suite | `python -s tools/guarded_shards.py --jobs 8` | PASS on source commit `9a0ff47`; 9 shards, 93 modules, 1287 tests, 0 failures, 0 errors, 0 skips, 0 forbidden operations, 478 s |
| Public synthetic suite | `python -s -m src.research.public_checks` | 545 tests, OK (2 skips: local symlink privilege), 530.1 s on source commit `9a0ff47`; `public_checks.log`; Windows CI repeats it on the pushed commit |
| Inventory equality | `python -s -m src.research.offline_checks --inventory` | 165 reviewed modules; 1322 declared methods; guarded plan 93 modules, 1287 tests, 11 excluded |
| CI | GitHub actions `offline-verification` and `public-synthetic` | PASS on source commit `9a0ff47`; offline run `48832776841` (Ubuntu and Windows), public run `48832777009` (Windows) |

## 2. What the V002 chain exercises

1. A V003 point-in-time panel with six entities, a restatement of an older
   period, a distribution file and a declared terminal return.
2. The slice ends one date before the delisting row; the final target still
   includes the terminal return.
3. `lab_v1.init` emits `WHETSTONE_EVALUATION_SPEC_V002` with EWC and a baseline
   suite, and total-return Temper with `terminal_return`, `price_adjusted` and
   `distribution`.
4. `operational.handoff_v2` binds card, claim, measurement plan and all three
   spec hashes.
5. `consumer.build` writes a programme-bound `LAB_CAMPAIGN_V003`.
6. The campaign runs Crucible, Whetstone V002 and Temper.
7. `campaign.status` re-derives the summary, PBO, confirmation and budget, and
   verifies the anchor.
8. Jev runs through the fixture provider and returns advisory only.
9. Typed memory is written; a later generation consumes the mechanism.
10. The integration test asserts the V002 schema, EWC method, total-return
    basis, terminal-return column and lag fields before the run.

The held-asset test separately builds a real handoff from a Whetstone prediction
and a market panel in which entity C delists with a declared `-0.35` terminal
return. Temper holds C through that return and reports one terminal exit.

## 3. Recovery

`tools/interrupted_recovery.py --hard` starts the campaign in a child process.
The child calls `os._exit(17)` inside `campaign._run_stage` after a declared
number of stage runs. It does not catch an exception, flush a summary or run a
cleanup block. The parent process sees the non-zero exit, reads the programme
journal and requests a resume. `PR.resume_run` creates a new attempt with the
same plan scope, runs only the remaining experiment IDs and leaves the completed
ones untouched.

At 10 experiments: child exits after 13 stage runs, 2 completed, 8 remaining,
8 ran after resume, 0 repeated.
At 100 experiments: child exits after 41 stage runs, 9 completed, 91 remaining,
91 ran after resume, 0 repeated. The resumed run completed; its anchor verified
in content and chain, and it remains `UNANCHORED` because no owner key exists.

The resume attempt has its own plan hash and anchor directory. The original
attempt stays `RESUMED`; it is not rewritten.

## 4. Level A

`study_readiness_v1/execution.py` is a consuming path, not another packet
inspector:

1. It calls `approval.verify`, which checks the exact packet scope, every
   required review and the owner signature with trust outside the packet.
2. It refuses a non-`SYNTHETIC` fixture and any owner scope that declares
   network, model or spend.
3. It evaluates the declared construction from the packet measurements, writes
   a `LEVEL_A_EXECUTION_RESULT_V001` outside the packet and returns
   `authorises: []`.

The owner-facing `lab_v1 run` command now refuses a manifest without a verified
`programme` block. `C.run` remains the library entry point for synthetic and
legacy fixtures that have no programme.

The fixture uses a disposable OpenSSH key, as the existing signature test does.
It is not human approval and not a real owner signature.

## 5. Correction history in this pass

- Both failed CI runs had a YAML syntax error at line 22, caused by an unquoted
  `--only-binary=:all:` argument. Both workflows quote it and now trigger on
  this branch.
- The conductor previously did not seal an anchor. It now seals one beside
  every run; `status` verifies it and reports `MISSING` for a legacy tree.
- V002 tuning assumed `embargo_days` and the V001 row type. It is version-aware,
  uses V002 rows and counts the inner purge in periods.
- V002 confirmation assumed `embargo_days`, four-date test windows and a
  historical target error. It now uses periods, eight-date windows and skips a
  target that closed before the decision; the demo confirms again under EWC.
- The demo's old test expected three Temper failures. Under V002 the weak
  synthetic experiment stops at Whetstone, so the test now asserts that visible
  early stop and the smaller measured selection family.
- A new test module required a reviewed inventory entry. It is registered as
  `public`; the inventory now has 165 modules and 1319 declared methods.

## 6. Readiness

On synthetic evidence: 17 PASS and 1 EXTERNALLY BLOCKED (R-03, licensed data).
R-09 is addressed by the V002 defaults; R-13 by the clean-checkout run; R-15 by
the 100-experiment resume. The audit's original 0 PASS remains the historical
position at `a9422d0`.

## 7. What this does not prove

- No market mechanism, forecast, capacity or actionable strategy.
- No licensed data, live provider receipt, human review or real signature.
- No real forward record in Battle.
- The synthetic `EXPLORATORY_CONFIRMED` label is a workflow label, not evidence
  that the test signal would survive in a market.

### Missing implementation, not an external block

- Discovery Lab is an offline record-and-review lane. It has no live acquisition
  adapter; a live source would need a new, separately approved client path.
- Level A execution consumes a verified `SYNTHETIC` packet only. A real signed
  packet needs a data adapter that binds its measurement rows to a licensed
  source; that adapter is not implemented.
- Provider budget accounting is now mandatory for a live generation through
  `ProviderSet`. A raw authorised transport cannot call the generation path.

### External validation only

- An owner-held anchor key and trust file outside the checkout.
- A real human Level A review and signature.
- Licensed data, live provider receipts and a real market forward record.

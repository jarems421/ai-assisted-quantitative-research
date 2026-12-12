# Programme state: engineering V1

**Read this file first. It is the resume entry point. It is not a market or live-readiness claim.**

Last updated: 2026-12-12.

**Current continuation:** the four research-intelligence work packages are on
`development/research-intelligence-completion` (based on `0004053`), unmerged.
Their evidence package is `reports/research_intelligence_v1/`. This section is
historical V1 status; the new package is the current record for that pass.

## Position

| Item | State |
| --- | --- |
| Audit baseline | `0e404f4` / `a9422d0`, preserved unchanged |
| Branch | `development/research-intelligence-completion`, based on `0004053` (not merged into `main`) |
| Tested source | `9c23556` (source), with report-only commits after it; `WP24_ACCEPTANCE.md` names the checks |
| Gate G0 contracts | Passed |
| Gate G1 integrity and engines | Passed on synthetic evidence |
| Gate G2 connection | Passed on synthetic evidence |
| Gate G3 surface and acceptance | Passed on synthetic evidence |
| Gate G4 CI | Passed on source commit `9a0ff47`: GitHub runs `48832776841` (offline, Ubuntu and Windows) and `48832777009` (public, Windows) |
| Gate G5 readiness | 17 PASS / 1 EXTERNALLY BLOCKED expected on synthetic evidence; R-03 remains external |
| Work packages | WP-00 to WP-24 implemented and tested |
| Phase Zero | PZ-01 to PZ-07 implemented and exercised |
| Failed tests | None in the recorded final focused, guarded or public runs |
| External blockers | Live provider receipts, licensed data, human ratings, a real signed Level A packet, a real forward record |
| Historical artifacts | Not edited; corrections are additive records |

## What is implemented

### Integrity and programme

- `lab_v1/programme.py`: create-once programme, hash-chained journal, one-use plan
  and confirmation panel, verified resume. `EXPLORATORY_CONFIRMED` and
  `UNDERPOWERED` are distinct outcomes.
- `lab_v1/anchor.py` and `lab_v1/ed25519.py`: RFC 8032 Ed25519 over the canonical
  anchor body, SHA-256 public-key fingerprint, trust file outside the run tree.
  The conductor seals every run beside its output root, and `campaign.status`
  verifies content, chain and the anchor verdict. A run without a key is
  `UNANCHORED`, visible, and never called authentic.
- `lab_v1/campaign.py`: V002/V003 plans, outcome re-derivation, selection
  accounting, dynamic PBO, confirmation V003, claim grade, budget counters.
  `status` refuses a changed summary, result, ledger, PBO, confirmation or anchor.

### Science defaults

- `lab_v1/init.py`, `lab_v1/__main__.py`, `lab_v1/handoff.py`: a new scaffold and
  the demo use `WHETSTONE_EVALUATION_SPEC_V002`, EWC inference with its 36-period
  floor and MDE, a baseline suite, an explicit target clock, total-return Temper
  fields, terminal return and execution timing.
- `whetstone_v1/engine_v2.py`: per-row clock, realised-target purge, nested
  tuning, baselines and stability. Tuning is version-aware and supports V002
  periods; it no longer assumes `embargo_days`.
- `temper_v1/engine.py`: declared lag, total return, terminal exits, cost basis,
  derived cost stress and drawdown basis. The handoff carries adjusted price,
  distribution and terminal return, and moves the signal once to the next date.
- `lab_v1/inference_v2.py`: EWC with persistence and MDE gates.

### Connection and lifecycle

- `intelligence_v1/operational.py`: V001/V002 handoffs, measurement plans,
  critic roles, refinement and diversity controls.
- `lab_v1/consumer.py`: V002 handoff to `LAB_CAMPAIGN_V003`, programme-bound,
  with claim, mechanism, measurement and three spec hashes.
- `lab_v1/adaptive.py`: all eight declared dimensions have an executable child
  path. MODEL, COST and PORTFOLIO execute directly; POWER and POPULATION execute
  with a verified child dataset; HORIZON needs a rebuilt target; MEASUREMENT and
  REPLICATION need a verified child dataset with zero parent or confirmation
  overlap. No child acquires data.
- `battle_v1/`, `lab_v1/battle_bridge.py`, `lab_v1/battle_lifecycle.py`: verified
  source, locked ledger, family key, stop accrual and a forward failure retained
  in the scoreboard, monitoring decision, memory and export.
- `lab_v1/memory.py`, `intelligence_v1/knowledge.py`: typed memory, one
  retrieval, mechanism-aware briefs, and a later generation that consumes the
  prior mechanism.

### Discovery and Level A

- `src/research/discovery`: offline, evidence-first Discovery with hash-chained
  records, M/H checklists, source passports, review and disposition. Fixture
  walkthroughs pass; no live acquisition is authorised.
- `study_readiness_v1/gate.py` and `approval.py`: exact packet checks and
  separate owner-controlled signature verification.
- `study_readiness_v1/execution.py`: a consuming path that verifies the signed
  synthetic packet, enforces the zero-network/zero-spend scope and evaluates the
  declared construction into a descriptive result. It authorises nothing. A real
  signed packet and human review remain external.

### Acceptance and operations

- `tools/acceptance_rehearsal.py`: 10/50/100 experiment mechanical rehearsal.
- `tools/interrupted_recovery.py`: genuine interruption, programme resume
  contract, no repeated completed experiment, and a verified anchor. Runs at 10
  and 100 experiments.
- `tools/clean_checkout_acceptance.py`: git or copy clean-tree comparison of
  plan, dataset, summary and stage results, with replay.
- `tools/build_closure_register.py`: 183 original findings plus PZ-01..PZ-07.
- `tools/guarded_shards.py`: parallel reviewed guarded suite.
- `.github/workflows`: SHA-pinned actions, hash-locked dependencies and branch
  triggers for this branch.

## Claim boundary

The software paths are implemented and exercise synthetic fixtures. No provider
call, credential, licensed dataset, human rating, real signature, order, capital
or market result is claimed. `EXPLORATORY_CONFIRMED` is a synthetic workflow
label, not evidence that a mechanism works in markets.

## Residual limitations

1. Ed25519 is pure Python and not constant-time; it protects local integrity,
   not a hostile co-resident process. A hardware or native key would be stronger.
2. The anchor proves possession of a key. It does not authenticate a person.
3. The Level A execution path is verified with a disposable synthetic OpenSSH
   key. A real owner review and signature are external.
4. No licensed LIVE panel, live provider receipt, human rating or real forward
   record exists.
5. Capacity is `UNKNOWN`: no volume or borrow input is declared.
6. The memory graph has no live consumer in V1.
7. Subscription CLI billing and post-deprecation Gemini smoke remain external.

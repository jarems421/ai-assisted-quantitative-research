# Programme state

**Read this file first. It is the resume entry point. It is not a readiness claim.**

Last updated: 2026-12-11.

## Position

| Item | State |
| --- | --- |
| Baseline audit package | `0e404f4`, preserved unchanged |
| Integration branch | `development/v1-implementation`, from the audit baseline |
| Tested source | `d6704f1` (second wave, after audit corrections) |
| Gate G0 (contracts) | Passed for the schemas in `contracts_v003.py`, including the anchor records |
| Gate G1 | Partial: integrity, providers, inference, Whetstone and Temper changes exist, but several are not wired into the conductor |
| Current wave | Wave 1 core delivered; security, PIT and selection open |
| Completed work packages | WP-00, WP-01, WP-02, WP-03, WP-09, WP-10, WP-13, WP-14, WP-15 |
| Open work packages | WP-04, WP-05, WP-06, WP-07, WP-08, WP-11, WP-12, WP-16, WP-17, WP-18, WP-19, WP-20, WP-21, WP-22, WP-23, WP-24 |
| Completed Phase Zero items | 4.1 (MODEL only), 4.2, 4.3 |
| Specified, not implemented | 4.4, 4.5, 4.6, 4.7 |
| Active subagents | None |
| Failed tests | None in the recorded runs |
| Independent audit | The first wave was audited; four defects were reproduced and corrected. The second wave is not yet audited. |
| External blockers | Provider credentials, licensed data, human review, real experiments |

## What exists now

### Shared contracts

`src/research/lab_v1/contracts_v003.py`

- `SCHEMAS` with eight registered records: programme, journal, exposure, resume, adaptive
  child, root manifest, anchor, anchor trust.
- `validate`, `canonical_bytes`, `content_sha256`, `refuse`, `identifier`, `hash_text`.
- `safe_relative` and `atomic_write_once` (a short write is retried).
- `unregistered_schemas` scans only the modules a caller names.

### Programme registry

`src/research/lab_v1/programme.py`

- `create`, `load`, `register_run`, `finish_run`, `abandon`.
- `observation`, `overlap`, `access_confirmation`, `record_confirmation` (one outcome per
  panel).
- `resume_contract`, `resume_run` (one resume per attempt).
- Journal kinds are a closed set. The journal is hash-chained and append-only.

### Adaptive execution

`src/research/lab_v1/adaptive.py`

- `prepare_specs`, `compile`, `execute`.
- Uses `intelligence_v1.adaptation` for admissibility; does not duplicate it.
- `MODEL` is executable. `MEASUREMENT` and `COST` are refused.
- One child id is one declaration.

### Run anchor (WP-02)

`src/research/lab_v1/anchor.py`

- `build_manifest`, `seal`, `verify_anchor`.
- A sorted root manifest, an anchor record, and an owner trust file outside the run tree.
- Content, chain and authenticity are three separate verdicts. Only all three give
  `ANCHORED`; an unsigned run is `UNANCHORED`.
- HMAC-SHA256 with a caller-supplied key. It proves key possession, not human identity.
- Not sealed by the conductor yet.

### Status re-derivation (WP-03)

`src/research/lab_v1/campaign.py`

- `status` recomputes the summary from plan, ledger, stage results, PBO body, confirmation
  and handoff.
- A changed classification, candidate flag, result body, ledger row, confirmation binding
  or PBO membership is refused with a specific code.
- The anchor is not yet part of the verdict.

### Providers (WP-09, WP-10)

`src/research/intelligence_v1/provider_registry_v2.py`,
`provider_budget_v2.py`

- `ProviderSet`, role routing, reasoning settings, structured outputs, served-model
  identity, credential variable names only.
- Verification metadata with source URL, access date and state. Gemini 4 Carbon price is
  `UNVERIFIED_CONFLICT` and a production route is refused.
- Cross-process hash-chained spend ledger with an OS lock, per-role ceilings, retry
  reservation, token and reasoning-token accounting, replay identity.
- Fixture and replay transports only. `LiveTransport` exists and is unexercised.

### Inference V002 (WP-13)

`src/research/lab_v1/inference_v2.py`

- EWC test with ν = max(⌊0.4 T^(2/3)⌋, overlap), a 36-period floor, a persistence gate on
  the one-sided upper bound at 0.80, and an exact-t MDE.
- Corrected HAC bandwidth and a studentised block bootstrap kept diagnostic.
- Monte Carlo size 4.7–6.0% across the declared iid, AR(1) 0.3/0.6, MA(4) and heavy-tail
  cases at T=60/250/1000. AR(1) 0.9 is refused by the gate (size would be 11–25%).
- Not yet consumed by Whetstone or selection.

### Whetstone V002 (WP-14)

`src/research/whetstone_v1/contract.py`, `engine_v2.py`, `runner.py`

- Optional `WHETSTONE_EVALUATION_SPEC_V002`.
- Per-row decision clock, realised-target purge, explicit horizon and holding alignment,
  nested tuning, train-only scaling, seven baselines, stability diagnostics.
- V001 specs and their frozen results are untouched.
- The conductor still builds V001 specs.

### Temper V002 (WP-15)

`src/research/temper_v1/contract.py`, `engine.py`, `runner.py`

- Optional fields: signal lag, return basis, terminal return, adjusted-price distribution,
  per-side or combined cost basis, financing, tie-break.
- A held entity without a price is refused, not silently dropped.
- Derived 1×/2×/3× cost stress and break-even; one Sharpe/DSR series.
- V001 specs keep their defaults; the Battle bridge still accepts them.

### Conductor integration (first wave)

- Optional `programme`, `resume` and `adaptive` blocks enter the plan hash.
- A resume block is re-derived by `campaign._validate`.
- A confirmation outcome is written once.
- A manifest without these blocks behaves exactly as before.

## Frozen contracts

Do not change these without a new version and a migration note:

- `RESEARCH_PROGRAMME_V001`
- `PROGRAMME_JOURNAL_V001`
- `CONFIRMATION_EXPOSURE_V001`
- `PROGRAMME_RESUME_V001`
- `ADAPTIVE_CHILD_V001`
- `RUN_ROOT_MANIFEST_V001`
- `RUN_ANCHOR_V001`
- `RUN_ANCHOR_TRUST_V001`
- The optional `programme`, `resume` and `adaptive` blocks of `LAB_CAMPAIGN_V002`

The ABI is `validate`, `content_sha256`, `refuse`, `safe_relative`, `atomic_write_once`.
Later work packages import these; they do not re-implement them.

## File ownership in force

| Area | Owner | Rule |
| --- | --- | --- |
| `lab_v1/programme.py`, `contracts_v003.py`, `anchor.py` | A (WP-01, WP-00, WP-02) | Released for read; a change needs a cross-component request |
| `lab_v1/adaptive.py` | B / Phase Zero | Coordinates with A, B and E |
| `lab_v1/campaign.py`, `driver.py` | A then G | Status landed in WP-03; later changes need the master agent |
| `lab_v1/inference_v2.py` | D (WP-13) | Selection consumes it in WP-17 |
| `whetstone_v1/` | D (WP-14) | V001 frozen; V002 opt-in |
| `temper_v1/` | E1 (WP-15) | V001 frozen; V002 fields optional |
| `intelligence_v1/provider_*_v2.py` | C (WP-09/10) | The V001 path is not migrated |
| `intelligence_v1/` memory and Scout | B | C resumes Jev after B |

## Known limitations of these waves

1. Only the `MODEL` adaptive dimension compiles. `MEASUREMENT` and `COST` are refused.
2. Resume is demonstrated at three experiments. The 10- and 100-experiment interruption
   cases are not run.
3. The programme block and the anchor are not mandatory, and the conductor does not seal
   an anchor. WP-20 and the WP-02 integration item own that.
4. Provider V002 is not the path Scout or Jev uses. No live call was made. The ledger path
   is optional in a fixture routing; WP-12 must require it for production.
5. Inference V002, Whetstone V002 and Temper V002 are not yet the campaign defaults.
   WP-17 must require them. Whetstone V002 still classifies with the V001 HAC test.
6. The evaluation, error-control, discovery and Level A designs are specified only.
7. The second wave has not been independently audited. The broader WP-24 challenge
   programme has not run.
8. No guarded full suite, remote CI or clean-checkout reproduction ran across the tree.
9. No readiness criterion is upgraded.

## How to resume

1. Read this file, then `MASTER_IMPLEMENTATION_REGISTER.md`.
2. Read `PHASE_ZERO_AMENDMENTS.md` for the frozen decisions.
3. Run the targeted tests for the completed waves:
   `python -s -m unittest tests.test_contracts_v003 tests.test_programme_v1 tests.test_adaptive_v1 tests.test_run_anchor_v1 tests.test_status_rederivation_v1 tests.test_provider_registry_v2 tests.test_provider_budget_v2 tests.test_inference_v2 tests.test_whetstone_v2 tests.test_temper_v2`
4. Take the first open item in dependency order from the register. Do not start WP-17
   before WP-16; do not start WP-18 before WP-17.
5. Give each new agent the finding ids, the relevant audit pages, the frozen contract and
   the file ownership row above.
6. Update this file and the register at the end of every wave.

## Commands and environment

- Windows host. Use `python -s`; a user-site `glcontext` breaks the offline guard.
- Wave table commands:

| Check | Command |
| --- | --- |
| Contracts | `python -s -m unittest tests.test_contracts_v003 -v` |
| Programme | `python -s -m unittest tests.test_programme_v1 -v` |
| Adaptive | `python -s -m unittest tests.test_adaptive_v1 -v` |
| Anchor | `python -s -m unittest tests.test_run_anchor_v1 -v` |
| Status | `python -s -m unittest tests.test_status_rederivation_v1 -v` |
| Providers | `python -s -m unittest tests.test_provider_registry_v2 tests.test_provider_budget_v2 -v` |
| Inference | `python -s -m unittest tests.test_inference_v2 -v` |
| Whetstone | `python -s -m unittest tests.test_whetstone_v2 -v` |
| Temper | `python -s -m unittest tests.test_temper_v2 -v` |

- Conductor regression: `tests.test_lab_v1`, `tests.test_operational_integration_v1`,
  `tests.test_campaign_continuity_v1`, `tests.test_research_lifecycle_v1`,
  `tests.test_battle_lab_bridge`.
- Every test uses a temporary directory and a synthetic fixture. No network.

## Rules that must not be relaxed

- `lab_v1` is the only conductor. `adaptive.execute` calls `campaign.run`.
- A confirmation panel is consumed at first access, whatever the result. One panel has one
  outcome.
- A resume is re-derived from the registry and happens once per attempt.
- A child changes one dimension and is declared once.
- A self-consistent hash chain is not authenticity.
- Every record keeps `authorises: []`.
- A failing test is fixed by correcting the cause, never by weakening the assertion.

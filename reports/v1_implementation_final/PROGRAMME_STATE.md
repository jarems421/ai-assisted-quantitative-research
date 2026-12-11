# Programme state

**Read this file first. It is the resume entry point. It is not a readiness claim.**

Last updated: 2026-12-11.

## Position

| Item | State |
| --- | --- |
| Baseline audit package | `0e404f4`, preserved unchanged |
| Integration branch | `development/v1-implementation`, from the audit baseline |
| Tested source | `ab61f82` (WP-00, WP-01, Phase Zero 4.1–4.3, audit corrections) |
| Gate G0 (contracts) | Passed for the schemas in `contracts_v003.py` |
| Gate G1 | Not attempted; only WP-01 of Wave 1 is present |
| Current wave | Wave 0 complete; Wave 1 partial |
| Completed work packages | WP-00, WP-01 |
| Completed Phase Zero items | 4.1 (MODEL only), 4.2, 4.3 |
| Specified, not implemented | 4.4, 4.5, 4.6, 4.7 |
| Active subagents | None |
| Failed tests | None in the recorded runs |
| Independent audit | One auditor pass; four integrity defects reproduced, all corrected with tests (register section) |
| External blockers | Provider credentials, licensed data, human review, real experiments |

## What exists now

### Shared contracts

`src/research/lab_v1/contracts_v003.py`

- `SCHEMAS` with five registered records: programme, journal, exposure, resume, adaptive
  child.
- `validate`, `canonical_bytes`, `content_sha256`, `refuse`, `identifier`, `hash_text`.
- `safe_relative` and `atomic_write_once`.
- `unregistered_schemas` scans only the modules a caller names. Historical modules are
  not migrated.

### Programme registry

`src/research/lab_v1/programme.py`

- `create`, `load`, `register_run`, `finish_run`, `abandon`.
- `observation`, `overlap`, `access_confirmation`, `record_confirmation`.
- `resume_contract`, `resume_run`.
- Journal kinds are a closed set. The journal is hash-chained and append-only.

### Adaptive execution

`src/research/lab_v1/adaptive.py`

- `prepare_specs`, `compile`, `execute`.
- Uses `intelligence_v1.adaptation` for admissibility; does not duplicate it.
- `MODEL` is executable. `MEASUREMENT` and `COST` are refused with an explicit code.

### Conductor integration

- `lab_v1/campaign.py` validates optional `programme`, `resume` and `adaptive` blocks and
  includes them in the plan hash. A programme-bound manifest refuses a truncated
  experiment list.
- `lab_v1/driver.py` registers the run before writing the plan, consumes the confirmation
  panel before the first confirmation result, records the outcome, and marks the run
  complete.
- A manifest without these blocks behaves exactly as before. The existing lab tests are
  the regression evidence.
- A resume block is not trusted. `campaign._validate` asks the registry to re-derive the
  plan hash, the completed set, the remaining set and both spent counters, and refuses a
  resume of an attempt that already has a resumed child.
- A confirmation outcome is written once. A second `CONFIRMATION_RECORDED` row is refused,
  so a rejection cannot be rewritten as a confirmation.

## Frozen contracts

Do not change these without a new version and a migration note:

- `RESEARCH_PROGRAMME_V001`
- `PROGRAMME_JOURNAL_V001`
- `CONFIRMATION_EXPOSURE_V001`
- `PROGRAMME_RESUME_V001`
- `ADAPTIVE_CHILD_V001`
- The optional `programme`, `resume` and `adaptive` blocks of `LAB_CAMPAIGN_V002`

The ABI is `validate`, `content_sha256`, `refuse`, `safe_relative`, `atomic_write_once`.
Later work packages import these; they do not re-implement them.

## File ownership in force

| Area | Owner | Rule |
| --- | --- | --- |
| `lab_v1/programme.py`, `contracts_v003.py` | A (WP-01, WP-00) | Released for read; a change needs a cross-component request |
| `lab_v1/adaptive.py` | B / Phase Zero | Coordinates with A, B and E |
| `lab_v1/campaign.py`, `driver.py` | A now | H applies path changes after A; G owns `__main__.py` |
| `lab_v1/accounting.py` | D for inference, E2 for selection | D first |
| `intelligence_v1/` | B for memory and Scout | C resumes Jev after B |

## Known limitations of this wave

1. Only the `MODEL` adaptive dimension compiles. `MEASUREMENT` needs a new source or join;
   `COST` needs a real gross/net/turnover decomposition. Both are refused, not faked.
2. Resume is demonstrated at three experiments. The 10- and 100-experiment interruption
   cases are not run.
3. The programme registry has no CLI verb yet. It is called through the conductor and the
   tests. WP-20 owns the verbs, and WP-20 must also make the `programme` block mandatory;
   an unbound manifest still runs unregistered.
4. The run anchor (WP-02) does not exist. A self-consistent journal is tamper-evident, not
   authentic.
5. `status` does not yet re-derive the programme rows. WP-03 owns that.
6. The evaluation, error-control, discovery and Level A designs are specified only.
7. One independent auditor reviewed this wave and its four defects are corrected. The
   broader final challenge programme (WP-24) has not run.

## How to resume

1. Read this file, then `MASTER_IMPLEMENTATION_REGISTER.md`.
2. Read `PHASE_ZERO_AMENDMENTS.md` for the frozen decisions.
3. Run the targeted tests for the last completed wave:
   `python -s -m unittest tests.test_contracts_v003 tests.test_programme_v1 tests.test_adaptive_v1`
4. Take the first `NOT_STARTED` item in dependency order from the register. Do not start
   WP-09 before official model verification; do not start WP-17 before WP-13 and WP-15.
5. Give each new agent the finding ids, the relevant audit pages, the frozen contract and
   the file ownership row above.
6. Update this file and the register at the end of every wave.

## Commands and environment

- Windows host. Use `python -s`; a user-site `glcontext` breaks the offline guard.
- Targeted tests used in this wave:
  - `python -s -m unittest tests.test_contracts_v003 -v`
  - `python -s -m unittest tests.test_programme_v1 -v`
  - `python -s -m unittest tests.test_adaptive_v1 -v`
- Regression modules for the conductor change:
  `tests.test_lab_v1`, `tests.test_operational_integration_v1`,
  `tests.test_campaign_continuity_v1`, `tests.test_research_lifecycle_v1`.
- Every test uses a temporary directory and a synthetic fixture. No network.

## Rules that must not be relaxed

- `lab_v1` is the only conductor. `adaptive.execute` calls `campaign.run`; it does not run
  a stage itself.
- A confirmation panel is consumed at first access, whatever the result.
- A resume re-verifies results before it calls them complete.
- A child changes one dimension. A change of scope needs the owner's plan hash.
- Every record keeps `authorises: []`.
- A failing test is fixed by correcting the cause, never by weakening the assertion.

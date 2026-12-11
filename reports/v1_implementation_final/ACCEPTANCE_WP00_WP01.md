# Acceptance record: WP-00, WP-01 and Phase Zero 4.1–4.3

**Tested source state.** The production and test files listed below, at the working tree
committed as the first commit after `0e404f4` on `development/v1-implementation`. The
commit hash is recorded in the closing section of this file, in the follow-up commit that
contains this record only.

**Baseline.** `0e404f4` (`audit/final-v1-specification`), unchanged audit package.

**Environment.** Windows, CPython 3.13, Git Bash. Every command used `python -s`, because
a user-site `glcontext` breaks the offline guard on this host. Every test used a temporary
directory and a synthetic fixture. No network, provider, credential, real dataset, human
record or capital was touched.

## Commands and results

| Check | Command | Result |
| --- | --- | --- |
| Contract registry | `python -s -m unittest tests.test_contracts_v003 -v` | 12 tests, OK, 0.019 s |
| Programme registry | `python -s -m unittest tests.test_programme_v1 -v` | 11 tests, OK |
| Adaptive execution | `python -s -m unittest tests.test_adaptive_v1 -v` | 4 tests, OK, 8.9 s |
| Final targeted run | `python -s -m unittest tests.test_contracts_v003 tests.test_programme_v1 tests.test_adaptive_v1` | 27 tests, OK, 24.9 s |
| Conductor regression | `python -s -m unittest tests.test_lab_v1 tests.test_operational_integration_v1 tests.test_campaign_continuity_v1 tests.test_research_lifecycle_v1` | 75 tests, OK, 384.7 s |
| Existing plan hash | `C.check` on the demo campaign compared with the plan written before the change | `61cf6130…be84` on both sides; the optional blocks are inert when absent |
| Inventory validation | `src.research.offline_checks.inventory()` | 139 entries; the three new modules are present |

The regression modules are the ones that exercise `campaign.py` and `driver.py` directly.
Their unchanged results are the evidence that a manifest without `programme`, `resume` or
`adaptive` behaves exactly as before. The regression ran again after the independent
auditor's corrections; the result above is that second run.

## What each test demonstrates

### Contracts

- An unknown field, a missing field, a bad enum and an unknown schema are refused with a
  stable code.
- The canonical hash is stable across dict insertion order; NaN is refused.
- `../`, a POSIX absolute path and a drive-letter path are refused; a relative path inside
  the base resolves.
- A create-once write returns `True` once, `False` for identical bytes and refuses
  different bytes. A missing parent leaves no file.
- Every schema constant in the three new modules is registered.

### Programme and confirmation

- The same plan hash cannot register twice.
- A renamed, row-reversed panel with an extra column has containment 1.0 with the
  original and is refused for a second run.
- A disjoint selection panel has containment below 0.9 and is accepted.
- A `REJECTED` confirmation leaves the exposure `ACCESSED`; a third run is refused.
- A second `CONFIRMATION_RECORDED` row is refused, and the stored outcome stays
  `REJECTED`. An adverse outcome cannot be rewritten as `CONFIRMED`.
- An abandoned attempt releases an untouched reservation once; the next run holds it.
- A changed journal row is refused by the hash chain.
- A programme id that differs from the declaration is refused.
- A programme-bound manifest with fewer experiments than `max_experiments` is refused.
- A simulated host failure after seven stage runs leaves a resumable attempt. The resume
  contract names the verified completed ids and the remaining ids. The resumed run
  executes only the remaining ids; no completed id is repeated. The programme shows the
  original attempt as `RESUMED` and the new attempt as `COMPLETE`.
- An abandoned attempt remains in the journal with its reason.
- A hand-written resume block with `completed: []` is refused against the registry's
  verified completed set (`RESUME_COMPLETED_MISMATCH`). A resume block is re-derived,
  not trusted.
- A second resume of the same attempt is refused (`ALREADY_RESUMED`). The remaining
  investigations run once.
- A duplicate adaptive child id is refused (`ADAPTIVE_CHILD_EXISTS`), so a second
  declaration cannot reset the executed flag or the child budget.

### Adaptive execution

- A parent that fails a declared 0.9 skill gate is diagnosed as `MODEL_FAILURE`; a
  `MODEL` child is compiled with one changed model and executed through `campaign.run`.
  The child's ledger has at least one configuration, the programme marks it executed and
  complete, and the parent summary is unchanged.
- A `MODEL` child outside a programme authority that lists only `COST` is labelled
  `OWNER_APPROVAL`, and execution without the exact plan hash is refused.
- A supported parent refuses to propose a child.
- `COST` is refused with `ADAPTIVE_DIMENSION_UNSUPPORTED`.

## Limitations of this acceptance

1. Resume is demonstrated at three experiments. The 10- and 100-experiment interruption
   cases required by Phase Zero 4.3 are **not run**.
2. The programme registry is opt-in. A manifest without a `programme` block still runs
   and is not registered. S09-F02 is closed for a programme-bound campaign only. WP-20
   must make the binding mandatory at the front door.
3. Only the `MODEL` adaptive dimension compiles. `MEASUREMENT` and `COST` are refused.
4. The programme and adaptive paths have no CLI verb. They are exercised through the
   conductor and the tests. WP-20 owns the verbs.
5. The run anchor (WP-02) and status re-derivation (WP-03) do not exist. The journal is
   tamper-evident, not authentic, and `campaign.status` does not yet re-derive programme
   rows.
6. The evaluation, error-control, discovery and Level A designs are specified only.
7. No guarded full suite, remote CI, clean-checkout reproduction or independent challenger
   ran in this wave.
8. No readiness criterion is upgraded.

## Files changed

Production:

- `src/research/lab_v1/contracts_v003.py` (new)
- `src/research/lab_v1/programme.py` (new)
- `src/research/lab_v1/adaptive.py` (new)
- `src/research/lab_v1/campaign.py` (optional blocks, plan hash, truncation refusal)
- `src/research/lab_v1/driver.py` (register, consume, record, finish)

Tests and inventory:

- `tests/test_contracts_v003.py` (new)
- `tests/test_programme_v1.py` (new)
- `tests/test_adaptive_v1.py` (new)
- `tests/offline_inventory.json` (three reviewed entries)

Records:

- `AGENTS.md`
- `reports/v1_implementation_final/README.md`
- `reports/v1_implementation_final/PROGRAMME_STATE.md`
- `reports/v1_implementation_final/PHASE_ZERO_AMENDMENTS.md`
- `reports/v1_implementation_final/MASTER_IMPLEMENTATION_REGISTER.md`
- `reports/v1_implementation_final/ACCEPTANCE_WP00_WP01.md`

## Claim boundary

A passing synthetic test proves that software behaviour is present. It is not evidence
that a research method works on markets. Every output keeps `authorises: []`.

## Source commit

The tested production and test source is commit `ab61f82`
(`ab61f82d77d15cf630417260c8be053878363ee8`), which includes the independent auditor's
corrections. This line was added in the follow-up commit, which changes only this file
and `PROGRAMME_STATE.md`; the production source is unchanged. Verify with:

```bash
git log --oneline 0e404f4..development/v1-implementation
git diff 0e404f4 ab61f82 --stat
```

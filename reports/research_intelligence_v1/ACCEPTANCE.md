# Acceptance: research-intelligence completion V001

**2026-12-12. SYNTHETIC EVIDENCE ONLY. NO REAL DATA, LICENCE, PROVIDER CALL, HUMAN RATING OR CAPITAL AUTHORITY.**

Branch `development/research-intelligence-completion`, based on `0004053`.
Work commit `df89262`; this report is a separate report-only commit.

## Verified on the exact commit

The checks below ran in a detached Git worktree at `df89262`, so they describe
the committed tree, not a working tree with concurrent untracked files.

| Check | Result |
| --- | --- |
| `python -s -m src.research.offline_checks --inventory` | PASS, 167 reviewed modules; no added or removed module |
| `python -s -m src.research.docs_index check` | PASS, 301 documents |
| Changed test modules (intelligence, memory, adaptive, hypothesis, adaptive dimensions, owner journey) | PASS, 113 tests, 0 failures, 0 errors |
| `python -s tools/guarded_shards.py --jobs 6` | PASS, 1,311 tests, 0 failures, 0 errors, 0 skips, 0 forbidden operations, 95 modules, 7 shards |
| `python -s -m src.research.public_checks` | PASS, 545 tests, 2 declared skips |
| `clean_checkout_acceptance.py --mode git --experiments 10` | PASS, `MATCH`; dataset, plan, stage results and summary match; replay `REPRODUCED`; 60 `RUNTIME_METADATA_ONLY` rows and no substantive difference |

The earlier general guarded pass on the working tree was 1,308 tests with no
failure and no forbidden operation. It is not used as the commit receipt because
the tree then held a concurrent untracked workstation module. The clean worktree
run above is the receipt.

## Independent audit

The auditor reviewed the taxonomy, memory closure, hypothesis compiler, adaptive
dimensions, CLI, tests and reports. It found three release blockers. Each was
fixed and rechecked:

| Audit finding | Fix | Check |
| --- | --- | --- |
| The staged inventory and module count depended on an untracked concurrent workstation | Removed the workstation entry, row and count from this commit; verified in a detached worktree | Clean inventory and docs checks pass; 34 modules |
| `HORIZON` accepted `target_built: true` with the parent folds or an earlier sample | A longer horizon now needs a child sample that extends past the parent range and folds that differ from the parent | `test_horizon_refuses_an_earlier_child_sample`; `test_horizon_refuses_a_field_only_relabel` |
| The reports said all eight dimensions execute, while POPULATION has no admissible parent | The README, Lab document and matrix now separate compiler paths from executed paths | Documentation read; POPULATION refusal test passes |

Two further findings were fixed:

- `MEASUREMENT_ERROR` and `SOURCE_UNAVAILABLE` were admitted by the adaptive
  entry check but refused by the taxonomy. The taxonomy now maps both to their
  scientific class.
- The matrix said the MEASUREMENT success path was unexercised. A
  direction-contradicted parent now runs a MEASUREMENT child in the test suite.

The auditor also noted an unused import, an unused parameter and a repeated
three-experiment fixture. The first two are removed; the fixture is built once
per class and copied per test.

## What is not verified

- The `HORIZON` gate checks the sample range and new folds. It does not verify
  the target column, because no target builder exists. A real horizon child
  still needs an owner-supplied target dataset and a separate review.
- `POPULATION` has a compiler and filter validation, but the current Crucible
  produces no admissible parent class, so no population child executes.
- A successful `REPLICATION` needs a genuinely independent sample; only the
  refusal path is tested.
- `MEASUREMENT` executes on a synthetic direction-contradicted parent. Its
  success on a real measured failure is not shown.
- No real dataset, licence, provider, human rating, signature or market result
  exists. The clean-checkout demo is synthetic.
- The concurrent untracked `src/research/workstation/`,
  `tests/test_workstation_v1.py` and `docs/workstation_v001.md` are outside this
  commit and were not reviewed or changed.

## Merge and CI

The branch is not merged into `main`. No push or CI run is recorded in this
report; the commit receipt is the local clean-worktree run above.

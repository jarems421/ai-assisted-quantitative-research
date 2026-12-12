# Acceptance: research-intelligence completion V001

**2026-12-12. SYNTHETIC EVIDENCE ONLY. NO REAL DATA, LICENCE, PROVIDER CALL, HUMAN RATING OR CAPITAL AUTHORITY.**

Branch `development/research-intelligence-completion`, based on `0004053`.
Research-intelligence code commit `4507b1d`. This report is a separate
report-only commit.

The branch also carries the concurrent Forgehall workstation work
(`a45cc83`, `459153b`, `672de19`, `f7824ed`, `6c53d9b`, `3974147`) and the
shared inventory/test fixes `d7639c3`, `9b49a1c` and `44ebe3b`. This pass did
not review the workstation code. It only keeps the shared inventory, the
entry-point surface and CI consistent with it.

## Verified on `4507b1d`

The local checks below ran in a detached clean worktree at the exact commit.

| Check | Result |
| --- | --- |
| `python -s -m src.research.offline_checks --inventory` | PASS, 168 reviewed test modules (recounted from the inventory at `4507b1d`) |
| `python -s -m src.research.docs_index check` | PASS, 302 documents |
| Focused suite (intelligence, memory, adaptive, hypothesis, adaptive dimensions, owner journey, shard driver) | PASS, 142 tests, 0 failures, 0 errors |
| Guarded subset for the changed adaptive, owner and hypothesis modules | PASS, 40 tests, 0 forbidden operations |
| `clean_checkout_acceptance.py --mode git --experiments 10` | PASS, `MATCH`; dataset, plan, stage results and summary match; replay `REPRODUCED`; 60 `RUNTIME_METADATA_ONLY` rows |
| CI offline, Ubuntu (run `48931591003`) | **PASS**: full guard 1,319/1,319, 0 failures, 0 errors, 0 skips, 0 forbidden operations; public step 545 tests OK with 1 declared skip |
| CI offline, Windows (run `48931591003`) | **PASS**: full guard 1,319/1,319, 0 failures, 0 errors, 0 forbidden operations; public step 545 tests OK |
| CI public workflow (run `48931591044`) | **PASS**: full public suite and Scout regressions, network and private reads blocked |

The earlier research-intelligence commit `df89262` had its own clean-worktree
receipt: 167 inventory entries, 301 documents, 113 focused tests, 1,311 guarded
tests, 545 public tests, and the same 10-experiment reproduction. The final
commit above supersedes that receipt for the combined tree.

## Adaptive capability: what is actually exercised

| Dimension | Status | What the evidence proves | Remaining dependency |
| --- | --- | --- | --- |
| `MODEL` | COMPLETE on synthetic data | A declared model change compiles and executes through the one conductor | None for the synthetic path |
| `COST` | COMPLETE on synthetic data | A higher cost assumption compiles and executes | None for the synthetic path |
| `PORTFOLIO` | COMPLETE on synthetic data | A declared portfolio field compiles and executes | None for the synthetic path |
| `POWER` | COMPLETE on synthetic data | A larger verified child sample and declared power analysis compile and execute | A real larger sample is owner-supplied |
| `MEASUREMENT` | SYNTHETIC DEMONSTRATION | A new join/predictor on a direction-contradicted parent compiles and executes | The engine does not emit a verified `MEASUREMENT_ERROR` parent result; a missing source is an operational error |
| `HORIZON` | COMPLETE for rebuilt targets | A target rebuilt by `lab_v1.dataset.build_forward_target` compiles and executes; every stored target value and realised date is recomputed; the child sample must contain and extend the parent range; a test window must begin after the parent range; a fake receipt on a horizon-one panel is refused | A real target contract still needs the owner's return, adjustment and calendar rules |
| `REPLICATION` | SYNTHETIC DEMONSTRATION | A disjoint date slice with new folds compiles and executes; observation overlap with the parent is zero | It is the same synthetic panel, not a new population or data source; a real independent sample is owner-supplied |
| `POPULATION` | COMPILER SUPPORT ONLY | Filters are validated in the Crucible contract form; a child without a verified dataset or materiality basis is refused | The current engine emits no admissible `ECONOMICALLY_IMMATERIAL` or `SOURCE_UNAVAILABLE` parent result. A real materiality/source contract is needed before execution |

## What this pass fixed

- `HORIZON` no longer accepts a boolean or a bare receipt. The receipt must name
  the forward-target builder and bind the child dataset hash. The builder
  recomputes the target column and realised dates; a fake receipt is refused.
- Every horizon change, shorter or longer, now verifies its rebuilt target.
  A shorter change cannot keep stale longer-horizon labels.
- The child sample must contain the parent range. Every parent observation must
  survive unchanged on all non-target fields, so a horizon change cannot also
  replace prices or features. For a longer target the sample must extend past
  the parent, and at least one new fold's test window must begin after the
  parent range. Inference overlap, lag and block length follow the new horizon.
- `lab_v1.dataset.build_forward_target` constructs a deterministic
  next-decision forward return at a declared horizon. It uses the adjusted
  price column when present and writes an empty target when future observations
  are insufficient. The earlier fallback to the raw price was unreachable and
  is fixed.
- `REPLICATION` requires new folds that differ from the parent and lie inside
  the child range, then executes on a disjoint sample.
- `AD.compile` is transactional. A refusal after specs are written removes the
  create-once specs and manifest, and the same child id can be retried. A
  second compile of an existing valid child is still refused and leaves it
  intact.
- The owner entry-point test compares the full scanned module set with the
  `LIVE_SURFACE.md` table, so a deleted module or a stale row fails.
- A failed guarded shard prints a bounded log tail, including a missing result,
  a non-zero exit, a skip or a count mismatch.
- The README, Lab document, pilot protocol, capability matrix, challenger record
  and this report separate executed synthetic paths from compiler-only support
  and external data dependencies.

## Independent adversarial audit

The first independent audit read the diff, ran the adaptive suite and exercised
the compile path. It confirmed the executed HORIZON and REPLICATION children,
the transactional retry, the existing-child refusal and the owner set comparison.

Its main finding was correct: the first version of the HORIZON receipt was only
a declaration, and a horizon-one panel with a horizon-two receipt compiled
`READY`. This pass fixes that with `validate_forward_target`, which recomputes
every target value and realised date. A new test builds a fake builder receipt on
a horizon-one panel and proves it is refused. The audit also found stale user
documents; they are updated to the verified contract. POPULATION and a true
measurement-error parent remain engine/data limits, not silently closed items.

Scores from that audit before the fix: SPEC 6/10, DESIGN 5/10, CORRECTNESS 5/10,
QUALITY 5/10. The fix removes its measured fake-receipt failure.

A second audit then read the final code and found four more gaps: a shorter
horizon skipped target verification, a horizon child could replace parent
prices and rebuild a valid target from them, the adjusted-price fallback was
unreachable, and a replication without new folds compiled. All four are fixed
in `4507b1d` and covered by the tests above. No third audit was run.

## What is not verified

- `HORIZON` is verified only for the synthetic forward-return builder. Real
  corporate actions, calendars, missing prices and a vendor target definition
  need an owner-supplied target contract.
- `REPLICATION` is observation-disjoint within one synthetic panel. It is not a
  different population, source or time regime.
- `POPULATION` does not execute because no admissible parent class is produced.
- A verified `MEASUREMENT_ERROR` parent is not produced; the success path is
  shown on a direction-contradicted parent.
- No real dataset, licence, provider, human rating, signature or market result
  exists. The clean-checkout demo is synthetic.
- The Forgehall workstation is concurrent work on the same branch. It is outside
  this pass's review.

## Merge and CI

Both workflows passed on the original report commit `c88e009`. See
[offline verification](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/48933480064)
and [public checks](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/48933480063).

The subsequent integration on PR #51 includes the
[Forge Hall rehearsal](../../docs/workstation_v001.md). Additional regression cases
cover a rebuilt date in the wrong field, a switch from adjusted to raw prices
and a replication training window starting before the child sample. The counts
above refer to the earlier code commit. See the checks on
[PR #51](https://github.com/jarems421/ai-assisted-quantitative-research/pull/51)
for the integrated version.

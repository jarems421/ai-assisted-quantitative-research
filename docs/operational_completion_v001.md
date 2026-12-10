# Operational completion V001: review tiers, reproducibility and operations

**2026-12-10. IMPLEMENTED OFFLINE. SYNTHETIC FIXTURES. NO REAL DATA, PROVIDER CALL, ORDER OR SCIENTIFIC AUTHORITY.**
Branch `completion/evidence-operations`. Code: `src/research/study_readiness_v1/tiers.py`,
`src/research/lab_v1/repro.py`, `src/research/lab_v1/ops.py`, `src/research/lab_v1/__main__.py`.

This note records four things: the three review tiers, the reproducibility demonstration, the
operational commands, and the limits that remain. It adds no conductor. `lab_v1` is still the
only campaign entry point.

---

## 1. Three review tiers

A tier is a declared profile of required evidence, adjudication and execution. It is not a
result. `python -m src.research.lab_v1 tiers` prints the matrix.

| Tier | Checks | Mechanical | Human | Execution | Measurement review |
| --- | --- | --- | --- | --- | --- |
| `EXPLORATORY_PANEL` | 3 | 2 | 1 | Lab campaign | `PANEL_MEASUREMENT_SCREEN` |
| `DOCUMENTARY` | 5 | 3 | 2 | Lab campaign | `MEASUREMENT_GATE_M_FULL` |
| `CONFIRMATORY` | 8 | 3 | 5 | Level A study packet | `MEASUREMENT_GATE_M_FULL` |

**`EXPLORATORY_PANEL`** is a registered panel field. There is no distinctive predictor, so
there is no M review. The source meaning is still a human judgment. The association is
labelled and cannot authorise anything.

**`DOCUMENTARY`** is a claim that rests on one original document or a reformulated measure. It
keeps the six Measurement Gate M requirements, the origin mapping from the Scout card and the
selection history. A named human must record the M review.

**`CONFIRMATORY`** is a claim the owner may act on. It keeps all eight checks and needs a signed
study packet under trust that the owner controls outside the checkout.

The tier is derived, not chosen. `tiers.tier_for(claim_type, mode)` maps
`REGISTERED_PANEL` to `EXPLORATORY_PANEL`, `DOCUMENTARY` and `REFORMULATED` to `DOCUMENTARY`,
and any confirmatory mode to `CONFIRMATORY`. A caller cannot pick a weaker tier for a
confirmatory study.

**A tier label is not a review.** `tiers.assess(tier, records)` returns `TIER_LABEL_ONLY` when
no check has a record. A mechanical check may be decided by software. Every other check needs a
record whose `reviewer_kind` is `HUMAN` and a named reviewer. Missing checks count as open, not
passed. A complete set of human records returns `HUMAN_REVIEW_COMPLETE`, and still
`ready: false`, `verified_by_software: false` and `authorises: []`.

The investigation handoff cannot run the study-packet mechanical checks. It calls
`tiers.assess(..., mechanical="DEFERRED")`: those checks are listed in `deferred_checks` and
never count as passed. Everything else is required. The handoff records the tier, the supplied
`records`, the assessment and the execution route; `review_is_human` is `None`, because this
code cannot observe a human. `investigation-verify` recomputes the assessment and the M profile
from the claim and the records and refuses a changed copy.

A tier gates readiness. A documentary or confirmatory claim with no records is blocked with
`REVIEW_TIER_INCOMPLETE:TIER_LABEL_ONLY`. A documentary or reformulated claim also needs all six
M requirements; until then it is blocked with `MEASUREMENT_REVIEW_INCOMPLETE`. A claim whose
execution is `LEVEL_A_STUDY_PACKET` is blocked for the Lab with
`REVIEW_ROUTE_NOT_LAB_CAMPAIGN`, and `campaign._validate` refuses such a handoff with
`HANDOFF_REVIEW_ROUTE_NOT_LAB` even if it is marked ready.

The Lab campaign's per-experiment `review_tier` (`STANDARD`/`HIGH`) is a different field. It
sets attention weight inside a campaign. It is not a review tier and grants nothing.

## 2. Reproductibility: what actually reproduces

### 2.1 The finding

A stage result holds `created_at_utc`. The trial ledger records `result_sha256`, so the ledger
chain, the summary and the armoury all inherit a hash of a clock-bearing file. A resolved stage
plan also binds the **absolute** dataset path, because the stage runner must read a real file.

Therefore the raw bytes of a campaign tree can never be identical between two runs, and a raw
comparison would always fail. The honest question is whether every **substantive** field
matches and every difference is a declared runtime field.

### 2.2 The three levels

| Class | Meaning |
| --- | --- |
| `IDENTICAL` | Raw bytes equal. |
| `RUNTIME_METADATA_ONLY` | Equal after declared volatile fields are removed: the write clock and the tree location. |
| `BINDINGS_ONLY` | Equal after volatile fields and every 64-hex digest are also removed. The stage content matches; the binding hash does not, because it hashed a clock-bearing result. |
| `DIFFERS` | A substantive field or file changed. The path is listed. |

Each file records `substantive_fields`: the values that survive the `BINDINGS_ONLY`
projection. A replaced digest is not one of them. A file that keeps no other value, such as a
record that holds only a hash, is classified `DIFFERS` rather than `BINDINGS_ONLY`, because this
comparison did not compare it.

The comparison is `python -m src.research.lab_v1 reproduce --left A --right B`. It returns
`SUBSTANTIVE_MATCH` or `SUBSTANTIVE_DIFFERENCE`, the per-class counts and the differing paths.

The volatile list is explicit and short: write clocks (`created_at_utc`, `derived_at_utc`,
`frozen_at_utc`, `recorded_at_utc`, `at`, ...), host fields and durations. Point-in-time clocks
(`available_at`, `ingested_at`, `signal_available_at`, `target_realised_at`,
`observed_at_utc`) are **never** listed. They are substantive.

### 2.3 The demonstration

`python -m src.research.lab_v1 reproduce-demo --out D --experiments 3` builds the full synthetic
campaign twice, in `D/first` and `D/second`, compares the two trees, then re-verifies the first
tree from its retained inputs.

Measured on this host (Windows, Python 3.13.15), 2026-12-10:

| Quantity | Result |
| --- | --- |
| Files compared | 107 |
| `IDENTICAL` | 21 |
| `RUNTIME_METADATA_ONLY` | 23 |
| `BINDINGS_ONLY` | 63 |
| `DIFFERS` | **0** |
| `SUBSTANTIVE_MATCH` | yes |
| Owner-approved `plan_sha256` equal | yes |
| Independent replay (`reproduce`) | `REPRODUCED`, 0 failures |
| Wall time for both campaigns | about 28 s |

`IDENTICAL` includes the panel, the quality report, the copied inputs and every resolved stage
spec. The approved plan hash is path-free and equal, because the plan binds the **declared**
specs, not the resolved per-run specs.

**Independent clean checkout.** Commit `80f13ee` was exported with `git archive` into two
separate directories with no git metadata. Each export built the campaign twice and compared its
own trees; both reported `SUBSTANTIVE_MATCH` and `REPRODUCED`. The two exports were then
compared with each other: 0 substantive differences and an equal approved plan hash.

### 2.4 What this proves, and what it does not

It proves that two independent executions of the declared synthetic chain produce the same
scientific content under a stated field policy, and that the whole tree re-verifies from its
retained inputs. It does not prove that the numbers are correct, that the strategy is good, or
that a real vendor extract would reproduce. A `BINDINGS_ONLY` match is weaker than a byte
match, and the limitation is printed with every comparison.

`repro-record` and `repro-verify` bind a tree to a create-once record so a later clean checkout
can compare against it without keeping the original tree.

## 3. Operations

One command surface, still `lab_v1`. No new conductor.

| Command | Purpose |
| --- | --- |
| `index --root R [--kind LAB|PIPELINE|SEARCH]` | One row per run: kind, state, bytes, files, locks, plan hash, confirmation. |
| `locks --root R` | Every lock in a tree, with age and `RECONCILE_BY_HAND`. It never deletes one. |
| `recover --out D` | Classify one run and return an action plan. It changes nothing. |
| `resources --root R` | Bytes by container and suffix, run count, recorded durations. |
| `diagnose --text "CODE: detail"` | One next action for a known refusal code. |
| `dataset-custody --spec S --out F` | The missing CLI entry point for a dataset custody record. |

`index` never raises on a broken run. An unreadable summary is reported as `UNREADABLE` with a
bounded reason, so one bad run cannot hide the others. If a Lab run has a `plan.json` and a
summary, `index` re-verifies it through `campaign.status`; a run whose summary does not match its
plan is reported as `ARTIFACT_CHANGED` with `verified: false`, never as `COMPLETE`.

### 3.1 Recovery rules

| Run state | Status | Safe actions | Refused |
| --- | --- | --- | --- |
| `COMPLETE` | `COMPLETE` | `status`, `report` | — |
| `COMPLETE` with a missing bound artifact | `RECOVERY_REFUSED` | — | `ARTIFACT_MISSING:<experiment>:<stage>` |
| `INTERRUPTED` (plan, no summary) | `RECOVERY_REFUSED` | `RUN_INTO_NEW_OUTPUT_DIR_WITH_THE_SAME_PLAN` | `RESUME_IN_PLACE_FORBIDDEN` |
| Any lock present | `RECOVERY_REFUSED` | — | `LOCK_REQUIRES_HAND_RECONCILIATION` |
| `ARTIFACT_CHANGED` | `RECOVERY_REFUSED` | — | `ARTIFACT_CHANGED` |
| `EMPTY` | `RECOVERY_REFUSED` | — | `NOTHING_TO_RECOVER` |

A run is create-once. A second write of different bytes to the same path is refused; identical
bytes are a no-op. A resumed in-place write would break that guarantee, so the only safe action
is a new output directory with the same approved plan hash. A lock is never removed, because the
write it guards may already be committed.

### 3.2 The crash rehearsal

`tests/test_operations_v1.py` writes a plan, a trial ledger and a `writer.lock`, then runs
`recover` twice. It asserts that both calls return the same result, that the file hashes are
unchanged, that the lock is still present, and that `write_once` still refuses different bytes.
This is a controlled rehearsal in one process. It does not kill a real process; the offline
guard forbids starting one.

## 4. Verification performance

The guarded shard review is `docs/verification_performance_v002.md`. It found two real gaps in
the V001 driver (no exact count equality, no exclusion accounting) and two latent gaps (an
unguarded log write, no recorded runtime). All four are fixed in `tools/guarded_shards.py`.
`--plan-only` prints an exact, diffable plan. The sequential guarded command remains the
reference and release acceptance.

No full parallel acceptance run was made on this branch. Central integration owns acceptance.
The static recount on this branch is 61 reviewed modules, 830 declared methods, 11 exclusions
and 819 planned tests.

## 5. Data access

`docs/data_access_v002.md` is the exact owner action plan: the field list the builder needs, the
questions to send to the Library, the WRDS representative and LSEG, the licence conditions to
confirm, one personal fallback route and what each answer unlocks. Nothing was purchased,
requested or assumed.

## 6. What is still not done

- No real panel, licence or institutional account. R-03 and E-06 stay blocked.
- No cross-host comparison. Both demo runs used one host.
- No per-test-id manifest in the shard driver. The static module, method and exclusion counts are
  proved; a per-id list would duplicate the inventory.
- `recover` does not resume. That is a design decision, not a missing feature.

## 7. Checks

```sh
python -m unittest tests.test_reproducibility_v1 tests.test_operations_v1 \
  tests.test_review_tiers_v1 tests.test_pit_eligibility_v1 tests.test_guarded_shards_v1
python -m src.research.lab_v1 reproduce-demo --out <temp>/repro --experiments 3
python -s tools/guarded_shards.py --plan-only --jobs 4
python -m src.research.docs_index build
```

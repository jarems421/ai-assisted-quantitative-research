# Completion: evidence integrity, reproducibility and operations V001

**2026-12-10. Offline implementation on branch `completion/evidence-operations` from
`development/operational-v1` at `b993142`. Synthetic fixtures only. No real data, vendor call,
provider call, order or scientific authority.**

This report records what this branch changed, how it was checked, and what remains. It is the
measurement log for `docs/evidence_integrity_v001.md` and
`docs/operational_completion_v001.md`.

## 1. Scope

| Review item | Resolution |
| --- | --- |
| R-01 point-in-time integrity | Internally complete. Dataset eligibility by purpose, refusal codes for every resolvable bias, and enforcement in the handoff and the campaign. |
| R-16 review tiering | Three named tiers with mechanical and human checks, per-tier execution eligibility, and refusal of a label-only review. |
| R-13 independent reproducibility | Two-tree comparison, a measured demonstration with 0 substantive differences and an equal approved plan hash, and a create-once tree record. |
| R-12 / R-15 operational | One command surface, cross-component run index, lock reporting, refusal of unsafe recovery, resource reporting, and a missing dataset-custody CLI entry point. |
| Verification performance | Independent review and hardening of `tools/guarded_shards.py`; `docs/verification_performance_v002.md`. |
| Data access | Exact owner action plan; `docs/data_access_v002.md`. |

No new conductor was added. `src/research/lab_v1/` remains the only campaign entry point.

## 2. Files

New:

```text
src/research/lab_v1/eligibility.py          purpose-based dataset eligibility
src/research/lab_v1/repro.py                three-level tree comparison and records
src/research/lab_v1/ops.py                  index, locks, recover, resources, diagnose
src/research/study_readiness_v1/tiers.py    three named review tiers
tests/pit_fixtures_v002.py                  shared synthetic panel fixture
tests/test_pit_eligibility_v1.py            14 tests
tests/test_review_tiers_v1.py               13 tests
tests/test_reproducibility_v1.py            17 tests
tests/test_operations_v1.py                 16 tests
tests/test_guarded_shards_v1.py             25 tests
docs/evidence_integrity_v001.md
docs/operational_completion_v001.md
docs/verification_performance_v002.md
docs/data_access_v002.md
reports/completion_evidence_operations_v001.md
```

Changed:

```text
src/research/lab_v1/investigation.py        tier block and eligibility in the handoff
src/research/lab_v1/campaign.py             eligibility refusal, plan binding, index delegate,
                                            MAX_SIGNAL_AGE KeyError fix
src/research/lab_v1/__main__.py             nine new commands
tools/guarded_shards.py                     exact counts, exclusion accounting, plan-only,
                                            runtime fields, exception isolation
tests/test_investigation_handoff_v1.py      four tier tests
tests/offline_inventory.json                six reviewed entries added or refreshed
reports/evidence_infrastructure_v001/READINESS.md   R-01, R-12, R-13, R-15, R-16 and the summary
```

## 3. A latent defect found and fixed

`campaign._validate` read `rules.get("max_signal_age_days", 5)` and then indexed
`rules["max_signal_age_days"]` in the same expression. A campaign that omitted the optional key
raised `KeyError` instead of using the default. The value is now read once.

## 4. Measurements

All runs on Windows, Python 3.13.15, AMD64, 12 CPUs, 2026-12-10.

| Check | Command | Result |
| --- | --- | --- |
| New and adjacent focused suite | `python -m unittest tests.test_pit_eligibility_v1 tests.test_review_tiers_v1 tests.test_operations_v1 tests.test_reproducibility_v1 tests.test_investigation_handoff_v1 tests.test_study_readiness_tiers tests.test_guarded_shards_v1 tests.test_pit_dataset_v1 tests.test_dataset_custody_v1 tests.test_evidence_plan_v1` | 174 tests, OK, 10.9 s |
| Lab regression | `python -m unittest tests.test_lab_v1` | 35 tests, OK, 87.9 s |
| Reproducibility demonstration | `python -m src.research.lab_v1 reproduce-demo --out <tmp> --experiments 3` | `SUBSTANTIVE_MATCH`; 107 files: 21 identical, 23 runtime-metadata-only, 63 bindings-only, 0 differing; same `plan_sha256`; replay `REPRODUCED`; about 28 s |
| Shard plan | `python -s tools/guarded_shards.py --plan-only --jobs 4` | exit 0; 61 modules, 830 declared, 11 excluded, 819 planned, 0 stale exclusions; deterministic across two runs |
| Inventory | `python -m src.research.offline_checks --inventory` | exit 0; 131 reviewed entries |
| 100-run index rehearsal | `tests.test_operations_v1` | 100 runs indexed in one pass, one state model |

## 4a. Independent clean checkout

Commit `80f13ee` was exported with `git archive` into two separate directories. Neither export
carries git metadata. Each export built the full synthetic campaign twice and compared its own
two trees. The two exports were then compared with each other.

| Check | Export A | Export B |
| --- | --- | --- |
| Internal two-tree status | `SUBSTANTIVE_MATCH` | `SUBSTANTIVE_MATCH` |
| Same `plan_sha256` | yes | yes |
| Independent replay | `REPRODUCED` | `REPRODUCED` |
| Cross-export comparison | `SUBSTANTIVE_MATCH` | |
| Cross-export counts | 21 identical, 23 runtime-metadata-only, 63 bindings-only, 0 differing | |
| Cross-export approved plan hash | equal | |

This is the criterion R-13 demonstration on an isolated copy of the committed tree, not on the
development working directory.

## 5. The reproducibility result

Two full synthetic campaigns were built in two directories from the same declared inputs.

- The approved `plan_sha256` is equal. The plan binds declared specs, not resolved paths.
- The panel, the quality report, the copied inputs and every resolved stage spec are
  **byte-identical**.
- 23 files differ only by a write clock and the tree location.
- 63 files differ only by a raw digest bound to a clock-bearing result.
- 0 files differ substantively.

The full tree re-verifies from its retained inputs and the campaign `status` re-checks every
bound artifact.

This is the honest form of "reproducible". A stage result holds `created_at_utc` by design; its
raw hash, and every hash bound to it, cannot be stable. The review asked to distinguish runtime
metadata from substantive results, and that distinction is now declared, measured and printed
with every comparison.

## 6. Eligibility, summarised

A verified dataset is no longer treated as a pilot-ready dataset. `pit-eligibility` returns one
record for one purpose. `DEMO`, `RETROSPECTIVE_PILOT` and `LIVE_PILOT` accept different fixtures,
sources and evidence. A `LIVE_PILOT` refuses a synthetic or retrospective fixture, unknown
survivorship, declared-absent delistings, a placeholder licence, a licensed panel without
custody, custody that excludes delisted names, custody that is not point-in-time, a declared
known defect, a failed or missing quality report, an unbound legacy V001 manifest, and a feature
claim without a published vintage.

The handoff carries the record and turns a refusal into a blocker. The campaign refuses an
ineligible dataset before it builds a plan. Tests cover each refusal on synthetic fixtures.

## 7. What was not verified

- **No real dataset.** R-03 and E-06 stay blocked. No vendor, licence, WRDS, CRSP, Compustat,
  LSEG or Datastream access was requested.
- **No full guarded acceptance run.** Central integration owns acceptance. The shard totals are a
  static recount, not a timed run.
- **One host.** Two demo trees on one host is not two hosts.
- **`recover` is not a resume.** It returns a plan and refuses. No process was killed; the
  rehearsal is in one process because the offline guard forbids starting another.
- **No per-test-id shard manifest.** Module, method and exclusion counts are exact; a per-id list
  would duplicate the inventory.

## 8. Next actions

1. Owner: send the requests in `docs/data_access_v002.md` and keep the written answers.
2. Owner: after a licensed extract exists, run `dataset-custody`, `pit-build`, `pit-verify` and
   `pit-eligibility --purpose LIVE_PILOT`. Do not mark R-03 or E-06 as passed without a record.
3. Central integration: run the guarded sequential suite and one guarded shard run on each
   platform.
4. Scientific workstream: R-05 (grouped PBO) and R-08 (purge by target horizon) remain open.

## 9. Independent review response

An independent auditor read the branch and scored it SPEC 6, DESIGN 6, CORRECTNESS 4, QUALITY 5.
Every named gap was fixed on the branch. The fixes are code changes with tests, not text edits.

| Gap | Fix |
| --- | --- |
| `tests/offline_inventory.json` did not match the new test modules, so `offline_checks --inventory` failed | The five entries are regenerated from the module AST by the same rule the validator uses. `--inventory` exits 0. |
| The eligibility grade came from the requested purpose, so a weaker request could relabel a live panel | `evidence_grade` is derived from the fixture class. `own_grade` reports the strongest purpose the panel supports and its result. A `RETROSPECTIVE_PILOT` request on a public panel reports `LIVE` and an own grade of `LIVE_PILOT`. |
| Review tiers gated nothing | A tier now gates readiness. `REVIEW_TIER_INCOMPLETE:*`, `MEASUREMENT_REVIEW_INCOMPLETE` and `REVIEW_ROUTE_NOT_LAB_CAMPAIGN` are blockers, and `campaign._validate` refuses a handoff whose execution route is not `LAB_CAMPAIGN`. |
| A slice could never be pilot-eligible | A slice inherits the verified parent gates, not only the parent quality status. |
| The run index and `recover` could not see a changed artifact | `ops.describe` re-verifies any Lab run that has a plan and a summary through `campaign.status`, reports `ARTIFACT_CHANGED` with `verified: false`, and `recover` refuses that state. |
| `docs/data_access_v002.md` said that no dataset-custody CLI exists | The section and the correction table now give `python -m src.research.lab_v1 dataset-custody --spec S --out F`, which calls the same function. |
| The handoff asserted `review_is_human: True` | It is `None`. The handoff carries the supplied `records`, the tier assessment and `deferred_checks`; `investigation-verify` recomputes the assessment and the M profile and refuses a changed copy. |
| `BINDINGS_ONLY` could hide a change in a digest-only file | Each file records `substantive_fields`. A file that keeps no substantive value is `DIFFERS`. |
| `--requires-features` was unused | A registered-panel claim now requires a published vintage, so a price-only panel cannot support an as-of fundamental predictor. |
| No `AGENTS.md` section | Added at the top of `AGENTS.md`. |

One naming gap is recorded and not changed: `tests/test_lab_v1.py` has a `temper_variants`
helper whose name reads like a result set. It is a stage-name list used by a demo, and renaming
it would churn a reviewed module for no scientific gain.

Re-measured after the fixes: 161 focused tests pass in 18.2 s; `test_lab_v1` 35 tests pass in
64.8 s; `offline_checks --inventory` exits 0; `docs_index build` writes 295 documents;
`pit-demo` returns `DEMO_COMPLETE`; `reproduce-demo --experiments 3` compares 107 files with
21 `IDENTICAL`, 23 `RUNTIME_METADATA_ONLY`, 63 `BINDINGS_ONLY`, 0 `DIFFERS`, the same
`plan_sha256` and a `REPRODUCED` replay.

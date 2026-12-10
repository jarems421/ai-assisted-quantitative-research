# Evidence infrastructure V001: verification

**2026-12-10. Branch `development/evidence-infrastructure` at `accc25d` plus this change. Synthetic fixtures only. No live data, vendor call, provider call, order or study.**

## 1. Commands and results

```sh
python -m unittest tests.test_pit_dataset_v1 tests.test_dataset_custody_v1 \
  tests.test_evidence_plan_v1 tests.test_study_readiness_tiers \
  tests.test_investigation_handoff_v1
```

Result: **59 tests, OK** (about 28 s). The modules cover the builder, quality gates, custody, planning, tiers and handoff.

```sh
python -m unittest tests.test_lab_v1
```

Result: **28 tests, OK** (about 30 s). The existing Lab chain is unchanged by the V002 dispatch.

```sh
PYTHONPATH=tests python -m unittest tests.test_study_readiness tests.test_study_readiness_signature
```

Result: **60 tests, OK** (about 117 s). The default eight-check profile is unchanged.

```sh
python -m src.research.lab_v1 pit-demo --out <temp>/demo
```

Result: `DEMO_COMPLETE`, **12 of 12** seeded defects handled as declared, one verified panel, one licensed dataset with custody, one handoff `READY_FOR_LAB` at the exploratory tier, one campaign `COMPLETE` with a candidate and a counted `REJECTED` confirmation. The `measured` block recorded about 6 s wall time, 720 rows, 8 entities, 16 vintages, one dataset version reused by three stage specs and one confirmation run. One run on one machine; not a benchmark.

```sh
python -m src.research.offline_checks --inventory
```

Result: exit 0. Five new modules are reviewed in `tests/offline_inventory.json`; two stale entries (`test_lab_v1`, `test_whetstone_v1`) were refreshed to the methods actually present.

## 2. What the checks establish

- Two builds of the same inputs produce byte-identical panels and quality reports, in different directories.
- `pit-verify` re-derives the panel and the quality report from retained inputs; a changed input, panel or spec is refused.
- A slice re-derives from its verified parent and refuses a tampered panel. A slice is not a new panel: its quality status is `NOT_COMPUTED`.
- Every defect in the required matrix is refused or reported: future availability, duplicate key, conflicting duplicate, link-window violation, identifier reuse, price after delisting, ambiguous vintage, vintage published before its period end, missing price, a licensed dataset without custody, an undated corporate action, a missing delisting return and insufficient coverage.
- A restatement is not used before its publication date; the early row keeps the original value and the later row uses the revision.
- A split is removed from the return by the standard adjusted-close convention, and the adjusted series is continuous.
- A delisting return is carried on the final row; an unexplained disappearance is a quality `FAIL`, not a filled value.
- The target column is blank where its horizon has not closed, and a realised target always names a realisation date on or after its row.
- The handoff binds every stage spec to the dataset hash, blocks a `FAIL` dataset and a missing evidence requirement, declares the review tier before results, and detects a spec changed after the fact.
- The handoff seal covers the whole record: an edited `readiness`, blocker list or claim statement is refused by `investigation-verify`, which re-derives readiness from the verified dataset instead of reading it back. A stage spec that declares no dataset is refused at build time.
- A still-listed entity and an unexplained disappearance keep `delisting_return` blank. Only a declared record supplies a value, so the panel CSV cannot carry a fabricated `0` return for a firm that vanished.
- The dataset manifest binds the custody record hash; changing the record after a build is refused.
- The tier rule accepts three signed checks for an exploratory packet, refuses three for a confirmatory packet, and keeps the eight-check default.

## 3. What the checks do not establish

- **No real data.** Every panel is synthetic. No vendor extract, delisting return or restatement from a real source has been processed.
- **No live retrieval or search.** The planner makes no request. Source Retrieval was not run.
- **No full-suite run.** The complete public suite and the full offline guard (`python -m src.research.offline_checks` without `--inventory`, which runs every additional module under the IO guard) were not run locally for this change. The five new modules were run directly and use temporary directories only.
- **No CI run.** Local results are the only evidence.
- **No real review.** The tier rule was tested with a fake packet and a patched signature check. No human review, trust record or key exists.
- **No economic meaning.** The synthetic confirmation was `REJECTED`; that says nothing about any mechanism.

## 4. Reproduction

```sh
python -m src.research.lab_v1 pit-demo --out <temp>/evidence-demo
python -m src.research.lab_v1 investigation-verify --handoff <temp>/evidence-demo/pipeline/handoff/handoff.json
python -m src.research.lab_v1 pit-verify --manifest <temp>/evidence-demo/pipeline/panel/dataset/manifest.json
python -m src.research.docs_index build
```

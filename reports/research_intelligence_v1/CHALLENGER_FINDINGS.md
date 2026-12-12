# Challenger findings and disposition

**Status: the findings below were raised by the read-only taxonomy, adaptive and
workflow audits, or by adversarial tests. Each row states what changed. No finding
is closed because a file exists; it is closed only where a named test exercises the
new behaviour.**

| # | Finding | Disposition | Evidence |
| --- | --- | --- | --- |
| C-01 | `adaptive.py`, `lab_v1/memory.py` and `knowledge._derive_memory` closed a mechanism from a bare `CONTRADICTED` label | **FIXED.** One taxonomy maps a contradiction to `DIRECTION_CONTRADICTED`; closure needs `falsifier_observed` | `tests/test_intelligence_v1.py`, `tests/test_memory_record_v2.py`, `tests/test_adaptive_dimensions_v1.py` |
| C-02 | A contradicted sign was reported as `MECHANISM_FALSIFIED` in Jev and memory | **FIXED.** Jev carries direction-class alternatives; memory records `direction_contradicted` | `test_intelligence_v1.JevTests`, `test_memory_record_v2.OutcomeTests` |
| C-03 | The adaptive parent trusted a summary classification without re-reading the stage result | **FIXED.** Each stage result is re-read; hash, classification and spec hash must match | `test_adaptive_dimensions_v1.test_tampered_stage_summary_is_refused` |
| C-04 | A stage `ERROR` without a verified result was diagnosed as a scientific failure | **FIXED.** It is refused as `ADAPTIVE_OPERATIONAL_PARENT` | `test_adaptive_dimensions_v1.test_measurement_error_without_a_result_is_refused` |
| C-05 | A V003 parent produced a V002 child manifest | **FIXED.** The child keeps the parent schema; V002 stays V002 | `test_adaptive_v1`, `test_hypothesis_compilation_v1` |
| C-06 | The child-manifest enum listed three dimensions and programme authority rejected the rest | **FIXED.** All eight dimensions are declared in the contract and accepted by the programme | `test_adaptive_dimensions_v1` |
| C-07 | Adaptive accounting used `ledger_trials=0` and `max_cost_descendants=0` defaults | **FIXED.** Both derive from programme state | `adaptive.compile`; `test_adaptive_dimensions_v1` cost and power children |
| C-08 | A child could not bind a new dataset | **FIXED.** `change.dataset` is verified and written into the child manifest | `test_adaptive_dimensions_v1` POWER and POPULATION children |
| C-09 | Confirmation protection was a dataset hash comparison only | **FIXED.** Observation overlap against every unreleased confirmation exposure is refused | `adaptive.compile`; `test_adaptive_dimensions_v1` refusal cases |
| C-10 | A `HORIZON` change edited the horizon field while the target stayed precomputed | **FIXED.** A construction receipt, a rebuilt target verified value by value, a later sample, a test window after the parent range and new folds are required; inference width is updated | `test_horizon_child_with_a_rebuilt_target_executes`; `test_horizon_refuses_a_fake_target_receipt` |
| C-11 | A `REPLICATION` child could reuse the parent sample under a new name | **FIXED.** Observation containment must be zero | `test_adaptive_dimensions_v1.test_replication_refuses_the_parent_sample` |
| C-12 | A `POPULATION` change accepted strings where the Crucible contract requires filter objects, and it raised on non-Crucible stages | **FIXED.** The compiler accepts and validates `{column, op, value}` with the contract operator set, only on Crucible | `test_population_child_is_refused_for_insufficient_evidence`; `_apply_dimension` filter case |
| C-13 | `MEASUREMENT` replacement changed predictors but left the inference family stale, and the compiler raised on the Temper stage | **FIXED.** Predictors, primary and family are updated together; the branch is scoped to Crucible and Whetstone; a direction-contradicted parent runs the child | `test_adaptive_dimensions_v1.test_measurement_child_with_a_new_join_executes` |
| C-14 | `init` accepted only the synthetic fixture, so PUBLIC and LICENSED plans could not use the CLI path | **FIXED.** `SYNTHETIC`, `RETROSPECTIVE`, `PUBLIC` and `LICENSED` are accepted and checked against the dataset | `test_hypothesis_compilation_v1`, `test_owner_journey_v1` |
| C-15 | The pilot protocol described V002, HAC-only inference and no programme | **FIXED.** The protocol now describes the current plan, programme, claim grade and adaptive boundaries | `docs/pilot_10_experiment_v001.md` |
| C-16 | No CLI path compiled or executed an adaptive child | **FIXED.** `adaptive-compile` and `adaptive-execute` are classified commands | `test_owner_journey_v1.test_cli_workflow_reaches_status_and_an_adaptive_child` |
| C-17 | A successful `REPLICATION` child is not executed | **FIXED on synthetic evidence.** A disjoint date slice with new folds compiles and executes; it is observation-disjoint, not a new data source. A real independent sample remains owner-supplied | `test_replication_on_a_disjoint_sample_executes` |
| C-18 | A longer `HORIZON` accepted a declared `target_built` with the parent folds or an earlier sample | **FIXED on synthetic evidence.** The receipt is bound to a rebuilt target, every target value is recomputed, the sample must contain and extend the parent range, and a test window must begin after the parent range. A real target contract remains owner-supplied | `test_horizon_child_with_a_rebuilt_target_executes`; `test_horizon_refuses_a_fake_target_receipt`; `test_horizon_refuses_an_earlier_child_sample` |
| C-19 | The real PUBLIC/LICENSED path has no dataset, licence or provider | **OPEN.** Synthetic fixtures only. No market claim follows | `ACCEPTANCE.md` |
| C-20 | The adaptive child-rejection path can leave an inert spec folder | **FIXED.** A refused compile removes its specs and manifest so the same child id can be retried | `test_refused_compile_releases_the_child_id` |

## Residual risk

The largest residual risk is scientific, not mechanical: a child that executes on a
synthetic fixture proves the compiler and the conductor agree. It does not prove
that the changed dimension answers the failure in a real population. That needs
real data, a real licence and an owner decision.

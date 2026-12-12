# Research intelligence completion V001

**2026-12-12. SYNTHETIC EVIDENCE ONLY. NO REAL DATA, LICENCE, PROVIDER CALL, HUMAN RATING OR CAPITAL AUTHORITY.**

This package records the four-work-package completion pass on the
`development/research-intelligence-completion` branch. The V1 engineering
baseline stays at `0004053`; nothing here merges to `main` without owner
approval.

## What changed

| Work package | Result |
| --- | --- |
| WP-1: canonical failure diagnosis | One taxonomy (`INTELLIGENCE_FAILURE_TAXONOMY_V003`) with ten classes. A contradicted sign is `DIRECTION_CONTRADICTED`; `MECHANISM_FALSIFIED` needs an explicit `falsifier_observed`. Memory, knowledge, Jev and consumers use the one mapping. |
| WP-2: hypothesis-driven specs | `init` compiles direction, design, estimator, controls, time, entity, cluster, covariance, HAC, placebo, power, statement, falsifier, outcome and filters into validated stage specs. Incompatible designs are refused before a spec is written. |
| WP-3: adaptive execution | All eight dimensions have a compiler path. MODEL, COST, PORTFOLIO, POWER, MEASUREMENT, HORIZON and REPLICATION execute on synthetic evidence. HORIZON uses a verified forward-target rebuild and later folds; REPLICATION uses a disjoint date slice with new folds. POPULATION has no admissible parent class in the current engine. Sample-dependent children need a verified child dataset. No child acquires data. |
| WP-4: owner workflow | `handoff-v2`, `campaign-from-handoff --programme-id/--programme-root`, `adaptive-compile` and `adaptive-execute` are one CLI path. The pilot protocol, Lab document, lifecycle document and README describe the current contracts. |

## Evidence status

- Every test uses temporary directories and synthetic fixtures.
- No live provider, paid source, licence, signature or human rating exists.
- `REPLICATION` executes on a disjoint date slice of the same synthetic panel
  with new folds inside the child range. It is observation-disjoint, not a new
  data source or population; a real independent sample is still needed.
- `HORIZON` executes with a target rebuilt by
  `lab_v1.dataset.build_forward_target`, a verified construction receipt, a
  child sample that contains the parent range and extends past it, and a test
  window that begins after the parent range; every parent observation must
  survive unchanged. The builder uses the adjusted price column when present and
  assumes a next-decision forward return; a real target contract is still
  owner-supplied.
- `POPULATION` has compiler and filter validation only. The current engine emits
  no verified `ECONOMICALLY_IMMATERIAL` or `SOURCE_UNAVAILABLE` parent result.
- `MEASUREMENT` executes on a direction-contradicted parent. A verified
  measurement-error parent is not produced by the engine.
- `POWER` refuses without a verified larger sample and a declared power analysis.

## Files

| File | Purpose |
| --- | --- |
| `RESEARCH_REGISTER.md` | external literature and the exact design consequence |
| `CAPABILITY_MATRIX.md` | the eight dimensions, their code paths, tests and blockers |
| `CHALLENGER_FINDINGS.md` | adversarial findings and their disposition |
| `ACCEPTANCE.md` | checks run, results and residual limits |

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
| WP-3: adaptive execution | All eight dimensions have a declared compiler path. MODEL, COST, PORTFOLIO, POWER and MEASUREMENT execute on synthetic parents; POPULATION, a longer HORIZON and a successful REPLICATION need a parent class, later observations or an independent sample that this repository does not produce. Sample-dependent children need a verified child dataset. No child acquires data. |
| WP-4: owner workflow | `handoff-v2`, `campaign-from-handoff --programme-id/--programme-root`, `adaptive-compile` and `adaptive-execute` are one CLI path. The pilot protocol, Lab document, lifecycle document and README describe the current contracts. |

## Evidence status

- Every test uses temporary directories and synthetic fixtures.
- No live provider, paid source, licence, signature or human rating exists.
- A successful `REPLICATION` child is not executed because no genuinely
  independent sample is supplied.
- A longer `HORIZON` child needs an owner-supplied target dataset built for
  that horizon, a sample range that extends past the parent, and new folds. The
  code refuses a field-only relabel and an earlier sample; it does not build the
  target or verify the target column.
- `POPULATION`, `POWER`, `MEASUREMENT` and `REPLICATION` refuse without a verified
  child dataset. That refusal is the implemented boundary, not a missing test.

## Files

| File | Purpose |
| --- | --- |
| `RESEARCH_REGISTER.md` | external literature and the exact design consequence |
| `CAPABILITY_MATRIX.md` | the eight dimensions, their code paths, tests and blockers |
| `CHALLENGER_FINDINGS.md` | adversarial findings and their disposition |
| `ACCEPTANCE.md` | checks run, results and residual limits |

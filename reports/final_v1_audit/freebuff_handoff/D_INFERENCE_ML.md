# Workstream D — Inference and machine learning

## Mission

Make the statistical claim calibrated and the point-in-time evaluation usable. The current HAC test rejects a true null 16.1% of the time at 24 periods at the test's lag 8 (20.1% at a longer lag). `ENFORCED` Whetstone collapses a daily test window to one date, and the purge ignores the realised target. Fix both, with calibration evidence, without tuning a threshold to pass.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-13 and WP-14.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §11 and §12.
- `../specialists/S06_crucible_inference.md` and `../specialists/S06_findings.json`.
- `../specialists/S07_whetstone_ml.md` and `../specialists/S07_findings.json`.
- `../challenges/C2_inference_selection.md`.
- `../VERIFICATION_AND_ACCEPTANCE_PLAN.md`, §3.3 and §4.
- `src/research/whetstone_v1/inference.py`, `engine.py`, `contracts.py`; `src/research/crucible_v1/`; `src/research/lab_v1/driver.py`.

## Branch and ownership

Branch `impl/v1-inference`, cut after G0.

You own:

- `src/research/whetstone_v1/` (all modules);
- `src/research/crucible_v1/`;
- the inference fields of `src/research/lab_v1/accounting.py` (coordinate with Workstream E, which owns the selection fields);
- new `tests/test_inference_v2.py`, `tests/test_inference_calibration_v2.py`, `tests/test_whetstone_pit_v2.py`.

You must not edit `lab_v1/campaign.py`, `driver.py`, `temper_v1/` or `__main__.py`. Workstream E owns `driver.py`.

## Tasks

### WP-13 — Inference V002

- Default `EWC`: `ν = floor(0.4 T^(2/3))`, equal-weighted cosine, t_ν critical value.
- Require `T ≥ 36`, `ν ≥ overlap`, lag-1 persistence `< 0.8`. At `≥ 0.8`: `UNRESOLVED_PERSISTENCE`.
- Compute the MDE: `(t_{1-α/2} + t_{power}) × sd(IC) / sqrt(T_eff)`, with `T_eff = T(1-φ)/(1+φ)` as a screen. Store it before the run.
- Cluster covariance: `G/(G-1) × (n-1)/(n-k)`, t_{G-1}; refuse fewer than 5 clusters.
- `PANEL`: within estimator or entity fixed effects. Remove the pooled-OLS label.
- Block bootstrap: centre and studentise; secondary only. A p-value that is not a null test is refused.
- Holm within a declared family. BH only at programme level (Workstream I).
- Crucible wording: association only. `NO_ASSOCIATION_DETECTED` above the MDE is not evidence of absence.
- Remove the dependence-ignoring profiles or mark them `UNRESOLVED`.
- Calibration suite: AR(1) φ 0/0.3/0.6/0.9, MA(h−1), t(5), GARCH, regime shift; T 36/60/120/250; 1,000 reps in CI, 4,000 in the acceptance profile. Size band 0.035–0.075 at nominal 0.05. Report the Monte Carlo SE.

### WP-14 — Whetstone V002

- `decision_clock: ROW_CLOSE` per row.
- `horizon_periods` required; `target_realised_at` required; purge on the realised target, gap `embargo + horizon + 1` in trading periods.
- `ENFORCED` required for a non-synthetic fixture.
- Minimum test dates 36; `minimum_skill > 0`; refuse a negative value.
- Per-date cross-sectional transforms; scaler train-only.
- Ties by prediction, then entity id, never target.
- Horizon equals the Temper holding period or a declared mapping; otherwise `HORIZON_MISMATCH`.
- Baseline suite: train mean, OLS, Ridge, one-feature sort, factor composite. Record the comparison.
- Stability and regime diagnostics.

## Tests

- Size in band at φ 0/0.3/0.6; φ 0.9 unresolved; MDE computed; panel within estimator recovers β; G=5 uses t(4); block bootstrap null size.
- `ENFORCED` keeps every test date; a weekend-crossing label is purged; a negative skill refused; a 21-day model with a 1-day hold refused; a target tie cannot change the spread; the scaler is train-only.
- Each leakage probe is a named test, not a script.

Each test must fail on the base commit. Record the failure.

## Acceptance — G1-D

- The S06 calibration table is reproduced within its Monte Carlo error.
- Runtime ≤ 10 minutes for the CI profile.
- The Whetstone probes pass.
- No test asserts a favourable result. A size miss is a failure, not a threshold change.

## Prohibited

- Tuning a threshold to pass the band.
- Claiming EWC is exact at short samples.
- Using a test row in a scaler, model or hyperparameter.
- Dropping a fold that misses its minimum.
- Adding a model family.

## Report

State the files, the calibration table with MC SE, the tests and output, the findings closed (S06-F01–F10, S07-F01–F10), any residual limitation, and the exact command for the acceptance profile.

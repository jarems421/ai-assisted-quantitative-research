# WP-14 completion report: Whetstone V002

**Work package.** WP-14, Whetstone V002.
**Findings.** S07-F01, S07-F02, S07-F03, S07-F04, S07-F05, S07-F07, S07-F08, S07-F09, S07-F10.
**Branch.** `development/v1-implementation`. No commit and no push were made by this agent.
**Environment.** Windows, CPython 3.13, `python -s`. Synthetic fixtures only. No network,
provider, credential or real market data.

## What changed

| File | Change |
| --- | --- |
| `src/research/whetstone_v1/__init__.py` | Added `SPEC_SCHEMA_V002 = "WHETSTONE_EVALUATION_SPEC_V002"`. |
| `src/research/whetstone_v1/contract.py` | `validate_spec` dispatches a V002 spec to the new `validate_spec_v002`. The V001 body is unchanged. |
| `src/research/whetstone_v1/engine_v2.py` | New row-clock evaluator with a realised-target purge, a horizon check, per-date transforms, nested tuning and a baseline suite. |
| `src/research/whetstone_v1/runner.py` | `_evaluate` chooses the V002 engine by spec schema. V001 still calls the V001 engine. V002 limitations say "fewer than 36"; the V001 text is unchanged so a frozen V001 result still reproduces. |
| `tests/test_whetstone_v2.py` | 13 named tests. |
| `reports/v1_implementation_final/WP14_WHETSTONE_V2.md` | This report. |

A V001 spec is not reinterpreted. A caller opts into V002 by setting
`schema: WHETSTONE_EVALUATION_SPEC_V002`. This is required because V002 makes fields
mandatory that V001 campaigns do not supply.

## V002 contract

- `variables.target_realised_at` is a required column. A target must close strictly after
  the row's decision; otherwise the row is refused.
- `point_in_time.decision_clock` is `ROW_CLOSE` (the row date at 23:59 UTC) or `COLUMN`
  (a declared per-row decision timestamp). The fold start is never the decision clock, so
  a ten-day test window keeps ten decision dates (S07-F01).
- `point_in_time.mode` is `ENFORCED` for every non-synthetic fixture. A feature whose
  `available_at` is after its row's decision is refused.
- `validation.target_horizon_periods` is required and at least one.
  `validation.embargo_periods` is required.
- `portfolio.holding_periods` is required and must equal the target horizon, or the spec
  is refused with `HORIZON_MISMATCH` (S07-F04). The engine records both values.
- `metrics.minimum_ic` and `metrics.minimum_skill` must be strictly positive
  (S07-F03). A negative or zero floor is refused.
- `metrics.baselines` is required and must include `TRAIN_MEAN` and at least one of
  `PERSISTENCE` or `ZERO`. The allowed set also has `LINEAR`, `RIDGE`,
  `ONE_FEATURE_SORT` and `EQUAL_WEIGHT_COMPOSITE` (S07-F07).
- `model.tuning` is optional: a declared grid and a minimum inner period count, at most
  32 candidates.

## V002 engine

- Train rows are selected by the declared training window, then purged unless
  `target_realised_at` is strictly before the first test decision. The fold records
  `purge_clock: PANEL_TARGET_REALISED_AT` and the count (S07-F02).
- The embargo is checked in panel periods: the number of panel dates strictly between
  the training end and the test start must be at least `embargo_periods`.
- The declared transform is applied within each date's cross-section, on training and
  test dates separately. The scaler and estimator are still fitted on training rows only.
- Nested tuning splits each outer training window 80/20 by decision date, purges the
  inner training labels on the same realised clock, and selects one configuration per
  outer fold. The outer test window is not read. The result records
  `outer_test_used: false`.
- Baselines are fitted on training rows only. The declared best baseline is the one with
  the lowest pooled RMSE. `skill_vs_baseline` compares the model with that best baseline.
- The top-minus-bottom spread sorts by prediction, then entity. The target never breaks
  a tie. A date with fewer than two distinct predictions is skipped, so a constant
  prediction reports `None` and `tie_fraction: 1.0` (S07-F05).
- Classification needs at least 36 test dates, a positive significant IC at or above
  `minimum_ic`, and skill at or above `minimum_skill`. Otherwise it is
  `NO_INCREMENTAL_SKILL` or `UNRESOLVED_INSUFFICIENT_PERIODS`.
- The result records the estimator class, the decision clock, the transform, the tuning
  record, per-baseline RMSE and rank IC, feature stability by fold and a descriptive
  median-date regime split.

## Commands and results

| Command | Result |
| --- | --- |
| `python -s -m unittest tests.test_whetstone_v2 -v` | 13 tests, OK, 3.995 s |
| `python -s -m unittest tests.test_whetstone_v1` | 11 tests, OK (V001 path unchanged) |
| `python -s -m unittest tests.test_operational_integration_v1` | 7 tests, OK |

The new tests cover: every ENFORCED test date is retained; a five-period label that
crosses a weekend is purged against an independent CSV count; negative skill and zero IC
floors are refused; a horizon mismatch is refused; a non-synthetic fixture without
`ENFORCED` is refused; a feature available after its decision is refused; a constant
prediction yields no spread; the scaler mean equals the training mean; a per-date rank
transform removes a common date scale; changing the outer test targets does not change
the chosen tuning parameters; the baseline suite reports persistence and a best; and a
V002 result reproduces byte for byte.

## Finding dispositions

| Finding | Status | Evidence |
| --- | --- | --- |
| S07-F01 | Fixed in V002 | Row clock; 40 periods over four ten-day folds, 300 test rows per fold. |
| S07-F02 | Fixed in V002 | Realised-target purge; independent count test; purge clock recorded. |
| S07-F03 | Fixed in V002 | Positive floors enforced; classification requires positive skill. |
| S07-F04 | Fixed at the Whetstone contract | `portfolio.holding_periods` must equal the target horizon. Handoff integration is not done. |
| S07-F05 | Fixed in V002 | Prediction-then-entity order; constant predictions skipped. |
| S07-F07 | Fixed in V002 | Baseline suite, best-baseline skill, positive floors. |
| S07-F08 | Fixed for V002 | The named tests above. V001 still lacks its own leakage module. |
| S07-F09 | Partial | V002 reports the 36-period floor. The V001 limitation text is unchanged to preserve frozen result hashes. |
| S07-F10 | Partial | V002 records `estimator_class`. ElasticNet convergence is not yet refused. |

## Not done, and cross-component requests

1. **Conductor integration.** `src/research/lab_v1/campaign.py` builds and validates
   `WHETSTONE_SPEC_V001` through its own policy and `src/research/lab_v1/handoff.py`
   does not read a Whetstone horizon. A campaign cannot use V002 yet. The conductor
   owner (Workstream A / WP-03) must:
   - accept `WHETSTONE_EVALUATION_SPEC_V002` in campaign manifests and its reservation
     accounting;
   - pass the Whetstone target horizon and the Temper holding period to `handoff.build`
     and refuse `HANDOFF_HORIZON_MISMATCH`;
   - require `ENFORCED` for a non-synthetic campaign.
2. **V001 cleanup.** S07-F09's text and S07-F10's convergence check touch the V001 result
   body. They are deferred until the owner accepts a result-hash change or a V003 result
   schema.
3. **No real data.** The realisation clock is supplied data. A wrong clock is not
   detected; the result says the clock is supplied.
4. **No favourable-result test.** The synthetic tests do not assert that a model passes.
   A null result is the correct behaviour of the software.

## Claim boundary

Every record keeps `authorises: []`. This is engineering evidence for the Whetstone
evaluator, not evidence about a market, a strategy or a return. The V002 path is direct
(`whetstone_v1` plan/run/verify); it is not yet the campaign path.

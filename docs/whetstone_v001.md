# Whetstone V001: walk-forward predictive evaluation

**2026-12-09. IMPLEMENTED OFFLINE; NO PORTFOLIO OR TRADING CLAIM.**

Whetstone V001 tests whether declared features carry incremental information about a declared target in periods the model did not train on. It is the fourth stage of Research OS.

The stage answers one question: **does a frozen model beat a train-mean baseline out of sample, and is its cross-sectional rank information stable across test periods?** It does not build a portfolio, apply costs or claim an investable edge. Temper V001 tests costs separately.

## Commands

```sh
python -m src.research.whetstone_v1 plan --spec spec.json --out runs/WHT-001 --owner "Owner name"
python -m src.research.whetstone_v1 run  --spec spec.json --out runs/WHT-001 --owner "Owner name"
python -m src.research.whetstone_v1 verify --result runs/WHT-001/result.json
python -m src.research.whetstone_v1 verify --result runs/WHT-001/result.json --rerun
python -m src.research.whetstone_v1 demo --out /tmp/whetstone-demo
```

The plan binds the exact specification and dataset bytes. A result is written once. `verify --rerun` recomputes the frozen plan and compares the result hash.

## Specification

`WHETSTONE_EVALUATION_SPEC_V001` requires:

| Field | Meaning |
|---|---|
| `evaluation_id` | Stable `WHT-...` identifier |
| `fixture` | `SYNTHETIC`, `RETROSPECTIVE` or `LIVE` |
| `question` | The single predictive question |
| `dataset` | Path, format and SHA-256 |
| `variables` | Date, entity, target and features |
| `sample` | Minimum train and test rows per fold |
| `validation` | Explicit folds and an embargo in days |
| `model` | `RIDGE`, `ELASTIC_NET`, `RANDOM_FOREST`, `EXTRA_TREES`, `GRADIENT_BOOSTING` or `OLS`; fixed parameters |
| `metrics` | `RANK_IC`; minimum IC and minimum skill |
| `point_in_time` | `RETROSPECTIVE`, or `ENFORCED` with an availability column |

Each fold declares `train_start`, `train_end`, `test_start` and `test_end`. The contract refuses reversed folds, overlapping test windows and a test start that is not more than the declared embargo after the train end.

## What is fitted

- A `StandardScaler` and the declared estimator are fitted on each fold's training rows only.
- The baseline is the training-row mean, applied to the test rows.
- Tree models use `random_state=0` and one job for deterministic output.
- No hyperparameter is tuned on test data. Parameters are fixed in the specification for a direct Whetstone run. The loop may add an optional per-fold parameter list after training-only tuning; each fold's list entry is used only for that fold.

If the `point_in_time` mode is `ENFORCED`, a row must be available by the test start of its fold. It is excluded otherwise. The runner does not infer publication time from a date column.

## Output

- Per-fold RMSE, MAE, R², baseline RMSE, row counts and period counts.
- Pooled out-of-sample RMSE, MAE, R² and skill versus the baseline.
- Rank IC for each test date with at least five entities.
- Mean rank IC, its standard deviation, IC information ratio, one-sample t-statistic, p-value and a deterministic bootstrap 95% interval.
- Top/bottom quintile gross spread and hit rate. These are diagnostics only; no costs or sizing are applied.
- Feature importance from the first fold only, labelled as a diagnostic.
- A classification: `INCREMENTAL_SKILL_SUPPORTED`, `NO_INCREMENTAL_SKILL` or `UNRESOLVED_INSUFFICIENT_PERIODS`. V002 also returns `UNRESOLVED_HIGH_PERSISTENCE`; it is insufficient evidence, not a skill failure.

The classification requires at least ten test periods, a mean rank IC at or above the declared minimum, a t-statistic above 2 and skill at or above the declared minimum. It is not a multiple-testing correction across models or specifications; the campaign ledger must count those trials.

Every result carries `claim_scope: PREDICTIVE_ASSOCIATION_ONLY_NO_TRADING_CLAIM`, an evidential status and `authorises: []`.

## Limits

- Rank IC treats entities within a date as comparable. A meaningless cross-section produces a meaningless IC.
- Overlapping target horizons, autocorrelated periods and cross-sectional dependence are not modelled by the one-sample t-statistic. The bootstrap is descriptive.
- The embargo is calendar-day based. Sparse or irregular data can still leak through a long target horizon.
- A model can pass in one sample and fail in another. One evaluation is not a search result.
- Synthetic and retrospective results cannot become live evidence by renaming.
- No live data, model provider, campaign or order is used.

## Tests

`python -m unittest discover -s tests -p "test_whetstone_v1.py" -v` uses a synthetic panel. It checks signal detection, noise rejection, embargo refusal, test-window overlap refusal, dataset tamper refusal and byte reproduction.

# Crucible V001: one frozen, reproducible investigation

**2026-12-09. IMPLEMENTED OFFLINE; NO LIVE DATA, CAMPAIGN OR DOWNSTREAM AUTHORITY.**

Crucible V001 is the third stage of Research OS. It takes one predeclared question, one hashed dataset and one declared estimator, and returns one result. It replaces the previous gap where a card could reach a study but no runner could execute it.

The runner answers a narrow question: **is there an association in this sample, under this model, with this uncertainty procedure?** It does not answer whether the association is causal, economically useful, investable or available in time to trade. Those claims need other evidence and separate approval.

## Commands

```sh
python -m src.research.crucible_v1 plan --spec spec.json --out runs/INV-001 --owner "Owner name"
python -m src.research.crucible_v1 run  --spec spec.json --out runs/INV-001 --owner "Owner name"
python -m src.research.crucible_v1 verify --result runs/INV-001/result.json
python -m src.research.crucible_v1 verify --result runs/INV-001/result.json --rerun
python -m src.research.crucible_v1 demo --out /tmp/crucible-demo
```

`run` freezes the plan if needed, then executes once. A second execution into the same directory is refused. Use `verify` to check the retained bytes, or `verify --rerun` to recompute from the frozen plan and compare the result hash.

The `--owner` value is an attestation in the plan. It is not authentication, a signature or proof that a named person reviewed the study. The repository's separate Level A signature path remains the stronger human control.

## What the specification declares

The contract is `CRUCIBLE_INVESTIGATION_SPEC_V001`. It uses strict fields; an unknown field refuses the study.

| Field | Meaning |
|---|---|
| `investigation_id` | Stable `INV-...` identifier |
| `fixture` | `SYNTHETIC`, `RETROSPECTIVE` or `LIVE` |
| `question`, `hypothesis`, `falsifier` | The exact claim and the observation that would count against it |
| `mode` | `EXPLORATORY` or `CONFIRMATORY` |
| `design` | `CROSS_SECTIONAL`, `TIME_SERIES` or `PANEL` |
| `dataset` | Relative path, format and SHA-256 of the exact bytes |
| `sample` | Window, minimum observations, filters and point-in-time rule |
| `variables` | Outcome, predictors, one primary predictor, controls, cluster, time and entity |
| `model` | `OLS`, `LOGIT` or `DIFF_IN_MEANS`; intercept and standardisation flags |
| `inference` | Covariance, HAC lags, alpha, correction and the declared test family |
| `missing` | `COMPLETE_CASE` or `REFUSE` |
| `placebo` | Optional permutation count and seed |
| `power` | Optional predeclared effect, outcome SD and target power |

The specification is hashed into `plan.json` before data is read for estimation. The dataset hash is checked before the run and again after parsing. A changed dataset, plan or result is refused; none is repaired or replaced.

## Estimation profiles

- **OLS.** Classical, HC3, Newey-West HAC and cluster-robust covariance. HC3 is the default recommendation for cross-sectional heteroskedasticity. HAC is accepted only for a single ordered time series. Cluster covariance needs a declared cluster column.
- **LOGIT.** Binary outcome, classical or HC3 covariance. Perfect separation, non-convergence and one-class outcomes are refused. In-sample AUC and Brier score are diagnostics, not validation.
- **DIFF_IN_MEANS.** Binary predictor and a Welch two-group comparison. It is an observational contrast; the result says so.

Every profile reports coefficients, standard errors, test statistics, p-values and confidence intervals. The declared family is corrected with Holm or Benjamini-Hochberg; `NONE` is allowed only when the family is a single term. The primary classification uses the adjusted p-value.

## Refusals

The runner fails closed on:

- a missing, linked, oversized or non-UTF-8 dataset;
- duplicate CSV headers, duplicate JSON keys or nested Parquet columns;
- a dataset hash mismatch, or a file that changes during loading;
- a row with a missing required value under `REFUSE`;
- future information under `POINT_IN_TIME: ENFORCED`;
- too few observations, zero-variance columns, a rank-deficient design or an ill-conditioned design;
- HAC without an ordered time series, or clustering without enough clusters;
- logit separation, non-convergence or a one-class outcome;
- a result or plan that already exists with different bytes.

Refusals are records, not silent drops. The result keeps the counts of rows read, filtered, dropped for missingness and excluded as future information.

## Result and classification

`result.json` contains the exact specification hash, plan hash, dataset hash, sample accounting, coefficients, diagnostics, placebo result, power check, limitations and `result_sha256`. `result.md` is a human-readable view of the same bytes. Every result carries:

- `claim_scope: ASSOCIATION_ONLY_NO_CAUSAL_CLAIM`;
- `evidential_status`: `SYNTHETIC_ONLY`, `RETROSPECTIVE_UNVERIFIED` or `LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED`;
- `authorises: []`.

The primary classification is one of:

| Classification | Meaning |
|---|---|
| `SUPPORTED_ASSOCIATION` | Significant after the declared correction, in the declared direction. Still not causal. |
| `CONTRADICTED` | Significant after correction, in the opposite direction. |
| `NOT_SUPPORTED` | Not significant after correction. This is not proof of no effect. |
| `UNRESOLVED` | Reserved for a result the runner cannot classify; the current profiles refuse ambiguous designs instead. |

`verify` checks the retained hash. `verify --rerun` executes the frozen plan again and compares the result hash. Reproduction is exact on the same platform and library versions; the result records those versions.

## Relationship to the gates

This implements the core of **CC1** for the Crucible: one estimator family, uncertainty, a declared family and a reproducible result. It does not by itself satisfy Gate C. It does not add Whetstone prediction, Temper portfolio construction, Battle forward observation or Armoury learning.

The runner is deliberately local and offline. It does not retrieve data, call a model or provider, write a campaign record, approve a study or promote a result. A campaign runner may call it only after the input packet and authority records exist.

## Limits

- Statistical association is not economic significance. A large sample can make a tiny effect significant.
- The model is declared by a human. The runner checks internal consistency, not whether the model is appropriate for the economic question.
- OLS and logit assumptions are not tested into validity. Diagnostics describe; they do not certify.
- Multiple testing covers only the declared family. Undeclared specifications remain a selection risk.
- The point-in-time check uses supplied timestamps. It does not certify when a publisher actually released the information.
- Synthetic and retrospective results cannot become live investment evidence by relabelling.

## Tests

`python -m unittest discover -s tests -p "test_crucible_v1.py" -v` runs only synthetic fixtures. It checks the supported and contradicted cases, rank deficiency, future-information exclusion, missing-value refusal, logit, difference in means, overwrite refusal, hash reproduction and the CLI demo. No live data or campaign is used.

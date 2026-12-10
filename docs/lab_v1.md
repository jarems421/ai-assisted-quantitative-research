# Lab V001: one bounded campaign with durable accounting

**2026-12-10. IMPLEMENTED OFFLINE; NO ACQUISITION, PROVIDER CALL, ORDER OR AUTHORITY.**

`src/research/lab_v1/` is the operational layer above Crucible, Whetstone and Temper. It adds the four objects the stages did not own: a verified dataset manifest, a complete trial ledger, a declared experiment-selection policy and one campaign record with a confirmation run.

It does not acquire data, call a model, place an order, approve a study or promote a result. It runs only on a dataset the caller already has the right to use.

## Commands

```sh
python -m src.research.lab_v1 doctor
python -m src.research.lab_v1 dataset-build --raw raw.csv --meta meta.json --out data/dataset
python -m src.research.lab_v1 dataset-verify --manifest data/dataset/manifest.json
python -m src.research.lab_v1 dataset-slice --manifest data/dataset/manifest.json --start 2020-01-01 --end 2022-12-31 --out data/selection
python -m src.research.lab_v1 check --manifest campaign.json
python -m src.research.lab_v1 run --manifest campaign.json --out runs/001 --owner "NAME" --confirm <plan_sha256>
python -m src.research.lab_v1 status --out runs/001
python -m src.research.lab_v1 report --out runs/001
python -m src.research.lab_v1 ledger --path runs/001/trials.jsonl --campaign LAB-001
python -m src.research.lab_v1 memory --root .research --text "cost" --tag trend
python -m src.research.lab_v1 demo --out /tmp/lab-demo
```

`check` is read-only and returns the exact `plan_sha256`. `run` refuses any other value. `status` re-reads the ledger and refuses a count mismatch. `report` prints the campaign report.

## Dataset custody

A dataset is one raw file plus one metadata file. The builder reads the metadata, refuses an undeclared licence, validates every row and writes `panel.csv` and `manifest.json` once.

Metadata schema `LAB_DATASET_META_V001`:

```json
{
  "schema": "LAB_DATASET_META_V001",
  "dataset_id": "US-EQUITY-PANEL",
  "version": "001",
  "fixture": "PUBLIC",
  "source": {"kind": "PUBLIC_MARKET", "name": "vendor or file",
             "licence": "exact terms", "received_at": "2026-12-09"},
  "columns": {"date": "date", "entity": "entity", "price": "price", "available_at": "available_at"},
  "universe": {"description": "listed US common stock", "survivorship": "POINT_IN_TIME"},
  "known_defects": ["vendor revision policy unknown"]
}
```

The builder refuses:

- a duplicate `(date, entity)` key;
- a non-finite or non-positive price;
- an `available_at` later than the row date;
- a missing licence, source kind or universe description;
- fewer than 20 rows or fewer than 2 entities.

It does **not** certify the vendor, delisting completeness or restatement policy. Those stay in `universe`, `known_defects` and the licence. A dataset is evidence about bytes, not about the world.

`verify` re-reads every row, not only the hash. It refuses a changed price, a duplicate key, a future availability date, a row outside the declared range, and a range that is narrower or wider than the actual dates. `slice` calls `verify` on its parent before it reads a row and calls `verify` on the child it wrote, so a tampered parent cannot be laundered into a clean slice. A confirmation slice is created before the selection run, so the confirmation period is fixed before any result is seen.

## Campaign plan

`LAB_CAMPAIGN_V001` binds:

- one dataset manifest and its exact hash;
- one Crucible, one Whetstone and one Temper spec per experiment;
- one review tier per experiment (`STANDARD` or `HIGH`);
- one selection policy, one trial budget and one maximum PBO;
- one optional confirmation dataset, strictly later than the selection range;
- one fixture label. The dataset fixture must match.

The plan also binds the frozen confirmation procedure and the confirmation manifest hash and range. The review tier records declared review intent. It does not change the execution gates in this version, so a tier label is not evidence that a separate review happened.

See `config/lab_campaign_template.json`. The stage specs are ordinary `CRUCIBLE_INVESTIGATION_SPEC_V001`, `WHETSTONE_EVALUATION_SPEC_V001` and `TEMPER_BACKTEST_SPEC_V001`. The campaign replaces their dataset path and hash with the verified panel, so the same spec cannot silently point at another dataset.

The campaign runs each experiment in Crucible → Whetstone → Temper order. A failed association or a failed incremental-skill test stops that experiment. Every executed stage is appended to the ledger; a refused stage is appended as `ERROR`, not dropped.

The plan uses the declared relative paths, the dataset hash, the spec hashes and the confirmation hash and range. It does not use a machine-local absolute path, so the same tree in another checkout gives the same `plan_sha256`.

## Selection policies

`FIXED` runs in declaration order. `ADAPTIVE_UCB1` reorders only the declared experiments using pass/fail history from the ledger. A record carries its experiment family and a `PASS`/`FAIL`/`ERROR` outcome; a completed stage that fails its scientific criterion is `FAIL`, not `PASS`. The campaign reads the ledger again before each selection, so the order can change after real results. The demo proves this: EXP-A passes, then the untried VALUE family moves ahead of the tried TREND family, giving EXP-A → EXP-C → EXP-B.

It never invents a hypothesis, feature, model, portfolio or cost level. The interface is one function:

```python
order(experiments, policy, history) -> list[experiment]
```

A later bandit, Bayesian optimiser or model-guided policy can replace UCB1 without changing the campaign contract. The constraint is scientific: a policy may choose the order of declared work, never the content of a hypothesis or the truth of a result.

## Trial ledger and confirmation

`trials.jsonl` is hash-chained. Every record carries campaign, experiment, family, stage, configuration id, parameters, execution status, outcome, result hash, parent, failure class and a selection flag. `count()` returns the multiple-testing count. The count includes errors, repeats, tuning candidates, cost variants and the confirmation run.

Only `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` is a **candidate**. `POSITIVE_BUT_NOT_DEFLATED` is recorded as a failure: the Sharpe is positive but the deflation gate refused it.

### Grouped PBO

The campaign groups completed base cost variants by identical `portfolio` and `costs` policy. A different portfolio rule is a different comparable family, not a member that can borrow another family's result. Every completed variant enters its group, including a variant whose base classification is not a candidate. A group needs at least two distinct return columns and 24 common dates. The campaign runs CSCV on the aligned returns and stores the matrix hash, PBO result hash and the cross-trial Sharpe dispersion of the group. `status` rechecks both hashes, the PBO result body (group, status, screen, PBO, experiments, matrix hash and dispersion) and the plan-bound maximum. A group screen is `PASS` only when `PBO <= maximum_pbo`; otherwise it is `FAIL`. A group that is too small, ragged, degenerate or invalid is `NOT_COMPUTED`.

Candidate eligibility is candidate-specific. A candidate must have its own group screen `PASS`. A global `PASS` from another group does not make it eligible. `FAIL` and `NOT_COMPUTED` both block confirmation. The campaign screen is `PASS` only when every candidate group passes; it is not an any-pass summary.

### Final candidate trial count

The first candidate Temper run uses the trial count known at that point. That count is order-dependent, so it is not the final DSR count. After all selection-stage work ends, the campaign reruns each candidate's base Temper configuration with `trials = selection_family_trials`, the complete number of ledger configurations before final evaluation and confirmation. The final rerun is a derived evaluation of an existing configuration; it is not appended to the selection ledger. Every candidate therefore sees the same final count, independent of run order.

That final rerun also declares `trial_sharpe_sd`, the sample standard deviation of the per-configuration Sharpe ratios in the candidate's comparable PBO family. Without it, the deflated Sharpe is only the null-estimator approximation, and `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` would overstate the evidence. Eligibility requires `deflation_basis` to be `DECLARED_TRIAL_DISPERSION` (or `SINGLE_TRIAL_NO_DEFLATION` when only one trial exists) as well as a positive deflated result and the candidate's own PBO pass. `status` re-reads the final spec and result, binds the spec to the approved selection configuration after normalising only `backtest_id` and `trials`, and rechecks the trial count and deflation basis.

### Confirmation

`CONFIRMATION_PROCEDURE = RETUNE_EACH_CONFIRMATION_FOLD` is frozen in the plan. For a tuned candidate, the confirmation Whetstone spec retunes its declared grid inside each confirmation fold using only that fold's training rows. It records `chosen_by_fold` and writes those parameters to `model.per_fold`; it does not reuse the first selection-fold parameters. A fixed-model candidate keeps its declared model. When the Whetstone spec is `ENFORCED`, the confirmation spec replaces the selection decision time with the confirmation range end; otherwise the global cap would filter every later row. Each fold still binds to its own test start, and every row used must be available before that start. `status` re-reads the confirmation range against the plan and the selection range against the campaign dataset. The confirmation tuning record, Whetstone run, Temper run and final confirmation record are appended to the ledger. One confirmation run on the disjoint dataset writes `confirmation.json` once with `CONFIRMED` or `REJECTED`. It records both date ranges. A second write refuses. If several candidates are eligible, the first in declared experiment order is confirmed (`FIRST_ELIGIBLE_IN_DECLARED_ORDER`); the plan binds that rule. Other eligible candidates remain `NOT_RUN`.

### Target-horizon purge

Whetstone purges outer training rows whose target window reaches the test start. Inner tuning applies the same purge before it splits the remaining training rows, then uses `embargo_days + target_horizon_days + 1` days between inner training and inner validation, and records `inner_purge_days` and `outer_purge_by_target_horizon`. Confirmation folds use the same gap. The contract requires the outer fold order and embargo; the engine also applies the target-horizon purge. The demo checks the outer horizon field, the inner purge value and the confirmation fold gaps.

## Memory

`memory.py` builds a derived, read-only index over Armoury entries and ledgers. Ranking is lexical, tag-based and recency-based. `brief()` returns prior failures and blockers by hypothesis fingerprint. `duplicates()` finds an exact repeat.

The index never rewrites a record. A future Jev, retrieval or knowledge-graph layer may read this interface. It cannot change the facts or choose the next experiment.

## Scout V001 in this package

`scout.py` is provider-agnostic. It builds two prompts: diverge to 6–8 mechanisms, then select 2–4 with a complete measurement plan. The plan needs source, field, join key, population, window, expected N, cheapest weakening check and analyst hours. Ingest refuses an incomplete plan.

`cohen_kappa()` and `evaluate()` support two blinded human raters on a binary measurement-ready endpoint. This is an evaluation tool, not evidence that the current prompt is good. No model is called.

## Limitations

- The demo is synthetic. A passing demo is software evidence, not market evidence.
- PBO is computed only for a group with at least two completed, distinct, aligned return series. A single strategy has no PBO.
- The final DSR rerun uses the complete selection-family count and the family's cross-trial Sharpe dispersion. The null-estimator approximation is recorded but cannot qualify a candidate. Confirmation is a separate evaluation and remains a single pre-declared test.
- Target-horizon purge is implemented in Whetstone outer evaluation, inner tuning and confirmation folds. It is not a substitute for correct point-in-time labels from the data supplier.
- PBO covers the declared comparable families. A strategy with a different portfolio or cost rule is a different family; its result cannot be pooled with another family.
- The dataset builder validates bytes, not economic meaning or vendor completeness.
- A confirmation run is one pre-declared test, not a guarantee and not a forecast. If several candidates are eligible, only the first in declared order is confirmed.
- No order, capital allocation or downstream authority follows from any output.

## Extension points

| Future capability | Interface that stays stable |
| --- | --- |
| Adaptive scheduling, bandits, Bayesian optimisation | `policy.order()` and the trial ledger |
| Multi-agent or retrieval-augmented generation | `scout.plan_prompts()` and `scout.ingest()` |
| Jev research assistance | `memory.query()` and `memory.brief()` |
| Licensed or alternative data | dataset metadata and one builder |
| Forward validation | confirmation record and Battle V001 |

These are hooks, not promises. Each needs its own tests and evidence before it enters a campaign.

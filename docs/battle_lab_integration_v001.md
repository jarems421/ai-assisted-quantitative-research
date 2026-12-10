# Battle and Lab integration V001: confirmed configuration to forward state

**2026-12-10. IMPLEMENTED OFFLINE; SYNTHETIC AND RETROSPECTIVE FIXTURES ONLY.**

This document is the exact contract between a completed Lab campaign and a Battle V002 forward test. It replaces the requirement list in `battle_v002.md` §10 with an implemented interface.

The purpose is narrow. A campaign can end with `CONFIRMED`. Before this change, the only forward record was one scalar `BATTLE_FORECAST_V001` whose number was declared by hand. The scalar could not express the model, the features, the portfolio, the costs, the frozen weights or the review rule, so the forward test evaluated a number, not the configuration that the campaign confirmed. The bridge freezes the configuration.

## 1. Commands

```sh
python -m src.research.lab_v1 battle-strategy \
  --campaign <lab-run-dir> --review <review.json> --paper-notional 1000000 \
  --out <dir> [--ledger <battle.jsonl>] [--strategy-id BTS-...] \
  [--frozen-at <ISO>] [--supersedes <sha256>] [--revision-reason <text>]

python -m src.research.lab_v1 battle-strategy-verify \
  --campaign <lab-run-dir> --strategy <strategy-state.json> --bindings <bindings.json>

python -m src.research.lab_v1 battle-lifecycle \
  --campaign <lab-run-dir> --review <review.json> --paper-notional 1000000 \
  --panel <panel.csv> --meta <meta.json> --out <dir> \
  [--ledger <battle.jsonl>] [--memory <armoury.jsonl>] [--strategy-id BTS-...] \
  [--frozen-at <ISO>]

python -m src.research.lab_v1 battle-demo --out <dir> [--experiments 3]
```

`<lab-run-dir>` is the output directory of `lab_v1 run` or the `run` directory inside `lab_v1 demo`. It must contain `plan.json`, `summary.json`, `confirmation.json` and the confirmation stage directory.

## 2. What the bridge refuses

| Condition | Result |
|---|---|
| The confirmation status is not `CONFIRMED` | `CONFIRMATION_NOT_CONFIRMED` |
| The summary does not repeat the confirmed experiment | `CONFIRMATION_EXPERIMENT_MISMATCH` |
| The candidate is not eligible | `CONFIRMATION_CANDIDATE_NOT_ELIGIBLE` |
| The plan hash in the summary differs from the plan | `PLAN_SUMMARY_MISMATCH` |
| A stage result hash differs from the confirmation | `CONFIRMATION_TEMPER_RESULT_MISMATCH` or `..._WHETSTONE_RESULT_MISMATCH` |
| The handoff bytes differ from the confirmation hash | `CONFIRMATION_HANDOFF_MISMATCH` |
| The handoff differs from the Temper dataset hash | `TEMPER_DATASET_HANDOFF_MISMATCH` |
| The last holding names an entity without a signal at its date | `CONFIRMATION_WEIGHTS_OUTSIDE_UNIVERSE` |
| The confirmation has fewer than two daily returns | `CONFIRMATION_RETURN_SERIES` |
| The review file is not a complete declaration | `REVIEW_DECLARATION_FIELDS` |

The bridge never selects a candidate, tunes a model, changes a weight, edits a result or reads a forward price. A changed artifact refuses; it is never repaired.

## 3. Field mapping

Every field of `BATTLE_STRATEGY_STATE_V001` has one recorded source, or a declared forward-paper value; the table labels the second kind.

| State field | Source |
|---|---|
| `strategy_id` | Derived from the campaign and experiment, or the caller's identifier |
| `fixture` | The confirmation record |
| `hypothesis_id` | The plan's experiment entry |
| `experiment_id` | The candidate's `configuration_id` |
| `confirmation_result_sha256` | Canonical hash of `confirmation.json` |
| `frozen_at_utc` | The caller's clock, or the current clock |
| `as_of` | The last holding date in the confirmation Temper result |
| `supersedes`, `revision_reason` | The caller, for a declared revision only |
| `model.name`, `model.params` | The confirmation's fitted model |
| `model.version` | `LAB_CONFIRMATION:<procedure>` |
| `model.target` | The Whetstone target column and horizon |
| `model.training_window` | The confirmation Whetstone folds: earliest start, latest end, summed training rows |
| `model.retrain` | `NONE`, with the training-window length in days. A retrain needs a new state |
| `features` | The Whetstone feature names and their train-only standardisation |
| `measurement.dataset_sha256`, `dataset_rows` | The confirmation handoff and its row count |
| `measurement.entity_id` | The Temper entity column |
| `measurement.target_definition`, `units` | The Whetstone target and the declared forward return |
| `signal` | The confirmation's Whetstone prediction, applied at the next market date; the portfolio selects the declared quantile of the raw prediction, with no rank or z-score transform |
| `portfolio` | The confirmation Temper spec |
| `costs` | The confirmation Temper spec |
| `execution` | Forward-paper declaration: previous close, next close, close price, declared slippage, refuse a missing price, no assumed liquidity. The confirmation stage records no execution convention |
| `horizon` | The Whetstone target horizon in trading days |
| `uncertainty` | `NONE`. The confirmation does not declare a predictive distribution |
| `benchmark` | Forward-paper declaration: equal-weight frozen universe. The confirmation stage records no benchmark |
| `state.as_of` | The last holding date |
| `state.universe` | Every entity with a signal at that date in the handoff |
| `state.weights` | The last frozen holding |
| `state.signal_vector` | The handoff signal at that date |
| `review.looks`, `alpha`, `min_observations`, `max_observations`, `stop_rule`, `spending` | The declared review file |
| `review.expectation` | The confirmation run's mean and sample standard deviation of net daily returns, `HISTORICAL_CONFIRMATION` |

The expectation is the one derived number. It is a summary of the confirmation period, never of the forward window, and the forward test asks whether that claim persists.

## 4. The review declaration

The bridge does not choose a monitoring design. The caller writes one file before the forward window:

```json
{
  "schema": "BATTLE_REVIEW_DECLARATION_V001",
  "looks": [0.25, 0.5, 0.75, 1.0],
  "alpha": 0.05,
  "metric": "MEAN_NET_RETURN_VS_EXPECTATION",
  "min_observations": 5,
  "max_observations": 20,
  "stop_rule": "STOP_ACCRUAL",
  "spending": "OBRIEN_FLEMING"
}
```

`min_observations` and `max_observations` are counts of daily returns in the paper account. `looks` are information fractions of `max_observations`. The metric is fixed. A missing mandatory field refuses.

## 5. Bindings record

`BATTLE_STRATEGY_BINDINGS_V001` travels with the state and records:

- the campaign identifier, configuration identifier, PBO screen, deflation basis and selection-family trial count;
- the hash of the plan, the summary, the confirmation, both stage specs, both stage results and the handoff;
- the expectation, with the number of observations and the first and last dates;
- the decision date, the freeze clock and the lag in days;
- the declared review inputs and paper notional;
- the evidential status.

`battle-strategy-verify` rebuilds the state from the same artifacts and compares both the path-independent `strategy_state_hash` and every byte. A store cannot be edited into a different state while its bindings still verify.

## 6. Lifecycle

`battle-lifecycle` runs six steps in order:

1. build, verify and write the state, then freeze it once in a Battle ledger;
2. freeze two declared forecast families from the frozen expectation: a `STRATEGY_RETURN` point and a `QUANTILES` grid. Both are declared from the review expectation before any forward price is read;
3. value the state on the forward panel, write the paper result once and record it;
4. record one observation per forecast after its horizon, using the panel hash as the source hash;
5. score the family, apply the declared monitoring looks, classify the run, write the Armoury entry, the Jev packet, the Jev record and the Scout lesson;
6. export the boundary document.

The lifecycle refuses:

| Condition | Result |
|---|---|
| The output directory exists | `LIFECYCLE_OUTPUT_EXISTS` |
| The forward panel reaches the decision date | `LIFECYCLE_PANEL_NOT_FORWARD` |
| The panel is shorter than the declared sample | `LIFECYCLE_PANEL_TOO_SHORT` |
| The observation instant is in the future | `LIFECYCLE_FORWARD_WINDOW_IN_FUTURE` |
| A second freeze of the same state | `STRATEGY_STATE_EXISTS` |
| A second paper write with different bytes | `FILE_EXISTS` |

The forecast freeze clock is the declared decision instant of the fixture, not the wall clock. A synthetic reconstruction cannot claim that a commitment existed on that date; the fixture label keeps it out of live evidence, and the export repeats the label.

## 7. A revision

A change to a configuration is a new state with `supersedes` set to the latest state hash and a stated reason. The previous state stays in the ledger with its paper results, observations and monitoring records. Nothing edits a state in place. `battle_bridge.freeze` writes state files to a caller-chosen directory, so a revision does not overwrite the previous state document.

## 8. What must not be claimed

- That a confirmed campaign is likely to persist. The forward test measures persistence; it does not predict it.
- That the forward paper account is executable. It is close-to-close with constant costs.
- That a synthetic or retrospective lifecycle is live evidence. The fixture and the `evidential_status` say otherwise.
- That the monitoring alpha is exact under dependence. The assessment reports the realised dependence and does not adjust the boundary.
- That the export permits execution. It always carries `execution_permitted: false`.

## 9. External requirements for a live run

1. A licensed forward price panel with adjusted closes and a declared source hash.
2. A live campaign whose confirmation is complete on the decision date, because a `LIVE` state must be frozen on that date.
3. A declared review file, written before the first forward price.
4. Storage and retention terms for the ledger and memory.
5. A separate, named human approval before any consumer treats the export as an approved strategy.

Items 1 and 5 are outside this repository. Items 2 to 4 are preparation the owner and the operator can do with the current code.

## 10. Tests

`python -m unittest tests.test_battle_lab_bridge -v` runs the bridge and lifecycle on a synthetic campaign fixture built to the recorded Lab schema. It checks the field mapping, the expectation, the bindings, verification, a changed handoff, an unconfirmed campaign, an ineligible candidate, the revision rule, the complete lifecycle, the one-run rule, a panel that reaches the decision date, and a generated forward panel.

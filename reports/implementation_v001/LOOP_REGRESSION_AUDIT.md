# Loop V001 to Lab V001 regression audit

**2026-12-10. Read-only audit. No code, test, inventory or documentation changes were made.**

> **Status update, 2026-12-10 (branch `work/lab-scientific-corrections-v2`).** The following gaps in this audit are now closed: Whetstone-to-Temper handoff, per-fold tuning, grouped PBO and cost sensitivity, full stage and confirmation artifact verification, Armoury writes and reads, complete trial accounting and actual-configuration confirmation. The Lab demo exercises these paths on synthetic data. Still open: bounded failure-driven child variants (the campaign still only reorders declared experiments), Jev, and 100-run operability. The body below records the state at audit time, not the current state.

Scope: `src/research/loop_v1/runner.py`, `src/research/loop_v1/contract.py`, `tests/test_loop_v1.py`, against `src/research/lab_v1/campaign.py`, `src/research/lab_v1/__main__.py` and `tests/test_lab_v1.py`.

Tests: `python -m unittest tests.test_loop_v1 tests.test_lab_v1` gives **32 tests, OK** (31.0 s). Both suites pass, but passing tests do not cover the lost interfaces.

## Verdict

| Capability | Status | Short reason |
| --- | --- | --- |
| Whetstone-to-Temper prediction handoff | **LOST** | Lab Temper reads a precomputed signal column; no Whetstone result is used. |
| Per-fold hyperparameter optimisation | **LOST** | Lab has no tuning call, no per-fold parameters, no tuning artifact. |
| Return-series construction | **LOST** | Lab never builds the Temper return matrix. |
| Artifact verification | **PARTIAL** | Lab verifies the plan hash, ledger count and confirmation record, but not stage result hashes, specs, handoff or tuning. |
| Failure-driven next experiment | **LOST** | Lab reorders declared experiments; it does not create child variants from a failure. |
| Armoury memory | **LOST/DISCONNECTED** | Lab has a read-only memory module, but the campaign never writes or reads it. |
| PBO matrix and screen | **LOST** | Lab has no PBO call, matrix, hash or screen. |
| Cost sensitivity | **LOST** | Lab uses one declared cost per experiment. |
| Complete trial accounting | **PARTIAL** | Stage runs are counted; tuning candidates, cost variants and PBO configurations are not. |
| Actual-configuration confirmation | **LOST** | Confirmation reruns only Temper on a precomputed signal. |
| Jev | **ABSENT** | Lab has no Jev path. Loop had only the offline navigation baseline. This is a new design requirement, not a Loop regression. |

## 1. Whetstone-to-Temper handoff: LOST

**Loop behavior.** `_handoff()` (`loop_v1/runner.py:177`) reads the market prices, maps each Whetstone out-of-sample prediction to the next available date, carries the active signal only within `max_signal_age_days`, writes a causal `handoff.csv` with `available_at`, and validates the resulting Temper spec. The call is at `runner.py:466`. It records `handoff_rows` and `handoff_sha256` in the experiment record (`runner.py:492`) and verifies both later (`runner.py:624`).

**Lab behavior.** `run()` resolves a stage spec by replacing only its dataset block (`lab_v1/campaign.py:138`). The Temper variable is the spec's precomputed `signal` column. The demo defines `temper(..., "signal", ...)` and `temper(..., "signal_rev", ...)` (`lab_v1/__main__.py:108-112`). The campaign never reads `whetstone["analysis"]["predictions"]`. The Whetstone and Temper stages are independent checks of the same fixed column.

**Consequence.** The predictive model has no causal path into the portfolio. A Whetstone pass and a Temper pass can describe different signals. The Loop's central scientific claim is absent.

## 2. Per-fold hyperparameter optimisation: LOST

**Loop behavior.** For a declared `tune` grid, `TUNE.tune()` selects parameters on an inner time split of each outer training window (`runner.py:424`). The result is written as `tuning.json`, the chosen parameters become `per_fold`, and every candidate is counted in `trials` (`runner.py:426`). `whetstone_v1/tuning.py` records `outer_test_used: false`.

**Lab behavior.** The campaign imports only dataset, ledger and policy (`lab_v1/campaign.py:19-22`). It runs the Whetstone spec exactly as written (`campaign.py:195`). A spec may already contain `per_fold`, but the Lab does not choose it, write a tuning artifact or count its candidates.

**Consequence.** The pilot cannot claim training-only tuning, and the multiple-testing count excludes every tuning candidate.

## 3. Return-series construction and PBO: LOST

**Loop behavior.** `_matrix()` (`runner.py:258`) collects `analysis.daily_returns` from every completed Temper result, aligns the common dates, keeps a block-divisible tail and writes `pbo/returns.csv`. `P.compute()` then produces the PBO result, matrix hash and screen (`runner.py:538-555`). The matrix is verified at `runner.py:650`.

**Lab behavior.** The campaign stores a Temper classification and result hash. It never reads `analysis.daily_returns`, never builds a matrix and never calls `temper_v1.pbo`. The summary has no PBO field.

**Consequence.** Lab has no selection-overfitting diagnostic. The raw return series still exist inside each `result.json`, so restoration is possible without rerunning Temper.

## 4. Artifact verification: PARTIAL

**Loop behavior.** `_verify_summary()` (`runner.py:596`) re-validates the manifest, plan, approval and summary; every stage result body hash; every tuning artifact; every handoff byte count and hash; the PBO matrix hash; and the event-chain final record (`runner.py:596-657`).

**Lab behavior.** `status()` (`lab_v1/campaign.py:330`) checks that the ledger count matches the summary, that `plan.json` hashes to the summary plan, and that `confirmation.json` exists. It does not open any stage `result.json`, any resolved `spec.json`, the handoff (there is none), or the confirmation result.

**Reproduced.** I ran the demo, changed `work/EXP-A/crucible/result.json` from `SUPPORTED_ASSOCIATION` to `NO_SUPPORTED_ASSOCIATION`, and called `status()`. Result: `VERIFIED`. The summary still carried the original result hash `ea449fe8...`. This is a real integrity gap, not a theoretical one.

**Consequence.** A campaign can be reported VERIFIED after its scientific evidence changes.

## 5. Failure-driven next experiment: LOST

**Loop behavior.** Each seed has declared `model_variants`, `portfolio_variants` and `costs_variants`. A Whetstone failure moves to the next model variant; a Temper failure moves to the next cost, then portfolio, then model (`runner.py:493-530`). The next experiment gets a child id, `parent`, `generation`, variant indices, `generated_from` and a `next_rule` (`runner.py:375-381`). The failure record names the next rule.

**Lab behavior.** `ADAPTIVE_UCB1` reorders only the declared experiments (`lab_v1/policy.py`). It cannot create a child, choose a model variant or change a cost level. The ledger has no `parent`, `generation`, variant index or next-rule field.

**Consequence.** Lab has adaptive ordering, not adaptive experimentation. A failed configuration does not produce the next bounded configuration.

## 6. Armoury memory: LOST/DISCONNECTED

**Loop behavior.** `_armoury()` (`runner.py:246`) appends every Crucible, Whetstone and Temper result to `armoury.jsonl`. Before each experiment, the loop reads `A.Memory(...).brief(...)` and records `prior_failures` (`runner.py:383`). This is the active cross-experiment memory.

**Lab behavior.** `lab_v1/memory.py` can read JSONL records with a `hypothesis_id` and a `fingerprint`, and can rank failures. The campaign never imports it and never writes an Armoury entry. The Lab ledger records use `experiment_id`, not `hypothesis_id`, so `memory.load()` skips them. Scout accepts a memory brief argument, but no campaign or CLI path builds one from an Armoury root.

**Consequence.** Memory is a library, not a feedback loop. No result informs a later experiment.

## 7. Trial accounting and cost sensitivity: PARTIAL/LOST

**Loop behavior.** `trials` counts tuning candidates (`runner.py:426`), and the Temper spec receives `trials = max(declared, trials)` (`runner.py:472`). Cost variants are declared and each failed cost level becomes a new experiment.

**Lab behavior.** The ledger counts one record per executed stage. It does not count tuning candidates, cost levels or PBO configurations. Each experiment has one cost block in its Temper spec.

**Consequence.** The campaign's multiple-testing count is too small, and it cannot show whether a result survives a higher cost.

## 8. Confirmation of the actual configuration: LOST

**Lab behavior.** Confirmation reads the candidate experiment's Temper spec, swaps in the confirmation panel and reruns Temper (`campaign.py:244-253`). It does not rerun Whetstone, does not rebuild the handoff and does not retrain the selected model. The signal remains the precomputed column from the original data.

**Consequence.** The confirmation tests a signal history, not the selected research configuration. It cannot answer whether the model and signal construction still work on later data.

## Recommended restoration order

1. **Restore the handoff and actual-configuration confirmation.** Add one handoff module used by both the selection run and confirmation. It must map Whetstone predictions to next-date signals, write `available_at`, enforce signal age, record hash and row count, and rebuild the signal from a Whetstone run on the confirmation panel before Temper. This is the highest scientific priority.
2. **Restore per-fold tuning.** Use `whetstone_v1.tuning.tune()` per experiment, write `tuning.json`, put `per_fold` into the Whetstone spec, and count every candidate as a trial.
3. **Restore full artifact verification.** Extend `status()` to re-derive every stage result hash and body, every resolved spec hash, the handoff hash and rows, the tuning artifact, the confirmation result hash and the plan-bound source specs. Add the tamper test that currently reproduces `VERIFIED`.
4. **Restore bounded failure-driven variants.** Declare model, portfolio and cost variants per seed. On a Whetstone failure choose the next model; on a Temper failure choose the next cost, then portfolio, then model. Record `parent`, `generation`, variant indices and `next_rule`. Keep the policy as an ordering layer, not a replacement for this.
5. **Restore Armoury writes and reads.** Append every stage result through `armoury_v1.memory.from_result`; read a prior brief before each experiment; carry `prior_failures` into the record. Use the Armoury schema, not a second memory format.
6. **Restore grouped PBO and cost sensitivity.** Build one return matrix per fixed `(portfolio, costs)` group from Temper `daily_returns`; refuse a mixed group; run each cost level as a counted configuration; bind the matrix hash and screen. A group with fewer than two distinct signals reports `NOT_COMPUTED`, never a fabricated PBO.
7. **Complete trial accounting.** Count stage runs, tuning candidates, cost variants and PBO configurations in one declared total. State which counts enter DSR and which enter PBO.
8. **Then add the new pilot requirements.** Campaign index, review tiers and Battle freeze are not Loop regressions. Add them after the scientific chain is restored, so they index meaningful evidence.

## Tests and limits

- The Loop and Lab suites pass: 32 tests, OK.
- The tamper check is reproduced: changing a stage result still yields `VERIFIED`.
- This audit did not exercise a real dataset, a provider, a model call, Jev, Battle or the 10-experiment pilot.
- The Lab demo is synthetic, so every restored path still needs a fixture test and later a real-data pilot.

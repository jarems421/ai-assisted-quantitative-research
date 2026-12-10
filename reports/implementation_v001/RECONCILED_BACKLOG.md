# Reconciled implementation backlog

**2026-12-09. Baseline `1d3b8f0`. Status of the research review's P0/P1 items after this implementation.**

## Resolved by the concurrent hardening agent

| Item | Status | Evidence |
| --- | --- | --- |
| Per-fold hyperparameter selection | DONE | `whetstone_v1/tuning.py`; commit `1d3b8f0`; tests |
| Loop status re-hashes stage, tuning, handoff and PBO evidence | DONE | `loop_v1/runner.py`; commit `1d3b8f0` |
| Subprocess-free runtime label | DONE | `artifact_v1/runtime.py`; stage runners |
| `artifact_v1` shared runtime adoption | PARTIAL | Runtime label adopted; local strict-JSON and create-once helpers remain in the three runners |

## Implemented in this change

| Item | Status | Where |
| --- | --- | --- |
| B-01 dataset registry and PIT metadata | PARTIAL | `lab_v1/dataset.py`; infrastructure complete, real panel blocked |
| B-02 deterministic builder and quality gates | PARTIAL | Duplicate, future, non-finite, price, tamper; delisting/restatement fixtures outstanding |
| B-05 deflated Sharpe formula | DONE | `temper_v1/engine.py`; golden test |
| B-07 complete trial ledger | PARTIAL | `lab_v1/ledger.py`; lab campaigns complete including confirmation, legacy loop partial |
| B-08 untouched confirmation period | DONE | `lab_v1/campaign.py`; demo `CONFIRMED` |
| B-11 two-stage Scout | DONE | `lab_v1/scout.py`; prompts, ingest, measurement refusal |
| B-13 two-rater evaluation | PARTIAL | `cohen_kappa`, `evaluate`; no human scores |
| B-14 typed memory and query | DONE | `lab_v1/memory.py`; query, brief, duplicates |
| B-15 remove Jev from the campaign path | DONE | Lab campaign has no Jev; legacy loop unchanged |
| B-16 one command surface | PARTIAL | `python -m src.research.lab_v1`; legacy entry points remain |
| Adaptive declared-order selection wired to the ledger | DONE | `policy.py` + `campaign.py`; demo order changes after EXP-A, test asserts it |
| B-18 campaign pre-registration | DONE | `plan_sha256` binds dataset, specs, policy, rules |
| B-04 HAC guard | PARTIAL | PANEL + HAC refused; fixed effects still absent |
| B-10 fixed cost stress | PARTIAL | Lab uses fixed declared costs; no adaptive ladder; stress levels not automated |

## Outstanding P0

| Item | Why it matters | Next step |
| --- | --- | --- |
| B-01 licensed PIT panel | No real market claim without it | Owner access decision; register one vendor extract |
| B-03 purge by target horizon | Overlapping labels can leak | Add `target_horizon_days` to Whetstone; drop crossing training labels |
| B-06 PBO grouped by policy | The current matrix mixes incomparable columns | Build one matrix per `(portfolio, costs)`; refuse a mixed input |
| B-09 strong baseline | The training mean is a weak test | Add a one-feature linear or previous-target baseline |
| B-10 cost stress | One cost level invites a cost assumption | Run base, 2x, 3x and record each as a trial |
| R-15 run index | 100 runs need one status view | Derived `status --all` |
| R-16 review tiering | M blocks standard factor studies | Declare a tier per hypothesis before results |
| R-18 forward link | No prospective evidence yet | Freeze strategy state, not one scalar |

## Deliberately deferred

CPCV, factor risk models, portfolio optimisers, neural networks, reinforcement learning, multi-agent ideation, graph operators and a full workflow server. The policy, memory and Scout interfaces leave room for them without making them prerequisites.

## Long-term capability preserved

- **Adaptive experimentation**: `policy.order()` is the stable extension point. `ADAPTIVE_UCB1` is a first implementation, not the ceiling. It now reads experiment family and `PASS`/`FAIL` outcomes from the ledger and re-prioritises declared work between experiments; the demo order changes from declaration order to EXP-A → EXP-C → EXP-B. A bandit, Bayesian optimiser or model-guided selector can replace it without changing the campaign contract. A policy may reorder only declared work.
- **Jev**: `memory.query()` and `memory.brief()` are the read interface a future Jev can use. Jev is not deleted and not made a decision maker.
- **Generation experiments**: `scout.plan_prompts()` and `scout.ingest()` accept any provider's output. Single-model, multi-agent and retrieval designs can be compared on the same measurement-ready endpoint.
- **Knowledge accumulation**: every campaign writes a typed ledger and a stable hypothesis fingerprint, so later retrieval can compare attempts across campaigns.

# Operational integration V001: one Research OS, its real links and its limits

**2026-12-10. INTEGRATED OFFLINE IMPLEMENTATION. NO REAL DATA, PROVIDER CALL, ORDER OR SCIENTIFIC AUTHORITY.**

This document describes the integrated tree on branch `development/operational-v1`. It is the operating reference. It records what connects to what, which links are only library calls, and which scientific claims the code can and cannot support.

## 1. One lifecycle, one conductor

The intended lifecycle is:

```text
question -> Scout cards -> measurement review -> investigation handoff
         -> Lab campaign (Crucible -> Whetstone -> Temper, tuning, cost stress)
         -> grouped PBO -> final deflated evaluation -> confirmation
         -> Battle forecast freeze -> prospective observation -> memory
         -> next question
```

`src/research/lab_v1/` is the only campaign conductor. Search V001, Pipeline V001 and Loop V001 remain as historical, stricter predecessors. They are not removed, and they are not extended. A new campaign uses the Lab path. The legacy paths are kept so old artifacts still verify.

The one owner approval is the campaign `plan_sha256`. It binds the dataset bytes, every stage spec hash, the review tier, the policy, the budgets, the maximum PBO, the confirmation procedure and range, the optional investigation handoff and the optional memory root. `run` refuses any other hash.

## 2. Component commands

| Component | Command | Purpose |
| --- | --- | --- |
| Lab | `python -m src.research.lab_v1 check\|run\|status\|report\|index\|ledger\|memory\|doctor\|demo` | Campaign preparation, execution, verification and the one run index |
| Lab evidence | `python -m src.research.lab_v1 pit-build\|pit-verify\|pit-slice\|investigation\|investigation-verify\|evidence-plan\|pit-demo` | Point-in-time dataset, quality report, custody, handoff and source plan |
| Intelligence | `python -m src.research.intelligence_v1 brief\|diagnose\|protocol\|providers\|taxonomy\|check\|demo` | Memory brief, Jev diagnosis, blinded evaluation protocol |
| Battle | `python -m src.research.battle_v1 plan\|paper\|monitor\|score\|export\|feedback\|validate` | Prospective forecast, paper accounting, monitoring and scoring |
| Crucible | `python -m src.research.crucible_v1 plan\|run\|verify\|demo` | One frozen investigation |
| Whetstone | `python -m src.research.whetstone_v1 plan\|run\|verify\|demo` | Walk-forward predictive evaluation |
| Temper | `python -m src.research.temper_v1 plan\|run\|verify\|demo` | Cost-aware portfolio backtest |
| PBO | `python -m src.research.temper_v1.pbo` | Selection-overfitting diagnostic over a return matrix |

No command in this list acquires data, calls a model, opens a credential, places an order or approves a study.

## 3. Real connections

These edges are implemented and exercised by tests or the synthetic demos.

| From | To | Mechanism |
| --- | --- | --- |
| Point-in-time builder | Lab campaign | Verified `LAB_DATASET_V002` manifest, hash and fixture check in `campaign._validate` |
| Investigation handoff | Lab campaign | Optional `handoff` in the campaign manifest; `investigation.verify`, `READY_FOR_LAB`, dataset hash equality and the handoff hash are required and bound in the plan |
| Crucible result | Whetstone | Lab runs Crucible first; a failed association stops the experiment |
| Whetstone predictions | Temper signal | `lab_v1/handoff.py` maps out-of-sample predictions to the next available date, writes `available_at`, enforces maximum signal age and hashes the CSV |
| Temper daily returns | Grouped PBO | `campaign._build_pbo` groups completed base-cost variants by identical portfolio and cost rules |
| PBO group | Candidate eligibility | A candidate needs its own group `PASS`; `_pbo_screen` requires every candidate group to pass |
| Selection ledger | Final deflated Sharpe | The final evaluation is rerun with the full selection-family trial count and the family's cross-trial Sharpe dispersion |
| Confirmed candidate | Battle forecast | Optional `rules.battle` freezes one scalar forecast in the Battle ledger after `CONFIRMED` |
| Campaign results | Armoury | Every stage result is appended with a hypothesis fingerprint |
| Armoury root | Next experiment | Optional `memory.root`; `_prior` reads the brief and records its hash and source |
| Campaign ledger | Intelligence index | `Index.from_paths` reads campaign ledger rows with a nested classification and skips unmappable tuning rows |
| Memory brief | Scout `FORGE_M` | The brief hash is recomputed from the brief body; a forged hash is refused |
| Battle feedback | Armoury and Jev packet | `feedback` writes `SYSTEM_DERIVED` entries and a discrepancy packet |

## 4. Links that are not operational

These are honest gaps. They are not hidden by the demos.

1. **Scout generation is not called by the Lab.** `intelligence_v1/lifecycle.declaration()` produces a campaign-shaped experiment, and the campaign validator accepts it, but there is no single command that runs generation, criticism, refinement and then the campaign. The owner or an orchestration script must pass the declaration. No provider is called.
2. **Jev has no automatic consumer.** A diagnosis can be requested and recorded, and Battle writes a discrepancy packet, but nothing reads that packet into the next campaign automatically. Memory accepts a proposal only through an explicit call.
3. **Battle V002 is not linked to a Lab strategy state.** The Lab freezes one scalar `BATTLE_FORECAST_V001`. Battle V002 scoring, paper accounting and monitoring require a `STRATEGY` record that the Lab does not create. The scalar freeze is one-way.
4. **No automatic failure-driven child experiment.** `ADAPTIVE_UCB1` reorders declared experiments. It does not create a child variant. The Loop V001 path had that, and it is not restored in the Lab.
5. **No real point-in-time panel.** Every campaign result in this tree is `SYNTHETIC` or declared `RETROSPECTIVE`. No vendor panel, licence or institutional access exists.
6. **No human ratings.** The blinded evaluation harness has no labels. Every result is `NOT_RUN` or descriptive.
7. **The 100-experiment path is not demonstrated end to end.** `index` scans Lab roots and reports status, but no 100-experiment campaign has run.

## 5. Scientific rules enforced in code

- **Point-in-time clocks.** Observation, availability, ingestion and target realisation stay separate. A future `available_at`, an ingestion earlier than availability, or a row available after its decision date is refused. A target is blank until its horizon closes.
- **Manifest identity.** `pit-verify` re-derives the panel from retained inputs and re-checks the spec, fixture, source, licence, universe, policy, defect list and version. A manifest that disagrees with its hashed spec is refused. This is identity, not provenance: a caller who rewrites both files and recomputes the hash can change a label. Real data needs custody.
- **Slice custody.** A slice keeps the parent hash and now copies and verifies the parent's custody record. Its readiness follows the parent's quality. A failed parent blocks the handoff.
- **Target-horizon purge.** Outer training rows whose target reaches the test start are removed. Inner tuning applies the same purge before its own split. Confirmation folds use `embargo + horizon + 1`.
- **Training-only tuning.** Each outer fold selects its own parameters from an inner time split. The outer test is never used. `outer_test_used` is false.
- **Grouped PBO.** Groups contain completed base-cost variants with identical portfolio and cost rules, including failed variants. A group with fewer than two distinct strategies reports `NOT_COMPUTED`. A candidate cannot borrow another group's pass.
- **Trial accounting.** The final candidate is rerun with the count and the dispersion of one declared selection family: the distinct base Temper configurations. The count and the dispersion describe the same strategies, are fixed before any final evaluation, and cannot change with candidate order. Cost stress, tuning candidates and stage runs are counted and reported separately. See `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md`.
- **Deflated Sharpe basis.** The final evaluation uses the cross-trial Sharpe dispersion of its comparable family. The null-estimator approximation is recorded but cannot make a candidate eligible. The demo's first version passed only on the approximation; with the declared dispersion its DSR fell from 0.999 to 0.61 and it was correctly refused.
- **Confirmation independence.** The confirmation dataset is fixed before the run, starts after the selection range, is written once and is retuned per fold on its own training rows. A candidate is confirmed once, in declared order among eligible candidates.
- **Point-in-time confirmation.** The selection spec's global decision time is replaced by the confirmation range end, otherwise every later row would be filtered out. Each confirmation fold still binds to its own test start.
- **Forward freeze.** A forecast cannot be frozen after its own `as_of`. A Battle link fault never rewrites a completed confirmation.

## 6. One campaign, step by step

```sh
# 1. Build or verify the panel.
python -m src.research.lab_v1 pit-verify --manifest data/panel/manifest.json

# 2. Build the handoff (optional but recommended for any real study).
python -m src.research.lab_v1 investigation --request request.json --out handoff

# 3. Prepare the campaign. The manifest may name `handoff` and `memory`.
python -m src.research.lab_v1 check --manifest campaign.json

# 4. The owner reads the plan and approves the exact hash.
python -m src.research.lab_v1 run --manifest campaign.json --out runs/001 \
  --owner "OWNER NAME" --confirm <plan_sha256>

# 5. Verify and report.
python -m src.research.lab_v1 status --out runs/001
python -m src.research.lab_v1 report --out runs/001

# 6. Index many runs.
python -m src.research.lab_v1 index --root runs
```

## 7. Windows and Linux

- The code uses only the Python standard library plus the pinned scientific stack.
- The offline guard runs on both platforms. On Windows with a host user-site package such as `glcontext`, the exact command `python -m src.research.offline_checks` reports `ForbiddenOperation` for the user-site entry point. `python -s` disables only that user site. The clean run has zero violations. CI runners do not have the package.
- Paths in plans are relative. A campaign tree can be copied and re-verified on the other platform. Absolute paths appear only inside per-run stage plans and are re-derived.

## 8. What this system can demonstrate

It can demonstrate that a declared synthetic or retrospective chain is reproducible, fully counted, leak-checked by construction and self-verifying. It can demonstrate refusal: a weak strategy, a failed PBO screen, an unready handoff, a changed artifact, a relabelled dataset and an exhausted budget are all recorded and stop the chain.

It cannot demonstrate a market edge, a forecast, an investable strategy, a licence, an institutional data right, a human judgment or a live prospective result. No output in this branch is evidence of financial effectiveness.

# Ten-experiment pilot protocol V001

**2026-12-10. PROTOCOL ONLY. NO DATA, PROVIDER, ORDER OR APPROVAL IS GRANTED BY THIS DOCUMENT.**

This is the exact protocol for the first real 10-experiment pilot on the integrated Lab path. It is a plan, not an authorisation. The owner must separately obtain the data, the licence and the spend, and must approve the final `plan_sha256`.

## 1. Preconditions

All eight must hold before `check` is run on real data.

| # | Condition | Evidence |
| --- | --- | --- |
| 1 | A point-in-time panel with delisted names and as-reported fundamentals exists | `LAB_DATASET_V002` manifest with `quality_status` PASS or WARN and a named licence |
| 2 | The owner has the right to use it for research | Licence record and, for a licensed vendor, a `QUARRY_DATASET_CUSTODY_V001` record |
| 3 | The confirmation period is later and disjoint | A separate verified panel, created before the run |
| 4 | Ten hypotheses are declared before any result | `LAB_CAMPAIGN_V002` manifest with ten experiments and a declared `comparison_family` for each |
| 5 | Three stage specs exist per hypothesis | Crucible, Whetstone and Temper specs, each dataset-bound. Whetstone declares `HAC` or `BLOCK_BOOTSTRAP` and an explicit baseline; Temper declares `hold_mode: DRIFT` |
| 6 | Cost and portfolio rules are declared, not selected after results | One Temper template per comparison family, with declared cost multipliers |
| 7 | One named owner approves the plan | Typed `plan_sha256` at `run` |
| 8 | No live provider, order or capital authority is requested | The campaign path has none |

If any condition fails, stop. A synthetic pass is not a substitute.

## 2. Design

- **Selection window.** At least 1,000 trading days before the confirmation period.
- **Confirmation window.** At least 250 trading days after the selection range ends, untouched until confirmation.
- **Experiments.** Ten, in at least three declared economic families. Each experiment declares a `comparison_family`. A comparison family holds the portfolio and cost policy fixed and needs at least two strategies; a family with one strategy cannot compute PBO and cannot produce an eligible candidate.
- **Review tiers.** `HIGH` for any hypothesis with a material economic claim; `STANDARD` otherwise. The tier is declared before results.
- **Claim grade.** The ten-experiment pilot is `EXPLORATORY`. It can produce `EXPLORATORY_CONFIRMED`, never `CONFIRMED`. A `CONFIRMATORY` grade needs a bound Level A packet, a power of at least 0.8 at the declared MDE, at least 36 IC periods and a one-use confirmation. The MDE and the error-control rule are declared in the plan hash.
- **Inference.** `HAC` with lags at least `target_horizon_days - 1`, or a block bootstrap with blocks at least the horizon. At least 24 IC periods; below that the result is unresolved.
- **Budget.** `max_stage_runs` is sized from the reservation printed by `check`, not guessed. A ten-experiment plan with three cost levels and one confirmation reserves 64 stage runs before tuning. The optional `max_model_fits`, `max_tuning_configurations` and `max_cost_stress_runs` ceilings are declared in the same plan hash.
- **Selection policy.** `FIXED` for the first pilot. `ADAPTIVE_UCB1` is allowed only after its reordering has been shown not to change the candidate set in a synthetic rehearsal.
- **Costs.** A base level and at least one higher multiplier. The base level enters the comparable PBO group; higher levels are counted trials.
- **Tuning.** A declared grid per experiment. Every outer fold selects its own parameters on its inner training split.
- **Maximum PBO.** Declared before the run, normally 0.5.
- **Confirmation procedure.** `RETUNE_EACH_CONFIRMATION_FOLD`, `FIRST_ELIGIBLE_IN_DECLARED_ORDER`.

## 3. Execution

```sh
python -m src.research.lab_v1 pit-verify --manifest data/panel/manifest.json
python -m src.research.lab_v1 investigation --request pilot/request.json --out pilot/handoff
python -m src.research.lab_v1 check --manifest pilot/campaign.json
# Owner reads the printed plan and types the exact hash.
python -m src.research.lab_v1 run --manifest pilot/campaign.json --out runs/pilot-001 \
  --owner "OWNER NAME" --confirm <plan_sha256>
python -m src.research.lab_v1 status --out runs/pilot-001
python -m src.research.lab_v1 report --out runs/pilot-001
```

`run` is create-once. A crash is reconciled by hand; the lock is never removed blindly. A changed dataset, spec, handoff or confirmation manifest is refused.

## 4. Acceptance of the pilot

The pilot is **complete** when all ten experiments have a terminal record and `status` returns `VERIFIED`.

The pilot is **scientifically interpretable** only when:

1. the dataset and its custody record verify;
2. every executed stage and tuning candidate is in the ledger;
3. every candidate has its own PBO group screen;
4. the final trial count is the declared selection-family count, and the dispersion comes from the same strategies;
5. the final DSR basis is `DECLARED_TRIAL_DISPERSION` or `SINGLE_TRIAL_NO_DEFLATION`;
6. the confirmation record is present, bound, and labelled by the declared claim grade;
7. the report labels every result as association or simulation.

A candidate confirmed at the exploratory grade is a candidate for further prospective work. It is not a confirmatory result, an edge, a forecast or an order.

## 5. Stop rules

Stop and report, without retrying:

- a dataset or custody mismatch;
- a handoff that is not `READY_FOR_LAB`;
- a missing or changed confirmation manifest;
- an artifact that fails `status`;
- a budget exhaustion (`STAGE_BUDGET`);
- a PBO screen `FAIL` or `NOT_COMPUTED` for a candidate group;
- a confirmation `REJECTED`.

A stop is a result. It is recorded in the ledger and the report.

## 6. After the pilot

Only after a verified pilot may the owner consider a 100-experiment campaign. That campaign needs a run index review, a tier-specific review record, a real Battle strategy state and a defined memory query. None of those is demonstrated at 100-run scale in this branch.

## 7. Costs and effort

The campaign itself has no provider cost. Real costs are the data licence, storage and the owner's review time. The owner should record the licence cost, the number of analyst hours and the storage location in the custody record. A paid vendor extract must not be committed to the repository.

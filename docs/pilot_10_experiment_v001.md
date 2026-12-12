# Ten-experiment pilot protocol V003

**2026-12-12. PROTOCOL ONLY. NO DATA, LICENCE, PROVIDER, ORDER OR APPROVAL IS GRANTED BY THIS DOCUMENT.**

This is the exact protocol for the first real ten-experiment pilot on the integrated
Lab path. It is a plan, not an authorisation. The owner must separately obtain the
data and the licence, and must approve the final `plan_sha256`.

> **Amendment 2026-12-12: comparison-family floor.** The original text said a
> comparison family needs at least two strategies. Two is the arithmetic minimum
> for a PBO split, but it is too thin to support a confirmation. This revision
> adds a new preflight floor: every non-synthetic comparison family in a fresh
> full plan needs at least five base configurations. The earlier validator did
> not require that. The ten hypotheses must map into comparison families of at
> least five each; with ten experiments, that means 5+5. Five is a design floor,
> not a power guarantee: it removes a known structural failure, but ten experiments
> still cannot support a strong familywise claim. The three
> economic families can be represented across those two comparison families. The
> earlier two-strategy sentence is retained below as the PBO computation floor so
> the change is visible, not silently rewritten.

The protocol uses the current `LAB_INIT_PLAN_V001` scaffold and the programme
journal. A campaign built from a validated V002 handoff uses `LAB_CAMPAIGN_V003`;
a campaign built with `init` uses `LAB_CAMPAIGN_V002`. Both carry the programme
block, the plan hash and the same stage contracts.

## 1. Preconditions

All eight must hold before `check` is run on real data.

| # | Condition | Evidence |
| --- | --- | --- |
| 1 | A point-in-time panel with delisted names and as-reported fundamentals exists | `LAB_DATASET_V002` manifest with `quality_status` PASS or WARN and a named licence |
| 2 | The owner has the right to use it for research | Licence record and, for a licensed vendor, a `QUARRY_DATASET_CUSTODY_V001` record |
| 3 | The confirmation period is later and disjoint | A separate verified panel, created before the run |
| 4 | A research programme exists before the plan | `programme --action init` with one owner, question and claim grade |
| 5 | Ten hypotheses are declared before any result | One `LAB_INIT_PLAN_V001` plan with ten experiments; every `comparison_family` holds at least five strategies (5+5 for ten) |
| 6 | Every hypothesis names its design before the run | `direction`, `design`, `estimator`, `controls`, `time`, `entity`, `cluster`, `covariance`, `hac_lags`, `placebo`, `power`, `statement`, `falsifier`, `outcome` and `filters`, as applicable |
| 7 | One named owner approves the plan | Typed `plan_sha256` at `run` |
| 8 | No live provider, order or capital authority is requested | The campaign path has none |

If any condition fails, stop. A synthetic pass is not a substitute.

## 2. Design

- **Selection window.** At least 1,000 trading days before the confirmation period.
- **Confirmation window.** At least 250 trading days after the selection range ends,
  untouched until confirmation.
- **Experiments.** Ten, in at least three declared economic families. Each experiment
  declares a `comparison_family`. A comparison family holds the portfolio and cost
  policy fixed. A family with one strategy cannot compute PBO. The PBO computation
  floor is two strategies, but the confirmation floor for this pilot is five. Every
  declared family in the fresh full plan must hold at least five experiments before
  `check`; a resume or adaptive slice is validated against its parent plan, not
  re-counted as a new 5+5 plan. Map the ten
  into two 5-strategy comparison families. The three economic families may be
  represented across those two comparison families. A 4/3/3 comparison split is
  refused as `PBO_GROUP_UNDERFILLED` before any stage runs.
- **Direction and falsifier.** Each hypothesis declares a sign and a falsifier.
  A contradicted sign is `DIRECTION_CONTRADICTED`, not a falsified mechanism.
  `MECHANISM_FALSIFIED` needs a recorded `falsifier_observed`.
- **Design compatibility.** `TIME_SERIES` needs a time column. `PANEL` needs an
  entity; its cluster defaults to the entity. `DIFF_IN_MEANS` needs classical or
  robust covariance. `LOGIT` refuses clustered covariance. `HAC` needs time and a
  positive lag count. The compiler refuses an incompatible combination before it
  writes a spec.
- **Review tiers.** `HIGH` for any hypothesis with a material economic claim;
  `STANDARD` otherwise. The tier is declared before results.
- **Claim grade.** The ten-experiment pilot is `EXPLORATORY`. It can produce
  `EXPLORATORY_CONFIRMED`, never `CONFIRMED`. A `CONFIRMATORY` grade needs a bound
  Level A packet, a power of at least 0.8 at the declared MDE, at least 36 IC
  periods and a one-use confirmation. The MDE and the error-control rule are
  declared in the plan hash.
- **Inference.** `EWC` with its 36-period floor, or `HAC` with lags at least
  `target_horizon_days - 1`, or a block bootstrap with blocks at least the horizon.
  A frozen V001 result is never reinterpreted.
- **Budget.** `max_stage_runs` is sized from the reservation printed by `check`, not
  guessed. A ten-experiment plan with three cost levels and one confirmation
  reserves 64 stage runs before tuning. The optional `max_model_fits`,
  `max_tuning_configurations` and `max_cost_stress_runs` ceilings are declared in
  the same plan hash.
- **Selection policy.** `FIXED` for the first pilot. `ADAPTIVE_UCB1` is allowed
  only after its reordering has been shown not to change the candidate set in a
  synthetic rehearsal.
- **Costs.** A base level and at least one higher multiplier. The base level enters
  the comparable PBO group; higher levels are counted trials.
- **Tuning.** A declared grid per experiment. Every outer fold selects its own
  parameters on its inner training split.
- **Maximum PBO.** Declared before the run, normally 0.5.
- **Confirmation procedure.** `RETUNE_EACH_CONFIRMATION_FOLD`,
  `FIRST_ELIGIBLE_IN_DECLARED_ORDER`.

## 3. Execution

The seven-command path is the direct scaffold. The handoff path is optional when a
validated Scout handoff exists.

```sh
python -m src.research.lab_v1 programme --root pilot/programme --action init \
  --id PROG-PILOT-001 --owner "OWNER NAME" --question "PILOT QUESTION" \
  --claim-grade EXPLORATORY
python -m src.research.lab_v1 init --plan pilot/plan.json --out pilot/run
python -m src.research.lab_v1 check --manifest pilot/run/campaign.json
# Owner reads the printed plan and types the exact hash.
python -m src.research.lab_v1 run --manifest pilot/run/campaign.json --out runs/pilot-001 \
  --owner "OWNER NAME" --confirm <plan_sha256>
python -m src.research.lab_v1 status --out runs/pilot-001
python -m src.research.lab_v1 report --out runs/pilot-001
```

Handoff path, when `handoff-v2` and `campaign-from-handoff` are used:

```sh
python -m src.research.lab_v1 handoff-v2 --objective-sha256 <hash> --lane FORGE_MEASURE \
  --batch-id B-001 --provider provider.json --cards cards.json --out pilot/handoff.json
python -m src.research.lab_v1 campaign-from-handoff --handoff pilot/handoff.json \
  --out pilot/campaign --campaign-id PILOT-001 --question "PILOT QUESTION" \
  --dataset pilot/panel/manifest.json --dataset-sha256 <hash> \
  --specs specs.json --rules rules.json --programme-id PROG-PILOT-001 \
  --programme-root pilot/programme
```

The plan's `programme.root` is resolved relative to the `--out` folder, not the
plan folder. For the layout above, declare `"root": "../programme"`.

`init` writes the three stage specs, the rules copy and a programme-bound campaign,
then calls `check`. For this non-synthetic pilot, the generated Whetstone V002
spec uses `point_in_time.mode = ENFORCED` and requires an `available_at` column;
a panel without usable availability evidence is refused at the stage. A refused
plan writes no campaign manifest. `run` is create-once.
`programme.resume_run` re-verifies the plan, every result hash and the ledger; it
never repeats a verified investigation. A changed dataset, spec, handoff or
confirmation manifest is refused.

## 4. Adaptation boundary

An adaptive child may follow a failed parent only under a declared programme
authority or with the exact child plan hash. The child changes one dimension and
runs through the same conductor and ledger. Seven dimensions execute on synthetic
evidence: MODEL, COST, PORTFOLIO, POWER, MEASUREMENT, HORIZON and REPLICATION.
POPULATION has compiler support only because the current engine emits no
admissible parent class. Five sample-dependent dimensions need a verified child
dataset that this protocol does not supply:

| Dimension | Pilot evidence needed |
| --- | --- |
| `MODEL` | one declared model to another; parent model must equal `from` |
| `COST` | one cost field, higher only; a cost child may not weaken the assumption |
| `PORTFOLIO` | one declared portfolio field; `hold_mode: DRIFT` stays fixed |
| `HORIZON` | Rebuild the target and Whetstone realisation dates with `lab_v1.dataset.build_forward_target`. Verify the receipt, retain the parent price basis, column mapping and every non-target observation, and cover the parent date range. A longer horizon also requires a later sample end and a new test window starting after the parent range. |
| `POWER` | a verified larger sample and a declared power analysis |
| `POPULATION` | a verified child dataset, declared filters and a materiality basis |
| `MEASUREMENT` | a verified child dataset and a new source or join |
| `REPLICATION` | Require zero observation overlap with the parent and new folds with both training and test dates inside the child range. The synthetic demonstration uses a disjoint date slice. |

No child may use the confirmation panel. `compile` refuses a child dataset that
overlaps an unreleased confirmation exposure. The synthetic suite executes a
replication on a disjoint date slice of the same panel; a real independent sample
is still needed.

## 5. Acceptance of the pilot

The pilot is **complete** when all ten experiments have a terminal record and
`status` returns `VERIFIED`.

The pilot is **scientifically interpretable** only when:

1. the dataset and its custody record verify;
2. every executed stage and tuning candidate is in the ledger;
3. every candidate has its own PBO group screen;
4. the final trial count is the declared selection-family count, and the dispersion
   comes from the same strategies;
5. the final DSR basis is `DECLARED_TRIAL_DISPERSION` or
   `SINGLE_TRIAL_NO_DEFLATION`;
6. the confirmation record is present, bound, and labelled by the declared claim
   grade;
7. the report labels every result as association or simulation.

A plan with any underfilled comparison family is not scientifically interpretable:
its candidates could never pass PBO. Such a plan is stopped at preflight, not run
and then labelled unassessable.

A candidate confirmed at the exploratory grade is a candidate for further
prospective work. It is not a confirmatory result, an edge, a forecast or an order.

## 6. Stop rules

Stop and report, without retrying:

- a dataset or custody mismatch;
- a handoff that is not `READY_FOR_LAB`;
- a missing or changed confirmation manifest;
- an artifact that fails `status`;
- a budget exhaustion (`STAGE_BUDGET`);
- a PBO screen `FAIL` or `NOT_COMPUTED` for a candidate group;
- a comparison family below the declared PBO floor (`PBO_GROUP_UNDERFILLED`);
- a confirmation `REJECTED`.

A stage error without a verified result is an operational failure, not a scientific
diagnosis. It does not authorise an adaptive child.

A stop is a result. It is recorded in the ledger and the report.

## 7. After the pilot

Only after a verified pilot may the owner consider a 100-experiment campaign. That
campaign needs a run index review, a tier-specific review record, a real Battle
strategy state and a defined memory query. None of those is demonstrated at
100-run scale in this branch.

## 8. Costs and effort

The campaign itself has no provider cost. Real costs are the data licence, storage
and the owner's review time. The owner should record the licence cost, the number
of analyst hours and the storage location in the custody record. A paid vendor
extract must not be committed to the repository.

## 9. Evidence status

The code paths above are exercised on synthetic fixtures only. No real dataset,
licence, provider call, human approval or signature exists. A synthetic pass is
software evidence, not market evidence.

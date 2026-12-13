# Phase B calibration proposal V002

Status: **FROZEN AS A PROPOSAL. NOT AUTHORISED. NO RUN STARTED.**

Date: 13 December 2026. Source: review-follow-up commit `75435e9` plus the
audit fixups after it; `READINESS_ASSESSMENT.md` §6 records the exact tested
SHA. This version supersedes `PHASE_B_PROPOSAL_V001.md`. V001 stays unchanged
as history. V002 changes the executable shape, not the scientific restriction.
It does not approve spend, data access, a provider call, a real campaign, a
production default or a Phase B calibration run.

## 1. Why a second version exists

V001 named a study that no repository tool could execute: it had eight worlds,
three arms, coverage truth and a partition split, while the only harness ran six
demo controls through an adaptive campaign. V002 freezes two explicit layers and
names the runner that executes each one. The independent review findings are in
`IMPLEMENTATION_REGISTER.md` rows R1–R3.

The question is unchanged: whether the corrected gate path measures what it
declares. It is not whether a strategy earns money.

In scope: rank-IC prediction, a frozen simple comparator, EWC as a method under
test, the V005 joint claim vocabulary, paired model-minus-comparator IC, the
per-fold parameter receipt and deterministic synthetic EXP999 fixtures.

Out of scope and not implied: economic viability, net return, capacity, borrow,
fills, real data, PIT/vintage evidence, executable returns, PBO/DSR/nomination,
selection or programme independence, adaptive children, Battle, forward
monitoring, causal identification or a market claim.

## 2. Layers, worlds and runner

One runner, `tools/calibrate_isolated.py`, has two layers.

| Layer | Worlds | Path | Estimands |
|---|---|---|---|
| Method | N0, N2, D1, D2 | A pure IC series enters `inference_v2.ewc_mean` or `ewc_t_statistics`, and Whetstone's `_hac_mean(·, 1)` | Raw size of EWC and HAC(1) at T=78; T=39 is a two-day sensitivity |
| Stage | N0-panel, P1, P2, X1 | `whetstone_v1.engine_v2.evaluate` once per arm on the same panel file | Primary size, paired size, joint size, power, all-assignment and conditional coverage, comparator receipt |

N1 is a deterministic invariance test, not a replication block. It uses the
same innovations as N0 and must give an identical IC series. Campaign stage
reachability stays in the repaired `tools/calibrate_campaign.py` as a labelled
integration check. It is not counted in this tranche and makes no claim.

The generator is `src/research/lab_v1/calibration_worlds.py`, version
`CALIBRATION_WORLDS_V001`. The report tool is `tools/calibration_report.py`.
Neither tool reads a real file, a provider, a real outcome or a protected
confirmation panel.

## 3. Arms and fixed order

All arms share predictions, dates, folds, thresholds and panel bytes. Only the
declared policy changes.

| Arm | Comparator | Inference | Reading |
|---|---|---|---|
| R0 reference | Production default `SAME_TEST_RMSE`, chosen on evaluation rows | EWC | Audit reference only. Its paired p is selection-dependent. |
| C1 corrected | `baseline_selection: FIXED`, `primary_baseline: PERSISTENCE` | EWC | Candidate for a calibrated incremental claim inside the admitted domain. |
| L1 lean challenger | As C1 | Whetstone `_hac_mean` with lags 1 | Unvalidated method comparator. It cannot supply a certified truth label. |

`HAC(1)` means the older Whetstone `_hac_mean(ics, 1)` route, not
`inference_v2.hac_fixed_b`, which is never admitted to classification. L1 is
labelled unvalidated in every report.

The stage layer has no campaign selection policy and therefore no adaptive
order. The F3 integration check uses `policy="FIXED"` and records it in its
plan and every row.

## 4. World equations

Each date has `n` entities. Cross-sections are i.i.d. unless stated. Truth is a
separate dict and never enters the panel file.

- **N0** — `x ~ N(0,1)`, `y ~ N(0,1)` independent. True IC 0.
- **N1** — N0 with one common additive date shift to both variables. Rank IC is
  identical to N0.
- **N2** — loadings `β_i, γ_i ~ U(0.2, 1)`. Independent AR(1) 0.5 feature and
  target factors, plus persistent AR(1) 0.5 entity residuals scaled to unit
  variance. True IC 0. Cross-sectional rank dependence is present.
- **P1 parity** — `μ_i ~ N(0,1)` fixed over the panel. `y = a·μ + e`,
  `x = a·μ + u`, with `a = 1`, `u, e ~ N(0,1)` independent. PERSISTENCE predicts
  the entity's last training target, whose distribution is the model proxy's
  distribution, so the expected paired difference is exactly 0. The population
  model IC is the Moran expectation, `6/(π(n+1))·[arcsin ρ + (n−2)·arcsin(ρ/2)]`
  with `ρ = a²/(a²+σ²) = 0.5`. Because one effect vector is fixed for all dates,
  the runner also computes the conditional truth for that assignment by a
  deterministic Monte Carlo over fresh noise. Coverage uses the conditional
  truth; the population value is recorded beside it.
- **P2 incremental** — `y = b₁·x₁ + b₂·x₂ + e`, independent features,
  `b₂/b₁ = 0.5`, no entity effect. PERSISTENCE carries no information. Used for
  power only. Coverage is not claimed because the fitted combination is not the
  oracle.
- **X1 invalid measurement** — a latent `s` drives `y`; the declared feature
  `z` is independent of both. True measured IC 0. The latent mechanism is
  present but unmeasured.
- **D1** — method layer only. IC series AR(1) with φ = 0.6, true mean 0.
- **D2** — method layer only. `X_t = 0.85·X_{t−2} + √(1−0.85²)·e_t`, true mean 0.
  Development stress only. It is the audited lag-two failure and may not be
  used as a challenge case.

Coverage is declared only for P1 and X1. N0 and N2 declare a null size target,
not a coverage target. The independent refit compares the declared fold alpha
and the slope sign, because the frozen engine exposes alpha only. A full
coefficient receipt is a known limit, not a claim. A generator that cannot show
its intended dependence cannot validate a method. `diagnose()` reports realised
rank dependence, entity dependence, IC lag-1 and lag-2 autocorrelation and
shift invariance.

## 5. Seeds and partitions

Seeds are `int(sha256(f"{GENERATOR_VERSION}|{world}|{partition}|{index}")[:8], 16)`.
They are deterministic and partition-disjoint by construction.

| Partition | Share | Rule |
|---|---|---|
| Development | 50% | Debug generators and measure cost. May be inspected freely. |
| Validation | 25% | One frozen evaluation of R0/C1/L1. No policy change after opening. |
| Challenge | 25% | Frozen seed file, one open, never reused. |

The frozen challenge seed list is
`reports/pre_phase_b_corrective/phase_b_challenge_seeds_v001.txt`, 7,300 seeds.
Its SHA-256 is
`ad673cd553878a7d3d1e640eb523fa6701e320f3abff660bbb2bc4993cb29acb`.
For the challenge partition the file line for an index replaces the seed that the
world-specific rule would produce. The file was generated once from the same
hash rule without a world component, and its hash freezes every challenge seed.
A challenge run needs that exact file, a supplied validation-report hash and an
unused output path. The runner writes a one-open marker beside the output only
after the gate and seed-file checks pass, with an exclusive create. A second
open is refused. The challenge count cannot exceed the seed-file length. No
development, validation or challenge partition is run by this pass.

## 6. Counts

| Layer | World | Assignments |
|---|---|---:|
| Method | N0, N2, D1, D2 | 4 × 7,300 = 29,200 |
| Stage | N0-panel | 7,300 |
| Stage | P1 | 7,300 |
| Stage | P2 | 2,000 |
| Stage | X1 | 2,000 |
| **Total** | | **47,800 assignments** |

Each stage assignment writes three arm rows, so the stage layer has 55,800 rows.
Each method assignment writes two arm rows. Zero reduced and zero full campaigns
are requested. The first 1,000 assignments are a throughput and reconciliation
gate. A dispatch above 1,000 refuses without a completed report for the same
study key (`gate_sha256`: schema, layer, world, arms, periods and versions).
The dispatched count and output path are excluded, so a 1,000-assignment gate
can approve a larger run. The report must reconcile exactly. Engineering seeds
are capped at 100 assignments per world. The engineering stage measurement on
this host is about 10.7 seconds per assignment for three arms, serial. Total
runtime is estimated from the gate report, not promised here. The 72-hour,
8-worker ceiling is a maximum, not a target.

## 7. Decision rules

| Estimand | Rule |
|---|---|
| Raw size | Two-sided rejection rate at alpha .05 under a labelled null |
| Power | Rejection rate at a declared P2 effect; reported, never inferred from one draw |
| Coverage | Nominal 95% interval contains the assigned truth; all-assignment and conditional are separate |
| Paired size | Paired model-minus-comparator rejection under P1 parity |
| Joint size | `max(p_primary, p_paired)` false-positive rate at the allocated alpha |
| Accounting | Expected equals written plus fatal with a named reason |

Predeclared size bands: `[0.02, 0.09]` with at least 4,000 draws; `[0.038, 0.062]`
for the N0 primary null at 7,300 draws. A method is
`SUPPORTED_FOR_FORMAL_USE` only when every admitted world is inside its band,
all-assignment coverage is at least .93 in the supported domain, the paired
false-positive rate is no larger than the primary rate in P1, the joint rate does
not exceed its alpha, and the parameter receipt and accounting reconcile.
Otherwise the result is `DIAGNOSTIC_ONLY`. A failed world stays in the record;
the estimator is not tuned to re-enter its band.

## 8. Stop rules

Stop and report, without tuning, if an assignment fails to write its rows, the
counts do not reconcile, a size leaves its band, all-assignment coverage is
below .90 in an admitted world, a comparator or fold receipt differs from the
frozen vector, an independent refit does not reproduce the engine's parameters
or sign, a run reads real or protected data, or a policy change is proposed
after validation opens. A refit mismatch stops the whole run.

## 9. What would widen the scope

Each destination needs a separate owner decision and the named preparation:
reduced campaign (Steps 06–10), full instrumented campaign (reduced evidence plus
programme independence and replay), real historical study (rights, dated source
denominator, PIT identity, executable target, external review) and forward or
learning claim (Steps 13–14 and genuinely future observations).

## 10. Reproduction

```text
python tools/calibrate_isolated.py --layer stage --world P1 \
  --partition engineering --count 20 --output <tmp> --dry-run
python tools/calibrate_isolated.py --layer stage --world P1 \
  --partition engineering --count 20 --output <tmp> --approve-jobs 20
python tools/calibration_report.py <tmp>
```

A real dispatch needs `--approve-jobs` equal to the assignment count and a new
output path. No command above authorises development, validation or challenge
partition execution. This document grants no execution authority.

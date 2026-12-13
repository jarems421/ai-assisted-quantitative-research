# Calibration protocol V001 (Phase B proposal)

Status: **PROPOSED, NOT FROZEN.** This is the Phase B design for independent
scientific review. No calibration run is authorised by this document.

Baseline: `main` at `f07d142`, plus the bounded Phase A corrective pass. Phase A evidence:
`reports/phase_a_scientific_correctness/PHASE_A_REPORT.md`.

## Aims (ADEMP)

| Element | Decision |
|---|---|
| Aims | Measure the size, power, coverage and decision value of the Research OS gates within declared operating domains. |
| Data-generating mechanisms | Four independent worlds: analytical Gaussian; factor returns; event-driven disclosures and revisions; regime switching. |
| Estimands | Gate rejection rate under a labelled null; detection rate for a labelled signal; bias and coverage of the effect estimate; paired model-minus-baseline IC; selection deterioration after PBO; programme false-promotion rate. |
| Methods | The unchanged production conductor, plus isolated gate evaluations and counterfactual replays that never bypass source or measurement checks. |
| Performance measures | Size, power, interval coverage, MDE, expected gate yield, false promotion, justified and unnecessary attrition, decisions per compute hour. |

## Primary questions

1. Does each gate hold its declared size in the mandatory worlds, including at
   the programme thresholds actually used?
2. What effect does each gate detect with 80% power at a declared sample and
   horizon?
3. Does the Whetstone paired test separate incremental skill from a strong
   baseline when the primary IC test passes?
4. Does PBO predict later selection deterioration, and how much does survivor
   selection distort DSR?
5. Which opportunities are lost to correct upstream refusals, and which to
   architecture or design limits?
6. Does the programme budget remain sustainable over long null sequences?

## Stages

| Stage | Work | Output |
|---|---|---|
| 0 | Analytical and deterministic controls | Known answers for targets, vintages, accounting and geometry |
| 1 | Fractional factorial or space-filling screen | Influential factors, not the full Cartesian product |
| 2 | Targeted power curves and interactions | MDE and power by domain |
| 3 | Full-pipeline campaigns on development worlds | Attrition and diagnosis |
| 4 | Frozen independent validation | Accept or reject the selected policy |

## Mandatory interactions

- Horizon x confirmation length: usable independent periods.
- IC x universe size: cross-sectional precision.
- Universe size x common-factor dependence: effective information.
- Signal persistence x turnover: net viability.
- Family size x upstream survival: PBO availability.
- Signal strength x baseline strength: incremental information.
- Dependence x programme threshold: tail calibration.
- Missingness x signal quality: informative selection.
- Regime change x nested tuning: adaptation or hindsight.
- Trial count x Sharpe dispersion: deflation sensitivity.

## Partitions

Separate seeds and generators:

1. **Development** worlds for diagnosing implementation faults.
2. **Validation** worlds for the prespecified policy comparison.
3. **Challenge** worlds held back until the policy is frozen. They must differ
   in structure, not only in seed.

No tuning against a validation or challenge world.

## Monte Carlo precision

These are planning values for independent binomial replications.

| Quantity | 95% margin | Replications |
|---|---:|---:|
| 5% rejection rate | +/- 2 points | 457 |
| 5% rejection rate | +/- 1 point | 1,825 |
| 5% rejection rate | +/- 0.5 points | 7,300 |
| 80% power | +/- 5 points | 246 |
| 80% power | +/- 2 points | 1,537 |

Dependent observations need more replications or fewer claims. Extreme-tail
calibration near `1e-5` needs analytical support or rare-event methods, not a
few thousand ordinary draws.

## Proposed numerical acceptance criteria

The owner must approve these before challenge evaluation. They are engineering
tolerances, not proofs of exact control.

| Capability | Proposed requirement |
|---|---|
| Temporal integrity | Zero known material violations in deterministic, adversarial, property and independently constructed execution-clock tests |
| Vintage selection | Exact declared period, vintage, availability and provenance in every reference case, including a stale first release whose fresh revision must not become the first release |
| Accounting | Agreement with an independent reference within tolerances frozen before evaluation |
| Test size at 5% | One-sided 95% upper bound below 6% in each mandatory world, with Monte Carlo uncertainty reported |
| Programme tail | Simulated rejection rate within the declared bound at the exact supported thresholds; distinguish empirical evidence from a mathematical guarantee |
| Interval coverage | At least 92% for a nominal 95% interval in mandatory worlds, with uncertainty bounds; report exploratory and confirmatory coverage separately |
| Strong positive control | At least 80% detection, with a lower confidence bound above 70%, for a planted economically viable effect defined before the run |
| Realistic signals | Report power and MDE for a prespecified minimum useful operating domain. Investigation completion is not scientific readiness |
| Failure diagnosis | Invalid, unresolved, unsupported and operational outcomes are separated in a labelled truth table; report misclassification |
| Reproducibility | Frozen inputs reproduce canonical scientific bytes; timestamps and environment bindings are listed separately |

Both error control and power are required. A gate that rejects everything has
perfect size and no value. A system with negligible power for every
economically plausible signal can complete the investigation, but it is not
scientifically ready for that operating domain. The minimum useful operating
domain must state the smallest effect that would matter economically, given the
strategy, costs and resource envelope, and whether the system can detect it.

## Computational ceilings and staged allocation (proposal)

| Stage | Isolated simulations | Reduced campaigns | Full campaigns |
|---|---:|---:|---:|
| Initial screening | 40,000 | 300 | 10 |
| Targeted interactions | 85,000 | 700 | 40 |
| Independent validation | 75,000 | 600 | 70 |
| Held-back challenge | 50,000 | 400 | 80 |
| Total ceiling | 250,000 | 2,000 | 200 |

Wall clock ceiling: 72 hours on 8 declared workers. These are maximums, not
mandatory sample sizes; final allocation follows precision calculations for the
specific endpoints. A ceiling can change only by a written decision before the
affected run. Report actual use and unexplained variance.

Even 200 independent null full campaigns with zero false promotions leave a
two-sided 95% upper bound near 1.83%. Full campaigns establish integration
correctness, representative behaviour, attrition, reproducibility and
consistency with reduced simulations. Precision for scenario-specific rates
must come mainly from isolated or reduced simulations, after fidelity checks.

## Reference controls

The calibration harness must keep these separate: genuine statistical null;
predictive signal with no complex-model advantage; genuine incremental
predictor; economically viable incremental predictor; statistically predictable
but economically unprofitable predictor; invalid or contaminated measurement.

## Progression and stop rules

- Stage 0 failure stops later stages.
- A structural infeasibility found by `tools/feasibility_check.py` stops that
  design before simulation.
- Sequential stopping needs a prespecified rule. No optional stopping on a
  favourable result.
- A failed validation is kept. A retry needs a new version and fresh worlds.
- The independent checkpoint after Phase B must approve the protocol before
  Phases C and D spend the main budget.

## Deliverable evidence

Per-hypothesis and per-campaign rows only. Keep generator identity, seed,
planted truth, stage entry, native label, effect, uncertainty, threshold,
refusal reason, baseline, PBO, DSR, confirmation exposure and runtime. Do not
keep thousands of Markdown reports or every temporary tree.

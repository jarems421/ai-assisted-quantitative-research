"""One owner of campaign multiple-testing and budget accounting.

Three counts are easy to confuse, and mixing them changes a scientific verdict:

``stage executions``
    Runner invocations: Crucible, Whetstone, a tuning pass, each Temper cost
    variant, the final Temper rerun and the confirmation chain.
``ledger configurations``
    Declared trials recorded in the ledger: tuning candidates, cost variants,
    stage runs. Their sum is a work count, not a selection count.
``strategies``
    Distinct base Temper configurations. The final selection compares exactly
    these, one per experiment that reached Temper.

Only ``strategies`` is the multiple-testing count for the deflated Sharpe. The
choices are deliberate:

* A higher cost multiplier cannot be selected as *the* strategy; it is a
  robustness stress. It is recorded, and excluded from the selection count.
* A tuning candidate is chosen inside a training window, before the outer test
  is seen. Its count is recorded and used for a sensitivity check, not added
  silently to the selection count.
* Crucible and Whetstone stage runs produce no comparable Sharpe ratio. Counting
  them as trials inflates the null threshold by an arbitrary amount that depends
  on how many stages the chain happens to run.

The cross-trial dispersion must come from the same set as the count. A count of
238 configurations with a dispersion measured over 7 of them is not a
self-consistent deflated Sharpe, in either direction.

Stage executions are an operational budget and a separate ceiling. Keeping the
two apart is what lets a 100-experiment campaign need more than 300 runner
invocations without weakening the trial count.
"""
from __future__ import annotations

import hashlib
import math

from src.research.spec import canonical

ACCOUNTING_SCHEMA = "LAB_TRIAL_ACCOUNTING_V001"
BUDGET_SCHEMA = "LAB_BUDGET_V001"
SELECTION_UNIT = "DISTINCT_BASE_TEMPER_CONFIGURATION"
DISPERSION_SOURCE = "SAME_SELECTION_FAMILY"
MAX_STAGE_RUNS = 2000
MAX_MODEL_FITS = 200000

RATIONALE = {
    "selection_unit": (
        "One base (multiplier 1.0) Temper configuration per experiment. These are the "
        "strategies the final FIRST_ELIGIBLE_IN_DECLARED_ORDER selection compares."
    ),
    "cost_stress": (
        "Excluded from the selection count: a higher cost multiplier is a robustness "
        "stress and cannot be selected as the strategy. Counted and reported separately."
    ),
    "tuning": (
        "Excluded from the selection count: a tuning candidate is chosen inside each "
        "outer training window before the outer test is read. Counted, reported and "
        "used for the deflation sensitivity check."
    ),
    "stage_runs": (
        "Excluded from the selection count: Crucible and Whetstone executions produce no "
        "comparable Sharpe ratio. They are an operational budget, not scientific trials."
    ),
    "dispersion": (
        "Sample standard deviation of the per-period Sharpe ratios of the same base "
        "Temper configurations that supply the count, in the same daily units."
    ),
}


def sharpe(values):
    """Per-period Sharpe ratio with a sample standard deviation. No annualisation."""
    values = list(values)
    if len(values) < 3:
        return None
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    if variance <= 0 or not math.isfinite(variance):
        return None
    value = mean / math.sqrt(variance)
    return value if math.isfinite(value) else None


def mean(values):
    values = [value for value in values if value is not None]
    return sum(values) / len(values) if values else None


def dispersion(values):
    """Cross-trial Sharpe dispersion, in per-period units."""
    usable = [value for value in values if value is not None and math.isfinite(value)]
    if len(usable) < 2:
        return {"status": "NOT_MEASURABLE", "n": len(usable), "sigma_sr_per_period": None,
                "reason": "NEEDS_TWO_STRATEGIES"}
    center = sum(usable) / len(usable)
    variance = sum((value - center) ** 2 for value in usable) / (len(usable) - 1)
    sigma = math.sqrt(variance)
    if not math.isfinite(sigma) or sigma <= 0:
        return {"status": "NOT_MEASURABLE", "n": len(usable), "sigma_sr_per_period": None,
                "reason": "ZERO_DISPERSION: identical strategies are not independent trials"}
    return {"status": "MEASURED", "n": len(usable), "sigma_sr_per_period": sigma,
            "mean_sr_per_period": center}


def selection_family(base_variants):
    """The declared selection family and its measured dispersion.

    ``base_variants`` comes from the driver: one item per experiment that
    completed its base Temper configuration. Ordering is by experiment id so the
    record cannot depend on execution order.
    """
    members = []
    for item in sorted(base_variants, key=lambda value: value["id"]):
        members.append({
            "experiment_id": item["id"],
            "classification": item.get("classification"),
            "sharpe_per_period": sharpe([row["return"] for row in item["daily_returns"]]),
            "comparison_family": item.get("comparison_family"),
            "returns_sha256": hashlib.sha256(
                canonical([[row["date"], row["return"]] for row in item["daily_returns"]])
            ).hexdigest(),
        })
    measured = dispersion([member["sharpe_per_period"] for member in members])
    body = {
        "schema": ACCOUNTING_SCHEMA,
        "selection_unit": SELECTION_UNIT,
        "strategies": len(members),
        "trials": len(members),
        "members": members,
        "dispersion": {**measured, "source": DISPERSION_SOURCE, "units": "PER_PERIOD"},
        "rationale": RATIONALE,
        "authorises": [],
    }
    body["sha256"] = hashlib.sha256(canonical(body)).hexdigest()
    return body


def tuning_configurations(experiment):
    tune = experiment.get("tuning") or {}
    grid = tune.get("grid") or {}
    total = 1
    for values in grid.values():
        total *= len(values)
    return total


def reserve(experiments, cost_multipliers, confirmation_enabled, folds_of, baseline_of):
    """Exact operational reservation for one declared plan.

    ``folds_of(experiment)`` returns the Whetstone fold count. ``baseline_of``
    returns the declared baseline name. Every value is known before the first
    runner invocation, so an insufficient budget is refused at ``check`` and
    never discovered halfway through a campaign.
    """
    stage_runs, cost_stress, tuning_total, model_fits = 0, 0, 0, 0
    per_experiment = {}
    for experiment in experiments:
        folds = int(folds_of(experiment))
        tuning = tuning_configurations(experiment)
        baseline = baseline_of(experiment)
        stages = 1 + 1 + len(cost_multipliers)  # crucible, whetstone, temper base + stress
        fits = 1 + folds + (folds if baseline == "LINEAR" else 0)
        if experiment.get("tuning") is not None:
            stages += 1
            fits += tuning * folds
            tuning_total += tuning
        stage_runs += stages
        cost_stress += len(cost_multipliers) - 1
        model_fits += fits
        per_experiment[experiment["id"]] = {
            "stage_runs": stages, "model_fits": fits, "tuning_configurations": tuning,
            "cost_stress_runs": len(cost_multipliers) - 1, "folds": folds, "baseline": baseline,
        }
    final_evaluations = len(experiments)
    confirmation_runs = 4 if confirmation_enabled else 0
    stage_runs += final_evaluations + confirmation_runs
    body = {
        "schema": BUDGET_SCHEMA,
        "experiments": len(experiments),
        "stage_runs": stage_runs,
        "selection_stage_runs": stage_runs - final_evaluations - confirmation_runs,
        "final_evaluations": final_evaluations,
        "confirmation_runs": confirmation_runs,
        "cost_stress_runs": cost_stress,
        "tuning_configurations": tuning_total,
        "model_fits": model_fits,
        "per_experiment": per_experiment,
        "note": ("Reservation, not a measurement: the final evaluations are reserved for every "
                 "experiment because the candidate count is unknown before the run. No run can "
                 "exceed this reservation."),
        "authorises": [],
    }
    body["sha256"] = hashlib.sha256(canonical(body)).hexdigest()
    return body


def budget_verdict(reservation, rules):
    """Compare the reservation with the owner-declared ceilings."""
    limits = {
        "stage_runs": rules["max_stage_runs"],
        "model_fits": rules.get("max_model_fits", MAX_MODEL_FITS),
        "tuning_configurations": rules.get("max_tuning_configurations", 100000),
        "cost_stress_runs": rules.get("max_cost_stress_runs", 1000),
    }
    required = {key: reservation[key] for key in limits}
    breaches = {key: {"required": required[key], "declared": limits[key]}
                for key in limits if required[key] > limits[key]}
    return {"status": "REFUSED" if breaches else "FEASIBLE",
            "declared": limits, "required": required, "breaches": breaches,
            "authorises": []}

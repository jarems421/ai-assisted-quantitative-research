"""One owner of campaign multiple-testing and budget accounting.

Three counts are easy to confuse, and mixing them changes a scientific verdict:

``stage executions``
    Runner invocations: Crucible, Whetstone, a tuning pass, each Temper cost
    variant, the final Temper rerun and the confirmation chain.
``ledger configurations``
    Declared trials recorded in the ledger: tuning candidates, cost variants,
    stage runs. Their sum is a work count, not a selection count.
``strategies``
    Distinct base Temper configurations that produced a Sharpe. The final
    selection compares exactly these, one per experiment that reached Temper.
``trials``
    The full declared selection family. A hypothesis that stopped before
    Temper was still searched over, so it stays in the multiple-testing count.

The primary count is the declared family, not the measured survivors. The
choices are deliberate:

* A higher cost multiplier cannot be selected as *the* strategy; it is a
  robustness stress. It is recorded, and excluded from the selection count.
* A tuning candidate is chosen inside a training window, before the outer test
  is seen. Its count is recorded and used for a sensitivity check, not added
  silently to the selection count.
* Crucible and Whetstone stage runs produce no comparable Sharpe ratio. Counting
  them as trials inflates the null threshold by an arbitrary amount that depends
  on how many stages the chain happens to run.
* Dispersion is measured on the strategies that produced returns. The count can
  be larger than that set; the record labels `measured_strategies` and
  `family_complete`, and the sensitivity row shows the declared-count result.
  This is conservative for the count, not a claim that the two sets are equal.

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


def _effective_trials(base_variants):
    """How many independent strategies the family really contains.

    The participation ratio ``(sum of eigenvalues)^2 / sum of squared
    eigenvalues`` of the correlation matrix of the trial return series. Two
    identical strategies give 1, and fully independent strategies give N. It is
    descriptive only: using it to lower the trial count would lower the
    deflation threshold, which is the anti-conservative direction.
    """
    try:
        import numpy as np
    except Exception:  # pragma: no cover - numpy is a declared dependency
        return {"status": "NOT_COMPUTABLE", "reason": "NUMPY_UNAVAILABLE"}
    series = {}
    for item in sorted(base_variants, key=lambda value: value["id"]):
        series[item["id"]] = {row["date"]: row["return"] for row in item["daily_returns"]}
    names = [name for name in series if series[name]]
    if len(names) < 2:
        return {"status": "NOT_COMPUTABLE", "reason": "NEEDS_TWO_STRATEGIES"}
    dates = sorted(set.intersection(*(set(series[name]) for name in names)))
    if len(dates) < 20:
        return {"status": "NOT_COMPUTABLE", "reason": "TOO_FEW_COMMON_DATES",
                "common_dates": len(dates)}
    matrix = np.asarray([[series[name][when] for name in names] for when in dates], dtype=float)
    sd = np.std(matrix, axis=0, ddof=1)
    keep = sd > 1e-12
    if int(np.sum(keep)) < 2:
        return {"status": "NOT_COMPUTABLE", "reason": "ZERO_VARIANCE_COLUMN"}
    correlation = np.corrcoef(matrix[:, keep], rowvar=False)
    eigenvalues = np.clip(np.linalg.eigvalsh(correlation), 0, None)
    total = float(np.sum(eigenvalues))
    squares = float(np.sum(eigenvalues ** 2))
    if squares <= 0:
        return {"status": "NOT_COMPUTABLE", "reason": "DEGENERATE_CORRELATION"}
    return {"status": "MEASURED", "n": len(names), "variables": int(np.sum(keep)),
            "common_dates": len(dates),
            "participation_ratio": round(total * total / squares, 6),
            "note": ("Descriptive effective count of correlated trials. Not used for the gate: "
                     "a lower count would lower the deflation threshold.")}


def selection_family(base_variants, declared_experiments=None):
    """The declared selection family and its measured dispersion.

    ``base_variants`` comes from the driver: one item per experiment that
    completed its base Temper configuration. Ordering is by experiment id so the
    record cannot depend on execution order.

    A declared hypothesis that stops before Temper produces no Sharpe ratio, so
    it cannot be selected and it does not enter the count. It is recorded as
    ``not_measured``: with a weak association gate, stopping is itself a
    data-dependent decision, so the declared count is reported and used as a
    sensitivity rather than hidden.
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
    declared = int(declared_experiments) if declared_experiments is not None else len(members)
    if declared < len(members):
        raise ValueError("DECLARED_EXPERIMENTS_BELOW_MEASURED")
    body = {
        "schema": ACCOUNTING_SCHEMA,
        "selection_unit": SELECTION_UNIT,
        "strategies": len(members),
        # The primary multiple-testing count is the full declared family. A
        # hypothesis that stopped before producing a Sharpe is still a trial
        # the researcher searched over; counting only the survivors would make
        # the deflation threshold too low. Dispersion is measured on the subset
        # that produced returns and is labelled as such.
        "trials": declared,
        "declared_experiments": declared,
        "measured_strategies": len(members),
        "not_measured": max(0, declared - len(members)),
        "family_complete": declared == len(members),
        "selection_scope": ("COMPLETE_DECLARED_FAMILY" if declared == len(members)
                            else "DECLARED_FAMILY_WITH_UNMEASURED_MEMBERS"),
        "members": members,
        "dispersion": {**measured, "source": DISPERSION_SOURCE, "units": "PER_PERIOD"},
        "effective_trials": _effective_trials(base_variants),
        "rationale": RATIONALE,
        "authorises": [],
    }
    body["sha256"] = hashlib.sha256(canonical(body)).hexdigest()
    return body


SELECTION_ACCOUNTING_SCHEMA = "SELECTION_ACCOUNTING_V002"


def selection_accounting(base_variants, declared_experiments=None, *, cost_stress_count=0,
                        tuning_count=0):
    """One record read by both the candidate and the confirmation.

    S09-F01: the confirmation previously rebuilt its trial count from the ledger
    and could use the null-estimator approximation. This record fixes one count
    and one dispersion, over the same distinct base Temper configurations, and
    is re-derived by ``campaign.status``. It is a second projection of the same
    family as ``selection_family``; the older record is kept so historical bytes
    stay reproducible.
    """
    family = selection_family(base_variants, declared_experiments)
    trial_ids = [member["experiment_id"] for member in family["members"]]
    identity = {"trial_ids": trial_ids,
                "comparison_families": [member.get("comparison_family")
                                        for member in family["members"]]}
    sigma = family["dispersion"].get("sigma_sr_per_period")
    record = {
        "schema": SELECTION_ACCOUNTING_SCHEMA,
        "family": "DECLARED_SELECTION_FAMILY",
        "family_sha256": hashlib.sha256(canonical(identity)).hexdigest(),
        "trial_count_method": "DECLARED_SELECTION_FAMILY",
        "trial_count": family["trials"],
        "declared_experiments": family["declared_experiments"],
        "measured_strategies": family["measured_strategies"],
        "family_complete": family["family_complete"],
        "selection_scope": family["selection_scope"],
        "trial_ids": trial_ids,
        "dispersion": sigma,
        "dispersion_unit": "PER_PERIOD",
        "dispersion_method": "SAMPLE_SD_OF_PER_PERIOD_SHARPE",
        "cost_stress_count": int(cost_stress_count),
        "tuning_count": int(tuning_count),
        "members": family["members"],
        "dispersion_status": family["dispersion"]["status"],
        "authorises": [],
    }
    record["record_sha256"] = hashlib.sha256(canonical(record)).hexdigest()
    return record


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
    """Compare the reservation with the owner-declared ceilings.

    Only ``max_stage_runs`` is mandatory. A ceiling the owner did not declare
    falls back to a wide default and is listed in ``defaulted``, so a reader can
    see that it was not a deliberate control for this plan.
    """
    limits = {
        "stage_runs": rules["max_stage_runs"],
        "model_fits": rules.get("max_model_fits", MAX_MODEL_FITS),
        "tuning_configurations": rules.get("max_tuning_configurations", 100000),
        "cost_stress_runs": rules.get("max_cost_stress_runs", 1000),
    }
    defaulted = [key for key in ("model_fits", "tuning_configurations", "cost_stress_runs")
                 if rules.get(f"max_{key}") is None]
    required = {key: reservation[key] for key in limits}
    breaches = {key: {"required": required[key], "declared": limits[key]}
                for key in limits if required[key] > limits[key]}
    return {"status": "REFUSED" if breaches else "FEASIBLE",
            "declared": limits, "required": required, "breaches": breaches,
            "defaulted": defaulted,
            "note": ("Only max_stage_runs is mandatory; a defaulted ceiling is a fallback, "
                     "not an owner control for this plan."),
            "authorises": []}

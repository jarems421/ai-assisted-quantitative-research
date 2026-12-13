"""Paired synthetic Lab campaigns. Run with python -m tools.calibrate_campaign.

The controls are deliberately separate worlds, not one scale sweep:

* ``null`` has no predictive signal.
* ``predictive_non_incremental`` has predictive information but no complex
  model advantage over the declared simple baselines.
* ``incremental_positive`` has a feature combination that needs the complex
  model.
* ``economically_viable`` keeps the incremental signal and lowers costs.
  Economic viability is excluded from the present proposal.
* ``predictive_unprofitable`` keeps the incremental signal and raises costs.
  Economic viability is excluded from the present proposal.
* ``contaminated_measurement`` keeps the target mechanism but replaces the
  observable proxy with noise.

No run starts without an explicit ``--approve-jobs`` equal to the computed
count. ``--dry-run`` prints the same plan and spends nothing. A successful
fixture is a positive control, not a power estimate.
"""
import argparse
import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

GENERATOR_VERSION = "LAB_DEMO_M1"
PLAN_SCHEMA = "CALIBRATION_PLAN_V001"

CONTROLS = (
    ("null", {"signal_scale": 0.0, "incremental": False}),
    ("predictive_non_incremental", {"signal_scale": 0.1, "incremental": False}),
    ("incremental_positive", {"signal_scale": 0.1, "incremental": True}),
    ("economically_viable", {"signal_scale": 0.5, "incremental": True,
                             "cost_scale": 0.1}),
    ("predictive_unprofitable", {"signal_scale": 0.1, "incremental": True,
                                 "cost_scale": 100.0}),
    ("contaminated_measurement", {"signal_scale": 0.1, "incremental": True,
                                  "contaminated": True}),
)

# Truth is declared outside the engine input. UNKNOWN, NOT_APPLICABLE and
# NOT_TESTED are separate states; none is an engine result.
TRUTH = {
    "null": {"latent_mechanism": "NONE", "observable_proxy": "VALID",
             "cross_sectional_truth": "NULL", "comparator_advantage": "NONE",
             "executable_truth": "NOT_TESTED", "permitted_claim": "NO_PREDICTIVE_INFORMATION"},
    "predictive_non_incremental": {
        "latent_mechanism": "SIGNAL_X1", "observable_proxy": "VALID",
        "cross_sectional_truth": "POSITIVE", "comparator_advantage": "NONE",
        "executable_truth": "NOT_TESTED", "permitted_claim": "PREDICTIVE_DESCRIPTIVE_ONLY"},
    "incremental_positive": {
        "latent_mechanism": "SIGNAL_X1_AND_NOISE", "observable_proxy": "VALID",
        "cross_sectional_truth": "POSITIVE", "comparator_advantage": "PRESENT",
        "executable_truth": "NOT_TESTED", "permitted_claim": "INCREMENTAL_SYNTHETIC"},
    "economically_viable": {
        "latent_mechanism": "SIGNAL_X1_AND_NOISE", "observable_proxy": "VALID",
        "cross_sectional_truth": "POSITIVE", "comparator_advantage": "PRESENT",
        "executable_truth": "NOT_TESTED", "permitted_claim": "EXCLUDED_FROM_THIS_SCOPE"},
    "predictive_unprofitable": {
        "latent_mechanism": "SIGNAL_X1_AND_NOISE", "observable_proxy": "VALID",
        "cross_sectional_truth": "POSITIVE", "comparator_advantage": "PRESENT",
        "executable_truth": "NOT_TESTED", "permitted_claim": "EXCLUDED_FROM_THIS_SCOPE"},
    "contaminated_measurement": {
        "latent_mechanism": "SIGNAL_X1", "observable_proxy": "INVALID",
        "cross_sectional_truth": "POSITIVE", "comparator_advantage": "NOT_APPLICABLE",
        "executable_truth": "NOT_TESTED", "permitted_claim": "NO_MEASURED_ASSOCIATION"},
}

EXCLUDED_CONTROLS = ("economically_viable", "predictive_unprofitable")


def _jobs(pairs):
    """One assignment per seed and control. The assignment id is stable."""
    return [(f"{2026121200 + index}:{name}", 2026121200 + index, name, config)
            for index in range(pairs) for name, config in CONTROLS]


def plan(pairs, output=None):
    """The no-execution job count and budget review."""
    jobs = _jobs(pairs)
    return {
        "schema": PLAN_SCHEMA, "generator_version": GENERATOR_VERSION,
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pairs_per_control": pairs, "controls": [name for name, _ in CONTROLS],
        "jobs": len(jobs), "jobs_by_control": {name: pairs for name, _ in CONTROLS},
        "output": str(output) if output else None,
        "truth": TRUTH, "excluded_from_claim": list(EXCLUDED_CONTROLS),
        "execution": "NOT_STARTED", "authorises": [],
    }


def _whetstone_record(record):
    block = record.get("whetstone") or {}
    metrics = block.get("metrics") or {}
    return {
        "classification": block.get("classification"),
        "model": block.get("model"),
        "mean_rank_ic": metrics.get("mean_rank_ic"),
        "ic_periods": metrics.get("ic_periods"),
        "ic_inference": metrics.get("ic_inference"),
        "ic_p_value": metrics.get("ic_p_value_ewc") or metrics.get("ic_p_value_hac")
        or metrics.get("ic_p_value_block"),
        "paired_p": metrics.get("paired_ic_difference_p"),
        "paired_periods": metrics.get("paired_ic_difference_periods"),
        "effect_ci": metrics.get("ic_ci_95_ewc") or metrics.get("ic_ci_95_hac")
        or metrics.get("ic_ci_95_block"),
        "baseline": metrics.get("baseline"),
        "baseline_selection": metrics.get("baseline_selection"),
        "claim_reading": metrics.get("claim_reading"),
    }


def _gates(rows, candidates, confirmation):
    from src.research.lab_v1 import campaign as C
    gates = {stage: any(row["stages"].get(stage, {}).get("classification") ==
                        C.STAGE_SUCCESS[stage] for row in rows)
             for stage in ("crucible", "whetstone")}
    gates.update(candidate=bool(candidates),
                 pbo=any(c["pbo_pass"] for c in candidates),
                 sensitivity=any(c["sensitivity_gate"] for c in candidates),
                 eligible=any(c["eligible"] for c in candidates),
                 confirmed=confirmation.get("status") in
                 ("EXPLORATORY_CONFIRMED", "CONFIRMED"))
    return gates


def _experiment_record(row):
    stages = {name: {key: (stage or {}).get(key)
                     for key in ("status", "classification", "reason")}
              for name, stage in (row.get("stages") or {}).items()}
    return {"experiment_id": row.get("id"),
            "parent": row.get("parent_experiment_id") or row.get("parent") or row.get("parent_id"),
            "status": row.get("status"), "stop_reason": row.get("stop_reason"),
            "stages": stages,
            "temper_variants": [{key: (stage or {}).get(key)
                                 for key in ("status", "classification", "reason")}
                                for stage in row.get("temper_variants", [])],
            "whetstone": _whetstone_record(row) if row.get("whetstone") else None}


def trial(job):
    from src.research.lab_v1.__main__ import demo
    assignment_id, seed, control, config = job
    truth = TRUTH.get(control, {"permitted_claim": "UNKNOWN_CONTROL"})
    base = {"assignment_id": assignment_id, "seed": seed, "control": control,
            "generator_version": GENERATOR_VERSION, "truth": truth,
            "assigned": True, "attempted": True}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "EXP999"
        try:
            demo(root, seed=seed, entities=16, **config)
            summary = json.loads((root / "run" / "summary.json").read_text())
        except Exception as exc:  # A fatal failure stays in the denominator.
            reason = f"{type(exc).__name__}: {str(exc)[:400]}"
            return {**base, "completed": False, "status": "FATAL_ERROR",
                    "error_class": type(exc).__name__, "error_reason": str(exc)[:500],
                    "errors": [reason], "experiments": [],
                    "gates": _gates([], [], {}), "whetstone": None,
                    "confirmation": {"status": "NOT_RUN", "reason": "FATAL_ERROR"},
                    "missing_output_reason": "FATAL_ERROR"}
        rows = summary["experiments"]
        candidates = summary["candidates"]
        confirmation = summary.get("confirmation") or {}
        errors = [{"id": r["id"], "status": r["status"]}
                  for r in rows if r["status"] != "COMPLETE"]
        for r in rows:
            for stage in [*r["stages"].values(), *r.get("temper_variants", [])]:
                if stage.get("status") == "ERROR":
                    errors.append({"id": r["id"], "reason": stage.get("reason")})
        if (summary.get("battle") or {}).get("status") == "ERROR":
            errors.append(summary["battle"])
        errors.extend(c["final_evaluation"] for c in candidates
                      if c["final_evaluation"]["status"] != "COMPLETE")
        if confirmation.get("status") == "ERROR":
            errors.append(confirmation)
        experiments = [_experiment_record(row) for row in rows]
        return {**base, "completed": True,
                "status": "COMPLETE" if not errors else "PARTIAL",
                "errors": [str(e)[:500] for e in errors],
                "experiments": experiments, "gates": _gates(rows, candidates, confirmation),
                "whetstone": _whetstone_record(rows[0]) if rows else None,
                "confirmation": {"status": confirmation.get("status"),
                                 "reason": confirmation.get("reason"),
                                 "joint_test": confirmation.get("joint_test"),
                                 "error_control": confirmation.get("error_control")},
                "missing_output_reason": None if rows else "NO_EXPERIMENT_RECORD"}


def overlap_probe():
    """5,000 independent Gaussian worlds per horizon with overlapping labels."""
    import numpy as np
    from scipy.stats import t
    from src.research.lab_v1 import inference_v2 as inference
    rng = np.random.default_rng(20261212)
    results = []
    for h in (1, 5, 20, 40):
        n = max(250, h * 50)
        counts = {"old": 0, "spaced": 0, "spaced_shift": 0}
        for _ in range(20):
            z = rng.standard_normal((250, n + h - 1))
            sums = np.pad(z.cumsum(axis=1), ((0, 0), (1, 0)))
            x = ((sums[:, h:] - sums[:, :-h]) * np.sqrt(0.6 / h)
                 + rng.standard_normal((250, n)) * np.sqrt(0.4))
            for key, sample in (("old", x), ("spaced", x[:, ::h]),
                                ("spaced_shift", x[:, ::h] + 0.25)):
                m = sample.shape[1]
                centered = sample - sample.mean(axis=1, keepdims=True)
                rho = (centered[:, 1:] * centered[:, :-1]).sum(axis=1) / (centered**2).sum(axis=1)
                allowed = (rho + inference.PERSISTENCE_UPPER_Z * np.sqrt((1 - rho**2) / m)
                           < inference.MAXIMUM_PERSISTENCE)
                if key == "old":
                    nu = max(inference.ewc_bandwidth(m), h - 1)
                    projected = centered @ inference._cosine_basis(m, nu).T
                    stat = sample.mean(axis=1) / np.sqrt((projected**2).mean(axis=1) / m)
                else:
                    stat, nu = inference.ewc_t_statistics(sample)
                reject = np.abs(stat) > t.ppf(0.975, nu)
                if key == "spaced_shift":
                    reject &= stat > 0
                counts[key] += int((reject & allowed).sum())
        results.append({"h": h, "n": n, "worlds": 5000, **counts})
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", type=int, default=200)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--approve-jobs", type=int)
    args = parser.parse_args()
    if not 1 <= args.pairs <= 10000:
        parser.error("pairs outside [1, 10000]")
    prepared = plan(args.pairs, args.output)
    if args.dry_run:
        print(json.dumps({**prepared, "execution": "NOT_STARTED_DRY_RUN"}, indent=2))
        return
    if args.approve_jobs != prepared["jobs"]:
        parser.error(f"pass --approve-jobs {prepared['jobs']} to dispatch this plan")
    if args.output.exists():
        parser.error("output exists; refuse to overwrite a previous calibration log")
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[name] = "1"
    jobs = _jobs(args.pairs)
    counts = {name: {} for name, _ in CONTROLS}
    with args.output.open("x", encoding="utf-8") as log, \
            ProcessPoolExecutor(args.workers) as pool:
        print(json.dumps(prepared, sort_keys=True), file=log, flush=True)
        for row in pool.map(trial, jobs):
            print(json.dumps(row, sort_keys=True), file=log, flush=True)
            totals = counts[row["control"]]
            totals["errors"] = totals.get("errors", 0) + int(bool(row["errors"]))
            for gate, passed in row["gates"].items():
                totals[gate] = totals.get(gate, 0) + int(passed)
    print(json.dumps({"pairs": args.pairs, "campaigns_passing": counts}, indent=2))
    if any(world["errors"] for world in counts.values()):
        raise SystemExit("Execution errors present. Inspect the preserved attempts.")


if __name__ == "__main__":
    main()

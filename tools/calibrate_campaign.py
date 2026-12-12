"""Paired synthetic Lab campaigns. Run with python -m tools.calibrate_campaign."""
import argparse
import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def trial(job):
    from src.research.lab_v1.__main__ import demo
    from src.research.lab_v1 import campaign as C
    seed, scale = job
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "EXP999"
        demo(root, seed=seed, signal_scale=scale, entities=16)
        summary = json.loads((root / "run" / "summary.json").read_text())
        rows = summary["experiments"]
        candidates = summary["candidates"]
        confirmation = summary.get("confirmation") or {}
        errors = [{"id": r["id"], "status": r["status"]} for r in rows if r["status"] != "COMPLETE"]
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
        # Preserve unsuccessful attempts in the denominator and expose failures.
        gates = {stage: any(row["stages"].get(stage, {}).get("classification") ==
                            C.STAGE_SUCCESS[stage] for row in rows)
                 for stage in ("crucible", "whetstone")}
        gates.update(candidate=bool(candidates),
                     pbo=any(c["pbo_pass"] for c in candidates),
                     sensitivity=any(c["sensitivity_gate"] for c in candidates),
                     eligible=any(c["eligible"] for c in candidates),
                     confirmed=confirmation.get("status") in ("EXPLORATORY_CONFIRMED", "CONFIRMED"))
        return {"errors": [str(e)[:500] for e in errors], "seed": seed, "scale": scale, "gates": gates}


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
    args = parser.parse_args()
    if not 1 <= args.pairs <= 10000:
        parser.error("pairs outside [1, 10000]")
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[name] = "1"
    jobs = [(2026121200 + i, s) for i in range(args.pairs) for s in (0.0, 0.1)]
    counts = {s: {} for _, s in jobs}
    with args.output.open("x", encoding="utf-8") as log, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(trial, jobs):
            print(json.dumps(row, sort_keys=True), file=log, flush=True)
            totals = counts[row["scale"]]
            totals["errors"] = totals.get("errors", 0) + int(bool(row["errors"]))
            for gate, passed in row["gates"].items():
                totals[gate] = totals.get(gate, 0) + int(passed)
    print(json.dumps({"pairs": args.pairs, "campaigns_passing": counts}, indent=2))
    if any(world["errors"] for world in counts.values()):
        raise SystemExit("Execution errors present. Inspect the preserved attempts.")


if __name__ == "__main__":
    main()

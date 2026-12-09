"""Crucible CLI: freeze, run and verify one investigation.

No command retrieves data, calls a model, places an order or changes a
campaign. The demo writes synthetic data only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from src.research.spec import digest
from . import PLAN_SCHEMA, SPEC_SCHEMA, contract as C, runner as R


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False))
    return code


def demo(out):
    root = Path(out)
    C.need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    rows = ["x1,x2,outcome,available_at,period"]
    rng = random.Random(7)
    for i in range(300):
        x1 = rng.gauss(0, 1)
        x2 = rng.gauss(0, 1)
        outcome = 10 + 2.0 * x1 + 0.5 * x2 + rng.gauss(0, 1.5)
        rows.append(f"{x1:.10f},{x2:.10f},{outcome:.10f},2020-01-0{(i % 9) + 1},2020-01-0{(i % 9) + 1}")
    raw = ("\n".join(rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    spec = {
        "schema": SPEC_SCHEMA,
        "investigation_id": "INV-DEMO-001",
        "fixture": "SYNTHETIC",
        "question": "Does x1 have a positive association with the synthetic outcome after x2?",
        "mode": "EXPLORATORY",
        "design": "CROSS_SECTIONAL",
        "hypothesis": {
            "direction": "POSITIVE",
            "statement": "The coefficient on x1 is positive.",
            "falsifier": "The coefficient is zero or negative.",
        },
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": hashlib.sha256(raw).hexdigest()},
        "sample": {
            "start": None, "end": None, "min_observations": 50, "filters": [],
            "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        },
        "variables": {"outcome": "outcome", "predictors": ["x1", "x2"], "primary": "x1", "controls": [],
                       "cluster": None, "time": None, "entity": None},
        "model": {"estimator": "OLS", "intercept": True, "standardize": False},
        "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05, "correction": "HOLM",
                       "family": ["x1", "x2"]},
        "missing": "COMPLETE_CASE",
        "placebo": {"permutations": 199, "seed": 11},
        "power": None,
        "notes": "Synthetic demonstration only. Not evidence about any real relationship.",
    }
    spec_path = root / "spec.json"
    (spec_path).write_bytes(json.dumps(spec, indent=2).encode() + b"\n")
    frozen, _ = R.plan(spec_path, root, "SYNTHETIC_FIXTURE")
    result, _ = R.run_plan(root / "plan.json", root)
    return {"status": "DEMO_COMPLETE", "spec": str(spec_path), "plan": frozen["spec_sha256"],
            "result": result["result_sha256"], "classification": result["classification"],
            "authorises": []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan", help="validate, hash and freeze a specification")
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--owner", required=True)
    p = sub.add_parser("run", help="freeze if needed, then run once")
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--owner", required=True)
    p = sub.add_parser("verify", help="check a retained result; optionally reproduce it")
    p.add_argument("--result", required=True)
    p.add_argument("--plan")
    p.add_argument("--rerun", action="store_true")
    p = sub.add_parser("demo", help="run a synthetic demonstration in a new directory")
    p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            frozen, path = R.plan(args.spec, args.out, args.owner)
            return _print({"status": "FROZEN", "plan": str(path), "spec_sha256": frozen["spec_sha256"],
                           "dataset_sha256": frozen["dataset"]["sha256"], "authorises": []})
        if args.command == "run":
            frozen, _ = R.plan(args.spec, args.out, args.owner)
            result, path = R.run_plan(Path(args.out) / "plan.json", args.out)
            return _print(C.public_summary(result) | {"status": "COMPLETE", "result": str(path)})
        if args.command == "verify":
            return _print(R.verify(args.result, rerun=args.rerun, plan_path=args.plan))
        return _print(demo(args.out))
    except (ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

"""Whetstone CLI: freeze, run and verify one walk-forward evaluation."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

from . import SPEC_SCHEMA, contract as C, runner as R


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False))
    return code


def demo(out):
    root = Path(out)
    C.need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    rows = ["date,entity,target,x1,x2"]
    rng = random.Random(23)
    start = date(2021, 1, 1)
    for day in range(80):
        when = (start + timedelta(days=day)).isoformat()
        for entity in range(30):
            x1 = rng.gauss(0, 1)
            x2 = rng.gauss(0, 1)
            target = 1.5 * x1 - 0.2 * x2 + rng.gauss(0, 1.0)
            rows.append(f"{when},E{entity:02d},{target:.10f},{x1:.10f},{x2:.10f}")
    raw = ("\n".join(rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    folds = []
    for i in range(4):
        test_start = start + timedelta(days=40 + 10 * i)
        folds.append({
            "train_start": start.isoformat(),
            "train_end": (test_start - timedelta(days=3)).isoformat(),
            "test_start": test_start.isoformat(),
            "test_end": (test_start + timedelta(days=9)).isoformat(),
        })
    spec = {
        "schema": SPEC_SCHEMA, "evaluation_id": "WHT-DEMO-001", "fixture": "SYNTHETIC",
        "question": "Do x1 and x2 predict the synthetic target out of sample?",
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": hashlib.sha256(raw).hexdigest()},
        "variables": {"time": "date", "entity": "entity", "target": "target", "features": ["x1", "x2"]},
        "sample": {"min_train_rows": 500, "min_test_rows": 100},
        "validation": {"folds": folds, "embargo_days": 2},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.02, "minimum_skill": 0.0},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        "notes": "Synthetic demonstration only. Not evidence about any real relationship.",
    }
    spec_path = root / "spec.json"
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    frozen, _ = R.plan(spec_path, root, "SYNTHETIC_FIXTURE")
    result, _ = R.run_plan(root / "plan.json", root)
    return {"status": "DEMO_COMPLETE", "spec": str(spec_path), "plan": frozen["spec_sha256"],
            "result": result["result_sha256"], "classification": result["classification"], "authorises": []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True); p.add_argument("--owner", required=True)
    p = sub.add_parser("run"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True); p.add_argument("--owner", required=True)
    p = sub.add_parser("verify"); p.add_argument("--result", required=True); p.add_argument("--plan"); p.add_argument("--rerun", action="store_true")
    p = sub.add_parser("demo"); p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            frozen, path = R.plan(args.spec, args.out, args.owner)
            return _print({"status": "FROZEN", "plan": str(path), "spec_sha256": frozen["spec_sha256"],
                           "dataset_sha256": frozen["dataset"]["sha256"], "authorises": []})
        if args.command == "run":
            frozen, _ = R.plan(args.spec, args.out, args.owner)
            result, path = R.run_plan(Path(args.out) / "plan.json", args.out)
            return _print({"status": "COMPLETE", "evaluation_id": result["evaluation_id"],
                           "classification": result["classification"], "result": str(path),
                           "result_sha256": result["result_sha256"], "authorises": []})
        if args.command == "verify":
            return _print(R.verify(args.result, rerun=args.rerun, plan_path=args.plan))
        return _print(demo(args.out))
    except (ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

"""Temper CLI: freeze, run and verify one cost-aware backtest."""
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


def _panel(root, *, reverse=False, days=120, entities=40):
    rng = random.Random(41)
    rows = ["date,entity,price,signal"]
    start = date(2020, 1, 1)
    for entity in range(entities):
        price = 100.0
        for day in range(days):
            when = (start + timedelta(days=day)).isoformat()
            signal = rng.gauss(0, 1)
            rows.append(f"{when},E{entity:02d},{price:.8f},{-signal if reverse else signal:.10f}")
            price *= 1 + 0.0015 * signal + rng.gauss(0, 0.01)
    raw = ("\n".join(rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def demo(out, *, reverse=False):
    root = Path(out)
    C.need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    sha = _panel(root, reverse=reverse)
    spec = {
        "schema": SPEC_SCHEMA, "backtest_id": "TMP-DEMO-001", "fixture": "SYNTHETIC",
        "question": "Does the synthetic signal survive costs in a long-short backtest?",
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
        "sample": {"start": None, "end": None, "min_entities": 10, "min_dates": 40},
        "portfolio": {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0, "rebalance_days": 1,
                      "weighting": "EQUAL", "volatility_lookback": None},
        "costs": {"commission_bps": 1.0, "slippage_bps": 2.0, "short_borrow_bps_per_year": 100.0},
        "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
        "notes": "Synthetic demonstration only. Not a market result.",
    }
    spec_path = root / "spec.json"
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    frozen, _ = R.plan(spec_path, root, "SYNTHETIC_FIXTURE")
    result, _ = R.run_plan(root / "plan.json", root)
    return {"status": "DEMO_COMPLETE", "spec": str(spec_path), "plan": frozen["spec_sha256"],
            "result": result["result_sha256"], "classification": result["classification"],
            "total_return": result["analysis"]["metrics"]["total_return"], "authorises": []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True); p.add_argument("--owner", required=True)
    p = sub.add_parser("run"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True); p.add_argument("--owner", required=True)
    p = sub.add_parser("verify"); p.add_argument("--result", required=True); p.add_argument("--plan"); p.add_argument("--rerun", action="store_true")
    p = sub.add_parser("demo"); p.add_argument("--out", required=True); p.add_argument("--reverse", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            frozen, path = R.plan(args.spec, args.out, args.owner)
            return _print({"status": "FROZEN", "plan": str(path), "spec_sha256": frozen["spec_sha256"],
                           "dataset_sha256": frozen["dataset"]["sha256"], "authorises": []})
        if args.command == "run":
            frozen, _ = R.plan(args.spec, args.out, args.owner)
            result, path = R.run_plan(Path(args.out) / "plan.json", args.out)
            return _print({"status": "COMPLETE", "backtest_id": result["backtest_id"],
                           "classification": result["classification"], "result": str(path),
                           "result_sha256": result["result_sha256"], "authorises": []})
        if args.command == "verify":
            return _print(R.verify(args.result, rerun=args.rerun, plan_path=args.plan))
        return _print(demo(args.out, reverse=args.reverse))
    except (ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

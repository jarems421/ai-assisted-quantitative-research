"""One command surface for the Lab V001 campaign and its data plane."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

from src.research.spec import digest

from . import LabError, need
from . import campaign as C
from . import dataset as D
from . import ledger as L
from . import memory as M
from . import policy as P
from . import scout as S


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False, default=str))
    return code


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def demo(out):
    """One synthetic campaign from dataset build to confirmation. No market claim."""
    root = Path(out)
    need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    start, days, entities = date(2021, 1, 4), 200, 40
    rng = random.Random(20261209)
    paths = {}
    for entity in range(entities):
        price, stored = 100.0, []
        for day in range(days):
            signal = rng.gauss(0, 1)
            future = 0.004 * signal + rng.gauss(0, 0.01)
            stored.append((price, signal, future))
            price = max(price * (1 + future), 1.0)
        paths[entity] = stored
    rows = ["date,entity,price,signal,signal_rev,target,x1,outcome,available_at"]
    for entity in range(entities):
        for day in range(days):
            when = (start + timedelta(days=day)).isoformat()
            price, signal, future = paths[entity][day]
            rows.append(f"{when},E{entity:02d},{price:.8f},{signal:.10f},{-signal:.10f},"
                        f"{future:.10f},{signal:.10f},{future:.10f},{when}")
    raw = root / "raw.csv"
    raw.write_text("\n".join(rows) + "\n", encoding="utf-8")
    meta = {
        "schema": "LAB_DATASET_META_V001", "dataset_id": "SYNTH-LAB-001", "version": "001",
        "fixture": "SYNTHETIC",
        "source": {"kind": "SYNTHETIC_FIXTURE", "name": "lab_v1 demo generator",
                   "licence": "SYNTHETIC_FIXTURE_ONLY", "received_at": "2026-12-09"},
        "columns": {"date": "date", "entity": "entity", "price": "price", "available_at": "available_at"},
        "universe": {"description": "40 synthetic entities, 200 consecutive dates", "survivorship": "UNKNOWN"},
        "known_defects": ["Synthetic random walk. No market claim."],
    }
    meta_path = root / "meta.json"
    _write(meta_path, meta)
    manifest, manifest_path = D.build(raw, meta_path, root / "dataset")
    selection, selection_path = D.slice_panel(
        manifest_path, start.isoformat(), (start + timedelta(days=167)).isoformat(), root / "selection")
    confirmation, confirmation_path = D.slice_panel(
        manifest_path, (start + timedelta(days=170)).isoformat(),
        (start + timedelta(days=199)).isoformat(), root / "confirmation")
    folds = []
    for test_day, length in ((100, 10), (120, 10), (140, 10), (160, 8)):
        test_start = start + timedelta(days=test_day)
        folds.append({"train_start": start.isoformat(),
                      "train_end": (test_start - timedelta(days=3)).isoformat(),
                      "test_start": test_start.isoformat(),
                      "test_end": (test_start + timedelta(days=length - 1)).isoformat()})
    placeholder = {"path": "unused.csv", "format": "CSV", "sha256": "0" * 64}
    base_notes = "Synthetic demonstration only. Not evidence about any real relationship."
    crucible = {"schema": "CRUCIBLE_INVESTIGATION_SPEC_V001", "investigation_id": "INV-LAB-001",
                "fixture": "SYNTHETIC", "question": "Is the synthetic signal associated with the next-day outcome?",
                "mode": "EXPLORATORY", "design": "CROSS_SECTIONAL",
                "hypothesis": {"direction": "POSITIVE", "statement": "The coefficient on x1 is positive.",
                               "falsifier": "The coefficient is zero or negative."},
                "dataset": placeholder, "sample": {"start": None, "end": None, "min_observations": 50,
                                                    "filters": [],
                                                    "point_in_time": {"mode": "RETROSPECTIVE",
                                                                      "available_at": None, "decision_time": None}},
                "variables": {"outcome": "target", "predictors": ["x1"], "primary": "x1", "controls": [],
                              "cluster": None, "time": None, "entity": None},
                "model": {"estimator": "OLS", "intercept": True, "standardize": False},
                "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05,
                              "correction": "NONE", "family": ["x1"]},
                "missing": "COMPLETE_CASE", "placebo": None, "power": None, "notes": base_notes}
    whetstone = {"schema": "WHETSTONE_EVALUATION_SPEC_V001", "evaluation_id": "WHT-LAB-001",
                 "fixture": "SYNTHETIC", "question": "Does x1 predict the next-day target out of sample?",
                 "dataset": placeholder,
                 "variables": {"time": "date", "entity": "entity", "target": "target", "features": ["x1"]},
                 "sample": {"min_train_rows": 500, "min_test_rows": 100},
                 "validation": {"folds": folds, "embargo_days": 2},
                 "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
                 "metrics": {"primary": "RANK_IC", "minimum_ic": 0.01, "minimum_skill": 0.0},
                 "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
                 "notes": base_notes}
    def temper(name, signal, ident):
        return {"schema": "TEMPER_BACKTEST_SPEC_V001", "backtest_id": ident, "fixture": "SYNTHETIC",
                "question": "Does the synthetic signal survive a simple cost model?",
                "dataset": placeholder,
                "variables": {"date": "date", "entity": "entity", "price": "price", "signal": signal},
                "sample": {"start": None, "end": None, "min_entities": 10, "min_dates": 20},
                "portfolio": {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0, "rebalance_days": 1,
                              "weighting": "EQUAL", "volatility_lookback": None},
                "costs": {"commission_bps": 0.5, "slippage_bps": 0.5, "short_borrow_bps_per_year": 50.0},
                "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
                "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
                "notes": base_notes}
    specs = root / "specs"
    files = {
        "crucible": crucible, "whetstone": whetstone,
        "temper_a": temper("temper", "signal", "TMP-LAB-A"),
        "temper_b": temper("temper", "signal_rev", "TMP-LAB-B"),
    }
    for name, value in files.items():
        _write(specs / f"{name}.json", value)
    campaign = {
        "schema": "LAB_CAMPAIGN_V001", "campaign_id": "LAB-DEMO-001", "fixture": "SYNTHETIC",
        "question": "Can a declared synthetic signal run the full lab chain and be confirmed once?",
        "dataset": {"manifest": "selection/manifest.json", "sha256": selection["sha256"]},
        "selection": {"policy": "ADAPTIVE_UCB1"},
        "experiments": [
            {"id": "EXP-A", "hypothesis_id": "HYP-SYNTH-A", "family": "TREND",
             "specs": {"crucible": "specs/crucible.json", "whetstone": "specs/whetstone.json",
                       "temper": "specs/temper_a.json"}},
            {"id": "EXP-B", "hypothesis_id": "HYP-SYNTH-B", "family": "TREND",
             "specs": {"crucible": "specs/crucible.json", "whetstone": "specs/whetstone.json",
                       "temper": "specs/temper_b.json"}},
            {"id": "EXP-C", "hypothesis_id": "HYP-SYNTH-C", "family": "VALUE",
             "specs": {"crucible": "specs/crucible.json", "whetstone": "specs/whetstone.json",
                       "temper": "specs/temper_b.json"}},
        ],
        "rules": {"max_experiments": 3, "max_stage_runs": 12,
                  "confirmation": {"enabled": True, "manifest": "confirmation/manifest.json"}},
    }
    campaign_path = root / "campaign.json"
    _write(campaign_path, campaign)
    checked = C.check(campaign_path)
    summary = C.run(campaign_path, root / "run", "SYNTHETIC_FIXTURE", checked["plan_sha256"])
    return {"status": "DEMO_COMPLETE", "campaign": str(campaign_path), "plan": checked["plan_sha256"],
            "summary": str(root / "run" / "summary.json"),
            "experiments": [(row["id"], row["status"], row["candidate"]) for row in summary["experiments"]],
            "confirmation": (summary["confirmation"] or {}).get("status", "NOT_RUN"),
            "configurations": summary["ledger"]["configurations"], "authorises": []}


def doctor():
    import sys
    checks = {"python": sys.version.split()[0], "python_ok": sys.version_info >= (3, 11)}
    try:
        import numpy, scipy, sklearn, statsmodels
        checks.update({"numpy": numpy.__version__, "scipy": scipy.__version__,
                       "sklearn": sklearn.__version__, "statsmodels": statsmodels.__version__})
        checks["dependencies_ok"] = True
    except Exception as error:
        checks["dependencies_ok"] = False
        checks["dependency_error"] = str(error)
    return {"status": "OK" if all(checks.get(k) for k in ("python_ok", "dependencies_ok")) else "FAIL", **checks,
            "authorises": []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("dataset-build"); p.add_argument("--raw", required=True); p.add_argument("--meta", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("dataset-verify"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("dataset-slice"); p.add_argument("--manifest", required=True); p.add_argument("--start", required=True); p.add_argument("--end", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("check"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("run"); p.add_argument("--manifest", required=True); p.add_argument("--out", required=True); p.add_argument("--owner", required=True); p.add_argument("--confirm", required=True)
    p = sub.add_parser("status"); p.add_argument("--out", required=True)
    p = sub.add_parser("report"); p.add_argument("--out", required=True)
    p = sub.add_parser("ledger"); p.add_argument("--path", required=True); p.add_argument("--campaign", required=True)
    p = sub.add_parser("memory"); p.add_argument("--root", required=True); p.add_argument("--text", default=""); p.add_argument("--tag", action="append", default=[])
    p = sub.add_parser("demo"); p.add_argument("--out", required=True)
    p = sub.add_parser("doctor")
    args = parser.parse_args(argv)
    try:
        if args.command == "dataset-build":
            manifest, path = D.build(args.raw, args.meta, args.out)
            return _print({"status": "BUILT", "manifest": str(path), "sha256": manifest["sha256"],
                           "rows": manifest["rows"], "entities": manifest["entities"], "authorises": []})
        if args.command == "dataset-verify":
            return _print(D.verify(args.manifest))
        if args.command == "dataset-slice":
            manifest, path = D.slice_panel(args.manifest, args.start, args.end, args.out)
            return _print({"status": "BUILT", "manifest": str(path), "sha256": manifest["sha256"],
                           "rows": manifest["rows"], "authorises": []})
        if args.command == "check":
            return _print(C.check(args.manifest))
        if args.command == "run":
            return _print(C.run(args.manifest, args.out, args.owner, args.confirm))
        if args.command == "status":
            return _print(C.status(args.out))
        if args.command == "report":
            print((Path(args.out) / "report.md").read_text(encoding="utf-8"))
            return 0
        if args.command == "ledger":
            return _print(L.Ledger(args.path).count(args.campaign))
        if args.command == "memory":
            return _print(M.query(M.load(args.root), args.text, args.tag))
        if args.command == "demo":
            return _print(demo(args.out))
        return _print(doctor())
    except (LabError, ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

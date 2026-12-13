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
from . import init as I
from . import ledger as L
from . import memory as M
from . import policy as P
from . import scout as S

def _json_arg(value):
    """Read a JSON argument or a file holding one."""
    raw = Path(value)
    if raw.is_file():
        return json.loads(raw.read_text(encoding="utf-8"))
    return json.loads(value)


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False, default=str))
    return code


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def _demo_experiments(count):
    """Three declared mechanisms, repeated only to rehearse campaign scale."""
    base = [
        {"id": "EXP-A", "hypothesis_id": "HYP-SYNTH-A", "family": "TREND",
         "comparison_family": "EW-Q20",
         "review_tier": "STANDARD", "tags": ["synthetic", "trend"],
         "tuning": {"grid": {"alpha": [0.001, 0.01, 0.1]}, "minimum_periods": 2},
         "specs": {"crucible": "specs/crucible.json", "whetstone": "specs/whetstone_a.json",
                   "temper": "specs/temper_a.json"}},
        {"id": "EXP-B", "hypothesis_id": "HYP-SYNTH-B", "family": "TREND",
         "comparison_family": "EW-Q20",
         "review_tier": "STANDARD", "tags": ["synthetic", "trend"],
         "specs": {"crucible": "specs/crucible.json", "whetstone": "specs/whetstone_b.json",
                   "temper": "specs/temper_a.json"}},
        {"id": "EXP-C", "hypothesis_id": "HYP-SYNTH-C", "family": "VALUE",
         "comparison_family": "EW-Q30",
         "review_tier": "HIGH", "tags": ["synthetic", "weak"],
         "specs": {"crucible": "specs/crucible.json", "whetstone": "specs/whetstone_c.json",
                   "temper": "specs/temper_c.json"}},
    ]
    result = []
    for index in range(count):
        source = base[index % len(base)]
        clone = {**source, "tags": list(source["tags"]), "specs": dict(source["specs"])}
        if index < len(base) and "tuning" in source:
            clone["tuning"] = {"grid": {"alpha": list(source["tuning"]["grid"]["alpha"])},
                               "minimum_periods": source["tuning"]["minimum_periods"]}
        if index >= len(base):
            clone.pop("tuning", None)
            clone["id"] = f"EXP-{index + 1:03d}"
            clone["hypothesis_id"] = f"HYP-SYNTH-{index + 1:03d}"
            # A distinct ridge penalty gives a distinct out-of-sample return
            # column. Identical columns are a degenerate PBO group, not more
            # evidence, so the scale rehearsal must not simply copy a strategy.
            clone["specs"]["whetstone"] = f"specs/whetstone_x{index - len(base)}.json"
        result.append(clone)
    return result


def demo(out, max_stage_runs=None, maximum_pbo=0.5, experiments=3, policy="ADAPTIVE_UCB1",
         execute=True, *, seed=20261209, signal_scale=1.0, entities=40, sparse=False,
         incremental=False, incremental_weight=0.5, cost_scale=1.0, contaminated=False):
    """One synthetic campaign to its first scientific refusal or confirmation."""
    root = Path(out)
    need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    need(type(cost_scale) in (int, float) and cost_scale > 0, "DEMO_COST_SCALE")
    need(isinstance(experiments, int) and 3 <= experiments <= 100, "DEMO_EXPERIMENTS")
    need(policy in {"FIXED", "ADAPTIVE_UCB1"}, "DEMO_POLICY")
    need(isinstance(contaminated, bool), "DEMO_CONTAMINATED")
    need(type(incremental_weight) in (int, float)
         and 0 <= incremental_weight <= 1, "DEMO_INCREMENTAL_WEIGHT")
    if max_stage_runs is None:
        # Reserved runs for this plan, with headroom. A smaller declared budget
        # is refused by the campaign's own preflight, not by the demo.
        max_stage_runs = 8 * experiments + 8
    root.mkdir(parents=True)
    start, days = date(2021, 1, 4), 400
    rng = random.Random(seed)
    paths = {}
    for entity in range(entities):
        price, stored = 100.0, []
        signals = [rng.gauss(0, 1) for _ in range(days)]
        noise_feature = [rng.gauss(0, 1) for _ in range(days)]
        near = [0.6 * signals[day] + 0.4 * noise_feature[day] for day in range(days)]
        weak = [0.05 * signals[day] + 0.95 * noise_feature[day] for day in range(days)]
        # An invalid proxy is drawn from its own stream, so every shared column
        # stays byte-identical to the clean twin. It never enters the target.
        invalid_names = ["a", "b", "c", *[f"x{index}" for index in range(max(0, experiments - 3))]]
        invalid = {name: [random.Random(f"{seed}:invalid:{entity}:{name}").gauss(0, 1)
                          for _ in range(days)] for name in invalid_names}
        pattern = [0.7, 0.5, 0.35, 0.25, 0.15, 0.08, 0.03]
        strengths = [pattern[index % len(pattern)] for index in range(max(0, experiments - 3))]
        extras = []
        for strength in strengths:
            other = [rng.gauss(0, 1) for _ in range(days)]
            extras.append([[strength * signals[day] + (1 - strength) * other[day]
                            for day in range(days)], strength])
        # The handoff trades at D+1 a prediction made at D. The target at D
        # must therefore be the return from D+1 to D+2, and that return must
        # depend on the signal at D.
        returns = [rng.gauss(0, 0.008)]
        returns += [0.008 * signal_scale * (signals[day - 1]
                                            + (incremental_weight * noise_feature[day - 1]
                                               if incremental else 0.0))
                    + rng.gauss(0, 0.008) for day in range(1, days)]
        # The last label matures beyond the price panel. Keep the main stream stable.
        returns.append(0.008 * signal_scale * (signals[-1]
                                               + (incremental_weight * noise_feature[-1]
                                                  if incremental else 0.0)) +
                       random.Random(f"{seed}:tail:{entity}").gauss(0, 0.008))
        for day in range(days):
            target = returns[day + 1]
            realised = (start + timedelta(days=day + 2)).isoformat()
            terminal = (-0.05 if (entity == 0 and day == days - 1) else None)
            stored.append((price, signals[day], target, noise_feature[day], near[day], weak[day],
                           tuple(feature[day] for feature, _ in extras),
                           tuple(invalid[name][day] for name in invalid_names), realised, terminal))
            price = max(price * (1 + returns[day]), 1.0)
        paths[entity] = stored
    header = ("date,entity,price,signal,signal_rev,target,x1,x1_b,x1_weak,noise,outcome,"
              "available_at,target_realised_at,price_adjusted,terminal_return")
    header += "".join(f",f{index}" for index in range(max(0, experiments - 3)))
    if contaminated:
        header += "".join(f",proxy_invalid_{name}" for name in invalid_names)
    rows = [header]
    for entity in range(entities):
        for day in range(days):
            when = (start + timedelta(days=day)).isoformat()
            price, signal, future, noise, near, weak, extra, proxies, realised, terminal = \
                paths[entity][day]
            row = (f"{when},E{entity:02d},{price:.8f},{signal:.10f},{-signal:.10f},"
                   f"{future:.10f},{signal:.10f},{near:.10f},{weak:.10f},{noise:.10f},"
                   f"{future:.10f},{when},{realised},{price:.8f},"
                   f"{'' if terminal is None else f'{terminal:.8f}'}")
            row += "".join(f",{value:.10f}" for value in extra)
            if contaminated:
                row += "".join(f",{value:.10f}" for value in proxies)
            rows.append(row)
    raw = root / "raw.csv"
    raw.write_text("\n".join(rows) + "\n", encoding="utf-8")
    meta = {
        "schema": "LAB_DATASET_META_V001", "dataset_id": "SYNTH-LAB-001", "version": "001",
        "fixture": "SYNTHETIC",
        "source": {"kind": "SYNTHETIC_FIXTURE", "name": "lab_v1 demo generator",
                   "licence": "SYNTHETIC_FIXTURE_ONLY", "received_at": "2026-12-09"},
        "columns": {"date": "date", "entity": "entity", "price": "price", "available_at": "available_at"},
        "universe": {"description": "40 synthetic entities, 400 consecutive dates", "survivorship": "UNKNOWN"},
        "known_defects": ["Synthetic random walk. No market claim."],
    }
    meta_path = root / "meta.json"
    _write(meta_path, meta)
    manifest, manifest_path = D.build(raw, meta_path, root / "dataset")
    selection, selection_path = D.slice_panel(
        manifest_path, start.isoformat(), (start + timedelta(days=167)).isoformat(), root / "selection")
    confirmation, confirmation_path = D.slice_panel(
        manifest_path, (start + timedelta(days=200)).isoformat(),
        (start + timedelta(days=399)).isoformat(), root / "confirmation")
    folds = []
    # Regular deployment versus the original fixture with long gaps in coverage.
    windows = (((100, 10), (120, 10), (140, 10), (160, 8)) if sparse else
               ((100, 17), (117, 17), (134, 17), (151, 17)))
    for test_day, length in windows:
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
    def whetstone(name, primary, params, baseline):
        return {"schema": "WHETSTONE_EVALUATION_SPEC_V002", "evaluation_id": name,
                "fixture": "SYNTHETIC", "question": "Does x1 predict the next-day target out of sample?",
                "dataset": placeholder,
                "variables": {"time": "date", "entity": "entity", "target": "target",
                              "features": ["x1"], "target_realised_at": "target_realised_at",
                              "decision_at": None, "transform": "CROSS_SECTIONAL_RANK"},
                "sample": {"min_train_rows": 500, "min_test_rows": 100},
                "validation": {"folds": folds, "embargo_periods": 0,
                               "target_horizon_periods": 1},
                "model": {"primary": primary, "params": params},
                "metrics": {"primary": "RANK_IC", "minimum_ic": 0.01,
                            "minimum_skill": 0.0001,
                            "baselines": ["TRAIN_MEAN", "PERSISTENCE"],
                            "ic_inference": {"method": "EWC", "overlap": 1}},
                "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None,
                                  "decision_clock": "ROW_CLOSE", "decision_time": None},
                "portfolio": {"holding_periods": 1},
                "notes": base_notes}
    whetstone_a = whetstone("WHT-LAB-A", "RIDGE", {"alpha": 1.0}, "TRAIN_MEAN")
    if incremental:
        # A positive control for complexity: the target needs both x1 and the
        # second cross-sectional feature, so a one-feature sort cannot capture
        # all of the signal.
        whetstone_a["variables"]["features"] = ["x1", "noise"]
        whetstone_a["metrics"]["baselines"] = ["TRAIN_MEAN", "PERSISTENCE",
                                                 "ONE_FEATURE_SORT", "EQUAL_WEIGHT_COMPOSITE"]
    whetstone_b = whetstone("WHT-LAB-B", "OLS", {}, "LINEAR")
    whetstone_b["variables"]["features"] = ["x1_b"]
    whetstone_b["question"] = "Does a near-copy synthetic feature predict the next-date target out of sample?"
    if incremental:
        whetstone_b["variables"]["features"] = ["x1_b", "noise"]
        whetstone_b["metrics"]["baselines"] = ["TRAIN_MEAN", "PERSISTENCE",
                                                 "ONE_FEATURE_SORT", "EQUAL_WEIGHT_COMPOSITE"]
    whetstone_c = whetstone("WHT-LAB-C", "OLS", {}, "TRAIN_MEAN")
    whetstone_c["variables"]["features"] = ["x1_weak"]
    whetstone_c["question"] = "Does a weak synthetic feature predict the next-date target out of sample?"
    if contaminated:
        # The target still depends on x1, but every declared decision input is
        # an independent invalid proxy. Crucible and both model experiments
        # must see no measured association. The proxies never enter the target.
        crucible["variables"]["predictors"] = ["proxy_invalid_a", "proxy_invalid_b",
                                               "proxy_invalid_c"]
        crucible["variables"]["primary"] = "proxy_invalid_a"
        crucible["inference"]["family"] = list(crucible["variables"]["predictors"])
        for spec, name in ((whetstone_a, "a"), (whetstone_b, "b"), (whetstone_c, "c")):
            spec["variables"]["features"] = [f"proxy_invalid_{name}"]
            spec["metrics"]["baselines"] = ["TRAIN_MEAN", "PERSISTENCE"]

    def temper(name, signal, ident):
        return {"schema": "TEMPER_BACKTEST_SPEC_V001", "backtest_id": ident, "fixture": "SYNTHETIC",
                "question": "Does the synthetic signal survive a simple cost model?",
                "dataset": placeholder,
                "variables": {"date": "date", "entity": "entity", "price": "price",
                              "signal": signal, "price_adjusted": "price_adjusted",
                              "terminal_return": "terminal_return"},
                "return_basis": "TOTAL_RETURN",
                "execution": {"signal_lag_dates": 1},
                "sample": {"start": None, "end": None, "min_entities": 10, "min_dates": 20},
                "portfolio": {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0, "rebalance_days": 1,
                              "weighting": "EQUAL", "volatility_lookback": None, "hold_mode": "DRIFT"},
                "costs": {"commission_bps": 0.5 * cost_scale,
                          "slippage_bps": 0.5 * cost_scale,
                          "short_borrow_bps_per_year": 50.0 * cost_scale},
                "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
                "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
                "notes": base_notes}
    specs = root / "specs"
    files = {
        "crucible": crucible, "whetstone_a": whetstone_a, "whetstone_b": whetstone_b,
        "whetstone_c": whetstone_c,
        "temper_a": temper("temper", "signal", "TMP-LAB-A"),
    }
    # A different portfolio rule is a different comparable family. It keeps the
    # weak strategy out of the strong family's PBO matrix, where a null member
    # would make the cross-trial Sharpe dispersion meaningless.
    files["temper_c"] = temper("temper_c", "signal", "TMP-LAB-C")
    files["temper_c"]["portfolio"] = {**files["temper_c"]["portfolio"], "quantile": 0.3}
    if experiments > 3:
        for index in range(experiments - 3):
            features = ([f"proxy_invalid_x{index}"] if contaminated else [f"f{index}"])
            spec = {**whetstone_a, "evaluation_id": f"WHT-LAB-X{index}",
                    "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
                    "variables": {**whetstone_a["variables"], "features": features},
                    "question": f"Variant {index + 1}: does synthetic feature f{index} predict the next-day target?"}
            files[f"whetstone_x{index}"] = spec
    for name, value in files.items():
        _write(specs / f"{name}.json", value)
    from . import programme as PR
    PR.create(root / "programme", programme_id="PRG-DEMO-001",
              owner="SYNTHETIC_FIXTURE",
              question="Can a declared synthetic signal run the full lab chain?",
              claim_grade="EXPLORATORY")
    campaign = {
        "schema": "LAB_CAMPAIGN_V002", "campaign_id": "LAB-DEMO-001", "fixture": "SYNTHETIC",
        "question": "Can a declared synthetic signal run the full lab chain and be confirmed once?",
        "dataset": {"manifest": "selection/manifest.json", "sha256": selection["sha256"]},
        "selection": {"policy": policy},
        "programme": {"root": "programme", "programme_id": "PRG-DEMO-001"},
        "experiments": _demo_experiments(experiments),
        "rules": {"max_experiments": experiments, "max_stage_runs": max_stage_runs,
                  "cost_multipliers": [1.0, 2.0, 3.0], "maximum_pbo": maximum_pbo,
                  "max_signal_age_days": 5,
                  "battle": {"ledger": "battle/ledger.jsonl", "subject": "SYNTH-NEXT-DAY",
                             "as_of": "2027-01-04", "horizon_end": "2027-01-05",
                             "forecast": 0.0,
                             "notes": "Synthetic scalar freeze after confirmation. Not an edge."},
                  "confirmation": {"enabled": True, "manifest": "confirmation/manifest.json"}},
    }
    campaign_path = root / "campaign.json"
    _write(campaign_path, campaign)
    checked = C.check(campaign_path)
    if not execute:
        return {"status": "DEMO_READY", "campaign": str(campaign_path),
                "plan": checked["plan_sha256"],
                "programme": str(root / "programme"),
                "experiments": experiments}
    summary = C.run(campaign_path, root / "run", "SYNTHETIC_FIXTURE", checked["plan_sha256"])
    return {"status": "DEMO_COMPLETE", "campaign": str(campaign_path), "plan": checked["plan_sha256"],
            "summary": str(root / "run" / "summary.json"),
            "experiments": [(row["id"], row["status"], row["candidate"]) for row in summary["experiments"]],
            "confirmation": (summary["confirmation"] or {}).get("status", "NOT_RUN"),
            "configurations": summary["ledger"]["configurations"],
            "pbo": summary["pbo"]["screen"],
            "battle": (summary.get("battle") or {}).get("status", "NOT_RUN"),
            "pbo_groups": [(group["group"], group["status"], group.get("screen"),
                            group.get("pbo"), group.get("experiments"))
                           for group in summary["pbo"]["groups"]],
            "candidates": [(row["experiment_id"], row.get("pbo_pass"), row.get("eligible"),
                            (row.get("final_evaluation") or {}).get("classification"),
                            (row.get("final_evaluation") or {}).get("trials"))
                           for row in summary["candidates"]],
            "tiers": summary["review_tiers"],
            "authorises": []}


def battle_demo(out, experiments=3):
    """One confirmed synthetic campaign, one frozen state, one forward lifecycle.

    The forward panel is synthetic and the held long names fall. The failure is
    retained in the scoreboard, the monitoring decision, the memory entry and
    the export. No market claim follows.
    """
    from . import battle_bridge as BRIDGE
    from . import battle_lifecycle as LIFE
    root = Path(out)
    need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    campaign = root / "lab"
    campaign_summary = demo(campaign, 40, 0.5, experiments)
    review = {"schema": BRIDGE.REVIEW_SCHEMA, "looks": [0.25, 0.5, 0.75, 1.0], "alpha": 0.05,
              "metric": "MEAN_NET_RETURN_VS_EXPECTATION", "min_observations": 5,
              "max_observations": 20, "stop_rule": "STOP_ACCRUAL",
              "spending": "OBRIEN_FLEMING"}
    review_path = root / "review.json"
    _write(review_path, review)
    panel, meta, dates, as_of = LIFE.forward_panel(campaign / "run", root / "forward", days=32)
    lifecycle = LIFE.run(campaign / "run", review=review, paper_notional=1_000_000.0,
                         panel=panel, meta=meta, out=root / "battle",
                         memory=str(root / "battle" / "armoury.jsonl"))
    return {"status": "DEMO_COMPLETE", "campaign": str(campaign),
            "campaign_confirmation": campaign_summary["confirmation"],
            "strategy_state_hash": lifecycle["strategy_state_hash"],
            "strategy_id": lifecycle["strategy_id"],
            "as_of": as_of, "forward_first_date": dates[0],
            "fixture": lifecycle["fixture"], "evidential_status": lifecycle["evidential_status"],
            "realized_strategy_return": lifecycle["realized_strategy_return"],
            "paper": lifecycle["paper"], "monitoring": lifecycle["monitoring"],
            "feedback": lifecycle["feedback"]["classification"],
            "forecasts": lifecycle["forecasts"],
            "execution_permitted": lifecycle["execution"]["execution_permitted"],
            "authorises": []}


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
    p = sub.add_parser("pit-build"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("pit-verify"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("pit-eligibility"); p.add_argument("--manifest", required=True)
    p.add_argument("--purpose", default="DEMO", choices=("DEMO", "RETROSPECTIVE_PILOT", "LIVE_PILOT"))
    p.add_argument("--requires-features", action="store_true")
    p = sub.add_parser("pit-slice"); p.add_argument("--manifest", required=True); p.add_argument("--start", required=True); p.add_argument("--end", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("investigation"); p.add_argument("--request", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("campaign-from-handoff")
    p.add_argument("--handoff", required=True); p.add_argument("--out", required=True)
    p.add_argument("--campaign-id", required=True); p.add_argument("--question", required=True)
    p.add_argument("--dataset", required=True); p.add_argument("--dataset-sha256", required=True)
    p.add_argument("--specs", required=True, help="JSON mapping experiment id to three spec paths")
    p.add_argument("--rules", required=True, help="JSON budget block")
    p.add_argument("--fixture", default="SYNTHETIC"); p.add_argument("--memory-root")
    p.add_argument("--programme-id"); p.add_argument("--programme-root")
    p.add_argument("--maximum-pbo", type=float)
    p = sub.add_parser("investigation-verify"); p.add_argument("--handoff", required=True)
    p = sub.add_parser("evidence-plan"); p.add_argument("--request", required=True); p.add_argument("--catalogue", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("pit-demo"); p.add_argument("--out", required=True)
    p = sub.add_parser("check"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("run"); p.add_argument("--manifest", required=True); p.add_argument("--out", required=True); p.add_argument("--owner", required=True); p.add_argument("--confirm", required=True)
    p = sub.add_parser("status"); p.add_argument("--out", required=True)
    p = sub.add_parser("report"); p.add_argument("--out", required=True)
    p = sub.add_parser("index"); p.add_argument("--root", required=True); p.add_argument("--kind", default=None)
    p = sub.add_parser("locks"); p.add_argument("--root", required=True)
    p = sub.add_parser("recover"); p.add_argument("--out", required=True)
    p = sub.add_parser("resources"); p.add_argument("--root", required=True)
    p = sub.add_parser("diagnose"); p.add_argument("--text", required=True)
    p = sub.add_parser("dataset-custody"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("source-catalogue")
    p = sub.add_parser("source-coverage"); p.add_argument("--require", action="append", required=True)
    p = sub.add_parser("acquire-plan"); p.add_argument("--source", required=True); p.add_argument("--url", required=True)
    p = sub.add_parser("acquire"); p.add_argument("--source", required=True); p.add_argument("--url", required=True)
    p.add_argument("--out", required=True); p.add_argument("--credential-env")
    p.add_argument("--credential-header"); p.add_argument("--secret-query")
    p.add_argument("--max-bytes", type=int, default=64 * 1024 * 1024); p.add_argument("--timeout", type=float, default=120.0)
    p = sub.add_parser("acquire-verify"); p.add_argument("--receipt", required=True)
    p = sub.add_parser("derive"); p.add_argument("--receipt", required=True); p.add_argument("--adapter", required=True)
    p.add_argument("--options", default="{}"); p.add_argument("--out", required=True)
    p = sub.add_parser("derive-verify"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("feature-build"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("feature-verify"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("population-build"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("population-verify"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("tiers")
    p = sub.add_parser("reproduce"); p.add_argument("--left", required=True); p.add_argument("--right", required=True)
    p = sub.add_parser("repro-record"); p.add_argument("--root", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("repro-verify"); p.add_argument("--root", required=True); p.add_argument("--record", required=True)
    p = sub.add_parser("reproduce-demo"); p.add_argument("--out", required=True)
    # The demo needs at least three experiments, so the same floor applies here.
    p.add_argument("--experiments", type=int, default=3)
    p.add_argument("--max-stage-runs", type=int, default=40)
    p = sub.add_parser("ledger"); p.add_argument("--path", required=True); p.add_argument("--campaign", required=True)
    p = sub.add_parser("memory"); p.add_argument("--root", required=True); p.add_argument("--text", default=""); p.add_argument("--tag", action="append", default=[])
    p = sub.add_parser("demo"); p.add_argument("--out", required=True)
    p.add_argument("--experiments", type=int, default=3)
    p.add_argument("--max-stage-runs", type=int, default=None)
    p = sub.add_parser("battle-strategy"); p.add_argument("--campaign", required=True)
    p.add_argument("--review", required=True); p.add_argument("--paper-notional", type=float, required=True)
    p.add_argument("--out", required=True); p.add_argument("--strategy-id")
    p.add_argument("--frozen-at"); p.add_argument("--supersedes"); p.add_argument("--revision-reason")
    p.add_argument("--ledger")
    p = sub.add_parser("battle-strategy-verify"); p.add_argument("--campaign", required=True)
    p.add_argument("--strategy", required=True); p.add_argument("--bindings", required=True)
    p = sub.add_parser("battle-lifecycle"); p.add_argument("--campaign", required=True)
    p.add_argument("--review", required=True); p.add_argument("--paper-notional", type=float, required=True)
    p.add_argument("--panel", required=True); p.add_argument("--meta", required=True)
    p.add_argument("--out", required=True); p.add_argument("--ledger"); p.add_argument("--memory")
    p.add_argument("--strategy-id"); p.add_argument("--frozen-at")
    p = sub.add_parser("battle-demo"); p.add_argument("--out", required=True)
    p.add_argument("--experiments", type=int, default=3)
    p.add_argument("--max-stage-runs", type=int, default=40)
    p = sub.add_parser("doctor")
    p = sub.add_parser("init"); p.add_argument("--plan", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("handoff-v2"); p.add_argument("--objective-sha256", required=True)
    p.add_argument("--lane", required=True); p.add_argument("--batch-id", required=True)
    p.add_argument("--provider", required=True); p.add_argument("--cards", required=True)
    p.add_argument("--deferred", default="[]"); p.add_argument("--dropped", default="[]")
    p.add_argument("--out", required=True)
    p = sub.add_parser("adaptive-compile"); p.add_argument("--programme", required=True)
    p.add_argument("--run", required=True); p.add_argument("--experiment", required=True)
    p.add_argument("--child", required=True); p.add_argument("--dimension", required=True)
    p.add_argument("--change", required=True); p.add_argument("--justification", required=True)
    p.add_argument("--evidence", default="{}")
    p = sub.add_parser("adaptive-execute"); p.add_argument("--programme", required=True)
    p.add_argument("--manifest", required=True); p.add_argument("--out", required=True)
    p.add_argument("--owner", required=True); p.add_argument("--approval")
    p.add_argument("--authorised", action="store_true")
    p = sub.add_parser("objective"); p.add_argument("--path", required=True)
    p = sub.add_parser("scout")
    p.add_argument("--batch", required=True); p.add_argument("--reply", required=True)
    p.add_argument("--stage1"); p.add_argument("--out", required=True)
    p.add_argument("--lane", default="FORGE_CONTROL"); p.add_argument("--live", action="store_true")
    p = sub.add_parser("interpret"); p.add_argument("--out", required=True)
    p.add_argument("--write-memory", action="store_true"); p.add_argument("--memory")
    p = sub.add_parser("progress"); p.add_argument("--programme", required=True)
    p = sub.add_parser("next"); p.add_argument("--programme", required=True)
    p = sub.add_parser("programme"); p.add_argument("--root", required=True)
    p.add_argument("--action", required=True, choices=("init", "status", "close", "list"))
    p.add_argument("--id"); p.add_argument("--owner"); p.add_argument("--question")
    p.add_argument("--claim-grade", choices=("EXPLORATORY", "CONFIRMATORY"))
    p.add_argument("--run"); p.add_argument("--status", choices=("COMPLETE", "FAILED", "ABANDONED"))
    p.add_argument("--trials", type=int, default=0); p.add_argument("--reason")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            return _print(I.build(args.plan, args.out))
        if args.command == "handoff-v2":
            from src.research.intelligence_v1 import operational as OP
            value = OP.handoff_v2(
                objective_sha256=args.objective_sha256, lane=args.lane,
                batch_id=args.batch_id, provider=_json_arg(args.provider),
                cards=_json_arg(args.cards), deferred=_json_arg(args.deferred),
                dropped=_json_arg(args.dropped))
            path = Path(args.out)
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
            if path.exists():
                return _print({"status": "REFUSED", "reason": "HANDOFF_EXISTS", "authorises": []}, 2)
            path.write_bytes(raw)
            return _print({"status": "HANDOFF_WRITTEN", "handoff": str(path),
                           "sha256": value["handoff_sha256"], "authorises": []})
        if args.command == "adaptive-compile":
            from . import adaptive as AD
            return _print(AD.compile(args.programme, args.run, args.experiment,
                                     child_id=args.child, dimension=args.dimension,
                                     change=_json_arg(args.change),
                                     justification=args.justification,
                                     evidence=_json_arg(args.evidence)))
        if args.command == "adaptive-execute":
            from . import adaptive as AD
            return _print(AD.execute(args.programme, args.manifest, args.out, args.owner,
                                     approval=args.approval, authorised=args.authorised))
        if args.command == "objective":
            return _print(I.validate_objective(args.path))
        if args.command == "scout":
            return _print(I.scout_offline(args.batch, args.reply, args.out, args.lane,
                                          args.stage1, args.live))
        if args.command == "interpret":
            return _print(I.interpret_run(args.out, write_memory=args.write_memory,
                                          memory_root=args.memory))
        if args.command == "progress":
            return _print(I.progress(args.programme))
        if args.command == "next":
            return _print(I.next_action(args.programme))
        if args.command == "programme":
            return _print(I.programme_command(
                args.root, args.action, programme_id=args.id, owner=args.owner,
                question=args.question, claim_grade=args.claim_grade, run_id=args.run,
                status=args.status, trials=args.trials, reason=args.reason))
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
        if args.command == "pit-build":
            from . import pit
            manifest, path = pit.build(args.spec, args.out)
            return _print({"status": "BUILT", "manifest": str(path), "sha256": manifest["sha256"],
                           "rows": manifest["rows"], "entities": manifest["entities"],
                           "quality_status": manifest["quality_status"], "authorises": []})
        if args.command == "pit-verify":
            return _print(D.verify(args.manifest))
        if args.command == "pit-eligibility":
            from . import eligibility
            result = eligibility.evaluate(args.manifest, args.purpose,
                                          requires_features=args.requires_features)
            return _print(result, 0 if result["status"] != "REFUSED" else 2)
        if args.command == "pit-slice":
            manifest, path = D.slice_panel(args.manifest, args.start, args.end, args.out)
            return _print({"status": "BUILT", "manifest": str(path), "scope": manifest["scope"],
                           "sha256": manifest["sha256"], "rows": manifest["rows"], "authorises": []})
        if args.command == "campaign-from-handoff":
            from . import consumer as CO
            return _print(CO.build(args.handoff, args.out, campaign_id=args.campaign_id,
                                   question=args.question,
                                   dataset={"manifest": args.dataset,
                                            "sha256": args.dataset_sha256},
                                   specs=_json_arg(args.specs), rules=_json_arg(args.rules),
                                   fixture=args.fixture, memory_root=args.memory_root,
                                   maximum_pbo=args.maximum_pbo,
                                   programme_id=args.programme_id,
                                   programme_root=args.programme_root))
        if args.command == "investigation":
            from . import investigation
            handoff, path = investigation.build(args.request, args.out)
            return _print({"status": "HANDOFF_WRITTEN", "handoff": str(path),
                           "readiness": handoff["readiness"], "tier": handoff["review"]["tier"],
                           "eligibility": handoff["eligibility"]["status"],
                           "blockers": handoff["blockers"], "authorises": []})
        if args.command == "investigation-verify":
            from . import investigation
            return _print(investigation.verify(args.handoff))
        if args.command == "evidence-plan":
            from . import evidence_plan
            return _print(evidence_plan.plan(args.request, args.catalogue, args.out))
        if args.command == "pit-demo":
            from . import evidence_demo
            return _print(evidence_demo.run(args.out))
        if args.command == "check":
            checked = C.check(args.manifest)
            # A refused plan is not a ready plan: an owner script or CI job must
            # not treat exit 0 as approval.
            return _print(checked, 2 if checked.get("status") == "REFUSED" else 0)
        if args.command == "run":
            C.require_programme(args.manifest)
            return _print(C.run(args.manifest, args.out, args.owner, args.confirm))
        if args.command == "status":
            return _print(C.status(args.out))
        if args.command == "report":
            print((Path(args.out) / "report.md").read_text(encoding="utf-8"))
            return 0
        if args.command == "index":
            from . import ops
            return _print(ops.index(args.root, args.kind))
        if args.command == "locks":
            from . import ops
            return _print(ops.locks(args.root))
        if args.command == "recover":
            from . import ops
            result = ops.recover(args.out)
            return _print(result, 0 if result["status"] in ("COMPLETE", "RECOVERABLE") else 2)
        if args.command == "resources":
            from . import ops
            return _print(ops.resources(args.root))
        if args.command == "diagnose":
            from . import ops
            return _print(ops.diagnose(args.text))
        if args.command == "dataset-custody":
            from src.research.quarry_v1 import dataset_custody
            return _print(dataset_custody.build(args.spec, args.out))
        if args.command == "source-catalogue":
            from . import sources
            return _print(sources.catalogue())
        if args.command == "source-coverage":
            from . import sources
            return _print(sources.coverage_report(args.require))
        if args.command == "acquire-plan":
            from . import acquire as A
            return _print(A.plan(args.source, args.url))
        if args.command == "acquire":
            from . import acquire as A
            receipt, path = A.fetch(args.source, args.url, args.out,
                                    timeout_s=args.timeout, max_bytes=args.max_bytes,
                                    credential_env=args.credential_env,
                                    credential_header=args.credential_header,
                                    secret_query=args.secret_query)
            return _print({**A.describe(receipt), "receipt": str(path)})
        if args.command == "acquire-verify":
            from . import acquire as A
            return _print(A.verify(args.receipt))
        if args.command == "derive":
            from . import ingest as ING
            manifest, path = ING.derive(args.receipt, args.adapter, args.out,
                                        options=_json_arg(args.options))
            return _print({"status": "DERIVED", "manifest": str(path),
                           "tables": sorted(manifest["tables"]),
                           "facts": manifest["facts"], "authorises": []})
        if args.command == "derive-verify":
            from . import ingest as ING
            return _print(ING.verify(args.manifest))
        if args.command == "feature-build":
            from . import features as F
            manifest, path = F.build(args.spec, args.out)
            return _print({"status": "BUILT", "manifest": str(path),
                           "sha256": manifest["sha256"], "rows": manifest["rows"],
                           "entities": manifest["entities"],
                           "coverage": manifest["coverage"], "authorises": []})
        if args.command == "feature-verify":
            from . import features as F
            return _print(F.verify(args.manifest))
        if args.command == "population-build":
            from . import population as P
            manifest, path = P.build(args.spec, args.out)
            return _print({"status": "BUILT", "manifest": str(path),
                           "sha256": manifest["sha256"], "rows": manifest["rows"],
                           "entities": manifest["entities"],
                           "exclusions": manifest["exclusions"], "authorises": []})
        if args.command == "population-verify":
            from . import population as P
            return _print(P.verify(args.manifest))
        if args.command == "tiers":
            from src.research.study_readiness_v1 import tiers
            return _print(tiers.matrix())
        if args.command == "reproduce":
            from . import repro
            result = repro.compare(args.left, args.right)
            return _print(result, 0 if result["status"] == "SUBSTANTIVE_MATCH" else 2)
        if args.command == "repro-record":
            from . import repro
            return _print(repro.record(args.root, args.out))
        if args.command == "repro-verify":
            from . import repro
            result = repro.verify_record(args.root, args.record)
            return _print(result, 0 if result["status"] == "SUBSTANTIVE_MATCH" else 2)
        if args.command == "reproduce-demo":
            from . import repro
            root = Path(args.out)
            root.mkdir(parents=True, exist_ok=False)
            first = demo(root / "first", args.max_stage_runs, 0.5, args.experiments)
            second = demo(root / "second", args.max_stage_runs, 0.5, args.experiments)
            compared = repro.compare(root / "first", root / "second")
            replayed = repro.reproduce(root / "first")
            return _print({
                "status": compared["status"], "plans": [first["plan"], second["plan"]],
                "same_plan": first["plan"] == second["plan"],
                "counts": compared["counts"], "differing": compared["differing"],
                "replay": replayed["status"], "replay_failures": replayed["failures"],
                "limitations": compared["limitations"], "authorises": []},
                0 if compared["status"] == "SUBSTANTIVE_MATCH" else 2)
        if args.command == "ledger":
            return _print(L.Ledger(args.path).count(args.campaign))
        if args.command == "memory":
            return _print(M.query(M.load(args.root), args.text, args.tag))
        if args.command == "demo":
            return _print(demo(args.out, args.max_stage_runs, 0.5, args.experiments))
        if args.command == "battle-strategy":
            from . import battle_bridge as BRIDGE
            review = json.loads(Path(args.review).read_text(encoding="utf-8"))
            strategy, bindings = BRIDGE.build(
                args.campaign, review=review, paper_notional=args.paper_notional,
                strategy_id=args.strategy_id, frozen_at=args.frozen_at,
                supersedes=args.supersedes, revision_reason=args.revision_reason)
            strategy_path, bindings_path = BRIDGE.write(strategy, bindings, args.out)
            result = {"status": "STRATEGY_WRITTEN", "strategy": str(strategy_path),
                      "bindings": str(bindings_path),
                      "strategy_id": strategy["strategy_id"],
                      "strategy_state_hash": bindings["strategy_state_hash"],
                      "fixture": strategy["fixture"],
                      "checks": bindings["checks"], "authorises": []}
            if args.ledger:
                result["frozen"] = BRIDGE.freeze(args.ledger, strategy, bindings)
            return _print(result)
        if args.command == "battle-strategy-verify":
            from . import battle_bridge as BRIDGE
            strategy = json.loads(Path(args.strategy).read_text(encoding="utf-8"))
            bindings = json.loads(Path(args.bindings).read_text(encoding="utf-8"))
            return _print(BRIDGE.verify(args.campaign, strategy, bindings))
        if args.command == "battle-lifecycle":
            from . import battle_lifecycle as LIFE
            review = json.loads(Path(args.review).read_text(encoding="utf-8"))
            return _print(LIFE.run(args.campaign, review=review,
                                   paper_notional=args.paper_notional, panel=args.panel,
                                   meta=args.meta, out=args.out, ledger=args.ledger,
                                   memory=args.memory, strategy_id=args.strategy_id,
                                   frozen_at=args.frozen_at))
        if args.command == "battle-demo":
            return _print(battle_demo(args.out, args.experiments))
        return _print(doctor())
    except (LabError, ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

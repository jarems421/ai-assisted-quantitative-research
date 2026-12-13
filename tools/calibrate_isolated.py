"""Isolated synthetic calibration runner for PHASE_B_PROPOSAL_V002.

Two layers, one tool:

* ``method`` sends a pure IC series into the production inference functions.
* ``stage`` runs the real Whetstone V002 path once per arm on the same panel.

The runner writes one JSONL row per assignment and arm. A plan line is first and
a reconciliation line is last. An exception keeps its assignment in the
denominator. A real dispatch above 1,000 assignments needs a gate report from a
completed smaller run of the same plan. A challenge run needs the frozen seed
file, a validation report hash and an unused output path.

This tool does not read real data, call a provider, open a confirmation panel or
authorise a study. It does not start Phase B by itself.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
import time
import tracemalloc
from datetime import date, timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import claims as CL
from src.research.lab_v1 import calibration_worlds as W
from src.research.lab_v1 import inference_v2 as I2
from src.research.whetstone_v1 import contract as WHC
from src.research.whetstone_v1 import engine as E
from src.research.whetstone_v1 import engine_v2 as E2

SCHEMA = "CALIBRATION_ISOLATED_RUN_V001"
ARMS = ("R0", "C1", "L1")
METHOD_ARMS = ("EWC", "HAC")
GATE_LIMIT = 1000
PROGRAMME_ALPHA = 0.05
ENGINE_VERSION = "WHETSTONE_V004"
# Frozen hash of reports/pre_phase_b_corrective/phase_b_challenge_seeds_v001.txt.
CHALLENGE_SEED_SHA256 = (
    "ad673cd553878a7d3d1e640eb523fa6701e320f3abff660bbb2bc4993cb29acb")
SEED_RULE = 'int(sha256(f"{GENERATOR_VERSION}|{world}|{partition}|{index}")[:8], 16)'


class RefitMismatch(RuntimeError):
    """The independent refit does not reproduce the engine's fold receipt."""


def seed_for(world, partition, index):
    raw = f"{W.GENERATOR_VERSION}|{world}|{partition}|{index}".encode()
    return int(hashlib.sha256(raw).hexdigest()[:8], 16)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def plan(layer, world, partition, count, output, *, periods=78, gate_report=None,
         challenge_seed_file=None, validation_report_sha256=None):
    if layer == "method" and world not in W.METHOD_WORLDS:
        raise ValueError(f"METHOD_WORLD_UNKNOWN: {world}")
    if layer == "stage" and world not in W.STAGE_WORLDS:
        raise ValueError(f"STAGE_WORLD_UNKNOWN: {world}")
    if partition not in {"engineering", "development", "validation", "challenge"}:
        raise ValueError("PARTITION_UNKNOWN")
    if type(count) is not int or not 1 <= count <= 100000:
        raise ValueError("COUNT_OUTSIDE_RANGE")
    arms = METHOD_ARMS if layer == "method" else ARMS
    value = {
        "schema": SCHEMA, "kind": "PLAN", "layer": layer, "world": world,
        "partition": partition, "count": count, "arms": list(arms),
        "rows_expected": count * len(arms), "periods": periods,
        "generator_version": W.GENERATOR_VERSION, "engine_version": ENGINE_VERSION,
        "seed_rule": SEED_RULE, "programme_alpha": PROGRAMME_ALPHA,
        "output": str(output), "gate_report": str(gate_report) if gate_report else None,
        "challenge_seed_file": (str(challenge_seed_file)
                                if challenge_seed_file else None),
        "challenge_seed_sha256": CHALLENGE_SEED_SHA256,
        "validation_report_sha256": validation_report_sha256,
        "authorises": [],
    }
    value["gate_sha256"] = _study_key(value)
    value["plan_sha256"] = hashlib.sha256(_canonical(value).encode()).hexdigest()
    return value


def _study_key(value):
    """The gate identity: what is calibrated, not how many rows or where."""
    body = {key: value.get(key) for key in
            ("schema", "layer", "world", "arms", "periods",
             "generator_version", "engine_version", "seed_rule",
             "programme_alpha")}
    return hashlib.sha256(_canonical(body).encode()).hexdigest()


def _gate_ok(path, gate_sha):
    """A gate report must reconcile exactly and name the same study."""
    path = Path(path)
    if not path.is_file():
        return False
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    if len(lines) < 2:
        return False
    head, tail = lines[0], lines[-1]
    if head.get("kind") != "PLAN" or head.get("gate_sha256") != gate_sha:
        return False
    if head.get("count", GATE_LIMIT + 1) > GATE_LIMIT:
        return False
    if tail.get("kind") != "RECONCILIATION":
        return False
    if tail.get("expected") != head.get("count"):
        return False
    if tail.get("expected") != tail.get("written", -1) + tail.get("fatal", -1):
        return False
    return all(tail.get(key) is not None for key in
               ("per_assignment_seconds", "setup_seconds", "peak_memory_bytes"))


def _write_panel(rows, features, path):
    columns = ["date", "entity", "target", "target_realised_at", *features]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in columns})
    return _sha(path)


def arm_spec(arm, truth, panel, dataset_sha):
    if arm not in ARMS:
        raise ValueError(f"ARM_UNKNOWN: {arm}")
    spec = {
        "schema": "WHETSTONE_EVALUATION_SPEC_V002",
        "evaluation_id": f"WHT-CAL-{arm}",
        "fixture": "SYNTHETIC",
        "question": "Does the declared synthetic relation survive the frozen gate path?",
        "dataset": {"path": str(panel), "format": "CSV", "sha256": dataset_sha},
        "variables": {"time": "date", "entity": "entity", "target": "target",
                      "features": list(truth["features"]),
                      "target_realised_at": "target_realised_at",
                      "decision_at": None, "transform": "CROSS_SECTIONAL_RANK"},
        "sample": {"min_train_rows": 200, "min_test_rows": 40},
        "validation": {"folds": [], "embargo_periods": 0,
                       "target_horizon_periods": 1},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.01, "minimum_skill": 0.0001,
                    "baselines": ["TRAIN_MEAN", "PERSISTENCE"],
                    "ic_inference": {"method": "EWC", "overlap": 1}},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None,
                          "decision_clock": "ROW_CLOSE", "decision_time": None},
        "portfolio": {"holding_periods": 1},
        "notes": "Isolated synthetic calibration only. Not evidence about any market.",
    }
    if arm in {"C1", "L1"}:
        spec["metrics"].update({"baseline_selection": "FIXED",
                                "primary_baseline": "PERSISTENCE"})
    if arm == "L1":
        spec["metrics"]["ic_inference"] = {"method": "HAC", "lags": 1}
    spec["validation"]["folds"] = C._confirmation_folds(spec, panel)
    test_dates = len({day for fold in spec["validation"]["folds"]
                      for day in sorted({row["date"] for row in _panel_rows(panel)})
                      if fold["test_start"] <= day <= fold["test_end"]})
    if test_dates < 78:
        raise ValueError(f"CONFIRMATION_TEST_DATES_TOO_FEW: {test_dates}")
    if test_dates < 36:
        raise ValueError(f"CONFIRMATION_PAIRED_DATES_TOO_FEW: {test_dates}")
    WHC.validate_spec(spec)
    return spec


def _panel_rows(panel):
    with Path(panel).open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _refit(panel, spec, result):
    """Refit each fold outside the engine and compare its parameter receipt."""
    rows = _panel_rows(panel)
    features = spec["variables"]["features"]
    signs = []
    for fold in result["folds"]:
        train = [row for row in rows
                 if fold["train_start"] <= row["date"] <= fold["train_end"]
                 and row["target_realised_at"] < fold["first_test_decision"]]
        x = np.asarray([[float(row[name]) for name in features] for row in train])
        y = np.asarray([float(row["target"]) for row in train])
        from sklearn.linear_model import Ridge
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        model = make_pipeline(StandardScaler(), Ridge(alpha=1.0, random_state=0))
        model.fit(x, y)
        if fold.get("parameters") != {"alpha": 1.0}:
            raise RefitMismatch(f"REFIT_PARAMETERS: {fold.get('parameters')}")
        coefficient = float(np.asarray(model[-1].coef_).reshape(-1)[0])
        signs.append(1.0 if coefficient >= 0 else -1.0)
    if len(set(signs)) > 1:
        raise RefitMismatch("REFIT_SIGN_UNSTABLE")
    return signs[0]


def _wrap(result):
    return {"analysis": {"metrics": result.get("metrics") or {}}}


def _stage_rows(assignment, truth, panel, dataset_sha):
    specs = {arm: arm_spec(arm, truth, panel, dataset_sha) for arm in ARMS}
    results = {arm: E2.evaluate(specs[arm], panel) for arm in ARMS}
    if any(results["R0"]["predictions"] != results[arm]["predictions"] for arm in ARMS[1:]):
        raise RuntimeError("ARM_PREDICTIONS_DIFFER")
    keys = ("fold", "train_start", "train_end", "test_start", "test_end",
            "parameters", "parameter_basis", "first_test_decision")
    def dates(result):
        return [{key: fold.get(key) for key in keys} for fold in result["folds"]]
    if any(dates(results["R0"]) != dates(results[arm]) for arm in ARMS[1:]):
        raise RuntimeError("ARM_DATES_DIFFER")
    true_ic = truth.get("true_ic")
    refit = None
    if len(truth["features"]) == 1 and true_ic is not None:
        refit = _refit(panel, specs["R0"], results["R0"])
        if truth["world"] == "P1":
            entities = len({row["entity"] for row in _panel_rows(panel)})
            seed = int(hashlib.sha256(assignment.encode()).hexdigest()[:8], 16)
            true_ic = refit * W.p1_conditional_ic(truth["effect"], entities,
                                                  seed=seed)
    declared = {key: value for key, value in truth.items() if key != "effect"}
    output = []
    for arm in ARMS:
        result = results[arm]
        wrapped = _wrap(result)
        value, basis = CL.effect_ci(wrapped)
        output.append({
            "kind": "STAGE", "assignment_id": assignment, "arm": arm,
            "world": truth["world"], "seed": None, "generator_version": W.GENERATOR_VERSION,
            "engine_version": ENGINE_VERSION,
            "spec_sha256": hashlib.sha256(_canonical(specs[arm]).encode()).hexdigest(),
            "truth": {**declared, "true_ic": true_ic},
            "ic_periods": result["metrics"].get("ic_periods"),
            "paired_periods": result["metrics"].get("paired_ic_difference_periods"),
            "mean_ic": result["metrics"].get("mean_rank_ic"),
            "primary_p": CL.p_value(wrapped), "paired_p": CL.paired_p_value(wrapped),
            "joint_p": CL.joint_p_value(wrapped), "classification": result["classification"],
            "ci": value, "ci_basis": basis,
            "comparator": result["metrics"].get("baseline"),
            "rmse_selected_comparator": (result["metrics"].get("baseline_selection") or {})
            .get("rmse_selected_comparator"),
            "params_by_fold": result["model"].get("params_by_fold"),
            "refit": {"sign": refit, "checked": refit is not None},
            "primary_significant": CL.p_value(wrapped) is not None
            and CL.p_value(wrapped) < PROGRAMME_ALPHA,
        })
    return output


def _method_rows(assignment, world, seed, periods):
    series = W.ic_series(world, seed, periods, draws=1)[0]
    output = []
    ewc = I2.ewc_mean(series.tolist(), overlap=0)
    hac_t, hac_p = E._hac_mean(series, 1)
    for arm, p_value, resolution, statistic in (
            ("EWC", ewc["p_value"], ewc.get("resolution"), ewc["t"]),
            ("HAC", hac_p, None, hac_t)):
        output.append({
            "kind": "METHOD", "assignment_id": assignment, "arm": arm,
            "world": world, "seed": seed, "generator_version": W.GENERATOR_VERSION,
            "engine_version": "LAB_INFERENCE_V002",
            "metrics_version": "EWC_V002" if arm == "EWC" else "HAC_ENGINE_V002",
            "periods": periods, "mean_ic": float(np.mean(series)),
            "statistic": statistic, "primary_p": p_value, "resolution": resolution,
            "truth": {"world": world, "true_ic": 0.0, "coverage": False},
            "reject": bool(p_value is not None and p_value < PROGRAMME_ALPHA
                           and resolution is None),
        })
    return output


def _fatal_row(assignment, arm, error):
    return {"kind": "FATAL_ERROR", "assignment_id": assignment, "arm": arm,
            "world": assignment.split("-", 1)[0],
            "status": "FATAL_ERROR", "error_class": type(error).__name__,
            "error_reason": str(error)[:500], "completed": False}


def run(prepared, output, approve_jobs):
    if approve_jobs != prepared["count"]:
        raise ValueError(f"APPROVAL_REQUIRED: pass --approve-jobs {prepared['count']}")
    if output.exists():
        raise ValueError("OUTPUT_EXISTS: refuse to overwrite a calibration log")
    if prepared["partition"] == "engineering" and prepared["count"] > 100:
        raise ValueError("ENGINEERING_LIMIT: engineering diagnostics allow at most 100")
    if prepared["count"] > GATE_LIMIT:
        if not prepared.get("gate_report") or not _gate_ok(
                prepared["gate_report"], prepared["gate_sha256"]):
            raise ValueError("THROUGHPUT_GATE_REQUIRED")
    challenge_seeds = None
    if prepared["partition"] == "challenge":
        marker = output.parent / "CHALLENGE_OPENED.json"
        if marker.exists():
            raise ValueError("CHALLENGE_ALREADY_OPENED")
        seed_file = Path(prepared["challenge_seed_file"] or "")
        if not seed_file.is_file() or _sha(seed_file) != CHALLENGE_SEED_SHA256:
            raise ValueError("CHALLENGE_SEED_FILE_CHANGED")
        if not prepared.get("validation_report_sha256"):
            raise ValueError("CHALLENGE_VALIDATION_REPORT_REQUIRED")
        challenge_seeds = [int(line.strip(), 16) for line in
                           seed_file.read_text(encoding="utf-8").splitlines()
                           if line.strip()]
        if len(challenge_seeds) < prepared["count"]:
            raise ValueError("CHALLENGE_SEED_FILE_TOO_SHORT")
        marker.parent.mkdir(parents=True, exist_ok=True)
        try:
            with marker.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps({"plan_sha256": prepared["plan_sha256"]}) + "\n")
        except FileExistsError as error:
            raise ValueError("CHALLENGE_ALREADY_OPENED") from error
    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    setup_seconds = None
    written = fatal = rows = 0
    per_assignment, peaks = [], []
    failure = None
    opened = output.open("x", encoding="utf-8", newline="\n")
    try:
        opened.write(json.dumps(prepared, sort_keys=True, allow_nan=False) + "\n")
        opened.flush()
        setup_seconds = time.perf_counter() - started
        for index in range(prepared["count"]):
            assignment = f"{prepared['world']}-{prepared['partition']}-{index:06d}"
            seed = (challenge_seeds[index] if challenge_seeds is not None else
                    seed_for(prepared["world"], prepared["partition"], index))
            tracemalloc.start()
            start = time.perf_counter()
            stopped = None
            try:
                if prepared["layer"] == "stage":
                    truth_rows, truth = W.world(prepared["world"], seed)
                    with tempfile.TemporaryDirectory() as tmp:
                        panel = Path(tmp) / "panel.csv"
                        dataset_sha = _write_panel(truth_rows, truth["features"], panel)
                        for row in _stage_rows(assignment, truth, panel, dataset_sha):
                            row["seed"] = seed
                            opened.write(json.dumps(row, sort_keys=True,
                                                    allow_nan=False) + "\n")
                            rows += 1
                else:
                    for row in _method_rows(assignment, prepared["world"], seed,
                                            prepared["periods"]):
                        opened.write(json.dumps(row, sort_keys=True,
                                                allow_nan=False) + "\n")
                        rows += 1
                written += 1
            except Exception as error:  # The assignment stays in the denominator.
                arms = METHOD_ARMS if prepared["layer"] == "method" else ARMS
                for arm in arms:
                    opened.write(json.dumps(_fatal_row(assignment, arm, error),
                                            sort_keys=True, allow_nan=False) + "\n")
                    rows += 1
                fatal += 1
                if isinstance(error, RefitMismatch):
                    stopped = "REFIT"
            elapsed = time.perf_counter() - start
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            per_assignment.append(elapsed)
            peaks.append(peak)
            opened.flush()
            if stopped == "REFIT":
                failure = RefitMismatch(f"REFIT_MISMATCH: {assignment}")
                break
        tail = {
            "schema": SCHEMA, "kind": "RECONCILIATION",
            "plan_sha256": prepared["plan_sha256"], "expected": prepared["count"],
            "written": written, "fatal": fatal, "rows": rows,
            "setup_seconds": round(setup_seconds, 6),
            "per_assignment_seconds": round(float(np.mean(per_assignment))
                                            if per_assignment else 0.0, 6),
            "peak_memory_bytes": int(max(peaks) if peaks else 0),
            "workers": 1, "contention": "SERIAL",
        }
        opened.write(json.dumps(tail, sort_keys=True, allow_nan=False) + "\n")
        opened.flush()
    finally:
        opened.close()
    if failure is not None:
        raise failure
    return {"status": "RECONCILED" if written + fatal == prepared["count"] else "MISMATCH",
            "plan": prepared, "written": written, "fatal": fatal, "rows": rows,
            "authorises": []}


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layer", required=True, choices=("method", "stage"))
    parser.add_argument("--world", required=True)
    parser.add_argument("--partition", default="engineering",
                        choices=("engineering", "development", "validation", "challenge"))
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--periods", type=int, default=78)
    parser.add_argument("--gate-report", type=Path)
    parser.add_argument("--challenge-seed-file", type=Path)
    parser.add_argument("--validation-report-sha256")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--approve-jobs", type=int)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    prepared = plan(args.layer, args.world, args.partition, args.count, args.output,
                    periods=args.periods, gate_report=args.gate_report,
                    challenge_seed_file=args.challenge_seed_file,
                    validation_report_sha256=args.validation_report_sha256)
    if args.dry_run:
        print(json.dumps({**prepared, "execution": "NOT_STARTED_DRY_RUN"},
                         indent=2, sort_keys=True))
        return 0
    if args.approve_jobs is None:
        raise SystemExit(f"pass --approve-jobs {prepared['count']} to dispatch this plan")
    result = run(prepared, args.output, args.approve_jobs)
    print(json.dumps(result, indent=2, sort_keys=True, default=str))
    return 0 if result["status"] == "RECONCILED" else 2


if __name__ == "__main__":
    raise SystemExit(main())

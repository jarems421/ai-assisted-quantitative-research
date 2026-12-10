"""One bounded campaign: dataset, declared stages, ledger, policy, confirmation.

The campaign never generates a hypothesis, acquires data or calls a model. It
runs exact stage specs against one verified dataset, records every inspected
configuration, may reorder declared experiments with a declared policy, and
confirms a candidate once on a disjoint dataset.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json, write_once
from src.research.spec import canonical, digest

from . import BANNER, LabError, SCHEMA, need
from . import dataset as D
from . import ledger as L
from . import policy as P


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _text(value, where, limit=2000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _spec_path(base, value, where):
    path = (base / _text(value, where)).resolve()
    need(path.is_file(), f"{where}_MISSING:{path.name}")
    return path


def _validate(manifest, base):
    need(isinstance(manifest, dict), "MANIFEST_OBJECT")
    need(manifest.get("schema") == SCHEMA, "MANIFEST_SCHEMA")
    need(isinstance(manifest.get("campaign_id"), str) and manifest["campaign_id"], "CAMPAIGN_ID")
    _text(manifest.get("question"), "QUESTION")
    need(manifest.get("fixture") in {"SYNTHETIC", "RETROSPECTIVE"}, "FIXTURE")
    dataset = manifest.get("dataset")
    need(isinstance(dataset, dict), "DATASET")
    dataset_path = (base / _text(dataset.get("manifest"), "DATASET_MANIFEST")).resolve()
    need(dataset_path.is_file(), "DATASET_MANIFEST_MISSING")
    verified = D.verify(dataset_path)
    need(verified["sha256"] == dataset.get("sha256"), "DATASET_HASH_MISMATCH")
    need(verified["fixture"] == manifest["fixture"], "DATASET_FIXTURE_MISMATCH")
    experiments = manifest.get("experiments")
    need(isinstance(experiments, list) and 1 <= len(experiments) <= 100, "EXPERIMENTS")
    seen = set()
    for index, experiment in enumerate(experiments):
        need(isinstance(experiment, dict), f"EXPERIMENT_{index}_OBJECT")
        for key in ("id", "hypothesis_id", "family", "specs"):
            need(experiment.get(key), f"EXPERIMENT_{index}_{key.upper()}")
        need(experiment["id"] not in seen, f"EXPERIMENT_DUPLICATE:{experiment['id']}")
        seen.add(experiment["id"])
        specs = experiment["specs"]
        need(isinstance(specs, dict) and set(specs) == {"crucible", "whetstone", "temper"},
             f"EXPERIMENT_{index}_SPECS")
        for stage, value in specs.items():
            _spec_path(base, value, f"EXPERIMENT_{index}_{stage.upper()}")
    selection = manifest.get("selection", {"policy": "FIXED"})
    need(selection.get("policy") in P.POLICIES, "SELECTION_POLICY")
    rules = manifest.get("rules")
    need(isinstance(rules, dict), "RULES")
    need(isinstance(rules.get("max_experiments"), int) and 1 <= rules["max_experiments"] <= 100,
         "MAX_EXPERIMENTS")
    need(isinstance(rules.get("max_stage_runs"), int) and 1 <= rules["max_stage_runs"] <= 300,
         "MAX_STAGE_RUNS")
    confirmation = rules.get("confirmation")
    if confirmation is not None:
        need(isinstance(confirmation, dict) and confirmation.get("enabled") is True, "CONFIRMATION")
        path = (base / _text(confirmation.get("manifest"), "CONFIRMATION_MANIFEST")).resolve()
        need(path.is_file(), "CONFIRMATION_MANIFEST_MISSING")
        verified_confirmation = D.verify(path)
        need(verified_confirmation["fixture"] == manifest["fixture"], "CONFIRMATION_FIXTURE_MISMATCH")
        need(verified_confirmation["range"]["start"] > verified["range"]["end"],
             "CONFIRMATION_NOT_AFTER_SELECTION")
        confirmation["_path"] = str(path)
        confirmation["_sha256"] = verified_confirmation["sha256"]
        confirmation["_range"] = verified_confirmation["range"]
    manifest["_dataset_path"] = str(dataset_path)
    return manifest


def _plan_value(manifest):
    experiments = []
    for experiment in manifest["experiments"]:
        specs = {}
        for stage, value in experiment["specs"].items():
            path = (Path(manifest["_base"]) / value).resolve()
            specs[stage] = {"sha256": digest(read_json(path)), "path": value}
        experiments.append({"id": experiment["id"], "hypothesis_id": experiment["hypothesis_id"],
                            "family": experiment["family"], "specs": specs})
    rules = {"max_experiments": manifest["rules"]["max_experiments"],
             "max_stage_runs": manifest["rules"]["max_stage_runs"]}
    confirmation = manifest["rules"].get("confirmation")
    if confirmation and confirmation.get("enabled"):
        rules["confirmation"] = {"enabled": True, "manifest": confirmation["manifest"],
                                 "sha256": confirmation["_sha256"],
                                 "range": confirmation["_range"]}
    return {"schema": "LAB_CAMPAIGN_PLAN_V001", "campaign_id": manifest["campaign_id"],
            "question": manifest["question"], "fixture": manifest["fixture"],
            "dataset": {"manifest": manifest["dataset"]["manifest"],
                        "sha256": manifest["dataset"]["sha256"]},
            "experiments": experiments, "selection": manifest.get("selection", {"policy": "FIXED"}),
            "rules": rules, "authorises": []}


def check(manifest_path):
    manifest_path = Path(manifest_path)
    manifest = _validate(read_json(manifest_path), manifest_path.parent)
    manifest["_base"] = str(manifest_path.parent)
    value = _plan_value(manifest)
    return {"status": "READY", "campaign_id": manifest["campaign_id"],
            "plan_sha256": digest(value), "dataset_sha256": value["dataset"]["sha256"],
            "experiments": len(value["experiments"]), "policy": value["selection"]["policy"],
            "authorises": []}


def _run_stage(stage, spec_path, work, owner):
    from src.research.crucible_v1 import runner as CR
    from src.research.temper_v1 import runner as TR
    from src.research.whetstone_v1 import runner as WR
    modules = {"crucible": CR, "whetstone": WR, "temper": TR}
    module = modules[stage]
    frozen, _ = module.plan(spec_path, work, owner)
    result, _ = module.run_plan(work / "plan.json", work)
    return frozen, result


def _resolved_spec(source, panel, out, trials=None):
    spec = read_json(source)
    spec["dataset"] = {"path": os.path.relpath(panel, out), "format": "CSV",
                       "sha256": hashlib.sha256(Path(panel).read_bytes()).hexdigest()}
    if trials is not None:
        spec["evaluation"]["trials"] = max(int(spec["evaluation"]["trials"]), int(trials))
    return spec


def _write_spec(path, spec):
    raw = (json.dumps(spec, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    write_once(path, raw)


def _classify(stage, result):
    return result.get("classification", "UNKNOWN")


STAGE_SUCCESS = {"crucible": "SUPPORTED_ASSOCIATION", "whetstone": "INCREMENTAL_SKILL_SUPPORTED",
                 "temper": "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}


def _outcome(stage, classification):
    return "PASS" if classification == STAGE_SUCCESS[stage] else "FAIL"


def run(manifest_path, out, owner, confirm):
    manifest_path, out = Path(manifest_path), Path(out)
    manifest = _validate(read_json(manifest_path), manifest_path.parent)
    manifest["_base"] = str(manifest_path.parent)
    owner = _text(owner, "OWNER", 200)
    value = _plan_value(manifest)
    plan_sha = digest(value)
    need(confirm == plan_sha, "APPROVAL_REQUIRED: pass the exact plan hash from check")
    out.mkdir(parents=True, exist_ok=True)
    write_once(out / "plan.json", (json.dumps({**value, "plan_sha256": plan_sha, "owner": owner,
                                               "created_at_utc": _now()}, indent=2, sort_keys=True) + "\n").encode())
    ledger = L.Ledger(out / "trials.jsonl")
    dataset_manifest = read_json(manifest["_dataset_path"])
    panel = Path(manifest["_dataset_path"]).parent / dataset_manifest["panel"]
    policy = manifest.get("selection", {"policy": "FIXED"}).get("policy", "FIXED")
    remaining = list(manifest["experiments"])
    records, runs, candidates = [], 0, []
    while remaining and len(records) < manifest["rules"]["max_experiments"]:
        history = [row["record"] for row in ledger.load()
                   if row["record"]["campaign_id"] == manifest["campaign_id"]]
        experiment = P.order(remaining, policy, history=history)[0]
        remaining = [item for item in remaining if item["id"] != experiment["id"]]
        record = {"id": experiment["id"], "family": experiment["family"], "stages": {},
                  "status": "RUNNING", "candidate": False}
        stop = None
        for stage in ("crucible", "whetstone", "temper"):
            if runs >= manifest["rules"]["max_stage_runs"]:
                stop = "STAGE_BUDGET"
                break
            work = out / "work" / experiment["id"] / stage
            work.mkdir(parents=True, exist_ok=True)
            spec = _resolved_spec((manifest_path.parent / experiment["specs"][stage]).resolve(), panel, work,
                                  trials=len(manifest["experiments"]) if stage == "temper" else None)
            _write_spec(work / "spec.json", spec)
            try:
                frozen, result = _run_stage(stage, work / "spec.json", work, owner)
            except Exception as error:  # stage refusal is a scientific record, not a crash
                record["stages"][stage] = {"status": "ERROR", "reason": str(error)[:500]}
                ledger.append({"campaign_id": manifest["campaign_id"], "experiment_id": experiment["id"],
                               "family": experiment["family"], "stage": stage.upper(),
                               "configuration_id": f"{experiment['id']}/{stage}",
                               "parameters": {}, "status": "ERROR", "outcome": "ERROR",
                               "result_sha256": None, "parent": None,
                               "failure_class": type(error).__name__, "selection": False})
                runs += 1
                stop = "STAGE_ERROR"
                break
            classification = _classify(stage, result)
            record["stages"][stage] = {"status": "COMPLETE", "classification": classification,
                                       "result_sha256": result.get("result_sha256"),
                                       "spec_sha256": frozen.get("spec_sha256")}
            candidate = stage == "temper" and classification == STAGE_SUCCESS["temper"]
            ledger.append({"campaign_id": manifest["campaign_id"], "experiment_id": experiment["id"],
                           "family": experiment["family"], "stage": stage.upper(),
                           "configuration_id": f"{experiment['id']}/{stage}",
                           "parameters": {"classification": classification}, "status": "PASS",
                           "outcome": _outcome(stage, classification),
                           "result_sha256": result.get("result_sha256"), "parent": None,
                           "failure_class": None, "selection": candidate})
            runs += 1
            if stage == "crucible" and classification != "SUPPORTED_ASSOCIATION":
                stop = "ASSOCIATION_NOT_SUPPORTED"
                break
            if stage == "whetstone" and classification != "INCREMENTAL_SKILL_SUPPORTED":
                stop = "NO_INCREMENTAL_SKILL"
                break
            if stage == "temper":
                if candidate:
                    record["candidate"] = True
                    candidates.append({"experiment_id": experiment["id"],
                                       "configuration_id": f"{experiment['id']}/temper",
                                       "classification": classification,
                                       "result_sha256": result.get("result_sha256")})
                else:
                    stop = "NO_POSITIVE_NET_PERFORMANCE"
        record["status"] = "COMPLETE" if record["stages"] else "STOPPED"
        if stop:
            record["stop_reason"] = stop
        records.append(record)

    confirmation = None
    rule = manifest["rules"].get("confirmation")
    if candidates and rule and rule.get("enabled"):
        candidate = candidates[0]
        experiment = next(item for item in manifest["experiments"] if item["id"] == candidate["experiment_id"])
        work = out / "confirmation" / experiment["id"]
        work.mkdir(parents=True, exist_ok=True)
        conf_manifest = read_json(rule["_path"])
        conf_panel = Path(rule["_path"]).parent / conf_manifest["panel"]
        spec = _resolved_spec((manifest_path.parent / experiment["specs"]["temper"]).resolve(), conf_panel, work,
                              trials=len(manifest["experiments"]))
        _write_spec(work / "spec.json", spec)
        try:
            _, result = _run_stage("temper", work / "spec.json", work, owner)
            passed = result.get("classification") == STAGE_SUCCESS["temper"]
            status = "CONFIRMED" if passed else "REJECTED"
            confirmation = {"schema": "LAB_CONFIRMATION_V001", "campaign_id": manifest["campaign_id"],
                            "candidate_configuration_id": candidate["configuration_id"], "status": status,
                            "selection_range": dataset_manifest["range"],
                            "confirmation_range": conf_manifest["range"],
                            "result_sha256": result.get("result_sha256"), "recorded_at_utc": _now(),
                            "authorises": []}
            L.write_confirmation(out / "confirmation.json", confirmation)
            ledger.append({"campaign_id": manifest["campaign_id"], "experiment_id": experiment["id"],
                           "family": experiment["family"], "stage": "CONFIRMATION",
                           "configuration_id": candidate["configuration_id"] + "/confirmation",
                           "parameters": {"classification": result.get("classification")},
                           "status": "PASS", "outcome": "PASS" if passed else "FAIL",
                           "result_sha256": result.get("result_sha256"),
                           "parent": candidate["configuration_id"], "failure_class": None,
                           "selection": False})
            runs += 1
        except Exception as error:
            confirmation = {"status": "ERROR", "error_class": type(error).__name__,
                            "reason": str(error)[:500], "authorises": []}
            ledger.append({"campaign_id": manifest["campaign_id"], "experiment_id": experiment["id"],
                           "family": experiment["family"], "stage": "CONFIRMATION",
                           "configuration_id": candidate["configuration_id"] + "/confirmation",
                           "parameters": {}, "status": "ERROR", "outcome": "ERROR",
                           "result_sha256": None, "parent": candidate["configuration_id"],
                           "failure_class": type(error).__name__, "selection": False})
            runs += 1
        candidate["confirmation"] = confirmation["status"]

    summary = {"schema": "LAB_CAMPAIGN_SUMMARY_V001", "campaign_id": manifest["campaign_id"],
               "plan_sha256": plan_sha, "status": "COMPLETE", "policy": manifest.get("selection", {"policy": "FIXED"})["policy"],
               "dataset": {"sha256": dataset_manifest["sha256"], "range": dataset_manifest["range"],
                           "fixture": dataset_manifest["fixture"]},
               "experiments": records, "candidates": candidates, "confirmation": confirmation,
               "ledger": ledger.count(manifest["campaign_id"]), "created_at_utc": _now(),
               "banner": BANNER, "authorises": []}
    write_once(out / "summary.json", (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode())
    write_once(out / "report.md", _report(summary).encode("utf-8"))
    return summary


def _report(summary):
    lines = [f"# Campaign {summary['campaign_id']}", "",
             f"**{summary['banner']}**", "",
             f"- Policy: {summary['policy']}",
             f"- Dataset: `{summary['dataset']['sha256']}` ({summary['dataset']['fixture']}, "
             f"{summary['dataset']['range']['start']} to {summary['dataset']['range']['end']})",
             f"- Plan: `{summary['plan_sha256']}`",
             f"- Configurations inspected: {summary['ledger']['configurations']}", "",
             "## Experiments", ""]
    for record in summary["experiments"]:
        lines.append(f"### {record['id']} ({record['family']})")
        lines.append("")
        lines.append(f"Status: {record['status']}; candidate: {record['candidate']}"
                     + (f"; stop: {record['stop_reason']}" if record.get("stop_reason") else ""))
        for stage, result in record["stages"].items():
            lines.append(f"- {stage}: {result.get('status')} {result.get('classification', '')}".rstrip())
        lines.append("")
    if summary["candidates"]:
        lines += ["## Candidate confirmation", ""]
        for candidate in summary["candidates"]:
            lines.append(f"- {candidate['experiment_id']}: {candidate.get('confirmation', 'NOT_RUN')}")
        lines.append("")
    lines += ["## Limitations", "",
              "- This is a historical association and simulation, not a forecast or an edge.",
              "- The trial ledger counts every configuration this campaign ran; it does not count undeclared work.",
              "- A confirmation run is one pre-declared test. It is not a guarantee of future performance.",
              "- No order, capital allocation or downstream authority follows.", ""]
    return "\n".join(lines)


def status(out):
    out = Path(out)
    summary = read_json(out / "summary.json")
    need(summary.get("schema") == "LAB_CAMPAIGN_SUMMARY_V001", "SUMMARY_SCHEMA")
    ledger = L.Ledger(out / "trials.jsonl")
    rows = ledger.load()
    counted = ledger.count(summary["campaign_id"])
    need(counted["configurations"] == summary["ledger"]["configurations"], "LEDGER_COUNT_MISMATCH")
    plan = read_json(out / "plan.json")
    base = {key: value for key, value in plan.items()
            if key not in {"plan_sha256", "owner", "created_at_utc"}}
    need(digest(base) == summary["plan_sha256"], "PLAN_HASH_MISMATCH")
    confirmation = None
    if (out / "confirmation.json").exists():
        confirmation = read_json(out / "confirmation.json")
    return {"status": "VERIFIED", "campaign_id": summary["campaign_id"],
            "plan_sha256": summary["plan_sha256"], "configurations": counted["configurations"],
            "confirmation": confirmation["status"] if confirmation else "NOT_RUN",
            "authorises": []}

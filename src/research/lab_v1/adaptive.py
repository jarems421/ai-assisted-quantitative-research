"""Execute a bounded adaptive child through the one campaign conductor.

The intelligence layer already decides whether an adaptation is admissible
(`intelligence_v1.adaptation`). It deliberately writes nothing. This module
closes the Phase Zero gap: it turns an admitted proposal into real stage
specifications, a real campaign manifest and a real run, and it records the
child and its trials in the programme journal.

Authority is declared, not inferred. A programme may carry one
``BOUNDED_EXPLORATORY`` authority with a dimension list and ceilings. A child
that fits executes under it. A child that does not fit needs the owner to pass
the exact child plan hash, exactly as any other campaign does.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.intelligence_v1 import adaptation as A
from src.research.intelligence_v1 import taxonomy as T
from src.research.spec import digest

from . import LabError, need
from . import campaign as C
from . import contracts_v003 as K
from . import memory as M
from . import programme as PR

EXECUTION_RECORD = "ADAPTIVE_EXECUTION_V001"
EXECUTABLE = {"MODEL"}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _parent(programme_root, run_id, experiment_id):
    state = PR.load(programme_root)
    run = state["runs"].get(run_id)
    need(run is not None, "ADAPTIVE_PARENT_UNKNOWN")
    output = Path(run["output_root"])
    plan_path = output / "plan.json"
    summary_path = output / "summary.json"
    need(plan_path.is_file() and summary_path.is_file(), "ADAPTIVE_PARENT_INCOMPLETE")
    plan = read_json(plan_path)
    body = {key: value for key, value in plan.items()
            if key not in {"plan_sha256", "owner", "created_at_utc"}}
    need(digest(body) == run["plan_sha256"], "ADAPTIVE_PARENT_PLAN_CHANGED")
    summary = read_json(summary_path)
    record = next((row for row in summary.get("experiments", [])
                   if row["id"] == experiment_id), None)
    need(record is not None, "ADAPTIVE_PARENT_EXPERIMENT")
    experiment = next((row for row in plan["experiments"]
                       if row["id"] == experiment_id), None)
    need(experiment is not None, "ADAPTIVE_PARENT_EXPERIMENT")
    stages = record.get("stages") or {}
    # Temper is recorded beside the stage map, not inside it: the map holds the
    # stages that ran from the spec, while Temper consumes their prediction.
    stages = {**stages}
    if record.get("temper"):
        stages["temper"] = {**record["temper"], "status": "COMPLETE"}
    failure, detail = None, None
    for stage, kind in (("crucible", T.MECHANISM_FALSIFIED),
                        ("whetstone", T.MODEL_FAILURE),
                        ("temper", T.PORTFOLIO_COST_FAILURE)):
        result = stages.get(stage)
        if result is None:
            failure, detail = "OPERATIONAL_FAILURE", f"{stage.upper()}_NOT_RUN"
            break
        if result.get("status") == "ERROR":
            failure, detail = "OPERATIONAL_FAILURE", f"{stage.upper()}_ERROR"
            break
        if result.get("classification") != C.STAGE_SUCCESS[stage]:
            failure, detail = kind, result.get("classification")
            break
    if failure is None:
        raise LabError("ADAPTIVE_PARENT_SUCCEEDED: a supported result proposes no child")
    if failure == "OPERATIONAL_FAILURE":
        raise LabError("ADAPTIVE_OPERATIONAL_PARENT: re-run the frozen spec; do not adapt")
    failed_stage = {"MECHANISM_FALSIFIED": "crucible", "MODEL_FAILURE": "whetstone",
                    "PORTFOLIO_COST_FAILURE": "temper"}[failure]
    failed = stages.get(failed_stage) or {}
    result_sha = failed.get("result_sha256") or \
        (record.get("temper") or {}).get("result_sha256")
    need(isinstance(result_sha, str) and len(result_sha) == 64,
         "ADAPTIVE_PARENT_RESULT_MISSING")
    # A child may only cite a parent result that still verifies against its own
    # plan, spec and dataset. An edited summary is not evidence for a child.
    relative = failed.get("result_path")
    if isinstance(relative, str) and relative:
        path = output / relative
    else:
        folder = output / "work" / experiment_id
        path = next((candidate for candidate in sorted(folder.rglob("result.json"))
                     if read_json(candidate).get("result_sha256") == result_sha), None)
    need(path is not None and Path(path).is_file(), "ADAPTIVE_PARENT_RESULT_PATH")
    C._verify_result(path, result_sha)
    body_hypothesis = experiment.get("hypothesis") or {}
    if all(body_hypothesis.get(key) for key in ("mechanism", "predictor", "outcome")):
        fingerprint = M.fingerprint(body_hypothesis["mechanism"], body_hypothesis["predictor"],
                                    body_hypothesis["outcome"])
    else:
        fingerprint = digest({"experiment": experiment_id,
                              "hypothesis": experiment.get("hypothesis_id")})
    parent = {"experiment_id": experiment_id,
              "hypothesis_id": experiment["hypothesis_id"],
              "family": experiment["family"], "fingerprint": fingerprint,
              "mode": A.MODE_EXPLORATION, "status": "FAILED"}
    diagnosis = {"status": "DIAGNOSED", "primary_failure_class": failure,
                 "stage": failed_stage, "classification": detail,
                 "result_sha256": result_sha, "run_status": run["status"]}
    diagnosis["diagnosis_sha256"] = digest(diagnosis)
    return {"run": run, "plan": plan, "experiment": experiment, "parent": parent,
            "diagnosis": diagnosis, "result_sha256": result_sha}


def prepare_specs(parent_manifest_path, experiment_id, *, child_id, dimension, change,
                  root):
    """Write the three child specs, changing exactly one declared dimension."""
    if dimension not in EXECUTABLE:
        raise LabError(f"ADAPTIVE_DIMENSION_UNSUPPORTED: {dimension} has no executable "
                       "child compiler in V1")
    parent_manifest_path = Path(parent_manifest_path)
    manifest = read_json(parent_manifest_path)
    experiment = next((row for row in manifest["experiments"] if row["id"] == experiment_id),
                      None)
    need(experiment is not None, "ADAPTIVE_PARENT_EXPERIMENT")
    if not isinstance(change, dict) or set(change) < {"from", "to"}:
        raise LabError("ADAPTIVE_CHANGE: declare from and to")
    root = Path(root)
    folder = root / "adaptive" / child_id
    folder.mkdir(parents=True, exist_ok=True)
    specs = {}
    for stage in ("crucible", "whetstone", "temper"):
        source = (parent_manifest_path.parent / experiment["specs"][stage]).resolve()
        value = read_json(source)
        if stage == "crucible":
            value["investigation_id"] = f"INV-{child_id}"[:84]
        elif stage == "whetstone":
            value["evaluation_id"] = f"WHT-{child_id}"[:84]
            need(value.get("model", {}).get("primary") == change["from"],
                 "ADAPTIVE_CHANGE: the declared from value is not the parent model")
            value["model"] = {"primary": change["to"], "params": dict(change.get("params") or {})}
        else:
            value["backtest_id"] = f"TMP-{child_id}"[:84]
        path = folder / f"{stage}.json"
        raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
        K.atomic_write_once(path, raw)
        specs[stage] = path.relative_to(root).as_posix()
    return specs


def compile(programme_root, run_id, experiment_id, *, child_id, dimension, change,
            justification):
    """Build the admitted child and its campaign manifest. Nothing runs."""
    K.identifier(child_id, "ADAPTIVE_CHILD_ID")
    if dimension not in EXECUTABLE:
        raise LabError(f"ADAPTIVE_DIMENSION_UNSUPPORTED: {dimension}")
    view = _parent(programme_root, run_id, experiment_id)
    run = view["run"]
    need(run["status"] == "COMPLETE", "ADAPTIVE_PARENT_INCOMPLETE")
    base = Path(run["manifest_path"]).parent
    parent_manifest_path = Path(run["manifest_path"])
    specs = prepare_specs(parent_manifest_path, experiment_id, child_id=child_id,
                          dimension=dimension, change=change, root=base)
    variant = A.variant(
        f"{child_id}-VAR", dimension, justification,
        addresses=view["diagnosis"]["primary_failure_class"], specs=specs,
        changes={dimension: {"from": change["from"], "to": change["to"]}},
        tags=[f"parent:{experiment_id}", "adaptive-child"])
    state = PR.load(programme_root)
    declared = state["declaration"].get("adaptation_authority")
    used = [item for item in state["children"].values() if item.get("executed")]
    runs_used = sum(int(item.get("stage_runs") or 0) for item in used)
    fits = bool(declared) and dimension in (declared.get("dimensions") or []) \
        and len(used) < int(declared.get("max_children", 0)) \
        and runs_used + 12 <= int(declared.get("max_stage_runs", 0))
    authority = "WITHIN_PROGRAMME" if fits else "OWNER_APPROVAL"
    parent_manifest = read_json(parent_manifest_path)
    confirmation = parent_manifest.get("rules", {}).get("confirmation") or {}
    confirmation_sha = None
    if confirmation.get("manifest"):
        conf_path = Path(confirmation["manifest"])
        if not conf_path.is_absolute():
            conf_path = (base / conf_path).resolve()
        confirmation_sha = read_json(conf_path)["sha256"]
    proposal = A.propose(
        view["parent"], view["diagnosis"], [variant],
        budget=A.budget(max_children=max(1, len(used) + 1),
                        max_stage_runs=max(3, int((declared or {}).get("max_stage_runs", 12))),
                        max_cost_descendants=0, max_trials=1000),
        children_so_far=[{"variant_id": item.get("variant_id"), "trials_declared": 1}
                         for item in used],
        ledger_trials=0, child_dataset_sha256=parent_manifest["dataset"]["sha256"],
        confirmation=(({"dataset_sha256": confirmation_sha})
                      if confirmation_sha else None),
        note="One declared dimension, executed through the Lab conductor.")
    if proposal["status"] != "PROPOSED":
        raise LabError("ADAPTIVE_PROPOSAL_REFUSED: " + ",".join(proposal["reasons"]))
    child = proposal["children"][0]
    # The proposal names a derived experiment id; the manifest runs the child
    # under the programme's own child id so the ledger, the result rows and the
    # journal all name one object.
    experiment = {**child["experiment"], "id": child_id,
                  "comparison_family": view["experiment"]["comparison_family"]}
    if view["experiment"].get("hypothesis") is not None:
        experiment["hypothesis"] = dict(view["experiment"]["hypothesis"])
    rules = {"max_experiments": 1, "max_stage_runs": 12,
             "cost_multipliers": [1.0],
             "maximum_pbo": parent_manifest["rules"].get("maximum_pbo", 0.5),
             "max_signal_age_days": parent_manifest["rules"].get("max_signal_age_days", 5)}
    value = {"schema": "LAB_CAMPAIGN_V002", "campaign_id": child_id,
             "fixture": parent_manifest["fixture"],
             "question": f"Adaptive child of {experiment_id}: {justification[:300]}",
             "dataset": dict(parent_manifest["dataset"]),
             "experiments": [experiment], "rules": rules,
             "programme": dict(parent_manifest["programme"]),
             "adaptive": {"child_id": child_id, "parent_run_id": run_id,
                          "parent_experiment_id": experiment_id,
                          "parent_result_sha256": view["result_sha256"],
                          "dimension": dimension, "authority": authority}}
    manifest_path = base / f"adaptive-{child_id}.json"
    K.atomic_write_once(manifest_path,
                        (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())
    checked = C.check(manifest_path)
    card = {"schema": PR.ADAPTIVE_SCHEMA, "child_id": child_id,
            "programme_id": state["declaration"]["programme_id"],
            "parent_run_id": run_id, "parent_experiment_id": experiment_id,
            "parent_plan_sha256": run["plan_sha256"],
            "parent_result_sha256": view["result_sha256"],
            "failure_class": view["diagnosis"]["primary_failure_class"],
            "diagnosis": f"{view['diagnosis']['stage']} returned "
                         f"{view['diagnosis']['classification']}",
            "dimension": dimension, "change": {"from": change["from"], "to": change["to"]},
            "justification": justification[:600],
            "evidence_refs": [view["result_sha256"], run["plan_sha256"]],
            "authority": {"kind": authority,
                          "dimensions": list((declared or {}).get("dimensions") or []),
                          "programme_id": state["declaration"]["programme_id"]},
            "budget": {"stage_runs": checked["reservation"]["stage_runs"]},
            "created_at": _now(), "authorises": []}
    return {"card": card, "manifest": str(manifest_path), "checked": checked,
            "child": child, "proposal": proposal}


def execute(programme_root, manifest_path, out, owner, *, approval=None, authorised=False):
    """Run the compiled child and record it. The campaign conductor does the work."""
    manifest_path, out = Path(manifest_path), Path(out)
    manifest = read_json(manifest_path)
    block = manifest.get("adaptive") or {}
    need(block, "ADAPTIVE_MANIFEST")
    checked = C.check(manifest_path)
    state = PR.load(programme_root)
    need(block["child_id"] not in state["children"],
         "ADAPTIVE_CHILD_EXISTS: one child id is one declaration")
    authority = block["authority"]
    if authority == "OWNER_APPROVAL":
        need(approval == checked["plan_sha256"],
             "ADAPTIVE_APPROVAL_REQUIRED: pass the exact child plan hash")
    else:
        need(authorised is True, "ADAPTIVE_NOT_AUTHORISED: bounded authority needs the "
                                 "programme's explicit go-ahead")
        declared = state["declaration"].get("adaptation_authority") or {}
        used = [item for item in state["children"].values() if item.get("executed")]
        need(block["dimension"] in (declared.get("dimensions") or []),
             "ADAPTIVE_DIMENSION_NOT_AUTHORISED")
        need(len(used) < int(declared.get("max_children", 0)),
             "ADAPTIVE_BUDGET_EXHAUSTED: max_children")
        spent = sum(int(item.get("stage_runs") or 0) for item in used)
        need(spent + checked["reservation"]["stage_runs"]
             <= int(declared.get("max_stage_runs", 0)),
             "ADAPTIVE_BUDGET_EXHAUSTED: max_stage_runs")
    PR.append(programme_root, "ADAPTIVE_DECLARED", {
        "child_id": block["child_id"], "parent_run_id": block["parent_run_id"],
        "parent_experiment_id": block["parent_experiment_id"],
        "dimension": block["dimension"], "authority": authority,
        "plan_sha256": checked["plan_sha256"],
        "stage_runs": checked["reservation"]["stage_runs"],
        "variant_id": f"{block['child_id']}-VAR"})
    summary = C.run(manifest_path, out, owner, checked["plan_sha256"])
    child = next(row for row in summary["experiments"] if row["id"] == block["child_id"]
                 ) if any(row["id"] == block["child_id"] for row in summary["experiments"]) \
        else summary["experiments"][0]
    PR.append(programme_root, "ADAPTIVE_EXECUTED", {
        "child_id": block["child_id"], "run_id": block["child_id"],
        "plan_sha256": checked["plan_sha256"],
        "trials": summary["ledger"]["configurations"],
        "classification": child.get("stop_reason") or child.get("status")})
    return {"schema": EXECUTION_RECORD, "status": "EXECUTED",
            "child_id": block["child_id"], "plan_sha256": checked["plan_sha256"],
            "authority": authority, "ledger": summary["ledger"],
            "stop_reason": child.get("stop_reason"), "out": str(out.resolve()),
            "authorises": []}

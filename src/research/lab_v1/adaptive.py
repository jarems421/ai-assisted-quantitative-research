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

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.intelligence_v1 import adaptation as A
from src.research.intelligence_v1 import taxonomy as T
from src.research.spec import digest

from . import LabError, need
from . import campaign as C
from . import contracts_v003 as K
from . import dataset as D
from . import memory as M
from . import programme as PR

EXECUTION_RECORD = "ADAPTIVE_EXECUTION_V001"
EXECUTABLE = {"MODEL", "HORIZON", "COST", "PORTFOLIO", "POWER", "POPULATION",
              "MEASUREMENT", "REPLICATION"}
SAMPLE_DEPENDENT = {"HORIZON", "POWER", "POPULATION", "MEASUREMENT", "REPLICATION"}
PORTFOLIO_FIELDS = {"side", "quantile", "gross", "rebalance_days", "weighting",
                    "volatility_lookback", "tie_break", "tie_limit_share"}
COST_FIELDS = {"commission_bps", "slippage_bps", "short_borrow_bps_per_year",
               "financing_bps_per_year"}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _discard_child(base, child_id):
    """Remove create-once specs and manifest left by a refused compile."""
    shutil.rmtree(Path(base) / "adaptive" / child_id, ignore_errors=True)
    (Path(base) / f"adaptive-{child_id}.json").unlink(missing_ok=True)


def _result_entry(output, experiment_id, stage, entry):
    """Read one summary stage entry and verify the result it cites."""
    need(isinstance(entry, dict), f"ADAPTIVE_{stage.upper()}_MISSING")
    if entry.get("status") == "ERROR" and entry.get("classification") not in {
            "MEASUREMENT_ERROR", "SOURCE_UNAVAILABLE"}:
        raise LabError(f"ADAPTIVE_OPERATIONAL_PARENT: {stage.upper()}_ERROR")
    sha = entry.get("result_sha256")
    need(isinstance(sha, str) and len(sha) == 64,
         f"ADAPTIVE_{stage.upper()}_RESULT_MISSING")
    relative = entry.get("result_path")
    if isinstance(relative, str) and relative:
        path = output / relative
    else:
        path = output / "work" / experiment_id / stage / "result.json"
    need(path.is_file(), f"ADAPTIVE_{stage.upper()}_RESULT_PATH")
    result = C._verify_result(path, sha)
    need(result.get("classification") == entry.get("classification"),
         f"ADAPTIVE_{stage.upper()}_SUMMARY_CHANGED")
    need(result.get("spec_sha256") == entry.get("spec_sha256"),
         f"ADAPTIVE_{stage.upper()}_SPEC_CHANGED")
    return result, path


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
    stages = {**(record.get("stages") or {})}
    if record.get("temper"):
        stages["temper"] = {**record["temper"], "status": "COMPLETE"}
    failure = None
    failed_stage = None
    failed_result = None
    label = None
    for stage in ("crucible", "whetstone", "temper"):
        entry = stages.get(stage)
        if entry is None:
            raise LabError(f"ADAPTIVE_OPERATIONAL_PARENT: {stage.upper()}_NOT_RUN")
        result, path = _result_entry(output, experiment_id, stage, entry)
        classification = str(result.get("classification") or "UNKNOWN").upper()
        try:
            this_label = T.classify(
                stage.upper(), classification, reason=result.get("reason"),
                falsifier_observed=result.get("falsifier_observed") is True)
        except ValueError as error:
            raise LabError(f"ADAPTIVE_CLASSIFICATION_UNMAPPED: {stage}:{classification}") from error
        if this_label["primary"] in {T.NO_FAILURE_RECORDED, T.OPERATIONAL_FAILURE}:
            if this_label["primary"] == T.OPERATIONAL_FAILURE:
                raise LabError("ADAPTIVE_OPERATIONAL_PARENT: classified operational")
            continue
        failure, failed_stage, failed_result, label = (
            this_label["primary"], stage, result, this_label)
        break
    if failure is None:
        raise LabError("ADAPTIVE_PARENT_SUCCEEDED: a supported result proposes no child")
    if failure not in A.ADMISSIBLE or not A.ADMISSIBLE[failure]:
        raise LabError(f"ADAPTIVE_NO_DIMENSION_FOR_FAILURE: {failure}")
    result_sha = failed_result.get("result_sha256")
    need(isinstance(result_sha, str) and len(result_sha) == 64,
         "ADAPTIVE_PARENT_RESULT_MISSING")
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
    sample = failed_result.get("sample") if isinstance(failed_result.get("sample"), dict) else {}
    power = failed_result.get("power") or (failed_result.get("analysis") or {}).get("power")
    diagnosis = {
        "status": "DIAGNOSED", "primary_failure_class": failure,
        "stage": failed_stage, "classification": failed_result.get("classification"),
        "direction_contradicted": label["direction_contradicted"],
        "falsifier_observed": label["falsifier_observed"],
        "mechanism_falsified": label["mechanism_falsified"],
        "mechanism_status": label["mechanism_status"],
        "statistical_evidence": {
            "classification": failed_result.get("classification"),
            "sample": sample, "power": power,
            "sample_size": sample.get("rows_used", sample.get("n")),
            "periods": sample.get("periods", sample.get("dates")),
        },
        "evidence": {"result_sha256": result_sha,
                     "plan_sha256": run["plan_sha256"],
                     "spec_sha256": failed_result.get("spec_sha256"),
                     "dataset_sha256": (failed_result.get("dataset") or {}).get("sha256")},
        "reconsider_if": T.reconsideration_conditions(label, {**failed_result, **sample}),
        "result_sha256": result_sha, "run_status": run["status"],
        "result_path": str(Path(path).resolve()),
    }
    diagnosis["diagnosis_sha256"] = digest(diagnosis)
    return {"run": run, "plan": plan, "experiment": experiment, "parent": parent,
            "diagnosis": diagnosis, "result_sha256": result_sha,
            "label": label, "failed_result": failed_result}


def _binding(change, base):
    """Resolve one declared child dataset and return its verified binding."""
    raw = change.get("dataset")
    need(raw is not None, "ADAPTIVE_CHILD_DATASET_REQUIRED")
    if isinstance(raw, dict):
        path_text = raw.get("manifest")
        expected = raw.get("sha256")
    else:
        path_text, expected = raw, None
    need(isinstance(path_text, str) and path_text.strip(), "ADAPTIVE_CHILD_DATASET")
    path = Path(path_text)
    if not path.is_absolute():
        path = (base / path).resolve()
    need(path.is_file(), "ADAPTIVE_CHILD_DATASET_MISSING")
    facts = D.verify(path)
    if expected is not None:
        need(expected == facts["sha256"], "ADAPTIVE_CHILD_DATASET_HASH")
    return {"manifest": path.as_posix(), "sha256": facts["sha256"]}, facts


def _change_ints(change, required=("from", "to")):
    for key in required:
        need(type(change.get(key)) is int, f"ADAPTIVE_CHANGE_{key.upper()}")
    return change["from"], change["to"]


def _horizon_receipt(change, after):
    """Return one well-formed target-construction receipt."""
    receipt = change.get("target_built")
    need(isinstance(receipt, dict) and receipt.get("horizon_periods") == after
         and isinstance(receipt.get("builder"), str) and receipt["builder"].strip()
         and isinstance(receipt.get("target"), str) and receipt["target"].strip(),
         "ADAPTIVE_HORIZON_NEEDS_TARGET_CONSTRUCTION: a field edit cannot relabel "
         "a precomputed target; pass a construction receipt")
    return receipt


def _apply_dimension(dimension, change, value, stage, binding):
    """Apply one narrow change to one stage spec. Other dimensions are refused."""
    if dimension == "MODEL":
        if stage != "whetstone":
            return
        need(value.get("model", {}).get("primary") == change.get("from"),
             "ADAPTIVE_CHANGE: the declared from value is not the parent model")
        value["model"] = {"primary": change.get("to"),
                          "params": dict(change.get("params") or {})}
        return
    if dimension == "HORIZON":
        if stage == "crucible":
            return
        before, after = _change_ints(change)
        _horizon_receipt(change, after)
        need(1 <= after <= 2520, "ADAPTIVE_HORIZON_RANGE")
        if stage == "whetstone":
            need(value["validation"].get("target_horizon_periods") == before,
                 "ADAPTIVE_CHANGE: the declared from horizon is not the parent horizon")
            value["validation"]["target_horizon_periods"] = after
            value["validation"]["embargo_periods"] = max(
                int(value["validation"].get("embargo_periods") or 0), after)
            if after > before:
                folds = change.get("folds")
                need(isinstance(folds, list) and len(folds) >= 2,
                     "ADAPTIVE_HORIZON_NEEDS_NEW_FOLDS: a longer target needs regenerated folds")
                value["validation"]["folds"] = folds
            value["portfolio"]["holding_periods"] = after
            inference = (value.get("metrics") or {}).get("ic_inference")
            if isinstance(inference, dict):
                if inference.get("method") == "EWC":
                    inference["overlap"] = after
                elif inference.get("method") == "HAC":
                    inference["lags"] = max(int(inference.get("lags") or 1), after - 1)
                elif inference.get("method") == "BLOCK_BOOTSTRAP":
                    inference["block_length"] = max(
                        int(inference.get("block_length") or 2), after)
        else:
            # Temper has no holding_periods field. Its rebalance interval is
            # the declared portfolio clock that a changed horizon must match.
            need(int(value["portfolio"].get("rebalance_days", 1)) == before,
                 "ADAPTIVE_CHANGE: the declared from horizon is not the parent rebalance interval")
            value["portfolio"]["rebalance_days"] = after
        return
    if dimension == "COST":
        if stage != "temper":
            return
        field = change.get("field")
        need(field in COST_FIELDS, "ADAPTIVE_COST_FIELD")
        need(value["costs"].get(field) == change.get("from"),
             "ADAPTIVE_CHANGE: the declared from cost is not the parent value")
        after = change.get("to")
        need(type(after) in (int, float) and after > change.get("from"),
             "ADAPTIVE_COST_ONLY_HIGHER: a cost child may not weaken the cost assumption")
        value["costs"][field] = after
        return
    if dimension == "PORTFOLIO":
        if stage != "temper":
            return
        field = change.get("field")
        need(field in PORTFOLIO_FIELDS,
             "ADAPTIVE_PORTFOLIO_FIELD")
        before = change.get("from")
        after = change.get("to")
        need(value["portfolio"].get(field) == before,
             "ADAPTIVE_CHANGE: the declared from value is not the parent portfolio")
        value["portfolio"][field] = after
        if field == "weighting":
            if after == "EQUAL":
                value["portfolio"]["volatility_lookback"] = None
            else:
                lookback = change.get("volatility_lookback")
                need(type(lookback) is int and 10 <= lookback <= 252,
                     "ADAPTIVE_PORTFOLIO_VOLATILITY_LOOKBACK")
                value["portfolio"]["volatility_lookback"] = lookback
        need(value["portfolio"].get("hold_mode") == "DRIFT",
             "ADAPTIVE_PORTFOLIO_HOLD_MODE")
        return
    if dimension in {"POWER", "POPULATION", "MEASUREMENT", "REPLICATION"}:
        need(binding is not None, "ADAPTIVE_CHILD_DATASET_REQUIRED")
        if stage == "whetstone" and change.get("folds") is not None:
            folds = change["folds"]
            need(isinstance(folds, list) and len(folds) >= 2
                 and all(isinstance(item, dict) for item in folds),
                 "ADAPTIVE_FOLDS")
            value["validation"]["folds"] = folds
        if dimension == "POPULATION" and change.get("filters") is not None \
                and stage == "crucible":
            filters = change["filters"]
            need(isinstance(filters, list) and 0 < len(filters) <= 32,
                 "ADAPTIVE_POPULATION_FILTERS")
            for item in filters:
                need(isinstance(item, dict) and set(item) == {"column", "op", "value"},
                     "ADAPTIVE_POPULATION_FILTER_FIELDS")
                need(isinstance(item["column"], str) and item["column"].strip(),
                     "ADAPTIVE_POPULATION_FILTER_COLUMN")
                need(item["op"] in {"EQ", "NE", "GT", "GE", "LT", "LE", "IN"},
                     "ADAPTIVE_POPULATION_FILTER_OP")
            value["sample"]["filters"] = [dict(item) for item in filters]
        if dimension == "MEASUREMENT" and stage in {"crucible", "whetstone"}:
            predictor = change.get("predictor")
            if predictor is not None:
                need(isinstance(predictor, str) and predictor.strip(),
                     "ADAPTIVE_MEASUREMENT_PREDICTOR")
                if stage == "crucible":
                    declared = value["variables"]["predictors"]
                    if predictor not in declared:
                        need(change.get("replace") is True and change.get("from") in declared,
                             "ADAPTIVE_MEASUREMENT_NOT_A_DECLARED_FEATURE")
                        value["variables"]["predictors"] = [
                            predictor if item == change.get("from") else item
                            for item in declared]
                    family = (value.get("inference") or {}).get("family") or []
                    if predictor not in family:
                        need(change.get("replace") is True
                             and change.get("from") in family,
                             "ADAPTIVE_MEASUREMENT_NOT_A_DECLARED_FEATURE")
                        family = [predictor if item == change.get("from") else item
                                  for item in family]
                    value["inference"]["family"] = family
                    value["variables"]["primary"] = predictor
                else:
                    declared = value["variables"]["features"]
                    if predictor not in declared:
                        need(change.get("replace") is True and change.get("from") in declared,
                             "ADAPTIVE_MEASUREMENT_NOT_A_DECLARED_FEATURE")
                        value["variables"]["features"] = [
                            predictor if item == change.get("from") else item
                            for item in declared]
            target = change.get("outcome")
            if target is not None and stage == "whetstone":
                need(isinstance(target, str) and target.strip(), "ADAPTIVE_MEASUREMENT_OUTCOME")
                value["variables"]["target"] = target
        return
    raise LabError(f"ADAPTIVE_DIMENSION_UNSUPPORTED: {dimension}")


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
    need(isinstance(change, dict), "ADAPTIVE_CHANGE")
    root = Path(root)
    base = parent_manifest_path.parent
    binding, facts = None, None
    if dimension in SAMPLE_DEPENDENT:
        binding, facts = _binding(change, base)
        need(binding["sha256"] != manifest["dataset"]["sha256"],
             "ADAPTIVE_CHILD_DATASET_IS_PARENT")
        if dimension == "POPULATION":
            child_manifest = read_json(Path(binding["manifest"]))
            if child_manifest.get("schema") == "LAB_POPULATION_DATASET_V001":
                # A compiled population is bound to the parent it was drawn
                # from, and its declared filters must be the filters compiled.
                need((child_manifest.get("parent") or {}).get("sha256")
                     == manifest["dataset"]["sha256"],
                     "ADAPTIVE_POPULATION_PARENT")
                declared = change.get("filters")
                if declared is not None:
                    compiled = [{"column": row["column"], "op": row["op"],
                                 "value": row["value"]}
                                for row in child_manifest.get("rules") or []]
                    expected = [{"column": item["column"], "op": item["op"],
                                 "value": item["value"]} for item in declared]
                    need(compiled == expected,
                         "ADAPTIVE_POPULATION_FILTERS_CHANGED")
                need((child_manifest.get("survivorship") or {}).get("state")
                     in ("DECLARED_POINT_IN_TIME", "INHERITED_UNKNOWN"),
                     "ADAPTIVE_POPULATION_SURVIVORSHIP")
        if dimension == "POWER":
            parent_facts = D.verify((base / manifest["dataset"]["manifest"]).resolve())
            need(facts["rows"] > parent_facts["rows"]
                 or facts["range"]["start"] < parent_facts["range"]["start"]
                 or facts["range"]["end"] > parent_facts["range"]["end"],
                 "ADAPTIVE_POWER_NEEDS_MORE_OBSERVATIONS")
        if dimension == "HORIZON":
            before, after = _change_ints(change)
            need(after != before, "ADAPTIVE_HORIZON_UNCHANGED")
            receipt = _horizon_receipt(change, after)
            need(receipt.get("dataset_sha256") == binding["sha256"],
                 "ADAPTIVE_HORIZON_TARGET_DATASET: the target receipt does not bind "
                 "the child dataset")
            checked_target = D.validate_forward_target(
                binding["manifest"], after, target=receipt["target"])
            need(receipt["builder"] == checked_target["builder"],
                 "ADAPTIVE_HORIZON_TARGET_BUILDER: the receipt names a different builder")
            parent_path = (base / manifest["dataset"]["manifest"]).resolve()
            parent_facts = D.verify(parent_path)
            need(facts["range"]["start"] <= parent_facts["range"]["start"],
                 "ADAPTIVE_HORIZON_NEEDS_PARENT_SAMPLE: the child must contain the parent range")
            if after > before:
                need(facts["range"]["end"] > parent_facts["range"]["end"],
                     "ADAPTIVE_HORIZON_NEEDS_LATER_SAMPLE: a longer target needs observations "
                     "after the parent range")
            else:
                need(facts["range"]["end"] >= parent_facts["range"]["end"],
                     "ADAPTIVE_HORIZON_NEEDS_PARENT_SAMPLE: the child must contain the parent range")
            parent_whetstone = read_json(
                (base / experiment["specs"]["whetstone"]).resolve())
            parent_target = (parent_whetstone.get("variables") or {}).get("target")
            need(receipt.get("target") == parent_target,
                 "ADAPTIVE_HORIZON_TARGET_FIELD: the receipt names a different target field")
            builder = read_json(Path(binding["manifest"]))["builder"]
            need(builder.get("target") == parent_target, "ADAPTIVE_HORIZON_TARGET_FIELD")
            need(builder.get("realised") == parent_whetstone["variables"]["target_realised_at"],
                 "ADAPTIVE_HORIZON_CLOCK: rebuild the field consumed by Whetstone")
            D.validate_parent_continuity(binding["manifest"], parent_path)
            if after > before:
                parent_folds = (parent_whetstone.get("validation") or {}).get("folds")
                need(isinstance(parent_folds, list) and parent_folds,
                     "ADAPTIVE_HORIZON_PARENT_FOLDS")
                folds = change.get("folds")
                need(isinstance(folds, list) and len(folds) >= 2,
                     "ADAPTIVE_HORIZON_NEEDS_NEW_FOLDS: a longer target needs regenerated folds")
                need(all(isinstance(item, dict) and isinstance(item.get("test_start"), str)
                         and isinstance(item.get("test_end"), str) for item in folds),
                     "ADAPTIVE_HORIZON_FOLDS")
                need(folds != parent_folds,
                     "ADAPTIVE_HORIZON_NEEDS_NEW_FOLDS: the parent folds are not a new "
                     "target construction")
                parent_ends = [str(item["test_end"]) for item in parent_folds
                               if isinstance(item, dict) and item.get("test_end")]
                need(parent_ends, "ADAPTIVE_HORIZON_PARENT_FOLDS")
                need(max(item["test_end"] for item in folds) > max(parent_ends),
                     "ADAPTIVE_HORIZON_NEEDS_LATER_FOLDS: the new folds do not reach "
                     "observations after the parent folds")
                need(any(item["test_start"] > parent_facts["range"]["end"]
                         for item in folds),
                     "ADAPTIVE_HORIZON_NEEDS_LATER_FOLDS: at least one test window must "
                     "begin after the parent range")
        if dimension == "REPLICATION":
            parent_manifest_path = (base / manifest["dataset"]["manifest"]).resolve()
            parent_whetstone = read_json(
                (base / experiment["specs"]["whetstone"]).resolve())
            parent_folds = (parent_whetstone.get("validation") or {}).get("folds")
            folds = change.get("folds")
            need(isinstance(folds, list) and len(folds) >= 2
                 and all(isinstance(item, dict) and isinstance(item.get("test_start"), str)
                         and isinstance(item.get("test_end"), str) for item in folds),
                 "ADAPTIVE_REPLICATION_NEEDS_NEW_FOLDS: a replication needs new folds")
            need(folds != parent_folds,
                 "ADAPTIVE_REPLICATION_NEEDS_NEW_FOLDS: the parent folds are not new")
            need(all(isinstance(item.get("train_start"), str)
                     and isinstance(item.get("train_end"), str)
                     and facts["range"]["start"] <= item["train_start"] <= item["train_end"]
                     < item["test_start"] <= item["test_end"]
                     <= facts["range"]["end"] for item in folds),
                 "ADAPTIVE_REPLICATION_FOLDS_OUTSIDE_SAMPLE")
            parent_meta = read_json(parent_manifest_path)
            parent_panel = parent_manifest_path.parent / parent_meta["panel"]
            child_meta = read_json(Path(binding["manifest"]))
            child_panel = Path(binding["manifest"]).parent / child_meta["panel"]
            parent_obs = PR.observation(parent_panel, manifest["dataset"]["sha256"],
                                        parent_meta.get("columns") or {})
            child_obs = PR.observation(child_panel, binding["sha256"],
                                       child_meta.get("columns") or {})
            horizon = int(parent_whetstone["validation"].get(
                "target_horizon_periods", 1))
            need(PR.proven_disjoint(PR.overlap(parent_obs, child_obs,
                                               horizon_days=horizon)),
                 "ADAPTIVE_REPLICATION_OVERLAPS_PARENT: a renamed or sliced parent is not independent")
    folder = root / "adaptive" / child_id
    need(not folder.exists(), "ADAPTIVE_CHILD_EXISTS: child specs already exist")
    folder.mkdir(parents=True)
    specs = {}
    try:
        for stage in ("crucible", "whetstone", "temper"):
            source = (base / experiment["specs"][stage]).resolve()
            value = read_json(source)
            if stage == "crucible":
                value["investigation_id"] = f"INV-{child_id}"[:84]
            elif stage == "whetstone":
                value["evaluation_id"] = f"WHT-{child_id}"[:84]
            else:
                value["backtest_id"] = f"TMP-{child_id}"[:84]
            _apply_dimension(dimension, change, value, stage, binding)
            path = folder / f"{stage}.json"
            raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
            K.atomic_write_once(path, raw)
            specs[stage] = path.relative_to(root).as_posix()
        return specs, binding
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def compile(programme_root, run_id, experiment_id, *, child_id, dimension, change,
            justification, evidence=None):
    """Build the admitted child and its campaign manifest. Nothing runs."""
    K.identifier(child_id, "ADAPTIVE_CHILD_ID")
    if dimension not in EXECUTABLE:
        raise LabError(f"ADAPTIVE_DIMENSION_UNSUPPORTED: {dimension}")
    view = _parent(programme_root, run_id, experiment_id)
    run = view["run"]
    need(run["status"] == "COMPLETE", "ADAPTIVE_PARENT_INCOMPLETE")
    base = Path(run["manifest_path"]).parent
    parent_manifest_path = Path(run["manifest_path"])
    specs, binding = prepare_specs(parent_manifest_path, experiment_id, child_id=child_id,
                                   dimension=dimension, change=change, root=base)
    manifest_path = base / f"adaptive-{child_id}.json"
    try:
        return _assemble(view=view, run=run, base=base,
                         parent_manifest_path=parent_manifest_path, specs=specs,
                         binding=binding, child_id=child_id, dimension=dimension,
                         change=change, justification=justification,
                         evidence=evidence, programme_root=programme_root,
                         experiment_id=experiment_id, manifest_path=manifest_path,
                         run_id=run_id)
    except Exception:
        _discard_child(base, child_id)
        raise


def _assemble(*, view, run, base, parent_manifest_path, specs, binding, child_id,
              dimension, change, justification, evidence, programme_root,
              experiment_id, manifest_path, run_id):
    """Assemble and check one child after its specs exist."""
    variant = A.variant(
        f"{child_id}-VAR", dimension, justification,
        addresses=view["diagnosis"]["primary_failure_class"], specs=specs,
        changes={dimension: dict(change)}, **(dict(evidence or {})),
        tags=[f"parent:{experiment_id}", "adaptive-child"])
    state = PR.load(programme_root)
    declared = state["declaration"].get("adaptation_authority")
    used = list(state["children"].values())
    runs_used = sum(int(item.get("stage_runs") or 0) for item in used)
    ledger_trials = sum(int(item.get("trials") or 0)
                        for item in state["runs"].values())
    max_children = max(1, int((declared or {}).get("max_children", 1)))
    max_stage_runs = max(3, int((declared or {}).get("max_stage_runs", 12)))
    fits = bool(declared) and dimension in (declared.get("dimensions") or []) \
        and len(used) < max_children \
        and runs_used + 12 <= max_stage_runs
    authority = "WITHIN_PROGRAMME" if fits else "OWNER_APPROVAL"
    parent_manifest = read_json(parent_manifest_path)
    child_dataset = binding or dict(parent_manifest["dataset"])
    confirmation = parent_manifest.get("rules", {}).get("confirmation") or {}
    confirmation_sha = None
    if confirmation.get("manifest"):
        conf_path = Path(confirmation["manifest"])
        if not conf_path.is_absolute():
            conf_path = (base / conf_path).resolve()
        confirmation_sha = read_json(conf_path)["sha256"]
    cost_ancestors = sum(1 for item in used if item.get("dimension") == "COST")
    if binding is not None and state.get("exposures"):
        child_manifest = read_json(Path(binding["manifest"]))
        panel = Path(binding["manifest"]).parent / child_manifest["panel"]
        observed = PR.observation(panel, binding["sha256"],
                                  child_manifest.get("columns") or {})
        parent_experiment = next((row for row in parent_manifest["experiments"]
                                  if row["id"] == experiment_id), None)
        parent_spec = (read_json((base / parent_experiment["specs"]["whetstone"]).resolve())
                       if parent_experiment else {})
        horizon = int((parent_spec.get("validation") or {}).get(
            "target_horizon_periods", 1))
        for exposure in state["exposures"].values():
            if exposure.get("state") == "RELEASED":
                continue
            found = PR.overlap(observed, exposure.get("observation") or {},
                               horizon_days=horizon)
            need(PR.proven_disjoint(found),
                 "ADAPTIVE_CONFIRMATION_OVERLAP: the child dataset shares protected observations")
    proposal = A.propose(
        view["parent"], view["diagnosis"], [variant],
        budget=A.budget(max_children=max_children, max_stage_runs=max_stage_runs,
                        max_cost_descendants=int((declared or {}).get("max_cost_descendants", 1)),
                        max_trials=max(1, ledger_trials + 1)),
        children_so_far=[{"variant_id": item.get("variant_id"), "trials_declared": 1,
                          "dimension": item.get("dimension")} for item in used],
        ledger_trials=ledger_trials, child_dataset_sha256=child_dataset["sha256"],
        confirmation=(({"dataset_sha256": confirmation_sha})
                      if confirmation_sha else None),
        cost_ancestors=cost_ancestors,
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
    v3 = parent_manifest.get("schema") == "LAB_CAMPAIGN_V003"
    adaptive = {"child_id": child_id, "parent_run_id": run_id,
                "parent_experiment_id": experiment_id,
                "parent_result_sha256": view["result_sha256"],
                "dimension": dimension, "authority": authority}
    value = {"schema": "LAB_CAMPAIGN_V003" if v3 else "LAB_CAMPAIGN_V002",
             "campaign_id": child_id, "fixture": parent_manifest["fixture"],
             "question": f"Adaptive child of {experiment_id}: {justification[:300]}",
             "dataset": dict(child_dataset), "experiments": [experiment],
             "rules": rules, "programme": dict(parent_manifest["programme"]),
             "adaptive": adaptive}
    if v3:
        value["programme_id"] = parent_manifest["programme_id"]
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
            "dimension": dimension, "change": dict(change),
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
        used = list(state["children"].values())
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

"""One bounded campaign: verified dataset, scientific handoff, ledger, policy.

The campaign is the single conductor. It runs declared Crucible, Whetstone and
Temper specs, turns Whetstone out-of-sample predictions into the Temper signal,
tunes only on each outer training window, counts every inspected configuration,
computes grouped PBO over comparable return series, writes Armoury memory, and
confirms a candidate by retraining its selected model on a disjoint later panel.

It never generates a hypothesis, acquires data, calls a model or places an order.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.armoury_v1 import memory as A
from src.research.artifact_v1 import read_json, write_once
from src.research.crucible_v1 import contract as CC
from src.research.spec import canonical, digest
from src.research.temper_v1 import contract as TC
from src.research.temper_v1 import pbo as P
from src.research.whetstone_v1 import contract as WHC

from . import BANNER, LabError, SCHEMA, need
from . import accounting as ACC
from . import dataset as D
from . import ledger as L
from . import memory as M
from . import policy as POL

STAGE_SUCCESS = {"crucible": "SUPPORTED_ASSOCIATION",
                 "whetstone": "INCREMENTAL_SKILL_SUPPORTED",
                 "temper": "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}
TIERS = {"STANDARD", "HIGH"}
CONFIRMATION_PROCEDURE = "RETUNE_EACH_CONFIRMATION_FOLD"
CONFIRMATION_SELECTION = "FIRST_ELIGIBLE_IN_DECLARED_ORDER"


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


def _load_specs(experiment, base):
    """Read and validate the three stage specs of one declared experiment."""
    loaded = {}
    for stage, value in experiment["specs"].items():
        path = _spec_path(base, value, f"{experiment['id']}_{stage.upper()}")
        loaded[stage] = (path, read_json(path))
    # All three stages are validated before the plan hash is computed, so an
    # owner cannot approve a plan whose spec would fail after approval. A stage
    # error becomes a LabError, so the CLI reports a refusal instead of a crash.
    for stage, validate in (("crucible", CC.validate_spec), ("whetstone", WHC.validate_spec),
                            ("temper", TC.validate_spec)):
        try:
            validate(loaded[stage][1])
        except LabError:
            raise
        except Exception as error:
            need(False, f"{experiment['id']}_{stage.upper()}_INVALID: {error}")
    return loaded


def _policy(experiment, loaded):
    """Campaign-level scientific policy for one experiment's stage specs."""
    whetstone = loaded["whetstone"][1]
    temper = loaded["temper"][1]
    inference = (whetstone["metrics"].get("ic_inference") or {})
    need(inference.get("method") in {"HAC", "BLOCK_BOOTSTRAP"},
         f"{experiment['id']}_INFERENCE_METHOD: a campaign needs a declared dependence-aware test")
    need(whetstone["metrics"].get("baseline") in {"TRAIN_MEAN", "LINEAR"},
         f"{experiment['id']}_BASELINE: declare the baseline explicitly")
    hold = temper["portfolio"].get("hold_mode", "FIXED_WEIGHTS")
    need(hold == "DRIFT", f"{experiment['id']}_HOLD_MODE: a campaign needs drifted weights")
    return {"ic_inference": inference["method"], "baseline": whetstone["metrics"]["baseline"],
            "hold_mode": hold, "folds": len(whetstone["validation"]["folds"]),
            "portfolio": temper["portfolio"], "costs": temper["costs"]}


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
    # A verified panel is not an eligible panel. The campaign refuses a dataset
    # that fails eligibility for the purpose its fixture can support, so a FAIL
    # quality report or an unbound legacy manifest cannot enter a campaign.
    from . import eligibility as E
    eligible = E.evaluate(dataset_path, E.purpose_for_fixture(manifest["fixture"]))
    need(eligible["status"] != "REFUSED",
         "DATASET_NOT_ELIGIBLE:" + ",".join(eligible["refusals"]))
    manifest["_eligibility"] = eligible
    memory = manifest.get("memory")
    if memory is not None:
        need(isinstance(memory, dict) and set(memory) == {"root"}, "MEMORY")
        _text(memory.get("root"), "MEMORY_ROOT", 500)
        need((base / memory["root"]).is_dir(), "MEMORY_ROOT_MISSING")
    handoff = manifest.get("handoff")
    if handoff is not None:
        need(isinstance(handoff, dict) and set(handoff) <= {"path", "sha256"}, "HANDOFF")
        path = (base / _text(handoff.get("path"), "HANDOFF_PATH")).resolve()
        need(path.is_file(), "HANDOFF_MISSING")
        from . import investigation as INV
        checked = INV.verify(path)
        need(checked["status"] == "VERIFIED", "HANDOFF_NOT_VERIFIED")
        need(checked["readiness"] == "READY_FOR_LAB", "HANDOFF_NOT_READY")
        # The tier declares its execution route. A confirmatory handoff belongs to
        # a Level A study packet, never to a Lab campaign with no signed packet.
        need(checked.get("execution") == "LAB_CAMPAIGN", "HANDOFF_REVIEW_ROUTE_NOT_LAB")
        need(checked["dataset_sha256"] == verified["sha256"], "HANDOFF_DATASET_MISMATCH")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if handoff.get("sha256") is not None:
            need(handoff["sha256"] == actual, "HANDOFF_CHANGED")
        handoff["_sha256"] = actual
    experiments = manifest.get("experiments")
    need(isinstance(experiments, list) and 1 <= len(experiments) <= 100, "EXPERIMENTS")
    seen, families = set(), {}
    for index, experiment in enumerate(experiments):
        need(isinstance(experiment, dict), f"EXPERIMENT_{index}_OBJECT")
        allowed = {"id", "hypothesis_id", "family", "comparison_family", "specs", "review_tier",
                   "tags", "tuning", "hypothesis"}
        need(set(experiment) <= allowed, f"EXPERIMENT_{index}_FIELDS:{sorted(set(experiment) - allowed)}")
        for key in ("id", "hypothesis_id", "family", "comparison_family", "specs"):
            need(experiment.get(key), f"EXPERIMENT_{index}_{key.upper()}")
        need(isinstance(experiment["comparison_family"], str)
             and 1 <= len(experiment["comparison_family"]) <= 60,
             f"EXPERIMENT_{index}_COMPARISON_FAMILY")
        need(experiment["id"] not in seen, f"EXPERIMENT_DUPLICATE:{experiment['id']}")
        seen.add(experiment["id"])
        need(experiment.get("review_tier", "STANDARD") in TIERS, f"EXPERIMENT_{index}_REVIEW_TIER")
        tags = experiment.get("tags", [])
        need(isinstance(tags, list) and len(tags) <= 20
             and all(isinstance(tag, str) and 1 <= len(tag) <= 60 for tag in tags),
             f"EXPERIMENT_{index}_TAGS")
        if experiment.get("hypothesis") is not None:
            h = experiment["hypothesis"]
            need(isinstance(h, dict) and set(h) == {"mechanism", "predictor", "outcome"},
                 f"EXPERIMENT_{index}_HYPOTHESIS")
            for value in h.values():
                _text(value, f"EXPERIMENT_{index}_HYPOTHESIS", 500)
        if experiment.get("tuning") is not None:
            tune = experiment["tuning"]
            need(isinstance(tune, dict) and set(tune) <= {"grid", "minimum_periods"}, "TUNING")
            need(isinstance(tune.get("grid"), dict) and tune["grid"], "TUNING_GRID")
            need(type(tune.get("minimum_periods", 2)) is int and 2 <= tune["minimum_periods"] <= 100,
                 "TUNING_PERIODS")
        specs = experiment["specs"]
        need(isinstance(specs, dict) and set(specs) == {"crucible", "whetstone", "temper"},
             f"EXPERIMENT_{index}_SPECS")
        for stage, value in specs.items():
            _spec_path(base, value, f"EXPERIMENT_{index}_{stage.upper()}")
        loaded = _load_specs(experiment, base)
        policy = _policy(experiment, loaded)
        experiment["_policy"] = policy
        # A comparison family must be declared before results and must hold the
        # portfolio and cost policy fixed. PBO then compares signal and model
        # alternatives, not two different risk designs.
        identity = {"portfolio": policy["portfolio"], "costs": policy["costs"]}
        previous = families.setdefault(experiment["comparison_family"], identity)
        need(previous == identity,
             f"EXPERIMENT_{index}_COMPARISON_FAMILY_POLICY:{experiment['comparison_family']}")
    selection = manifest.get("selection", {"policy": "FIXED"})
    need(selection.get("policy") in POL.POLICIES, "SELECTION_POLICY")
    rules = manifest.get("rules")
    need(isinstance(rules, dict), "RULES")
    need(isinstance(rules.get("max_experiments"), int) and 1 <= rules["max_experiments"] <= 100,
         "MAX_EXPERIMENTS")
    need(isinstance(rules.get("max_stage_runs"), int)
         and 1 <= rules["max_stage_runs"] <= ACC.MAX_STAGE_RUNS, "MAX_STAGE_RUNS")
    for key in ("max_model_fits", "max_tuning_configurations", "max_cost_stress_runs"):
        if rules.get(key) is not None:
            need(type(rules[key]) is int and 1 <= rules[key] <= 1000000, key.upper())
    multipliers = rules.get("cost_multipliers", [1.0])
    need(isinstance(multipliers, list) and 1 <= len(multipliers) <= 6,
         "COST_MULTIPLIERS")
    need(all(type(x) in (int, float) and math.isfinite(float(x)) and 1.0 <= x <= 10.0
             for x in multipliers), "COST_MULTIPLIER_VALUE")
    need(multipliers[0] == 1.0, "COST_BASE_MUST_BE_FIRST")
    maximum_pbo = rules.get("maximum_pbo", 0.5)
    need(type(maximum_pbo) in (int, float) and 0.0 <= maximum_pbo <= 1.0, "MAXIMUM_PBO")
    signal_age = rules.get("max_signal_age_days", 5)
    need(type(signal_age) is int and 0 <= signal_age <= 365, "MAX_SIGNAL_AGE")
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
    battle = rules.get("battle")
    if battle is not None:
        need(isinstance(battle, dict), "BATTLE")
        need(set(battle) <= {"ledger", "subject", "as_of", "horizon_end", "forecast", "notes"},
             "BATTLE_FIELDS")
        for key in ("ledger", "subject", "as_of", "horizon_end"):
            _text(battle.get(key), f"BATTLE_{key.upper()}", 500)
        need(type(battle.get("forecast")) in (int, float) and math.isfinite(float(battle["forecast"])),
             "BATTLE_FORECAST")
        try:
            as_of = date.fromisoformat(battle["as_of"])
            horizon = date.fromisoformat(battle["horizon_end"])
        except ValueError as error:
            raise LabError("BATTLE_DATE") from error
        need(as_of <= horizon, "BATTLE_HORIZON")
        need(battle.get("notes") is None or isinstance(battle["notes"], str), "BATTLE_NOTES")
    programme = manifest.get("programme")
    if programme is not None:
        need(isinstance(programme, dict) and set(programme) == {"root", "programme_id"},
             "PROGRAMME")
        from . import contracts_v003 as K
        from . import programme as PR
        root = _text(programme.get("root"), "PROGRAMME_ROOT", 300)
        _text(programme.get("programme_id"), "PROGRAMME_ID", 64)
        resolved = K.safe_relative(base, root)
        need((resolved / PR.DECLARATION).is_file(), "PROGRAMME_UNKNOWN")
        declared = read_json(resolved / PR.DECLARATION)
        need(declared.get("programme_id") == programme["programme_id"],
             "PROGRAMME_ID_MISMATCH")
        # A programme-bound manifest must declare every experiment it will run.
        # A shorter list would silently reduce the programme's trial count.
        need(len(experiments) == rules["max_experiments"], "CAMPAIGN_TRUNCATED")
        programme["_root"] = str(resolved)
        if confirmation is not None:
            conf_path = Path(confirmation["_path"])
            conf_manifest = read_json(conf_path)
            panel = conf_path.parent / conf_manifest["panel"]
            manifest["_confirmation_observation"] = PR.observation(
                panel, confirmation["_sha256"], conf_manifest.get("columns"))
    resume = manifest.get("resume")
    if resume is not None:
        need(isinstance(resume, dict) and set(resume) <= {
            "run_id", "original_plan_sha256", "completed", "inherited_trials",
            "stage_runs_inherited", "attempt", "confirmation_available"}, "RESUME")
        _text(resume.get("run_id"), "RESUME_RUN", 64)
        need(isinstance(resume.get("original_plan_sha256"), str)
             and len(resume["original_plan_sha256"]) == 64, "RESUME_PLAN")
        need(isinstance(resume.get("completed"), list), "RESUME_COMPLETED")
        need(type(resume.get("inherited_trials")) is int
             and resume["inherited_trials"] >= 0, "RESUME_TRIALS")
        need(type(resume.get("stage_runs_inherited")) is int
             and resume["stage_runs_inherited"] >= 0, "RESUME_STAGE_RUNS")
        need(type(resume.get("attempt")) is int and resume["attempt"] >= 1, "RESUME_ATTEMPT")
        need(type(resume.get("confirmation_available")) is bool, "RESUME_CONFIRMATION")
        if not resume["confirmation_available"]:
            need("confirmation" not in rules, "RESUME_CONFIRMATION_RETAINED")
        # A resume block is a claim about a real verified attempt. The registry
        # re-derives the plan, the completed set, the remaining set and both
        # spent counters; a hand-written block cannot name its own truth.
        need(programme is not None, "RESUME_UNBOUND")
        from . import programme as PR
        contract = PR.resume_contract(programme["_root"], resume["run_id"],
                                      for_run=manifest["campaign_id"])
        need(contract["original_plan_sha256"] == resume["original_plan_sha256"],
             "RESUME_PLAN_MISMATCH")
        need(sorted(contract["completed"]) == sorted(resume["completed"]),
             "RESUME_COMPLETED_MISMATCH")
        need(sorted(row["id"] for row in experiments) == sorted(contract["remaining"]),
             "RESUME_REMAINING_MISMATCH")
        need(int(resume["inherited_trials"]) == contract["trials_spent"],
             "RESUME_TRIALS_MISMATCH")
        need(int(resume["stage_runs_inherited"]) == contract["stage_runs_spent"],
             "RESUME_STAGE_RUNS_MISMATCH")
        need(not contract["blockers"],
             "RESUME_REFUSED:" + ",".join(contract["blockers"]))
    adaptive = manifest.get("adaptive")
    if adaptive is not None:
        need(isinstance(adaptive, dict) and set(adaptive) == {
            "child_id", "parent_run_id", "parent_experiment_id", "parent_result_sha256",
            "dimension", "authority"}, "ADAPTIVE")
        for key in ("child_id", "parent_run_id", "parent_experiment_id"):
            _text(adaptive.get(key), f"ADAPTIVE_{key.upper()}", 64)
        need(isinstance(adaptive.get("parent_result_sha256"), str)
             and len(adaptive["parent_result_sha256"]) == 64, "ADAPTIVE_PARENT_RESULT")
        need(adaptive.get("dimension") in {"MEASUREMENT", "MODEL", "COST"},
             "ADAPTIVE_DIMENSION")
        need(adaptive.get("authority") in {"WITHIN_PROGRAMME", "OWNER_APPROVAL"},
             "ADAPTIVE_AUTHORITY")
    manifest["_dataset_path"] = str(dataset_path)
    return manifest


def _plan_value(manifest):
    experiments = []
    for experiment in manifest["experiments"]:
        specs = {}
        for stage, value in experiment["specs"].items():
            path = (Path(manifest["_base"]) / value).resolve()
            specs[stage] = {"sha256": digest(read_json(path)), "path": value}
        experiments.append({
            "id": experiment["id"], "hypothesis_id": experiment["hypothesis_id"],
            "family": experiment["family"],
            "comparison_family": experiment["comparison_family"],
            "review_tier": experiment.get("review_tier", "STANDARD"),
            "tags": experiment.get("tags", []), "hypothesis": experiment.get("hypothesis"),
            "tuning": experiment.get("tuning"), "specs": specs,
        })
    rules = {"max_experiments": manifest["rules"]["max_experiments"],
             "max_stage_runs": manifest["rules"]["max_stage_runs"],
             "max_model_fits": manifest["rules"].get("max_model_fits"),
             "max_tuning_configurations": manifest["rules"].get("max_tuning_configurations"),
             "max_cost_stress_runs": manifest["rules"].get("max_cost_stress_runs"),
             "cost_multipliers": manifest["rules"].get("cost_multipliers", [1.0]),
             "maximum_pbo": manifest["rules"].get("maximum_pbo", 0.5),
             "max_signal_age_days": manifest["rules"].get("max_signal_age_days", 5)}
    confirmation = manifest["rules"].get("confirmation")
    if confirmation and confirmation.get("enabled"):
        rules["confirmation"] = {"enabled": True, "manifest": confirmation["manifest"],
                                 "sha256": confirmation["_sha256"],
                                 "range": confirmation["_range"],
                                 "procedure": CONFIRMATION_PROCEDURE,
                                 "selection": CONFIRMATION_SELECTION}
    if manifest["rules"].get("battle") is not None:
        battle = manifest["rules"]["battle"]
        rules["battle"] = {key: battle.get(key) for key in
                           ("ledger", "subject", "as_of", "horizon_end", "forecast", "notes")}
    value = {"schema": "LAB_CAMPAIGN_PLAN_V002", "campaign_id": manifest["campaign_id"],
            "question": manifest["question"], "fixture": manifest["fixture"],
            "dataset": {"manifest": manifest["dataset"]["manifest"],
                        "sha256": manifest["dataset"]["sha256"],
                        "eligibility": {
                            key: manifest["_eligibility"][key] for key in
                            ("status", "purpose", "evidence_grade", "refusals", "warnings")}},
            "experiments": experiments, "selection": manifest.get("selection", {"policy": "FIXED"}),
            "rules": rules, "authorises": []}
    if manifest.get("memory") is not None:
        value["memory"] = {"root": manifest["memory"]["root"]}
    if manifest.get("handoff") is not None:
        value["handoff"] = {"path": manifest["handoff"]["path"],
                            "sha256": manifest["handoff"]["_sha256"]}
    if manifest.get("programme") is not None:
        value["programme_id"] = manifest["programme"]["programme_id"]
    if manifest.get("resume") is not None:
        value["resume"] = {key: manifest["resume"][key] for key in
                           ("run_id", "original_plan_sha256", "completed", "inherited_trials",
                            "stage_runs_inherited", "attempt", "confirmation_available")}
    if manifest.get("adaptive") is not None:
        value["adaptive"] = {key: manifest["adaptive"][key] for key in
                             ("child_id", "parent_run_id", "parent_experiment_id",
                              "parent_result_sha256", "dimension", "authority")}
    return value


def programme_of(manifest):
    """The verified programme root bound to this manifest, or None."""
    block = manifest.get("programme")
    return block["_root"] if block else None


def budget_reservation(manifest):
    """The exact operational reservation for this plan, and its verdict."""
    experiments = manifest["experiments"]
    reservation = ACC.reserve(
        experiments, manifest["rules"].get("cost_multipliers", [1.0]),
        bool(manifest["rules"].get("confirmation")),
        lambda experiment: experiment["_policy"]["folds"],
        lambda experiment: experiment["_policy"]["baseline"])
    verdict = ACC.budget_verdict(reservation, manifest["rules"])
    return reservation, verdict


def _require_budget(manifest):
    reservation, verdict = budget_reservation(manifest)
    need(verdict["status"] == "FEASIBLE",
         f"STAGE_BUDGET: {sorted(verdict['breaches'])} exceeds the declared limits")
    return reservation, verdict


def check(manifest_path):
    manifest_path = Path(manifest_path)
    manifest = _validate(read_json(manifest_path), manifest_path.parent)
    manifest["_base"] = str(manifest_path.parent)
    value = _plan_value(manifest)
    reservation, verdict = budget_reservation(manifest)
    return {"status": "READY" if verdict["status"] == "FEASIBLE" else "REFUSED",
            "campaign_id": manifest["campaign_id"],
            "plan_sha256": digest(value), "dataset_sha256": value["dataset"]["sha256"],
            "experiments": len(value["experiments"]), "policy": value["selection"]["policy"],
            "budget": verdict, "reservation": reservation,
            "selection_unit": ACC.SELECTION_UNIT,
            "authorises": []}


def _run_stage(stage, spec_path, work, owner):
    from src.research.crucible_v1 import runner as CR
    from src.research.temper_v1 import runner as TR
    from src.research.whetstone_v1 import runner as WR
    module = {"crucible": CR, "whetstone": WR, "temper": TR}[stage]
    frozen, _ = module.plan(spec_path, work, owner)
    result, _ = module.run_plan(work / "plan.json", work)
    return frozen, result


def _resolved_spec(source, panel, out):
    spec = read_json(source)
    spec["dataset"] = {"path": str(Path(panel).resolve()), "format": "CSV",
                       "sha256": hashlib.sha256(Path(panel).read_bytes()).hexdigest()}
    return spec


def _write_spec(path, spec):
    raw = (json.dumps(spec, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    write_once(path, raw)


def _outcome(stage, classification):
    return "PASS" if classification == STAGE_SUCCESS[stage] else "FAIL"


def _append(ledger, campaign_id, experiment, stage, configuration_id, parameters, status, outcome,
            result_sha256=None, trials=1, parent=None, failure_class=None, selection=False):
    return ledger.append({
        "campaign_id": campaign_id, "experiment_id": experiment["id"],
        "family": experiment["family"], "stage": stage, "configuration_id": configuration_id,
        "parameters": parameters, "status": status, "outcome": outcome, "trials": trials,
        "result_sha256": result_sha256, "parent": parent, "failure_class": failure_class,
        "selection": selection,
    })


def _armoury(memory, experiment, stage, result):
    if stage == "WHETSTONE_TUNE":
        return "SKIPPED"
    hypothesis = experiment.get("hypothesis") or {}
    fingerprint = (M.fingerprint(hypothesis["mechanism"], hypothesis["predictor"],
                               hypothesis["outcome"])
                   if all(hypothesis.get(key) for key in ("mechanism", "predictor", "outcome"))
                   else None)
    for entry in memory.load():
        value = entry["entry"]
        if (value.get("result_sha256") == result.get("result_sha256")
                and value.get("hypothesis_id") == experiment["hypothesis_id"]):
            return "ALREADY_RECORDED"
    value = A.from_result(result, lesson=f"{stage} {result['classification']}.",
                          tags=[experiment["family"], *experiment.get("tags", [])][:20])
    value["hypothesis_id"] = experiment["hypothesis_id"]
    if fingerprint is not None:
        value["fingerprint"] = fingerprint
    memory.append(value)
    return "RECORDED"


def _prior(manifest, memory, experiment):
    """Read prior records before an experiment. A declared root joins campaigns."""
    hypothesis = experiment.get("hypothesis") or {}
    fingerprint = (M.fingerprint(hypothesis["mechanism"], hypothesis["predictor"],
                                 hypothesis["outcome"])
                   if all(hypothesis.get(key) for key in ("mechanism", "predictor", "outcome"))
                   else None)
    root = (manifest.get("memory") or {}).get("root")
    if root:
        path = (Path(manifest["_base"]) / root).resolve()
        records = M.load(path)
        value = M.brief(records, fingerprint, tags=[experiment["family"]], limit=5)
        value["source"] = "DECLARED_MEMORY_ROOT"
        value["fingerprint"] = fingerprint
        return value
    if not memory.path.exists():
        return {"count": 0, "prior_outcomes": [], "fingerprint": fingerprint,
                "note": "No prior memory."}
    value = memory.brief(experiment["hypothesis_id"], tags=[experiment["family"]], limit=5)
    value["fingerprint"] = fingerprint
    return value


def _confirmation_spec(source, panel, record, range_end):
    spec = read_json(source)
    spec["validation"] = {**spec["validation"], "folds": _confirmation_folds(spec, panel)}
    model = record["model"]
    spec["model"] = {"primary": model["name"], "params": dict(model.get("params", {}))}
    # The selection spec caps every fold at one decision time. That cap is
    # earlier than the confirmation panel by construction, so it would filter
    # every confirmation row. The confirmation decision clock is its own range
    # end; each fold still binds to its own test start inside the engine.
    if spec.get("point_in_time", {}).get("mode") == "ENFORCED":
        spec["point_in_time"] = {**spec["point_in_time"],
                                 "decision_time": f"{range_end}T23:59:59+00:00"}
    spec["dataset"] = {"path": str(Path(panel).resolve()), "format": "CSV",
                       "sha256": hashlib.sha256(Path(panel).read_bytes()).hexdigest()}
    WHC.validate_spec(spec)
    return spec


def _confirmation_folds(spec, panel):
    with Path(panel).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        column = spec["variables"]["time"]
        need(reader.fieldnames and column in reader.fieldnames, "CONFIRMATION_DATE_COLUMN")
        counts = {}
        for row in reader:
            value = (row.get(column) or "").strip()
            if value:
                counts[value] = counts.get(value, 0) + 1
    dates = sorted(counts)
    need(len(dates) >= 6, "CONFIRMATION_TOO_FEW_DATES")
    embargo = spec["validation"]["embargo_days"]
    horizon = spec["validation"].get("target_horizon_days", 0)
    minimum_train = spec["sample"]["min_train_rows"]
    minimum_test = spec["sample"]["min_test_rows"]
    folds = []
    for fraction in (0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
        start = int(len(dates) * fraction)
        if start >= len(dates) - 1:
            continue
        test_start = date.fromisoformat(dates[start])
        train_end = (test_start - timedelta(days=embargo + horizon + 1)).isoformat()
        if train_end < dates[0]:
            continue
        test_end = dates[min(start + 3, len(dates) - 1)]
        if test_start.isoformat() >= test_end:
            continue
        if folds and test_start.isoformat() <= folds[-1]["test_end"]:
            continue
        train_rows = sum(counts[value] for value in dates if value <= train_end)
        test_rows = sum(counts[value] for value in dates[start:start + 4])
        if train_rows < minimum_train or test_rows < minimum_test:
            continue
        folds.append({"train_start": dates[0], "train_end": train_end,
                      "test_start": test_start.isoformat(), "test_end": test_end})
    need(len(folds) >= 2, "CONFIRMATION_TOO_FEW_FOLDS")
    return folds


def _pbo_screen(groups, candidates):
    """The campaign screen is PASS only when every candidate group passes."""
    if not candidates:
        return "NOT_APPLICABLE"
    keys = {candidate.get("pbo_group") for candidate in candidates}
    relevant = [group for group in groups if group.get("group") in keys]
    if not relevant:
        return "NOT_COMPUTED"
    if all(group.get("screen") == "PASS" for group in relevant):
        return "PASS"
    if any(group.get("screen") == "FAIL" and group.get("status") == "COMPUTED"
           for group in relevant):
        return "FAIL"
    if any(group.get("status") != "COMPUTED" for group in relevant):
        return "NOT_COMPUTED"
    return "FAIL"


PBO_BLOCKS = 6
MIN_DATES_PER_BLOCK = 5


def _pbo_key(item):
    """A declared comparison family, with the risk and cost policy it fixed."""
    need(item.get("comparison_family"), "PBO_COMPARISON_FAMILY")
    return digest({"comparison_family": item["comparison_family"],
                   "portfolio": item["portfolio"], "costs": item["costs"]})


def _build_pbo(base_variants, out, maximum, candidates):
    groups = {}
    for item in base_variants:
        groups.setdefault(_pbo_key(item), []).append(item)
    computed, results = [], []
    for key, items in sorted(groups.items()):
        group = {"group": key, "family_basis": "DECLARED",
                 "comparison_family": items[0]["comparison_family"],
                 "experiments": [item["id"] for item in items]}
        if len(items) < 2:
            results.append({**group, "status": "NOT_COMPUTED", "reason": "NEEDS_TWO_STRATEGIES",
                            "screen": "NOT_COMPUTED"})
            continue
        series = {item["id"]: {row["date"]: row["return"] for row in item["daily_returns"]}
                  for item in items}
        names = [name for name in series if series[name]]
        if len(names) < 2:
            results.append({**group, "status": "NOT_COMPUTED", "reason": "EMPTY_SERIES",
                            "experiments": names, "screen": "NOT_COMPUTED"})
            continue
        dates = sorted(set.intersection(*(set(series[name]) for name in names)))
        if len(dates) < PBO_BLOCKS * MIN_DATES_PER_BLOCK:
            results.append({**group, "status": "NOT_COMPUTED", "reason": "TOO_FEW_COMMON_DATES",
                            "experiments": names, "common_dates": len(dates),
                            "minimum_common_dates": PBO_BLOCKS * MIN_DATES_PER_BLOCK,
                            "screen": "NOT_COMPUTED"})
            continue
        keep = len(dates) - (len(dates) % PBO_BLOCKS)
        dates = dates[-keep:]
        raw = ("date," + ",".join(names) + "\n"
               + "\n".join(",".join([when, *[f"{series[name][when]:.12f}" for name in names]])
                           for when in dates) + "\n").encode()
        directory = out / "pbo"
        directory.mkdir(parents=True, exist_ok=True)
        matrix_path = directory / f"returns-{key[:16]}.csv"
        write_once(matrix_path, raw)
        try:
            matrix_names, matrix = P.read_matrix(matrix_path)
            result = P.compute(matrix, PBO_BLOCKS)
            result["matrix_sha256"] = hashlib.sha256(raw).hexdigest()
            result["strategy_names"] = matrix_names
            result["group"] = key
            result["family_basis"] = group["family_basis"]
            result["comparison_family"] = group["comparison_family"]
            result["common_dates"] = len(dates)
            result["experiments"] = names
            result["screen"] = "PASS" if result["pbo"] <= maximum else "FAIL"
            # Within-family dispersion of the per-configuration Sharpe ratios.
            # Informational only: the deflated Sharpe uses the campaign-wide
            # selection family in `trial_accounting`, with the same member set
            # as its count. Mixing the two sets is not self-consistent.
            sharpes = []
            for name in names:
                values = [series[name][when] for when in dates]
                mean = sum(values) / len(values)
                variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
                if variance > 0:
                    sharpes.append(mean / math.sqrt(variance))
            result["group_trial_sharpe_sd"] = None
            if len(sharpes) >= 2:
                center = sum(sharpes) / len(sharpes)
                result["group_trial_sharpe_sd"] = math.sqrt(
                    sum((value - center) ** 2 for value in sharpes) / (len(sharpes) - 1))
            result_path = directory / f"result-{key[:16]}.json"
            result_raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
            write_once(result_path, result_raw)
            result["result_sha256"] = hashlib.sha256(result_raw).hexdigest()
            results.append(result)
            computed.append(result)
        except (ValueError, KeyError, TypeError) as error:
            results.append({**group, "status": "NOT_COMPUTED", "reason": str(error)[:300],
                            "experiments": names, "screen": "NOT_COMPUTED"})
    screen = _pbo_screen(results, candidates)
    return {"schema": "LAB_PBO_V003", "status": "COMPUTED" if computed else "NOT_COMPUTED",
            "screen": screen, "maximum": maximum, "blocks": PBO_BLOCKS,
            "minimum_common_dates": PBO_BLOCKS * MIN_DATES_PER_BLOCK,
            "groups": results, "authorises": []}


def _attach_candidate_pbo(pbo, candidates):
    for candidate in candidates:
        group = next((item for item in pbo.get("groups", [])
                      if item.get("group") == candidate.get("pbo_group")), None)
        if group is None:
            candidate["pbo"] = {"group": candidate.get("pbo_group"), "status": "NOT_COMPUTED",
                                "screen": "NOT_COMPUTED", "pbo": None}
            candidate["pbo_pass"] = False
        else:
            candidate["pbo"] = {"group": group["group"], "status": group["status"],
                                "screen": group.get("screen", "NOT_COMPUTED"),
                                "pbo": group.get("pbo"), "experiments": group.get("experiments", []),
                                "comparison_family": group.get("comparison_family")}
            candidate["pbo_pass"] = group.get("screen") == "PASS"
    return candidates


def _battle(rule, out, confirmation):
    from src.research.battle_v1 import ledger as B
    need(confirmation["status"] == "CONFIRMED", "BATTLE_NEEDS_CONFIRMED_CANDIDATE")
    ledger_path = Path(rule["ledger"])
    if not ledger_path.is_absolute():
        ledger_path = out / ledger_path
    value = {
        "schema": "BATTLE_FORECAST_V001",
        "forecast_id": "BTL-" + confirmation["campaign_id"],
        "fixture": confirmation["fixture"],
        "subject": rule["subject"],
        "frozen_at_utc": _now(),
        "as_of": rule["as_of"],
        "horizon_end": rule["horizon_end"],
        "forecast": float(rule["forecast"]),
        "source_sha256": confirmation["temper_result_sha256"],
        "notes": rule.get("notes") or "Declared scalar forecast; not an edge or an order.",
        "authorises": [],
    }
    (out / "battle").mkdir(parents=True, exist_ok=True)
    write_once(out / "battle" / "forecast.json",
               (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())
    entry = B.Ledger(ledger_path).freeze(value)
    return {"status": "FROZEN", "forecast_id": value["forecast_id"], "hash": entry["hash"],
            "authorises": []}


def _report(summary):
    lines = [f"# Campaign {summary['campaign_id']}", "", f"**{summary['banner']}**", "",
             f"- Policy: {summary['policy']}",
             f"- Dataset: `{summary['dataset']['sha256']}` ({summary['dataset']['fixture']}, "
             f"{summary['dataset']['range']['start']} to {summary['dataset']['range']['end']})",
             f"- Plan: `{summary['plan_sha256']}`",
             f"- Configurations inspected: {summary['ledger']['configurations']}",
             f"- PBO screen: {summary['pbo']['screen']}", "",
             "## Experiments", ""]
    for record in summary["experiments"]:
        lines.append(f"### {record['id']} ({record['family']}, {record['review_tier']})")
        lines.append("")
        lines.append(f"Status: {record['status']}; candidate: {record['candidate']}"
                     + (f"; stop: {record['stop_reason']}" if record.get("stop_reason") else ""))
        for stage, result in record["stages"].items():
            lines.append(f"- {stage}: {result.get('status')} {result.get('classification', '')}".rstrip())
        for variant in record.get("temper_variants", []):
            lines.append(f"- temper x{variant['multiplier']}: {variant['classification']}")
        lines.append("")
    lines += ["## PBO", "",
              f"Status: {summary['pbo']['status']}; screen: {summary['pbo']['screen']}.", ""]
    for group in summary["pbo"]["groups"]:
        lines.append(f"- `{group['group'][:12]}`: {group['status']}, "
                     f"screen {group.get('screen', 'NOT_COMPUTED')}, "
                     f"PBO {group.get('pbo', 'n/a')}; experiments {', '.join(group.get('experiments', []))}.")
    lines += ["", "## Candidates", ""]
    for candidate in summary.get("candidates", []):
        final = candidate.get("final_evaluation") or {}
        lines.append(f"- {candidate['experiment_id']}: PBO {candidate['pbo'].get('screen', 'NOT_COMPUTED')}, "
                     f"final {final.get('classification', final.get('status', 'NOT_RUN'))}, "
                     f"eligible {candidate.get('eligible')}, confirmation {candidate.get('confirmation', 'NOT_RUN')}.")
    lines += ["", "## Limits", "",
              "- Historical association and simulation, not a forecast or an edge.",
              "- The ledger counts stage runs, tuning candidates and cost variants.",
              "- Confirmation retunes each confirmation fold, then repeats the handoff on later data.",
              "- No order, capital allocation or downstream authority follows.", ""]
    return "\n".join(lines)


def _verify_result(path, expected):
    path = Path(path)
    need(path.is_file(), "STAGE_RESULT_MISSING")
    value = read_json(path)
    need(value.get("result_sha256") == expected, "STAGE_RESULT_CHANGED")
    body = {key: item for key, item in value.items() if key not in {"result_sha256", "derived_at_utc"}}
    need(digest(body) == expected, "STAGE_RESULT_CHANGED")
    need(value.get("authorises") == [], "STAGE_RESULT_AUTHORISES")
    plan_path = path.parent / "plan.json"
    need(plan_path.is_file(), "STAGE_PLAN_MISSING")
    plan = read_json(plan_path)
    need(digest(plan) == value.get("plan_sha256"), "STAGE_PLAN_CHANGED")
    need(plan.get("spec_sha256") == value.get("spec_sha256"), "STAGE_SPEC_CHANGED")
    need(digest(plan.get("spec")) == plan.get("spec_sha256"), "STAGE_SPEC_CHANGED")
    spec_path = path.parent / "spec.json"
    need(spec_path.is_file(), "STAGE_SPEC_MISSING")
    need(digest(read_json(spec_path)) == plan["spec_sha256"], "STAGE_SPEC_CHANGED")
    dataset = Path(plan["dataset"]["path"])
    need(dataset.is_file(), "STAGE_DATASET_MISSING")
    need(hashlib.sha256(dataset.read_bytes()).hexdigest() == plan["dataset"]["sha256"],
         "STAGE_DATASET_CHANGED")
    return value


def _accounting_from_run(out, summary, plan):
    """Re-derive the selection family from the recorded base Temper results."""
    families = {item["id"]: item.get("comparison_family") for item in plan["experiments"]}
    base = []
    for record in summary["experiments"]:
        variant = record.get("temper")
        if not variant or not variant.get("result_path"):
            continue
        result = read_json(out / variant["result_path"])
        analysis = result.get("analysis") or {}
        base.append({"id": record["id"], "classification": result.get("classification"),
                     "portfolio": analysis.get("portfolio"), "costs": analysis.get("costs"),
                     "comparison_family": families.get(record["id"]),
                     "daily_returns": analysis.get("daily_returns") or []})
    return ACC.selection_family(base, len(plan["experiments"]))


def status(out):
    out = Path(out)
    try:
        summary = read_json(out / "summary.json")
        need(summary.get("schema") == "LAB_CAMPAIGN_SUMMARY_V003", "SUMMARY_SCHEMA")
        need(summary.get("status") == "COMPLETE", "SUMMARY_STATUS_CHANGED")
        need(summary.get("confirmation_procedure") == CONFIRMATION_PROCEDURE,
             "CONFIRMATION_PROCEDURE_CHANGED")
        need(summary.get("confirmation_selection") == CONFIRMATION_SELECTION,
             "CONFIRMATION_SELECTION_CHANGED")
        ledger = L.Ledger(out / "trials.jsonl")
        counted = ledger.count(summary["campaign_id"])
        need(counted["configurations"] == summary["ledger"]["configurations"],
             "LEDGER_COUNT_MISMATCH")
        plan = read_json(out / "plan.json")
        base = {key: value for key, value in plan.items()
                if key not in {"plan_sha256", "owner", "created_at_utc"}}
        need(digest(base) == summary["plan_sha256"], "PLAN_HASH_MISMATCH")
        # The trial count and the cross-trial dispersion must describe the same
        # strategies. Both are re-derived from the recorded base results.
        accounting = _accounting_from_run(out, summary, plan)
        recorded = summary.get("trial_accounting") or {}
        need(recorded.get("sha256") == accounting["sha256"], "TRIAL_ACCOUNTING_CHANGED")
        need(recorded.get("trials") == accounting["trials"], "TRIAL_ACCOUNTING_CHANGED")
        need(recorded.get("dispersion") == accounting["dispersion"], "TRIAL_ACCOUNTING_CHANGED")
        need(recorded.get("declared_experiments") == accounting["declared_experiments"],
             "TRIAL_ACCOUNTING_CHANGED")
        need(recorded.get("effective_trials") == accounting["effective_trials"],
             "TRIAL_ACCOUNTING_CHANGED")
        need(summary.get("selection_family_trials") == accounting["trials"],
             "TRIAL_ACCOUNTING_CHANGED")
        for record in summary["experiments"]:
            for stage, result in record["stages"].items():
                if stage == "tuning" or result.get("status") == "ERROR":
                    continue
                _verify_result(out / result["result_path"], result["result_sha256"])
            if record.get("tuning"):
                path = out / "work" / record["id"] / "whetstone" / "tuning.json"
                need(path.is_file(), "TUNING_MISSING")
                need(hashlib.sha256(path.read_bytes()).hexdigest() == record["tuning"]["sha256"],
                     "TUNING_CHANGED")
            for variant in record.get("temper_variants", []):
                _verify_result(out / variant["result_path"], variant["result_sha256"])
        pbo = summary.get("pbo") or {}
        need(pbo.get("maximum") == plan["rules"].get("maximum_pbo"), "PBO_MAXIMUM_CHANGED")
        candidates = summary.get("candidates", [])
        need(pbo.get("screen") == _pbo_screen(pbo.get("groups", []), candidates),
             "PBO_SCREEN_CHANGED")
        for group in pbo.get("groups", []):
            if group.get("status") == "COMPUTED":
                need(group.get("matrix_sha256"), "PBO_MATRIX_MISSING")
                need(group.get("result_sha256"), "PBO_RESULT_MISSING")
            if group.get("matrix_sha256"):
                path = out / "pbo" / f"returns-{group['group'][:16]}.csv"
                need(hashlib.sha256(path.read_bytes()).hexdigest() == group["matrix_sha256"],
                     "PBO_MATRIX_CHANGED")
            if group.get("result_sha256"):
                path = out / "pbo" / f"result-{group['group'][:16]}.json"
                need(hashlib.sha256(path.read_bytes()).hexdigest() == group["result_sha256"],
                     "PBO_RESULT_CHANGED")
                result = read_json(path)
                for key in ("group", "status", "screen", "pbo", "experiments", "matrix_sha256",
                            "group_trial_sharpe_sd", "comparison_family", "family_basis",
                            "common_dates"):
                    need(result.get(key) == group.get(key), "PBO_RESULT_CHANGED")
        for group in pbo.get("groups", []):
            if group.get("status") == "COMPUTED":
                expected = "PASS" if float(group["pbo"]) <= float(pbo["maximum"]) else "FAIL"
                need(group.get("screen") == expected, "PBO_SCREEN_CHANGED")
        for candidate in summary.get("candidates", []):
            group = next((item for item in pbo.get("groups", [])
                          if item.get("group") == candidate.get("pbo_group")), None)
            need(group is not None and candidate.get("experiment_id") in group.get("experiments", []),
                 "CANDIDATE_PBO_CHANGED")
            pbo_pass = bool(group and group.get("screen") == "PASS")
            need(candidate.get("pbo_pass") is pbo_pass, "CANDIDATE_PBO_CHANGED")
            final = candidate.get("final_evaluation")
            if final and final.get("status") == "COMPLETE":
                value = _verify_result(out / final["result_path"], final["result_sha256"])
                expected_spec_path = f"final/{candidate['experiment_id']}/temper/spec.json"
                expected_result_path = f"final/{candidate['experiment_id']}/temper/result.json"
                need(Path(final.get("spec_path", "")).as_posix() == expected_spec_path,
                     "FINAL_SPEC_CHANGED")
                need(Path(final.get("result_path", "")).as_posix() == expected_result_path,
                     "FINAL_RESULT_CHANGED")
                spec = read_json(out / final["spec_path"])
                base_spec = read_json(out / candidate["temper_spec"])
                expected_backtest = (str(base_spec["backtest_id"]) + "-FINAL")[:80]
                need(spec.get("backtest_id") == expected_backtest, "FINAL_SPEC_CHANGED")
                need(value.get("backtest_id") == expected_backtest, "FINAL_RESULT_CHANGED")
                need(int(spec["evaluation"]["trials"]) == summary["selection_family_trials"],
                     "FINAL_TRIALS_CHANGED")
                need(int(final.get("trials", -1)) == summary["selection_family_trials"],
                     "FINAL_TRIALS_CHANGED")
                need(final.get("trials_family_sha256") == accounting["sha256"],
                     "FINAL_ACCOUNTING_CHANGED")
                # The final spec must be the approved selection configuration,
                # rescored with the complete trial count. A different portfolio,
                # cost rule or signal makes the final evaluation a new test that
                # the owner did not approve.
                expected = read_json(out / candidate["temper_spec"])
                expected["evaluation"] = {**expected["evaluation"],
                                          "trials": summary["selection_family_trials"]}
                sigma = accounting["dispersion"].get("sigma_sr_per_period")
                if sigma is not None:
                    need(final.get("trial_sharpe_sd") == sigma, "FINAL_DISPERSION_CHANGED")
                    expected["evaluation"]["trial_sharpe_sd"] = sigma
                else:
                    expected["evaluation"].pop("trial_sharpe_sd", None)
                expected["backtest_id"] = (str(expected["backtest_id"]) + "-FINAL")[:80]
                need(digest(spec) == digest(expected), "FINAL_SPEC_CHANGED")
                basis = (value.get("analysis", {}).get("metrics", {})
                         .get("deflated_sharpe", {}).get("deflation_basis"))
                need(final.get("deflation_basis") == basis, "FINAL_DEFLATION_CHANGED")
                eligible = (value.get("classification") == STAGE_SUCCESS["temper"] and pbo_pass
                            and basis in {"DECLARED_TRIAL_DISPERSION", "SINGLE_TRIAL_NO_DEFLATION"})
                need(candidate.get("eligible") is eligible, "CANDIDATE_ELIGIBLE_CHANGED")
            else:
                need(candidate.get("eligible") is False, "CANDIDATE_ELIGIBLE_CHANGED")
        confirmation = None
        if (out / "confirmation.json").exists():
            confirmation = read_json(out / "confirmation.json")
            need(confirmation.get("status") in {"CONFIRMED", "REJECTED"}, "CONFIRMATION_STATUS_CHANGED")
            rule = plan["rules"].get("confirmation") or {}
            need(rule.get("selection") == CONFIRMATION_SELECTION, "CONFIRMATION_SELECTION_CHANGED")
            need(confirmation.get("fixture") == plan["fixture"], "CONFIRMATION_FIXTURE_CHANGED")
            need(confirmation.get("selection_range") == summary["dataset"]["range"],
                 "CONFIRMATION_RANGE_CHANGED")
            need(rule.get("range") is not None
                 and confirmation.get("confirmation_range") == rule["range"],
                 "CONFIRMATION_RANGE_CHANGED")
            expected_procedure = (CONFIRMATION_PROCEDURE if confirmation.get("tuning")
                                  else "FIXED_DECLARED_MODEL")
            need(confirmation.get("procedure") == expected_procedure,
                 "CONFIRMATION_PROCEDURE_CHANGED")
            candidate = next((row for row in summary.get("candidates", [])
                              if row.get("experiment_id") == confirmation.get("experiment_id")), None)
            need(candidate is not None and candidate.get("eligible") is True,
                 "CONFIRMATION_CANDIDATE_CHANGED")
            need(candidate.get("configuration_id") == confirmation.get("candidate_configuration_id"),
                 "CONFIRMATION_CANDIDATE_CHANGED")
            if confirmation.get("tuning"):
                path = out / "confirmation" / confirmation["experiment_id"] / "whetstone" / "tuning.json"
                need(hashlib.sha256(path.read_bytes()).hexdigest() == confirmation["tuning"]["sha256"],
                     "CONFIRMATION_TUNING_CHANGED")
                spec = read_json(out / "confirmation" / confirmation["experiment_id"]
                                 / "whetstone" / "spec.json")
                need(spec.get("model", {}).get("per_fold") == confirmation["tuning"]["chosen_by_fold"],
                     "CONFIRMATION_TUNING_CHANGED")
            whetstone = _verify_result(out / "confirmation" / confirmation["experiment_id"] / "whetstone"
                                       / "result.json", confirmation["whetstone_result_sha256"])
            temper = _verify_result(out / "confirmation" / confirmation["experiment_id"] / "temper"
                                    / "result.json", confirmation["temper_result_sha256"])
            need(whetstone.get("classification") == confirmation.get("whetstone_classification"),
                 "CONFIRMATION_CLASSIFICATION_CHANGED")
            need(temper.get("classification") == confirmation.get("temper_classification"),
                 "CONFIRMATION_CLASSIFICATION_CHANGED")
            expected = "CONFIRMED" if (whetstone.get("classification") == STAGE_SUCCESS["whetstone"]
                                       and temper.get("classification") == STAGE_SUCCESS["temper"]) else "REJECTED"
            need(confirmation.get("status") == expected, "CONFIRMATION_STATUS_CHANGED")
            path = out / "confirmation" / confirmation["experiment_id"] / "temper" / "handoff.csv"
            need(hashlib.sha256(path.read_bytes()).hexdigest() == confirmation["handoff_sha256"],
                 "CONFIRMATION_HANDOFF_CHANGED")
        return {"status": "VERIFIED", "campaign_id": summary["campaign_id"],
                "plan_sha256": summary["plan_sha256"],
                "configurations": counted["configurations"],
                "records": counted["records"],
                "pbo": summary["pbo"]["screen"],
                "confirmation": confirmation["status"] if confirmation else "NOT_RUN",
                "authorises": []}
    except (ValueError, OSError, KeyError, TypeError) as error:
        return {"status": "ARTIFACT_CHANGED", "reason": str(error)[:500], "authorises": []}


def index(root):
    """Delegate to the one operational index. Read-only."""
    from . import ops
    return ops.index(root)


def run(manifest_path, out, owner, confirm):
    """Run through the execution driver. The campaign remains the only contract owner."""
    from .driver import run as _run
    return _run(manifest_path, out, owner, confirm)

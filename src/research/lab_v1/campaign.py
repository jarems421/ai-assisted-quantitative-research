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
from . import claims as CL
from . import contracts_v003 as K
from . import dataset as D
from . import feasibility as F
from . import ledger as L
from . import memory as M
from . import policy as POL

STAGE_SUCCESS = {"crucible": "SUPPORTED_ASSOCIATION",
                 "whetstone": "INCREMENTAL_SKILL_SUPPORTED",
                 "temper": "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}
TIERS = {"STANDARD", "HIGH"}
TIERS_V3 = TIERS | {"EXPLORATORY_PANEL", "DOCUMENTARY", "CONFIRMATORY"}
SCHEMA_V3 = "LAB_CAMPAIGN_V003"
CONFIRMATION_PROCEDURE = "RETUNE_EACH_CONFIRMATION_FOLD"
CONFIRMATION_SELECTION = "FIRST_ELIGIBLE_IN_DECLARED_ORDER"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _text(value, where, limit=2000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _identifier(value, where):
    """A campaign or experiment id is one path-safe token, not a path."""
    try:
        return K.identifier(value, where)
    except K.ContractError as error:
        raise LabError(str(error)) from error


def _declared(base, value, where, *, directory=False):
    """Resolve one owner-declared relative path under the campaign root."""
    text = _text(value, where)
    try:
        path = K.safe_relative(base, text)
    except K.ContractError as error:
        raise LabError(str(error)) from error
    if not directory:
        need(path.is_file(), f"{where}_MISSING:{path.name}")
    return path


def _spec_path(base, value, where):
    return _declared(base, value, f"{where}", directory=False)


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
    need(inference.get("method") in {"HAC", "BLOCK_BOOTSTRAP", "EWC"},
         f"{experiment['id']}_INFERENCE_METHOD: a campaign needs a declared dependence-aware test")
    metrics = whetstone["metrics"]
    baseline = metrics.get("baseline")
    if baseline is None:
        # A V002 spec declares a baseline suite, not one baseline string. The
        # campaign records the required train-mean baseline as its comparison.
        baselines = metrics.get("baselines")
        need(isinstance(baselines, list) and "TRAIN_MEAN" in baselines,
             f"{experiment['id']}_BASELINE: declare the baseline explicitly")
        baseline = "TRAIN_MEAN"
    need(baseline in {"TRAIN_MEAN", "LINEAR"},
         f"{experiment['id']}_BASELINE: declare the baseline explicitly")
    hold = temper["portfolio"].get("hold_mode", "FIXED_WEIGHTS")
    need(hold == "DRIFT", f"{experiment['id']}_HOLD_MODE: a campaign needs drifted weights")
    return {"ic_inference": inference["method"], "baseline": baseline,
            "hold_mode": hold, "folds": len(whetstone["validation"]["folds"]),
            "portfolio": temper["portfolio"], "costs": temper["costs"]}


def _validate(manifest, base):
    need(isinstance(manifest, dict), "MANIFEST_OBJECT")
    need(manifest.get("schema") in {SCHEMA, SCHEMA_V3}, "MANIFEST_SCHEMA")
    v3 = manifest.get("schema") == SCHEMA_V3
    _identifier(manifest.get("campaign_id"), "CAMPAIGN_ID")
    if v3:
        _text(manifest.get("programme_id"), "PROGRAMME_ID", 64)
        handoff_digest = manifest.get("handoff_sha256")
        need(handoff_digest is None or (isinstance(handoff_digest, str)
                                        and len(handoff_digest) == 64
                                        and all(c in "0123456789abcdef" for c in handoff_digest)),
             "HANDOFF_SHA256")
    _text(manifest.get("question"), "QUESTION")
    # V002 is also the scaffold's real-data schema. Its fixture label is the
    # source class; the stage specs carry LIVE and the Whetstone clock is
    # ENFORCED. Restricting V002 to synthetic/retrospective made a PUBLIC or
    # LICENSED init plan impossible to check.
    need(manifest.get("fixture") in {"SYNTHETIC", "RETROSPECTIVE", "PUBLIC", "LICENSED"},
         "FIXTURE")
    dataset = manifest.get("dataset")
    need(isinstance(dataset, dict), "DATASET")
    # A dataset may be declared outside the campaign directory. It is an input
    # with its own verified manifest, not a run artifact; stage specs and ids
    # are the paths this boundary owns.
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
    handoff_v2 = None
    if handoff is not None:
        need(isinstance(handoff, dict) and set(handoff) <= {"path", "sha256"}, "HANDOFF")
        path = (base / _text(handoff.get("path"), "HANDOFF_PATH")).resolve()
        need(path.is_file(), "HANDOFF_MISSING")
        recorded = read_json(path)
        if isinstance(recorded, dict) and recorded.get("schema") == "SCOUT_TO_LAB_HANDOFF_V002":
            need(v3, "HANDOFF_V2_REQUIRES_CAMPAIGN_V3")
            from src.research.intelligence_v1 import operational as OP
            checked = OP.validate_handoff_v2(recorded)
            need(checked["status"] == "VALID", "HANDOFF_NOT_VERIFIED")
            need(handoff.get("sha256") == recorded["handoff_sha256"], "HANDOFF_CHANGED")
            need(manifest.get("handoff_sha256") == recorded["handoff_sha256"],
                 "HANDOFF_CHANGED")
            handoff["_sha256"] = recorded["handoff_sha256"]
            handoff_v2 = recorded
        else:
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
    seen, families, family_counts = set(), {}, {}
    for index, experiment in enumerate(experiments):
        need(isinstance(experiment, dict), f"EXPERIMENT_{index}_OBJECT")
        allowed = {"id", "hypothesis_id", "family", "comparison_family", "specs", "review_tier",
                   "tags", "tuning", "hypothesis"}
        if v3:
            allowed |= {"claim_sha256", "spec_sha256", "measurement_bound"}
        need(set(experiment) <= allowed, f"EXPERIMENT_{index}_FIELDS:{sorted(set(experiment) - allowed)}")
        for key in ("id", "hypothesis_id", "family", "comparison_family", "specs"):
            need(experiment.get(key), f"EXPERIMENT_{index}_{key.upper()}")
        _identifier(experiment["id"], f"EXPERIMENT_{index}_ID")
        need(isinstance(experiment["comparison_family"], str)
             and 1 <= len(experiment["comparison_family"]) <= 60,
             f"EXPERIMENT_{index}_COMPARISON_FAMILY")
        family_counts[experiment["comparison_family"]] = (
            family_counts.get(experiment["comparison_family"], 0) + 1)
        # Windows paths are case-insensitive. E01 and e01 must not create two
        # directories that collide on that platform.
        seen_key = experiment["id"].casefold()
        need(seen_key not in seen, f"EXPERIMENT_DUPLICATE:{experiment['id']}")
        seen.add(seen_key)
        need(experiment.get("review_tier", "STANDARD") in (TIERS_V3 if v3 else TIERS),
             f"EXPERIMENT_{index}_REVIEW_TIER")
        if v3:
            claim = experiment.get("claim_sha256")
            need(claim is None or (isinstance(claim, str) and len(claim) == 64
                                   and all(c in "0123456789abcdef" for c in claim)),
                 f"EXPERIMENT_{index}_CLAIM_SHA256")
            hashes = experiment.get("spec_sha256")
            need(isinstance(hashes, dict) and set(hashes) == {"crucible", "whetstone", "temper"},
                 f"EXPERIMENT_{index}_SPEC_SHA256")
            need(all(isinstance(value, str) and len(value) == 64
                     and all(c in "0123456789abcdef" for c in value)
                     for value in hashes.values()),
                 f"EXPERIMENT_{index}_SPEC_SHA256")
            need(experiment.get("measurement_bound") is True,
                 f"EXPERIMENT_{index}_MEASUREMENT_BOUND")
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
        if v3:
            for stage, (path, value) in loaded.items():
                need(digest(value) == experiment["spec_sha256"][stage],
                     f"EXPERIMENT_{index}_{stage.upper()}_SPEC_HASH_CHANGED")
        # Historical adjusted levels can encode future corporate actions.
        # Keep them for ratios and accounting only.
        cr, wh = loaded["crucible"][1], loaded["whetstone"][1]
        levels = {"price_adjusted", loaded["temper"][1]["variables"].get("price_adjusted")}
        features = (cr["variables"]["predictors"] + cr["variables"]["controls"]
                    + wh["variables"]["features"]
                    + [item["column"] for item in cr["sample"]["filters"]])
        need(levels.isdisjoint(features), "ADJUSTED_LEVEL_AS_FEATURE")
        policy = _policy(experiment, loaded)
        experiment["_policy"] = policy
        # A comparison family must be declared before results and must hold the
        # portfolio and cost policy fixed. PBO then compares signal and model
        # alternatives, not two different risk designs.
        identity = {"portfolio": policy["portfolio"], "costs": policy["costs"]}
        previous = families.setdefault(experiment["comparison_family"], identity)
        need(previous == identity,
             f"EXPERIMENT_{index}_COMPARISON_FAMILY_POLICY:{experiment['comparison_family']}")
    if handoff_v2 is not None:
        cards = {card["id"]: card for card in handoff_v2["cards"]}
        extra = [row["id"] for row in experiments if row["id"] not in cards]
        need(not extra, f"HANDOFF_EXPERIMENT_EXTRA:{extra}")
        missing = sorted(set(cards) - {row["id"] for row in experiments})
        need(not missing, f"HANDOFF_CARD_MISSING:{missing}")
        for row in experiments:
            card = cards[row["id"]]
            need(row["hypothesis_id"] == card["hypothesis_id"], "HANDOFF_CARD_CHANGED")
            need(row["comparison_family"] == card["comparison_family"],
                 "HANDOFF_CARD_CHANGED")
            need(row.get("claim_sha256") == card.get("claim_sha256"),
                 "HANDOFF_CARD_CHANGED")
            for stage in ("crucible", "whetstone", "temper"):
                need(row["spec_sha256"][stage] == card["specs"][stage]["sha256"],
                     f"HANDOFF_SPEC_CHANGED:{row['id']}:{stage}")
            need(row.get("measurement_bound") is True, "HANDOFF_MEASUREMENT_MISSING")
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
    need(type(maximum_pbo) in (int, float) and 0.0 <= maximum_pbo < 1.0, "MAXIMUM_PBO")
    # A gate of 1.0 disables the screen, so it is refused outright. 0.5 is the
    # exploratory ceiling; a looser value needs a declared reason and is still
    # visible in the plan.
    if maximum_pbo > 0.5:
        _text(rules.get("maximum_pbo_reason"), "MAXIMUM_PBO_REASON", 500)
    minimum_pbo_group = rules.get("minimum_pbo_group",
                                 5 if manifest["fixture"] != "SYNTHETIC" else 2)
    need(type(minimum_pbo_group) is int and 2 <= minimum_pbo_group <= 100,
         "MINIMUM_PBO_GROUP")
    # Two is the arithmetic floor for a PBO split, not a confirmation design.
    # A real campaign must compare at least five base configurations per family.
    if manifest["fixture"] != "SYNTHETIC":
        need(minimum_pbo_group >= 5, "PBO_GROUP_SMALL")
    if _requires_full_pbo_family(manifest):
        # Reconcile the pilot design with the evidence floor before any run.
        # A family with fewer than the declared minimum can never produce an
        # eligible candidate; the pilot must map ten hypotheses into 5+5 rather
        # than discover the structural failure after paying for every stage.
        underfilled = {name: count for name, count in sorted(family_counts.items())
                       if count < minimum_pbo_group}
        need(not underfilled,
             "PBO_GROUP_UNDERFILLED:" + json.dumps(underfilled, sort_keys=True)
             + f":minimum={minimum_pbo_group}")
    claim_grade = rules.get("claim_grade", "EXPLORATORY")
    need(claim_grade in {"EXPLORATORY", "CONFIRMATORY"}, "CLAIM_GRADE")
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
    # WP-04: a claim grade is a design fact. A confirmatory claim must bind a
    # Level A packet and declare its MDE, power, IC periods and error control.
    # A historical manifest without the block keeps the exploratory default.
    manifest["_claim"] = CL.declaration(rules, base=base)
    if claim_grade == "CONFIRMATORY":
        need(confirmation is not None and confirmation.get("enabled") is True,
             "CLAIM_GRADE_UNSUPPORTED:ONE_USE_CONFIRMATION")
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
        need(adaptive.get("dimension") in {"MEASUREMENT", "MODEL", "COST", "HORIZON",
                                           "PORTFOLIO", "POWER", "POPULATION",
                                           "REPLICATION"},
             "ADAPTIVE_DIMENSION")
        need(adaptive.get("authority") in {"WITHIN_PROGRAMME", "OWNER_APPROVAL"},
             "ADAPTIVE_AUTHORITY")
    manifest["_dataset_path"] = str(dataset_path)
    return manifest


def _plan_value(manifest):
    v3 = manifest.get("schema") == SCHEMA_V3
    experiments = []
    for experiment in manifest["experiments"]:
        specs = {}
        for stage, value in experiment["specs"].items():
            path = K.safe_relative(Path(manifest["_base"]), value)
            specs[stage] = {"sha256": digest(read_json(path)), "path": value}
        row = {
            "id": experiment["id"], "hypothesis_id": experiment["hypothesis_id"],
            "family": experiment["family"],
            "comparison_family": experiment["comparison_family"],
            "review_tier": experiment.get("review_tier", "STANDARD"),
            "tags": experiment.get("tags", []), "hypothesis": experiment.get("hypothesis"),
            "tuning": experiment.get("tuning"), "specs": specs,
        }
        if v3:
            row.update({"claim_sha256": experiment.get("claim_sha256"),
                        "spec_sha256": experiment["spec_sha256"],
                        "measurement_bound": experiment["measurement_bound"]})
        experiments.append(row)
    rules = {"max_experiments": manifest["rules"]["max_experiments"],
             "max_stage_runs": manifest["rules"]["max_stage_runs"],
             "max_model_fits": manifest["rules"].get("max_model_fits"),
             "max_tuning_configurations": manifest["rules"].get("max_tuning_configurations"),
             "max_cost_stress_runs": manifest["rules"].get("max_cost_stress_runs"),
             "cost_multipliers": manifest["rules"].get("cost_multipliers", [1.0]),
             "maximum_pbo": manifest["rules"].get("maximum_pbo", 0.5),
             "max_signal_age_days": manifest["rules"].get("max_signal_age_days", 5)}
    # A new optional rule enters the plan hash only when it is declared, so a
    # historical manifest without it keeps its approved hash.
    for key in ("maximum_pbo_reason", "minimum_pbo_group", "claim_grade"):
        if manifest["rules"].get(key) is not None:
            rules[key] = manifest["rules"][key]
    control = manifest["rules"].get("error_control") or {}
    need(control.get("method", "ALPHA_SPENDING") == "ALPHA_SPENDING"
         and control.get("q", CL.DEFAULT_Q) <= CL.DEFAULT_Q, "PROGRAMME_REQUIRES_ALPHA_SPENDING")
    rules["gate_version"] = "LAB_GATES_V005"
    rules["attempt_index"] = 1
    rules["prior_stage_reservations"] = 0
    if programme_of(manifest) is not None:
        from . import programme as PR
        registrations = PR.load(programme_of(manifest))["runs"]
        current = registrations.get(manifest["campaign_id"])
        earlier = [r for r in registrations.values() if not current or r["seq"] < current["seq"]]
        rules["attempt_index"] += len(earlier)
        rules["prior_stage_reservations"] = sum(r["trials_reserved"] for r in earlier)
    claim = CL.plan_block(manifest["rules"])
    if claim:
        rules["claim"] = claim
    confirmation = manifest["rules"].get("confirmation")
    if confirmation and confirmation.get("enabled"):
        rules["confirmation"] = {"enabled": True, "manifest": confirmation["manifest"],
                                 "sha256": confirmation["_sha256"],
                                 "range": confirmation["_range"],
                                 "procedure": CONFIRMATION_PROCEDURE,
                                 "selection": CONFIRMATION_SELECTION}
    if manifest["rules"].get("anchor") is not None:
        anchor = manifest["rules"]["anchor"]
        rules["anchor"] = {key: anchor[key] for key in
                           ("key_path", "trust_path", "checkout_root", "trust_owner")
                           if anchor.get(key) is not None}
    if manifest["rules"].get("battle") is not None:
        battle = manifest["rules"]["battle"]
        rules["battle"] = {key: battle.get(key) for key in
                           ("ledger", "subject", "as_of", "horizon_end", "forecast", "notes")}
    value = {"schema": ("LAB_CAMPAIGN_PLAN_V003" if v3 else "LAB_CAMPAIGN_PLAN_V002"),
            "campaign_id": manifest["campaign_id"],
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
    elif v3:
        value["programme_id"] = manifest["programme_id"]
    if v3:
        value["handoff_sha256"] = manifest.get("handoff_sha256")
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


def require_programme(manifest_path):
    """Refuse a CLI run whose manifest has no programme registration.

    The library entry point stays available for legacy and synthetic fixtures;
    the owner-facing command is programme-bound.
    """
    path = Path(manifest_path)
    value = _validate(read_json(path), path.parent)
    need(programme_of(value) is not None,
         "PROGRAMME_REQUIRED: the run command needs a programme block")
    return True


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


def _design_feasibility(manifest, base):
    """Deterministic confirmation and PBO geometry for the declared plan."""
    groups = {}
    for experiment in manifest["experiments"]:
        try:
            temper = read_json((Path(base) / experiment["specs"]["temper"]))
            key = _pbo_key({"comparison_family": experiment["comparison_family"],
                            "portfolio": temper["portfolio"], "costs": temper["costs"]})
            name = f"{experiment['comparison_family']}:{key[:8]}"
        except (KeyError, TypeError, LabError):
            # A legacy or reduced manifest still gets a structural count. The
            # full grouping key needs the validated Temper policy.
            name = experiment["comparison_family"]
        groups[name] = groups.get(name, 0) + 1
    minimum = manifest["rules"].get(
        "minimum_pbo_group", 5 if manifest["fixture"] != "SYNTHETIC" else 2)
    pbo = F.assess_pbo_families(groups, minimum_group=minimum)
    confirmation = manifest["rules"].get("confirmation") or {}
    rows, incapable = [], []
    if confirmation.get("enabled"):
        conf_path = Path(confirmation["_path"])
        conf_manifest = read_json(conf_path)
        panel_path = conf_path.parent / conf_manifest["panel"]
        default_column = (conf_manifest.get("columns") or {}).get("date", "date")
        panel = {}

        def panel_dates(column):
            if column not in panel:
                with panel_path.open("r", encoding="utf-8-sig", newline="") as handle:
                    panel[column] = sorted({row.get(column) for row in csv.DictReader(handle)
                                            if (row.get(column) or "").strip()})
            return panel[column]

        dates = panel_dates(default_column)
        folds_cache = {}
        for experiment in manifest["experiments"]:
            spec_path = Path(base) / experiment["specs"]["whetstone"]
            spec = read_json(spec_path)
            horizon = spec["validation"].get("target_horizon_periods",
                                              spec["validation"].get("target_horizon_days", 1))
            method = (spec["metrics"].get("ic_inference") or {}).get("method", "IID")
            time_column = (spec.get("variables") or {}).get("time") or default_column
            declared = panel_dates(time_column)
            # Count the exact test-date union of the folds the confirmation will
            # run. They are generated on the confirmation panel. The selection
            # spec's folds cover a disjoint range and cannot describe this panel.
            if spec_path not in folds_cache:
                try:
                    folds_cache[spec_path] = (_confirmation_folds(spec, panel_path), None)
                except (LabError, ValueError) as error:
                    # A plan whose confirmation folds cannot be built is incapable.
                    folds_cache[spec_path] = (None, str(error))
            folds, fold_error = folds_cache[spec_path]
            actual = 0 if folds is None else len(
                {day for fold in folds for day in declared
                 if fold["test_start"] <= day <= fold["test_end"]})
            row = F.assess_confirmation(len(dates), int(horizon), inference=method,
                                        test_days=actual)
            row["experiment_id"] = experiment["id"]
            row["actual_test_days"] = actual
            if fold_error:
                row["folds_error"] = fold_error
            rows.append(row)
            if row["status"] == "STRUCTURALLY_INCAPABLE":
                incapable.append({"experiment_id": experiment["id"],
                                  "horizon": horizon, "usable_periods":
                                  row["usable_ic_periods"],
                                  "paired_usable_periods":
                                  row["paired_usable_ic_periods"],
                                  "reason": row["reason"],
                                  "minimum_panel_days": row["minimum_panel_days"]})
    return {"confirmation": ({"panel_days": len(dates) if rows else None,
                              "experiments": rows, "incapable": incapable}
                             if confirmation.get("enabled") else None),
            "pbo": pbo, "authorises": []}


def _design_refusal(manifest, design):
    """The one execution and preflight refusal rule."""
    reasons = []
    if manifest["fixture"] != "SYNTHETIC" and (design.get("confirmation") or {}).get("incapable"):
        reasons.append("CONFIRMATION_STRUCTURALLY_INCAPABLE")
    if (_requires_full_pbo_family(manifest)
            and not design["pbo"]["all_families_structurally_capable"]):
        reasons.append("PBO_GROUP_UNDERFILLED")
    return reasons


def check(manifest_path):
    manifest_path = Path(manifest_path)
    manifest = _validate(read_json(manifest_path), manifest_path.parent)
    manifest["_base"] = str(manifest_path.parent)
    value = _plan_value(manifest)
    reservation, verdict = budget_reservation(manifest)
    design = _design_feasibility(manifest, manifest_path.parent)
    status = "READY" if verdict["status"] == "FEASIBLE" else "REFUSED"
    reasons = _design_refusal(manifest, design)
    if reasons:
        status = "REFUSED"
    return {"status": status, "reason": reasons or None,
            "campaign_id": manifest["campaign_id"],
            "plan_sha256": digest(value), "dataset_sha256": value["dataset"]["sha256"],
            "experiments": len(value["experiments"]), "policy": value["selection"]["policy"],
            "budget": verdict, "reservation": reservation,
            "feasibility": design,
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


def stage_stop(stage, classification):
    """The one rule for a stage's stop label.

    A missing classification is not a pass. It becomes ``UNKNOWN`` so the
    experiment stops instead of proceeding to the next stage unclassified.
    """
    need(stage in STAGE_SUCCESS, f"STAGE_STOP_STAGE:{stage}")
    if not isinstance(classification, str) or not classification.strip():
        return "UNKNOWN"
    classification = classification.strip()
    return None if classification == STAGE_SUCCESS[stage] else classification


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
    # One typed record per experiment, at its terminal stage. Write it before
    # the Armoury row: a retry sees the Armoury duplicate and must not skip the
    # typed record because of that.
    success = STAGE_SUCCESS.get(str(stage).lower())
    terminal = (str(stage).upper() == "TEMPER"
                or (success is not None and result.get("classification") != success))
    if terminal:
        root = getattr(memory, "declared_root", None) or memory.path.parent
        context = getattr(memory, "memory_context", {}) or {}
        M.write_record(root, M.memory_record(context, experiment, stage, result))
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
    memory.memory_context = {
        "campaign_id": manifest.get("campaign_id"),
        "programme_id": ((manifest.get("programme") or {}).get("programme_id")
                         or manifest.get("programme_id") or "UNBOUND_PROGRAMME"),
        "dataset_sha256": (manifest.get("dataset") or {}).get("sha256"),
        "fixture": manifest.get("fixture"),
    }
    if root:
        path = (Path(manifest["_base"]) / root).resolve()
        memory.declared_root = path
        value = M.brief_root(path, fingerprint, tags=[experiment["family"]], limit=5)
        value["source"] = "DECLARED_MEMORY_ROOT"
        value["fingerprint"] = fingerprint
        return value
    memory.declared_root = None
    if not memory.path.exists():
        return {"count": 0, "prior_outcomes": [], "fingerprint": fingerprint,
                "note": "No prior memory."}
    value = M.brief(memory.load(), fingerprint, tags=[experiment["family"]], limit=5)
    value["fingerprint"] = fingerprint
    return value


def _confirmation_spec(source, panel, record, range_end, *, retunes=False):
    spec = read_json(source)
    spec["validation"] = {**spec["validation"], "folds": _confirmation_folds(spec, panel)}
    model = record["model"]
    # A declared per-fold vector belongs to the selection fold schedule. The
    # confirmation schedule is different, and no frozen rule maps one vector
    # to the other. Refuse rather than silently fit the global parameters.
    if model.get("parameter_basis") == "DECLARED_PER_FOLD" and not retunes:
        need(False, "CONFIRMATION_PER_FOLD_UNSUPPORTED")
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
    v2 = spec.get("schema") == "WHETSTONE_EVALUATION_SPEC_V002"
    embargo = spec["validation"].get("embargo_periods" if v2 else "embargo_days", 0)
    horizon = spec["validation"].get("target_horizon_periods" if v2 else "target_horizon_days", 0)
    minimum_train = spec["sample"]["min_train_rows"]
    minimum_test = spec["sample"]["min_test_rows"]
    folds = []
    for fraction in (0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
        start = int(len(dates) * fraction)
        if start >= len(dates) - 1:
            continue
        test_start = date.fromisoformat(dates[start])
        if v2:
            # A V002 embargo and horizon are counted in periods. The fold's
            # training end is a trading date, not a calendar-day subtraction.
            train_end = dates[max(0, start - (embargo + horizon + 1))]
        else:
            train_end = (test_start - timedelta(days=embargo + horizon + 1)).isoformat()
        if train_end < dates[0]:
            continue
        # A V002 confirmation needs at least 36 IC periods at the calibrated
        # floor. Six four-date test windows gave only 24. Eight-date windows
        # give 48 or more disjoint periods without touching the selection range.
        width = 8 if v2 else 4
        # Keep the final V002 window live through the end of the panel.
        # Otherwise the confirmation book expires before the freeze.
        test_end = dates[-1] if v2 and fraction == 0.85 else dates[min(start + width - 1, len(dates) - 1)]
        if test_start.isoformat() >= test_end:
            continue
        if folds and test_start.isoformat() <= folds[-1]["test_end"]:
            continue
        train_rows = sum(counts[value] for value in dates if value <= train_end)
        test_rows = sum(counts[value] for value in dates[start:start + width])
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
# S09-F06: a recorded sensitivity is a gate. The primary test stays at 0.95;
# the wider count conventions must not fall below this robustness floor.
SENSITIVITY_GATE = 0.90


def _sensitivity_pass(sensitivity, *, programme=False):
    """The conservative DSR under both wider trial conventions.

    A missing or partial sensitivity record is not evidence. The gate fails
    closed: both the tuning-candidate count and the declared-experiment count
    must produce a finite DSR, and the lower of the two must clear the floor.
    """
    sensitivity = sensitivity or {}
    keys = ("dsr_with_tuning_candidates", "dsr_at_declared_experiments")
    if programme:
        keys += ("dsr_programme_bound",)
    values = [sensitivity.get(key) for key in keys]
    complete = all(type(value) in (int, float) and 0 <= value <= 1
                   for value in values)
    conservative = min(values) if complete else None
    return {"pass": bool(complete and conservative >= SENSITIVITY_GATE),
            "status": "COMPUTED" if complete else "NOT_COMPUTED",
            "threshold": SENSITIVITY_GATE, "conservative_dsr": conservative,
            "missing": [key for key, value in zip(keys, values)
                        if type(value) not in (int, float) or not 0 <= value <= 1]}


def _requires_full_pbo_family(manifest):
    """The 5+5 preflight applies to a fresh full plan, not to recovery slices.

    A verified resume manifest lists only the remaining experiments, and an
    adaptive child declares one changed dimension. Applying the fresh-plan
    family floor to either would make legitimate recovery and adaptation
    impossible. Both paths are re-derived by their own validators before they
    reach this point.
    """
    return (manifest.get("fixture") != "SYNTHETIC"
            and manifest.get("resume") is None
            and manifest.get("adaptive") is None)


def _pbo_key(item):
    """A declared comparison family, with the risk and cost policy it fixed."""
    need(item.get("comparison_family"), "PBO_COMPARISON_FAMILY")
    return digest({"comparison_family": item["comparison_family"],
                   "portfolio": item["portfolio"], "costs": item["costs"]})


def _build_pbo(base_variants, out, maximum, candidates, *, minimum_group=2,
               claim_grade="EXPLORATORY"):
    groups = {}
    for item in base_variants:
        groups.setdefault(_pbo_key(item), []).append(item)
    gate = min(float(maximum), 0.2 if claim_grade == "CONFIRMATORY" else 0.5)
    computed, results = [], []
    for key, items in sorted(groups.items()):
        group = {"group": key, "family_basis": "DECLARED",
                 "comparison_family": items[0]["comparison_family"],
                 "group_size": len(items), "gate": gate,
                 "experiments": [item["id"] for item in items]}
        if len(items) < 2:
            results.append({**group, "status": "NOT_COMPUTED", "reason": "NEEDS_TWO_STRATEGIES",
                            "screen": "NOT_COMPUTED"})
            continue
        if len(items) < minimum_group:
            results.append({**group, "status": "NOT_COMPUTED", "reason": "PBO_GROUP_SMALL",
                            "minimum_group_size": minimum_group, "screen": "NOT_COMPUTED"})
            continue
        series = {item["id"]: {row["date"]: row["return"] for row in item["daily_returns"]}
                  for item in items}
        names = [name for name in series if series[name]]
        if len(names) < minimum_group:
            results.append({**group, "status": "NOT_COMPUTED", "reason": "EMPTY_SERIES",
                            "experiments": names, "screen": "NOT_COMPUTED"})
            continue
        dates = sorted(set.intersection(*(set(series[name]) for name in names)))
        selection = P.select_blocks(len(dates), allow_truncate=True)
        if selection["status"] != "OK":
            results.append({**group, "status": "NOT_COMPUTED",
                            "reason": selection.get("reason", "TOO_FEW_SPLITS"),
                            "experiments": names, "common_dates": len(dates),
                            "minimum_splits": selection.get("minimum_splits", 200),
                            "screen": "NOT_COMPUTED"})
            continue
        blocks = selection["blocks"]
        keep = selection["usable_periods"]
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
            result = P.compute(matrix, blocks)
            result["matrix_sha256"] = hashlib.sha256(raw).hexdigest()
            result["strategy_names"] = matrix_names
            result["group"] = key
            result["family_basis"] = group["family_basis"]
            result["comparison_family"] = group["comparison_family"]
            result["common_dates"] = len(dates)
            result["group_size"] = len(items)
            result["gate"] = gate
            result["experiments"] = names
            result["screen"] = "PASS" if result["pbo"] <= gate else "FAIL"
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
    return {"schema": "LAB_PBO_V004", "status": "COMPUTED" if computed else "NOT_COMPUTED",
            "screen": screen, "maximum": maximum, "gate": gate,
            "minimum_group_size": minimum_group, "claim_grade": claim_grade,
            "blocks": "DYNAMIC", "minimum_splits": 200,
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
    # A forward paper test may start from an exploratory confirmation. It is
    # not a confirmatory claim, and the Battle record keeps the campaign and the
    # claim grade in its source binding.
    need(confirmation["status"] in CL.SUCCESS_STATUSES, "BATTLE_NEEDS_CONFIRMED_CANDIDATE")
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
            detail = variant.get("classification") or variant.get("reason") or variant.get("status")
            lines.append(f"- temper x{variant['multiplier']}: {detail}")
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
    rows = summary["experiments"]
    candidates = summary.get("candidates", [])
    passed = {stage: sum(r["stages"].get(stage, {}).get("classification") == STAGE_SUCCESS[stage]
                         for r in rows) for stage in ("crucible", "whetstone")}
    stops = [r for r in rows if r.get("stop_reason")]
    first = next((r for r in rows if r.get("status") != "COMPLETE"), None)
    focus = first or next(iter(stops), None)
    next_check = (f"Trace {focus['id']} from the native result through the recorded stop "
                  "and Armoury lesson." if focus else
                  "Compare candidate eligibility with the cost, trial and confirmation records.")
    lines += ["", "## Research questions", "",
              f"- Where did the pipeline lose evidence? {len(rows)} experiment records, "
              f"{passed['crucible']} association passes, {passed['whetstone']} skill passes, "
              f"{len(candidates)} candidates and {sum(bool(c.get('eligible')) for c in candidates)} eligible.",
              f"- Was the decision justified? {next_check} Independent review remains unmeasured.",
              "- Would a simpler route or hidden commentary change the decision? "
              "Record the unaided action before reviewing advice. This run alone cannot estimate the difference.",
              "- Did value survive after freeze? Forward benchmark and implementation evidence remain separate.",
              "", "Use docs/empirical/first_run.md for assigned objectives, missed attempts, "
              "time and costs. See docs/empirical/architecture.md for paired comparisons."]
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


def _base_from_run(out, summary, plan):
    """The recorded base Temper configurations, in experiment-id order."""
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
    return base


def _accounting_from_run(out, summary, plan):
    """Re-derive the selection family from the recorded base Temper results."""
    return ACC.selection_family(_base_from_run(out, summary, plan), len(plan["experiments"]))


def _selection_from_run(out, summary, plan):
    """Re-derive the record both the candidate and the confirmation must read."""
    base = _base_from_run(out, summary, plan)
    cost_stress = sum(max(0, len(record.get("temper_variants") or []) - 1)
                      for record in summary["experiments"])
    tuning = sum(int((record.get("tuning") or {}).get("candidates", 0))
                 for record in summary["experiments"] if record.get("tuning"))
    return ACC.selection_accounting(base, len(plan["experiments"]),
                                    cost_stress_count=cost_stress, tuning_count=tuning)


def _match_ledger(ledger, key, stage, family, classification):
    """One recorded stage result has one ledger row with the derived outcome."""
    row = ledger.get(key)
    need(row is not None, "LEDGER_CONTENT_CHANGED")
    need(row.get("family") == family, "LEDGER_CONTENT_CHANGED")
    need(row.get("status") == "PASS", "LEDGER_CONTENT_CHANGED")
    need(row.get("outcome") == _outcome(stage, classification), "LEDGER_CONTENT_CHANGED")


def _rederive_stage(out, identifier, stage, entry, family, ledger, claimed):
    """Re-read one recorded stage result and match the summary's claim."""
    need(entry.get("status") == "COMPLETE", "SUMMARY_OUTCOME_CHANGED")
    expected_path = f"work/{identifier}/{stage}/result.json"
    need(Path(entry.get("result_path", "")).as_posix() == expected_path,
         "SUMMARY_OUTCOME_CHANGED")
    value = _verify_result(out / entry["result_path"], entry["result_sha256"])
    need(value.get("classification") == entry.get("classification"),
         "SUMMARY_OUTCOME_CHANGED")
    need(value.get("spec_sha256") == entry.get("spec_sha256"),
         "SUMMARY_OUTCOME_CHANGED")
    key = (identifier, stage.upper(), entry["result_sha256"])
    _match_ledger(ledger, key, stage, family, value.get("classification"))
    claimed.add(key)
    return value


def _rederive_variant(out, identifier, index, variant, family, ledger, claimed):
    """Re-read one recorded cost-stress result and match its ledger row."""
    expected_path = f"work/{identifier}/temper/cost-{index}/result.json"
    need(Path(variant.get("result_path", "")).as_posix() == expected_path,
         "SUMMARY_OUTCOME_CHANGED")
    value = _verify_result(out / variant["result_path"], variant["result_sha256"])
    need(value.get("classification") == variant.get("classification"),
         "SUMMARY_OUTCOME_CHANGED")
    need(value.get("spec_sha256") == variant.get("spec_sha256"),
         "SUMMARY_OUTCOME_CHANGED")
    analysis = value.get("analysis") or {}
    if analysis.get("costs") is not None:
        need(variant.get("costs") == analysis.get("costs"), "SUMMARY_OUTCOME_CHANGED")
    key = (identifier, "TEMPER", variant["result_sha256"])
    _match_ledger(ledger, key, "temper", family, value.get("classification"))
    claimed.add(key)
    return value


def _summary_tiers(summary):
    """The review-tier vocabulary of one summary schema."""
    return TIERS_V3 if summary.get("schema") == "LAB_CAMPAIGN_SUMMARY_V003" else TIERS


def _rederive_status(out, summary, plan, counted):
    """Recompute the summary's scientific content from the recorded artifacts.

    C3-F01: a summary is a derived record. A status check that compares only
    counts accepts an edited classification, candidate flag or PBO membership.
    Every value below is re-derived from a hashed result, the plan, the ledger
    or the confirmation record. The summary is never edited.
    """
    need(summary.get("dataset", {}).get("sha256") == plan["dataset"]["sha256"],
         "SUMMARY_DATASET_CHANGED")
    need(summary["dataset"].get("fixture") == plan["fixture"], "SUMMARY_DATASET_CHANGED")
    need(summary.get("policy") == plan.get("selection", {"policy": "FIXED"})["policy"],
         "SUMMARY_POLICY_CHANGED")
    range_start = summary["dataset"].get("range", {}).get("start")
    range_end = summary["dataset"].get("range", {}).get("end")
    need(isinstance(range_start, str) and isinstance(range_end, str)
         and range_start <= range_end, "SUMMARY_DATASET_CHANGED")
    need(summary.get("ledger", {}).get("records") == counted["records"],
         "LEDGER_CONTENT_CHANGED")
    need(summary["ledger"].get("stages") == counted["stages"], "LEDGER_CONTENT_CHANGED")

    declared = {item["id"]: item for item in plan["experiments"]}
    records = summary.get("experiments")
    need(isinstance(records, list), "SUMMARY_EXPERIMENT_SET_CHANGED")
    identifiers = [record.get("id") for record in records]
    need(len(identifiers) == len(set(identifiers)), "SUMMARY_EXPERIMENT_SET_CHANGED")
    need(set(identifiers) <= set(declared), "SUMMARY_EXPERIMENT_SET_CHANGED")
    need(len(records) <= plan["rules"]["max_experiments"], "SUMMARY_EXPERIMENT_SET_CHANGED")

    ledger_rows = L.Ledger(out / "trials.jsonl").load()
    ledger = {(row["record"]["experiment_id"], row["record"]["stage"],
               row["record"]["result_sha256"]): row["record"]
              for row in ledger_rows
              if row["record"]["campaign_id"] == summary["campaign_id"]
              and row["record"]["stage"] != "CONFIRMATION"
              and "/confirmation-" not in row["record"]["configuration_id"]
              and row["record"]["result_sha256"]}
    for row in ledger_rows:
        record = row["record"]
        if record["campaign_id"] != summary["campaign_id"]:
            continue
        if record["stage"] == "WHETSTONE_TUNE":
            need(record["status"] == "PASS" and record["outcome"] == "PASS",
                 "LEDGER_CONTENT_CHANGED")
        if record["status"] == "ERROR":
            need(record["experiment_id"] in declared, "LEDGER_CONTENT_CHANGED")
    tuning_configurations = sum(
        row["record"]["trials"] for row in ledger_rows
        if row["record"]["campaign_id"] == summary["campaign_id"]
        and row["record"]["stage"] == "WHETSTONE_TUNE"
        and row["record"]["configuration_id"].endswith("/tuning"))
    need(summary["budget"]["used"].get("tuning_configurations") == tuning_configurations,
         "BUDGET_ACCOUNTING_CHANGED")
    # Four more counters were previously trusted. Re-derive each from a source
    # the summary cannot edit: the ledger, the candidate artifact or the plan
    # reservation. A coordinated edit of the whole budget block is still
    # possible in principle; the counter-by-counter checks make an isolated
    # edit detectable, which is the C3-F01 failure mode.
    used = summary["budget"]["used"]
    final_evaluations = 0
    for candidate in summary.get("candidates") or []:
        final = candidate.get("final_evaluation") or {}
        if final.get("status") == "COMPLETE" and final.get("result_path"):
            final_evaluations += 1
    need(used.get("final_evaluations") == final_evaluations,
         "BUDGET_ACCOUNTING_CHANGED")
    stress = sum(max(0, len(record.get("temper_variants") or []) - 1)
                 for record in records)
    need(used.get("cost_stress_runs") == stress, "BUDGET_ACCOUNTING_CHANGED")
    campaign_rows = sum(1 for row in ledger_rows
                        if row["record"]["campaign_id"] == summary["campaign_id"])
    need(used.get("stage_runs") == campaign_rows + final_evaluations,
         "BUDGET_ACCOUNTING_CHANGED")
    need(used.get("model_fits") == summary["budget"]["reserved"].get("model_fits")
         and used.get("model_fits_basis") == "RESERVED_UPPER_BOUND",
         "BUDGET_ACCOUNTING_CHANGED")

    claimed = set()
    # A V003 plan may declare the review tiers from the handoff; a V002 plan
    # keeps the historical HIGH/STANDARD vocabulary.
    tier_names = _summary_tiers(summary)
    tiers = {tier: 0 for tier in tier_names}
    for record in records:
        identifier = record["id"]
        experiment = declared[identifier]
        need(record.get("family") == experiment["family"], "SUMMARY_EXPERIMENT_SET_CHANGED")
        need(record.get("review_tier") in tiers, "SUMMARY_EXPERIMENT_SET_CHANGED")
        tiers[record["review_tier"]] += 1
        stages = record.get("stages") or {}
        need(record.get("status") == ("COMPLETE" if stages else "STOPPED"),
             "SUMMARY_OUTCOME_CHANGED")
        base = record.get("temper") or {}
        need(record.get("candidate") is (base.get("classification")
                                         == STAGE_SUCCESS["temper"]),
             "SUMMARY_OUTCOME_CHANGED")
        stop = record.get("stop_reason")

        crucible = None
        if "crucible" in stages:
            entry = stages["crucible"]
            if entry.get("status") == "ERROR":
                need(stop == "STAGE_ERROR", "SUMMARY_OUTCOME_CHANGED")
            else:
                crucible = _rederive_stage(out, identifier, "crucible", entry,
                                           record["family"], ledger, claimed)
                if crucible.get("classification") != STAGE_SUCCESS["crucible"]:
                    need(stop == "ASSOCIATION_NOT_SUPPORTED", "SUMMARY_OUTCOME_CHANGED")
        if "whetstone" in stages:
            need(crucible is not None
                 and crucible.get("classification") == STAGE_SUCCESS["crucible"],
                 "SUMMARY_OUTCOME_CHANGED")
            entry = stages["whetstone"]
            if entry.get("status") == "ERROR":
                need(stop == "STAGE_ERROR", "SUMMARY_OUTCOME_CHANGED")
            else:
                whetstone = _rederive_stage(out, identifier, "whetstone", entry,
                                            record["family"], ledger, claimed)
                need(record.get("whetstone", {}).get("result_sha256")
                     == entry["result_sha256"], "SUMMARY_OUTCOME_CHANGED")
                need(record["whetstone"].get("classification")
                     == whetstone.get("classification"), "SUMMARY_OUTCOME_CHANGED")
                need(record["whetstone"].get("model")
                     == (whetstone.get("analysis") or {}).get("model"),
                     "SUMMARY_OUTCOME_CHANGED")
                need(record["whetstone"].get("metrics")
                     == (whetstone.get("analysis") or {}).get("metrics"),
                     "SUMMARY_OUTCOME_CHANGED")
                need(record["whetstone"].get("folds")
                     == (whetstone.get("analysis") or {}).get("folds", []),
                     "SUMMARY_OUTCOME_CHANGED")
                expected_stop = stage_stop("whetstone", whetstone.get("classification"))
                if expected_stop is not None:
                    # Preserve the classifier's own label. Collapsing an
                    # unresolved period or persistence result into a skill
                    # failure would change the scientific diagnosis.
                    need(stop == expected_stop, "SUMMARY_OUTCOME_CHANGED")
        if "tuning" in stages:
            need(stages["tuning"].get("status") == "ERROR", "SUMMARY_OUTCOME_CHANGED")
            need(stop == "TUNING_ERROR", "SUMMARY_OUTCOME_CHANGED")
        if record.get("tuning"):
            path = out / "work" / identifier / "whetstone" / "tuning.json"
            need(path.is_file(), "TUNING_MISSING")
            need(hashlib.sha256(path.read_bytes()).hexdigest() == record["tuning"].get("sha256"),
                 "TUNING_CHANGED")
            tuning = read_json(path)
            need(record["tuning"].get("candidates") == len(tuning.get("candidates", [])),
                 "TUNING_CHANGED")
            need(record["tuning"].get("chosen") == tuning.get("chosen"), "TUNING_CHANGED")

        variants = record.get("temper_variants") or []
        need(isinstance(variants, list), "SUMMARY_OUTCOME_CHANGED")
        for index, variant in enumerate(variants):
            _rederive_variant(out, identifier, index, variant, record["family"], ledger,
                              claimed)
        if variants:
            need(base == variants[0], "SUMMARY_OUTCOME_CHANGED")
            classification = variants[0].get("classification")
            if classification == STAGE_SUCCESS["temper"]:
                need(not stop, "SUMMARY_OUTCOME_CHANGED")
            else:
                need(stop == classification, "SUMMARY_OUTCOME_CHANGED")
        elif "whetstone" in stages and stages["whetstone"].get("status") != "ERROR" \
                and record.get("whetstone", {}).get("classification") == STAGE_SUCCESS["whetstone"]:
            need(stop in {"STAGE_BUDGET", "STAGE_ERROR"}, "SUMMARY_OUTCOME_CHANGED")
        if record.get("handoff_path"):
            path = out / record["handoff_path"]
            need(path.is_file(), "HANDOFF_MISSING")
            need(hashlib.sha256(path.read_bytes()).hexdigest() == record.get("handoff_sha256"),
                 "HANDOFF_CHANGED")
            need(len(path.read_text(encoding="utf-8").splitlines()) - 1
                 == record.get("handoff_rows"), "HANDOFF_CHANGED")

    need(set(ledger) <= claimed, "LEDGER_CONTENT_CHANGED")
    need(summary.get("review_tiers") == tiers, "SUMMARY_REVIEW_TIERS_CHANGED")

    # The candidate set is derived, not declared: one base Temper success is one
    # candidate, and the candidate fields must name that exact configuration.
    expected = [record for record in records
                if (record.get("temper") or {}).get("classification")
                == STAGE_SUCCESS["temper"]]
    candidates = summary.get("candidates")
    need(isinstance(candidates, list), "CANDIDATE_SET_CHANGED")
    need([candidate.get("experiment_id") for candidate in candidates]
         == [record["id"] for record in expected], "CANDIDATE_SET_CHANGED")
    families = {item["id"]: item.get("comparison_family") for item in plan["experiments"]}
    for candidate in candidates:
        record = next(item for item in records
                      if item["id"] == candidate["experiment_id"])
        variant = record["temper"]
        need(candidate.get("family") == record.get("family"), "CANDIDATE_SET_CHANGED")
        need(candidate.get("comparison_family") == families[record["id"]],
             "CANDIDATE_SET_CHANGED")
        need(candidate.get("configuration_id") == f"{record['id']}/temper@1.0",
             "CANDIDATE_SET_CHANGED")
        need(candidate.get("result_sha256") == variant.get("result_sha256"),
             "CANDIDATE_SET_CHANGED")
        need(candidate.get("temper_spec") == variant.get("spec_path"),
             "CANDIDATE_SET_CHANGED")
        whetstone = record.get("whetstone") or {}
        need(candidate.get("whetstone_result") == whetstone.get("result_sha256"),
             "CANDIDATE_SET_CHANGED")
        need(candidate.get("tuning") == record.get("tuning"), "CANDIDATE_SET_CHANGED")

    # PBO membership is derived from the same declared family and policy the
    # matrix builder used. A hand-edited group cannot add or remove a strategy.
    expected_groups = {}
    for record in records:
        variant = record.get("temper")
        if not variant:
            continue
        value = read_json(out / variant["result_path"])
        analysis = value.get("analysis") or {}
        key = _pbo_key({"comparison_family": families[record["id"]],
                        "portfolio": analysis.get("portfolio"),
                        "costs": analysis.get("costs")})
        expected_groups.setdefault(key, []).append(record["id"])
    groups = {group.get("group"): group for group in summary["pbo"].get("groups", [])}
    need(set(groups) == set(expected_groups), "PBO_MEMBERSHIP_CHANGED")
    for key, names in expected_groups.items():
        group = groups[key]
        if group.get("status") == "COMPUTED" or group.get("reason") == "NEEDS_TWO_STRATEGIES":
            need(group.get("experiments") == names, "PBO_MEMBERSHIP_CHANGED")
        else:
            need(set(group.get("experiments", [])) <= set(names), "PBO_MEMBERSHIP_CHANGED")


def status(out):
    out = Path(out)
    try:
        summary = read_json(out / "summary.json")
        need(summary.get("schema") in {"LAB_CAMPAIGN_SUMMARY_V002",
                                        "LAB_CAMPAIGN_SUMMARY_V003"}, "SUMMARY_SCHEMA")
        legacy = summary.get("schema") == "LAB_CAMPAIGN_SUMMARY_V002"
        need(summary.get("status") == "COMPLETE", "SUMMARY_STATUS_CHANGED")
        if not legacy:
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
        # One record is read by the candidate and the confirmation. It is
        # re-derived from the same base results, not trusted from the summary.
        # A V002 summary predates that record; it keeps its historical checks.
        selection = None
        if not legacy:
            selection = _selection_from_run(out, summary, plan)
            recorded_selection = summary.get("selection_accounting")
            need(isinstance(recorded_selection, dict), "SELECTION_ACCOUNTING_MISSING")
            expected_selection = {key: value for key, value in selection.items()
                                  if key != "created_at_utc"}
            actual_selection = {key: value for key, value in recorded_selection.items()
                                if key != "created_at_utc"}
            need(actual_selection == expected_selection, "SELECTION_ACCOUNTING_CHANGED")
        _rederive_status(out, summary, plan, counted)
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
                gate = float(group.get("gate", pbo["maximum"]))
                expected = "PASS" if float(group["pbo"]) <= gate else "FAIL"
                need(group.get("screen") == expected, "PBO_SCREEN_CHANGED")
                if not legacy:
                    need(group.get("split_se") is not None, "PBO_SPLIT_SE_MISSING")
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
                gate = _sensitivity_pass(
                    final.get("sensitivity"),
                    programme=plan["rules"].get("gate_version") in
                    {"LAB_GATES_V004", "LAB_GATES_V005"})
                need(candidate.get("sensitivity_gate") is gate["pass"],
                     "CANDIDATE_ELIGIBLE_CHANGED")
                sensitivity_pass = gate["pass"]
                eligible = (value.get("classification") == STAGE_SUCCESS["temper"] and pbo_pass
                            and sensitivity_pass
                            and basis in {"DECLARED_TRIAL_DISPERSION", "SINGLE_TRIAL_NO_DEFLATION"})
                need(candidate.get("eligible") is eligible, "CANDIDATE_ELIGIBLE_CHANGED")
            else:
                need(candidate.get("eligible") is False, "CANDIDATE_ELIGIBLE_CHANGED")
        confirmation = None
        if (out / "confirmation.json").exists():
            confirmation = read_json(out / "confirmation.json")
            need(confirmation.get("schema") in {"LAB_CONFIRMATION_V001", "LAB_CONFIRMATION_V003"},
                 "CONFIRMATION_SCHEMA_CHANGED")
            need(confirmation.get("status") in set(CL.STATUSES),
                 "CONFIRMATION_STATUS_CHANGED")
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
            need(confirmation.get("campaign_id") == summary["campaign_id"],
                 "CONFIRMATION_BASIS_CHANGED")
            need(confirmation.get("result_sha256") == temper.get("result_sha256"),
                 "CONFIRMATION_BASIS_CHANGED")
            need(confirmation.get("model") == (whetstone.get("analysis") or {}).get("model"),
                 "CONFIRMATION_BASIS_CHANGED")
            need(confirmation.get("candidate_configuration_id")
                 == f"{confirmation.get('experiment_id')}/temper@1.0",
                 "CONFIRMATION_BASIS_CHANGED")
            grade = plan["rules"].get("claim_grade", "EXPLORATORY")
            declared_mde = (plan["rules"].get("mde") or {}).get("value")
            metrics = (whetstone.get("analysis") or {}).get("metrics") or {}
            passed = (whetstone.get("classification") == STAGE_SUCCESS["whetstone"]
                      and temper.get("classification") == STAGE_SUCCESS["temper"])
            if confirmation.get("schema") == "LAB_CONFIRMATION_V001":
                # A V001 confirmation predates claim grades. Its frozen label is
                # re-derived under its own rule, never relabelled.
                expected = "CONFIRMED" if passed else "REJECTED"
            elif plan["rules"].get("gate_version") == "LAB_GATES_V004":
                # A frozen V004 confirmation re-derives under the rule that
                # produced it, including the MDE mislabel it contains.
                expected = CL.confirmation_status_v004(
                    grade, passed, metrics.get("mean_rank_ic"), declared_mde,
                    metrics.get("ic_periods"))
            else:
                effect_ci, _ = CL.effect_ci(whetstone)
                expected = CL.confirmation_status(
                    grade, passed, metrics.get("mean_rank_ic"), declared_mde,
                    metrics.get("ic_periods"), effect_ci)
            if plan["rules"].get("gate_version") in {"LAB_GATES_V004", "LAB_GATES_V005"}:
                control = confirmation["error_control"]
                q = ((plan["rules"].get("claim") or {}).get("error_control") or {}).get("q", CL.DEFAULT_Q)
                # V004 was recorded with the primary p-value. V005 consumes the
                # joint predictive-plus-incremental p-value; a missing paired
                # component fails closed exactly as it did at recording time.
                p_value = (CL.p_value(whetstone)
                           if plan["rules"].get("gate_version") == "LAB_GATES_V004"
                           else CL.joint_p_value(whetstone))
                need(control == CL.sequential_control(p_value, plan["rules"]["attempt_index"], q),
                     "CONFIRMATION_CONTROL_CHANGED")
                if expected in CL.SUCCESS_STATUSES and control["programme_gate"] != "PASS":
                    expected = "REJECTED"
            need(confirmation.get("status") == expected, "CONFIRMATION_STATUS_CHANGED")
            path = out / "confirmation" / confirmation["experiment_id"] / "temper" / "handoff.csv"
            need(hashlib.sha256(path.read_bytes()).hexdigest() == confirmation["handoff_sha256"],
                 "CONFIRMATION_HANDOFF_CHANGED")
            need(len(path.read_text(encoding="utf-8").splitlines()) - 1
                 == confirmation.get("handoff_rows"), "CONFIRMATION_BASIS_CHANGED")
            need((summary.get("confirmation") or {}).get("status") == confirmation["status"],
                 "CONFIRMATION_BASIS_CHANGED")
            if confirmation.get("schema") == "LAB_CONFIRMATION_V003":
                # S09-F01: the basis must be the selection record, not the ledger
                # count and not the null-estimator approximation.
                need(confirmation.get("one_use") is True, "CONFIRMATION_ONE_USE")
                basis = confirmation.get("deflation_basis")
                need(isinstance(basis, dict), "CONFIRMATION_BASIS_CHANGED")
                need(basis.get("n") == selection["trial_count"],
                     "CONFIRMATION_BASIS_CHANGED")
                need(basis.get("sigma") == selection["dispersion"],
                     "CONFIRMATION_BASIS_CHANGED")
                need(basis.get("unit") == selection["dispersion_unit"]
                     and basis.get("method") == selection["dispersion_method"]
                     and basis.get("source") == "SELECTION_ACCOUNTING_V002",
                     "CONFIRMATION_BASIS_CHANGED")
                need(confirmation.get("selection_accounting_sha256")
                     == selection["record_sha256"], "CONFIRMATION_BASIS_CHANGED")
                need(confirmation.get("confirmation_dataset_sha256") == rule.get("sha256"),
                     "CONFIRMATION_BASIS_CHANGED")
                need(confirmation.get("claim_grade") == plan["rules"].get("claim_grade", "EXPLORATORY"),
                     "CONFIRMATION_BASIS_CHANGED")
                deflation = (temper.get("analysis", {}).get("metrics", {})
                             .get("deflated_sharpe", {}))
                need(confirmation.get("dsr") == deflation.get("dsr"),
                     "CONFIRMATION_BASIS_CHANGED")
                need(confirmation.get("temper_deflation_basis")
                     == deflation.get("deflation_basis"), "CONFIRMATION_BASIS_CHANGED")
                if confirmation["status"] == "CONFIRMED":
                    need(grade == "CONFIRMATORY", "CONFIRMATION_BASIS_CHANGED")
                    need(deflation.get("deflation_basis")
                         in {"DECLARED_TRIAL_DISPERSION", "SINGLE_TRIAL_NO_DEFLATION"},
                         "CONFIRMATION_BASIS_CHANGED")
                if grade == "CONFIRMATORY":
                    need(declared_mde is not None, "CONFIRMATION_BASIS_CHANGED")
                    need(confirmation.get("mde") == declared_mde,
                         "CONFIRMATION_BASIS_CHANGED")
            rows = L.Ledger(out / "trials.jsonl").load()
            row = next((item["record"] for item in rows
                        if item["record"]["campaign_id"] == summary["campaign_id"]
                        and item["record"]["stage"] == "CONFIRMATION"), None)
            need(row is not None, "LEDGER_CONTENT_CHANGED")
            need(row.get("status") == "PASS", "LEDGER_CONTENT_CHANGED")
            need(row.get("outcome") == ("PASS" if confirmation["status"] in CL.SUCCESS_STATUSES
                                        else "FAIL"), "LEDGER_CONTENT_CHANGED")
            need(row.get("result_sha256") == temper.get("result_sha256"),
                 "LEDGER_CONTENT_CHANGED")
            for stage, expected_hash, classification in (
                    ("WHETSTONE", confirmation["whetstone_result_sha256"],
                     whetstone.get("classification")),
                    ("TEMPER", confirmation["temper_result_sha256"],
                     temper.get("classification"))):
                key = f"{confirmation['experiment_id']}/confirmation-{stage.lower()}"
                confirm_row = next((item["record"] for item in rows
                                    if item["record"]["campaign_id"] == summary["campaign_id"]
                                    and item["record"]["configuration_id"] == key), None)
                need(confirm_row is not None, "LEDGER_CONTENT_CHANGED")
                need(confirm_row.get("result_sha256") == expected_hash,
                     "LEDGER_CONTENT_CHANGED")
                need(confirm_row.get("outcome") == _outcome(stage.lower(), classification),
                     "LEDGER_CONTENT_CHANGED")
        anchor_status = "MISSING"
        anchor_dir = out.parent / f"{out.name}-anchor"
        anchor_rule = (plan.get("rules") or {}).get("anchor") or {}
        # A declared anchor key makes the anchor mandatory. Without this, a
        # deleted signed anchor would pass as a legacy UNANCHORED run.
        if not anchor_dir.is_dir() and anchor_rule.get("key_path"):
            need(False, "ANCHOR_MISSING")
        if anchor_dir.is_dir():
            from . import anchor as A
            seal_args = {key: anchor_rule[key] for key in
                         ("key_path", "trust_path", "checkout_root", "trust_owner")
                         if anchor_rule.get(key) is not None}
            verdict = A.verify_anchor(anchor_dir / "root_manifest.json",
                                      anchor_dir / "anchor.json", run_root=out,
                                      expected_plan_sha256=summary["plan_sha256"],
                                      expected_run_id=f"{summary['campaign_id']}-A1",
                                      **seal_args)
            need(verdict["content_matches"], "ANCHOR_CONTENT_CHANGED")
            need(verdict["chain_consistent"], "ANCHOR_ROOT_CHANGED")
            need(verdict["status"] in {"ANCHORED", "UNANCHORED"},
                 f"ANCHOR_BLOCKED:{verdict['status']}")
            anchor_status = verdict["status"]
        return {"status": "VERIFIED", "campaign_id": summary["campaign_id"],
                "plan_sha256": summary["plan_sha256"],
                "configurations": counted["configurations"],
                "records": counted["records"],
                "pbo": summary["pbo"]["screen"],
                "confirmation": confirmation["status"] if confirmation else "NOT_RUN",
                "anchor": anchor_status, "authorises": []}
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

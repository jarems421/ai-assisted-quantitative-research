"""Campaign execution: the causal chain, tuning, cost stress, PBO and confirmation.

This module is called by campaign.run. It is not a second conductor; campaign.py
owns validation, the plan hash, the ledger and status. The split keeps the long
execution path readable without duplicating the campaign contract.

The final candidate evaluation is rerun with the complete selection-family trial
count. The count is therefore independent of the order in which candidates ran.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

from src.research.armoury_v1 import memory as A
from src.research.artifact_v1 import read_json, write_once
from src.research.spec import digest
from src.research.whetstone_v1 import contract as WHC
from src.research.whetstone_v1 import tuning as TUNE

from . import LabError, need
from . import accounting as ACC
from . import campaign as C
from . import claims as CL
from . import handoff as H
from . import ledger as L
from . import policy as POL


def _temper_block(manifest, ledger, memory, experiment, record, panel, whetstone_result,
                  manifest_path, out, owner, runs, max_runs):
    work = out / "work" / experiment["id"] / "temper"
    work.mkdir(parents=True, exist_ok=True)
    template = C._resolved_spec((manifest_path.parent / experiment["specs"]["temper"]).resolve(),
                                panel, work)
    handoff_spec, handoff_path, handoff_rows = H.build(
        whetstone_result, panel, template, work,
        manifest["rules"].get("max_signal_age_days", 5))
    record["temper_variants"] = []
    record["handoff_rows"] = len(handoff_rows)
    record["handoff_sha256"] = hashlib.sha256(handoff_path.read_bytes()).hexdigest()
    record["handoff_path"] = os.path.relpath(handoff_path, out)
    base_pass = False
    for index, multiplier in enumerate(manifest["rules"].get("cost_multipliers", [1.0])):
        if runs >= max_runs:
            return base_pass, runs, "STAGE_BUDGET"
        variant_work = work / f"cost-{index}"
        variant_work.mkdir(parents=True, exist_ok=True)
        variant = copy.deepcopy(handoff_spec)
        for key in ("commission_bps", "slippage_bps", "short_borrow_bps_per_year"):
            variant["costs"][key] = float(variant["costs"][key]) * float(multiplier)
        variant["backtest_id"] = (
            handoff_spec["backtest_id"] + ("" if index == 0 else f"-C{index}"))[:80]
        total = ledger.count(manifest["campaign_id"])["configurations"]
        variant["evaluation"] = {**variant["evaluation"],
                                 "trials": max(int(variant["evaluation"]["trials"]), total + 1)}
        variant["dataset"] = {"path": str(handoff_path.resolve()), "format": "CSV",
                              "sha256": hashlib.sha256(handoff_path.read_bytes()).hexdigest()}
        C._write_spec(variant_work / "spec.json", variant)
        try:
            frozen_v, result_v = C._run_stage("temper", variant_work / "spec.json",
                                              variant_work, owner)
        except Exception as error:
            C._append(ledger, manifest["campaign_id"], experiment, "TEMPER",
                      f"{experiment['id']}/temper@{multiplier}",
                      {"multiplier": multiplier}, "ERROR", "ERROR",
                      failure_class=type(error).__name__)
            runs += 1
            record["temper_variants"].append({"multiplier": multiplier, "status": "ERROR",
                                              "reason": str(error)[:500]})
            return False, runs, "TEMPER_ERROR"
        classification = result_v.get("classification", "UNKNOWN")
        variant_record = {
            "multiplier": multiplier, "classification": classification,
            "result_sha256": result_v.get("result_sha256"),
            "spec_sha256": frozen_v.get("spec_sha256"),
            "spec_path": os.path.relpath(variant_work / "spec.json", out),
            "result_path": os.path.relpath(variant_work / "result.json", out),
            "costs": variant["costs"],
        }
        record["temper_variants"].append(variant_record)
        C._append(ledger, manifest["campaign_id"], experiment, "TEMPER",
                  f"{experiment['id']}/temper@{multiplier}",
                  {"multiplier": multiplier, "classification": classification},
                  "PASS", C._outcome("temper", classification), result_v.get("result_sha256"))
        runs += 1
        C._armoury(memory, experiment, "TEMPER", result_v)
        if index == 0:
            record["temper"] = variant_record
            record["_base_temper"] = {
                "id": experiment["id"], "portfolio": variant["portfolio"],
                "costs": variant["costs"],
                "comparison_family": experiment["comparison_family"],
                "pbo_group": C._pbo_key({"comparison_family": experiment["comparison_family"],
                                         "portfolio": variant["portfolio"],
                                         "costs": variant["costs"]}),
                "classification": classification,
                "daily_returns": result_v["analysis"]["daily_returns"],
            }
            base_pass = classification == C.STAGE_SUCCESS["temper"]
    return base_pass, runs, None


def _prior_attempts(manifest):
    root = C.programme_of(manifest)
    if root is None:
        return 1, 0
    from . import programme as PR
    state = PR.load(root)
    runs = state["runs"]
    current = runs[manifest["campaign_id"]]
    earlier = [run for run in runs.values() if run["seq"] < current["seq"]]
    for exposure in state["exposures"].values():
        run = runs[exposure["run_id"]]
        if run["seq"] >= current["seq"] or exposure["outcome"] in {
                "PENDING", "OPERATIONAL_FAILURE", "INTERRUPTED", "ABANDONED"}:
            continue
        try:
            receipt = read_json(Path(run["output_root"]) / "confirmation.json")
            need(receipt["campaign_id"] == run["campaign_id"]
                 and receipt["status"] == exposure["outcome"]
                 and receipt["confirmation_dataset_sha256"] == exposure["dataset_sha256"],
                 "PROGRAMME_CONFIRMATION_CHANGED")
        except (OSError, KeyError, TypeError, ValueError) as error:
            raise LabError("PROGRAMME_CONFIRMATION_UNREADABLE") from error
    # Include interrupted and operationally failed attempts. No p-value files
    # determine the index, and later registrations cannot change it.
    return len(earlier) + 1, sum(run["trials_reserved"] for run in earlier)


def _final_evaluate(candidate, out, owner, accounting, tuning_configurations=0, search_extra=0):
    """Rerun the selected base strategy with the complete selection-family count.

    This is a derived evaluation of an existing configuration, not a new trial.
    It is not added to the selection ledger, so every candidate sees the same
    final count and dispersion regardless of run order. The count covers declared hypotheses.
    Only strategies with observed returns contribute to dispersion. Without a measured dispersion the deflated Sharpe is
    only the null-estimator approximation and cannot qualify.
    """
    trials = int(accounting["trials"])
    sigma_sr = accounting["dispersion"].get("sigma_sr_per_period")
    source = out / candidate["temper_spec"]
    spec = read_json(source)
    spec["evaluation"] = {**spec["evaluation"], "trials": trials}
    if sigma_sr is not None:
        spec["evaluation"]["trial_sharpe_sd"] = float(sigma_sr)
    spec["backtest_id"] = (str(spec["backtest_id"]) + "-FINAL")[:80]
    work = out / "final" / candidate["experiment_id"] / "temper"
    work.mkdir(parents=True, exist_ok=True)
    C._write_spec(work / "spec.json", spec)
    _, result = C._run_stage("temper", work / "spec.json", work, owner)
    deflation = (result.get("analysis", {}).get("metrics", {})
                 .get("deflated_sharpe", {}))
    # Sensitivity: two other defensible conventions, recorded so a reader can see
    # the effect without the campaign switching convention silently.
    #   1. every tuning candidate of THIS experiment also counted as a trial;
    #   2. every DECLARED hypothesis counted, including the ones that stopped
    #      before Temper and produced no Sharpe ratio.
    daily = [row["return"] for row in result["analysis"]["daily_returns"]]
    sensitivity = None
    if sigma_sr is not None and len(daily) > 2:
        from scipy.stats import kurtosis, skew
        from src.research.temper_v1.engine import deflated_sharpe_from_moments
        sr = sum(daily) / len(daily)
        sd = (sum((value - sr) ** 2 for value in daily) / (len(daily) - 1)) ** 0.5
        if sd > 0:
            moments = (sr / sd, len(daily), float(skew(daily)),
                       float(kurtosis(daily, fisher=False)))
            own = max(int(tuning_configurations), 0)
            wider = deflated_sharpe_from_moments(*moments, trials + own, sigma_sr)
            declared = max(int(accounting.get("declared_experiments", trials)), trials)
            conservative = (deflated_sharpe_from_moments(*moments, declared, sigma_sr)
                            if declared != trials + own else wider)
            search_count = declared + search_extra
            # Per-period iid null scale is a sensitivity floor, not a measurement
            # of the missing Sharpe ratios or a serial-dependence correction.
            scale = max(sigma_sr, (len(daily) - 1) ** -0.5)
            search = deflated_sharpe_from_moments(*moments, search_count, scale)
            sensitivity = {
                "programme_trial_bound": search_count,
                "programme_sigma_floor_applied": scale,
                "dsr_programme_bound": search.get("dsr"),
                "trials_with_tuning_candidates": trials + own,
                "dsr_with_tuning_candidates": wider.get("dsr"),
                "trials_at_declared_experiments": max(declared, trials),
                "dsr_at_declared_experiments": conservative.get("dsr"),
                "deflation_basis": wider.get("deflation_basis"),
                "note": ("All declared hypotheses count. Dispersion is measured on survivors. "
                         "The programme sensitivity adds tuning and prior reservations."),
            }
    return {
        "status": "COMPLETE", "trials": trials,
        "classification": result.get("classification"),
        "result_sha256": result.get("result_sha256"),
        "spec_sha256": read_json(work / "plan.json").get("spec_sha256"),
        "spec_path": os.path.relpath(work / "spec.json", out),
        "result_path": os.path.relpath(work / "result.json", out),
        "metrics": result.get("analysis", {}).get("metrics"),
        "deflation_basis": deflation.get("deflation_basis"),
        "dsr": deflation.get("dsr"),
        "trials_family_sha256": accounting["sha256"],
        "dispersion_source": accounting["dispersion"]["source"],
        "dispersion_status": accounting["dispersion"]["status"],
        "trial_sharpe_sd": spec["evaluation"].get("trial_sharpe_sd"),
        "sensitivity": sensitivity,
    }


def _inference_mde(result):
    """The recorded MDE, when the inference block is a record rather than a label."""
    inference = ((result.get("analysis") or {}).get("metrics") or {}).get("ic_inference")
    return inference.get("mde") if isinstance(inference, dict) else None


def _confirmation(manifest, candidate, experiment, record, ledger, out, manifest_path,
                  dataset_manifest, owner, runs, max_runs, selection):
    rule = manifest["rules"]["confirmation"]
    needed = 4 if experiment.get("tuning") is not None else 3
    if runs + needed > max_runs:
        return {"status": "NOT_RUN", "reason": "STAGE_BUDGET", "authorises": []}, runs

    programme_root = C.programme_of(manifest)
    if programme_root is not None:
        from . import programme as PR
        bound = manifest.get("_confirmation_observation")
        C.need(bound is not None, "PROGRAMME_CONFIRMATION_UNBOUND")
        spec = read_json((manifest_path.parent / experiment["specs"]["whetstone"]).resolve())
        horizon = int((spec.get("validation") or {}).get(
            "target_horizon_periods", spec.get("validation", {}).get("target_horizon_days", 1)))
        # The panel is consumed here, before the first outcome is read, and the
        # consumption is permanent whatever this attempt returns.
        PR.access_confirmation(programme_root, manifest["campaign_id"], bound,
                               horizon_days=horizon)
    work = out / "confirmation" / experiment["id"]
    work.mkdir(parents=True, exist_ok=True)
    conf_manifest = read_json(rule["_path"])
    conf_panel = Path(rule["_path"]).parent / conf_manifest["panel"]
    spec = C._confirmation_spec(
        (manifest_path.parent / experiment["specs"]["whetstone"]).resolve(),
        conf_panel, record.get("whetstone", {}), conf_manifest["range"]["end"],
        retunes=experiment.get("tuning") is not None)
    whetstone_work = work / "whetstone"
    whetstone_work.mkdir(parents=True, exist_ok=True)
    runs_used = 0
    tuning_record = None

    if experiment.get("tuning") is not None:
        tuning = TUNE.tune(spec, conf_panel, experiment["tuning"]["grid"],
                           minimum_periods=experiment["tuning"].get("minimum_periods", 2))
        tuning_raw = (json.dumps(tuning, indent=2, sort_keys=True) + "\n").encode()
        write_once(whetstone_work / "tuning.json", tuning_raw)
        spec["model"] = {"primary": spec["model"]["primary"],
                         "params": dict(tuning["chosen"]),
                         "per_fold": [dict(x) for x in tuning["chosen_by_fold"]]}
        WHC.validate_spec(spec)
        C._append(ledger, manifest["campaign_id"], experiment, "WHETSTONE_TUNE",
                  f"{experiment['id']}/confirmation-tuning",
                  {"candidates": len(tuning["candidates"])}, "PASS", "PASS",
                  trials=len(tuning["candidates"]))
        tuning_record = {"chosen": tuning["chosen"],
                         "chosen_by_fold": tuning["chosen_by_fold"],
                         "candidates": len(tuning["candidates"]),
                         "sha256": hashlib.sha256(tuning_raw).hexdigest()}
        runs_used += 1

    C._write_spec(whetstone_work / "spec.json", spec)
    frozen_w, whetstone_result = C._run_stage("whetstone", whetstone_work / "spec.json",
                                              whetstone_work, owner)
    whetstone_ok = whetstone_result.get("classification") == C.STAGE_SUCCESS["whetstone"]
    C._append(ledger, manifest["campaign_id"], experiment, "WHETSTONE",
              f"{experiment['id']}/confirmation-whetstone",
              {"classification": whetstone_result.get("classification")},
              "PASS", C._outcome("whetstone", whetstone_result.get("classification")),
              whetstone_result.get("result_sha256"))
    runs_used += 1

    temper_work = work / "temper"
    temper_work.mkdir(parents=True, exist_ok=True)
    template = C._resolved_spec((manifest_path.parent / experiment["specs"]["temper"]).resolve(),
                                conf_panel, temper_work)
    handoff_spec, handoff_path, handoff_rows = H.build(
        whetstone_result, conf_panel, template, temper_work,
        manifest["rules"].get("max_signal_age_days", 5))
    temper_spec = copy.deepcopy(handoff_spec)
    temper_spec["dataset"] = {"path": str(handoff_path.resolve()), "format": "CSV",
                               "sha256": hashlib.sha256(handoff_path.read_bytes()).hexdigest()}
    # The confirmation uses the same selection accounting as the candidate: one
    # trial count and one dispersion, over the same distinct base strategies.
    temper_spec["evaluation"] = {**temper_spec["evaluation"],
                                  "trials": int(selection["trial_count"])}
    if selection["dispersion"] is not None:
        temper_spec["evaluation"]["trial_sharpe_sd"] = float(selection["dispersion"])
    C._write_spec(temper_work / "spec.json", temper_spec)
    frozen_t, temper_result = C._run_stage("temper", temper_work / "spec.json",
                                           temper_work, owner)
    temper_ok = temper_result.get("classification") == C.STAGE_SUCCESS["temper"]
    C._append(ledger, manifest["campaign_id"], experiment, "TEMPER",
              f"{experiment['id']}/confirmation-temper",
              {"classification": temper_result.get("classification")},
              "PASS", C._outcome("temper", temper_result.get("classification")),
              temper_result.get("result_sha256"))
    runs_used += 1

    rules = manifest["rules"]
    grade = rules.get("claim_grade", "EXPLORATORY")
    declared_mde = (rules.get("mde") or {}).get("value")
    metrics = (whetstone_result.get("analysis") or {}).get("metrics") or {}
    observed = metrics.get("mean_rank_ic")
    periods = metrics.get("ic_periods")
    effect_ci, effect_ci_basis = CL.effect_ci(whetstone_result)
    status = CL.confirmation_status(grade, whetstone_ok and temper_ok,
                                    observed, declared_mde, periods, effect_ci)
    effect_reading = CL.mde_assessment(observed, declared_mde, effect_ci,
                                       power=rules.get("power")) if declared_mde else None
    primary_p = CL.p_value(whetstone_result)
    paired_p = CL.paired_p_value(whetstone_result)
    raw_p = CL.joint_p_value(whetstone_result)
    control = rules.get("error_control") or {}
    index, _ = _prior_attempts(manifest)
    error_control = CL.sequential_control(raw_p, index, control.get("q", CL.DEFAULT_Q))
    joint_test = {"p_predictive": primary_p, "p_incremental": paired_p,
                  "p_joint": raw_p, "combination": "INTERSECTION_UNION_MAX",
                  "fail_closed_on_missing": True}
    if status in CL.SUCCESS_STATUSES and error_control["programme_gate"] != "PASS":
        status = "REJECTED"
    deflation = (temper_result.get("analysis", {}).get("metrics", {})
                 .get("deflated_sharpe", {}))
    confirmation = {
        "schema": "LAB_CONFIRMATION_V003", "campaign_id": manifest["campaign_id"],
        "experiment_id": experiment["id"],
        "programme_id": (manifest.get("programme") or {}).get("programme_id"),
        "claim_grade": grade,
        "power": (rules.get("power")),
        "ic_periods": periods,
        "observed_effect": observed,
        "confirmation_dataset_sha256": rule.get("_sha256"),
        "deflation_basis": {
            "n": int(selection["trial_count"]), "sigma": selection["dispersion"],
            "unit": selection["dispersion_unit"],
            "method": selection["dispersion_method"],
            "source": "SELECTION_ACCOUNTING_V002"},
        "selection_accounting_sha256": selection["record_sha256"],
        "dsr": deflation.get("dsr"), "gate": 0.95,
        "mde": declared_mde if declared_mde is not None else _inference_mde(whetstone_result),
        "mde_interpretation": effect_reading, "effect_ci_basis": effect_ci_basis,
        "target_alignment": ("ALIGNED" if metrics.get("target_basis")
                             == "EXECUTABLE_NEXT_SESSION_CLOSE"
                             else "PREDICTIVE_TARGET_NOT_EXECUTABLE_RETURN"),
        "error_control": error_control, "joint_test": joint_test,
        "one_use": True,
        "temper_deflation_basis": deflation.get("deflation_basis"),
        "candidate_configuration_id": candidate["configuration_id"], "status": status,
        "fixture": manifest["fixture"],
        "procedure": (C.CONFIRMATION_PROCEDURE if tuning_record is not None
                      else "FIXED_DECLARED_MODEL"),
        "selection_range": dataset_manifest["range"],
        "confirmation_range": conf_manifest["range"],
        "model": whetstone_result.get("analysis", {}).get("model"),
        "tuning": tuning_record,
        "whetstone_classification": whetstone_result.get("classification"),
        "temper_classification": temper_result.get("classification"),
        "whetstone_result_sha256": whetstone_result.get("result_sha256"),
        "temper_result_sha256": temper_result.get("result_sha256"),
        "handoff_sha256": hashlib.sha256(handoff_path.read_bytes()).hexdigest(),
        "handoff_rows": len(handoff_rows),
        "result_sha256": temper_result.get("result_sha256"),
        "recorded_at_utc": C._now(), "authorises": [],
    }
    L.write_confirmation(out / "confirmation.json", confirmation)
    if programme_root is not None:
        from . import programme as PR
        # The programme registry records that the panel was consumed and whether
        # Record the exact claim label. An exploratory pass and an underpowered
        # test are not silently folded into CONFIRMED or REJECTED.
        PR.record_confirmation(programme_root, manifest["campaign_id"], status,
                               basis=f"{status}:{confirmation['procedure']}")
    # One typed memory record per confirmation. It goes to the declared memory
    # root, so a later campaign reads the confirmed or rejected outcome even
    # when this run directory is moved. The record id is deterministic, so a
    # repeated write of the same outcome is ALREADY_RECORDED, not a duplicate.
    if out.is_dir():
        from . import memory as M
        memory_root = (manifest.get("memory") or {}).get("root")
        root = ((Path(manifest["_base"]) / memory_root).resolve()
                if memory_root else out)
        if root.is_dir():
            context = {
                "campaign_id": manifest["campaign_id"],
                "programme_id": ((manifest.get("programme") or {}).get("programme_id")
                                 or manifest.get("programme_id") or "UNBOUND_PROGRAMME"),
                "dataset_sha256": (manifest.get("dataset") or {}).get("sha256"),
                "fixture": manifest.get("fixture"),
            }
            M.write_record(root, M.confirmation_record(context, experiment, confirmation))
    C._append(ledger, manifest["campaign_id"], experiment, "CONFIRMATION",
              candidate["configuration_id"] + "/confirmation",
              {"status": status, "procedure": confirmation["procedure"]},
              "PASS", "PASS" if status in CL.SUCCESS_STATUSES else "FAIL",
              temper_result.get("result_sha256"), parent=candidate["configuration_id"])
    runs_used += 1
    return confirmation, runs_used


def run(manifest_path, out, owner, confirm):
    manifest_path, out = Path(manifest_path), Path(out)
    manifest = C._validate(read_json(manifest_path), manifest_path.parent)
    manifest["_base"] = str(manifest_path.parent)
    # Execution repeats the preflight refusal. A caller cannot bypass it by
    # supplying the plan hash of a structurally refused plan.
    design = C._design_feasibility(manifest, manifest_path.parent)
    blocked = C._design_refusal(manifest, design)
    need(not blocked, "DESIGN_INFEASIBLE:" + ",".join(blocked))
    # The whole plan is priced before the first runner call. An insufficient
    # budget is refused here, never discovered halfway through a campaign.
    reservation, budget = C._require_budget(manifest)
    owner = C._text(owner, "OWNER", 200)
    value = C._plan_value(manifest)
    plan_sha = digest(value)
    need(confirm == plan_sha, "APPROVAL_REQUIRED: pass the exact plan hash from check")
    programme_root = C.programme_of(manifest)
    if programme_root is not None:
        from . import programme as PR
        bound = manifest.get("rules", {}).get("confirmation") or {}
        horizons = [row.get("horizon") for row in
                    ((design.get("confirmation") or {}).get("experiments") or [])]
        horizon = max([value for value in horizons if isinstance(value, int)] or [1])
        PR.register_run(
            programme_root, run_id=manifest["campaign_id"],
            campaign_id=manifest["campaign_id"], plan_sha256=plan_sha,
            output_root=str(out.resolve()), manifest_path=str(manifest_path.resolve()),
            confirmation_dataset_sha256=bound.get("_sha256"),
            confirmation_observation=manifest.get("_confirmation_observation"),
            confirmation_horizon_days=horizon,
            trials=reservation["stage_runs"],
            adaptive=manifest.get("adaptive") is not None,
            parent_run_id=(manifest.get("adaptive") or {}).get("parent_run_id"),
            inherited_trials=int((manifest.get("resume") or {}).get("inherited_trials", 0)),
            resume_of=(manifest.get("resume") or {}).get("run_id"))
        need(_prior_attempts(manifest) == (value["rules"]["attempt_index"],
                                          value["rules"]["prior_stage_reservations"]),
             "PROGRAMME_REGISTRATION_CHANGED")
    out.mkdir(parents=True, exist_ok=True)
    write_once(out / "plan.json", (json.dumps({**value, "plan_sha256": plan_sha, "owner": owner,
                                               "created_at_utc": C._now()}, indent=2,
                                              sort_keys=True) + "\n").encode())
    ledger = L.Ledger(out / "trials.jsonl")
    memory = A.Memory(out / "armoury.jsonl")
    dataset_manifest = read_json(manifest["_dataset_path"])
    panel = Path(manifest["_dataset_path"]).parent / dataset_manifest["panel"]
    policy = manifest.get("selection", {"policy": "FIXED"}).get("policy", "FIXED")
    remaining = list(manifest["experiments"])
    records, runs, candidates, base_variants = [], 0, [], []
    cost_stress, tuning_total, final_runs = 0, 0, 0
    tuning_by_experiment = {}
    max_runs = manifest["rules"]["max_stage_runs"]

    while remaining and len(records) < manifest["rules"]["max_experiments"]:
        history = [row["record"] for row in ledger.load()
                   if row["record"]["campaign_id"] == manifest["campaign_id"]]
        experiment = POL.order(remaining, policy, history=history)[0]
        remaining = [item for item in remaining if item["id"] != experiment["id"]]
        prior = C._prior(manifest, memory, experiment)
        record = {"id": experiment["id"], "family": experiment["family"],
                  "review_tier": experiment.get("review_tier", "STANDARD"),
                  "tags": experiment.get("tags", []), "stages": {}, "status": "RUNNING",
                  "candidate": False, "eligible": False,
                  "prior_failures": prior["count"],
                  "prior_brief_sha256": digest(prior),
                  "prior_memory_source": prior.get("source", "LOCAL_ARMOURY"),
                  "authorises": []}
        stop = None
        whetstone_result = None

        if runs >= max_runs:
            stop = "STAGE_BUDGET"
        if stop is None:
            work = out / "work" / experiment["id"] / "crucible"
            work.mkdir(parents=True, exist_ok=True)
            spec = C._resolved_spec((manifest_path.parent / experiment["specs"]["crucible"]).resolve(),
                                    panel, work)
            C._write_spec(work / "spec.json", spec)
            try:
                frozen, result = C._run_stage("crucible", work / "spec.json", work, owner)
            except Exception as error:
                stop = "STAGE_ERROR"
                C._append(ledger, manifest["campaign_id"], experiment, "CRUCIBLE",
                          f"{experiment['id']}/crucible", {}, "ERROR", "ERROR",
                          failure_class=type(error).__name__)
                record["stages"]["crucible"] = {"status": "ERROR", "reason": str(error)[:500]}
                runs += 1
                result = None
            if result is not None:
                classification = result.get("classification", "UNKNOWN")
                record["stages"]["crucible"] = {
                    "status": "COMPLETE", "classification": classification,
                    "result_sha256": result.get("result_sha256"),
                    "spec_sha256": frozen.get("spec_sha256"),
                    "spec_path": os.path.relpath(work / "spec.json", out),
                    "result_path": os.path.relpath(work / "result.json", out)}
                C._append(ledger, manifest["campaign_id"], experiment, "CRUCIBLE",
                          f"{experiment['id']}/crucible", {"classification": classification},
                          "PASS", C._outcome("crucible", classification),
                          result.get("result_sha256"))
                runs += 1
                C._armoury(memory, experiment, "CRUCIBLE", result)
                if classification != C.STAGE_SUCCESS["crucible"]:
                    stop = "ASSOCIATION_NOT_SUPPORTED"

        if stop is None:
            work = out / "work" / experiment["id"] / "whetstone"
            work.mkdir(parents=True, exist_ok=True)
            spec = C._resolved_spec((manifest_path.parent / experiment["specs"]["whetstone"]).resolve(),
                                    panel, work)
            if runs >= max_runs:
                stop = "STAGE_BUDGET"
            if stop is None and experiment.get("tuning") is not None:
                try:
                    tuning = TUNE.tune(spec, panel, experiment["tuning"]["grid"],
                                       minimum_periods=experiment["tuning"].get("minimum_periods", 2))
                except Exception as error:
                    stop = "TUNING_ERROR"
                    C._append(ledger, manifest["campaign_id"], experiment, "WHETSTONE_TUNE",
                              f"{experiment['id']}/tuning", {}, "ERROR", "ERROR",
                              failure_class=type(error).__name__)
                    record["stages"]["tuning"] = {"status": "ERROR", "reason": str(error)[:500]}
                    runs += 1
                    tuning = None
                if tuning is not None:
                    tuning_raw = (json.dumps(tuning, indent=2, sort_keys=True) + "\n").encode()
                    write_once(work / "tuning.json", tuning_raw)
                    spec["model"] = {"primary": spec["model"]["primary"],
                                     "params": dict(tuning["chosen"]),
                                     "per_fold": [dict(x) for x in tuning["chosen_by_fold"]]}
                    WHC.validate_spec(spec)
                    C._append(ledger, manifest["campaign_id"], experiment, "WHETSTONE_TUNE",
                              f"{experiment['id']}/tuning",
                              {"candidates": len(tuning["candidates"])}, "PASS", "PASS",
                              trials=len(tuning["candidates"]))
                    record["tuning"] = {"chosen": tuning["chosen"],
                                        "chosen_by_fold": tuning["chosen_by_fold"],
                                        "candidates": len(tuning["candidates"]),
                                        "inner_purge_days": tuning.get("inner_purge_days"),
                                        "inner_purge_unit": tuning.get("inner_purge_unit"),
                                        "sha256": hashlib.sha256(tuning_raw).hexdigest()}
                    tuning_total += len(tuning["candidates"])
                    tuning_by_experiment[experiment["id"]] = len(tuning["candidates"])
                    runs += 1
            if stop is None and runs >= max_runs:
                stop = "STAGE_BUDGET"
            if stop is None:
                C._write_spec(work / "spec.json", spec)
                try:
                    frozen, result = C._run_stage("whetstone", work / "spec.json", work, owner)
                except Exception as error:
                    stop = "STAGE_ERROR"
                    C._append(ledger, manifest["campaign_id"], experiment, "WHETSTONE",
                              f"{experiment['id']}/whetstone", {}, "ERROR", "ERROR",
                              failure_class=type(error).__name__)
                    record["stages"]["whetstone"] = {"status": "ERROR", "reason": str(error)[:500]}
                    runs += 1
                    result = None
                if result is not None:
                    classification = result.get("classification", "UNKNOWN")
                    record["stages"]["whetstone"] = {
                        "status": "COMPLETE", "classification": classification,
                        "result_sha256": result.get("result_sha256"),
                        "spec_sha256": frozen.get("spec_sha256"),
                        "spec_path": os.path.relpath(work / "spec.json", out),
                        "result_path": os.path.relpath(work / "result.json", out)}
                    C._append(ledger, manifest["campaign_id"], experiment, "WHETSTONE",
                              f"{experiment['id']}/whetstone", {"classification": classification},
                              "PASS", C._outcome("whetstone", classification),
                              result.get("result_sha256"))
                    runs += 1
                    C._armoury(memory, experiment, "WHETSTONE", result)
                    record["whetstone"] = {
                        "classification": classification,
                        "result_sha256": result.get("result_sha256"),
                        "model": result.get("analysis", {}).get("model"),
                        "metrics": result.get("analysis", {}).get("metrics"),
                        "folds": result.get("analysis", {}).get("folds", [])}
                    whetstone_result = result
                    stop = C.stage_stop("whetstone", classification)

        if stop is None:
            base_pass, runs, temper_stop = _temper_block(
                manifest, ledger, memory, experiment, record, panel, whetstone_result,
                manifest_path, out, owner, runs, max_runs)
            cost_stress += max(0, len(record.get("temper_variants") or []) - 1)
            if record.get("_base_temper") is not None:
                base_variants.append(record["_base_temper"])
            if base_pass:
                record["candidate"] = True
                candidates.append({
                    "experiment_id": experiment["id"],
                    "family": experiment["family"],
                    "comparison_family": experiment["comparison_family"],
                    "configuration_id": f"{experiment['id']}/temper@1.0",
                    "classification": C.STAGE_SUCCESS["temper"],
                    "result_sha256": record["temper"].get("result_sha256"),
                    "model": record.get("whetstone", {}).get("model"),
                    "tuning": record.get("tuning"),
                    "pbo_group": record["_base_temper"]["pbo_group"],
                    "temper_spec": record["temper"].get("spec_path"),
                    "whetstone_result": record.get("whetstone", {}).get("result_sha256"),
                    "whetstone_spec": record["stages"]["whetstone"].get("spec_path")})
            if temper_stop:
                stop = temper_stop
            elif not base_pass:
                # Report the stage's own classification. A positive but
                # undeflated result is not the same stop as a negative one.
                stop = (record.get("temper") or {}).get("classification",
                                                         "NO_POSITIVE_NET_PERFORMANCE")
        record.pop("_base_temper", None)
        record["status"] = "COMPLETE" if record["stages"] else "STOPPED"
        if stop:
            record["stop_reason"] = stop
        records.append(record)

    pbo = C._build_pbo(
        base_variants, out, manifest["rules"].get("maximum_pbo", 0.5), candidates,
        minimum_group=manifest["rules"].get(
            "minimum_pbo_group",
            5 if manifest["fixture"] != "SYNTHETIC" else 2),
        claim_grade=manifest["rules"].get("claim_grade", "EXPLORATORY"))
    C._attach_candidate_pbo(pbo, candidates)
    # One count and one dispersion, from one set: the base Temper configurations
    # the final selection compares. Cost stress and tuning are recorded beside
    # it, never folded into it.
    accounting = ACC.selection_family(base_variants, len(manifest["experiments"]))
    prior_reserved = value["rules"]["prior_stage_reservations"]
    selection = ACC.selection_accounting(
        base_variants, len(manifest["experiments"]),
        cost_stress_count=cost_stress, tuning_count=tuning_total)
    selection_family_trials = accounting["trials"]
    groups = {group.get("group"): group for group in pbo.get("groups", [])}
    for candidate in candidates:
        try:
            need(runs < max_runs, "STAGE_BUDGET")
            final = _final_evaluate(candidate, out, owner, accounting,
                                    tuning_by_experiment.get(candidate["experiment_id"], 0),
                                    prior_reserved + tuning_total)
            runs += 1
            final_runs += 1
            candidate["final_evaluation"] = final
            # S09-F06: the declared-count and tuning sensitivities are a gate,
            # not a note. The conservative DSR must still clear 0.95.
            gate = C._sensitivity_pass(final.get("sensitivity"), programme=True)
            sensitivity_pass = gate["pass"]
            candidate["sensitivity_gate"] = sensitivity_pass
            candidate["sensitivity_gate_detail"] = gate
            candidate["eligible"] = (final.get("classification") == C.STAGE_SUCCESS["temper"]
                                     and candidate.get("pbo_pass") is True
                                     and sensitivity_pass
                                     and final.get("deflation_basis") in
                                     {"DECLARED_TRIAL_DISPERSION", "SINGLE_TRIAL_NO_DEFLATION"})
        except Exception as error:
            candidate["final_evaluation"] = {
                "status": "ERROR", "error_class": type(error).__name__,
                "reason": str(error)[:500], "trials": selection_family_trials}
            candidate["eligible"] = False
        candidate["confirmation"] = "NOT_RUN"

    confirmation = None
    battle = None
    rule = manifest["rules"].get("confirmation")
    eligible = [candidate for candidate in candidates if candidate.get("eligible")]
    if eligible and rule and rule.get("enabled"):
        declared = {item["id"]: index for index, item in enumerate(manifest["experiments"])}
        eligible.sort(key=lambda item: declared.get(item["experiment_id"], len(declared)))
        candidate = eligible[0]
        experiment = next(item for item in manifest["experiments"]
                          if item["id"] == candidate["experiment_id"])
        record = next(item for item in records if item["id"] == candidate["experiment_id"])
        try:
            confirmation, used = _confirmation(
                manifest, candidate, experiment, record, ledger, out, manifest_path,
                dataset_manifest, owner, runs, max_runs, selection)
            runs += used
        except Exception as error:
            confirmation = {"status": "ERROR", "error_class": type(error).__name__,
                            "reason": str(error)[:500], "authorises": []}
            if programme_root is not None:
                # A failure after the panel was read is a consumed exposure with
                # an operational outcome, not a panel that can be tried again.
                try:
                    PR.record_confirmation(programme_root, manifest["campaign_id"],
                                           "OPERATIONAL_FAILURE",
                                           basis=type(error).__name__)
                except Exception:
                    pass
            C._append(ledger, manifest["campaign_id"], experiment, "CONFIRMATION",
                      candidate["configuration_id"] + "/confirmation", {}, "ERROR", "ERROR",
                      failure_class=type(error).__name__, parent=candidate["configuration_id"])
            runs += 1
        candidate["confirmation"] = confirmation["status"]
        # A failed forward freeze is a forward-link fault. It cannot rewrite a
        # completed confirmation or make it look unconfirmed.
        if (confirmation.get("status") in CL.SUCCESS_STATUSES
                and manifest["rules"].get("battle") is not None):
            try:
                battle = C._battle(manifest["rules"]["battle"], out, confirmation)
            except Exception as error:
                battle = {"status": "ERROR", "error_class": type(error).__name__,
                          "reason": str(error)[:500], "authorises": []}
    elif candidates and rule and rule.get("enabled"):
        confirmation = {"status": "NOT_RUN", "reason": "NO_ELIGIBLE_CANDIDATE",
                        "pbo_screen": pbo["screen"], "authorises": []}

    summary = {
        "schema": "LAB_CAMPAIGN_SUMMARY_V003", "campaign_id": manifest["campaign_id"],
        "plan_sha256": plan_sha, "status": "COMPLETE",
        "policy": manifest.get("selection", {"policy": "FIXED"})["policy"],
        "dataset": {"sha256": dataset_manifest["sha256"], "range": dataset_manifest["range"],
                    "fixture": dataset_manifest["fixture"]},
        "experiments": records, "candidates": candidates, "confirmation": confirmation,
        "battle": battle, "pbo": pbo,
        "confirmation_procedure": C.CONFIRMATION_PROCEDURE,
        "confirmation_selection": C.CONFIRMATION_SELECTION,
        "selection_family_trials": selection_family_trials,
        "trial_accounting": accounting,
        "selection_accounting": selection,
        "review_tiers": {tier: sum(1 for row in records if row["review_tier"] == tier)
                         for tier in sorted(C.TIERS_V3)},
        "handoff_assumption": "WHETSTONE_TARGET_IS_NEXT_PERIOD_FORWARD_RETURN",
        "target_semantics": {
            "target": "PERIOD_FORWARD_TOTAL_RETURN_OF_THE_NEXT_PERIOD",
            "signal": "PRIOR_PERIOD_MODEL_PREDICTION_APPLIED_NEXT_DATE",
            "capacity": "UNKNOWN: no advance, volume or borrow-locate input is declared",
        },
        "budget": {"declared": budget["declared"], "reserved": reservation,
                   "used": {"stage_runs": runs, "final_evaluations": final_runs,
                            "cost_stress_runs": cost_stress,
                            "tuning_configurations": tuning_total,
                            "model_fits": reservation["model_fits"],
                            "model_fits_basis": "RESERVED_UPPER_BOUND"}},
        "ledger": ledger.count(manifest["campaign_id"]), "created_at_utc": C._now(),
        "banner": C.BANNER, "authorises": [],
    }
    summary_raw = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode()
    write_once(out / "summary.json", summary_raw)
    write_once(out / "report.md", C._report(summary).encode("utf-8"))
    # Every conductor run now seals one anchor beside the run root. Without a
    # declared key it is UNANCHORED, which still proves content and chain; a
    # key plus trust file makes it ANCHORED. The anchor is outside the run
    # tree so it cannot hash itself.
    from . import anchor as ANCH
    anchor_cfg = manifest["rules"].get("anchor") or {}
    seal_args = {key: anchor_cfg[key] for key in
                 ("key_path", "trust_path", "checkout_root", "trust_owner")
                 if anchor_cfg.get(key) is not None}
    try:
        ANCH.seal(out, out.parent / f"{out.name}-anchor",
                  run_id=f"{manifest['campaign_id']}-A1", plan_sha256=plan_sha,
                  summary_sha256=hashlib.sha256(summary_raw).hexdigest(),
                  programme_id=(manifest.get("programme") or {}).get("programme_id"),
                  **seal_args)
    except ANCH.AnchorError as error:
        raise LabError(f"ANCHOR_SEAL:{error}") from error
    if programme_root is not None:
        from . import programme as PR
        PR.finish_run(programme_root, manifest["campaign_id"], status="COMPLETE",
                      trials=summary["ledger"]["configurations"],
                      classifications={row["id"]: row.get("stop_reason") or row["status"]
                                       for row in summary["experiments"]})
    return summary

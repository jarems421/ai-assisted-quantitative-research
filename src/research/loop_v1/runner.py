"""One approved, bounded adaptive chain.

The loop owns the scientific handoff that the earlier pipeline lacked:

    Crucible -> Whetstone predictions -> Temper signal -> PBO selection matrix

A failure at Whetstone changes the model family. A failure at Temper changes
the declared portfolio variant. The next experiment is created only from the
bounded, predeclared space in the approved manifest. No model generates a new
hypothesis, no provider is called, and every result still says authorises: [].
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.artifact_v1 import hash_file, out_path, read_json, write_json_once, write_once
from src.research.spec import canonical, digest
from src.research.armoury_v1 import memory as A
from src.research.crucible_v1 import contract as CRC, runner as CR
from src.research.temper_v1 import contract as TPC, pbo as P, runner as TP
from src.research.whetstone_v1 import contract as WHC, runner as WH, tuning as TUNE
from . import APPROVAL_SCHEMA, BANNER, SUMMARY_SCHEMA
from . import contract as C


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _ident(prefix, exp_id):
    tail = exp_id[4:] if exp_id.startswith("HYP-") else exp_id
    return prefix + tail[:76]


class Events:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return []
        raw = self.path.read_bytes()
        if not raw:
            return []
        C.need(raw.endswith(b"\n"), "INCOMPLETE_EVENTS")
        rows, previous = [], "0" * 64
        for seq, line in enumerate(raw.splitlines()):
            value = json.loads(line)
            C.need(set(value) == {"seq", "type", "at", "previous", "record", "hash"}, "EVENT_FIELDS")
            C.need(value["seq"] == seq and value["previous"] == previous
                   and digest({k: v for k, v in value.items() if k != "hash"}) == value["hash"],
                   "EVENT_CHAIN")
            previous = value["hash"]
            rows.append(value)
        return rows

    def append(self, kind, record):
        rows = self.load()
        core = {"seq": len(rows), "type": kind, "at": _now(),
                "previous": rows[-1]["hash"] if rows else "0" * 64, "record": record}
        value = {**core, "hash": digest(core)}
        with self.path.open("ab") as handle:
            handle.write(canonical(value) + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
        return value


def _template(manifest, name):
    return read_json(manifest["templates"][f"_{name}"])


def _headers(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return csv.DictReader(handle).fieldnames or []


def _require_columns(headers, names, where):
    missing = sorted(set(names) - set(headers))
    C.need(not missing, f"{where}_COLUMNS_MISSING:{missing}")


def _preflight(manifest):
    """Validate every template and declared variant before the one approval."""
    templates = {name: _template(manifest, name) for name in ("crucible", "whetstone", "temper")}
    headers = _headers(manifest["dataset"]["_path"])
    c_vars = templates["crucible"]["variables"]
    _require_columns(headers, [c_vars["outcome"], *c_vars["predictors"], *c_vars["controls"],
                                *[c_vars[k] for k in ("cluster", "time", "entity") if c_vars[k]]],
                     "CRUCIBLE")
    w_vars = templates["whetstone"]["variables"]
    _require_columns(headers, [w_vars["time"], w_vars["entity"], w_vars["target"], *w_vars["features"]],
                     "WHETSTONE")
    if templates["whetstone"]["point_in_time"]["mode"] == "ENFORCED":
        _require_columns(headers, [templates["whetstone"]["point_in_time"]["available_at"]],
                         "WHETSTONE_AVAILABLE")
    t_vars = templates["temper"]["variables"]
    _require_columns(headers, [t_vars["date"], t_vars["entity"], t_vars["price"]], "TEMPER")
    for seed in manifest["experiments"]:
        CRC.validate_spec(_crucible_spec(manifest, seed["id"], templates["crucible"]))
        for variant in seed["model_variants"]:
            spec = _whetstone_spec(manifest, seed["id"], templates["whetstone"], variant)
            if variant["tune"]:
                for params in TUNE.candidates(spec["model"], variant["tune"]):
                    _whetstone_spec(manifest, seed["id"], templates["whetstone"],
                                    {"primary": variant["primary"], "params": params})
        for portfolio in seed["portfolio_variants"]:
            for cost in seed["costs_variants"]:
                spec = _dataset(templates["temper"], manifest)
                spec["backtest_id"] = _ident("TMP-", seed["id"])
                spec["question"] = manifest["question"]
                spec["portfolio"] = {**spec["portfolio"], **portfolio}
                spec["costs"] = dict(cost)
                TPC.validate_spec(spec)
    return templates


def _dataset(spec, manifest):
    spec = dict(spec)
    spec["dataset"] = {"path": manifest["dataset"]["_path"],
                       "format": manifest["dataset"]["format"],
                       "sha256": manifest["dataset"]["sha256"]}
    spec["fixture"] = manifest["fixture"]
    return spec


def _write_spec(path, spec):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_json_once(path, spec)
    return path


def _stage(module, spec_path, root, owner):
    result_path = Path(root) / "result.json"
    if result_path.exists():
        module.verify(result_path)
        return module.read_json(result_path), result_path, False
    module.plan(spec_path, root, owner)
    result, path = module.run_plan(Path(root) / "plan.json", root)
    return result, path, True


def _crucible_spec(manifest, exp_id, template):
    spec = _dataset(template, manifest)
    spec["investigation_id"] = _ident("INV-", exp_id)
    spec["question"] = manifest["question"]
    CRC.validate_spec(spec)
    return spec


def _whetstone_spec(manifest, exp_id, template, model):
    spec = _dataset(template, manifest)
    spec["evaluation_id"] = _ident("WHT-", exp_id)
    spec["question"] = manifest["question"]
    spec["model"] = {"primary": model["primary"], "params": dict(model["params"])}
    if model.get("per_fold"):
        spec["model"]["per_fold"] = [dict(value) for value in model["per_fold"]]
    WHC.validate_spec(spec)
    return spec


def _next_date(dates, value):
    index = bisect.bisect_right(dates, value)
    return dates[index] if index < len(dates) else None


def _handoff(manifest, whetstone_result, temper_template, exp_id, rules):
    """Turn Whetstone's out-of-sample predictions into a causal Temper signal."""
    source = Path(manifest["dataset"]["_path"])
    C.need(source.suffix.lower() == ".csv", "HANDOFF_DATASET_MUST_BE_CSV")
    template = dict(temper_template)
    variables = template["variables"]
    date_col, entity_col, price_col = variables["date"], variables["entity"], variables["price"]
    prices, dates = {}, set()
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        C.need(reader.fieldnames and date_col in reader.fieldnames and entity_col in reader.fieldnames
               and price_col in reader.fieldnames, "HANDOFF_MARKET_COLUMNS")
        for row in reader:
            when = row[date_col].strip()
            entity = row[entity_col].strip()
            try:
                price = float(row[price_col])
            except (TypeError, ValueError) as error:
                raise C.LoopError("HANDOFF_PRICE") from error
            C.need(when and entity and price > 0, "HANDOFF_MARKET_ROW")
            prices[(when, entity)] = price
            dates.add(when)
    dates = sorted(dates)
    C.need(len(dates) >= 2, "HANDOFF_MARKET_DATES")
    predictions = whetstone_result["analysis"]["predictions"]
    applied = {}
    for item in predictions:
        when, entity = item["date"], item["entity"]
        target_date = _next_date(dates, when)
        if target_date is None or (target_date, entity) not in prices:
            continue
        applied[(target_date, entity)] = (item["prediction"], when)
    C.need(applied, "HANDOFF_NO_PREDICTIONS")
    first = min(key[0] for key in applied)
    active = {}
    rows = []
    for when in dates:
        if when < first:
            continue
        for (target_date, entity), (signal, origin) in applied.items():
            if target_date == when:
                active[entity] = (signal, origin)
        for entity, (signal, origin) in active.items():
            if (when, entity) not in prices:
                continue
            age = (date.fromisoformat(when) - date.fromisoformat(origin)).days
            if age > rules["max_signal_age_days"]:
                continue
            rows.append([when, entity, f"{prices[(when, entity)]:.12f}", f"{signal:.12f}",
                         f"{origin}T23:59:00+00:00"])
    C.need(len(rows) >= 4, "HANDOFF_TOO_FEW_ROWS")
    raw = ("date,entity,price,signal,available_at\n"
           + "\n".join(",".join(row) for row in rows) + "\n").encode()
    path = Path(manifest["_out"]) / "experiments" / exp_id / "temper" / "handoff.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_once(path, raw)
    spec = _dataset(template, manifest)
    spec["backtest_id"] = _ident("TMP-", exp_id)
    spec["question"] = manifest["question"]
    spec["dataset"] = {"path": str(path), "format": "CSV", "sha256": _sha(raw)}
    spec["variables"] = {**variables, "date": "date", "entity": "entity", "price": "price",
                         "signal": "signal"}
    spec["point_in_time"] = {"mode": "ENFORCED", "available_at": "available_at"}
    spec["sample"] = {**spec["sample"], "start": min(row[0] for row in rows),
                      "end": max(row[0] for row in rows)}
    TPC.validate_spec(spec)
    return spec, path, rows


def _armoury(path, exp_id, stage, result, tags):
    memory = A.Memory(path)
    for entry in memory.load():
        if entry["entry"]["result_sha256"] == result["result_sha256"] and entry["entry"]["hypothesis_id"] == exp_id:
            return "ALREADY_RECORDED"
    value = A.from_result(result, lesson=f"{stage} {result['classification']}.",
                          tags=[*tags, stage.lower()])
    value["hypothesis_id"] = exp_id
    memory.append(value)
    return "RECORDED"


def _matrix(temper_results, blocks):
    series = {item["id"]: {row["date"]: row["return"] for row in item["daily_returns"]}
              for item in temper_results}
    names = [name for name, values in series.items() if values]
    if len(names) < 2:
        return None, None, "NEEDS_TWO_STRATEGIES"
    dates = sorted(set.intersection(*(set(series[name]) for name in names)))
    if len(dates) < 20:
        return None, None, "TOO_FEW_COMMON_DATES"
    keep = len(dates) - (len(dates) % blocks)
    dates = dates[-keep:]
    if len(dates) < 20:
        return None, None, "TOO_FEW_DATES_AFTER_BLOCKS"
    header = ["date", *names]
    rows = [[when, *[f"{series[name][when]:.12f}" for name in names]] for when in dates]
    raw = ("\n".join(",".join(str(x) for x in row) for row in [header, *rows]) + "\n").encode()
    return raw, names, None


def _jev(manifest, out, records):
    """Write and report a bounded Jev evidence packet. No model response is invented."""
    from src.research.jev_navigation_v1 import contracts as JK, workspace as JW
    input_dir = out / "jev" / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    documents = []
    for index, item in enumerate(records[:32]):
        text = (f"Experiment {item['id']} ended at {item['stage']} with "
                f"{item['classification']}. The next rule is {item['next_rule']}.")
        path = input_dir / f"failure-{index:02d}.txt"
        write_once(path, text.encode())
        documents.append({
            "id": f"FAIL_{index:02d}", "version": "LOOP_V001", "title": f"Failure {index:02d}",
            "source_id": "LOOP",
            "citation": {"artifact": {"base": "INPUT", "path": path.name,
                                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
                         "location": f"failure-{index:02d}: full loop lesson", "quote": text},
            "availability": "SUPPLIED_COPY", "original_sha256": "UNKNOWN",
            "limitations": ["Generated from loop metadata; not source evidence or a model judgment."],
        })
    C.need(documents, "JEV_NO_FAILURES")
    data = {"schema": JK.INPUT, "task": "EVIDENCE_PROSPECTOR",
            "data_classification": "SYNTHETIC" if manifest["fixture"] == "SYNTHETIC" else "LOCAL_PRIVATE",
            "subject": {"id": "LOOP_QUESTION", "version": 1, "question": manifest["question"],
                        "predictor": "Experiment stage and failure classification",
                        "outcome": "Next bounded experiment choice", "unresolved_m": [],
                        "concept_terms": ["failure stage", "model variant", "portfolio variant"],
                        "entity_ids": [], "document_sha256": [], "requirement_ids": []},
            "documents": documents}
    input_path = input_dir / "input.json"
    write_json_once(input_path, data)
    workspace = out.parent / f"jev-navigation-v1-{manifest['loop_id'].lower()}"
    prepared = JW.prepare(str(input_path), str(workspace))
    report = JW.report(workspace)
    write_json_once(out / "jev" / "report.json", report)
    return {"status": "OFFLINE_BASELINE", "provider_activated": False,
            "request_sha256": prepared["request_sha256"], "report": "jev/report.json",
            "report_sha256": digest(report), "authorises": []}


def check(manifest_path):
    manifest_path = Path(manifest_path)
    manifest = C.validate(read_json(manifest_path), manifest_path.parent)
    C.need(manifest["fixture"] != "LIVE", "LIVE_INPUT_NOT_AUTHORISED_IN_LOOP_V001")
    _preflight(manifest)
    value = C.plan(manifest)
    return {"status": "READY", "loop_id": manifest["loop_id"], "plan_sha256": value["plan_sha256"],
            "approval_phrase": "RUN " + value["plan_sha256"][:12],
            "experiments": len(manifest["experiments"]), "authorises": []}


def run(manifest_path, out, owner, confirm):
    manifest_path, out = Path(manifest_path), out_path(out)
    manifest = C.validate(read_json(manifest_path), manifest_path.parent)
    templates = _preflight(manifest)
    owner = C.text(owner, "OWNER", limit=200)
    plan_value = C.plan(manifest)
    C.need(manifest["fixture"] != "LIVE", "LIVE_INPUT_NOT_AUTHORISED_IN_LOOP_V001")
    C.need(confirm == plan_value["plan_sha256"], "APPROVAL_REQUIRED: pass the exact plan hash from check")
    summary_path = out / "summary.json"
    if summary_path.exists():
        old = read_json(summary_path)
        C.need(old.get("loop_id") == manifest["loop_id"]
               and old.get("plan_sha256") == plan_value["plan_sha256"],
               "SUMMARY_IDENTITY_MISMATCH")
        return _verify_summary(out)
    C.need(not (out / "events.jsonl").exists(), "INTERRUPTED_LOOP: retain evidence; do not rerun")
    out.mkdir(parents=True, exist_ok=True)
    manifest["_out"] = str(out)
    write_json_once(out / "manifest.json", C.clean(manifest))
    write_json_once(out / "source.json", {
        "schema": "RESEARCH_LOOP_SOURCE_V001", "source_root": str(manifest_path.resolve().parent),
        "plan_sha256": plan_value["plan_sha256"], "dataset_sha256": manifest["dataset"]["sha256"],
        "authorises": []})
    approval = {"schema": APPROVAL_SCHEMA, "loop_id": manifest["loop_id"],
                "plan_sha256": plan_value["plan_sha256"], "owner": owner,
                "confirmed_at_utc": _now(), "authorises": []}
    C.validate_approval(approval, plan_value)
    write_json_once(out / "approval.json", approval)
    events = Events(out / "events.jsonl")
    events.append("LOOP_APPROVED", {"loop_id": manifest["loop_id"], "plan_sha256": plan_value["plan_sha256"],
                                    "owner": owner, "authorises": []})
    armoury = out / "armoury.jsonl"
    experiments, failures, candidates, temper_results = [], [], [], []
    stage_runs, trials, executed = 0, 0, 0
    stopped = False
    for seed in manifest["experiments"]:
        if stopped or executed >= manifest["rules"]["max_experiments"]:
            break
        model_index, portfolio_index, cost_index = 0, 0, 0
        parent = None
        last_failure = None
        generation = 0
        while (executed < manifest["rules"]["max_experiments"]
               and model_index < len(seed["model_variants"])):
            if stage_runs >= manifest["rules"]["max_stage_runs"]:
                stopped = True
                break
            exp_id = seed["id"] if parent is None else f"{seed['id']}-E{generation:02d}"
            generation += 1
            parent = parent or seed["id"]
            record = {"id": exp_id, "seed_id": seed["id"], "parent": None if exp_id == seed["id"] else parent,
                      "generation": generation - 1, "model_index": model_index,
                      "portfolio_index": portfolio_index, "cost_index": cost_index, "tags": seed["tags"],
                      "rationale": seed["rationale"], "generated_from": last_failure,
                      "authorises": []}
            record["prior"] = A.Memory(armoury).brief(exp_id, tags=seed["tags"]) if armoury.exists() else {"count": 0}
            events.append("EXPERIMENT_STARTED", {"experiment_id": exp_id, "seed_id": seed["id"],
                                                 "parent": record["parent"], "model_index": model_index,
                                                 "portfolio_index": portfolio_index, "cost_index": cost_index,
                                                 "prior_failures": record["prior"].get("count", 0),
                                                 "authorises": []})
            exp_root = out / "experiments" / exp_id
            exp_root.mkdir(parents=True, exist_ok=True)
            try:
                # Crucible
                crucible_spec = _crucible_spec(manifest, exp_id, templates["crucible"])
                _write_spec(exp_root / "crucible" / "spec.json", crucible_spec)
                crucible, crucible_path, did = _stage(CR, exp_root / "crucible" / "spec.json",
                                                      exp_root / "crucible", owner)
                stage_runs += did
                record["crucible"] = {"classification": crucible["classification"],
                                      "result_sha256": crucible["result_sha256"]}
                events.append("STAGE_RESULT", {"experiment_id": exp_id, "stage": "CRUCIBLE",
                                                "classification": crucible["classification"],
                                                "result_sha256": crucible["result_sha256"],
                                                "executed": did, "authorises": []})
                _armoury(armoury, exp_id, "CRUCIBLE", crucible, seed["tags"])
                if crucible["classification"] != "SUPPORTED_ASSOCIATION":
                    experiments.append(record)
                    failures.append({"id": exp_id, "stage": "CRUCIBLE",
                                     "classification": crucible["classification"],
                                     "next_rule": "STOP_SEED"})
                    events.append("EXPERIMENT_FINISHED", {"experiment_id": exp_id, "status": "FAILED",
                                                          "stage": "CRUCIBLE", "authorises": []})
                    executed += 1
                    last_failure = failures[-1]
                    break

                # Whetstone, with bounded training-only tuning.
                if stage_runs >= manifest["rules"]["max_stage_runs"]:
                    stopped = True
                    raise C.LoopError("STAGE_BUDGET_EXHAUSTED")
                variant = seed["model_variants"][model_index]
                whetstone_spec = _whetstone_spec(manifest, exp_id, templates["whetstone"], variant)
                tuning = None
                if variant["tune"]:
                    tuning = TUNE.tune(whetstone_spec, Path(manifest["dataset"]["_path"]), variant["tune"],
                                       minimum_periods=manifest["rules"]["min_inner_periods"])
                    trials += len(tuning["candidates"])
                    whetstone_spec = _whetstone_spec(manifest, exp_id, templates["whetstone"],
                                                     {"primary": variant["primary"], "params": tuning["chosen"],
                                                      "per_fold": tuning["chosen_by_fold"]})
                    (exp_root / "whetstone").mkdir(parents=True, exist_ok=True)
                    write_json_once(exp_root / "whetstone" / "tuning.json", tuning)
                else:
                    trials += 1
                record["tuning"] = tuning
                _write_spec(exp_root / "whetstone" / "spec.json", whetstone_spec)
                whetstone, whetstone_path, did = _stage(WH, exp_root / "whetstone" / "spec.json",
                                                        exp_root / "whetstone", owner)
                stage_runs += did
                record["whetstone"] = {"classification": whetstone["classification"],
                                        "result_sha256": whetstone["result_sha256"],
                                        "model": whetstone["analysis"]["model"]}
                events.append("STAGE_RESULT", {"experiment_id": exp_id, "stage": "WHETSTONE",
                                                "classification": whetstone["classification"],
                                                "result_sha256": whetstone["result_sha256"],
                                                "executed": did, "authorises": []})
                _armoury(armoury, exp_id, "WHETSTONE", whetstone, seed["tags"])
                if whetstone["classification"] != "INCREMENTAL_SKILL_SUPPORTED":
                    experiments.append(record)
                    failures.append({"id": exp_id, "stage": "WHETSTONE",
                                     "classification": whetstone["classification"],
                                     "next_rule": "NEXT_MODEL_VARIANT"})
                    model_index += 1
                    parent = exp_id
                    last_failure = failures[-1]
                    events.append("EXPERIMENT_FINISHED", {"experiment_id": exp_id, "status": "FAILED",
                                                          "stage": "WHETSTONE", "authorises": []})
                    executed += 1
                    continue

                # Temper receives Whetstone's out-of-sample predictions.
                if stage_runs >= manifest["rules"]["max_stage_runs"]:
                    stopped = True
                    raise C.LoopError("STAGE_BUDGET_EXHAUSTED")
                portfolio = seed["portfolio_variants"][portfolio_index]
                cost = seed["costs_variants"][cost_index]
                temper_spec, handoff_path, handoff_rows = _handoff(manifest, whetstone, templates["temper"],
                                                                   exp_id, manifest["rules"])
                temper_spec["portfolio"] = {**temper_spec["portfolio"], **portfolio}
                temper_spec["costs"] = dict(cost)
                temper_spec["evaluation"] = {**temper_spec["evaluation"],
                                             "trials": max(int(temper_spec["evaluation"]["trials"]), trials)}
                TPC.validate_spec(temper_spec)
                _write_spec(exp_root / "temper" / "spec.json", temper_spec)
                temper, temper_path, did = _stage(TP, exp_root / "temper" / "spec.json",
                                                   exp_root / "temper", owner)
                stage_runs += did
                record["temper"] = {"classification": temper["classification"],
                                     "result_sha256": temper["result_sha256"],
                                     "handoff_rows": len(handoff_rows),
                                     "handoff_sha256": _sha(handoff_path.read_bytes()),
                                     "portfolio": temper_spec["portfolio"], "costs": temper_spec["costs"]}
                temper_results.append({"id": exp_id, "daily_returns": temper["analysis"]["daily_returns"]})
                events.append("STAGE_RESULT", {"experiment_id": exp_id, "stage": "TEMPER",
                                                "classification": temper["classification"],
                                                "result_sha256": temper["result_sha256"],
                                                "executed": did, "authorises": []})
                _armoury(armoury, exp_id, "TEMPER", temper, seed["tags"])
                experiments.append(record)
                executed += 1
                if temper["classification"] == "POSITIVE_NET_PERFORMANCE_AFTER_COSTS":
                    candidates.append(exp_id)
                    events.append("EXPERIMENT_FINISHED", {"experiment_id": exp_id, "status": "CANDIDATE",
                                                          "stage": "TEMPER", "authorises": []})
                    if manifest["rules"]["stop_on_candidate"]:
                        stopped = True
                        break
                    break
                failures.append({"id": exp_id, "stage": "TEMPER",
                                 "classification": temper["classification"],
                                 "next_rule": "NEXT_COST_THEN_PORTFOLIO_THEN_MODEL"})
                last_failure = failures[-1]
                events.append("EXPERIMENT_FINISHED", {"experiment_id": exp_id, "status": "FAILED",
                                                      "stage": "TEMPER", "authorises": []})
                cost_index += 1
                if cost_index >= len(seed["costs_variants"]):
                    cost_index = 0
                    portfolio_index += 1
                if portfolio_index >= len(seed["portfolio_variants"]):
                    portfolio_index = 0
                    model_index += 1
                parent = exp_id
            except (ValueError, OSError, KeyError, TypeError) as error:
                events.append("EXPERIMENT_FINISHED", {"experiment_id": exp_id, "status": "ERROR",
                                                      "reason": str(error), "authorises": []})
                async_failure = {"id": exp_id, "stage": "ERROR", "classification": str(error),
                                 "next_rule": "NONE"}
                failures.append(async_failure)
                last_failure = async_failure
                experiments.append(record)
                executed += 1
                break

    # Selection diagnostic over every completed Temper result.
    matrix_raw, names, pbo_reason = _matrix(temper_results, manifest["rules"]["pbo_blocks"])
    pbo = {"schema": "TEMPER_PBO_V001", "status": "NOT_COMPUTED", "reason": pbo_reason, "authorises": []}
    if matrix_raw is not None:
        (out / "pbo").mkdir(parents=True, exist_ok=True)
        matrix_path = out / "pbo" / "returns.csv"
        write_once(matrix_path, matrix_raw)
        names, matrix = P.read_matrix(matrix_path)
        try:
            pbo = P.compute(matrix, manifest["rules"]["pbo_blocks"])
            pbo["matrix_sha256"] = hash_file(matrix_path)
            pbo["strategy_names"] = names
        except (ValueError, KeyError, TypeError) as error:
            pbo = {"schema": "TEMPER_PBO_V001", "status": "NOT_COMPUTED", "reason": str(error),
                   "authorises": []}
    (out / "pbo").mkdir(parents=True, exist_ok=True)
    write_json_once(out / "pbo" / "result.json", pbo)
    if pbo.get("status") == "COMPUTED" and candidates:
        screen = "PASS" if pbo["pbo"] <= manifest["rules"]["maximum_pbo"] else "FAIL"
    elif not candidates:
        screen = "NOT_APPLICABLE"
    else:
        screen = "NOT_COMPUTED"

    jev = None
    jev_error = None
    if manifest["rules"]["require_jev"]:
        try:
            jev_records = [*failures]
            if not jev_records:
                jev_records = [{"id": item["id"], "stage": "COMPLETE", "classification": "CANDIDATE",
                                "next_rule": "STOP_BOUNDED_LOOP"} for item in experiments]
            jev = _jev(manifest, out, jev_records)
        except (ValueError, OSError, KeyError, TypeError) as error:
            jev_error = str(error)

    summary = {
        "schema": SUMMARY_SCHEMA, "banner": BANNER, "status": "COMPLETE", "loop_id": manifest["loop_id"],
        "plan_sha256": plan_value["plan_sha256"], "manifest_sha256": manifest["_sha256"],
        "fixture": manifest["fixture"], "question": manifest["question"], "owner": owner,
        "approval": "approval.json", "experiments": experiments, "failures": failures,
        "candidates": candidates, "candidate_count": len(candidates),
        "executed_experiments": executed, "stage_runs": stage_runs,
        "configurations_inspected": trials,
        "pbo": pbo, "pbo_screen": {"status": screen, "maximum": manifest["rules"]["maximum_pbo"],
                                   "pbo": pbo.get("pbo") if pbo.get("status") == "COMPUTED" else None},
        "jev": jev, "jev_error": jev_error,
        "stopped_by_budget": stopped,
        "handoff_assumption": "WHETSTONE_TARGET_IS_NEXT_PERIOD_FORWARD_RETURN",
        "created_at_utc": _now(), "authorises": [],
        "human_gates_after_approval": 0,
        "note": ("One owner approval bound the whole bounded space. The loop chose the next model or "
                 "portfolio variant from the recorded failure. It did not invent a hypothesis, call a "
                 "provider or grant authority. A PBO screen is not an edge."),
    }
    write_json_once(summary_path, summary)
    write_once(out / "report.md", _report(summary).encode())
    events.append("LOOP_FINISHED", {"status": summary["status"], "candidates": candidates,
                                    "pbo_screen": screen, "summary_sha256": digest(summary),
                                    "authorises": []})
    return summary


def _verify_stage_result(path, expected, label):
    path = Path(path)
    C.need(path.is_file(), f"{label}_RESULT_MISSING")
    value = read_json(path)
    C.need(value.get("result_sha256") == expected, f"{label}_RESULT_CHANGED")
    body = {key: item for key, item in value.items() if key not in {"result_sha256", "derived_at_utc"}}
    C.need(digest(body) == expected, f"{label}_RESULT_CHANGED")
    C.need(value.get("authorises") == [], f"{label}_AUTHORISES")


def _verify_summary(out):
    manifest = read_json(out / "manifest.json")
    source = read_json(out / "source.json")
    manifest = C.validate(manifest, source["source_root"])
    plan_value = C.plan(manifest)
    approval = C.validate_approval(read_json(out / "approval.json"), plan_value)
    summary = read_json(out / "summary.json")
    C.need(summary.get("plan_sha256") == plan_value["plan_sha256"], "SUMMARY_PLAN_CHANGED")
    C.need(summary.get("owner") == approval["owner"], "SUMMARY_OWNER_CHANGED")
    C.need(read_json(out / "pbo" / "result.json") == summary.get("pbo"), "PBO_ARTIFACT_CHANGED")
    for record in summary.get("experiments", []):
        experiment_id = record.get("id")
        for stage, label in (("crucible", "CRUCIBLE"), ("whetstone", "WHETSTONE"), ("temper", "TEMPER")):
            if stage in record:
                _verify_stage_result(out / "experiments" / experiment_id / stage / "result.json",
                                     record[stage].get("result_sha256"), label)
        if record.get("tuning") is not None:
            tuning_path = out / "experiments" / experiment_id / "whetstone" / "tuning.json"
            C.need(tuning_path.is_file(), "TUNING_ARTIFACT_MISSING")
            C.need(read_json(tuning_path) == record["tuning"], "TUNING_ARTIFACT_CHANGED")
        if "temper" in record:
            handoff_path = out / "experiments" / experiment_id / "temper" / "handoff.csv"
            C.need(handoff_path.is_file(), "HANDOFF_ARTIFACT_MISSING")
            raw = handoff_path.read_bytes()
            C.need(_sha(raw) == record["temper"].get("handoff_sha256"), "HANDOFF_ARTIFACT_CHANGED")
            C.need(len(raw.splitlines()) - 1 == record["temper"].get("handoff_rows"), "HANDOFF_ROWS_CHANGED")
    if summary.get("jev"):
        report_path = out / summary["jev"].get("report", "")
        C.need(report_path.is_file(), "JEV_REPORT_MISSING")
        C.need(digest(read_json(report_path)) == summary["jev"].get("report_sha256"), "JEV_REPORT_CHANGED")
    pbo = summary.get("pbo") or {}
    if pbo.get("matrix_sha256"):
        C.need(hash_file(out / "pbo" / "returns.csv") == pbo["matrix_sha256"], "PBO_MATRIX_CHANGED")
    rows = Events(out / "events.jsonl").load()
    finished = [row for row in rows if row["type"] == "LOOP_FINISHED"]
    C.need(len(finished) == 1, "LOOP_FINISHED_MISSING")
    C.need(finished[0]["record"].get("summary_sha256") == digest(summary), "SUMMARY_ARTIFACT_CHANGED")
    return summary


def status(out):
    out = out_path(out)
    if (out / "summary.json").exists():
        try:
            return _verify_summary(out)
        except (ValueError, OSError, KeyError, TypeError) as error:
            return {"status": "ARTIFACT_CHANGED", "reason": str(error), "authorises": []}
    if (out / "events.jsonl").exists():
        return {"status": "INTERRUPTED", "events": len(Events(out / "events.jsonl").load()),
                "authorises": []}
    return {"status": "NOT_STARTED", "authorises": []}


def _report(summary):
    lines = [f"# {summary['loop_id']}", "", f"> {summary['banner']}", "",
             f"**Question.** {summary['question']}", "",
             f"**Candidates.** {summary['candidate_count']} · "
             f"**Experiments.** {summary['executed_experiments']} · "
             f"**Stage runs.** {summary['stage_runs']} · "
             f"**Configurations inspected.** {summary['configurations_inspected']}", "",
             f"**PBO screen.** `{summary['pbo_screen']['status']}`", "",
             "| Experiment | Crucible | Whetstone | Temper |", "|---|---|---|---|"]
    for exp in summary["experiments"]:
        lines.append(f"| `{exp['id']}` | {exp.get('crucible', {}).get('classification', '—')} | "
                     f"{exp.get('whetstone', {}).get('classification', '—')} | "
                     f"{exp.get('temper', {}).get('classification', '—')} |")
    lines += ["", "## Handoff", "",
              "Whetstone out-of-sample predictions become the Temper signal after the prediction date. "
              "The signal is carried only within the declared maximum age. Temper returns feed the PBO matrix. "
              "The handoff assumes the Whetstone target is the next-period forward return; the stage result "
              "does not prove that semantics.", "",
              "## Limits", "",
              "- Synthetic or retrospective fixtures only in this run.",
              "- No provider or model call. Jev, when present, is the offline navigation baseline with no response.",
              "- No real data, training, forecast observation, order, capital or scientific authority.",
              "", f"Plan `{summary['plan_sha256']}`; approval `{summary['approval']}`.", ""]
    return "\n".join(lines)

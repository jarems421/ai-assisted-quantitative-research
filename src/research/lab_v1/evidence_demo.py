"""Reproducible synthetic demonstration: evidence, defects, dataset, experiment.

The demonstration does five things, in order:

1. Seeds the defects the evidence review names and shows each refusal code.
2. Shows three defects that are detected and reported, not silently repaired.
3. Builds and verifies one point-in-time panel and one dataset-level custody record.
4. Writes a machine-readable investigation handoff bound to that panel.
5. Runs one Lab campaign from the handoff's plan seed.

Everything is synthetic. No market claim, provider call or authority follows.
"""
from __future__ import annotations

import json
import math
import random
import time
from datetime import date, timedelta
from pathlib import Path

from src.research.spec import digest

from . import LabError, need
from . import campaign as C
from . import dataset as D
from . import evidence_plan as EP
from . import investigation as INV
from . import pit

ENTITIES = [f"E{i}" for i in range(8)]
QUALITY = {"E0": 1.0, "E1": 0.6, "E2": 0.2, "E3": -0.2, "E4": -0.6, "E5": -1.0,
           "E6": 0.4, "E7": -0.4}
START = date(2021, 1, 4)


def _weekdays(start, count):
    out, day = [], start
    while len(out) < count:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(path, value):
    return _write(path, json.dumps(value, indent=2, sort_keys=True) + "\n")


def _prices(dates, *, delist_at=None, split_at=None):
    rng = random.Random(20261210)
    lines = ["date,entity,sec_id,price,available_at,ingested_at"]
    for entity in ENTITIES:
        price = 100.0
        for index, when in enumerate(dates):
            if delist_at is not None and entity == "E6" and index > delist_at:
                break
            if split_at is not None and entity == "E2" and index == split_at:
                price = price / 2.0
            lines.append(f"{when},{entity},S{entity[1:]},{price:.8f},{when},{when}")
            price = max(price * (1.0 + 0.0035 * QUALITY[entity] + rng.gauss(0, 0.006)), 1.0)
    return "\n".join(lines) + "\n"


def _master(dates, *, broken=False):
    lines = ["entity,sec_id,symbol,valid_from,valid_to"]
    for entity in ENTITIES:
        lines.append(f"{entity},S{entity[1:]},{entity},{dates[0]},OPEN")
    if broken:
        lines.append(f"E1,S1,E1,{dates[0]},{dates[0]}")
    return "\n".join(lines) + "\n"


def _fundamentals(*, ambiguous=False, early=False):
    lines = ["entity,period_end,published_at,vintage,value"]
    for entity in ENTITIES:
        lines.append(f"{entity},2020-09-30,2020-11-14,ORIGINAL,{QUALITY[entity] * 10:.6f}")
        lines.append(f"{entity},2020-12-31,2021-02-14,ORIGINAL,{QUALITY[entity] * 10:.6f}")
    if ambiguous:
        lines.append("E0,2020-12-31,2021-02-14,RESTATED,99.000000")
    if early:
        lines.append("E0,2021-03-31,2021-01-10,RESTATED,1.000000")
    return "\n".join(lines) + "\n"


def _actions(dates):
    # A Saturday ex-date is deliberate: no price row exists, so it cannot be applied.
    missing = (START + timedelta(days=12)).isoformat()
    return f"entity,ex_date,split_ratio\nE2,{missing},2.0\n"


def _delisting(dates):
    return f"entity,delist_date,delisting_return\nE6,{dates[55]},-0.350000\n"


def _spec(inputs, *, fixture="SYNTHETIC", kind="SYNTHETIC_FIXTURE", custody=None,
          delisting="REQUIRE_RETURN", minimum_entities=2, minimum_coverage=0.5):
    value = {
        "schema": pit.SPEC_SCHEMA, "dataset_id": "SYNTH-EVID-001", "version": "001",
        "fixture": fixture,
        "source": {"kind": kind, "name": "evidence demo generator", "licence": "SYNTHETIC_ONLY",
                   "received_at": "2026-12-10"},
        "columns": {"date": "date", "entity": "entity", "sec_id": "sec_id", "price": "price",
                    "available_at": "available_at"},
        "universe": {"description": "8 synthetic entities on weekdays",
                     "survivorship": "POINT_IN_TIME"},
        "inputs": inputs,
        "policy": {"schema": pit.POLICIES[0], "decision_clock": "INGESTED_AT",
                   "delisting": delisting, "feature_lag_days": 1, "target_horizon_rows": 1,
                   "adjust_prices": True, "minimum_entities": minimum_entities,
                   "minimum_history_days": 5, "minimum_period_fraction": 0.5,
                   "minimum_coverage": minimum_coverage, "max_abs_daily_return": 0.25,
                   "maximum_extreme_returns": 2},
        "known_defects": ["Synthetic demonstration only. No market claim."],
    }
    if custody is not None:
        value["custody"] = {"record": custody}
    return value


def _attempt(root, name, inputs, **over):
    """Build one dataset into a fresh directory. Return a refusal or a manifest."""
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    for key, text in inputs.items():
        _write(folder / f"{key}.csv", text)
    spec = _spec({key: f"{key}.csv" for key in inputs}, **over)
    _write_json(folder / "spec.json", spec)
    try:
        manifest, path = pit.build(folder / "spec.json", folder / "dataset")
    except (LabError, ValueError) as error:
        return {"status": "REFUSED", "reason": str(error)}
    return {"status": "BUILT", "manifest": manifest, "path": path}


def defects(root):
    """Every seeded defect and what the system did with it."""
    dates = _weekdays(START, 70)
    base = {"prices": _prices(dates), "security_master": _master(dates),
            "fundamentals": _fundamentals()}
    rows = dates[10]
    originals = base["prices"].splitlines()
    first_row = next(line for line in originals if line.startswith(f"{rows},E0,S0,"))
    cases = [
        ("future_availability", {
            **base, "prices": base["prices"].replace(f"{rows},E0,S0,", f"{rows},E0,S0,").replace(
                f",{rows},{rows}\n", f",{dates[20]},{rows}\n", 1)},
         "FUTURE_AVAILABLE", "REFUSED"),
        ("duplicate_key", {**base, "prices": base["prices"] + first_row + "\n"},
         "DUPLICATE_KEY", "REFUSED"),
        ("conflicting_duplicate",
         {**base, "prices": base["prices"] + f"{rows},E0,S0,101.0,{rows},{rows}\n"},
         "CONFLICTING_DUPLICATE_KEY", "REFUSED"),
        ("link_window", {**base, "prices": base["prices"].replace(
            f"{rows},E1,S1,", f"{rows},E1,S9,").replace(
            f"{rows},E1,S1,100", f"{rows},E1,S9,100"), "security_master": _master(dates)},
         "ENTITY_LINK_WINDOW", "REFUSED"),
        ("price_after_delisting",
         {**base, "delistings": _delisting(dates)}, "PRICE_AFTER_DELISTING", "REFUSED"),
        ("ambiguous_vintage", {**base, "fundamentals": _fundamentals(ambiguous=True)},
         "AMBIGUOUS_VINTAGE", "REFUSED"),
        ("published_before_period_end", {**base, "fundamentals": _fundamentals(early=True)},
         "PUBLISHED_BEFORE_PERIOD_END", "REFUSED"),
        ("licensed_without_custody", {**base, "security_master": _master(dates)},
         "LICENSED_VENDOR_CUSTODY_RECORD", "REFUSED", {"fixture": "LICENSED",
                                                      "kind": "LICENSED_VENDOR"}),
        ("missing_price", {**base, "prices": base["prices"].replace(
            f"{dates[5]},E7,S7,", f"{dates[5]},E7,S7,,").replace(
            f"{dates[5]},E7,S7,,{dates[5]}", f"{dates[5]},E7,S7,,{dates[5]}")}, "not numeric",
         "REFUSED"),
        ("action_date_missing", {**base, "corporate_actions": _actions(dates)}, "CORPORATE_ACTIONS",
         "DETECTED"),
        ("delisting_without_return", {**base, "prices": _prices(dates, delist_at=55)},
         "DELISTING_COVERAGE", "DETECTED"),
        ("insufficient_coverage",
         {"prices": "\n".join(_prices(dates).splitlines()[:40]) + "\n",
          "security_master": _master(dates), "fundamentals": _fundamentals()},
         "ENTITY_COVERAGE", "DETECTED"),
    ]
    results = []
    for index, case in enumerate(cases):
        name, inputs, expected, kind = case[0], case[1], case[2], case[3]
        over = case[4] if len(case) > 4 else {}
        outcome = _attempt(root, f"defect-{index:02d}-{name}", inputs, **over)
        if kind == "REFUSED":
            observed = outcome.get("reason", "")
            ok = outcome["status"] == "REFUSED" and expected in observed
        else:
            ok = outcome["status"] == "BUILT"
            observed = (outcome.get("manifest", {}).get("quality_status", "")
                        if ok else outcome.get("reason", ""))
            gates = {}
            if ok:
                quality = json.loads((Path(outcome["path"]).parent / "quality.json").read_text())
                gates = {gate["id"]: gate["status"] for gate in quality["gates"]}
                ok = gates.get(expected) == "FAIL"
        results.append({"id": name, "expected": expected, "expected_action": kind,
                        "observed": observed[:200], "ok": bool(ok),
                        "quality_status": outcome.get("manifest", {}).get("quality_status")})
    return results


def _custody(root):
    from src.research.quarry_v1 import dataset_custody as DC
    spec = {
        "dataset_id": "SYNTH-EVID-001", "version": "001",
        "vendor": {"name": "Synthetic Vendor", "product": "Synthetic US daily panel",
                   "delivery": "PUBLIC_FILE"},
        "licence": {"name": "Synthetic fixture licence", "access": "PUBLIC_DOWNLOAD",
                    "use": "RESEARCH_NON_COMMERCIAL",
                    "redistribution": "PERMITTED_WITH_ATTRIBUTION", "users": "PUBLIC",
                    "terms_url": "https://example.invalid/terms", "terms_checked_at": "2026-12-10",
                    "terms_sha256": "UNKNOWN"},
        "coverage": {"start": "2021-01-04", "end": "2021-04-09", "frequency": "DAILY",
                     "entities": 8, "delisted_included": True,
                     "point_in_time": "VENDOR_SNAPSHOT",
                     "revision_policy": "Synthetic fixture: one vintage per period."},
        "receipt": {"received_at": "2026-12-10T09:00:00+00:00", "bytes": 1024,
                    "sha256": "0" * 63 + "1", "extract_name": "synthetic.csv"},
        "limitations": ["Synthetic fixture. Population completeness is not established."],
    }
    path = root / "custody-spec.json"
    _write_json(path, spec)
    return DC.build(path, root / "licensed-custody.json")


def _campaign_specs(root, panel):
    folds = []
    for train_end, test_start, test_end in (("2021-01-29", "2021-02-01", "2021-02-12"),
                                           ("2021-02-12", "2021-02-15", "2021-02-26")):
        folds.append({"train_start": "2021-01-04", "train_end": train_end,
                      "test_start": test_start, "test_end": test_end})
    raw = Path(panel).read_bytes()
    bound = {"path": str(Path(panel).resolve()), "format": "CSV",
             "sha256": __import__("hashlib").sha256(raw).hexdigest()}
    note = "Synthetic evidence demonstration. Not evidence about any real relationship."
    crucible = {
        "schema": "CRUCIBLE_INVESTIGATION_SPEC_V001", "investigation_id": "INV-EVID-001",
        "fixture": "SYNTHETIC", "question": "Is the as-of synthetic feature associated with the next-day target?",
        "mode": "EXPLORATORY", "design": "CROSS_SECTIONAL",
        "hypothesis": {"direction": "POSITIVE", "statement": "The coefficient on signal is positive.",
                       "falsifier": "The coefficient is zero or negative."},
        "dataset": bound,
        "sample": {"start": None, "end": None, "min_observations": 100, "filters": [],
                   "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None}},
        "variables": {"outcome": "target", "predictors": ["signal"], "primary": "signal",
                      "controls": [], "cluster": None, "time": None, "entity": None},
        "model": {"estimator": "OLS", "intercept": True, "standardize": False},
        "inference": {"covariance": "HC3", "hac_lags": None, "alpha": 0.05,
                      "correction": "NONE", "family": ["signal"]},
        "missing": "COMPLETE_CASE", "placebo": None, "power": None, "notes": note,
    }
    whetstone = {
        "schema": "WHETSTONE_EVALUATION_SPEC_V001", "evaluation_id": "WHT-EVID-001",
        "fixture": "SYNTHETIC", "question": "Does the as-of feature predict the next-row target out of sample?",
        "dataset": bound,
        "variables": {"time": "date", "entity": "entity", "target": "target", "features": ["signal"]},
        "sample": {"min_train_rows": 60, "min_test_rows": 20},
        "validation": {"folds": folds, "embargo_days": 1, "target_horizon_days": 1},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.01, "minimum_skill": 0.0,
                    "baseline": "TRAIN_MEAN", "ic_inference": {"method": "HAC", "lags": 3}},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        "notes": note,
    }
    temper = {
        "schema": "TEMPER_BACKTEST_SPEC_V001", "backtest_id": "TMP-EVID-001",
        "fixture": "SYNTHETIC", "question": "Does the as-of feature survive a simple cost model?",
        "dataset": bound,
        "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
        "sample": {"start": None, "end": None, "min_entities": 4, "min_dates": 12},
        "portfolio": {"side": "LONG_SHORT", "quantile": 0.25, "gross": 1.0, "rebalance_days": 1,
                      "weighting": "EQUAL", "volatility_lookback": None, "hold_mode": "DRIFT"},
        "costs": {"commission_bps": 0.5, "slippage_bps": 0.5, "short_borrow_bps_per_year": 50.0},
        "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
        "notes": note,
    }
    for name, value in (("crucible", crucible), ("whetstone", whetstone), ("temper", temper)):
        _write_json(root / "specs" / f"{name}.json", value)
    return {name: f"specs/{name}.json" for name in ("crucible", "whetstone", "temper")}


def clean(root):
    """Build the clean panel, custody record, slices, handoff and campaign."""
    dates = _weekdays(START, 90)
    inputs = {"prices": _prices(dates), "security_master": _master(dates),
              "fundamentals": _fundamentals()}
    built = _attempt(root, "panel", inputs)
    need(built["status"] == "BUILT", f"DEMO_PANEL:{built.get('reason')}")
    manifest_path = built["path"]
    selection, selection_path = D.slice_panel(manifest_path, dates[0], dates[49], root / "selection")
    confirmation, confirmation_path = D.slice_panel(manifest_path, dates[55], dates[84],
                                                    root / "confirmation")
    custody = _custody(root)
    custody_dataset = _attempt(root, "licensed", inputs, fixture="LICENSED",
                               kind="LICENSED_VENDOR", custody="../licensed-custody.json")
    specs = _campaign_specs(root, selection_path.parent / selection["panel"])
    request = {
        "schema": INV.REQUEST_SCHEMA, "investigation_id": "INV-EVID-001", "fixture": "SYNTHETIC",
        "hypothesis": {"hypothesis_id": "HYP-EVID-001", "mechanism": "Synthetic as-of quality persists",
                       "predictor": "as-of fundamental value", "outcome": "next-row adjusted return"},
        "claim": {"claim_id": "CLM-EVID-001", "type": "REGISTERED_PANEL",
                  "statement": "A higher as-of feature predicts a higher next-row return.",
                  "falsifier": "The association is zero or negative out of sample.",
                  "units": "return per 1.0 feature unit", "population": "8 synthetic entities",
                  "join": "entity and date inside the panel", "timing": "feature published at least one day before"},
        "measurement": {"predictor": {"field": "signal", "units": "index points", "direction": "POSITIVE"},
                        "outcome": {"field": "target", "units": "simple return", "horizon_rows": 1},
                        "expected_n": 300, "cheapest_weakening_check": "Rank IC on the synthetic noise feature"},
        "evidence": [
            {"id": "E-PRICE", "role": "PREDICTOR", "kind": "DATASET", "status": "AVAILABLE",
             "source": "Synthetic panel, adjusted close"},
            {"id": "E-FUND", "role": "PREDICTOR", "kind": "DATASET", "status": "AVAILABLE",
             "source": "Synthetic as-of fundamentals"},
            {"id": "E-OUT", "role": "OUTCOME", "kind": "DATASET", "status": "AVAILABLE",
             "source": "Synthetic next-row return"},
        ],
        "dataset": {"manifest": str(selection_path), "role": "SELECTION"},
        "review": {"mode": "EXPLORATORY"},
        "specs": specs,
    }
    request_path = _write_json(root / "investigation-request.json", request)
    handoff, handoff_path = INV.build(request_path, root / "handoff")
    campaign = {
        "schema": "LAB_CAMPAIGN_V002", "campaign_id": "EVID-DEMO-001", "fixture": "SYNTHETIC",
        "question": "Can a verified point-in-time panel run the full Lab chain once?",
        "dataset": {"manifest": str(selection_path.relative_to(root)).replace("\\", "/"),
                    "sha256": selection["sha256"]},
        "experiments": [{
            "id": "INV-EVID-001", "hypothesis_id": "HYP-EVID-001", "family": "REGISTERED_PANEL",
            "comparison_family": "AS_OF-RIDGE-EW025",
            "review_tier": "STANDARD", "tags": ["synthetic", "point-in-time"],
            "hypothesis": {"mechanism": "Synthetic as-of quality persists",
                           "predictor": "as-of fundamental value",
                           "outcome": "next-row adjusted return"},
            "specs": specs,
        }],
        "rules": {"max_experiments": 1, "max_stage_runs": 12,
                  "cost_multipliers": [1.0, 2.0], "maximum_pbo": 0.5, "max_signal_age_days": 5,
                  "confirmation": {"enabled": True,
                                   "manifest": str(confirmation_path.relative_to(root)).replace("\\", "/")}},
    }
    campaign_path = _write_json(root / "campaign.json", campaign)
    checked = C.check(campaign_path)
    summary = C.run(campaign_path, root / "run", "SYNTHETIC_FIXTURE", checked["plan_sha256"])
    return {
        "dataset": {"dataset_id": built["manifest"]["dataset_id"],
                    "sha256": built["manifest"]["sha256"],
                    "quality_status": built["manifest"]["quality_status"],
                    "rows": built["manifest"]["rows"],
                    "entities": built["manifest"]["entities"],
                    "vintages": built["manifest"]["vintages"],
                    "inputs": built["manifest"]["inputs"]},
        "licensed_dataset": {"status": custody_dataset["status"],
                             "quality_status": custody_dataset.get("manifest", {}).get("quality_status")},
        "custody": {"custody_id": custody["custody_id"], "usable": custody["usable"]},
        "selection": selection["range"], "confirmation": confirmation["range"],
        "handoff": {"readiness": handoff["readiness"], "path": str(handoff_path),
                    "fingerprint": handoff["hypothesis"]["fingerprint"],
                    "tier": handoff["review"]["mode"],
                    "human_review_required": handoff["measurement_review"]["human_review_required"],
                    "measurement_review": handoff["measurement_review"]["requirement"]},
        "campaign": {"plan": checked["plan_sha256"], "status": summary["status"],
                     "configurations": summary["ledger"]["configurations"],
                     "experiments": [(row["id"], row["status"], row["candidate"])
                                     for row in summary["experiments"]],
                     "confirmation": (summary["confirmation"] or {}).get("status", "NOT_RUN"),
                     "pbo": summary["pbo"]["screen"]},
    }


def run(out):
    """Run the whole demonstration and write one report."""
    started = time.perf_counter()
    root = Path(out)
    need(not root.exists(), "DEMO_OUTPUT_EXISTS")
    root.mkdir(parents=True)
    matrix = defects(root / "defects")
    pipeline = clean(root / "pipeline")
    plan_request = _write_json(root / "source-request.json", {
        "schema": "EVIDENCE_SOURCE_REQUEST_V001", "request_id": "EVID-DEMO-SOURCES",
        "requirements": [
            {"schema": EP.REQUIREMENT_SCHEMA, "id": "R-PRICE", "role": "PRICE",
             "features": ["TOTAL_RETURN_PRICE"], "geography": "US",
             "start": "1998-01-01", "frequency": "DAILY", "delisted_required": True,
             "point_in_time_required": False, "maximum_access": "PERSONAL"},
            {"schema": EP.REQUIREMENT_SCHEMA, "id": "R-DELIST-RETURN", "role": "OUTCOME",
             "features": ["DELISTING_RETURN"], "geography": "US",
             "start": "1998-01-01", "frequency": "DAILY", "delisted_required": True,
             "point_in_time_required": False, "maximum_access": "PERSONAL"},
            {"schema": EP.REQUIREMENT_SCHEMA, "id": "R-FUND", "role": "PREDICTOR",
             "features": ["FUNDAMENTALS", "RESTATEMENT_VINTAGES"], "geography": "US",
             "start": "1998-01-01", "frequency": "QUARTERLY", "delisted_required": True,
             "point_in_time_required": True, "maximum_access": "PERSONAL"},
            {"schema": EP.REQUIREMENT_SCHEMA, "id": "R-UK", "role": "CONTEXT",
             "features": ["REGULATORY_ANNOUNCEMENTS"], "geography": "UK",
             "start": "2010-01-01", "frequency": "IRREGULAR", "delisted_required": False,
             "point_in_time_required": False, "maximum_access": "PUBLIC"},
        ],
    })
    plan = EP.plan(plan_request, Path(__file__).resolve().parents[3] /
                   "config" / "evidence_sources_v001.json", root / "source-plan.json")
    report = {
        "status": "DEMO_COMPLETE" if all(row["ok"] for row in matrix) else "DEMO_INCOMPLETE",
        "fixture": "SYNTHETIC",
        "defects": matrix,
        "defects_detected": sum(1 for row in matrix if row["ok"]),
        "defects_total": len(matrix),
        "pipeline": pipeline,
        "source_plan": {"matched": plan["matched"], "unmatched": plan["unmatched"],
                        "primary": plan["primary"]},
        "measured": {
            "machine_scope": "Whole demonstration on this machine. One run, not a benchmark.",
            "wall_seconds": round(time.perf_counter() - started, 3),
            "defect_fixtures": len(matrix),
            "dataset_versions": 1,
            "dataset_rows": pipeline["dataset"]["rows"],
            "dataset_entities": pipeline["dataset"]["entities"],
            "dataset_vintages": pipeline["dataset"]["vintages"],
            "stage_specs_bound": 3,
            "confirmation_runs": 1 if pipeline["campaign"]["confirmation"] != "NOT_RUN" else 0,
            "human_review_required": pipeline["handoff"]["human_review_required"],
        },
        "authorises": [],
    }
    _write_json(root / "report.json", report)
    _write(root / "report.md", _markdown(report))
    return report


def _markdown(report):
    lines = ["# Evidence-to-experiment demonstration", "",
             f"**{report['status']}**. Synthetic fixture only. No market claim, no authority.", "",
             f"Defects detected: {report['defects_detected']} of {report['defects_total']}", "",
             "| Defect | Expected | Action | Observed | OK |", "| --- | --- | --- | --- | --- |"]
    for row in report["defects"]:
        lines.append(f"| {row['id']} | {row['expected']} | {row['expected_action']} | "
                     f"{row['observed'][:60]} | {'yes' if row['ok'] else 'NO'} |")
    pipe = report["pipeline"]
    lines += ["", "## Clean pipeline", "",
              f"- Dataset: {pipe['dataset']['dataset_id']} `{pipe['dataset']['sha256']}`",
              f"- Rows: {pipe['dataset']['rows']}, quality: {pipe['dataset']['quality_status']}",
              f"- Licensed dataset: {pipe['licensed_dataset']['status']} "
              f"({pipe['licensed_dataset']['quality_status']})",
              f"- Custody: {pipe['custody']['custody_id']}, usable: {pipe['custody']['usable']}",
              f"- Handoff: {pipe['handoff']['readiness']}, tier {pipe['handoff']['tier']}, "
              f"{pipe['handoff']['measurement_review']}",
              f"- Campaign: {pipe['campaign']['status']}, "
              f"{pipe['campaign']['configurations']} configurations, "
              f"confirmation {pipe['campaign']['confirmation']}",
              "", "## Source plan", "",
              f"- Requirements matched: {report['source_plan']['matched']}",
              f"- Unmatched: {report['source_plan']['unmatched']}",
              f"- Primary: {report['source_plan']['primary']}",
              "", "## Measured (synthetic)", "",
              f"- Wall time: {report['measured']['wall_seconds']} s on this machine (one run, not a benchmark)",
              f"- Dataset: {report['measured']['dataset_versions']} version, "
              f"{report['measured']['dataset_rows']} rows, {report['measured']['dataset_entities']} entities, "
              f"{report['measured']['dataset_vintages']} vintages",
              f"- Reuse: {report['measured']['stage_specs_bound']} stage specs and "
              f"{report['measured']['confirmation_runs']} confirmation run bound to the same version",
              f"- Human review required by the measurement profile: "
              f"{report['measured']['human_review_required']}",
              "", "A candidate source is not evidence. Institutional eligibility is the owner's question."]
    return "\n".join(lines) + "\n"

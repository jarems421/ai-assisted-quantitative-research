"""Freeze, execute and reproduce one Temper backtest."""
from __future__ import annotations

import hashlib
import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1.runtime import platform_label
from src.research.spec import canonical, digest
from . import BANNER, PLAN_SCHEMA, RESULT_SCHEMA
from . import contract as C
from . import engine as E


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            C.need(key not in out, "JSON_DUPLICATE_KEY")
            out[key] = value
        return out
    try:
        return json.loads(raw, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(C.TemperError("JSON_NONFINITE")))
    except json.JSONDecodeError as error:
        raise C.TemperError("JSON_INVALID") from error


def read_json(path):
    p = Path(path)
    C.need(p.is_file(), f"FILE_MISSING:{p.name}")
    C.need(not p.is_symlink(), "LINK_REFUSED")
    return _strict_json(p.read_bytes())


def _out(value):
    p = Path(value).absolute()
    for part in (p, *p.parents):
        C.need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()), "OUTPUT_LINK_REFUSED")
    C.need(not any(x.lower() in {".git", ".env", ".ssh", ".aws"} for x in p.parts), "OUTPUT_PRIVATE_PATH")
    return p


def _write_once(path, value):
    path = Path(path)
    raw = canonical(value) + b"\n"
    if path.exists():
        C.need(path.read_bytes() == raw, f"FILE_EXISTS_DIFFERENT:{path.name}")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return path


def _write_text_once(path, value):
    path = Path(path)
    raw = value.encode("utf-8")
    if path.exists():
        C.need(path.read_bytes() == raw, f"FILE_EXISTS_DIFFERENT:{path.name}")
        return path
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return path


def plan(spec_path, out, owner):
    spec_path, out = Path(spec_path), _out(out)
    spec = read_json(spec_path)
    C.validate_spec(spec)
    dataset = C.dataset_path(spec, spec_path)
    raw = dataset.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    C.need(sha == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    body = {
        "schema": PLAN_SCHEMA, "spec": spec, "spec_sha256": digest(spec),
        "dataset": {"path": str(dataset), "sha256": sha, "bytes": len(raw)},
        "owner": C.text(owner, "OWNER", limit=200), "created_at_utc": _now(), "authorises": [],
    }
    C.validate_plan(body)
    target = out / "plan.json"
    if target.exists():
        old = read_json(target)
        C.validate_plan(old)
        C.need(old["spec_sha256"] == body["spec_sha256"] and old["dataset"]["sha256"] == sha
               and old["dataset"]["path"] == body["dataset"]["path"] and old["owner"] == body["owner"],
               "PLAN_EXISTS_DIFFERENT")
        return old, target
    _write_once(target, body)
    return body, target


def _software():
    import numpy
    import scipy
    return {"engine_version": "TEMPER_V003", "gate_version": "LAB_GATES_V004",
            "python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__,
            "platform": platform_label()}


def _limitations(spec, analysis):
    execution = analysis.get("execution") or {}
    stress = analysis.get("cost_sensitivity") or {}
    out = ["A backtest is a historical simulation, not a forecast or an investable result."]
    if execution.get("declared"):
        out.append(f"The signal is traded {execution.get('signal_lag_dates')} panel date(s) "
                   "after it is observed.")
    else:
        out.append("The execution lag is not declared. The historical same-close convention is "
                   "used and the result cannot be treated as net performance.")
    out.append(f"Return basis: {analysis.get('return_basis')}. PRICE_ONLY excludes distributions; "
               "TOTAL_RETURN relies on the supplied adjusted-price column.")
    out.append(f"Cost basis: {analysis.get('cost_basis')}. The constant cost is declared, not "
               "calibrated to actual executions.")
    out.append("Delisting returns are applied only from a declared terminal return; a held name "
               "without one refuses the run.")
    if stress.get("break_even_multiplier") is not None:
        out.append(f"Break-even cost multiplier: {stress['break_even_multiplier']:.4g}.")
    if stress.get("cost_sensitive"):
        out.append("The strategy is profitable at 1x cost but not at the 2x gate; it is not "
                   "eligible for selection.")
    out.append("Capacity remains UNKNOWN: no volume, participation or borrow-locate input is "
               "declared.")
    out.append("The deflated Sharpe ratio is an approximation; PBO is not computed.")
    out.append("No investment or downstream action is authorised.")
    if spec["fixture"] == "SYNTHETIC":
        out.append("The dataset is synthetic; no market claim follows.")
    if spec["fixture"] == "RETROSPECTIVE":
        out.append("The dataset is retrospective; selection and historical availability are not certified.")
    if spec["evaluation"]["trials"] > 1:
        out.append(f"The declared trial count is {spec['evaluation']['trials']}; it must include every configuration actually inspected.")
    return out


def run_plan(plan_path, out=None):
    plan_path = Path(plan_path)
    frozen = read_json(plan_path)
    C.validate_plan(frozen)
    root = _out(out or plan_path.parent)
    target = root / "result.json"
    C.need(not target.exists(), "RESULT_EXISTS: use verify; results are never overwritten")
    spec = frozen["spec"]
    dataset = Path(frozen["dataset"]["path"])
    raw = dataset.read_bytes()
    C.need(hashlib.sha256(raw).hexdigest() == frozen["dataset"]["sha256"], "DATASET_CHANGED_SINCE_PLAN")
    analysis = E.backtest(spec, dataset)
    body = {
        "schema": RESULT_SCHEMA, "banner": BANNER, "backtest_id": spec["backtest_id"],
        "fixture": spec["fixture"], "question": spec["question"], "plan_sha256": digest(frozen),
        "spec_sha256": frozen["spec_sha256"],
        "dataset": {"sha256": frozen["dataset"]["sha256"], "bytes": frozen["dataset"]["bytes"]},
        "analysis": analysis, "classification": analysis["classification"],
        "claim_scope": "NET_HISTORICAL_PERFORMANCE_NO_FORECAST",
        "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY", "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                              "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[spec["fixture"]],
        "limitations": _limitations(spec, analysis), "software": _software(), "authorises": [],
    }
    body["result_sha256"] = digest(body)
    body["derived_at_utc"] = _now()
    _write_once(target, body)
    _write_text_once(root / "result.md", markdown(body))
    return body, target


def _execute_for_verify(frozen):
    spec = frozen["spec"]
    analysis = E.backtest(spec, Path(frozen["dataset"]["path"]))
    body = {
        "schema": RESULT_SCHEMA, "banner": BANNER, "backtest_id": spec["backtest_id"],
        "fixture": spec["fixture"], "question": spec["question"], "plan_sha256": digest(frozen),
        "spec_sha256": frozen["spec_sha256"],
        "dataset": {"sha256": frozen["dataset"]["sha256"], "bytes": frozen["dataset"]["bytes"]},
        "analysis": analysis, "classification": analysis["classification"],
        "claim_scope": "NET_HISTORICAL_PERFORMANCE_NO_FORECAST",
        "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY", "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                              "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[spec["fixture"]],
        "limitations": _limitations(spec, analysis), "software": _software(), "authorises": [],
    }
    body["result_sha256"] = digest(body)
    return body, None


def verify(result_path, *, rerun=False, plan_path=None):
    result_path = Path(result_path)
    result = read_json(result_path)
    C.validate_result(result)
    if not rerun:
        return {"status": "VERIFIED", "result_sha256": result["result_sha256"], "rerun": False,
                "classification": result["classification"], "authorises": []}
    plan_path = Path(plan_path) if plan_path else result_path.parent / "plan.json"
    frozen = read_json(plan_path)
    C.validate_plan(frozen)
    C.need(digest(frozen) == result["plan_sha256"], "PLAN_CHANGED")
    fresh, _ = _execute_for_verify(frozen)
    C.need(fresh["result_sha256"] == result["result_sha256"], "REPRODUCTION_MISMATCH")
    return {"status": "REPRODUCED", "result_sha256": result["result_sha256"], "rerun": True,
            "classification": result["classification"], "authorises": []}


def _fmt(value, digits=4):
    if value is None:
        return "—"
    return f"{value:.{digits}g}" if isinstance(value, float) else str(value)


def markdown(result):
    a, m = result["analysis"], result["analysis"]["metrics"]
    out = [f"# {result['backtest_id']}", "", f"> {result['banner']}", "",
           f"**Question.** {result['question']}", "",
           f"**Classification.** `{result['classification']}`  ",
           f"**Evidential status.** `{result['evidential_status']}`  ",
           f"**Fixture.** `{result['fixture']}`  ",
           f"**Execution lag.** `{m['execution']['signal_lag_dates']}` panel dates "
           f"({'declared' if m['execution']['declared'] else 'legacy same-close'})  ",
           f"**Return basis.** `{m['return_basis']}`  ",
           f"**Cost basis.** `{m['cost_basis']}`  ",
           f"**Break-even cost multiplier.** {_fmt(m['cost_sensitivity']['break_even_multiplier'])}  ",
           f"**Net return at 2x cost.** {_fmt(m['cost_sensitivity']['multipliers']['2'])}", "",
           "| Metric | Value |", "|---|---:|",
           f"| Total net return | {_fmt(m['total_return'])} |",
           f"| CAGR | {_fmt(m['cagr'])} |",
           f"| Annualised volatility | {_fmt(m['annualized_volatility'])} |",
           f"| Sharpe | {_fmt(m['sharpe'])} |",
           f"| Sortino | {_fmt(m['sortino'])} |",
           f"| Maximum drawdown | {_fmt(m['max_drawdown'])} |",
           f"| Hit rate | {_fmt(m['hit_rate'])} |",
           f"| Deflated Sharpe | {_fmt(m['deflated_sharpe']['dsr'])} |",
           f"| Side-aware reference | {m['benchmark'].get('side_aware', {}).get('kind', '—')} |",
           "", f"Days {m['days']}; rebalances {a['rebalances']}; mean turnover {_fmt(m['turnover_per_rebalance'])}; "
               f"mean gross exposure {_fmt(m['gross_exposure_mean'])}.", "",
           "## Limitations", ""] + [f"- {x}" for x in result["limitations"]] + [
           "", f"Plan `{result['plan_sha256']}`; dataset `{result['dataset']['sha256']}`; result `{result['result_sha256']}`.", "",
           "No forecast, investment advice or downstream authority is granted.", ""]
    return "\n".join(out)

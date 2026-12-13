"""Freeze, execute and reproduce one Whetstone evaluation."""
from __future__ import annotations

import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1.runtime import platform_label
from src.research.spec import canonical, digest
from . import BANNER, PLAN_SCHEMA, RESULT_SCHEMA, SPEC_SCHEMA_V002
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
                          parse_constant=lambda _: (_ for _ in ()).throw(C.WhetstoneError("JSON_NONFINITE")))
    except json.JSONDecodeError as error:
        raise C.WhetstoneError("JSON_INVALID") from error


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


def _evaluate(spec, dataset):
    """A V002 spec opts into the row-clock engine; V001 stays byte-compatible."""
    if spec.get("schema") == SPEC_SCHEMA_V002:
        from . import engine_v2
        return engine_v2.evaluate(spec, dataset)
    return E.evaluate(spec, dataset)


def plan(spec_path, out, owner):
    spec_path, out = Path(spec_path), _out(out)
    spec = read_json(spec_path)
    C.validate_spec(spec)
    dataset = C.dataset_path(spec, spec_path)
    raw = dataset.read_bytes()
    import hashlib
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
    import sklearn
    import statsmodels
    # V004 uses a declared per_fold vector verbatim and records the comparator
    # basis. A V003 run with a per_fold vector silently used the global params.
    return {"engine_version": "WHETSTONE_V004", "gate_version": "LAB_GATES_V005",
            "python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__,
            "statsmodels": statsmodels.__version__, "scikit_learn": sklearn.__version__,
            "platform": platform_label()}


def _limitations(spec, analysis):
    out = ["This is out-of-sample predictive association, not a causal effect or a tradable return.",
           "No portfolio, transaction cost, turnover, capacity or execution model is applied.",
           "No investment or downstream action is authorised."]
    if spec["fixture"] == "SYNTHETIC":
        out.append("The dataset is synthetic; no real-world predictive claim follows.")
    if spec["fixture"] == "RETROSPECTIVE":
        out.append("The dataset is retrospective; historical availability and selection are not certified.")
    minimum = analysis["metrics"].get("ic_periods_minimum")
    if spec.get("schema") == SPEC_SCHEMA_V002:
        if minimum and analysis["metrics"]["ic_periods"] < minimum:
            out.append(f"Fewer than {minimum} test periods; the rank-IC inference is unresolved.")
    elif analysis["metrics"]["ic_periods"] < 24:
        out.append("Fewer than ten test periods; the rank-IC inference is unstable.")
    if spec["model"]["primary"] in {"RANDOM_FOREST", "GRADIENT_BOOSTING"}:
        out.append("Tree importance is not a causal attribution and can be unstable across folds.")
    out.append("Rank IC treats entities within a date as comparable; the cross-section must be meaningful.")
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
    import hashlib
    C.need(hashlib.sha256(raw).hexdigest() == frozen["dataset"]["sha256"], "DATASET_CHANGED_SINCE_PLAN")
    analysis = _evaluate(spec, dataset)
    body = {
        "schema": RESULT_SCHEMA, "banner": BANNER, "evaluation_id": spec["evaluation_id"],
        "fixture": spec["fixture"], "question": spec["question"], "plan_sha256": digest(frozen),
        "spec_sha256": frozen["spec_sha256"],
        "dataset": {"sha256": frozen["dataset"]["sha256"], "bytes": frozen["dataset"]["bytes"]},
        "analysis": analysis, "classification": analysis["classification"],
        "claim_scope": "PREDICTIVE_ASSOCIATION_ONLY_NO_TRADING_CLAIM",
        "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY", "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                              "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[spec["fixture"]],
        "limitations": _limitations(spec, analysis), "software": _software(), "authorises": [],
    }
    body["result_sha256"] = digest(body)
    body["derived_at_utc"] = _now()
    _write_once(target, body)
    _write_text_once(root / "result.md", markdown(body))
    return body, target


def _execute_for_verify(frozen, dataset):
    spec = frozen["spec"]
    analysis = _evaluate(spec, dataset)
    body = {
        "schema": RESULT_SCHEMA, "banner": BANNER, "evaluation_id": spec["evaluation_id"],
        "fixture": spec["fixture"], "question": spec["question"], "plan_sha256": digest(frozen),
        "spec_sha256": frozen["spec_sha256"],
        "dataset": {"sha256": frozen["dataset"]["sha256"], "bytes": frozen["dataset"]["bytes"]},
        "analysis": analysis, "classification": analysis["classification"],
        "claim_scope": "PREDICTIVE_ASSOCIATION_ONLY_NO_TRADING_CLAIM",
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
    # V004 changed the meaning of a per-fold vector and the recorded comparator
    # basis. A V003 result is byte-checkable, but a rerun under V004 would not be
    # the declared analysis. Refuse the rerun by name instead of reporting a
    # reproduction mismatch.
    stored_engine = (result.get("software") or {}).get("engine_version")
    C.need(stored_engine == _software()["engine_version"], "ENGINE_VERSION_CHANGED")
    plan_path = Path(plan_path) if plan_path else result_path.parent / "plan.json"
    frozen = read_json(plan_path)
    C.validate_plan(frozen)
    C.need(digest(frozen) == result["plan_sha256"], "PLAN_CHANGED")
    fresh, _ = _execute_for_verify(frozen, Path(frozen["dataset"]["path"]))
    C.need(fresh["result_sha256"] == result["result_sha256"], "REPRODUCTION_MISMATCH")
    return {"status": "REPRODUCED", "result_sha256": result["result_sha256"], "rerun": True,
            "classification": result["classification"], "authorises": []}


def _fmt(value, digits=4):
    if value is None:
        return "—"
    return f"{value:.{digits}g}" if isinstance(value, float) else str(value)


def markdown(result):
    a = result["analysis"]
    m = a["metrics"]
    out = [f"# {result['evaluation_id']}", "", f"> {result['banner']}", "",
           f"**Question.** {result['question']}", "",
           f"**Classification.** `{result['classification']}`  ",
           f"**Evidential status.** `{result['evidential_status']}`  ",
           f"**Fixture.** `{result['fixture']}` · **Model.** `{a['model']['name']}`", "",
           "| Fold | Train rows | Test rows | Test window | RMSE | Baseline RMSE | Rank IC periods |",
           "|---:|---:|---:|---|---:|---:|---:|"]
    for f in a["folds"]:
        out.append(f"| {f['fold']} | {f['train_rows']} | {f['test_rows']} | {f['test_start']} to {f['test_end']} | "
                   f"{_fmt(f['rmse'])} | {_fmt(f['baseline_rmse'])} | {f['periods']} |")
    out += ["", f"Mean rank IC {_fmt(m['mean_rank_ic'])} over {m['ic_periods']} periods; "
                f"t = {_fmt(m['ic_t_stat'])}; 95% bootstrap CI {m['ic_ci_95']}.", "",
            f"Pooled RMSE {_fmt(m['rmse'])} versus baseline {_fmt(m['baseline_rmse'])}; "
            f"skill {_fmt(m['skill_vs_baseline'])}.", "",
            "## Feature importance", "", "| Feature | Value |", "|---|---:|"]
    for row in a["feature_importance"]["rows"][:15]:
        out.append(f"| `{row['feature']}` | {_fmt(row['value'])} |")
    out += ["", "## Limitations", ""] + [f"- {x}" for x in result["limitations"]] + [
        "", f"Plan `{result['plan_sha256']}`; dataset `{result['dataset']['sha256']}`; result `{result['result_sha256']}`.", "",
        "No portfolio, cost, trading or downstream authority is granted.", ""]
    return "\n".join(out)

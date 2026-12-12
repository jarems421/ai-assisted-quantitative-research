"""Freeze, execute, retain and reproduce one investigation.

Write-once files are the unit of authority. A plan binds the exact spec and
dataset bytes. A result binds that plan and the exact analysis body. There is
no overwrite, resume or silent replacement path.
"""
from __future__ import annotations

import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1.runtime import platform_label
from src.research.spec import canonical, digest
from . import BANNER, PLAN_SCHEMA, RESULT_SCHEMA, SPEC_SCHEMA
from . import contract as C
from . import data as D
from . import estimators as E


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
                          parse_constant=lambda _: (_ for _ in ()).throw(C.CrucibleError("JSON_NONFINITE")))
    except json.JSONDecodeError as error:
        raise C.CrucibleError("JSON_INVALID") from error


def read_json(path):
    p = Path(path)
    C.need(p.is_file(), f"FILE_MISSING:{p.name}")
    C.need(not p.is_symlink(), "LINK_REFUSED")
    return _strict_json(p.read_bytes())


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


def _write_text_once(path, text):
    path = Path(path)
    raw = text.encode("utf-8")
    if path.exists():
        C.need(path.read_bytes() == raw, f"FILE_EXISTS_DIFFERENT:{path.name}")
        return path
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return path


def _out(value):
    p = Path(value).absolute()
    for part in (p, *p.parents):
        C.need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()), "OUTPUT_LINK_REFUSED")
    C.need(not any(x.lower() in {".git", ".env", ".ssh", ".aws"} for x in p.parts), "OUTPUT_PRIVATE_PATH")
    return p


def _dataset(spec, spec_path):
    p = C.dataset_path(spec, spec_path)
    _, raw = D.read_bytes(p)
    C.need(D.sha256(raw) == spec["dataset"]["sha256"], "DATASET_HASH_MISMATCH")
    return p, raw


def plan(spec_path, out, owner):
    """Validate, hash and freeze. Repeating an identical plan is a no-op; any drift refuses."""
    spec_path, out = Path(spec_path), _out(out)
    spec = read_json(spec_path)
    C.validate_spec(spec)
    dataset, raw = _dataset(spec, spec_path)
    body = {
        "schema": PLAN_SCHEMA,
        "spec": spec,
        "spec_sha256": digest(spec),
        "dataset": {"path": str(dataset), "sha256": D.sha256(raw), "bytes": len(raw)},
        "owner": C.text(owner, "OWNER", limit=200),
        "created_at_utc": _now(),
        "authorises": [],
    }
    C.validate_plan(body)
    target = out / "plan.json"
    if target.exists():
        old = read_json(target)
        C.validate_plan(old)
        same = (old["spec_sha256"] == body["spec_sha256"] and old["dataset"]["sha256"] == body["dataset"]["sha256"]
                and old["dataset"]["path"] == body["dataset"]["path"] and old["owner"] == body["owner"])
        C.need(same, "PLAN_EXISTS_DIFFERENT")
        return old, target
    _write_once(target, body)
    return body, target


def _limitations(spec, analysis):
    out = [
        "This is an association under one declared model, not a causal effect.",
        "No investment, policy or downstream action is authorised.",
    ]
    if spec["fixture"] == "SYNTHETIC":
        out.append("The dataset is synthetic; results cannot support a claim about the real world.")
    if spec["fixture"] == "RETROSPECTIVE":
        out.append("The dataset is retrospective; historical availability and selection are not certified.")
    if spec["mode"] == "CONFIRMATORY" and spec["fixture"] != "LIVE":
        out.append("A confirmatory label on non-live data is a design label, not independent confirmation.")
    if analysis["estimator"] == "DIFF_IN_MEANS":
        out.append("Groups are observational; selection and confounding are not addressed by the test.")
    if spec["inference"]["covariance"] == "CLASSICAL":
        out.append("Classical standard errors assume independent, homoskedastic errors.")
    if spec["inference"]["covariance"] == "HAC":
        out.append("HAC standard errors depend on the declared lag length and a stable model.")
    if spec["inference"]["covariance"] == "CLUSTER":
        out.append("Cluster-robust inference depends on the cluster count and cluster definition.")
    if analysis["diagnostics"].get("warnings"):
        out.append("Diagnostics flagged: " + ", ".join(analysis["diagnostics"]["warnings"]) + ".")
    return out


def _version(module):
    try:
        return module.__version__
    except AttributeError:  # pragma: no cover - every pinned library exposes it
        return "UNKNOWN"


def _software():
    import numpy
    import scipy
    import statsmodels
    return {"engine_version": "CRUCIBLE_V001", "gate_version": "LAB_GATES_V005",
            "python": platform.python_version(), "numpy": _version(numpy), "scipy": _version(scipy),
            "statsmodels": _version(statsmodels), "platform": platform_label()}


def run_plan(plan_path, out=None):
    plan_path = Path(plan_path)
    frozen = read_json(plan_path)
    C.validate_plan(frozen)
    root = _out(out or plan_path.parent)
    target = root / "result.json"
    C.need(not target.exists(), "RESULT_EXISTS: use verify; results are never overwritten")
    spec = frozen["spec"]
    dataset = Path(frozen["dataset"]["path"])
    p, raw = D.read_bytes(dataset)
    C.need(D.sha256(raw) == frozen["dataset"]["sha256"], "DATASET_CHANGED_SINCE_PLAN")
    table = D.load_table(p, spec["dataset"]["format"])
    C.need(table.source["sha256"] == frozen["dataset"]["sha256"], "DATASET_CHANGED_DURING_RUN")
    rows, sample = D.prepare(table, spec)
    vectors = D.vectors(table, rows, spec)
    analysis = E.fit(spec, vectors)
    body = {
        "schema": RESULT_SCHEMA,
        "banner": BANNER,
        "investigation_id": spec["investigation_id"],
        "fixture": spec["fixture"],
        "mode": spec["mode"],
        "design": spec["design"],
        "question": spec["question"],
        "hypothesis": spec["hypothesis"],
        "plan_sha256": digest(frozen),
        "spec_sha256": frozen["spec_sha256"],
        "dataset": {"sha256": frozen["dataset"]["sha256"], "bytes": frozen["dataset"]["bytes"],
                    "rows_read": table.n},
        "sample": sample,
        "analysis": analysis,
        "primary": analysis["primary"],
        "classification": analysis["classification"],
        "claim_scope": "ASSOCIATION_ONLY_NO_CAUSAL_CLAIM",
        "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY", "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                              "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[spec["fixture"]],
        "limitations": _limitations(spec, analysis),
        "software": _software(),
        "authorises": [],
    }
    body["result_sha256"] = digest(body)
    body["derived_at_utc"] = _now()
    _write_once(target, body)
    _write_text_once(root / "result.md", markdown(body))
    return body, target


def verify(result_path, *, rerun=False, plan_path=None):
    result_path = Path(result_path)
    result = read_json(result_path)
    C.validate_result(result)
    if not rerun:
        return {"status": "VERIFIED", "result_sha256": result["result_sha256"], "rerun": False,
                "classification": result["classification"], "authorises": []}
    plan_path = Path(plan_path) if plan_path else result_path.parent / "plan.json"
    plan_value = read_json(plan_path)
    C.validate_plan(plan_value)
    C.need(digest(plan_value) == result["plan_sha256"], "PLAN_CHANGED")
    C.need(plan_value["spec_sha256"] == result["spec_sha256"], "SPEC_CHANGED")
    fresh, _ = _execute_for_verify(plan_value)
    C.need(fresh["result_sha256"] == result["result_sha256"], "REPRODUCTION_MISMATCH")
    return {"status": "REPRODUCED", "result_sha256": result["result_sha256"], "rerun": True,
            "classification": result["classification"], "authorises": []}


def _execute_for_verify(frozen):
    """Recompute without writing; used by verify --rerun."""
    spec = frozen["spec"]
    dataset = Path(frozen["dataset"]["path"])
    p, raw = D.read_bytes(dataset)
    C.need(D.sha256(raw) == frozen["dataset"]["sha256"], "DATASET_CHANGED")
    table = D.load_table(p, spec["dataset"]["format"])
    rows, sample = D.prepare(table, spec)
    vectors = D.vectors(table, rows, spec)
    analysis = E.fit(spec, vectors)
    body = {
        "schema": RESULT_SCHEMA, "banner": BANNER, "investigation_id": spec["investigation_id"],
        "fixture": spec["fixture"], "mode": spec["mode"], "design": spec["design"],
        "question": spec["question"], "hypothesis": spec["hypothesis"], "plan_sha256": digest(frozen),
        "spec_sha256": frozen["spec_sha256"],
        "dataset": {"sha256": frozen["dataset"]["sha256"], "bytes": frozen["dataset"]["bytes"], "rows_read": table.n},
        "sample": sample, "analysis": analysis, "primary": analysis["primary"],
        "classification": analysis["classification"], "claim_scope": "ASSOCIATION_ONLY_NO_CAUSAL_CLAIM",
        "evidential_status": {"SYNTHETIC": "SYNTHETIC_ONLY", "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
                              "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}[spec["fixture"]],
        "limitations": _limitations(spec, analysis), "software": _software(), "authorises": [],
    }
    body["result_sha256"] = digest(body)
    return body, None


def _fmt(value, digits=4):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def markdown(result):
    a = result["analysis"]
    p = result["primary"]
    out = [
        f"# {result['investigation_id']}", "",
        f"> {result['banner']}", "",
        f"**Question.** {result['question']}", "",
        f"**Hypothesis.** {result['hypothesis']['statement']}", "",
        f"**Falsifier.** {result['hypothesis']['falsifier']}", "",
        f"**Classification.** `{result['classification']}`  ",
        f"**Evidential status.** `{result['evidential_status']}`  ",
        f"**Fixture.** `{result['fixture']}` · **Mode.** `{result['mode']}` · **Design.** `{result['design']}`", "",
        f"The primary coefficient is the association between `{p['term']}` and `{a['equation']['outcome']}` "
        f"under the declared model. It is not a causal effect.", "",
        "| Term | Coefficient | Std. error | p-value | 95% CI |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in a["coefficients"]:
        out.append(f"| `{row['term']}` | {_fmt(row['coefficient'])} | {_fmt(row['std_error'])} | "
                   f"{_fmt(row['p_value'])} | [{_fmt(row['ci_low'])}, {_fmt(row['ci_high'])}] |")
    out += ["", f"Sample: {result['sample']['rows_used']} used, {result['sample']['rows_dropped_missing']} dropped for missingness, "
                f"{result['sample']['rows_excluded_future_information']} excluded as future information.", "",
            f"Inference: `{result['analysis']['estimator']}` with `{a['sample'].get('clusters') if a['sample'].get('clusters') is not None else 'no cluster'}` clusters; "
            f"multiple-testing correction `{a['multiple_testing']['method']}`.", ""]
    if a.get("placebo"):
        out += [f"Placebo: {a['placebo'].get('status')} ({a['placebo'].get('permutations')} permutations).", ""]
    out += ["## Limitations", ""] + [f"- {x}" for x in result["limitations"]] + [
        "", f"Plan `{result['plan_sha256']}`; dataset `{result['dataset']['sha256']}`; result `{result['result_sha256']}`.", "",
        "No causal, investment or downstream authority is granted.", ""]
    return "\n".join(out)

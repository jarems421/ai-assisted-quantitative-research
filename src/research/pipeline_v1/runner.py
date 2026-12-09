"""Run the declared offline pipeline in one command and write one summary."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import hash_file, out_path, read_json, write_json_once, write_once
from src.research.spec import digest
from src.research.battle_v1 import ledger as B
from src.research.crucible_v1 import contract as CRC
from src.research.whetstone_v1 import contract as WHC
from src.research.temper_v1 import contract as TPC
from src.research.search_v1 import controller as S
from src.research.temper_v1 import pbo as P
from . import BANNER, SUMMARY_SCHEMA
from . import contract as C


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _open(out, manifest, manifest_path):
    out.mkdir(parents=True, exist_ok=True)
    public = C.clean(manifest)
    existing = out / "manifest.json"
    if existing.exists():
        C.need(read_json(existing) == public, "MANIFEST_CHANGED: this output belongs to another pipeline")
    source = {"schema": "RESEARCH_PIPELINE_SOURCE_V001", "source_root": str(Path(manifest_path).resolve().parent),
              "manifest_sha256": manifest["_sha256"]}
    source_file = out / "source.json"
    if source_file.exists():
        C.need(read_json(source_file) == source, "SOURCE_CHANGED")
    lock = out / "pipeline.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise C.PipelineError("PIPELINE_LOCKED: inspect the interrupted run; never remove the lock blindly") from error
    os.close(fd)
    try:
        write_json_once(existing, public)
        write_json_once(source_file, source)
        return lock
    except Exception:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
        raise


def _preflight(manifest):
    """Validate every declared plain input before creating output."""
    contracts = {"CRUCIBLE": CRC, "WHETSTONE": WHC, "TEMPER": TPC}
    hashes = {}
    spec_hashes = []
    for hyp in manifest["_search_validated"]["hypotheses"]:
        for stage in hyp["stages"]:
            spec_path = Path(stage["_resolved"])
            spec_hashes.append(hash_file(spec_path))
            spec = read_json(spec_path)
            contracts[stage["stage"]].validate_spec(spec)
            dataset = Path(spec["dataset"]["path"])
            if not dataset.is_absolute():
                dataset = spec_path.parent / dataset
            dataset = dataset.resolve()
            C.need(dataset.is_file(), f"DATASET_MISSING:{dataset}")
            if str(dataset) not in hashes:
                hashes[str(dataset)] = hash_file(dataset)
            C.need(hashes[str(dataset)] == spec["dataset"]["sha256"], f"DATASET_HASH_MISMATCH:{dataset}")
    prepared = {"pbo": None, "forecast": None, "stage_spec_sha256": spec_hashes,
                "search_manifest_sha256": manifest["_search_validated"]["_sha256"],
                "hypothesis_id": (manifest["pbo"] or manifest["forward"] or {}).get("hypothesis_id"),
                "pbo_matrix_sha256": manifest["pbo"]["matrix_sha256"] if manifest["pbo"] else None,
                "forecast_sha256": manifest["forward"]["forecast_sha256"] if manifest["forward"] else None}
    if manifest["pbo"] is not None:
        matrix_path = Path(manifest["_pbo_matrix_resolved"])
        actual = hash_file(matrix_path)
        C.need(actual == manifest["pbo"]["matrix_sha256"], "PBO_MATRIX_HASH_MISMATCH")
        names, matrix = P.read_matrix(matrix_path)
        result = P.compute(matrix, manifest["pbo"]["blocks"])
        result["matrix_sha256"] = actual
        result["strategy_names"] = names
        result["hypothesis_id"] = manifest["pbo"]["hypothesis_id"]
        prepared["pbo"] = result
    if manifest["forward"] is not None:
        forecast_path = Path(manifest["_forecast_resolved"])
        actual = hash_file(forecast_path)
        C.need(actual == manifest["forward"]["forecast_sha256"], "FORECAST_HASH_MISMATCH")
        prepared["forecast"] = read_json(forecast_path)
        B.validate_forecast(prepared["forecast"])
    return prepared


def _pbo(manifest, out, prepared):
    if manifest["pbo"] is None:
        return {"schema": "TEMPER_PBO_V001", "status": "NOT_COMPUTED", "reason": "NO_PBO_MATRIX", "authorises": []}
    result = prepared
    write_json_once(out / "pbo.json", result)
    return result


def _forward(manifest, out, prepared):
    if manifest["forward"] is None:
        return {"status": "NOT_DECLARED", "authorises": []}
    forecast = prepared
    B.validate_forecast(forecast)
    ledger = B.Ledger(out / "battle.jsonl")
    rows = ledger.load()
    existing = [e for e in rows if e["record"].get("kind") == "FORECAST"
                and e["record"]["forecast"]["forecast_id"] == forecast["forecast_id"]]
    if existing:
        C.need(existing[0]["record"]["forecast"] == forecast, "FORECAST_CHANGED")
        entry = existing[0]
        status = "ALREADY_FROZEN"
    else:
        entry = ledger.freeze(forecast)
        status = "FROZEN"
    return {"status": status, "forecast_id": forecast["forecast_id"],
            "hypothesis_id": manifest["forward"]["hypothesis_id"], "hash": entry["hash"],
            "ledger": "battle.jsonl", "ledger_status": ledger.status(), "authorises": []}


def _report(summary):
    search = summary["search"]
    pbo = summary["pbo"]
    forward = summary["forward"]
    lines = [
        "# Research pipeline report", "",
        f"**Pipeline.** `{summary['pipeline_id']}` ({summary['scope']})", "",
        f"**Question.** {summary['question']}", "",
        "## Search", "",
        f"Candidates: {search['candidate_count']}. Stage runs: {search['stage_runs']}.", "",
        "| Hypothesis | Status | Stage | Reason |", "|---|---|---|---|",
    ]
    for h in search["hypotheses"]:
        lines.append(f"| {h['hypothesis_id']} | {h['status']} | {h.get('stage') or ''} | {h.get('reason') or ''} |")
    lines += ["", "## PBO", ""]
    if pbo.get("status") == "COMPUTED":
        lines.append(f"PBO: {pbo['pbo']:.4f} over {pbo['splits']} splits. This is a selection diagnostic, not an edge.")
    else:
        lines.append("PBO: NOT_COMPUTED. No configuration matrix was declared.")
    lines += ["", "## PBO screen", "",
              f"Screen: {summary['pbo_screen']['status']} (maximum PBO {summary['pbo_screen']['maximum']:.4f}).",
              "The screen marks the candidate. It does not edit the Search result or prove an edge.", "",
              "## Forward record", ""]
    if forward.get("status") in {"FROZEN", "ALREADY_FROZEN"}:
        lines.append(f"Forecast `{forward['forecast_id']}` is {forward['status'].lower()}. Observation waits for the declared horizon.")
    else:
        lines.append("No forward forecast was declared.")
    lines += ["", "## Limits", "",
              "A candidate passed the declared offline stages. That is not an edge, a forecast, a strategy or authority.",
              "The forward ledger does not authenticate the supplied timestamp or source hash.",
              "No live data, provider call, model call, order or capital was used.", "",
              f"Generated at {summary['created_at_utc']}.", ""]
    return "\n".join(lines)


def _screen(candidate_count, pbo, maximum):
    if pbo.get("status") != "COMPUTED":
        return "NOT_COMPUTED"
    if candidate_count == 0:
        return "NOT_APPLICABLE"
    return "PASS" if pbo["pbo"] <= maximum else "FAIL"


def _verify(out, manifest, summary, repair=False):
    """One verification owner for inputs and stored evidence."""
    prepared = _preflight(manifest)
    _verify_outputs(out, manifest, summary, prepared, repair=repair)
    return prepared


def _verify_outputs(out, manifest, summary, prepared, repair=False):
    manifest_file = out / "manifest.json"
    C.need(manifest_file.is_file(), "MANIFEST_ARTIFACT_MISSING")
    source_file = out / "source.json"
    C.need(source_file.is_file(), "SOURCE_ARTIFACT_MISSING")
    source = read_json(source_file)
    C.need(source.get("schema") == "RESEARCH_PIPELINE_SOURCE_V001"
           and source.get("manifest_sha256") == summary["manifest_sha256"], "SOURCE_ARTIFACT_CHANGED")
    C.need(digest(read_json(manifest_file)) == summary["manifest_sha256"], "MANIFEST_ARTIFACT_CHANGED")
    search_path = out / "search" / "summary.json"
    C.need(search_path.is_file(), "SEARCH_ARTIFACT_MISSING")
    search = read_json(search_path)
    C.need(digest(search) == summary["search"]["sha256"], "SEARCH_ARTIFACT_CHANGED")
    C.need((out / "search" / "armoury.jsonl").is_file(), "ARMOURY_ARTIFACT_MISSING")
    C.need(summary.get("scope") == ("FULL_CHAIN" if manifest["rules"]["require_full_chain"] else "PARTIAL"),
           "SCOPE_ARTIFACT_CHANGED")
    C.need(summary.get("status") == "COMPLETE", "SUMMARY_STATUS_CHANGED")
    C.need(summary.get("pipeline_id") == manifest["pipeline_id"], "PIPELINE_ID_ARTIFACT_CHANGED")
    C.need(summary.get("question") == manifest["question"], "QUESTION_ARTIFACT_CHANGED")
    C.need(summary["search"].get("candidate_count") == search["candidate_count"],
           "CANDIDATE_COUNT_ARTIFACT_CHANGED")
    C.need(summary["search"].get("stage_runs") == search["stage_runs"],
           "STAGE_RUNS_ARTIFACT_CHANGED")
    C.need(summary["search"].get("hypotheses") == search["hypotheses"],
           "HYPOTHESES_ARTIFACT_CHANGED")
    C.need(prepared.get("search_manifest_sha256") == summary["search"].get("manifest_sha256"),
           "SEARCH_MANIFEST_CHANGED")
    C.need(prepared.get("stage_spec_sha256") == summary["search"].get("stage_spec_sha256"),
           "STAGE_SPEC_CHANGED")
    binding = summary.get("binding")
    C.need(isinstance(binding, dict)
           and binding.get("hypothesis_id") == prepared["hypothesis_id"]
           and binding.get("pbo") == (prepared["pbo"] is not None)
           and binding.get("forward") == (prepared["forecast"] is not None)
           and binding.get("pbo_matrix_sha256") == prepared["pbo_matrix_sha256"]
           and binding.get("forecast_sha256") == prepared["forecast_sha256"],
           "BINDING_ARTIFACT_CHANGED")
    if summary["pbo"].get("status") == "COMPUTED":
        path = out / "pbo.json"
        C.need(path.is_file(), "PBO_ARTIFACT_MISSING")
        C.need(read_json(path) == summary["pbo"], "PBO_ARTIFACT_CHANGED")
        C.need(summary["pbo"].get("hypothesis_id") == prepared["hypothesis_id"], "PBO_ARTIFACT_CHANGED")
        C.need(prepared.get("pbo") == summary["pbo"], "PBO_INPUT_CHANGED")
    if summary["forward"].get("status") in {"FROZEN", "ALREADY_FROZEN"}:
        path = out / "battle.jsonl"
        C.need(path.is_file(), "FORWARD_ARTIFACT_MISSING")
        rows = B.Ledger(path).load()
        match = [e for e in rows if e["record"].get("kind") == "FORECAST"
                 and e["record"]["forecast"]["forecast_id"] == summary["forward"]["forecast_id"]]
        C.need(match, "FORWARD_ARTIFACT_EMPTY")
        C.need(match[0]["hash"] == summary["forward"]["hash"], "FORWARD_ARTIFACT_CHANGED")
        C.need(summary["forward"].get("hypothesis_id") == prepared["hypothesis_id"], "FORWARD_ARTIFACT_CHANGED")
        C.need(match[0]["record"]["forecast"] == prepared["forecast"], "FORECAST_INPUT_CHANGED")
    target = prepared["hypothesis_id"]
    bound_candidates = sum(1 for h in search["hypotheses"]
                           if h["hypothesis_id"] == target and h["status"] == "CANDIDATE")
    expected_screen = _screen(bound_candidates, summary["pbo"], manifest["rules"]["maximum_pbo"])
    C.need(summary.get("pbo_screen") == {
        "status": expected_screen, "maximum": manifest["rules"]["maximum_pbo"],
        "pbo": summary["pbo"].get("pbo") if summary["pbo"].get("status") == "COMPUTED" else None,
    }, "PBO_SCREEN_ARTIFACT_CHANGED")
    report = out / "report.md"
    if not report.exists():
        if repair:
            write_once(report, _report(summary).encode("utf-8"))
        else:
            raise C.PipelineError("REPORT_ARTIFACT_MISSING")


def check(manifest_path):
    """Validate and preflight without creating any output."""
    manifest_path = Path(manifest_path)
    manifest = C.validate(read_json(manifest_path), manifest_path.parent)
    prepared = _preflight(manifest)
    return {"status": "READY", "pipeline_id": manifest["pipeline_id"],
            "scope": "FULL_CHAIN" if manifest["rules"]["require_full_chain"] else "PARTIAL",
            "pbo": prepared["pbo"]["status"] if prepared["pbo"] else "NOT_COMPUTED",
            "forward": "DECLARED" if prepared["forecast"] else "NOT_DECLARED",
            "authorises": []}


def run(manifest_path, out, owner):
    manifest_path, out = Path(manifest_path), out_path(out)
    manifest = C.validate(read_json(manifest_path), manifest_path.parent)
    owner = C.text(owner, "OWNER", limit=200)
    summary_path = out / "summary.json"
    if summary_path.exists():
        old = read_json(summary_path)
        C.need(old.get("pipeline_id") == manifest["pipeline_id"]
               and old.get("manifest_sha256") == manifest["_sha256"],
               "SUMMARY_IDENTITY_MISMATCH: this output belongs to another pipeline")
        C.need((out / "manifest.json").is_file(), "MANIFEST_ARTIFACT_MISSING")
        C.need((out / "source.json").is_file(), "SOURCE_ARTIFACT_MISSING")
        C.need(read_json(out / "source.json").get("source_root") == str(manifest_path.resolve().parent),
               "SOURCE_CHANGED")
        C.need(read_json(out / "manifest.json") == C.clean(manifest), "MANIFEST_CHANGED")
        _verify(out, manifest, old, repair=True)
        return old
    prepared = _preflight(manifest)
    lock = None
    try:
        lock = _open(out, manifest, manifest_path)
        search = S.run(Path(manifest["_search_resolved"]), out / "search", owner)
        pbo = _pbo(manifest, out, prepared["pbo"])
        forward = _forward(manifest, out, prepared["forecast"])
        target = prepared["hypothesis_id"]
        bound_candidates = sum(1 for h in search["hypotheses"]
                               if h["hypothesis_id"] == target and h["status"] == "CANDIDATE")
        screen = _screen(bound_candidates, pbo, manifest["rules"]["maximum_pbo"])
        summary = {
            "schema": SUMMARY_SCHEMA, "banner": BANNER, "status": "COMPLETE",
            "scope": "FULL_CHAIN" if manifest["rules"]["require_full_chain"] else "PARTIAL",
            "pipeline_id": manifest["pipeline_id"], "manifest_sha256": manifest["_sha256"],
            "question": manifest["question"], "owner": owner,
            "search": {"summary": "search/summary.json", "sha256": digest(search),
                       "manifest_sha256": search.get("manifest_sha256"),
                       "stage_spec_sha256": prepared["stage_spec_sha256"],
                       "candidate_count": search["candidate_count"], "stage_runs": search["stage_runs"],
                       "armoury": "search/armoury.jsonl", "hypotheses": search["hypotheses"]},
            "binding": {"hypothesis_id": prepared["hypothesis_id"],
                        "pbo": manifest["pbo"] is not None, "forward": manifest["forward"] is not None,
                        "pbo_matrix_sha256": prepared["pbo_matrix_sha256"],
                        "forecast_sha256": prepared["forecast_sha256"]},
            "pbo": pbo, "forward": forward,
            "pbo_screen": {"status": screen, "maximum": manifest["rules"]["maximum_pbo"],
                           "pbo": pbo.get("pbo") if pbo.get("status") == "COMPUTED" else None},
            "created_at_utc": _now(), "authorises": [],
            "note": "Orchestration only. A candidate is not an edge, and a frozen forecast is not evidence until its horizon closes.",
        }
        write_json_once(summary_path, summary)
        write_once(out / "report.md", _report(summary).encode("utf-8"))
        return summary
    finally:
        if lock is not None:
            try:
                lock.unlink()
            except FileNotFoundError:
                pass


def status(out):
    out = out_path(out)
    summary = out / "summary.json"
    if not summary.exists():
        return {"schema": SUMMARY_SCHEMA, "banner": BANNER, "status": "INCOMPLETE", "authorises": []}
    value = read_json(summary)
    try:
        source = read_json(out / "source.json")
        manifest = C.validate(read_json(out / "manifest.json"), source["source_root"])
        _verify(out, manifest, value, repair=False)
        return value
    except (ValueError, OSError, KeyError, TypeError) as error:
        text = str(error)
        stale = any(marker in text for marker in ("DATASET", "PBO_INPUT", "PBO_MATRIX_HASH",
                                                   "FORECAST_INPUT", "FORECAST_HASH",
                                                   "SEARCH_MANIFEST", "STAGE_SPEC", "SOURCE"))
        return {"schema": SUMMARY_SCHEMA, "banner": BANNER,
                "status": "STALE_INPUT" if stale else "ARTIFACT_MISSING",
                "reason": text, "authorises": []}

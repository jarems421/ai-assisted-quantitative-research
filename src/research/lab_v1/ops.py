"""Operational view of many runs: index, locks, recovery, resources.

This module reads. It never deletes a lock, never edits a run and never starts a
campaign. Its purpose is to answer four questions an operator asks before any
command:

1. What runs exist, and what state is each in?
2. Which locks exist, and are they safe to touch? (Never: a lock is reconciled
   by hand.)
3. Is this run complete, interrupted, or broken?
4. How much disk and time did the tree use?

``recover`` returns an action plan and a refusal list. It cannot resume, retry
or remove anything, because a resumed create-once write would break the
guarantee that a result is written once.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from src.research.artifact_v1 import read_json

from . import LabError, need

SCHEMA = "LAB_OPERATIONS_V001"
LOCK_NAMES = ("dispatch.lock", "attempt.lock", "writer.lock", "journal.lock",
              "run.lock", "campaign.lock")
# The campaign schema was bumped by the scientific completion. Both summary
# versions are indexed, so a V003 campaign is still re-verified by `campaign.status`
# instead of being reported as an unknown kind.
KINDS = {"LAB_CAMPAIGN_SUMMARY_V003": "LAB",
         "LAB_CAMPAIGN_SUMMARY_V002": "LAB",
         "SEARCH_CAMPAIGN_SUMMARY_V001": "SEARCH",
         "RESEARCH_PIPELINE_SUMMARY_V001": "PIPELINE"}
RUN_STATES = ("COMPLETE", "INTERRUPTED", "EMPTY", "LOCKED", "ARTIFACT_CHANGED",
              "UNREADABLE", "UNKNOWN_KIND")


def _summary(folder):
    path = folder / "summary.json"
    if not path.is_file():
        return None, None
    try:
        value = read_json(path)
    except (OSError, ValueError) as error:
        return None, str(error)[:200]
    if not isinstance(value, dict):
        return None, "SUMMARY_OBJECT"
    return value, None


def _locks(folder):
    if not folder.is_dir():
        return []
    return sorted(path.name for path in folder.iterdir()
                  if path.is_file() and path.name in LOCK_NAMES)


def describe(folder):
    """One row for one run directory. Never raises on a broken run."""
    folder = Path(folder)
    summary, error = _summary(folder)
    locks = _locks(folder)
    kind = KINDS.get((summary or {}).get("schema"), "UNKNOWN")
    if error:
        state = "UNREADABLE"
    elif summary is not None:
        state = "COMPLETE" if summary.get("status") in ("COMPLETE", "READY") else "INTERRUPTED"
    elif (folder / "plan.json").is_file():
        state = "INTERRUPTED"
    elif locks:
        state = "LOCKED"
    elif folder.is_dir() and any(folder.iterdir()):
        state = "INTERRUPTED"
    else:
        state = "EMPTY"
    if locks and state in ("INTERRUPTED", "EMPTY", "LOCKED"):
        state = "LOCKED"
    bytes_total, files = 0, 0
    for path in folder.rglob("*") if folder.is_dir() else []:
        if path.is_file():
            files += 1
            try:
                bytes_total += path.stat().st_size
            except OSError:
                continue
    row = {
        "run": folder.name, "kind": kind, "state": state, "status": state,
        "files": files, "bytes": bytes_total, "locks": locks,
        "campaign_id": (summary or {}).get("campaign_id"),
        "plan_sha256": (summary or {}).get("plan_sha256"),
        "confirmation": (summary or {}).get("confirmation"), "verified": None,
    }
    # A summary is a claim. A Lab run that wrote a plan is re-verified by the
    # owner of that contract, so the index never certifies a changed artifact.
    if kind == "LAB" and state == "COMPLETE" and (folder / "plan.json").is_file():
        from . import campaign as C
        checked = C.status(folder)
        row["verified"] = checked.get("status") == "VERIFIED"
        if not row["verified"]:
            row["state"] = row["status"] = "ARTIFACT_CHANGED"
            row["reason"] = str(checked.get("reason", checked.get("status")))[:200]
    if error:
        row["reason"] = error
    return row


RUN_MARKERS = ("summary.json", "plan.json", "trials.jsonl", "ledger.jsonl")


def is_run(folder):
    """A run root wrote a plan, a summary, a ledger or a lock. A data folder did not."""
    folder = Path(folder)
    if not folder.is_dir():
        return False
    return bool(_locks(folder)) or any((folder / name).is_file() for name in RUN_MARKERS)


def index(root, kind=None):
    """Index every run directory under one root. Read-only."""
    root = Path(root)
    need(root.is_dir(), "INDEX_ROOT")
    rows = [describe(child) for child in sorted(root.iterdir())
            if is_run(child)]
    if kind:
        rows = [row for row in rows if row["kind"] == kind]
    states = {}
    for row in rows:
        states[row["state"]] = states.get(row["state"], 0) + 1
    return {"schema": SCHEMA, "status": "INDEXED", "root": root.name,
            "runs": len(rows), "states": dict(sorted(states.items())),
            "bytes": sum(row["bytes"] for row in rows), "rows": rows,
            "authorises": []}


def locks(root):
    """Report every lock in a tree. Never removes one."""
    root = Path(root)
    need(root.is_dir(), "LOCKS_ROOT")
    rows = []
    now = time.time()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name not in LOCK_NAMES:
            continue
        try:
            age = max(0, int(now - path.stat().st_mtime))
            size = path.stat().st_size
        except OSError:
            age, size = None, None
        rows.append({"path": path.relative_to(root).as_posix(), "name": path.name,
                     "bytes": size, "age_seconds": age,
                     "advice": "RECONCILE_BY_HAND"})
    return {"schema": SCHEMA, "status": "LISTED", "locks": len(rows), "rows": rows,
            "note": "A lock left by a crash is reconciled by hand. Software must not "
                    "remove it, because the write it guards may already be committed.",
            "authorises": []}


def _abandon(folder, programme_root, reason):
    """Record one interrupted attempt as ABANDONED in its programme journal.

    The run directory is not edited. The journal is append-only, so a second
    recovery of the same attempt sees ABANDONED and appends nothing.
    """
    from . import programme as PR

    plan = {}
    try:
        plan = read_json(Path(folder) / "plan.json")
    except (OSError, ValueError):
        pass
    summary, _ = _summary(folder)
    campaign_id = (plan or {}).get("campaign_id") or (summary or {}).get("campaign_id")
    if not campaign_id:
        return {"status": "UNBOUND", "reason": "CAMPAIGN_ID_MISSING"}
    state = PR.load(programme_root)
    run = next((item for item in state["runs"].values()
                if item["campaign_id"] == campaign_id), None)
    if run is None:
        return {"status": "NOT_REGISTERED", "campaign_id": campaign_id,
                "note": "A historical run without a programme binding stays readable."}
    if run["status"] == "ABANDONED":
        return {"status": "ALREADY_ABANDONED", "run_id": run["run_id"],
                "campaign_id": campaign_id}
    PR.abandon(programme_root, run["run_id"],
               reason or "RECOVER_OFFERED_A_NEW_OUTPUT_ROOT")
    return {"status": "ABANDONED", "run_id": run["run_id"],
            "campaign_id": campaign_id}


def recover(out, *, programme_root=None, reason=None):
    """Classify one run and return an action plan. It changes nothing.

    A Lab run is create-once. A run that wrote a plan but no summary cannot be
    resumed into the same directory, because the second write would violate the
    one-write rule. The only safe action is a new output directory with the same
    approved plan hash.

    With ``programme_root``, an interrupted attempt is first recorded as
    ABANDONED in the programme journal. That write is outside the run directory;
    the run itself is still never edited, resumed or removed here.
    """
    out = Path(out)
    need(out.exists(), "RECOVER_RUN_MISSING")
    row = describe(out)
    # A lock is an extra fact. It does not hide what the run itself recorded.
    base = row["state"]
    if base == "LOCKED":
        base = "INTERRUPTED" if (out / "plan.json").is_file() else "EMPTY"
    safe, refused = [], []
    if row["locks"]:
        refused.append("LOCK_REQUIRES_HAND_RECONCILIATION")
    if base == "COMPLETE":
        safe.extend(["status", "report"])
    elif base == "INTERRUPTED":
        refused.append("RESUME_IN_PLACE_FORBIDDEN")
        safe.append("RUN_INTO_NEW_OUTPUT_DIR_WITH_THE_SAME_PLAN")
    elif base == "UNREADABLE":
        refused.append("SUMMARY_UNREADABLE")
    elif base == "EMPTY":
        refused.append("NOTHING_TO_RECOVER")
    elif base != "ARTIFACT_CHANGED":
        refused.append("STATE_UNKNOWN")
    if base in ("COMPLETE", "ARTIFACT_CHANGED"):
        # Name the exact missing bound artifact before the general verdict.
        summary, _ = _summary(out)
        for record in (summary or {}).get("experiments", []):
            for stage, result in (record.get("stages") or {}).items():
                relative = result.get("result_path")
                if relative and not (out / relative).is_file():
                    refused.append(f"ARTIFACT_MISSING:{record.get('id')}:{stage}")
    if base == "ARTIFACT_CHANGED" and not any(
            code.startswith("ARTIFACT_MISSING") for code in refused):
        refused.append("ARTIFACT_CHANGED")
    programme = None
    if programme_root is not None:
        if base == "INTERRUPTED":
            try:
                programme = _abandon(out, programme_root, reason)
            except (LabError, OSError, ValueError, KeyError) as error:
                refused.append("PROGRAMME_UNKNOWN")
                programme = {"status": "REFUSED", "reason": str(error)[:200]}
        else:
            programme = {"status": "NOT_APPLICABLE", "state": base}
    status = "RECOVERABLE" if safe and not refused else "RECOVERY_REFUSED"
    if base == "COMPLETE" and not refused:
        status = "COMPLETE"
    result = {"schema": SCHEMA, "status": status, "state": row["state"],
              "run": row["run"], "locks": row["locks"], "verified": row.get("verified"),
              "reason": row.get("reason"), "safe_actions": safe,
              "refused": sorted(set(refused)),
              "note": "This command never deletes, edits or resumes a run.",
              "authorises": []}
    if programme is not None:
        result["programme"] = programme
        if programme.get("status") == "ABANDONED":
            result["note"] = ("The interrupted attempt is recorded as ABANDONED in the "
                              "programme journal. The run directory is unchanged.")
    return result


def resources(root):
    """Bytes, files and recorded durations for one tree. Read-only."""
    root = Path(root)
    need(root.is_dir(), "RESOURCES_ROOT")
    by_kind, by_suffix = {}, {}
    files = total = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        files += 1
        total += size
        suffix = path.suffix.lower() or "(none)"
        by_suffix[suffix] = by_suffix.get(suffix, 0) + size
        container = path.relative_to(root).parts[0] if path.relative_to(root).parts else "."
        by_kind[container] = by_kind.get(container, 0) + size
    durations, runs = [], 0
    for path in sorted(root.rglob("summary.json")):
        try:
            summary = read_json(path)
        except (OSError, ValueError):
            continue
        runs += 1
        for key in ("wall_seconds", "duration_seconds"):
            value = (summary or {}).get(key)
            if type(value) in (int, float):
                durations.append({"run": path.parent.relative_to(root).as_posix(),
                                  "seconds": round(float(value), 3)})
    return {"schema": SCHEMA, "status": "MEASURED", "files": files, "bytes": total,
            "runs": runs, "by_container": dict(sorted(by_kind.items())),
            "by_suffix": dict(sorted(by_suffix.items())),
            "durations": sorted(durations, key=lambda item: item["run"]),
            "authorises": []}


def diagnose(error_text):
    """Map a refusal code to one next action. Text only; no command is run."""
    text = str(error_text or "")
    code = text.split(":", 1)[0].strip()
    table = {
        "SUMMARY_SCHEMA": "This is not a Lab campaign summary. Use `index` to identify the kind.",
        "ARTIFACT_CHANGED": "A bound artifact changed. Do not edit it. Rebuild the run from the plan.",
        "LEDGER_COUNT_MISMATCH": "The ledger count differs from the summary. Do not repair either; keep both.",
        "PLAN_HASH_MISMATCH": "The plan does not match the approved hash. Run `check` and ask the owner again.",
        "DATASET_HASH_MISMATCH": "The dataset changed after the plan bound it. Build a new dataset version.",
        "HANDOFF_NOT_READY": "The investigation handoff is blocked. Read its blockers list.",
        "OUTPUT_EXISTS": "A create-once write already happened. Choose a new output directory.",
        "CUSTODY_EXISTS": "A custody record already exists for this version. Do not overwrite it.",
        "REVIEW_TIER_UNKNOWN": "Use one of: EXPLORATORY_PANEL, DOCUMENTARY, CONFIRMATORY.",
        "LOCK_REQUIRES_HAND_RECONCILIATION": "Inspect the lock and the head record by hand. Do not delete it.",
    }
    return {"schema": SCHEMA, "status": "DIAGNOSED" if code in table else "UNKNOWN_CODE",
            "code": code, "next_action": table.get(code, "Read the refusal text and the run index."),
            "authorises": []}

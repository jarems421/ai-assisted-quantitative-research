"""Bounded campaign execution across the three offline scientific stages."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json, out_path, write_json_once
from src.research.spec import canonical, digest
from src.research.armoury_v1 import memory as A
from src.research.crucible_v1 import runner as CR
from src.research.whetstone_v1 import runner as WH
from src.research.temper_v1 import runner as TP
from . import BANNER, SUMMARY_SCHEMA
from . import contract as C

STAGES = {
    "CRUCIBLE": (CR, "SUPPORTED_ASSOCIATION"),
    "WHETSTONE": (WH, "INCREMENTAL_SKILL_SUPPORTED"),
    "TEMPER": (TP, "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"),
}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _clean(manifest):
    out = {k: v for k, v in manifest.items() if not k.startswith("_")}
    out["hypotheses"] = []
    for hyp in manifest["hypotheses"]:
        h = {k: v for k, v in hyp.items() if k != "stages"}
        h["stages"] = [{k: v for k, v in s.items() if not k.startswith("_")} for s in hyp["stages"]]
        out["hypotheses"].append(h)
    return out


class Events:
    def __init__(self, path):
        self.path = path

    def load(self):
        if not self.path.exists():
            return []
        raw = self.path.read_bytes()
        if not raw:
            return []
        C.need(raw.endswith(b"\n"), "INCOMPLETE_EVENTS")
        rows, previous = [], "0" * 64
        for seq, line in enumerate(raw.splitlines()):
            e = json.loads(line)
            C.need(set(e) == {"seq", "type", "at", "previous", "record", "hash"}, "EVENT_FIELDS")
            C.need(e["seq"] == seq and e["previous"] == previous
                   and digest({k: v for k, v in e.items() if k != "hash"}) == e["hash"], "EVENT_CHAIN")
            previous = e["hash"]
            rows.append(e)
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


def _open(out, manifest, owner, events_path):
    out.mkdir(parents=True, exist_ok=True)
    public = _clean(manifest)
    existing = out / "manifest.json"
    if existing.exists():
        C.need(read_json(existing) == public, "MANIFEST_CHANGED: this output belongs to another campaign")
    lock = out / "campaign.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise C.SearchError("CAMPAIGN_LOCKED: inspect the interrupted run; never remove the lock blindly") from error
    os.close(fd)
    try:
        write_json_once(existing, public)
        events = Events(events_path)
        if not events.path.exists():
            events.path.touch(exist_ok=False)
            events.append("CAMPAIGN_STARTED", {"schema": BANNER, "campaign_id": manifest["campaign_id"],
                                               "manifest_sha256": manifest["_sha256"], "owner": owner,
                                               "question": manifest["question"], "authorises": []})
        else:
            first = events.load()
            C.need(first and first[0]["type"] == "CAMPAIGN_STARTED", "EVENT_START")
            C.need(first[0]["record"]["manifest_sha256"] == manifest["_sha256"], "MANIFEST_CHANGED")
        return events, lock
    except Exception:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
        raise


def _armoury(path, hypothesis_id, stage, result, tags):
    memory = A.Memory(path)
    for e in memory.load():
        if e["entry"]["result_sha256"] == result["result_sha256"] and e["entry"]["hypothesis_id"] == hypothesis_id:
            return "ALREADY_RECORDED"
    lesson = f"{stage} {result['classification']}."
    entry = A.from_result(result, lesson=lesson, tags=tags)
    entry["hypothesis_id"] = hypothesis_id
    memory.append(entry)
    return "RECORDED"


def run(manifest_path, out, owner, armoury_path=None):
    manifest_path, out = Path(manifest_path), out_path(out)
    manifest = C.validate(read_json(manifest_path), manifest_path.parent)
    owner = C.text(owner, "OWNER", limit=200)
    summary_path = out / "summary.json"
    if summary_path.exists():
        old = read_json(summary_path)
        C.need(old.get("campaign_id") == manifest["campaign_id"] and old.get("manifest_sha256") == manifest["_sha256"],
               "SUMMARY_IDENTITY_MISMATCH: this output belongs to another campaign")
        return old
    armoury_path = Path(armoury_path) if armoury_path else out / "armoury.jsonl"
    lock = None
    try:
        events, lock = _open(out, manifest, owner, out / "events.jsonl")
        rows = events.load()
        done = {e["record"]["hypothesis_id"] for e in rows if e["type"] == "HYPOTHESIS_FINISHED"}
        results = {(e["record"]["hypothesis_id"], e["record"]["stage_index"]): e["record"]
                   for e in rows if e["type"] == "STAGE_RESULT"}
        runs = sum(1 for e in rows if e["type"] == "STAGE_RESULT" and e["record"].get("executed"))
        for hyp in manifest["hypotheses"]:
            if hyp["id"] in done:
                continue
            if runs >= manifest["rules"]["max_stage_runs"]:
                break
            if not any(e["type"] == "HYPOTHESIS_STARTED" and e["record"]["hypothesis_id"] == hyp["id"] for e in events.load()):
                try:
                    prior = A.Memory(armoury_path).brief(hyp["id"], tags=hyp["tags"])
                    events.append("ARMOURY_BRIEF", {"hypothesis_id": hyp["id"], "prior_count": prior["count"],
                                                   "prior_hashes": [x["hash"] for x in prior["prior_outcomes"]],
                                                   "authorises": []})
                except (ValueError, OSError, KeyError, TypeError) as error:
                    events.append("ARMOURY_BRIEF_ERROR", {"hypothesis_id": hyp["id"], "reason": str(error), "authorises": []})
                events.append("HYPOTHESIS_STARTED", {"hypothesis_id": hyp["id"], "rationale": hyp["rationale"],
                                                      "tags": hyp["tags"], "authorises": []})
            failed = False
            for index, stage in enumerate(hyp["stages"]):
                key = (hyp["id"], index)
                if key in results:
                    continue
                if runs >= manifest["rules"]["max_stage_runs"]:
                    events.append("HYPOTHESIS_FINISHED", {"hypothesis_id": hyp["id"], "status": "BUDGET_EXHAUSTED",
                                                          "reason": "MAX_STAGE_RUNS_REACHED", "authorises": []})
                    failed = True
                    break
                kind = stage["stage"]
                module, pass_class = STAGES[kind]
                root = out / hyp["id"] / f"{index:02d}-{kind.lower()}"
                result_path = root / "result.json"
                executed = False
                try:
                    if result_path.exists():
                        module.verify(result_path)
                        result = module.read_json(result_path)
                    else:
                        module.plan(Path(stage["_resolved"]), root, owner)
                        result, _ = module.run_plan(root / "plan.json", root)
                        executed = True
                        runs += 1
                    C.need(result.get("classification") in set(STAGES[kind][1:]) | {
                        "NOT_SUPPORTED", "CONTRADICTED", "UNRESOLVED_INSUFFICIENT_PERIODS",
                        "NO_INCREMENTAL_SKILL", "POSITIVE_BUT_NOT_DEFLATED", "NO_POSITIVE_NET_PERFORMANCE"}, "STAGE_CLASSIFICATION")
                    record = {"hypothesis_id": hyp["id"], "stage_index": index, "stage": kind,
                              "classification": result["classification"], "result_sha256": result["result_sha256"],
                              "result": str(result_path), "executed": executed, "passed": result["classification"] == pass_class,
                              "authorises": []}
                    events.append("STAGE_RESULT", record)
                    results[key] = record
                    try:
                        status = _armoury(armoury_path, hyp["id"], kind, result, hyp["tags"] + [kind.lower()])
                        events.append("ARMOURY_RECORDED", {"hypothesis_id": hyp["id"], "stage": kind, "status": status})
                    except (ValueError, OSError, KeyError, TypeError) as error:
                        events.append("ARMOURY_ERROR", {"hypothesis_id": hyp["id"], "stage": kind, "reason": str(error)})
                    if not record["passed"]:
                        events.append("HYPOTHESIS_FINISHED", {"hypothesis_id": hyp["id"], "status": "STOPPED_AT_STAGE",
                                                              "stage": kind, "classification": result["classification"],
                                                              "authorises": []})
                        failed = True
                        break
                except (ValueError, OSError, KeyError, TypeError) as error:
                    events.append("STAGE_ERROR", {"hypothesis_id": hyp["id"], "stage_index": index, "stage": kind,
                                                  "reason": str(error), "authorises": []})
                    events.append("HYPOTHESIS_FINISHED", {"hypothesis_id": hyp["id"], "status": "ERROR",
                                                          "stage": kind, "reason": str(error), "authorises": []})
                    failed = True
                    break
            if not failed:
                events.append("HYPOTHESIS_FINISHED", {"hypothesis_id": hyp["id"], "status": "CANDIDATE",
                                                      "reason": "ALL_DECLARED_STAGES_PASSED", "authorises": []})
                if manifest["rules"]["stop_on_candidate"]:
                    break
        rows = events.load()
        summary = {
            "schema": SUMMARY_SCHEMA, "banner": BANNER, "campaign_id": manifest["campaign_id"],
            "manifest_sha256": manifest["_sha256"], "question": manifest["question"],
            "candidate_count": sum(1 for e in rows if e["type"] == "HYPOTHESIS_FINISHED" and e["record"].get("status") == "CANDIDATE"),
            "stage_runs": sum(1 for e in rows if e["type"] == "STAGE_RESULT" and e["record"].get("executed")),
            "hypotheses": [{"hypothesis_id": e["record"]["hypothesis_id"], "status": e["record"]["status"],
                            "stage": e["record"].get("stage"), "reason": e["record"].get("reason")}
                           for e in rows if e["type"] == "HYPOTHESIS_FINISHED"],
            "events": len(rows), "authorises": [],
            "note": "A candidate passed the declared offline stages. That is not an edge, a validated strategy or authority.",
        }
        write_json_once(summary_path, summary)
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
    if summary.exists():
        return read_json(summary)
    events = Events(out / "events.jsonl")
    rows = events.load()
    return {"schema": SUMMARY_SCHEMA, "banner": BANNER, "status": "INCOMPLETE",
            "events": len(rows), "authorises": []}

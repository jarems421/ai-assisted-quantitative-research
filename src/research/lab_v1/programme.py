"""Programme registry, confirmation exposure and verified resume (WP-01).

One programme owns every attempt, every trial and every confirmation panel it
ever touched. The declaration is create-once; all later state is an append-only
hash-chained journal. A second run cannot reuse an approved plan, and a second
attempt cannot borrow a confirmation panel whose outcomes were already read.

Two Phase Zero corrections live here:

* Confirmation consumption. A panel is identified by its content, not its path.
  A renamed, reordered or cosmetically transformed copy is the same panel. The
  panel is reserved when a run is registered and consumed when its outcomes are
  first read, whatever the result. Only an untouched reservation can be
  released.
* Verified resume. A resume contract re-verifies the approved plan, every
  completed stage result and the ledger before it names what remains. It never
  repeats a verified investigation and never re-opens a consumed panel.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import time
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.spec import digest

from . import LabError, need
from . import contracts_v003 as K
from . import ledger as L

SCHEMA = "RESEARCH_PROGRAMME_V001"
JOURNAL_SCHEMA = "PROGRAMME_JOURNAL_V001"
RESUME_SCHEMA = "PROGRAMME_RESUME_V001"
ADAPTIVE_SCHEMA = "ADAPTIVE_CHILD_V001"

DECLARATION = "programme.json"
JOURNAL = "journal.jsonl"
LOCK = ".journal.lock"
ZERO = "0" * 64
KEY_CAP = 50000
OVERLAP = 0.9


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _read(path, what):
    try:
        return read_json(path)
    except (OSError, ValueError) as error:
        raise LabError(f"{what}: {str(error)[:200]}") from error


class _Lock:
    """A create-once directory lock. A crash leaves it; a hand reconciles it."""

    def __init__(self, root, timeout=2.0):
        self.path = Path(root) / LOCK
        self.timeout = timeout

    def __enter__(self):
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                os.mkdir(self.path)
                return self
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise LabError("PROGRAMME_LOCKED: reconcile the journal lock by hand")
                time.sleep(0.02)

    def __exit__(self, *exc):
        try:
            os.rmdir(self.path)
        except OSError:
            pass
        return False


def _verify_rows(rows):
    previous = ZERO
    for number, row in enumerate(rows, 1):
        K.validate(JOURNAL_SCHEMA, row)
        need(row["seq"] == number, f"PROGRAMME_CHANGED: seq {number}")
        need(row["prev"] == previous, f"PROGRAMME_CHANGED: chain {number}")
        body = {key: row[key] for key in ("schema", "seq", "prev", "at", "kind", "body")}
        need(hashlib.sha256(K.canonical_bytes(body)).hexdigest() == row["hash"],
             f"PROGRAMME_CHANGED: hash {number}")
        previous = row["hash"]
    return rows


def _rows(root):
    path = Path(root) / JOURNAL
    if not path.is_file():
        return []
    out = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        need(line.strip(), f"PROGRAMME_CHANGED: blank {number}")
        try:
            out.append(json.loads(line))
        except ValueError as error:
            raise LabError(f"PROGRAMME_CHANGED: row {number}") from error
    return _verify_rows(out)


def append(root, kind, body):
    """Append one chained row. The caller must not hold the lock."""
    root = Path(root)
    need(isinstance(body, dict), "PROGRAMME_BODY")
    with _Lock(root):
        rows = _rows(root)
        seq = len(rows) + 1
        prev = rows[-1]["hash"] if rows else ZERO
        at = _now()
        row = {"schema": JOURNAL_SCHEMA, "seq": seq, "prev": prev, "at": at,
               "kind": kind, "body": body}
        row["hash"] = hashlib.sha256(K.canonical_bytes(row)).hexdigest()
        K.validate(JOURNAL_SCHEMA, row)
        path = root / JOURNAL
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return row


def create(root, *, programme_id, owner, question, claim_grade, datasets=(),
           adaptation_authority=None):
    """Write the one programme declaration. Nothing is appended yet."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    K.identifier(programme_id, "PROGRAMME_ID")
    need(isinstance(owner, str) and owner.strip(), "PROGRAMME_OWNER")
    need(isinstance(question, str) and question.strip(), "PROGRAMME_QUESTION")
    need(claim_grade in {"EXPLORATORY", "CONFIRMATORY"}, "PROGRAMME_CLAIM_GRADE")
    need(isinstance(datasets, (list, tuple)), "PROGRAMME_DATASETS")
    clean = []
    for item in datasets:
        need(isinstance(item, dict) and set(item) == {"sha256", "fixture", "licence_ref"},
             "PROGRAMME_DATASET")
        K.hash_text(item["sha256"], "DATASET_SHA256")
        need(isinstance(item["fixture"], str) and isinstance(item["licence_ref"], str),
             "PROGRAMME_DATASET")
        clean.append(dict(item))
    if adaptation_authority is not None:
        need(isinstance(adaptation_authority, dict), "PROGRAMME_ADAPTATION_AUTHORITY")
        need(set(adaptation_authority) <= {"kind", "dimensions", "max_children",
                                           "max_stage_runs", "max_cost_descendants"},
             "PROGRAMME_ADAPTATION_FIELDS")
        need(adaptation_authority.get("kind") == "BOUNDED_EXPLORATORY",
             "PROGRAMME_ADAPTATION_KIND")
        need(type(adaptation_authority.get("max_children")) is int
             and 0 <= adaptation_authority["max_children"] <= 100, "PROGRAMME_ADAPTATION_CHILDREN")
        need(type(adaptation_authority.get("max_stage_runs")) is int
             and 0 <= adaptation_authority["max_stage_runs"] <= 2000,
             "PROGRAMME_ADAPTATION_RUNS")
        dimensions = adaptation_authority.get("dimensions")
        need(isinstance(dimensions, list) and dimensions
             and all(item in {"MEASUREMENT", "MODEL", "COST", "HORIZON", "PORTFOLIO",
                              "POWER", "POPULATION", "REPLICATION"} for item in dimensions),
             "PROGRAMME_ADAPTATION_DIMENSIONS")
        if "max_cost_descendants" in adaptation_authority:
            need(type(adaptation_authority["max_cost_descendants"]) is int
                 and 0 <= adaptation_authority["max_cost_descendants"] <= 5,
                 "PROGRAMME_ADAPTATION_COST_DESCENDANTS")
        adaptation_authority = {**adaptation_authority, "dimensions": list(dimensions)}
    value = {"schema": SCHEMA, "programme_id": programme_id, "owner": owner.strip(),
             "created_at": _now(), "question": question.strip(), "claim_grade": claim_grade,
             "datasets": clean, "adaptation_authority": adaptation_authority,
             "authorises": []}
    K.validate(SCHEMA, value)
    created = K.atomic_write_once(root / DECLARATION,
                                  json.dumps(value, indent=2, sort_keys=True).encode() + b"\n")
    if created:
        append(root, "PROGRAMME_CREATED", {"programme_id": programme_id,
                                           "declaration_sha256": K.content_sha256(value)})
    return value


def _declaration(root):
    path = Path(root) / DECLARATION
    need(path.is_file(), "PROGRAMME_UNKNOWN")
    value = _read(path, "PROGRAMME_UNREADABLE")
    return K.validate(SCHEMA, value)


def observation(panel_path, dataset_sha256, columns=None):
    """Content identity of a confirmation panel. Path and row order are absent."""
    panel_path = Path(panel_path)
    need(panel_path.is_file(), "PROGRAMME_OBSERVATION: panel missing")
    K.hash_text(dataset_sha256, "DATASET_SHA256")
    columns = dict(columns or {})
    date_col, entity_col = columns.get("date", "date"), columns.get("entity", "entity")
    with panel_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        header = list(reader.fieldnames or [])
        need(date_col in header and entity_col in header,
             "PROGRAMME_OBSERVATION: date or entity column")
        keys, dates, entities = set(), set(), set()
        rows = 0
        for row in reader:
            when = (row.get(date_col) or "").strip()
            entity = (row.get(entity_col) or "").strip()
            if not when or not entity:
                continue
            rows += 1
            dates.add(when)
            entities.add(entity)
            keys.add(f"{when}|{entity}")
    need(rows > 0, "PROGRAMME_OBSERVATION: empty panel")
    value = {"dataset_sha256": dataset_sha256,
             "panel_sha256": hashlib.sha256(panel_path.read_bytes()).hexdigest(),
             "rows": rows, "columns": sorted(header),
             "entities": len(entities), "dates": len(dates),
             "start": min(dates), "end": max(dates)}
    if len(keys) <= KEY_CAP:
        value["keys"] = sorted(keys)
        value["keys_status"] = "EXACT"
    else:
        # The sketch can accelerate a lookup. It cannot adjudicate an uncertain
        # match, so no panel above the cap is called independent from it.
        value["keys"] = None
        value["signature"] = _signature(keys)
        value["keys_status"] = "SKETCH_ONLY"
    return value


def _signature(keys, bits=16384):
    out = bytearray(bits // 8)
    for key in keys:
        value = int(hashlib.sha256(key.encode()).hexdigest()[:16], 16)
        for shift in (0, 7, 13):
            out[((value >> shift) % bits) // 8] |= 1 << (((value >> shift) % bits) % 8)
    return bytes(out).hex()


def _key_in_signature(key, signature, bits=16384):
    value = int(hashlib.sha256(key.encode()).hexdigest()[:16], 16)
    raw = bytes.fromhex(signature)
    for shift in (0, 7, 13):
        position = (value >> shift) % bits
        if not raw[position // 8] & (1 << (position % 8)):
            return False
    return True


def _date_only(value):
    return (isinstance(value, str) and len(value) == 10
            and value[4] == "-" and value[7] == "-"
            and value.replace("-", "").isdigit())


def _found(lower, upper, basis, **extra):
    """One containment record with a sound interval and a resolved flag."""
    value = {"containment": upper, "containment_lower": lower,
             "containment_upper": upper, "basis": basis,
             "resolved": lower == upper}
    value.update(extra)
    return value


def _gap_days(left, right):
    """Calendar days between two date-only ranges, or None when they touch."""
    if left["end"] < right["start"]:
        return (date.fromisoformat(right["start"])
                - date.fromisoformat(left["end"])).days
    if right["end"] < left["start"]:
        return (date.fromisoformat(left["start"])
                - date.fromisoformat(right["end"])).days
    return None


def overlap(left, right, *, horizon_days=1):
    """Containment of the smaller panel in the larger. Name and order do not matter.

    The result carries ``containment_lower`` and ``containment_upper``. Only a
    resolved pair has equal bounds. A sketch has no false negatives, so an
    exact panel checked against a sketch gives a sound upper bound and a zero
    lower bound: passing keys can be false positives. A sketch never proves
    that two large panels are disjoint, and one excluded key never proves that
    a contained panel is new.

    A date-range proof needs a calendar gap of at least ``horizon_days``. A
    shorter gap can still share a matured target window. Calendar days are
    conservative against market days.
    """
    if type(horizon_days) is not int or not 1 <= horizon_days <= 2520:
        raise LabError("PROGRAMME_HORIZON")
    if left.get("dataset_sha256") and left.get("dataset_sha256") == right.get("dataset_sha256"):
        # A dataset hash identifies the source, not the exact panel. Two large
        # sketch-only panels can share it and still differ. Only identical panel
        # bytes, or exact keys, can certify containment in that case.
        if left.get("panel_sha256") == right.get("panel_sha256"):
            return _found(1.0, 1.0, "PANEL_SHA256")
        if left.get("keys") is None or right.get("keys") is None:
            return _found(0.0, 1.0, "DATASET_SHA256_UNCERTAIN")
        return _found(1.0, 1.0, "DATASET_SHA256")
    # Exact keys decide first. A date proof must never preempt identity when
    # the two observations use different date forms.
    a, b = left.get("keys"), right.get("keys")
    if a is not None and b is not None:
        first, second = set(a), set(b)
        if not first or not second:
            return _found(0.0, 0.0, "EMPTY")
        common = len(first & second)
        value = common / min(len(first), len(second))
        return _found(value, value, "KEYS")
    # A non-overlapping date-only range proves zero containment without a sketch.
    # A timestamp and a date are not compared as strings: 2021-01-05T09:00 is
    # later in text order but not a different day.
    left_start, left_end = left.get("start"), left.get("end")
    right_start, right_end = right.get("start"), right.get("end")
    dates = (left_start, left_end, right_start, right_end)
    if all(_date_only(value) for value in dates):
        gap = _gap_days(left, right)
        if gap is not None and gap >= horizon_days:
            return _found(0.0, 0.0, "DISJOINT_DATE_RANGE")
    if a is not None and right.get("signature"):
        missing = sum(1 for key in a if not _key_in_signature(key, right["signature"]))
        upper = (len(a) - missing) / len(a)
        return _found(0.0, upper, "SIGNATURE_UPPER_BOUND", missing_keys=missing)
    if b is not None and left.get("signature"):
        return overlap(right, left, horizon_days=horizon_days)
    if left.get("signature") and right.get("signature"):
        return _found(0.0, 1.0, "SIGNATURE_UNCERTAIN")
    # No exact identity is available. Fail closed rather than claim separation.
    same_span = (left.get("start") == right.get("start") and left.get("end") == right.get("end")
                 and left.get("entities") == right.get("entities"))
    return _found(0.0, 1.0, "UNMEASURED", same_span=same_span)


def may_reuse(found, threshold=OVERLAP):
    """True only when the upper bound is below the reuse threshold."""
    return found["containment_upper"] < threshold


def proven_disjoint(found):
    """True only when the upper bound is zero."""
    return found["containment_upper"] == 0.0


def _state(root):
    root = Path(root)
    declared = _declaration(root)
    rows = _rows(root)
    runs, exposures = {}, {}
    children, upgrades = {}, []
    for row in rows:
        body, kind = row["body"], row["kind"]
        if kind == "RUN_REGISTERED":
            runs[body["run_id"]] = {
                "run_id": body["run_id"], "campaign_id": body["campaign_id"],
                "plan_sha256": body["plan_sha256"], "output_root": body["output_root"],
                "manifest_path": body.get("manifest_path"),
                "confirmation_dataset_sha256": body.get("confirmation_dataset_sha256"),
                "observation": body.get("observation"), "trials_reserved": body.get("trials", 0),
                "deflation_basis": body.get("deflation_basis"),
                "adaptive": bool(body.get("adaptive")), "parent_run_id": body.get("parent_run_id"),
                "inherited_trials": body.get("inherited_trials", 0),
                "status": "RUNNING", "trials": None, "reason": None, "seq": row["seq"]}
            if body.get("observation"):
                exposures[_exposure_id(body["run_id"])] = {
                    "exposure_id": _exposure_id(body["run_id"]), "run_id": body["run_id"],
                    "dataset_sha256": body["observation"]["dataset_sha256"],
                    "observation": body["observation"], "state": "RESERVED",
                    "outcome": "PENDING", "created_at": row["at"]}
        elif kind == "RUN_FINISHED":
            run = runs.get(body["run_id"])
            if run:
                run["status"], run["trials"] = body["status"], body.get("trials")
        elif kind == "RUN_ABANDONED":
            run = runs.get(body["run_id"])
            if run:
                run["status"], run["reason"] = "ABANDONED", body.get("reason")
            for exposure in exposures.values():
                if exposure["run_id"] == body["run_id"] and exposure["state"] == "RESERVED":
                    exposure["state"] = "RELEASED"
        elif kind == "CONFIRMATION_ACCESSED":
            exposure = exposures.get(body["exposure_id"])
            if exposure:
                exposure["state"] = "ACCESSED"
        elif kind == "CONFIRMATION_RECORDED":
            exposure = exposures.get(body["exposure_id"])
            if exposure:
                exposure["state"] = "ACCESSED"
                exposure["outcome"] = body["status"]
        elif kind == "CONFIRMATION_RELEASED":
            exposure = exposures.get(body["exposure_id"])
            if exposure and exposure["state"] == "RESERVED":
                exposure["state"] = "RELEASED"
        elif kind == "ADAPTIVE_DECLARED":
            # A duplicate declaration must not erase an execution already
            # recorded. The executor refuses the duplicate; this keeps a
            # hand-written journal from rewriting the flag.
            previous = children.get(body["child_id"], {})
            children[body["child_id"]] = {**body,
                                          "executed": bool(previous.get("executed"))}
        elif kind == "ADAPTIVE_EXECUTED":
            if body["child_id"] in children:
                children[body["child_id"]]["executed"] = True
        elif kind == "RESUME_DECLARED":
            run = runs.get(body["run_id"])
            if run and run["status"] == "RUNNING":
                run["status"] = "RESUMED"
            upgrades.append(body)
    return {"declaration": declared, "rows": rows, "runs": runs,
            "exposures": exposures, "children": children, "resumes": upgrades,
            "head": rows[-1]["hash"] if rows else ZERO}


def _exposure_id(run_id):
    return "EX-" + hashlib.sha256(run_id.encode()).hexdigest()[:24]


def load(root):
    return _state(root)


def _blocking_overlap(state, run_id, observed, horizon_days=1):
    for exposure in state["exposures"].values():
        if exposure["run_id"] == run_id or exposure["state"] == "RELEASED":
            continue
        found = overlap(exposure["observation"], observed,
                        horizon_days=horizon_days)
        if not may_reuse(found):
            return exposure, found
    return None, None


def register_run(root, *, run_id, campaign_id, plan_sha256, output_root, manifest_path,
                 confirmation_dataset_sha256=None, confirmation_observation=None,
                 confirmation_horizon_days=1, trials=0, deflation_basis=None,
                 adaptive=False, parent_run_id=None, inherited_trials=0,
                 resume_of=None):
    """Bind one attempt to the programme before it writes its first artifact."""
    root = Path(root)
    K.identifier(run_id, "RUN_ID")
    K.identifier(campaign_id, "CAMPAIGN_ID")
    K.hash_text(plan_sha256, "PLAN_SHA256")
    need(type(trials) is int and 0 <= trials <= 1000000, "PROGRAMME_TRIALS")
    need(type(inherited_trials) is int and 0 <= inherited_trials <= 1000000,
         "PROGRAMME_INHERITED_TRIALS")
    need(type(confirmation_horizon_days) is int
         and 1 <= confirmation_horizon_days <= 2520, "PROGRAMME_HORIZON")
    need(Path(output_root).is_absolute(), "PROGRAMME_OUTPUT_ROOT")
    need(Path(manifest_path).is_absolute(), "PROGRAMME_MANIFEST_PATH")
    if confirmation_observation is not None:
        need(confirmation_dataset_sha256, "PROGRAMME_CONFIRMATION_HASH")
        need(confirmation_observation.get("dataset_sha256") == confirmation_dataset_sha256,
             "PROGRAMME_CONFIRMATION_HASH")
    state = load(root)
    need(run_id not in state["runs"], "PROGRAMME_RUN_EXISTS")
    if resume_of is not None:
        need(resume_of in state["runs"], "PROGRAMME_RESUME_UNKNOWN")
    for run in state["runs"].values():
        if run["plan_sha256"] == plan_sha256 and run["run_id"] != resume_of:
            raise LabError(f"PROGRAMME_PLAN_REUSED: {run['run_id']}")
    if confirmation_observation is not None:
        exposure, found = _blocking_overlap(state, run_id, confirmation_observation,
                                            confirmation_horizon_days)
        if exposure is not None:
            raise LabError(
                f"PROGRAMME_CONFIRMATION_REUSED: run {exposure['run_id']} state "
                f"{exposure['state']} overlap_upper {found['containment_upper']:.3f} "
                f"({found['basis']})")
    body = {"run_id": run_id, "campaign_id": campaign_id, "plan_sha256": plan_sha256,
            "output_root": str(Path(output_root).resolve()),
            "manifest_path": str(Path(manifest_path).resolve()),
            "confirmation_dataset_sha256": confirmation_dataset_sha256,
            "confirmation_horizon_days": confirmation_horizon_days,
            "observation": confirmation_observation, "trials": trials,
            "deflation_basis": deflation_basis, "adaptive": bool(adaptive),
            "parent_run_id": parent_run_id, "inherited_trials": inherited_trials,
            "resume_of": resume_of}
    append(root, "RUN_REGISTERED", body)
    return {"status": "REGISTERED", "run_id": run_id, "exposures": [
        item for item in load(root)["exposures"].values() if item["run_id"] == run_id],
        "authorises": []}


def finish_run(root, run_id, *, status, trials, classifications=None):
    need(status in {"COMPLETE", "FAILED"}, "PROGRAMME_RUN_STATUS")
    need(type(trials) is int and trials >= 0, "PROGRAMME_TRIALS")
    state = load(root)
    run = state["runs"].get(run_id)
    need(run is not None, "PROGRAMME_UNKNOWN_RUN")
    need(run["status"] in {"RUNNING", "RESUMED"}, f"PROGRAMME_RUN_CLOSED: {run['status']}")
    append(root, "RUN_FINISHED", {"run_id": run_id, "status": status, "trials": trials,
                                  "classifications": classifications or {}})
    if status == "COMPLETE":
        # A completed attempt that never read its confirmation panel touched no
        # outcome. Releasing the reservation is safe and keeps the panel usable.
        for exposure in load(root)["exposures"].values():
            if exposure["run_id"] == run_id and exposure["state"] == "RESERVED":
                append(root, "CONFIRMATION_RELEASED",
                       {"exposure_id": exposure["exposure_id"],
                        "reason": "NO_CONFIRMATION_ATTEMPTED"})
    return load(root)["runs"][run_id]


def abandon(root, run_id, reason):
    state = load(root)
    need(run_id in state["runs"], "PROGRAMME_UNKNOWN_RUN")
    append(root, "RUN_ABANDONED", {"run_id": run_id, "reason": str(reason)[:300]})
    return load(root)["runs"][run_id]


def access_confirmation(root, run_id, observed, *, horizon_days=1):
    """Consume the panel at the first read of an outcome. Permanent."""
    state = load(root)
    run = state["runs"].get(run_id)
    need(run is not None, "PROGRAMME_UNKNOWN_RUN")
    exposure = next((item for item in state["exposures"].values()
                     if item["run_id"] == run_id), None)
    need(exposure is not None, "PROGRAMME_CONFIRMATION_UNBOUND")
    need(exposure["state"] != "RELEASED", "PROGRAMME_CONFIRMATION_RELEASED")
    bound = exposure["observation"]
    need(observed.get("dataset_sha256") == bound.get("dataset_sha256"),
         "PROGRAMME_CONFIRMATION_CHANGED")
    found = overlap(bound, observed, horizon_days=horizon_days)
    # A sketch-only observation cannot prove that the panel is the registered
    # one. Require identical panel bytes. This also catches two different large
    # panels that share a dataset hash, which the dataset shortcut cannot see.
    if bound.get("keys") is None or observed.get("keys") is None \
            or not found.get("resolved"):
        need(observed.get("panel_sha256") == bound.get("panel_sha256"),
             "PROGRAMME_CONFIRMATION_UNRESOLVED_IDENTITY")
    need(found["containment_lower"] >= OVERLAP, "PROGRAMME_CONFIRMATION_CHANGED")
    if exposure["state"] == "ACCESSED":
        return exposure
    append(root, "CONFIRMATION_ACCESSED", {"exposure_id": exposure["exposure_id"],
                                           "run_id": run_id})
    return load(root)["exposures"][exposure["exposure_id"]]


def record_confirmation(root, run_id, status, basis=None):
    # The outcome accepts every claim status plus execution outcomes. A
    # scientific inconclusive state is not a failure. Old rows stay valid.
    from . import claims as CL
    need(status in set(CL.STATUSES) | {"INTERRUPTED", "ABANDONED", "OPERATIONAL_FAILURE"},
         "PROGRAMME_CONFIRMATION_STATUS")
    state = load(root)
    exposure = next((item for item in state["exposures"].values()
                     if item["run_id"] == run_id), None)
    need(exposure is not None, "PROGRAMME_CONFIRMATION_UNBOUND")
    need(exposure["state"] == "ACCESSED", "PROGRAMME_CONFIRMATION_NOT_ACCESSED")
    # One outcome per panel. A later row must never replace a rejection with a
    # confirmation, or the other way round.
    need(exposure["outcome"] == "PENDING",
         f"PROGRAMME_CONFIRMATION_RECORDED: {exposure['outcome']}")
    append(root, "CONFIRMATION_RECORDED",
           {"exposure_id": exposure["exposure_id"], "run_id": run_id,
            "status": status, "basis": basis})
    return load(root)["exposures"][exposure["exposure_id"]]


def _verified_completion(out, plan):
    """Completed investigation ids, from the plan, the ledger and the result bodies."""
    from . import campaign as C
    out = Path(out)
    ledger = L.Ledger(out / "trials.jsonl")
    ledger_rows = ledger.load()
    by_experiment = {}
    for row in ledger_rows:
        record = row["record"]
        by_experiment.setdefault(record["experiment_id"], []).append(record)
    completed, remaining, reason = [], [], {}
    for experiment in plan["experiments"]:
        identifier = experiment["id"]
        records = by_experiment.get(identifier, [])
        folder = out / "work" / identifier
        files = {}
        for path in sorted(folder.rglob("result.json")) if folder.is_dir() else []:
            try:
                value = read_json(path)
            except (OSError, ValueError):
                continue
            if value.get("result_sha256"):
                files[value["result_sha256"]] = path
        deepest, ok, detail, base_result = None, True, None, None
        for stage in ("crucible", "whetstone", "temper"):
            rows = [row for row in records
                    if row["stage"] == stage.upper() and row.get("result_sha256")]
            if not rows:
                if deepest is None:
                    ok, detail = False, f"LEDGER_MISSING:{stage}"
                break
            for position, row in enumerate(rows):
                path = files.get(row["result_sha256"])
                if path is None:
                    ok, detail = False, f"RESULT_MISSING:{stage}"
                    break
                try:
                    C._verify_result(path, row["result_sha256"])
                except (OSError, ValueError) as error:
                    ok, detail = False, f"RESULT_CHANGED:{stage}:{str(error)[:120]}"
                    break
                if position == 0:
                    base_result = path
            if not ok:
                break
            deepest = stage
        if ok and deepest is not None and deepest != "temper":
            # A stage that did not reach its success classification stops the
            # declared pipeline by design. That investigation is complete with
            # a negative result; it must not be re-run as if it were torn.
            result = read_json(base_result)
            if result.get("classification") == C.STAGE_SUCCESS[deepest]:
                ok, detail = False, f"NEXT_STAGE_MISSING:{deepest}"
        if ok:
            completed.append(identifier)
        else:
            remaining.append(identifier)
            reason[identifier] = detail
    # A configuration is a trial; a ledger row is one stage-run invocation,
    # including a tuning search and each cost variant. The two units are not
    # interchangeable, so both are returned and spent separately.
    return (completed, remaining, reason,
            ledger.count(plan["campaign_id"])["configurations"], len(ledger_rows))


def resume_contract(root, run_id, *, for_run=None):
    """What a resume may keep, what it must run, and what it must not touch."""
    state = load(root)
    run = state["runs"].get(run_id)
    need(run is not None, "PROGRAMME_UNKNOWN_RUN")
    blockers = []
    out = Path(run["output_root"])
    plan_path = out / "plan.json"
    if not plan_path.is_file():
        blockers.append("PLAN_MISSING")
        return {"schema": RESUME_SCHEMA, "run_id": run_id,                 "original_plan_sha256":
                run["plan_sha256"], "completed": [], "remaining": [], "trials_spent": 0,
                "stage_runs_spent": 0,
                "exposure_state": _exposure_state(state, run_id), "blockers": blockers,
                "resume_allowed": False, "authorises": []}
    plan = read_json(plan_path)
    body = {key: value for key, value in plan.items()
            if key not in {"plan_sha256", "owner", "created_at_utc"}}
    if digest(body) != run["plan_sha256"]:
        blockers.append("PLAN_CONTENT_CHANGED")
    completed, remaining, reason, spent, stage_runs = _verified_completion(out, plan)
    declared = [row for row in state["resumes"] if row["run_id"] == run_id]
    if declared and not any(row.get("new_run_id") == for_run for row in declared):
        blockers.append("ALREADY_RESUMED")
    if run["status"] == "COMPLETE":
        blockers.append("ALREADY_COMPLETE")
    elif run["status"] not in {"RUNNING", "RESUMED", "ABANDONED"}:
        blockers.append(f"RUN_STATUS:{run['status']}")
    if not remaining:
        blockers.append("NOTHING_TO_RESUME")
    if (out / "confirmation.json").is_file():
        blockers.append("CONFIRMATION_ALREADY_RECORDED")
    return K.validate(RESUME_SCHEMA, {
        "schema": RESUME_SCHEMA, "run_id": run_id,
        "original_plan_sha256": run["plan_sha256"], "completed": completed,
        "remaining": remaining, "trials_spent": spent,
        "stage_runs_spent": stage_runs,
        "exposure_state": _exposure_state(state, run_id),
        "blockers": sorted(set(blockers)), "resume_allowed": not blockers,
        "reasons": reason, "authorises": []})


def _exposure_state(state, run_id):
    exposure = next((item for item in state["exposures"].values()
                     if item["run_id"] == run_id), None)
    return exposure["state"] if exposure else "NONE"


def resume_run(root, run_id, out, owner, *, campaign_id=None):
    """Build and execute a resume manifest for the remaining investigations.

    The new attempt has its own plan hash, its own output root and an immutable
    link to the original plan. It inherits the original approval's scope, keeps
    the spent trial count in the plan, and drops a confirmation panel whose
    outcomes were already read.
    """
    from . import campaign as C
    contract = resume_contract(root, run_id)
    if not contract["resume_allowed"]:
        raise LabError("PROGRAMME_RESUME_REFUSED: " + ",".join(contract["blockers"]))
    state = load(root)
    run = state["runs"][run_id]
    original_path = Path(run["manifest_path"])
    need(original_path.is_file(), "PROGRAMME_MANIFEST_MISSING")
    original = C._validate(read_json(original_path), original_path.parent)
    base = original_path.parent
    remaining = set(contract["remaining"])
    experiments = [{key: value for key, value in experiment.items()
                    if not key.startswith("_")}
                   for experiment in original["experiments"] if experiment["id"] in remaining]
    attempt = 1 + sum(1 for item in state["resumes"] if item["run_id"] == run_id)
    new_id = campaign_id or f"{original['campaign_id']}-R{attempt}"
    need(len(new_id) <= 60, "PROGRAMME_CAMPAIGN_ID")
    value = json.loads(json.dumps({key: item for key, item in original.items()
                                   if not key.startswith("_")}))
    value["campaign_id"] = new_id
    value["experiments"] = experiments
    value["rules"] = {key: item for key, item in value["rules"].items()
                      if not key.startswith("_")}
    if isinstance(value["rules"].get("confirmation"), dict):
        value["rules"]["confirmation"] = {
            key: item for key, item in value["rules"]["confirmation"].items()
            if not key.startswith("_")}
    value["programme"] = {key: value["programme"][key] for key in ("root", "programme_id")}
    value["rules"]["max_experiments"] = len(experiments)
    spent = contract["trials_spent"]
    stage_runs_spent = contract["stage_runs_spent"]
    value["rules"]["max_stage_runs"] = max(
        int(original["rules"]["max_stage_runs"]) - stage_runs_spent, 1)
    value["rules"].pop("battle", None)
    confirmation_available = contract["exposure_state"] != "ACCESSED"
    if not confirmation_available:
        value["rules"].pop("confirmation", None)
    # The resume manifest lives beside the original, so every relative dataset,
    # spec and programme path keeps exactly the meaning it had at approval.
    value["resume"] = {"run_id": run_id, "original_plan_sha256": run["plan_sha256"],
                       "completed": contract["completed"], "inherited_trials": spent,
                       "stage_runs_inherited": stage_runs_spent,
                       "attempt": attempt, "confirmation_available": confirmation_available}
    out = Path(out)
    manifest_path = base / f"resume-{attempt}.json"
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    K.atomic_write_once(manifest_path, raw)
    checked = C.check(manifest_path)
    append(root, "RESUME_DECLARED", {
        "run_id": run_id, "new_run_id": new_id, "original_plan_sha256": run["plan_sha256"],
        "completed": contract["completed"], "remaining": contract["remaining"],
        "inherited_trials": spent, "attempt": attempt})
    for exposure in state["exposures"].values():
        if exposure["run_id"] == run_id and exposure["state"] == "RESERVED":
            append(root, "CONFIRMATION_RELEASED",
                   {"exposure_id": exposure["exposure_id"], "reason": "RESUMED"})
    # The conductor registers the new attempt itself, with the observation it
    # re-derives from the verified confirmation manifest. A second registration
    # here would be a duplicate binding, not extra safety.
    summary = C.run(manifest_path, out, owner, checked["plan_sha256"])
    return {"status": summary["status"], "campaign_id": new_id,
            "plan_sha256": checked["plan_sha256"], "completed_before": contract["completed"],
            "remaining_before": contract["remaining"], "summary": summary["status"],
            "confirmation_available": confirmation_available, "authorises": []}

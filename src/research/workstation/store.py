"""State, orchestration and read models for the Forgehall workstation.

The store is a thin, auditable layer over the existing Lab. It:

* writes owner-declared objectives in the workstation workspace;
* scaffolds one declared SYNTHETIC campaign per objective with the Lab demo
  generator (no stage is executed by the scaffold);
* binds that campaign to a real, nested Lab programme declaration;
* asks ``campaign.check`` for the exact plan hash;
* starts the existing ``lab_v1`` conductor in a subprocess after the owner
  types that hash;
* reads recorded artifacts for the screens.

It never writes a stage result, edits a recorded artifact, approves a scientific
claim or grants authority. Every build is stamped SYNTHETIC by the Lab itself.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.lab_v1 import BANNER as LAB_BANNER
from src.research.lab_v1 import __main__ as LAB_DEMO
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import programme as P

from src.research.intelligence_v1 import evidence_v1 as EV
from src.research.intelligence_v1.knowledge import Index
from src.research.lab_v1.memory import load_records
from src.research.spec import digest
from . import live, scout
from . import BANNER, DEFAULT_ROOT, VERSION, WorkstationError, need

OBJECTIVE_SCHEMA = "WORKSTATION_OBJECTIVE_V001"
BUILD_SCHEMA = "WORKSTATION_BUILD_V001"
RUN_SCHEMA = "WORKSTATION_RUN_V001"
EXPERIMENTS = 3
SAFE_ID = re.compile(r"[A-Z0-9][A-Z0-9-]{2,63}\Z")
MAX_LOG_LINES = 120
STAGE_LABELS = (("CRUCIBLE", "CRUCIBLE"), ("WHETSTONE", "WHETSTONE"),
                ("TEMPER", "TEMPER"), ("CONFIRMATION", "CONFIRMATION"))
STAGE_STAGES = ("CRUCIBLE", "WHETSTONE", "TEMPER", "CONFIRMATION")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read(path, default=None):
    path = Path(path)
    if not path.is_file():
        return default
    try:
        return read_json(path)
    except (OSError, ValueError):
        return default


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    temp.write_bytes(raw)
    os.replace(temp, path)


def _clean_text(value, where, minimum=1, maximum=2000):
    need(isinstance(value, str), f"{where}_TEXT")
    value = " ".join(value.replace("\r", "\n").split())
    need(len(value) >= minimum, f"{where}_SHORT")
    need(len(value) <= maximum, f"{where}_LONG")
    return value


def _id(value):
    need(isinstance(value, str) and SAFE_ID.fullmatch(value), "ID_INVALID")
    return value


def _relative(path, base):
    try:
        return Path(path).resolve().relative_to(Path(base).resolve()).as_posix()
    except (OSError, ValueError):
        return Path(path).as_posix()


def _posix(value):
    return str(value or "").replace("\\", "/")


def _mae(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if value == value else None


def _series_equity(rows):
    points, level = [], 1.0
    for row in rows or []:
        value = _mae((row or {}).get("return"))
        if value is None:
            continue
        level *= 1.0 + value
        points.append(level)
    if not points:
        return []
    if len(points) > 240:
        stride = len(points) / 240.0
        points = [points[min(len(points) - 1, int(index * stride))] for index in range(240)]
    return [round(point, 6) for point in points]


def _series_ic(rows):
    out = []
    for row in rows or []:
        value = _mae((row or {}).get("ic"))
        if value is None:
            continue
        out.append({"date": str(row.get("date") or ""), "ic": round(value, 6)})
    if len(out) > 90:
        stride = len(out) / 90.0
        out = [out[min(len(out) - 1, int(index * stride))] for index in range(90)]
    return out


def _repo_state(repo):
    git = Path(repo) / ".git"
    branch, head = "UNKNOWN", ""
    try:
        raw = (git / "HEAD").read_text(encoding="utf-8").strip()
        if raw.startswith("ref: "):
            ref = raw[5:]
            branch = ref.removeprefix("refs/heads/")
            target = git / ref
            if target.is_file():
                head = target.read_text(encoding="utf-8").strip()
            else:
                for line in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
                    if line and not line.startswith(("#", "^")) and line.endswith(" " + ref):
                        head = line.split()[0]
                        break
        else:
            head = raw
            branch = "DETACHED"
    except OSError:
        pass
    return {"branch": branch, "head": head[:12] if head else "", "root": Path(repo).name}


def _check_clean(checked):
    """The check fields an operator needs, without the full stage table."""
    return {
        "status": checked.get("status"),
        "campaign_id": checked.get("campaign_id"),
        "plan_sha256": checked.get("plan_sha256"),
        "dataset_sha256": checked.get("dataset_sha256"),
        "experiments": checked.get("experiments"),
        "policy": checked.get("policy"),
        "selection_unit": checked.get("selection_unit"),
        "budget": checked.get("budget") or {},
        "reservation": checked.get("reservation") or {},
        "authorises": [],
    }


class Store:
    """One local workspace. All writes stay under ``root``."""

    def __init__(self, root=None, repo=None):
        self.repo = Path(repo or Path(__file__).resolve().parents[3]).resolve()
        self.root = Path(root or (self.repo / DEFAULT_ROOT)).resolve()
        self.objectives = self.root / "objectives"
        self.builds = self.root / "builds"
        for folder in (self.root, self.objectives, self.builds):
            folder.mkdir(parents=True, exist_ok=True)
        self.web = Path(__file__).resolve().parent / "web"
        self._lock = threading.RLock()
        self._evidence_jobs = set()
        self._procs = {}

    # ------------------------------------------------------------- objectives
    def _objective_path(self, objective_id):
        return self.objectives / f"{_id(objective_id)}.json"

    def create_objective(self, question, owner, *, scout_request=None):
        question = _clean_text(question, "QUESTION", 12, 600)
        owner = _clean_text(owner, "OWNER", 2, 80)
        with self._lock:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
            while True:
                objective_id = f"OBJ-{stamp}-{uuid.uuid4().hex[:4].upper()}"
                path = self._objective_path(objective_id)
                if not path.exists() and not (self.root / "scout" / objective_id).exists():
                    break
            value = {"schema": OBJECTIVE_SCHEMA, "objective_id": objective_id,
                     "question": question, "owner": owner,
                     "claim_grade": "EXPLORATORY", "created_at": _now(),
                     "build_id": None, "fixture_declared": "SYNTHETIC",
                     "authorises": []}
            if scout_request is not None:
                need(isinstance(scout_request, dict) and set(scout_request) in ({"focus", "limit"}, {"focus", "limit", "prior"}),
                     "SCOUT_OPTIONS")
                root = self.root / "scout" / objective_id
                index = None
                prior = scout_request.get("prior")
                if "prior" in scout_request:
                    meta = self._build_meta(prior)
                    need(meta and meta["fixture"] == "SYNTHETIC"
                         and self.run_state(prior)["state"] == "COMPLETE"
                         and self._verify(prior)["status"] == "VERIFIED", "SCOUT_PRIOR_NOT_VERIFIED")
                    memory = load_records(self._run_dir(prior))
                    need(memory and all(row.get("evidence_grade") == "SYNTHETIC" for row in memory),
                         "SCOUT_PRIOR_MEMORY")
                    index = Index(memory)
                root.mkdir(parents=True)
                review = scout.rehearse(root, value, index=index, **scout_request)
                _write(root / "review.json", review)
                value["scout_sha256"] = digest(review)
            _write(path, value)
        return self._objective_view(value)

    def scout_review(self, objective):
        if "scout_sha256" not in objective:
            return None
        root = self.root / "scout" / _id(objective["objective_id"])
        review = read_json(root / "review.json")
        need(digest(review) == objective["scout_sha256"] and
             all(review[key] == objective[key] for key in ("owner", "question", "objective_id")),
             "SCOUT_REVIEW_CHANGED")
        return review

    def blind_sheet(self, objective_id):
        review = self.scout_review(self.get_objective(objective_id))
        need(review and review["comparison"], "NO_COMPARISON")
        sheet = read_json(self.root / "scout" / _id(objective_id) / "blind.json")
        need(digest(sheet) == review["comparison"]["sheet_sha256"], "BLIND_SHEET_CHANGED")
        return {"items": sheet["items"], "fixture": "SYNTHETIC", "authorises": []}

    def objectives_list(self):
        rows = []
        for path in sorted(self.objectives.glob("*.json")):
            value = _read(path)
            if isinstance(value, dict) and value.get("schema") == OBJECTIVE_SCHEMA:
                rows.append(self._objective_view(value, summary=True))
        rows.sort(key=lambda row: row["created_at"], reverse=True)
        return {"items": rows, "count": len(rows),
                "drafts": sum(1 for row in rows if not row["build_id"]),
                "at_anvil": sum(1 for row in rows if row["status"] == "AT_ANVIL"),
                "active": sum(1 for row in rows if row["status"] == "RUNNING"),
                "complete": sum(1 for row in rows if row["status"] == "COMPLETE")}

    def _objective_view(self, value, *, summary=False):
        build_id = value.get("build_id")
        status = "DRAFT"
        progress = None
        build = None
        if build_id:
            build = self._build_meta(build_id)
            if build:
                run = self.run_state(build_id)
                status = {"NOT_RUN": "AT_ANVIL", "RUNNING": "RUNNING",
                          "COMPLETE": "COMPLETE", "FAILED": "FAILED",
                          "INTERRUPTED": "INTERRUPTED"}.get(run["state"], "AT_ANVIL")
                progress = self._progress(build_id)
        return {"objective_id": value["objective_id"], "question": value["question"],
                "has_scout": "scout_sha256" in value,
                "scout": None if summary else self.scout_review(value),
                "owner": value["owner"], "claim_grade": value.get("claim_grade"),
                "created_at": value["created_at"], "build_id": build_id,
                "status": status, "fixture": (build or {}).get("fixture", "SYNTHETIC"),
                "scout_mode": value.get("scout_mode") or (
                    "SCRIPTED" if "scout_sha256" in value else "NONE"),
                "provider": value.get("provider"),
                "plan_sha256": (build or {}).get("plan_sha256"),
                "progress": progress,
                "confirmation": (progress or {}).get("confirmation")}

    def get_objective(self, objective_id):
        value = _read(self._objective_path(objective_id))
        need(isinstance(value, dict), "OBJECTIVE_UNKNOWN")
        return value

    # ---------------------------------------------------------------- builds
    def _build_dir(self, build_id):
        return self.builds / _id(build_id)

    def _build_meta(self, build_id):
        value = _read(self._build_dir(build_id) / "workstation.json")
        return value if isinstance(value, dict) and value.get("schema") == BUILD_SCHEMA else None

    def _all_build_meta(self):
        rows = []
        for folder in sorted(self.builds.iterdir() if self.builds.is_dir() else []):
            meta = _read(folder / "workstation.json")
            if isinstance(meta, dict) and meta.get("schema") == BUILD_SCHEMA:
                rows.append(meta)
        return rows

    def create_build(self, objective_id, *, dataset_manifest=None, folds=None,
                     max_stage_runs=None):
        with self._lock:
            objective = self.get_objective(objective_id)
            need(not objective.get("build_id"), "OBJECTIVE_ALREADY_BUILT")
            review = self.scout_review(objective)
            if review and review.get("fixture") == live.LIVE_FIXTURE \
                    and dataset_manifest is None:
                raise WorkstationError(
                    "BUILD_DATASET_REQUIRED: a live review needs a verified dataset")
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
            while True:
                build_id = f"CAM-{stamp}-{uuid.uuid4().hex[:4].upper()}"
                build_dir = self._build_dir(build_id)
                if not build_dir.exists():
                    break
            try:
                campaign_path = build_dir / "campaign.json"
                live_meta = None
                if dataset_manifest is not None:
                    need(review is not None, "BUILD_REVIEW_REQUIRED")
                    need(review.get("fixture") == live.LIVE_FIXTURE,
                         "BUILD_REVIEW_NOT_LIVE")
                    build_dir.mkdir(parents=True)
                    P.create(build_dir / "programme",
                             programme_id=objective["objective_id"],
                             owner=objective["owner"], question=objective["question"],
                             claim_grade=objective.get("claim_grade", "EXPLORATORY"))
                    live_meta = live.compile_campaign(
                        build_dir, objective, build_id, review, dataset_manifest,
                        folds, max_stage_runs)
                else:
                    if not review:
                        LAB_DEMO.demo(build_dir, experiments=EXPERIMENTS, execute=False,
                                      incremental=True)
                        shutil.rmtree(build_dir / "programme")
                    P.create(build_dir / "programme",
                             programme_id=objective["objective_id"],
                             owner=objective["owner"], question=objective["question"],
                             claim_grade=objective.get("claim_grade", "EXPLORATORY"))
                    if review:
                        scout.compile_review(build_dir, objective, build_id, review)
                    else:
                        campaign = read_json(campaign_path)
                        campaign["campaign_id"] = build_id
                        campaign["question"] = objective["question"]
                        campaign["programme"] = {"root": "programme",
                                                 "programme_id": objective["objective_id"]}
                        _write(campaign_path, campaign)
                checked = C.check(campaign_path)
                need(checked.get("status") == "READY",
                     f"PLAN_REFUSED: {checked.get('status')}")
                clean = _check_clean(checked)
                fixture = live_meta["fixture"] if live_meta else "SYNTHETIC"
                meta = {"schema": BUILD_SCHEMA, "build_id": build_id,
                        "objective_id": objective["objective_id"],
                        "programme_id": objective["objective_id"],
                        "created_at": _now(), "fixture": fixture,
                        "experiments": len(review["cards"]) if review else EXPERIMENTS,
                        "check": clean,
                        "plan_sha256": clean["plan_sha256"],
                        "dataset_sha256": clean["dataset_sha256"],
                        "policy": clean["policy"],
                        "notes": (["Live Scout review on a verified dataset.",
                                   "Stages run only after the owner seals this billet."]
                                  if live_meta else
                                  ["Synthetic Scout rehearsal." if review else
                                   "Synthetic calibration scaffold from lab_v1 demo.",
                                   "Stages run only after the owner seals this billet."]),
                        "authorises": []}
                if live_meta:
                    # The build keeps the exact review it was compiled from. The
                    # objective review can later change; this copy is the bound
                    # input that check_build and seal_build re-read.
                    _write(build_dir / "review.json", review)
                    meta["review_sha256"] = review.get("review_sha256")
                    meta["dataset_id"] = live_meta.get("dataset_id")
                    meta["dataset_manifest"] = live_meta.get("dataset_manifest")
                    meta["provider"] = live_meta.get("provider")
                    meta["provider_usage"] = live_meta.get("usage")
                _write(build_dir / "workstation.json", meta)
            except Exception:
                shutil.rmtree(build_dir, ignore_errors=True)
                raise
            objective["build_id"] = build_id
            _write(self._objective_path(objective["objective_id"]), objective)
        return self.build_detail(build_id)

    # -------------------------------------------------------- live operation
    def provider_settings(self):
        return live.describe(self.root)

    def save_provider(self, body):
        with self._lock:
            return live.save(self.root, body)

    def datasets(self):
        return live.datasets(self.root)

    def register_dataset(self, manifest):
        with self._lock:
            return live.register(self.root, manifest)

    def dataset_folds(self, index):
        return live.suggest_folds(self.root, index)

    def live_scout(self, objective_id, *, ceilings=None, catalogue=None,
                   transport=None):
        """Run one live Scout for a declared objective. Writes one review."""
        with self._lock:
            objective = self.get_objective(objective_id)
            need(not objective.get("build_id"), "OBJECTIVE_ALREADY_BUILT")
            need("scout_sha256" not in objective, "SCOUT_ALREADY_RECORDED")
            folder = self.root / "scout" / _id(objective_id)
            need(not (folder / "review.json").exists(), "SCOUT_ALREADY_RECORDED")
            config = live.load(self.root, required=True)
            folder.mkdir(parents=True, exist_ok=True)
            review = live.run_scout(folder, objective, config=config,
                                    workspace_root=self.root, ceilings=ceilings,
                                    catalogue=catalogue, transport_override=transport)
            _write(folder / "review.json", review)
            objective["scout_sha256"] = digest(review)
            objective["scout_mode"] = "LIVE"
            objective["fixture_declared"] = review["fixture"]
            objective["provider"] = review["provider"]
            objective["usage"] = review["usage"]
            _write(self._objective_path(objective_id), objective)
        return review

    def builds_list(self):
        rows = []
        for meta in self._all_build_meta():
            objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
            run = self.run_state(meta["build_id"])
            rows.append({
                "build_id": meta["build_id"], "objective_id": meta.get("objective_id"),
                "question": objective.get("question", ""), "owner": objective.get("owner", ""),
                "created_at": meta.get("created_at"), "fixture": meta.get("fixture", "SYNTHETIC"),
                "dataset_id": meta.get("dataset_id"),
                "experiments": meta.get("experiments"), "plan_sha256": meta.get("plan_sha256"),
                "dataset_sha256": meta.get("dataset_sha256"),
                "check": meta.get("check") or {}, "run": run,
            })
        rows.sort(key=lambda row: row["created_at"] or "", reverse=True)
        return {"items": rows, "count": len(rows),
                "ready": sum(1 for row in rows if row["run"]["state"] == "NOT_RUN"),
                "running": sum(1 for row in rows if row["run"]["state"] == "RUNNING"),
                "complete": sum(1 for row in rows if row["run"]["state"] == "COMPLETE")}

    def build_detail(self, build_id):
        meta = self._build_meta(build_id)
        need(meta is not None, "BUILD_UNKNOWN")
        objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
        plan = _read(self._build_dir(build_id) / "campaign.json", {}) or {}
        run = self.run_state(build_id)
        experiments = []
        for row in plan.get("experiments") or []:
            hypothesis = row.get("hypothesis") or {}
            experiments.append({
                "id": row.get("id"), "family": row.get("family"),
                "hypothesis_id": row.get("hypothesis_id"),
                "review_tier": row.get("review_tier", "STANDARD"),
                "statement": hypothesis.get("statement"),
                "direction": hypothesis.get("direction"),
                "falsifier": hypothesis.get("falsifier"),
                "tags": row.get("tags") or [],
            })
        return {"build_id": meta["build_id"], "objective_id": meta.get("objective_id"),
                "question": objective.get("question") or plan.get("question"),
                "owner": objective.get("owner"), "claim_grade": objective.get("claim_grade"),
                "created_at": meta.get("created_at"), "fixture": meta.get("fixture"),
                "plan_sha256": meta.get("plan_sha256"),
                "dataset_sha256": meta.get("dataset_sha256"),
                "check": meta.get("check") or {}, "run": run,
                "experiments": experiments, "policy": meta.get("policy"),
                "programme_id": meta.get("programme_id"),
                "rules": {key: (plan.get("rules") or {}).get(key) for key in
                          ("max_experiments", "max_stage_runs", "maximum_pbo",
                           "cost_multipliers", "claim_grade", "battle")},
                "dataset": plan.get("dataset"), "selection": plan.get("selection"),
                "scout": self.scout_review(objective),
                "dataset_id": meta.get("dataset_id"),
                "dataset_manifest": meta.get("dataset_manifest"),
                "provider": meta.get("provider"),
                "provider_usage": meta.get("provider_usage"),
                "synthetic": meta.get("fixture") == "SYNTHETIC",
                "notes": meta.get("notes") or [],
                "sealed": run["state"] != "NOT_RUN"}

    def check_build(self, build_id):
        meta = self._build_meta(build_id)
        need(meta is not None, "BUILD_UNKNOWN")
        campaign = self._build_dir(build_id) / "campaign.json"
        objective = self.get_objective(meta["objective_id"])
        review = self.scout_review(objective)
        if review:
            bound = campaign.parent / "review.json"
            need(bound.is_file(), "SCOUT_REVIEW_MISSING")
            need(read_json(bound) == review, "SCOUT_REVIEW_CHANGED")
        need(campaign.is_file(), "CAMPAIGN_MISSING")
        try:
            checked = C.check(campaign)
        except (ValueError, OSError, KeyError, TypeError) as error:
            raise WorkstationError(f"CHECK_REFUSED: {str(error)[:300]}") from error
        clean = _check_clean(checked)
        if clean["status"] == "READY" and self.run_state(build_id)["state"] == "NOT_RUN":
            changed = clean["plan_sha256"] != meta.get("plan_sha256")
            meta["check"] = clean
            meta["plan_sha256"] = clean["plan_sha256"]
            meta["dataset_sha256"] = clean["dataset_sha256"]
            meta["policy"] = clean["policy"]
            _write(self._build_dir(build_id) / "workstation.json", meta)
            return {"status": "READY", "check": clean, "changed": changed}
        return {"status": clean["status"], "check": clean, "changed": False}

    # ------------------------------------------------------------------- runs
    def _run_dir(self, build_id):
        return self._build_dir(build_id) / "run"

    def _run_meta(self, build_id):
        value = _read(self._build_dir(build_id) / "run.json")
        return value if isinstance(value, dict) and value.get("schema") == RUN_SCHEMA else None

    def _refresh_run(self, build_id):
        proc = self._procs.get(build_id)
        if proc is None:
            return
        code = proc.poll()
        if code is None:
            return
        meta = self._run_meta(build_id) or {"schema": RUN_SCHEMA, "build_id": build_id}
        summary = self._run_dir(build_id) / "summary.json"
        meta["state"] = "COMPLETE" if summary.is_file() else "FAILED"
        meta["exit_code"] = code
        meta["finished_at"] = _now()
        _write(self._build_dir(build_id) / "run.json", meta)
        self._procs.pop(build_id, None)
        if summary.is_file():
            self._capture_completed_evidence(build_id)

    def _capture_completed_evidence(self, build_id):
        """Capture once, after completion; a failed capture stays visible."""
        build_dir = self._build_dir(build_id)
        if (build_dir / "evidence.json").is_file() or build_id in self._evidence_jobs:
            return
        self._evidence_jobs.add(build_id)
        try:
            self.capture_evidence(build_id)
        except Exception as error:  # an evidence failure must not hide the run
            _write(build_dir / "evidence-attempt.json",
                   {"status": "FAILED", "at": _now(),
                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
        finally:
            self._evidence_jobs.discard(build_id)

    def run_state(self, build_id):
        need(self._build_meta(build_id) is not None, "BUILD_UNKNOWN")
        self._refresh_run(build_id)
        meta = self._run_meta(build_id)
        if meta is None:
            return {"state": "NOT_RUN", "started_at": None, "finished_at": None,
                    "summary": False, "log": False}
        run_dir = self._run_dir(build_id)
        has_summary = (run_dir / "summary.json").is_file()
        state = meta.get("state", "STARTED")
        if build_id in self._procs:
            state = "RUNNING"
        elif has_summary:
            state = "COMPLETE"
        elif state in {"STARTED", "RUNNING"}:
            state = "INTERRUPTED"
        if has_summary:
            # Also covers a process restarted after the conductor finished.
            self._capture_completed_evidence(build_id)
        return {"state": state, "started_at": meta.get("started_at"),
                "finished_at": meta.get("finished_at"), "owner": meta.get("owner"),
                "exit_code": meta.get("exit_code"), "pid": meta.get("pid"),
                "plan_sha256": meta.get("plan_sha256"),
                "summary": has_summary, "log": (run_dir.parent / "run.log").is_file()}

    def seal_build(self, build_id, owner, confirm):
        meta = self._build_meta(build_id)
        need(meta is not None, "BUILD_UNKNOWN")
        objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
        owner = _clean_text(owner, "OWNER", 2, 80)
        need(owner == objective.get("owner"),
             "OWNER_MISMATCH: the typed name must match the programme declaration")
        need(isinstance(confirm, str) and confirm.strip(), "HASH_REQUIRED")
        confirm = confirm.strip()
        with self._lock:
            need(self.run_state(build_id)["state"] == "NOT_RUN", "RUN_ALREADY_SEALED")
            checked = self.check_build(build_id)["check"]
            need(checked.get("status") == "READY", "PLAN_REFUSED")
            need(confirm == checked.get("plan_sha256"),
                 "APPROVAL_REQUIRED: the plan hash does not match")
            build_dir = self._build_dir(build_id)
            log_path = build_dir / "run.log"
            log_handle = log_path.open("wb")
            command = [sys.executable, "-m", "src.research.lab_v1", "run",
                       "--manifest", str(build_dir / "campaign.json"),
                       "--out", str(self._run_dir(build_id)),
                       "--owner", owner, "--confirm", confirm]
            env = {**os.environ, "PYTHONUNBUFFERED": "1"}
            try:
                proc = subprocess.Popen(command, cwd=str(self.repo), env=env,
                                        stdout=log_handle, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL)
            except OSError as error:
                log_handle.close()
                raise WorkstationError(f"RUN_START_FAILED: {str(error)[:200]}") from error
            finally:
                try:
                    log_handle.close()
                except OSError:
                    pass
            self._procs[build_id] = proc
            _write(build_dir / "run.json",
                   {"schema": RUN_SCHEMA, "build_id": build_id, "owner": owner,
                    "plan_sha256": checked["plan_sha256"], "state": "STARTED",
                    "pid": proc.pid, "started_at": _now(), "finished_at": None,
                    "exit_code": None, "authorises": []})
        return self.run_state(build_id)

    def _progress(self, build_id):
        run_dir = self._run_dir(build_id)
        meta = self._run_meta(build_id) or {}
        plan = _read(run_dir / "plan.json", {}) or {}
        rows = self._ledger_rows(build_id)
        stages = {}
        last = None
        for row in rows:
            record = row.get("record") or {}
            stage = str(record.get("stage") or "").upper()
            if not stage:
                continue
            bucket = stages.setdefault(stage, {"runs": 0, "pass": 0, "fail": 0,
                                               "experiments": set()})
            bucket["runs"] += 1
            bucket["experiments"].add(record.get("experiment_id"))
            if record.get("outcome") == "PASS":
                bucket["pass"] += 1
            else:
                bucket["fail"] += 1
            last = {"stage": stage, "experiment": record.get("experiment_id"),
                    "at": row.get("at")}
        stage_rows = [{"key": key, "label": label,
                       "runs": stages.get(key, {}).get("runs", 0),
                       "pass": stages.get(key, {}).get("pass", 0),
                       "fail": stages.get(key, {}).get("fail", 0),
                       "experiments": len(stages.get(key, {}).get("experiments", []) or [])}
                      for key, label in STAGE_LABELS]
        meta_check = self._build_meta(build_id) or {}
        reserved = (meta_check.get("check") or {}).get("reservation") or {}
        stage_runs = reserved.get("stage_runs")
        if stage_runs is None:
            stage_runs = (plan.get("rules") or {}).get("max_stage_runs")
        summary = _read(run_dir / "summary.json", {}) or {}
        confirmation = (summary.get("confirmation") or {}).get("status")
        return {"rows": len(rows), "reserved": stage_runs,
                "used": sum(item["runs"] for item in stage_rows[:3]),
                "configurations": (summary.get("ledger") or {}).get("configurations"),
                "last": last, "stages": stage_rows,
                "confirmation": confirmation,
                "experiments": len((_read(run_dir / "plan.json", {}) or {}).get("experiments") or []),
                "experiments_done": len((stages.get("TEMPER") or {}).get("experiments") or []),
                "complete": summary.get("status") == "COMPLETE",
                "started_at": meta.get("started_at"),
                "finished_at": meta.get("finished_at")}

    def _ledger_rows(self, build_id):
        path = self._run_dir(build_id) / "trials.jsonl"
        if not path.is_file():
            return []
        rows = []
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        for line in lines:
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except ValueError:
                break
            if isinstance(value, dict) and isinstance(value.get("record"), dict):
                rows.append(value)
        return rows

    def _log_tail(self, build_id, limit=MAX_LOG_LINES):
        path = self._build_dir(build_id) / "run.log"
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return []
        return [line[:400] for line in lines[-limit:]]

    def _activity(self, build_id):
        """Readable live activity from the append-only ledger, newest last."""
        lines = []
        for row in self._ledger_rows(build_id)[-90:]:
            record = row.get("record") or {}
            at = str(row.get("at") or "")
            clock = at[11:19] if len(at) >= 19 else at
            parameters = record.get("parameters") if isinstance(record.get("parameters"), dict) else {}
            classification = parameters.get("classification") or ""
            lines.append(
                f"#{int(row.get('seq') or 0):04d} {clock:<8} "
                f"{str(record.get('stage') or ''):<14} "
                f"{str(record.get('experiment_id') or ''):<7} "
                f"{str(record.get('outcome') or '') :<4} "
                f"{str(classification)[:44]}".rstrip())
        return lines

    def _verify(self, build_id):
        run_dir = self._run_dir(build_id)
        summary = run_dir / "summary.json"
        if not summary.is_file():
            return {"status": "NOT_VERIFIED", "reason": "No summary yet."}
        try:
            checked = C.status(run_dir)
        except (ValueError, OSError, KeyError, TypeError) as error:
            checked = {"status": "ARTIFACT_CHANGED", "reason": str(error)[:300]}
        return {"status": checked.get("status", "UNKNOWN"),
                "reason": checked.get("reason"), "plan_sha256": checked.get("plan_sha256"),
                "pbo": checked.get("pbo"), "confirmation": checked.get("confirmation"),
                "anchor": checked.get("anchor")}

    def _anchor(self, build_id):
        run_dir = self._run_dir(build_id)
        for candidate in (run_dir.parent / f"{run_dir.name}-anchor" / "anchor.json",
                          run_dir / "anchor.json"):
            value = _read(candidate)
            if isinstance(value, dict):
                return {"status": value.get("status"), "run_id": value.get("run_id"),
                        "plan_sha256": value.get("plan_sha256"),
                        "signed_at": value.get("signed_at"),
                        "relative": _relative(candidate, run_dir.parent)}
        return {"status": "NONE", "reason": "No anchor record recorded."}

    def _candidate_views(self, summary):
        rows = []
        for row in summary.get("candidates") or []:
            final = row.get("final_evaluation") or {}
            metrics = final.get("metrics") or {}
            benchmark = metrics.get("benchmark") or {}
            rows.append({
                "experiment_id": row.get("experiment_id"),
                "configuration_id": row.get("configuration_id"),
                "eligible": bool(row.get("eligible")),
                "pbo_pass": row.get("pbo_pass"),
                "classification": row.get("classification"),
                "confirmation": row.get("confirmation"),
                "sensitivity_gate": row.get("sensitivity_gate"),
                "pbo_group": row.get("pbo_group"),
                "final": {"status": final.get("status"),
                          "classification": final.get("classification"),
                          "dsr": final.get("dsr"),
                          "deflation_basis": final.get("deflation_basis"),
                          "metrics": {"total_return": metrics.get("total_return"),
                                      "sharpe": metrics.get("sharpe"),
                                      "sortino": metrics.get("sortino"),
                                      "max_drawdown": metrics.get("max_drawdown"),
                                      "annualized_volatility": metrics.get("annualized_volatility"),
                                      "benchmark": {"total_return": benchmark.get("total_return"),
                                                    "sharpe": benchmark.get("sharpe"),
                                                    "max_drawdown": benchmark.get("max_drawdown")}}},
            })
        return rows

    def _experiment_stage(self, build_id, summary, experiment_id, stage):
        for row in summary.get("experiments") or []:
            if row.get("id") != experiment_id:
                continue
            block = (row.get("stages") or {}).get(str(stage).lower()) or {}
            if str(stage).upper() == "TEMPER" and not block:
                block = row.get("temper") or {}
            path = block.get("result_path")
            if not path:
                return None
            root = self._run_dir(build_id)
            value = _read(root / _posix(path))
            if not isinstance(value, dict):
                return None
            return {"classification": value.get("classification"),
                    "result_sha256": value.get("result_sha256"),
                    "result": value}
        return None

    # ------------------------------------------------------- cohort evidence
    def evidence(self, build_id):
        """Return a compact view of the cohort evidence artifact, if captured."""
        meta = self._build_meta(build_id)
        need(meta is not None, "BUILD_UNKNOWN")
        path = self._build_dir(build_id) / "evidence.json"
        if not path.is_file():
            return {"status": "NOT_CAPTURED", "build_id": build_id,
                    "available": ["sessions", "campaign", "ledger", "confirmation"],
                    "authorises": []}
        value = read_json(path)
        try:
            checked = EV.verify(value)
        except (ValueError, OSError) as error:
            return {"status": "INVALID", "build_id": build_id, "artifact": str(path),
                    "reason": str(error)[:300], "authorises": []}
        return {"status": "CAPTURED", "build_id": build_id,
                "artifact": str(path), "verification": checked,
                "cohort": value.get("cohort"), "denominators": value.get("denominators"),
                "rates": value.get("rates"), "effort": value.get("effort"),
                "proposal_count": len(value.get("proposals") or []),
                "stages": {key: {name: row.get(name) for name in
                                  ("status", "entered", "advanced", "stopped_on_evidence",
                                   "blocked_or_failed", "pending", "reason")}
                           for key, row in (value.get("stages") or {}).items()},
                "worksheet_map": value.get("worksheet_map"),
                "limitations": value.get("limitations"),
                "authorises": []}

    def capture_evidence(self, build_id, *, allow_partial=False):
        """Project existing Scout and Lab artifacts into one cohort evidence record.

        Evidence is append-once. The ordinary path therefore waits for a
        completed campaign; a caller that intentionally captures an unfinished
        cohort must say so, and the record still keeps its missing denominators.
        """
        with self._lock:
            meta = self._build_meta(build_id)
            need(meta is not None, "BUILD_UNKNOWN")
            build_dir = self._build_dir(build_id)
            path = build_dir / "evidence.json"
            if path.is_file():
                return self.evidence(build_id)
            if not allow_partial:
                need(self.run_state(build_id)["state"] == "COMPLETE",
                     "EVIDENCE_RUN_INCOMPLETE")
            # run_state may have auto-captured while this call was waiting.
            if path.is_file():
                return self.evidence(build_id)
            objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
            review = _read(build_dir / "review.json")
            if not isinstance(review, dict):
                review = self.scout_review(objective) if objective.get("scout_sha256") else None
            scout_root = self.root / "scout" / _id(meta.get("objective_id"))
            sessions = sorted(scout_root.glob("generation*/session.json")) if scout_root.is_dir() else []
            run_dir = self._run_dir(build_id)
            bundle = {"manifest": str(build_dir / "campaign.json")}
            if (run_dir / "plan.json").is_file():
                bundle["plan"] = str(run_dir / "plan.json")
            if (run_dir / "trials.jsonl").is_file():
                bundle["ledger"] = str(run_dir / "trials.jsonl")
            if (run_dir / "confirmation.json").is_file():
                bundle["confirmation"] = str(run_dir / "confirmation.json")
            programme = build_dir / "programme" / P.DECLARATION
            memory = run_dir / "armoury.jsonl"
            slots = len(review.get("cards") or []) if isinstance(review, dict) else None
            value = EV.capture(
                cohort_id=build_id, out=path, objective=objective,
                assigned_slots=slots,
                configuration={"build": meta, "workstation_version": VERSION},
                sessions=[str(item) for item in sessions], campaigns=[bundle],
                programme=str(programme) if programme.is_file() else None,
                memory=str(memory) if memory.is_file() else None)
            return {**self.evidence(build_id), "created": True,
                    "counts": {"proposals": len(value.get("proposals") or []),
                               "sources": len(value.get("sources") or [])}}

    def run_detail(self, build_id):
        meta = self._build_meta(build_id)
        need(meta is not None, "BUILD_UNKNOWN")
        state = self.run_state(build_id)
        progress = self._progress(build_id)
        run_dir = self._run_dir(build_id)
        plan = _read(run_dir / "plan.json", {}) or {}
        summary = _read(run_dir / "summary.json")
        expected = len(plan.get("experiments") or []) or meta["experiments"]
        stages = []
        last_stage = (progress.get("last") or {}).get("stage")
        for row in progress["stages"]:
            key = row["key"]
            if key == "CONFIRMATION":
                if progress.get("confirmation"):
                    row["state"] = "DONE"
                elif last_stage == "CONFIRMATION":
                    row["state"] = "ACTIVE"
                else:
                    row["state"] = "WAITING"
            elif progress.get("complete") or (isinstance(summary, dict)
                                               and summary.get("status") == "COMPLETE"):
                row["state"] = "DONE"
            elif row["experiments"] >= expected:
                row["state"] = "WORKED"
            elif last_stage == key:
                row["state"] = "ACTIVE"
            elif row["runs"]:
                row["state"] = "WORKED"
            else:
                row["state"] = "WAITING"
            stages.append(row)
        base = {"build_id": build_id, "state": state["state"],
                "question": (_read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}).get("question"),
                "fixture": meta.get("fixture"), "plan_sha256": meta.get("plan_sha256"),
                "owner": state.get("owner"), "started_at": state.get("started_at"),
                "finished_at": state.get("finished_at"), "progress": progress,
                "stages": stages, "log_tail": self._log_tail(build_id),
                "activity": self._activity(build_id),
                "synthetic": meta.get("fixture") == "SYNTHETIC",
                "run": state, "evidence": self.evidence(build_id)}
        if not isinstance(summary, dict):
            base["status"] = state["state"]
            base["plan"] = {key: plan.get(key) for key in
                            ("campaign_id", "question", "fixture", "programme_id", "dataset",
                             "selection", "rules")}
            return base
        candidates = self._candidate_views(summary)
        experiments = []
        for row in summary.get("experiments") or []:
            stages_block = row.get("stages") or {}
            temper = row.get("temper") or {}
            experiments.append({
                "id": row.get("id"), "family": row.get("family"),
                "tier": row.get("review_tier"), "status": row.get("status"),
                "stop_reason": row.get("stop_reason"),
                "tags": row.get("tags") or [], "prior_failures": row.get("prior_failures"),
                "candidate": bool(row.get("candidate")), "eligible": bool(row.get("eligible")),
                "crucible": (stages_block.get("crucible") or {}).get("classification"),
                "whetstone": (stages_block.get("whetstone") or {}).get("classification"),
                "temper": temper.get("classification"),
                "whetstone_metrics": (row.get("whetstone") or {}).get("metrics") or {},
                "review_tier": row.get("review_tier"),
            })
        verify = self._verify(build_id)
        anchor = self._anchor(build_id)
        equity = self._equity_series(build_id, summary, candidates)
        ic = self._ic_series(build_id, summary, candidates)
        base.update({
            "status": summary.get("status"), "campaign_id": summary.get("campaign_id"),
            "question": summary.get("question") or base["question"],
            "plan": {"campaign_id": plan.get("campaign_id"),
                     "question": plan.get("question"), "fixture": plan.get("fixture"),
                     "programme_id": plan.get("programme_id"),
                     "dataset": plan.get("dataset"), "selection": plan.get("selection"),
                     "rules": {key: value for key, value in (plan.get("rules") or {}).items()
                               if key in ("max_experiments", "max_stage_runs", "maximum_pbo",
                                          "confirmation", "cost_multipliers", "battle",
                                          "claim_grade")}},
            "stages": stages, "experiments": experiments,
            "has_summary": True,
            "pbo": {"screen": (summary.get("pbo") or {}).get("screen"),
                    "maximum": (summary.get("pbo") or {}).get("maximum"),
                    "groups": [{key: group.get(key) for key in
                                ("status", "screen", "pbo", "pbo_upper", "split_se", "gate",
                                 "experiments", "periods", "strategies", "common_dates",
                                 "result_sha256")}
                               for group in (summary.get("pbo") or {}).get("groups") or []],
                    "status": (summary.get("pbo") or {}).get("status")},
            "confirmation": summary.get("confirmation"),
            "candidates": candidates,
            "ledger": summary.get("ledger"),
            "trial_accounting": summary.get("trial_accounting"),
            "selection_accounting": summary.get("selection_accounting"),
            "review_tiers": summary.get("review_tiers"),
            "verify": verify, "anchor": anchor,
            "battle": summary.get("battle") or self._battle(build_id),
            "equity": equity, "ic": ic,
            "budget": meta.get("check") or {},
            "log_tail": self._log_tail(build_id),
        })
        return base

    def _equity_series(self, build_id, summary, candidates):
        chosen = next((row for row in candidates
                       if (row.get("final") or {}).get("status") == "COMPLETE"), None)
        if chosen is None:
            chosen = next((row for row in candidates if row.get("eligible")), None)
        if chosen is None and candidates:
            chosen = candidates[0]
        if chosen is None:
            return None
        block = next((row for row in summary.get("candidates") or []
                      if row.get("experiment_id") == chosen["experiment_id"]), {})
        final = block.get("final_evaluation") or {}
        relative = final.get("result_path")
        if not relative:
            for experiment in summary.get("experiments") or []:
                if experiment.get("id") == chosen["experiment_id"]:
                    relative = (experiment.get("temper") or {}).get("result_path")
                    break
        if not relative:
            return None
        result = _read(self._run_dir(build_id) / _posix(relative))
        if not isinstance(result, dict):
            return None
        analysis = result.get("analysis") or {}
        metrics = analysis.get("metrics") or {}
        dates = [row.get("date") for row in analysis.get("daily_returns") or []
                 if isinstance(row, dict)]
        return {"experiment": chosen["experiment_id"],
                "source": _posix(relative),
                "levels": _series_equity(analysis.get("daily_returns")),
                "first_date": dates[0] if dates else None,
                "last_date": dates[-1] if dates else None,
                "metrics": {"total_return": metrics.get("total_return"),
                            "sharpe": metrics.get("sharpe"),
                            "sortino": metrics.get("sortino"),
                            "max_drawdown": metrics.get("max_drawdown"),
                            "annualized_volatility": metrics.get("annualized_volatility"),
                            "benchmark": metrics.get("benchmark")}}

    def _ic_series(self, build_id, summary, candidates):
        chosen = next((row for row in candidates if row.get("eligible")), None)
        if chosen is None and candidates:
            chosen = candidates[0]
        if chosen is None:
            return None
        row = next((item for item in summary.get("experiments") or []
                    if item.get("id") == chosen["experiment_id"]), None)
        if not row:
            return None
        block = (row.get("stages") or {}).get("whetstone") or {}
        relative = block.get("result_path")
        if not relative:
            whetstone = row.get("whetstone") or {}
            relative = whetstone.get("result_path")
        if not relative:
            return None
        result = _read(self._run_dir(build_id) / _posix(relative))
        if not isinstance(result, dict):
            return None
        metrics = (result.get("analysis") or {}).get("metrics") or {}
        return {"experiment": chosen["experiment_id"],
                "source": _posix(relative),
                "series": _series_ic(metrics.get("ic_dates")),
                "mean": metrics.get("mean_rank_ic"),
                "t": metrics.get("ic_t_stat_ewc") or metrics.get("ic_t_stat"),
                "p": metrics.get("ic_p_value_ewc") or metrics.get("ic_p_value"),
                "periods": metrics.get("ic_periods"),
                "skill": metrics.get("skill_vs_baseline")}

    def _battle(self, build_id):
        run_dir = self._run_dir(build_id)
        value = _read(run_dir / "battle" / "forecast.json")
        return {"status": "FROZEN", "forecast": value} if isinstance(value, dict) else None

    def experiment_detail(self, build_id, experiment_id):
        need(self._build_meta(build_id) is not None, "BUILD_UNKNOWN")
        experiment_id = _clean_text(experiment_id, "EXPERIMENT", 1, 64)
        summary = _read(self._run_dir(build_id) / "summary.json")
        need(isinstance(summary, dict), "RUN_INCOMPLETE")
        stages = {}
        for stage in ("CRUCIBLE", "WHETSTONE", "TEMPER"):
            stages[stage.lower()] = self._experiment_stage(build_id, summary, experiment_id, stage)
        confirmation = summary.get("confirmation") or {}
        if confirmation.get("experiment_id") == experiment_id:
            stages["confirmation"] = {key: confirmation.get(key) for key in
                                      ("status", "gate", "dsr", "deflation_basis",
                                       "confirmation_range", "selection_range", "claim_grade",
                                       "procedure", "error_control", "result_sha256")}
        whetstone = (stages.get("whetstone") or {}).get("result") or {}
        temper = (stages.get("temper") or {}).get("result") or {}
        metrics = (whetstone.get("analysis") or {}).get("metrics") or {}
        tmetrics = (temper.get("analysis") or {}).get("metrics") or {}
        return {"experiment_id": experiment_id,
                "crucible": self._crucible_view(stages.get("crucible")),
                "whetstone": {"classification": (stages.get("whetstone") or {}).get("classification"),
                              "metrics": {key: metrics.get(key) for key in
                                          ("mean_rank_ic", "ic_ir", "ic_t_stat", "ic_t_stat_ewc",
                                           "ic_p_value", "ic_p_value_ewc", "ic_periods",
                                           "skill_vs_baseline", "baseline", "rank_ic_sd",
                                           "minimum_ic")},
                              "series": _series_ic(metrics.get("ic_dates")),
                              "model": (whetstone.get("analysis") or {}).get("model")},
                "temper": {"classification": (stages.get("temper") or {}).get("classification"),
                           "metrics": {key: tmetrics.get(key) for key in
                                       ("total_return", "sharpe", "sortino", "max_drawdown",
                                        "annualized_volatility", "cagr", "hit_rate",
                                        "turnover_annualized", "benchmark")},
                           "levels": _series_equity((temper.get("analysis") or {}).get("daily_returns")),
                           "dates": len((temper.get("analysis") or {}).get("daily_returns") or [])},
                "confirmation": stages.get("confirmation")}

    def _crucible_view(self, stage):
        if not stage:
            return None
        result = stage.get("result") or {}
        analysis = result.get("analysis") or {}
        coefficients = analysis.get("coefficients") or []
        primary = next((row for row in coefficients
                        if isinstance(row, dict) and row.get("term") not in (None, "const")),
                       coefficients[-1] if coefficients else {})
        diagnostics = analysis.get("diagnostics") or {}
        sample = result.get("sample") or {}
        return {"classification": stage.get("classification"),
                "primary": {key: primary.get(key) for key in
                            ("term", "coefficient", "p_value", "ci_low", "ci_high",
                             "statistic", "std_error", "standardized_coefficient")
                            if key in primary},
                "diagnostics": {"n": diagnostics.get("n") or sample.get("rows_used"),
                                "r_squared": diagnostics.get("r_squared"),
                                "adjusted_r_squared": diagnostics.get("adjusted_r_squared"),
                                "f_statistic": diagnostics.get("f_statistic"),
                                "f_p_value": diagnostics.get("f_p_value")},
                "sample": {key: sample.get(key) for key in
                           ("rows_used", "periods", "entities") if key in sample},
                "result_sha256": stage.get("result_sha256")}

    # ---------------------------------------------------------------- memory
    def memory(self, text="", facet="", limit=60):
        terms = [word for word in _clean_text(text, "QUERY", 0, 120).lower().split() if word]
        rows = []
        for meta in self._all_build_meta():
            run_dir = self._run_dir(meta["build_id"])
            path = run_dir / "records.jsonl"
            if not path.is_file():
                continue
            objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except OSError:
                continue
            for line in lines:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(record, dict) or not record.get("record_id"):
                    continue
                rows.append({
                    "record_id": record.get("record_id"),
                    "build_id": meta["build_id"], "question": objective.get("question"),
                    "programme_id": record.get("programme_id"),
                    "stage": record.get("stage"), "outcome_class": record.get("outcome_class"),
                    "classification": (record.get("statistical_evidence") or {}).get("classification"),
                    "failure_class": record.get("failure_class"),
                    "predictor": record.get("predictor"), "outcome": record.get("outcome"),
                    "mechanism": (record.get("mechanism") or {}).get("friction"),
                    "sample": record.get("sample"), "created_at": record.get("created_at"),
                    "fixture": record.get("evidence_grade"),
                    "reconsider_if": record.get("reconsider_if") or [],
                })
        facets = {}
        for row in rows:
            for key in (row.get("stage"), row.get("outcome_class")):
                if key:
                    facets[key] = facets.get(key, 0) + 1
        if facet:
            facet = facet.strip().upper()
            rows = [row for row in rows if facet in
                    {(row.get("stage") or "").upper(), (row.get("outcome_class") or "").upper()}]
        if terms:
            rows = [row for row in rows
                    if all(term in json.dumps(row, default=str).lower() for term in terms)]
        rows.sort(key=lambda row: row.get("created_at") or "", reverse=True)
        return {"items": rows[:max(1, min(int(limit), 200))], "count": len(rows),
                "facets": dict(sorted(facets.items())), "facet": facet}

    # --------------------------------------------------------------- compare
    def _question(self, build_id, summary=None):
        """The recorded question, falling back to the declared plan or objective."""
        summary = summary if isinstance(summary, dict) else {}
        meta = self._build_meta(build_id) or {}
        plan = _read(self._build_dir(build_id) / "campaign.json", {}) or {}
        objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
        return (summary.get("question") or plan.get("question")
                or objective.get("question") or "")

    def complete_runs(self):
        rows = []
        for meta in self._all_build_meta():
            if self.run_state(meta["build_id"])["state"] != "COMPLETE":
                continue
            summary = _read(self._run_dir(meta["build_id"]) / "summary.json", {}) or {}
            rows.append({"build_id": meta["build_id"],
                         "question": self._question(meta["build_id"], summary),
                         "campaign_id": summary.get("campaign_id"),
                         "plan_sha256": summary.get("plan_sha256")})
        return rows

    def compare(self, left, right):
        need(left != right, "COMPARE_SAME")
        views = {}
        for build_id in (left, right):
            need(self._build_meta(build_id) is not None, "BUILD_UNKNOWN")
            summary = _read(self._run_dir(build_id) / "summary.json")
            need(isinstance(summary, dict), "COMPARE_INCOMPLETE")
            candidates = self._candidate_views(summary)
            eligible = next((row for row in candidates if row.get("eligible")), None)
            views[build_id] = {
                "build_id": build_id, "campaign_id": summary.get("campaign_id"),
                "question": self._question(build_id, summary),
                "plan_sha256": summary.get("plan_sha256"),
                "fixture": summary.get("fixture"), "status": summary.get("status"),
                "pbo": (summary.get("pbo") or {}).get("screen"),
                "pbo_value": next((group.get("pbo") for group in
                                   (summary.get("pbo") or {}).get("groups") or []
                                   if group.get("status") == "COMPUTED"), None),
                "confirmation": (summary.get("confirmation") or {}).get("status"),
                "eligible": bool(eligible),
                "candidate": eligible,
                "review_tiers": summary.get("review_tiers"),
                "ledger": {"configurations": (summary.get("ledger") or {}).get("configurations"),
                           "records": (summary.get("ledger") or {}).get("records")},
            }
        return {"left": views[left], "right": views[right], "authorises": []}

    def battles(self):
        rows = []
        for meta in self._all_build_meta():
            run_dir = self._run_dir(meta["build_id"])
            forecast = _read(run_dir / "battle" / "forecast.json")
            if not isinstance(forecast, dict):
                continue
            summary = _read(run_dir / "summary.json", {}) or {}
            objective = _read(self.objectives / f"{meta.get('objective_id')}.json", {}) or {}
            rows.append({
                "build_id": meta["build_id"], "question": objective.get("question"),
                "confirmation": (summary.get("confirmation") or {}).get("status"),
                "plan_sha256": summary.get("plan_sha256") or meta.get("plan_sha256"),
                "subject": forecast.get("subject"), "forecast": forecast.get("forecast"),
                "as_of": forecast.get("as_of"), "horizon_end": forecast.get("horizon_end"),
                "frozen_at": forecast.get("frozen_at_utc"),
                "fixture": forecast.get("fixture"),
                "forecast_id": forecast.get("forecast_id"),
                "source_sha256": forecast.get("source_sha256"),
                "notes": forecast.get("notes")})
        rows.sort(key=lambda row: row.get("frozen_at") or "", reverse=True)
        return {"items": rows, "count": len(rows), "live": False,
                "note": "Frozen scalar records only. No forward panel, scoreboard or order route."}

    # --------------------------------------------------------------- findings
    def findings(self):
        path = self.repo / "data" / "processed" / "EXP001_SPY_AI_SELECTION" / "metrics.json"
        need(path.is_file(), "FINDINGS_ABSENT")
        value = read_json(path)
        metrics = value.get("metrics") or {}
        periods = []
        for key in ("val_A", "val_SPY", "test_A", "test_SPY"):
            block = metrics.get(key) or {}
            periods.append({"id": key, "first_date": block.get("first_date"),
                            "last_date": block.get("last_date"),
                            "total_return": block.get("total_return"),
                            "sharpe": block.get("sharpe"), "sortino": block.get("sortino"),
                            "annualized_volatility": block.get("annualized_volatility"),
                            "maximum_drawdown": block.get("maximum_drawdown"),
                            "daily_return_count": block.get("daily_return_count")})
        return {"experiment_id": value.get("experiment_id"), "periods": periods,
                "validation_comparison": value.get("validation_comparison"),
                "test_comparison": value.get("test_comparison"),
                "integrity": value.get("integrity"),
                "test_extension": {key: (value.get("test_extension") or {}).get(key)
                                   for key in ("period_start", "period_end",
                                               "frozen_metric_module_sha256")},
                "precision_limitations": value.get("precision_limitations") or [],
                "source": _relative(path, self.repo),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "fixture": "RECORDED"}

    # --------------------------------------------------------------- overview
    def overview(self):
        objectives = self.objectives_list()
        builds = self.builds_list()
        complete = [row for row in builds["items"] if row["run"]["state"] == "COMPLETE"]
        confirmations = 0
        eligible = 0
        memory = 0
        for row in complete:
            summary = _read(self._run_dir(row["build_id"]) / "summary.json", {}) or {}
            if (summary.get("confirmation") or {}).get("status"):
                confirmations += 1
            eligible += sum(1 for candidate in summary.get("candidates") or []
                            if candidate.get("eligible"))
            records = self._run_dir(row["build_id"]) / "records.jsonl"
            if records.is_file():
                try:
                    memory += len([line for line in records.read_text(encoding="utf-8").splitlines()
                                   if line.strip()])
                except OSError:
                    pass
        next_action = self._next(objectives, builds)
        recent = []
        for row in objectives["items"]:
            recent.append({"kind": "objective", "id": row["objective_id"],
                           "title": row["question"], "status": row["status"],
                           "at": row["created_at"],
                           "route": ("#/blade/" + row["build_id"]) if row["build_id"] else "#/forge"})
        recent.sort(key=lambda row: row["at"] or "", reverse=True)
        return {
            "version": VERSION, "banner": BANNER, "lab_banner": LAB_BANNER,
            "repo": _repo_state(self.repo),
            "workspace": _relative(self.root, self.repo),
            "counts": {"objectives": objectives["count"], "drafts": objectives["drafts"],
                       "builds": builds["count"], "at_anvil": builds["ready"],
                       "running": builds["running"], "complete": builds["complete"],
                       "confirmations": confirmations, "eligible": eligible,
                       "memory": memory},
            "next": next_action, "recent": recent[:8], "now": _now(),
            "boundaries": [
                {"key": "SYNTHETIC", "label": "VERIFIED DATASETS",
                 "detail": "A build uses a synthetic fixture or a registered verified dataset. Neither is a market claim."},
                {"key": "PROVIDER", "label": "BOUNDED PROVIDER ROUTE",
                 "detail": "A live Scout uses a key name from the engine environment, the existing budget and its ledger. No key reaches the browser."},
                {"key": "FORWARD", "label": "NO FORWARD PANEL",
                 "detail": "Battle records are frozen notes. No live observation or order route exists."},
                {"key": "AUTHORITY", "label": "NO CAPITAL AUTHORITY",
                 "detail": "This surface reads artifacts and starts local runs. It cannot trade."},
                {"key": "ADAPTIVE", "label": "DECLARED CAMPAIGNS ONLY",
                 "detail": "Adaptive children are not exposed here. The workflow starts declared campaigns."},
            ],
        }

    def _next(self, objectives, builds):
        drafts = [row for row in objectives["items"] if row["status"] == "DRAFT"]
        ready = [row for row in builds["items"] if row["run"]["state"] == "NOT_RUN"]
        active = [row for row in builds["items"] if row["run"]["state"] == "RUNNING"]
        complete = [row for row in builds["items"] if row["run"]["state"] == "COMPLETE"]
        failed = [row for row in builds["items"]
                  if row["run"]["state"] in {"FAILED", "INTERRUPTED"}]
        if active:
            row = active[0]
            return {"label": "WATCH THE BLADE", "detail": row["question"],
                    "route": f"#/blade/{row['build_id']}", "kind": "blade"}
        if ready:
            row = ready[0]
            return {"label": "SEAL AT THE ANVIL", "detail": row["question"],
                    "route": f"#/anvil/{row['build_id']}", "kind": "anvil"}
        if failed:
            row = failed[0]
            return {"label": "READ THE BROKEN RUN", "detail": row["question"],
                    "route": f"#/blade/{row['build_id']}", "kind": "blade"}
        if drafts:
            row = drafts[0]
            return {"label": "STRIKE THE FORGE", "detail": row["question"],
                    "route": "#/forge", "kind": "forge"}
        if complete:
            return {"label": "OPEN THE ARMOURY", "detail": "Recorded results and memory.",
                    "route": "#/armoury", "kind": "armoury"}
        return {"label": "DECLARE THE FIRST OBJECTIVE", "detail": "One question. One owner.",
                "route": "#/forge", "kind": "forge"}

    def dispose(self):
        """Do not kill runs; release handles only."""
        self._procs.clear()

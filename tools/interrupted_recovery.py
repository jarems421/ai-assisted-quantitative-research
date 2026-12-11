"""Demonstrate verified recovery after an abrupt conductor interruption.

The conductor is interrupted during a real synthetic campaign. The interruption
is either an in-process KeyboardInterrupt at a stage boundary or, with
``--hard``, an abrupt child-process exit that leaves no cleanup. The programme
journal then exposes a resume contract. The resumed attempt must run every
remaining investigation exactly once, must not repeat a completed one, and must
seal its own anchor.

Run with ``--experiments 10`` and ``--experiments 100``. Add ``--hard`` for a
process-kill run; the default is the faster stage-boundary interruption.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.research.lab_v1 import campaign as C  # noqa: E402
from src.research.lab_v1 import programme as PR  # noqa: E402
from src.research.lab_v1.__main__ import demo  # noqa: E402

HARD_EXIT = 17
NO_CRASH_EXIT = 18


def _interrupt_child(state_path):
    """Run one campaign in a child process and exit abruptly after N stages."""
    state = json.loads(Path(state_path).read_text(encoding="utf-8"))
    original = C._run_stage
    calls = {"count": 0}

    def exit_after_n(stage, spec, work, owner):
        calls["count"] += 1
        if calls["count"] > state["crash_after"]:
            os._exit(HARD_EXIT)
        return original(stage, spec, work, owner)

    with patch.object(C, "_run_stage", side_effect=exit_after_n):
        C.run(Path(state["manifest"]), Path(state["out"]), "SYNTHETIC_FIXTURE",
              state["plan"])
    os._exit(NO_CRASH_EXIT)


def _interrupt(manifest, out, plan, crash_after, hard):
    original = C._run_stage
    calls = {"count": 0}

    def crash_after_n(stage, spec, work, owner):
        calls["count"] += 1
        if calls["count"] > crash_after:
            raise KeyboardInterrupt(f"interrupted after {crash_after} stage runs")
        return original(stage, spec, work, owner)

    if hard:
        state = out.parent / "crash-state.json"
        state.write_text(json.dumps({"manifest": str(manifest), "out": str(out),
                                     "plan": plan, "crash_after": crash_after}),
                         encoding="utf-8")
        code = subprocess.call([sys.executable, "-s", __file__,
                                "--crash-child", str(state)])
        if code != HARD_EXIT:
            raise SystemExit(f"hard interruption exited {code}, expected {HARD_EXIT}")
        return
    with patch.object(C, "_run_stage", side_effect=crash_after_n):
        try:
            C.run(manifest, out, "SYNTHETIC_FIXTURE", plan)
        except KeyboardInterrupt:
            return
    raise SystemExit("the simulated campaign did not interrupt; raise crash_after")


def run(experiments: int, crash_after: int, keep: bool = False, hard: bool = False) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"research-recovery-{experiments}-"))
    lab = root / "lab"
    ready = demo(lab, experiments=experiments,
                 max_stage_runs=min(2000, max(256, experiments * 20)), execute=False)
    manifest = Path(ready["campaign"])
    out = lab / "run"
    _interrupt(manifest, out, ready["plan"], crash_after, hard)

    contract = PR.resume_contract(ready["programme"], "LAB-DEMO-001")
    if not contract["resume_allowed"]:
        raise SystemExit(f"resume refused: {contract['blockers']}")
    if not contract["completed"] or not contract["remaining"]:
        raise SystemExit("the interruption did not leave both completed and remaining work")

    resume_out = lab / "resume"
    result = PR.resume_run(ready["programme"], "LAB-DEMO-001", resume_out,
                           "SYNTHETIC_FIXTURE")
    summary = json.loads((resume_out / "summary.json").read_text(encoding="utf-8"))
    ran = [row["id"] for row in summary["experiments"]]
    repeated = sorted(set(ran) & set(contract["completed"]))
    missing = sorted(set(contract["remaining"]) - set(ran))
    no_extra = set(ran) == set(contract["remaining"])
    state = PR.load(ready["programme"])
    original_state = state["runs"]["LAB-DEMO-001"]
    resumed = [item for item in state["runs"].values()
               if item["run_id"] != "LAB-DEMO-001"]

    anchor_dir = resume_out.parent / f"{resume_out.name}-anchor"
    from src.research.lab_v1 import anchor as A
    verdict = A.verify_anchor(anchor_dir / "root_manifest.json",
                              anchor_dir / "anchor.json", run_root=resume_out,
                              expected_plan_sha256=result["plan_sha256"])
    passed = (not repeated and not missing and no_extra
              and original_state["status"] == "RESUMED"
              and len(resumed) == 1 and resumed[0]["status"] == "COMPLETE"
              and verdict["content_matches"] and verdict["chain_consistent"])
    answer = {
        "experiments": experiments, "crash_after_stage_runs": crash_after,
        "interruption": "PROCESS_EXIT" if hard else "STAGE_BOUNDARY_EXCEPTION",
        "stage_runs_spent_before_crash": contract["stage_runs_spent"],
        "completed_before": contract["completed"],
        "remaining_at_interrupt": contract["remaining"],
        "ran_after_resume": ran, "repeated": repeated, "missing": missing,
        "ran_exactly_the_remaining_set": no_extra,
        "original_run_status": original_state["status"],
        "resume_run_status": resumed[0]["status"] if resumed else None,
        "resume_run_id": resumed[0]["run_id"] if resumed else None,
        "anchor_status": verdict["status"],
        "anchor_content_matches": verdict["content_matches"],
        "anchor_chain_consistent": verdict["chain_consistent"],
        "resume_plan_sha256": result["plan_sha256"],
        "passed": bool(passed), "output": str(root),
    }
    if not keep:
        shutil.rmtree(root, ignore_errors=True)
        answer["output"] = "REMOVED"
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiments", type=int, choices=[10, 100])
    parser.add_argument("--crash-after", type=int, default=None)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--hard", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--crash-child", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.crash_child:
        _interrupt_child(args.crash_child)
        return 0
    if args.experiments is None:
        parser.error("--experiments is required")
    crash_after = args.crash_after
    if crash_after is None:
        crash_after = 12 if args.experiments == 10 else 40
    answer = run(args.experiments, crash_after, keep=args.keep, hard=args.hard)
    if args.json:
        print(json.dumps(answer, indent=2, sort_keys=True))
    else:
        print(f"experiments: {answer['experiments']}")
        print(f"interruption: {answer['interruption']}")
        print(f"interrupted after {answer['crash_after_stage_runs']} stage runs")
        print(f"completed before crash: {len(answer['completed_before'])}")
        print(f"remaining: {len(answer['remaining_at_interrupt'])}")
        print(f"ran after resume: {len(answer['ran_after_resume'])}")
        print(f"repeated: {answer['repeated']}")
        print(f"anchor: {answer['anchor_status']}")
        print(f"PASS: {answer['passed']}")
    return 0 if answer["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

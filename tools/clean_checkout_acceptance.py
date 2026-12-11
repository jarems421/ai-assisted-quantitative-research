"""Clean-checkout acceptance: run one synthetic campaign twice and compare it.

The strongest reproduction claim is not byte equality of a write clock. It is
that a plan built from a clean tree produces the same dataset, the same
substantive summary and the same stage results as the working tree.

Two modes:

``git``
    Add a detached worktree at the current commit and run there. The source
    tree must be clean; acceptance names a commit, not an uncommitted edit.
``copy``
    Copy the current working tree to a temporary directory. This is the
    development check before the commit exists.

The script runs the Lab demo (a synthetic campaign with no market claim) and
never calls a provider, a dataset or a human record.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.research.lab_v1 import repro  # noqa: E402

IGNORE = (".git", "__pycache__", ".pytest_cache", ".claude", ".vscode",
          ".mypy_cache", "node_modules", ".venv", "venv", "scratch",
          ".env", ".mcp.json", ".freebuff", "reports", "lake-results",
          "experiments", "data")


def _copy_tree(source, target):
    shutil.copytree(source, target, ignore=shutil.ignore_patterns(*IGNORE))


def _git(*args, cwd=ROOT):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True)


def _run_demo(tree, out, experiments, max_stage_runs=None):
    command = [sys.executable, "-s", "-m", "src.research.lab_v1", "demo",
               "--out", str(out), "--experiments", str(experiments)]
    if max_stage_runs is not None:
        command.extend(["--max-stage-runs", str(max_stage_runs)])
    completed = subprocess.run(command, cwd=tree, capture_output=True, text=True,
                               timeout=3600)
    if completed.returncode != 0:
        raise RuntimeError(f"demo failed in {tree}: {completed.stderr[-2000:]}")
    return json.loads(completed.stdout)


def _campaign_root(tree):
    """The folder that holds one campaign summary. The demo nests it as run/."""
    tree = Path(tree)
    summaries = sorted(tree.rglob("summary.json"))
    if len(summaries) == 1:
        return summaries[0].parent
    if not summaries:
        return tree
    raise RuntimeError(f"CLEAN_CHECKOUT_CAMPAIGNS:{len(summaries)}")


def _relative(tree, path):
    return Path(path).resolve().relative_to(Path(tree).resolve()).as_posix()


def _section(compared, predicate):
    rows = [item for item in compared["files"] if predicate(item["path"])]
    if any(row["class"] in ("DIFFERS", "ONLY_LEFT", "ONLY_RIGHT") for row in rows):
        return "DIFFERS"
    return "MATCH"


def compare_outputs(left, right, *, verify=True):
    """Compare two demo output trees. No file is edited."""
    left, right = Path(left), Path(right)
    compared = repro.compare(left, right)
    left_campaign, right_campaign = _campaign_root(left), _campaign_root(right)
    left_plan = _relative(left, left_campaign / "plan.json")
    right_plan = _relative(right, right_campaign / "plan.json")
    left_summary = _relative(left, left_campaign / "summary.json")
    right_summary = _relative(right, right_campaign / "summary.json")
    if left_plan != right_plan or left_summary != right_summary:
        raise RuntimeError("CLEAN_CHECKOUT_LAYOUT")
    sections = {
        "plan": _section(compared, lambda name: name == left_plan),
        "dataset": _section(compared, lambda name: name.startswith("dataset/")
                            or "/dataset/" in name or name.endswith("/manifest.json")
                            and not name.startswith("run/")),
        "summary": _section(compared, lambda name: name == left_summary),
        "stage_results": _section(compared, lambda name: "/work/" in name
                                  or "/confirmation/" in name),
    }
    failures = []
    if compared["status"] != "SUBSTANTIVE_MATCH":
        failures.append("TREE_DIFFERS")
    for name, state in sections.items():
        if state != "MATCH":
            failures.append(f"SECTION_DIFFERS:{name}")
    plan_row = next((item for item in compared["files"] if item["path"] == left_plan), None)
    if plan_row is None or plan_row["class"] not in ("IDENTICAL", "RUNTIME_METADATA_ONLY"):
        failures.append("PLAN_DIFFERS")
    summary_row = next((item for item in compared["files"] if item["path"] == left_summary), None)
    if summary_row is None:
        failures.append("SUMMARY_MISSING")
    else:
        for campaign in (left_campaign, right_campaign):
            try:
                value = json.loads((campaign / "summary.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                failures.append("SUMMARY_UNREADABLE")
                continue
            if value.get("schema") not in repro.CAMPAIGN_SUMMARY_SCHEMAS:
                failures.append("SUMMARY_SCHEMA_UNKNOWN")
    for campaign in (left_campaign, right_campaign):
        try:
            plan = json.loads((campaign / "plan.json").read_text(encoding="utf-8"))
            relative = plan["dataset"]["manifest"]
            candidates = [campaign / relative, campaign.parent / relative]
            manifest = next((path.resolve() for path in candidates
                             if Path(path).is_file()), None)
            if manifest is None:
                raise FileNotFoundError(relative)
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError, KeyError):
            failures.append("PLAN_OR_DATASET_UNREADABLE")
            continue
        if plan.get("dataset", {}).get("sha256") != data.get("sha256"):
            failures.append("DATASET_BINDING_MISMATCH")
    replay = None
    if verify:
        replay = repro.reproduce_campaign(left)
        if replay["status"] != "REPRODUCED":
            failures.append("REPLAY_FAILED")
    status = "MATCH" if not failures else "DIFFERS"
    return {"schema": "CLEAN_CHECKOUT_ACCEPTANCE_V001", "status": status,
            "sections": sections, "failures": sorted(set(failures)),
            "differing": compared["differing"], "counts": compared["counts"],
            "replay": None if replay is None else replay["status"],
            "replay_failures": [] if replay is None else replay["failures"],
            "authorises": []}


def run(mode="git", experiments=10, max_stage_runs=None, keep=False):
    work = Path(tempfile.mkdtemp(prefix="research-clean-checkout-"))
    clean = work / "clean"
    local_out, clean_out = work / "local-out", work / "clean-out"
    source = ROOT
    worktree_added = False
    try:
        if mode == "git":
            dirty = _git("status", "--porcelain").stdout.strip()
            if dirty:
                raise RuntimeError("CLEAN_CHECKOUT_DIRTY: commit the tree before git acceptance")
            _git("worktree", "add", "--detach", str(clean), "HEAD")
            worktree_added = True
        elif mode == "copy":
            _copy_tree(ROOT, clean)
        else:
            raise RuntimeError(f"CLEAN_CHECKOUT_MODE:{mode}")
        _run_demo(source, local_out, experiments, max_stage_runs)
        _run_demo(clean, clean_out, experiments, max_stage_runs)
        result = compare_outputs(local_out, clean_out, verify=True)
        campaigns = [_campaign_root(local_out), _campaign_root(clean_out)]
        result.update({"mode": mode, "experiments": experiments,
                       "commit": (_git("rev-parse", "HEAD").stdout.strip()
                                  if mode == "git" else None),
                       "campaigns": [json.loads((folder / "plan.json").read_text(
                           encoding="utf-8"))["campaign_id"] for folder in campaigns]})
        return result
    finally:
        if worktree_added:
            try:
                _git("worktree", "remove", "--force", str(clean))
            except subprocess.CalledProcessError:
                shutil.rmtree(clean, ignore_errors=True)
        if keep:
            print(f"kept: {work}", file=sys.stderr)
        else:
            shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("git", "copy"), default="git")
    parser.add_argument("--experiments", type=int, default=10)
    parser.add_argument("--max-stage-runs", type=int, default=None)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = run(args.mode, args.experiments, args.max_stage_runs, args.keep)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(json.dumps({"status": "FAILED", "reason": str(error)[:1000],
                          "authorises": []}, indent=2))
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())

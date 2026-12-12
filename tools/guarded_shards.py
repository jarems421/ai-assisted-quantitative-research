"""Run the reviewed offline suite as guarded shards in parallel.

Each shard is a separate ``python -s -m src.research.offline_checks --modules ...``
process. Every shard keeps the full offline guard, its own readable set and its
own temporary root. The union is the complete reviewed ``additional`` suite.

This is release acceptance, not the unguarded development runner. Every shard
must pass, report zero forbidden operations, zero skips and ``run == planned``.

The driver also proves that it ran the *same* test set as one sequential guarded
run. It computes the expected planned and excluded counts statically from
``tests/offline_inventory.json`` (declared test methods minus the declared
exclusions, using the same prefix rule as ``offline_checks.load_additional``)
and fails when the summed shard counts differ. Test modules are never imported
to obtain those counts.

Usage:
    python -s tools/guarded_shards.py --plan-only --jobs 8
    python -s tools/guarded_shards.py --jobs 8
    python -s tools/guarded_shards.py --jobs 8 --durations /tmp/module_durations.json
    python -s tools/guarded_shards.py --jobs 8 --write-summary /tmp/acceptance.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import reviewed  # noqa: E402

RUNNER = "additional"


def expected_counts(entries, modules=None):
    """Statically predict planned and excluded test counts for reviewed modules.

    ``load_additional`` excludes a declared test method when its short id equals
    an exclusion key or starts with ``key + '.'``. The same rule is applied here
    to the declared method list, so no test module is imported.

    Returns ``{"modules", "declared", "excluded", "planned", "stale"}`` where
    ``stale`` names exclusion keys that match no declared method. The guarded
    runner refuses a stale exclusion, so the driver must refuse it too.
    """
    names = (sorted(name for name, entry in entries.items()
                    if entry.get("runner") == RUNNER)
             if modules is None else sorted(set(modules)))
    declared = excluded = 0
    stale = []
    for name in names:
        entry = entries.get(name)
        if entry is None or entry.get("runner") != RUNNER:
            raise SystemExit(f"UNREVIEWED_SHARD_MODULE: {name}")
        methods = entry["declared_tests"]
        keys = list(entry.get("exclude", {}))
        matched = set()
        count = 0
        for method in methods:
            hits = [key for key in keys if method == key or method.startswith(key + ".")]
            if hits:
                matched.update(hits)
                count += 1
        declared += len(methods)
        excluded += count
        stale.extend(f"{name}:{key}" for key in keys if key not in matched)
    return {"modules": len(names), "declared": declared, "excluded": excluded,
            "planned": declared - excluded, "stale": stale}


def weights(modules, entries, durations=None):
    """Weight each module. A duration file is preferred; declared count is the fallback.

    A duration file that omits a module must not silently give that module a
    weight of 1.0 and unbalance the shards, so the declared test count is used
    and the omission is reported.
    """
    out, missing = {}, []
    for name in modules:
        if durations is not None and name in durations:
            value = float(durations[name])
            if not value > 0:
                raise SystemExit(f"DURATION_NOT_POSITIVE: {name}")
            out[name] = value
        else:
            if durations is not None:
                missing.append(name)
            out[name] = float(max(1, len(entries[name].get("declared_tests", []))))
    return out, missing


def plan(modules, jobs, entries, durations=None):
    """Deterministic shard plan: every module exactly once, longest first.

    The same inventory, module set and duration file give the same plan on any
    host. Assignment is greedy into the least-loaded shard, with the module name
    as the final tie-break.
    """
    if jobs < 1:
        raise SystemExit("--jobs must be positive")
    unique = sorted(set(modules))
    if len(unique) != len(modules):
        raise SystemExit("DUPLICATE_SHARD_MODULE")
    weight, missing = weights(unique, entries, durations)
    bins = [{"shard": index, "modules": [], "weight": 0.0} for index in range(jobs)]
    for name in sorted(unique, key=lambda item: (-weight[item], item)):
        target = min(bins, key=lambda item: (item["weight"], item["shard"]))
        target["modules"].append(name)
        target["weight"] += weight[name]
    groups = []
    for item in bins:
        if not item["modules"]:
            continue
        counts = expected_counts(entries, item["modules"])
        groups.append({"shard": len(groups), "modules": sorted(item["modules"]),
                       "planned": counts["planned"], "excluded": counts["excluded"],
                       "weight": round(item["weight"], 3)})
    assigned = [name for group in groups for name in group["modules"]]
    if sorted(assigned) != unique:
        raise SystemExit("SHARD_COVERAGE_MISMATCH")
    return {"groups": groups, "duration_fallback_modules": sorted(missing)}


def run_shard(index, names, output_dir):
    """Run one guarded shard. Any failure becomes a recorded problem, never a bare raise."""
    log = Path(output_dir) / f"guarded-shard-{index}.log"
    started = time.perf_counter()
    try:
        command = [sys.executable, "-s", "-m", "src.research.offline_checks",
                   "--modules", ",".join(names)]
        with log.open("w", encoding="utf-8") as handle:
            process = subprocess.run(command, cwd=ROOT, stdout=handle,
                                     stderr=subprocess.STDOUT,
                                     env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return {"shard": index, "modules": list(names), "exit": None,
                "seconds": round(time.perf_counter() - started, 3),
                "summary": None, "log": str(log), "error": f"{type(error).__name__}: {error}"}
    summary = None
    for line in reversed(text.splitlines()):
        if line.startswith("OFFLINE_RESULT "):
            try:
                summary = json.loads(line.removeprefix("OFFLINE_RESULT "))
            except json.JSONDecodeError as error:
                return {"shard": index, "modules": list(names), "exit": process.returncode,
                        "seconds": round(time.perf_counter() - started, 3),
                        "summary": None, "log": str(log),
                        "error": f"OFFLINE_RESULT_NOT_JSON: {error}"}
            break
    return {"shard": index, "modules": list(names), "exit": process.returncode,
            "seconds": round(time.perf_counter() - started, 3),
            "summary": summary, "log": str(log)}


def audit(results, entries, expected):
    """Check every shard result and the summed accounting against the static expectation."""
    problems, planned, run, excluded = [], 0, 0, 0
    seen = set()
    for item in results:
        label = f"shard {item['shard']}"
        summary = item.get("summary")
        if item.get("error"):
            problems.append(f"{label}: {item['error']}")
        if summary is None:
            problems.append(f"{label}: no OFFLINE_RESULT")
            continue
        for module in item["modules"]:
            if module in seen:
                problems.append(f"{label}: module in two shards: {module}")
            seen.add(module)
        shard_expected = expected_counts(entries, item["modules"])
        planned += summary["planned"]
        run += summary["run"]
        excluded += summary["excluded"]
        if item.get("exit") != 0 or summary["failures"] or summary["errors"]:
            problems.append(f"{label}: test failure")
        if summary["skipped"]:
            problems.append(f"{label}: skipped tests")
        if summary["run"] != summary["planned"]:
            problems.append(f"{label}: run != planned")
        if summary["forbidden_operations"]:
            problems.append(f"{label}: guard violations")
        if summary["planned"] != shard_expected["planned"]:
            problems.append(f"{label}: planned {summary['planned']} != inventory "
                            f"{shard_expected['planned']}")
        if summary["excluded"] != shard_expected["excluded"]:
            problems.append(f"{label}: excluded {summary['excluded']} != inventory "
                            f"{shard_expected['excluded']}")
    if planned != expected["planned"]:
        problems.append(f"total planned {planned} != inventory {expected['planned']}")
    if excluded != expected["excluded"]:
        problems.append(f"total excluded {excluded} != inventory {expected['excluded']}")
    if run != planned:
        problems.append(f"total run {run} != total planned {planned}")
    return {"problems": problems, "planned": planned, "run": run, "excluded": excluded,
            "modules_run": len(seen)}


def write_summary(path, value):
    """Write the JSON result so CI can keep it. Create the parent directory."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def runtime():
    return {"platform": sys.platform, "python": sys.version.split()[0],
            "executable": sys.executable, "cpu_count": os.cpu_count(),
            "machine": platform.machine()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--durations", help="module duration JSON from tools/module_timings.py")
    parser.add_argument("--plan-only", action="store_true",
                        help="print the exact shard plan and static counts, run nothing")
    parser.add_argument("--write-summary", help="write the JSON result to this path")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        raise SystemExit("--jobs must be positive")
    entries = reviewed.entries()
    modules = reviewed.selected_names(RUNNER)
    if not modules:
        raise SystemExit("REVIEWED_MODULE_SET_INVALID")
    contention = [name for name in modules if name in reviewed.CONTENTION_MODULES]
    parallel = [name for name in modules if name not in reviewed.CONTENTION_MODULES]
    durations = None
    if args.durations:
        durations = json.loads(Path(args.durations).read_text(encoding="utf-8"))["modules"]
    expected = expected_counts(entries)
    if expected["stale"]:
        raise SystemExit(f"STALE_EXCLUSION: {expected['stale']}")
    groups = plan(parallel, args.jobs, entries, durations)
    assigned = [name for group in groups["groups"] for name in group["modules"]]
    if sorted(assigned + contention) != sorted(modules):
        raise SystemExit("SHARD_COVERAGE_MISMATCH")
    if args.plan_only:
        value = {"mode": "PLAN_ONLY", "runner": RUNNER, "modules": len(modules),
                 "parallel_modules": len(parallel), "contention_modules": contention,
                 "jobs": args.jobs, "expected": expected, "plan": groups,
                 "runtime": runtime()}
        print(json.dumps(value, indent=2, sort_keys=True))
        if args.write_summary:
            write_summary(args.write_summary, value)
        return 0
    started = time.perf_counter()
    tmp = tempfile.mkdtemp(prefix="research-guarded-shards-")
    with ThreadPoolExecutor(max_workers=max(1, len(groups["groups"]))) as pool:
        results = list(pool.map(
            lambda pair: run_shard(pair[0], pair[1]["modules"], tmp),
            enumerate(groups["groups"])))
    for index, name in enumerate(contention, start=len(groups["groups"])):
        results.append(run_shard(index, [name], tmp))
    wall = round(time.perf_counter() - started, 3)
    checked = audit(results, entries, expected)
    for item in results:
        print(f"shard {item['shard']}: {len(item['modules'])} modules, exit {item['exit']}, "
              f"{item['seconds']}s, {item['summary']}", flush=True)
        summary = item.get("summary") or {}
        if (item.get("summary") is None or item.get("exit") not in (0, None)
                or summary.get("failures") or summary.get("errors")
                or summary.get("skipped")
                or summary.get("run") != summary.get("planned")
                or summary.get("forbidden_operations")):
            path = Path(item["log"])
            if path.is_file():
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                # Buffered fixture output can follow unittest's failure summary.
                # Show the actual failing cases even when outside the tail.
                for i, line in enumerate(lines[:-120]):
                    if line.startswith(("FAIL: ", "ERROR: ")):
                        print("\n".join(lines[i:i + 24]), flush=True)
                print(f"--- log tail {path} ({len(lines)} lines) ---", flush=True)
                print("\n".join(lines[-120:]), flush=True)
    value = {"runner": RUNNER, "modules": len(modules), "shards": len(results),
             "jobs": args.jobs, "wall_seconds": wall,
             "summed_shard_seconds": round(sum(item["seconds"] for item in results), 3),
             "expected": expected, "plan": groups, "modules_run": checked["modules_run"],
             "planned": checked["planned"], "run": checked["run"],
             "excluded": checked["excluded"], "problems": checked["problems"],
             "logs": tmp, "guard": "FULL_PER_SHARD", "runtime": runtime(),
             "acceptance": "PASS" if not checked["problems"] else "FAIL"}
    print(json.dumps(value, indent=2, sort_keys=True))
    if args.write_summary:
        write_summary(args.write_summary, value)
    return 0 if not checked["problems"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

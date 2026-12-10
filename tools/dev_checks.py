"""Run the reviewed offline tests in parallel for development feedback.

Same reviewed modules and declared exclusions as
`python -m src.research.offline_checks`, but no offline guard. It is a fast
development check, not release acceptance. Run the guarded command before any
claim of verification.

Usage:
    python -s tools/dev_checks.py --jobs 8
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import reviewed  # noqa: E402

SERIAL_MODULES = reviewed.CONTENTION_MODULES


def run_shard(index, names, output_dir):
    log = Path(output_dir) / f"shard-{index}.log"
    command = [sys.executable, "-s", str(Path(__file__)), "--internal",
               "--modules", ",".join(names)]
    started = time.perf_counter()
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT,
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return {"shard": index, "modules": len(names), "exit": process.returncode,
            "seconds": round(time.perf_counter() - started, 3), "log": str(log)}


def internal(names):
    suite, excluded = reviewed.load(names)
    planned = suite.countTestCases()
    print(f"REVIEWED {planned} tests, {len(excluded)} declared exclusions")
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    okay = (result.wasSuccessful() and not result.skipped
            and result.testsRun == planned and planned > 0)
    return 0 if okay else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", default="additional")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--durations", help="module duration JSON from tools/module_timings.py")
    parser.add_argument("--internal", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--modules", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.internal:
        if not args.modules:
            raise SystemExit("--modules is required with --internal")
        return internal(args.modules.split(","))
    if args.jobs < 1:
        raise SystemExit("--jobs must be positive")
    modules = reviewed.selected_names(args.runner)
    unknown_serial = SERIAL_MODULES - set(modules)
    if unknown_serial:
        raise SystemExit(f"SERIAL_MODULE_NOT_REVIEWED: {sorted(unknown_serial)}")
    serial = [name for name in modules if name in SERIAL_MODULES]
    parallel = [name for name in modules if name not in SERIAL_MODULES]
    durations = None
    if args.durations:
        durations = json.loads(Path(args.durations).read_text(encoding="utf-8"))["modules"]
    groups = reviewed.partition(parallel, args.jobs, durations)
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="research-dev-checks-") as tmp:
        with ThreadPoolExecutor(max_workers=len(groups)) as pool:
            results = list(pool.map(lambda pair: run_shard(pair[0], pair[1]["modules"], tmp),
                                    enumerate(groups)))
        for index, name in enumerate(serial, start=len(groups)):
            results.append(run_shard(index, [name], tmp))
        wall = round(time.perf_counter() - started, 3)
        total = sum(item["seconds"] for item in results)
        for item in results:
            print(f"shard {item['shard']}: {item['modules']} modules, exit {item['exit']}, "
                  f"{item['seconds']}s", flush=True)
            if item["exit"] != 0:
                print(Path(item["log"]).read_text(encoding="utf-8", errors="replace")[-4000:])
        summary = {"modules": len(modules), "jobs": len(groups), "wall_seconds": wall,
                   "summed_shard_seconds": round(total, 3),
                   "all_passed": all(item["exit"] == 0 for item in results),
                   "guard": "NOT_APPLIED_DEV_ONLY"}
        print(json.dumps(summary, indent=2))
        return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

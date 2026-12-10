"""Run the reviewed offline suite as guarded shards in parallel.

Each shard is a separate `python -s -m src.research.offline_checks --modules ...`
process. Every shard keeps the full offline guard, its own readable set and its
own temporary root. The union is the complete reviewed `additional` suite.

This is release acceptance, not the unguarded development runner. Every shard
must pass, report zero forbidden operations, zero skips and run == planned.

Usage:
    python -s tools/guarded_shards.py --jobs 8
    python -s tools/guarded_shards.py --jobs 8 --durations /tmp/module_durations.json
"""
from __future__ import annotations

import argparse
import json
import os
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


def run_shard(index, names, output_dir):
    log = Path(output_dir) / f"guarded-shard-{index}.log"
    command = [sys.executable, "-s", "-m", "src.research.offline_checks",
               "--modules", ",".join(names)]
    started = time.perf_counter()
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT,
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    text = log.read_text(encoding="utf-8", errors="replace")
    summary = None
    for line in reversed(text.splitlines()):
        if line.startswith("OFFLINE_RESULT "):
            summary = json.loads(line.removeprefix("OFFLINE_RESULT "))
            break
    return {"shard": index, "modules": len(names), "exit": process.returncode,
            "seconds": round(time.perf_counter() - started, 3),
            "summary": summary, "log": str(log)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--durations", help="module duration JSON from tools/module_timings.py")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        raise SystemExit("--jobs must be positive")
    modules = reviewed.selected_names("additional")
    if len(set(modules)) != len(modules) or not modules:
        raise SystemExit("REVIEWED_MODULE_SET_INVALID")
    contention = [name for name in modules if name in reviewed.CONTENTION_MODULES]
    parallel = [name for name in modules if name not in reviewed.CONTENTION_MODULES]
    durations = None
    if args.durations:
        durations = json.loads(Path(args.durations).read_text(encoding="utf-8"))["modules"]
    groups = reviewed.partition(parallel, args.jobs, durations)
    assigned = [name for group in groups for name in group["modules"]]
    if sorted(assigned + contention) != sorted(modules):
        raise SystemExit("SHARD_COVERAGE_MISMATCH")
    started = time.perf_counter()
    tmp = tempfile.mkdtemp(prefix="research-guarded-shards-")
    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        results = list(pool.map(lambda pair: run_shard(pair[0], pair[1]["modules"], tmp),
                                enumerate(groups)))
        for index, name in enumerate(contention, start=len(groups)):
            results.append(run_shard(index, [name], tmp))
        wall = round(time.perf_counter() - started, 3)
        problems = []
        planned = run = excluded = 0
        for item in results:
            summary = item["summary"]
            print(f"shard {item['shard']}: {item['modules']} modules, exit {item['exit']}, "
                  f"{item['seconds']}s, {summary}", flush=True)
            if summary is None:
                problems.append(f"shard {item['shard']}: no OFFLINE_RESULT")
                continue
            planned += summary["planned"]
            run += summary["run"]
            excluded += summary["excluded"]
            if item["exit"] != 0 or summary["failures"] or summary["errors"]:
                problems.append(f"shard {item['shard']}: test failure")
            if summary["skipped"]:
                problems.append(f"shard {item['shard']}: skipped tests")
            if summary["run"] != summary["planned"]:
                problems.append(f"shard {item['shard']}: run != planned")
            if summary["forbidden_operations"]:
                problems.append(f"shard {item['shard']}: guard violations")
        print(json.dumps({"modules": len(modules), "shards": len(results),
                          "jobs": args.jobs, "wall_seconds": wall,
                          "planned": planned, "run": run, "excluded": excluded,
                          "problems": problems, "logs": tmp,
                          "guard": "FULL_PER_SHARD"}, indent=2))
        return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

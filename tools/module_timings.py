"""Measure wall time for each reviewed module in parallel.

Each module runs in its own Python process with the reviewed exclusions applied.
The result feeds the optional duration file for `tools/dev_checks.py`.
Development only: no offline guard, not verification.

Usage:
    python -s tools/module_timings.py --jobs 8 --json tools/test_durations.json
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


def measure(name, output_dir):
    log = Path(output_dir) / (name.replace("/", "_") + ".log")
    started = time.perf_counter()
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.run(
            [sys.executable, "-s", str(TOOLS / "dev_checks.py"), "--internal", "--modules", name],
            cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return {"module": name, "seconds": round(time.perf_counter() - started, 3),
            "exit": process.returncode, "log": str(log)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", default="additional")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--json", default=str(TOOLS / "test_durations.json"))
    args = parser.parse_args(argv)
    names = reviewed.selected_names(args.runner)
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="research-module-timings-") as tmp:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            rows = list(pool.map(lambda name: measure(name, tmp), names))
    wall = round(time.perf_counter() - started, 3)
    rows.sort(key=lambda row: row["seconds"], reverse=True)
    payload = {"runner": args.runner, "jobs": args.jobs, "wall_seconds": wall,
               "modules": {row["module"]: row["seconds"] for row in rows}}
    Path(args.json).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"wall_seconds": wall, "slowest": rows[:15]}, indent=2))
    return 0 if all(row["exit"] == 0 for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Measure per-test and per-module time for reviewed test modules.

Development profiler only. It runs the reviewed tests without the offline guard,
so its result is timing data, not verification.

Usage:
    python -s tools/test_timings.py --runner additional --json timings.json
    python -s tools/test_timings.py --runner additional --modules tests/test_lab_v1.py
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import unittest
from collections import defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import reviewed  # noqa: E402


class TimedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rows = []
        self._started = {}

    def startTest(self, test):
        self._started[test.id()] = time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        started = self._started.pop(test.id(), None)
        if started is not None:
            self.rows.append({"id": test.id(), "seconds": time.perf_counter() - started})
        super().stopTest(test)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", default="additional")
    parser.add_argument("--modules", nargs="*")
    parser.add_argument("--json")
    parser.add_argument("--top", type=int, default=25)
    args = parser.parse_args(argv)
    names = args.modules or reviewed.selected_names(args.runner)
    suite, excluded = reviewed.load(names)
    started = time.perf_counter()
    result = unittest.TextTestRunner(verbosity=1, resultclass=TimedResult).run(suite)
    measured = round(time.perf_counter() - started, 3)
    by_module = defaultdict(float)
    for row in result.rows:
        parts = row["id"].split(".")
        module = parts[1] if parts[0] == "tests" else parts[0]
        by_module[module] += row["seconds"]
    slowest = sorted(result.rows, key=lambda row: row["seconds"], reverse=True)
    payload = {
        "modules": len(names),
        "tests": result.testsRun,
        "excluded": len(excluded),
        "seconds": measured,
        "test_seconds": round(sum(row["seconds"] for row in result.rows), 3),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "module_seconds": {key: round(value, 3) for key, value in
                           sorted(by_module.items(), key=lambda item: item[1], reverse=True)},
        "slowest": [{"id": row["id"], "seconds": round(row["seconds"], 3)}
                    for row in slowest[:args.top]],
    }
    print(json.dumps(payload, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())

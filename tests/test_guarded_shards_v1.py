"""Regression tests for the guarded shard acceptance driver.

These tests exercise the pure planning and accounting helpers in
``tools/guarded_shards.py``. They do not start a subprocess and do not run any
part of the reviewed suite, so they are cheap and deterministic.

The driver's claim is narrow: the parallel guarded run must execute exactly the
same reviewed test set, with the same exclusions, as one sequential guarded
run. The tests check the arithmetic that supports that claim.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import guarded_shards as G  # noqa: E402

ONE = "tests/test_one.py"
TWO = "tests/test_two.py"


def entry(methods, exclude=None, runner="additional"):
    return {"runner": runner, "declared_tests": list(methods),
            "exclude": dict(exclude or {}), "reason": "fixture"}


def inventory():
    return {
        ONE: entry(["Alpha.test_a", "Alpha.test_b", "Beta.test_c"],
                   {"Alpha": "fixture class exclusion"}),
        TWO: entry(["Gamma.test_d", "Gamma.test_e"]),
    }


def result(index, modules, planned, run=None, excluded=0, exit_code=0, **overrides):
    summary = {"planned": planned, "run": planned if run is None else run,
               "failures": 0, "errors": 0, "skipped": 0,
               "excluded": excluded, "forbidden_operations": []}
    summary.update(overrides)
    return {"shard": index, "modules": list(modules), "exit": exit_code,
            "seconds": 0.01, "summary": summary, "log": ""}


class ExpectedCountTests(unittest.TestCase):
    def test_prefix_exclusion_counts_every_method_in_the_class(self):
        # A class-level key excludes each declared method in that class, as
        # offline_checks.load_additional does. Counting the three keys would
        # give the wrong total.
        counts = G.expected_counts(inventory(), [ONE])
        self.assertEqual(counts["declared"], 3)
        self.assertEqual(counts["excluded"], 2)
        self.assertEqual(counts["planned"], 1)

    def test_totals_equal_the_sum_over_modules(self):
        counts = G.expected_counts(inventory())
        self.assertEqual(counts["modules"], 2)
        self.assertEqual(counts["declared"], 5)
        self.assertEqual(counts["excluded"], 2)
        self.assertEqual(counts["planned"], 3)
        self.assertEqual(counts["stale"], [])

    def test_the_reviewed_inventory_is_internally_consistent(self):
        # No absolute number is pinned here. The point is that the static
        # prediction the driver compares against is well formed and that every
        # declared exclusion matches at least one declared method.
        entries = G.reviewed.entries()
        counts = G.expected_counts(entries)
        self.assertGreater(counts["modules"], 0)
        self.assertGreater(counts["planned"], 0)
        self.assertEqual(counts["planned"] + counts["excluded"], counts["declared"])
        self.assertEqual(counts["stale"], [])
        summed = G.expected_counts(entries, G.reviewed.selected_names(G.RUNNER))
        self.assertEqual(summed, counts)

    def test_unreviewed_or_non_additional_module_is_refused(self):
        entries = inventory()
        with self.assertRaises(SystemExit):
            G.expected_counts(entries, ["tests/test_absent.py"])
        entries[TWO] = entry(["Gamma.test_d"], runner="public")
        with self.assertRaises(SystemExit):
            G.expected_counts(entries, [TWO])

    def test_stale_exclusion_is_reported(self):
        entries = {ONE: entry(["Alpha.test_a"], {"Alpha.test_missing": "removed test"})}
        self.assertEqual(G.expected_counts(entries)["stale"], [f"{ONE}:Alpha.test_missing"])


class PlanTests(unittest.TestCase):
    def test_every_module_appears_exactly_once(self):
        entries = G.reviewed.entries()
        modules = G.reviewed.selected_names(G.RUNNER)
        planner = G.plan(modules, 4, entries)
        assigned = [name for group in planner["groups"] for name in group["modules"]]
        self.assertEqual(sorted(assigned), sorted(modules))
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertLessEqual(len(planner["groups"]), 4)

    def test_plan_is_stable_across_calls(self):
        entries = G.reviewed.entries()
        modules = G.reviewed.selected_names(G.RUNNER)
        first = G.plan(modules, 5, entries)
        second = G.plan(list(reversed(modules)), 5, entries)
        self.assertEqual(first, second)

    def test_plan_matches_the_static_expectation(self):
        entries = inventory()
        planner = G.plan([ONE, TWO], 2, entries)
        self.assertEqual(sum(g["planned"] for g in planner["groups"]), 3)
        self.assertEqual(sum(g["excluded"] for g in planner["groups"]), 2)

    def test_duplicate_module_is_refused(self):
        entries = inventory()
        with self.assertRaises(SystemExit):
            G.plan([ONE, ONE], 2, entries)

    def test_missing_duration_falls_back_to_declared_count(self):
        entries = inventory()
        planner = G.plan([ONE, TWO], 1, entries, durations={ONE: 12.0})
        self.assertEqual(planner["duration_fallback_modules"], [TWO])
        weight, missing = G.weights([ONE, TWO], entries, durations={ONE: 12.0})
        self.assertEqual(weight[ONE], 12.0)
        self.assertEqual(weight[TWO], 2.0)
        self.assertEqual(missing, [TWO])

    def test_non_positive_duration_is_refused(self):
        with self.assertRaises(SystemExit):
            G.weights([ONE], inventory(), durations={ONE: 0})

    def test_zero_jobs_is_refused(self):
        with self.assertRaises(SystemExit):
            G.plan([ONE], 0, inventory())


class AuditTests(unittest.TestCase):
    def test_clean_results_pass(self):
        entries = inventory()
        expected = G.expected_counts(entries)
        results = [result(0, [ONE], 1, excluded=2), result(1, [TWO], 2)]
        checked = G.audit(results, entries, expected)
        self.assertEqual(checked["problems"], [])
        self.assertEqual(checked["planned"], 3)
        self.assertEqual(checked["run"], 3)
        self.assertEqual(checked["excluded"], 2)

    def test_missing_result_fails_the_run(self):
        entries = inventory()
        blank = result(0, [ONE], 1, excluded=2)
        blank["summary"] = None
        checked = G.audit([blank, result(1, [TWO], 2)], entries, G.expected_counts(entries))
        self.assertTrue(any("no OFFLINE_RESULT" in problem for problem in checked["problems"]))

    def test_run_not_planned_fails_the_run(self):
        entries = inventory()
        checked = G.audit([result(0, [ONE], 3, run=2, excluded=2),
                           result(1, [TWO], 2)], entries, G.expected_counts(entries))
        self.assertTrue(any("run != planned" in problem for problem in checked["problems"]))

    def test_nonzero_exit_fails_even_with_a_valid_summary(self):
        entries = inventory()
        checked = G.audit([result(0, [ONE], 1, excluded=2, exit_code=1),
                           result(1, [TWO], 2)], entries, G.expected_counts(entries))
        self.assertTrue(any("test failure" in problem for problem in checked["problems"]))

    def test_wrong_exclusion_total_fails_the_run(self):
        entries = inventory()
        # One shard reports only one exclusion while the inventory declares two.
        checked = G.audit([result(0, [ONE], 2, excluded=1),
                           result(1, [TWO], 2)], entries, G.expected_counts(entries))
        self.assertTrue(any("excluded" in problem for problem in checked["problems"]))

    def test_module_reported_by_two_shards_fails_the_run(self):
        entries = inventory()
        checked = G.audit([result(0, [ONE], 1, excluded=2),
                           result(1, [ONE], 1, excluded=2)],
                          entries, G.expected_counts(entries))
        self.assertTrue(any("module in two shards" in problem
                            for problem in checked["problems"]))

    def test_forbidden_operation_fails_the_run(self):
        entries = inventory()
        checked = G.audit([result(0, [ONE], 1, excluded=2,
                                  forbidden_operations=["socket.connect"]),
                           result(1, [TWO], 2)], entries, G.expected_counts(entries))
        self.assertTrue(any("guard violations" in problem for problem in checked["problems"]))

    def test_shard_that_crashes_before_a_result_is_recorded(self):
        entries = inventory()
        crashed = {"shard": 0, "modules": [ONE], "exit": None, "seconds": 0.01,
                   "summary": None, "log": "", "error": "OSError: log not writable"}
        checked = G.audit([crashed, result(1, [TWO], 2)], entries,
                          G.expected_counts(entries))
        self.assertTrue(any("log not writable" in problem for problem in checked["problems"]))


class RunShardTests(unittest.TestCase):
    def test_log_open_failure_is_recorded_not_raised(self):
        # A crash before the command starts must become a recorded problem so
        # the other shards' results are still reported.
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not-a-directory"
            blocker.write_text("x", encoding="utf-8")
            result = G.run_shard(0, [ONE], blocker)
        self.assertIsNone(result["summary"])
        self.assertIn("error", result)
        self.assertTrue(result["error"])


class SummaryWriteTests(unittest.TestCase):
    def test_write_summary_creates_parent_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "acceptance.json"
            G.write_summary(target, {"acceptance": "PASS", "planned": 1})
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["planned"], 1)


class CommandTests(unittest.TestCase):
    def test_plan_only_prints_a_plan_and_returns_zero(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = G.main(["--plan-only", "--jobs", "3"])
        self.assertEqual(code, 0)
        value = json.loads(buffer.getvalue())
        self.assertEqual(value["mode"], "PLAN_ONLY")
        self.assertEqual(value["expected"]["stale"], [])
        self.assertEqual(value["expected"]["planned"] + value["expected"]["excluded"],
                         value["expected"]["declared"])
        scheduled = [name for group in value["plan"]["groups"] for name in group["modules"]]
        scheduled += value["contention_modules"]
        self.assertEqual(sorted(scheduled), G.reviewed.selected_names(G.RUNNER))
        for key in ("platform", "python", "executable"):
            self.assertIn(key, value["runtime"])

    def test_plan_only_can_write_its_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "plan.json"
            with redirect_stdout(io.StringIO()):
                code = G.main(["--plan-only", "--jobs", "2", "--write-summary", str(target)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["mode"], "PLAN_ONLY")

    def test_zero_jobs_is_refused_by_the_command(self):
        with self.assertRaises(SystemExit):
            G.main(["--plan-only", "--jobs", "0"])


if __name__ == "__main__":
    unittest.main()

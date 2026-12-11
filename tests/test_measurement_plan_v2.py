"""Measurement plan V002: deterministic probe, stopped sources and observed rows."""
from __future__ import annotations

import unittest

from src.research.lab_v1 import LabError
from src.research.lab_v1 import measurement as M


def _plan(**over):
    value = {
        "predictor": {"name": "signal", "definition": "prior-day z-score",
                      "unit": "ZSCORE", "source_fields": ["signal"],
                      "decision_clock": "OBSERVATION", "available_lag_periods": 1},
        "outcome": {"name": "next return", "definition": "close-to-close return",
                    "horizon_periods": 1, "realisation_clock": "TARGET_REALISATION"},
        "population": {"description": "listed common shares", "universe_rule": "all",
                       "survivorship_treatment": "point-in-time"},
        "join": {"keys": ["entity", "date"], "max_lag_periods": 0},
        "sample": {"expected_n": 240, "history_start": "2015-01-01", "min_periods": 36},
        "falsifier": {"stage": "WHETSTONE", "metric": "RANK_IC", "comparator": "<",
                      "threshold": 0.03},
        "mde": {"metric": "RANK_IC", "value": 0.02, "basis": "80% power at n=240"},
        "competing_explanations": ["risk premium", "data error"],
        "cheapest_weakening": "one-feature sort with the same clock",
        "source_bindings": [{"source_id": "https://www.example.com/data/",
                             "state": "DECLARED_ACCESSIBLE",
                             "evidence_sha256": "a" * 64, "fields": ["signal", "date"]}],
    }
    value.update(over)
    return value


class PlanTests(unittest.TestCase):

    def test_plan_is_validated_strictly(self):
        M.validate_plan(_plan())
        broken = _plan()
        broken["predictor"] = {**broken["predictor"], "decision_clock": "TOMORROW"}
        with self.assertRaisesRegex(LabError, "DECISION_CLOCK"):
            M.validate_plan(broken)
        broken = _plan()
        broken["join"] = {**broken["join"], "keys": []}
        with self.assertRaisesRegex(LabError, "JOIN_KEYS"):
            M.validate_plan(broken)

    def test_the_three_stopped_route_spellings_are_one_source(self):
        for spelling in ("https://www.example.com/data/", "example.com/data",
                         "example.com/data/"):
            plan = _plan()
            plan["source_bindings"][0]["source_id"] = spelling
            result = M.probe(plan, catalogue={"https://www.example.com/data/": "STOPPED"},
                             dataset_columns=["signal", "date"], executed_gate={
                                 "comparator": "<", "threshold": 0.02})
            stopped = next(row for row in result["rows"] if row["check"] == "SOURCE_STOPPED")
            self.assertEqual(stopped["status"], "FAIL", spelling)
            self.assertIn("SOURCE_STOPPED", result["refusals"])

    def test_unknown_or_absent_source_is_never_a_pass(self):
        result = M.probe(_plan(), catalogue={}, dataset_columns=["signal", "date"],
                         executed_gate={"comparator": "<", "threshold": 0.02})
        row = next(row for row in result["rows"] if row["check"] == "SOURCE_UNKNOWN")
        self.assertEqual(row["status"], "NOT_COMPUTED")
        self.assertEqual(result["status"], "BLOCKED")

    def test_missing_field_is_refused(self):
        result = M.probe(_plan(), dataset_columns=["date"], executed_gate={
            "comparator": "<", "threshold": 0.02})
        row = next(row for row in result["rows"] if row["check"] == "FIELD_UNKNOWN")
        self.assertEqual(row["status"], "FAIL")
        self.assertEqual(row["observed"]["missing"], ["signal"])

    def test_predictor_after_clock_and_outcome_before_predictor(self):
        plan = _plan()
        plan["predictor"]["available_lag_periods"] = 3
        plan["outcome"]["horizon_periods"] = 1
        result = M.probe(plan, dataset_columns=["signal", "date"], executed_gate={
            "comparator": "<", "threshold": 0.02})
        rows = {row["check"]: row for row in result["rows"]}
        self.assertEqual(rows["PREDICTOR_AFTER_CLOCK"]["status"], "FAIL")
        self.assertEqual(rows["OUTCOME_BEFORE_PREDICTOR"]["status"], "FAIL")

    def test_unit_mismatch_is_refused(self):
        result = M.probe(_plan(), dataset_columns=["signal", "date"],
                         field_units={"signal": "PERCENT"},
                         executed_gate={"comparator": "<", "threshold": 0.02})
        row = next(row for row in result["rows"] if row["check"] == "UNIT_MISMATCH")
        self.assertEqual(row["status"], "FAIL")

    def test_small_sample_is_flagged_not_hidden(self):
        plan = _plan()
        plan["sample"]["expected_n"] = 20
        result = M.probe(plan, dataset_columns=["signal", "date"], executed_gate={
            "comparator": "<", "threshold": 0.02})
        row = next(row for row in result["rows"] if row["check"] == "SAMPLE_TOO_SMALL")
        self.assertEqual(row["status"], "FAIL")
        self.assertEqual(row["observed"], {"expected_n": 20, "min_periods": 36})

    def test_a_looser_falsifier_is_refused(self):
        result = M.probe(_plan(), dataset_columns=["signal", "date"],
                         executed_gate={"comparator": "<", "threshold": 0.02})
        row = next(row for row in result["rows"]
                   if row["check"] == "FALSIFIER_LOOSER_THAN_GATE")
        self.assertEqual(row["status"], "FAIL")

    def test_a_tight_falsifier_passes(self):
        plan = _plan()
        plan["falsifier"]["threshold"] = 0.01
        result = M.probe(plan, dataset_columns=["signal", "date"], executed_gate={
            "comparator": "<", "threshold": 0.02})
        row = next(row for row in result["rows"]
                   if row["check"] == "FALSIFIER_LOOSER_THAN_GATE")
        self.assertEqual(row["status"], "PASS")

    def test_every_row_has_an_observed_value(self):
        result = M.probe(_plan(), dataset_columns=["signal", "date"], executed_gate={
            "comparator": "<", "threshold": 0.02})
        self.assertTrue(result["rows"])
        for row in result["rows"]:
            self.assertIn("observed", row)
            self.assertIn(row["status"], {"PASS", "FAIL", "NOT_COMPUTED"})


if __name__ == "__main__":
    unittest.main()

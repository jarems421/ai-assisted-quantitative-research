"""Evaluation V002: blinded items, closed rows, ITT and a computed power."""
from __future__ import annotations

import hashlib
import json
import unittest

from src.research.intelligence_v1 import IntelligenceError, rating_io as R


def _cards():
    return [{"card_sha256": hashlib.sha256(f"card-{index}".encode()).hexdigest()}
            for index in range(4)]


def _rows(sheet_value, assignment, raters=("A", "B"), missing=()):
    rows = []
    ready = {"A": [True, True, True, False], "B": [True, False, True, True],
             "C": [False, False, False, False]}
    order = list(assignment)
    for item_index, item in enumerate(order):
        if item_index in missing:
            continue
        for rater in raters:
            rows.append({"schema": R.ROW_SCHEMA, "item_id": item, "rater_id": rater,
                         "score": 3, "ready": ready[rater][item_index], "minutes": 2.0,
                         "notes_scanned": True, "created_at": "2026-12-11T10:00:00+00:00"})
    return rows


class RatingTests(unittest.TestCase):

    def _sheet(self):
        return R.sheet(_cards(), "owner-secret")

    def _assignment(self, sheet_value):
        ids = [row["item_id"] for row in sheet_value["items"]]
        return {item: ("ARM_A" if index < 2 else "ARM_B") for index, item in enumerate(ids)}

    def test_the_sheet_carries_no_arm_and_no_seed(self):
        text = json.dumps(self._sheet(), sort_keys=True)
        self.assertNotIn('"arm"', text)
        self.assertNotIn('"seed":', text)
        self.assertEqual(len(self._sheet()["items"]), 4)

    def test_a_missing_required_card_scores_zero(self):
        sheet_value = self._sheet()
        assignment = self._assignment(sheet_value)
        rows = R.ingest(_rows(sheet_value, assignment, missing=(3,)),
                        sheet_value=sheet_value,
                        arms=[{"id": "ARM_A", "name": "Arm Alpha"},
                              {"id": "ARM_B", "name": "Arm Beta"}])["rows"]
        report = R.evaluate(rows, sheet_value=sheet_value, assignment=assignment,
                            arms=[{"id": "ARM_A", "name": "Arm Alpha"},
                                  {"id": "ARM_B", "name": "Arm Beta"}],
                            permutations=100)
        self.assertEqual(report["arms"]["ARM_B"]["required"], 2)
        self.assertEqual(report["arms"]["ARM_B"]["ready"], 1)
        self.assertEqual(report["arms"]["ARM_B"]["rate"], 0.5)

    def test_a_third_rater_does_not_change_the_ready_rate(self):
        sheet_value = self._sheet()
        assignment = self._assignment(sheet_value)
        arms = [{"id": "ARM_A", "name": "Arm Alpha"}, {"id": "ARM_B", "name": "Arm Beta"}]
        two = R.ingest(_rows(sheet_value, assignment), sheet_value=sheet_value, arms=arms)
        three = R.ingest(_rows(sheet_value, assignment, raters=("A", "B", "C")),
                         sheet_value=sheet_value, arms=arms)
        first = R.evaluate(two["rows"], sheet_value=sheet_value, assignment=assignment,
                           arms=arms, permutations=100)
        second = R.evaluate(three["rows"], sheet_value=sheet_value, assignment=assignment,
                            arms=arms, permutations=100)
        self.assertEqual(first["arms"], second["arms"])
        self.assertEqual(first["agreement"]["kappa"], second["agreement"]["kappa"])

    def test_an_arm_name_in_notes_is_refused(self):
        sheet_value = self._sheet()
        assignment = self._assignment(sheet_value)
        rows = _rows(sheet_value, assignment)
        rows[0]["notes"] = "This is clearly Arm Alpha work."
        with self.assertRaisesRegex(IntelligenceError, "RATING_ARM_LEAK"):
            R.ingest(rows, sheet_value=sheet_value,
                     arms=[{"id": "ARM_A", "name": "Arm Alpha"},
                           {"id": "ARM_B", "name": "Arm Beta"}])

    def test_an_unknown_row_field_is_refused(self):
        sheet_value = self._sheet()
        assignment = self._assignment(sheet_value)
        rows = _rows(sheet_value, assignment)
        rows[0]["arm"] = "ARM_A"
        with self.assertRaisesRegex(IntelligenceError, "RATING_SCHEMA"):
            R.ingest(rows, sheet_value=sheet_value,
                     arms=[{"id": "ARM_A", "name": "Arm Alpha"},
                           {"id": "ARM_B", "name": "Arm Beta"}])

    def test_power_is_computed_and_agreement_has_a_gate(self):
        low = R.power(0.1, 1.0, 64)
        high = R.power(0.8, 1.0, 64)
        self.assertLess(low["power"], high["power"])
        self.assertGreater(R.required_n(0.5, 1.0), 0)
        sheet_value = self._sheet()
        assignment = self._assignment(sheet_value)
        arms = [{"id": "ARM_A", "name": "Arm Alpha"}, {"id": "ARM_B", "name": "Arm Beta"}]
        rows = R.ingest(_rows(sheet_value, assignment), sheet_value=sheet_value, arms=arms)["rows"]
        report = R.evaluate(rows, sheet_value=sheet_value, assignment=assignment,
                            arms=arms, permutations=100)
        self.assertIn(report["agreement"]["status"], {"PASS", "FAIL"})
        self.assertTrue(report["contrasts"])
        self.assertIn("p_holm", report["contrasts"][0])


if __name__ == "__main__":
    unittest.main()

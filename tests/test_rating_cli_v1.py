"""Offline round trip for the four rating CLI verbs (WP-07).

Synthetic cards, raters and a temporary directory. The sheet must not let a
caller recover an arm, and a leaked arm name must refuse with a non-zero exit.
"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1.__main__ import main


def card(character):
    return {"card_sha256": character * 64}


class RatingCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def load(self, path):
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def call(self, argv):
        with contextlib.redirect_stdout(io.StringIO()):
            return main(argv)

    def test_sheet_ingest_evaluate_and_report_round_trip(self):
        cards = self.write("cards.json", [card("a"), card("b")])
        sheet_path = self.root / "sheet.json"
        self.assertEqual(self.call(["rating-sheet", "--cards", str(cards),
                                    "--secret", "synthetic-secret",
                                    "--out", str(sheet_path)]), 0)
        sheet_text = sheet_path.read_text(encoding="utf-8")
        self.assertNotIn("a" * 64, sheet_text)
        self.assertNotIn('"arm"', sheet_text)
        sheet = self.load(sheet_path)
        self.assertEqual(len(sheet["items"]), 2)

        items = [row["item_id"] for row in sheet["items"]]
        rows = []
        for index, item in enumerate(items):
            for rater, ready in (("R1", True), ("R2", True)):
                rows.append({"schema": "RATING_ROW_V002", "item_id": item,
                             "rater_id": rater, "score": 3 if ready else 1,
                             "ready": ready, "minutes": 4.0,
                             "notes_scanned": True,
                             "created_at": "2026-12-11T12:00:00+00:00"})
        rows_path = self.write("rows.json", rows)
        arms_path = self.write("arms.json", [{"id": "A", "name": "alpha"},
                                            {"id": "B", "name": "beta"}])
        ingested_path = self.root / "rows-clean.json"
        self.assertEqual(self.call(["rating-ingest", "--sheet", str(sheet_path),
                                    "--rows", str(rows_path), "--arms", str(arms_path),
                                    "--out", str(ingested_path)]), 0)
        clean = self.load(ingested_path)
        self.assertEqual(clean["count"], 4)

        assignment = self.write("assignment.json", {items[0]: "A", items[1]: "B"})
        evaluation_path = self.root / "evaluation.json"
        self.assertEqual(self.call(["rating-evaluate", "--sheet", str(sheet_path),
                                    "--rows", str(ingested_path),
                                    "--assignment", str(assignment),
                                    "--arms", str(arms_path),
                                    "--permutations", "100",
                                    "--out", str(evaluation_path)]), 0)
        evaluation = self.load(evaluation_path)
        self.assertEqual(evaluation["schema"], "RATING_EVALUATION_V002")
        self.assertEqual(evaluation["agreement"]["status"], "PASS")
        self.assertEqual(len(evaluation["contrasts"]), 1)

        self.assertEqual(self.call(["rating-report", "--evaluation",
                                    str(evaluation_path)]), 0)

    def test_an_arm_name_in_notes_refuses_with_a_non_zero_exit(self):
        cards = self.write("cards.json", [card("a"), card("b")])
        sheet_path = self.root / "sheet.json"
        self.assertEqual(self.call(["rating-sheet", "--cards", str(cards),
                                    "--secret", "synthetic-secret",
                                    "--out", str(sheet_path)]), 0)
        item = self.load(sheet_path)["items"][0]["item_id"]
        rows = self.write("rows.json", [{
            "schema": "RATING_ROW_V002", "item_id": item, "rater_id": "R1",
            "score": 4, "ready": True, "minutes": 2.0, "notes_scanned": True,
            "notes": "alpha is clearly better", "created_at": "2026-12-11T12:00:00+00:00"}])
        arms = self.write("arms.json", [{"id": "A", "name": "alpha"},
                                        {"id": "B", "name": "beta"}])
        self.assertEqual(self.call(["rating-ingest", "--sheet", str(sheet_path),
                                    "--rows", str(rows), "--arms", str(arms),
                                    "--out", str(self.root / "out.json")]), 2)


if __name__ == "__main__":
    unittest.main()

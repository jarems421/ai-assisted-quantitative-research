"""Critique and refinement V002: cosmetic edits, accounting and duplicates."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import scout as S


def _measurement():
    return {"source": "catalogue", "field": "signal", "join_key": "entity,date",
            "population": "listed shares", "window": "2015-2024", "expected_n": 240,
            "cheapest_weakening_check": "one-feature sort", "analyst_hours": 2.0}


def _card(title="Signal predicts the next return"):
    return {"title": title, "mechanism": "Underreaction to a public signal.",
            "predictor": "signal", "outcome": "next return", "units": "return",
            "falsifier": "The association is zero.", "source_route": "catalogue",
            "uncertainty": "Sample and regime dependence.", "measurement": _measurement()}


def _critique(field="title", severity="HARD"):
    return {"findings": [{"card_index": 0, "finding_id": "F01", "dimension": "SCIENTIFIC",
                          "severity": severity, "field": field,
                          "quote": "Signal predicts", "problem": "The claim is too strong.",
                          "proposed_change": "Name the association, not a prediction."}]}


class RefinementTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_whitespace_edit_is_cosmetic(self):
        revised = [_card("Signal  predicts the next return")]
        revised[0]["responses"] = [{"finding_id": "F01", "disposition": "CHANGED",
                                    "justification": "reworded"}]
        with self.assertRaisesRegex(LabError, "REFINEMENT_COSMETIC"):
            S.refine_cards([_card()], _critique(), revised, self.root / "r2")

    def test_a_real_change_needs_a_review_and_passes(self):
        revised = [_card("The signal is associated with the next return")]
        revised[0]["responses"] = [{"finding_id": "F01", "disposition": "CHANGED",
                                    "justification": "reworded"}]
        # A changed field without a re-review is refused.
        with self.assertRaisesRegex(LabError, "CRITIC_REVIEW_MISSING"):
            S.refine_cards([_card()], _critique(), revised, self.root / "r2b",
                           re_review=[])
        written = S.refine_cards([_card()], _critique(), revised, self.root / "r2c",
                                 re_review=[{"finding_id": "F01", "critic": "SCIENTIFIC",
                                             "verdict": "RESOLVED"}])
        self.assertEqual(written["status"], "RECORDED")
        saved = json.loads((self.root / "r2c" / "cards-v2.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["re_review"][0]["verdict"], "RESOLVED")

    def test_a_retained_hard_finding_needs_a_reason(self):
        revised = [_card()]
        revised[0]["responses"] = [{"finding_id": "F01", "disposition": "RETAINED"}]
        with self.assertRaisesRegex(LabError, "RETAINED_REASON"):
            S.refine_cards([_card()], _critique(), revised, self.root / "r2")


class AccountingTests(unittest.TestCase):

    def test_entered_mechanisms_must_be_accounted_for(self):
        cards = [_card()]
        with self.assertRaisesRegex(LabError, "MECHANISM_UNACCOUNTED"):
            S.account_mechanisms(3, cards, deferred=[], dropped=[])
        result = S.account_mechanisms(2, cards, deferred=[{"id": "M2", "reason": "unmeasurable"}])
        self.assertEqual(result["status"], "ACCOUNTED")

    def test_a_paraphrase_with_the_same_mechanism_is_a_duplicate(self):
        left = _card("Signal A predicts return")
        right = _card("A different sentence about the same mechanism")
        mechanism = {"actor": "investors", "friction": "underreaction",
                     "information_channel": "public filing", "transmission": "price",
                     "sign": "positive", "horizon": "days"}
        left["mechanism"], right["mechanism"] = dict(mechanism), dict(mechanism)
        report = S.mechanism_report([left, right])
        self.assertEqual(report["mechanism_schema_duplicates"], [[0, 1]])

    def test_diversity_requires_three_classes_or_a_declared_scope(self):
        cards = [{"mechanism_class": "UNDERREACTION"}, {"mechanism_class": "LIQUIDITY"}]
        self.assertEqual(S.diversity(cards)["status"], "FAIL")
        self.assertEqual(S.diversity(cards, declared_scope="one narrow objective")["status"],
                         "PASS")
        cards.append({"mechanism_class": "ATTENTION"})
        self.assertEqual(S.diversity(cards)["status"], "PASS")


if __name__ == "__main__":
    unittest.main()

"""WP-08: typed memory records, strict outcome semantics and brief binding."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import knowledge as K
from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import contracts_v003 as CT
from src.research.lab_v1 import memory as M
from src.research.lab_v1 import scout as S

DATASET = "d" * 64
RESULT = "a" * 64


def experiment(ident="E1", hypothesis_id="H1"):
    return {
        "id": ident, "hypothesis_id": hypothesis_id, "family": "pricing", "tags": ["pricing"],
        "hypothesis": {"mechanism": "Freight costs pass into shelf prices.",
                       "predictor": "freight cost", "outcome": "shelf price"},
    }


def result(stage, classification, *, result_sha=RESULT, falsifier_observed=False):
    mapping = {"CRUCIBLE": ("CRUCIBLE_INVESTIGATION_RESULT_V001", "investigation_id"),
               "WHETSTONE": ("WHETSTONE_EVALUATION_RESULT_V001", "evaluation_id"),
               "TEMPER": ("TEMPER_BACKTEST_RESULT_V001", "backtest_id")}
    schema, key = mapping[stage]
    return {key: "INV-1", "schema": schema, "classification": classification,
            "result_sha256": result_sha, "dataset": {"sha256": DATASET},
            "falsifier_observed": falsifier_observed,
            "sample": {"rows_used": 120, "periods": 12}}


def context():
    return {"campaign_id": "C1", "programme_id": "PROG-1", "dataset_sha256": DATASET,
            "fixture": "SYNTHETIC"}


def typed(stage="TEMPER", classification="NO_POSITIVE_NET_PERFORMANCE"):
    return M.memory_record(context(), experiment(), stage, result(stage, classification))


class OutcomeTests(unittest.TestCase):
    def test_confirmed_is_success_and_not_a_prior_failure(self):
        record = M.confirmation_record(context(), experiment(), {
            "status": "CONFIRMED", "confirmation_dataset_sha256": DATASET,
            "result_sha256": RESULT, "handoff_rows": 60})
        self.assertEqual(record["outcome_class"], "CONFIRMED")
        self.assertIsNone(record["failure_class"])
        brief = K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)
        self.assertEqual(brief["prior_failures"], [])
        self.assertEqual(brief["closed_mechanisms"], [])

    def test_supported_association_does_not_close_a_mechanism(self):
        record = typed("CRUCIBLE", "SUPPORTED_ASSOCIATION")
        derived = K.derive(record)
        self.assertTrue(derived["success"])
        self.assertFalse(derived["closed_mechanism"])
        brief = K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)
        self.assertEqual(brief["closed_mechanisms"], [])
        self.assertEqual(brief["prior_failures"], [])

    def test_contradicted_with_a_falsifier_closes_the_mechanism(self):
        record = M.memory_record(context(), experiment(), "CRUCIBLE",
                                 result("CRUCIBLE", "CONTRADICTED", falsifier_observed=True))
        self.assertEqual(record["outcome_class"], "CONTRADICTED")
        self.assertEqual(record["failure_class"], "MECHANISM_FALSIFIED")
        self.assertTrue(record["falsifier_observed"])
        brief = K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)
        self.assertEqual(len(brief["closed_mechanisms"]), 1)
        self.assertEqual(brief["prior_failures"], [])

    def test_contradicted_without_a_falsifier_is_not_closed(self):
        record = typed("CRUCIBLE", "CONTRADICTED")
        self.assertEqual(record["failure_class"], "DIRECTION_CONTRADICTED")
        self.assertFalse(record["falsifier_observed"])
        brief = K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)
        self.assertEqual(brief["closed_mechanisms"], [])
        self.assertEqual(len(brief["prior_failures"]), 1)

    def test_interval_outcomes_are_not_folded_into_operational_failure(self):
        dataset = "d" * 64
        cases = {
            "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE": ("SUPPORTED", None),
            "EVIDENCE_AGAINST_DECLARED_MAGNITUDE": ("UNINFORMATIVE",
                                                     "DECLARED_MAGNITUDE_NOT_SUPPORTED"),
            "MAGNITUDE_UNCERTAIN": ("UNRESOLVED", "MAGNITUDE_UNCERTAIN"),
        }
        for status, (outcome, failure) in cases.items():
            with self.subTest(status=status):
                record = M.confirmation_record(context(), experiment(), {
                    "status": status, "confirmation_dataset_sha256": dataset,
                    "result_sha256": RESULT, "handoff_rows": 60})
                self.assertEqual(record["outcome_class"], outcome)
                self.assertEqual(record["failure_class"], failure)

    def test_an_unknown_confirmation_status_is_refused(self):
        with self.assertRaisesRegex(LabError, "MEMORY_CONFIRMATION_STATUS"):
            M.confirmation_record(context(), experiment(), {
                "status": "PROBABLY_FINE", "confirmation_dataset_sha256": DATASET,
                "result_sha256": RESULT, "handoff_rows": 60})

    def test_rejected_stays_a_failure(self):
        record = M.confirmation_record(context(), experiment(), {
            "status": "REJECTED", "confirmation_dataset_sha256": DATASET,
            "result_sha256": RESULT, "handoff_rows": 60})
        self.assertEqual(record["outcome_class"], "REJECTED")
        brief = K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)
        self.assertEqual(len(brief["prior_failures"]), 1)
        self.assertEqual(brief["closed_mechanisms"], [])

    def test_reconsideration_retains_period_source_and_blocker(self):
        record = typed("TEMPER", "POSITIVE_BUT_NOT_DEFLATED")
        record["blockers"] = ["valid_join"]
        record["reconsider_if"] = ["NEW_PERIOD", "NEW_MEASUREMENT"]
        record = M.seal(record)
        brief = K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)
        row = brief["prior_failures"][0]
        self.assertEqual(row["reconsider_if"], ["NEW_PERIOD", "NEW_MEASUREMENT"])
        self.assertEqual(row["source_refs"], [RESULT])
        self.assertEqual(row["measurement_blockers"], ["valid_join"])
        self.assertEqual(row["claim_sha256"], record["claim_sha256"])


class BriefTests(unittest.TestCase):
    def _brief(self):
        record = typed("TEMPER", "POSITIVE_BUT_NOT_DEFLATED")
        return K.Index([record]).brief({"fingerprint": record["fingerprint"]}, budget=5)

    def test_scout_accepts_the_index_brief(self):
        S._check_brief(self._brief())

    def test_forged_brief_hash_is_refused(self):
        bad = dict(self._brief())
        bad["count"] = 7
        with self.assertRaises(Exception) as caught:
            S._check_brief(bad)
        self.assertIn("MEMORY_BRIEF_MISMATCH", str(caught.exception))

    def test_the_brief_hash_is_stable(self):
        first, second = self._brief(), self._brief()
        self.assertEqual(first["brief_sha256"], second["brief_sha256"])


class WritingTests(unittest.TestCase):
    def test_second_campaign_accumulates_in_the_same_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = typed("TEMPER", "NO_POSITIVE_NET_PERFORMANCE")
            second = M.memory_record(
                {**context(), "campaign_id": "C2"}, experiment("E2", "H2"),
                "CRUCIBLE", result("CRUCIBLE", "SUPPORTED_ASSOCIATION", result_sha="b" * 64))
            self.assertEqual(M.write_record(root, first), "RECORDED")
            self.assertEqual(M.write_record(root, second), "RECORDED")
            self.assertEqual(len(M.load_records(root)), 2)
            self.assertEqual(len(K.Index.from_root(root).records), 2)

    def test_record_is_write_once_and_a_changed_record_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = typed("CRUCIBLE", "CONTRADICTED")
            self.assertEqual(M.write_record(root, record), "RECORDED")
            self.assertEqual(M.write_record(root, record), "ALREADY_RECORDED")
            changed = M.seal({**record, "population": "A DIFFERENT POPULATION"})
            with self.assertRaises(Exception) as caught:
                M.write_record(root, changed)
            self.assertIn("MEMORY_RECORD_CHANGED", str(caught.exception))

    def test_campaign_writes_one_terminal_record_per_experiment(self):
        class Fake:
            def __init__(self, run, declared):
                self.path = run / "armoury.jsonl"
                self.declared_root = declared
                self.memory_context = context()
                self.entries = []

            def load(self):
                return self.entries

            def append(self, value):
                self.entries.append({"entry": value})

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "run"
            run.mkdir()
            declared = root / "memory"
            declared.mkdir()
            fake = Fake(run, declared)
            C._armoury(fake, experiment(), "CRUCIBLE",
                       result("CRUCIBLE", "SUPPORTED_ASSOCIATION", result_sha="c" * 64))
            C._armoury(fake, experiment(), "WHETSTONE",
                       result("WHETSTONE", "INCREMENTAL_SKILL_SUPPORTED", result_sha="b" * 64))
            C._armoury(fake, experiment(), "TEMPER",
                       result("TEMPER", "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"))
            self.assertEqual(len(M.load_records(declared)), 1)
            self.assertEqual(M.load_records(declared)[0]["stage"], "TEMPER")
            C._armoury(fake, experiment("E2", "H2"), "CRUCIBLE",
                       result("CRUCIBLE", "CONTRADICTED", result_sha="e" * 64))
            self.assertEqual(len(M.load_records(declared)), 2)

    def test_confirmation_record_is_written_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = M.confirmation_record(context(), experiment(), {
                "status": "CONFIRMED", "confirmation_dataset_sha256": DATASET,
                "result_sha256": RESULT, "handoff_rows": 60})
            self.assertEqual(M.write_record(root, record), "RECORDED")
            self.assertEqual(M.write_record(root, record), "ALREADY_RECORDED")
            self.assertEqual(len(M.load_records(root)), 1)


class LegacyTests(unittest.TestCase):
    def test_v001_armoury_record_is_readable(self):
        derived = K.derive({"hypothesis_id": "H", "stage": "TEMPER",
                            "classification": "NO_POSITIVE_NET_PERFORMANCE",
                            "result_sha256": "b" * 64, "tags": ["pricing"]})
        self.assertEqual(derived["failure_class"], "PORTFOLIO_COST_FAILURE")
        self.assertFalse(derived["closed_mechanism"])

    def test_memory_schema_is_registered(self):
        self.assertEqual(CT.schema("MEMORY_RECORD_V002").version, 2)

    def test_a_record_validates_against_the_registry(self):
        CT.validate("MEMORY_RECORD_V002", typed("TEMPER", "NO_POSITIVE_NET_PERFORMANCE"))


if __name__ == "__main__":
    unittest.main()

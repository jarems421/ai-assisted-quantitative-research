"""Evidence-gated failure diagnosis: no manufactured falsification."""
from __future__ import annotations

import unittest

from src.research.intelligence_v1 import diagnosis as DIAG
from src.research.intelligence_v1 import taxonomy as T


def probe(*, failed=(), unknown=()):
    rows = [{"check": "FIELD_UNKNOWN", "status": "PASS", "observed": {},
             "limit": None, "detail": ""}]
    for name, status in [(name, "FAIL") for name in failed] + \
                        [(name, "NOT_COMPUTED") for name in unknown]:
        rows.append({"check": name, "status": status, "observed": {},
                     "limit": None, "detail": ""})
    return {"schema": "MEASUREMENT_PROBE_V001",
            "status": "BLOCKED" if failed else "INCOMPLETE" if unknown else "PASS",
            "rows": rows, "refusals": list(failed) + list(unknown)}


def record(classification="CONTRADICTED", *, falsifier=False, status="COMPLETE",
           achieved=0.9, target=0.8):
    return {"stage": "CRUCIBLE", "status": status, "classification": classification,
            "reason": None, "falsifier_observed": falsifier,
            "sample": {"rows_used": 500, "periods": 120},
            "power": {"achieved_power": achieved, "target_power": target,
                      "periods": 120, "min_periods": 36}}


class DiagnosisTests(unittest.TestCase):
    def test_operational_failure_is_not_scientific(self):
        value = DIAG.diagnose(record("ERROR", status="ERROR"))
        self.assertEqual(value["primary"], T.OPERATIONAL_FAILURE)
        self.assertEqual(value["mechanism_status"], "MECHANISM_NOT_TESTED")
        self.assertFalse(value["mechanism_falsified"])
        self.assertIn("MEASUREMENT_FAILURE",
                      [row["label"] for row in value["refused_labels"]])

    def test_unavailable_source_is_not_a_measurement_failure(self):
        value = DIAG.diagnose(
            record("NOT_SUPPORTED"),
            eligibility={"status": "REFUSED", "refusals": ["SOURCE_STOPPED"],
                         "dataset_sha256": "a" * 64})
        self.assertEqual(value["primary"], T.SOURCE_UNAVAILABLE)
        self.assertIn("SOURCE_STOPPED", value["eligibility"]["source"])

    def test_measurement_probe_failure_wins_over_a_contradicted_sign(self):
        value = DIAG.diagnose(record("CONTRADICTED"),
                              probe=probe(failed=["FIELD_UNKNOWN"]))
        self.assertEqual(value["primary"], T.MEASUREMENT_FAILURE)
        self.assertEqual(value["refused_labels"][0]["label"], T.MECHANISM_FALSIFIED)
        self.assertIn("measurement probe", value["refused_labels"][0]["reason"])

    def test_quality_failure_is_a_measurement_failure(self):
        value = DIAG.diagnose(record("CONTRADICTED"),
                              quality={"quality_status": "FAIL",
                                       "gates": {"DELISTING_COVERAGE": "FAIL"}})
        self.assertEqual(value["primary"], T.MEASUREMENT_FAILURE)
        self.assertEqual(value["quality"]["failed_gates"], ["DELISTING_COVERAGE"])

    def test_low_power_is_insufficient_not_falsification(self):
        value = DIAG.diagnose(record("NOT_SUPPORTED", achieved=0.2, target=0.8))
        self.assertEqual(value["primary"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertEqual(value["mechanism_status"], "MECHANISM_NOT_TESTED")

    def test_contradicted_direction_is_not_falsification(self):
        value = DIAG.diagnose(record("CONTRADICTED"),
                              probe=probe(), design={"valid": True})
        self.assertEqual(value["primary"], T.DIRECTION_CONTRADICTED)
        self.assertTrue(value["direction_contradicted"])
        self.assertFalse(value["mechanism_falsified"])

    def test_falsification_needs_a_probe_and_a_valid_design(self):
        missing_probe = DIAG.diagnose(record("CONTRADICTED", falsifier=True),
                                      design={"valid": True})
        self.assertNotEqual(missing_probe["primary"], T.MECHANISM_FALSIFIED)
        self.assertIn("MECHANISM_FALSIFIED",
                      [row["label"] for row in missing_probe["refused_labels"]])
        missing_design = DIAG.diagnose(record("CONTRADICTED", falsifier=True),
                                       probe=probe())
        self.assertNotEqual(missing_design["primary"], T.MECHANISM_FALSIFIED)
        self.assertIn("design", missing_design["refused_labels"][0]["reason"])

    def test_valid_test_can_falsify(self):
        value = DIAG.diagnose(record("CONTRADICTED", falsifier=True),
                              probe=probe(), design={"valid": True})
        self.assertEqual(value["primary"], T.MECHANISM_FALSIFIED)
        self.assertEqual(value["mechanism_status"],
                         "MECHANISM_CONTRADICTED_BY_THIS_TEST")
        self.assertTrue(value["mechanism_falsified"])
        self.assertEqual(DIAG.verify(value)["status"], "VERIFIED")

    def test_incomplete_probe_is_recorded_not_passed(self):
        value = DIAG.diagnose(record("NOT_SUPPORTED"),
                              probe=probe(unknown=["FALSIFIER_LOOSER_THAN_GATE"]))
        self.assertEqual(value["measurement"]["status"], "INCOMPLETE")
        self.assertIn("NOT_COMPUTED", " ".join(value["unresolved"]))

    def test_stage_specific_labels_are_kept(self):
        value = DIAG.diagnose({"stage": "WHETSTONE", "status": "COMPLETE",
                               "classification": "NO_INCREMENTAL_SKILL"})
        self.assertEqual(value["primary"], T.MODEL_FAILURE)
        self.assertEqual(value["recorded_label"], T.MODEL_FAILURE)
        persistent = DIAG.diagnose({"stage": "WHETSTONE", "status": "COMPLETE",
                                    "classification": "UNRESOLVED_HIGH_PERSISTENCE"})
        self.assertEqual(persistent["primary"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertEqual(persistent["recorded_label"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)

    def test_verify_refuses_manufactured_falsification(self):
        value = DIAG.diagnose(record("CONTRADICTED", falsifier=True),
                              probe=probe(), design={"valid": True})
        value["measurement"]["status"] = "INCOMPLETE"
        with self.assertRaisesRegex(Exception, "DIAGNOSIS_FALSIFIED_WITHOUT_PROBE"):
            DIAG.verify(value)

    def test_falsification_needs_recorded_power(self):
        record = {"stage": "CRUCIBLE", "status": "COMPLETE",
                  "classification": "CONTRADICTED", "falsifier_observed": True}
        value = DIAG.diagnose(record, probe=probe(), design={"valid": True})
        self.assertNotEqual(value["primary"], T.MECHANISM_FALSIFIED)
        self.assertTrue(any("power" in row["reason"]
                            for row in value["refused_labels"]))

    def test_low_power_contradiction_is_insufficient(self):
        value = DIAG.diagnose(record("CONTRADICTED", achieved=0.1, target=0.8),
                              probe=probe(), design={"valid": True})
        self.assertEqual(value["primary"], T.INSUFFICIENT_STATISTICAL_EVIDENCE)

    def test_malformed_probe_row_is_refused(self):
        with self.assertRaisesRegex(Exception, "DIAGNOSIS_PROBE"):
            DIAG.diagnose(record("NOT_SUPPORTED"), probe={"rows": ["garbage"]})

    def test_unknown_eligibility_refusal_is_not_a_measurement_failure(self):
        value = DIAG.diagnose(
            record("NOT_SUPPORTED"),
            eligibility={"status": "REFUSED",
                         "refusals": ["FIXTURE_NOT_ELIGIBLE:PUBLIC"]})
        self.assertEqual(value["primary"], T.SOURCE_UNAVAILABLE)
        self.assertEqual(value["measurement"]["status"] if value["measurement"] else None, None)

    def test_verify_refuses_a_falsification_without_a_valid_design(self):
        value = DIAG.diagnose(record("CONTRADICTED", falsifier=True),
                              probe=probe(), design={"valid": False})
        value["primary"] = T.MECHANISM_FALSIFIED
        value["falsifier_observed"] = True
        with self.assertRaisesRegex(Exception, "DIAGNOSIS_FALSIFIED_WITHOUT_DESIGN"):
            DIAG.verify(value)

    def test_measurement_validity_maps_observed_checks(self):
        validity = DIAG.measurement_validity(probe(failed=["UNIT_MISMATCH"]))
        self.assertEqual(validity["meaning_and_units"], "FAIL")
        self.assertIsNone(validity["material_exposure"])


if __name__ == "__main__":
    unittest.main()

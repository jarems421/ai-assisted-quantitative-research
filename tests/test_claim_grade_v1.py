"""WP-04: claim grade, MDE, power and programme-level error control."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import claims as CL
from src.research.lab_v1 import contracts_v003 as CT
from src.research.lab_v1 import ledger as L
from src.research.lab_v1 import memory as M
from src.research.spec import digest

HASH = "a" * 64


def packet(base):
    path = Path(base) / "packet.json"
    path.write_text(json.dumps({"schema": "LEVEL_A_READINESS_V001",
                                "paper": "synthetic fixture"}) + "\n", encoding="utf-8")
    return {"path": "packet.json",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def confirmatory_rules(base, **overrides):
    value = {
        "claim_grade": "CONFIRMATORY",
        "mde": {"metric": "RANK_IC", "value": 0.03, "basis": "COMPUTED_BEFORE_RUN"},
        "power": 0.8,
        "ic_periods": 60,
        "error_control": {"method": "BENJAMINI_HOCHBERG", "q": 0.10},
        "packet": packet(base),
    }
    value.update(overrides)
    return value


class GradeTests(unittest.TestCase):
    def test_exploratory_cannot_output_confirmed(self):
        self.assertEqual(CL.confirmation_status("EXPLORATORY", True, 0.2, None, 60),
                         "EXPLORATORY_CONFIRMED")
        with self.assertRaisesRegex(LabError, "CLAIM_GRADE_UNSUPPORTED"):
            CL.check_status("EXPLORATORY", "CONFIRMED")
        self.assertEqual(CL.confirmation_status("EXPLORATORY", False, 0.2, None, 60),
                         "REJECTED")

    def test_confirmatory_without_packet_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = confirmatory_rules(tmp)
            rules.pop("packet")
            with self.assertRaisesRegex(LabError, "PACKET_MISSING"):
                CL.declaration(rules, base=tmp)

    def test_packet_hash_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = confirmatory_rules(tmp)
            rules["packet"] = {"path": "packet.json", "sha256": HASH}
            with self.assertRaisesRegex(LabError, "PACKET_HASH_MISMATCH"):
                CL.declaration(rules, base=tmp)

    def test_a_confirmatory_declaration_binds_the_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            value = CL.declaration(confirmatory_rules(tmp), base=tmp)
            self.assertEqual(value["claim_grade"], "CONFIRMATORY")
            self.assertEqual(value["mde"]["value"], 0.03)
            self.assertEqual(value["power"], 0.8)
            self.assertEqual(value["ic_periods"], 60)
            self.assertEqual(value["error_control"]["q"], 0.10)
            self.assertEqual(len(value["packet"]["sha256"]), 64)

    def test_period_floor_and_power_are_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = confirmatory_rules(tmp, ic_periods=35)
            with self.assertRaisesRegex(LabError, "CLAIM_GRADE_UNSUPPORTED:PERIODS"):
                CL.declaration(rules, base=tmp)
            rules = confirmatory_rules(tmp, power=0.7)
            with self.assertRaisesRegex(LabError, "CLAIM_GRADE_UNSUPPORTED:POWER"):
                CL.declaration(rules, base=tmp)

    def test_missing_error_control_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = confirmatory_rules(tmp)
            rules.pop("error_control")
            with self.assertRaisesRegex(LabError, "CLAIM_GRADE_UNSUPPORTED:FDR_NOT_DECLARED"):
                CL.declaration(rules, base=tmp)


class EffectTests(unittest.TestCase):
    def test_a_small_effect_is_not_called_underpowered(self):
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", True, 0.01, 0.03, 60),
                         "SUPPORTED_BELOW_DECLARED_EFFECT")
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", True, 0.031, 0.03, 60),
                         "CONFIRMED")
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", True, None, 0.03, 60),
                         "NOT_COMPUTED")
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", False, 0.5, 0.03, 60),
                         "REJECTED")
        self.assertEqual(CL.confirmation_status_v004("CONFIRMATORY", True, 0.01, 0.03, 60),
                         "UNDERPOWERED")

    def test_mde_assessment_separates_effect_size_from_design_power(self):
        below = CL.mde_assessment(0.01, 0.03, [0.001, 0.02])
        self.assertEqual(below["status"], "EVIDENCE_AGAINST_DECLARED_EFFECT")
        against = CL.mde_assessment(0.001, 0.03, [-0.02, 0.01])
        self.assertEqual(against["status"], "EVIDENCE_AGAINST_DECLARED_EFFECT")
        above = CL.mde_assessment(0.04, 0.03, [0.01, 0.07])
        self.assertEqual(above["status"], "POINT_ESTIMATE_REACHES_DECLARED_EFFECT")
        supported = CL.mde_assessment(0.04, 0.03, [0.035, 0.07])
        self.assertEqual(supported["status"], "CONFIDENCE_SUPPORTED_ABOVE_DECLARED_EFFECT")
        imprecise = CL.mde_assessment(0.01, 0.03, [-0.02, 0.04])
        self.assertEqual(imprecise["status"], "MAGNITUDE_UNCERTAIN")
        underpowered = CL.mde_assessment(0.04, 0.03, [0.01, 0.07], power=0.7)
        self.assertEqual(underpowered["power_status"], "UNDERPOWERED_DESIGN")
        self.assertEqual(underpowered["effect_threshold_kind"],
                         "DECLARED_MINIMUM_DETECTABLE_EFFECT")

    def test_confidence_interval_controls_the_confirmatory_magnitude_claim(self):
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", True, 0.031, 0.03, 60,
                                               [0.006, 0.056]),
                         "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE")
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", True, 0.031, 0.03, 60,
                                               [0.035, 0.056]), "CONFIRMED")
        self.assertEqual(CL.confirmation_status("CONFIRMATORY", True, 0.031, 0.03, 60,
                                               [0.001, 0.02]),
                         "EVIDENCE_AGAINST_DECLARED_MAGNITUDE")

    def test_joint_p_value_requires_both_components(self):
        result = {"analysis": {"metrics": {
            "ic_inference": "EWC", "ic_p_value_ewc": 0.000001,
            "paired_ic_difference_p": 0.049,
            "paired_ic_difference_resolution": "RESOLVED"}}}
        self.assertAlmostEqual(CL.joint_p_value(result), 0.049)
        self.assertAlmostEqual(CL.p_value(result), 0.000001)
        self.assertAlmostEqual(CL.paired_p_value(result), 0.049)
        result["analysis"]["metrics"]["paired_ic_difference_resolution"] = \
            "UNRESOLVED_INSUFFICIENT_PERIODS"
        self.assertIsNone(CL.joint_p_value(result))

    def test_power_uses_the_programme_threshold(self):
        self.assertAlmostEqual(CL.programme_threshold(0.10, 5), 0.10 / 30, places=12)
        ordinary = CL.power(0.03, 0.10, 250, alpha=0.05)
        programme = CL.power_at_programme_threshold(0.03, 0.10, 250, 0.10, 5)
        self.assertLess(programme, ordinary)

    def test_mde_formula_has_the_declared_power(self):
        value = CL.mde(0.10, 250, power=0.8, alpha=0.05)
        self.assertGreater(value["value"], 0)
        recovered = CL.power(value["value"], 0.10, 250, alpha=0.05)
        self.assertAlmostEqual(recovered, 0.8, places=6)

    def test_an_exploratory_pass_does_not_claim_the_declared_effect(self):
        self.assertEqual(CL.confirmation_status("EXPLORATORY", True, 0.01, 0.03, 60),
                         "EXPLORATORY_CONFIRMED")
        self.assertEqual(CL.confirmation_status("EXPLORATORY", True, 0.05, 0.03, 60),
                         "EXPLORATORY_CONFIRMED")


class ConfirmationVocabularyTests(unittest.TestCase):
    """Every claim label can travel through the writer and the validator."""

    def _confirmation(self, status):
        return {
            "schema": "LAB_CONFIRMATION_V003", "campaign_id": "C-1",
            "experiment_id": "E-1", "candidate_configuration_id": "E-1/temper@1.0",
            "status": status, "claim_grade": "CONFIRMATORY",
            "confirmation_dataset_sha256": "d" * 64,
            "deflation_basis": {"n": 5, "sigma": 0.1, "unit": "PER_PERIOD",
                                "method": "DECLARED", "source": "SELECTION_ACCOUNTING_V002"},
            "selection_accounting_sha256": "a" * 64, "dsr": 0.97, "gate": 0.95,
            "mde": 0.03, "one_use": True,
            "selection_range": {"start": "2021-01-04", "end": "2021-06-20"},
            "confirmation_range": {"start": "2021-07-01", "end": "2022-01-01"},
            "result_sha256": "b" * 64, "recorded_at_utc": "2026-12-13T00:00:00+00:00",
            "temper_deflation_basis": "DECLARED_TRIAL_DISPERSION",
            "authorises": [],
        }

    def test_every_claim_status_is_writable_and_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            for index, status in enumerate(CL.STATUSES):
                with self.subTest(status=status):
                    value = self._confirmation(status)
                    path = Path(tmp) / f"confirmation-{index}.json"
                    L.write_confirmation(path, value)
                    CT.validate("LAB_CONFIRMATION_V003", value)
                    CT.validate("CONFIRMATION_EXPOSURE_V001", {
                        "schema": "CONFIRMATION_EXPOSURE_V001",
                        "exposure_id": f"X-{index}", "run_id": "R-1",
                        "dataset_sha256": "d" * 64,
                        "observation": {"dataset_sha256": "d" * 64},
                        "state": "ACCESSED", "outcome": status,
                        "created_at": "2026-12-13T00:00:00+00:00"})

    def test_an_unknown_status_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(LabError, "CONFIRMATION_STATUS"):
                L.write_confirmation(Path(tmp) / "confirmation.json",
                                     self._confirmation("PROBABLY_FINE"))

    def test_interval_statuses_keep_their_distinct_reading(self):
        context = {"campaign_id": "C-1", "programme_id": "P-1",
                   "dataset_sha256": "d" * 64, "fixture": "SYNTHETIC"}
        experiment = {"id": "E-1", "hypothesis_id": "H-1"}
        expected = {
            "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE": ("SUPPORTED", None),
            "EVIDENCE_AGAINST_DECLARED_MAGNITUDE": ("UNINFORMATIVE",
                                                     "DECLARED_MAGNITUDE_NOT_SUPPORTED"),
            "MAGNITUDE_UNCERTAIN": ("UNRESOLVED", "MAGNITUDE_UNCERTAIN"),
        }
        for status, (outcome, failure) in expected.items():
            with self.subTest(status=status):
                record = M.confirmation_record(context, experiment, {
                    "status": status, "confirmation_dataset_sha256": "d" * 64,
                    "result_sha256": "b" * 64, "handoff_rows": 60})
                self.assertEqual(record["outcome_class"], outcome)
                self.assertEqual(record["failure_class"], failure)
                self.assertNotEqual(record["outcome_class"], "CONFIRMED")

    def test_block_bootstrap_zero_tail_is_not_unlimited_precision(self):
        metrics = {"ic_inference": "BLOCK_BOOTSTRAP", "ic_p_value_block": 0.0,
                   "ic_bootstrap_draws": 1000}
        self.assertIsNone(CL.p_value({"analysis": {"metrics": metrics}}))
        metrics["ic_p_value_block"] = 0.004
        self.assertEqual(CL.p_value({"analysis": {"metrics": metrics}}), 0.004)
        metrics["ic_p_value_block"] = 0.001
        self.assertIsNone(CL.p_value({"analysis": {"metrics": metrics}}))


class ErrorControlTests(unittest.TestCase):
    def test_spending_has_a_finite_budget_and_never_substitutes_iid(self):
        controls = [CL.sequential_control(0.04, i) for i in range(1, 1001)]
        self.assertLess(sum(row["threshold"] for row in controls), CL.DEFAULT_Q)
        self.assertEqual(controls[0]["programme_gate"], "PASS")
        self.assertEqual(controls[1]["programme_gate"], "FAIL")
        metrics = {"ic_inference": "EWC", "ic_p_value": 0.001, "ic_p_value_ewc": 0.12}
        result = {"analysis": {"metrics": metrics}}
        self.assertEqual(CL.p_value(result), 0.12)
        del metrics["ic_p_value_ewc"]
        self.assertIsNone(CL.p_value(result))

    def test_bh_adjustment_is_recomputed(self):
        result = CL.bh_adjust([0.01, 0.04, 0.03, 0.20], q=0.10)
        self.assertEqual(result["m"], 4)
        self.assertEqual([row["rank"] for row in result["rows"]], [1, 3, 2, 4])
        self.assertAlmostEqual(result["rows"][0]["adjusted_p"], 0.04, places=12)
        self.assertAlmostEqual(result["rows"][1]["adjusted_p"], 0.053333333333, places=9)
        self.assertAlmostEqual(result["rows"][2]["adjusted_p"], 0.053333333333, places=9)
        self.assertAlmostEqual(result["rows"][3]["adjusted_p"], 0.20, places=12)
        self.assertEqual(result["rejected"], 3)

    def test_hierarchical_control_preserves_raw_values(self):
        result = CL.programme_control([0.2, 0.01], q=0.10, method="HIERARCHICAL_GATE")
        self.assertEqual([row["adjusted_p"] for row in result["rows"]], [0.2, 0.01])
        self.assertEqual(result["rejected"], 1)

    def test_a_bad_q_is_refused(self):
        with self.assertRaisesRegex(LabError, "FDR_NOT_DECLARED"):
            CL.bh_adjust([0.01], q=0.0)


class PlanHashTests(unittest.TestCase):
    def _manifest(self, root, mde):
        for stage in ("crucible", "whetstone", "temper"):
            (Path(root) / f"{stage}.json").write_text("{}\n", encoding="utf-8")
        return {
            "schema": "LAB_CAMPAIGN_V002", "campaign_id": "CLAIM-1",
            "question": "Does the declared MDE enter the approved plan?",
            "fixture": "SYNTHETIC",
            "dataset": {"manifest": "dataset.json", "sha256": HASH},
            "_eligibility": {"status": "ELIGIBLE", "purpose": "DEMO",
                             "evidence_grade": "SYNTHETIC", "refusals": [], "warnings": []},
            "experiments": [{"id": "EXP-A", "hypothesis_id": "H-1", "family": "F",
                             "comparison_family": "G", "specs": {
                                 stage: f"{stage}.json" for stage in
                                 ("crucible", "whetstone", "temper")}}],
            "rules": {"max_experiments": 1, "max_stage_runs": 20,
                      "mde": {"metric": "RANK_IC", "value": mde,
                              "basis": "COMPUTED_BEFORE_RUN"}},
            "_base": str(root),
        }

    def test_mde_enters_the_plan_hash(self):
        with tempfile.TemporaryDirectory() as left, tempfile.TemporaryDirectory() as right:
            a = C._plan_value(self._manifest(left, 0.03))
            b = C._plan_value(self._manifest(right, 0.04))
            self.assertNotEqual(digest(a), digest(b))
            self.assertEqual(a["rules"]["claim"]["mde"]["value"], 0.03)

    def test_a_packet_binding_enters_the_plan_hash(self):
        with tempfile.TemporaryDirectory() as left, tempfile.TemporaryDirectory() as right:
            first = self._manifest(left, 0.03)
            first["rules"]["packet"] = {"path": "packet.json", "sha256": HASH}
            second = self._manifest(right, 0.03)
            second["rules"]["packet"] = {"path": "packet.json", "sha256": "b" * 64}
            self.assertNotEqual(digest(C._plan_value(first)), digest(C._plan_value(second)))


if __name__ == "__main__":
    unittest.main()

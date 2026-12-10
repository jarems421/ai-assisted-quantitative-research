"""Offline source planning: documented candidates, no request, no rights grant."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import evidence_plan as EP

CATALOGUE = {
    "schema": EP.CATALOGUE_SCHEMA, "checked_at": "2026-12-10",
    "sources": [
        {"id": "PUBLIC_PRICES", "name": "Public prices", "provider": "Example",
         "access": "PUBLIC_API", "eligibility": "PUBLIC",
         "coverage": {"start": "1990", "end": "PRESENT", "frequency": "DAILY", "geography": "US",
                      "entities": 100, "delisted_included": True, "point_in_time": "NOT_POINT_IN_TIME"},
         "features": ["TOTAL_RETURN_PRICE"], "licence": {"use": "PUBLIC_DOMAIN",
                                                         "redistribution": "PUBLIC_DOMAIN"}},
        {"id": "PAID_PIT", "name": "Paid PIT", "provider": "Example",
         "access": "PERSONAL_SUBSCRIPTION", "eligibility": "PERSONAL",
         "coverage": {"start": "1998", "end": "PRESENT", "frequency": "QUARTERLY", "geography": "US",
                      "entities": 100, "delisted_included": True, "point_in_time": "AS_REPORTED"},
         "features": ["FUNDAMENTALS", "RESTATEMENT_VINTAGES"],
         "licence": {"use": "RESEARCH_NON_COMMERCIAL", "redistribution": "NOT_PERMITTED"}},
        {"id": "INSTITUTION_PIT", "name": "Institution PIT", "provider": "Example",
         "access": "INSTITUTIONAL_SUBSCRIPTION", "eligibility": "INSTITUTIONAL_UNCONFIRMED",
         "coverage": {"start": "1980", "end": "PRESENT", "frequency": "QUARTERLY", "geography": "US",
                      "entities": 100, "delisted_included": True, "point_in_time": "VENDOR_SNAPSHOT"},
         "features": ["FUNDAMENTALS"], "licence": {"use": "RESEARCH_NON_COMMERCIAL",
                                                    "redistribution": "NOT_PERMITTED"}},
    ],
}


def requirement(**over):
    value = {"schema": EP.REQUIREMENT_SCHEMA, "id": "R1", "role": "PREDICTOR",
             "features": ["FUNDAMENTALS"], "geography": "US", "start": "1999-01-01",
             "frequency": "QUARTERLY", "delisted_required": True,
             "point_in_time_required": True, "maximum_access": "PERSONAL"}
    value.update(over)
    return value


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path = self.root / "catalogue.json"
        self.path.write_text(json.dumps(CATALOGUE), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_plan(self, requirements, name="plan.json"):
        request = self.root / f"{name}.request.json"
        request.write_text(json.dumps({"schema": "EVIDENCE_SOURCE_REQUEST_V001",
                                       "request_id": "T1", "requirements": requirements}),
                           encoding="utf-8")
        return EP.plan(request, self.path, self.root / name)

    def test_matches_documented_personal_source(self):
        result = self.run_plan([requirement()])
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["requirements"][0]["candidates"][0]["source_id"], "PAID_PIT")
        self.assertIn("RAW_PUBLICATION_NOT_PERMITTED",
                      result["requirements"][0]["candidates"][0]["flags"])
        self.assertEqual(result["authorises"], [])

    def test_institutional_route_is_listed_but_unconfirmed(self):
        result = self.run_plan([requirement(maximum_access="INSTITUTIONAL")])
        ids = [row["source_id"] for row in result["requirements"][0]["candidates"]]
        self.assertIn("INSTITUTION_PIT", ids)
        institutional = next(row for row in result["requirements"][0]["candidates"]
                             if row["source_id"] == "INSTITUTION_PIT")
        self.assertIn("ELIGIBILITY_UNCONFIRMED", institutional["flags"])

    def test_access_ceiling_excludes_institutional(self):
        result = self.run_plan([requirement(features=["FUNDAMENTALS"],
                                            maximum_access="PERSONAL")])
        ids = [row["source_id"] for row in result["requirements"][0]["candidates"]]
        self.assertNotIn("INSTITUTION_PIT", ids)

    def test_no_known_source_is_named(self):
        result = self.run_plan([requirement(features=["DELISTING_RETURN"])])
        self.assertEqual(result["requirements"][0]["status"], "NO_KNOWN_SOURCE")
        self.assertEqual(result["unmatched"], ["R1"])

    def test_non_point_in_time_is_refused_for_a_pit_requirement(self):
        result = self.run_plan([requirement(features=["TOTAL_RETURN_PRICE"],
                                            point_in_time_required=True)])
        self.assertEqual(result["requirements"][0]["status"], "NO_KNOWN_SOURCE")

    def test_plan_is_create_once_and_deterministic(self):
        self.run_plan([requirement()])
        with self.assertRaises(Exception):
            self.run_plan([requirement()])
        second = self.run_plan([requirement()], name="plan2.json")
        first = json.loads((self.root / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(first["requirements"], second["requirements"])

    def test_unknown_feature_is_rejected_not_ignored(self):
        with self.assertRaisesRegex(LabError, "REQUIREMENT_FEATURES"):
            self.run_plan([requirement(features=[])])


if __name__ == "__main__":
    unittest.main()

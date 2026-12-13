"""Phase Zero 4.1: a failed parent produces a child that actually executes."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import adaptive as AD
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import programme as PR
from src.research.lab_v1.__main__ import demo


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


class AdaptiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.demo = Path(cls.tmp.name) / "demo"
        demo(cls.demo, experiments=3, incremental=True)
        cls.home, cls.programme = cls._parent(Path(cls.tmp.name) / "parent",
                                              authority={"kind": "BOUNDED_EXPLORATORY",
                                                         "dimensions": ["MODEL"],
                                                         "max_children": 2,
                                                         "max_stage_runs": 40})
        cls.cost_home = cls._with_authority(Path(cls.tmp.name) / "cost-only", ["COST"])
        cls.cost_programme = cls.cost_home / "programme"
        cls.completed = Path(cls.tmp.name) / "completed"
        cls.completed.mkdir()
        PR.create(cls.completed / "programme", programme_id="PROG-COMPLETED-001",
                  owner="TEST", question="A supported parent has no failure.",
                  claim_grade="EXPLORATORY",
                  datasets=[{"sha256": json.loads(
                      (cls.demo / "campaign.json").read_text(encoding="utf-8"))["dataset"]["sha256"],
                      "fixture": "SYNTHETIC", "licence_ref": "SYNTHETIC_ONLY"}])
        plan = json.loads((cls.demo / "run" / "plan.json").read_text(encoding="utf-8"))
        PR.register_run(cls.completed / "programme", run_id="DEMO-RUN",
                        campaign_id=plan["campaign_id"],
                        plan_sha256=plan["plan_sha256"],
                        output_root=str((cls.demo / "run").resolve()),
                        manifest_path=str((cls.demo / "campaign.json").resolve()),
                        trials=24)
        PR.finish_run(cls.completed / "programme", "DEMO-RUN", status="COMPLETE", trials=24)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def _parent(cls, home, authority, programme_id="PROG-ADAPTIVE-001"):
        home.mkdir()
        for folder in ("specs", "selection"):
            shutil.copytree(cls.demo / folder, home / folder)
        campaign = json.loads((cls.demo / "campaign.json").read_text(encoding="utf-8"))
        experiment = next(row for row in campaign["experiments"] if row["id"] == "EXP-C")
        # A model failure at a declared skill threshold must still be compared
        # with a baseline that has cross-sectional information. A constant
        # baseline has no paired IC and would fail closed as insufficient
        # periods, not as a model failure.
        whetstone = json.loads(
            (cls.demo / "specs" / "whetstone_a.json").read_text(encoding="utf-8"))
        whetstone["model"] = {"primary": "RIDGE", "params": {"alpha": 1.0}}
        whetstone["metrics"]["minimum_skill"] = 0.9
        whetstone["evaluation_id"] = "WHT-ADAPTIVE"
        _write(home / "specs" / "whetstone_adaptive.json", whetstone)
        experiment["specs"] = {"crucible": "specs/crucible.json",
                               "whetstone": "specs/whetstone_adaptive.json",
                               "temper": "specs/temper_a.json"}
        campaign["campaign_id"] = "ADP-PARENT"
        campaign["experiments"] = [experiment]
        campaign["rules"] = {"max_experiments": 1, "max_stage_runs": 12,
                             "cost_multipliers": [1.0], "maximum_pbo": 0.5,
                             "max_signal_age_days": 5}
        campaign["programme"] = {"root": "programme", "programme_id": programme_id}
        PR.create(home / "programme", programme_id=programme_id, owner="TEST",
                  question="Does the parent fail on a declared skill gate?",
                  claim_grade="EXPLORATORY",
                  datasets=[{"sha256": campaign["dataset"]["sha256"],
                             "fixture": "SYNTHETIC", "licence_ref": "SYNTHETIC_ONLY"}],
                  adaptation_authority=authority)
        _write(home / "campaign.json", campaign)
        checked = C.check(home / "campaign.json")
        C.run(home / "campaign.json", home / "run", "TEST", checked["plan_sha256"])
        return home, home / "programme"

    @classmethod
    def _with_authority(cls, name, dimensions):
        home = Path(cls.tmp.name) / name
        home.mkdir()
        campaign = json.loads((cls.home / "campaign.json").read_text(encoding="utf-8"))
        campaign["campaign_id"] = "ADP-COST-PARENT"
        campaign["programme"] = {"root": "programme", "programme_id": "PROG-COST-001"}
        for folder in ("specs", "selection"):
            shutil.copytree(cls.home / folder, home / folder)
        PR.create(home / "programme", programme_id="PROG-COST-001", owner="TEST",
                  question="Only a cost child is preauthorised.",
                  claim_grade="EXPLORATORY",
                  datasets=[{"sha256": campaign["dataset"]["sha256"],
                             "fixture": "SYNTHETIC", "licence_ref": "SYNTHETIC_ONLY"}],
                  adaptation_authority={"kind": "BOUNDED_EXPLORATORY",
                                        "dimensions": dimensions, "max_children": 1,
                                        "max_stage_runs": 40})
        _write(home / "campaign.json", campaign)
        checked = C.check(home / "campaign.json")
        C.run(home / "campaign.json", home / "run", "TEST", checked["plan_sha256"])
        return home

    def test_failed_parent_produces_an_executing_child(self):
        card = AD.compile(self.programme, "ADP-PARENT", "EXP-C", child_id="CH-1",
                          dimension="MODEL",
                          change={"from": "RIDGE", "to": "OLS", "params": {}},
                          justification="The ridge model did not reach the declared skill "
                                        "gate; a linear model is the declared alternative.")
        self.assertEqual(card["card"]["authority"]["kind"], "WITHIN_PROGRAMME")
        self.assertEqual(card["card"]["failure_class"], "MODEL_FAILURE")
        parent_before = json.loads(
            (self.home / "run" / "summary.json").read_text(encoding="utf-8"))
        result = AD.execute(self.programme, card["manifest"], self.home / "children" / "CH-1",
                            "TEST", authorised=True)
        self.assertEqual(result["status"], "EXECUTED")
        self.assertGreaterEqual(result["ledger"]["configurations"], 1)
        state = PR.load(self.programme)
        self.assertTrue(state["children"]["CH-1"]["executed"])
        child = next(row for row in state["runs"].values() if row["run_id"] == "CH-1")
        self.assertEqual(child["status"], "COMPLETE")
        with self.assertRaisesRegex(LabError, "ADAPTIVE_CHILD_EXISTS"):
            AD.execute(self.programme, card["manifest"],
                       self.home / "children" / "CH-1-duplicate", "TEST", authorised=True)
        parent_after = json.loads(
            (self.home / "run" / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(parent_before["plan_sha256"], parent_after["plan_sha256"])
        self.assertEqual([row["status"] for row in parent_before["experiments"]],
                         [row["status"] for row in parent_after["experiments"]])

    def test_child_outside_the_declared_dimension_needs_the_owner(self):
        card = AD.compile(self.cost_programme, "ADP-COST-PARENT", "EXP-C", child_id="CH-2",
                          dimension="MODEL",
                          change={"from": "RIDGE", "to": "OLS", "params": {}},
                          justification="A model alternative outside the declared authority.")
        self.assertEqual(card["card"]["authority"]["kind"], "OWNER_APPROVAL")
        with self.assertRaisesRegex(LabError, "ADAPTIVE_APPROVAL_REQUIRED"):
            AD.execute(self.cost_programme, card["manifest"],
                       self.cost_home / "children" / "CH-2", "TEST", authorised=True)

    def test_supported_parent_proposes_no_child(self):
        with self.assertRaisesRegex(LabError, "ADAPTIVE_PARENT_SUCCEEDED"):
            AD.compile(self.completed / "programme", "DEMO-RUN", "EXP-A", child_id="CH-3",
                       dimension="MODEL", change={"from": "RIDGE", "to": "OLS"},
                       justification="No failure to answer.")

    def test_unimplemented_dimension_is_refused(self):
        with self.assertRaisesRegex(LabError, "ADAPTIVE_DIMENSION_UNSUPPORTED"):
            AD.compile(self.programme, "ADP-PARENT", "EXP-C", child_id="CH-4",
                       dimension="UNKNOWN",
                       change={"from": 1, "to": 2},
                       justification="No such dimension has an executable compiler.")


if __name__ == "__main__":
    unittest.main()

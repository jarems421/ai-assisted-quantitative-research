"""WP-2: a declared hypothesis selects a valid existing research design."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import init as I
from src.research.lab_v1 import programme as PR
from src.research.lab_v1.__main__ import demo
from src.research.crucible_v1 import contract as CC
from src.research.whetstone_v1 import contract as WC
from src.research.temper_v1 import contract as TC


def _write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _experiment(ident, **extra):
    base = {"id": ident, "hypothesis_id": f"H-{ident}", "family": "pricing",
            "comparison_family": ident, "features": ["x1"], "predictor": "x1",
            "signal": "x1", "review_tier": "STANDARD"}
    base.update(extra)
    return base


class CompilationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name) / "fixture"
        demo(cls.root, experiments=3, execute=False)
        campaign = json.loads((cls.root / "campaign.json").read_text(encoding="utf-8"))
        selection = json.loads((cls.root / "selection/manifest.json").read_text(encoding="utf-8"))
        whetstone = json.loads((cls.root / "specs/whetstone_a.json").read_text(encoding="utf-8"))
        cls.dataset = {"manifest": "selection/manifest.json", "sha256": selection["sha256"]}
        cls.folds = whetstone["validation"]["folds"][:2]
        cls.experiments = [
            _experiment("NEG", direction="NEGATIVE"),
            _experiment("PANEL", design="PANEL", entity="entity", cluster="entity",
                        controls=["noise"]),
            _experiment("PANEL2", design="PANEL", entity="entity"),
            _experiment("TS", design="TIME_SERIES", time="date", covariance="HAC",
                        hac_lags=2),
            _experiment("DIM", estimator="DIFF_IN_MEANS", covariance="CLASSICAL"),
            _experiment("LOGIT", estimator="LOGIT"),
        ]
        cls.plan = {"schema": "LAB_INIT_PLAN_V001", "campaign_id": "COMPILE-001",
                    "question": "Does a declared hypothesis select a valid design?",
                    "fixture": "SYNTHETIC", "dataset": cls.dataset,
                    "programme": {"root": "programme", "programme_id": "PRG-DEMO-001"},
                    "folds": cls.folds, "experiments": cls.experiments,
                    "rules": {"max_stage_runs": 80}}
        cls.plan_path = cls.root / "plan.json"
        _write(cls.plan_path, cls.plan)
        cls.out = cls.root / "compiled"
        cls.out.mkdir()
        PR.create(cls.out / "programme", programme_id="PRG-DEMO-001", owner="TEST",
                  question="Does a declared hypothesis select a valid design?",
                  claim_grade="EXPLORATORY")
        cls.result = I.build(cls.plan_path, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _spec(self, stage, ident):
        # The compiler names a spec with the declared experiment id, including
        # its case. Lower-casing here only matched on a case-insensitive host.
        return json.loads((self.out / "specs" / f"{stage}_{ident}.json")
                          .read_text(encoding="utf-8"))

    def test_all_generated_specs_validate(self):
        campaign = json.loads((self.out / "campaign.json").read_text(encoding="utf-8"))
        for experiment in campaign["experiments"]:
            for stage, validate in (("crucible", CC.validate_spec),
                                    ("whetstone", WC.validate_spec),
                                    ("temper", TC.validate_spec)):
                path = self.out / experiment["specs"][stage]
                validate(json.loads(path.read_text(encoding="utf-8")))

    def test_direction_and_measurement_follow_the_hypothesis(self):
        crucible = self._spec("crucible", "NEG")
        self.assertEqual(crucible["hypothesis"]["direction"], "NEGATIVE")
        self.assertIn("negative", crucible["hypothesis"]["statement"])
        self.assertEqual(crucible["variables"]["outcome"], "target")
        self.assertEqual(self._spec("whetstone", "NEG")["variables"]["target"], "target")

    def test_panel_and_time_series_dependence_are_declared(self):
        panel = self._spec("crucible", "PANEL")
        self.assertEqual(panel["design"], "PANEL")
        self.assertEqual(panel["variables"]["entity"], "entity")
        self.assertEqual(panel["variables"]["cluster"], "entity")
        self.assertEqual(panel["inference"]["covariance"], "CLUSTER")
        self.assertIn("noise", self._spec("whetstone", "PANEL")["variables"]["features"])
        ts = self._spec("crucible", "TS")
        self.assertEqual(ts["design"], "TIME_SERIES")
        self.assertEqual(ts["inference"]["covariance"], "HAC")
        self.assertEqual(ts["inference"]["hac_lags"], 2)

    def test_panel_defaults_cluster_to_entity(self):
        panel = self._spec("crucible", "PANEL2")
        self.assertEqual(panel["variables"]["cluster"], "entity")
        self.assertEqual(panel["inference"]["covariance"], "CLUSTER")

    def test_estimator_specific_inference_is_enforced(self):
        dim = self._spec("crucible", "DIM")
        self.assertEqual(dim["model"]["estimator"], "DIFF_IN_MEANS")
        self.assertEqual(dim["inference"]["covariance"], "CLASSICAL")
        self.assertEqual(dim["inference"]["family"], ["x1"])
        logit = self._spec("crucible", "LOGIT")
        self.assertEqual(logit["model"]["estimator"], "LOGIT")

    def test_incompatible_designs_are_refused(self):
        bad = json.loads(json.dumps(self.plan))
        bad["campaign_id"] = "COMPILE-BAD"
        bad["experiments"] = [_experiment("BAD", design="TIME_SERIES")]
        path = self.root / "bad-plan.json"
        _write(path, bad)
        with self.assertRaisesRegex(Exception, "TIME_SERIES_NEEDS_TIME"):
            I.build(path, self.root / "bad-out")

    def test_negative_hypothesis_executes_through_the_conductor(self):
        plan = json.loads(json.dumps(self.plan))
        plan["campaign_id"] = "COMPILE-RUN"
        plan["experiments"] = [_experiment("NEGRUN", direction="NEGATIVE")]
        plan["rules"] = {"max_stage_runs": 20}
        path = self.root / "run-plan.json"
        out = self.root / "run-out"
        out.mkdir()
        PR.create(out / "programme", programme_id="PRG-DEMO-001", owner="TEST",
                  question="Does a negative hypothesis execute?", claim_grade="EXPLORATORY")
        _write(path, plan)
        built = I.build(path, out)
        checked = C.check(out / "campaign.json")
        self.assertEqual(checked["status"], "READY")
        summary = C.run(out / "campaign.json", out / "run", "TEST", checked["plan_sha256"])
        self.assertEqual(summary["schema"], "LAB_CAMPAIGN_SUMMARY_V003")
        self.assertEqual(len(summary["experiments"]), 1)
        self.assertIn(summary["experiments"][0]["status"], {"COMPLETE", "FAILED"})


if __name__ == "__main__":
    unittest.main()

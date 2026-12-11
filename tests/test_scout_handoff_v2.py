"""Scout handoff V002 and its V003 campaign consumer."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import IntelligenceError
from src.research.intelligence_v1 import operational as OP
from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import consumer
from src.research.lab_v1.__main__ import demo
from src.research.spec import digest

STAGES = ("crucible", "whetstone", "temper")


def _plan():
    return {
        "predictor": {"name": "signal", "definition": "prior-day signal",
                      "unit": "ZSCORE", "source_fields": ["signal"],
                      "decision_clock": "OBSERVATION", "available_lag_periods": 1},
        "outcome": {"name": "next return", "definition": "close-to-close return",
                    "horizon_periods": 1, "realisation_clock": "TARGET_REALISATION"},
        "population": {"description": "synthetic panel", "universe_rule": "all",
                       "survivorship_treatment": "point-in-time"},
        "join": {"keys": ["entity", "date"], "max_lag_periods": 0},
        "sample": {"expected_n": 240, "history_start": "2021-01-04", "min_periods": 36},
        "falsifier": {"stage": "WHETSTONE", "metric": "RANK_IC", "comparator": "<",
                      "threshold": 0.03},
        "mde": {"metric": "RANK_IC", "value": 0.02, "basis": "80% power at n=240"},
        "competing_explanations": ["risk premium", "data error"],
        "cheapest_weakening": "one-feature sort with the same clock",
        "source_bindings": [{"source_id": "catalogue:demo", "state": "DECLARED_ACCESSIBLE",
                             "evidence_sha256": "b" * 64, "fields": ["signal", "date"]}],
    }


class HandoffTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.demo = demo(cls.root / "demo", experiments=3)
        cls.original = json.loads((cls.root / "demo" / "campaign.json").read_text(encoding="utf-8"))
        cls.out = cls.root / "demo" / "v3"
        cls.out.mkdir(parents=True)
        (cls.out / "specs").mkdir()
        cls.spec_paths = {}
        cls.cards = []
        for index, experiment in enumerate(cls.original["experiments"]):
            hashes, mapping = {}, {}
            for stage in STAGES:
                source = cls.root / "demo" / experiment["specs"][stage]
                target = cls.out / "specs" / f"{index}_{stage}.json"
                shutil.copyfile(source, target)
                relative = f"specs/{index}_{stage}.json"
                mapping[stage] = relative
                hashes[stage] = digest(json.loads(target.read_text(encoding="utf-8")))
            cls.spec_paths[experiment["id"]] = mapping
            card = {
                "id": f"CARD-{index + 1}",
                "hypothesis_id": experiment["hypothesis_id"],
                "hypothesis": f"Synthetic hypothesis {index + 1}",
                "claim_sha256": hashlib.sha256(f"claim-{index}".encode()).hexdigest(),
                "mechanism": {"actor": "investors", "friction": "underreaction",
                              "information_channel": "public price", "transmission": "drift",
                              "sign": "positive", "horizon": "days"},
                "measurement_plan": _plan(),
                "comparison_family": experiment["comparison_family"],
                "review_tier": "EXPLORATORY_PANEL",
                "specs": {stage: {"path": mapping[stage], "sha256": hashes[stage]}
                          for stage in STAGES},
            }
            card["card_sha256"] = digest(card)
            cls.cards.append(card)
        cls.handoff = OP.handoff_v2(
            objective_sha256=hashlib.sha256(b"objective").hexdigest(),
            lane="FORGE_MEASURE", batch_id="BATCH-V2-1",
            provider={"adapter": "TEST_FIXTURE", "model_id": "fixture-1",
                      "model_returned": "fixture-1", "reasoning": "none",
                      "prompt_sha256": hashlib.sha256(b"prompt").hexdigest()},
            cards=cls.cards, entered=len(cls.cards))
        cls.handoff_path = cls.out / "handoff.json"
        cls.handoff_path.write_text(json.dumps(cls.handoff, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8")
        cls.dataset = cls.original["dataset"]
        cls.result = consumer.build(
            cls.handoff_path, cls.out, campaign_id="LAB-V3-001", question="Bound handoff?",
            dataset={"manifest": "../selection/manifest.json",
                     "sha256": cls.original["dataset"]["sha256"]},
            specs={card["id"]: cls.spec_paths[exp["id"]]
                   for card, exp in zip(cls.cards, cls.original["experiments"])},
            rules={"max_experiments": 3, "max_stage_runs": 60,
                   "cost_multipliers": [1.0, 2.0, 3.0], "maximum_pbo": 0.5,
                   "max_signal_age_days": 5},
            programme_id="PROG-V3-001")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_handoff_re_derives_every_card_and_the_count(self):
        checked = OP.validate_handoff_v2(self.handoff)
        self.assertEqual(checked["status"], "VALID")
        self.assertEqual(checked["cards"], 3)
        tampered = json.loads(json.dumps(self.handoff))
        tampered["cards"][0]["specs"]["crucible"]["sha256"] = "c" * 64
        with self.assertRaisesRegex(Exception, "HANDOFF_CARD"):
            OP.validate_handoff_v2(tampered)

    def test_the_consumer_writes_v003_with_the_claim_and_spec_hashes(self):
        self.assertEqual(self.result["status"], "BUILT")
        manifest = json.loads((self.out / "campaign.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], "LAB_CAMPAIGN_V003")
        self.assertEqual(manifest["programme_id"], "PROG-V3-001")
        self.assertEqual(manifest["handoff_sha256"], self.handoff["handoff_sha256"])
        for row, card in zip(manifest["experiments"], self.cards):
            self.assertEqual(row["claim_sha256"], card["claim_sha256"])
            self.assertEqual(row["spec_sha256"],
                             {stage: card["specs"][stage]["sha256"] for stage in STAGES})
            self.assertTrue(row["measurement_bound"])
        plan = C.check(self.out / "campaign.json")
        self.assertEqual(plan["status"], "READY")
        self.assertEqual(plan["experiments"], 3)

    def test_a_changed_spec_byte_is_refused(self):
        target = self.out / "specs" / "0_crucible.json"
        original = target.read_bytes()
        value = json.loads(original)
        value["notes"] = value.get("notes", "") + " changed"
        target.write_text(json.dumps(value), encoding="utf-8")
        try:
            with self.assertRaises(LabError):
                C.check(self.out / "campaign.json")
        finally:
            target.write_bytes(original)

    def test_an_extra_experiment_is_refused_by_the_handoff(self):
        manifest = json.loads((self.out / "campaign.json").read_text(encoding="utf-8"))
        extra = json.loads(json.dumps(manifest["experiments"][0]))
        extra["id"] = "CARD-EXTRA"
        manifest["experiments"].append(extra)
        manifest["rules"]["max_experiments"] = 4
        path = self.out / "extra.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(LabError, "HANDOFF_EXPERIMENT_EXTRA"):
            C.check(path)

    def test_a_bare_spec_path_is_unhashed(self):
        broken = json.loads(json.dumps(self.cards))
        broken[0]["specs"]["crucible"] = "specs/0_crucible.json"
        broken[0]["card_sha256"] = digest({key: value for key, value in broken[0].items()
                                           if key != "card_sha256"})
        with self.assertRaisesRegex(IntelligenceError, "UNHASHED"):
            OP.handoff_v2(objective_sha256=hashlib.sha256(b"objective").hexdigest(),
                          lane="FORGE_MEASURE", batch_id="BATCH-V2-1",
                          provider=self.handoff["provider"], cards=broken, entered=3)

    def test_a_refused_build_writes_no_campaign(self):
        refused = self.root / "refused"
        refused.mkdir()
        (refused / "specs").mkdir()
        wrong = {card["id"]: {"crucible": "specs/0_crucible.json",
                              "whetstone": "specs/0_whetstone.json",
                              "temper": "specs/0_temper.json"} for card in self.cards}
        for card in self.cards:
            for stage in STAGES:
                shutil.copyfile(self.out / "specs" / f"0_{stage}.json",
                                refused / "specs" / f"0_{stage}.json")
        shutil.copyfile(self.handoff_path, refused / "handoff.json")
        with self.assertRaisesRegex(LabError, "HANDOFF_SPEC_CHANGED"):
            consumer.build(refused / "handoff.json", refused, campaign_id="LAB-V3-002",
                           question="Refused?", dataset={
                               "manifest": "../selection/manifest.json",
                               "sha256": self.original["dataset"]["sha256"]},
                           specs=wrong, rules={"max_experiments": 3, "max_stage_runs": 60},
                           programme_id="PROG-V3-002")
        self.assertFalse((refused / "campaign.json").exists())


if __name__ == "__main__":
    unittest.main()

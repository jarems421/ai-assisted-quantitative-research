"""One integrated lifecycle: Scout handoff to Lab campaign, Jev and memory.

Every boundary here is the real implementation:

* the Scout runs its own lanes, critics, refinement and handoff validation on an
  injected fixture provider;
* the campaign consumer reads that handoff and writes a real campaign manifest;
* the campaign executes the real Crucible, Whetstone and Temper engines on the
  Lab synthetic dataset and writes its own summary and ledger;
* Jev interprets the recorded stage result, and the memory index is built from
  the recorded outcome;
* a second generation reads that memory, and the first investigation cannot.

Only the provider is a fixture, and the dataset is the repository's own synthetic
fixture. No market claim is made anywhere in this module.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.research.intelligence_v1 import jev as J
from src.research.intelligence_v1 import knowledge as K
from src.research.intelligence_v1 import operational as O
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import consumer as CONS
from src.research.lab_v1 import memory as LM
from src.research.lab_v1.__main__ import demo

FP = "b" * 64
# The Scout declares the three stage spec paths it was given; the campaign later
# rebinds them to the dataset-bound files this repository actually executes.
SCOUT_SPECS = {"crucible": "c.json", "whetstone": "w.json", "temper": "t.json"}


def measure(**over):
    base = {"source": "synthetic panel", "field": "signal", "join_key": "entity",
            "population": "synthetic entities", "window": "2021", "expected_n": 300,
            "cheapest_weakening_check": "Shuffle the signal within each date.",
            "analyst_hours": 1}
    base.update(over)
    return base


def card(title, mechanism, predictor, outcome, **over):
    base = {"title": title, "mechanism": mechanism, "predictor": predictor, "outcome": outcome,
            "units": "return", "falsifier": "The coefficient is zero or negative.",
            "source_route": "Synthetic panel.", "uncertainty": "Synthetic fixture.",
            "measurement": measure()}
    base.update(over)
    return base


def generation_provider(cards):
    return O.FixtureProvider([
        {"match": "Stage 1:", "reply": {"ideas": [
            {"title": f"idea {index}", "mechanism": "m", "predictor": "p", "outcome": "o",
             "why_unusual": "w"} for index in range(6)]}},
        {"match": "Stage 2:", "reply": {"cards": cards, "rejected": []}},
        {"match": "scientific critic", "reply": {"findings": []}},
        {"match": "economic critic", "reply": {"findings": []}},
        {"match": "adversarial critic", "reply": {"findings": []}},
    ], declared_id="FIXTURE-LIFECYCLE")


def objective(campaign_id="LIFE-001"):
    return O.objective("Does a declared synthetic signal survive the full chain?",
                       campaign={"campaign_id": campaign_id, "family": "TREND",
                                 "budget": {"max_stage_runs": 24, "max_experiments": 4}},
                       catalogue=[{"source": "synthetic panel", "access": "ACCESSIBLE"}],
                       tags=["synthetic"])


class HandoffConsumerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def scout(self, cards=None):
        cards = cards or [card("A", "Switching costs delay pass-through.", "signal",
                               "next-day return"),
                          card("B", "Near-copy signals carry the same information.",
                               "signal_rev", "next-day return")]
        result = O.run(objective(), "FORGE_MEASURE", generation_provider(cards),
                       self.root / "scout", specs=SCOUT_SPECS)
        return result

    def test_a_session_is_accepted_as_its_own_recorded_handoff(self):
        result = self.scout()
        value, checked = CONS.load_handoff(self.root / "scout" / "session.json")
        self.assertEqual(checked["status"], "VALID")
        self.assertEqual(value["handoff_sha256"], result["handoff"]["handoff_sha256"])

    def test_a_changed_handoff_is_refused(self):
        self.scout()
        path = self.root / "scout" / "session.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["handoff"]["experiments"] = []
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(Exception, "HANDOFF_CHANGED"):
            CONS.load_handoff(path)

    def test_a_missing_spec_binding_is_refused(self):
        self.scout()
        with self.assertRaisesRegex(Exception, "SPECS_EXPERIMENT_MISMATCH"):
            CONS.build(self.root / "scout" / "session.json", self.root / "campaign",
                       campaign_id="LIFE-ALT", question="q",
                       dataset={"manifest": "m", "sha256": "0" * 64},
                       specs={}, rules={"max_experiments": 4, "max_stage_runs": 3})

    def test_the_consumer_never_changes_an_experiment(self):
        result = self.scout()
        demo(self.root / "lab", incremental=True)
        lab = self.root / "lab"
        manifest = json.loads((lab / "selection" / "manifest.json").read_text(encoding="utf-8"))
        built = CONS.build(self.root / "scout" / "session.json", self.root / "campaign",
                           campaign_id="LIFE-ALT", question="q",
                           dataset={"manifest": str(lab / "selection" / "manifest.json"),
                                    "sha256": manifest["sha256"]},
                           specs={row["id"]: {"crucible": str(lab / "specs" / "crucible.json"),
                                              "whetstone": str(lab / "specs" / "whetstone_a.json"),
                                              "temper": str(lab / "specs" / "temper_a.json")}
                                  for row in result["handoff"]["experiments"]},
                           rules={"max_experiments": 2, "max_stage_runs": 24,
                                  "maximum_pbo": 0.5, "cost_multipliers": [1.0, 2.0, 3.0],
                                  "max_signal_age_days": 5})
        written = json.loads((self.root / "campaign" / "campaign.json").read_text(encoding="utf-8"))
        source = {row["id"]: row for row in result["handoff"]["experiments"]}
        for experiment in written["experiments"]:
            original = source[experiment["id"]]
            for key in ("hypothesis_id", "family", "comparison_family", "review_tier",
                        "tags", "hypothesis"):
                self.assertEqual(experiment[key], original[key], key)
        self.assertEqual(built["status"], "BUILT")
        self.assertEqual(built["campaign_status"], "READY")
        self.assertEqual(built["experiments"], len(source))


class FullLifecycleTests(unittest.TestCase):
    """The chain the completion workstream could not demonstrate."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_scout_handoff_runs_a_real_campaign_and_feeds_jev_and_memory(self):
        demo(self.root / "lab", incremental=True)
        lab = self.root / "lab"
        lab_specs = lab / "specs"
        dataset = json.loads((lab / "selection" / "manifest.json").read_text(encoding="utf-8"))

        cards = [card("Strong", "Weak signals decay with the holding period.",
                      "signal", "next-day return"),
                 card("Near copy", "Near-copy signals carry the same information.",
                      "signal_rev", "next-day return")]
        session = O.objective(
            "Does a declared synthetic signal survive the full chain?",
            campaign={"campaign_id": "LIFE-002", "family": "TREND",
                      "budget": {"max_stage_runs": 24, "max_experiments": 4}},
            catalogue=[{"source": "synthetic panel", "access": "ACCESSIBLE"}],
            tags=["synthetic"])
        result = O.run(session, "FORGE_MEASURE", generation_provider(cards),
                       self.root / "scout",
                       specs=SCOUT_SPECS)
        self.assertEqual(result["handoff_validation"]["status"], "VALID")
        accepted = [row["id"] for row in result["handoff"]["experiments"]]
        self.assertEqual(len(accepted), 2)

        whetstones = ["whetstone_a.json", "whetstone_b.json"]
        built = CONS.build(
            self.root / "scout" / "session.json", self.root / "campaign",
            campaign_id="LIFE-002",
            question="Does a declared synthetic signal survive the full chain?",
            dataset={"manifest": str(lab / "selection" / "manifest.json"),
                     "sha256": dataset["sha256"]},
            specs={experiment_id: {"crucible": str(lab_specs / "crucible.json"),
                                   "whetstone": str(lab_specs / whetstones[index]),
                                   "temper": str(lab_specs / "temper_a.json")}
                   for index, experiment_id in enumerate(accepted)},
            rules={"max_experiments": 2, "max_stage_runs": 24, "maximum_pbo": 0.5,
                   "cost_multipliers": [1.0, 2.0, 3.0], "max_signal_age_days": 5})
        self.assertEqual(built["campaign_status"], "READY", built)
        self.assertEqual(len(built["plan_sha256"]), 64)

        summary = C.run(self.root / "campaign" / "campaign.json",
                        self.root / "campaign" / "run", "SYNTHETIC_FIXTURE",
                        built["plan_sha256"])
        self.assertEqual(summary["status"], "COMPLETE")
        self.assertEqual(len(summary["experiments"]), 2)
        # Every stage of every experiment really executed and recorded a hash.
        for experiment in summary["experiments"]:
            for stage in ("crucible", "whetstone"):
                self.assertEqual(experiment["stages"][stage]["status"], "COMPLETE")
                self.assertEqual(len(experiment["stages"][stage]["result_sha256"]), 64)

        # Jev reads the recorded stage result, not a manufactured one.
        experiment = summary["experiments"][0]
        record = {"hypothesis_id": experiment["id"], "stage": "TEMPER",
                  "classification": experiment["temper"]["classification"],
                  "result_sha256": experiment["temper"]["result_sha256"],
                  "dataset_sha256": summary["dataset"]["sha256"],
                  "lesson": "Synthetic signal evaluated after the declared cost.",
                  "tags": experiment["tags"],
                  "design": {"confirmation": (summary["confirmation"] or {}).get("status",
                                                                               "NOT_RUN")}}
        diagnosis = J.diagnose(record)
        self.assertEqual(diagnosis["status"], "DIAGNOSED")
        self.assertEqual(diagnosis["authorises"], [])
        self.assertEqual(diagnosis["evidence"][0]["sha256"], record["result_sha256"])
        self.assertFalse(diagnosis["scientific_conclusion_changed"])

        # The recorded outcome becomes retrievable memory, not a rewritten record.
        memory_root = self.root / "armoury"
        memory_root.mkdir()
        row = {"hypothesis_id": experiment["id"], "stage": "TEMPER",
               "classification": experiment["temper"]["classification"],
               "mechanism": "Weak signals decay with the holding period.",
               "predictor": "signal", "outcome_variable": "next-day return",
               "lesson": "Synthetic signal survived the declared cost model.",
               "tags": ["synthetic"], "result_sha256": experiment["temper"]["result_sha256"],
               "dataset_sha256": summary["dataset"]["sha256"],
               "fingerprint": LM.fingerprint("Weak signals decay with the holding period.",
                                             "signal", "next-day return")}
        (memory_root / "outcomes.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
        index = K.Index.from_root(memory_root)
        self.assertEqual(len(index.records), 1)
        brief = index.brief({"text": "After the cost, does the signal still pay?",
                             "tags": ["synthetic"]}, budget=5)
        self.assertGreaterEqual(brief["count"], 1)
        briefs = json.dumps(brief)
        self.assertIn(experiment["id"], briefs)

        # A second generation now sees that memory, in its own recorded prompt.
        second = O.run(session, "FORGE_M", generation_provider(
            [card("Follow-up", "Weak signals decay faster at higher turnover.",
                  "signal", "five-day return"),
             card("Follow-up 2", "Reversal is stronger after a high-turnover week.",
                  "signal_rev", "five-day return")]),
            self.root / "scout-2", index=index, specs=SCOUT_SPECS)
        self.assertEqual(second["handoff_validation"]["status"], "VALID")
        self.assertTrue(second["memory"]["used"])
        self.assertGreaterEqual(second["memory"]["records"], 1)
        prompt = json.dumps(second["prompts"])
        self.assertIn(experiment["id"], prompt)
        self.assertIn("closed_mechanisms", prompt)

        # The first investigation could not contain its own outcome: no memory was
        # supplied to it, and its own record was written only afterwards.
        self.assertFalse(result["memory"]["used"])
        self.assertIsNone(result["memory"]["brief_sha256"])

    def test_a_second_campaign_from_the_same_handoff_is_refused(self):
        demo(self.root / "lab", incremental=True)
        lab = self.root / "lab"
        dataset = json.loads((lab / "selection" / "manifest.json").read_text(encoding="utf-8"))
        session = O.objective(
            "Does a declared synthetic signal survive the full chain?",
            campaign={"campaign_id": "LIFE-003", "family": "TREND",
                      "budget": {"max_stage_runs": 24, "max_experiments": 4}},
            catalogue=[{"source": "synthetic panel", "access": "ACCESSIBLE"}],
            tags=["synthetic"])
        O.run(session, "FORGE_MEASURE",
              generation_provider([card("A", "Switching costs delay pass-through.",
                                        "signal", "next-day return"),
                                   card("B", "Near-copy signals carry the same information.",
                                        "signal_rev", "next-day return")]),
              self.root / "scout", specs=SCOUT_SPECS)
        experiments = json.loads((self.root / "scout" / "session.json")
                                 .read_text(encoding="utf-8"))["handoff"]["experiments"]
        specs = {row["id"]: {"crucible": str(lab / "specs" / "crucible.json"),
                             "whetstone": str(lab / "specs" / "whetstone_a.json"),
                             "temper": str(lab / "specs" / "temper_a.json")}
                 for row in experiments}
        kwargs = dict(campaign_id="LIFE-003", question="q",
                      dataset={"manifest": str(lab / "selection" / "manifest.json"),
                               "sha256": dataset["sha256"]},
                      specs=specs, rules={"max_experiments": 2, "max_stage_runs": 24})
        CONS.build(self.root / "scout" / "session.json", self.root / "campaign", **kwargs)
        with self.assertRaisesRegex(Exception, "CAMPAIGN_EXISTS"):
            CONS.build(self.root / "scout" / "session.json", self.root / "campaign", **kwargs)


if __name__ == "__main__":
    unittest.main()

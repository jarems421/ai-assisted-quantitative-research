"""WP-3A/3B: direct and sample-dependent adaptive children on real paths."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from src.research.lab_v1 import adaptive as AD
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import programme as PR
from src.research.lab_v1.__main__ import demo


class AdaptiveDimensions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.base_tmp.name) / "fixture"
        demo(cls.base, experiments=3, execute=False, incremental=True)

    @classmethod
    def tearDownClass(cls):
        cls.base_tmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "fixture"
        shutil.copytree(self.base, self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, high_cost=False, feature=None, missing=False):
        campaign_path = self.root / "campaign.json"
        manifest = json.loads(campaign_path.read_text(encoding="utf-8"))
        if high_cost:
            for experiment in manifest["experiments"]:
                path = self.root / experiment["specs"]["temper"]
                spec = json.loads(path.read_text(encoding="utf-8"))
                spec["costs"] = {"commission_bps": 1000, "slippage_bps": 1000,
                                 "short_borrow_bps_per_year": 100000}
                path.write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n",
                                encoding="utf-8")
        if feature or missing:
            name = "x1_missing" if missing else feature
            for experiment in manifest["experiments"]:
                crucible_path = self.root / experiment["specs"]["crucible"]
                crucible = json.loads(crucible_path.read_text(encoding="utf-8"))
                crucible["variables"]["predictors"] = [name]
                crucible["variables"]["primary"] = name
                crucible["inference"]["family"] = [name]
                crucible_path.write_text(json.dumps(crucible, indent=2, sort_keys=True) + "\n",
                                         encoding="utf-8")
                whetstone_path = self.root / experiment["specs"]["whetstone"]
                whetstone = json.loads(whetstone_path.read_text(encoding="utf-8"))
                whetstone["variables"]["features"] = [name]
                whetstone_path.write_text(json.dumps(whetstone, indent=2, sort_keys=True) + "\n",
                                          encoding="utf-8")
        checked = C.check(campaign_path)
        return C.run(campaign_path, self.root / "run", "TEST", checked["plan_sha256"])

    def _run_reversed(self):
        return self._run(feature="signal_rev")

    def _dataset_slice(self, days):
        full = self.root / "dataset" / "manifest.json"
        facts = D.verify(full)
        start = date.fromisoformat(facts["range"]["start"])
        end = (start + timedelta(days=days - 1)).isoformat()
        manifest, path = D.slice_panel(full, facts["range"]["start"], end,
                                       self.root / f"slice-{days}")
        return path

    def _replication_dataset(self):
        full = self.root / "dataset" / "manifest.json"
        facts = D.verify(full)
        start = date.fromisoformat(facts["range"]["start"])
        _, path = D.slice_panel(
            full, (start + timedelta(days=168)).isoformat(),
            (start + timedelta(days=199)).isoformat(), self.root / "replication")
        return path

    def _replication_folds(self, dataset):
        start = date.fromisoformat(D.verify(dataset)["range"]["start"])
        return [
            {"train_start": start.isoformat(),
             "train_end": (start + timedelta(days=13)).isoformat(),
             "test_start": (start + timedelta(days=16)).isoformat(),
             "test_end": (start + timedelta(days=19)).isoformat()},
            {"train_start": start.isoformat(),
             "train_end": (start + timedelta(days=17)).isoformat(),
             "test_start": (start + timedelta(days=20)).isoformat(),
             "test_end": (start + timedelta(days=25)).isoformat()},
        ]

    def _horizon_dataset(self):
        child = self._dataset_slice(200)
        return D.build_forward_target(child, 2, self.root / "horizon")[1]

    def _horizon_folds(self):
        spec = json.loads((self.root / "campaign.json").read_text(encoding="utf-8"))
        experiment = next(row for row in spec["experiments"] if row["id"] == "EXP-C")
        whetstone = json.loads((self.root / experiment["specs"]["whetstone"])
                               .read_text(encoding="utf-8"))
        parent_last = max(row["test_end"] for row in whetstone["validation"]["folds"])
        start = date.fromisoformat(D.verify(self.root / "selection" / "manifest.json")
                                   ["range"]["start"])
        folds = [
            {"train_start": start.isoformat(),
             "train_end": (start + timedelta(days=117)).isoformat(),
             "test_start": (start + timedelta(days=120)).isoformat(),
             "test_end": (start + timedelta(days=129)).isoformat()},
            {"train_start": start.isoformat(),
             "train_end": (start + timedelta(days=177)).isoformat(),
             "test_start": (start + timedelta(days=180)).isoformat(),
             "test_end": (start + timedelta(days=189)).isoformat()},
        ]
        self.assertGreater(folds[-1]["test_end"], parent_last)
        return folds

    def _execute(self, compiled):
        authority = compiled["card"]["authority"]["kind"]
        kwargs = {"approval": compiled["checked"]["plan_sha256"], "authorised": True}
        if authority == "WITHIN_PROGRAMME":
            kwargs["approval"] = None
        return AD.execute(self.root / "programme", compiled["manifest"],
                          self.root / "child-run", "TEST", **kwargs)

    def test_direction_contradiction_does_not_close_the_mechanism(self):
        summary = self._run_reversed()
        first = summary["experiments"][0]
        self.assertEqual(first["stages"]["crucible"]["classification"], "CONTRADICTED")
        diagnosis = AD._parent(self.root / "programme", summary["campaign_id"], "EXP-A")["diagnosis"]
        self.assertEqual(diagnosis["primary_failure_class"], "DIRECTION_CONTRADICTED")
        self.assertTrue(diagnosis["direction_contradicted"])
        self.assertFalse(diagnosis["falsifier_observed"])
        self.assertFalse(diagnosis["mechanism_falsified"])
        self.assertEqual(diagnosis["mechanism_status"], "MECHANISM_NOT_TESTED")

    def test_supported_parent_proposes_no_direction_child(self):
        summary = self._run()
        with self.assertRaisesRegex(Exception, "ADAPTIVE_PARENT_SUCCEEDED"):
            AD._parent(self.root / "programme", summary["campaign_id"], "EXP-A")

    def test_portfolio_child_of_cost_failure_executes(self):
        summary = self._run(high_cost=True)
        first = summary["experiments"][0]
        self.assertEqual(first["id"], "EXP-A")
        self.assertEqual(first["temper"]["classification"], "NO_POSITIVE_NET_PERFORMANCE")
        compiled = AD.compile(
            self.root / "programme", summary["campaign_id"], "EXP-A",
            child_id="PORT-COST", dimension="PORTFOLIO",
            change={"field": "quantile", "from": 0.2, "to": 0.3},
            justification="Test whether a less concentrated portfolio survives the same costs.")
        self.assertEqual(compiled["checked"]["status"], "READY")
        result = self._execute(compiled)
        self.assertEqual(result["status"], "EXECUTED")
        self.assertIn(result["stop_reason"], {"NO_POSITIVE_NET_PERFORMANCE", "TEMPER_ERROR",
                                              "COMPLETE", "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"})
        state = PR.load(self.root / "programme")
        self.assertIn("PORT-COST", state["children"])

    def test_horizon_is_refused_for_a_cost_failure(self):
        summary = self._run(high_cost=True)
        with self.assertRaisesRegex(Exception, "ADAPT_VARIANT_NOT_ADMISSIBLE|ADAPTIVE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="HOR-COST", dimension="HORIZON",
                change={"from": 1, "to": 2, "target_built": True},
                justification="Longer horizon without a model failure.")

    def test_power_child_binds_a_larger_verified_sample(self):
        summary = self._run(feature="noise")
        self.assertEqual(summary["experiments"][0]["stop_reason"],
                         "UNRESOLVED_INSUFFICIENT_PERIODS")
        child_data = self._dataset_slice(200)
        power = AD.compile(
            self.root / "programme", summary["campaign_id"], "EXP-A",
            child_id="POWER-001", dimension="POWER",
            change={"dataset": str(child_data)},
            justification="Add the pre-confirmation observations not used by the parent.",
            evidence={"power_analysis": {"smallest_detectable_effect": 0.02,
                                         "alpha": 0.05, "power": 0.8}})
        self.assertEqual(power["checked"]["status"], "READY")
        self.assertEqual(power["card"]["failure_class"], "INSUFFICIENT_STATISTICAL_EVIDENCE")
        self.assertEqual(self._execute(power)["status"], "EXECUTED")

    def test_measurement_error_without_a_result_is_refused(self):
        summary = self._run(missing=True)
        self.assertEqual(summary["experiments"][0]["stages"]["crucible"]["status"], "ERROR")
        child_data = self._dataset_slice(200)
        with self.assertRaisesRegex(Exception, "ADAPTIVE_OPERATIONAL_PARENT"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="MEAS-001", dimension="MEASUREMENT",
                change={"dataset": str(child_data), "predictor": "x1_b",
                        "from": "x1_missing", "replace": True, "new_source_or_join": True},
                justification="A stage error without a verified result is not a diagnosis.",
                evidence={"new_source_or_join": True})

    def test_horizon_refuses_a_field_only_relabel(self):
        summary = self._run()
        child_data = self._dataset_slice(200)
        with self.assertRaisesRegex(Exception, "ADAPTIVE_HORIZON_NEEDS_TARGET_CONSTRUCTION"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-C",
                child_id="HOR-FIELD", dimension="HORIZON",
                change={"dataset": str(child_data), "from": 1, "to": 2},
                justification="A precomputed target cannot be relabelled by a field edit.")

    def test_horizon_refuses_an_earlier_child_sample(self):
        summary = self._run()
        early = self._dataset_slice(100)
        child_data = D.build_forward_target(early, 2, self.root / "early-horizon")[1]
        with self.assertRaisesRegex(Exception, "ADAPTIVE_HORIZON_NEEDS_LATER_SAMPLE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-C",
                child_id="HOR-EARLY", dimension="HORIZON",
                change={"dataset": str(child_data), "from": 1, "to": 2,
                        "target_built": {"builder": D.FORWARD_TARGET_BUILDER,
                                         "horizon_periods": 2, "target": "target",
                                         "dataset_sha256": D.verify(child_data)["sha256"]}},
                justification="A longer target needs future observations, not an earlier slice.")

    def test_horizon_child_with_a_rebuilt_target_executes(self):
        summary = self._run()
        child_data = self._horizon_dataset()
        facts = D.verify(child_data)
        compiled = AD.compile(
            self.root / "programme", summary["campaign_id"], "EXP-C",
            child_id="HOR-001", dimension="HORIZON",
            change={"dataset": str(child_data), "from": 1, "to": 2,
                    "target_built": {"builder": "lab_v1.dataset.build_forward_target",
                                     "horizon_periods": 2, "target": "target",
                                     "dataset_sha256": facts["sha256"]},
                    "folds": self._horizon_folds()},
            justification="The one-day test did not resolve; test the same mechanism at "
                          "two days with a rebuilt target and later folds.")
        self.assertEqual(compiled["checked"]["status"], "READY")
        self.assertEqual(compiled["card"]["failure_class"],
                         "INSUFFICIENT_STATISTICAL_EVIDENCE")
        self.assertEqual(self._execute(compiled)["status"], "EXECUTED")
        self.assertIn("HOR-001", PR.load(self.root / "programme")["children"])

    def test_horizon_binds_engine_clock_and_price(self):
        summary = self._run()
        source = self._dataset_slice(200)
        for label, options, refusal in (
                ("CLOCK", {"realised": "noise"}, "ADAPTIVE_HORIZON_CLOCK"),
                ("PRICE", {"price": "price"}, "TARGET_PARENT_PRICE")):
            with self.subTest(label=label):
                _, child = D.build_forward_target(source, 2, self.root / label, **options)
                facts = D.verify(child)
                with self.assertRaisesRegex(Exception, refusal):
                    AD.compile(
                        self.root / "programme", summary["campaign_id"], "EXP-C",
                        child_id="HOR-" + label, dimension="HORIZON",
                        change={"dataset": str(child), "from": 1, "to": 2,
                                "target_built": {"builder": D.FORWARD_TARGET_BUILDER,
                                                 "horizon_periods": 2, "target": "target",
                                                 "dataset_sha256": facts["sha256"]},
                                "folds": self._horizon_folds()},
                        justification="Retain the same price basis and target realisation clock.")

    def test_horizon_refuses_a_fake_target_receipt(self):
        summary = self._run()
        child_data = self._dataset_slice(200)
        fake = self.root / "fake-horizon"
        shutil.copytree(child_data.parent, fake)
        manifest_path = fake / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["builder"] = {
            "name": D.FORWARD_TARGET_BUILDER, "version": "001",
            "rule": "NEXT_DECISION_FORWARD_RETURN", "horizon_periods": 2,
            "target": "target", "realised": "target_realised_at",
            "price": "price_adjusted", "source_sha256": manifest["sha256"],
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
        facts = D.verify(manifest_path)
        with self.assertRaisesRegex(Exception, "TARGET_VALUE_MISMATCH|TARGET_"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-C",
                child_id="HOR-FAKE", dimension="HORIZON",
                change={"dataset": str(manifest_path), "from": 1, "to": 2,
                        "target_built": {"builder": D.FORWARD_TARGET_BUILDER,
                                         "horizon_periods": 2, "target": "target",
                                         "dataset_sha256": facts["sha256"]},
                        "folds": self._horizon_folds()},
                justification="A horizon-two label on a horizon-one target must fail.")

    def test_measurement_child_with_a_new_join_executes(self):
        summary = self._run_reversed()
        child_data = self._dataset_slice(200)
        compiled = AD.compile(
            self.root / "programme", summary["campaign_id"], "EXP-A",
            child_id="MEAS-001", dimension="MEASUREMENT",
            change={"dataset": str(child_data), "predictor": "x1_b",
                    "from": "signal_rev", "replace": True,
                    "new_source_or_join": True},
            justification="The reversed sign may come from a different measured field.",
            evidence={"new_source_or_join": True})
        self.assertEqual(compiled["checked"]["status"], "READY")
        self.assertEqual(compiled["card"]["failure_class"], "DIRECTION_CONTRADICTED")
        self.assertEqual(self._execute(compiled)["status"], "EXECUTED")

    def test_replication_on_a_disjoint_sample_executes(self):
        summary = self._run_reversed()
        child_data = self._replication_dataset()
        compiled = AD.compile(
            self.root / "programme", summary["campaign_id"], "EXP-A",
            child_id="REP-001", dimension="REPLICATION",
            change={"dataset": str(child_data),
                    "folds": self._replication_folds(child_data)},
            justification="Run the contradicted direction on observations the parent did not use.",
            evidence={"independent_sample": True})
        self.assertEqual(compiled["checked"]["status"], "READY")
        self.assertEqual(compiled["card"]["failure_class"], "DIRECTION_CONTRADICTED")
        self.assertEqual(self._execute(compiled)["status"], "EXECUTED")
        self.assertIn("REP-001", PR.load(self.root / "programme")["children"])

    def test_replication_refuses_training_outside_sample(self):
        summary = self._run_reversed()
        child = self._replication_dataset()
        folds = self._replication_folds(child)
        folds[0]["train_start"] = "1990-01-01"
        with self.assertRaisesRegex(Exception, "ADAPTIVE_REPLICATION_FOLDS_OUTSIDE_SAMPLE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="REP-EARLY", dimension="REPLICATION",
                change={"dataset": str(child), "folds": folds},
                justification="Training must stay inside the replication sample too.",
                evidence={"independent_sample": True})

    def test_replication_refuses_a_bound_only_parent_overlap(self):
        summary = self._run_reversed()
        child_data = self._replication_dataset()
        bound = {"containment": 0.95, "containment_lower": 0.90,
                 "containment_upper": 0.95, "resolved": False,
                 "basis": "SIGNATURE_UPPER_BOUND"}
        with mock.patch.object(PR, "overlap", return_value=bound):
            with self.assertRaisesRegex(Exception, "ADAPTIVE_REPLICATION_OVERLAPS_PARENT"):
                AD.compile(
                    self.root / "programme", summary["campaign_id"], "EXP-A",
                    child_id="REP-BOUND", dimension="REPLICATION",
                    change={"dataset": str(child_data),
                            "folds": self._replication_folds(child_data)},
                    justification="A bound-only overlap is not proven separation.",
                    evidence={"independent_sample": True})

    def test_confirmation_refuses_a_bound_only_child_overlap(self):
        summary = self._run_reversed()
        child_data = self._replication_dataset()
        facts = D.verify(child_data)
        meta = json.loads(child_data.read_text(encoding="utf-8"))
        panel = child_data.parent / meta["panel"]
        observation = PR.observation(panel, facts["sha256"],
                                     meta.get("columns") or {})
        PR.register_run(
            self.root / "programme", run_id="PROTECTED-RUN",
            campaign_id=summary["campaign_id"], plan_sha256="c" * 64,
            output_root=str((self.root / "protected-run").resolve()),
            manifest_path=str((self.root / "campaign.json").resolve()),
            confirmation_dataset_sha256=facts["sha256"],
            confirmation_observation=observation, confirmation_horizon_days=1)
        clear = {"containment": 0.0, "containment_lower": 0.0,
                 "containment_upper": 0.0, "resolved": True, "basis": "KEYS"}
        bound = {"containment": 0.95, "containment_lower": 0.90,
                 "containment_upper": 0.95, "resolved": False,
                 "basis": "SIGNATURE_UPPER_BOUND"}
        with mock.patch.object(PR, "overlap", side_effect=[clear, bound]):
            with self.assertRaisesRegex(Exception, "ADAPTIVE_CONFIRMATION_OVERLAP"):
                AD.compile(
                    self.root / "programme", summary["campaign_id"], "EXP-A",
                    child_id="REP-CONF", dimension="REPLICATION",
                    change={"dataset": str(child_data),
                            "folds": self._replication_folds(child_data)},
                    justification="A bound-only overlap is not proven separation.",
                    evidence={"independent_sample": True})

    def test_replication_refuses_without_new_folds(self):
        summary = self._run_reversed()
        child_data = self._replication_dataset()
        with self.assertRaisesRegex(Exception, "ADAPTIVE_REPLICATION_NEEDS_NEW_FOLDS"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="REP-NOFOLD", dimension="REPLICATION",
                change={"dataset": str(child_data)},
                justification="A disjoint sample without new folds is not a new evaluation.",
                evidence={"independent_sample": True})

    def test_horizon_refuses_stale_labels_for_a_shorter_change(self):
        self._run()
        campaign = json.loads((self.root / "campaign.json").read_text(encoding="utf-8"))
        experiment = next(row for row in campaign["experiments"] if row["id"] == "EXP-C")
        whetstone_path = self.root / experiment["specs"]["whetstone"]
        whetstone = json.loads(whetstone_path.read_text(encoding="utf-8"))
        whetstone["validation"]["target_horizon_periods"] = 2
        whetstone_path.write_text(json.dumps(whetstone, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
        temper_path = self.root / experiment["specs"]["temper"]
        temper = json.loads(temper_path.read_text(encoding="utf-8"))
        temper["portfolio"]["rebalance_days"] = 2
        temper_path.write_text(json.dumps(temper, indent=2, sort_keys=True) + "\n",
                               encoding="utf-8")
        child_data = D.build_forward_target(self._dataset_slice(200), 2,
                                            self.root / "short-horizon")[1]
        facts = D.verify(child_data)
        with self.assertRaisesRegex(Exception, "TARGET_BUILDER_HORIZON"):
            AD.prepare_specs(
                self.root / "campaign.json", "EXP-C", child_id="HOR-SHORT",
                dimension="HORIZON",
                change={"dataset": str(child_data), "from": 2, "to": 1,
                        "target_built": {"builder": D.FORWARD_TARGET_BUILDER,
                                         "horizon_periods": 1, "target": "target",
                                         "dataset_sha256": facts["sha256"]}},
                root=self.root)

    def test_horizon_refuses_changed_parent_observations(self):
        summary = self._run()
        child_data = self._dataset_slice(200)
        manifest_path = child_data
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        panel_path = manifest_path.parent / manifest["panel"]
        with panel_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            header = reader.fieldnames or []
            rows = [dict(row) for row in reader]
        rows[0]["price"] = f"{float(rows[0]['price']) * 2:.10f}"
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        raw = buffer.getvalue().encode()
        panel_path.write_bytes(raw)
        manifest["sha256"] = hashlib.sha256(raw).hexdigest()
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
        rebuilt = D.build_forward_target(manifest_path, 2,
                                         self.root / "changed-horizon")[1]
        facts = D.verify(rebuilt)
        with self.assertRaisesRegex(Exception, "TARGET_PARENT"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-C",
                child_id="HOR-CHANGED", dimension="HORIZON",
                change={"dataset": str(rebuilt), "from": 1, "to": 2,
                        "target_built": {"builder": D.FORWARD_TARGET_BUILDER,
                                         "horizon_periods": 2, "target": "target",
                                         "dataset_sha256": facts["sha256"]},
                        "folds": self._horizon_folds()},
                justification="A horizon change may not also replace parent prices.")

    def test_forward_target_uses_the_adjusted_price_column(self):
        child_data = self._horizon_dataset()
        manifest = json.loads(child_data.read_text(encoding="utf-8"))
        with (child_data.parent / manifest["panel"]).open(
                "r", encoding="utf-8", newline="") as handle:
            header = csv.DictReader(handle).fieldnames or []
        self.assertIn("price_adjusted", header)
        self.assertEqual(manifest["builder"]["price"], "price_adjusted")

    def test_replication_refuses_the_parent_sample(self):
        summary = self._run()
        with self.assertRaisesRegex(Exception, "ADAPTIVE_REPLICATION_OVERLAPS_PARENT|ADAPTIVE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-C",
                child_id="REP-001", dimension="REPLICATION",
                change={"dataset": str(self.root / "selection" / "manifest.json")},
                justification="A renamed parent is not an independent replication.",
                evidence={"independent_sample": True})

    def test_power_refuses_an_unchanged_sample(self):
        summary = self._run(feature="noise")
        with self.assertRaisesRegex(Exception, "ADAPTIVE_CHILD_DATASET_IS_PARENT|ADAPTIVE_POWER"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="POWER-SAME", dimension="POWER",
                change={"dataset": str(self.root / "selection" / "manifest.json")},
                justification="More observations must actually be more observations.",
                evidence={"power_analysis": {"smallest_detectable_effect": 0.02}})

    def test_population_child_is_refused_for_insufficient_evidence(self):
        summary = self._run(feature="noise")
        child_data = self._dataset_slice(200)
        with self.assertRaisesRegex(Exception, "ADAPT_VARIANT_NOT_ADMISSIBLE|ADAPTIVE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="POP-001", dimension="POPULATION",
                change={"dataset": str(child_data),
                        "filters": [{"column": "price", "op": "GT", "value": 0}]},
                justification="A broader population is not a power correction.",
                evidence={"materiality_basis": "The filter keeps the declared population."})
        # The compiler itself applies a contract-shaped filter on Crucible and
        # leaves the other stages untouched. No admissible parent class for a
        # population child is produced by the current synthetic engine, so the
        # execution path stays unexercised.
        crucible = {"sample": {"filters": []}}
        AD._apply_dimension("POPULATION",
                            {"filters": [{"column": "price", "op": "GT", "value": 0}]},
                            crucible, "crucible",
                            {"manifest": str(child_data), "sha256": "0" * 64})
        self.assertEqual(crucible["sample"]["filters"],
                         [{"column": "price", "op": "GT", "value": 0}])

    def test_refused_compile_releases_the_child_id(self):
        summary = self._run()
        with self.assertRaisesRegex(Exception, "ADAPT|ADAPTIVE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-C",
                child_id="RETRY-001", dimension="PORTFOLIO",
                change={"field": "quantile", "from": 0.2, "to": 0.3},
                justification="A portfolio change cannot answer a statistical failure.")
        self.assertFalse((self.root / "adaptive" / "RETRY-001").exists())
        self.assertFalse((self.root / "adaptive-RETRY-001.json").exists())
        child_data = self._horizon_dataset()
        facts = D.verify(child_data)
        compiled = AD.compile(
            self.root / "programme", summary["campaign_id"], "EXP-C",
            child_id="RETRY-001", dimension="HORIZON",
            change={"dataset": str(child_data), "from": 1, "to": 2,
                    "target_built": {"builder": D.FORWARD_TARGET_BUILDER,
                                     "horizon_periods": 2, "target": "target",
                                     "dataset_sha256": facts["sha256"]},
                    "folds": self._horizon_folds()},
            justification="Retry the same child id after the refused declaration.")
        self.assertEqual(compiled["checked"]["status"], "READY")

    def test_tampered_stage_summary_is_refused(self):
        summary = self._run()
        path = self.root / "run" / "summary.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["experiments"][0]["stages"]["crucible"]["classification"] = \
            "SUPPORTED_ASSOCIATION"
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(Exception, "SUMMARY_CHANGED|ADAPTIVE"):
            AD._parent(self.root / "programme", summary["campaign_id"], "EXP-A")

    def test_missing_dimension_evidence_is_refused(self):
        summary = self._run(feature="noise")
        with self.assertRaisesRegex(Exception, "ADAPT_POWER_WITHOUT_ANALYSIS|ADAPTIVE"):
            AD.compile(
                self.root / "programme", summary["campaign_id"], "EXP-A",
                child_id="POWER-NO-EVIDENCE", dimension="POWER",
                change={"dataset": str(self._dataset_slice(200))},
                justification="Power without a power analysis is not power.")


if __name__ == "__main__":
    unittest.main()

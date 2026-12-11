"""Synthetic tests for the confirmed-strategy bridge and the lifecycle.

The campaign fixture here is built to the recorded Lab schema, not by running a
campaign. It exercises the interface: every field of the state must come from a
recorded artifact or the declared review file, a changed artifact must refuse,
and the prospective chain must run once and keep a failure visible.
"""
import hashlib
import json
import math
import tempfile
import unittest
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

from src.research.battle_v1 import contract as C
from src.research.battle_v1 import ledger as BL
from src.research.lab_v1 import LabError
from src.research.lab_v1 import battle_bridge as BRIDGE
from src.research.lab_v1 import battle_lifecycle as LIFE

ENTITIES = [f"E{index}" for index in range(6)]
AS_OF = "2022-01-14"
REVIEW = {"schema": "BATTLE_REVIEW_DECLARATION_V001", "looks": [0.25, 0.5, 1.0], "alpha": 0.05,
          "metric": "MEAN_NET_RETURN_VS_EXPECTATION", "min_observations": 5,
          "max_observations": 20, "stop_rule": "STOP_ACCRUAL", "spending": "OBRIEN_FLEMING"}


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")
    return value


def _weekdays(start, count):
    out, when = [], date.fromisoformat(start)
    while len(out) < count:
        when += timedelta(days=1)
        if when.weekday() < 5:
            out.append(when.isoformat())
    return out


def build_campaign(root):
    """A minimal but schema-faithful completed Lab campaign."""
    root = Path(root)
    dates = ["2022-01-10", "2022-01-11", "2022-01-12", "2022-01-13", AS_OF]
    signal = {"E0": 2.0, "E1": 1.5, "E2": 0.8, "E3": -0.4, "E4": -1.2, "E5": -2.0}
    rows = ["date,entity,price,signal,available_at"]
    for index, stamp in enumerate(dates):
        for entity in ENTITIES:
            price = 100.0 * (1 + 0.002) ** index
            rows.append(f"{stamp},{entity},{price:.8f},{signal[entity]:.8f},{stamp}T23:59:00+00:00")
    handoff = root / "confirmation" / "EXP-T" / "temper" / "handoff.csv"
    handoff.parent.mkdir(parents=True, exist_ok=True)
    handoff.write_text("\n".join(rows) + "\n", encoding="utf-8")
    handoff_sha = hashlib.sha256(handoff.read_bytes()).hexdigest()

    returns = [0.002, -0.001, 0.003, 0.0015, -0.0005, 0.0025, 0.0008, -0.0012, 0.0022, 0.001]
    temper_result = {
        "schema": "TEMPER_BACKTEST_RESULT_V001", "fixture": "SYNTHETIC",
        "result_sha256": "1" * 64, "dataset": {"sha256": handoff_sha, "bytes": 1},
        "authorises": [],
        "analysis": {
            "daily_returns": [{"date": f"2021-12-{index + 1:02d}", "return": value}
                              for index, value in enumerate(returns)],
            "holdings": [{"date": AS_OF, "entities": 6, "long": 2, "short": 2,
                          "weights": {"E0": 0.25, "E1": 0.25, "E4": -0.25, "E5": -0.25}}],
        },
    }
    whetstone_result = {
        "schema": "WHETSTONE_EVALUATION_RESULT_V001", "fixture": "SYNTHETIC",
        "result_sha256": "2" * 64, "authorises": [],
        "analysis": {"folds": [
            {"train_start": "2021-10-01", "train_end": "2021-12-20", "train_rows": 600},
            {"train_start": "2021-10-15", "train_end": "2022-01-05", "train_rows": 640}]},
    }
    whetstone_spec = {
        "schema": "WHETSTONE_EVALUATION_SPEC_V001", "evaluation_id": "WHT-T",
        "fixture": "SYNTHETIC", "dataset": {"path": "unused.csv", "format": "CSV",
                                           "sha256": "0" * 64},
        "variables": {"time": "date", "entity": "entity", "target": "target",
                      "features": ["x1", "x2"]},
        "validation": {"folds": [], "embargo_days": 1, "target_horizon_days": 1},
        "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
        "metrics": {"primary": "RANK_IC", "minimum_ic": 0.01, "minimum_skill": 0.0,
                    "baseline": "TRAIN_MEAN"},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None, "decision_time": None},
        "notes": "Synthetic fixture only.",
    }
    temper_spec = {
        "schema": "TEMPER_BACKTEST_SPEC_V001", "backtest_id": "TMP-T", "fixture": "SYNTHETIC",
        "dataset": {"path": str(handoff), "format": "CSV", "sha256": handoff_sha},
        "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
        "portfolio": {"side": "LONG_SHORT", "quantile": 0.34, "gross": 1.0, "weighting": "EQUAL",
                      "volatility_lookback": None, "rebalance_days": 1},
        "costs": {"commission_bps": 1.0, "slippage_bps": 1.0,
                  "short_borrow_bps_per_year": 25.0},
        "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 12},
        "point_in_time": {"mode": "ENFORCED", "available_at": "available_at"},
        "notes": "Synthetic fixture only.",
    }
    _write(root / "confirmation" / "EXP-T" / "temper" / "spec.json", temper_spec)
    _write(root / "confirmation" / "EXP-T" / "temper" / "result.json", temper_result)
    _write(root / "confirmation" / "EXP-T" / "whetstone" / "spec.json", whetstone_spec)
    _write(root / "confirmation" / "EXP-T" / "whetstone" / "result.json", whetstone_result)
    confirmation = {
        "schema": "LAB_CONFIRMATION_V001", "campaign_id": "LAB-TEST-001",
        "experiment_id": "EXP-T", "candidate_configuration_id": "EXP-T/temper@1.0",
        "status": "CONFIRMED", "fixture": "SYNTHETIC",
        "procedure": "RETUNE_EACH_CONFIRMATION_FOLD",
        "selection_range": {"start": "2021-01-04", "end": "2021-06-20"},
        "confirmation_range": {"start": "2021-10-01", "end": AS_OF},
        "model": {"name": "RIDGE", "params": {"alpha": 1.0},
                  "per_fold": [{"alpha": 1.0}], "scaler": "STANDARD_SCALER_TRAIN_ONLY",
                  "fit_on": "TRAIN_ROWS_ONLY"},
        "tuning": {"chosen": {"alpha": 1.0}, "chosen_by_fold": [{"alpha": 1.0}],
                   "candidates": 3, "sha256": "3" * 64},
        "whetstone_classification": "INCREMENTAL_SKILL_SUPPORTED",
        "temper_classification": "POSITIVE_NET_PERFORMANCE_AFTER_COSTS",
        "whetstone_result_sha256": whetstone_result["result_sha256"],
        "temper_result_sha256": temper_result["result_sha256"],
        "handoff_sha256": handoff_sha, "handoff_rows": len(rows) - 1,
        "result_sha256": temper_result["result_sha256"],
        "recorded_at_utc": "2022-01-15T09:00:00+00:00", "authorises": [],
    }
    _write(root / "confirmation.json", confirmation)
    plan = {
        "schema": "LAB_CAMPAIGN_V001", "campaign_id": "LAB-TEST-001", "fixture": "SYNTHETIC",
        "plan_sha256": "a" * 64,
        "experiments": [{"id": "EXP-T", "hypothesis_id": "HYP-T",
                         "specs": {"whetstone": {}, "temper": {}}}],
    }
    _write(root / "plan.json", plan)
    summary = {
        "schema": "LAB_CAMPAIGN_SUMMARY_V002", "campaign_id": "LAB-TEST-001",
        "plan_sha256": plan["plan_sha256"], "status": "COMPLETE",
        "confirmation": confirmation, "selection_family_trials": 12,
        "candidates": [{"experiment_id": "EXP-T", "configuration_id": "EXP-T/temper@1.0",
                        "eligible": True, "pbo": {"screen": "PASS"},
                        "final_evaluation": {"deflation_basis": "DECLARED_TRIAL_DISPERSION"}}],
    }
    _write(root / "summary.json", summary)
    return root


def build_panel(root, dates=26, drift=None):
    """A forward panel that starts after the confirmation's decision date."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    forward = _weekdays(AS_OF, dates)
    prices = {entity: 100.0 for entity in ENTITIES}
    rows = ["date,entity,price"]
    drift = drift or {"E0": -0.004, "E1": -0.004, "E4": 0.004, "E5": 0.004}
    for index, stamp in enumerate(forward):
        for entity in ENTITIES:
            if index > 0:
                prices[entity] *= 1 + drift.get(entity, 0.0)
            rows.append(f"{stamp},{entity},{prices[entity]:.10f}")
    raw = ("\n".join(rows) + "\n").encode()
    panel = root / "panel.csv"
    panel.write_bytes(raw)
    meta = {"schema": "BATTLE_PAPER_PANEL_V001", "fixture": "SYNTHETIC",
            "instrument": "Synthetic test panel",
            "source": {"name": "test fixture", "sha256": hashlib.sha256(raw).hexdigest()},
            "columns": {"date": "date", "entity": "entity", "price": "price", "adv": None},
            "corporate_actions": "ADJUSTED_CLOSE", "frequency": "DAILY",
            "known_defects": ["Synthetic fixture only."], "authorises": []}
    _write(root / "meta.json", meta)
    return panel, root / "meta.json"


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = build_campaign(Path(self.temp.name) / "campaign")

    def build(self, **overrides):
        # This module is an interface fixture, not a campaign. The default
        # production path re-verifies a real run; the fixture declares itself so
        # the gate is not exercised with fabricated stage hashes.
        options = {"review": deepcopy(REVIEW), "paper_notional": 1_000_000.0,
                   "source_verification": False}
        options.update(overrides)
        return BRIDGE.build(self.root, **options)

    def test_state_preserves_the_confirmed_configuration(self):
        strategy, bindings = self.build()
        self.assertEqual(strategy["fixture"], "SYNTHETIC")
        self.assertEqual(strategy["hypothesis_id"], "HYP-T")
        self.assertEqual(strategy["experiment_id"], "EXP-T/temper@1.0")
        self.assertEqual(strategy["as_of"], AS_OF)
        self.assertEqual(strategy["model"]["name"], "RIDGE")
        self.assertEqual(strategy["model"]["params"], {"alpha": 1.0})
        self.assertEqual(strategy["model"]["retrain"]["policy"], "NONE")
        self.assertEqual([feature["name"] for feature in strategy["features"]], ["x1", "x2"])
        self.assertEqual(strategy["portfolio"], json.loads(json.dumps(
            json.loads((self.root / "confirmation" / "EXP-T" / "temper" / "spec.json")
                       .read_text(encoding="utf-8"))["portfolio"])))
        self.assertEqual(strategy["costs"]["commission_bps"], 1.0)
        self.assertEqual(strategy["horizon"]["length"], 1)
        self.assertEqual(strategy["state"]["weights"],
                         {"E0": 0.25, "E1": 0.25, "E4": -0.25, "E5": -0.25})
        self.assertEqual(strategy["state"]["universe"], sorted(ENTITIES))
        self.assertEqual(strategy["state"]["signal_vector"]["E2"], 0.8)
        self.assertAlmostEqual(strategy["review"]["expectation"]["mean_daily"],
                               sum([0.002, -0.001, 0.003, 0.0015, -0.0005, 0.0025, 0.0008,
                                    -0.0012, 0.0022, 0.001]) / 10, places=12)
        self.assertEqual(strategy["review"]["expectation"]["source"], "HISTORICAL_CONFIRMATION")
        self.assertEqual(bindings["campaign"]["configuration_id"], "EXP-T/temper@1.0")
        self.assertEqual(bindings["campaign"]["pbo_screen"], "PASS")
        self.assertEqual(len(bindings["artifacts"]), 8)
        self.assertEqual(strategy["confirmation_result_sha256"],
                         bindings["campaign"]["confirmation_sha256"])
        self.assertEqual(bindings["strategy_state_hash"], C.strategy_hash(strategy))
        self.assertEqual(bindings["checks"]["evidential_status"], "SYNTHETIC_ONLY")
        self.assertEqual(bindings["authorises"], [])

    def test_verification_rederives_the_exact_state(self):
        strategy, bindings = self.build()
        result = BRIDGE.verify(self.root, strategy, bindings)
        self.assertEqual(result["status"], "VERIFIED")
        changed = deepcopy(strategy)
        changed["state"]["signal_vector"]["E2"] = 9.0
        changed["state"]["state_sha256"] = C.digest(
            {key: value for key, value in changed["state"].items() if key != "state_sha256"})
        with self.assertRaisesRegex(LabError, "STRATEGY_BYTES_NOT_REDERIVED"):
            BRIDGE.verify(self.root, changed, bindings)

    def test_changed_handoff_or_status_is_refused(self):
        handoff = self.root / "confirmation" / "EXP-T" / "temper" / "handoff.csv"
        handoff.write_bytes(handoff.read_bytes() + b"2022-01-14,E0,1.0,1.0,x\n")
        with self.assertRaisesRegex(LabError, "HANDOFF_MISMATCH"):
            self.build()
        self.root = build_campaign(Path(self.temp.name) / "second")
        confirmation = json.loads((self.root / "confirmation.json").read_text(encoding="utf-8"))
        confirmation["status"] = "REJECTED"
        _write(self.root / "confirmation.json", confirmation)
        with self.assertRaisesRegex(LabError, "CONFIRMATION_NOT_CONFIRMED"):
            self.build()

    def test_ineligible_candidate_is_refused(self):
        summary = json.loads((self.root / "summary.json").read_text(encoding="utf-8"))
        summary["candidates"][0]["eligible"] = False
        _write(self.root / "summary.json", summary)
        with self.assertRaisesRegex(LabError, "CANDIDATE_NOT_ELIGIBLE"):
            self.build()

    def test_freeze_is_create_once_and_a_revision_needs_a_supersede(self):
        strategy, bindings = self.build()
        ledger = Path(self.temp.name) / "battle" / "battle.jsonl"
        first = BRIDGE.freeze(ledger, strategy, bindings)
        self.assertEqual(first["status"], "FROZEN")
        with self.assertRaisesRegex(C.BattleError, "STRATEGY_STATE_EXISTS"):
            BRIDGE.freeze(ledger, strategy, bindings)
        revised, revised_bindings = self.build(frozen_at="2026-12-10T09:00:00+00:00",
                                               review={**REVIEW, "max_observations": 30})
        with self.assertRaisesRegex(C.BattleError, "REVISION_REQUIRES_SUPERSEDES"):
            BRIDGE.freeze(ledger, revised, revised_bindings)
        revised, revised_bindings = self.build(
            frozen_at="2026-12-10T09:00:00+00:00", review={**REVIEW, "max_observations": 30},
            supersedes=first["strategy_state_hash"],
            revision_reason="Larger declared forward sample after review.")
        second = BRIDGE.freeze(ledger, revised, revised_bindings)
        self.assertNotEqual(second["strategy_state_hash"], first["strategy_state_hash"])
        self.assertEqual(BL.Ledger(ledger).status()["revisions"], 1)


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = build_campaign(Path(self.temp.name) / "campaign")
        self.panel, self.meta = build_panel(Path(self.temp.name) / "forward")

    def test_lifecycle_keeps_the_forward_failure_visible(self):
        summary = LIFE.run(self.root, review=deepcopy(REVIEW), paper_notional=1_000_000.0,
                           panel=self.panel, meta=self.meta,
                           out=Path(self.temp.name) / "battle", source_verification=False)
        self.assertEqual(summary["status"], "LIFECYCLE_COMPLETE")
        self.assertEqual(summary["fixture"], "SYNTHETIC")
        self.assertEqual(summary["evidential_status"], "SYNTHETIC_ONLY")
        self.assertLess(summary["paper"]["total_net_return"], 0)
        self.assertTrue(summary["paper"]["complete"])
        self.assertEqual(summary["monitoring"]["decision"], "STOP_ACCRUAL")
        self.assertEqual(summary["feedback"]["classification"],
                         "PROSPECTIVE_DETERIORATION_SIGNAL")
        self.assertEqual(summary["feedback"]["coverage"]["pending_forecasts"], 0)
        self.assertFalse(summary["execution"]["execution_permitted"])
        self.assertEqual(summary["execution"]["approval"]["strategy_approval"], "NOT_APPROVED")
        self.assertEqual(len(summary["families"]), 2)
        out = Path(self.temp.name) / "battle"
        for name in ("strategy-state.json", "bindings.json", "paper.json", "scoreboard.json",
                     "monitoring.json", "feedback.json", "discrepancy.json",
                     "jev-record.json", "execution-spec.json", "lifecycle.json"):
            self.assertTrue((out / name).is_file(), name)
        status = BL.Ledger(out / "battle.jsonl").status()
        self.assertEqual((status["strategies"], status["forecasts"], status["observations"],
                          status["paper_runs"], status["monitoring"]), (1, 2, 2, 1, 1))
        feedback = json.loads((out / "feedback.json").read_text(encoding="utf-8"))
        jev = json.loads((out / "jev-record.json").read_text(encoding="utf-8"))
        self.assertEqual(feedback["evidence"]["strategy_state_hash"],
                         summary["strategy_state_hash"])
        self.assertEqual(jev["spec_sha256"], summary["strategy_state_hash"])
        packet = json.loads((out / "discrepancy.json").read_text(encoding="utf-8"))
        self.assertEqual(packet["strategy_state_hash"], summary["strategy_state_hash"])
        with self.assertRaisesRegex(LabError, "LIFECYCLE_OUTPUT_EXISTS"):
            LIFE.run(self.root, review=deepcopy(REVIEW), paper_notional=1_000_000.0,
                     panel=self.panel, meta=self.meta, out=out, source_verification=False)

    def test_panel_that_reaches_the_decision_date_is_refused(self):
        back = Path(self.temp.name) / "back"
        dates = ["2022-01-13"] + _weekdays(AS_OF, 25)
        build_panel(back, dates=len(dates))
        panel = back / "panel.csv"
        rows = ["date,entity,price"]
        for stamp in dates:
            for entity in ENTITIES:
                rows.append(f"{stamp},{entity},100.0")
        raw = ("\n".join(rows) + "\n").encode()
        panel.write_bytes(raw)
        meta = json.loads((back / "meta.json").read_text(encoding="utf-8"))
        meta["source"]["sha256"] = hashlib.sha256(raw).hexdigest()
        _write(back / "meta.json", meta)
        with self.assertRaisesRegex(LabError, "LIFECYCLE_PANEL_NOT_FORWARD"):
            LIFE.run(self.root, review=deepcopy(REVIEW), paper_notional=1_000_000.0,
                     panel=panel, meta=back / "meta.json",
                     out=Path(self.temp.name) / "battle-back", source_verification=False)


class ForwardPanelTests(unittest.TestCase):
    def test_generated_panel_is_forward_and_labelled_synthetic(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = build_campaign(Path(temp.name) / "campaign")
        panel, meta, dates, as_of = LIFE.forward_panel(root, Path(temp.name) / "forward")
        self.assertEqual(as_of, AS_OF)
        self.assertGreater(dates[0], AS_OF)
        data = C.read_panel(panel, meta)
        self.assertEqual(data["meta"]["fixture"], "SYNTHETIC")
        self.assertEqual(len(data["dates"]), len(dates))
        self.assertTrue(all(math.isfinite(value) for value in data["rows"].values()))


if __name__ == "__main__":
    unittest.main()

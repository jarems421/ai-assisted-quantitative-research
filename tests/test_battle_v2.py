"""Synthetic Battle V002 tests. No market feed, capital, order or provider call."""
import json
import math
import tempfile
import unittest
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from scipy.stats import norm

from src.research.armoury_v1 import memory as ARM
from src.research.artifact_v1 import ArtifactError
from src.research.battle_v1 import (BANNER, FORECAST_SCHEMA, FORECAST_SCHEMA_V2, STRATEGY_SCHEMA,
                                    VERSION, contract as C, export as X, feedback as FB,
                                    forecast as F, ledger as L, monitoring as M, paper as P)

NAMES = [f"E0{index}" for index in range(6)]
AS_OF = "2026-01-30"
HORIZON = "2026-02-27"
FROZEN = "2026-01-30T21:00:00+00:00"


def weekdays(count, start=date(2026, 2, 2)):
    out, when = [], start
    while len(out) < count:
        if when.weekday() < 5:
            out.append(when.isoformat())
        when += timedelta(days=1)
    return out


def make_strategy():
    weights = {"E00": 0.5, "E01": 0.5}
    signal = {"E00": 2.1, "E01": 1.7, "E02": 0.4, "E03": -0.2, "E04": -0.9, "E05": -1.6}
    state = {"as_of": AS_OF, "universe": list(NAMES), "weights": weights,
             "signal_vector": signal, "adv": None}
    state["state_sha256"] = C.digest({key: value for key, value in state.items()
                                      if key != "state_sha256"})
    return {
        "schema": STRATEGY_SCHEMA, "strategy_id": "BTS-TEST-001", "fixture": "SYNTHETIC",
        "hypothesis_id": "HYP-TEST", "experiment_id": "EXP-TEST",
        "confirmation_result_sha256": "a" * 64, "frozen_at_utc": FROZEN, "as_of": AS_OF,
        "supersedes": None, "revision_reason": None,
        "model": {"name": "RIDGE", "version": "test-1", "params": {"alpha": 1.0},
                  "target": "one-day forward simple return",
                  "training_window": {"start": "2025-01-02", "end": "2026-01-29", "rows": 5000},
                  "retrain": {"policy": "NONE", "cadence_days": None, "window_days": 252}},
        "features": [{"name": "signal", "definition": "Synthetic frozen score.",
                      "transform": "RANK", "lag_days": 1}],
        "measurement": {"dataset_sha256": "b" * 64, "dataset_rows": 5000, "frequency": "DAILY",
                        "entity_id": "entity", "target_definition": "Next close simple return.",
                        "units": "SIMPLE_RETURN"},
        "signal": {"name": "momentum", "construction": "Top two frozen scores, equal weight.",
                   "direction": "POSITIVE", "standardisation": "CROSS_SECTIONAL_RANK"},
        "portfolio": {"side": "LONG_ONLY", "quantile": 0.34, "gross": 1.0, "weighting": "EQUAL",
                      "volatility_lookback": None, "rebalance_days": 5},
        "costs": {"commission_bps": 1.0, "slippage_bps": 1.0, "short_borrow_bps_per_year": 0.0},
        "execution": {"decision_time": "PREVIOUS_CLOSE", "trade_time": "NEXT_CLOSE",
                      "price_field": "close", "fill_model": "CLOSE_WITH_DECLARED_SLIPPAGE",
                      "missing_price_policy": "REFUSE", "max_adv_fraction": None,
                      "paper_notional": 1000000.0},
        "horizon": {"unit": "TRADING_DAYS", "length": 20},
        "uncertainty": {"method": "NORMAL_APPROXIMATION", "level": 0.80},
        "benchmark": {"name": "Equal weight", "construction": "EQUAL_WEIGHT_UNIVERSE",
                      "universe": list(NAMES)},
        "state": state,
        "review": {"looks": [0.5, 1.0], "alpha": 0.05,
                   "metric": "MEAN_NET_RETURN_VS_EXPECTATION", "min_observations": 5,
                   "max_observations": 20, "stop_rule": "STOP_ACCRUAL",
                   "spending": "OBRIEN_FLEMING",
                   "expectation": {"mean_daily": 0.001, "sd_daily": 0.01,
                                   "source": "HISTORICAL_SELECTION"}},
        "notes": "Synthetic fixture only.", "authorises": [],
    }


def make_forecast(**overrides):
    value = {"schema": FORECAST_SCHEMA_V2, "forecast_id": "BTL-TEST-001",
             "family_id": "BTF-TEST", "family_kind": "PREREGISTERED", "family_size": 1,
             "fixture": "SYNTHETIC", "subject": "synthetic portfolio",
             "subject_kind": "STRATEGY", "representation": "STRATEGY_RETURN",
             "strategy_state_hash": None, "frozen_at_utc": FROZEN, "as_of": AS_OF,
             "horizon_end": HORIZON, "horizon_days": 20, "point": 0.02, "quantiles": None,
             "normal": None, "direction": None, "ranking": None, "source_sha256": "c" * 64,
             "notes": "Synthetic fixture only.", "authorises": []}
    value.update(overrides)
    return value


def write_panel(root, dates, paths, *, adv=None, corporate="ADJUSTED_CLOSE", skip=()):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    header = ["date", "entity", "price"] + (["adv"] if adv is not None else [])
    rows = [",".join(header)]
    for index, when in enumerate(dates):
        for name in NAMES:
            if (when, name) in skip:
                continue
            row = [when, name, f"{paths[name][index]:.10f}"]
            if adv is not None:
                row.append(f"{adv:.2f}")
            rows.append(",".join(row))
    raw = ("\n".join(rows) + "\n").encode()
    (root / "panel.csv").write_bytes(raw)
    import hashlib
    meta = {"schema": "BATTLE_PAPER_PANEL_V001", "fixture": "SYNTHETIC",
            "instrument": "Synthetic test panel",
            "source": {"name": "test fixture", "sha256": hashlib.sha256(raw).hexdigest()},
            "columns": {"date": "date", "entity": "entity", "price": "price",
                        "adv": "adv" if adv is not None else None},
            "corporate_actions": corporate, "frequency": "DAILY",
            "known_defects": ["Synthetic fixture only."], "authorises": []}
    (root / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return C.read_panel(root / "panel.csv", root / "meta.json")


def linear_paths(count, drift):
    return {name: [100.0 * (1 + drift.get(name, 0.0)) ** index for index in range(count)]
            for name in NAMES}


def pairs_of(forecast, realized, status="OBSERVED", reason=None, realized_map=None):
    observation = {"kind": "OBSERVATION", "forecast_id": forecast["forecast_id"],
                   "status": status, "realized": realized, "realized_map": realized_map,
                   "reason": reason, "observed_at_utc": "2026-03-02T12:00:00+00:00",
                   "source_sha256": "d" * 64}
    return {"forecast": forecast, "observation": observation, "status": status}


def paper_for(strategy, *, net=-0.01, days=20, result_hash="f" * 64, complete=True):
    """A paper result bound to one exact frozen state."""
    return {"result_sha256": result_hash, "strategy_state_hash": C.strategy_hash(strategy),
            "daily": [{"net_return": net, "benchmark_return": 0.0} for _ in range(days)],
            "complete": complete, "classification": "PAPER_NON_POSITIVE",
            "metrics": {"total_net_return": net * days, "total_benchmark_return": 0.0,
                        "days": days}}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = L.Ledger(self.root / "battle.jsonl")

    def test_strategy_state_hash_is_path_independent_and_tamper_evident(self):
        strategy = make_strategy()
        first = C.strategy_hash(strategy)
        moved = deepcopy(strategy)
        moved["frozen_at_utc"] = "2026-01-30T22:30:00+00:00"
        moved["notes"] = "A different note."
        self.assertEqual(C.strategy_hash(moved), first)
        changed = deepcopy(strategy)
        changed["review"]["max_observations"] = 30
        self.assertNotEqual(C.strategy_hash(changed), first)
        tampered = deepcopy(strategy)
        tampered["state"]["signal_vector"]["E00"] = 9.9
        with self.assertRaisesRegex(C.BattleError, "STATE_CHANGED"):
            C.validate_strategy(tampered)

    def test_campaign_hold_mode_is_recorded_and_only_drift_is_valued(self):
        # The campaign Temper spec declares ``hold_mode``. The paper engine carries
        # positions between rebalances, so a state that expects fixed weights is
        # refused instead of being valued as if it drifted.
        state = make_strategy()
        state["portfolio"]["hold_mode"] = "DRIFT"
        self.assertEqual(C._validate_portfolio(state["portfolio"])["hold_mode"], "DRIFT")
        state["portfolio"]["hold_mode"] = "FIXED_WEIGHTS"
        with self.assertRaisesRegex(Exception, "BATTLE_HOLD_MODE_DRIFT_ONLY"):
            C._validate_portfolio(state["portfolio"])

    def test_strategy_refuses_weight_that_disagrees_with_its_rule(self):
        uneven = make_strategy()
        uneven["state"]["weights"] = {"E00": 0.6, "E01": 0.4}
        uneven["state"]["state_sha256"] = C.digest(
            {key: value for key, value in uneven["state"].items() if key != "state_sha256"})
        with self.assertRaisesRegex(C.BattleError, "STATE_EQUAL_WEIGHTS"):
            C.validate_strategy(uneven)
        short = make_strategy()
        short["state"]["weights"] = {"E00": 0.4, "E01": 0.4}
        short["state"]["state_sha256"] = C.digest(
            {key: value for key, value in short["state"].items() if key != "state_sha256"})
        with self.assertRaisesRegex(C.BattleError, "STATE_GROSS_MISMATCH"):
            C.validate_strategy(short)

    def test_revision_requires_supersedes_and_reason(self):
        self.ledger.freeze_strategy(make_strategy())
        first_hash = self.ledger.strategies(self.ledger.load())[0]["strategy_state_hash"]
        revised = make_strategy()
        revised["review"]["max_observations"] = 30
        with self.assertRaisesRegex(C.BattleError, "REVISION_REQUIRES_SUPERSEDES"):
            self.ledger.freeze_strategy(revised)
        revised["supersedes"] = first_hash
        revised["revision_reason"] = "Larger declared sample after review."
        entry = self.ledger.freeze_strategy(revised)
        self.assertEqual(entry["record"]["strategy"]["supersedes"], first_hash)
        self.assertEqual(self.ledger.status()["revisions"], 1)
        again = make_strategy()
        again["review"]["max_observations"] = 40
        again["supersedes"] = first_hash
        again["revision_reason"] = "Second revision on the old parent."
        with self.assertRaisesRegex(C.BattleError, "SUPERSEDES_NOT_LATEST"):
            self.ledger.freeze_strategy(again)

    def test_forecast_representation_must_match_its_payload(self):
        with self.assertRaisesRegex(C.BattleError, "NORMAL_NOT_USED_BY_QUANTILES"):
            C.validate_forecast_v2(make_forecast(representation="QUANTILES",
                                                 quantiles=[{"level": 0.1, "value": -1.0},
                                                            {"level": 0.5, "value": 0.0},
                                                            {"level": 0.9, "value": 1.0}],
                                                 normal={"mean": 0.0, "sd": 1.0}))
        with self.assertRaisesRegex(C.BattleError, "DIRECTION_REQUIRED"):
            C.validate_forecast_v2(make_forecast(representation="DIRECTION", point=None))
        with self.assertRaisesRegex(C.BattleError, "STRATEGY_FORECAST_NEEDS_STATE"):
            C.validate_forecast_v2(make_forecast(representation="STRATEGY_RETURN",
                                                 strategy_state_hash=None))
        C.validate_forecast_v2(make_forecast(representation="POINT", subject_kind="ENTITY",
                                             point=0.01))

    def test_observation_before_horizon_and_future_observation_refused(self):
        self.ledger.freeze(make_forecast(representation="POINT", subject_kind="ENTITY"))
        with self.assertRaisesRegex(C.BattleError, "HORIZON_NOT_ELAPSED"):
            self.ledger.observe("BTL-TEST-001", 0.01, "2026-02-10T12:00:00+00:00", "d" * 64)
        with self.assertRaisesRegex(C.BattleError, "OBSERVED_IN_FUTURE"):
            self.ledger.observe("BTL-TEST-001", 0.01, "2030-03-02T12:00:00+00:00", "d" * 64)
        soon = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        with self.assertRaisesRegex(C.BattleError, "OBSERVED_IN_FUTURE"):
            self.ledger.observe("BTL-TEST-001", 0.01, soon, "d" * 64)
        self.ledger.observe("BTL-TEST-001", 0.01, "2026-03-02T12:00:00+00:00", "d" * 64)
        with self.assertRaisesRegex(C.BattleError, "ALREADY_OBSERVED"):
            self.ledger.observe("BTL-TEST-001", 0.02, "2026-03-03T12:00:00+00:00", "d" * 64)

    def test_retrospective_state_may_be_frozen_after_as_of_but_live_may_not(self):
        retrospective = make_strategy()
        retrospective["fixture"] = "RETROSPECTIVE"
        retrospective["frozen_at_utc"] = "2026-12-10T09:00:00+00:00"
        C.validate_strategy(retrospective)
        live = make_strategy()
        live["fixture"] = "LIVE"
        live["frozen_at_utc"] = "2026-02-01T09:00:00+00:00"
        with self.assertRaisesRegex(C.BattleError, "FROZEN_AFTER_AS_OF"):
            C.validate_strategy(live, check_clock=False)

    def test_v001_ledger_replays_and_v001_forecast_still_freezes(self):
        legacy = {"schema": FORECAST_SCHEMA, "forecast_id": "BTL-LEGACY-001",
                  "fixture": "SYNTHETIC", "subject": "legacy scalar",
                  "frozen_at_utc": "2026-01-01T12:00:00+00:00", "as_of": "2026-01-01",
                  "horizon_end": "2026-01-31", "forecast": 0.02,
                  "source_sha256": "e" * 64, "notes": "Legacy fixture.", "authorises": []}
        core = {"schema": VERSION, "version": VERSION, "banner": BANNER, "seq": 0,
                "at": "2026-01-01T12:05:00+00:00", "previous": "0" * 64,
                "record": {"kind": "FORECAST", "forecast": legacy}}
        core["hash"] = C.digest(core)
        self.ledger.path.write_bytes(json.dumps(core, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        rows = self.ledger.load()
        self.assertEqual(L.Ledger.forecasts(rows)[0]["forecast"], 0.02)
        fresh = make_forecast(forecast_id="BTL-TEST-002", representation="POINT",
                              subject_kind="ENTITY")
        self.ledger.freeze(fresh)
        self.assertEqual(self.ledger.status()["forecasts"], 2)


class FamilyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = L.Ledger(Path(self.temp.name) / "battle.jsonl")

    def test_family_size_is_declared_and_enforced(self):
        self.ledger.freeze(make_forecast(representation="POINT", subject_kind="ENTITY"))
        with self.assertRaisesRegex(C.BattleError, "FAMILY_SIZE_EXCEEDED"):
            self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-002",
                                             representation="POINT", subject_kind="ENTITY"))

    def test_family_kind_and_size_mismatch_refused(self):
        self.ledger.freeze(make_forecast(representation="POINT", subject_kind="ENTITY",
                                         family_size=2))
        with self.assertRaisesRegex(C.BattleError, "FAMILY_SIZE_MISMATCH"):
            self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-002", representation="POINT",
                                             subject_kind="ENTITY", family_size=3))
        with self.assertRaisesRegex(C.BattleError, "FAMILY_KIND_MISMATCH"):
            self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-003", representation="POINT",
                                             subject_kind="ENTITY", family_size=2,
                                             family_kind="EXPLORATORY"))

    def test_family_members_must_share_subject_and_horizon(self):
        self.ledger.freeze(make_forecast(representation="POINT", subject_kind="ENTITY",
                                         family_size=3))
        with self.assertRaisesRegex(C.BattleError, "FAMILY_SUBJECT_MISMATCH"):
            self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-002", representation="POINT",
                                             subject_kind="ENTITY", family_size=3,
                                             subject="a different subject"))
        with self.assertRaisesRegex(C.BattleError, "FAMILY_HORIZON_MISMATCH"):
            self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-003", representation="POINT",
                                             subject_kind="ENTITY", family_size=3,
                                             horizon_days=10))

    def test_family_quantile_grid_must_match(self):
        wide = [{"level": level, "value": float(norm.ppf(level))}
                for level in (0.1, 0.25, 0.5, 0.75, 0.9)]
        narrow = [{"level": level, "value": float(norm.ppf(level))}
                  for level in (0.2, 0.5, 0.8)]
        self.ledger.freeze(make_forecast(representation="QUANTILES", family_size=2,
                                         point=None, quantiles=wide))
        with self.assertRaisesRegex(C.BattleError, "FAMILY_QUANTILE_GRID_MISMATCH"):
            self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-002",
                                             representation="QUANTILES", family_size=2,
                                             point=None, quantiles=narrow))

    def test_family_with_only_missing_members_is_reported(self):
        board = F.scoreboard([pairs_of(make_forecast(family_size=1), None, status="MISSING",
                                       reason="SOURCE_UNAVAILABLE")])
        family = board["families"][0]
        self.assertEqual((family["members"], family["scored"], family["missing"]), (1, 0, 1))
        self.assertTrue(family["complete"])
        self.assertIsNone(family["mean_loss"])
        self.assertEqual(board["groups"], [])

    def test_missing_outcome_is_explicit_and_counted(self):
        self.ledger.freeze(make_forecast(representation="POINT", subject_kind="ENTITY",
                                         family_size=2))
        self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-002", representation="POINT",
                                         subject_kind="ENTITY", family_size=2))
        self.ledger.observe("BTL-TEST-001", 0.01, "2026-03-02T12:00:00+00:00", "d" * 64)
        self.ledger.observe("BTL-TEST-002", None, "2026-03-02T12:00:00+00:00", "d" * 64,
                            reason="SOURCE_UNAVAILABLE")
        status = self.ledger.status()
        self.assertEqual((status["observations"], status["missing"], status["pending"]), (1, 1, 0))
        self.assertEqual(status["families"][0]["missing"], 1)
        board = F.scoreboard(L.Ledger.pairs(self.ledger.load()))
        self.assertEqual(len(board["missing"]), 1)
        self.assertEqual(board["groups"][0]["n"], 1)
        family = board["families"][0]
        self.assertEqual((family["declared_size"], family["scored"], family["missing"]), (2, 1, 1))
        self.assertTrue(family["complete"])
        unfinished = F.scoreboard([pairs_of(make_forecast(family_id="BTF-OPEN", family_size=3), 0.01)])
        self.assertEqual(unfinished["families"][0]["declared_size"], 3)
        self.assertFalse(unfinished["families"][0]["complete"])
        mixed = F.scoreboard([
            pairs_of(make_forecast(family_id="BTF-MIX", family_size=3), 0.01),
            pairs_of(make_forecast(forecast_id="BTL-TEST-002", family_id="BTF-MIX", family_size=3), 0.02),
            pairs_of(make_forecast(forecast_id="BTL-TEST-003", family_id="BTF-OTHER"), 0.03)])
        row = next(item for item in mixed["families"] if item["family_id"] == "BTF-MIX")
        self.assertEqual((row["declared_size"], row["scored"], row["complete"]), (3, 2, False))


class ScoringTests(unittest.TestCase):
    def test_crps_normal_matches_published_closed_form(self):
        self.assertAlmostEqual(F.crps_normal(0.0, 1.0, 0.0), 0.2336949773, places=9)
        self.assertAlmostEqual(F.crps_normal(0.0, 1.0, 1.0), 0.6024413576, places=9)
        self.assertAlmostEqual(F.crps_normal(5.0, 2.0, 5.0), 2.0 * 0.2336949773, places=9)

    def test_crps_quantiles_converges_to_the_normal_closed_form(self):
        levels = F.standard_levels(199)
        quantiles = F.normal_quantiles(0.0, 1.0, levels)
        self.assertLess(abs(F.crps_quantiles(quantiles, 0.0) - F.crps_normal(0.0, 1.0, 0.0)), 2e-3)
        self.assertLess(abs(F.crps_quantiles(quantiles, 1.0) - F.crps_normal(0.0, 1.0, 1.0)), 2e-3)

    def test_crps_quantiles_matches_a_hand_computed_grid(self):
        # Levels 0.25/0.5/0.75 at values 0/1/2, observed 1.5. The quantile
        # function is linear between the levels and flat outside them. The
        # crossing of the observation and the quantile function is at 0.625,
        # inside the third segment, so this case exercises the split the
        # median case cannot (the median is a grid node).
        coarse = [{"level": 0.25, "value": 0.0}, {"level": 0.5, "value": 1.0},
                  {"level": 0.75, "value": 2.0}]
        self.assertAlmostEqual(F.crps_quantiles(coarse, 1.5), 0.3541666666666667, places=9)
        from scipy.integrate import quad

        def quantile(tau):
            if tau <= 0.25:
                return 0.0
            if tau <= 0.5:
                return (tau - 0.25) * 4.0
            if tau <= 0.75:
                return 1.0 + (tau - 0.5) * 4.0
            return 2.0

        for observed in (0.0, 1.5, 2.0):
            independent = 2.0 * quad(
                lambda tau: (observed - quantile(tau))
                * (tau - (1.0 if observed - quantile(tau) < 0 else 0.0)),
                0.0, 1.0, points=[0.25, 0.5, 0.75], limit=200)[0]
            self.assertAlmostEqual(F.crps_quantiles(coarse, observed), independent, places=9)

    def test_quantile_crps_integrates_the_declared_probability_grid(self):
        flat = [{"level": level, "value": 0.5} for level in (0.1, 0.5, 0.9)]
        self.assertAlmostEqual(F.crps_quantiles(flat, 0.2), 0.3, places=12)
        self.assertAlmostEqual(F.crps_quantiles(flat, 0.9), 0.4, places=12)
        levels = F.standard_levels(199)
        quantiles = F.normal_quantiles(0.0, 1.0, levels)
        values = np.array([item["value"] for item in quantiles])
        positions = np.arange(values.size, dtype=float)
        pairwise = 2.0 * float(np.sum((2 * positions - values.size + 1) * values))
        for observed in (0.0, 0.5, 1.0, 2.5):
            exact = F.crps_normal(0.0, 1.0, observed)
            self.assertLess(abs(F.crps_quantiles(quantiles, observed) - exact), 4e-4)
        sample_formula = (float(np.mean(np.abs(values))) - pairwise / (2.0 * values.size ** 2))
        self.assertGreater(abs(F.crps_quantiles(quantiles, 0.0) - sample_formula), 1e-3)

    def test_quantile_grids_are_separate_score_groups(self):
        wide = make_forecast(representation="QUANTILES", point=None, family_id="BTF-WIDE",
                             quantiles=[{"level": level, "value": float(norm.ppf(level))}
                                        for level in (0.1, 0.25, 0.5, 0.75, 0.9)])
        narrow = make_forecast(forecast_id="BTL-TEST-002", representation="QUANTILES",
                               point=None, family_id="BTF-NARROW",
                               quantiles=[{"level": level, "value": float(norm.ppf(level))}
                                          for level in (0.2, 0.5, 0.8)])
        board = F.scoreboard([pairs_of(wide, 0.01), pairs_of(narrow, 0.01)])
        self.assertEqual(len(board["groups"]), 2)
        self.assertEqual({group["n"] for group in board["groups"]}, {1})
        grids = {group["quantile_grid_sha256"] for group in board["groups"]}
        self.assertEqual(len(grids), 2)
        self.assertNotIn(None, grids)

    def test_pinball_loss_is_asymmetric_and_median_equals_mae(self):
        self.assertAlmostEqual(F.pinball(0.9, 0.0, 1.0), 0.9)
        self.assertAlmostEqual(F.pinball(0.9, 0.0, -1.0), 0.1)
        self.assertAlmostEqual(F.quantile_score(0.5, 0.0, -1.0), 1.0)

    def test_brier_and_direction_scoring(self):
        self.assertAlmostEqual(F.brier(0.7, 1), 0.09)
        forecast = make_forecast(representation="DIRECTION", point=None,
                                 direction={"probability": 0.7, "threshold": 0.0})
        hit = F.score_forecast(forecast, {"status": "OBSERVED", "realized": 0.02})
        self.assertEqual(hit["outcome"], 1)
        self.assertAlmostEqual(hit["brier"], 0.09)
        self.assertEqual(hit["hit"], 1)
        miss = F.score_forecast(forecast, {"status": "OBSERVED", "realized": -0.02})
        self.assertAlmostEqual(miss["brier"], 0.49)
        self.assertEqual(miss["hit"], 0)

    def test_pit_is_uniform_for_a_calibrated_forecast_and_biased_otherwise(self):
        grid = np.array([(index + 0.5) / 500 for index in range(500)])
        calibrated = make_forecast(representation="NORMAL", normal={"mean": 0.0, "sd": 1.0},
                                   point=None)
        values = [F.pit_value(calibrated, float(norm.ppf(value))) for value in grid]
        uniform = F.ks_uniform(values)
        self.assertLess(uniform["statistic"], 0.01)
        self.assertGreater(uniform["p_value"], 0.5)
        biased = make_forecast(representation="NORMAL", normal={"mean": 1.0, "sd": 1.0},
                               point=None)
        shifted = [F.pit_value(biased, float(norm.ppf(value))) for value in grid]
        self.assertGreater(F.ks_uniform(shifted)["statistic"], 0.3)

    def test_rank_ic_detects_order_and_reversal(self):
        ranking = [{"entity": name, "score": float(index)} for index, name in enumerate(NAMES)]
        forecast = make_forecast(representation="RANKING", point=None, ranking=ranking)
        ordered = {name: float(index) for index, name in enumerate(NAMES)}
        self.assertAlmostEqual(F.rank_ic(forecast, {"realized_map": ordered})["ic"], 1.0)
        scored = F.score_forecast(forecast, {"status": "OBSERVED", "realized_map": ordered})
        self.assertAlmostEqual(scored["loss"], -1.0)
        reversed_map = {name: -float(index) for index, name in enumerate(NAMES)}
        self.assertAlmostEqual(F.rank_ic(forecast, {"realized_map": reversed_map})["ic"], -1.0)
        flat = {name: 1.0 for name in NAMES}
        self.assertIsNone(F.rank_ic(forecast, {"realized_map": flat})["ic"])

    def test_scoreboard_scopes_to_one_strategy_and_keeps_fixtures_separate(self):
        first = make_forecast(strategy_state_hash="a" * 64)
        second = make_forecast(forecast_id="BTL-TEST-002", strategy_state_hash="b" * 64)
        third = make_forecast(forecast_id="BTL-TEST-003", fixture="LIVE",
                              strategy_state_hash="a" * 64)
        scoped = F.scoreboard([pairs_of(first, 0.01), pairs_of(second, 0.02), pairs_of(third, 0.03)],
                              strategy_state_hash="a" * 64)
        self.assertEqual({group["fixture"]: group["n"] for group in scoped["groups"]},
                         {"SYNTHETIC": 1, "LIVE": 1})
        self.assertEqual(scoped["scope"]["strategy_state_hash"], "a" * 64)
        unscoped = F.scoreboard([pairs_of(first, 0.01), pairs_of(second, 0.02),
                                 pairs_of(third, 0.03)])
        self.assertEqual({group["fixture"]: group["n"] for group in unscoped["groups"]},
                         {"SYNTHETIC": 2, "LIVE": 1})

    def test_family_gap_requires_a_comparable_family(self):
        mixed = F.scoreboard([
            pairs_of(make_forecast(family_id="BTF-MIX", family_size=2), 0.01),
            pairs_of(make_forecast(forecast_id="BTL-TEST-002", family_id="BTF-MIX",
                                   family_size=2, representation="NORMAL",
                                   normal={"mean": 0.01, "sd": 0.02}), 0.01)])
        family = mixed["families"][0]
        self.assertFalse(family["comparable"])
        self.assertEqual(family["comparability"], "REPRESENTATIONS_DIFFER")
        self.assertIsNone(family["best_minus_mean"])

    def test_scoreboard_refuses_to_pool_different_subjects(self):
        first = make_forecast(representation="POINT", subject_kind="ENTITY")
        second = make_forecast(forecast_id="BTL-TEST-002", representation="POINT",
                               subject_kind="ENTITY", subject="a different subject")
        board = F.scoreboard([pairs_of(first, 0.03), pairs_of(second, -0.01)])
        self.assertIsNone(board["pooled"])
        self.assertEqual(board["pooled_reason"], "NOT_POOLED_ACROSS_SUBJECTS_OR_HORIZONS")
        self.assertEqual(len(board["groups"]), 2)
        group = next(item for item in board["groups"] if item["subject"] == "synthetic portfolio")
        self.assertAlmostEqual(group["bias"], 0.01)

    def test_missing_outcome_never_enters_a_score(self):
        forecast = make_forecast(representation="POINT", subject_kind="ENTITY")
        board = F.scoreboard([pairs_of(forecast, None, status="MISSING",
                                       reason="DELISTED_NO_PRICE")])
        self.assertEqual(board["groups"], [])
        self.assertEqual(len(board["missing"]), 1)
        self.assertEqual(board["missing"][0]["reason"], "DELISTED_NO_PRICE")


class MonitoringTests(unittest.TestCase):
    def test_boundaries_control_family_wise_error_by_simulation(self):
        fractions = [0.25, 0.5, 0.75, 1.0]
        critical = np.array([item["critical_value"]
                             for item in M.boundaries(fractions, 0.05)])
        rng = np.random.default_rng(7)
        increments = np.diff(np.concatenate(([0.0], fractions)))
        paths = np.cumsum(rng.normal(0, np.sqrt(increments), (200000, 4)), axis=1)
        standard = paths / np.sqrt(fractions)
        rate = float((standard >= critical).any(axis=1).mean())
        self.assertLess(abs(rate - 0.05), 0.004)

    def test_boundary_is_conservative_early_and_ordered(self):
        rows = M.boundaries([0.25, 0.5, 0.75, 1.0], 0.05)
        values = [row["critical_value"] for row in rows]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertGreater(values[0], 3.0)
        self.assertTrue(1.55 < values[-1] < 1.80)
        self.assertAlmostEqual(rows[-1]["alpha_spent_cumulative"], 0.05, places=12)

    def test_plan_uses_declared_looks_and_refuses_a_missing_full_look(self):
        strategy = make_strategy()
        strategy["review"]["looks"] = [0.2, 0.6, 1.0]
        design = M.plan(strategy)
        self.assertEqual([row["information_observations"] for row in design["looks"]], [12, 20])
        with self.assertRaisesRegex(C.BattleError, "FRACTIONS_LAST"):
            M.boundaries([0.5, 0.8], 0.05)

    def test_deterioration_crosses_and_stop_accrual_blocks_new_forecasts(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        ledger = L.Ledger(Path(temp.name) / "battle.jsonl")
        strategy = make_strategy()
        record = ledger.freeze_strategy(strategy)["record"]
        paper = paper_for(strategy)
        assessment = M.finalise(M.assess(strategy, paper))
        self.assertEqual(assessment["decision"], "STOP_ACCRUAL")
        self.assertEqual(assessment["crossed_at"], 10)
        ledger.record_monitoring(record["strategy_state_hash"], paper["result_sha256"], assessment)
        with self.assertRaisesRegex(C.BattleError, "STRATEGY_STOPPED_FOR_ACCRUAL"):
            ledger.freeze(make_forecast(strategy_state_hash=record["strategy_state_hash"],
                                        horizon_end="2026-03-27"))
        with self.assertRaisesRegex(C.BattleError, "LOOK_ALREADY_RECORDED"):
            ledger.record_monitoring(record["strategy_state_hash"], paper["result_sha256"],
                                     assessment)

    def test_alert_is_not_mechanism_failure_and_strategy_is_unchanged(self):
        strategy = make_strategy()
        strategy["review"]["stop_rule"] = "REVIEW_ONLY"
        before = C.digest(strategy)
        paper = paper_for(strategy)
        assessment = M.finalise(M.assess(strategy, paper))
        self.assertEqual(assessment["decision"], "REVIEW_ONLY_ALERT")
        self.assertEqual(C.digest(strategy), before)
        self.assertIn("not proof", assessment["note"])
        self.assertEqual(assessment["authorises"], [])

    def test_improving_strategy_continues(self):
        strategy = make_strategy()
        paper = paper_for(strategy, net=0.01)
        self.assertEqual(M.assess(strategy, paper)["decision"], "CONTINUE")

    def test_monitoring_refuses_another_strategys_paper(self):
        first, second = make_strategy(), make_strategy()
        second["review"]["max_observations"] = 30
        with self.assertRaisesRegex(C.BattleError, "MONITORING_STRATEGY_MISMATCH"):
            M.assess(second, paper_for(first))
        design = M.plan(first)
        self.assertEqual(design["strategy_state_hash"], C.strategy_hash(first))
        self.assertNotEqual(design["strategy_state_hash"], C.strategy_hash(second))

    def test_dependence_diagnostics_are_reported_without_claiming_alpha(self):
        strategy = make_strategy()
        series = [0.01] * 10 + [-0.01] * 10
        paper = paper_for(strategy, days=20)
        paper["daily"] = [{"net_return": value, "benchmark_return": 0.0} for value in series]
        assessment = M.assess(strategy, paper)
        dependence = assessment["dependence"]
        self.assertGreater(dependence["lag1_autocorrelation"], 0.5)
        self.assertIsNotNone(dependence["ljung_box_p"])
        self.assertLess(dependence["ljung_box_p"], 0.05)
        self.assertAlmostEqual(dependence["sd_ratio"],
                               dependence["realised_sd_daily"] / 0.01, places=12)
        self.assertIn("independent daily increments",
                      dependence["nominal_alpha_valid_only_under"])
        self.assertIn("not proof", assessment["note"])

    def test_declared_boundary_does_not_control_error_under_autocorrelation(self):
        # The boundary is exact for independent increments. This test shows the
        # same boundary on an AR(1) series and records the inflation. It is a
        # limitation, not a fix: the design is never re-used as if it held.
        fractions = [0.25, 0.5, 0.75, 1.0]
        critical = np.array([row["critical_value"]
                             for row in M.boundaries(fractions, 0.05)])
        counts = np.array([max(1, int(round(fraction * 40))) for fraction in fractions])
        rng = np.random.default_rng(11)
        paths = np.zeros((20000, 40))
        phi, scale = 0.6, math.sqrt(1 - 0.6 ** 2)
        for index in range(40):
            paths[:, index] = (0.0 if index == 0 else phi * paths[:, index - 1]
                              + scale * rng.normal(0, 1, len(paths)))
        rate = 0.0
        for path in paths:
            statistic = np.array([path[:count].mean() for count in counts]) * np.sqrt(counts)
            if (statistic <= -critical).any():
                rate += 1
        rate /= len(paths)
        self.assertGreater(rate, 0.09)
        self.assertLess(rate, 0.30)


class PaperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.strategy = make_strategy()

    def test_forward_window_retrain_and_unadjusted_panel_refused(self):
        dates = weekdays(6, start=date(2026, 1, 29))
        panel = write_panel(self.root / "back", dates, linear_paths(len(dates), {}))
        with self.assertRaisesRegex(C.BattleError, "FORWARD_WINDOW_ONLY"):
            P.run(self.strategy, panel, self.root)
        retrain = deepcopy(self.strategy)
        retrain["model"]["retrain"]["policy"] = "SCHEDULE"
        retrain["model"]["retrain"]["cadence_days"] = 5
        dates = weekdays(8)
        panel = write_panel(self.root / "retrain", dates, linear_paths(len(dates), {}))
        with self.assertRaisesRegex(C.BattleError, "RETRAIN_REQUIRED"):
            P.run(retrain, panel, self.root)
        dates = weekdays(6)
        panel = write_panel(self.root / "raw", dates, linear_paths(len(dates), {}),
                            corporate="UNADJUSTED")
        with self.assertRaisesRegex(C.BattleError, "PANEL_UNADJUSTED_REFUSED"):
            P.run(self.strategy, panel, self.root)

    def test_missing_price_and_no_fill(self):
        dates = weekdays(6)
        panel = write_panel(self.root, dates, linear_paths(len(dates), {"E00": 0.01}),
                            skip={(dates[1], "E00")})
        with self.assertRaisesRegex(C.BattleError, "MISSING_PRICE"):
            P.run(self.strategy, panel, self.root)

    def test_drifted_weights_and_rebalance_costs_are_accounted(self):
        strategy = deepcopy(self.strategy)
        strategy["portfolio"]["rebalance_days"] = 2
        strategy["costs"] = {"commission_bps": 10.0, "slippage_bps": 10.0,
                             "short_borrow_bps_per_year": 0.0}
        dates = weekdays(6)
        panel = write_panel(self.root, dates, linear_paths(len(dates), {"E00": 0.01, "E01": -0.01}))
        result, _ = P.run(strategy, panel, self.root)
        daily = result["daily"]
        self.assertEqual(len(daily), 5)
        self.assertAlmostEqual(daily[0]["gross_return"], 0.0, places=12)
        self.assertAlmostEqual(daily[0]["net_return"], -0.001, places=12)
        self.assertAlmostEqual(daily[1]["gross_return"], 0.0001, places=9)
        self.assertAlmostEqual(daily[1]["turnover"], 0.01, places=5)
        self.assertAlmostEqual(daily[1]["net_return"], 0.00008, places=8)
        self.assertGreater(result["metrics"]["costs"]["commission"], 0.0005)
        self.assertEqual(result["metrics"]["costs"]["borrow"], 0.0)

    def test_benchmark_exposure_and_attribution_are_reported(self):
        strategy = deepcopy(self.strategy)
        strategy["portfolio"]["rebalance_days"] = 1
        strategy["costs"] = {"commission_bps": 0.0, "slippage_bps": 0.0,
                             "short_borrow_bps_per_year": 0.0}
        dates = weekdays(6)
        panel = write_panel(self.root, dates, linear_paths(len(dates), {"E00": 0.02}))
        result, _ = P.run(strategy, panel, self.root)
        metrics = result["metrics"]
        self.assertAlmostEqual(metrics["total_net_return"], 1.01 ** 5 - 1, places=9)
        self.assertAlmostEqual(metrics["total_benchmark_return"], (1 + 0.02 / 6) ** 5 - 1, places=9)
        self.assertGreater(metrics["total_excess_return"], 0)
        self.assertAlmostEqual(metrics["gross_exposure_mean"], 1.0, places=12)
        self.assertAlmostEqual(metrics["net_exposure_mean"], 1.0, places=12)
        self.assertEqual(metrics["short_exposure_mean"], 0.0)
        self.assertAlmostEqual(metrics["max_abs_weight"], 0.5, places=12)
        self.assertAlmostEqual(metrics["attribution"]["residual"], 0.0, places=12)
        self.assertEqual(metrics["attribution"]["rows"][0]["entity"], "E00")
        self.assertEqual(result["classification"], "PAPER_POSITIVE_NET_AND_ABOVE_BENCHMARK")
        self.assertEqual(result["claim_scope"], "FORWARD_PAPER_ONLY_NO_EXECUTION")

    def test_panel_date_must_be_iso(self):
        dates = weekdays(6)
        with self.assertRaisesRegex(C.BattleError, "PANEL_DATE_ROW_0"):
            write_panel(self.root, ["2026/02/02"] + dates[1:], linear_paths(6, {}))

    def test_liquidity_cap_uses_the_declared_paper_notional(self):
        strategy = deepcopy(self.strategy)
        strategy["execution"]["max_adv_fraction"] = 0.01
        strategy["execution"]["paper_notional"] = 1000.0
        dates = weekdays(6)
        small = write_panel(self.root / "small", dates, linear_paths(len(dates), {}), adv=100000.0)
        result, _ = P.run(strategy, small, self.root)
        self.assertEqual(len(result["daily"]), 5)
        strategy["execution"]["max_adv_fraction"] = 0.0001
        thin = write_panel(self.root / "thin", dates, linear_paths(len(dates), {}), adv=100.0)
        with self.assertRaisesRegex(C.BattleError, "LIQUIDITY_LIMIT"):
            P.run(strategy, thin, self.root)

    def test_result_is_write_once_and_reproducible(self):
        dates = weekdays(6)
        panel = write_panel(self.root / "panel", dates, linear_paths(len(dates), {"E00": 0.01}))
        first, _ = P.run(self.strategy, panel, self.root)
        second, _ = P.run(self.strategy, panel, self.root)
        self.assertEqual(C.digest(first), C.digest(second))
        body, path = P.write(first, self.root / "paper.json", self.root / "paper.md")
        self.assertTrue(path.exists())
        self.assertEqual(P.write(first, self.root / "paper.json")[0]["result_sha256"],
                         body["result_sha256"])
        changed = deepcopy(first)
        changed["daily"][0]["net_return"] += 0.01
        with self.assertRaises(ArtifactError):
            P.write(changed, self.root / "paper.json")


class BoundPaperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.strategy = make_strategy()

    def test_paper_result_binds_the_strategy_state(self):
        dates = weekdays(6)
        panel = write_panel(self.root / "panel", dates, linear_paths(len(dates), {}))
        result, _ = P.run(self.strategy, panel, self.root)
        self.assertEqual(result["strategy_state_hash"], C.strategy_hash(self.strategy))
        with self.assertRaisesRegex(C.BattleError, "PAPER_STRATEGY_STATE_MISMATCH"):
            P.run(self.strategy, panel, self.root, expected_state_hash="0" * 64)


class FeedbackAndExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = L.Ledger(self.root / "battle.jsonl")
        self.strategy = make_strategy()
        self.record = self.ledger.freeze_strategy(self.strategy)["record"]

    def test_feedback_classifies_failure_without_calling_it_mechanism_failure(self):
        board = {"groups": [{"n": 12, "subject": "s", "horizon_days": 20}], "items": [],
                 "missing": []}
        paper = {"result_sha256": "a" * 64, "complete": True,
                 "classification": "PAPER_NON_POSITIVE",
                 "metrics": {"total_net_return": -0.1, "total_benchmark_return": 0.0, "days": 20}}
        self.assertEqual(FB.classify(self.strategy, board, paper, {"decision": "CONTINUE"}),
                         "PROSPECTIVE_DISCREPANCY")
        self.assertEqual(FB.classify(self.strategy, board, paper, {"decision": "STOP_ACCRUAL"}),
                         "PROSPECTIVE_DETERIORATION_SIGNAL")
        thin = {"groups": [{"n": 2}], "items": [], "missing": []}
        self.assertEqual(FB.classify(self.strategy, thin, paper, {"decision": "CONTINUE"}),
                         "PROSPECTIVE_DISCREPANCY")
        short_paper = dict(paper, metrics={**paper["metrics"], "days": 3})
        self.assertEqual(FB.classify(self.strategy, thin, short_paper, {"decision": "CONTINUE"}),
                         "PROSPECTIVE_INCONCLUSIVE")
        self.assertEqual(FB.classify(self.strategy, thin, None, {"decision": "CONTINUE"}),
                         "PROSPECTIVE_INCONCLUSIVE")
        feedback = FB.build(self.strategy, board, paper, {"decision": "STOP_ACCRUAL"})
        self.assertIn("not proof of mechanism failure", feedback["lesson"])
        memory = ARM.Memory(self.root / "memory.jsonl")
        memory.append(feedback["armoury_entry"])
        self.assertEqual(memory.load()[0]["entry"]["stage"], "BATTLE")
        self.assertEqual(memory.load()[0]["entry"]["actor_class"], "SYSTEM_DERIVED")

    def test_export_is_versioned_and_cannot_authorise_execution(self):
        self.ledger.freeze(make_forecast(strategy_state_hash=self.record["strategy_state_hash"]))
        self.ledger.observe("BTL-TEST-001", 0.01, "2026-03-02T12:00:00+00:00", "d" * 64)
        rows = self.ledger.load()
        board = F.scoreboard(L.Ledger.pairs(rows), fixture="SYNTHETIC",
                             strategy_state_hash=self.record["strategy_state_hash"])
        spec = X.build(rows, self.record["strategy_state_hash"], ledger_module=L,
                       scoreboard=board)
        value, path = X.write(spec, self.root / "spec.json")
        self.assertFalse(value["execution_permitted"])
        self.assertEqual(value["approval"]["execution_authorisation"], "NOT_GRANTED")
        self.assertEqual(value["approval"]["strategy_approval"], "NOT_APPROVED")
        self.assertEqual(X.load(path)["spec_sha256"], value["spec_sha256"])
        self.assertEqual(value["evidence"]["prospective_groups"], 1)

    def test_export_lists_pending_and_missing_forecasts(self):
        state = self.record["strategy_state_hash"]
        self.ledger.freeze(make_forecast(representation="POINT", subject_kind="ENTITY",
                                         family_size=3, horizon_end="2026-03-02",
                                         strategy_state_hash=state))
        self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-002", representation="POINT",
                                         subject_kind="ENTITY", family_size=3,
                                         strategy_state_hash=state))
        self.ledger.freeze(make_forecast(forecast_id="BTL-TEST-003", representation="POINT",
                                         subject_kind="ENTITY", family_size=3,
                                         horizon_end="2026-03-02", strategy_state_hash=state))
        self.ledger.observe("BTL-TEST-001", 0.01, "2026-03-03T12:00:00+00:00", "d" * 64)
        self.ledger.observe("BTL-TEST-002", None, "2026-03-03T12:00:00+00:00", "d" * 64,
                            reason="DELISTED_NO_PRICE")
        rows = self.ledger.load()
        board = F.scoreboard(L.Ledger.pairs(rows), fixture="SYNTHETIC",
                             strategy_state_hash=self.record["strategy_state_hash"])
        spec = X.build(rows, self.record["strategy_state_hash"], ledger_module=L,
                       scoreboard=board)
        evidence = spec["evidence"]
        self.assertEqual(evidence["scored_forecast_ids"], ["BTL-TEST-001"])
        self.assertEqual(evidence["missing_forecast_ids"], ["BTL-TEST-002"])
        self.assertEqual([item["forecast_id"] for item in evidence["pending_forecasts"]],
                         ["BTL-TEST-003"])
        # A pending member has no outcome, so the recorded family is not complete.
        # The evidence lists the pending forecast beside the family counts.
        family = evidence["families"][0]
        self.assertEqual((family["declared_size"], family["members"], family["scored"],
                          family["missing"], family["complete"]), (3, 2, 1, 1, False))
        self.assertEqual(len(evidence["pending_forecasts"]), 1)

    def test_export_refuses_a_board_that_is_not_rederived(self):
        self.ledger.freeze(make_forecast(strategy_state_hash=self.record["strategy_state_hash"]))
        self.ledger.observe("BTL-TEST-001", 0.01, "2026-03-02T12:00:00+00:00", "d" * 64)
        rows = self.ledger.load()
        board = F.scoreboard(L.Ledger.pairs(rows), fixture="SYNTHETIC",
                             strategy_state_hash=self.record["strategy_state_hash"])
        seeded = deepcopy(board)
        seeded["groups"][0]["mae"] = 0.0
        with self.assertRaisesRegex(C.BattleError, "SCOREBOARD_NOT_REDERIVED"):
            X.build(rows, self.record["strategy_state_hash"], ledger_module=L, scoreboard=seeded)
        other_fixture = deepcopy(board)
        other_fixture["scope"]["fixture"] = "LIVE"
        with self.assertRaisesRegex(C.BattleError, "SCOREBOARD_FIXTURE"):
            X.build(rows, self.record["strategy_state_hash"], ledger_module=L,
                    scoreboard=other_fixture)

    def test_feedback_and_jev_carry_coverage_and_pending(self):
        board = {"groups": [{"n": 3, "subject": "s", "horizon_days": 20, "crps": 0.1}],
                 "items": [], "missing": [{"forecast_id": "BTL-TEST-002"}],
                 "families": [{"family_id": "F", "declared_size": 4, "members": 4,
                               "scored": 3, "missing": 1, "complete": True}]}
        paper = {"result_sha256": "a" * 64, "complete": True,
                 "classification": "PAPER_POSITIVE_NET_AND_ABOVE_BENCHMARK",
                 "metrics": {"total_net_return": 0.05, "total_benchmark_return": 0.01,
                             "total_excess_return": 0.04, "days": 20}}
        assessment = {"decision": "CONTINUE", "dependence": {"realised_sd_daily": 0.01,
                                                               "declared_sd_daily": 0.01}}
        feedback = FB.build(self.strategy, board, paper, assessment, pending=1)
        self.assertNotEqual(feedback["classification"], "PROSPECTIVE_ALIGNED")
        self.assertEqual(feedback["coverage"]["pending_forecasts"], 1)
        self.assertEqual(feedback["coverage"]["missing_observations"], 1)
        self.assertEqual(feedback["coverage"]["declared_family_members"], 4)
        packet = FB.discrepancy(self.strategy, board, paper, assessment, pending=1)
        self.assertEqual(packet["prospective"]["pending"], 1)
        self.assertIn("follow_up_requirements", packet)
        record = FB.jev_record(self.strategy, feedback, assessment, pending=1)
        from src.research.intelligence_v1 import jev as JEV
        from src.research.intelligence_v1 import taxonomy as T
        diagnosis = JEV.diagnose(record)
        self.assertEqual(diagnosis["status"], "DIAGNOSED")
        self.assertEqual(diagnosis["primary_failure_class"],
                         T.INSUFFICIENT_STATISTICAL_EVIDENCE)
        self.assertFalse(diagnosis["scientific_conclusion_changed"])
        self.assertEqual(diagnosis["authorises"], [])
        aligned = dict(record, classification="PROSPECTIVE_ALIGNED")
        self.assertEqual(JEV.diagnose(aligned)["primary_failure_class"],
                         T.NO_FAILURE_RECORDED)

    def test_prospective_aligned_requires_no_missing_outcome(self):
        board = {"groups": [{"n": 20, "subject": "s", "horizon_days": 20, "crps": 0.1}],
                 "items": [], "missing": [{"forecast_id": "BTL-TEST-002"}],
                 "families": [{"family_id": "F", "declared_size": 1, "members": 1,
                               "complete": True}],
                 "scope": {"fixture": "SYNTHETIC",
                           "strategy_state_hash": self.record["strategy_state_hash"]}}
        paper = {"result_sha256": "a" * 64, "complete": True,
                 "classification": "PAPER_POSITIVE_NET_AND_ABOVE_BENCHMARK",
                 "metrics": {"total_net_return": 0.05, "total_benchmark_return": 0.01,
                             "total_excess_return": 0.04, "days": 20}}
        assessment = {"decision": "CONTINUE", "realised_mean": 0.0025,
                      "dependence": {"realised_sd_daily": 0.01, "declared_sd_daily": 0.01}}
        blocked = FB.build(self.strategy, board, paper, assessment)
        self.assertNotEqual(blocked["classification"], "PROSPECTIVE_ALIGNED")
        clean = dict(board, missing=[])
        aligned = FB.build(self.strategy, clean, paper, assessment)
        self.assertEqual(aligned["classification"], "PROSPECTIVE_ALIGNED")
        self.assertEqual(aligned["evidence"]["strategy_state_hash"],
                         self.record["strategy_state_hash"])
        packet = FB.discrepancy(self.strategy, clean, paper, assessment)
        self.assertEqual(packet["gaps"][0]["prospective"], 0.0025)

    def test_export_detects_tampering(self):
        board = F.scoreboard(L.Ledger.pairs(self.ledger.load()), fixture="SYNTHETIC",
                             strategy_state_hash=self.record["strategy_state_hash"])
        with self.assertRaisesRegex(C.BattleError, "SCOREBOARD_SCOPE"):
            X.build(self.ledger.load(), self.record["strategy_state_hash"], ledger_module=L,
                    scoreboard={"groups": [], "items": [], "missing": []})
        spec = X.build(self.ledger.load(), self.record["strategy_state_hash"], ledger_module=L,
                       scoreboard=board)
        value, _ = X.write(spec, self.root / "spec.json")
        tampered = deepcopy(value)
        tampered["execution_permitted"] = True
        with self.assertRaisesRegex(C.BattleError, "EXECUTION_PERMISSION_REFUSED"):
            X.validate(tampered)
        changed = deepcopy(value)
        changed["strategy_state_hash"] = "e" * 64
        with self.assertRaisesRegex(C.BattleError, "EXECUTION_SPEC_CHANGED"):
            X.validate(changed)


class DemoTests(unittest.TestCase):
    def test_demo_end_to_end_keeps_the_prospective_failure(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        from src.research.battle_v1.__main__ import demo
        first = demo(Path(temp.name) / "one")
        second = demo(Path(temp.name) / "two")
        self.assertEqual(first["status"], "DEMO_COMPLETE")
        self.assertEqual(first["paper"]["classification"], "PAPER_NON_POSITIVE")
        self.assertTrue(first["paper"]["complete"])
        self.assertLess(first["paper"]["net_return"], first["paper"]["benchmark_return"])
        self.assertEqual(first["monitoring"]["decision"], "STOP_ACCRUAL")
        self.assertEqual(first["feedback"], "PROSPECTIVE_DETERIORATION_SIGNAL")
        self.assertFalse(first["execution_permitted"])
        self.assertEqual(first["forecasts"], 8)
        self.assertEqual(first["pending_forecasts"], 1)
        one = json.loads((Path(temp.name) / "one" / "paper.json").read_text(encoding="utf-8"))
        two = json.loads((Path(temp.name) / "two" / "paper.json").read_text(encoding="utf-8"))
        self.assertEqual(one["result_sha256"], two["result_sha256"])
        ledger = L.Ledger(Path(temp.name) / "one" / "battle.jsonl")
        status = ledger.status()
        self.assertEqual((status["forecasts"], status["observations"], status["missing"],
                          status["pending"]), (8, 6, 1, 1))
        strategy_family = next(item for item in status["families"]
                               if item["family_id"] == "BTF-DEMO-STRATEGY")
        self.assertEqual(strategy_family["declared_size"], 3)
        self.assertEqual(first["authorises"], [])


if __name__ == "__main__":
    unittest.main()

"""Synthetic Temper tests. No market data, order or capital."""
import hashlib
import json
import math
import tempfile

import numpy as np
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.temper_v1 import contract as C, runner as R
from src.research.temper_v1.__main__ import _panel, demo
from src.research.temper_v1.engine import Row, _risk_parity_weights, _trailing_volatility


def make_spec(root, sha, **overrides):
    spec = {
        "schema": C.SPEC_SCHEMA, "backtest_id": "TMP-TEST-001", "fixture": "SYNTHETIC",
        "question": "Does the synthetic signal survive costs?",
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
        "sample": {"start": None, "end": None, "min_entities": 10, "min_dates": 40},
        "portfolio": {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0, "rebalance_days": 1,
                      "weighting": "EQUAL", "volatility_lookback": None},
        "costs": {"commission_bps": 1.0, "slippage_bps": 2.0, "short_borrow_bps_per_year": 100.0},
        "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
        "notes": "Synthetic test fixture only.",
    }
    for key, value in overrides.items():
        if isinstance(spec.get(key), dict) and isinstance(value, dict):
            spec[key].update(value)
        else:
            spec[key] = value
    return spec


def _vol_panel(root):
    names = ["A", "B", "C", "D", "E", "F"]
    prices = {name: 100.0 for name in names}
    rows = ["date,entity,price,signal"]
    for i in range(80):
        when = (date(2020, 1, 1) + timedelta(days=i)).isoformat()
        for j, name in enumerate(names):
            prices[name] *= 1 + 0.0002 + 0.001 * (j + 1) * math.sin((i + 1) * (j + 1))
            rows.append(f"{when},{name},{prices[name]:.8f},{len(names) - j}")
    raw = ("\n".join(rows) + "\n").encode()
    (root / "data.csv").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


class TemperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sha = _panel(self.root)
        self.spec = make_spec(self.root, self.sha)
        self.spec_path = self.root / "spec.json"
        self.write()

    def write(self):
        self.spec_path.write_text(json.dumps(self.spec, indent=2) + "\n", encoding="utf-8")

    def run_into(self, name="out"):
        target = self.root / name
        R.plan(self.spec_path, target, "SYNTHETIC_FIXTURE")
        return R.run_plan(target / "plan.json", target)

    def run_it(self):
        return self.run_into()

    def test_positive_signal_survives_and_reproduces(self):
        result, path = self.run_it()
        self.assertGreater(result["analysis"]["metrics"]["total_return"], 0)
        self.assertIn(result["classification"], {"POSITIVE_NET_PERFORMANCE_AFTER_COSTS", "POSITIVE_BUT_NOT_DEFLATED"})
        self.assertEqual(R.verify(path)["status"], "VERIFIED")
        self.assertEqual(R.verify(path, rerun=True)["status"], "REPRODUCED")
        self.assertEqual(result["authorises"], [])

    def test_reversed_signal_loses(self):
        self.sha = _panel(self.root, reverse=True)
        self.spec["dataset"]["sha256"] = self.sha
        self.write()
        result, _ = self.run_it()
        self.assertLess(result["analysis"]["metrics"]["total_return"], 0)
        self.assertEqual(result["classification"], "NO_POSITIVE_NET_PERFORMANCE")

    def test_high_costs_remove_performance(self):
        self.spec["costs"] = {"commission_bps": 500.0, "slippage_bps": 500.0, "short_borrow_bps_per_year": 1000.0}
        self.write()
        result, _ = self.run_it()
        self.assertLess(result["analysis"]["metrics"]["total_return"], 0)
        self.assertEqual(result["classification"], "NO_POSITIVE_NET_PERFORMANCE")

    def test_duplicate_date_entity_is_refused(self):
        lines = (self.root / "data.csv").read_text().splitlines()
        lines.append(lines[1])
        (self.root / "data.csv").write_text("\n".join(lines) + "\n")
        import hashlib
        self.spec["dataset"]["sha256"] = hashlib.sha256((self.root / "data.csv").read_bytes()).hexdigest()
        self.write()
        with self.assertRaisesRegex(C.TemperError, "DUPLICATE"):
            self.run_it()

    def test_inverse_volatility_puts_less_weight_on_high_volatility(self):
        self.sha = _vol_panel(self.root)
        self.spec["dataset"]["sha256"] = self.sha
        self.spec["sample"].update({"min_entities": 6, "min_dates": 40})
        self.spec["portfolio"] = {"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                  "rebalance_days": 1, "weighting": "INVERSE_VOLATILITY",
                                  "volatility_lookback": 20}
        self.write()
        result, _ = self.run_it()
        weights = result["analysis"]["holdings"][0]["weights"]
        self.assertEqual(set(weights), {"A", "B", "C"})
        self.assertGreater(weights["A"], weights["B"])
        self.assertGreater(weights["B"], weights["C"])
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=8)

    def test_inverse_volatility_refuses_a_sample_shorter_than_declared(self):
        self.sha = _vol_panel(self.root)
        self.spec["dataset"]["sha256"] = self.sha
        self.spec["sample"].update({"min_entities": 6, "min_dates": 70})
        self.spec["portfolio"] = {"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                  "rebalance_days": 1, "weighting": "INVERSE_VOLATILITY",
                                  "volatility_lookback": 20}
        self.write()
        with self.assertRaisesRegex(C.TemperError, "TOO_FEW_DATES_AFTER_WARMUP"):
            self.run_it()

    def test_drift_trades_back_to_target_and_costs_more(self):
        rows = ["date,entity,price,signal"]
        prices = {"A": 100.0, "B": 100.0, "C": 100.0, "D": 100.0}
        for index in range(40):
            when = (date(2020, 1, 1) + timedelta(days=index)).isoformat()
            for rank, name in enumerate(["A", "B", "C", "D"]):
                prices[name] *= {"A": 1.02, "B": 1.01, "C": 1.0, "D": 1.0}[name]
                rows.append(f"{when},{name},{prices[name]:.8f},{4 - rank}")
        raw = ("\n".join(rows) + "\n").encode()
        (self.root / "drift.csv").write_bytes(raw)
        self.spec["dataset"] = {"path": "drift.csv", "format": "CSV",
                                "sha256": hashlib.sha256(raw).hexdigest()}
        self.spec["sample"].update({"min_entities": 4, "min_dates": 20})
        self.spec["portfolio"] = {"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                  "rebalance_days": 5, "weighting": "EQUAL",
                                  "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"}
        self.write()
        fixed, _ = self.run_into("fixed")
        self.spec["portfolio"]["hold_mode"] = "DRIFT"
        self.write()
        drifted, _ = self.run_into("drifted")
        self.assertEqual(fixed["analysis"]["metrics"]["hold_mode"], "FIXED_WEIGHTS")
        self.assertEqual(drifted["analysis"]["metrics"]["hold_mode"], "DRIFT")
        # The winner drifts to a larger weight, so a rebalance must sell it.
        # Fixed weights never trade after the opening position.
        self.assertGreater(drifted["analysis"]["metrics"]["turnover_per_rebalance"],
                           fixed["analysis"]["metrics"]["turnover_per_rebalance"])
        self.assertNotAlmostEqual(fixed["analysis"]["metrics"]["total_return"],
                                  drifted["analysis"]["metrics"]["total_return"], places=10)
        self.assertIsNotNone(drifted["analysis"]["metrics"]["turnover_annualized"])

    def test_benchmark_and_capacity_are_reported(self):
        result, _ = self.run_it()
        metrics = result["analysis"]["metrics"]
        self.assertEqual(metrics["benchmark"]["status"], "COMPUTED")
        self.assertEqual(metrics["benchmark"]["kind"], "EQUAL_WEIGHT_ELIGIBLE_UNIVERSE")
        self.assertIsNotNone(metrics["benchmark"]["information_ratio"])
        self.assertEqual(metrics["capacity"]["status"], "UNKNOWN")
        self.assertIn("not an alpha benchmark", metrics["benchmark"]["note"])

    def test_old_equal_weight_spec_without_lookback_is_accepted(self):
        del self.spec["portfolio"]["volatility_lookback"]
        self.write()
        result, _ = self.run_it()
        self.assertNotIn("volatility_lookback", result["analysis"]["portfolio"])

    def test_risk_parity_equalises_risk_contributions(self):
        rng = np.random.default_rng(19)
        dates = [date(2020, 1, 1) + timedelta(days=i) for i in range(30)]
        series = {}
        for j, name in enumerate(["A", "B", "C"]):
            values = rng.normal(0.0005, 0.01 * (j + 1), len(dates))
            series[name] = [(dates[i], float(values[i])) for i in range(len(dates))]
        rows = [Row(dates[-1], name, 1.0, 1.0, None) for name in ["A", "B", "C"]]
        weights = _risk_parity_weights(rows, 1.0, series, dates[-1], 20)
        matrix = np.column_stack([np.asarray([v for _, v in series[name][-21:-1]]) for name in ["A", "B", "C"]])
        covariance = np.cov(matrix, rowvar=False, ddof=1)
        vector = np.asarray([weights[name] for name in ["A", "B", "C"]])
        contributions = vector * (covariance @ vector)
        self.assertAlmostEqual(float(vector.sum()), 1.0, places=8)
        self.assertTrue(np.all(vector > 0))
        self.assertLessEqual(float(contributions.max() - contributions.min()), 1e-6 * float(contributions.max()))

    def test_risk_parity_runs_end_to_end(self):
        self.sha = _vol_panel(self.root)
        self.spec["dataset"]["sha256"] = self.sha
        self.spec["sample"].update({"min_entities": 6, "min_dates": 40})
        self.spec["portfolio"] = {"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                  "rebalance_days": 1, "weighting": "RISK_PARITY",
                                  "volatility_lookback": 20}
        self.write()
        result, _ = self.run_it()
        weights = result["analysis"]["holdings"][0]["weights"]
        self.assertEqual(set(weights), {"A", "B", "C"})
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=8)
        self.assertTrue(all(value > 0 for value in weights.values()))
        self.assertEqual(result["analysis"]["warmup_dates"], 20)

    def test_risk_parity_refuses_long_short(self):
        self.spec["portfolio"] = {"side": "LONG_SHORT", "quantile": 0.2, "gross": 1.0,
                                  "rebalance_days": 1, "weighting": "RISK_PARITY",
                                  "volatility_lookback": 20}
        self.write()
        with self.assertRaisesRegex(C.TemperError, "RISK_PARITY_LONG_ONLY"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_trailing_volatility_uses_only_prior_returns(self):
        series = {"A": [(date(2020, 1, 1), 0.01), (date(2020, 1, 2), 0.02),
                        (date(2020, 1, 3), 9.0)]}
        value = _trailing_volatility(series, "A", date(2020, 1, 3), 2)
        self.assertAlmostEqual(value, float(np.std([0.01, 0.02], ddof=1)))

    def test_inverse_volatility_short_leg_keeps_declared_gross(self):
        self.sha = _vol_panel(self.root)
        self.spec["dataset"]["sha256"] = self.sha
        self.spec["sample"].update({"min_entities": 6, "min_dates": 40})
        self.spec["portfolio"] = {"side": "LONG_SHORT", "quantile": 0.4, "gross": 1.0,
                                  "rebalance_days": 1, "weighting": "INVERSE_VOLATILITY",
                                  "volatility_lookback": 20}
        self.write()
        result, _ = self.run_it()
        weights = result["analysis"]["holdings"][0]["weights"]
        self.assertAlmostEqual(sum(abs(v) for v in weights.values()), 1.0, places=8)
        self.assertTrue(any(v < 0 for v in weights.values()))

    def test_unknown_field_is_refused(self):
        self.spec["unknown"] = 1
        self.write()
        with self.assertRaisesRegex(C.TemperError, "unknown fields"):
            R.plan(self.spec_path, self.root / "out", "SYNTHETIC_FIXTURE")

    def test_cli_demo_is_synthetic_only(self):
        out = self.root / "demo"
        value = demo(out)
        self.assertEqual(value["status"], "DEMO_COMPLETE")
        result = json.loads((out / "result.json").read_text())
        self.assertEqual(result["fixture"], "SYNTHETIC")
        self.assertEqual(result["evidential_status"], "SYNTHETIC_ONLY")
        self.assertEqual(result["authorises"], [])


if __name__ == "__main__":
    unittest.main()

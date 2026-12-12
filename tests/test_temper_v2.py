"""Temper V002 tests: execution lag, terminal returns, cost basis, derived stress.

Synthetic panels only. No market data, order, capital or provider call.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.research.temper_v1 import contract as C, runner as R
from src.research.temper_v1.engine import _drawdown


def _dates(count):
    start = date(2020, 1, 1)
    return [(start + timedelta(days=index)).isoformat() for index in range(count)]


def write_csv(root, name, columns, rows):
    lines = [",".join(columns)]
    for row in rows:
        lines.append(",".join("" if row.get(column) is None else str(row[column])
                              for column in columns))
    raw = ("\n".join(lines) + "\n").encode()
    (root / name).write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def make_spec(root, sha, **overrides):
    spec = {
        "schema": C.SPEC_SCHEMA, "backtest_id": "TMP-V2-TEST", "fixture": "SYNTHETIC",
        "question": "Does the declared execution and cost convention change the result?",
        "dataset": {"path": "data.csv", "format": "CSV", "sha256": sha},
        "variables": {"date": "date", "entity": "entity", "price": "price", "signal": "signal"},
        "sample": {"start": None, "end": None, "min_entities": 2, "min_dates": 3},
        "portfolio": {"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                      "rebalance_days": 1, "weighting": "EQUAL",
                      "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
        "costs": {"commission_bps": 1.0, "slippage_bps": 2.0,
                  "short_borrow_bps_per_year": 0.0},
        "evaluation": {"annualization": 252, "risk_free_rate": 0.0, "trials": 1},
        "point_in_time": {"mode": "RETROSPECTIVE", "available_at": None},
        "notes": "Synthetic test fixture only.",
    }
    for key, value in overrides.items():
        if isinstance(spec.get(key), dict) and isinstance(value, dict):
            spec[key] = {**spec[key], **value}
        else:
            spec[key] = value
    return spec


def run(root, spec, name="out"):
    path = root / f"{name}.json"
    path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    R.plan(path, root / name, "SYNTHETIC_FIXTURE")
    return R.run_plan(root / name / "plan.json", root / name)


class TemperV2Tests(unittest.TestCase):
    def test_handoff_expiry_preserves_marks_without_gap_profit(self):
        from src.research.lab_v1 import handoff
        days = _dates(9)
        market = self.root / "market.csv"
        lines = ["date,entity,price"] + [
            f"{day},{name},{150 if name == 'A' and i >= 4 else 100}"
            for i, day in enumerate(days) for name in "ABC"]
        predictions = {"analysis": {"predictions": [
            {"date": day, "entity": name, "prediction": 3 - j}
            for i, day in enumerate(days) for j, name in enumerate("ABC")
            if name != "A" or i in (0, 5)]}}
        for interval in (1, 2):
            market.write_text("\n".join(lines), encoding="utf-8")
            template = make_spec(self.root, "0" * 64, portfolio={
                "quantile": 1 / 3, "rebalance_days": interval},
                costs={"commission_bps": 0.0, "slippage_bps": 0.0})
            folder = self.root / str(interval)
            folder.mkdir()
            spec, _, rows = handoff.build(predictions, market, template, folder, 1)
            self.assertEqual(next(r[3:5] for r in rows if r[:2] == [days[2], "A"]), ["", ""])
            result, _ = run(self.root, spec, "out" + str(interval))
            self.assertTrue(all(r["return"] == 0 for r in result["analysis"]["daily_returns"]))
        market.write_text("\n".join(x for x in lines if not x.startswith(days[2] + ",A,")))
        folder = self.root / "gap"
        folder.mkdir()
        spec, _, _ = handoff.build(predictions, market, template, folder, 1)
        with self.assertRaisesRegex(C.TemperError, "MISSING_RETURN"):
            run(self.root, spec, "missing")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    # -- reference arithmetic -------------------------------------------------

    def _reference_panel(self):
        days = _dates(6)
        prices = {
            "A": [100.0, 110.0, 121.0, 108.9, 119.79, 119.79],
            "B": [100.0, 90.0, 99.0, 108.9, 98.01, 98.01],
            "C": [100.0, 101.0, 102.01, 103.0301, 104.060401, 105.10100501],
            "D": [100.0, 99.0, 98.01, 97.0299, 96.059601, 95.09900499],
        }
        signals = {"A": 4, "B": 3, "C": 2, "D": 1}
        rows = []
        for index, when in enumerate(days):
            for entity in ("A", "B", "C", "D"):
                rows.append({"date": when, "entity": entity,
                             "price": f"{prices[entity][index]:.8f}",
                             "signal": signals[entity]})
        return write_csv(self.root, "data.csv", ["date", "entity", "price", "signal"], rows)

    def test_reference_matches_an_explicit_dollar_accounting(self):
        sha = self._reference_panel()
        spec = make_spec(self.root, sha,
                         sample={"start": None, "end": None, "min_entities": 4, "min_dates": 5},
                         portfolio={"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"})
        result, _ = run(self.root, spec)
        prices = {
            "A": [100.0, 110.0, 121.0, 108.9, 119.79, 119.79],
            "B": [100.0, 90.0, 99.0, 108.9, 98.01, 98.01],
        }
        weights = {"A": 0.5, "B": 0.5}
        expected, previous = [], {}
        for index in range(5):
            gross = sum(weight * (prices[name][index + 1] / prices[name][index] - 1)
                        for name, weight in weights.items())
            turnover = 0.5 * sum(abs(weights.get(name, 0) - previous.get(name, 0))
                                 for name in set(weights) | set(previous))
            net = gross - turnover * (1.0 + 2.0) / 10000
            expected.append(net)
            previous = dict(weights)
        actual = [row["return"] for row in result["analysis"]["daily_returns"]]
        for left, right in zip(actual, expected):
            self.assertAlmostEqual(left, right, places=12)
        equity = 1.0
        for value in expected:
            equity *= 1 + value
        self.assertAlmostEqual(result["analysis"]["metrics"]["total_return"], equity - 1,
                               places=12)
        self.assertAlmostEqual(result["analysis"]["metrics"]["max_drawdown"], -0.00015,
                               places=12)
        self.assertEqual(result["analysis"]["metrics"]["benchmark"]["side_aware"]["kind"],
                         "GROSS_TIMES_EQUAL_WEIGHT_UNIVERSE")

    # -- terminal return ------------------------------------------------------

    def _terminal_panel(self, terminal=True, name="terminal.csv"):
        days = _dates(4)
        rows = []
        for index, when in enumerate(days):
            rows.append({"date": when, "entity": "A", "price": 100, "signal": 2})
            rows.append({"date": when, "entity": "B", "price": 100, "signal": 1})
            if index <= 1:
                rows.append({"date": when, "entity": "C", "price": 100, "signal": 3,
                             "terminal_return": -0.35 if (terminal and index == 1) else None})
        columns = ["date", "entity", "price", "signal"]
        if terminal:
            columns.append("terminal_return")
        return write_csv(self.root, name, columns, rows)

    def test_terminal_return_flows_into_the_portfolio(self):
        sha = self._terminal_panel(True)
        spec = make_spec(self.root, sha,
                         dataset={"path": "terminal.csv", "format": "CSV", "sha256": sha},
                         variables={"date": "date", "entity": "entity", "price": "price",
                                    "signal": "signal", "terminal_return": "terminal_return"},
                         sample={"start": None, "end": None, "min_entities": 2, "min_dates": 3},
                         portfolio={"side": "LONG_ONLY", "quantile": 1 / 3, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
                         costs={"commission_bps": 0.0, "slippage_bps": 0.0,
                                "short_borrow_bps_per_year": 0.0})
        result, _ = run(self.root, spec)
        daily = result["analysis"]["daily_returns"]
        # d0 -> d1 is a normal zero return; d1 -> d2 is the delisting period.
        self.assertEqual(daily[0]["return"], 0.0)
        self.assertAlmostEqual(daily[1]["return"], -0.35, places=12)
        exits = result["analysis"]["metrics"]["terminal_exits"]
        self.assertEqual(len(exits), 1)
        self.assertEqual(exits[0]["entity"], "C")
        self.assertAlmostEqual(exits[0]["return"], -0.35, places=12)

    def test_handoff_keeps_a_held_asset_terminal_return(self):
        """A predicted delisting name is held through its declared terminal return."""
        from src.research.lab_v1 import handoff as H
        days = _dates(5)
        rows = []
        for index, when in enumerate(days):
            rows.append({"date": when, "entity": "A", "price": 100, "signal": 2})
            rows.append({"date": when, "entity": "B", "price": 100, "signal": 1})
            if index <= 1:
                rows.append({"date": when, "entity": "C", "price": 100, "signal": 3,
                             "terminal_return": -0.35 if index == 1 else None})
        market = self.root / "market.csv"
        market.write_text("\n".join(
            ["date,entity,price,signal,terminal_return"] +
            [f"{row['date']},{row['entity']},{row['price']},{row['signal']},"
             f"{'' if row.get('terminal_return') is None else row['terminal_return']}"
             for row in rows]) + "\n", encoding="utf-8")
        template = make_spec(
            self.root, "0" * 64,
            variables={"date": "date", "entity": "entity", "price": "price",
                       "signal": "signal", "terminal_return": "terminal_return"},
            sample={"start": None, "end": None, "min_entities": 2, "min_dates": 3},
            portfolio={"side": "LONG_ONLY", "quantile": 1 / 3, "gross": 1.0,
                       "rebalance_days": 1, "weighting": "EQUAL",
                       "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
            costs={"commission_bps": 0.0, "slippage_bps": 0.0,
                   "short_borrow_bps_per_year": 0.0})
        predictions = {"analysis": {"predictions": [
            {"date": days[0], "entity": "A", "prediction": 2.0},
            {"date": days[0], "entity": "B", "prediction": 1.0},
            {"date": days[0], "entity": "C", "prediction": 3.0}]}}
        handoff_dir = self.root / "handoff"
        handoff_dir.mkdir()
        spec, path, handoff_rows = H.build(predictions, market, template, handoff_dir)
        self.assertTrue(any(row[1] == "C" and row[-1] == "-0.35" for row in handoff_rows))
        result, _ = run(self.root, spec, "terminal-handoff")
        exits = result["analysis"]["metrics"]["terminal_exits"]
        self.assertEqual([item["entity"] for item in exits], ["C"])
        self.assertAlmostEqual(exits[0]["return"], -0.35, places=12)

    def test_missing_terminal_return_is_refused(self):
        sha = self._terminal_panel(False, "no_terminal.csv")
        spec = make_spec(self.root, sha,
                         dataset={"path": "no_terminal.csv", "format": "CSV", "sha256": sha},
                         sample={"start": None, "end": None, "min_entities": 2, "min_dates": 3},
                         portfolio={"side": "LONG_ONLY", "quantile": 1 / 3, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"})
        with self.assertRaisesRegex(C.TemperError, "UNDECLARED_TERMINAL_RETURN"):
            run(self.root, spec)

    # -- return basis ---------------------------------------------------------

    def test_total_return_requires_an_adjusted_column(self):
        sha = self._reference_panel()
        spec = make_spec(self.root, sha, return_basis="TOTAL_RETURN")
        with self.assertRaisesRegex(C.TemperError, "RETURN_BASIS"):
            run(self.root, spec)

    def test_total_return_uses_adjusted_price_and_distribution(self):
        days = _dates(4)
        rows = []
        for index, when in enumerate(days):
            rows.append({"date": when, "entity": "A", "price": 200.0 / (2 ** index),
                         "price_adjusted": 100, "distribution": 1.0 if index else 0.0,
                         "signal": 3})
            rows.append({"date": when, "entity": "B", "price": 200.0 / (2 ** index),
                         "price_adjusted": 100, "distribution": 1.0 if index else 0.0,
                         "signal": 2})
        sha = write_csv(self.root, "total.csv",
                        ["date", "entity", "price", "price_adjusted", "distribution", "signal"],
                        rows)
        spec = make_spec(self.root, sha,
                         dataset={"path": "total.csv", "format": "CSV", "sha256": sha},
                         variables={"date": "date", "entity": "entity", "price": "price",
                                    "signal": "signal", "price_adjusted": "price_adjusted",
                                    "distribution": "distribution"},
                         return_basis="TOTAL_RETURN",
                         sample={"start": None, "end": None, "min_entities": 2, "min_dates": 3},
                         portfolio={"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
                         costs={"commission_bps": 0.0, "slippage_bps": 0.0,
                                "short_borrow_bps_per_year": 0.0})
        result, _ = run(self.root, spec)
        # Raw prices halve; the adjusted price plus the distribution returns 1%.
        self.assertAlmostEqual(result["analysis"]["daily_returns"][0]["return"], 0.01, places=12)
        self.assertEqual(result["analysis"]["metrics"]["return_basis"], "TOTAL_RETURN")

    # -- costs, stress and eligibility ---------------------------------------

    def _flat_panel(self):
        days = _dates(5)
        rows = []
        for when in days:
            for entity, signal in (("A", 4), ("B", 3), ("C", 2), ("D", 1)):
                rows.append({"date": when, "entity": entity, "price": 100, "signal": signal})
        return write_csv(self.root, "flat.csv", ["date", "entity", "price", "signal"], rows)

    def test_per_side_cost_basis_doubles_the_charge(self):
        sha = self._flat_panel()
        spec = make_spec(self.root, sha,
                         dataset={"path": "flat.csv", "format": "CSV", "sha256": sha},
                         sample={"start": None, "end": None, "min_entities": 4, "min_dates": 3},
                         portfolio={"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
                         costs={"commission_bps": 5.0, "slippage_bps": 5.0,
                                "short_borrow_bps_per_year": 0.0})
        combined, _ = run(self.root, spec, "combined")
        spec["costs"] = {**spec["costs"], "cost_basis": "PER_SIDE"}
        per_side, _ = run(self.root, spec, "per_side")
        left = combined["analysis"]["daily_cost_returns"][0]["return"]
        right = per_side["analysis"]["daily_cost_returns"][0]["return"]
        self.assertAlmostEqual(left, 0.0005, places=12)
        self.assertAlmostEqual(right, 2 * left, places=12)
        self.assertEqual(per_side["analysis"]["metrics"]["cost_basis"], "PER_SIDE")

    def _switching_panel(self, steps=13):
        days = _dates(steps)
        rows = []
        price = {"A": 100.0, "B": 100.0}
        for index, when in enumerate(days):
            if index:
                if index % 2 == 1:
                    price["A"] *= 1.05
                else:
                    price["B"] *= 1.05
            top = "A" if index % 2 == 0 else "B"
            for entity in ("A", "B"):
                rows.append({"date": when, "entity": entity,
                             "price": f"{price[entity]:.10f}",
                             "signal": 2 if entity == top else 1})
        return write_csv(self.root, "switch.csv", ["date", "entity", "price", "signal"], rows)

    def _switching_spec(self, sha, commission=150.0, slippage=150.0, lag=0):
        return make_spec(self.root, sha,
                         dataset={"path": "switch.csv", "format": "CSV", "sha256": sha},
                         sample={"start": None, "end": None, "min_entities": 2, "min_dates": 10},
                         execution={"signal_lag_dates": lag},
                         portfolio={"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
                         costs={"commission_bps": commission, "slippage_bps": slippage,
                                "short_borrow_bps_per_year": 0.0})

    def test_derived_stress_equals_a_real_rerun(self):
        sha = self._switching_panel()
        base_spec = self._switching_spec(sha)
        base, _ = run(self.root, base_spec, "base")
        base_analysis = base["analysis"]
        derived = base_analysis["metrics"]["cost_sensitivity"]["multipliers"]["2"]
        doubled = self._switching_spec(sha, commission=300.0, slippage=300.0)
        real, _ = run(self.root, doubled, "real2")
        self.assertAlmostEqual(derived, real["analysis"]["metrics"]["total_return"], places=12)
        gross = [row["return"] for row in base_analysis["daily_gross_returns"]]
        cost = [row["return"] for row in base_analysis["daily_cost_returns"]]
        net = [row["return"] for row in real["analysis"]["daily_returns"]]
        for index, value in enumerate(net):
            self.assertAlmostEqual(value, gross[index] - 2 * cost[index], places=12)

    def test_break_even_multiplier_zeroes_the_net_return(self):
        sha = self._switching_panel()
        base, _ = run(self.root, self._switching_spec(sha), "base")
        stress = base["analysis"]["metrics"]["cost_sensitivity"]
        multiplier = stress["break_even_multiplier"]
        self.assertIsNotNone(multiplier)
        self.assertGreater(multiplier, 1.0)
        at_break_even = self._switching_spec(
            sha, commission=150.0 * multiplier, slippage=150.0 * multiplier)
        result, _ = run(self.root, at_break_even, "break_even")
        self.assertLess(abs(result["analysis"]["metrics"]["total_return"]), 1e-9)

    def test_cost_sensitive_result_is_not_eligible(self):
        sha = self._switching_panel()
        result, _ = run(self.root, self._switching_spec(sha), "base")
        analysis = result["analysis"]
        self.assertGreater(analysis["metrics"]["total_return"], 0)
        self.assertTrue(analysis["metrics"]["cost_sensitivity"]["cost_sensitive"])
        self.assertFalse(analysis["metrics"]["selection_eligibility"]["eligible"])
        self.assertIn("COST_SENSITIVE",
                      analysis["metrics"]["selection_eligibility"]["reasons"])

    def test_financing_is_required_above_gross_one(self):
        sha = self._flat_panel()
        spec = make_spec(self.root, sha,
                         dataset={"path": "flat.csv", "format": "CSV", "sha256": sha},
                         execution={"signal_lag_dates": 1},
                         sample={"start": None, "end": None, "min_entities": 4, "min_dates": 3},
                         portfolio={"side": "LONG_ONLY", "quantile": 0.5, "gross": 1.5,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"})
        with self.assertRaisesRegex(C.TemperError, "FINANCING_BPS_REQUIRED"):
            run(self.root, spec)
        spec["costs"] = {**spec["costs"], "financing_bps_per_year": 500.0}
        result, _ = run(self.root, spec, "financed")
        self.assertGreater(result["analysis"]["daily_financing_returns"][0]["return"], 0)

    # -- metrics and timing ---------------------------------------------------

    def test_drawdown_includes_the_starting_nav(self):
        self.assertAlmostEqual(_drawdown([0.95, 0.97, 1.0]), -0.05, places=12)

    def _bounce_panel(self):
        days = _dates(8)
        a, b = [100.0], [100.0]
        for index in range(1, 8):
            step = 1.02 if index % 2 == 1 else 0.98
            a.append(a[-1] * step)
            b.append(b[-1] * (2 - step))
        rows = []
        for index, when in enumerate(days):
            for entity, series in (("A", a), ("B", b)):
                if index == 0:
                    signal = 0.0
                else:
                    signal = -(series[index] / series[index - 1] - 1)
                rows.append({"date": when, "entity": entity,
                             "price": f"{series[index]:.10f}",
                             "signal": f"{signal:.12f}"})
        return write_csv(self.root, "bounce.csv", ["date", "entity", "price", "signal"], rows)

    def _bounce_spec(self, sha, lag):
        return make_spec(self.root, sha,
                         dataset={"path": "bounce.csv", "format": "CSV", "sha256": sha},
                         execution={"signal_lag_dates": lag},
                         sample={"start": None, "end": None, "min_entities": 2, "min_dates": 5},
                         portfolio={"side": "LONG_SHORT", "quantile": 0.5, "gross": 1.0,
                                    "rebalance_days": 1, "weighting": "EQUAL",
                                    "volatility_lookback": None, "hold_mode": "FIXED_WEIGHTS"},
                         costs={"commission_bps": 0.0, "slippage_bps": 0.0,
                                "short_borrow_bps_per_year": 0.0})

    def test_same_close_lag_is_capped_and_lag_one_reverses_the_result(self):
        sha = self._bounce_panel()
        same_close, _ = run(self.root, self._bounce_spec(sha, 0), "lag0")
        lagged, _ = run(self.root, self._bounce_spec(sha, 1), "lag1")
        self.assertGreater(same_close["analysis"]["metrics"]["total_return"], 0)
        self.assertLess(lagged["analysis"]["metrics"]["total_return"], 0)
        self.assertEqual(same_close["classification"], "POSITIVE_SAME_CLOSE_UNCERTIFIED")
        self.assertTrue(same_close["analysis"]["metrics"]["execution"]["same_close_uncertified"])
        self.assertIn("SAME_CLOSE_UNCERTIFIED",
                      same_close["analysis"]["metrics"]["selection_eligibility"]["reasons"])
        self.assertEqual(lagged["analysis"]["metrics"]["execution"]["signal_lag_dates"], 1)
        self.assertEqual(lagged["analysis"]["metrics"]["benchmark"]["side_aware"]["kind"],
                         "ZERO_FOR_A_DOLLAR_NEUTRAL_BOOK")

    def test_a_v001_spec_keeps_the_legacy_convention(self):
        sha = self._reference_panel()
        spec = make_spec(self.root, sha,
                         sample={"start": None, "end": None, "min_entities": 4, "min_dates": 5})
        result, _ = run(self.root, spec)
        execution = result["analysis"]["metrics"]["execution"]
        self.assertFalse(execution["declared"])
        self.assertEqual(execution["signal_lag_dates"], 0)
        self.assertIn("EXECUTION_LAG_UNDECLARED",
                      result["analysis"]["metrics"]["selection_eligibility"]["reasons"])


if __name__ == "__main__":
    unittest.main()

"""Strict contracts for Battle strategy states, forecasts and observations.

Two rules shape every validator here. A frozen configuration is written once,
and a forecast is one member of a declared family. Neither rule is enforced by
good intent: the shapes refuse an unknown field, an unresolved value, a weight
that disagrees with its own portfolio rule and a family larger than declared.
"""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.research.spec import canonical, digest
from . import (FORECAST_SCHEMA, FORECAST_SCHEMA_V2, STRATEGY_SCHEMA,
               PAPER_PANEL_SCHEMA)

STRATEGY_ID = re.compile(r"BTS-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
FORECAST_ID = re.compile(r"BTL-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
FAMILY_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}")
ENTITY = re.compile(r"[^\s,]{1,120}")
HEX = re.compile(r"[0-9a-f]{64}")
TERM = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,79}")

FIXTURES = {"SYNTHETIC", "RETROSPECTIVE", "LIVE"}
REPRESENTATIONS = {"POINT", "QUANTILES", "NORMAL", "DIRECTION", "RANKING",
                   "PORTFOLIO_RETURN", "STRATEGY_RETURN"}
STRATEGY_REPRESENTATIONS = {"PORTFOLIO_RETURN", "STRATEGY_RETURN"}
SUBJECT_KINDS = {"ENTITY", "PORTFOLIO", "STRATEGY", "FACTOR", "MARKET"}
FAMILY_KINDS = {"PREREGISTERED", "EXPLORATORY"}
WEIGHTINGS = {"EQUAL", "INVERSE_VOLATILITY", "RISK_PARITY"}
UNIT_POLICIES = {"SIMPLE_RETURN", "LOG_RETURN", "EXCESS_RETURN"}
EVIDENTIAL = {"SYNTHETIC": "SYNTHETIC_ONLY", "RETROSPECTIVE": "RETROSPECTIVE_UNVERIFIED",
              "LIVE": "LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED"}


class BattleError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise BattleError(message)


def text(value, where, *, limit=4000):
    need(isinstance(value, str) and value.strip() and len(value) <= limit, f"{where}: text required")
    need(value.strip().upper() not in {"UNKNOWN", "TBD", "N/A", "NONE"}, f"{where}: unresolved value refused")
    return value.strip()


def optional_text(value, where, *, limit=4000):
    if value is None:
        return None
    return text(value, where, limit=limit)


def exact(value, keys, where):
    need(isinstance(value, dict), f"{where}: object required")
    missing, extra = set(keys) - set(value), set(value) - set(keys)
    need(not missing, f"{where}: missing {sorted(missing)}")
    need(not extra, f"{where}: unknown fields {sorted(extra)}")
    return value


def number(value, where, *, low=None, high=None):
    need(type(value) in (int, float) and not isinstance(value, bool), f"{where}: number required")
    need(math.isfinite(float(value)), f"{where}: finite number required")
    if low is not None:
        need(float(value) >= low, f"{where}: must be >= {low}")
    if high is not None:
        need(float(value) <= high, f"{where}: must be <= {high}")
    return float(value)


def integer(value, where, *, low=None, high=None):
    need(type(value) is int, f"{where}: integer required")
    if low is not None:
        need(value >= low, f"{where}: must be >= {low}")
    if high is not None:
        need(value <= high, f"{where}: must be <= {high}")
    return value


def iso_date(value, where):
    need(isinstance(value, str), f"{where}: ISO date required")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise BattleError(f"{where}: ISO date required") from error


def moment(value, where):
    need(isinstance(value, str), f"{where}: ISO timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise BattleError(f"{where}: ISO timestamp required") from error
    need(parsed.tzinfo is not None, f"{where}: timezone required")
    return parsed


def hex_digest(value, where):
    need(isinstance(value, str) and HEX.fullmatch(value), f"{where}: SHA-256 required")
    return value


def entity_name(value, where):
    need(isinstance(value, str) and ENTITY.fullmatch(value.strip()), f"{where}: entity name required")
    return value.strip()


def _unique_names(values, where, *, low, high):
    need(isinstance(values, list) and low <= len(values) <= high, f"{where}: list required")
    out = [entity_name(value, where) for value in values]
    need(len(set(out)) == len(out), f"{where}: duplicate entity")
    return out


def _weights(value, universe, where):
    need(isinstance(value, dict) and value, f"{where}: object required")
    weights = {entity_name(key, where): number(item, where) for key, item in value.items()}
    need(set(weights) <= set(universe), f"{where}: entity outside the frozen universe")
    return weights


def _signal_vector(value, universe, where):
    need(isinstance(value, dict), f"{where}: object required")
    out = {entity_name(key, where): number(item, where) for key, item in value.items()}
    need(set(out) == set(universe), f"{where}: must cover the frozen universe exactly")
    return out


def strategy_hash(strategy):
    """Path-independent identity of a frozen configuration.

    The freeze clock and free-text notes are excluded, so the same declared
    configuration always hashes the same and a real change always hashes
    differently. Weights are bound through ``state.state_sha256``.
    """
    need(isinstance(strategy, dict), "STRATEGY: object required")
    return digest({key: value for key, value in strategy.items()
                   if key not in {"frozen_at_utc", "notes"}})


def _state_sha256(state):
    return digest({key: value for key, value in state.items() if key != "state_sha256"})


def _validate_model(value):
    model = exact(value, {"name", "version", "params", "target", "training_window", "retrain"}, "MODEL")
    text(model["name"], "MODEL_NAME", limit=200)
    text(model["version"], "MODEL_VERSION", limit=200)
    need(isinstance(model["params"], dict) and len(model["params"]) <= 64, "MODEL_PARAMS")
    for key, item in model["params"].items():
        need(isinstance(key, str) and TERM.fullmatch(key), "MODEL_PARAM_NAME")
        need(type(item) in (int, float, str, bool) and not (type(item) in (int, float) and not math.isfinite(float(item))),
             f"MODEL_PARAM:{key}")
    text(model["target"], "MODEL_TARGET")
    window = exact(model["training_window"], {"start", "end", "rows"}, "TRAINING_WINDOW")
    start, end = iso_date(window["start"], "TRAINING_START"), iso_date(window["end"], "TRAINING_END")
    need(start <= end, "TRAINING_WINDOW_ORDER")
    integer(window["rows"], "TRAINING_ROWS", low=10)
    retrain = exact(model["retrain"], {"policy", "cadence_days", "window_days"}, "RETRAIN")
    need(retrain["policy"] in {"NONE", "SCHEDULE"}, "RETRAIN_POLICY")
    integer(retrain["window_days"], "RETRAIN_WINDOW", low=1, high=3650)
    if retrain["policy"] == "NONE":
        need(retrain["cadence_days"] is None, "RETRAIN_CADENCE")
    else:
        integer(retrain["cadence_days"], "RETRAIN_CADENCE", low=1, high=3650)
    return model


def _validate_features(value):
    need(isinstance(value, list) and 1 <= len(value) <= 50, "FEATURES")
    names = set()
    for index, item in enumerate(value):
        feature = exact(item, {"name", "definition", "transform", "lag_days"}, f"FEATURE_{index}")
        name = text(feature["name"], f"FEATURE_{index}_NAME", limit=120)
        need(name not in names, f"FEATURE_{index}_DUPLICATE")
        names.add(name)
        text(feature["definition"], f"FEATURE_{index}_DEFINITION", limit=2000)
        need(feature["transform"] in {"NONE", "ZSCORE", "RANK", "LOG", "DIFF"}, f"FEATURE_{index}_TRANSFORM")
        integer(feature["lag_days"], f"FEATURE_{index}_LAG", low=0, high=252)
    return value


def _validate_portfolio(value):
    portfolio = dict(value)
    if "volatility_lookback" not in portfolio:
        portfolio["volatility_lookback"] = None
    # ``hold_mode`` is declared by the campaign Temper spec. The paper engine
    # already carries positions between rebalances and measures turnover against
    # the weights actually held, so a strategy that expects fixed weights cannot
    # be valued honestly here. The field is recorded, and only DRIFT is accepted.
    allowed = {"side", "quantile", "gross", "weighting", "volatility_lookback",
               "rebalance_days"}
    if "hold_mode" in portfolio:
        # Declared by the campaign Temper spec. The paper engine already carries
        # positions between rebalances, so only DRIFT can be valued honestly here.
        need(portfolio["hold_mode"] == "DRIFT", "BATTLE_HOLD_MODE_DRIFT_ONLY")
        allowed = allowed | {"hold_mode"}
    exact(portfolio, allowed, "PORTFOLIO")
    need(portfolio["side"] in {"LONG_SHORT", "LONG_ONLY"}, "SIDE")
    number(portfolio["quantile"], "QUANTILE", low=0.01, high=0.5)
    number(portfolio["gross"], "GROSS", low=0.01, high=3.0)
    need(portfolio["weighting"] in WEIGHTINGS, "WEIGHTING")
    integer(portfolio["rebalance_days"], "REBALANCE_DAYS", low=1, high=21)
    if portfolio["weighting"] == "EQUAL":
        need(portfolio["volatility_lookback"] is None, "VOLATILITY_LOOKBACK_NOT_USED")
    else:
        integer(portfolio["volatility_lookback"], "VOLATILITY_LOOKBACK", low=10, high=252)
        need(portfolio["weighting"] != "RISK_PARITY" or portfolio["side"] == "LONG_ONLY",
             "RISK_PARITY_LONG_ONLY")
    return portfolio


def _validate_costs(value):
    costs = exact(value, {"commission_bps", "slippage_bps", "short_borrow_bps_per_year"}, "COSTS")
    number(costs["commission_bps"], "COMMISSION_BPS", low=0, high=1000)
    number(costs["slippage_bps"], "SLIPPAGE_BPS", low=0, high=1000)
    number(costs["short_borrow_bps_per_year"], "BORROW_BPS", low=0, high=100000)
    return costs


def _validate_review(value):
    review = exact(value, {"looks", "alpha", "metric", "min_observations", "max_observations",
                           "stop_rule", "spending", "expectation"}, "REVIEW")
    looks = review["looks"]
    need(isinstance(looks, list) and 1 <= len(looks) <= 10, "REVIEW_LOOKS")
    fractions = [number(item, "REVIEW_LOOK", low=1e-9, high=1.0) for item in looks]
    need(all(right > left for left, right in zip(fractions, fractions[1:])), "REVIEW_LOOK_ORDER")
    need(abs(fractions[-1] - 1.0) <= 1e-12, "REVIEW_LAST_LOOK")
    number(review["alpha"], "REVIEW_ALPHA", low=1e-6, high=0.5)
    need(review["metric"] == "MEAN_NET_RETURN_VS_EXPECTATION", "REVIEW_METRIC")
    integer(review["min_observations"], "REVIEW_MIN_OBSERVATIONS", low=2, high=100000)
    integer(review["max_observations"], "REVIEW_MAX_OBSERVATIONS", low=review["min_observations"],
            high=100000)
    need(review["stop_rule"] in {"REVIEW_ONLY", "STOP_ACCRUAL"}, "REVIEW_STOP_RULE")
    need(review["spending"] in {"OBRIEN_FLEMING", "POCOCK"}, "REVIEW_SPENDING")
    expectation = exact(review["expectation"], {"mean_daily", "sd_daily", "source"}, "EXPECTATION")
    expected = number(expectation["mean_daily"], "EXPECTATION_MEAN")
    number(expectation["sd_daily"], "EXPECTATION_SD", low=1e-9)
    need(expectation["source"] in {"HISTORICAL_CONFIRMATION", "HISTORICAL_SELECTION", "DECLARED_ZERO"},
         "EXPECTATION_SOURCE")
    if expectation["source"] == "DECLARED_ZERO":
        need(abs(expected) <= 1e-15, "EXPECTATION_ZERO_MISMATCH")
    return review


def validate_strategy(value, *, check_clock=True):
    exact(value, {"schema", "strategy_id", "fixture", "hypothesis_id", "experiment_id",
                  "confirmation_result_sha256", "frozen_at_utc", "as_of", "supersedes",
                  "revision_reason", "model", "features", "measurement", "signal", "portfolio",
                  "costs", "execution", "horizon", "uncertainty", "benchmark", "state", "review",
                  "notes", "authorises"}, "STRATEGY")
    need(value["schema"] == STRATEGY_SCHEMA, "STRATEGY_SCHEMA")
    need(isinstance(value["strategy_id"], str) and STRATEGY_ID.fullmatch(value["strategy_id"]),
         "STRATEGY_ID")
    need(value["fixture"] in FIXTURES, "STRATEGY_FIXTURE")
    text(value["hypothesis_id"], "HYPOTHESIS_ID", limit=200)
    text(value["experiment_id"], "EXPERIMENT_ID", limit=200)
    confirmation = value["confirmation_result_sha256"]
    need(confirmation is None or isinstance(confirmation, str) and HEX.fullmatch(confirmation),
         "CONFIRMATION_RESULT_SHA256")
    if value["fixture"] == "LIVE":
        need(confirmation is not None, "LIVE_STRATEGY_NEEDS_CONFIRMATION")
    frozen = moment(value["frozen_at_utc"], "FROZEN_AT")
    as_of = iso_date(value["as_of"], "AS_OF")
    # A live state must be frozen on its decision date. A synthetic or
    # retrospective state is a reconstruction: it may be frozen later, and the
    # export reports the lag, but it can never become live evidence by that lag.
    need(frozen.date() <= as_of or value["fixture"] != "LIVE", "FROZEN_AFTER_AS_OF")
    if check_clock and value["fixture"] == "LIVE":
        now = datetime.now(timezone.utc)
        need(abs((now - frozen).total_seconds()) <= 2 * 86400, "LIVE_STRATEGY_NOT_CURRENT")
        need(frozen.date() == as_of, "LIVE_STRATEGY_MUST_BE_FROZEN_ON_AS_OF")
    supersedes = value["supersedes"]
    need(supersedes is None or isinstance(supersedes, str) and HEX.fullmatch(supersedes),
         "SUPERSEDES")
    if supersedes is None:
        need(value["revision_reason"] is None, "REVISION_REASON_WITHOUT_SUPERSEDES")
    else:
        text(value["revision_reason"], "REVISION_REASON", limit=1000)
    _validate_model(value["model"])
    _validate_features(value["features"])
    measurement = exact(value["measurement"], {"dataset_sha256", "dataset_rows", "frequency",
                                               "entity_id", "target_definition", "units"},
                        "MEASUREMENT")
    hex_digest(measurement["dataset_sha256"], "MEASUREMENT_DATASET_SHA256")
    integer(measurement["dataset_rows"], "MEASUREMENT_DATASET_ROWS", low=10)
    need(measurement["frequency"] in {"DAILY", "WEEKLY", "MONTHLY"}, "MEASUREMENT_FREQUENCY")
    entity_name(measurement["entity_id"], "MEASUREMENT_ENTITY_ID")
    text(measurement["target_definition"], "MEASUREMENT_TARGET", limit=2000)
    need(measurement["units"] in UNIT_POLICIES, "MEASUREMENT_UNITS")
    signal = exact(value["signal"], {"name", "construction", "direction", "standardisation"}, "SIGNAL")
    text(signal["name"], "SIGNAL_NAME", limit=200)
    text(signal["construction"], "SIGNAL_CONSTRUCTION", limit=2000)
    need(signal["direction"] in {"POSITIVE", "NEGATIVE"}, "SIGNAL_DIRECTION")
    need(signal["standardisation"] in {"NONE", "CROSS_SECTIONAL_ZSCORE", "CROSS_SECTIONAL_RANK"},
         "SIGNAL_STANDARDISATION")
    portfolio = _validate_portfolio(value["portfolio"])
    costs = _validate_costs(value["costs"])
    execution = dict(value["execution"])
    if "max_adv_fraction" not in execution:
        execution["max_adv_fraction"] = None
    exact(execution, {"decision_time", "trade_time", "price_field", "fill_model",
                      "missing_price_policy", "max_adv_fraction", "paper_notional"}, "EXECUTION")
    need(execution["decision_time"] in {"PREVIOUS_CLOSE", "SAME_CLOSE"}, "EXECUTION_DECISION")
    need(execution["trade_time"] in {"NEXT_CLOSE", "NEXT_OPEN"}, "EXECUTION_TRADE")
    need(execution["price_field"] == "close", "EXECUTION_PRICE_FIELD")
    need(execution["fill_model"] in {"CLOSE", "CLOSE_WITH_DECLARED_SLIPPAGE"}, "EXECUTION_FILL_MODEL")
    need(execution["missing_price_policy"] == "REFUSE", "EXECUTION_MISSING_PRICE_POLICY")
    if execution["max_adv_fraction"] is not None:
        number(execution["max_adv_fraction"], "MAX_ADV_FRACTION", low=1e-6, high=1.0)
    # The paper account needs one declared size to compare a trade with an ADV
    # in currency units. It sizes the liquidity check only; it is not capital.
    number(execution["paper_notional"], "PAPER_NOTIONAL", low=1.0, high=1e15)
    horizon = exact(value["horizon"], {"unit", "length"}, "HORIZON")
    need(horizon["unit"] == "TRADING_DAYS", "HORIZON_UNIT")
    integer(horizon["length"], "HORIZON_LENGTH", low=1, high=2520)
    uncertainty = exact(value["uncertainty"], {"method", "level"}, "UNCERTAINTY")
    need(uncertainty["method"] in {"HISTORICAL_RESIDUAL_QUANTILES", "NORMAL_APPROXIMATION", "NONE"},
         "UNCERTAINTY_METHOD")
    if uncertainty["method"] == "NONE":
        need(uncertainty["level"] is None, "UNCERTAINTY_LEVEL")
    else:
        number(uncertainty["level"], "UNCERTAINTY_LEVEL", low=0.5, high=0.999)
    benchmark = exact(value["benchmark"], {"name", "construction", "universe"}, "BENCHMARK")
    text(benchmark["name"], "BENCHMARK_NAME", limit=200)
    need(benchmark["construction"] in {"EQUAL_WEIGHT_UNIVERSE", "EQUAL_WEIGHT_LONG_ONLY"},
         "BENCHMARK_CONSTRUCTION")
    state = exact(value["state"], {"as_of", "universe", "weights", "signal_vector", "adv",
                                   "state_sha256"}, "STATE")
    need(iso_date(state["as_of"], "STATE_AS_OF") == as_of, "STATE_AS_OF_MISMATCH")
    universe = _unique_names(state["universe"], "STATE_UNIVERSE", low=2, high=500)
    weights = _weights(state["weights"], universe, "STATE_WEIGHTS")
    _signal_vector(state["signal_vector"], universe, "STATE_SIGNAL_VECTOR")
    adv = state["adv"]
    if adv is not None:
        need(isinstance(adv, dict), "STATE_ADV")
        adv = {entity_name(key, "STATE_ADV"): number(item, "STATE_ADV", low=0) for key, item in adv.items()}
        need(set(adv) == set(weights), "STATE_ADV_COVERAGE")
    hex_digest(state["state_sha256"], "STATE_SHA256")
    need(_state_sha256(state) == state["state_sha256"], "STATE_CHANGED")
    exhaust = sum(abs(weight) for weight in weights.values())
    need(abs(exhaust - portfolio["gross"]) <= 1e-6, "STATE_GROSS_MISMATCH")
    if portfolio["weighting"] == "EQUAL":
        magnitudes = {round(abs(weight), 9) for weight in weights.values()}
        need(len(magnitudes) == 1, "STATE_EQUAL_WEIGHTS")
        long_leg = sum(weight for weight in weights.values() if weight > 0)
        short_leg = sum(weight for weight in weights.values() if weight < 0)
        if portfolio["side"] == "LONG_ONLY":
            need(short_leg == 0, "STATE_LONG_ONLY_SIGN")
            need(abs(long_leg - portfolio["gross"]) <= 1e-6, "STATE_GROSS_MISMATCH")
        else:
            need(long_leg > 0 and short_leg < 0, "STATE_LONG_SHORT_SIGNS")
            need(abs(long_leg - portfolio["gross"] / 2) <= 1e-6, "STATE_LONG_LEG_MISMATCH")
            need(abs(short_leg + portfolio["gross"] / 2) <= 1e-6, "STATE_SHORT_LEG_MISMATCH")
            need(len([w for w in weights.values() if w > 0]) == len([w for w in weights.values() if w < 0]),
                 "STATE_LEG_BALANCE")
    else:
        need(all(abs(weight) <= portfolio["gross"] + 1e-9 for weight in weights.values()),
             "STATE_WEIGHT_ABOVE_GROSS")
    # The side declaration binds every weighting, not only EQUAL.
    if portfolio["side"] == "LONG_ONLY":
        need(all(weight >= 0 for weight in weights.values()), "STATE_LONG_ONLY_SIGN")
    else:
        need(any(weight > 0 for weight in weights.values())
             and any(weight < 0 for weight in weights.values()), "STATE_LONG_SHORT_SIGNS")
    benchmark_universe = _unique_names(benchmark["universe"], "BENCHMARK_UNIVERSE", low=2, high=500)
    need(set(benchmark_universe) <= set(universe), "BENCHMARK_UNIVERSE_OUTSIDE_STATE")
    _validate_review(value["review"])
    optional_text(value["notes"], "STRATEGY_NOTES", limit=4000)
    need(value["authorises"] == [], "STRATEGY_AUTHORISES")
    return value


def _validate_quantiles(value):
    need(isinstance(value, list) and 3 <= len(value) <= 199, "QUANTILES")
    levels, values = [], []
    for index, item in enumerate(value):
        entry = exact(item, {"level", "value"}, f"QUANTILE_{index}")
        level = number(entry["level"], f"QUANTILE_{index}_LEVEL", low=1e-9, high=1 - 1e-9)
        values.append(number(entry["value"], f"QUANTILE_{index}_VALUE"))
        levels.append(level)
    need(all(right > left for left, right in zip(levels, levels[1:])), "QUANTILE_LEVEL_ORDER")
    need(all(right >= left - 1e-12 for left, right in zip(values, values[1:])), "QUANTILE_VALUE_ORDER")
    return value


def _validate_family(value):
    need(value["family_kind"] in FAMILY_KINDS, "FAMILY_KIND")
    integer(value["family_size"], "FAMILY_SIZE", low=1, high=1000)


def validate_forecast_v2(value, *, check_clock=True):
    exact(value, {"schema", "forecast_id", "family_id", "family_kind", "family_size", "fixture",
                  "subject", "subject_kind", "representation", "strategy_state_hash",
                  "frozen_at_utc", "as_of", "horizon_end", "horizon_days", "point", "quantiles",
                  "normal", "direction", "ranking", "source_sha256", "notes", "authorises"},
          "FORECAST_V2")
    need(value["schema"] == FORECAST_SCHEMA_V2, "FORECAST_SCHEMA")
    need(isinstance(value["forecast_id"], str) and FORECAST_ID.fullmatch(value["forecast_id"]),
         "FORECAST_ID")
    need(isinstance(value["family_id"], str) and FAMILY_ID.fullmatch(value["family_id"]), "FAMILY_ID")
    _validate_family(value)
    need(value["fixture"] in FIXTURES, "FIXTURE")
    text(value["subject"], "SUBJECT", limit=500)
    need(value["subject_kind"] in SUBJECT_KINDS, "SUBJECT_KIND")
    need(value["representation"] in REPRESENTATIONS, "REPRESENTATION")
    strategy_hash_value = value["strategy_state_hash"]
    need(strategy_hash_value is None or isinstance(strategy_hash_value, str) and HEX.fullmatch(strategy_hash_value),
         "STRATEGY_STATE_HASH")
    if value["representation"] in STRATEGY_REPRESENTATIONS:
        need(strategy_hash_value is not None, "STRATEGY_FORECAST_NEEDS_STATE")
    frozen = moment(value["frozen_at_utc"], "FROZEN_AT")
    as_of = iso_date(value["as_of"], "AS_OF")
    horizon_end = iso_date(value["horizon_end"], "HORIZON_END")
    need(frozen.date() <= as_of, "FROZEN_AFTER_AS_OF")
    need(as_of < horizon_end, "HORIZON_BEFORE_AS_OF")
    integer(value["horizon_days"], "HORIZON_DAYS", low=1, high=2520)
    if check_clock and value["fixture"] == "LIVE":
        now = datetime.now(timezone.utc)
        need(abs((now - frozen).total_seconds()) <= 2 * 86400, "LIVE_FORECAST_NOT_CURRENT")
        need(frozen.date() == as_of, "LIVE_FORECAST_MUST_BE_FROZEN_ON_AS_OF")
    representation = value["representation"]
    point, quantiles = value["point"], value["quantiles"]
    normal, direction, ranking = value["normal"], value["direction"], value["ranking"]
    for name, item in (("QUANTILES", quantiles), ("NORMAL", normal), ("DIRECTION", direction),
                       ("RANKING", ranking)):
        if name != representation:
            need(item is None, f"{name}_NOT_USED_BY_{representation}")
    if point is not None:
        number(point, "POINT")
    if quantiles is not None:
        _validate_quantiles(quantiles)
    if normal is not None:
        entry = exact(normal, {"mean", "sd"}, "NORMAL")
        number(entry["mean"], "NORMAL_MEAN")
        number(entry["sd"], "NORMAL_SD", low=1e-12)
    if direction is not None:
        entry = exact(direction, {"probability", "threshold"}, "DIRECTION")
        number(entry["probability"], "DIRECTION_PROBABILITY", low=1e-9, high=1 - 1e-9)
        number(entry["threshold"], "DIRECTION_THRESHOLD")
    if ranking is not None:
        need(isinstance(ranking, list) and 2 <= len(ranking) <= 1000, "RANKING")
        names = set()
        for index, item in enumerate(ranking):
            entry = exact(item, {"entity", "score"}, f"RANKING_{index}")
            name = entity_name(entry["entity"], f"RANKING_{index}_ENTITY")
            need(name not in names, f"RANKING_{index}_DUPLICATE")
            names.add(name)
            number(entry["score"], f"RANKING_{index}_SCORE")
    distribution = any(item is not None for item in (quantiles, normal, direction, ranking))
    if representation == "POINT":
        need(point is not None, "POINT_REQUIRED")
        need(not distribution, "POINT_DISTRIBUTION")
    elif representation == "DIRECTION":
        need(direction is not None, "DIRECTION_REQUIRED")
    elif representation == "RANKING":
        need(ranking is not None, "RANKING_REQUIRED")
    elif representation == "QUANTILES":
        need(quantiles is not None, "QUANTILES_REQUIRED")
        need(normal is None and direction is None and ranking is None, "QUANTILES_CONFLICT")
    elif representation == "NORMAL":
        need(normal is not None, "NORMAL_REQUIRED")
        need(quantiles is None and direction is None and ranking is None, "NORMAL_CONFLICT")
    else:
        need(point is not None, "STRATEGY_RETURN_POINT_REQUIRED")
        need(direction is None and ranking is None, "STRATEGY_RETURN_CONFLICT")
        need(quantiles is None or normal is None, "STRATEGY_RETURN_DISTRIBUTION_CONFLICT")
    hex_digest(value["source_sha256"], "SOURCE_HASH")
    optional_text(value["notes"], "NOTES", limit=4000)
    need(value["authorises"] == [], "AUTHORISES")
    return value


def validate_forecast_v1(value, *, check_clock=True):
    """The V001 scalar forecast. Kept exact so old ledgers replay unchanged."""
    exact(value, {"schema", "forecast_id", "fixture", "subject", "frozen_at_utc", "as_of",
                  "horizon_end", "forecast", "source_sha256", "notes", "authorises"}, "FORECAST")
    need(value["schema"] == FORECAST_SCHEMA, "FORECAST_SCHEMA")
    need(value["fixture"] in FIXTURES, "FIXTURE")
    need(isinstance(value["forecast_id"], str) and FORECAST_ID.fullmatch(value["forecast_id"]),
         "FORECAST_ID")
    text(value["subject"], "SUBJECT")
    frozen = moment(value["frozen_at_utc"], "FROZEN_AT")
    as_of = iso_date(value["as_of"], "AS_OF")
    horizon = iso_date(value["horizon_end"], "HORIZON_END")
    need(frozen.date() <= as_of, "FROZEN_AFTER_AS_OF")
    if check_clock and value["fixture"] == "LIVE":
        need(frozen.date() == as_of, "LIVE_FORECAST_MUST_BE_FROZEN_ON_AS_OF")
        now = datetime.now(timezone.utc)
        need(abs((now - frozen).total_seconds()) <= 2 * 86400, "LIVE_FORECAST_NOT_CURRENT")
    need(as_of <= horizon, "HORIZON_BEFORE_AS_OF")
    number(value["forecast"], "FORECAST")
    hex_digest(value["source_sha256"], "SOURCE_HASH")
    optional_text(value["notes"], "NOTES", limit=4000)
    need(value["authorises"] == [], "AUTHORISES")
    return value


def forecast_representation(forecast):
    if forecast.get("schema") == FORECAST_SCHEMA_V2:
        return forecast["representation"]
    return "POINT"


def forecast_family_key(forecast):
    """The fields every member of one declared family must share.

    A quantile family also shares one probability grid. A second grid inside
    one family would make the family's CRPS values incomparable while the
    family still reported a single best-minus-mean gap.
    """
    # S10-F03: two strategy states must never share a family. The frozen state
    # hash is part of the family key even when the subject is entity-level
    # (``None`` on both sides is equal).
    key = [forecast["fixture"], forecast["subject"], forecast["subject_kind"],
           forecast["horizon_days"], forecast.get("strategy_state_hash")]
    if forecast.get("representation") == "QUANTILES" and forecast.get("quantiles"):
        key.append([round(float(item["level"]), 12) for item in forecast["quantiles"]])
    else:
        key.append(None)
    return key


def validate_observation(record):
    """Validate one observation payload. A V001 record has no status field."""
    keys = {"kind", "forecast_id", "observed_at_utc", "source_sha256"}
    if "status" in record:
        keys |= {"status", "realized", "realized_map", "reason"}
        status = record["status"]
        need(status in {"OBSERVED", "MISSING"}, "OBSERVATION_STATUS")
    else:
        keys |= {"realized"}
        status = "OBSERVED"
    extra = set(record) - keys
    need(not extra, f"OBSERVATION: unknown fields {sorted(extra)}")
    need(record["kind"] == "OBSERVATION", "OBSERVATION_KIND")
    need(isinstance(record["forecast_id"], str) and FORECAST_ID.fullmatch(record["forecast_id"]),
         "FORECAST_ID")
    observed = moment(record["observed_at_utc"], "OBSERVED_AT")
    need(observed <= datetime.now(timezone.utc) + timedelta(minutes=5), "OBSERVED_IN_FUTURE")
    hex_digest(record["source_sha256"], "SOURCE_HASH")
    if status == "MISSING":
        need(record.get("realized") is None and record.get("realized_map") is None, "MISSING_HAS_VALUE")
        text(record.get("reason"), "MISSING_REASON", limit=1000)
    else:
        realized = record.get("realized")
        if realized is not None:
            number(realized, "REALIZED")
        realized_map = record.get("realized_map")
        if realized_map is not None:
            need(isinstance(realized_map, dict) and 2 <= len(realized_map) <= 1000, "REALIZED_MAP")
            for key, value in realized_map.items():
                entity_name(key, "REALIZED_MAP")
                number(value, "REALIZED_MAP")
        need((realized is None) != (realized_map is None), "REALIZED_REQUIRED")
        need(record.get("reason") is None, "OBSERVED_HAS_REASON")
    return record


def validate_panel_meta(value):
    exact(value, {"schema", "fixture", "instrument", "source", "columns", "corporate_actions",
                  "frequency", "known_defects", "authorises"}, "PANEL_META")
    need(value["schema"] == PAPER_PANEL_SCHEMA, "PANEL_SCHEMA")
    need(value["fixture"] in FIXTURES, "PANEL_FIXTURE")
    text(value["instrument"], "PANEL_INSTRUMENT", limit=200)
    source = exact(value["source"], {"name", "sha256"}, "PANEL_SOURCE")
    text(source["name"], "PANEL_SOURCE_NAME", limit=500)
    hex_digest(source["sha256"], "PANEL_SOURCE_SHA256")
    columns = exact(value["columns"], {"date", "entity", "price", "adv"}, "PANEL_COLUMNS")
    for key in ("date", "entity", "price"):
        need(isinstance(columns[key], str) and TERM.fullmatch(columns[key]), f"PANEL_COLUMN_{key.upper()}")
    need(columns["adv"] is None or isinstance(columns["adv"], str) and TERM.fullmatch(columns["adv"]),
         "PANEL_COLUMN_ADV")
    need(value["corporate_actions"] in {"ADJUSTED_CLOSE", "SPLIT_ADJUSTED", "UNADJUSTED"},
         "PANEL_CORPORATE_ACTIONS")
    need(value["frequency"] == "DAILY", "PANEL_FREQUENCY")
    need(isinstance(value["known_defects"], list) and len(value["known_defects"]) <= 50,
         "PANEL_KNOWN_DEFECTS")
    for defect in value["known_defects"]:
        text(defect, "PANEL_KNOWN_DEFECT", limit=1000)
    need(value["authorises"] == [], "PANEL_AUTHORISES")
    return value


def read_panel(path, meta_path):
    """Read a forward price panel and its metadata. No network, no repair."""
    import csv
    import json

    meta_file = Path(meta_path)
    need(meta_file.is_file() and not meta_file.is_symlink(), "PANEL_META_FILE")
    raw_meta = meta_file.read_bytes()

    def pairs(items):
        out = {}
        for key, item in items:
            need(key not in out, "PANEL_META_DUPLICATE_KEY")
            out[key] = item
        return out

    try:
        meta = json.loads(raw_meta, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(BattleError("PANEL_META_NONFINITE")))
    except json.JSONDecodeError as error:
        raise BattleError("PANEL_META_INVALID") from error
    validate_panel_meta(meta)
    panel = Path(path)
    need(panel.is_file() and not panel.is_symlink(), "PANEL_FILE")
    raw = panel.read_bytes()
    import hashlib
    need(hashlib.sha256(raw).hexdigest() == meta["source"]["sha256"], "PANEL_HASH_MISMATCH")
    columns = meta["columns"]
    rows = {}
    adv = {}
    with panel.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = [columns["date"], columns["entity"], columns["price"]]
        if columns["adv"]:
            required.append(columns["adv"])
        need(reader.fieldnames and all(name in reader.fieldnames for name in required),
             "PANEL_COLUMNS_MISSING")
        for index, row in enumerate(reader):
            when = (row.get(columns["date"]) or "").strip()
            entity = (row.get(columns["entity"]) or "").strip()
            try:
                price = float(row.get(columns["price"]))
            except (TypeError, ValueError) as error:
                raise BattleError(f"PANEL_PRICE_ROW_{index}") from error
            need(when and entity and math.isfinite(price) and price > 0, f"PANEL_ROW_{index}")
            need(iso_date(when, f"PANEL_DATE_ROW_{index}").isoformat() == when,
                 f"PANEL_DATE_ROW_{index}")
            key = (when, entity)
            need(key not in rows, f"PANEL_DUPLICATE_ROW:{when}:{entity}")
            rows[key] = price
            if columns["adv"]:
                try:
                    value = float(row.get(columns["adv"]))
                except (TypeError, ValueError) as error:
                    raise BattleError(f"PANEL_ADV_ROW_{index}") from error
                need(math.isfinite(value) and value >= 0, f"PANEL_ADV_ROW_{index}")
                adv[(when, entity)] = value
    dates = sorted({when for when, _ in rows})
    need(len(dates) >= 2, "PANEL_DATES")
    return {"meta": meta, "sha256": meta["source"]["sha256"], "rows": rows, "adv": adv, "dates": dates}


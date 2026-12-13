"""Isolated synthetic worlds for the pre-Phase B calibration proposal.

Two layers share one generator version:

* ``ic_series`` supplies a pure IC series for the vectorised method layer.
* ``world`` supplies a panel for the real Whetstone stage layer.

Truth is returned beside the data and never written into the panel. The module
does not read a file, a provider, a real outcome or a protected panel. It makes
no market, economic or causal claim.

P1 and X1 have one declared feature, so the model's cross-sectional rank
prediction equals the feature's rank. Their true IC is therefore the analytic
Moran expectation for a bivariate normal, not a fitted quantity.
"""
from __future__ import annotations

import hashlib
import math
from datetime import date, timedelta

import numpy as np

GENERATOR_VERSION = "CALIBRATION_WORLDS_V001"
WORLDS = ("N0", "N1", "N2", "P1", "P2", "X1")
METHOD_WORLDS = ("N0", "N1", "N2", "D1", "D2")
STAGE_WORLDS = ("N0", "P1", "P2", "X1")
D2 = "D2"


def _rng(*parts):
    digest = hashlib.sha256("|".join(str(part) for part in parts).encode()).hexdigest()
    return np.random.default_rng(int(digest[:16], 16))


def _ar1(rng, shape, phi):
    """A stationary AR(1) array with unit marginal variance."""
    values = np.empty(shape, dtype=float)
    values[..., 0] = rng.standard_normal(shape[:-1])
    innovation = math.sqrt(1.0 - phi * phi)
    for index in range(1, shape[-1]):
        values[..., index] = phi * values[..., index - 1] \
            + innovation * rng.standard_normal(shape[:-1])
    return values


def _dates(count):
    start = date(2021, 1, 4)
    return [(start + timedelta(days=index)).isoformat() for index in range(count)]


def _realised(day):
    return (date.fromisoformat(day) + timedelta(days=1)).isoformat()


def moran_rank_expectation(rho, entities):
    """Exact E[Spearman] for a bivariate normal with correlation ``rho``."""
    if not -1.0 < float(rho) < 1.0 or entities < 3:
        raise ValueError("MORAN_DOMAIN")
    rho = float(rho)
    return (6.0 / (math.pi * (entities + 1))) * (
        math.asin(rho) + (entities - 2) * math.asin(rho / 2.0))


def p1_cross_sections(seed, draws, entities):
    """Model, target and the persistence proxy for P1, one row per cross-section.

    The model proxy and the persistence proxy have the same distribution. Their
    expected difference in cross-sectional rank IC is therefore exactly zero.
    """
    rng = _rng(GENERATOR_VERSION, "P1", seed)
    effect = rng.standard_normal((draws, entities))
    model_noise = rng.standard_normal((draws, entities))
    target_noise = rng.standard_normal((draws, entities))
    last_noise = rng.standard_normal((draws, entities))
    x = effect + model_noise
    y = effect + target_noise
    last = effect + last_noise
    return x, y, last


def p1_conditional_ic(effect, entities, *, draws=4000, seed=0):
    """The P1 model IC conditional on the assignment's fixed entity effects.

    A panel keeps one effect vector for all dates, so the population Moran value
    is not the truth of a single assignment. The conditional value is exact for
    the declared rank prediction and keeps the coverage claim honest.
    """
    rng = _rng(GENERATOR_VERSION, "P1-CONDITIONAL", seed)
    effect = np.asarray(effect, dtype=float)
    if effect.size != entities:
        raise ValueError("P1_EFFECT_SHAPE")
    x = effect + rng.standard_normal((draws, entities))
    y = effect + rng.standard_normal((draws, entities))
    return float(np.mean(_spearman_rows(x, y)))


def _spearman_rows(left, right):
    from scipy.stats import rankdata
    left_rank = rankdata(left, axis=1)
    right_rank = rankdata(right, axis=1)
    left_rank -= left_rank.mean(axis=1, keepdims=True)
    right_rank -= right_rank.mean(axis=1, keepdims=True)
    top = (left_rank * right_rank).sum(axis=1)
    bottom = np.sqrt((left_rank ** 2).sum(axis=1) * (right_rank ** 2).sum(axis=1))
    return np.divide(top, bottom, out=np.zeros_like(top), where=bottom > 0)


def ic_series(name, seed, periods, draws=1):
    """A (draws, periods) IC series for the method layer.

    N0 and N1 are iid null series. N1 uses exactly the same innovations as N0,
    because a common date shift cannot change a cross-sectional rank.
    N2 uses a different null draw. D1 is AR(1) with phi .6. D2 is the audited
    AR(2) world with a zero lag-one and an .85 lag-two autocorrelation.
    """
    if name not in METHOD_WORLDS:
        raise ValueError(f"METHOD_WORLD_UNKNOWN: {name}")
    periods, draws = int(periods), int(draws)
    if periods < 2 or draws < 1:
        raise ValueError("METHOD_SERIES_SHAPE")
    if name in {"N0", "N1"}:
        return _rng(GENERATOR_VERSION, "N0", seed).standard_normal((draws, periods))
    if name == "N2":
        return _rng(GENERATOR_VERSION, "N2", seed).standard_normal((draws, periods))
    if name == "D1":
        return _ar1(_rng(GENERATOR_VERSION, "D1", seed), (draws, periods), 0.6)
    rng = _rng(GENERATOR_VERSION, "D2", seed)
    values = np.empty((draws, periods), dtype=float)
    values[:, 0] = rng.standard_normal(draws)
    values[:, 1] = rng.standard_normal(draws)
    innovation = math.sqrt(1.0 - 0.85 ** 2)
    for index in range(2, periods):
        values[:, index] = 0.85 * values[:, index - 2] \
            + innovation * rng.standard_normal(draws)
    return values


def world(name, seed, *, dates=250, entities=20):
    """A panel plus its declared truth. The truth is never written to the panel."""
    if name not in WORLDS:
        raise ValueError(f"WORLD_UNKNOWN: {name}")
    dates, entities = int(dates), int(entities)
    if dates < 6 or entities < 5:
        raise ValueError("WORLD_SHAPE")
    rng = _rng(GENERATOR_VERSION, name, seed)
    days = _dates(dates)
    rows = []
    if name in {"N0", "N1"}:
        for day in days:
            for number in range(entities):
                rows.append({"date": day, "entity": f"E{number:03d}",
                             "target_realised_at": _realised(day),
                             "x": float(rng.standard_normal()),
                             "target": float(rng.standard_normal())})
        truth = {"world": name, "true_ic": 0.0, "coverage": False,
                 "features": ["x"], "latent_mechanism": "NONE"}
        return rows, truth
    if name == "N2":
        load_x = rng.uniform(0.2, 1.0, entities)
        load_y = rng.uniform(0.2, 1.0, entities)
        factor_x = _ar1(rng, (dates,), 0.5)
        factor_y = _ar1(rng, (dates,), 0.5)
        residual_x = _ar1(rng, (entities, dates), 0.5)
        residual_y = _ar1(rng, (entities, dates), 0.5)
        for index, day in enumerate(days):
            for number in range(entities):
                rows.append({"date": day, "entity": f"E{number:03d}",
                             "target_realised_at": _realised(day),
                             "x": float(load_x[number] * factor_x[index]
                                        + residual_x[number, index]),
                             "target": float(load_y[number] * factor_y[index]
                                             + residual_y[number, index])})
        truth = {"world": name, "true_ic": 0.0, "coverage": False,
                 "features": ["x"], "latent_mechanism": "INDEPENDENT_FACTORS",
                 "rank_dependence": "PRESENT"}
        return rows, truth
    if name == "P1":
        effect = rng.standard_normal(entities)
        for day in days:
            for number in range(entities):
                rows.append({"date": day, "entity": f"E{number:03d}",
                             "target_realised_at": _realised(day),
                             "x": float(effect[number] + rng.standard_normal()),
                             "target": float(effect[number] + rng.standard_normal())})
        rho = 0.5
        truth = {"world": name, "true_ic": moran_rank_expectation(rho, entities),
                 "coverage": True, "features": ["x"], "parity": True,
                 "paired_expected_difference": 0.0, "rho": rho,
                 "effect": [float(value) for value in effect]}
        return rows, truth
    if name == "P2":
        for day in days:
            for number in range(entities):
                first = float(rng.standard_normal())
                second = float(rng.standard_normal())
                rows.append({"date": day, "entity": f"E{number:03d}",
                             "target_realised_at": _realised(day),
                             "x1": first, "x2": second,
                             "target": float(first + 0.5 * second
                                             + rng.standard_normal())})
        truth = {"world": name, "true_ic": None, "coverage": False,
                 "features": ["x1", "x2"], "direction": "POSITIVE",
                 "use": "POWER_ONLY"}
        return rows, truth
    latent = rng.standard_normal(entities)
    for day in days:
        for number in range(entities):
            rows.append({"date": day, "entity": f"E{number:03d}",
                         "target_realised_at": _realised(day),
                         "z": float(rng.standard_normal()),
                         "target": float(latent[number] + rng.standard_normal())})
    truth = {"world": name, "true_ic": 0.0, "coverage": True, "features": ["z"],
             "latent_present": True, "observable_proxy": "INVALID"}
    return rows, truth


def diagnose(name, seed, *, dates=250, entities=20):
    """Realised dependence facts for a generator check. No engine is called."""
    if name in {"D1", D2}:
        series = ic_series(name, seed, dates, draws=1)[0]
        target = series
        rows = None
    else:
        rows, truth = world(name, seed, dates=dates, entities=entities)
        features = truth["features"]
        target = np.asarray([row["target"] for row in rows], dtype=float)
        matrix = np.asarray([[row[column] for column in features] for row in rows],
                            dtype=float)
        per_date = {}
        for index, row in enumerate(rows):
            per_date.setdefault(row["date"], []).append(index)
        values = []
        for indices in per_date.values():
            values.append(float(np.corrcoef(matrix[indices, 0], target[indices])[0, 1]))
        series = np.asarray(values, dtype=float)
    def lag(number):
        if len(series) <= number:
            return None
        left, right = series[number:], series[:-number]
        if np.std(left) == 0 or np.std(right) == 0:
            return 0.0
        return float(np.corrcoef(left, right)[0, 1])
    result = {"world": name, "generator_version": GENERATOR_VERSION,
              "mean_ic": float(np.mean(series)), "ic_lag1": lag(1),
              "ic_lag2": lag(2), "periods": len(series),
              "marginal_null_direction": ("POSITIVE" if np.mean(series) > 0 else
                                          "NEGATIVE" if np.mean(series) < 0 else "ZERO")}
    if rows is None:
        return result
    features = truth["features"]
    matrix = np.asarray([[row[column] for column in features] for row in rows],
                        dtype=float)
    by_entity = {}
    for index, row in enumerate(rows):
        by_entity.setdefault(row["entity"], []).append(index)
    entity_matrix = np.asarray([[matrix[index, 0] for index in indices]
                                for indices in by_entity.values()], dtype=float)
    if entity_matrix.shape[0] >= 2:
        from scipy.stats import rankdata
        ranked = rankdata(entity_matrix, axis=1)
        correlation = np.corrcoef(ranked)
        mask = ~np.eye(len(correlation), dtype=bool)
        result["mean_entity_rank_correlation"] = float(np.mean(correlation[mask]))
    else:
        result["mean_entity_rank_correlation"] = None
    # A common date shift cannot change a within-date rank ordering.
    day_index = {day: number for number, day in enumerate(sorted({row["date"] for row in rows}))}
    shifted = np.asarray([[row[column] + day_index[row["date"]] % 7 for column in features]
                          for row in rows], dtype=float)
    shifted_target = np.asarray([row["target"] + day_index[row["date"]] % 7
                                 for row in rows], dtype=float)
    changed = 0.0
    for indices in per_date.values():
        before = float(np.corrcoef(matrix[indices, 0], target[indices])[0, 1])
        after = float(np.corrcoef(shifted[indices, 0], shifted_target[indices])[0, 1])
        changed = max(changed, abs(before - after))
    result["shift_rank_change"] = changed
    return result

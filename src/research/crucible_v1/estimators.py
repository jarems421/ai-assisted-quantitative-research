"""Reviewed estimation profiles for one investigation.

OLS, logistic regression and a two-group difference in means. Inference uses
statsmodels/scipy implementations; this module does not reimplement standard
errors, p-values or multiple-testing corrections.

Every result is an association under the declared model. None is causal.
"""
from __future__ import annotations

import math
import warnings

import numpy as np

from .contract import CrucibleError, need

METHOD = {"HOLM": "holm", "BH": "fdr_bh"}


def _finite(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _matrix(vectors, spec):
    v = spec["variables"]
    names = [*v["predictors"], *v["controls"]]
    columns = []
    for name in names:
        column = np.asarray(vectors["predictors"].get(name, vectors["controls"].get(name)), dtype=float)
        need(np.all(np.isfinite(column)), f"NONFINITE_COLUMN:{name}")
        columns.append(column)
    x = np.column_stack(columns) if columns else np.empty((len(vectors["outcome"]), 0))
    y = np.asarray(vectors["outcome"], dtype=float)
    need(np.all(np.isfinite(y)), "NONFINITE_OUTCOME")
    return x, y, names


def _order(vectors, spec):
    """Sort by the declared time; HAC requires one ordered series with unique times."""
    v = spec["variables"]
    n = len(vectors["outcome"])
    if spec["inference"]["covariance"] == "HAC":
        need(spec["design"] == "TIME_SERIES", "HAC_REQUIRES_TIME_SERIES")
    if not v["time"]:
        return np.arange(n), {"ordered_by_time": False}
    order = sorted(range(n), key=lambda i: (vectors["time"][i], i))
    times = [vectors["time"][i] for i in order]
    if spec["design"] == "TIME_SERIES":
        need(len(set(times)) == n, "TIME_SERIES_DUPLICATE_TIME")
    return np.asarray(order), {"ordered_by_time": True, "unique_times": len(set(times)) == n}


def _design(x, spec, names):
    from statsmodels.tools.tools import add_constant
    intercept = spec["model"]["intercept"]
    if intercept:
        design = add_constant(x, has_constant="add")
        labels = ["const", *names]
    else:
        design = x
        labels = names
    need(design.shape[1] > 0, "EMPTY_DESIGN")
    rank = int(np.linalg.matrix_rank(design))
    need(rank == design.shape[1], "DESIGN_RANK_DEFICIENT")
    return design, labels


def _standardize(x, names):
    means = x.mean(axis=0)
    sds = x.std(axis=0, ddof=1)
    need(np.all(sds > 0), "ZERO_VARIANCE_COLUMN")
    return (x - means) / sds, means, sds


def _vif(design, labels):
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    rows = {}
    for j, name in enumerate(labels):
        if name == "const":
            continue
        try:
            rows[name] = _finite(variance_inflation_factor(design, j))
        except (ValueError, np.linalg.LinAlgError):
            rows[name] = None
    return rows


def _diagnostics(results, design, labels, spec, y):
    from statsmodels.stats import diagnostic as diag
    from statsmodels.stats.stattools import jarque_bera
    from statsmodels.stats.outliers_influence import OLSInfluence
    n, k = design.shape
    fitted = np.asarray(results.fittedvalues, dtype=float)
    residual = np.asarray(results.resid, dtype=float)
    out = {
        "n": int(n),
        "parameters": int(k),
        "rank": int(np.linalg.matrix_rank(design)),
        "condition_number": _finite(np.linalg.cond(design)),
        "residual_sd": _finite(np.sqrt(np.sum(residual ** 2) / max(1, n - k))),
        "outcome_mean": _finite(np.mean(y)),
        "outcome_sd": _finite(np.std(y, ddof=1)) if n > 1 else None,
        "max_absolute_correlation": None,
        "vif": _vif(design, labels),
        "warnings": [],
    }
    if design.shape[1] > 1:
        corr = np.corrcoef(design[:, 1:], rowvar=False)
        if corr.ndim == 2 and corr.size:
            out["max_absolute_correlation"] = _finite(np.nanmax(np.abs(corr - np.eye(corr.shape[0]))))
    if out["condition_number"] is not None and out["condition_number"] > 1e10:
        out["warnings"].append("ILL_CONDITIONED_DESIGN")
    if n > k:
        try:
            bp = diag.het_breuschpagan(residual, design)
            out["breusch_pagan"] = {"lm": _finite(bp[0]), "lm_p": _finite(bp[1]),
                                     "f": _finite(bp[2]), "f_p": _finite(bp[3])}
        except (ValueError, np.linalg.LinAlgError):
            out["breusch_pagan"] = None
        try:
            jb = jarque_bera(residual)
            out["jarque_bera"] = {"statistic": _finite(jb[0]), "p_value": _finite(jb[1])}
        except (ValueError, np.linalg.LinAlgError):
            out["jarque_bera"] = None
    influence = OLSInfluence(results)
    cooks = np.asarray(influence.cooks_distance[0], dtype=float)
    leverage = np.asarray(influence.hat_matrix_diag, dtype=float)
    out["influence"] = {
        "cooks_distance_max": _finite(np.nanmax(cooks)),
        "cooks_above_4_over_n": int(np.sum(cooks > 4 / n)),
        "leverage_max": _finite(np.nanmax(leverage)),
        "leverage_above_2k_over_n": int(np.sum(leverage > 2 * k / n)),
    }
    if spec["design"] == "TIME_SERIES" and n > 2:
        out["residual_autocorrelation_lag1"] = _finite(np.corrcoef(residual[:-1], residual[1:])[0, 1])
    return out


def _rows(results, labels, alpha):
    ci = results.conf_int(alpha=alpha)
    rows = []
    for j, name in enumerate(labels):
        rows.append({
            "term": name,
            "coefficient": _finite(results.params[j]),
            "std_error": _finite(results.bse[j]),
            "statistic": _finite(results.tvalues[j]),
            "p_value": _finite(results.pvalues[j]),
            "ci_low": _finite(ci[j][0]),
            "ci_high": _finite(ci[j][1]),
        })
    return rows


def _family(rows, spec):
    names = spec["inference"]["family"]
    by_name = {r["term"]: r for r in rows}
    need(all(n in by_name for n in names), "FAMILY_TERM_MISSING")
    out = {"method": spec["inference"]["correction"], "terms": []}
    if spec["inference"]["correction"] == "NONE":
        for name in names:
            row = by_name[name]
            out["terms"].append({"term": name, "raw_p": row["p_value"], "adjusted_p": row["p_value"],
                                 "reject": row["p_value"] is not None and row["p_value"] <= spec["inference"]["alpha"]})
        return out
    from statsmodels.stats.multitest import multipletests
    raw = [by_name[n]["p_value"] for n in names]
    need(all(v is not None for v in raw), "FAMILY_P_VALUE_MISSING")
    reject, adjusted, _, _ = multipletests(raw, alpha=spec["inference"]["alpha"], method=METHOD[spec["inference"]["correction"]])
    for name, p, q, r in zip(names, raw, adjusted, reject):
        out["terms"].append({"term": name, "raw_p": _finite(p), "adjusted_p": _finite(q), "reject": bool(r)})
    return out


def _primary(rows, family, spec):
    name = spec["variables"]["primary"]
    row = next(r for r in rows if r["term"] == name)
    adjusted = next(t for t in family["terms"] if t["term"] == name)
    expected = spec["hypothesis"]["direction"]
    significant = bool(adjusted["reject"])
    sign = 1 if (row["coefficient"] or 0) > 0 else -1 if (row["coefficient"] or 0) < 0 else 0
    direction_ok = expected == "TWO_SIDED" or (expected == "POSITIVE" and sign > 0) or (expected == "NEGATIVE" and sign < 0)
    if not significant:
        classification = "NOT_SUPPORTED"
    elif not direction_ok:
        classification = "CONTRADICTED"
    else:
        classification = "SUPPORTED_ASSOCIATION"
    return {**row, "expected_direction": expected, "direction_consistent": direction_ok,
            "significant_after_declared_correction": significant,
            "classification": classification}


def _power(spec, n):
    plan = spec["power"]
    if plan is None:
        return {"status": "NOT_DECLARED", "post_hoc_is_evidence": False}
    from statistics import NormalDist
    z = NormalDist()
    target = plan["target"]
    alpha = spec["inference"]["alpha"]
    required = ((z.inv_cdf(1 - alpha / 2) + z.inv_cdf(target)) * plan["outcome_sd"] / abs(plan["expected_effect"])) ** 2 + 2
    required = int(math.ceil(required))
    return {"status": "MET" if n >= required else "UNDER_TARGET", "required_n": required,
            "observed_n": n, "target_power": target, "basis": "TWO_SIDED_NORMAL_APPROXIMATION_PREDECLARED",
            "post_hoc_is_evidence": False}


def _placebo(spec, x, y, obs, names):
    plan = spec["placebo"]
    if plan is None:
        return None
    need(spec["model"]["estimator"] != "DIFF_IN_MEANS", "PLACEBO_DIFF_IN_MEANS_UNSUPPORTED")
    need(obs is not None, "PLACEBO_PRIMARY_ESTIMATE_MISSING")
    rng = np.random.default_rng(plan["seed"])
    position = names.index(spec["variables"]["primary"]) + (1 if spec["model"]["intercept"] else 0)
    null, failed = [], 0
    estimator = spec["model"]["estimator"]
    for _ in range(plan["permutations"]):
        shuffled = rng.permutation(y)
        try:
            fit = _fit_ols(spec, x, shuffled) if estimator == "OLS" else _fit_logit(spec, x, shuffled)
            value = _finite(fit.params[position])
            if value is None:
                failed += 1
            else:
                null.append(value)
        except Exception:
            failed += 1
    if not null:
        return {"status": "NOT_RUN", "permutations": plan["permutations"], "failed": failed,
                "note": "Every permutation failed; no placebo distribution is reported."}
    null = np.asarray(null, dtype=float)
    extreme = int(np.sum(np.abs(null) >= abs(obs)))
    return {"status": "COMPLETE", "permutations": plan["permutations"], "failed": failed, "seed": plan["seed"],
            "empirical_two_sided_p": (1 + extreme) / (1 + len(null)),
            "null_mean": _finite(np.mean(null)), "null_sd": _finite(np.std(null, ddof=1)),
            "null_quantiles": {str(q): _finite(np.quantile(null, q)) for q in (0.025, 0.5, 0.975)},
            "note": "Permutation breaks the declared predictor-outcome alignment; it is not a causal test."}


def _fit_ols(spec, x, y):
    import statsmodels.api as sm
    from statsmodels.tools.tools import add_constant
    design = add_constant(x, has_constant="add") if spec["model"]["intercept"] else x
    model = sm.OLS(y, design)
    kind, kwds = "nonrobust", {}
    covariance = spec["inference"]["covariance"]
    if covariance == "HC3":
        kind = "HC3"
    elif covariance == "HAC":
        kind = "HAC"; kwds = {"maxlags": spec["inference"]["hac_lags"], "use_correction": True}
    elif covariance == "CLUSTER":
        kind = "cluster"; kwds = {"groups": spec.get("_groups"), "use_correction": True}
    return model.fit(cov_type=kind, cov_kwds=kwds)


def _fit_logit(spec, x, y):
    import statsmodels.api as sm
    from statsmodels.tools.tools import add_constant
    design = add_constant(x, has_constant="add") if spec["model"]["intercept"] else x
    kind = "nonrobust" if spec["inference"]["covariance"] == "CLASSICAL" else "HC3"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return sm.Logit(y, design).fit(disp=0, maxiter=300, cov_type=kind)


def fit(spec, vectors):
    estimator = spec["model"]["estimator"]
    if estimator == "DIFF_IN_MEANS":
        return _diff_in_means(spec, vectors)
    order, ordering = _order(vectors, spec)
    vectors = {k: ([v[i] for i in order] if isinstance(v, list) else
                   {name: [col[i] for i in order] for name, col in v.items()} if isinstance(v, dict) else v)
               for k, v in vectors.items()}
    x, y, names = _matrix(vectors, spec)
    if spec["model"]["standardize"]:
        x, means, sds = _standardize(x, names)
        standardization = {"applied": True, "means": dict(zip(names, map(_finite, means))),
                           "sample_sds": dict(zip(names, map(_finite, sds)))}
    else:
        standardization = {"applied": False}
    design, labels = _design(x, spec, names)
    if spec["inference"]["covariance"] == "CLUSTER":
        spec = {**spec, "_groups": np.asarray(vectors["cluster"])}
    if estimator == "OLS":
        results = _fit_ols(spec, x, y)
        rows = _rows(results, labels, spec["inference"]["alpha"])
        diagnostics = _diagnostics(results, design, labels, spec, y)
        diagnostics["r_squared"] = _finite(results.rsquared)
        diagnostics["adjusted_r_squared"] = _finite(results.rsquared_adj)
        diagnostics["f_statistic"] = _finite(results.fvalue)
        diagnostics["f_p_value"] = _finite(results.f_pvalue)
        diagnostics["residual_autocorrelation_note"] = "Descriptive only; HAC is required for time-series inference."
    else:
        need(set(np.unique(y)) == {0.0, 1.0}, "LOGIT_OUTCOME_NOT_BINARY")
        need(len(np.unique(y)) == 2, "LOGIT_ONE_CLASS")
        try:
            results = _fit_logit(spec, x, y)
        except Exception as error:  # statsmodels raises several distinct classes for separation
            if type(error).__name__ in {"PerfectSeparationError", "LinAlgError", "SingularMatrixError"}:
                raise CrucibleError("LOGIT_SEPARATION_OR_SINGULAR") from error
            raise
        need(bool(results.mle_retvals.get("converged", False)), "LOGIT_NOT_CONVERGED")
        rows = _rows(results, labels, spec["inference"]["alpha"])
        diagnostics = _logit_diagnostics(results, design, labels, spec, y)
    family = _family(rows, spec)
    primary = _primary(rows, family, spec)
    vector = {r["term"]: r for r in rows}
    for row in rows:
        if row["term"] != "const":
            sd_x = float(np.std(x[:, labels.index(row["term"]) - (1 if spec["model"]["intercept"] else 0)], ddof=1))
            sd_y = float(np.std(y, ddof=1))
            row["standardized_coefficient"] = _finite(row["coefficient"] * sd_x / sd_y) if sd_y > 0 else None
    primary = {**primary, "standardized_coefficient": vector[primary["term"]].get("standardized_coefficient")}
    diagnostics["warnings"] = list(diagnostics.get("warnings", []))
    if diagnostics["n"] < 30:
        diagnostics["warnings"].append("SMALL_SAMPLE")
    if "cluster" in vectors and len(set(vectors["cluster"])) < 20:
        diagnostics["warnings"].append("FEW_CLUSTERS")
    return {
        "estimator": estimator,
        "equation": {"outcome": spec["variables"]["outcome"], "terms": names,
                     "intercept": spec["model"]["intercept"], "standardized": spec["model"]["standardize"]},
        "sample": {"n": int(len(y)), "parameters": int(design.shape[1]),
                   "clusters": len(set(vectors["cluster"])) if "cluster" in vectors else None,
                   "ordering": ordering},
        "standardization": standardization,
        "coefficients": rows,
        "primary": primary,
        "multiple_testing": family,
        "diagnostics": diagnostics,
        "placebo": _placebo(spec, x, y, primary["coefficient"], names),
        "power": _power(spec, len(y)),
        "classification": primary["classification"],
        "warnings": diagnostics["warnings"],
    }


def _logit_diagnostics(results, design, labels, spec, y):
    p = np.asarray(results.predict(design), dtype=float)
    need(np.all((p > 1e-8) & (p < 1 - 1e-8)), "LOGIT_SEPARATION")
    positive = y == 1
    order = np.argsort(p, kind="mergesort")
    ranks = np.empty(len(p), dtype=float)
    ranks[order] = np.arange(1, len(p) + 1)
    # Average ranks for ties, then the Mann-Whitney AUC.
    for value in np.unique(p):
        where = p == value
        if where.sum() > 1:
            ranks[where] = ranks[where].mean()
    n1, n0 = int(positive.sum()), int((~positive).sum())
    auc = (ranks[positive].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    return {
        "n": int(len(y)), "parameters": int(design.shape[1]), "rank": int(np.linalg.matrix_rank(design)),
        "condition_number": _finite(np.linalg.cond(design)),
        "pseudo_r_squared": _finite(results.prsquared),
        "log_likelihood": _finite(results.llf),
        "llr": _finite(results.llr), "llr_p_value": _finite(results.llr_pvalue),
        "auc": _finite(auc), "brier_score": _finite(np.mean((p - y) ** 2)),
        "base_rate": _finite(np.mean(y)),
        "vif": _vif(design, labels), "warnings": [],
        "note": "AUC and Brier score are in-sample diagnostics, not out-of-sample performance.",
    }


def _diff_in_means(spec, vectors):
    from scipy import stats
    name = spec["variables"]["primary"]
    x = np.asarray(vectors["predictors"][name], dtype=float)
    y = np.asarray(vectors["outcome"], dtype=float)
    need(set(np.unique(x)) == {0.0, 1.0}, "DIFF_IN_MEANS_BINARY_PREDICTOR")
    need(len(np.unique(y)) > 1, "DIFF_IN_MEANS_CONSTANT_OUTCOME")
    a, b = y[x == 1], y[x == 0]
    need(len(a) >= 2 and len(b) >= 2, "DIFF_IN_MEANS_GROUP_SIZE")
    result = stats.ttest_ind(a, b, equal_var=False)
    diff = float(a.mean() - b.mean())
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    df = se ** 4 / ((a.var(ddof=1) / len(a)) ** 2 / (len(a) - 1) + (b.var(ddof=1) / len(b)) ** 2 / (len(b) - 1))
    critical = stats.t.ppf(1 - spec["inference"]["alpha"] / 2, df)
    pooled = math.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    d = diff / pooled if pooled > 0 else None
    row = {"term": name, "coefficient": diff, "std_error": se, "statistic": float(result.statistic),
           "p_value": float(result.pvalue), "ci_low": diff - critical * se, "ci_high": diff + critical * se}
    family = _family([row], spec)
    primary = _primary([row], family, spec)
    primary["standardized_coefficient"] = d
    return {
        "estimator": "DIFF_IN_MEANS",
        "equation": {"outcome": spec["variables"]["outcome"], "terms": [name], "intercept": False, "standardized": False},
        "sample": {"n": int(len(y)), "parameters": 1, "clusters": None, "ordering": {"ordered_by_time": False}},
        "standardization": {"applied": False},
        "coefficients": [row], "primary": primary, "multiple_testing": family,
        "diagnostics": {"n": int(len(y)), "groups": {"treated": {"n": len(a), "mean": float(a.mean()), "sd": float(a.std(ddof=1))},
                                                       "control": {"n": len(b), "mean": float(b.mean()), "sd": float(b.std(ddof=1))}},
                        "welch_df": float(df), "cohens_d": d, "warnings": ["OBSERVATIONAL_GROUP_COMPARISON"]},
        "placebo": None, "power": _power(spec, len(y)), "classification": primary["classification"],
        "warnings": ["OBSERVATIONAL_GROUP_COMPARISON"],
    }

"""Read-only diagnosis of one Lab campaign's multiple-testing accounting.

It reads a completed run directory and reports, per candidate:

* the per-period Sharpe ratio of the candidate and of every base strategy,
* the trial count and cross-trial dispersion the campaign used,
* the deflated Sharpe the campaign recorded, and
* the deflated Sharpe the earlier convention would have produced: a trial count
  of every ledger configuration, paired with the within-PBO-group dispersion.

It never writes into the run directory and never changes a result. It answers
one question: is a zero-candidate campaign a correct refusal or an accounting
artefact?

    python -s tools/campaign_diagnostics.py --run <run directory>
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.research.temper_v1.engine import deflated_sharpe_from_moments  # noqa: E402


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _sharpe(values):
    if len(values) < 3:
        return None
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    return mean / math.sqrt(variance) if variance > 0 else None


def _sd(values):
    usable = [value for value in values if value is not None]
    if len(usable) < 2:
        return None
    center = sum(usable) / len(usable)
    return math.sqrt(sum((value - center) ** 2 for value in usable) / (len(usable) - 1))


def _dsr(values, trials, sigma):
    if not values or trials < 1:
        return None
    from scipy.stats import kurtosis, skew
    sr = _sharpe(values)
    if sr is None:
        return None
    return deflated_sharpe_from_moments(sr, len(values), float(skew(values)),
                                        float(kurtosis(values, fisher=False)), trials, sigma)


def diagnose(out):
    out = Path(out)
    summary = _load(out / "summary.json")
    accounting = summary.get("trial_accounting") or {}
    recorded = {member["experiment_id"]: member for member in accounting.get("members", [])}
    groups = {group["group"]: group for group in summary.get("pbo", {}).get("groups", [])}
    rows, series = [], {}
    for record in summary["experiments"]:
        variant = record.get("temper")
        if not variant or not variant.get("result_path"):
            continue
        result = _load(out / variant["result_path"])
        returns = [row["return"] for row in result["analysis"]["daily_returns"]]
        series[record["id"]] = returns
    for candidate in summary.get("candidates", []):
        experiment = candidate["experiment_id"]
        returns = series.get(experiment) or []
        group = groups.get(candidate.get("pbo_group")) or {}
        sigma = accounting.get("dispersion", {}).get("sigma_sr_per_period")
        final = candidate.get("final_evaluation") or {}
        rows.append({
            "experiment": experiment,
            "family": candidate.get("family"),
            "comparison_family": candidate.get("comparison_family"),
            "base_classification": (candidate.get("classification")),
            "final_classification": final.get("classification"),
            "eligible": candidate.get("eligible"),
            "pbo": group.get("pbo"),
            "pbo_screen": group.get("screen"),
            "group_strategies": len(group.get("experiments", [])),
            "group_sigma_per_period": group.get("group_trial_sharpe_sd"),
            "sr_per_period": _sharpe(returns),
            "sr_annualized": (_sharpe(returns) or 0) * math.sqrt(252) if returns else None,
            "trials_as_run": final.get("trials"),
            "sigma_as_run": sigma,
            "dsr_as_run": final.get("dsr"),
            "trials_if_cost_stress_counted": ((summary.get("budget") or {})
                                              .get("used", {}).get("cost_stress_runs") or 0),
            "dsr_if_cost_stress_counted": (_dsr(
                returns,
                (final.get("trials") or 0)
                + ((summary.get("budget") or {}).get("used", {}).get("cost_stress_runs") or 0),
                sigma) or {}).get("dsr"),
            "legacy_trials": summary["ledger"]["configurations"],
            "dsr_legacy_convention": _dsr(returns, summary["ledger"]["configurations"],
                                          group.get("group_trial_sharpe_sd")),
        })
    strategies = [recorded[key]["sharpe_per_period"] for key in sorted(recorded)]
    tally = {}
    for record in summary["experiments"]:
        variant = record.get("temper") or {}
        key = variant.get("classification", "NOT_RUN")
        tally[key] = tally.get(key, 0) + 1
    finals = {}
    for candidate in summary.get("candidates", []):
        key = (candidate.get("final_evaluation") or {}).get("classification", "NOT_RUN")
        finals[key] = finals.get(key, 0) + 1
    return {
        "status": "DIAGNOSED",
        "campaign_id": summary.get("campaign_id"),
        "plan_sha256": summary.get("plan_sha256"),
        "experiments": len(summary["experiments"]),
        "ledger_configurations": summary["ledger"]["configurations"],
        "ledger_records": summary["ledger"]["records"],
        "ledger_stages": summary["ledger"]["stages"],
        "strategies": accounting.get("strategies"),
        "trials": accounting.get("trials"),
        "dispersion": accounting.get("dispersion"),
        "budget_used": (summary.get("budget") or {}).get("used"),
        "base_classifications": tally,
        "final_classifications": finals,
        "pbo_screen": (summary.get("pbo") or {}).get("screen"),
        "pbo_groups": [{"group": group["group"][:12],
                        "comparison_family": group.get("comparison_family"),
                        "strategies": len(group.get("experiments", [])),
                        "status": group.get("status"), "pbo": group.get("pbo"),
                        "group_sigma_per_period": group.get("group_trial_sharpe_sd"),
                        "common_dates": group.get("common_dates")}
                       for group in summary.get("pbo", {}).get("groups", [])],
        "candidate_count": len(summary.get("candidates", [])),
        "eligible_count": sum(1 for c in summary.get("candidates", []) if c.get("eligible")),
        "strategy_sharpe_per_period": {"min": min(strategies) if strategies else None,
                                       "max": max(strategies) if strategies else None,
                                       "mean": (sum(strategies) / len(strategies))
                                               if strategies else None},
        "candidates": rows,
        "authorises": [],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    value = diagnose(args.run)
    text = json.dumps(value, indent=2, allow_nan=False)
    if args.json_out:
        target = Path(args.json_out)
        if target.exists():
            raise SystemExit("OUTPUT_EXISTS")
        target.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

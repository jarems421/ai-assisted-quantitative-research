"""Report a completed isolated calibration log. It never re-runs anything.

The report separates all-assignment coverage from conditional coverage, counts a
fatal row against its world and arm, and applies the predeclared bands from
PHASE_B_PROPOSAL_V002. A world that fails a band is DIAGNOSTIC_ONLY; the
estimator is never tuned back into the band.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from scipy.stats import beta

SCHEMA = "CALIBRATION_REPORT_V001"
ALPHA = 0.05
BASE_BAND = (0.02, 0.09)
PRIMARY_BAND = (0.038, 0.062)
SUPPORTED_COVERAGE = 0.93
MIN_DRAWS = 4000


def _cp(successes, total, alpha=ALPHA):
    if total < 1:
        return None
    low = 0.0 if successes == 0 else float(beta.ppf(alpha / 2.0, successes,
                                                    total - successes + 1))
    high = 1.0 if successes == total else float(beta.ppf(1 - alpha / 2.0,
                                                         successes + 1,
                                                         total - successes))
    return [low, high]


def _band(world, total):
    if world == "N0" and total >= 7300:
        return PRIMARY_BAND
    return BASE_BAND


def _rate(rows, key):
    usable = [row for row in rows if row.get(key) is not None]
    if not usable:
        return None
    return sum(1 for row in usable if row[key] is True) / len(usable), len(usable)


def _estimates(rows):
    result = {}
    null = [row for row in rows if (row.get("truth") or {}).get("true_ic") == 0]
    stage_null = [{"hit": row["primary_p"] < ALPHA} for row in null
                  if row.get("kind") != "METHOD" and row.get("primary_p") is not None]
    if stage_null:
        size, total = _rate(stage_null, "hit")
        result["size"] = {"estimate": size, "count": total,
                          "interval": _cp(round(size * total), total)}
    paired = [{"hit": row["paired_p"] < ALPHA} for row in null
              if row.get("kind") != "METHOD" and row.get("paired_p") is not None]
    if paired:
        result["paired_size"] = _rate(paired, "hit")
    joint = [{"hit": row["joint_p"] < ALPHA} for row in null
             if row.get("kind") != "METHOD" and row.get("joint_p") is not None]
    if joint:
        result["joint_size"] = _rate(joint, "hit")
    power = [{"hit": row["primary_p"] < ALPHA} for row in rows
             if (row.get("truth") or {}).get("world") == "P2"
             and row.get("primary_p") is not None]
    if power:
        result["power"] = _rate(power, "hit")
    covered = []
    conditional = []
    for row in rows:
        truth = row.get("truth") or {}
        if truth.get("coverage") is not True or truth.get("true_ic") is None:
            continue
        ci = row.get("ci")
        hit = (isinstance(ci, (list, tuple)) and len(ci) == 2
               and float(ci[0]) <= float(truth["true_ic"]) <= float(ci[1]))
        covered.append({"hit": hit})
        if row.get("primary_significant") is True:
            conditional.append({"hit": hit})
    if covered:
        result["coverage_all"] = _rate(covered, "hit")
        result["coverage_conditional"] = _rate(conditional, "hit")
    method = [{"hit": row.get("reject") is True} for row in rows
              if row.get("kind") == "METHOD"]
    if method:
        rate, total = _rate(method, "hit")
        result["size"] = {"estimate": rate, "count": total,
                          "interval": _cp(round(rate * total), total)}
    return result


def _value(rate):
    """A rate is a count dict for size, or a (rate, count) pair for the rest."""
    if isinstance(rate, dict):
        return rate.get("estimate")
    if isinstance(rate, (list, tuple)) and rate:
        return rate[0]
    return None


def _decision(world, estimates, fatal, reconciled):
    if fatal or estimates.get("valid", 0) < MIN_DRAWS:
        return "DIAGNOSTIC_ONLY"
    size = estimates.get("size")
    if size:
        low, high = _band(world, size["count"])
        if not low <= size["estimate"] <= high:
            return "DIAGNOSTIC_ONLY"
    coverage = _value(estimates.get("coverage_all"))
    if coverage is not None and coverage < SUPPORTED_COVERAGE:
        return "DIAGNOSTIC_ONLY"
    paired = _value(estimates.get("paired_size"))
    if paired is not None and size and paired > size["estimate"] + 0.02:
        return "DIAGNOSTIC_ONLY"
    joint = _value(estimates.get("joint_size"))
    if joint is not None and joint > ALPHA:
        return "DIAGNOSTIC_ONLY"
    if not reconciled:
        return "DIAGNOSTIC_ONLY"
    return "SUPPORTED_FOR_FORMAL_USE" if size or coverage else "DIAGNOSTIC_ONLY"


def report(path):
    path = Path(path)
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    if len(lines) < 2 or lines[0].get("kind") != "PLAN":
        raise ValueError("REPORT_PLAN_MISSING")
    plan = lines[0]
    tail = lines[-1] if lines[-1].get("kind") == "RECONCILIATION" else None
    reconciled = bool(tail and tail.get("expected") == tail.get("written", -1)
                      + tail.get("fatal", -1))
    worlds = {}
    for row in lines[1:-1] if tail else lines[1:]:
        world = ((row.get("truth") or {}).get("world") or row.get("world")
                 or str(row.get("assignment_id") or "").split("-", 1)[0])
        arm = row.get("arm")
        if not world or not arm:
            continue
        bucket = worlds.setdefault(world, {}).setdefault(
            arm, {"rows": [], "fatal": 0})
        if row.get("kind") == "FATAL_ERROR" or row.get("status") == "FATAL_ERROR":
            bucket["fatal"] += 1
        else:
            bucket["rows"].append(row)
    out = {"schema": SCHEMA, "plan": {key: plan.get(key) for key in
                                      ("layer", "world", "partition", "count",
                                       "generator_version", "engine_version",
                                       "plan_sha256")},
           "reconciliation": tail, "worlds": {}}
    for world, arms in sorted(worlds.items()):
        out["worlds"][world] = {}
        for arm, bucket in sorted(arms.items()):
            estimates = _estimates(bucket["rows"])
            estimates["fatal"] = bucket["fatal"]
            estimates["valid"] = len(bucket["rows"])
            estimates["decision"] = _decision(world, estimates, bucket["fatal"],
                                              reconciled)
            out["worlds"][world][arm] = estimates
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(report(args.log), indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Run the declared synthetic acceptance rehearsal at 10, 50 and 100 experiments.

The rehearsal uses the repository's own demo campaign: one synthetic panel, one
declared reservation and the real Crucible, Whetstone and Temper engines. It
checks that every planned experiment ran, that no stage result is missing and
that the summary count equals the plan.

No network, credential, live provider or market data is used. The numbers are a
mechanical rehearsal, not a market result.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.research.lab_v1.__main__ import demo  # noqa: E402


def _check(summary_path: Path, planned: int) -> dict:
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    records = summary.get("experiments") or []
    missing, stopped, no_reason = [], [], []
    for record in records:
        stages = record.get("stages") or {}
        for stage in ("crucible", "whetstone"):
            if (stages.get(stage) or {}).get("status") != "COMPLETE":
                missing.append(f"{record.get('id')}:{stage}")
        reason = record.get("stop_reason")
        if "SKIPPED" in json.dumps(record):
            missing.append(f"{record.get('id')}:SKIPPED")
        if reason:
            # A scientific stop is a recorded outcome, not a skipped stage.
            # It must name why it stopped and must not claim a Temper result.
            stopped.append(f"{record.get('id')}:{reason}")
            if not isinstance(reason, str) or not reason.strip():
                no_reason.append(record.get("id"))
        elif not (record.get("temper") or {}).get("result_sha256"):
            missing.append(f"{record.get('id')}:temper")
    return {"planned": planned, "ran": len(records),
            "all_complete": all(record.get("status") == "COMPLETE" for record in records),
            "missing": missing, "stopped": stopped, "stopped_without_reason": no_reason,
            "ledger_rows": (summary.get("ledger") or {}).get("records"),
            "status": summary.get("status")}


def run_one(planned: int, base: Path) -> dict:
    out = base / f"rehearsal-{planned}"
    started = time.perf_counter()
    demo(out, max_stage_runs=12 * planned + 8, experiments=planned, policy="FIXED")
    elapsed = round(time.perf_counter() - started, 3)
    checked = _check(out / "run" / "summary.json", planned)
    checked["seconds"] = elapsed
    checked["passed"] = (checked["ran"] == planned and checked["all_complete"]
                         and not checked["missing"]
                         and not checked["stopped_without_reason"])
    return checked


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiments", default="10",
                        help="comma-separated counts, default 10")
    parser.add_argument("--workdir", default=None,
                        help="keep the trees here instead of a temporary directory")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    try:
        counts = [int(value) for value in args.experiments.split(",") if value.strip()]
    except ValueError:
        print("EXPERIMENT_COUNT: expected integers", file=sys.stderr)
        return 2
    if any(count < 3 or count > 100 for count in counts):
        print("EXPERIMENT_COUNT: each count must be 3..100", file=sys.stderr)
        return 2
    own = args.workdir is None
    base = Path(tempfile.mkdtemp(prefix="research-os-rehearsal-")) if own else Path(args.workdir)
    base.mkdir(parents=True, exist_ok=True)
    rows = []
    try:
        for count in counts:
            row = run_one(count, base)
            rows.append(row)
            if not args.json:
                print(f"{count}: ran={row['ran']} complete={row['all_complete']} "
                      f"missing={len(row['missing'])} stopped={len(row['stopped'])} "
                      f"seconds={row['seconds']}")
    finally:
        if own:
            shutil.rmtree(base, ignore_errors=True)
    result = {"status": "PASS" if all(row["passed"] for row in rows) else "FAIL",
              "runs": rows, "note": "Synthetic rehearsal only. No market claim.",
              "authorises": []}
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(result["status"])
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Battle CLI: freeze a forecast, observe an elapsed outcome or inspect the ledger."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import ledger as L


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("freeze"); c.add_argument("--ledger", required=True); c.add_argument("--forecast", required=True)
    c = sub.add_parser("observe"); c.add_argument("--ledger", required=True); c.add_argument("--forecast-id", required=True)
    c.add_argument("--realized", required=True, type=float); c.add_argument("--observed-at", required=True)
    c.add_argument("--source-sha256", required=True)
    c = sub.add_parser("status"); c.add_argument("--ledger", required=True)
    args = p.parse_args(argv)
    try:
        ledger = L.Ledger(args.ledger)
        if args.command == "freeze":
            value = L._loads(Path(args.forecast).read_bytes())
            entry = ledger.freeze(value)
            result = {"status": "FROZEN", "hash": entry["hash"], "forecast_id": value["forecast_id"], "authorises": []}
        elif args.command == "observe":
            entry = ledger.observe(args.forecast_id, args.realized, args.observed_at, args.source_sha256)
            result = {"status": "OBSERVED", "hash": entry["hash"], "forecast_id": args.forecast_id, "authorises": []}
        else:
            result = ledger.status()
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({"status": "REFUSED", "reason": str(error), "authorises": []}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""CLI for one approved bounded research loop."""
from __future__ import annotations

import argparse
import json

from . import runner as R


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check"); p.add_argument("--manifest", required=True)
    p = sub.add_parser("run")
    p.add_argument("--manifest", required=True); p.add_argument("--out", required=True)
    p.add_argument("--owner", required=True); p.add_argument("--confirm", required=True)
    p = sub.add_parser("status"); p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            value = R.check(args.manifest)
        elif args.command == "run":
            value = R.run(args.manifest, args.out, args.owner, args.confirm)
        else:
            value = R.status(args.out)
        print(json.dumps(value, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({"status": "REFUSED", "reason": str(error), "authorises": []}, indent=2),
              file=__import__("sys").stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

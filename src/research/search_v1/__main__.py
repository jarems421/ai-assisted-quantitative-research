"""Search campaign CLI: run or inspect a bounded offline stage sequence."""
from __future__ import annotations

import argparse
import json

from . import controller as C


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False))
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    p.add_argument("--manifest", required=True); p.add_argument("--out", required=True)
    p.add_argument("--owner", required=True); p.add_argument("--armoury")
    p = sub.add_parser("status"); p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return _print(C.run(args.manifest, args.out, args.owner, args.armoury))
        return _print(C.status(args.out))
    except (ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

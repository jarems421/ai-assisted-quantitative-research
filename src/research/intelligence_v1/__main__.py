"""One command surface for the intelligence layer.

It is not a research conductor. Commands read supplied artifacts, print a
structured advisory result and write only to an explicit demo directory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import IntelligenceError
from . import comparison as C
from . import evaluation as E
from . import jev as J
from . import knowledge as K
from . import lifecycle as L
from . import providers as P
from . import taxonomy as T


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False, default=str))
    return code


def _load(path):
    if path == "-":
        import sys
        return json.loads(sys.stdin.read())
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m src.research.intelligence_v1",
                                     description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("taxonomy", help="print the deterministic failure table")
    diagnose = sub.add_parser("diagnose", help="interpret one recorded stage result")
    diagnose.add_argument("--record", required=True, help="JSON file or - for stdin")
    diagnose.add_argument("--knowledge", help="root with Armoury or ledger JSONL")
    brief = sub.add_parser("brief", help="build a compact memory brief")
    brief.add_argument("--knowledge", required=True)
    brief.add_argument("--question", required=True)
    brief.add_argument("--tags", default="")
    brief.add_argument("--fingerprint")
    brief.add_argument("--budget", type=int, default=6)
    protocol = sub.add_parser("protocol", help="print an evaluation protocol")
    protocol.add_argument("--arms", default="")
    protocol.add_argument("--batches", type=int, default=20)
    providers = sub.add_parser("providers", help="print the model registry")
    providers.add_argument("--role", default="GENERATION")
    providers.add_argument("--as-of", default=P.VERIFIED_AT)
    demo = sub.add_parser("demo", help="write a synthetic feedback-loop fixture")
    demo.add_argument("--out", required=True)
    compare = sub.add_parser("compare", help="print one operational comparison design")
    compare.add_argument("--protocol", default="GENERATION_LANES")
    compare.add_argument("--batches", type=int, default=8)
    loop = sub.add_parser("loop-demo", help="run the two-investigation feedback demonstration")
    loop.add_argument("--out", required=True)
    sub.add_parser("check", help="verify the package boundaries and registry")
    args = parser.parse_args(argv)
    try:
        if args.command == "taxonomy":
            return _print({"classes": list(T.FAILURE_CLASSES),
                           "statuses": list(T.MECHANISM_STATUSES),
                           "blockers": list(T.MEASUREMENT_BLOCKERS),
                           "authorises": []})
        if args.command == "diagnose":
            index = K.Index.from_root(args.knowledge) if args.knowledge else None
            return _print(J.diagnose(_load(args.record), index))
        if args.command == "brief":
            index = K.Index.from_root(args.knowledge)
            tags = [tag for tag in args.tags.split(",") if tag]
            return _print(L.brief(index, fingerprint=args.fingerprint,
                                  text=args.question, tags=tags, budget=args.budget))
        if args.command == "protocol":
            arms = [arm for arm in args.arms.split(",") if arm] or E.ARMS
            return _print(E.protocol(arms=arms, batches_per_arm=args.batches))
        if args.command == "providers":
            return _print(P.select(args.role, as_of=args.as_of))
        if args.command == "demo":
            return _print(L.demo(args.out))
        if args.command == "compare":
            return _print(C.design(args.protocol, batches=args.batches))
        if args.command == "loop-demo":
            return _print(C.demo_loop(args.out))
        if args.command == "check":
            import src.research.intelligence_v1 as package
            rows = [P.resolve(model_id, as_of=P.VERIFIED_AT) for model_id in sorted(P.MODELS)]
            return _print({"schema": package.SCHEMA, "status": "OK",
                           "banner": package.BANNER,
                           "models": [{"model_id": row["model_id"], "fresh": row["fresh"]}
                                      for row in rows],
                           "taxonomy_classes": len(T.FAILURE_CLASSES),
                           "authorises": []})
    except (IntelligenceError, ValueError, OSError) as error:
        return _print({"status": "REFUSED", "error": str(error), "authorises": []}, 2)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

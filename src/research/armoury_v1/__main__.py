"""Armoury CLI: record stage results, query lessons and brief a new attempt."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import memory as M


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False))
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("record")
    p.add_argument("--memory", required=True); p.add_argument("--result", required=True)
    p.add_argument("--hypothesis", required=True)
    p.add_argument("--lesson", required=True); p.add_argument("--tag", action="append", default=[])
    p = sub.add_parser("query")
    p.add_argument("--memory", required=True); p.add_argument("--tag", action="append", default=[])
    p.add_argument("--term", action="append", default=[]); p.add_argument("--stage")
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("brief")
    p.add_argument("--memory", required=True); p.add_argument("--hypothesis", required=True)
    p.add_argument("--tag", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        memory = M.Memory(args.memory)
        if args.command == "record":
            result = M._loads(Path(args.result).read_bytes())
            entry = M.from_result(result, lesson=args.lesson, tags=args.tag)
            entry["hypothesis_id"] = args.hypothesis
            value = memory.append(entry)
            return _print({"status": "RECORDED", "hash": value["hash"], "seq": value["seq"], "authorises": []})
        if args.command == "query":
            rows = memory.query(tags=args.tag, text_terms=args.term, stage=args.stage, limit=args.limit)
            return _print({"schema": M.VERSION + "_QUERY", "count": len(rows), "rows": rows, "authorises": []})
        value = memory.brief(args.hypothesis, tags=args.tag)
        return _print(value)
    except (ValueError, OSError, KeyError, TypeError) as error:
        return _print({"status": "REFUSED", "reason": str(error), "authorises": []}, 2)


if __name__ == "__main__":
    raise SystemExit(main())

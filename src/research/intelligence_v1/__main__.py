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
from . import diagnosis as DIAG
from . import evaluation as E
from . import evidence_v1 as EV
from . import exposure_v1 as EX
from . import jev as J
from . import knowledge as K
from . import lifecycle as L
from . import providers as P
from . import rating_io as RIO
from . import smoke as S
from . import taxonomy as T


def _print(value, code=0):
    print(json.dumps(value, indent=2, allow_nan=False, default=str))
    return code


def _load(path):
    if path == "-":
        import sys
        return json.loads(sys.stdin.read())
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write(path, value):
    """Write one CLI output once. The shared writer refuses an overwrite."""
    from src.research.artifact_v1 import write_json_once
    write_json_once(Path(path), value)
    return str(path)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m src.research.intelligence_v1",
                                     description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("taxonomy", help="print the deterministic failure table")
    diagnose = sub.add_parser("diagnose", help="interpret one recorded stage result")
    diagnose.add_argument("--record", required=True, help="JSON file or - for stdin")
    diagnose.add_argument("--knowledge", help="root with Armoury or ledger JSONL")
    failure = sub.add_parser("failure", help="evidence-gated diagnosis of one result")
    failure.add_argument("--record", required=True)
    failure.add_argument("--probe", help="MEASUREMENT_PROBE_V001 JSON")
    failure.add_argument("--eligibility", help="LAB_DATASET_ELIGIBILITY_V001 JSON")
    failure.add_argument("--design", help="{\"valid\": true|false, \"reasons\": [...]}")
    failure.add_argument("--quality", help="{\"quality_status\": ..., \"gates\": {...}}")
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
    smoke = sub.add_parser("smoke", help="run one provider activation smoke")
    smoke.add_argument("--routing", required=True, help="PROVIDER_ROUTING_V002 JSON")
    smoke.add_argument("--role", default="GENERATION")
    smoke.add_argument("--out", help="create-once smoke receipt path")
    smoke.add_argument("--reply", help="fixture replies JSON (list or one object)")
    smoke.add_argument("--replay", help="replay store directory or replay rows JSON")
    smoke.add_argument("--live", action="store_true", help="guarded live path")
    smoke.add_argument("--authorisation", help="owner smoke authorisation JSON")
    rating_sheet = sub.add_parser("rating-sheet", help="write one blinded rating sheet")
    rating_sheet.add_argument("--cards", required=True, help="cards JSON file or -")
    rating_sheet.add_argument("--secret", required=True, help="HMAC secret, never written")
    rating_sheet.add_argument("--out", required=True)
    rating_ingest = sub.add_parser("rating-ingest", help="validate closed rating rows")
    rating_ingest.add_argument("--sheet", required=True)
    rating_ingest.add_argument("--rows", required=True)
    rating_ingest.add_argument("--arms", required=True)
    rating_ingest.add_argument("--out", required=True)
    rating_evaluate = sub.add_parser("rating-evaluate", help="run the ITT rating analysis")
    rating_evaluate.add_argument("--sheet", required=True)
    rating_evaluate.add_argument("--rows", required=True)
    rating_evaluate.add_argument("--assignment", required=True)
    rating_evaluate.add_argument("--arms", required=True)
    rating_evaluate.add_argument("--contrasts")
    rating_evaluate.add_argument("--seed", type=int, default=7)
    rating_evaluate.add_argument("--permutations", type=int, default=2000)
    rating_evaluate.add_argument("--out", required=True)
    rating_report = sub.add_parser("rating-report", help="summarise one stored evaluation")
    rating_report.add_argument("--evaluation", required=True)
    evidence_capture = sub.add_parser("evidence-capture",
                                      help="project one cohort from existing artifacts")
    evidence_capture.add_argument("--cohort-id", required=True)
    evidence_capture.add_argument("--out", required=True)
    evidence_capture.add_argument("--objective")
    evidence_capture.add_argument("--assigned-slots")
    evidence_capture.add_argument("--configuration")
    evidence_capture.add_argument("--session", action="append", default=[])
    evidence_capture.add_argument("--execution", action="append", default=[])
    evidence_capture.add_argument("--campaign", action="append", default=[])
    evidence_capture.add_argument("--programme")
    evidence_capture.add_argument("--memory")
    evidence_capture.add_argument("--adaptive")
    evidence_capture.add_argument("--operator-events")
    evidence_verify = sub.add_parser("evidence-verify", help="re-hash one cohort artifact")
    evidence_verify.add_argument("--artifact", required=True)
    exposure_check = sub.add_parser("exposure-check", help="verify an exposure ledger")
    exposure_check.add_argument("--ledger", required=True)
    exposure_report = sub.add_parser("exposure-report", help="summarise an exposure ledger")
    exposure_report.add_argument("--ledger", required=True)
    exposure_record = sub.add_parser("exposure-record", help="append one declared exposure row")
    exposure_record.add_argument("--ledger", required=True)
    exposure_record.add_argument("--event", required=True, help="JSON file or -")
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
        if args.command == "failure":
            value = DIAG.diagnose(_load(args.record),
                                  probe=_load(args.probe) if args.probe else None,
                                  eligibility=(_load(args.eligibility)
                                               if args.eligibility else None),
                                  design=_load(args.design) if args.design else None,
                                  quality=_load(args.quality) if args.quality else None)
            return _print(value)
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
        if args.command == "smoke":
            routing_value = _load(args.routing)
            auth = _load(args.authorisation) if args.authorisation else None
            replies = S.load_replies(args.reply) if args.reply else None
            replay = S.load_replay(args.replay) if args.replay else None
            return _print(S.smoke(routing_value, role=args.role, replies=replies,
                                  replay=replay, live=args.live,
                                  authorisation_value=auth, out=args.out))
        if args.command == "rating-sheet":
            value = RIO.sheet(_load(args.cards), args.secret)
            _write(args.out, value)
            return _print({**value, "out": args.out})
        if args.command == "rating-ingest":
            value = RIO.ingest(_load(args.rows), sheet_value=_load(args.sheet),
                               arms=_load(args.arms))
            _write(args.out, value)
            return _print({**value, "out": args.out})
        if args.command == "rating-evaluate":
            contrasts = _load(args.contrasts) if args.contrasts else None
            rows_value = _load(args.rows)
            if isinstance(rows_value, dict) and isinstance(rows_value.get("rows"), list):
                rows_value = rows_value["rows"]
            value = RIO.evaluate(rows_value, sheet_value=_load(args.sheet),
                                 assignment=_load(args.assignment), arms=_load(args.arms),
                                 contrasts=contrasts, seed=args.seed,
                                 permutations=args.permutations)
            _write(args.out, value)
            return _print({**value, "out": args.out})
        if args.command == "rating-report":
            return _print(RIO.report(_load(args.evaluation)))
        if args.command == "evidence-capture":
            slots = _load(args.assigned_slots) if args.assigned_slots else None
            operator = _load(args.operator_events) if args.operator_events else ()
            value = EV.capture(
                cohort_id=args.cohort_id, out=args.out,
                objective=_load(args.objective) if args.objective else None,
                assigned_slots=slots,
                configuration=_load(args.configuration) if args.configuration else None,
                sessions=args.session, executions=args.execution, campaigns=args.campaign,
                programme=args.programme, memory=args.memory, adaptive=args.adaptive,
                operator_events=operator)
            return _print({**value, "out": args.out})
        if args.command == "evidence-verify":
            return _print(EV.verify(args.artifact))
        if args.command == "exposure-check":
            return _print(EX.verify(args.ledger))
        if args.command == "exposure-report":
            return _print(EX.report(args.ledger))
        if args.command == "exposure-record":
            return _print(EX.append(args.ledger, _load(args.event)))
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

"""Offline source discovery: match an evidence requirement to documented sources.

A search result or a catalogue entry is a candidate, never evidence. The
planner ranks documented access routes against one declared requirement and
records why each route does or does not fit. It performs no request, opens no
credential and grants no rights.

Eligibility is the owner's question. A route the library does not list stays
``UNCONFIRMED`` even when the vendor is well known.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from src.research.artifact_v1 import read_json, write_once
from src.research.spec import canonical, digest

from . import LabError, need

SCHEMA = "EVIDENCE_SOURCE_PLAN_V001"
CATALOGUE_SCHEMA = "EVIDENCE_SOURCE_CATALOGUE_V001"
REQUIREMENT_SCHEMA = "EVIDENCE_REQUIREMENT_V001"
ACCESS_RANK = {"PUBLIC_API": 0, "PUBLIC_DOWNLOAD": 0, "PERSONAL_SUBSCRIPTION": 1,
               "INSTITUTIONAL_SUBSCRIPTION": 2}
ACCESS_CEILING = {"PUBLIC": 0, "PERSONAL": 1, "INSTITUTIONAL": 2}
FREQUENCY_RANK = {"IRREGULAR": 0, "ANNUAL": 1, "QUARTERLY": 2, "MONTHLY": 3, "WEEKLY": 4, "DAILY": 5}
YEAR = re.compile(r"(\d{4})")


def _year(text, where):
    match = YEAR.search(str(text or ""))
    need(match is not None, f"{where}_YEAR")
    return int(match.group(1))


def catalogue(path):
    value = read_json(path)
    need(isinstance(value, dict) and value.get("schema") == CATALOGUE_SCHEMA, "CATALOGUE_SCHEMA")
    need(isinstance(value.get("sources"), list) and value["sources"], "CATALOGUE_SOURCES")
    seen = set()
    for source in value["sources"]:
        need(isinstance(source, dict), "CATALOGUE_ENTRY")
        need(source.get("id") not in seen, f"CATALOGUE_DUPLICATE:{source.get('id')}")
        seen.add(source["id"])
        need(source.get("access") in ACCESS_RANK, f"CATALOGUE_ACCESS:{source.get('id')}")
        need(isinstance(source.get("features"), list) and source["features"], f"CATALOGUE_FEATURES:{source.get('id')}")
        coverage = source.get("coverage")
        need(isinstance(coverage, dict), f"CATALOGUE_COVERAGE:{source.get('id')}")
        _year(coverage.get("start"), f"CATALOGUE_START:{source['id']}")
        need(coverage.get("frequency") in FREQUENCY_RANK, f"CATALOGUE_FREQUENCY:{source.get('id')}")
        licence = source.get("licence")
        need(isinstance(licence, dict) and licence.get("use"), f"CATALOGUE_LICENCE:{source.get('id')}")
        need(source.get("eligibility") in ("PUBLIC", "PERSONAL", "INSTITUTIONAL_UNCONFIRMED",
                                           "CONFIRMED_AVAILABLE"), f"CATALOGUE_ELIGIBILITY:{source['id']}")
    return value


def requirement(value):
    need(isinstance(value, dict), "REQUIREMENT_OBJECT")
    need(value.get("schema") == REQUIREMENT_SCHEMA, "REQUIREMENT_SCHEMA")
    need(isinstance(value.get("id"), str) and value["id"], "REQUIREMENT_ID")
    need(value.get("role") in ("PREDICTOR", "OUTCOME", "CONTEXT", "PRICE", "IDENTIFIER"),
         "REQUIREMENT_ROLE")
    need(isinstance(value.get("features"), list) and value["features"], "REQUIREMENT_FEATURES")
    need(value.get("geography") in ("US", "UK", "EU", "GLOBAL"), "REQUIREMENT_GEOGRAPHY")
    need(value.get("frequency") in FREQUENCY_RANK, "REQUIREMENT_FREQUENCY")
    need(value.get("maximum_access") in ACCESS_CEILING, "REQUIREMENT_ACCESS")
    _year(value.get("start"), "REQUIREMENT_START")
    need(type(value.get("delisted_required", False)) is bool, "REQUIREMENT_DELISTED")
    need(type(value.get("point_in_time_required", False)) is bool, "REQUIREMENT_PIT")
    return value


def _fit(source, requirement):
    """Return (fits, flags). A flag never changes into a licence grant."""
    flags = []
    features = set(source["features"])
    missing = [feature for feature in requirement["features"] if feature not in features]
    if missing:
        return False, [f"FEATURE_MISSING:{','.join(sorted(missing))}"]
    geography = requirement["geography"]
    if source["coverage"].get("geography") not in (geography, "GLOBAL"):
        return False, [f"GEOGRAPHY:{source['coverage'].get('geography')}"]
    if _year(source["coverage"].get("start"), "SOURCE_START") > _year(requirement["start"], "REQ_START"):
        return False, ["COVERAGE_START_TOO_LATE"]
    if FREQUENCY_RANK[source["coverage"]["frequency"]] < FREQUENCY_RANK[requirement["frequency"]]:
        return False, ["FREQUENCY_TOO_LOW"]
    if requirement.get("delisted_required") and not source["coverage"].get("delisted_included"):
        return False, ["DELISTED_NOT_INCLUDED"]
    if requirement.get("point_in_time_required") and source["coverage"].get("point_in_time") == "NOT_POINT_IN_TIME":
        return False, ["NOT_POINT_IN_TIME"]
    if ACCESS_RANK[source["access"]] > ACCESS_CEILING[requirement["maximum_access"]]:
        return False, [f"ACCESS_{source['access']}"]
    if source["eligibility"] == "INSTITUTIONAL_UNCONFIRMED":
        flags.append("ELIGIBILITY_UNCONFIRMED")
    if source["coverage"].get("point_in_time") in ("UNKNOWN", "NOT_POINT_IN_TIME"):
        flags.append("POINT_IN_TIME_UNVERIFIED")
    if (source["licence"].get("redistribution") or "UNKNOWN") == "NOT_PERMITTED":
        flags.append("RAW_PUBLICATION_NOT_PERMITTED")
    return True, flags


def match(entry, sources):
    candidates, rejected = [], []
    for source in sources:
        fits, flags = _fit(source, entry)
        if not fits:
            rejected.append({"source_id": source["id"], "reasons": flags})
            continue
        score = 0
        score += 4 if source["coverage"].get("geography") == entry["geography"] else 0
        score += 3 if entry.get("point_in_time_required") else 0
        score += 2 if entry.get("delisted_required") else 0
        score += 3 if source["access"] in ("PUBLIC_API", "PUBLIC_DOWNLOAD") else 0
        score += 2 if source["eligibility"] == "CONFIRMED_AVAILABLE" else 0
        candidates.append({
            "source_id": source["id"], "name": source["name"], "access": source["access"],
            "eligibility": source["eligibility"], "features": source["features"],
            "coverage": source["coverage"], "licence": source["licence"],
            "evidence": source.get("evidence", ""), "notes": source.get("notes", ""),
            "flags": flags, "score": score,
        })
    candidates.sort(key=lambda item: (-item["score"], item["source_id"]))
    return {"requirement_id": entry["id"], "candidates": candidates,
            "rejected": sorted(rejected, key=lambda item: item["source_id"]),
            "status": "MATCHED" if candidates else "NO_KNOWN_SOURCE"}


def plan(request_path, catalogue_path, out):
    """Write one source plan. Create-once. No request is made."""
    request = read_json(request_path)
    need(isinstance(request, dict) and request.get("schema") == "EVIDENCE_SOURCE_REQUEST_V001",
         "REQUEST_SCHEMA")
    need(isinstance(request.get("requirements"), list) and request["requirements"], "REQUEST_REQUIREMENTS")
    books = catalogue(catalogue_path)
    rows = []
    for entry in request["requirements"]:
        rows.append(match(requirement(entry), books["sources"]))
    primary = None
    for row in rows:
        if row["candidates"]:
            top = row["candidates"][0]
            primary = primary or {"requirement_id": row["requirement_id"], "source_id": top["source_id"],
                                  "requires_owner_confirmation": top["eligibility"] != "CONFIRMED_AVAILABLE"}
    result = {
        "schema": SCHEMA, "request": request.get("request_id"),
        "catalogue_checked_at": books.get("checked_at"),
        "requirements": rows,
        "matched": sum(1 for row in rows if row["status"] == "MATCHED"),
        "unmatched": [row["requirement_id"] for row in rows if row["status"] == "NO_KNOWN_SOURCE"],
        "primary": primary,
        "authorises": [],
        "limitations": [
            "A candidate is a documented access route, not evidence and not a licence grant.",
            "Institutional eligibility is the owner's question; this plan cannot confirm it.",
            "A route that forbids redistribution permits reporting results, not sharing raw data.",
        ],
    }
    out = Path(out)
    need(not out.exists(), "OUTPUT_EXISTS")
    out.parent.mkdir(parents=True, exist_ok=True)
    write_once(out, canonical(result) + b"\n")
    return result

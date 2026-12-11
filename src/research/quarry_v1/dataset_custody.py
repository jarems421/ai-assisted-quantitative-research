"""Dataset-level custody for one licensed or public bulk source version.

A vendor panel's identity is not in doubt in the way a hand-read document's
identity is. Its *version*, licence and coverage are. This record carries those
three facts once per dataset version, with the extract's hash, so a panel does
not need one human claims record per row or per file.

It is not a substitute for Source Retrieval or for a per-document claim. A
hand-read original keeps `QUARRY_RETRIEVAL_CLAIMS_V001`. This record never
certifies that the vendor population is complete or that the numbers are right.

Offline only: no vendor call, credential or download.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.jev_navigation_v1.contracts import need
from src.research.spec import canonical, digest

from . import io

SCHEMA = "QUARRY_DATASET_CUSTODY_V001"
USES = ("RESEARCH_NON_COMMERCIAL", "RESEARCH_ANY", "PUBLIC_DOMAIN", "NOT_PERMITTED")
ACCESS = ("INSTITUTIONAL_SUBSCRIPTION", "PERSONAL_SUBSCRIPTION", "PUBLIC_DOWNLOAD", "PUBLIC_API")
REDISTRIBUTION = ("NOT_PERMITTED", "PERMITTED_WITH_ATTRIBUTION", "PUBLIC_DOMAIN", "UNKNOWN")
POINT_IN_TIME = ("VENDOR_SNAPSHOT", "AS_REPORTED", "NOT_POINT_IN_TIME", "UNKNOWN")
FREQUENCY = ("DAILY", "WEEKLY", "MONTHLY", "QUARTERLY", "ANNUAL", "IRREGULAR")


def _text(value, where, limit=2000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _moment(value, where):
    text = _text(value, where, 40)
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{where}: ISO-8601 timestamp required") from error
    need(moment.tzinfo is not None, f"{where}_TIMEZONE")
    return moment


def _day(value, where):
    text = _text(value, where, 20)
    try:
        date.fromisoformat(text[:10])
    except ValueError as error:
        raise ValueError(f"{where}: YYYY-MM-DD required") from error
    return text[:10]


def _int(value, where, minimum=0):
    need(type(value) is int and value >= minimum, f"{where}_INTEGER")
    return value


def record(value):
    """Validate one custody record. Field names state claims, not certifications."""
    need(isinstance(value, dict), "CUSTODY_OBJECT")
    need(value.get("schema") == SCHEMA, "CUSTODY_SCHEMA")
    dataset_id = _text(value.get("dataset_id"), "DATASET_ID", 120)
    version = _text(str(value.get("version", "")), "VERSION", 40)
    vendor = value.get("vendor")
    need(isinstance(vendor, dict), "VENDOR")
    _text(vendor.get("name"), "VENDOR_NAME", 200)
    _text(vendor.get("product"), "VENDOR_PRODUCT", 400)
    need(vendor.get("delivery") in ("API", "MANUAL_DOWNLOAD", "SFTP", "INSTITUTIONAL_PLATFORM", "PUBLIC_FILE"),
         "VENDOR_DELIVERY")
    licence = value.get("licence")
    need(isinstance(licence, dict), "LICENCE")
    _text(licence.get("name"), "LICENCE_NAME", 400)
    need(licence.get("access") in ACCESS, "LICENCE_ACCESS")
    need(licence.get("use") in USES, "LICENCE_USE")
    need(licence.get("redistribution") in REDISTRIBUTION, "LICENCE_REDISTRIBUTION")
    need(licence.get("users") in ("ONE_NAMED_OWNER", "INSTITUTION", "PUBLIC"), "LICENCE_USERS")
    _text(licence.get("terms_url"), "LICENCE_TERMS_URL", 2000)
    _day(licence.get("terms_checked_at"), "LICENCE_TERMS_CHECKED_AT")
    need(licence.get("terms_sha256") == "UNKNOWN" or _hash(licence.get("terms_sha256"), "LICENCE_TERMS_SHA256"),
         "LICENCE_TERMS_SHA256")
    coverage = value.get("coverage")
    need(isinstance(coverage, dict), "COVERAGE")
    start, end = _day(coverage.get("start"), "COVERAGE_START"), _day(coverage.get("end"), "COVERAGE_END")
    need(start <= end, "COVERAGE_ORDER")
    need(coverage.get("frequency") in FREQUENCY, "COVERAGE_FREQUENCY")
    _int(coverage.get("entities"), "COVERAGE_ENTITIES", 1)
    need(type(coverage.get("delisted_included")) is bool, "COVERAGE_DELISTED")
    need(coverage.get("point_in_time") in POINT_IN_TIME, "COVERAGE_POINT_IN_TIME")
    _text(coverage.get("revision_policy"), "COVERAGE_REVISION_POLICY", 2000)
    receipt = value.get("receipt")
    need(isinstance(receipt, dict), "RECEIPT")
    _moment(receipt.get("received_at"), "RECEIPT_RECEIVED_AT")
    _int(receipt.get("bytes"), "RECEIPT_BYTES", 1)
    _hash(receipt.get("sha256"), "RECEIPT_SHA256")
    _text(receipt.get("extract_name"), "RECEIPT_EXTRACT_NAME", 400)
    limitations = value.get("limitations")
    need(isinstance(limitations, list) and limitations, "LIMITATIONS")
    need(all(isinstance(item, str) and item.strip() and len(item) <= 1000 for item in limitations),
         "LIMITATIONS_TEXT")
    need(value.get("authorises") == [], "CUSTODY_AUTHORISES")
    need(value.get("custody_id") == f"{dataset_id}@{version}", "CUSTODY_ID")
    return value


def _hash(value, where):
    need(isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value),
         f"{where}_SHA256")
    return value


def rights(value):
    """The rights a record establishes. A prohibition is a fact, not an error."""
    return {
        "research_use": value["licence"]["use"] in ("RESEARCH_NON_COMMERCIAL", "RESEARCH_ANY", "PUBLIC_DOMAIN"),
        "redistribution": value["licence"]["redistribution"],
        "raw_publication_permitted": value["licence"]["redistribution"] in
        ("PERMITTED_WITH_ATTRIBUTION", "PUBLIC_DOMAIN"),
        "point_in_time": value["coverage"]["point_in_time"],
        "delisted_included": value["coverage"]["delisted_included"],
        "terms_checked_at": value["licence"]["terms_checked_at"],
    }


def create(value, out):
    """Write one custody record once. A changed version needs its own record."""
    record(value)
    path = Path(out)
    need(not path.exists(), "CUSTODY_EXISTS")
    path.parent.mkdir(parents=True, exist_ok=True)
    io.write(path, canonical(value) + b"\n", raw=True)
    return verify(path)


def verify(path):
    """Re-read the record and report what it establishes. Read-only."""
    raw = io.read(path, 1024 * 1024)
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("CUSTODY_JSON_INVALID") from error
    record(value)
    need(canonical(value) + b"\n" == raw, "CUSTODY_CANONICAL_FORM")
    result = rights(value)
    return {
        "status": "VERIFIED", "schema": SCHEMA, "custody_id": value["custody_id"],
        "dataset_id": value["dataset_id"], "version": value["version"],
        "vendor": value["vendor"], "licence": value["licence"], "coverage": value["coverage"],
        "receipt": value["receipt"], "record_sha256": hashlib.sha256(raw).hexdigest(),
        "usable": result["research_use"],
        "limitations": value["limitations"],
        "certifies_vendor_completeness": False, "authorises": [],
    }


def build(spec_path, out):
    """Build a record from an explicit local JSON specification."""
    value = json.loads(Path(spec_path).read_bytes())
    value = {**value, "schema": SCHEMA,
             "custody_id": f"{_text(value.get('dataset_id'), 'DATASET_ID', 120)}@"
                           f"{_text(str(value.get('version', '')), 'VERSION', 40)}",
             "authorises": []}
    result = create(value, out)
    return {"status": "RECORDED", **result, "recorded_at_utc":
            datetime.now(timezone.utc).isoformat(timespec="microseconds")}

"""Append-only trial ledger and one-shot confirmation record.

Every configuration inspected by a campaign is written here, including failed,
error and repeated configurations. The count feeds multiple-testing controls.
Records are hash-chained; a changed byte refuses.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.spec import canonical

from . import LEDGER_SCHEMA, LabError, need

STAGES = {"CRUCIBLE", "WHETSTONE", "WHETSTONE_TUNE", "TEMPER", "CONFIRMATION"}
STATUSES = {"RUN", "PASS", "FAIL", "ERROR", "SKIP"}
SUCCESS = {"SUPPORTED_ASSOCIATION", "INCREMENTAL_SKILL_SUPPORTED",
           "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}
OUTCOMES = {"PASS", "FAIL", "ERROR"}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _record(value):
    need(isinstance(value, dict), "TRIAL_OBJECT")
    need(set(value) == {"campaign_id", "experiment_id", "family", "stage", "configuration_id",
                        "parameters", "status", "outcome", "trials", "result_sha256", "parent",
                        "failure_class", "selection"}, "TRIAL_FIELDS")
    need(isinstance(value["campaign_id"], str) and value["campaign_id"], "CAMPAIGN_ID")
    need(isinstance(value["experiment_id"], str) and value["experiment_id"], "EXPERIMENT_ID")
    need(isinstance(value["family"], str) and value["family"], "FAMILY")
    need(value["stage"] in STAGES, "STAGE")
    need(isinstance(value["configuration_id"], str) and value["configuration_id"], "CONFIGURATION_ID")
    need(isinstance(value["parameters"], dict), "PARAMETERS")
    need(value["status"] in STATUSES, "STATUS")
    need(value["outcome"] in OUTCOMES, "OUTCOME")
    need(type(value["trials"]) is int and 1 <= value["trials"] <= 100000, "TRIALS")
    need(value["result_sha256"] is None or
         (isinstance(value["result_sha256"], str) and len(value["result_sha256"]) == 64), "RESULT_HASH")
    need(value["parent"] is None or isinstance(value["parent"], str), "PARENT")
    need(value["failure_class"] is None or isinstance(value["failure_class"], str), "FAILURE_CLASS")
    need(type(value["selection"]) is bool, "SELECTION_FLAG")
    return value


class Ledger:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return []
        out = []
        previous = "0" * 64
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            need(line.strip(), f"LEDGER_BLANK_LINE:{number}")
            raw = json.loads(line)
            need(raw.get("schema") == LEDGER_SCHEMA, f"LEDGER_SCHEMA:{number}")
            need(raw.get("seq") == number, f"LEDGER_SEQ:{number}")
            body = raw.get("record")
            _record(body)
            need(raw.get("prev") == previous, f"LEDGER_CHAIN:{number}")
            digest = hashlib.sha256(canonical({"schema": LEDGER_SCHEMA, "seq": number, "prev": previous,
                                               "record": body, "at": raw["at"]})).hexdigest()
            need(raw.get("hash") == digest, f"LEDGER_HASH:{number}")
            previous = digest
            out.append(raw)
        return out

    def append(self, record):
        record = _record(dict(record))
        rows = self.load()
        seq = len(rows) + 1
        prev = rows[-1]["hash"] if rows else "0" * 64
        at = _now()
        digest = hashlib.sha256(canonical({"schema": LEDGER_SCHEMA, "seq": seq, "prev": prev,
                                           "record": record, "at": at})).hexdigest()
        value = {"schema": LEDGER_SCHEMA, "seq": seq, "prev": prev, "record": record,
                 "at": at, "hash": digest}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return value

    def count(self, campaign_id):
        records = [row["record"] for row in self.load() if row["record"]["campaign_id"] == campaign_id]
        stages = {}
        statuses = {}
        outcomes = {}
        failures = {}
        for record in records:
            stages[record["stage"]] = stages.get(record["stage"], 0) + 1
            statuses[record["status"]] = statuses.get(record["status"], 0) + 1
            outcomes[record["outcome"]] = outcomes.get(record["outcome"], 0) + 1
            if record["failure_class"]:
                failures[record["failure_class"]] = failures.get(record["failure_class"], 0) + 1
        return {"campaign_id": campaign_id,
                "configurations": sum(record["trials"] for record in records),
                "records": len(records), "stages": stages,
                "statuses": statuses, "outcomes": outcomes, "failure_classes": failures,
                "selected": sum(1 for r in records if r["selection"]), "authorises": []}

    def configurations(self, campaign_id):
        return [row["record"] for row in self.load()
                if row["record"]["campaign_id"] == campaign_id and row["record"]["selection"]]


def write_confirmation(path, value):
    """Create one confirmation record. The engine refuses a second write."""
    path = Path(path)
    need(isinstance(value, dict), "CONFIRMATION_OBJECT")
    need(value.get("schema") in {"LAB_CONFIRMATION_V001", "LAB_CONFIRMATION_V003"},
         "CONFIRMATION_SCHEMA")
    for key in ("campaign_id", "candidate_configuration_id", "status",
                "selection_range", "confirmation_range", "result_sha256", "recorded_at_utc"):
        need(key in value, f"CONFIRMATION_{key.upper()}")
    if value.get("schema") == "LAB_CONFIRMATION_V003":
        for key in ("deflation_basis", "selection_accounting_sha256", "one_use",
                    "confirmation_dataset_sha256", "claim_grade"):
            need(key in value, f"CONFIRMATION_{key.upper()}")
        need(value["one_use"] is True, "CONFIRMATION_ONE_USE")
    from . import claims as CL
    # One versioned vocabulary. A claim label that the claim module can emit
    # must be writable here, or the scientific result cannot be recorded.
    need(value["status"] in set(CL.STATUSES) | {"NOT_RUN"},
         "CONFIRMATION_STATUS")
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        need(path.read_bytes() == raw, "CONFIRMATION_EXISTS_DIFFERENT")
        return value
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return value

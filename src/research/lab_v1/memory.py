"""Deterministic cross-campaign memory over existing append-only records.

The index is derived, read-only and rebuildable. It reads Armoury entries, typed
memory records and trial-ledger records; it never rewrites them. Ranking is
lexical, tag-based and recency-based. No model score chooses an experiment.

WP-08 adds one typed record. ``MEMORY_RECORD_V002`` carries the mechanism, the
claim hash, the outcome class and the conditions for reconsideration. Its
semantics are strict:

* ``CONFIRMED`` and ``SUPPORTED`` are success. Neither is a prior failure.
* ``SUPPORTED`` is an association. It does not close a mechanism.
* Only ``CONTRADICTED`` together with an observed falsifier closes one.
* ``REJECTED``, ``UNINFORMATIVE``, ``UNRESOLVED`` and ``OPERATIONAL_FAILURE``
  stay distinct, because they ask for different follow-up work.

The one retrieval implementation is ``intelligence_v1.knowledge``. The helpers
below are adapters over it; no second ranking algorithm is added here.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from . import LabError, need
from . import contracts_v003 as CT

RECORD_SCHEMA = "MEMORY_RECORD_V002"
RECORDS_FILE = "records.jsonl"
SUCCESS = {"SUPPORTED_ASSOCIATION", "INCREMENTAL_SKILL_SUPPORTED",
           "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}
SUCCESS_OUTCOMES = {"SUPPORTED", "CONFIRMED"}
OUTCOMES = {"SUPPORTED", "CONTRADICTED", "UNINFORMATIVE", "UNRESOLVED",
            "CONFIRMED", "REJECTED", "OPERATIONAL_FAILURE"}
RECONSIDER = {"NEW_DATASET", "NEW_PERIOD", "NEW_MEASUREMENT", "REGIME_CHANGE", "COST_REGIME"}
WORD = re.compile(r"[a-z0-9_]{3,}")


def _words(text):
    return set(WORD.findall((text or "").lower()))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def fingerprint(mechanism, predictor, outcome):
    """Stable join key for one hypothesis across Scout, claims and results."""
    for name, value in (("mechanism", mechanism), ("predictor", predictor), ("outcome", outcome)):
        need(isinstance(value, str) and value.strip(), f"FINGERPRINT_{name.upper()}")
    body = "|".join(" ".join(value.lower().split()) for value in (mechanism, predictor, outcome))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _load_jsonl(path):
    out = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise LabError(f"MEMORY_JSON:{path.name}:{number}") from error
        if isinstance(value, dict) and isinstance(value.get("entry"), dict):
            out.append(value["entry"])
        elif isinstance(value, dict) and isinstance(value.get("record"), dict):
            out.append(value["record"])
        elif isinstance(value, dict):
            out.append(value)
    return out


def load(root):
    """Read every JSONL memory or ledger file below ``root`` without writing."""
    root = Path(root)
    need(root.exists() and root.is_dir(), "MEMORY_ROOT")
    records = []
    for path in sorted(root.rglob("*.jsonl")):
        for entry in _load_jsonl(path):
            hypothesis = entry.get("hypothesis_id")
            if not isinstance(hypothesis, str) or not hypothesis:
                # A typed record names its investigation instead of a
                # hypothesis id. It is retained under that name.
                hypothesis = entry.get("investigation_id")
            if not isinstance(hypothesis, str) or not hypothesis:
                continue
            records.append({
                "hypothesis_id": hypothesis,
                "fingerprint": entry.get("fingerprint"),
                "stage": entry.get("stage", "UNKNOWN"),
                "classification": entry.get("classification") or entry.get("outcome_class", "UNKNOWN"),
                "outcome_class": entry.get("outcome_class"),
                "failure_class": entry.get("failure_class"),
                "lesson": entry.get("lesson", ""),
                "tags": [tag for tag in entry.get("tags", []) if isinstance(tag, str)],
                "result_sha256": entry.get("result_sha256"),
                "source": str(path.relative_to(root)),
            })
    return records


def load_records(root):
    """Read the typed records in one memory root. Read-only."""
    path = Path(root) / RECORDS_FILE
    if not path.is_file():
        return []
    rows = []
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise LabError(f"MEMORY_RECORD_JSON:{index}") from error
        need(isinstance(value, dict) and value.get("schema") == RECORD_SCHEMA,
             f"MEMORY_RECORD_SCHEMA:{index}")
        rows.append(value)
    return rows


def query(records, text="", tags=(), limit=8):
    need(isinstance(limit, int) and 1 <= limit <= 100, "MEMORY_LIMIT")
    terms, wanted = _words(text), {tag.lower() for tag in tags}
    scored = []
    for index, record in enumerate(records):
        record_tags = {tag.lower() for tag in record["tags"]}
        haystack = " ".join([record["hypothesis_id"], record["lesson"], record["classification"],
                             record["stage"], " ".join(record["tags"])]).lower()
        score = 3 * len(record_tags & wanted) + len(terms & _words(haystack))
        if terms and not (terms & _words(haystack)):
            continue
        if wanted and not (record_tags & wanted):
            continue
        score += (index + 1) / max(len(records), 1)
        scored.append((score, index, record))
    scored.sort(key=lambda item: (-item[0], item[1]))
    rows = []
    for score, _, record in scored[:limit]:
        rows.append({**record, "score": round(score, 6)})
    return {"count": len(scored), "shown": len(rows), "rows": rows, "authorises": []}


def brief(records, hypothesis_fingerprint, tags=(), limit=8):
    """Legacy adapter over the one knowledge retrieval implementation.

    The old shape is retained for callers that still read ``prior_outcomes``
    and ``exact_prior_failures``. The facts come from ``knowledge.Index`` so a
    supported association is not listed as a failure and is not closed.
    """
    from src.research.intelligence_v1 import knowledge as K

    need(hypothesis_fingerprint is None
         or (isinstance(hypothesis_fingerprint, str) and len(hypothesis_fingerprint) == 64),
         "BRIEF_FINGERPRINT")
    rows = [row for row in records
            if isinstance(row.get("hypothesis_id"), str) and row["hypothesis_id"]]
    index = K.Index(rows)
    value = index.brief({"text": "", "tags": list(tags)},
                        fingerprint=hypothesis_fingerprint, budget=limit)
    exact = [row for row in value["prior_failures"]
             if row.get("fingerprint") == hypothesis_fingerprint]
    return {**value, "exact_prior_failures": len(exact),
            "prior_outcomes": value["prior_failures"],
            "note": "Prior records inform design. They do not prove a hypothesis true or false."}


def brief_root(root, hypothesis_fingerprint, tags=(), limit=8):
    """The campaign brief. It is derived from the declared memory root."""
    from src.research.intelligence_v1 import knowledge as K

    index = K.Index.from_root(Path(root))
    return index.brief({"text": "", "tags": list(tags)},
                       fingerprint=hypothesis_fingerprint, budget=limit)


def duplicates(records, hypothesis_fingerprint):
    return [record for record in records if record["fingerprint"] == hypothesis_fingerprint]


def _hash_of(value):
    return CT.content_sha256(value)


def _claim_hash(experiment):
    declared = experiment.get("claim_sha256")
    if isinstance(declared, str) and CT.HASH_PATTERN.fullmatch(declared):
        return declared
    # No reviewed claim hash exists. The content hash names the declared
    # hypothesis; it does not claim that a human reviewed it.
    hypothesis = experiment.get("hypothesis") or {}
    return _hash_of({"hypothesis_id": experiment.get("hypothesis_id"), "hypothesis": hypothesis})


def _sample(result):
    sample = result.get("sample") if isinstance(result.get("sample"), dict) else {}
    n = sample.get("rows_used", sample.get("n", sample.get("observations", 0)))
    periods = sample.get("periods", sample.get("dates", 0))
    return {"n": int(n) if type(n) is int and n >= 0 else 0,
            "periods": int(periods) if type(periods) is int and periods >= 0 else 0}


def _mechanism(experiment):
    hypothesis = experiment.get("hypothesis") or {}
    return {
        "actor": "UNSPECIFIED_IN_EXPERIMENT_DECLARATION",
        "friction": str(hypothesis.get("mechanism") or "UNSPECIFIED"),
        "information_channel": "UNSPECIFIED_IN_EXPERIMENT_DECLARATION",
        "transmission": str(hypothesis.get("predictor") or "UNSPECIFIED"),
        "sign": "DECLARED_POSITIVE",
        "horizon": "DECLARED_IN_STAGE_SPEC",
    }


def _stage_mapping(stage, classification, *, falsifier_observed=False, reason=None):
    """Map one recorded stage outcome through the one canonical table.

    The outcome class is the memory-facing shape. The failure class is the
    taxonomy primary. An unobserved falsifier can never produce
    ``MECHANISM_FALSIFIED``: it maps to ``DIRECTION_CONTRADICTED`` instead.
    """
    from src.research.intelligence_v1 import taxonomy as T

    stage = str(stage or "").upper()
    classification = str(classification or "UNKNOWN").upper()
    if classification in {"ERROR", "INTERRUPTED", "STOPPED", "NOT_RUN", "UNKNOWN"}:
        return "OPERATIONAL_FAILURE", T.OPERATIONAL_FAILURE
    try:
        label = T.classify(stage, classification, reason=reason,
                           falsifier_observed=falsifier_observed is True)
    except ValueError:
        return "UNRESOLVED", T.INSUFFICIENT_STATISTICAL_EVIDENCE
    primary = label["primary"]
    if primary == T.NO_FAILURE_RECORDED:
        return "SUPPORTED", None
    if primary == T.MECHANISM_FALSIFIED:
        return "CONTRADICTED", primary
    if primary == T.DIRECTION_CONTRADICTED:
        return "CONTRADICTED", primary
    if primary == T.OPERATIONAL_FAILURE:
        return "OPERATIONAL_FAILURE", primary
    if primary == T.INSUFFICIENT_STATISTICAL_EVIDENCE:
        return "UNRESOLVED", primary
    return "UNINFORMATIVE", primary


def _reconsider(outcome):
    if outcome in {"SUPPORTED", "CONFIRMED"}:
        return ["NEW_PERIOD"]
    if outcome == "CONTRADICTED":
        return ["NEW_DATASET", "NEW_MEASUREMENT", "REGIME_CHANGE"]
    if outcome == "REJECTED":
        return ["NEW_PERIOD", "NEW_MEASUREMENT", "COST_REGIME"]
    if outcome == "OPERATIONAL_FAILURE":
        return ["NEW_DATASET"]
    return ["NEW_PERIOD", "NEW_MEASUREMENT"]


def memory_record(context, experiment, stage, result):
    """Build one typed record from a terminal stage result.

    ``context`` carries the campaign identity and the declared dataset facts.
    The function writes nothing; ``write_record`` does that once.
    """
    need(isinstance(context, dict), "MEMORY_CONTEXT")
    need(isinstance(result, dict), "MEMORY_RESULT")
    falsifier_observed = result.get("falsifier_observed") is True
    outcome, failure = _stage_mapping(stage, result.get("classification"),
                                      falsifier_observed=falsifier_observed,
                                      reason=result.get("reason"))
    hypothesis = experiment.get("hypothesis") or {}
    result_hash = result.get("result_sha256")
    dataset = result.get("dataset") if isinstance(result.get("dataset"), dict) else {}
    dataset_hash = dataset.get("sha256") or context.get("dataset_sha256")
    need(isinstance(dataset_hash, str) and CT.HASH_PATTERN.fullmatch(dataset_hash),
         "MEMORY_DATASET_HASH")
    identity = "|".join([str(context.get("campaign_id")), str(experiment.get("id")),
                         str(stage).upper(), str(result_hash), outcome])
    record = {
        "schema": RECORD_SCHEMA,
        "record_id": "MEM-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32],
        "programme_id": str(context.get("programme_id") or "UNBOUND_PROGRAMME"),
        "investigation_id": str(experiment.get("hypothesis_id") or experiment.get("id")),
        "claim_sha256": _claim_hash(experiment),
        "mechanism": _mechanism(experiment),
        "predictor": str(hypothesis.get("predictor") or "UNSPECIFIED"),
        "outcome": str(hypothesis.get("outcome") or "UNSPECIFIED"),
        "population": "DECLARED_IN_DATASET_MANIFEST",
        "dataset_sha256": dataset_hash,
        "stage": str(stage).upper(),
        "outcome_class": outcome,
        "failure_class": failure,
        "falsifier_observed": falsifier_observed,
        "direction_contradicted": outcome == "CONTRADICTED",
        "statistical_evidence": {
            "sample": _sample(result),
            "power": result.get("power"),
            "classification": str(result.get("classification") or "UNKNOWN"),
        },
        "evidence_grade": str(context.get("fixture") or "SYNTHETIC"),
        "blockers": [],
        "sample": _sample(result),
        "cost_sensitivity": str(result.get("cost_sensitivity") or "NOT_COMPUTED"),
        "reconsider_if": _reconsider(outcome),
        "source_refs": [result_hash] if isinstance(result_hash, str) and CT.HASH_PATTERN.fullmatch(result_hash) else [],
        "created_at": _now(),
        "authorises": [],
    }
    declared_fingerprint = _fingerprint_or_none(experiment)
    if declared_fingerprint is not None:
        record["fingerprint"] = declared_fingerprint
    return seal(record)


def confirmation_record(context, experiment, confirmation):
    """Build the one record for a confirmation outcome."""
    need(isinstance(confirmation, dict), "MEMORY_CONFIRMATION")
    status = str(confirmation.get("status") or "NOT_RUN").upper()
    if status == "CONFIRMED":
        outcome, failure = "CONFIRMED", None
    elif status == "EXPLORATORY_CONFIRMED":
        # An exploratory pass is an association at the exploratory grade. It is
        # not a confirmatory result and it does not close a mechanism.
        outcome, failure = "SUPPORTED", None
    elif status == "SUPPORTED_BELOW_DECLARED_EFFECT":
        # The predictive test passed, but the estimate is smaller than the
        # declared minimum effect. It is not a confirmed effect of that size.
        outcome, failure = "SUPPORTED", None
    elif status == "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE":
        # The point estimate reaches the declared effect but the interval does
        # not. This is a supported association, never a confirmed magnitude.
        outcome, failure = "SUPPORTED", None
    elif status == "EVIDENCE_AGAINST_DECLARED_MAGNITUDE":
        # The interval excludes the declared magnitude. This is not a failed
        # predictive test and not economic falsification of the mechanism.
        outcome, failure = "UNINFORMATIVE", "DECLARED_MAGNITUDE_NOT_SUPPORTED"
    elif status == "MAGNITUDE_UNCERTAIN":
        outcome, failure = "UNRESOLVED", "MAGNITUDE_UNCERTAIN"
    elif status == "UNDERPOWERED":
        outcome, failure = "UNRESOLVED", "INSUFFICIENT_STATISTICAL_EVIDENCE"
    elif status == "NOT_COMPUTED":
        # No usable estimate is unresolved, not an operational crash.
        outcome, failure = "UNRESOLVED", "NO_USABLE_ESTIMATE"
    elif status == "REJECTED":
        outcome, failure = "REJECTED", "INSUFFICIENT_STATISTICAL_EVIDENCE"
    elif status in {"INTERRUPTED", "ABANDONED", "OPERATIONAL_FAILURE"}:
        outcome, failure = "OPERATIONAL_FAILURE", status
    else:
        # An unknown label must fail validation. It must never become a
        # success, a rejection or an operational failure by default.
        need(False, "MEMORY_CONFIRMATION_STATUS")
    dataset = confirmation.get("confirmation_dataset_sha256") or context.get("dataset_sha256")
    need(isinstance(dataset, str) and CT.HASH_PATTERN.fullmatch(dataset),
         "MEMORY_CONFIRMATION_DATASET")
    refs = [value for value in (confirmation.get("result_sha256"),
                                confirmation.get("whetstone_result_sha256"),
                                confirmation.get("temper_result_sha256"))
            if isinstance(value, str) and CT.HASH_PATTERN.fullmatch(value)]
    identity = "|".join([str(context.get("campaign_id")), str(experiment.get("id")),
                         "CONFIRMATION", str(confirmation.get("result_sha256")), outcome])
    record = {
        "schema": RECORD_SCHEMA,
        "record_id": "MEM-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32],
        "programme_id": str(context.get("programme_id") or "UNBOUND_PROGRAMME"),
        "investigation_id": str(experiment.get("hypothesis_id") or experiment.get("id")),
        "claim_sha256": _claim_hash(experiment),
        "mechanism": _mechanism(experiment),
        "predictor": str((experiment.get("hypothesis") or {}).get("predictor") or "UNSPECIFIED"),
        "outcome": str((experiment.get("hypothesis") or {}).get("outcome") or "UNSPECIFIED"),
        "population": "DECLARED_IN_CONFIRMATION_PANEL",
        "dataset_sha256": dataset,
        "stage": "CONFIRMATION",
        "outcome_class": outcome,
        "failure_class": failure,
        "evidence_grade": str(context.get("fixture") or "SYNTHETIC"),
        "blockers": [],
        "sample": {"n": int(confirmation.get("handoff_rows") or 0), "periods": 0},
        "cost_sensitivity": "DECLARED_IN_CONFIRMATION_SPEC",
        "reconsider_if": _reconsider(outcome),
        "source_refs": refs,
        "created_at": _now(),
        "authorises": [],
    }
    declared_fingerprint = _fingerprint_or_none(experiment)
    if declared_fingerprint is not None:
        record["fingerprint"] = declared_fingerprint
    return seal(record)


def _fingerprint_or_none(experiment):
    hypothesis = experiment.get("hypothesis") or {}
    if all(hypothesis.get(key) for key in ("mechanism", "predictor", "outcome")):
        value = fingerprint(hypothesis["mechanism"], hypothesis["predictor"], hypothesis["outcome"])
        return value
    declared = experiment.get("fingerprint")
    if isinstance(declared, str) and CT.HASH_PATTERN.fullmatch(declared):
        return declared
    return None


def seal(record):
    """Return the record with its content hash. The hash field is not hashed."""
    body = {key: value for key, value in record.items() if key != "record_sha256"}
    value = {**body, "record_sha256": CT.content_sha256(body)}
    CT.validate(RECORD_SCHEMA, value)
    return value


def write_record(root, record):
    """Append one typed record once. Return RECORDED or ALREADY_RECORDED.

    A record id is write-once. A second record with the same id and different
    content is refused, never merged.
    """
    root = Path(root)
    need(root.is_dir(), "MEMORY_ROOT_UNWRITABLE")
    value = seal(dict(record))
    path = root / RECORDS_FILE
    lock = root / (RECORDS_FILE + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise LabError("MEMORY_LOCKED: inspect the interrupted writer; never remove the lock blindly") from error
    try:
        existing = load_records(root)
        for row in existing:
            if row.get("record_id") == value["record_id"]:
                if row == value:
                    return "ALREADY_RECORDED"
                raise LabError(f"MEMORY_RECORD_CHANGED:{value['record_id']}")
        raw = (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
        with path.open("ab") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        os.close(fd)
        lock.unlink()
    return "RECORDED"

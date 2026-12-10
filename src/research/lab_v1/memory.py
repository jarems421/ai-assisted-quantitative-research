"""Deterministic cross-campaign memory over existing append-only records.

The index is derived, read-only and rebuildable. It reads Armoury entries and
trial-ledger records; it never rewrites them. Ranking is lexical, tag-based and
recency-based. No model score chooses an experiment.

A future Jev or retrieval layer can read this index, but cannot change its
facts or promote a model opinion into a record.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from . import LabError, need

SUCCESS = {"SUPPORTED_ASSOCIATION", "INCREMENTAL_SKILL_SUPPORTED",
           "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}
WORD = re.compile(r"[a-z0-9_]{3,}")


def _words(text):
    return set(WORD.findall((text or "").lower()))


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
                continue
            records.append({
                "hypothesis_id": hypothesis,
                "fingerprint": entry.get("fingerprint"),
                "stage": entry.get("stage", "UNKNOWN"),
                "classification": entry.get("classification", "UNKNOWN"),
                "lesson": entry.get("lesson", ""),
                "tags": [tag for tag in entry.get("tags", []) if isinstance(tag, str)],
                "failure_class": entry.get("failure_class"),
                "result_sha256": entry.get("result_sha256"),
                "source": str(path.relative_to(root)),
            })
    return records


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
    """Prior failures and blockers that may inform a new attempt."""
    need(isinstance(hypothesis_fingerprint, str) and len(hypothesis_fingerprint) == 64,
         "BRIEF_FINGERPRINT")
    failed = [record for record in records if record["classification"] not in SUCCESS]
    exact = [record for record in failed if record["fingerprint"] == hypothesis_fingerprint]
    related = query(failed, tags=tags, limit=limit)["rows"] if tags else []
    merged, seen = [], set()
    for record in exact + related:
        key = (record["hypothesis_id"], record["stage"], record["classification"])
        if key not in seen:
            seen.add(key)
            merged.append(record)
    return {"fingerprint": hypothesis_fingerprint, "exact_prior_failures": len(exact),
            "prior_outcomes": merged[:limit], "count": len(merged), "authorises": [],
            "note": "Prior records inform design. They do not prove a hypothesis true or false."}


def duplicates(records, hypothesis_fingerprint):
    return [record for record in records if record["fingerprint"] == hypothesis_fingerprint]

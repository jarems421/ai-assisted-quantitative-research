"""Typed, derived research memory over existing append-only records.

This is an index, not a second store. It reads Armoury entries and Lab trial
ledger records, derives a typed view and writes nothing. The native records
stay the source of truth; a corrupt or incomplete record is reported, never
repaired.

Retrieval is deterministic: exact fingerprint, measurement blocker, tag,
lexical relevance and recency. Every row carries its score components so a
consumer can audit why memory was shown. No model ranks a record.

The brief is the interface Scout and Jev consume. It never says that a failed
experiment proves a mechanism false.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

from src.research.spec import digest

from . import IntelligenceError, need
from . import taxonomy as T

SCHEMA = "RESEARCH_KNOWLEDGE_V001"
BRIEF_SCHEMA = "RESEARCH_MEMORY_BRIEF_V001"
_TOKEN = re.compile(r"[a-z0-9_]{3,}")
_STOP = {"the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
         "not", "but", "has", "have", "its", "into", "than", "then", "they", "their",
         "after", "before", "does", "did", "can", "may", "when", "which", "will",
         "would", "could", "should", "over", "under", "between", "within", "each",
         "more", "less", "very", "also", "such", "only", "same", "other", "both"}
_SUCCESS = T.SUCCESS_CLASSES
_BLOCKER_SET = set(T.MEASUREMENT_BLOCKERS)


def _tokens(text):
    return [word for word in _TOKEN.findall(str(text or "").lower()) if word not in _STOP]


def _unique(values):
    out, seen = [], set()
    for value in values:
        if isinstance(value, str) and value and value not in seen:
            seen.add(value)
            out.append(value)
    return out


def _text(value, limit=4000):
    return str(value if value is not None else "").strip()[:limit]


def _when(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def load_jsonl(path):
    """Read Armoury envelopes or ledger rows. Malformed lines are refused."""
    path = Path(path)
    need(path.is_file(), f"KNOWLEDGE_FILE:{path.name}")
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise IntelligenceError(f"KNOWLEDGE_JSON:{path.name}:{number}") from error
        if isinstance(value, dict) and isinstance(value.get("entry"), dict):
            rows.append({"source_file": str(path), "envelope": value, **value["entry"]})
        elif isinstance(value, dict) and isinstance(value.get("record"), dict):
            rows.append({"source_file": str(path), **value["record"]})
        elif isinstance(value, dict):
            rows.append({"source_file": str(path), **value})
    return rows


def derive(record):
    """Build one typed knowledge record from an Armoury or ledger record."""
    need(isinstance(record, dict), "KNOWLEDGE_RECORD_OBJECT")
    hypothesis = (_text(record.get("hypothesis_id"), 200)
                  or _text(record.get("experiment_id"), 200)
                  or _text(record.get("investigation_id"), 200)
                  or _text(record.get("native_id"), 200))
    need(hypothesis, "KNOWLEDGE_HYPOTHESIS_ID")
    if record.get("schema") == "MEMORY_RECORD_V002":
        return _derive_memory(record, hypothesis)
    stage = _text(record.get("stage"), 40).upper() or "CAMPAIGN"
    parameters = record.get("parameters") if isinstance(record.get("parameters"), dict) else {}
    # A Lab ledger row names the scientific classification inside parameters.
    # Reading only the top-level outcome would turn a supported Temper result
    # into an uninformative PASS row.
    classification = (_text(record.get("classification"), 120)
                      or _text(parameters.get("classification"), 120)
                      or _text(record.get("outcome"), 40)
                      or "UNKNOWN").upper()
    reason = record.get("reason") or record.get("failure_reason")
    recorded_class = record.get("failure_class")
    if isinstance(recorded_class, list):
        recorded_class = recorded_class[0] if recorded_class else None
    if isinstance(recorded_class, str) and recorded_class.upper() not in T.FAILURE_CLASSES:
        recorded_class = None
    try:
        label = T.classify(stage, classification, reason=reason,
                           falsifier_observed=record.get("falsifier_observed") is True)
    except ValueError as error:
        raise IntelligenceError(f"KNOWLEDGE_UNMAPPED:{stage}:{classification}") from error
    derived = label["primary"]
    # The taxonomy is authoritative. A stored class is retained only as a
    # recorded claim, with a mismatch flag; it cannot relabel an uninformative
    # test as mechanism falsification.
    primary = derived
    if primary not in T.FAILURE_CLASSES and primary != T.NO_FAILURE_RECORDED:
        primary = derived
    mechanism = _text(record.get("mechanism"), 1200)
    predictor = _text(record.get("predictor"), 600)
    outcome = _text(record.get("outcome_variable") or record.get("outcome"), 600)
    tags = _unique(record.get("tags", []) if isinstance(record.get("tags"), list) else [])
    fingerprint = _text(record.get("fingerprint"), 64) or _tag_value(tags, "fp")
    if fingerprint is not None and (len(fingerprint) != 64
                                   or any(c not in "0123456789abcdef" for c in fingerprint)):
        fingerprint = None
    if fingerprint is None and mechanism and predictor and outcome:
        body = "|".join(" ".join(value.lower().split()) for value in (mechanism, predictor, outcome))
        fingerprint = hashlib.sha256(body.encode("utf-8")).hexdigest()
    blockers = [value for value in record.get("measurement_blockers", []) if value in _BLOCKER_SET]
    for tag in record.get("tags", []) if isinstance(record.get("tags"), list) else []:
        if isinstance(tag, str) and tag.lower().startswith("blocker:"):
            value = tag.split(":", 1)[1].strip()
            if value in _BLOCKER_SET and value not in blockers:
                blockers.append(value)
    config = record.get("parameters") if isinstance(record.get("parameters"), dict) else record.get("config")
    at = record.get("at") or record.get("created_at_utc") or record.get("recorded_at_utc")
    result_hash = _text(record.get("result_sha256"), 64)
    if result_hash and (len(result_hash) != 64 or any(c not in "0123456789abcdef" for c in result_hash)):
        result_hash = ""
    return {
        "schema": SCHEMA,
        "hypothesis_id": hypothesis,
        "native_id": _text(record.get("native_id"), 200) or None,
        "stage": stage,
        "classification": classification,
        "fingerprint": fingerprint,
        "mechanism": mechanism or None,
        "predictor": predictor or None,
        "outcome_variable": outcome or None,
        "family": _text(record.get("family"), 120) or _family_of(tags),
        "failure": label,
        "failure_class": primary,
        "recorded_failure_class": (recorded_class or "").upper() or None,
        "failure_class_mismatch": bool(recorded_class) and (recorded_class or "").upper() != derived,
        "mechanism_status": label["mechanism_status"],
        "measurement_blockers": blockers,
        "lesson": _text(record.get("lesson"), 2000),
        "tags": tags,
        "config": config if isinstance(config, dict) else None,
        "trials": record.get("trials") if isinstance(record.get("trials"), int) else None,
        "dataset_sha256": _text(record.get("dataset_sha256"), 64) or None,
        "result_sha256": result_hash or None,
        "parent": _text(record.get("parent"), 200) or None,
        "source": _text(record.get("source_route") or record.get("source_name")
                        or record.get("source_label"), 400) or None,
        "source_file": _text(record.get("source_file"), 400) or None,
        "at": _text(at, 60) or None,
        "success": classification in _SUCCESS,
        "closed_mechanism": False,
        "claim_sha256": _text(record.get("claim_sha256"), 64) or None,
        "reconsider_if": _unique(record.get("reconsider_if", [])
                                 if isinstance(record.get("reconsider_if"), list) else []),
    }


def _derive_memory(record, hypothesis):
    """Derive one typed view of MEMORY_RECORD_V002.

    The typed record states its outcome class. It does not go through a stage
    table, because CONFIRMED and SUPPORTED are different objects from a stage
    PASS and must not be re-labelled as failures.
    """
    outcome = _text(record.get("outcome_class"), 40).upper()
    need(outcome in {"SUPPORTED", "CONTRADICTED", "UNINFORMATIVE", "UNRESOLVED",
                     "CONFIRMED", "REJECTED", "OPERATIONAL_FAILURE"}, "KNOWLEDGE_OUTCOME")
    failure_class = record.get("failure_class")
    if failure_class is not None:
        failure_class = _text(failure_class, 80).upper()
        need(failure_class in T.FAILURE_CLASSES, "KNOWLEDGE_FAILURE_CLASS")
    falsifier = record.get("falsifier_observed") is True
    direction = outcome == "CONTRADICTED"
    # The stored failure class is not proof of an observed falsifier. A legacy
    # record that says MECHANISM_FALSIFIED without the flag is read as a
    # direction contradiction, which is the weaker claim it actually supports.
    closed = direction and falsifier and failure_class == T.MECHANISM_FALSIFIED
    if failure_class == T.MECHANISM_FALSIFIED and not falsifier:
        failure_class = (T.DIRECTION_CONTRADICTED if direction
                         else T.INSUFFICIENT_STATISTICAL_EVIDENCE)
    success = outcome in {"SUPPORTED", "CONFIRMED"}
    mechanism = record.get("mechanism") if isinstance(record.get("mechanism"), dict) else {}
    mechanism_text = "; ".join(
        f"{key}: {value}" for key, value in sorted(mechanism.items())
        if isinstance(value, str) and value and not value.startswith("UNSPECIFIED")) or None
    primary = failure_class or T.NO_FAILURE_RECORDED
    status = ("MECHANISM_CONTRADICTED_BY_THIS_TEST" if closed
              else "MECHANISM_NOT_CONTRADICTED" if success else "MECHANISM_NOT_TESTED")
    failure = {"schema": T.VERSION, "stage": _text(record.get("stage"), 40).upper(),
               "classification": outcome, "primary": primary,
               "failure_classes": [] if failure_class is None else [failure_class],
               "mechanism_status": status,
               "explanation": ("The typed record states a contradiction with an observed "
                               "falsifier." if closed else
                               "The typed record states no observed mechanism falsifier."),
               "direction_contradicted": direction,
               "mechanism_falsified": closed, "falsifier_observed": falsifier,
               "authorises": []}
    return {
        "schema": SCHEMA, "hypothesis_id": hypothesis,
        "native_id": _text(record.get("record_id"), 200) or None,
        "stage": _text(record.get("stage"), 40).upper() or "CAMPAIGN",
        "classification": outcome, "outcome_class": outcome,
        "fingerprint": _text(record.get("fingerprint"), 64) or None,
        "mechanism": mechanism_text, "predictor": _text(record.get("predictor"), 600) or None,
        "outcome_variable": _text(record.get("outcome"), 600) or None,
        "family": _family_of([tag for tag in record.get("tags", []) if isinstance(tag, str)]) or None,
        "failure": failure, "failure_class": primary,
        "recorded_failure_class": failure_class, "failure_class_mismatch": False,
        "mechanism_status": status,
        "measurement_blockers": [value for value in record.get("blockers", [])
                                 if value in _BLOCKER_SET],
        "lesson": _text(record.get("cost_sensitivity"), 2000),
        "tags": _unique(record.get("tags", []) if isinstance(record.get("tags"), list) else []),
        "config": None, "trials": None,
        "dataset_sha256": _text(record.get("dataset_sha256"), 64) or None,
        "result_sha256": (record.get("source_refs") or [None])[0],
        "parent": None, "source": "MEMORY_RECORD_V002", "source_file": None,
        "at": _text(record.get("created_at"), 60) or None,
        "success": success, "closed_mechanism": closed,
        "claim_sha256": _text(record.get("claim_sha256"), 64) or None,
        "reconsider_if": _unique(record.get("reconsider_if", [])
                                 if isinstance(record.get("reconsider_if"), list) else []),
        "source_refs": _unique(record.get("source_refs", [])
                               if isinstance(record.get("source_refs"), list) else []),
    }


def _tag_value(tags, prefix):
    for tag in tags:
        if tag.lower().startswith(prefix + ":"):
            value = tag.split(":", 1)[1].strip()
            return value or None
    return None


def _family_of(tags):
    for tag in tags:
        if tag.lower().startswith("family:"):
            return tag.split(":", 1)[1].strip()
    return None


def _recency_rank(records):
    stamps = {}
    for record in records:
        parsed = _when(record.get("at"))
        if parsed is not None:
            stamps[record.get("hypothesis_id")] = parsed
    order = {key: index for index, (key, _) in enumerate(
        sorted(stamps.items(), key=lambda item: (item[1], item[0])))}
    total = max(len(order) - 1, 1)
    return {key: (index / total) for key, index in order.items()}, len(order)


class Index:
    """Read-only typed index. Construct from records; no file is written."""

    def __init__(self, records):
        need(isinstance(records, (list, tuple)), "KNOWLEDGE_RECORDS")
        self.skipped = 0
        self.records = [derive(record) for record in records]
        self.records.sort(key=lambda row: (row["at"] or "", row["hypothesis_id"], row["stage"]))
        self._recency, self._recency_n = _recency_rank(self.records)
        self._df = {}
        for record in self.records:
            for token in set(self._tokens_of(record)):
                self._df[token] = self._df.get(token, 0) + 1

    @classmethod
    def from_paths(cls, paths):
        records, skipped = [], 0
        for path in paths:
            for row in load_jsonl(path):
                if not (row.get("hypothesis_id") or row.get("experiment_id")
                        or row.get("investigation_id") or row.get("native_id")):
                    skipped += 1
                    continue
                try:
                    derive(row)
                except IntelligenceError:
                    # A ledger row with no scientific classification (for
                    # example a tuning entry) is counted as skipped, not fatal.
                    skipped += 1
                    continue
                records.append(row)
        index = cls(records)
        index.skipped = skipped
        return index

    @classmethod
    def from_root(cls, root):
        root = Path(root)
        need(root.is_dir(), "KNOWLEDGE_ROOT")
        return cls.from_paths(sorted(root.rglob("*.jsonl")))

    def _tokens_of(self, record):
        return _tokens(" ".join(filter(None, [record.get("mechanism"), record.get("predictor"),
                                              record.get("outcome_variable"), record.get("lesson"),
                                              record.get("family")])))

    def _bm25(self, query_tokens, record):
        if not query_tokens:
            return 0.0
        document = self._tokens_of(record)
        if not document:
            return 0.0
        n = max(len(self.records), 1)
        avg = max(sum(len(self._tokens_of(row)) for row in self.records) / n, 1.0)
        score = 0.0
        for token in set(query_tokens):
            tf = document.count(token)
            if not tf:
                continue
            df = self._df.get(token, 0)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            score += idf * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * len(document) / avg))
        return score

    def query(self, subject=None, *, text="", tags=(), fingerprint=None, stage=None,
              failure_class=None, blockers=(), budget=8):
        """Rank records. Returns score components, not only an order."""
        need(isinstance(budget, int) and 1 <= budget <= 100, "KNOWLEDGE_BUDGET")
        if isinstance(subject, dict):
            text = str(subject.get("text") or text)
            tags = subject.get("tags") or tags
            fingerprint = subject.get("fingerprint") or fingerprint
            stage = subject.get("stage") or stage
            failure_class = subject.get("failure_class") or failure_class
            blockers = subject.get("measurement_blockers") or blockers
            mechanism = subject.get("mechanism")
            if isinstance(mechanism, str):
                text = f"{text} {mechanism}".strip()
        wanted_tags = {tag.lower() for tag in tags if isinstance(tag, str)}
        wanted_blockers = {value for value in blockers if value in _BLOCKER_SET}
        query_tokens = _tokens(text)
        scored = []
        for record in self.records:
            if stage and record["stage"] != str(stage).upper():
                continue
            if failure_class and record["failure_class"] != str(failure_class).upper():
                continue
            exact = 10.0 if fingerprint and record["fingerprint"] == fingerprint else 0.0
            tag_hits = len(wanted_tags & {tag.lower() for tag in record["tags"]})
            blocker_hits = len(wanted_blockers & set(record["measurement_blockers"]))
            lexical = min(5.0, self._bm25(query_tokens, record))
            recency = 1.5 * self._recency.get(record["hypothesis_id"], 0.0) if self._recency_n > 1 else 0.0
            if not (exact or tag_hits or blocker_hits or lexical):
                continue
            components = {"exact_fingerprint": round(exact, 6), "tags": round(2.0 * tag_hits, 6),
                          "measurement_blockers": round(2.5 * blocker_hits, 6),
                          "lexical": round(lexical, 6), "recency": round(recency, 6)}
            total = round(sum(components.values()), 6)
            why = [name for name, value in components.items() if value > 0]
            scored.append((total, record["hypothesis_id"], record["stage"], record["classification"],
                           record, components, why))
        scored.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))
        rows = [{**item[4], "score": item[0], "score_components": item[5], "why": item[6]}
                for item in scored[:budget]]
        return {"schema": SCHEMA, "count": len(scored), "shown": len(rows), "rows": rows,
                "authorises": []}

    def brief(self, subject=None, *, fingerprint=None, text="", tags=(), budget=6):
        """A compact memory brief for Scout or Jev. It never asserts a finding."""
        need(isinstance(budget, int) and 1 <= budget <= 20, "BRIEF_BUDGET")
        subject_blockers = ()
        if isinstance(subject, dict):
            fingerprint = subject.get("fingerprint") or fingerprint
            text = str(subject.get("text") or text)
            tags = subject.get("tags") or tags
            subject_blockers = tuple(subject.get("measurement_blockers") or ())
        if fingerprint is not None:
            need(isinstance(fingerprint, str) and len(fingerprint) == 64
                 and all(c in "0123456789abcdef" for c in fingerprint), "BRIEF_FINGERPRINT")
        ranked = self.query(text=text, tags=tags, fingerprint=fingerprint,
                            blockers=subject_blockers, budget=max(budget * 4, 20))["rows"]
        related = self.query(text=text, tags=tags, budget=max(budget * 4, 20))["rows"]
        merged, seen = [], set()
        for row in ranked + related:
            key = (row["hypothesis_id"], row["stage"], row["classification"], row["result_sha256"])
            if key not in seen:
                seen.add(key)
                merged.append(row)
        # A successful association is not a closed mechanism. Only a typed
        # CONTRADICTED record with an observed falsifier closes one.
        closed = [{"fingerprint": row["fingerprint"], "hypothesis_id": row["hypothesis_id"],
                   "stage": row["stage"], "classification": row["classification"],
                   "mechanism": row["mechanism"], "claim_sha256": row.get("claim_sha256"),
                   "reconsider_if": row.get("reconsider_if", []),
                   "result_sha256": row["result_sha256"]}
                  for row in merged if row.get("closed_mechanism")][:budget]
        failures = [row for row in merged
                    if not row["success"] and not row.get("closed_mechanism")]
        blockers = {}
        for row in failures:
            for blocker in row["measurement_blockers"]:
                blockers[blocker] = blockers.get(blocker, 0) + 1
        blocker_rows = [{"blocker": key, "count": value}
                        for key, value in sorted(blockers.items(), key=lambda item: (-item[1], item[0]))][:budget]
        sources = {}
        for row in failures:
            if row["failure_class"] == T.SOURCE_UNAVAILABLE and row["source"]:
                sources[row["source"]] = sources.get(row["source"], 0) + 1
        source_rows = [{"source": key, "count": value}
                       for key, value in sorted(sources.items(), key=lambda item: (-item[1], item[0]))][:budget]
        unresolved = self.unresolved(budget=max(budget * 3, 20), fingerprint=fingerprint)
        unresolved_rows = unresolved["rows"]
        if fingerprint is None:
            matched = {row["fingerprint"] for row in merged if row["fingerprint"]}
            unresolved_rows = [row for row in unresolved_rows
                               if row["fingerprint"] in matched or row["fingerprint"] is None]
        body = {
            "schema": BRIEF_SCHEMA,
            "hypothesis_fingerprint": fingerprint,
            "closed_mechanisms": closed,
            # A supported or confirmed result is prior evidence, not a failure.
            # It is carried with its mechanism so a later campaign can build on
            # what was learned, not only on what failed.
            "prior_evidence": [{"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                                "classification": row["classification"],
                                "outcome_class": row.get("outcome_class") or row["classification"],
                                "mechanism": row.get("mechanism"),
                                "predictor": row.get("predictor"),
                                "outcome": row.get("outcome"),
                                "claim_sha256": row.get("claim_sha256"),
                                "result_sha256": row["result_sha256"],
                                "reconsider_if": row.get("reconsider_if", [])}
                               for row in merged
                               if row["success"] and not row.get("closed_mechanism")][:budget],
            "prior_failures": [{"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                                "classification": row["classification"],
                                "outcome_class": row.get("outcome_class") or row["classification"],
                                "failure_class": row["failure_class"],
                                "mechanism_status": row["mechanism_status"],
                                "measurement_blockers": row["measurement_blockers"],
                                "lesson": row["lesson"], "result_sha256": row["result_sha256"],
                                "fingerprint": row.get("fingerprint"),
                                "claim_sha256": row.get("claim_sha256"),
                                "reconsider_if": row.get("reconsider_if", []),
                                "source_refs": row.get("source_refs", [])}
                               for row in failures[:budget]],
            "recurring_blockers": blocker_rows,
            "blocked_sources": source_rows,
            "unresolved_questions": unresolved_rows[:budget],
            "conflicts": [row for row in self.conflicts()["rows"]
                          if row["fingerprint"] in {record["fingerprint"] for record in merged}][:budget],
            "count": len(merged),
            "authorises": [],
            "note": ("Prior outcomes inform design. A failed experiment does not prove "
                     "the economic mechanism false."),
        }
        body["brief_sha256"] = digest(body)
        return body

    def duplicates(self, *, fingerprint=None, mechanism=None, threshold=0.8, budget=20):
        need(0.0 < threshold <= 1.0, "DUPLICATE_THRESHOLD")
        exact = [row for row in self.records if fingerprint and row["fingerprint"] == fingerprint]
        near = []
        if isinstance(mechanism, str) and mechanism.strip():
            target = set(_tokens(mechanism))
            for row in self.records:
                body = " ".join(filter(None, [row["mechanism"], row["predictor"], row["outcome_variable"]]))
                if not body:
                    continue
                other = set(_tokens(body))
                if not target or not other:
                    continue
                similarity = len(target & other) / len(target | other)
                if similarity >= threshold:
                    near.append({"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                                 "fingerprint": row["fingerprint"], "similarity": round(similarity, 6),
                                 "mechanism": row["mechanism"], "result_sha256": row["result_sha256"]})
        near.sort(key=lambda row: (-row["similarity"], row["hypothesis_id"], row["stage"]))
        return {"schema": SCHEMA, "exact": exact[:budget], "near": near[:budget],
                "count": len(exact) + len(near), "threshold": threshold,
                "note": "A duplicate flag is a review prompt, never an automatic rejection.",
                "authorises": []}

    def conflicts(self):
        groups = {}
        for row in self.records:
            if row["fingerprint"]:
                groups.setdefault((row["fingerprint"], row["stage"]), []).append(row)
        rows = []
        for (fingerprint, stage), records in sorted(groups.items()):
            successes = [row for row in records if row["success"]]
            failures = [row for row in records if not row["success"]]
            if successes and failures:
                rows.append({
                    "fingerprint": fingerprint, "stage": stage,
                    "success": [{"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                                 "classification": row["classification"],
                                 "result_sha256": row["result_sha256"]} for row in successes],
                    "failure": [{"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                                 "classification": row["classification"],
                                 "failure_class": row["failure_class"],
                                 "result_sha256": row["result_sha256"]} for row in failures],
                    "note": "Different tests, samples or stages. Inspect before treating either as settled.",
                })
        return {"schema": SCHEMA, "count": len(rows), "rows": rows, "authorises": []}

    def unresolved(self, *, budget=20, fingerprint=None):
        successes = {(row["fingerprint"], row["stage"])
                     for row in self.records if row["success"] and row["fingerprint"]}
        rows = []
        for row in self.records:
            if row["success"] or not T.is_unresolved(row["failure"]):
                continue
            if fingerprint and row["fingerprint"] != fingerprint:
                continue
            if row["fingerprint"] and (row["fingerprint"], row["stage"]) in successes:
                continue
            rows.append({"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                         "classification": row["classification"], "failure_class": row["failure_class"],
                         "fingerprint": row["fingerprint"],
                         "reconsider_if": T.reconsideration_conditions(row["failure"], row),
                         "result_sha256": row["result_sha256"]})
        rows.sort(key=lambda row: (row["failure_class"], row["hypothesis_id"], row["stage"]))
        return {"schema": SCHEMA, "count": len(rows), "rows": rows[:budget], "authorises": []}

    def source_reliability(self):
        groups = {}
        for row in self.records:
            if not row["source"]:
                continue
            bucket = groups.setdefault(row["source"], {"attempts": 0, "failures": 0, "classes": {}})
            bucket["attempts"] += 1
            if not row["success"]:
                bucket["failures"] += 1
                bucket["classes"][row["failure_class"]] = bucket["classes"].get(row["failure_class"], 0) + 1
        rows = []
        for source, bucket in sorted(groups.items()):
            rows.append({"source": source, "attempts": bucket["attempts"],
                         "failures": bucket["failures"],
                         "failure_classes": dict(sorted(bucket["classes"].items())),
                         "reliability": ("INSUFFICIENT_COUNT" if bucket["attempts"] < 3
                                         else f"{bucket['failures']}/{bucket['attempts']} failed")})
        return {"schema": SCHEMA, "count": len(rows), "rows": rows, "authorises": [],
                "note": "Counts describe recorded attempts only. They do not certify a source."}

    def evidence_standing(self):
        groups = {}
        for row in self.records:
            if row["success"] and row["fingerprint"]:
                groups.setdefault(row["fingerprint"], []).append(row)
        rows = []
        for fingerprint, records in sorted(groups.items()):
            datasets = {row["dataset_sha256"] for row in records if row["dataset_sha256"]}
            results = {row["result_sha256"] for row in records if row["result_sha256"]}
            replicated = len(datasets) >= 2 and len(results) >= 2
            rows.append({
                "fingerprint": fingerprint,
                "standing": ("REPLICATED_ASSOCIATION_IN_DECLARED_SAMPLES" if replicated
                             else "TENTATIVE_ASSOCIATION"),
                "records": [row["result_sha256"] for row in records],
                "distinct_datasets": len(datasets),
                "note": ("Replication across two declared datasets is not independent confirmation "
                         "and is not an economic finding."),
            })
        return {"schema": SCHEMA, "count": len(rows), "rows": rows, "authorises": []}

    def summary(self):
        counts = {}
        for row in self.records:
            counts[row["failure_class"]] = counts.get(row["failure_class"], 0) + 1
        return {"schema": SCHEMA, "records": len(self.records),
                "failures": dict(sorted(counts.items())),
                "fingerprints": len({row["fingerprint"] for row in self.records if row["fingerprint"]}),
                "authorises": []}


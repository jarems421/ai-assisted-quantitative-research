"""Hash-chained, append-only memory and simple retrieval.

No update, delete or rewrite path exists. A corrupt chain refuses every read.
Entries are descriptive; they never become findings, approvals or a source of
truth over the native stage result.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.spec import canonical, digest
from . import BANNER, ENTRY_SCHEMA, VERSION

ACTORS = {"AGENT_SUMMARY", "SYSTEM_DERIVED"}
MAX_BYTES = 32 * 1024 * 1024
STAGES = {"CRUCIBLE", "WHETSTONE", "TEMPER", "CAMPAIGN", "BATTLE"}


class ArmouryError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise ArmouryError(message)


def text(value, where, *, limit=4000):
    need(isinstance(value, str) and value.strip() and len(value) <= limit, f"{where}: text required")
    need(value.strip().upper() not in {"UNKNOWN", "TBD", "N/A", "NONE"}, f"{where}: unresolved value refused")
    return value.strip()


def _pairs(items):
    out = {}
    for key, value in items:
        need(key not in out, "JSON_DUPLICATE_KEY")
        out[key] = value
    return out


def _loads(raw):
    try:
        return json.loads(raw, object_pairs_hook=_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ArmouryError("JSON_NONFINITE")))
    except json.JSONDecodeError as error:
        raise ArmouryError("JSON_INVALID") from error


def _path(value):
    p = Path(value).absolute()
    for part in (p, *p.parents):
        need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()), "LINK_REFUSED")
    return p


class Memory:
    def __init__(self, path):
        self.path = _path(path)
        self.lock = self.path.with_suffix(self.path.suffix + ".lock")

    def load(self):
        if not self.path.exists():
            return []
        raw = self.path.read_bytes()
        need(raw.endswith(b"\n"), "INCOMPLETE_MEMORY: retain bytes; never repair")
        need(len(raw) <= MAX_BYTES, "MEMORY_TOO_LARGE")
        entries, previous = [], "0" * 64
        for seq, line in enumerate(raw.splitlines()):
            e = _loads(line)
            need(set(e) == {"schema", "version", "banner", "seq", "at", "previous", "entry", "hash"}, "ENTRY_ENVELOPE")
            need(e["schema"] == ENTRY_SCHEMA and e["version"] == VERSION and e["banner"] == BANNER, "ENTRY_HEADER")
            need(e["seq"] == seq and e["previous"] == previous, "ENTRY_CHAIN")
            need(digest({k: v for k, v in e.items() if k != "hash"}) == e["hash"], "ENTRY_TAMPERED")
            previous = e["hash"]
            entries.append(e)
        return entries

    def append(self, entry):
        """Append one reviewed-shape entry. The caller supplies no hash or sequence."""
        need(isinstance(entry, dict), "ENTRY_OBJECT")
        base = {"hypothesis_id", "stage", "classification", "result_sha256", "lesson", "tags", "actor_class"}
        versions = {"gate_version", "engine_version"}
        need(set(entry) - {"fingerprint"} in (base, base | versions), "ENTRY_FIELDS")
        for key in versions & entry.keys():
            text(entry[key], key.upper(), limit=80)
        if "fingerprint" in entry:
            need(isinstance(entry["fingerprint"], str) and len(entry["fingerprint"]) == 64
                 and all(c in "0123456789abcdef" for c in entry["fingerprint"]), "ENTRY_FINGERPRINT")
        need(isinstance(entry["hypothesis_id"], str) and entry["hypothesis_id"].strip(), "HYPOTHESIS_ID")
        need(entry["stage"] in STAGES, "STAGE")
        need(isinstance(entry["classification"], str) and entry["classification"].strip(), "CLASSIFICATION")
        need(isinstance(entry["result_sha256"], str) and len(entry["result_sha256"]) == 64
             and all(c in "0123456789abcdef" for c in entry["result_sha256"]), "RESULT_HASH")
        text(entry["lesson"], "LESSON", limit=2000)
        need(entry["actor_class"] in ACTORS, "ACTOR_CLASS: human judgments and model opinions are never written here")
        need(isinstance(entry["tags"], list) and len(entry["tags"]) <= 20
             and all(isinstance(t, str) and t.strip() and len(t) <= 60 for t in entry["tags"]), "TAGS")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as error:
            raise ArmouryError("MEMORY_LOCKED: inspect the interrupted writer; never remove the lock blindly") from error
        try:
            entries = self.load()
            prior = entries[-1]["hash"] if entries else "0" * 64
            value = {"schema": ENTRY_SCHEMA, "version": VERSION, "banner": BANNER, "seq": len(entries),
                     "at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                     "previous": prior, "entry": entry}
            value["hash"] = digest(value)
            raw = canonical(value) + b"\n"
            need((self.path.stat().st_size if self.path.exists() else 0) + len(raw) <= MAX_BYTES, "MEMORY_FULL")
            with self.path.open("ab") as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
            self.lock.unlink()
        return value

    def query(self, *, tags=(), text_terms=(), stage=None, limit=20):
        """Substring retrieval only. This is not semantic search or certification."""
        tags = {t.lower() for t in tags}
        terms = [t.lower() for t in text_terms if t.strip()]
        need(limit > 0 and limit <= 200, "LIMIT")
        out = []
        for e in reversed(self.load()):
            entry = e["entry"]
            if stage and entry["stage"] != stage:
                continue
            if tags and not tags.issubset({t.lower() for t in entry["tags"]}):
                continue
            haystack = (entry["lesson"] + " " + entry["hypothesis_id"] + " " + " ".join(entry["tags"])).lower()
            if terms and not all(t in haystack for t in terms):
                continue
            out.append({"seq": e["seq"], "at": e["at"], "hash": e["hash"], **entry})
            if len(out) >= limit:
                break
        return out

    def brief(self, hypothesis_id, *, tags=(), limit=8):
        """Prior outcomes that may inform a new attempt. Never a decision rule.

        Entries for the same hypothesis come first, then tag-related failures.
        The related records are kept because they inform design; the exact count
        makes the distinction visible.
        """
        entries = self.query(tags=tags, limit=200)
        failed = [x for x in entries if x["classification"] not in
                  {"SUPPORTED_ASSOCIATION", "INCREMENTAL_SKILL_SUPPORTED", "POSITIVE_NET_PERFORMANCE_AFTER_COSTS"}]
        exact = [x for x in failed if x["hypothesis_id"] == hypothesis_id]
        related = [x for x in failed if x["hypothesis_id"] != hypothesis_id]
        ordered = exact + related
        return {"schema": VERSION + "_BRIEF", "banner": BANNER, "hypothesis_id": hypothesis_id,
                "exact_prior": len(exact), "prior_outcomes": ordered[:limit],
                "count": len(ordered), "authorises": [],
                "note": "Retrieved association outcomes only. They do not prove a hypothesis false or true."}


def from_result(result, *, lesson, tags=()):
    """Map one native stage result into an entry. No interpretation is added."""
    need(isinstance(result, dict), "RESULT_OBJECT")
    schema = result.get("schema", "")
    if schema == "CRUCIBLE_INVESTIGATION_RESULT_V001":
        stage, ident = "CRUCIBLE", result.get("investigation_id")
    elif schema == "WHETSTONE_EVALUATION_RESULT_V001":
        stage, ident = "WHETSTONE", result.get("evaluation_id")
    elif schema == "TEMPER_BACKTEST_RESULT_V001":
        stage, ident = "TEMPER", result.get("backtest_id")
    else:
        raise ArmouryError("RESULT_SCHEMA_UNSUPPORTED")
    need(isinstance(ident, str) and ident, "RESULT_ID")
    classification = result.get("classification")
    need(isinstance(classification, str) and classification, "RESULT_CLASSIFICATION")
    software = result.get("software") or {}
    versions = {key: software.get(key, "UNVERSIONED") for key in ("engine_version", "gate_version")}
    return {**versions, "hypothesis_id": ident, "stage": stage, "classification": classification,
            "result_sha256": result.get("result_sha256"), "lesson": lesson,
            "tags": list(tags), "actor_class": "AGENT_SUMMARY"}

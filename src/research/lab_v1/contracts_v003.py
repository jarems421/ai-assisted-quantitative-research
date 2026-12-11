"""Frozen contracts for the V1 implementation programme (WP-00).

One registry of the schemas this wave introduces, one strict validator, one
canonical byte form and one create-once writer. A work package registers its
schema here before it writes a record. An unknown field is refused, never
trimmed, because a field that a reader ignores is a field an owner cannot see.

This module does not migrate V001 or V002 records and does not reinterpret
them. A historical record keeps its own schema and its own bytes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

REGISTRY_NAME = "CONTRACT_SCHEMA_REGISTRY_V003"
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
HASH_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
DRIVE_PATTERN = re.compile(r"^[A-Za-z]:")

# Type names are deliberately small. A contract that needs a richer type states
# it in its own validator; the registry only guarantees presence and shape.
STR, INT, BOOL, DICT, LIST, ANY = "str", "int", "bool", "dict", "list", "any"


class ContractError(ValueError):
    """A refusal with a stable code. The code is part of the contract."""


def refuse(code, detail=""):
    raise ContractError(f"{code}: {detail}" if detail else code)


class Schema:
    __slots__ = ("name", "version", "required", "optional", "enums", "frozen", "purpose")

    def __init__(self, name, *, version, required, optional=(), enums=(), frozen=True, purpose=""):
        self.name = name
        self.version = version
        self.required = dict(required)
        self.optional = dict(optional)
        self.enums = {key: frozenset(value) for key, value in dict(enums).items()}
        self.frozen = frozen
        self.purpose = purpose

    @property
    def fields(self):
        return {**self.required, **self.optional}


SCHEMAS = {}


def _register(schema):
    if schema.name in SCHEMAS:
        refuse("SCHEMA_DUPLICATE", schema.name)
    SCHEMAS[schema.name] = schema
    return schema


_register(Schema(
    "RESEARCH_PROGRAMME_V001", version=1,
    required={"schema": STR, "programme_id": STR, "owner": STR, "created_at": STR,
              "question": STR, "claim_grade": STR, "datasets": LIST,
              "adaptation_authority": ANY},
    optional={"authorises": LIST},
    enums={"claim_grade": {"EXPLORATORY", "CONFIRMATORY"}},
    purpose="One owner-declared research programme. Create-once."))

_register(Schema(
    "PROGRAMME_JOURNAL_V001", version=1,
    required={"schema": STR, "seq": INT, "prev": STR, "at": STR, "kind": STR,
              "body": DICT, "hash": STR},
    enums={"kind": {"PROGRAMME_CREATED", "RUN_REGISTERED", "RUN_FINISHED",
                    "RUN_ABANDONED", "CONFIRMATION_RESERVED", "CONFIRMATION_ACCESSED",
                    "CONFIRMATION_RECORDED", "CONFIRMATION_RELEASED",
                    "ADAPTIVE_DECLARED", "ADAPTIVE_EXECUTED", "RESUME_DECLARED"}},
    purpose="Append-only hash-chained journal row."))

_register(Schema(
    "CONFIRMATION_EXPOSURE_V001", version=1,
    required={"schema": STR, "exposure_id": STR, "run_id": STR, "dataset_sha256": STR,
              "observation": DICT, "state": STR, "outcome": STR, "created_at": STR},
    enums={"state": {"RESERVED", "ACCESSED", "RELEASED"},
           "outcome": {"PENDING", "CONFIRMED", "REJECTED", "INTERRUPTED", "ABANDONED",
                       "OPERATIONAL_FAILURE"}},
    purpose="One confirmation panel bound to one run. ACCESSED is permanent."))

_register(Schema(
    "PROGRAMME_RESUME_V001", version=1,
    required={"schema": STR, "run_id": STR, "original_plan_sha256": STR, "completed": LIST,
              "remaining": LIST, "trials_spent": INT, "exposure_state": STR,
              "blockers": LIST, "resume_allowed": BOOL},
    optional={"reasons": DICT, "stage_runs_spent": INT, "authorises": LIST},
    enums={"exposure_state": {"NONE", "RESERVED", "ACCESSED", "RELEASED"}},
    purpose="A verified resume contract. It changes nothing by itself."))

_register(Schema(
    "ADAPTIVE_CHILD_V001", version=1,
    required={"schema": STR, "child_id": STR, "programme_id": STR, "parent_run_id": STR,
              "parent_experiment_id": STR, "parent_plan_sha256": STR,
              "parent_result_sha256": STR, "failure_class": STR, "diagnosis": STR,
              "dimension": STR, "change": DICT, "justification": STR,
              "evidence_refs": LIST, "authority": DICT, "budget": DICT,
              "created_at": STR},
    optional={"authorises": LIST},
    enums={"dimension": {"MEASUREMENT", "MODEL", "COST"}},
    purpose="One evidence-linked adaptive child, before it is compiled or run."))


_register(Schema(
    "RUN_ROOT_MANIFEST_V001", version=1,
    required={"schema": STR, "run_id": STR, "plan_sha256": STR, "artifacts": LIST,
              "authorises": LIST, "created_at": STR},
    optional={"summary_sha256": STR},
    purpose="One sorted hash manifest of every file under a run root (WP-02)."))

_register(Schema(
    "RUN_ANCHOR_V001", version=1,
    required={"schema": STR, "run_id": STR, "attempts": INT, "artifact_root": STR,
              "plan_sha256": STR, "root_sha256": STR, "status": STR, "signed_at": STR,
              "authorises": LIST},
    optional={"programme_id": STR, "journal_head_sha256": STR, "key_fingerprint": STR,
              "signature": STR, "trust_owner": STR},
    enums={"status": {"ANCHORED", "UNANCHORED"}},
    purpose="One run-root anchor. Content, chain and authenticity are separate."))

_register(Schema(
    "RUN_ANCHOR_TRUST_V001", version=1,
    required={"schema": STR, "keys": DICT},
    optional={"authorises": LIST},
    purpose="Owner-controlled key fingerprints kept outside the run tree."))


def schema(name):
    if name not in SCHEMAS:
        refuse("SCHEMA_UNKNOWN", str(name))
    return SCHEMAS[name]


def canonical_bytes(value):
    """Sorted keys, no NaN, UTF-8, one trailing newline. The only byte form."""
    try:
        text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False)
    except (TypeError, ValueError) as error:
        refuse("SCHEMA_NOT_CANONICAL", str(error)[:200])
    return text.encode("utf-8") + b"\n"


def content_sha256(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _type_ok(kind, value):
    if kind == ANY:
        return True
    if kind == STR:
        return isinstance(value, str)
    if kind == INT:
        return type(value) is int
    if kind == BOOL:
        return type(value) is bool
    if kind == DICT:
        return isinstance(value, dict)
    if kind == LIST:
        return isinstance(value, list)
    raise AssertionError(kind)


def validate(name, value):
    entry = schema(name)
    if not isinstance(value, dict):
        refuse("SCHEMA_TYPE", f"{name}:record")
    unknown = sorted(set(value) - set(entry.fields))
    if unknown:
        refuse("SCHEMA_FIELD_UNKNOWN", f"{name}:{','.join(unknown)}")
    for field in entry.required:
        if field not in value:
            refuse("SCHEMA_FIELD_MISSING", f"{name}:{field}")
    for field, kind in entry.fields.items():
        if field in value and not _type_ok(kind, value[field]):
            refuse("SCHEMA_TYPE", f"{name}:{field}")
    for field, allowed in entry.enums.items():
        if field in value and value[field] not in allowed:
            refuse("SCHEMA_ENUM", f"{name}:{field}:{value[field]}")
    if value.get("schema") != name:
        refuse("SCHEMA_NAME", f"{name}:{value.get('schema')}")
    return value


def identifier(value, where="ID"):
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        refuse("ID_INVALID", f"{where}:{value!r}")
    return value


def hash_text(value, where="HASH"):
    if not isinstance(value, str) or not HASH_PATTERN.fullmatch(value):
        refuse("HASH_INVALID", where)
    return value


def safe_relative(base, value):
    """Resolve a declared relative path under base, or refuse.

    An absolute path, a drive letter, a UNC path, a parent traversal, a link or
    a junction on any existing component is refused. The check runs on the
    joined path before resolution, because resolution follows the link.
    """
    base = Path(base).resolve()
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        refuse("PATH_INVALID", str(value)[:80])
    raw = Path(value)
    if (raw.is_absolute() or DRIVE_PATTERN.match(value)
            or value.startswith(("\\\\", "/", "\\"))):
        refuse("PATH_ABSOLUTE", value[:80])
    joined = base / raw
    for part in (joined, *joined.parents):
        if part == base.parent:
            break
        try:
            linked = part.is_symlink() or bool(getattr(part, "is_junction", lambda: False)())
        except OSError:
            linked = False
        if linked:
            refuse("PATH_SYMLINK", str(part)[:120])
    resolved = joined.resolve()
    try:
        resolved.relative_to(base)
    except ValueError:
        refuse("PATH_ESCAPE", value[:80])
    if resolved == base:
        refuse("PATH_INVALID", value[:80])
    return resolved


def atomic_write_once(path, raw):
    """Create a file once. A second different write refuses; a crash leaves none.

    Returns True when this call created the file and False when identical bytes
    already existed. A partially written file is removed, so no manifest can
    appear from a failed write.
    """
    path = Path(path)
    if path.exists():
        if path.is_file() and path.read_bytes() == raw:
            return False
        refuse("WRITE_EXISTS", path.name)
    if not path.parent.is_dir():
        refuse("WRITE_PARENT", str(path.parent)[:120])
    try:
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0))
    except FileExistsError:
        if path.is_file() and path.read_bytes() == raw:
            return False
        refuse("WRITE_EXISTS", path.name)
    try:
        view = memoryview(raw)
        while view:
            written = os.write(handle, view)
            if written <= 0:
                refuse("WRITE_PARTIAL", path.name)
            view = view[written:]
        os.fsync(handle)
    except BaseException:
        os.close(handle)
        try:
            path.unlink()
        except OSError:
            pass
        raise
    os.close(handle)
    return True


def unregistered_schemas(paths):
    """Names of schema constants in the given modules that this registry lacks.

    Only the modules named by the caller are scanned. Historical modules keep
    their own schemas on purpose; they are not migrated by this wave.
    """
    found = {}
    pattern = re.compile(r"^([A-Z][A-Z0-9_]*)\s*=\s*[\"']([A-Z][A-Z0-9_]*_V\d+)[\"']", re.M)
    for path in paths:
        text = Path(path).read_text(encoding="utf-8")
        for constant, name in pattern.findall(text):
            if constant != "SCHEMA" and not constant.endswith("SCHEMA"):
                continue
            if name not in SCHEMAS:
                found[name] = str(path)
    return found

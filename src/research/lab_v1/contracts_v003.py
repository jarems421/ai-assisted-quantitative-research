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
           # WP-04 adds two compatible outcome values. They do not change the
           # meaning of an existing row; a reader that knows only the old values
           # still validates every old record.
           "outcome": {"PENDING", "CONFIRMED", "EXPLORATORY_CONFIRMED",
                       "SUPPORTED_BELOW_DECLARED_EFFECT",
                       "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE",
                       "EVIDENCE_AGAINST_DECLARED_MAGNITUDE", "MAGNITUDE_UNCERTAIN",
                       "REJECTED", "UNDERPOWERED",
                       "INTERRUPTED", "ABANDONED", "OPERATIONAL_FAILURE"}},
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
    enums={"dimension": {"MEASUREMENT", "MODEL", "COST", "HORIZON", "PORTFOLIO",
                          "POWER", "POPULATION", "REPLICATION"}},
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

_register(Schema(
    "SELECTION_ACCOUNTING_V002", version=2,
    required={"schema": STR, "family": STR, "family_sha256": STR,
              "trial_count_method": STR, "trial_count": INT, "trial_ids": LIST,
              "dispersion": ANY, "dispersion_unit": STR, "dispersion_method": STR,
              "cost_stress_count": INT, "tuning_count": INT, "record_sha256": STR,
              "authorises": LIST},
    optional={"members": LIST, "dispersion_status": STR,
              "declared_experiments": INT, "measured_strategies": INT,
              "family_complete": BOOL, "selection_scope": STR},
    enums={"trial_count_method": {"DISTINCT_BASE_TEMPER_CONFIGURATION",
                                  "DECLARED_SELECTION_FAMILY"},
           "dispersion_unit": {"PER_PERIOD"}},
    purpose="One selection count and dispersion, read by the candidate and the confirmation (WP-17)."))

_register(Schema(
    "LAB_CONFIRMATION_V003", version=3,
    required={"schema": STR, "campaign_id": STR, "experiment_id": STR,
              "candidate_configuration_id": STR, "status": STR, "claim_grade": STR,
              "confirmation_dataset_sha256": STR, "deflation_basis": DICT,
              "selection_accounting_sha256": STR, "dsr": ANY, "gate": ANY, "mde": ANY,
              "one_use": BOOL, "selection_range": DICT, "confirmation_range": DICT,
              "result_sha256": STR, "recorded_at_utc": STR,
              "temper_deflation_basis": ANY, "authorises": LIST},
    optional={"fixture": STR, "programme_id": ANY, "procedure": STR, "model": ANY,
              "tuning": ANY, "whetstone_classification": STR, "temper_classification": STR,
              "whetstone_result_sha256": STR, "temper_result_sha256": STR,
              "handoff_sha256": STR, "handoff_rows": INT, "error_control": DICT,
              "power": ANY, "ic_periods": INT, "observed_effect": ANY,
              "mde_interpretation": DICT, "target_alignment": STR},
    enums={"status": {"CONFIRMED", "REJECTED", "NOT_RUN", "NOT_COMPUTED",
                      "EXPLORATORY_CONFIRMED", "SUPPORTED_BELOW_DECLARED_EFFECT",
                      "SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE",
                      "EVIDENCE_AGAINST_DECLARED_MAGNITUDE", "MAGNITUDE_UNCERTAIN",
                      "UNDERPOWERED"},
           "claim_grade": {"EXPLORATORY", "CONFIRMATORY"}},
    purpose="One one-use confirmation whose basis is the selection record (WP-17)."))

_register(Schema(
    "LAB_PBO_V004", version=4,
    required={"schema": STR, "status": STR, "screen": STR, "maximum": ANY, "gate": ANY,
              "minimum_group_size": INT, "claim_grade": STR, "blocks": ANY,
              "minimum_splits": INT, "groups": LIST, "authorises": LIST},
    enums={"status": {"COMPUTED", "NOT_COMPUTED"},
           "screen": {"PASS", "FAIL", "NOT_COMPUTED", "NOT_APPLICABLE"},
           "claim_grade": {"EXPLORATORY", "CONFIRMATORY"}},
    purpose="One grouped PBO screen with split uncertainty (WP-17)."))

_register(Schema(
    "TEMPER_PBO_V002", version=2,
    required={"schema": STR, "status": STR, "periods": INT, "strategies": INT,
              "blocks": INT, "splits": INT, "split_se": ANY, "pbo": ANY, "pbo_upper": ANY,
              "prob_loss": ANY, "lambda_mean": ANY, "lambda_sd": ANY, "is_oos_slope": ANY,
              "selected_is_mean": ANY, "selected_oos_mean": ANY, "note": STR,
              "authorises": LIST},
    optional={"strategy_names": LIST, "rank_convention": STR,
              "null_rank_reference": ANY, "split_uncertainty": DICT,
              "ties_in_selected_rank": ANY, "near_ties_in_selected_rank": ANY,
              "pbo_upper_interpretation": STR},
    enums={"status": {"COMPUTED"}},
    purpose="One deterministic CSCV result with its dependent-split diagnostic (WP-17)."))


_register(Schema(
    "MEMORY_RECORD_V002", version=2,
    required={"schema": STR, "record_id": STR, "programme_id": STR,
              "investigation_id": STR, "claim_sha256": STR, "mechanism": DICT,
              "predictor": STR, "outcome": STR, "population": STR,
              "dataset_sha256": STR, "stage": STR, "outcome_class": STR,
              "failure_class": ANY, "evidence_grade": STR, "blockers": LIST,
              "sample": DICT, "cost_sensitivity": STR, "reconsider_if": LIST,
              "source_refs": LIST, "created_at": STR},
    optional={"authorises": LIST, "record_sha256": STR, "brief_sha256": STR,
              "fingerprint": STR, "falsifier_observed": BOOL,
              "direction_contradicted": BOOL, "statistical_evidence": DICT},
    enums={"outcome_class": {"SUPPORTED", "CONTRADICTED", "UNINFORMATIVE", "UNRESOLVED",
                              "CONFIRMED", "REJECTED", "OPERATIONAL_FAILURE"}},
    purpose="One typed memory record carrying the mechanism and its outcome (WP-08)."))


_register(Schema(
    "ADVISORY_REQUEST_V002", version=2,
    required={"schema": STR, "record_sha256": STR, "evidence_refs": LIST,
              "question": STR, "allowed_claims": LIST, "forbidden_claims": LIST,
              "output_schema": DICT},
    optional={"context": DICT, "context_untrusted": STR, "untrusted_rule": STR,
              "payload_sha256": STR, "advisory_only": BOOL, "provider_activation": BOOL,
              "model": STR, "authorises": LIST},
    purpose="One bounded advisory request over a recorded diagnosis (WP-11)."))

_register(Schema(
    "ADVISORY_RESPONSE_V002", version=2,
    required={"schema": STR, "interpretation": STR, "competing_explanations": LIST,
              "evidence_refs": LIST, "confidence": STR, "limitations": LIST,
              "suggested_follow_ups": LIST, "advisory_only": BOOL},
    optional={"authorises": LIST, "payload_sha256": STR, "record_sha256": STR},
    enums={"confidence": {"LOW", "MEDIUM", "HIGH", "UNKNOWN"}},
    purpose="One advisory reading. It is never evidence and never changes a label (WP-11)."))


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


def _case_collision(base, relative):
    """Refuse a component that differs from an existing name only by case.

    Windows resolves two such names to one file, so a manifest that names
    ``E01`` can read or overwrite ``e01`` without the hash changing. The check
    is unconditional: a campaign must give the same answer on a case-sensitive
    filesystem and on the owner's Windows host.
    """
    current = base
    for part in relative.parts:
        if part in ("", "."):
            continue
        try:
            names = [entry.name for entry in current.iterdir()]
        except OSError:
            names = []
        for name in names:
            if name != part and name.casefold() == part.casefold():
                refuse("PATH_CASE_COLLISION", f"{name}!={part}")
        current = current / part


def safe_relative(base, value):
    """Resolve a declared relative path under base, or refuse.

    An absolute path, a drive letter, a UNC path, a parent traversal, a link or
    a junction on any existing component, and a casefold collision with an
    existing name are refused. The check runs on the joined path before
    resolution, because resolution follows the link.
    """
    base = Path(base).resolve()
    if (not isinstance(value, str) or not value.strip() or "\x00" in value
            or value != value.strip()):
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
    # Compare the names the caller declared, not the names the filesystem
    # reports. Windows resolve() returns the existing lowercase name, and that
    # would hide the collision the caller must see.
    declared = []
    for part in raw.parts:
        if part in ("", "."):
            continue
        if part == "..":
            if not declared:
                refuse("PATH_ESCAPE", value[:80])
            declared.pop()
        else:
            declared.append(part)
    if declared:
        _case_collision(base, Path(*declared))
    return resolved


def _unlink(path):
    try:
        path.unlink()
    except OSError:
        pass


def atomic_write_once(path, raw):
    """Create a file once. A second different write refuses; a crash leaves none.

    The bytes go to ``<name>.partial`` first, are flushed and fsynced, and then
    become the final name through a hard link. The link fails if the final name
    already exists, so create-once holds under a race. A crash before the link
    leaves only the partial file, never a manifest with half its bytes.

    Returns True when this call created the file and False when identical bytes
    already existed.
    """
    path = Path(path)
    if path.is_symlink():
        refuse("PATH_SYMLINK", path.name)
    if path.exists():
        if path.is_file() and path.read_bytes() == raw:
            return False
        refuse("WRITE_EXISTS", path.name)
    if not path.name:
        refuse("WRITE_PARTIAL", str(path)[:120])
    if not path.parent.is_dir():
        refuse("WRITE_PARENT", str(path.parent)[:120])
    partial = path.with_name(path.name + ".partial")
    if partial.exists() or partial.is_symlink():
        # A stale partial is evidence of a crash. Do not delete it and do not
        # write a second version over it; the owner decides which is real.
        refuse("WRITE_PARTIAL", partial.name)
    try:
        handle = os.open(partial, os.O_CREAT | os.O_EXCL | os.O_WRONLY
                         | getattr(os, "O_BINARY", 0))
    except FileExistsError:
        refuse("WRITE_PARTIAL", partial.name)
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
        _unlink(partial)
        raise
    os.close(handle)
    try:
        try:
            os.link(partial, path)
        except FileExistsError:
            if path.is_file() and path.read_bytes() == raw:
                return False
            refuse("WRITE_EXISTS", path.name)
        except OSError:
            # A filesystem without hard links still gets one atomic rename.
            # The pre-check above narrows the race; create-once under a race
            # is only claimed where the link works.
            os.replace(partial, path)
    finally:
        _unlink(partial)
    try:
        if os.name != "nt":
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    except OSError:
        pass
    return True


_register(Schema(
    "SCOUT_OBJECTIVE_V001", version=1,
    required={"schema": STR, "question": STR, "campaign": DICT, "catalogue": LIST,
              "feasibility": LIST, "tags": LIST, "knowledge_cutoff": STR,
              "measurement_context": DICT, "objective_sha256": STR, "authorises": LIST},
    purpose="One Scout objective. It grants no authority (WP-05)."))

_register(Schema(
    "SCOUT_TO_LAB_HANDOFF_V001", version=1,
    required={"schema": STR, "status": STR, "lane": STR, "objective_sha256": STR,
              "campaign": DICT, "experiments": LIST, "declarations": LIST,
              "measurement_plans": LIST, "accepted": LIST, "deferred": LIST,
              "dropped": LIST, "counts": DICT, "handoff_sha256": STR,
              "authorises": LIST},
    purpose="One historical Scout-to-Lab handoff (WP-05)."))

_register(Schema(
    "JEV_RESEARCH_DIAGNOSIS_V002", version=1,
    required={"schema": STR, "status": STR, "hypothesis_id": STR, "stage": STR,
              "classification": STR, "failure": DICT, "primary_failure_class": STR,
              "mechanism_status": STR, "alternative_explanations": LIST,
              "design_weaknesses": LIST, "refinements": LIST, "authorises": LIST},
    purpose="One deterministic Jev diagnosis. It is not a conclusion (WP-11)."))

_register(Schema(
    "JEV_ADVISORY_RESPONSE_V001", version=1,
    required={"schema": STR, "status": STR, "claims": LIST,
              "scientific_conclusion_changed": BOOL, "authorises": LIST, "note": STR},
    purpose="One legacy claim-shaped advisory reply. Never a record (WP-11)."))

_register(Schema(
    "JEV_ADVISORY_RUN_V001", version=1,
    required={"schema": STR, "status": STR, "request_sha256": STR,
              "response_sha256": STR, "response": DICT, "provider_records": LIST,
              "advisory_only": BOOL, "scientific_conclusion_changed": BOOL,
              "authorises": LIST},
    purpose="One legacy advisory run record (WP-11)."))

_register(Schema(
    "INTELLIGENCE_OPERATIONAL_SCOUT_V001", version=1,
    required={"schema": STR},
    optional={"lane": STR, "batch_id": STR, "handoff": DICT, "prompts": DICT,
              "memory": DICT, "provider_calls": INT, "authorises": LIST},
    purpose="One recorded Scout session. It is a record, not an authority (WP-05)."))

_register(Schema(
    "DATA_DISCLOSURE_DECISION_V001", version=1,
    required={"schema": STR, "status": STR, "code": ANY, "licence_class": STR,
              "provider": STR, "payload_sha256": STR, "bytes": INT, "chars": INT,
              "owner_decision_sha256": ANY, "zero_retention": BOOL,
              "body_retained": BOOL, "store": STR, "authorises": LIST},
    optional={"reason": STR},
    enums={"status": {"ALLOWED", "REFUSED"},
           "licence_class": {"SYNTHETIC", "PUBLIC", "LICENSED", "UNKNOWN"}},
    purpose="One disclosure decision. Hashes and counts only; no body (WP-22)."))

_register(Schema(
    "LAB_INIT_PLAN_V001", version=1,
    required={"schema": STR, "campaign_id": STR, "question": STR, "fixture": STR,
              "dataset": DICT, "programme": DICT, "selection": DICT, "folds": LIST,
              "experiments": LIST, "rules": DICT},
    optional={"notes": STR},
    purpose="One declared scaffold plan. Every default enters the plan hash (WP-20)."))

_register(Schema(
    "RESEARCH_OBJECTIVE_V001", version=1,
    required={"schema": STR, "objective_id": STR, "question": STR, "motivation": STR,
              "claim_grade": STR, "lane": STR, "datasets": LIST, "constraints": DICT,
              "authorises": LIST},
    enums={"claim_grade": {"EXPLORATORY", "CONFIRMATORY"}},
    purpose="One owner objective. It grants no authority (WP-20)."))

_register(Schema(
    "LAB_INTERPRETATION_V001", version=1,
    required={"schema": STR, "status": STR, "run": STR, "plan_sha256": STR,
              "records": LIST, "provider": STR, "advisory_only": BOOL,
              "authorises": LIST},
    optional={"memory_rows": INT, "path": STR},
    enums={"status": {"INTERPRETED"}},
    purpose="One deterministic local interpretation. Advisory only (WP-20)."))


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

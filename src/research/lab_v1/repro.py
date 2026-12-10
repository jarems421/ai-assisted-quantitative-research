"""Reproducibility: compare the substantive content of two campaign trees.

A stage result carries ``created_at_utc``. That clock is deliberate: a result
must say when it was written. It also means the raw bytes of a result, and every
raw hash bound to those bytes, can never be re-derived identically. A trial
ledger records ``result_sha256``, so the ledger chain inherits the same
property.

The honest question is therefore not "are the bytes equal" but "is every
substantive field equal, and is each difference explained by a declared runtime
field". This module answers that with three levels for each file:

``IDENTICAL``
    Raw bytes equal. The strongest result.
``RUNTIME_METADATA_ONLY``
    Equal after the declared volatile keys are removed. The difference is a
    clock or a host field.
``BINDINGS_ONLY``
    Equal after volatile keys and hashes of, or paths to, clock-bearing
    artifacts are also removed. The stage content matches; the recorded binding
    hash does not, because it hashes a result that contains a clock.
``DIFFERS``
    A substantive field or file changed. The differing paths are listed.

No comparison here repairs a file, rewrites a hash or promotes a result. A
campaign that matches is reproducible. It is not correct, not significant and
not authorised.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_once

from . import LabError, need
from . import dataset as D

SCHEMA = "LAB_REPRODUCIBILITY_V001"
CLASSES = ("IDENTICAL", "RUNTIME_METADATA_ONLY", "BINDINGS_ONLY", "DIFFERS",
           "ONLY_LEFT", "ONLY_RIGHT")
# Fields written by the wall clock or the host. A result may not depend on them
# for its meaning. A new volatile field must be added here with a reason.
# Fields written by the wall clock or the host. A result may not depend on them
# for its meaning. Point-in-time clocks (``available_at``, ``ingested_at``,
# ``signal_available_at``, ``target_realised_at``, ``observed_at_utc``) are
# substantive and must never be listed here.
VOLATILE_KEYS = ("created_at_utc", "recorded_at_utc", "derived_at_utc", "frozen_at_utc",
                 "confirmed_at_utc", "started_at_utc", "finished_at_utc",
                 "completed_at_utc", "generated_at", "at", "wall_seconds",
                 "duration_seconds", "elapsed_seconds", "host", "pid")
# A binding to raw artifact bytes. The bound artifact may carry a clock, so the
# binding cannot be stable even when the content is. The artifact is compared on
# its own entry.
BINDING_SUFFIXES = ("_sha256",)
BINDING_KEYS = ("prev", "plan_sha256", "handoff_sha256")
# A raw digest can appear under a name that does not say so (``whetstone_result``).
# At binding level every 64-character hex string is a raw digest.
HEX_DIGEST = re.compile(r"^[0-9a-f]{64}$")
# A rendered report repeats the clock and the hashes in text. They are removed
# from the text projection, never from the artifact that holds the value.
ISO_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:\+00:00|Z)?")
HEX64 = re.compile(r"\b[0-9a-f]{64}\b")


def _is_binding(key):
    return key.endswith(BINDING_SUFFIXES) or key in BINDING_KEYS


def _root_patterns(root):
    """Every absolute spelling of one tree root, without a trailing separator.

    An artifact can record the root as the caller spelled it or as the filesystem
    resolves it, and in either separator style. When those strings differ (a
    mapped drive, a symlink, a short name on Windows) the artifact's own spelling
    must still be located, or two copies of one tree are reported as a
    substantive difference. A spelling the caller never used stays unknown: this
    does not guess that two names are the same directory.
    """
    if root is None:
        return []
    given = Path(root)
    spellings = set()
    for item in (given, given.resolve(), Path(os.path.realpath(given))):
        spellings.add(str(item).rstrip("\\/"))
        spellings.add(item.as_posix().rstrip("/"))
    return [re.compile(re.escape(item), re.IGNORECASE) for item in sorted(spellings) if item]


def _locate(text, patterns):
    for pattern in patterns:
        text = pattern.sub("<TREE>", text)
    return text


def _project(value, level, patterns=()):
    """Drop volatile keys (level 1), raw-byte bindings (level 2), and locate paths.

    The tree root is replaced by ``<TREE>`` at every level. A resolved stage plan
    binds an absolute dataset path, which is a property of where the checkout
    sits, not of the science. Two trees can only be compared after that location
    is removed.
    """
    if isinstance(value, dict):
        out = {}
        for key in sorted(value):
            if key in VOLATILE_KEYS:
                continue
            if level >= 2 and _is_binding(key):
                continue
            out[key] = _project(value[key], level, patterns)
        return out
    if isinstance(value, list):
        return [_project(item, level, patterns) for item in value]
    if isinstance(value, str):
        text = _locate(value, patterns)
        if level >= 2 and HEX_DIGEST.fullmatch(text):
            return "<SHA256>"
        return text
    return value


def _parse(raw, suffix):
    text = raw.decode("utf-8", errors="strict")
    if suffix == ".json":
        return json.loads(text)
    if suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return None


def _leaves(value):
    """Count the values that survive the binding projection.

    A replaced digest is not substantive content: it is the binding this level
    deliberately ignores. A file that keeps no other value has not been compared.
    """
    if isinstance(value, dict):
        return sum(_leaves(item) for item in value.values())
    if isinstance(value, list):
        return sum(_leaves(item) for item in value)
    return 0 if value == "<SHA256>" else 1


def _render_text(text, level, patterns):
    """Normalise a rendered report: location at every level, clock and
    raw hashes only in the binding projection."""
    text = ISO_TIMESTAMP.sub("<TIME>", text)
    if level >= 2:
        text = HEX64.sub("<SHA256>", text)
    return _locate(text, patterns)


def _canonical_digest(value, level, patterns=()):
    body = json.dumps(_project(value, level, patterns), sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def digest_file(path, root=None):
    """Return the three digests of one artifact. Structured files can relax."""
    path = Path(path)
    patterns = _root_patterns(root)
    raw = path.read_bytes()
    entry = {"bytes": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest()}
    if path.suffix in (".json", ".jsonl"):
        try:
            value = _parse(raw, path.suffix)
        except (ValueError, UnicodeDecodeError):
            entry.update({"canonical_sha256": entry["raw_sha256"], "binding_sha256": None,
                          "structured": False})
            return entry
        entry["structured"] = True
        entry["canonical_sha256"] = _canonical_digest(value, 1, patterns)
        entry["binding_sha256"] = _canonical_digest(value, 2, patterns)
        entry["substantive_fields"] = _leaves(_project(value, 2, patterns))
    elif path.suffix in (".md", ".txt"):
        text = raw.decode("utf-8", errors="replace")
        entry["structured"] = True
        entry["canonical_sha256"] = hashlib.sha256(
            _render_text(text, 1, patterns).encode("utf-8")).hexdigest()
        entry["binding_sha256"] = hashlib.sha256(
            _render_text(text, 2, patterns).encode("utf-8")).hexdigest()
        entry["substantive_fields"] = len(_render_text(text, 2, patterns).split())
    else:
        entry.update({"canonical_sha256": entry["raw_sha256"], "binding_sha256": None,
                      "structured": False, "substantive_fields": None})
    return entry


def scan(root):
    """Describe every file in one tree. Deterministic; no clock; no absolute path."""
    root = Path(root)
    need(root.is_dir(), "REPRO_ROOT")
    files = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        relative = path.relative_to(root).as_posix()
        files[relative] = digest_file(path, root)
    need(files, "REPRO_EMPTY_TREE")
    return {"files": files, "counts": _counts(files)}


def _counts(files):
    total = sum(entry["bytes"] for entry in files.values())
    return {"files": len(files), "bytes": total,
            "structured": sum(1 for entry in files.values() if entry["structured"])}


def _classify(left, right):
    if left["raw_sha256"] == right["raw_sha256"]:
        return "IDENTICAL"
    if left["canonical_sha256"] == right["canonical_sha256"]:
        return "RUNTIME_METADATA_ONLY"
    if (left.get("binding_sha256") is not None
            and left.get("binding_sha256") == right.get("binding_sha256")):
        # A file whose binding projection kept nothing has not been compared at
        # all. It cannot be certified by this comparison.
        if left.get("substantive_fields") == 0 or right.get("substantive_fields") == 0:
            return "DIFFERS"
        return "BINDINGS_ONLY"
    return "DIFFERS"


def compare(left, right):
    """Compare two scanned trees. Read-only and order-independent."""
    if isinstance(left, (str, Path)):
        left = scan(left)
    if isinstance(right, (str, Path)):
        right = scan(right)
    rows, counts = [], {name: 0 for name in CLASSES}
    for name in sorted(set(left["files"]) | set(right["files"])):
        a, b = left["files"].get(name), right["files"].get(name)
        if a is None or b is None:
            kind = "ONLY_LEFT" if b is None else "ONLY_RIGHT"
        else:
            kind = _classify(a, b)
        counts[kind] += 1
        rows.append({"path": name, "class": kind})
    substantive = counts["DIFFERS"] + counts["ONLY_LEFT"] + counts["ONLY_RIGHT"]
    status = "SUBSTANTIVE_MATCH" if substantive == 0 else "SUBSTANTIVE_DIFFERENCE"
    return {
        "schema": SCHEMA, "status": status, "counts": counts,
        "substantive": substantive,
        "differing": [row["path"] for row in rows if row["class"] in
                      ("DIFFERS", "ONLY_LEFT", "ONLY_RIGHT")],
        "volatile_fields": list(VOLATILE_KEYS),
        "locator": "<TREE>",
        "files": rows,
        "limitations": [
            "A match proves that two trees carry the same substantive content under "
            "the declared field policy. It does not prove that the numbers are correct.",
            "A stage result holds a wall clock, so its raw hash and every raw hash bound "
            "to it differ between runs by design.",
        ],
        "authorises": [],
    }


def _dataset_manifests(root):
    out = []
    for path in sorted(Path(root).rglob("manifest.json")):
        try:
            value = read_json(path)
        except (OSError, ValueError):
            continue
        if isinstance(value, dict) and str(value.get("schema", "")).startswith("LAB_DATASET_"):
            out.append(path)
    return out


def reproduce(root):
    """Re-verify every dataset and campaign run under one tree. Read-only."""
    root = Path(root)
    need(root.is_dir(), "REPRO_ROOT")
    datasets, campaigns, failures = [], [], []
    for path in _dataset_manifests(root):
        try:
            checked = D.verify(path)
        except (LabError, OSError, ValueError, KeyError, TypeError) as error:
            failures.append({"artifact": path.relative_to(root).as_posix(),
                             "reason": str(error)[:200]})
        else:
            datasets.append({"manifest": path.relative_to(root).as_posix(),
                             "status": checked["status"], "sha256": checked["sha256"],
                             "quality_status": checked.get("quality_status")})
    from . import campaign as C
    for path in sorted(Path(root).rglob("summary.json")):
        try:
            summary = read_json(path)
        except (OSError, ValueError):
            continue
        if not (isinstance(summary, dict)
                and summary.get("schema") == "LAB_CAMPAIGN_SUMMARY_V002"):
            continue
        folder = path.parent
        try:
            checked = C.status(folder)
        except (LabError, OSError, ValueError, KeyError, TypeError) as error:
            failures.append({"artifact": folder.relative_to(root).as_posix(),
                             "reason": str(error)[:200]})
            continue
        if checked.get("status") != "VERIFIED":
            failures.append({"artifact": folder.relative_to(root).as_posix(),
                             "reason": str(checked.get("reason", checked.get("status")))[:200]})
            continue
        campaigns.append({"run": folder.relative_to(root).as_posix(),
                          "plan_sha256": checked["plan_sha256"],
                          "configurations": checked["configurations"],
                          "confirmation": checked["confirmation"]})
    need(datasets or campaigns or failures, "REPRO_NOTHING_TO_VERIFY")
    return {
        "schema": SCHEMA, "status": "REPRODUCED" if not failures else "FAILED",
        "datasets": datasets, "campaigns": campaigns, "failures": failures,
        "variable_metadata": list(VOLATILE_KEYS),
        "limitations": ["Re-verification proves construction, not correctness."],
        "authorises": [],
    }


def record(root, out):
    """Write one reproducibility record for a tree. Create-once."""
    tree = scan(root)
    value = {"schema": SCHEMA, "status": "RECORDED", "tree": tree,
             "volatile_fields": list(VOLATILE_KEYS), "authorises": []}
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    write_once(Path(out), raw)
    return {"status": "RECORDED", "files": tree["counts"]["files"],
            "bytes": tree["counts"]["bytes"], "record_sha256": hash_file(out),
            "authorises": []}


def verify_record(root, record_path):
    """Compare a tree with a recorded reproducibility record. Read-only."""
    expected = read_json(Path(record_path))
    need(isinstance(expected, dict) and expected.get("schema") == SCHEMA,
         "REPRO_RECORD_SCHEMA")
    tree = scan(root)
    result = compare({"files": expected["tree"]["files"]}, tree)
    return {**result, "status": result["status"], "record_sha256": hash_file(record_path)}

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
# A reproduction must know which campaign summaries it can verify. V002 is
# retained for replay; V003 is current. An unknown summary schema is a failure,
# never a file that is silently skipped.
CAMPAIGN_SUMMARY_SCHEMAS = {
    "LAB_CAMPAIGN_SUMMARY_V002": ("campaign_id", "plan_sha256", "status", "dataset",
                                  "experiments", "candidates", "confirmation", "pbo",
                                  "budget", "ledger"),
    "LAB_CAMPAIGN_SUMMARY_V003": ("campaign_id", "plan_sha256", "status", "dataset",
                                  "experiments", "candidates", "confirmation", "pbo",
                                  "budget", "ledger", "selection_family_trials",
                                  "trial_accounting", "target_semantics"),
}
# The only runtime keys a new artifact may carry. Historical artifacts use the
# wider VOLATILE_KEYS set below; a strict comparison names this set explicitly.
RUNTIME_KEYS = ("written_at", "elapsed_s", "host", "pid")
# Fields written by the wall clock or the host. A result may not depend on them
# for its meaning. A new volatile field must be added here with a reason.
# Fields written by the wall clock or the host. A result may not depend on them
# for its meaning. Point-in-time clocks (``available_at``, ``ingested_at``,
# ``signal_available_at``, ``target_realised_at``, ``observed_at_utc``) are
# substantive and must never be listed here.
VOLATILE_KEYS = ("created_at_utc", "recorded_at_utc", "derived_at_utc", "frozen_at_utc",
                 "confirmed_at_utc", "started_at_utc", "finished_at_utc",
                 "completed_at_utc", "created_at", "signed_at", "generated_at", "at",
                 "wall_seconds", "duration_seconds", "elapsed_seconds", "host", "pid")
# A binding to raw artifact bytes. The bound artifact may carry a clock, so the
# binding cannot be stable even when the content is. The artifact is compared on
# its own entry.
BINDING_SUFFIXES = ("_sha256",)
BINDING_KEYS = ("prev", "plan_sha256", "handoff_sha256", "record_id")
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


def _project(value, level, patterns=(), volatile=VOLATILE_KEYS):
    """Drop volatile keys (level 1), raw-byte bindings (level 2), and locate paths.

    The tree root is replaced by ``<TREE>`` at every level. A resolved stage plan
    binds an absolute dataset path, which is a property of where the checkout
    sits, not of the science. Two trees can only be compared after that location
    is removed.
    """
    if isinstance(value, dict):
        out = {}
        paired = isinstance(value.get("path"), str) and isinstance(value.get("sha256"), str)
        for key in sorted(value):
            if key in volatile:
                continue
            if level >= 2 and (_is_binding(key) or (key == "sha256" and paired)):
                continue
            out[key] = _project(value[key], level, patterns, volatile)
        return out
    if isinstance(value, list):
        return [_project(item, level, patterns, volatile) for item in value]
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


def _canonical_digest(value, level, patterns=(), volatile=VOLATILE_KEYS):
    body = json.dumps(_project(value, level, patterns, volatile), sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def runtime_policy(keys):
    """Return a strict runtime-field whitelist, or refuse an undeclared key."""
    keys = tuple(keys)
    unknown = sorted({key for key in keys if key not in RUNTIME_KEYS})
    need(not unknown, "REPRO_RUNTIME_FIELD: " + ",".join(unknown))
    return keys


def digest_file(path, root=None, volatile=VOLATILE_KEYS):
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
        entry["canonical_sha256"] = _canonical_digest(value, 1, patterns, volatile)
        entry["binding_sha256"] = _canonical_digest(value, 2, patterns, volatile)
        entry["substantive_fields"] = _leaves(_project(value, 2, patterns, volatile))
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


def scan(root, volatile=VOLATILE_KEYS):
    """Describe every file in one tree. Deterministic; no clock; no absolute path."""
    root = Path(root)
    need(root.is_dir(), "REPRO_ROOT")
    files = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        relative = path.relative_to(root).as_posix()
        files[relative] = digest_file(path, root, volatile)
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


BINDING_PAIRS = (("result_path", "result_sha256"), ("spec_path", "spec_sha256"),
                 ("dataset_path", "dataset_sha256"), ("handoff_path", "handoff_sha256"),
                 ("manifest_path", "manifest_sha256"))


def _binding_pairs(value):
    """Every (hash key, relative artifact path) pair a structured file declares."""
    if isinstance(value, dict):
        for path_key, hash_key in BINDING_PAIRS:
            if isinstance(value.get(path_key), str) and isinstance(value.get(hash_key), str):
                yield hash_key, value[path_key]
        dataset = value.get("dataset")
        if isinstance(dataset, dict):
            for path_key in ("path", "manifest"):
                if isinstance(dataset.get(path_key), str) and isinstance(dataset.get("sha256"), str):
                    yield "dataset.sha256", dataset[path_key]
        if isinstance(value.get("path"), str) and isinstance(value.get("sha256"), str):
            yield "sha256", value["path"]
        if isinstance(value.get("plan_sha256"), str):
            yield "plan_sha256", "plan.json"
        for item in value.values():
            yield from _binding_pairs(item)
    elif isinstance(value, list):
        for item in value:
            yield from _binding_pairs(item)


def _binding_digests(name, root):
    """Resolve the bindings a file strips, using artifacts in its own tree.

    A BINDINGS_ONLY comparison previously ignored every declared digest. That
    certified a summary whose bound result or dataset had changed. Here each
    declared path is resolved inside the same tree and its substantive digest
    is returned. A path outside the tree or an absent artifact resolves to
    nothing and is reported, never guessed.
    """
    root = Path(root).resolve()
    path = (root / name).resolve()
    if not path.is_file() or not path.is_relative_to(root):
        return {}
    try:
        value = _parse(path.read_bytes(), path.suffix)
    except (ValueError, UnicodeDecodeError, OSError):
        return {}
    resolved = {}
    for key, relative in _binding_pairs(value):
        target = (root / relative).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            continue
        try:
            identity = target.relative_to(root).as_posix()
            resolved[f"{key}:{identity}"] = digest_file(target, root)["canonical_sha256"]
        except (OSError, ValueError):
            continue
    return resolved


def compare(left, right, *, runtime_keys=None):
    """Compare two scanned trees. Read-only and order-independent.

    ``runtime_keys`` selects a strict runtime whitelist for new artifacts. Only
    the declared RUNTIME_KEYS are accepted; an undeclared key is
    ``REPRO_RUNTIME_FIELD``. The default keeps the historical field policy so a
    V001/V002 tree stays comparable.
    """
    volatile = VOLATILE_KEYS if runtime_keys is None else runtime_policy(runtime_keys)
    left_root = Path(left).resolve() if isinstance(left, (str, Path)) else None
    right_root = Path(right).resolve() if isinstance(right, (str, Path)) else None
    if isinstance(left, (str, Path)):
        left = scan(left, volatile)
    if isinstance(right, (str, Path)):
        right = scan(right, volatile)
    rows, counts = [], {name: 0 for name in CLASSES}
    for name in sorted(set(left["files"]) | set(right["files"])):
        a, b = left["files"].get(name), right["files"].get(name)
        if a is None or b is None:
            kind = "ONLY_LEFT" if b is None else "ONLY_RIGHT"
        else:
            kind = _classify(a, b)
            resolved = 0
            if kind == "BINDINGS_ONLY" and left_root is not None and right_root is not None:
                left_bindings = _binding_digests(name, left_root)
                right_bindings = _binding_digests(name, right_root)
                if left_bindings or right_bindings:
                    if set(left_bindings) != set(right_bindings):
                        kind = "DIFFERS"
                    elif any(left_bindings[key] != right_bindings[key]
                             for key in left_bindings):
                        kind = "DIFFERS"
                    else:
                        resolved = len(left_bindings)
        counts[kind] += 1
        row = {"path": name, "class": kind}
        if kind == "BINDINGS_ONLY" and left_root is not None and right_root is not None:
            row["resolved_bindings"] = resolved
        rows.append(row)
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


def _verify_v002(folder, summary):
    """Structural replay of a retained V002 campaign.

    V002 has no artifact-level status re-derivation (WP-03 added that for V003).
    It is still a known schema: its plan hash, dataset binding, ledger count and
    experiment list are re-derived. The weaker verification is named, not
    hidden, so a reader cannot mistake it for a full replay.
    """
    from src.research.spec import digest
    from . import ledger as L

    plan = read_json(Path(folder) / "plan.json")
    body = {key: value for key, value in plan.items()
            if key not in {"plan_sha256", "owner", "created_at_utc"}}
    need(digest(body) == summary.get("plan_sha256"), "PLAN_HASH_MISMATCH")
    need(summary.get("status") == "COMPLETE", "SUMMARY_STATUS_CHANGED")
    need((summary.get("dataset") or {}).get("sha256") == plan["dataset"]["sha256"],
         "SUMMARY_DATASET_CHANGED")
    counted = L.Ledger(Path(folder) / "trials.jsonl").count(summary["campaign_id"])
    declared = summary.get("ledger") or {}
    need(declared.get("configurations") == counted["configurations"],
         "LEDGER_COUNT_MISMATCH")
    need(isinstance(summary.get("experiments"), list), "SUMMARY_EXPERIMENT_SET_CHANGED")
    return {"status": "VERIFIED", "verification": "STRUCTURAL_ONLY",
            "plan_sha256": summary["plan_sha256"],
            "configurations": counted["configurations"],
            "confirmation": (summary.get("confirmation") or {}).get("status", "NOT_RUN"),
            "limitations": ["V002 is a retained schema. Outcome re-derivation exists only for V003."]}


def reproduce(root, *, require_campaign=False):
    """Re-verify every dataset and campaign run under one tree. Read-only.

    ``require_campaign`` is the acceptance mode: a tree that holds a verified
    dataset but no campaign is ``NO_CAMPAIGN``, not a successful reproduction.
    The historical default keeps the read-only dataset replay used before WP-19.
    """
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
        if not isinstance(summary, dict):
            continue
        schema = summary.get("schema")
        if not str(schema).startswith("LAB_CAMPAIGN_SUMMARY_"):
            continue
        folder = path.parent
        relative = folder.relative_to(root).as_posix()
        if schema not in CAMPAIGN_SUMMARY_SCHEMAS:
            failures.append({"artifact": relative,
                             "reason": f"REPRO_UNKNOWN_SCHEMA:{schema}"})
            continue
        try:
            if schema == "LAB_CAMPAIGN_SUMMARY_V003":
                checked = C.status(folder)
                verification = "FULL"
            else:
                checked = _verify_v002(folder, summary)
                verification = "STRUCTURAL_ONLY"
        except (LabError, OSError, ValueError, KeyError, TypeError) as error:
            failures.append({"artifact": relative, "reason": str(error)[:200]})
            continue
        if checked.get("status") != "VERIFIED":
            failures.append({"artifact": relative,
                             "reason": str(checked.get("reason", checked.get("status")))[:200]})
            continue
        campaigns.append({"run": relative, "schema": schema,
                          "verification": verification,
                          "plan_sha256": checked["plan_sha256"],
                          "configurations": checked["configurations"],
                          "confirmation": checked["confirmation"]})
    if require_campaign and not campaigns:
        failures.append({"artifact": ".", "reason": "NO_CAMPAIGN"})
    need(datasets or campaigns or failures, "REPRO_NOTHING_TO_VERIFY")
    return {
        "schema": SCHEMA, "status": "REPRODUCED" if not failures else "FAILED",
        "require_campaign": bool(require_campaign),
        "datasets": datasets, "campaigns": campaigns, "failures": failures,
        "variable_metadata": list(VOLATILE_KEYS),
        "runtime_metadata": list(RUNTIME_KEYS),
        "limitations": ["Re-verification proves construction, not correctness.",
                        "V002 replay is structural only; V003 replay re-derives outcomes."],
        "authorises": [],
    }


def reproduce_campaign(root):
    """Acceptance-mode reproduction: at least one campaign must verify."""
    return reproduce(root, require_campaign=True)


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

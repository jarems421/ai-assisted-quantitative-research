"""Run-root anchor: one signed root manifest over a campaign output (WP-02).

A hash chain proves that bytes are internally consistent. It does not prove
who wrote them: a writer can change a result and recompute every hash. This
module adds the smallest missing object, one anchor for the whole run root.

Three properties are reported separately, because they are not the same claim:

* ``content_matches`` -- every file under the run root matches the manifest.
* ``chain_consistent`` -- the manifest hashes to the root the anchor names.
* ``authentic`` -- the anchor carries a MAC that verifies with a key named by
  an owner-controlled trust file outside the run tree.

Only all three give ``ANCHORED``. A self-consistent chain with no key gives
``UNANCHORED`` and is never ``VERIFIED``.

Signature form. The anchor uses Ed25519 over the canonical signing body. The
key file is a 32-byte seed; the public key is derived from it. The trust file
maps the SHA-256 fingerprint of the public key to an owner name. It proves
possession of the private seed, not human identity. The key and the trust file
must live outside the run root, and optionally outside a caller-declared
checkout root. A pure-Python implementation in ``ed25519.py`` keeps the
repository dependency-free.

This module writes no scientific record and grants nothing. Every anchor keeps
``authorises: []``.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import ed25519
from .contracts_v003 import canonical_bytes

MANIFEST_SCHEMA = "RUN_ROOT_MANIFEST_V001"
ANCHOR_SCHEMA = "RUN_ANCHOR_V001"
TRUST_SCHEMA = "RUN_ANCHOR_TRUST_V001"
MANIFEST_FILE = "root_manifest.json"
ANCHOR_FILE = "anchor.json"

ANCHORED = "ANCHORED"
UNANCHORED = "UNANCHORED"
CONTENT_CHANGED = "CONTENT_CHANGED"
ROOT_CHANGED = "ANCHOR_ROOT_CHANGED"
SIGNATURE_INVALID = "ANCHOR_SIGNATURE_INVALID"
MISMATCH = "ANCHOR_MISMATCH"

KINDS = frozenset({"PLAN", "SUMMARY", "LEDGER", "RESULT", "CONFIRMATION",
                   "DATASET", "SPEC", "REPORT", "ANCHOR", "OTHER"})
_ANCHOR_FIELDS = {"schema", "run_id", "attempts", "artifact_root", "plan_sha256",
                  "root_sha256", "status", "signed_at", "authorises", "programme_id",
                  "journal_head_sha256", "key_fingerprint", "signature", "trust_owner"}


class AnchorError(ValueError):
    """A refusal with a stable code. The code is part of the contract."""


def _refuse(code, detail=""):
    raise AnchorError(f"{code}: {detail}" if detail else code)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _text(value, where):
    if not isinstance(value, str) or not value.strip():
        _refuse("ANCHOR_FIELD", where)
    return value


def _hash(value, where):
    _text(value, where)
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        _refuse("ANCHOR_HASH", where)
    return value


def _read_json(path, what):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        _refuse("ANCHOR_READ", f"{what}: {str(error)[:160]}")
    if not isinstance(value, dict):
        _refuse("ANCHOR_READ", what)
    return value


def _within(path, root):
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except ValueError:
        return False


def _refuse_inside(path, root, what):
    if _within(path, root):
        _refuse("ANCHOR_INSIDE_ROOT", f"{what}: {Path(path).name}")


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def kind_of(relative):
    """A deterministic kind label. It classifies, it does not interpret."""
    name = relative.rsplit("/", 1)[-1].lower()
    if name == "plan.json":
        return "PLAN"
    if name == "summary.json":
        return "SUMMARY"
    if name == "trials.jsonl":
        return "LEDGER"
    if name == "confirmation.json":
        return "CONFIRMATION"
    if name.startswith("confirm"):
        return "CONFIRMATION"
    if name in {"manifest.json", "dataset.json"} or name.startswith("dataset"):
        return "DATASET"
    if name == "result.json":
        return "RESULT"
    if name.startswith("spec") and name.endswith(".json"):
        return "SPEC"
    if name == "anchor.json" or name == "root_manifest.json":
        return "ANCHOR"
    if name.endswith((".md", ".txt", ".html")):
        return "REPORT"
    return "OTHER"


def _walk(run_root):
    """Every regular file under the root, with links refused, not followed."""
    run_root = Path(run_root)
    if not run_root.is_dir():
        _refuse("ANCHOR_ROOT_MISSING", str(run_root)[:160])
    found = []
    for folder, dirs, files in os.walk(run_root, followlinks=False):
        current = Path(folder)
        for name in list(dirs):
            candidate = current / name
            if candidate.is_symlink() or getattr(candidate, "is_junction", lambda: False)():
                _refuse("ANCHOR_PATH_ESCAPE", f"link: {candidate.name}")
        for name in files:
            candidate = current / name
            if candidate.is_symlink():
                _refuse("ANCHOR_PATH_ESCAPE", f"link: {candidate.name}")
            if not candidate.is_file():
                continue
            relative = candidate.relative_to(run_root).as_posix()
            found.append((relative, candidate))
    found.sort(key=lambda item: item[0])
    return found


def build_manifest(run_root, *, run_id, plan_sha256, summary_sha256=None,
                   created_at=None):
    """List every file under the run root, sorted, with its hash and kind."""
    _text(run_id, "run_id")
    _hash(plan_sha256, "plan_sha256")
    if summary_sha256 is not None:
        _hash(summary_sha256, "summary_sha256")
    artifacts = []
    seen = {}
    for relative, path in _walk(run_root):
        key = relative.casefold()
        if key in seen:
            _refuse("ANCHOR_PATH_ESCAPE", f"casefold collision: {seen[key]} / {relative}")
        seen[key] = relative
        artifacts.append({"path": relative, "sha256": _sha256_file(path),
                          "kind": kind_of(relative)})
    manifest = {"schema": MANIFEST_SCHEMA, "run_id": run_id,
                "plan_sha256": plan_sha256,
                "artifacts": artifacts, "authorises": [],
                "created_at": created_at or _now()}
    if summary_sha256 is not None:
        manifest["summary_sha256"] = summary_sha256
    return manifest


def manifest_root(manifest):
    """The one root hash of a manifest. No self-referential field."""
    _validate_manifest(manifest)
    return hashlib.sha256(canonical_bytes(manifest)).hexdigest()


def _validate_manifest(manifest):
    if not isinstance(manifest, dict):
        _refuse("ANCHOR_MANIFEST", "object")
    allowed = {"schema", "run_id", "plan_sha256", "summary_sha256", "artifacts",
               "created_at", "authorises"}
    unknown = sorted(set(manifest) - allowed)
    if unknown:
        _refuse("ANCHOR_MANIFEST", f"field: {','.join(unknown)}")
    if manifest.get("schema") != MANIFEST_SCHEMA:
        _refuse("ANCHOR_MANIFEST", "schema")
    for field in ("run_id", "plan_sha256", "created_at"):
        _text(manifest.get(field), field)
    _hash(manifest["plan_sha256"], "plan_sha256")
    if "summary_sha256" in manifest:
        _hash(manifest["summary_sha256"], "summary_sha256")
    if "authorises" in manifest and manifest["authorises"] != []:
        _refuse("ANCHOR_MANIFEST", "authorises")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list):
        _refuse("ANCHOR_MANIFEST", "artifacts")
    seen = set()
    for item in artifacts:
        if not isinstance(item, dict) or set(item) != {"path", "sha256", "kind"}:
            _refuse("ANCHOR_MANIFEST", "artifact fields")
        path = item["path"]
        if (not isinstance(path, str) or not path or "\\" in path
                or path.startswith(("/", "\\")) or ":" in path
                or any(part in {"", ".", ".."} for part in path.split("/"))):
            _refuse("ANCHOR_PATH_ESCAPE", str(path)[:80])
        _hash(item["sha256"], "artifact sha256")
        if item["kind"] not in KINDS:
            _refuse("ANCHOR_MANIFEST", "kind")
        folded = path.casefold()
        if folded in seen:
            _refuse("ANCHOR_PATH_ESCAPE", f"duplicate: {path}")
        seen.add(folded)
    if [item["path"] for item in artifacts] != sorted(item["path"] for item in artifacts):
        _refuse("ANCHOR_MANIFEST", "artifacts order")
    return manifest


def _validate_anchor(anchor):
    if not isinstance(anchor, dict):
        _refuse("ANCHOR_SCHEMA", "object")
    unknown = sorted(set(anchor) - _ANCHOR_FIELDS)
    if unknown:
        _refuse("ANCHOR_SCHEMA", f"field: {','.join(unknown)}")
    required = {"schema", "run_id", "attempts", "artifact_root", "plan_sha256",
                "root_sha256", "status", "signed_at", "authorises"}
    missing = sorted(required - set(anchor))
    if missing:
        _refuse("ANCHOR_SCHEMA", f"missing: {','.join(missing)}")
    if anchor.get("schema") != ANCHOR_SCHEMA:
        _refuse("ANCHOR_SCHEMA", "name")
    _text(anchor["run_id"], "run_id")
    _text(anchor["artifact_root"], "artifact_root")
    _hash(anchor["plan_sha256"], "plan_sha256")
    _hash(anchor["root_sha256"], "root_sha256")
    _text(anchor["signed_at"], "signed_at")
    if type(anchor["attempts"]) is not int or anchor["attempts"] < 1:
        _refuse("ANCHOR_SCHEMA", "attempts")
    if anchor["status"] not in {ANCHORED, UNANCHORED}:
        _refuse("ANCHOR_SCHEMA", "status")
    if not isinstance(anchor["authorises"], list) or anchor["authorises"]:
        _refuse("ANCHOR_SCHEMA", "authorises")
    for field in ("programme_id", "trust_owner"):
        if field in anchor:
            _text(anchor[field], field)
    if "journal_head_sha256" in anchor:
        _hash(anchor["journal_head_sha256"], "journal_head_sha256")
    if anchor["status"] == ANCHORED:
        _hash(anchor.get("key_fingerprint"), "key_fingerprint")
        _text(anchor.get("signature"), "signature")
    elif "signature" in anchor or "key_fingerprint" in anchor:
        _refuse("ANCHOR_SCHEMA", "unanchored record carries a signature")
    return anchor


def _signing_body(anchor):
    return {key: value for key, value in anchor.items() if key != "signature"}


def fingerprint(key):
    """The public name of a key: SHA-256 of the derived Ed25519 public key."""
    if not isinstance(key, (bytes, bytearray)) or len(key) != 32:
        _refuse("ANCHOR_KEY_MISSING", "fingerprint")
    try:
        public = ed25519.public_key(bytes(key))
    except ValueError as error:
        _refuse("ANCHOR_KEY_MISSING", str(error))
    return hashlib.sha256(public).hexdigest()


def _fingerprint(key):
    return fingerprint(key)


def _sign(key, anchor):
    return ed25519.sign(key, canonical_bytes(_signing_body(anchor)))


def _verify(key, anchor, signature):
    try:
        raw = bytes.fromhex(signature)
    except (TypeError, ValueError):
        return False
    return ed25519.verify(ed25519.public_key(key),
                          canonical_bytes(_signing_body(anchor)), raw)


def _load_key(key_path, run_root, checkout_root):
    key_path = Path(key_path)
    _refuse_inside(key_path, run_root, "key")
    if checkout_root is not None:
        _refuse_inside(key_path, checkout_root, "key")
    if not key_path.is_file():
        _refuse("ANCHOR_KEY_MISSING", str(key_path)[:160])
    try:
        key = key_path.read_bytes()
    except OSError as error:
        _refuse("ANCHOR_KEY_MISSING", str(error)[:160])
    if len(key) != 32:
        _refuse("ANCHOR_KEY_MISSING", "Ed25519 seed must be exactly 32 bytes")
    return key


def _load_trust(trust_path, run_root, checkout_root):
    trust_path = Path(trust_path)
    _refuse_inside(trust_path, run_root, "trust")
    if checkout_root is not None:
        _refuse_inside(trust_path, checkout_root, "trust")
    if not trust_path.is_file():
        _refuse("ANCHOR_TRUST_MISSING", str(trust_path)[:160])
    value = _read_json(trust_path, "trust")
    if set(value) - {"schema", "keys", "note"}:
        _refuse("ANCHOR_TRUST_MISSING", "trust fields")
    if value.get("schema") != TRUST_SCHEMA or not isinstance(value.get("keys"), dict):
        _refuse("ANCHOR_TRUST_MISSING", "trust schema")
    keys = {}
    for fingerprint, entry in value["keys"].items():
        _hash(fingerprint, "trust fingerprint")
        if not isinstance(entry, dict) or set(entry) - {"owner", "key_id"}:
            _refuse("ANCHOR_TRUST_MISSING", f"trust entry: {fingerprint[:12]}")
        _text(entry.get("owner"), "trust owner")
        keys[fingerprint] = dict(entry)
    return keys


def _write_once(path, value):
    path = Path(path)
    raw = canonical_bytes(value)
    if path.exists():
        if path.is_file() and path.read_bytes() == raw:
            return False
        _refuse("ANCHOR_EXISTS", path.name)
    if not path.parent.is_dir():
        _refuse("ANCHOR_WRITE", f"parent: {path.parent.name}")
    try:
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY
                         | getattr(os, "O_BINARY", 0))
    except FileExistsError:
        if path.is_file() and path.read_bytes() == raw:
            return False
        _refuse("ANCHOR_EXISTS", path.name)
    try:
        view = memoryview(raw)
        while view:
            written = os.write(handle, view)
            if written <= 0:
                _refuse("ANCHOR_WRITE", path.name)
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


def seal(run_root, out_dir, *, run_id, plan_sha256, summary_sha256=None,
         programme_id=None, attempts=1, journal_head_sha256=None,
         key_path=None, trust_path=None, checkout_root=None, trust_owner=None):
    """Write the root manifest and one anchor.

    No key and no trust gives ``UNANCHORED``. A declared key that is missing or
    comes without a trust file is a configuration error and is refused, not
    silently downgraded.
    """
    if type(attempts) is not int or attempts < 1:
        _refuse("ANCHOR_SCHEMA", "attempts")
    run_root = Path(run_root).resolve()
    out_dir = Path(out_dir).resolve()
    _refuse_inside(out_dir, run_root, "output")
    if out_dir == run_root:
        _refuse("ANCHOR_INSIDE_ROOT", "output")
    if out_dir.exists() and not out_dir.is_dir():
        _refuse("ANCHOR_WRITE", "output is not a directory")
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = build_manifest(run_root, run_id=run_id, plan_sha256=plan_sha256,
                              summary_sha256=summary_sha256)
    root_sha256 = hashlib.sha256(canonical_bytes(manifest)).hexdigest()
    anchor = {"schema": ANCHOR_SCHEMA, "run_id": run_id, "attempts": attempts,
              "artifact_root": str(run_root), "plan_sha256": plan_sha256,
              "root_sha256": root_sha256, "status": UNANCHORED,
              "signed_at": _now(), "authorises": []}
    if programme_id is not None:
        _text(programme_id, "programme_id")
        anchor["programme_id"] = programme_id
    if journal_head_sha256 is not None:
        _hash(journal_head_sha256, "journal_head_sha256")
        anchor["journal_head_sha256"] = journal_head_sha256

    if key_path is not None or trust_path is not None:
        if key_path is None:
            _refuse("ANCHOR_KEY_MISSING", "trust without key")
        if trust_path is None:
            _refuse("ANCHOR_TRUST_MISSING", "key without trust")
        key = _load_key(key_path, run_root, checkout_root)
        trust = _load_trust(trust_path, run_root, checkout_root)
        fingerprint = _fingerprint(key)
        entry = trust.get(fingerprint)
        if entry is None:
            _refuse("ANCHOR_TRUST_MISSING", f"untrusted key: {fingerprint[:12]}")
        anchor["key_fingerprint"] = fingerprint
        anchor["trust_owner"] = entry["owner"]
        if trust_owner is not None and trust_owner != entry["owner"]:
            _refuse("ANCHOR_TRUST_MISSING", "owner mismatch")
        # Sign the final body. The status is inside the MAC, so a writer cannot
        # downgrade ANCHORED to UNANCHORED and keep a valid signature.
        anchor["status"] = ANCHORED
        anchor["signature"] = _sign(key, anchor).hex()

    _validate_anchor(anchor)
    manifest_path = out_dir / MANIFEST_FILE
    anchor_path = out_dir / ANCHOR_FILE
    _write_once(manifest_path, manifest)
    _write_once(anchor_path, anchor)
    return {"manifest": manifest, "anchor": anchor, "manifest_path": str(manifest_path),
            "anchor_path": str(anchor_path), "root_sha256": root_sha256,
            "status": anchor["status"], "authorises": []}


def _verdict(status, *, content_matches, chain_consistent, authentic, reason,
             manifest, anchor):
    return {"schema": "RUN_ANCHOR_VERDICT_V001", "status": status,
            "content_matches": content_matches, "chain_consistent": chain_consistent,
            "authentic": authentic, "reason": reason,
            "run_id": anchor["run_id"], "root_sha256": anchor["root_sha256"],
            "artifact_count": len(manifest["artifacts"]),
            "checked_at": _now(), "authorises": []}


def _content_state(run_root, manifest):
    """Compare the files on disk with the stored manifest, both directions."""
    listed = {item["path"]: item["sha256"] for item in manifest["artifacts"]}
    present = {}
    for relative, path in _walk(run_root):
        present[relative] = _sha256_file(path)
    missing = sorted(set(listed) - set(present))
    extra = sorted(set(present) - set(listed))
    changed = sorted(name for name in set(listed) & set(present)
                     if listed[name] != present[name])
    if missing or extra or changed:
        detail = "; ".join(part for part in (
            f"missing: {','.join(missing)}" if missing else "",
            f"extra: {','.join(extra)}" if extra else "",
            f"changed: {','.join(changed)}" if changed else "") if part)
        return False, detail
    return True, ""


def verify_anchor(manifest_path, anchor_path, *, run_root=None, key_path=None,
                  trust_path=None, checkout_root=None, expected_plan_sha256=None,
                  expected_run_id=None, expected_programme_id=None,
                  expected_trust_sha256=None, expected_owner=None):
    """Recompute the root and check the MAC. Returns a verdict, never a claim."""
    anchor = _validate_anchor(_read_json(anchor_path, "anchor"))
    manifest = _validate_manifest(_read_json(manifest_path, "manifest"))
    if manifest.get("run_id") != anchor["run_id"]:
        return _verdict(MISMATCH, content_matches=False, chain_consistent=False,
                        authentic=False, reason="RUN_ID", manifest=manifest, anchor=anchor)
    root = Path(run_root or anchor["artifact_root"]).resolve()
    _refuse_inside(manifest_path, root, "manifest")
    _refuse_inside(anchor_path, root, "anchor")
    for item in manifest["artifacts"]:
        target = root / item["path"]
        if not _within(target, root):
            _refuse("ANCHOR_PATH_ESCAPE", item["path"][:80])

    content_matches, detail = _content_state(root, manifest)
    if not content_matches:
        return _verdict(CONTENT_CHANGED, content_matches=False, chain_consistent=False,
                        authentic=False, reason=detail, manifest=manifest, anchor=anchor)

    expected = [(expected_run_id, anchor["run_id"], "RUN_ID"),
                (expected_plan_sha256, anchor["plan_sha256"], "PLAN"),
                (expected_programme_id, anchor.get("programme_id"), "PROGRAMME")]
    for wanted, actual, label in expected:
        if wanted is not None and wanted != actual:
            return _verdict(MISMATCH, content_matches=True, chain_consistent=True,
                            authentic=False, reason=label, manifest=manifest, anchor=anchor)

    recomputed = hashlib.sha256(canonical_bytes(manifest)).hexdigest()
    if recomputed != anchor["root_sha256"]:
        return _verdict(ROOT_CHANGED, content_matches=True, chain_consistent=False,
                        authentic=False, reason="manifest root", manifest=manifest,
                        anchor=anchor)

    if anchor["status"] == UNANCHORED:
        return _verdict(UNANCHORED, content_matches=True, chain_consistent=True,
                        authentic=False, reason="no trusted key", manifest=manifest,
                        anchor=anchor)

    if trust_path is None:
        return _verdict(UNANCHORED, content_matches=True, chain_consistent=True,
                        authentic=False, reason="ANCHOR_TRUST_MISSING",
                        manifest=manifest, anchor=anchor)
    if expected_trust_sha256 is not None:
        try:
            trust_sha = _sha256_file(trust_path)
        except OSError:
            return _verdict(UNANCHORED, content_matches=True, chain_consistent=True,
                            authentic=False, reason="ANCHOR_TRUST_MISSING",
                            manifest=manifest, anchor=anchor)
        if trust_sha != expected_trust_sha256:
            return _verdict(SIGNATURE_INVALID, content_matches=True, chain_consistent=True,
                            authentic=False, reason="trust file changed",
                            manifest=manifest, anchor=anchor)
    try:
        trust = _load_trust(trust_path, root, checkout_root)
    except AnchorError as error:
        if "ANCHOR_TRUST_MISSING" not in str(error):
            raise
        return _verdict(UNANCHORED, content_matches=True, chain_consistent=True,
                        authentic=False, reason="ANCHOR_TRUST_MISSING",
                        manifest=manifest, anchor=anchor)
    if key_path is None:
        return _verdict(UNANCHORED, content_matches=True, chain_consistent=True,
                        authentic=False, reason="ANCHOR_KEY_MISSING",
                        manifest=manifest, anchor=anchor)
    try:
        key = _load_key(key_path, root, checkout_root)
    except AnchorError as error:
        if "ANCHOR_KEY_MISSING" not in str(error):
            raise
        return _verdict(UNANCHORED, content_matches=True, chain_consistent=True,
                        authentic=False, reason="ANCHOR_KEY_MISSING",
                        manifest=manifest, anchor=anchor)

    fingerprint = _fingerprint(key)
    if expected_owner is not None and fingerprint in trust \
            and trust[fingerprint]["owner"] != expected_owner:
        return _verdict(SIGNATURE_INVALID, content_matches=True, chain_consistent=True,
                        authentic=False, reason="owner mismatch", manifest=manifest,
                        anchor=anchor)
    if fingerprint != anchor["key_fingerprint"] or fingerprint not in trust:
        return _verdict(SIGNATURE_INVALID, content_matches=True, chain_consistent=True,
                        authentic=False, reason="key not trusted", manifest=manifest,
                        anchor=anchor)
    if not _verify(key, anchor, anchor["signature"]):
        return _verdict(SIGNATURE_INVALID, content_matches=True, chain_consistent=True,
                        authentic=False, reason="signature mismatch", manifest=manifest,
                        anchor=anchor)
    return _verdict(ANCHORED, content_matches=True, chain_consistent=True,
                    authentic=True, reason=trust[fingerprint]["owner"],
                    manifest=manifest, anchor=anchor)


# The audit names this entry point `verify_anchor`; keep one alias for callers
# that read the shorter spelling in the specification.
verify = verify_anchor

__all__ = ["AnchorError", "ANCHORED", "UNANCHORED", "CONTENT_CHANGED", "ROOT_CHANGED",
           "SIGNATURE_INVALID", "MISMATCH", "build_manifest", "manifest_root",
           "kind_of", "fingerprint", "seal", "verify_anchor", "verify"]

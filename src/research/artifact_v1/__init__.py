"""One implementation of create-once artifacts, hashing and strict JSON.

Search, PBO and the pipeline share this module. It does not decide what an
artifact means; it only writes bytes once and reads JSON safely.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from src.research.spec import canonical


class ArtifactError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise ArtifactError(message)


def out_path(value):
    p = Path(value).absolute()
    for part in (p, *p.parents):
        need(not part.is_symlink() and not (hasattr(part, "is_junction") and part.is_junction()), "OUTPUT_LINK")
    need(not any(x.lower() in {".git", ".env", ".ssh", ".aws"} for x in p.parts), "OUTPUT_PRIVATE")
    return p


def _pairs(items):
    out = {}
    for key, value in items:
        need(key not in out, "JSON_DUPLICATE_KEY")
        out[key] = value
    return out


def read_json(path):
    p = Path(path)
    need(p.is_file() and not p.is_symlink(), "JSON_FILE")
    try:
        return json.loads(p.read_bytes(), object_pairs_hook=_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ArtifactError("JSON_NONFINITE")))
    except json.JSONDecodeError as error:
        raise ArtifactError("JSON_INVALID") from error


def write_once(path, raw):
    p = Path(path)
    if p.exists():
        need(p.read_bytes() == raw, f"FILE_EXISTS:{p.name}")
        return
    with p.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())


def write_json_once(path, value):
    write_once(path, canonical(value) + b"\n")


def hash_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

"""One implementation of create-once artifacts, hashing and strict JSON.

Search, PBO and the pipeline share this module. It does not decide what an
artifact means; it only writes bytes once and reads JSON safely.
"""
from __future__ import annotations

import hashlib
import json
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
    """Create one artifact with the shared crash-safe writer.

    The writer lives in ``lab_v1.contracts_v003`` so a create-once record has
    one implementation across the programme. A different existing byte string
    keeps the historical ``FILE_EXISTS`` refusal.
    """
    p = Path(path)
    from src.research.lab_v1 import contracts_v003 as K
    try:
        K.atomic_write_once(p, raw)
    except K.ContractError as error:
        message = str(error)
        if message.startswith("WRITE_EXISTS"):
            raise ArtifactError(f"FILE_EXISTS:{p.name}") from error
        raise ArtifactError(message) from error


def write_once_relative(base, value, raw):
    """Write one artifact named by a declared relative path under ``base``.

    The path is resolved by the one shared ``safe_relative`` helper, so an
    absolute path, a traversal, a link or a casefold collision is refused
    before any file is opened.
    """
    from src.research.lab_v1 import contracts_v003 as K
    try:
        target = K.safe_relative(base, value)
    except K.ContractError as error:
        raise ArtifactError(str(error)) from error
    return write_once(target, raw)


def write_json_once(path, value):
    write_once(path, canonical(value) + b"\n")


def hash_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

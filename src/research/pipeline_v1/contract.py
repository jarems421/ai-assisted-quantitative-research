"""Strict manifest validation for one reproducible offline pipeline."""
from __future__ import annotations

import re
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.spec import digest
from src.research.search_v1 import contract as SC
from . import MANIFEST_SCHEMA

ID = re.compile(r"PIPE-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HASH = re.compile(r"[0-9a-f]{64}")


class PipelineError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise PipelineError(message)


def text(value, where, *, limit=4000):
    need(isinstance(value, str) and value.strip() and len(value) <= limit, f"{where}: text required")
    need(value.strip().upper() not in {"UNKNOWN", "TBD", "N/A", "NONE"}, f"{where}: unresolved value refused")
    return value.strip()


def exact(value, keys, where):
    need(isinstance(value, dict), f"{where}: object required")
    missing, extra = set(keys) - set(value), set(value) - set(keys)
    need(not missing, f"{where}: missing {sorted(missing)}")
    need(not extra, f"{where}: unknown fields {sorted(extra)}")
    return value


def _file(root, value, where):
    need(isinstance(value, str) and value.strip(), f"{where}: path required")
    p = (Path(root) / value).resolve()
    need(p.is_file() and not p.is_symlink(), f"{where}: file missing")
    return p


def validate(manifest, root):
    exact(manifest, {"schema", "pipeline_id", "question", "search", "pbo", "forward", "rules", "notes"}, "PIPELINE")
    need(manifest["schema"] == MANIFEST_SCHEMA, "PIPELINE_SCHEMA")
    need(isinstance(manifest["pipeline_id"], str) and ID.fullmatch(manifest["pipeline_id"]), "PIPELINE_ID")
    text(manifest["question"], "QUESTION")
    rules = exact(manifest["rules"], {"require_full_chain", "maximum_pbo"}, "RULES")
    need(type(rules["require_full_chain"]) is bool, "REQUIRE_FULL_CHAIN")
    need(type(rules["maximum_pbo"]) in (int, float) and not isinstance(rules["maximum_pbo"], bool)
         and 0 <= rules["maximum_pbo"] <= 1, "MAXIMUM_PBO")
    manifest["_search_resolved"] = str(_file(root, manifest["search"], "SEARCH_MANIFEST"))
    search = SC.validate(read_json(manifest["_search_resolved"]), Path(manifest["_search_resolved"]).parent)
    manifest["_search_validated"] = search
    if rules["require_full_chain"]:
        for hyp in search["hypotheses"]:
            need([s["stage"] for s in hyp["stages"]] == ["CRUCIBLE", "WHETSTONE", "TEMPER"],
                 "FULL_CHAIN_REQUIRED: each hypothesis must declare Crucible, Whetstone, Temper in order")
        need(manifest["pbo"] is not None, "PBO_REQUIRED_FOR_FULL_CHAIN")
        need(manifest["forward"] is not None, "FORWARD_REQUIRED_FOR_FULL_CHAIN")
    ids = {h["id"] for h in search["hypotheses"]}
    if manifest["pbo"] is not None:
        pbo = exact(manifest["pbo"], {"matrix", "blocks", "hypothesis_id", "matrix_sha256"}, "PBO")
        manifest["_pbo_matrix_resolved"] = str(_file(root, pbo["matrix"], "PBO_MATRIX"))
        need(type(pbo["blocks"]) is int and 4 <= pbo["blocks"] <= 16 and pbo["blocks"] % 2 == 0, "PBO_BLOCKS")
        need(pbo["hypothesis_id"] in ids, "PBO_HYPOTHESIS_UNKNOWN")
        need(isinstance(pbo["matrix_sha256"], str) and HASH.fullmatch(pbo["matrix_sha256"]), "PBO_MATRIX_HASH")
    if manifest["forward"] is not None:
        forward = exact(manifest["forward"], {"forecast", "hypothesis_id", "forecast_sha256"}, "FORWARD")
        manifest["_forecast_resolved"] = str(_file(root, forward["forecast"], "FORECAST"))
        need(forward["hypothesis_id"] in ids, "FORWARD_HYPOTHESIS_UNKNOWN")
        need(isinstance(forward["forecast_sha256"], str) and HASH.fullmatch(forward["forecast_sha256"]), "FORECAST_HASH")
    if manifest["pbo"] is not None and manifest["forward"] is not None:
        need(manifest["pbo"]["hypothesis_id"] == manifest["forward"]["hypothesis_id"], "BINDING_HYPOTHESIS_MISMATCH")
    if manifest["notes"] is not None:
        text(manifest["notes"], "NOTES", limit=8000)
    manifest["_sha256"] = digest({k: v for k, v in manifest.items() if not k.startswith("_")})
    return manifest


def clean(manifest):
    return {k: v for k, v in manifest.items() if not k.startswith("_")}

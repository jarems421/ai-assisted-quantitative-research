"""Strict manifest validation for one bounded search campaign."""
from __future__ import annotations

import math
import re
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.spec import canonical, digest
from . import MANIFEST_SCHEMA

ID = re.compile(r"SRCH-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HID = re.compile(r"HYP-[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
STAGES = {"CRUCIBLE", "WHETSTONE", "TEMPER"}


class SearchError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise SearchError(message)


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


def validate(manifest, root):
    exact(manifest, {"schema", "campaign_id", "question", "hypotheses", "rules"}, "MANIFEST")
    need(manifest["schema"] == MANIFEST_SCHEMA, "MANIFEST_SCHEMA")
    need(isinstance(manifest["campaign_id"], str) and ID.fullmatch(manifest["campaign_id"]), "CAMPAIGN_ID")
    text(manifest["question"], "QUESTION")
    need(isinstance(manifest["hypotheses"], list) and 1 <= len(manifest["hypotheses"]) <= 100, "HYPOTHESES")
    seen = set()
    for i, hyp in enumerate(manifest["hypotheses"]):
        exact(hyp, {"id", "rationale", "tags", "stages"}, f"HYPOTHESIS_{i}")
        need(isinstance(hyp["id"], str) and HID.fullmatch(hyp["id"]), f"HYPOTHESIS_{i}_ID")
        need(hyp["id"] not in seen, f"HYPOTHESIS_{i}_DUPLICATE")
        seen.add(hyp["id"])
        text(hyp["rationale"], f"HYPOTHESIS_{i}_RATIONALE", limit=2000)
        need(isinstance(hyp["tags"], list) and len(hyp["tags"]) <= 20
             and all(isinstance(t, str) and t.strip() and len(t) <= 60 for t in hyp["tags"]), f"HYPOTHESIS_{i}_TAGS")
        need(isinstance(hyp["stages"], list) and 1 <= len(hyp["stages"]) <= 8, f"HYPOTHESIS_{i}_STAGES")
        for j, stage in enumerate(hyp["stages"]):
            exact(stage, {"stage", "spec"}, f"HYPOTHESIS_{i}_STAGE_{j}")
            need(stage["stage"] in STAGES, f"HYPOTHESIS_{i}_STAGE_{j}_KIND")
            need(isinstance(stage["spec"], str) and stage["spec"].strip(), f"HYPOTHESIS_{i}_STAGE_{j}_SPEC")
            p = (Path(root) / stage["spec"]).resolve()
            need(p.is_file(), f"HYPOTHESIS_{i}_STAGE_{j}_SPEC_MISSING")
            stage["_resolved"] = str(p)
    r = exact(manifest["rules"], {"max_stage_runs", "stop_on_candidate"}, "RULES")
    need(type(r["max_stage_runs"]) is int and 1 <= r["max_stage_runs"] <= 200, "MAX_STAGE_RUNS")
    need(type(r["stop_on_candidate"]) is bool, "RULE_FLAGS")
    manifest["_sha256"] = digest({k: v for k, v in manifest.items() if not k.startswith("_")})
    return manifest

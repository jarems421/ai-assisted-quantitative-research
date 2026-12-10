"""Turn a validated Scout handoff into a campaign the Lab owner can check.

This is the consumer the intelligence layer was missing. The Scout side produced
a ``SCOUT_TO_LAB_HANDOFF_V001`` value and validated it against the Lab field
set; nothing in the campaign path read it. This module reads one recorded
handoff and writes one ``LAB_CAMPAIGN_V002`` manifest whose experiments are
copied field for field.

What it will not do:

* it does not change an experiment, a hypothesis id, a family or a tag;
* it does not invent a spec path, a dataset, a budget or an experiment;
* it does not approve the plan hash, and it does not run the campaign.

A campaign built here still needs the owner's own ``plan_sha256`` confirmation.
The Scout handoff hash is recorded beside the manifest so the campaign can be
traced back to the exact generation batch that produced it.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.research.artifact_v1 import read_json, write_json_once, write_once
from src.research.spec import digest

from . import SCHEMA as CAMPAIGN_SCHEMA
from . import LabError, need

SCHEMA = "LAB_CAMPAIGN_FROM_HANDOFF_V001"
HANDOFF_SCHEMA = "SCOUT_TO_LAB_HANDOFF_V001"
SESSION_SCHEMA = "INTELLIGENCE_OPERATIONAL_SCOUT_V001"
STAGES = ("crucible", "whetstone", "temper")
# The exact Lab experiment field set. A handoff carrying anything else is refused
# rather than silently trimmed, because a dropped field is a silent edit.
EXPERIMENT_FIELDS = frozenset({"id", "hypothesis_id", "family", "comparison_family",
                               "specs", "review_tier", "tags", "tuning", "hypothesis"})


def _hash(value):
    return (isinstance(value, str) and len(value) == 64
            and all(character in "0123456789abcdef" for character in value))


def handoff_body(value):
    """The recorded handoff without its own digest, so the digest can be re-derived."""
    return {key: item for key, item in value.items() if key != "handoff_sha256"}


def load_handoff(path):
    """Read one handoff and re-derive its hash. A silent edit is refused.

    A recorded Scout session (``INTELLIGENCE_OPERATIONAL_SCOUT_V001``) is accepted
    too: the handoff it validated is the value that was recorded, so an owner does
    not have to extract it by hand.
    """
    path = Path(path)
    need(path.is_file(), "HANDOFF_MISSING")
    value = read_json(path)
    if isinstance(value, dict) and value.get("schema") == SESSION_SCHEMA:
        recorded = value.get("handoff")
        need(isinstance(recorded, dict), "SESSION_WITHOUT_HANDOFF")
        value = recorded
    need(isinstance(value, dict) and value.get("schema") == HANDOFF_SCHEMA,
         "HANDOFF_SCHEMA")
    need(_hash(value.get("handoff_sha256")), "HANDOFF_SHA256")
    need(digest(handoff_body(value)) == value["handoff_sha256"], "HANDOFF_CHANGED")
    from src.research.intelligence_v1 import operational as OP
    checked = OP.validate_handoff(value)
    need(checked["status"] == "VALID", "HANDOFF_INVALID")
    return value, checked


def _spec_map(specs, experiments):
    """Map every accepted experiment to its three declared spec paths."""
    need(isinstance(specs, dict), "SPECS_REQUIRED")
    wanted = {row["id"] for row in experiments}
    need(set(specs) == wanted,
         "SPECS_EXPERIMENT_MISMATCH:missing=" + ",".join(sorted(wanted - set(specs))) +
         ";unknown=" + ",".join(sorted(set(specs) - wanted)))
    mapping = {}
    for experiment_id in sorted(specs):
        row = specs[experiment_id]
        need(isinstance(row, dict) and set(row) == set(STAGES),
             f"SPECS_STAGES:{experiment_id}")
        for stage in STAGES:
            need(isinstance(row[stage], str) and row[stage].strip(),
                 f"SPECS_PATH:{experiment_id}:{stage}")
        mapping[experiment_id] = {stage: row[stage].strip() for stage in STAGES}
    return mapping


def build(handoff_path, out, *, campaign_id, question, dataset, specs, rules,
          fixture="SYNTHETIC", memory_root=None, selection=None, maximum_pbo=None):
    """Write one campaign manifest from one handoff. It executes nothing.

    ``specs`` maps each accepted experiment id to the three stage spec paths,
    relative to the output directory. ``rules`` is the declared budget; the
    campaign's own preflight decides whether it is enough.
    """
    value, checked = load_handoff(handoff_path)
    experiments = value.get("experiments") or []
    need(experiments, "HANDOFF_NO_ACCEPTED_EXPERIMENT")
    need(isinstance(campaign_id, str) and campaign_id.strip(), "CAMPAIGN_ID")
    need(isinstance(question, str) and question.strip(), "QUESTION")
    need(isinstance(dataset, dict) and set(dataset) == {"manifest", "sha256"},
         "DATASET_BINDING")
    need(isinstance(rules, dict) and rules.get("max_experiments") is not None
         and rules.get("max_stage_runs") is not None, "RULES_REQUIRED")
    need(rules["max_experiments"] >= len(experiments), "MAX_EXPERIMENTS_TOO_SMALL")
    need(isinstance(fixture, str) and fixture in {"SYNTHETIC", "RETROSPECTIVE"},
         "FIXTURE")
    mapping = _spec_map(specs, experiments)
    copied, seen = [], set()
    for index, experiment in enumerate(experiments):
        extra = set(experiment) - EXPERIMENT_FIELDS
        need(not extra, f"EXPERIMENT_{index}_FIELDS:{sorted(extra)}")
        need(experiment["id"] not in seen, f"EXPERIMENT_DUPLICATE:{experiment['id']}")
        seen.add(experiment["id"])
        # Copy every field as recorded. ``specs`` is rebound to the declared
        # campaign-relative paths, which is the only permitted substitution and
        # it is recorded in the returned binding.
        copied.append({key: json.loads(json.dumps(experiment[key]))
                       for key in experiment if key != "specs"}
                      | {"specs": mapping[experiment["id"]]})
    manifest = {
        "schema": CAMPAIGN_SCHEMA,
        "campaign_id": campaign_id.strip(),
        "fixture": fixture,
        "question": question.strip(),
        "dataset": {"manifest": dataset["manifest"], "sha256": dataset["sha256"]},
        "selection": selection or {"policy": "FIXED"},
        "experiments": copied,
        "rules": json.loads(json.dumps(rules)),
    }
    if maximum_pbo is not None:
        need(type(maximum_pbo) in (int, float) and 0.0 <= maximum_pbo <= 1.0, "MAXIMUM_PBO")
        manifest.setdefault("rules", {})["maximum_pbo"] = maximum_pbo
    if memory_root is not None:
        need(isinstance(memory_root, str) and memory_root.strip(), "MEMORY_ROOT")
        manifest["memory"] = {"root": memory_root.strip()}
    out = Path(out)
    need(not (out / "campaign.json").exists(), "CAMPAIGN_EXISTS")
    out.mkdir(parents=True, exist_ok=True)
    binding = {
        "schema": SCHEMA,
        "handoff": {"path": str(Path(handoff_path)), "sha256": value["handoff_sha256"]},
        "handoff_status": checked["status"],
        "lane": value.get("lane"),
        "objective_sha256": value.get("objective_sha256"),
        "campaign_id": manifest["campaign_id"],
        "experiments": [{"id": row["id"], "hypothesis_id": row["hypothesis_id"],
                         "family": row["family"],
                         "comparison_family": row["comparison_family"],
                         "review_tier": row.get("review_tier", "STANDARD"),
                         "specs": row["specs"]} for row in copied],
        "deferred": value.get("deferred") or [],
        # A deferred card is not a silent drop: it is recorded here so the owner
        # sees the cards this campaign does not test.
        "counts": {"accepted": len(copied), "deferred": len(value.get("deferred") or [])},
        "authorises": [],
    }
    binding["binding_sha256"] = digest({**binding, "manifest": manifest})
    write_json_once(out / "campaign.json", manifest)
    write_once(out / "source_binding.json",
               (json.dumps(binding, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"))
    from . import campaign as C
    checked_campaign = C.check(out / "campaign.json")
    return {"status": "BUILT", "campaign": str(out / "campaign.json"),
            "binding": str(out / "source_binding.json"),
            "binding_sha256": binding["binding_sha256"],
            "plan_sha256": checked_campaign.get("plan_sha256"),
            "campaign_status": checked_campaign.get("status"),
            "budget": checked_campaign.get("budget"),
            "experiments": len(copied),
            "deferred": len(binding["deferred"]),
            "authorises": []}

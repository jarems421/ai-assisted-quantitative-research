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
import re
from pathlib import Path

from src.research.artifact_v1 import read_json, write_json_once, write_once
from src.research.spec import digest

from . import SCHEMA as CAMPAIGN_SCHEMA
from . import LabError, need
from . import contracts_v003 as K
from . import campaign as C

SCHEMA = "LAB_CAMPAIGN_FROM_HANDOFF_V001"
HANDOFF_SCHEMA = "SCOUT_TO_LAB_HANDOFF_V001"
HANDOFF_SCHEMA_V2 = "SCOUT_TO_LAB_HANDOFF_V002"
CAMPAIGN_SCHEMA_V3 = "LAB_CAMPAIGN_V003"
SESSION_SCHEMA = "INTELLIGENCE_OPERATIONAL_SCOUT_V001"
STAGES = ("crucible", "whetstone", "temper")
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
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
    need(isinstance(value, dict), "HANDOFF_OBJECT")
    from src.research.intelligence_v1 import operational as OP
    if value.get("schema") == HANDOFF_SCHEMA_V2:
        need(_hash(value.get("handoff_sha256")), "HANDOFF_SHA256")
        checked = OP.validate_handoff_v2(value)
        need(checked["status"] == "VALID", "HANDOFF_INVALID")
        return value, checked
    need(value.get("schema") == HANDOFF_SCHEMA, "HANDOFF_SCHEMA")
    need(_hash(value.get("handoff_sha256")), "HANDOFF_SHA256")
    need(digest(handoff_body(value)) == value["handoff_sha256"], "HANDOFF_CHANGED")
    checked = OP.validate_handoff(value)
    need(checked["status"] == "VALID", "HANDOFF_INVALID")
    return value, checked


def _materialise_spec(out, experiment_id, stage, value):
    """Return a campaign-relative spec path, copying an external spec once.

    A campaign manifest may name only relative paths. A caller often holds the
    approved stage specs outside the output directory, so an absolute path is
    copied byte for byte into ``specs/<id>/<stage>.json``. The copy keeps the
    content the handoff hashed; a path already under the campaign root is made
    relative without a second copy.
    """
    need(isinstance(experiment_id, str) and SAFE_ID.fullmatch(experiment_id), "SPECS_ID_INVALID")
    need(isinstance(value, str) and value.strip(), f"SPECS_PATH:{experiment_id}:{stage}")
    source = Path(value.strip())
    if not source.is_absolute():
        return value.strip()
    out = Path(out).resolve()
    source = source.resolve()
    if source.is_relative_to(out):
        return source.relative_to(out).as_posix()
    relative = Path("specs") / experiment_id / f"{stage}.json"
    target = out / relative
    raw = source.read_bytes()
    if target.exists():
        need(target.read_bytes() == raw, f"SPECS_CONFLICT:{experiment_id}:{stage}")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        write_once(target, raw)
    return relative.as_posix()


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
          fixture="SYNTHETIC", memory_root=None, selection=None, maximum_pbo=None,
          programme_id=None, tags=None, programme_root=None):
    """Write one campaign manifest from one handoff. It executes nothing.

    ``specs`` maps each accepted experiment id to the three stage spec paths,
    relative to the output directory. ``rules`` is the declared budget; the
    campaign's own preflight decides whether it is enough. A V002 handoff builds
    ``LAB_CAMPAIGN_V003`` and requires ``programme_id``.
    """
    value, checked = load_handoff(handoff_path)
    if value.get("schema") == HANDOFF_SCHEMA_V2:
        return _build_v2(value, checked, out, handoff_path=handoff_path,
                         campaign_id=campaign_id, question=question,
                         dataset=dataset, specs=specs, rules=rules, fixture=fixture,
                         memory_root=memory_root, selection=selection,
                         maximum_pbo=maximum_pbo, programme_id=programme_id, tags=tags,
                         programme_root=programme_root)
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
    out = Path(out)
    need(not (out / "campaign.json").exists(), "CAMPAIGN_EXISTS")
    out.mkdir(parents=True, exist_ok=True)
    mapping = {row_id: {stage: _materialise_spec(out, row_id, stage, path)
                        for stage, path in row.items()}
               for row_id, row in _spec_map(specs, experiments).items()}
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
    try:
        checked_campaign = C.check(out / "campaign.json")
    except (LabError, ValueError):
        # A refused build must leave no campaign manifest. The binding stays so
        # the refusal is visible; the manifest does not.
        (out / "campaign.json").unlink(missing_ok=True)
        raise
    return {"status": "BUILT", "campaign": str(out / "campaign.json"),
            "binding": str(out / "source_binding.json"),
            "binding_sha256": binding["binding_sha256"],
            "plan_sha256": checked_campaign.get("plan_sha256"),
            "campaign_status": checked_campaign.get("status"),
            "budget": checked_campaign.get("budget"),
            "experiments": len(copied),
            "deferred": len(binding["deferred"]),
            "authorises": []}


def _spec_hashes_v2(value, specs, out):
    """Resolve the three campaign-relative paths and check the card hashes."""
    need(isinstance(specs, dict), "SPECS_REQUIRED")
    cards = {card["id"]: card for card in value["cards"]}
    need(set(specs) == set(cards), "SPECS_EXPERIMENT_MISMATCH")
    mapping = {}
    out = Path(out).resolve()
    for card_id, row in specs.items():
        need(isinstance(row, dict) and set(row) == set(STAGES), f"SPECS_STAGES:{card_id}")
        mapping[card_id] = {}
        for stage in STAGES:
            relative = row[stage]
            if isinstance(relative, dict):
                need(set(relative) == {"path", "sha256"}, f"SPECS_BINDING:{card_id}:{stage}")
                relative = relative["path"]
            else:
                need(isinstance(relative, str) and relative.strip(),
                     f"SPECS_PATH:{card_id}:{stage}")
            relative = _materialise_spec(out, card_id, stage, relative)
            path = K.safe_relative(out, relative)
            need(path.is_file(), f"SPECS_MISSING:{card_id}:{stage}")
            declared = cards[card_id]["specs"][stage]["sha256"]
            actual = digest(read_json(path))
            need(actual == declared, f"HANDOFF_SPEC_CHANGED:{card_id}:{stage}")
            mapping[card_id][stage] = relative
    return mapping


def _build_v2(value, checked, out, *, handoff_path, campaign_id, question, dataset, specs, rules,
              fixture, memory_root, selection, maximum_pbo, programme_id, tags,
              programme_root=None):
    """Build ``LAB_CAMPAIGN_V003`` from a V002 card handoff."""
    need(isinstance(programme_id, str) and programme_id.strip(), "PROGRAMME_NOT_BOUND")
    need(isinstance(campaign_id, str) and campaign_id.strip(), "CAMPAIGN_ID")
    need(isinstance(question, str) and question.strip(), "QUESTION")
    need(isinstance(dataset, dict) and set(dataset) == {"manifest", "sha256"},
         "DATASET_BINDING")
    need(isinstance(rules, dict) and rules.get("max_experiments") is not None
         and rules.get("max_stage_runs") is not None, "RULES_REQUIRED")
    need(rules["max_experiments"] >= len(value["cards"]), "MAX_EXPERIMENTS_TOO_SMALL")
    need(fixture in {"SYNTHETIC", "RETROSPECTIVE", "PUBLIC", "LICENSED"}, "FIXTURE")
    out = Path(out)
    need(not (out / "campaign.json").exists(), "CAMPAIGN_EXISTS")
    out.mkdir(parents=True, exist_ok=True)
    programme_block = None
    if programme_root is not None:
        # A V003 campaign may carry the programme root it belongs to. Without
        # this block the campaign still has a programme id but no registry, so
        # `campaign.run` cannot register the attempt or consume a panel.
        need(isinstance(programme_root, str) and programme_root.strip(), "PROGRAMME_ROOT")
        root = K.safe_relative(out, programme_root.strip())
        need((root / "programme.json").is_file(), "PROGRAMME_UNKNOWN")
        declared = read_json(root / "programme.json")
        need(declared.get("programme_id") == programme_id.strip(), "PROGRAMME_ID_MISMATCH")
        programme_block = {"root": Path(programme_root.strip()).as_posix(),
                           "programme_id": programme_id.strip()}
    mapping = _spec_hashes_v2(value, specs, out)
    copied = []
    for card in value["cards"]:
        experiment = {
            "id": card["id"], "hypothesis_id": card["hypothesis_id"],
            "family": card.get("family") or "SCOUT",
            "comparison_family": card["comparison_family"],
            "specs": mapping[card["id"]],
            "review_tier": ("HIGH" if card["review_tier"] == "CONFIRMATORY"
                            else "STANDARD" if card["review_tier"] in {"STANDARD", "HIGH"}
                            else "STANDARD"),
            "tags": ([f"tier:{card['review_tier']}"] + list(tags or []))[:20],
            "hypothesis": {"mechanism": card["mechanism"]["actor"] + " / "
                                        + card["mechanism"]["friction"],
                           "predictor": card["measurement_plan"]["predictor"]["name"],
                           "outcome": card["measurement_plan"]["outcome"]["name"]},
            "claim_sha256": card.get("claim_sha256"),
            "spec_sha256": {stage: card["specs"][stage]["sha256"] for stage in STAGES},
            "measurement_bound": True,
        }
        copied.append(experiment)
    import os
    relative_handoff = Path(os.path.relpath(Path(handoff_path).resolve(),
                                           Path(out).resolve())).as_posix()
    manifest = {
        "schema": CAMPAIGN_SCHEMA_V3, "campaign_id": campaign_id.strip(),
        "programme_id": programme_id.strip(), "fixture": fixture,
        "question": question.strip(),
        "dataset": {"manifest": dataset["manifest"], "sha256": dataset["sha256"]},
        "handoff": {"path": relative_handoff, "sha256": value["handoff_sha256"]},
        "handoff_sha256": value["handoff_sha256"],
        "selection": selection or {"policy": "FIXED"},
        "experiments": copied, "rules": json.loads(json.dumps(rules)),
    }
    if programme_block is not None:
        manifest["programme"] = programme_block
    if maximum_pbo is not None:
        need(type(maximum_pbo) in (int, float) and 0.0 <= maximum_pbo <= 1.0, "MAXIMUM_PBO")
        manifest.setdefault("rules", {})["maximum_pbo"] = maximum_pbo
    if memory_root is not None:
        need(isinstance(memory_root, str) and memory_root.strip(), "MEMORY_ROOT")
        manifest["memory"] = {"root": memory_root.strip()}
    binding = {"schema": SCHEMA + "_V002",
               "handoff": {"sha256": value["handoff_sha256"]},
               "handoff_status": checked["status"], "lane": value.get("lane"),
               "objective_sha256": value.get("objective_sha256"),
               "campaign_id": manifest["campaign_id"], "programme_id": manifest["programme_id"],
               "experiments": [{"id": row["id"], "claim_sha256": row["claim_sha256"],
                                "spec_sha256": row["spec_sha256"]} for row in copied],
               "deferred": value.get("deferred") or [], "authorises": []}
    binding["binding_sha256"] = digest({**binding, "manifest": manifest})
    write_json_once(out / "campaign.json", manifest)
    write_once(out / "source_binding.json",
               (json.dumps(binding, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"))
    try:
        checked_campaign = C.check(out / "campaign.json")
    except LabError:
        # A refused build must leave no campaign manifest. The binding is kept
        # so the refusal is visible; the manifest is not.
        (out / "campaign.json").unlink(missing_ok=True)
        raise
    return {"status": "BUILT", "campaign": str(out / "campaign.json"),
            "binding": str(out / "source_binding.json"),
            "binding_sha256": binding["binding_sha256"],
            "plan_sha256": checked_campaign.get("plan_sha256"),
            "campaign_status": checked_campaign.get("status"),
            "experiments": len(copied), "deferred": len(value.get("deferred") or []),
            "authorises": []}

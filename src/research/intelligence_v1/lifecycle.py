"""The intelligence feedback loop as explicit, traceable handoffs.

Lifecycle: hypothesis generation -> criticism -> refinement -> frozen
investigation declaration -> interpretation -> memory proposal -> next brief.

Every step is a pure function over supplied artifacts. The module never runs a
campaign, calls a model, writes an Armoury record or approves an experiment. A
caller must append the memory proposal and must pass the declaration to the Lab
campaign owner. That owner validates the manifest and runs the campaign.

Adaptive here means bounded: a refinement is a new card version with recorded
responses to criticism; a follow-up is a new declared experiment that counts as
a trial. It never means changing a specification until a result looks better.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.research.spec import digest

from . import need
from . import jev, knowledge
from . import taxonomy as T

SCHEMA = "INTELLIGENCE_LIFECYCLE_V001"


def trace(step, value, *, input_value=None):
    """One auditable lifecycle step. No clock, so replay is deterministic."""
    need(isinstance(step, str) and step, "LIFECYCLE_STEP")
    body = {"schema": SCHEMA, "step": step,
            "input_sha256": digest(input_value) if input_value is not None else None,
            "output_sha256": digest(value)}
    return {**body, "status": "RECORDED", "authorises": []}


def brief(index, *, fingerprint=None, text="", tags=(), budget=6):
    need(isinstance(index, knowledge.Index), "LIFECYCLE_INDEX")
    body = index.brief({"fingerprint": fingerprint, "text": text, "tags": list(tags)},
                       fingerprint=fingerprint, budget=budget)
    return {**body, "trace": trace("BRIEF", body)}


def generation(batch, lane="FORGE_MEASURE", *, index=None, memory_brief=None):
    """Plan one generation lane. It makes no provider call.

    FORGE_M needs matched memory. A brief with zero relevant records is refused,
    because otherwise the arm differs from the control only by prompt length.
    """
    from src.research.lab_v1 import scout as S

    need(lane in S.LANES, "LIFECYCLE_LANE")
    if lane == "FORGE_M" and memory_brief is None:
        need(isinstance(index, knowledge.Index), "LIFECYCLE_FORGE_M_INDEX")
        memory_brief = index.brief({"text": batch.get("question") or "",
                                    "tags": list(batch.get("tags", []))})
        need(memory_brief.get("count", 0) > 0, "FORGE_M_NO_RELEVANT_MEMORY")
    plan = S.plan_lane(batch, lane, memory_brief)
    plan["memory"] = {"used": memory_brief is not None,
                      "records": (memory_brief or {}).get("count", 0),
                      "brief_sha256": (memory_brief or {}).get("brief_sha256")}
    plan["trace"] = trace("GENERATION_PLAN", {key: value for key, value in plan.items()
                                              if key != "trace"})
    return plan


def criticism(cards):
    from src.research.lab_v1 import scout as S

    body = S.critique_request(cards, dimensions=("SCIENTIFIC", "ECONOMIC",
                                                 "ADVERSARIAL"))
    return {**body, "trace": trace("CRITICISM_REQUEST", body, input_value=cards)}


def refinement(cards, critique, revised, out, *, revision=2):
    from src.research.lab_v1 import scout as S

    body = S.refine_cards(cards, critique, revised, out, revision=revision)
    return {**body, "trace": trace("REFINEMENT", body,
                                   input_value={"cards": cards, "critique": critique})}


def declaration(card, *, experiment_id, hypothesis_id, family, specs,
                fingerprint, review_tier="STANDARD", tags=(), comparison_family=None):
    """Declare the exact Lab experiment for one card. It executes nothing.

    The returned ``experiment`` matches the Lab manifest experiment fields
    exactly (``id``, ``hypothesis_id``, ``family``, ``comparison_family``,
    ``specs``, ``review_tier``, ``tags``, ``hypothesis``). The campaign owner
    remains responsible for the plan hash, the budgets and the run.
    """
    need(isinstance(card, dict), "DECLARATION_CARD")
    for field in ("mechanism", "predictor", "outcome"):
        need(isinstance(card.get(field), str) and card[field].strip(),
             f"DECLARATION_CARD_{field.upper()}")
    measurement = card.get("measurement")
    need(isinstance(measurement, dict), "DECLARATION_MEASUREMENT")
    missing = [key for key in ("source", "field", "join_key", "population", "window",
                               "expected_n", "cheapest_weakening_check", "analyst_hours")
               if measurement.get(key) in (None, "", "UNKNOWN")]
    need(not missing, f"DECLARATION_MEASUREMENT_MISSING:{missing}")
    need(isinstance(experiment_id, str) and experiment_id, "DECLARATION_ID")
    need(isinstance(hypothesis_id, str) and hypothesis_id, "DECLARATION_HYPOTHESIS_ID")
    need(isinstance(family, str) and family, "DECLARATION_FAMILY")
    need(len(family) <= 53, "DECLARATION_FAMILY_TOO_LONG")
    # ``comparison_family`` is what the campaign groups PBO members and the
    # selection family by. It defaults to the mechanism family, and the campaign
    # still refuses a declared family whose members mix portfolio or cost policy.
    comparison_family = family if comparison_family is None else comparison_family
    need(isinstance(comparison_family, str) and 1 <= len(comparison_family) <= 60,
         "DECLARATION_COMPARISON_FAMILY")
    need(isinstance(fingerprint, str) and len(fingerprint) == 64
         and all(c in "0123456789abcdef" for c in fingerprint), "DECLARATION_FINGERPRINT")
    need(isinstance(specs, dict) and set(specs) == {"crucible", "whetstone", "temper"},
         "DECLARATION_SPECS")
    need(all(isinstance(value, str) and value for value in specs.values()), "DECLARATION_SPECS")
    need(review_tier in {"STANDARD", "HIGH"}, "DECLARATION_REVIEW_TIER")
    need(isinstance(tags, (list, tuple)) and len(tags) <= 20, "DECLARATION_TAGS")
    clean_tags = []
    for tag in tags:
        need(isinstance(tag, str) and 1 <= len(tag) <= 60, "DECLARATION_TAG")
        clean_tags.append(tag)
    tag = f"family:{family}"
    clean_tags = [tag] + [value for value in clean_tags if value != tag]
    clean_tags = clean_tags[:20]
    experiment = {"id": experiment_id, "hypothesis_id": hypothesis_id,
                  "family": family, "comparison_family": comparison_family,
                  "specs": dict(specs), "review_tier": review_tier,
                  "tags": clean_tags,
                  "hypothesis": {"mechanism": card["mechanism"],
                                 "predictor": card["predictor"],
                                 "outcome": card["outcome"]}}
    body = {"schema": SCHEMA + "_DECLARATION", "experiment": experiment,
            "measurement_plan": measurement, "fingerprint": fingerprint,
            "falsifier": card.get("falsifier"), "executes": False,
            "counts_as_trial": True, "authorises": [],
            "consumer": "LAB_V001_CAMPAIGN_OWNER",
            "interface": ("Pass experiment in manifest['experiments']. The campaign "
                          "owner binds the plan hash and the dataset.")}
    body["trace"] = trace("EXPERIMENT_DECLARATION", body, input_value=card)
    return body


def interpretation(record, index=None):
    need(isinstance(record, dict), "LIFECYCLE_RECORD")
    body = jev.diagnose(record, index)
    return {**body, "trace": trace("INTERPRETATION", body, input_value=record)}


def memory_entry(diagnosis, *, hypothesis_id, lesson, tags=(), fingerprint=None,
                 measurement_blockers=()):
    """Build the Armoury entry a caller may append. Nothing is written here."""
    need(isinstance(diagnosis, dict) and diagnosis.get("status") == "DIAGNOSED",
         "LIFECYCLE_MEMORY_DIAGNOSIS")
    need(isinstance(hypothesis_id, str) and hypothesis_id, "LIFECYCLE_MEMORY_ID")
    need(isinstance(lesson, str) and 0 < len(lesson) <= 2000, "LIFECYCLE_MEMORY_LESSON")
    need(isinstance(tags, (list, tuple)) and len(tags) <= 20, "LIFECYCLE_MEMORY_TAGS")
    clean = []
    for tag in tags:
        need(isinstance(tag, str) and 1 <= len(tag) <= 60, "LIFECYCLE_MEMORY_TAG")
        if tag not in clean:
            clean.append(tag)
    if fingerprint is not None:
        need(isinstance(fingerprint, str) and len(fingerprint) == 64
             and all(c in "0123456789abcdef" for c in fingerprint), "LIFECYCLE_MEMORY_FP")
    for blocker in measurement_blockers:
        need(blocker in T.MEASUREMENT_BLOCKERS, "LIFECYCLE_MEMORY_BLOCKER")
        tag = f"blocker:{blocker}"
        if tag not in clean:
            clean.append(tag)
    clean = clean[:20]
    entry = {"hypothesis_id": hypothesis_id, "stage": diagnosis["stage"],
             "classification": diagnosis["classification"],
             "result_sha256": diagnosis["evidence"][0]["sha256"],
             "lesson": lesson, "tags": clean, "actor_class": "SYSTEM_DERIVED"}
    if fingerprint:
        entry["fingerprint"] = fingerprint
    return {"schema": SCHEMA + "_MEMORY_PROPOSAL", "append": entry,
            "failure_class": diagnosis["primary_failure_class"],
            "mechanism_status": diagnosis["mechanism_status"],
            "reusable_lessons": diagnosis["refinements"],
            "consumer": "ARMOURY_V001_APPEND_BY_CALLER",
            "written": False, "authorises": [],
            "trace": trace("MEMORY_PROPOSAL", entry, input_value=diagnosis)}


def next_brief(index, *, question, tags=(), budget=6):
    """The brief the next generation batch receives. It never chooses a batch."""
    return brief(index, text=question, tags=tags, budget=budget)


def record_memory(memory, proposal):
    """Append a proposal through the existing Armoury writer, once.

    The caller supplies the Armoury ``Memory`` instance (path ownership stays
    outside this module). A duplicate result hash is reported, not appended.
    """
    from src.research.armoury_v1 import memory as A

    need(isinstance(memory, A.Memory), "LIFECYCLE_MEMORY_INSTANCE")
    need(isinstance(proposal, dict) and isinstance(proposal.get("append"), dict),
         "LIFECYCLE_MEMORY_PROPOSAL")
    entry = proposal["append"]
    for existing in memory.load():
        if (existing["entry"].get("result_sha256") == entry["result_sha256"]
                and existing["entry"].get("hypothesis_id") == entry["hypothesis_id"]):
            return {"status": "ALREADY_RECORDED", "seq": existing["seq"],
                    "hash": existing["hash"], "authorises": []}
    value = memory.append(entry)
    return {"status": "RECORDED", "seq": value["seq"], "hash": value["hash"],
            "authorises": []}


def demo(out):
    """Synthetic end-to-end fixture of the feedback loop. No provider call."""
    out = Path(out)
    need(not out.exists(), "LIFECYCLE_DEMO_EXISTS")
    out.mkdir(parents=True)
    records = [
        {"hypothesis_id": "EXP-A", "stage": "CRUCIBLE", "classification": "NOT_SUPPORTED",
         "mechanism": "Supplier switching costs delay price pass-through.",
         "predictor": "customer concentration", "outcome": "gross margin change",
         "lesson": "The association was not supported.", "tags": ["pricing", "family:pass_through"],
         "measurement_blockers": ["independent_outcome"], "result_sha256": "a" * 64,
         "at": "2026-11-01T00:00:00+00:00", "fingerprint": "1" * 64,
         "design": {"covariance": "HC3", "entity": "firm", "placebo": None,
                    "power": None, "confirmation": "NOT_RUN"}},
        {"hypothesis_id": "EXP-B", "stage": "CRUCIBLE", "classification": "CONTRADICTED",
         "mechanism": "Freight surcharges raise inventory levels.",
         "predictor": "fuel surcharge", "outcome": "inventory days",
         "lesson": "The declared sign was reversed.", "tags": ["logistics", "family:freight"],
         "result_sha256": "b" * 64, "at": "2026-11-02T00:00:00+00:00",
         "fingerprint": "2" * 64},
        {"hypothesis_id": "EXP-C", "stage": "TEMPER", "classification": "NO_POSITIVE_NET_PERFORMANCE",
         "mechanism": "Supplier switching costs delay price pass-through.",
         "predictor": "customer concentration", "outcome": "gross margin change",
         "lesson": "Net performance failed after declared costs.", "tags": ["pricing", "family:pass_through"],
         "result_sha256": "c" * 64, "at": "2026-11-03T00:00:00+00:00",
         "fingerprint": "1" * 64},
    ]
    index = knowledge.Index(records)
    first_brief = next_brief(index, question="pricing pass-through and customer concentration",
                             tags=["pricing"])
    batch = {"batch_id": "DEMO-B1", "question": "Which pricing mechanism survives measurement?",
             "knowledge_cutoff": "2026-12-01", "catalogue": [{"source": "SYNTHETIC_FIXTURE"}],
             "tags": ["pricing"]}
    lane = generation(batch, "FORGE_M", index=index)
    cards = [{"title": "Concentration and pass-through timing",
              "mechanism": "Customer concentration delays price pass-through after input shocks.",
              "predictor": "customer concentration", "outcome": "gross margin change",
              "units": "ratio and percentage points", "falsifier": "No positive interaction.",
              "source_route": "Synthetic supplier records.",
              "uncertainty": "Synthetic fixture only.",
              "measurement": {"source": "synthetic supplier panel", "field": "contract_renewal_month",
                              "join_key": "supplier_id", "population": "listed manufacturers",
                              "window": "2018-2024", "expected_n": 400,
                              "cheapest_weakening_check": "Placebo renewal month.",
                              "analyst_hours": 3}},
             {"title": "Freight surcharge and inventory",
              "mechanism": "Freight surcharges raise inventory levels.",
              "predictor": "fuel surcharge", "outcome": "inventory days",
              "units": "days", "falsifier": "No positive slope.",
              "source_route": "Synthetic freight records.",
              "uncertainty": "Synthetic fixture only.",
              "measurement": {"source": "synthetic freight panel", "field": "surcharge",
                              "join_key": "carrier_id", "population": "listed retailers",
                              "window": "2019-2024", "expected_n": 250,
                              "cheapest_weakening_check": "Placebo surcharge.",
                              "analyst_hours": 2}}]
    critic = {"findings": [
        {"dimension": "SCIENTIFIC", "severity": "HARD", "field": "falsifier",
         "quote": "No positive interaction.", "problem": "The falsifier does not name a threshold.",
         "proposed_change": "Name the sign and the smallest material effect."},
        {"dimension": "ECONOMIC", "severity": "SOFT", "field": "uncertainty",
         "quote": "Synthetic fixture only.", "problem": "Materiality is not stated.",
         "proposed_change": "State the economic magnitude."}]}
    from src.research.lab_v1 import scout as S

    critique = S.ingest_critique(cards, critic)
    revised = [dict(cards[0], falsifier="The interaction is zero or negative at 1 percentage point.",
                    responses=[{"finding_id": "F01", "disposition": "CHANGED",
                                "justification": "Named the sign and threshold."}]),
               dict(cards[1], responses=[])]
    refined = refinement(cards, critique, revised, out / "refinement")
    declared = declaration(revised[0], experiment_id="EXP-D", hypothesis_id="HYP-D",
                           family="pass_through", specs={"crucible": "crucible.json",
                                                         "whetstone": "whetstone.json",
                                                         "temper": "temper.json"},
                           fingerprint="1" * 64, tags=["pricing"])
    diagnosis = interpretation(records[0], index)
    proposal = memory_entry(diagnosis, hypothesis_id="EXP-A",
                            lesson="Measurement did not separate the outcome; power was not declared.",
                            tags=["pricing", "family:pass_through"], fingerprint="1" * 64,
                            measurement_blockers=["independent_outcome"])
    report = {"schema": SCHEMA + "_DEMO", "status": "DEMO_COMPLETE",
              "brief_records": first_brief["count"], "lane": lane["lane"],
              "lane_uses_memory": lane["memory"]["used"], "critic_hard": critique["hard"],
              "cards": refined["cards"], "declared_experiment": declared["experiment"]["id"],
              "diagnosis": diagnosis["primary_failure_class"],
              "memory_proposal_written": False, "authorises": []}
    (out / "demo.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
    (out / "brief.json").write_text(json.dumps(first_brief, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8")
    (out / "diagnosis.json").write_text(json.dumps(diagnosis, indent=2, sort_keys=True) + "\n",
                                        encoding="utf-8")
    (out / "memory-proposal.json").write_text(json.dumps(proposal, indent=2, sort_keys=True) + "\n",
                                              encoding="utf-8")
    return report

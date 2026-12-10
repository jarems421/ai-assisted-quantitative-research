"""Three review tiers: what each one requires, and what software cannot decide.

A tier is a declared profile of evidence, adjudication and execution
eligibility. It is not a result. A tier label alone is never a completed
review, and no function here returns readiness.

The three tiers differ in what the viewer must do, not only in how many boxes
are ticked:

``EXPLORATORY_PANEL``
    Registered fields, a verified panel and a labelled association. The panel
    must be reconstructable and the predictor must sit inside its link window.
    No distinctive predictor is claimed, so no M review is required. Execution
    is a Lab campaign with a synthetic or retrospective fixture only.
``DOCUMENTARY``
    A claim that rests on one original document or a reformulated measure. It
    keeps the six Measurement Gate M requirements, the origin mapping from the
    Scout card and the selection history. Execution is a Lab campaign after a
    named human records the M review.
``CONFIRMATORY``
    A claim the owner may act on. It keeps all eight checks and needs a signed
    study packet under separate owner-controlled trust. Execution is a Level A
    packet, never a Lab campaign alone.

``MECHANICAL`` contains the checks this code evaluates from recorded inputs.
Everything else is a human judgment. ``assess`` refuses to treat a mechanical
pass as a review.
"""
from __future__ import annotations

from .gate import CHECKS

SCHEMA = "STUDY_REVIEW_TIER_V001"
TIERS = ("EXPLORATORY_PANEL", "DOCUMENTARY", "CONFIRMATORY")
# Checks the packet code can decide from recorded inputs. A value here is a
# computation over bytes, not an opinion about meaning.
MECHANICAL = ("historical_join", "selection_history", "forge_mapping")
STATUSES = ("TIER_LABEL_ONLY", "MECHANICAL_FAILED", "HUMAN_REVIEW_INCOMPLETE",
            "HUMAN_REVIEW_COMPLETE")


def _spec(checks, execution, measurement, note):
    return {"checks": tuple(checks), "execution": execution, "measurement_review": measurement,
            "mechanical_checks": tuple(c for c in checks if c in MECHANICAL),
            "human_checks": tuple(c for c in checks if c not in MECHANICAL), "note": note}


TIER_SPECS = {
    # Same three checks as the existing EXPLORATORY mode: this is not a change to
    # that profile, only a named and fully described tier.
    "EXPLORATORY_PANEL": _spec(
        ("source_meaning", "historical_join", "selection_history"),
        "LAB_CAMPAIGN", "PANEL_MEASUREMENT_SCREEN",
        "Exploratory panel association. Labelled. Not a finding, an edge or an order."),
    "DOCUMENTARY": _spec(
        ("source_meaning", "historical_join", "selection_history", "forge_mapping",
         "m_reaffirmation"),
        "LAB_CAMPAIGN", "MEASUREMENT_GATE_M_FULL",
        "Documentary or reformulated claim. Keeps the six M requirements and one named "
        "human M review."),
    "CONFIRMATORY": _spec(
        CHECKS, "LEVEL_A_STUDY_PACKET", "MEASUREMENT_GATE_M_FULL",
        "Confirmatory claim. Keeps all eight checks and a signed study packet."),
}
CONFIRMATORY_CHECKS = tuple(CHECKS)


def spec(tier):
    if tier not in TIER_SPECS:
        raise ValueError(f"REVIEW_TIER_UNKNOWN:{tier}")
    value = TIER_SPECS[tier]
    return {"schema": SCHEMA, "tier": tier, **value, "authorises": []}


def tier_for(claim_type, mode="EXPLORATORY"):
    """Derive the tier from the claim and the declared mode.

    A confirmatory mode always selects the confirmatory tier. A documentary or
    reformulated claim selects the documentary tier. A registered panel is an
    exploratory panel. This is the only mapping, so a caller cannot pick a
    weaker tier for a confirmatory study.
    """
    if mode == "CONFIRMATORY":
        return "CONFIRMATORY"
    if mode != "EXPLORATORY":
        raise ValueError(f"STUDY_MODE_REQUIRED:{mode}")
    if claim_type in ("DOCUMENTARY", "REFORMULATED"):
        return "DOCUMENTARY"
    if claim_type == "REGISTERED_PANEL":
        return "EXPLORATORY_PANEL"
    raise ValueError(f"CLAIM_TYPE_UNKNOWN:{claim_type}")


def required_checks(tier):
    if tier not in TIER_SPECS:
        raise ValueError(f"REVIEW_TIER_UNKNOWN:{tier}")
    return TIER_SPECS[tier]["checks"]


def assess(tier, records=None, *, mechanical="REQUIRED"):
    """Assess one tier against recorded checks. Never returns readiness.

    ``records`` maps a check id to ``{"status": ..., "reviewer_kind": ...}``.
    A mechanical check may be decided by software. Any other check needs a
    record whose reviewer is a named human. An empty table is a tier label and
    nothing more.

    ``mechanical="DEFERRED"`` is for a path that cannot evaluate a mechanical
    check yet, such as the investigation handoff. The check is named as deferred
    and does not count as passed; it must be completed in the study packet.
    """
    if tier not in TIER_SPECS:
        raise ValueError(f"REVIEW_TIER_UNKNOWN:{tier}")
    if mechanical not in ("REQUIRED", "DEFERRED"):
        raise ValueError(f"REVIEW_MECHANICAL_MODE:{mechanical}")
    definition = TIER_SPECS[tier]
    records = records or {}
    unknown = sorted(set(records) - set(definition["checks"]))
    if unknown:
        raise ValueError(f"REVIEW_TIER_CHECK_UNKNOWN:{','.join(unknown)}")
    blockers, deferred, decided = [], [], {}
    for check in definition["checks"]:
        row = records.get(check)
        software = check in definition["mechanical_checks"]
        if software and mechanical == "DEFERRED":
            deferred.append(check)
            continue
        if row is None:
            # A check that was never recorded is open, not passed. A missing human
            # check is a missing human review; a missing mechanical check is a
            # computation that did not run.
            blockers.append(("MECHANICAL_NOT_RECORDED:" if software
                             else "HUMAN_REVIEW_REQUIRED:") + check)
            continue
        status = row.get("status")
        reviewer = row.get("reviewer_kind")
        if software:
            decided[check] = status
            if status not in ("PASS", "VERIFIED"):
                blockers.append(f"MECHANICAL_NOT_PASSED:{check}")
        else:
            if reviewer != "HUMAN":
                blockers.append(f"HUMAN_REVIEW_REQUIRED:{check}")
            elif status != "VERIFIED":
                blockers.append(f"HUMAN_REVIEW_INCOMPLETE:{check}")
    present = {check for check in definition["checks"] if check in records}
    if not present:
        status = "TIER_LABEL_ONLY"
    elif blockers and any(value.startswith("MECHANICAL") for value in blockers):
        status = "MECHANICAL_FAILED"
    elif blockers:
        status = "HUMAN_REVIEW_INCOMPLETE"
    else:
        status = "HUMAN_REVIEW_COMPLETE"
    return {
        "schema": SCHEMA, "tier": tier, "status": status,
        "checks_required": list(definition["checks"]),
        "checks_recorded": sorted(present),
        "mechanical_checks": list(definition["mechanical_checks"]),
        "human_checks": list(definition["human_checks"]),
        "mechanical_status": dict(sorted(decided.items())),
        "deferred_checks": deferred,
        "blockers": sorted(set(blockers)),
        "execution": definition["execution"],
        "measurement_review": definition["measurement_review"],
        # A completed human review is still not an approval by software.
        "ready": False, "review_is_human": True,
        "verified_by_software": False, "authorises": [],
        "note": "A tier label is not a review. A completed human review is not an approval.",
    }


def matrix():
    """One table of what each tier requires. Deterministic and path-free."""
    rows = []
    for tier in TIERS:
        value = TIER_SPECS[tier]
        rows.append({
            "tier": tier, "checks": len(value["checks"]),
            "mechanical": len(value["mechanical_checks"]),
            "human": len(value["human_checks"]),
            "execution": value["execution"],
            "measurement_review": value["measurement_review"],
        })
    return {"schema": SCHEMA, "tiers": rows, "authorises": []}

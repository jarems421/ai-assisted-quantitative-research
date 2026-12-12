"""Jev consumers: where an interpretation goes and what it may not touch.

Jev V002 produced a diagnosis that nothing read. This module gives it four
declared consumers and one guard:

* ``campaign_report`` - one section a campaign report can print.
* ``scout_feedback`` - guidance for the next generation batch.
* ``owner_queue`` - the human review items, ordered by a declared rule.
* ``memory_proposal`` - the Armoury entry a caller may append (via ``lifecycle``).

Every consumer output is advisory. ``guard`` re-reads an output and refuses it
if it restates a classification as its own, weakens a confirmation requirement,
carries an unlinked evidence hash or claims authority. The guard is the boundary
in code, not in prose: a consumer cannot silently become a scientific record.
"""
from __future__ import annotations

from src.research.spec import digest

from . import need
from . import disclosure as DISC
from . import lifecycle
from . import taxonomy as T

SCHEMA = "JEV_CONSUMER_V001"
SOURCE = "ADVISORY_NOT_EVIDENCE"

# Keys a consumer output may never carry. A consumer describes what a record
# means for the next step; it does not own the recorded classification.
FORBIDDEN_KEYS = frozenset({"classification", "scientific_conclusion", "record_classification"})


def _diagnosed(diagnosis):
    need(isinstance(diagnosis, dict), "CONSUMER_DIAGNOSIS")
    need(diagnosis.get("status") == "DIAGNOSED", "CONSUMER_DIAGNOSIS_STATUS")
    need(isinstance(diagnosis.get("diagnosis_sha256"), str), "CONSUMER_DIAGNOSIS_HASH")
    need(diagnosis.get("authorises") == [], "CONSUMER_DIAGNOSIS_AUTHORITY")
    return diagnosis


def _evidence(diagnosis):
    return {row["sha256"] for row in diagnosis.get("evidence", [])
            if isinstance(row, dict) and isinstance(row.get("sha256"), str)}


def campaign_report(diagnosis):
    """One report section. It says what the record does and does not support."""
    diagnosis = _diagnosed(diagnosis)
    follow = [row["question"] for row in diagnosis["follow_ups"]]
    body = {"schema": SCHEMA + "_CAMPAIGN_REPORT", "source": SOURCE,
            "hypothesis_id": diagnosis.get("hypothesis_id"),
            "stage": diagnosis["stage"],
            "headline": (f"{diagnosis['primary_failure_class']} at {diagnosis['stage']}; "
                         f"{diagnosis['mechanism_status'].lower().replace('_', ' ')}."),
            "failure_class": diagnosis["primary_failure_class"],
            "mechanism_status": diagnosis["mechanism_status"],
            "alternative_explanations": [row["alternative"]
                                         for row in diagnosis["alternative_explanations"]],
            "design_weaknesses": [row["weakness"] for row in diagnosis["design_weaknesses"]],
            "next_steps": follow,
            "uncertainty": diagnosis["uncertainty"],
            # The prior records stay in the diagnosis. A consumer reports how
            # much memory it saw, never another record's classification.
            "memory": {"status": diagnosis["memory"].get("status"),
                       "prior_records": diagnosis["memory"].get("prior_records"),
                       "conflicts": diagnosis["memory"].get("conflicts"),
                       "unresolved_questions":
                           diagnosis["memory"].get("unresolved_questions"),
                       "brief_sha256": diagnosis["memory"].get("brief_sha256")},
            "confirmation_required": True,
            "confirmation_note": ("A failure label never replaces the declared confirmation "
                                  "procedure and never lowers it."),
            "advisory_only": True,
            "scientific_conclusion_changed": False,
            "diagnosis_sha256": diagnosis["diagnosis_sha256"],
            "evidence": diagnosis["evidence"],
            "authorises": []}
    body["section_sha256"] = digest(body)
    return body


def scout_feedback(diagnosis, brief=None):
    """Guidance for the next generation batch, derived from one diagnosis.

    ``brief`` is a ``RESEARCH_MEMORY_BRIEF_V001``. When it is supplied, the
    recurring blockers, closed mechanisms and open questions are carried into a
    short note that the generation prompt can include. The note is advisory:
    the generation still has to name its own source and join.
    """
    diagnosis = _diagnosed(diagnosis)
    blockers = []
    closed = []
    open_questions = []
    if brief is not None:
        need(isinstance(brief, dict) and brief.get("schema") == "RESEARCH_MEMORY_BRIEF_V001",
             "CONSUMER_BRIEF_SCHEMA")
        blockers = [row["blocker"] for row in brief.get("recurring_blockers", [])][:5]
        closed = [row["hypothesis_id"] for row in brief.get("closed_mechanisms", [])][:5]
        open_questions = [row["hypothesis_id"]
                          for row in brief.get("unresolved_questions", [])][:5]
    avoid = [row["weakness"] for row in diagnosis["design_weaknesses"]
             if row["weakness"] != "DESIGN_NOT_SUPPLIED"]
    parts = []
    if avoid:
        parts.append("Do not repeat these design weaknesses: " + ", ".join(avoid) + ".")
    if blockers:
        parts.append("Recurring measurement blockers: " + ", ".join(blockers)
                     + ". Name a different source or join, or say why the same one now works.")
    if closed:
        parts.append("Closed mechanisms, do not restate: " + ", ".join(closed) + ".")
    if open_questions:
        parts.append("Open questions to answer rather than repeat: "
                     + ", ".join(open_questions) + ".")
    if not parts:
        parts.append("No prior design constraint was recorded for this stage.")
    body = {"schema": SCHEMA + "_SCOUT_FEEDBACK", "source": SOURCE,
            "diagnosis_sha256": diagnosis["diagnosis_sha256"],
            "avoid_design_weaknesses": avoid, "recurring_blockers": blockers,
            "closed_mechanisms": closed, "open_questions": open_questions,
            # Stored memory is data. It enters a generation prompt inside the
            # untrusted wrapper and cannot change a generation rule.
            "prompt_note": DISC.wrap_untrusted(" ".join(parts)[:2000], "UNTRUSTED_MEMORY"),
            "trust": "UNTRUSTED_MEMORY",
            "advisory_only": True, "scientific_conclusion_changed": False,
            "does_not": ["change a card", "reject a card", "choose a mechanism",
                         "authorise a run"],
            "authorises": []}
    body["feedback_sha256"] = digest(body)
    return body


_PRIORITY = {
    T.SELECTION_OVERFITTING: "P0",
    T.MEASUREMENT_FAILURE: "P1",
    T.MODEL_FAILURE: "P1",
    T.PORTFOLIO_COST_FAILURE: "P1",
    T.SOURCE_UNAVAILABLE: "P2",
    T.INSUFFICIENT_STATISTICAL_EVIDENCE: "P2",
    T.ECONOMICALLY_IMMATERIAL: "P2",
    T.OPERATIONAL_FAILURE: "P2",
    T.MECHANISM_FALSIFIED: "P3",
    T.DIRECTION_CONTRADICTED: "P1",
    T.NO_FAILURE_RECORDED: "P3",
}


def owner_queue(diagnoses):
    """Order the human review items. The queue is a request for review only."""
    need(isinstance(diagnoses, (list, tuple)) and diagnoses, "CONSUMER_QUEUE")
    rows = []
    for diagnosis in diagnoses:
        diagnosis = _diagnosed(diagnosis)
        primary = diagnosis["primary_failure_class"]
        priority = _PRIORITY.get(primary, "P2")
        reasons = [primary]
        if primary == T.MECHANISM_FALSIFIED and diagnosis["failure"].get("falsifier_observed"):
            priority = "P0"
            reasons.append("FALSIFIER_OBSERVED")
        if diagnosis["memory"].get("conflicts"):
            priority = "P0"
            reasons.append("CONFLICTING_PRIOR_RECORD")
        if any(row["weakness"] == "EMBARGO_SHORTER_THAN_HORIZON"
               for row in diagnosis["design_weaknesses"]):
            priority = "P0"
            reasons.append("POSSIBLE_LABEL_OVERLAP")
        remember = diagnosis["memory"].get("status") == "NOT_QUERIED"
        if remember:
            reasons.append("MEMORY_NOT_QUERIED")
        rows.append({"priority": priority, "hypothesis_id": diagnosis.get("hypothesis_id"),
                     "stage": diagnosis["stage"], "failure_class": primary,
                     "mechanism_status": diagnosis["mechanism_status"],
                     "reasons": reasons, "requires_human": True,
                     "not_an_approval": True, "advisory_only": True,
                     "diagnosis_sha256": diagnosis["diagnosis_sha256"]})
    rows.sort(key=lambda row: (row["priority"], str(row["hypothesis_id"]), row["stage"]))
    return {"schema": SCHEMA + "_OWNER_QUEUE", "source": SOURCE, "count": len(rows),
            "items": rows,
            "note": ("Review order only. An item never approves, rejects, promotes or "
                     "cancels a result."),
            "authorises": []}


def with_advisory(diagnosis, advisory):
    """Attach one imported advisory reading without letting it move the label.

    This is the only way a model reading enters a diagnosis. The advisory stays
    ``ADVISORY_ONLY_NOT_EVIDENCE`` and the deterministic label is copied back
    unchanged, so an assisted diagnosis and a deterministic one must agree.
    """
    diagnosis = _diagnosed(diagnosis)
    need(isinstance(advisory, dict)
         and advisory.get("status") == "ADVISORY_ONLY_NOT_EVIDENCE",
         "CONSUMER_ADVISORY_STATUS")
    guard(advisory, diagnosis)
    return {"schema": SCHEMA + "_WITH_ADVISORY", "status": "ADVISORY_ONLY_NOT_EVIDENCE",
            "diagnosis_sha256": diagnosis["diagnosis_sha256"],
            "primary_failure_class": diagnosis["primary_failure_class"],
            "mechanism_status": diagnosis["mechanism_status"],
            "advisory": advisory, "advisory_changed_label": False,
            "scientific_conclusion_changed": False,
            "note": ("The advisory reading adds competing interpretations; it does "
                     "not change the deterministic failure label."),
            "authorises": []}


def memory_proposal(diagnosis, *, hypothesis_id, lesson, tags=(), fingerprint=None,
                    measurement_blockers=()):
    """The Armoury proposal for one diagnosis. Nothing is appended here."""
    return lifecycle.memory_entry(diagnosis, hypothesis_id=hypothesis_id, lesson=lesson,
                                  tags=tags, fingerprint=fingerprint,
                                  measurement_blockers=measurement_blockers)


def armoury_proposal(diagnosis, *, hypothesis_id=None, lesson=None, tags=(),
                     fingerprint=None):
    """The Armoury consumer for one diagnosis. It writes nothing.

    The proposed append is a deterministic memory record, not a model reading.
    It stays a proposal: the caller owns the append, and the body carries no
    authority. A missing lesson is derived from the recorded stage and label; it
    is not a new scientific claim.
    """
    diagnosis = _diagnosed(diagnosis)
    identity = hypothesis_id or diagnosis.get("hypothesis_id") or "UNKNOWN"
    text = lesson or f"{diagnosis['stage']} {diagnosis['classification']}."
    proposal = memory_proposal(diagnosis, hypothesis_id=str(identity), lesson=str(text)[:2000],
                               tags=tags, fingerprint=fingerprint)
    return {**proposal, "schema": SCHEMA + "_ARMOURY_PROPOSAL", "source": SOURCE,
            "advisory_only": True, "scientific_conclusion_changed": False,
            "does_not": ["append a record", "change a label", "authorise a run"]}


def _walk(value, path, problems, allowed_evidence, expected_class=None):
    if isinstance(value, dict):
        for key, item in value.items():
            here = f"{path}.{key}" if path else str(key)
            if key in FORBIDDEN_KEYS:
                problems.append(f"{here}: a consumer cannot restate a classification")
            if key == "failure_class" and expected_class is not None and item != expected_class:
                problems.append(f"{here}: failure_class does not match the record "
                                f"({item} != {expected_class})")
            if key == "confirmation_required" and item is not True:
                problems.append(f"{here}: confirmation cannot be weakened")
            if key == "scientific_conclusion_changed" and item is not False:
                problems.append(f"{here}: a consumer cannot change a conclusion")
            if key == "advisory_only" and item is not True:
                problems.append(f"{here}: an advisory output must declare advisory_only")
            if key == "authorises" and item:
                problems.append(f"{here}: a consumer cannot carry authority")
            if key == "evidence_sha256" and item is not None:
                if item not in allowed_evidence:
                    problems.append(f"{here}: evidence hash is not in the record")
            if key == "evidence_refs" and isinstance(item, list):
                for ref in item:
                    if ref not in allowed_evidence:
                        problems.append(f"{here}: evidence ref is not in the record")
            if key == "evidence" and isinstance(item, list):
                for ref in item:
                    if (isinstance(ref, dict) and isinstance(ref.get("sha256"), str)
                            and ref["sha256"] not in allowed_evidence):
                        problems.append(f"{here}: evidence hash is not in the record")
            if key in {"authority", "approval", "required_action"} and item:
                problems.append(f"{here}: an advisory output cannot claim authority")
            _walk(item, here, problems, allowed_evidence, expected_class)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _walk(item, f"{path}[{index}]", problems, allowed_evidence, expected_class)


def guard(output, record=None):
    """Refuse an output that oversteps the advisory boundary."""
    need(isinstance(output, dict), "CONSUMER_OUTPUT")
    allowed = _evidence(record) if isinstance(record, dict) else set()
    if isinstance(output.get("diagnosis_sha256"), str) and isinstance(record, dict):
        need(output["diagnosis_sha256"] == record.get("diagnosis_sha256"),
             "CONSUMER_DIAGNOSIS_LINK")
    problems = []
    expected = record.get("primary_failure_class") if isinstance(record, dict) else None
    _walk(output, "", problems, allowed, expected)
    need(not problems, "CONSUMER_BOUNDARY_VIOLATION: " + "; ".join(problems[:5]))
    return {"schema": SCHEMA + "_GUARD", "status": "ADVISORY_BOUNDARY_HELD",
            "diagnosis_sha256": (record or {}).get("diagnosis_sha256"),
            "problems": 0, "authorises": []}


def compose(diagnosis, brief=None):
    """Build every consumer output for one diagnosis and guard each one."""
    diagnosis = _diagnosed(diagnosis)
    outputs = {"campaign_report": campaign_report(diagnosis),
               "scout_feedback": scout_feedback(diagnosis, brief),
               "owner_queue": owner_queue([diagnosis])}
    for name, value in list(outputs.items()):
        outputs[name + "_guard"] = guard(value, diagnosis)
    body = {"schema": SCHEMA + "_SET", "source": SOURCE,
            "diagnosis_sha256": diagnosis["diagnosis_sha256"], **outputs,
            "advisory_only": True, "scientific_conclusion_changed": False,
            "authorises": []}
    body["consumers_sha256"] = digest(body)
    return body

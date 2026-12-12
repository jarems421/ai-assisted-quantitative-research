"""Deterministic failure taxonomy over recorded stage outcomes.

The taxonomy answers one question: what kind of failure does this record show?
It is a fixed table over the stage, the recorded classification and an optional
recorded reason code. No model, score or interpretation is added.

The most important distinction is between a mechanism being contradicted by a
valid test and every other way an investigation can end. A failed experiment is
not evidence that the economic mechanism is false. It may mean the sample was
too small, the measurement was wrong, the source was unavailable, the model did
not capture the signal, costs consumed the return, or the run failed.

This module is a label table. It never changes a recorded classification.
"""
from __future__ import annotations

from . import need

VERSION = "INTELLIGENCE_FAILURE_TAXONOMY_V003"
# V002 is additive: every V001 stage and classification keeps its label and a
# BATTLE row is added, so a prospective record can be classified without a
# Battle-specific branch in the intelligence layer. A prospective miss is
# informational, never a mechanism falsification.

MECHANISM_FALSIFIED = "MECHANISM_FALSIFIED"
DIRECTION_CONTRADICTED = "DIRECTION_CONTRADICTED"
INSUFFICIENT_STATISTICAL_EVIDENCE = "INSUFFICIENT_STATISTICAL_EVIDENCE"
MEASUREMENT_FAILURE = "MEASUREMENT_FAILURE"
SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
MODEL_FAILURE = "MODEL_FAILURE"
PORTFOLIO_COST_FAILURE = "PORTFOLIO_COST_FAILURE"
SELECTION_OVERFITTING = "SELECTION_OVERFITTING"
ECONOMICALLY_IMMATERIAL = "ECONOMICALLY_IMMATERIAL"
OPERATIONAL_FAILURE = "OPERATIONAL_FAILURE"
NO_FAILURE_RECORDED = "NO_FAILURE_RECORDED"

FAILURE_CLASSES = (
    MECHANISM_FALSIFIED,
    DIRECTION_CONTRADICTED,
    INSUFFICIENT_STATISTICAL_EVIDENCE,
    MEASUREMENT_FAILURE,
    SOURCE_UNAVAILABLE,
    MODEL_FAILURE,
    PORTFOLIO_COST_FAILURE,
    SELECTION_OVERFITTING,
    ECONOMICALLY_IMMATERIAL,
    OPERATIONAL_FAILURE,
)

MECHANISM_STATUSES = (
    "MECHANISM_CONTRADICTED_BY_THIS_TEST",
    "MECHANISM_NOT_CONTRADICTED",
    "MECHANISM_NOT_TESTED",
)

SUCCESS_CLASSES = {
    "SUPPORTED_ASSOCIATION",
    "INCREMENTAL_SKILL_SUPPORTED",
    "POSITIVE_NET_PERFORMANCE_AFTER_COSTS",
}

# Measurement Gate M dimensions. Stored as blocker names, never as a score.
MEASUREMENT_BLOCKERS = (
    "distinctive_predictor",
    "meaning_and_units",
    "independent_outcome",
    "valid_join",
    "public_time_route",
    "material_exposure",
)

# Recorded reason codes are mapped by prefix. The table is fixed and versioned.
_REASON_PREFIXES = (
    ("SOURCE_", SOURCE_UNAVAILABLE),
    ("RETRIEVAL_", SOURCE_UNAVAILABLE),
    ("CUSTODY_", SOURCE_UNAVAILABLE),
    ("DATA_UNAVAILABLE", SOURCE_UNAVAILABLE),
    ("LICENCE_", SOURCE_UNAVAILABLE),
    ("MEASUREMENT_", MEASUREMENT_FAILURE),
    ("IDENTITY_", MEASUREMENT_FAILURE),
    ("JOIN_", MEASUREMENT_FAILURE),
    ("UNITS_", MEASUREMENT_FAILURE),
    ("PUBLIC_TIME", MEASUREMENT_FAILURE),
    ("POPULATION_", MEASUREMENT_FAILURE),
    ("MODEL_", MODEL_FAILURE),
    ("TUNING_", MODEL_FAILURE),
    ("FIT_", MODEL_FAILURE),
    ("PBO_", SELECTION_OVERFITTING),
    ("SELECTION_", SELECTION_OVERFITTING),
    ("COST_", PORTFOLIO_COST_FAILURE),
    ("TURNOVER_", PORTFOLIO_COST_FAILURE),
    ("LIQUIDITY_", PORTFOLIO_COST_FAILURE),
    ("BORROW_", PORTFOLIO_COST_FAILURE),
    ("MATERIAL_", ECONOMICALLY_IMMATERIAL),
)

_STAGE_TABLE = {
    "CRUCIBLE": {
        "SUPPORTED_ASSOCIATION": None,
        "NOT_SUPPORTED": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "CONTRADICTED": MECHANISM_FALSIFIED,
    },
    "WHETSTONE": {
        "INCREMENTAL_SKILL_SUPPORTED": None,
        "NO_INCREMENTAL_SKILL": MODEL_FAILURE,
        "UNRESOLVED_INSUFFICIENT_PERIODS": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "UNRESOLVED_HIGH_PERSISTENCE": INSUFFICIENT_STATISTICAL_EVIDENCE,
    },
    "TEMPER": {
        "POSITIVE_NET_PERFORMANCE_AFTER_COSTS": None,
        "POSITIVE_BUT_NOT_DEFLATED": SELECTION_OVERFITTING,
        "NO_POSITIVE_NET_PERFORMANCE": PORTFOLIO_COST_FAILURE,
    },
    "CAMPAIGN": {
        "CONFIRMED": None,
        "REJECTED": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "NOT_RUN": OPERATIONAL_FAILURE,
        "ERROR": OPERATIONAL_FAILURE,
        "STAGE_BUDGET": OPERATIONAL_FAILURE,
    },
    # Battle V002. A forward run that disagrees with its frozen expectation is a
    # sample result about that period, not a falsification of the mechanism. The
    # classification stays descriptive and the ledger keeps the raw record.
    "BATTLE": {
        "PROSPECTIVE_ALIGNED": None,
        "PROSPECTIVE_MIXED": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "PROSPECTIVE_DISCREPANCY": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "PROSPECTIVE_DETERIORATION_SIGNAL": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "PROSPECTIVE_INCONCLUSIVE": INSUFFICIENT_STATISTICAL_EVIDENCE,
        "PROSPECTIVE_OBSERVATIONS_WITHOUT_PAPER": OPERATIONAL_FAILURE,
    },
}

_UNMAPPED_CLASSES = {"ERROR", "INTERRUPTED", "STOPPED", "UNKNOWN", "NOT_RUN", "FAIL", "BLOCKED"}


def classify(stage, classification, *, reason=None, falsifier_observed=False):
    """Return the deterministic failure label for one recorded stage outcome.

    ``reason`` is an optional recorded code. It is used only for operational
    failures and never to override a scientific classification. An unknown
    stage or classification is refused; callers must record it as UNKNOWN
    instead of guessing.

    ``falsifier_observed`` must be true for ``mechanism_falsified`` to be true.
    A contradicted sign alone is ``direction_contradicted``: it is evidence
    against the declared direction, not proof that the mechanism is false.
    """
    need(isinstance(stage, str) and stage, "TAXONOMY_STAGE")
    need(isinstance(classification, str) and classification, "TAXONOMY_CLASSIFICATION")
    stage = stage.upper()
    classification = classification.upper()
    reason_class = _reason_class(reason)
    table = _STAGE_TABLE.get(stage)
    if table is None:
        if classification in _UNMAPPED_CLASSES or reason_class:
            return _row(stage, classification, reason_class or OPERATIONAL_FAILURE,
                        "Stage outcome without a scientific classification.", falsifier_observed)
        raise ValueError(f"TAXONOMY_STAGE_UNMAPPED:{stage}")
    if classification in _UNMAPPED_CLASSES:
        return _row(stage, classification, reason_class or OPERATIONAL_FAILURE,
                    "Recorded status is operational, not scientific.", falsifier_observed)
    # Two explicit error classifications are scientific, not operational: a
    # measurement failure or an unavailable source has a named cause and can
    # propose a child. The stage tables do not need a row for each stage.
    if classification in {"MEASUREMENT_ERROR", "SOURCE_UNAVAILABLE"}:
        primary = (MEASUREMENT_FAILURE if classification == "MEASUREMENT_ERROR"
                   else SOURCE_UNAVAILABLE)
        return _row(stage, classification, primary, _EXPLANATIONS[primary],
                    falsifier_observed)
    if classification not in table:
        raise ValueError(f"TAXONOMY_CLASSIFICATION_UNMAPPED:{stage}:{classification}")
    primary = table[classification]
    # A contradicted sign is not a closed mechanism. The primary label must
    # carry that distinction itself; a reader that looks only at `primary`
    # must not be able to close the mechanism. The boolean remains in the
    # record for compatibility and for the stronger claim.
    if (stage == "CRUCIBLE" and classification == "CONTRADICTED"
            and falsifier_observed is not True):
        primary = DIRECTION_CONTRADICTED
    if primary is None:
        return _row(stage, classification, NO_FAILURE_RECORDED,
                    "Recorded outcome met its declared rule.", falsifier_observed)
    if reason_class and reason_class != primary:
        return _row(stage, classification, reason_class,
                    "A recorded reason code takes precedence over the stage default.",
                    falsifier_observed)
    return _row(stage, classification, primary, _EXPLANATIONS[primary], falsifier_observed)


_EXPLANATIONS = {
    MECHANISM_FALSIFIED: "The frozen test contradicted the declared direction and recorded a declared falsifier. Confounding, measurement and sample limits remain.",
    DIRECTION_CONTRADICTED: "The estimate had the opposite sign. This is evidence against the declared direction, not proof that the mechanism is false.",
    INSUFFICIENT_STATISTICAL_EVIDENCE: "The test did not show the declared effect. This is not a demonstration that the mechanism is false.",
    MEASUREMENT_FAILURE: "The predictor, outcome or join did not measure the claimed object.",
    SOURCE_UNAVAILABLE: "A required source or record was not available under the declared scope.",
    MODEL_FAILURE: "The declared model or model family did not extract incremental information.",
    PORTFOLIO_COST_FAILURE: "Net portfolio performance failed after the declared costs and constraints.",
    SELECTION_OVERFITTING: "The result did not survive the declared selection or deflation standard.",
    ECONOMICALLY_IMMATERIAL: "The measured object exists but the listed exposure or economic magnitude is too small to matter.",
    OPERATIONAL_FAILURE: "The run, budget or artifact path failed before a scientific result existed.",
}


def _row(stage, classification, primary, explanation, falsifier_observed=False):
    mechanism_status = {
        MECHANISM_FALSIFIED: "MECHANISM_CONTRADICTED_BY_THIS_TEST",
        NO_FAILURE_RECORDED: "MECHANISM_NOT_CONTRADICTED",
    }.get(primary, "MECHANISM_NOT_TESTED")
    contradicted = primary in {MECHANISM_FALSIFIED, DIRECTION_CONTRADICTED}
    return {"schema": VERSION, "stage": stage, "classification": classification,
            "primary": primary, "failure_classes": [] if primary == NO_FAILURE_RECORDED else [primary],
            "mechanism_status": mechanism_status, "explanation": explanation,
            "direction_contradicted": contradicted,
            "mechanism_falsified": bool(contradicted and falsifier_observed is True),
            "falsifier_observed": bool(falsifier_observed is True),
            "authorises": []}


def _reason_class(reason):
    if not isinstance(reason, str) or not reason.strip():
        return None
    code = reason.strip().upper()
    for prefix, value in _REASON_PREFIXES:
        if code.startswith(prefix):
            return value
    return None


def is_success(classification):
    return str(classification).upper() in SUCCESS_CLASSES


def is_unresolved(label):
    """A record that leaves the mechanism open and can be reconsidered."""
    need(isinstance(label, dict) and "primary" in label, "TAXONOMY_LABEL")
    return label["primary"] not in {MECHANISM_FALSIFIED, NO_FAILURE_RECORDED}


def reconsideration_conditions(label, record=None):
    """Concrete, deterministic conditions under which to retry an unresolved item."""
    need(isinstance(label, dict) and "primary" in label, "TAXONOMY_LABEL")
    record = record or {}
    out = []
    if label["primary"] == DIRECTION_CONTRADICTED:
        out.append("An independent sample that repeats the declared test with the same measurement.")
        out.append("A documented measurement or design change that can explain the reversed sign.")
        out.append("A new declared horizon only when a target built for that horizon exists.")
    elif label["primary"] == INSUFFICIENT_STATISTICAL_EVIDENCE:
        periods = record.get("periods")
        out.append("A longer sample or higher declared power: "
                   + (f"more than {periods} periods." if isinstance(periods, int) else "state the new expected N before the run."))
        out.append("An independent later sample that does not overlap the original window.")
    elif label["primary"] == MEASUREMENT_FAILURE:
        out.append("A different field, join key or population that measures the claimed object.")
        out.append("A documented mapping from the source field to the declared units.")
    elif label["primary"] == SOURCE_UNAVAILABLE:
        out.append("An accessible route to the exact record under a new declared scope.")
        out.append("A licensed dataset that contains the same object with documented coverage.")
    elif label["primary"] == ECONOMICALLY_IMMATERIAL:
        out.append("A population, exposure measure or horizon with material listed impact.")
        out.append("A disclosed magnitude that makes the effect economically relevant.")
    elif label["primary"] == OPERATIONAL_FAILURE:
        out.append("The same frozen specification after the operational defect is named and fixed.")
    else:
        out.append("No retry condition: the declared test was informative.")
    return out

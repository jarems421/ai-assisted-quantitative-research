"""Evidence-gated failure diagnosis for one recorded outcome.

The failure taxonomy answers "which label fits the recorded classification?".
This module answers the harder question: "is that label actually supported by
the evidence in hand, and what other explanations remain?".

It separates six outcomes that are often collapsed:

``OPERATIONAL_FAILURE``
    The run did not produce a usable result. Nothing about the mechanism.
``SOURCE_UNAVAILABLE``
    The data or the right to use it was absent. No test happened.
``MEASUREMENT_FAILURE``
    The run measured the wrong object: a field, join, unit, identity, population
    or clock failed. The mechanism was not tested.
``INSUFFICIENT_STATISTICAL_EVIDENCE``
    The design was valid but could not separate the hypothesis from noise.
``DIRECTION_CONTRADICTED``
    The sign is against the declared direction. That is evidence against the
    direction, not proof that the mechanism is false.
``MECHANISM_FALSIFIED``
    A valid, adequately powered test observed the predeclared falsifier. This is
    the only path to falsification, and it needs all three pieces of evidence.

The module never invents evidence. A missing probe is recorded as missing; it is
never a pass. A classification alone can support the weaker labels but cannot
support falsification. Every result lists the alternatives it considered, why
each was or was not supported, and the concrete conditions for reconsideration.
"""
from __future__ import annotations

from . import need
from . import taxonomy as T

SCHEMA = "FAILURE_DIAGNOSIS_V001"
EVIDENCE = ("RECORDED", "MEASURED", "NONE")
OPERATIONAL_STATUSES = {"ERROR", "INTERRUPTED", "STAGE_BUDGET", "NOT_RUN"}
SOURCE_REFUSALS = ("SOURCE_", "LICENCE_", "CUSTODY_", "DATASET_NOT_VERIFIED",
                   "RETRIEVAL_")
MEASUREMENT_REFUSALS = ("PRICE_ADJUSTED", "QUALITY_", "PROVENANCE_", "LEGACY_",
                        "PIT_FEATURE_", "SURVIVORSHIP_", "GATE_FAILED",
                        "DELISTING_", "FIELD_UNKNOWN", "UNIT_", "JOIN_",
                        "IDENTITY_", "PUBLIC_TIME", "TARGET_CLOCK")
_PROBE_CHECKS = ("SOURCE_STOPPED", "SOURCE_UNKNOWN", "FIELD_UNKNOWN",
                 "PREDICTOR_AFTER_CLOCK", "OUTCOME_BEFORE_PREDICTOR",
                 "UNIT_MISMATCH", "SAMPLE_TOO_SMALL", "FALSIFIER_LOOSER_THAN_GATE")


def _text(value, limit=400):
    return str(value or "").strip()[:limit]


def _stage_record(record):
    """Pick the stage a diagnosis should look at. Never evaluates an experiment."""
    need(isinstance(record, dict), "DIAGNOSIS_RECORD")
    if "stages" in record:
        stages = record.get("stages") or {}
        need(isinstance(stages, dict), "DIAGNOSIS_STAGES")
        chosen, first = None, None
        for key in ("crucible", "whetstone", "temper"):
            entry = stages.get(key)
            if not isinstance(entry, dict):
                continue
            value = {"stage": key.upper(), **entry}
            first = first or value
            if str(value.get("status") or "").upper() in OPERATIONAL_STATUSES:
                chosen = value
                break
            if T.is_success(value.get("classification")):
                continue
            if value.get("classification"):
                chosen = value
                break
        need(chosen or first, "DIAGNOSIS_NO_STAGE")
        return chosen or first
    stage = record.get("stage")
    need(isinstance(stage, str) and stage, "DIAGNOSIS_STAGE")
    return {**record, "stage": stage.upper()}


def _power(record):
    """Return the declared and observed power facts, or None when absent."""
    power = record.get("power")
    if not isinstance(power, dict):
        power = (record.get("analysis") or {}).get("power")
    sample = record.get("sample") if isinstance(record.get("sample"), dict) else {}
    if not isinstance(power, dict):
        return None
    achieved = power.get("achieved_power", power.get("power"))
    target = power.get("target_power", power.get("target"))
    periods = power.get("periods", sample.get("periods", sample.get("dates")))
    minimum = power.get("min_periods", power.get("minimum_periods"))
    adequate = None
    if isinstance(achieved, (int, float)) and isinstance(target, (int, float)):
        adequate = float(achieved) >= float(target)
    elif isinstance(periods, int) and isinstance(minimum, int):
        adequate = periods >= minimum
    return {"achieved_power": achieved, "target_power": target,
            "periods": periods, "min_periods": minimum, "adequate": adequate}


def _probe(probe):
    if probe is None:
        return None
    need(isinstance(probe, dict), "DIAGNOSIS_PROBE")
    rows = probe.get("rows")
    if rows is None and isinstance(probe.get("checks"), list):
        rows = probe["checks"]
    need(isinstance(rows, list), "DIAGNOSIS_PROBE_ROWS")
    failed, unknown, passed = [], [], []
    for row in rows:
        need(isinstance(row, dict), "DIAGNOSIS_PROBE_ROW")
        check = str(row.get("check") or "").strip()
        need(check, "DIAGNOSIS_PROBE_CHECK")
        status = str(row.get("status") or "").upper()
        need(status in ("PASS", "FAIL", "NOT_COMPUTED"), "DIAGNOSIS_PROBE_STATUS")
        {"FAIL": failed, "NOT_COMPUTED": unknown, "PASS": passed}[status].append(check)
    return {"status": "FAIL" if failed else "PASS" if rows and not unknown else "INCOMPLETE",
            "failed": sorted(set(failed)), "unknown": sorted(set(unknown)),
            "passed": sorted(set(passed)), "rows": len(rows)}


def _eligibility(record):
    refused = record.get("refusals") or []
    status = str(record.get("status") or "").upper()
    if not isinstance(refused, list):
        refused = []
    refused = [str(item) for item in refused]
    source = sorted({item for item in refused
                     if any(item.startswith(prefix) for prefix in SOURCE_REFUSALS)})
    measurement = sorted({item for item in refused
                          if any(item.startswith(prefix)
                                 for prefix in MEASUREMENT_REFUSALS)})
    # An eligibility refusal always means the intended test did not run. If the
    # code is not a known source or measurement prefix, it is still a gate that
    # stopped the test, not evidence about the mechanism.
    unknown = sorted(set(refused) - set(source) - set(measurement))
    if status in ("REFUSED", "INELIGIBLE") and not source and not measurement:
        source = unknown or ["ELIGIBILITY_REFUSED"]
        unknown = []
    return {"status": status, "refusals": refused, "source": source,
            "measurement": measurement, "unknown": unknown,
            "refused": status in ("REFUSED", "INELIGIBLE")}


def _quality(record):
    value = str(record.get("quality_status") or "").upper()
    gates = record.get("gates") if isinstance(record.get("gates"), dict) else {}
    failed = sorted(key for key, status in gates.items() if str(status).upper() == "FAIL")
    return {"status": value or "UNKNOWN", "failed_gates": failed,
            "failed": value == "FAIL" or bool(failed)}


def _candidate(label, supported, reason, evidence="RECORDED"):
    return {"label": label, "supported": bool(supported), "evidence": evidence,
            "reason": reason}


def diagnose(record, *, probe=None, eligibility=None, design=None, quality=None):
    """Return one deterministic, evidence-gated diagnosis.

    ``record`` is a stage result or an experiment summary with ``stages``.
    ``probe`` is a ``MEASUREMENT_PROBE_V001`` value. ``eligibility`` is a
    ``LAB_DATASET_ELIGIBILITY_V001`` value. ``design`` may carry
    ``{"valid": true|false, "reasons": [...]}``. Nothing is fetched.
    """
    stage = _stage_record(record)
    classification = str(stage.get("classification") or "UNKNOWN").upper()
    status = str(stage.get("status") or "COMPLETE").upper()
    reason_code = stage.get("reason")
    falsifier = stage.get("falsifier_observed") is True
    power = _power(stage)
    measurement = _probe(probe)
    access = _eligibility(eligibility or {})
    data_quality = _quality({**stage, **(quality or {})})
    valid_design = None
    design_reasons = []
    if isinstance(design, dict):
        valid_design = design.get("valid") is True
        design_reasons = [str(item) for item in (design.get("reasons") or [])]
    try:
        recorded_label = T.classify(stage["stage"], classification, reason=reason_code,
                                    falsifier_observed=falsifier)
    except (ValueError, KeyError):
        recorded_label = {"primary": T.OPERATIONAL_FAILURE,
                          "mechanism_status": "MECHANISM_NOT_TESTED",
                          "direction_contradicted": False,
                          "falsifier_observed": False,
                          "mechanism_falsified": False,
                          "evidence": "UNMAPPED_CLASSIFICATION"}
    candidates = []
    operational = status in OPERATIONAL_STATUSES
    candidates.append(_candidate(
        T.OPERATIONAL_FAILURE, operational,
        f"stage status is {status}" if operational else "the stage produced a result"))
    source_absent = access["refused"] and bool(access["source"])
    candidates.append(_candidate(
        T.SOURCE_UNAVAILABLE, source_absent,
        f"eligibility refused on {access['source']}" if source_absent
        else "eligibility did not refuse a source or licence"))
    measurement_failed = (measurement is not None and measurement["status"] == "FAIL") \
        or data_quality["failed"] or bool(access["measurement"])
    reasons = []
    if measurement and measurement["failed"]:
        reasons.append("probe failed: " + ",".join(measurement["failed"]))
    if data_quality["failed"]:
        reasons.append("quality or gate failed")
    if access["measurement"]:
        reasons.append("eligibility refused measurement on " + ",".join(access["measurement"]))
    candidates.append(_candidate(
        T.MEASUREMENT_FAILURE, measurement_failed,
        "; ".join(reasons) if reasons else "the measurement checks did not fail"))
    insufficient = classification in ("NOT_SUPPORTED", "UNRESOLVED_INSUFFICIENT_PERIODS",
                                       "UNRESOLVED_HIGH_PERSISTENCE", "REJECTED") or (
        power is not None and power["adequate"] is False)
    if classification == "NOT_SUPPORTED":
        insufficient = True
    candidates.append(_candidate(
        T.INSUFFICIENT_STATISTICAL_EVIDENCE, insufficient,
        "power or periods below the declared floor" if power and power["adequate"] is False
        else "the recorded classification is insufficient or not supported"))
    contradicted = (classification == "CONTRADICTED" and not falsifier
                    and not (power is not None and power["adequate"] is False))
    candidates.append(_candidate(
        T.DIRECTION_CONTRADICTED, contradicted,
        "the sign is against the declared direction; no falsifier was observed"
        if contradicted else "the sign was not contradicted, a falsifier was observed, "
                            "or power is below the declared floor"))
    falsified = classification == "CONTRADICTED" and falsifier and (
        measurement is not None and measurement["status"] == "PASS") and not data_quality["failed"] \
        and valid_design is True and power is not None and power["adequate"] is True
    candidates.append(_candidate(
        T.MECHANISM_FALSIFIED, falsified,
        "falsifier observed under a passing measurement probe, clean quality and a valid design"
        if falsified else         "falsification needs a falsifier, a passing probe, clean quality, "
                          "a valid design and adequate power"))
    stage_label = recorded_label["primary"]
    if stage_label in (T.MODEL_FAILURE, T.SELECTION_OVERFITTING,
                       T.PORTFOLIO_COST_FAILURE, T.ECONOMICALLY_IMMATERIAL):
        candidates.append(_candidate(
            stage_label, True, f"the recorded {stage['stage']} classification maps to this label"))

    # Priority is evidence quality first, not label eagerness.
    order = [T.OPERATIONAL_FAILURE, T.SOURCE_UNAVAILABLE, T.MEASUREMENT_FAILURE,
             T.MECHANISM_FALSIFIED, T.DIRECTION_CONTRADICTED,
             T.INSUFFICIENT_STATISTICAL_EVIDENCE, T.MODEL_FAILURE,
             T.SELECTION_OVERFITTING, T.PORTFOLIO_COST_FAILURE,
             T.ECONOMICALLY_IMMATERIAL]
    supported = {row["label"]: row for row in candidates if row["supported"]}
    primary = next((label for label in order if label in supported), None)
    refused = []
    if classification == "CONTRADICTED" and not falsified:
        why = []
        if not falsifier:
            why.append("no falsifier was observed")
        if measurement is None:
            why.append("no measurement probe is recorded")
        elif measurement["status"] != "PASS":
            why.append("the measurement probe did not pass")
        if data_quality["failed"]:
            why.append("a quality gate failed")
        if power is None:
            why.append("no power or period floor is recorded")
        elif power["adequate"] is False:
            why.append("power is below the declared floor")
        if valid_design is not True:
            why.append("the design is not recorded as valid")
        refused.append({"label": T.MECHANISM_FALSIFIED, "reason": "; ".join(why)})
    if status in OPERATIONAL_STATUSES:
        refused.append({"label": T.MEASUREMENT_FAILURE,
                        "reason": "an operational failure cannot diagnose measurement"})
    unresolved = []
    if measurement is not None and measurement["status"] == "INCOMPLETE":
        unresolved.append("the measurement probe has NOT_COMPUTED checks")
    if measurement is None:
        unresolved.append("no measurement probe is recorded")
    if power is None:
        unresolved.append("no power or period floor is recorded")
    if valid_design is None:
        unresolved.append("the design validity is not recorded")
    if primary is None:
        primary = T.OPERATIONAL_FAILURE if operational else \
            T.INSUFFICIENT_STATISTICAL_EVIDENCE if classification not in (
                "SUPPORTED_ASSOCIATION", "INCREMENTAL_SKILL_SUPPORTED",
                "POSITIVE_NET_PERFORMANCE_AFTER_COSTS") else T.NO_FAILURE_RECORDED
    mechanism = ("MECHANISM_CONTRADICTED_BY_THIS_TEST" if primary == T.MECHANISM_FALSIFIED
                 else "MECHANISM_NOT_CONTRADICTED" if primary == T.NO_FAILURE_RECORDED
                 else "MECHANISM_NOT_TESTED")
    label = {"primary": primary, "mechanism_status": mechanism,
             "direction_contradicted": primary == T.DIRECTION_CONTRADICTED,
             "falsifier_observed": falsifier,
             "mechanism_falsified": primary == T.MECHANISM_FALSIFIED}
    conditions = T.reconsideration_conditions(label, {**stage, **(stage.get("sample") or {})})
    if primary == T.MEASUREMENT_FAILURE:
        conditions = [
            "A declared replacement field, join key, unit or identity that passes the probe.",
            "A verified dataset whose quality gates pass for the same declared purpose.",
        ] + conditions
    if primary == T.SOURCE_UNAVAILABLE:
        conditions = [
            "A written licence or access route for the exact record.",
            "A new bounded source scope that names the host and the expected bytes.",
        ] + conditions
    return {
        "schema": SCHEMA, "stage": stage["stage"], "classification": classification,
        "status": status, "primary": primary,
        "recorded_label": recorded_label["primary"],
        "mechanism_status": mechanism,
        "direction_contradicted": primary == T.DIRECTION_CONTRADICTED,
        "falsifier_observed": falsifier,
        "mechanism_falsified": primary == T.MECHANISM_FALSIFIED,
        "evidence_level": "MEASURED" if measurement is not None and measurement["status"] == "PASS"
        else "RECORDED" if classification != "UNKNOWN" else "NONE",
        "candidates": candidates, "supported": sorted(supported),
        "refused_labels": refused, "unresolved": unresolved,
        "measurement": measurement, "eligibility": access, "quality": data_quality,
        "power": power, "design": {"valid": valid_design, "reasons": design_reasons},
        "reconsider_if": conditions,
        "trace": {"record_sha256": stage.get("result_sha256"),
                  "probe_sha256": (probe or {}).get("probe_sha256"),
                  "eligibility_sha256": (eligibility or {}).get("dataset_sha256")},
        "limitations": [
            "A diagnosis uses only the evidence supplied; it fetches and infers nothing.",
            "A missing probe is not a pass and cannot support falsification.",
            "Falsification is about the declared test, not about every possible version of the idea.",
        ],
        "authorises": [],
    }


def measurement_validity(probe):
    """The Gate M dimensions a probe can observe. ``None`` means not measured."""
    if probe is None:
        return {name: None for name in T.MEASUREMENT_BLOCKERS}
    status = {}
    for row in probe.get("rows") or []:
        check = str(row.get("check") or "")
        status[check] = str(row.get("status") or "").upper()
    mapping = {
        "distinctive_predictor": status.get("FIELD_UNKNOWN"),
        "meaning_and_units": status.get("UNIT_MISMATCH"),
        "independent_outcome": status.get("OUTCOME_BEFORE_PREDICTOR"),
        "valid_join": status.get("FIELD_UNKNOWN"),
        "public_time_route": status.get("PREDICTOR_AFTER_CLOCK"),
        "material_exposure": None,
    }
    return {key: value for key, value in mapping.items()}


def verify(value):
    """Re-check the internal shape and deterministic fields. Read-only."""
    need(isinstance(value, dict) and value.get("schema") == SCHEMA,
         "DIAGNOSIS_SCHEMA")
    need(value.get("primary") in T.FAILURE_CLASSES or value.get("primary") == T.NO_FAILURE_RECORDED,
         "DIAGNOSIS_PRIMARY")
    need(value.get("mechanism_status") in T.MECHANISM_STATUSES,
         "DIAGNOSIS_MECHANISM")
    need(isinstance(value.get("candidates"), list) and value["candidates"],
         "DIAGNOSIS_CANDIDATES")
    need(value.get("authorises") == [], "DIAGNOSIS_AUTHORISES")
    if value.get("primary") == T.MECHANISM_FALSIFIED:
        need(value.get("measurement", {}).get("status") == "PASS",
             "DIAGNOSIS_FALSIFIED_WITHOUT_PROBE")
        need(value.get("falsifier_observed") is True, "DIAGNOSIS_FALSIFIED_WITHOUT_FALSIFIER")
        power = value.get("power")
        need(isinstance(power, dict) and power.get("adequate") is True,
             "DIAGNOSIS_FALSIFIED_WITHOUT_POWER")
        need((value.get("design") or {}).get("valid") is True,
             "DIAGNOSIS_FALSIFIED_WITHOUT_DESIGN")
        need((value.get("quality") or {}).get("failed") is not True,
             "DIAGNOSIS_FALSIFIED_WITH_QUALITY_FAILURE")
    return {"status": "VERIFIED", "primary": value["primary"],
            "mechanism_status": value["mechanism_status"],
            "refused_labels": value.get("refused_labels") or [], "authorises": []}

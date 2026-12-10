"""Jev V002: deterministic research interpretation, with an advisory boundary.

Jev answers a narrow question: given one recorded stage outcome and the research
memory, what can be said about why it ended that way, what else could explain
it, and what is the cheapest scientifically defensible next step?

The deterministic core is the product. It classifies the failure, separates a
contradicted mechanism from an uninformative test, detects design weaknesses
from declared fields, links prior records and proposes bounded follow-ups. A
language model may add an advisory reading through ``import_advisory``; that
reading is never evidence, never changes a classification and never enters a
record as a fact.

Jev cannot change a result, a spec, a trial count, a confirmation dataset or a
campaign decision. Every output carries ``authorises: []`` and
``scientific_conclusion_changed: false``.
"""
from __future__ import annotations

from src.research.spec import digest

from . import IntelligenceError, need
from . import taxonomy as T

SCHEMA = "JEV_RESEARCH_DIAGNOSIS_V002"
ADVISORY_SCHEMA = "JEV_ADVISORY_RESPONSE_V001"
CONSUMERS = ("CAMPAIGN_REPORT", "SCOUT_BRIEF", "OWNER_REVIEW_QUEUE", "MEMORY_UPDATE_PROPOSAL")


def _valid_hash(value):
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _design_weaknesses(record):
    if not isinstance(record.get("design"), dict) or not record["design"]:
        return [{"weakness": "DESIGN_NOT_SUPPLIED",
                 "detail": "No declared design fields were supplied with this record.",
                 "fix": "Supply the frozen design fields before relying on a design diagnosis."}]
    design = record["design"]
    out = []
    covariance = str(design.get("covariance") or "").upper()
    time_series = bool(design.get("time"))
    entity = bool(design.get("entity"))
    if covariance in {"IID", "HC3"} and (time_series or entity):
        out.append({"weakness": "DEPENDENCE_IGNORED",
                    "detail": "Rows are grouped in time or by entity but the covariance assumes independence.",
                    "fix": "Declare a dependence-aware covariance or cluster-robust inference in a new spec."})
    if covariance == "HAC" and entity:
        out.append({"weakness": "HAC_ACROSS_ENTITIES",
                    "detail": "HAC is applied to rows that are not one ordered time series.",
                    "fix": "Use a panel estimator or a covariance that matches the dependence."})
    if design.get("power") in (None, {}, "UNKNOWN"):
        out.append({"weakness": "NO_POWER_CALCULATION",
                    "detail": "The supplied design block does not declare the smallest detectable effect.",
                    "fix": "Declare a power calculation before a repeat."})
    if design.get("placebo") in (None, {}, "UNKNOWN"):
        out.append({"weakness": "NO_PLACEBO",
                    "detail": "The supplied design block has no placebo or negative control.",
                    "fix": "Add a pre-declared placebo that should show no effect."})
    folds = design.get("folds")
    if isinstance(folds, int) and folds < 3:
        out.append({"weakness": "FEW_FOLDS",
                    "detail": f"Only {folds} outer fold(s) were declared.",
                    "fix": "Declare more folds or state the reduced external validity."})
    horizon = design.get("target_horizon_days")
    embargo = design.get("embargo_days")
    if isinstance(horizon, int) and isinstance(embargo, int) and embargo < horizon:
        out.append({"weakness": "EMBARGO_SHORTER_THAN_HORIZON",
                    "detail": "Training labels can overlap the test window.",
                    "fix": "Set the embargo to at least the target horizon in a new spec."})
    baseline = str(design.get("baseline") or "").upper()
    if baseline in {"TRAIN_MEAN", "MEAN"}:
        out.append({"weakness": "WEAK_BASELINE",
                    "detail": "The declared baseline is the training mean.",
                    "fix": "Add a one-feature linear or previous-target baseline."})
    if design.get("pbo") == "NOT_COMPUTED":
        out.append({"weakness": "PBO_NOT_COMPUTED",
                    "detail": "Selection over the compared configurations is not diagnosed.",
                    "fix": "Supply a true comparable return matrix or report PBO as unavailable."})
    if design.get("confirmation") in (None, "NONE", "NOT_RUN"):
        out.append({"weakness": "NO_INDEPENDENT_CONFIRMATION",
                    "detail": "The record does not show a disjoint confirmation sample.",
                    "fix": "Run one pre-declared confirmation on a later untouched period."})
    return out


_ALTERNATIVES = {
    T.MECHANISM_FALSIFIED: [
        ("MEASUREMENT_ERROR", "The predictor or outcome did not measure the claimed object.", "MEASUREMENT"),
        ("CONFOUNDING", "An omitted variable explains the reversed association.", "DESIGN"),
        ("SAMPLE_SPECIFIC", "The sign may hold only outside the tested sample or period.", "REPLICATION"),
    ],
    T.INSUFFICIENT_STATISTICAL_EVIDENCE: [
        ("LOW_POWER", "The sample was too small for the declared effect.", "POWER"),
        ("NOISY_MEASUREMENT", "The proxy adds noise that attenuates the association.", "MEASUREMENT"),
        ("WRONG_HORIZON", "The declared horizon may not match the economic transmission.", "DESIGN"),
    ],
    T.MODEL_FAILURE: [
        ("SIGNAL_NOT_IN_FEATURES", "The predictor was not represented in the model inputs.", "MEASUREMENT"),
        ("MODEL_CLASS_MISMATCH", "The model family could not represent the relationship.", "MODEL"),
        ("NONSTATIONARITY", "The train relationship did not persist out of sample.", "DESIGN"),
    ],
    T.PORTFOLIO_COST_FAILURE: [
        ("COST_LEVEL", "Costs consumed a real gross signal.", "COST"),
        ("TURNOVER", "Rebalancing traded too often for the declared cost.", "PORTFOLIO"),
        ("CONSTRUCTION", "Quantile or weighting rules destroyed the signal.", "PORTFOLIO"),
    ],
    T.SELECTION_OVERFITTING: [
        ("MULTIPLE_TESTING", "Many configurations were compared on the same sample.", "SELECTION"),
        ("COST_SEARCH", "The cost assumption was selected after seeing results.", "COST"),
    ],
    T.MEASUREMENT_FAILURE: [
        ("WRONG_PROXY", "The field is not the claimed economic object.", "MEASUREMENT"),
        ("INVALID_JOIN", "The join key does not identify the same entity or period.", "MEASUREMENT"),
    ],
    T.SOURCE_UNAVAILABLE: [
        ("SCOPE_LIMIT", "The declared scope excluded the needed record.", "SOURCE"),
        ("COVERAGE_LIMIT", "The source does not cover the population or period.", "SOURCE"),
    ],
    T.OPERATIONAL_FAILURE: [
        ("BUDGET", "The run stopped at a declared cap.", "OPERATIONAL"),
        ("TOOLING", "A tool, file or lock failed before a scientific result existed.", "OPERATIONAL"),
    ],
    T.NO_FAILURE_RECORDED: [],
}


_REFINEMENTS = {
    T.MECHANISM_FALSIFIED: ["Test one boundary condition in an independent sample; do not rescue the sign."],
    T.INSUFFICIENT_STATISTICAL_EVIDENCE: ["Declare the smallest detectable effect and the required N before a repeat."],
    T.MODEL_FAILURE: ["Declare a simpler model and a stronger baseline in a new specification."],
    T.PORTFOLIO_COST_FAILURE: ["Separate gross signal, turnover and cost in a decomposition before changing a cost level."],
    T.SELECTION_OVERFITTING: ["Move selection and confirmation to disjoint periods and count every configuration."],
    T.MEASUREMENT_FAILURE: ["Replace the field or join with a documented alternative and re-run the measurement check."],
    T.SOURCE_UNAVAILABLE: ["Record the exact access stop and require a new scope before retrying."],
    T.OPERATIONAL_FAILURE: ["Name the operational defect and re-run the same frozen specification once."],
    T.NO_FAILURE_RECORDED: ["Proceed to the next declared stage or an independent confirmation."],
}


def _follow_ups(primary, record):
    hours = record.get("analyst_hours")
    base = {"analyst_hours_estimate": hours if isinstance(hours, (int, float)) else "UNKNOWN"}
    rows = []
    if primary == T.MEASUREMENT_FAILURE:
        rows.append({**base, "kind": "MEASUREMENT", "question": "Which accessible field measures the same object?",
                     "expected_information": "A documented field and join, or a precise access stop."})
    elif primary == T.SOURCE_UNAVAILABLE:
        rows.append({**base, "kind": "MEASUREMENT", "question": "Which route supplies the same record under a new scope?",
                     "expected_information": "One accessible record or a host-level stop."})
    elif primary == T.INSUFFICIENT_STATISTICAL_EVIDENCE:
        rows.append({**base, "kind": "POWER", "question": "What N is needed for the declared effect?",
                     "expected_information": "A power calculation before any new run."})
    elif primary == T.MODEL_FAILURE:
        rows.append({**base, "kind": "DIAGNOSTIC", "question": "Is the signal in a simpler model or another horizon?",
                     "expected_information": "A declared comparison against a one-feature baseline."})
    elif primary == T.PORTFOLIO_COST_FAILURE:
        rows.append({**base, "kind": "DIAGNOSTIC", "question": "Is gross performance positive before costs?",
                     "expected_information": "A gross/net and turnover decomposition."})
    elif primary == T.SELECTION_OVERFITTING:
        rows.append({**base, "kind": "REPLICATION", "question": "Does the candidate survive one disjoint confirmation?",
                     "expected_information": "A pre-declared confirmation run, or a refusal."})
    elif primary == T.MECHANISM_FALSIFIED:
        rows.append({**base, "kind": "REPLICATION", "question": "Does the reversal hold in an independent sample?",
                     "expected_information": "A pre-declared replication, not a specification search."})
    else:
        rows.append({**base, "kind": "EXTENSION", "question": "What independent outcome would test the next implication?",
                     "expected_information": "One new measurable implication with a falsifier."})
    for row in rows:
        row["counts_as_trial"] = True
        row["does_not_authorise"] = ["campaign change", "specification change", "new spend"]
    return rows


def diagnose(record, index=None, *, human_note=None):
    """Return one structured, evidence-linked diagnosis. It changes nothing."""
    need(isinstance(record, dict), "JEV_RECORD_OBJECT")
    stage = str(record.get("stage") or "").upper()
    classification = str(record.get("classification") or record.get("outcome") or "").upper()
    reasons = []
    if not stage:
        reasons.append("STAGE_MISSING")
    if not classification:
        reasons.append("CLASSIFICATION_MISSING")
    result_hash = record.get("result_sha256")
    if not _valid_hash(result_hash):
        reasons.append("RESULT_HASH_MISSING_OR_INVALID")
    if not (record.get("lesson") or record.get("design") or record.get("result")):
        reasons.append("NO_RECORDED_EVIDENCE_FIELDS")
    if reasons:
        return {"schema": SCHEMA, "status": "ABSTAINED", "abstain_reasons": reasons,
                "scientific_conclusion_changed": False, "authorises": [],
                "note": "Insufficient recorded evidence for an interpretation."}
    try:
        failure = T.classify(stage, classification, reason=record.get("reason"),
                             falsifier_observed=record.get("falsifier_observed") is True)
    except ValueError as error:
        raise IntelligenceError(f"JEV_UNMAPPED:{stage}:{classification}") from error
    primary = failure["primary"]
    evidence = [{"kind": "STAGE_RESULT", "sha256": result_hash}]
    if _valid_hash(record.get("dataset_sha256")):
        evidence.append({"kind": "DATASET_MANIFEST", "sha256": record["dataset_sha256"]})
    if _valid_hash(record.get("spec_sha256")):
        evidence.append({"kind": "FROZEN_SPEC", "sha256": record["spec_sha256"]})
    if human_note is not None:
        need(isinstance(human_note, str) and human_note.strip(), "JEV_HUMAN_NOTE")
    alternatives = [{"alternative": name, "statement": statement, "test_kind": kind,
                     "supported_by_this_record": False}
                    for name, statement, kind in _ALTERNATIVES.get(primary, [])]
    weaknesses = _design_weaknesses(record)
    refinements = []
    for change in _REFINEMENTS.get(primary, []):
        refinements.append({"change": change, "requires_new_spec": True,
                            "does_not_weaken": ["confirmation", "trial counting", "cost level"],
                            "evidence_sha256": result_hash})
    memory = {"status": "NOT_QUERIED", "prior_records": 0, "nearest": [], "conflicts": 0}
    if index is not None:
        subject = {"fingerprint": record.get("fingerprint"), "text": record.get("mechanism") or record.get("lesson") or "",
                   "tags": record.get("tags", []), "measurement_blockers": record.get("measurement_blockers", [])}
        brief = index.brief(subject, budget=5)
        memory = {"status": "QUERIED", "prior_records": brief["count"],
                  "nearest": [{"hypothesis_id": row["hypothesis_id"], "stage": row["stage"],
                               "classification": row["classification"],
                               "failure_class": row["failure_class"]} for row in brief["prior_failures"][:3]],
                  "conflicts": len(brief["conflicts"]),
                  "unresolved_questions": len(brief["unresolved_questions"]),
                  "brief_sha256": brief["brief_sha256"]}
    uncertainty_reasons = []
    if not record.get("design"):
        uncertainty_reasons.append("DESIGN_FIELDS_ABSENT")
    if memory["status"] == "NOT_QUERIED":
        uncertainty_reasons.append("MEMORY_NOT_QUERIED")
    if primary != T.MECHANISM_FALSIFIED:
        uncertainty_reasons.append("OUTCOME_NOT_A_MECHANISM_TEST")
    level = "HIGH" if len(uncertainty_reasons) >= 2 else ("MEDIUM" if uncertainty_reasons else "LOW")
    body = {
        "schema": SCHEMA,
        "status": "DIAGNOSED",
        "hypothesis_id": record.get("hypothesis_id") or record.get("experiment_id"),
        "stage": stage,
        "classification": classification,
        "failure": failure,
        "primary_failure_class": primary,
        "mechanism_status": failure["mechanism_status"],
        "alternative_explanations": alternatives,
        "design_weaknesses": weaknesses,
        "refinements": refinements,
        "follow_ups": _follow_ups(primary, record),
        "evidence": evidence,
        "memory": memory,
        "uncertainty": {"level": level, "reasons": uncertainty_reasons},
        "abstain": False,
        "human_note": human_note,
        "consumers": list(CONSUMERS),
        "advisory_only": True,
        "scientific_conclusion_changed": False,
        "authorises": [],
        "note": ("A failure label describes this recorded test. It does not establish that the "
                 "economic mechanism is false or true."),
    }
    body["diagnosis_sha256"] = digest(body)
    return body


STAGE_PRIOR = {
    "CRUCIBLE": T.INSUFFICIENT_STATISTICAL_EVIDENCE,
    "WHETSTONE": T.MODEL_FAILURE,
    "TEMPER": T.PORTFOLIO_COST_FAILURE,
    "CAMPAIGN": T.OPERATIONAL_FAILURE,
}


def baseline(record):
    """The simpler advisory baseline: the most common class for the stage.

    It deliberately ignores the recorded classification, so it is a real
    comparator. A stage label alone cannot separate a contradicted direction
    from an uninformative test.
    """
    need(isinstance(record, dict), "JEV_BASELINE_OBJECT")
    stage = str(record.get("stage") or "").upper()
    if stage not in STAGE_PRIOR:
        return {"status": "ABSTAINED", "primary_failure_class": None, "follow_ups": [],
                "refinements": [], "scientific_conclusion_changed": False, "authorises": []}
    return {"status": "LABELLED", "primary_failure_class": STAGE_PRIOR[stage],
            "basis": "STAGE_ONLY_PRIOR", "follow_ups": [], "refinements": [],
            "scientific_conclusion_changed": False, "authorises": []}


def _kappa(left, right):
    # An abstention is a legitimate Jev output. It is a miss for top-1 accuracy
    # and cannot enter kappa, which needs two real labels.
    pairs = [(a, b) for a, b in zip(left, right)
             if a in T.FAILURE_CLASSES and b in T.FAILURE_CLASSES]
    need(len(pairs) >= 2, "JEV_KAPPA_LABELS")
    filtered_left = [a for a, _ in pairs]
    filtered_right = [b for _, b in pairs]
    labels = sorted(set(filtered_left) | set(filtered_right))
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    expected = sum((filtered_left.count(label) / n) * (filtered_right.count(label) / n)
                   for label in labels)
    if expected >= 1:
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def compare(rows, human_labels):
    """Compare Jev with the stage-label baseline on supplied human labels.

    Labels are human records, supplied by the caller. They are never generated
    here and no result exists without them.
    """
    need(isinstance(rows, list) and rows, "JEV_COMPARE_ROWS")
    need(isinstance(human_labels, list) and len(human_labels) == len(rows), "JEV_COMPARE_LABELS")
    need(all(isinstance(label, str) and label in T.FAILURE_CLASSES for label in human_labels),
         "JEV_COMPARE_LABEL_UNKNOWN")
    jev_labels, base_labels = [], []
    for row in rows:
        need(isinstance(row, dict) and isinstance(row.get("jev"), dict)
             and isinstance(row.get("baseline"), dict), "JEV_COMPARE_ROW")
        jev_labels.append(row["jev"].get("primary_failure_class"))
        base_labels.append(row["baseline"].get("primary_failure_class"))
    for label in jev_labels + base_labels:
        need(label is None or (isinstance(label, str) and label in T.FAILURE_CLASSES),
             "JEV_COMPARE_LABEL_UNKNOWN")
    jev_hits = sum(a == b for a, b in zip(jev_labels, human_labels)) / len(rows)
    base_hits = sum(a == b for a, b in zip(base_labels, human_labels)) / len(rows)
    try:
        jev_kappa = round(_kappa(jev_labels, human_labels), 6)
    except IntelligenceError:
        jev_kappa = None
    try:
        base_kappa = round(_kappa(base_labels, human_labels), 6)
    except IntelligenceError:
        base_kappa = None
    return {"schema": SCHEMA + "_COMPARISON", "n": len(rows),
            "jev_top1": round(jev_hits, 6), "baseline_top1": round(base_hits, 6),
            "difference": round(jev_hits - base_hits, 6),
            "jev_kappa": jev_kappa,
            "baseline_kappa": base_kappa,
            "note": ("Descriptive agreement with supplied human labels. Small n and a single "
                     "labeller are not calibration."),
            "authorises": []}


def prepare_advisory_request(diagnosis):
    """Build a payload a future provider adapter may send. It calls nothing."""
    need(isinstance(diagnosis, dict) and diagnosis.get("diagnosis_sha256"), "JEV_DIAGNOSIS")
    payload = {"schema": ADVISORY_SCHEMA,
               "diagnosis_sha256": diagnosis["diagnosis_sha256"],
               "question": ("Which competing interpretation is most consistent with the recorded "
                            "evidence, and which evidence would separate it?"),
               "context": {"failure": diagnosis["failure"],
                           "design_weaknesses": diagnosis["design_weaknesses"],
                           "follow_ups": diagnosis["follow_ups"],
                           "evidence": diagnosis["evidence"]},
               "provider_activation": False, "model": "NOT_SELECTED",
               "advisory_only": True, "authorises": []}
    payload["payload_sha256"] = digest(payload)
    return payload


def import_advisory(reply, payload):
    """Validate an advisory reply. It stays advisory and is never a record."""
    need(isinstance(reply, dict) and reply.get("advisory_only") is True, "JEV_ADVISORY_FLAG")
    need(isinstance(payload, dict) and reply.get("payload_sha256") == payload.get("payload_sha256"),
         "JEV_ADVISORY_PAYLOAD")
    claims = reply.get("claims", [])
    need(isinstance(claims, list), "JEV_ADVISORY_CLAIMS")
    allowed = {row["sha256"] for row in payload.get("context", {}).get("evidence", [])}
    out = []
    for index, claim in enumerate(claims):
        need(isinstance(claim, dict), f"JEV_ADVISORY_CLAIM_{index}")
        evidence = claim.get("evidence_sha256")
        need(evidence is None or (isinstance(evidence, str) and evidence in allowed),
             f"JEV_ADVISORY_EVIDENCE_{index}")
        out.append({"claim": str(claim.get("claim") or "")[:2000],
                    "evidence_sha256": evidence,
                    "confidence": claim.get("confidence") if claim.get("confidence") in {"LOW", "MEDIUM", "HIGH"} else "UNKNOWN"})
    return {"schema": ADVISORY_SCHEMA, "status": "ADVISORY_ONLY_NOT_EVIDENCE",
            "claims": out, "scientific_conclusion_changed": False, "authorises": [],
            "note": "Never append this to Armoury as a fact or a human judgment."}

"""Bounded adaptive research: a failure proposes one declared next experiment.

The old failure mode was a specification search: change a cost level or a model
until something passes, then report the survivor. This module restores
failure-driven experimentation under five restrictions that are enforced, not
recommended.

1. A child must come from a **declared** variant. A new feature, model, source
   or cost level cannot be invented after a result.
2. A variant changes **one declared dimension**. A change of several dimensions
   at once cannot attribute an outcome to any of them.
3. A child needs a **scientific justification** that names the failure class it
   addresses, and the failure class must admit that dimension.
4. A **cost-only chain is capped**. Progressively cheaper costs are the specific
   practice the repository removed; the cap is a declared budget item.
5. The **confirmation dataset is untouchable**. A child may never use, overlap
   or relabel the confirmation period.

Everything is a proposal. The campaign owner still binds the plan hash, the
dataset and the budget, and the ledger still counts every child as a trial.
"""
from __future__ import annotations

from src.research.spec import digest

from . import need
from . import taxonomy as T

SCHEMA = "BOUNDED_ADAPTATION_V001"
MODE_EXPLORATION = "ADAPTIVE_EXPLORATION"
MODE_CONFIRMATORY = "FROZEN_CONFIRMATORY"
MODES = (MODE_EXPLORATION, MODE_CONFIRMATORY)
DIMENSIONS = ("MODEL", "MEASUREMENT", "COST", "PORTFOLIO", "HORIZON", "POWER",
              "POPULATION", "REPLICATION")
# One child declares three stage runs: the frozen Crucible, Whetstone and Temper
# specifications. A budget below this cannot execute the child it proposes.
STAGE_RUNS_PER_CHILD = 3
PARENT_STATUSES = ("FAILED", "CONFIRMED", "REJECTED", "ERROR")

# Which single dimension may answer which failure. A dimension absent from the
# list cannot be justified for that failure.
ADMISSIBLE = {
    T.MEASUREMENT_FAILURE: ("MEASUREMENT",),
    T.SOURCE_UNAVAILABLE: ("MEASUREMENT", "POPULATION"),
    T.INSUFFICIENT_STATISTICAL_EVIDENCE: ("POWER", "HORIZON"),
    T.MODEL_FAILURE: ("MODEL", "HORIZON"),
    T.PORTFOLIO_COST_FAILURE: ("COST", "PORTFOLIO"),
    T.SELECTION_OVERFITTING: ("REPLICATION",),
    T.ECONOMICALLY_IMMATERIAL: ("POPULATION", "HORIZON"),
    T.MECHANISM_FALSIFIED: ("REPLICATION",),
    T.DIRECTION_CONTRADICTED: ("REPLICATION", "HORIZON", "MEASUREMENT"),
    T.OPERATIONAL_FAILURE: (),
    T.NO_FAILURE_RECORDED: (),
}


def budget(*, max_children=2, max_stage_runs=9, max_cost_descendants=1, max_trials=40):
    """A declared ceiling for one parent's adaptation."""
    need(type(max_children) is int and 0 <= max_children <= 10, "ADAPT_MAX_CHILDREN")
    need(type(max_stage_runs) is int and 1 <= max_stage_runs <= 300, "ADAPT_MAX_STAGE_RUNS")
    need(type(max_cost_descendants) is int and 0 <= max_cost_descendants <= 5,
         "ADAPT_MAX_COST_DESCENDANTS")
    need(type(max_trials) is int and 1 <= max_trials <= 1000, "ADAPT_MAX_TRIALS")
    return {"max_children": max_children, "max_stage_runs": max_stage_runs,
            "max_cost_descendants": max_cost_descendants, "max_trials": max_trials}


def variant(variant_id, dimension, description, *, addresses, specs, changes,
            review_tier="STANDARD", tags=(), tuning=None, **evidence):
    """Declare one admissible change before any result is seen.

    ``changes`` must name exactly one declared change. ``evidence`` carries the
    supporting block the dimension requires: a power analysis for POWER, a
    gross/net/turnover decomposition for COST, a new source or join for
    MEASUREMENT, a disjoint dataset for REPLICATION.
    """
    need(isinstance(variant_id, str) and 1 <= len(variant_id) <= 40, "ADAPT_VARIANT_ID")
    need(dimension in DIMENSIONS, f"ADAPT_VARIANT_DIMENSION:{dimension}")
    need(isinstance(description, str) and description.strip(), "ADAPT_VARIANT_DESCRIPTION")
    need(addresses in T.FAILURE_CLASSES, "ADAPT_VARIANT_FAILURE_CLASS")
    need(dimension in ADMISSIBLE.get(addresses, ()),
         f"ADAPT_VARIANT_NOT_ADMISSIBLE:{addresses}:{dimension}")
    need(isinstance(changes, dict) and len(changes) == 1, "ADAPT_VARIANT_SINGLE_CHANGE")
    need(isinstance(specs, dict) and set(specs) == {"crucible", "whetstone", "temper"}
         and all(isinstance(value, str) and value for value in specs.values()),
         "ADAPT_VARIANT_SPECS")
    need(review_tier in {"STANDARD", "HIGH"}, "ADAPT_VARIANT_REVIEW_TIER")
    body = {"schema": SCHEMA + "_VARIANT", "variant_id": variant_id,
            "dimension": dimension, "description": description.strip()[:600],
            "addresses_failure_class": addresses, "specs": dict(specs),
            "changes": {str(key): value for key, value in changes.items()},
            "review_tier": review_tier, "tags": [tag for tag in tags
                                                 if isinstance(tag, str)][:20],
            "tuning": tuning, "evidence": evidence, "authorises": []}
    _check_dimension_evidence(body)
    body["variant_sha256"] = digest(body)
    return body


def _check_dimension_evidence(value):
    dimension, evidence = value["dimension"], value["evidence"]
    need(dimension in ADMISSIBLE.get(value["addresses_failure_class"], ()),
         f"ADAPT_VARIANT_NOT_ADMISSIBLE:{value['addresses_failure_class']}:{dimension}")
    if dimension == "COST":
        need(evidence.get("decomposition") == "GROSS_NET_TURNOVER",
             "ADAPT_COST_WITHOUT_DECOMPOSITION: separate gross, turnover and cost first")
    if dimension == "MEASUREMENT":
        need(evidence.get("new_source_or_join") is True,
             "ADAPT_MEASUREMENT_WITHOUT_NEW_JOIN")
    if dimension == "POWER":
        need(isinstance(evidence.get("power_analysis"), dict)
             and evidence["power_analysis"].get("smallest_detectable_effect") not in (None, ""),
             "ADAPT_POWER_WITHOUT_ANALYSIS")
    if dimension == "REPLICATION":
        need(evidence.get("independent_sample") is True, "ADAPT_REPLICATION_NEEDS_SAMPLE")
    if dimension == "POPULATION":
        need(isinstance(evidence.get("materiality_basis"), str)
             and evidence["materiality_basis"].strip(), "ADAPT_POPULATION_NEEDS_BASIS")


def _check_variant_integrity(value):
    """Refuse a variant that was edited after it was declared.

    A declared variant is a frozen object. Its hash covers every field, so
    changing a dimension, a change, an evidence block or the failure class is
    detected before any child is built.
    """
    need(isinstance(value.get("variant_sha256"), str), "ADAPT_VARIANT_HASH")
    body = {key: item for key, item in value.items() if key != "variant_sha256"}
    need(digest(body) == value["variant_sha256"],
         "ADAPT_VARIANT_TAMPERED: a declared variant changed after construction")
    _check_dimension_evidence(value)


def _parent(value):
    need(isinstance(value, dict), "ADAPT_PARENT")
    need(isinstance(value.get("experiment_id"), str) and value["experiment_id"],
         "ADAPT_PARENT_ID")
    need(isinstance(value.get("hypothesis_id"), str) and value["hypothesis_id"],
         "ADAPT_PARENT_HYPOTHESIS")
    need(isinstance(value.get("family"), str) and value["family"], "ADAPT_PARENT_FAMILY")
    need(isinstance(value.get("fingerprint"), str) and len(value["fingerprint"]) == 64,
         "ADAPT_PARENT_FINGERPRINT")
    need(value.get("mode") in MODES, "ADAPT_PARENT_MODE")
    need(value.get("status") in PARENT_STATUSES, "ADAPT_PARENT_STATUS")
    if value["mode"] == MODE_CONFIRMATORY:
        raise ValueError("ADAPT_CONFIRMATORY_CANNOT_ADAPT: a frozen confirmation never adapts")
    if value["status"] == "CONFIRMED":
        raise ValueError("ADAPT_CONFIRMED_PARENT_HAS_NO_FAILURE")
    if value["status"] == "ERROR":
        raise ValueError("ADAPT_OPERATIONAL_PARENT: re-run the frozen spec; do not adapt")
    return value


def _confirmation(value):
    if value is None:
        return None
    need(isinstance(value, dict), "ADAPT_CONFIRMATION")
    datasets = value.get("protected_dataset_sha256") or []
    need(isinstance(datasets, list) and all(_hash(item) for item in datasets),
         "ADAPT_CONFIRMATION_DATASETS")
    if value.get("dataset_sha256") is not None:
        need(_hash(value["dataset_sha256"]), "ADAPT_CONFIRMATION_DATASET")
        datasets = [*datasets, value["dataset_sha256"]]
    return {"dataset_sha256": value.get("dataset_sha256"),
            "protected": sorted(set(datasets))}


def _hash(value):
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _child(variant, parent, *, number, budget_value, dataset_sha256, note):
    experiment_id = f"{parent['experiment_id']}-V{number:02d}"
    tags = [f"parent:{parent['experiment_id']}", f"variant:{variant['variant_id']}",
            f"mode:{MODE_EXPLORATION}", *variant["tags"]]
    clean = []
    for tag in tags:
        need(isinstance(tag, str) and 1 <= len(tag) <= 60, "ADAPT_CHILD_TAG")
        if tag not in clean:
            clean.append(tag)
    experiment = {"id": experiment_id, "hypothesis_id": parent["hypothesis_id"],
                  "family": parent["family"], "specs": dict(variant["specs"]),
                  "review_tier": variant["review_tier"], "tags": clean[:20]}
    if variant.get("tuning") is not None:
        experiment["tuning"] = variant["tuning"]
    body = {"schema": SCHEMA + "_CHILD", "experiment": experiment,
            "parent": parent["experiment_id"], "parent_hypothesis_id": parent["hypothesis_id"],
            "parent_fingerprint": parent["fingerprint"],
            "variant_id": variant["variant_id"], "dimension": variant["dimension"],
            "failure_rule": (f"{parent['experiment_id']} failed; "
                             f"addresses {variant['addresses_failure_class']}."),
            "addresses_failure_class": variant["addresses_failure_class"],
            "justification": variant["description"],
            "changes": dict(variant["changes"]), "evidence": variant["evidence"],
            "dataset_sha256": dataset_sha256,
            "confirmation_sha256": None,
            "mode": MODE_EXPLORATION, "counts_as_trial": True, "trials_declared": 1,
            "stage_runs_declared": STAGE_RUNS_PER_CHILD,
            "budget": dict(budget_value), "note": note,
            "does_not": ["use a confirmation dataset", "reuse a selection result",
                         "change more than one dimension", "widen a specification search"],
            "authorises": []}
    body["child_sha256"] = digest(body)
    return body


def propose(parent, diagnosis, variants, *, budget, children_so_far=(), ledger_trials=0,
            confirmation=None, child_dataset_sha256=None, cost_ancestors=0,
            note="Bounded adaptive exploration; not a confirmation."):
    """Return the child experiments the failure justifies, or the refusal.

    ``variants`` must already be declared with ``variant()``. ``children_so_far``
    is the recorded list of children of this parent. ``cost_ancestors`` counts
    the consecutive cost-only descendants that precede this parent, so a
    cheaper-cost ladder stops at the declared cap.
    """
    parent = _parent(parent)
    need(isinstance(diagnosis, dict) and diagnosis.get("status") == "DIAGNOSED",
         "ADAPT_DIAGNOSIS")
    need(isinstance(variants, (list, tuple)), "ADAPT_VARIANTS")
    budget_value = budget
    need(isinstance(budget_value, dict) and set(budget_value) ==
         {"max_children", "max_stage_runs", "max_cost_descendants", "max_trials"},
         "ADAPT_BUDGET")
    need(isinstance(children_so_far, (list, tuple)), "ADAPT_CHILDREN")
    need(type(ledger_trials) is int and ledger_trials >= 0, "ADAPT_LEDGER_TRIALS")
    need(_hash(child_dataset_sha256), "ADAPT_CHILD_DATASET")
    need(type(cost_ancestors) is int and cost_ancestors >= 0, "ADAPT_COST_ANCESTORS")
    protected = _confirmation(confirmation)
    primary = diagnosis["primary_failure_class"]
    used = {row.get("variant_id") for row in children_so_far if isinstance(row, dict)}
    reasons, skipped = [], []
    if protected and child_dataset_sha256 in protected["protected"]:
        reasons.append("ADAPT_CONFIRMATION_CONTAMINATION: the child dataset is the "
                       "confirmation dataset")
    if len(children_so_far) >= budget_value["max_children"]:
        reasons.append("ADAPT_BUDGET_EXHAUSTED: max_children")
    spent = sum(int(row.get("trials_declared") or 1) for row in children_so_far
                if isinstance(row, dict))
    if ledger_trials + spent >= budget_value["max_trials"]:
        reasons.append("ADAPT_TRIAL_BUDGET_EXHAUSTED")
    if budget_value["max_stage_runs"] < STAGE_RUNS_PER_CHILD:
        reasons.append("ADAPT_STAGE_BUDGET_TOO_SMALL: a child declares three stage runs")
    children = []
    for value in ([] if reasons else variants):
        need(isinstance(value, dict) and value.get("schema") == SCHEMA + "_VARIANT",
             "ADAPT_VARIANT_OBJECT")
        need(isinstance(value.get("variant_sha256"), str), "ADAPT_VARIANT_HASH")
        _check_variant_integrity(value)
        label = value.get("variant_id")
        if value["variant_id"] in used:
            skipped.append(f"ADAPT_VARIANT_ALREADY_USED:{label}")
            continue
        if value["addresses_failure_class"] != primary:
            skipped.append(f"ADAPT_VARIANT_NOT_DECLARED_FOR_FAILURE:{label}:{primary}")
            continue
        if not ADMISSIBLE.get(primary):
            skipped.append(f"ADAPT_NO_DIMENSION_FOR_FAILURE:{primary}")
            continue
        if (value["dimension"] == "COST"
                and cost_ancestors + 1 > budget_value["max_cost_descendants"]):
            skipped.append("ADAPT_COST_SEARCH_LIMIT: a cheaper-cost ladder is capped")
            continue
        dataset = child_dataset_sha256
        if value["dimension"] == "REPLICATION":
            dataset = value["evidence"].get("dataset_sha256") or dataset
            need(_hash(dataset), "ADAPT_REPLICATION_DATASET")
        children.append(_child(value, parent, number=len(children) + 1,
                               budget_value=budget_value, dataset_sha256=dataset, note=note))
    status = "PROPOSED" if children and not reasons else "REFUSED"
    if status == "REFUSED" and not reasons:
        reasons.append("ADAPT_NO_DECLARED_VARIANT")
    reasons.extend(skipped)
    body = {"schema": SCHEMA, "status": status, "parent": parent["experiment_id"],
            "parent_fingerprint": parent["fingerprint"],
            "diagnosis_sha256": diagnosis.get("diagnosis_sha256"),
            "primary_failure_class": primary, "children": children,
            "reasons": reasons, "skipped_variants": skipped,
            "trial_accounting": {"ledger_trials_before": ledger_trials,
                                 "children_declared": len(children),
                                 "trials_declared": len(children),
                                 "counts_as_trial": True,
                                 "rule": ("The campaign ledger remains the count. A child is "
                                          "one declared trial before any tuning or cost "
                                          "variant.")},
            # Unknown, not true, when no confirmation dataset was declared.
            # The field records a check that ran, never an assumption.
            "confirmation_untouched": (None if protected is None else
                                       child_dataset_sha256 not in protected["protected"]),
            "mode": MODE_EXPLORATION,
            "authorises": []}
    if protected:
        body["confirmation"] = {"dataset_sha256": protected["dataset_sha256"],
                                "protected_datasets": protected["protected"]}
    body["proposal_sha256"] = digest(body)
    return body


def ledger_rows(proposal):
    """The declaration rows the campaign owner appends to the existing ledger.

    These are not stage rows: no stage ran. They record a declared child, its
    parent and its failure rule so the trial count cannot lose it.
    """
    need(isinstance(proposal, dict) and proposal.get("schema") == SCHEMA, "ADAPT_PROPOSAL")
    rows = []
    for child in proposal["children"]:
        experiment = child["experiment"]
        rows.append({"kind": "ADAPTIVE_DECLARATION", "experiment_id": experiment["id"],
                     "hypothesis_id": experiment["hypothesis_id"],
                     "family": experiment["family"], "parent": child["parent"],
                     "failure_rule": child["failure_rule"],
                     "variant_id": child["variant_id"], "dimension": child["dimension"],
                     "trials": child["trials_declared"],
                     "counts_as_trial": True, "mode": MODE_EXPLORATION})
    return {"schema": SCHEMA + "_LEDGER", "rows": rows, "count": len(rows),
            "note": ("Append through the existing Lab ledger writer. This module writes "
                     "nothing."), "authorises": []}


def audit(proposals, *, confirmation=None):
    """Check a set of proposals for depth, duplication and contamination."""
    need(isinstance(proposals, (list, tuple)), "ADAPT_AUDIT")
    protected = _confirmation(confirmation)
    protected = protected["protected"] if protected else []
    parents, children, trials, contaminated = [], [], 0, []
    depth = {}
    for proposal in proposals:
        need(isinstance(proposal, dict) and proposal.get("schema") == SCHEMA, "ADAPT_AUDIT_ITEM")
        parents.append(proposal["parent"])
        for child in proposal["children"]:
            experiment_id = child["experiment"]["id"]
            if experiment_id == child["parent"]:
                raise ValueError("ADAPT_CYCLE")
            children.append(experiment_id)
            trials += child["trials_declared"]
            depth[experiment_id] = depth.get(child["parent"], 0) + 1
            if child["dataset_sha256"] in protected:
                contaminated.append(experiment_id)
    need(not contaminated, f"ADAPT_CONFIRMATION_CONTAMINATION:{contaminated}")
    need(len(set(children)) == len(children), "ADAPT_DUPLICATE_CHILD")
    return {"schema": SCHEMA + "_AUDIT", "parents": sorted(set(parents)),
            "children": len(children), "trials_declared": trials,
            "max_depth": max(depth.values()) if depth else 0,
            "confirmation_untouched": (None if confirmation is None else not contaminated),
            "refused_proposals": sum(1 for row in proposals if row.get("status") == "REFUSED"),
            "authorises": []}

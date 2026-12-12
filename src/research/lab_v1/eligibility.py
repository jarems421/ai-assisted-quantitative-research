"""Dataset eligibility for one stated purpose.

A verified dataset is not an eligible dataset. Byte verification proves that the
panel matches its own retained inputs. It does not prove that the panel can carry
a cross-sectional inference for the intended purpose.

This module answers one question only: may this dataset version, as it stands,
be used for one declared purpose? It never repairs a dataset, never edits a
quality gate, never drafts a human review and never authorises a study.

Three purposes are distinguished, because they need different evidence:

``DEMO``
    A synthetic or mechanical rehearsal. The chain must run; no claim about
    markets follows.
``RETROSPECTIVE_PILOT``
    A declared retrospective panel. The panel must be reconstructable, quality
    must be computed and delisting coverage must be declared or refused.
``LIVE_PILOT``
    A panel that could support a point-in-time claim about real securities. The
    panel must be public or licensed, survivorship must be declared point-in-time,
    delistings must carry returns, the licence must not be a placeholder and the
    quality report must not be missing.

Every refusal names one reason code. A caller can refuse on the code, and a
reader can check the code against this file.
"""
from __future__ import annotations

from pathlib import Path

from src.research.artifact_v1 import read_json

from . import LabError, need
from . import dataset as D
from . import pit

SCHEMA = "LAB_DATASET_ELIGIBILITY_V001"
PURPOSES = ("DEMO", "RETROSPECTIVE_PILOT", "LIVE_PILOT")
STATUSES = ("ELIGIBLE", "ELIGIBLE_WITH_WARNINGS", "REFUSED")
PLACEHOLDER_LICENCES = {"", "UNKNOWN", "NONE", "TBD", "N/A", "PLACEHOLDER"}
# A purpose implies the fixture and source kinds it can accept.
_ACCEPTED_FIXTURES = {
    "DEMO": {"SYNTHETIC"},
    "RETROSPECTIVE_PILOT": {"RETROSPECTIVE", "PUBLIC"},
    "LIVE_PILOT": {"PUBLIC", "LICENSED"},
}
# A purpose implies the source kind the panel declares.
_ACCEPTED_SOURCES = {
    "DEMO": {"SYNTHETIC_FIXTURE", "PUBLIC_DOCUMENT", "PUBLIC_MARKET", "LICENSED_VENDOR"},
    "RETROSPECTIVE_PILOT": {"PUBLIC_DOCUMENT", "PUBLIC_MARKET", "LICENSED_VENDOR"},
    "LIVE_PILOT": {"PUBLIC_MARKET", "LICENSED_VENDOR"},
}
_PURPOSE_FOR_FIXTURE = {"SYNTHETIC": "DEMO", "RETROSPECTIVE": "RETROSPECTIVE_PILOT",
                        "PUBLIC": "LIVE_PILOT", "LICENSED": "LIVE_PILOT"}


def purpose_for_fixture(fixture):
    """The strictest purpose a fixture can support. A caller may ask for less."""
    need(fixture in _PURPOSE_FOR_FIXTURE, "ELIGIBILITY_FIXTURE")
    return _PURPOSE_FOR_FIXTURE[fixture]


def _refuse(code, refusals):
    if code not in refusals:
        refusals.append(code)


def _inherit_quality(verified, manifest, manifest_path):
    """Resolve the quality of a slice from its verified parent.

    A slice reports ``NOT_COMPUTED`` by design. Treating that as "no opinion"
    would let a failed parent be sliced into a clean-looking dataset, so the
    parent is verified again and its status is used.
    """
    if manifest.get("scope") != "SLICE" or manifest_path is None:
        return verified.get("quality_status"), None
    parent = manifest.get("parent") or {}
    parent_path = (Path(manifest_path).parent / parent.get("manifest", "../manifest.json")).resolve()
    try:
        checked = D.verify(parent_path)
    except (LabError, OSError, ValueError, KeyError, TypeError):
        return "UNVERIFIABLE", None
    if checked.get("sha256") != parent.get("sha256"):
        return "PARENT_CHANGED", None
    return checked.get("quality_status"), checked


def _custody(manifest, manifest_path):
    """Load and verify the custody record a licensed panel declares, if any.

    A derived feature or population panel inherits the custody record of the
    dataset it was built from. The record is still verified at its own path.
    """
    base = manifest.get("derived_base")
    if base:
        base_path = Path(base["manifest"])
        if not base_path.is_absolute():
            base_path = (Path(manifest_path).parent / base_path).resolve()
        if not base_path.is_file():
            return None, "CUSTODY_BASE_MISSING"
        try:
            base_manifest = read_json(base_path)
        except (OSError, ValueError, KeyError):
            return None, "CUSTODY_BASE_UNREADABLE"
        from src.research.artifact_v1 import hash_file
        if hash_file(base_path) != base["sha256"]:
            return None, "CUSTODY_BASE_CHANGED"
        return _custody(base_manifest, base_path)
    if not manifest.get("custody"):
        return None, None
    spec_path = Path(manifest_path).parent / manifest.get("spec", "spec.json")
    try:
        spec = read_json(spec_path)
    except (OSError, ValueError, KeyError):
        return None, "CUSTODY_SPEC_UNREADABLE"
    relative = (spec.get("custody") or {}).get("record")
    if not relative:
        return None, "CUSTODY_RECORD_UNBOUND"
    record_path = (spec_path.parent / relative).resolve()
    if not record_path.is_file():
        return None, "CUSTODY_RECORD_MISSING"
    from src.research.quarry_v1 import dataset_custody as DC
    try:
        record = DC.verify(record_path)
    except (ValueError, OSError, KeyError):
        return None, "CUSTODY_RECORD_INVALID"
    return record, None


def evaluate(manifest_path, purpose="DEMO", *, requires_features=False):
    """Return one eligibility record for one dataset version and one purpose.

    Read-only and deterministic. The result carries no clock and no path, so two
    evaluations of the same dataset and purpose give the same bytes.
    """
    need(purpose in PURPOSES, f"ELIGIBILITY_PURPOSE:{purpose}")
    refusals, warnings, checks = [], [], {}
    base = {"schema": SCHEMA, "purpose": purpose, "authorises": []}
    manifest_path = Path(manifest_path)
    try:
        verified = D.verify(manifest_path)
    except (LabError, OSError, ValueError, KeyError, TypeError) as error:
        return {**base, "status": "REFUSED", "dataset_id": None, "dataset_sha256": None,
                "schema_version": None, "fixture": None, "source_kind": None,
                "quality_status": "UNVERIFIED", "evidence_grade": "NONE",
                "refusals": ["DATASET_NOT_VERIFIED"], "warnings": [],
                "checks": {"verification": "FAIL"}, "reason": str(error)[:300]}
    manifest = read_json(manifest_path)
    fixture = manifest.get("fixture")
    source = manifest.get("source") or {}
    source_kind = source.get("kind")
    schema_version = manifest.get("schema")
    quality, _parent = _inherit_quality(verified, manifest, manifest_path)
    checks["verification"] = "PASS"

    # A raw-price panel cannot support a return study. The panel is not edited;
    # the pilot is refused until a return panel is built.
    panel_path = manifest_path.parent / manifest["panel"]
    with panel_path.open("r", encoding="utf-8") as handle:
        columns = handle.readline().strip().split(",")
    checks["price_adjusted"] = "PRESENT" if "price_adjusted" in columns else "MISSING"
    if purpose != "DEMO" and "price_adjusted" not in columns:
        _refuse("PRICE_ADJUSTED_REQUIRED", refusals)

    # 1. The declared fixture must be able to serve the purpose.
    if fixture not in _ACCEPTED_FIXTURES[purpose]:
        _refuse(f"FIXTURE_NOT_ELIGIBLE:{fixture}", refusals)
    if source_kind not in _ACCEPTED_SOURCES[purpose]:
        _refuse(f"SOURCE_KIND_NOT_ELIGIBLE:{source_kind}", refusals)

    # 2. A legacy panel cannot re-derive its own metadata. Its bytes verify, but
    #    its fixture, licence and universe labels are asserted, not bound.
    derived = schema_version in ("LAB_FEATURE_DATASET_V001",
                                 "LAB_POPULATION_DATASET_V001")
    if derived:
        origin = manifest.get("derived_base")
        if not (isinstance(origin, dict) and origin.get("manifest")
                and origin.get("sha256")):
            _refuse("DERIVED_BASE_ABSENT", refusals)
    pit_bound = schema_version in (pit.SCHEMA, pit.SCHEMA_V003) or derived
    legacy = not pit_bound
    if legacy:
        checks["metadata_binding"] = "LEGACY_V001_UNBOUND"
        if purpose != "DEMO":
            _refuse("LEGACY_V001_METADATA_UNBOUND", refusals)
        else:
            warnings.append("LEGACY_V001_METADATA_UNBOUND")
    elif derived:
        checks["metadata_binding"] = "DERIVED_BOUND"
    else:
        checks["metadata_binding"] = "SPEC_BOUND"

    # 2b. V003 binds the provenance class, licence, custody record and return
    #     basis in the hashed spec. A label that disagrees with the class, or a
    #     live claim with no rights evidence, is refused (S05-F03, S05-F08).
    provenance = manifest.get("provenance") or {}
    if schema_version == pit.SCHEMA_V003 or (derived and provenance):
        expected_class = pit.FIXTURE_CLASS.get(fixture)
        checks["provenance"] = provenance.get("fixture_class")
        if provenance.get("fixture_class") != expected_class:
            _refuse("PROVENANCE_LABEL_MISMATCH", refusals)
        if fixture != "SYNTHETIC" and not provenance.get("custody_sha256"):
            _refuse("PROVENANCE_REQUIRED", refusals)
        if fixture in ("PUBLIC", "LICENSED") and not (
                provenance.get("licence_ref") and provenance.get("terms_sha256")):
            _refuse("LICENCE_REQUIRED", refusals)
        checks["return_basis"] = manifest.get("return_basis")
        if purpose == "LIVE_PILOT" and manifest.get("return_basis") != "TOTAL_RETURN":
            _refuse("RETURN_BASIS_NOT_TOTAL", refusals)
    else:
        checks["provenance"] = "V002_NOT_BOUND"

    # 3. Quality must be computed and must not have failed.
    if quality == "FAIL":
        _refuse("QUALITY_FAILED", refusals)
    elif quality in ("NOT_COMPUTED", "UNVERIFIABLE", "PARENT_CHANGED"):
        checks["quality"] = quality
        if purpose == "DEMO":
            warnings.append(f"QUALITY_{quality}")
        else:
            _refuse(f"QUALITY_{quality}", refusals)
    elif quality == "WARN":
        warnings.append("QUALITY_WARN")
    elif quality is None:
        # A legacy manifest has no quality report at all. For a rehearsal it is a
        # declared warning; for a pilot it is a missing gate report.
        checks["quality"] = "NOT_APPLICABLE_LEGACY"
        if purpose == "DEMO":
            warnings.append("QUALITY_NOT_COMPUTED_LEGACY")
        else:
            _refuse("QUALITY_NOT_COMPUTED", refusals)
    elif quality != "PASS":
        _refuse("QUALITY_STATUS_UNKNOWN", refusals)
    else:
        checks["quality"] = "PASS"

    universe = manifest.get("universe") or {}
    survivorship = universe.get("survivorship")
    if survivorship == "POINT_IN_TIME":
        checks["survivorship"] = "POINT_IN_TIME"
    else:
        checks["survivorship"] = "UNKNOWN"
        if purpose == "LIVE_PILOT":
            _refuse("SURVIVORSHIP_UNKNOWN", refusals)
        elif purpose == "RETROSPECTIVE_PILOT":
            warnings.append("SURVIVORSHIP_UNKNOWN")

    policy = manifest.get("policy") or {}
    if policy.get("delisting") == "DECLARED_ABSENT":
        checks["delisting_policy"] = "DECLARED_ABSENT"
        if purpose == "LIVE_PILOT":
            _refuse("DELISTING_POLICY_DECLARED_ABSENT", refusals)
        else:
            warnings.append("DELISTING_POLICY_DECLARED_ABSENT")
    else:
        checks["delisting_policy"] = "REQUIRE_RETURN"

    # 4. The measured gate must agree. A manifest is not a gate report.
    gates = verified.get("gates") or {}
    if not gates and _parent is not None:
        # A slice reports no gates by design. It inherits the verified parent's.
        gates = _parent.get("gates") or {}
    for gate in ("DELISTING_COVERAGE", "LINK_WINDOW", "IDENTIFIER_REUSE", "TARGET_CLOCK"):
        status = gates.get(gate)
        if status is None:
            continue
        checks[f"gate_{gate}"] = status
        if status == "FAIL":
            _refuse(f"GATE_FAILED:{gate}", refusals)
    if purpose != "DEMO" and not gates:
        _refuse("QUALITY_GATES_ABSENT", refusals)

    # 5. The licence must name a real right. A placeholder is not a licence.
    licence = (manifest.get("licence") or "").strip()
    if licence.upper() in PLACEHOLDER_LICENCES:
        checks["licence"] = "PLACEHOLDER"
        _refuse("LICENCE_PLACEHOLDER", refusals)
    else:
        checks["licence"] = "DECLARED"

    # 6. A licensed extract needs one verified dataset-level custody record that
    #    permits research use and states whether delisted names are included.
    custody, custody_error = _custody(manifest, manifest_path)
    if custody_error:
        checks["custody"] = custody_error
        _refuse(custody_error, refusals)
    elif custody is not None:
        checks["custody"] = "VERIFIED"
        if not custody["usable"]:
            _refuse("CUSTODY_USE_NOT_PERMITTED", refusals)
        if purpose == "LIVE_PILOT" and not custody["coverage"]["delisted_included"]:
            _refuse("CUSTODY_DELISTED_EXCLUDED", refusals)
        if purpose == "LIVE_PILOT" and custody["coverage"]["point_in_time"] == "NOT_POINT_IN_TIME":
            _refuse("CUSTODY_NOT_POINT_IN_TIME", refusals)
    elif source_kind == "LICENSED_VENDOR":
        checks["custody"] = "MISSING"
        _refuse("CUSTODY_MISSING", refusals)
    else:
        checks["custody"] = "NOT_REQUIRED"

    # 7. A declared defect is a statement that the panel is not campaign-grade.
    defects = manifest.get("known_defects") or []
    if defects:
        checks["known_defects"] = len(defects)
        if purpose == "LIVE_PILOT":
            _refuse("KNOWN_DEFECTS_DECLARED", refusals)
        else:
            warnings.append("KNOWN_DEFECTS_DECLARED")
    else:
        checks["known_defects"] = 0

    # 8. A feature claim needs a published vintage. A price-only panel cannot
    #    support an as-of fundamental predictor however clean its prices are.
    vintages = manifest.get("vintages")
    if requires_features:
        if legacy:
            _refuse("PIT_FEATURE_UNBOUND", refusals)
        elif not vintages:
            _refuse("PIT_FEATURE_ABSENT", refusals)
        else:
            checks["vintages"] = vintages

    if refusals:
        status = "REFUSED"
    elif warnings:
        status = "ELIGIBLE_WITH_WARNINGS"
    else:
        status = "ELIGIBLE"
    # The grade is a property of the dataset class, never of the requested
    # purpose. Asking for the weaker purpose cannot make a public panel look
    # retrospective, and a refusal cannot erase its class.
    grade = {"SYNTHETIC": "SYNTHETIC", "RETROSPECTIVE": "RETROSPECTIVE",
             "PUBLIC": "LIVE", "LICENSED": "LIVE"}.get(fixture, "NONE")
    strict = _PURPOSE_FOR_FIXTURE.get(fixture)
    if strict is not None and strict != purpose:
        # One extra evaluation at the dataset's own grade. It stops a caller from
        # presenting a live-grade panel as retrospective-only evidence.
        own = evaluate(manifest_path, strict, requires_features=requires_features)
        own_grade = {"purpose": strict, "status": own["status"], "refusals": own["refusals"]}
    else:
        own_grade = {"purpose": strict or purpose, "status": status,
                     "refusals": sorted(set(refusals))}
    return {
        **base, "status": status, "dataset_id": manifest.get("dataset_id"),
        "dataset_sha256": verified.get("sha256"), "schema_version": schema_version,
        "fixture": fixture, "source_kind": source_kind, "quality_status": quality,
        "evidence_grade": grade, "own_grade": own_grade,
        "refusals": sorted(set(refusals)), "warnings": sorted(set(warnings)),
        "checks": dict(sorted(checks.items())),
        "limitations": [
            "Eligibility is a construction check on declared inputs. It does not certify "
            "that a vendor population is complete, that a timestamp is authentic or that "
            "the panel has economic meaning.",
            "A synthetic or retrospective panel stays labelled. A rename cannot promote it.",
            "The grade names the dataset class. `own_grade` reports whether the panel "
            "passes at that class, whatever purpose was requested.",
        ],
    }


def campaign_eligibility(manifest_path, fixture):
    """The purpose a Lab campaign may use, and a refusal on any hard failure."""
    return evaluate(manifest_path, purpose_for_fixture(fixture))

"""Machine-readable handoff from a hypothesis to an executable investigation.

One record carries the identity chain: hypothesis fingerprint, claim, measurement
definitions, evidence requirements, dataset version, custody record, review tier
and the three stage specs. Lab can consume the record without rebuilding the
hypothesis by hand, and a later reader can follow every hash back to the evidence.

The handoff never certifies a claim, never drafts a human review and never
authorises a study. It reports readiness for the Lab runner only.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import hash_file, read_json, write_once
from src.research.spec import digest

from . import LabError, need
from . import dataset as D
from . import measurement as MP
from . import memory as M

SCHEMA = "INVESTIGATION_HANDOFF_V001"
REQUEST_SCHEMA = "INVESTIGATION_REQUEST_V001"
CLAIM_TYPES = {"DOCUMENTARY", "REFORMULATED", "REGISTERED_PANEL"}
ROLES = {"PREDICTOR", "OUTCOME", "CONTEXT"}
STATUSES = {"AVAILABLE", "UNCONFIRMED", "BLOCKED", "MISSING"}
MODES = {"EXPLORATORY", "CONFIRMATORY"}
REVIEW_STATUSES = {"VERIFIED", "PASS", "FAIL", "NOT_REVIEWED"}
REVIEWERS = {"HUMAN", "SOFTWARE"}
PLACEHOLDERS = {"", "UNKNOWN", "TBD", "N/A", "NONE", "PLACEHOLDER"}
# One tier definition, shared with the Level A verifier. Three named tiers
# replace the two-mode shorthand. The exploratory check set is unchanged.
from src.research.study_readiness_v1 import tiers as T
# A registered panel field is not a novel predictor. The screen checks that the
# object can be measured; it does not judge novelty and does not certify M.
M_FULL_SIX = ("distinctive_predictor", "meaning_and_units", "separate_outcome", "valid_join",
              "financial_bridge", "public_time_route")
M_PANEL_SCREEN = ("meaning_and_units", "separate_outcome", "valid_join", "timing", "materiality")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _text(value, where, limit=2000):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value) <= limit, f"{where}_TOO_LONG")
    return value.strip()


def _declared(value, where, limit=2000):
    text = _text(value, where, limit)
    need(text.upper() not in PLACEHOLDERS, f"{where}_PLACEHOLDER")
    return text


def _request(value):
    need(isinstance(value, dict), "REQUEST_OBJECT")
    need(value.get("schema") == REQUEST_SCHEMA, "REQUEST_SCHEMA")
    _text(value.get("investigation_id"), "INVESTIGATION_ID", 120)
    need(value.get("fixture") in {"SYNTHETIC", "PUBLIC", "LICENSED", "RETROSPECTIVE"}, "FIXTURE")
    hypothesis = value.get("hypothesis")
    need(isinstance(hypothesis, dict), "HYPOTHESIS")
    for key in ("hypothesis_id", "mechanism", "predictor", "outcome"):
        _text(hypothesis.get(key), f"HYPOTHESIS_{key.upper()}", 500)
    claim = value.get("claim")
    need(isinstance(claim, dict), "CLAIM")
    _text(claim.get("claim_id"), "CLAIM_ID", 120)
    need(claim.get("type") in CLAIM_TYPES, "CLAIM_TYPE")
    for key in ("statement", "falsifier", "units", "population", "join", "timing"):
        _declared(claim.get(key), f"CLAIM_{key.upper()}")
    measurement = value.get("measurement")
    need(isinstance(measurement, dict), "MEASUREMENT")
    for side in ("predictor", "outcome"):
        item = measurement.get(side)
        need(isinstance(item, dict), f"MEASUREMENT_{side.upper()}")
        for key in ("field", "units"):
            _declared(item.get(key), f"MEASUREMENT_{side.upper()}_{key.upper()}", 400)
    need(type(measurement.get("expected_n")) is int and measurement["expected_n"] >= 10,
         "MEASUREMENT_EXPECTED_N")
    _declared(measurement.get("cheapest_weakening_check"), "MEASUREMENT_WEAKENING_CHECK")
    evidence = value.get("evidence")
    need(isinstance(evidence, list) and evidence, "EVIDENCE")
    seen = set()
    for index, item in enumerate(evidence):
        need(isinstance(item, dict), f"EVIDENCE_{index}_OBJECT")
        for key in ("id", "source"):
            _text(item.get(key), f"EVIDENCE_{index}_{key.upper()}", 500)
        need(item["id"] not in seen, f"EVIDENCE_DUPLICATE:{item['id']}")
        seen.add(item["id"])
        need(item.get("role") in ROLES, f"EVIDENCE_{index}_ROLE")
        need(item.get("kind") in ("DATASET", "DOCUMENT", "API", "VENDOR"), f"EVIDENCE_{index}_KIND")
        need(item.get("status") in STATUSES, f"EVIDENCE_{index}_STATUS")
    roles = {item["role"] for item in evidence}
    need({"PREDICTOR", "OUTCOME"} <= roles, "EVIDENCE_ROLE_COVERAGE")
    dataset = value.get("dataset")
    need(isinstance(dataset, dict), "DATASET")
    _text(dataset.get("manifest"), "DATASET_MANIFEST", 500)
    need(dataset.get("role") in ("SELECTION", "CONFIRMATION"), "DATASET_ROLE")
    review = value.get("review")
    need(isinstance(review, dict) and review.get("mode") in MODES, "REVIEW_MODE")
    records = review.get("records", [])
    validate_review_records(records)
    validate_claim_evidence(value.get("claim", {}), evidence)
    specs = value.get("specs")
    need(isinstance(specs, dict) and set(specs) == {"crucible", "whetstone", "temper"}, "SPECS")
    for key, relative in specs.items():
        _text(relative, f"SPEC_{key.upper()}", 500)
    if value.get("measurement_plan") is not None:
        MP.validate_plan(value["measurement_plan"])
    return value


def validate_claim_evidence(claim, evidence):
    """A registered panel rests on panel columns, not on a document."""
    if claim.get("type") == "REGISTERED_PANEL":
        need(all(item.get("kind") == "DATASET" for item in evidence), "TIER_EVIDENCE")
    return True


def validate_review_records(records):
    """One closed record per check, with a named two-token human reviewer."""
    need(isinstance(records, list), "REVIEW_RECORDS")
    seen_checks = set()
    for index, row in enumerate(records):
        need(isinstance(row, dict) and set(row) == {"check", "status", "reviewer_kind", "reviewer"},
             f"REVIEW_RECORD_{index}_FIELDS")
        check = _text(row.get("check"), f"REVIEW_RECORD_{index}_CHECK", 80)
        need(check not in seen_checks, f"M_RECORD_DUPLICATE:{check}")
        seen_checks.add(check)
        need(row.get("status") in REVIEW_STATUSES, f"REVIEW_RECORD_{index}_STATUS")
        need(row.get("reviewer_kind") in REVIEWERS, f"REVIEW_RECORD_{index}_REVIEWER_KIND")
        if row.get("reviewer_kind") == "HUMAN":
            # A named human. The record is supplied, never drafted here. A
            # one-token string is a role or a placeholder, not a name.
            reviewer = _declared(row.get("reviewer"), f"REVIEW_RECORD_{index}_REVIEWER", 120)
            need(len(reviewer.split()) >= 2, f"REVIEW_RECORD_{index}_REVIEWER_NAME")
    return records


def m_profile(claim, records=None, screen=None):
    """Declare what measurement review the claim needs. Never a pass.

    A supplied record whose ``check`` names an M requirement is copied into the
    table with its own status. This code never invents a status and never drafts
    the record; an unsupplied requirement stays ``NOT_REVIEWED``. A registered
    panel uses the observed probe rows when a plan was supplied.
    """
    # A SOFTWARE record cannot close a measurement requirement. It is kept in
    # the table as data, but only a named HUMAN record supplies a status.
    supplied = {row["check"]: row for row in (records or [])
                if row.get("reviewer_kind") == "HUMAN"}
    if claim["type"] == "REGISTERED_PANEL":
        checks = ([{"id": row["check"], "status": row["status"],
                   "observed": row["observed"]} for row in screen["rows"]]
                  if screen is not None
                  else [{"id": key, "status": "NOT_COMPUTED"} for key in M_PANEL_SCREEN])
        return {
            "requirement": "PANEL_MEASUREMENT_SCREEN",
            "distinctive_predictor_required": False,
            "human_review_required": False,
            "checks": checks,
            "records_supplied": 0,
            "note": "A registered panel field is not a novel predictor. The screen checks that the "
                    "object can be measured. It is not an M review and authorises nothing.",
        }
    checks = [{"id": key, "status": supplied[key]["status"] if key in supplied else "NOT_REVIEWED"}
              for key in M_FULL_SIX]
    return {
        "requirement": "MEASUREMENT_GATE_M_FULL",
        "distinctive_predictor_required": True,
        "human_review_required": any(item["status"] != "VERIFIED" for item in checks),
        "checks": checks,
        "records_supplied": len([key for key in M_FULL_SIX if key in supplied]),
        "note": "A documentary or reformulated claim keeps the six M requirements. Only a named human "
                "can review them; this record does not draft or complete that review.",
    }


def _spec_binding(path, dataset_sha, where, name):
    """A stage spec must declare the exact dataset it will read. Unbound is refused."""
    spec = read_json(path)
    need(isinstance(spec, dict), f"{where}_OBJECT")
    need(isinstance(spec.get("dataset"), dict), f"{where}_DATASET_MISSING")
    declared = spec["dataset"].get("sha256")
    need(declared == dataset_sha, f"{where}_DATASET_MISMATCH")
    return {"path": name, "sha256": digest(spec), "file_sha256": hash_file(path),
            "dataset_sha256": declared, "schema": spec.get("schema"),
            "source_file": str(path)}


def _assess(verified, manifest, fixture, evidence, manifest_path=None, tier=None, records=None,
            requires_features=False, m_review=None, screen=None):
    """Derive blockers, warnings and dataset eligibility.

    Build and verify call the same function, so readiness is never trusted as text.
    A verified dataset is not an eligible one: byte verification is necessary and
    not sufficient for a pilot.
    """
    from . import eligibility as E

    blockers, warnings = [], []
    eligible = (E.evaluate(manifest_path, E.purpose_for_fixture(fixture),
                           requires_features=requires_features)
                if manifest_path is not None else None)
    assessment = None
    if tier is not None:
        # The handoff cannot run the study-packet mechanical checks. They are
        # named as deferred, never counted as passed. Measurement-gate records
        # belong to the M profile, not to the tier, so they are filtered out.
        wanted = set(T.TIER_SPECS[tier]["checks"])
        tier_records = {row["check"]: row for row in (records or [])
                        if row["check"] in wanted}
        assessment = T.assess(tier, tier_records, mechanical="DEFERRED")
        if T.TIER_SPECS[tier]["execution"] != "LAB_CAMPAIGN":
            blockers.append("REVIEW_ROUTE_NOT_LAB_CAMPAIGN")
        # A tier label is not a review. A documentary or confirmatory claim always
        # needs human records. An exploratory panel needs one whenever it rests on
        # real data; a synthetic rehearsal has nothing for a human to inspect.
        if tier != "EXPLORATORY_PANEL" or fixture != "SYNTHETIC":
            if assessment["status"] != "HUMAN_REVIEW_COMPLETE":
                blockers.append(f"REVIEW_TIER_INCOMPLETE:{assessment['status']}")
                blockers.extend(f"REVIEW:{code}" for code in assessment["blockers"])
    if m_review and m_review.get("human_review_required"):
        blockers.append("MEASUREMENT_REVIEW_INCOMPLETE")
    if screen is not None and screen.get("status") == "BLOCKED":
        blockers.extend(f"MEASUREMENT_SCREEN:{code}" for code in MP.refusal_codes(screen))
    if eligible is not None:
        if eligible["status"] == "REFUSED":
            blockers.extend(f"DATASET_ELIGIBILITY_REFUSED:{code}"
                            for code in eligible["refusals"])
        warnings.extend(f"DATASET_ELIGIBILITY_WARN:{code}" for code in eligible["warnings"])
    if verified["fixture"] != fixture:
        blockers.append("DATASET_FIXTURE_MISMATCH")
    quality = verified.get("quality_status")
    if quality == "FAIL":
        blockers.append("DATASET_QUALITY_FAILED")
    elif quality == "WARN":
        warnings.append("DATASET_QUALITY_WARN")
    elif quality == "NOT_COMPUTED":
        warnings.append("DATASET_QUALITY_NOT_COMPUTED")
    # A slice reports NOT_COMPUTED by design. Its readiness must follow the
    # quality of the parent panel, otherwise a failed panel can be sliced into
    # a clean-looking dataset.
    if manifest.get("scope") == "SLICE" and manifest_path is not None:
        parent = manifest.get("parent") or {}
        parent_file = (Path(manifest_path).parent / parent.get("manifest", "")).resolve()
        try:
            parent_verified = D.verify(parent_file)
        except Exception:
            blockers.append("DATASET_PARENT_UNVERIFIABLE")
        else:
            if parent_verified.get("sha256") != parent.get("sha256"):
                blockers.append("DATASET_PARENT_CHANGED")
            parent_quality = parent_verified.get("quality_status")
            if parent_quality == "FAIL":
                blockers.append("DATASET_QUALITY_PARENT_FAILED")
            elif parent_quality in {"WARN", "NOT_COMPUTED"}:
                warnings.append(f"DATASET_QUALITY_PARENT_{parent_quality}")
    if manifest["source"]["kind"] == "LICENSED_VENDOR" and not manifest.get("custody"):
        blockers.append("LICENSED_DATASET_WITHOUT_CUSTODY")
    for item in evidence:
        if item["status"] != "AVAILABLE":
            warnings.append(f"EVIDENCE_{item['status']}:{item['id']}")
            if item["status"] in ("MISSING", "BLOCKED"):
                blockers.append("EVIDENCE_REQUIRED_UNAVAILABLE")
    return sorted(set(blockers)), sorted(set(warnings)), eligible, assessment


def _panel_fields(manifest_path, fields):
    """A registered-panel claim must name columns the panel really has."""
    import csv
    manifest = read_json(Path(manifest_path))
    panel = Path(manifest_path).parent / manifest.get("panel", "panel.csv")
    need(panel.is_file(), "TIER_EVIDENCE_PANEL")
    with panel.open("r", encoding="utf-8-sig", newline="") as handle:
        header = csv.DictReader(handle).fieldnames or []
    missing = sorted(field for field in fields if field not in header)
    need(not missing, f"TIER_EVIDENCE_FIELD:{','.join(missing)}")
    return True


def _seal(handoff):
    """Canonical hash of the whole record except the seal itself."""
    return digest({key: value for key, value in handoff.items() if key != "handoff_sha256"})


def build(request_path, out_dir):
    """Validate one request and write one handoff. Create-once."""
    request_path, out_dir = Path(request_path), Path(out_dir)
    request = _request(read_json(request_path))
    base = request_path.parent
    dataset_path = (base / request["dataset"]["manifest"]).resolve()
    need(dataset_path.is_file(), "DATASET_MANIFEST_MISSING")
    verified = D.verify(dataset_path)
    need(verified.get("status") == "VERIFIED", "DATASET_NOT_VERIFIED")
    manifest = read_json(dataset_path)
    if request["claim"]["type"] == "REGISTERED_PANEL":
        _panel_fields(dataset_path, [request["measurement"]["predictor"]["field"],
                                     request["measurement"]["outcome"]["field"]])
    custody = manifest.get("custody")
    mode = request["review"]["mode"]
    tier = T.tier_for(request["claim"]["type"], mode)
    records = request["review"].get("records", [])
    screen = None
    if request.get("measurement_plan") is not None:
        import csv as _csv
        panel_path = dataset_path.parent / manifest.get("panel", "panel.csv")
        columns = []
        if panel_path.is_file():
            with panel_path.open("r", encoding="utf-8-sig", newline="") as handle:
                columns = _csv.DictReader(handle).fieldnames or []
        screen = MP.probe(request["measurement_plan"],
                          catalogue=request.get("source_catalogue"),
                          dataset_columns=columns,
                          executed_gate=request.get("executed_gate"),
                          field_units=request.get("field_units"))
    m_review = m_profile(request["claim"], records, screen)
    blockers, warnings, eligible, assessment = _assess(
        verified, manifest, request["fixture"], request["evidence"], dataset_path,
        tier=tier, records=records, requires_features=request["claim"]["type"] == "REGISTERED_PANEL",
        m_review=m_review, screen=screen)
    specs = {}
    for stage, relative in request["specs"].items():
        path = (base / relative).resolve()
        need(path.is_file(), f"SPEC_{stage.upper()}_MISSING")
        specs[stage] = _spec_binding(path, verified["sha256"], f"SPEC_{stage.upper()}",
                                     f"specs/{stage}.json")
    fingerprint = M.fingerprint(request["hypothesis"]["mechanism"],
                                request["hypothesis"]["predictor"],
                                request["hypothesis"]["outcome"])
    # Paths are recorded relative to the handoff, so a handoff stays portable.
    relative = Path(os.path.relpath(dataset_path.resolve(), out_dir.resolve())).as_posix()
    handoff = {
        "schema": SCHEMA, "fixture": request["fixture"],
        "investigation_id": request["investigation_id"],
        "hypothesis": {**request["hypothesis"], "fingerprint": fingerprint},
        "claim": {**request["claim"], "claim_sha256": digest(request["claim"])},
        "measurement": request["measurement"],
        "evidence": sorted(request["evidence"], key=lambda item: item["id"]),
        "evidence_counts": {status: sum(1 for item in request["evidence"] if item["status"] == status)
                            for status in sorted(STATUSES)},
        "dataset": {
            "dataset_id": verified["dataset_id"], "manifest": relative,
            "manifest_sha256": hash_file(dataset_path), "sha256": verified["sha256"],
            "fixture": verified["fixture"], "range": verified["range"],
            "quality_status": verified.get("quality_status"),
            "quality_sha256": verified.get("quality_sha256"),
            "scope": verified.get("scope"), "custody": custody,
        },
        "eligibility": eligible,
        "review": {"mode": mode, "tier": tier,
                   "required_checks": list(T.TIER_SPECS[tier]["checks"]),
                   "mechanical_checks": list(T.TIER_SPECS[tier]["mechanical_checks"]),
                   "execution": T.TIER_SPECS[tier]["execution"],
                   # A tier name is not an attestation. No human review is asserted
                   # here; the records are the evidence, and they are empty until a
                   # named human supplies them.
                   "review_is_human": None, "records": records,
                   "assessment": assessment, "authorises": []},
        "measurement_review": m_review,
        "measurement_screen": screen,
        "specs": specs,
        "lab_plan_seed": {
            "dataset": {"manifest": relative, "sha256": verified["sha256"]},
            "experiments": [{
                "id": request["investigation_id"], "hypothesis_id": request["hypothesis"]["hypothesis_id"],
                "family": request["claim"]["type"],
                "review_tier": "HIGH" if mode == "CONFIRMATORY" else "STANDARD",
                "tags": [request["claim"]["type"], mode],
                "hypothesis": {key: request["hypothesis"][key] for key in ("mechanism", "predictor", "outcome")},
                "specs": {stage: f"specs/{stage}.json" for stage in ("crucible", "whetstone", "temper")},
            }],
        },
        "readiness": "READY_FOR_LAB" if not blockers else "BLOCKED",
        "blockers": blockers, "warnings": warnings,
        "limitations": [
            "Ready for the Lab runner only. This is not a scientific finding, an M pass or authority.",
            "The evidence table records declared access, not verified source completeness.",
            "A document or reformulated claim still needs a named human M review.",
        ],
        "created_at_utc": _now(), "authorises": [],
    }
    handoff["handoff_sha256"] = _seal(handoff)
    raw = (json.dumps(handoff, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    out_dir.mkdir(parents=True, exist_ok=False)
    (out_dir / "specs").mkdir()
    for stage, binding in specs.items():
        write_once(out_dir / "specs" / f"{stage}.json", Path(binding["source_file"]).read_bytes())
    write_once(out_dir / "handoff.json", raw)
    write_once(out_dir / "handoff.md", _markdown(handoff).encode("utf-8"))
    return handoff, out_dir / "handoff.json"


def _markdown(handoff):
    lines = [
        f"# Investigation handoff: {handoff['investigation_id']}", "",
        f"**{handoff['dataset']['fixture']}**. Ready for the Lab runner only. No finding, no authority.", "",
        f"- Hypothesis fingerprint: `{handoff['hypothesis']['fingerprint']}`",
        f"- Claim: {handoff['claim']['claim_id']} ({handoff['claim']['type']}), "
        f"hash `{handoff['claim']['claim_sha256']}`",
        f"- Dataset: {handoff['dataset']['dataset_id']} `{handoff['dataset']['sha256']}`",
        f"- Dataset quality: {handoff['dataset']['quality_status']}",
        f"- Review tier: {handoff['review']['tier']} ({handoff['review']['mode']}, "
        f"{len(handoff['review']['required_checks'])} checks, execution "
        f"{handoff['review']['execution']})",
        f"- Tier assessment: {handoff['review']['assessment']['status']} "
        f"({len(handoff['review']['records'])} review records supplied)",
        f"- Dataset eligibility: {handoff['eligibility']['status']} for "
        f"{handoff['eligibility']['purpose']} ({handoff['eligibility']['evidence_grade']})",
        f"- Measurement review: {handoff['measurement_review']['requirement']}",
        f"- Readiness: **{handoff['readiness']}**", "",
        "## Evidence requirements", "",
        "| ID | Role | Kind | Status | Source |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in handoff["evidence"]:
        lines.append(f"| {item['id']} | {item['role']} | {item['kind']} | {item['status']} | {item['source']} |")
    if handoff["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {value}" for value in handoff["blockers"]]
    if handoff["warnings"]:
        lines += ["", "## Warnings", ""] + [f"- {value}" for value in handoff["warnings"]]
    lines += ["", "## Limitations", ""] + [f"- {value}" for value in handoff["limitations"]]
    return "\n".join(lines) + "\n"


def verify(handoff_path):
    """Re-verify the record, its claim, its readiness and the bound dataset and specs.

    Read-only. A changed field, claim, readiness text or unbound spec is refused.
    """
    handoff = read_json(handoff_path)
    need(isinstance(handoff, dict) and handoff.get("schema") == SCHEMA, "HANDOFF_SCHEMA")
    need("handoff_sha256" in handoff, "HANDOFF_NOT_SEALED")
    need(_seal(handoff) == handoff["handoff_sha256"], "HANDOFF_CHANGED")
    claim = handoff.get("claim") or {}
    need(claim.get("claim_sha256") == digest({key: value for key, value in claim.items()
                                              if key != "claim_sha256"}),
         "HANDOFF_CLAIM_CHANGED")
    root = Path(handoff_path).parent
    manifest_path = root / handoff["dataset"]["manifest"]
    verified = D.verify(manifest_path)
    need(verified["sha256"] == handoff["dataset"]["sha256"], "HANDOFF_DATASET_CHANGED")
    review = handoff.get("review") or {}
    claim_type = (handoff.get("claim") or {}).get("type")
    if claim_type == "REGISTERED_PANEL":
        _panel_fields(manifest_path, [handoff["measurement"]["predictor"]["field"],
                                      handoff["measurement"]["outcome"]["field"]])
    m_review = m_profile({"type": claim_type}, review.get("records"),
                         handoff.get("measurement_screen"))
    need(m_review == handoff.get("measurement_review"), "HANDOFF_MEASUREMENT_REVIEW_CHANGED")
    blockers, _warnings, eligible, assessment = _assess(
        verified, read_json(manifest_path), handoff["fixture"], handoff["evidence"],
        manifest_path, tier=review.get("tier"), records=review.get("records"),
        requires_features=claim_type == "REGISTERED_PANEL", m_review=m_review,
        screen=handoff.get("measurement_screen"))
    need(blockers == handoff["blockers"], "HANDOFF_BLOCKERS_CHANGED")
    need(eligible == handoff.get("eligibility"), "HANDOFF_ELIGIBILITY_CHANGED")
    need(assessment == review.get("assessment"), "HANDOFF_REVIEW_ASSESSMENT_CHANGED")
    readiness = "READY_FOR_LAB" if not blockers else "BLOCKED"
    need(readiness == handoff["readiness"], "HANDOFF_READINESS_CHANGED")
    for stage, binding in handoff["specs"].items():
        path = root / binding["path"]
        need(path.is_file(), f"HANDOFF_SPEC_MISSING:{stage}")
        need(hash_file(path) == binding["file_sha256"], f"HANDOFF_SPEC_CHANGED:{stage}")
        need(binding.get("dataset_sha256") == verified["sha256"],
             f"HANDOFF_SPEC_UNBOUND:{stage}")
    return {"status": "VERIFIED", "schema": SCHEMA, "investigation_id": handoff["investigation_id"],
            "dataset_sha256": verified["sha256"], "quality_status": verified.get("quality_status"),
            "readiness": readiness, "tier": review.get("tier"),
            "execution": review.get("execution"), "authorises": []}


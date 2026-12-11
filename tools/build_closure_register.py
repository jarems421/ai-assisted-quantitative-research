"""Build the finding-by-finding closure register from the frozen audit records.

The audit package has 183 original findings: 143 in specialist JSON files and
40 in the S02/S03/S05 Markdown reports, which never had a JSON digest. The
register joins every original finding to the V1 work package that claims it and
to that package's acceptance evidence. It does not invent a test: a finding is
closed only at the status its work package can support, and external blockers
stay external.
"""
from __future__ import annotations

import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "reports" / "final_v1_audit"
OUT = ROOT / "reports" / "v1_implementation_final"

WP = {
    "WP-00": ("IMPLEMENTED_TESTED", "tests/test_contracts_v003.py; tests/test_paths_v2.py"),
    "WP-01": ("IMPLEMENTED_TESTED", "tests/test_programme_v1.py"),
    "WP-02": ("IMPLEMENTED_TESTED", "tests/test_run_anchor_v1.py; Ed25519; conductor seals"),
    "WP-03": ("IMPLEMENTED_TESTED", "tests/test_status_rederivation_v1.py"),
    "WP-04": ("IMPLEMENTED_TESTED", "tests/test_claim_grade_v1.py"),
    "WP-05": ("IMPLEMENTED_TESTED", "tests/test_scout_handoff_v2.py"),
    "WP-06": ("IMPLEMENTED_TESTED", "tests/test_measurement_plan_v2.py"),
    "WP-07": ("IMPLEMENTED_TESTED", "tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py"),
    "WP-08": ("IMPLEMENTED_TESTED", "tests/test_memory_record_v2.py"),
    "WP-09": ("IMPLEMENTED_TESTED", "tests/test_provider_registry_v2.py"),
    "WP-10": ("IMPLEMENTED_TESTED", "tests/test_provider_budget_v2.py"),
    "WP-11": ("IMPLEMENTED_TESTED", "tests/test_jev_live_v1.py; fixture/replay only"),
    "WP-12": ("EXTERNALLY_BLOCKED", "tests/test_provider_smoke_fixture.py; three live receipts need owner credentials and spend"),
    "WP-13": ("IMPLEMENTED_TESTED", "tests/test_inference_v2.py; tests/test_whetstone_v2.py"),
    "WP-14": ("IMPLEMENTED_TESTED", "tests/test_whetstone_v2.py; V002 is the scaffold/demo default"),
    "WP-15": ("IMPLEMENTED_TESTED", "tests/test_temper_v2.py; handoff terminal-return test"),
    "WP-16": ("IMPLEMENTED_TESTED", "tests/test_pit_provenance_v2.py"),
    "WP-17": ("IMPLEMENTED_TESTED", "tests/test_selection_v3.py"),
    "WP-18": ("IMPLEMENTED_TESTED", "tests/test_battle_integrity_v3.py"),
    "WP-19": ("IMPLEMENTED_TESTED", "tests/test_repro_v2.py"),
    "WP-20": ("IMPLEMENTED_TESTED", "tests/test_owner_journey_v1.py"),
    "WP-21": ("IMPLEMENTED_TESTED", "tests/test_paths_v2.py"),
    "WP-22": ("IMPLEMENTED_TESTED", "tests/test_injection_disclosure.py"),
    "WP-23": ("IMPLEMENTED_TESTED", "tests/test_supply_chain.py"),
    "WP-24": ("IMPLEMENTED_TESTED", "tests/test_integration_acceptance_v1.py; tools/acceptance_rehearsal.py"),
}

SPECIAL = {
    "S02-F11": ("EXTERNALLY_BLOCKED", "WP-12", "subscription CLI billing is owner/vendor external"),
    "S02-F13": ("EXTERNALLY_BLOCKED", "WP-12", "credential-reader consolidation; live path external"),
    "S02-F16": ("EXTERNALLY_BLOCKED", "WP-09", "Gemini Argon deprecation smoke after 2026-12-15 needs owner credentials"),
    "S02-F17": ("NO_ACTION_REQUIRED", "WP-09", "positive control; preserved"),
    "S02-F18": ("NO_ACTION_REQUIRED", "WP-10", "positive control; preserved"),
    "S03-F09": ("NO_ACTION_REQUIRED", "WP-06", "positive control; preserved"),
    "S05-F04": ("EXTERNALLY_BLOCKED", "WP-16", "no licensed LIVE dataset; fixture taxonomy is tested"),
    "S05-F13": ("NO_ACTION_REQUIRED", "WP-16", "positive control; preserved"),
    "S04-F09": ("IMPLEMENTED_TESTED", "WP-17", "tests/test_level_a_execution.py consumes a signed synthetic packet"),
    "S04-F12": ("NO_ACTION_REQUIRED", "WP-05", "positive control; preserved"),
    "S06-F09": ("DOCUMENTED_LIMITATION", "WP-13", "power at plausible IC is reported as MDE; no absence claim"),
    "S08-F11": ("DEFERRED", "WP-15", "capacity needs volume/borrow input; UNKNOWN is declared"),
    "S09-F12": ("NO_ACTION_REQUIRED", "WP-17", "positive control; preserved"),
    "S11-F09": ("DEFERRED", "WP-08", "graph has no live consumer in V1"),
    "S11-F10": ("NO_ACTION_REQUIRED", "WP-08", "positive control; preserved"),
    "S13-F01": ("IMPLEMENTED_TESTED", "WP-02", "Ed25519 anchor; conductor seals every run"),
    "S13-F08": ("IMPLEMENTED_TESTED", "WP-17", "signed Level A fixture; real human approval remains external"),
}

GROUP_WP = {
    "S01A": "WP-05", "S01B": "WP-07", "S02": "WP-09", "S03": "WP-06",
    "S04": "WP-17", "S05": "WP-16", "S06": "WP-13", "S07": "WP-14",
    "S08": "WP-15", "S09": "WP-17", "S10": "WP-18", "S11": "WP-08",
    "S12": "WP-01", "S13": "WP-09", "S14": "WP-19", "S15": "WP-20",
}

SPECIAL_GROUP = {
    "S02-F05": "WP-10", "S02-F06": "WP-10", "S02-F07": "WP-10", "S02-F08": "WP-10",
    "S02-F15": "WP-10", "S02-F11": "WP-12", "S02-F13": "WP-12",
    "S03-F02": "WP-23", "S03-F05": "WP-23",
    "S04-F04": "WP-05", "S05-F01": "WP-15",
    "S11-F03": "WP-11", "S11-F04": "WP-11", "S11-F06": "WP-22",
    "S12-F01": "WP-05", "S12-F02": "WP-05", "S12-F03": "WP-08",
    "S12-F05": "WP-03", "S12-F07": "WP-05", "S12-F08": "WP-03",
    "S13-F03": "WP-10", "S13-F04": "WP-09", "S13-F05": "WP-09",
    "S13-F06": "WP-22", "S13-F07": "WP-21", "S13-F09": "WP-23",
    "S13-F10": "WP-17", "S13-F11": "WP-19", "S13-F12": "WP-21",
    "S13-F13": "WP-21", "S13-F14": "WP-23", "S13-F15": "WP-23",
    "S14-F04": "WP-19",
}


def _record(fid, title, severity, priority, source):
    if fid in SPECIAL:
        status, wp, basis = SPECIAL[fid]
    else:
        wp = SPECIAL_GROUP.get(fid) or GROUP_WP[fid.split("-")[0]]
        status, evidence = WP[wp]
        basis = evidence
        # A work-package test proves the package, not every low-severity
        # sentence in it. Those findings stay visibly one level below a direct
        # individual test unless a special rule names one.
        if severity == "INFO":
            status = "NO_ACTION_REQUIRED"
            basis = "positive control or informational record; preserved"
        elif severity in ("MEDIUM", "LOW"):
            status = "COVERED_BY_WP_TEST"
    return {"id": fid, "title": " ".join(title.split()), "severity": severity,
            "priority": priority, "work_package": wp, "status": status,
            "closure_basis": basis, "source": source}


def markdown_findings(path):
    text = path.read_text(encoding="utf-8")
    out = []
    for match in re.finditer(r"^### (S\d+[A-Z]?-F\d+): (.+)$", text, re.M):
        heading = match.group(2)
        grade = re.search(r"\((HIGH|MEDIUM|LOW|INFO|CRITICAL)[^)]*\)", heading)
        severity = grade.group(1) if grade else "UNKNOWN"
        title = re.sub(r"\s*\((?:HIGH|MEDIUM|LOW|INFO|CRITICAL)[^)]*\)\s*$", "", heading)
        out.append(_record(match.group(1), title, severity, "P1",
                           path.name))
    return out


def main():
    findings = []
    for path in sorted(AUDIT.glob("specialists/*_findings.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data["findings"]:
            findings.append(_record(item["id"], item["title"],
                                    item.get("severity", "UNKNOWN"),
                                    item.get("priority", "P1"), path.name))
    for name in ("S02_provider_infrastructure.md", "S03_quarry_source_acquisition.md",
                 "S05_pit_data_access.md"):
        findings.extend(markdown_findings(AUDIT / "specialists" / name))
    findings.sort(key=lambda item: (item["id"].split("-")[0], item["id"]))
    if len(findings) != 183:
        raise SystemExit(f"expected 183 original findings, found {len(findings)}")
    ids = [item["id"] for item in findings]
    if len(set(ids)) != 183:
        raise SystemExit("duplicate finding id")

    pz = [
        {"id": "PZ-01", "requirement": "A failed parent compiles and executes a child",
         "status": "IMPLEMENTED_TESTED", "scope": "MODEL dimension only; MEASUREMENT and COST refused",
         "evidence": "tests/test_adaptive_v1.py"},
        {"id": "PZ-02", "requirement": "Confirmation identity is content-based and permanent",
         "status": "IMPLEMENTED_TESTED", "scope": "content hash, one-use exposure",
         "evidence": "tests/test_programme_v1.py"},
        {"id": "PZ-03", "requirement": "Verified resume does not repeat completed work",
         "status": "IMPLEMENTED_TESTED", "scope": "10 and 100 experiment demonstrations",
         "evidence": "tools/interrupted_recovery.py; tests/test_programme_v1.py"},
        {"id": "PZ-04", "requirement": "Evaluation protocol is statistically defensible",
         "status": "IMPLEMENTED_TESTED", "scope": "synthetic; no real-data calibration",
         "evidence": "tests/test_evaluation_v2.py"},
        {"id": "PZ-05", "requirement": "Error control has a defined family and valid inputs",
         "status": "IMPLEMENTED_TESTED", "scope": "synthetic family",
         "evidence": "tests/test_claim_grade_v1.py"},
        {"id": "PZ-06", "requirement": "Authorised literature and evidence discovery pathway",
         "status": "IMPLEMENTED_TESTED", "scope": "offline synthetic lane; live acquisition external",
         "evidence": "tests/test_discovery_lab.py; tests/test_measurement_plan_v2.py"},
        {"id": "PZ-07", "requirement": "Level A packet is consumable by a real execution path",
         "status": "IMPLEMENTED_TESTED", "scope": "signed synthetic packet; real approval external",
         "evidence": "tests/test_level_a_execution.py"},
    ]

    # C3 is a separate independent challenge set. It is reported here so the
    # closure record does not omit findings that were made after the 183.
    c3_status = {
        "C3-F01": ("IMPLEMENTED_TESTED", "status re-derives every ledger outcome from its hashed result"),
        "C3-F02": ("IMPLEMENTED_TESTED", "casefold uniqueness and the declared-id allowlist are enforced"),
        "C3-F03": ("IMPLEMENTED_TESTED", "relative-only spec and dataset paths; escape is refused"),
        "C3-F04": ("COVERED_BY_WP_TEST", "atomic create-once and link-refusing path checks; junction test is public"),
        "C3-F05": ("DEFERRED", "owner-assigned programme/hypothesis registry is not part of V1"),
        "C3-F06": ("EXTERNALLY_BLOCKED", "an owner-held signing key outside the checkout is required"),
        "C3-F07": ("IMPLEMENTED_TESTED", "AGENTS.md split to a short current rulebook with dated history"),
        "C3-F08": ("IMPLEMENTED_TESTED", "memory and retrieved text are rendered as data; injection test exists"),
    }
    c3 = []
    c3_path = AUDIT / "challenges" / "C3_findings.json"
    for item in json.loads(c3_path.read_text(encoding="utf-8"))["new_findings"]:
        status, basis = c3_status[item["id"]]
        c3.append({"id": item["id"], "title": item["title"],
                   "severity": item["severity"], "status": status,
                   "closure_basis": basis, "source": c3_path.name})
    c3_counts = {}
    for item in c3:
        c3_counts[item["status"]] = c3_counts.get(item["status"], 0) + 1

    counts = {}
    for item in findings:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    lines = [
        "# Finding closure register",
        "",
        "**Sources:** the frozen audit `reports/final_v1_audit` at `a9422d0`; "
        "143 specialist JSON records and 40 records from the S02, S03 and S05 "
        "Markdown reports. **183 original findings.**",
        "",
        "A finding is not closed because a work package exists. It is closed only "
        "at the status its acceptance evidence supports. `EXTERNALLY_BLOCKED` and "
        "`DEFERRED` remain open; no receipt, human record, signature or market "
        "claim is invented here.",
        "",
        "## Status counts",
        "",
        "| Status | Findings |",
        "| --- | ---: |",
    ]
    for key in sorted(counts):
        lines.append(f"| `{key}` | {counts[key]} |")
    lines += ["", f"**Total:** {len(findings)}", "",
              "## Per-finding closure", "",
              "| Finding | Severity | P | Title | V1 WP | Status | Closure basis |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for item in findings:
        title = item["title"].replace("|", "\\|")
        basis = item["closure_basis"].replace("|", "\\|")
        lines.append(f"| {item['id']} | {item['severity']} | {item['priority']} | "
                     f"{title} | {item['work_package']} | `{item['status']}` | {basis} |")
    lines += ["", "## Additional Phase Zero requirements", "",
              "| ID | Requirement | Status | Scope | Evidence |",
              "| --- | --- | --- | --- | --- |"]
    for item in pz:
        lines.append(f"| {item['id']} | {item['requirement']} | `{item['status']}` | "
                     f"{item['scope']} | {item['evidence']} |")
    lines += ["", "## Independent C3 challenge findings", "",
              "These eight findings were raised by the independent C3 challenge, "
              "not by the original 183-finding audit. They are listed separately "
              "and do not change the original total.", "",
              "| Finding | Severity | Title | Status | Closure basis |",
              "| --- | --- | --- | --- | --- |"]
    for item in c3:
        title = item["title"].replace("|", "\\|")
        basis = item["closure_basis"].replace("|", "\\|")
        lines.append(f"| {item['id']} | {item['severity']} | {title} | `{item['status']}` | {basis} |")
    lines += ["", "## Open external items", "",
              "- An owner-held anchor key outside the checkout (C3-F06); without it the run is `UNANCHORED` and not authentic.",
              "- Three live provider smoke receipts: owner credentials and spend approval (WP-12).",
              "- A real signed Level A packet and a real human M review (PZ-07; synthetic key is not approval).",
              "- A licensed LIVE panel and a real market forward record (WP-16, WP-18).",
              "- Subscription CLI billing and post-deprecation Gemini smoke (S02-F11, S02-F13, S02-F16).",
              "- Capacity inputs (volume and borrow) remain `UNKNOWN` (S08-F11).",
              "- A live consumer for the memory graph (S11-F09).",
              ""]
    (OUT / "FINDING_CLOSURE_REGISTER.md").write_text("\n".join(lines), encoding="utf-8")
    (OUT / "FINDING_CLOSURE_REGISTER.json").write_text(
        json.dumps({"schema": "FINDING_CLOSURE_REGISTER_V001", "original_findings": findings,
                    "phase_zero": pz, "challenge_findings": c3, "counts": counts,
                    "challenge_counts": c3_counts, "total": len(findings)},
                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(findings), "counts": counts}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

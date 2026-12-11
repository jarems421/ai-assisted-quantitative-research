"""Validate the final audit package.

Usage: python -s reports/final_v1_audit/tools/check_package.py
Exit 0 when every check passes.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = [
    "README.md",
    "EXECUTIVE_SUMMARY.md",
    "SYSTEM_AUDIT.md",
    "RESEARCH_SYNTHESIS.md",
    "FINDINGS_REGISTER.md",
    "SECURITY_AUDIT.md",
    "SCIENTIFIC_ASSESSMENT.md",
    "ARCHITECTURE_ASSESSMENT.md",
    "READINESS_REASSESSMENT.md",
    "SCOUT_FORGE_RESEARCH.md",
    "MODEL_STACK_COMPARISON.md",
    "RECOMMENDED_INTELLIGENCE_ARCHITECTURE.md",
    "PROVIDER_AND_JEV_SPECIFICATION.md",
    "INTELLIGENCE_EVALUATION_PROTOCOL.md",
    "FINAL_IMPLEMENTATION_SPECIFICATION.md",
    "INTERFACE_AND_SCHEMA_CONTRACTS.md",
    "WORKSTREAM_DEPENDENCIES.md",
    "VERIFICATION_AND_ACCEPTANCE_PLAN.md",
    "IMPLEMENTATION_ORDER.md",
    "OWNER_ACTION_PLAN.md",
    "DATA_ACQUISITION_PLAN.md",
    "PROVIDER_ACTIVATION_PLAN.md",
    "PILOT_10_EXPERIMENT_PROTOCOL.md",
    "CAMPAIGN_100_EXPERIMENT_PROTOCOL.md",
    "challenges/CHALLENGE_RESOLUTION.md",
    "freebuff_handoff/README.md",
    "freebuff_handoff/COORDINATION_AND_GIT.md",
    "freebuff_handoff/TRACKING_REGISTER.md",
    "freebuff_handoff/ACCEPTANCE_CHECKLIST.md",
    "freebuff_handoff/W0_CONTRACTS.md",
    "freebuff_handoff/A_PROGRAMME.md",
    "freebuff_handoff/B_SCOUT_MEMORY.md",
    "freebuff_handoff/C_PROVIDERS_JEV.md",
    "freebuff_handoff/D_INFERENCE_ML.md",
    "freebuff_handoff/E_PORTFOLIO_SELECTION.md",
    "freebuff_handoff/F_BATTLE.md",
    "freebuff_handoff/G_VERIFICATION_FRONTDOOR.md",
    "freebuff_handoff/H_SECURITY.md",
    "freebuff_handoff/I_INTEGRATION.md",
]

SPECIALISTS = [
    "S01A_scout_generation_architecture",
    "S01B_model_stack_evaluation",
    "S02_provider_infrastructure",
    "S03_quarry_source_acquisition",
    "S04_discovery_measurement_anvil",
    "S05_pit_data_access",
    "S06_crucible_inference",
    "S07_whetstone_ml",
    "S08_temper_portfolio",
    "S09_selection_confirmation",
    "S10_battle_prospective",
    "S11_jev_armoury_graph",
    "S12_orchestration",
    "S13_security_adversarial",
    "S14_repro_testing",
    "S15_architecture_usability",
]

DOCS = [name for name in REQUIRED if name.endswith(".md")]


def consistency(problems: list[str]) -> None:
    spec = (ROOT / "FINAL_IMPLEMENTATION_SPECIFICATION.md").read_text(encoding="utf-8")
    register = (ROOT / "FINDINGS_REGISTER.md").read_text(encoding="utf-8")
    summary = (ROOT / "EXECUTIVE_SUMMARY.md").read_text(encoding="utf-8")
    tracking = (ROOT / "freebuff_handoff/TRACKING_REGISTER.md").read_text(encoding="utf-8")
    handover = (ROOT / "freebuff_handoff/README.md").read_text(encoding="utf-8")

    wp_count = len(re.findall(r"^\| WP-\d{2} \|", spec, re.MULTILINE))
    if wp_count != 25:
        problems.append(f"spec has {wp_count} work packages, expected 25")
    if "183 finding records" not in register:
        problems.append("register does not state 183 finding records")
    if "Twenty-five work packages" not in summary:
        problems.append("executive summary does not state 25 work packages")
    if "21.6 engineer-weeks" not in summary:
        problems.append("executive summary does not state the 21.6-week estimate")
    for stale in ("20.1% at 24", "24 work packages", "24 WPs", "188 finding"):
        for path in (ROOT / "README.md", ROOT / "EXECUTIVE_SUMMARY.md", ROOT / "FINDINGS_REGISTER.md"):
            if stale in path.read_text(encoding="utf-8"):
                problems.append(f"stale text '{stale}' in {path.name}")

    owners = dict(re.findall(r"^\| (WP-\d{2}) \|.*?\| ([A-Z]) \|", tracking, re.MULTILINE))
    expected = {"WP-03": "A", "WP-04": "I", "WP-11": "C", "WP-12": "I", "WP-24": "I"}
    for wp, owner in expected.items():
        if owners.get(wp) != owner:
            problems.append(f"owner mismatch for {wp}: {owners.get(wp)} != {owner}")
    if "| 1 | `C_PROVIDERS_JEV.md` | WP-09, WP-10 |" not in handover:
        problems.append("handover starts WP-11 in wave 1")
    if "WP-11 starts only after" not in (ROOT / "freebuff_handoff/C_PROVIDERS_JEV.md").read_text(encoding="utf-8"):
        problems.append("provider prompt does not gate WP-11 on WP-08")

    b_prompt = (ROOT / "freebuff_handoff/B_SCOUT_MEMORY.md").read_text(encoding="utf-8")
    if "WP-05 handoff validation" not in b_prompt or "cut after A, C(WP-09/10) and E2" not in b_prompt:
        problems.append("B prompt does not own WP-05 or start after E2")
    d_prompt = (ROOT / "freebuff_handoff/D_INFERENCE_ML.md").read_text(encoding="utf-8")
    if "20.1% of the time at 24" in d_prompt:
        problems.append("D prompt keeps the unreproducible 20.1% headline")
    deps = (ROOT / "WORKSTREAM_DEPENDENCIES.md").read_text(encoding="utf-8")
    if "A, then H, then E, then B, then I" not in deps:
        problems.append("campaign.py ownership is not a single ordered chain")
    if "G, then I" not in deps:
        problems.append("intelligence_v1/__main__.py has no ordered owner")
    priorities = dict(re.findall(r"^\| (WP-\d{2}) \|.*?\| [A-Z] \| (P\d) \|", tracking, re.MULTILINE))
    for wp in ("WP-19", "WP-20", "WP-22"):
        if priorities.get(wp) != "P0":
            problems.append(f"pilot priority mismatch for {wp}: {priorities.get(wp)} != P0")
    readiness = (ROOT / "READINESS_REASSESSMENT.md").read_text(encoding="utf-8")
    if "Every P0 work package" not in readiness:
        problems.append("pilot gate does not use the P0 set")
    if "$900–$1,800" not in summary:
        problems.append("executive summary cost range is not $900-$1,800")
    s08 = (ROOT / "specialists/S08_temper_portfolio.md").read_text(encoding="utf-8")
    if len(s08.split()) < 3500:
        problems.append(f"S08 report has {len(s08.split())} words, expected at least 3500")


def main() -> int:
    problems: list[str] = []

    for name in REQUIRED:
        if not (ROOT / name).is_file():
            problems.append(f"missing required file: {name}")

    for name in SPECIALISTS:
        if not (ROOT / "specialists" / f"{name}.md").is_file():
            problems.append(f"missing specialist report: {name}.md")

    consistency(problems)

    for path in sorted(ROOT.rglob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as error:  # noqa: BLE001
            problems.append(f"invalid json: {path.relative_to(ROOT)}: {error}")

    ref_pattern = re.compile(r"`([^`\n]+\.(?:md|json))`")
    for name in DOCS:
        text = (ROOT / name).read_text(encoding="utf-8")
        for ref in ref_pattern.findall(text):
            if "<ID>" in ref:
                continue
            if not ref.startswith(("specialists/", "challenges/", "freebuff_handoff/", "process/")):
                continue
            candidates = [ROOT / ref, (ROOT / name).parent / ref]
            if not any(candidate.exists() for candidate in candidates):
                problems.append(f"unresolved reference in {name}: {ref}")

    for path in ROOT.rglob("*"):
        if path.suffix not in {".md", ".py", ".json"}:
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "final_audit_2026-12-10" in text:
            problems.append(f"stale path in {path.relative_to(ROOT)}")
        for marker in ("TODO", "FIXME", "lorem ipsum"):
            if marker.lower() in text.lower():
                problems.append(f"placeholder {marker} in {path.relative_to(ROOT)}")

    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        return 1

    print(f"OK: {len(REQUIRED)} required files, {len(SPECIALISTS)} specialist reports, "
          f"{len(list(ROOT.rglob('*.json')))} json files, local references resolved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

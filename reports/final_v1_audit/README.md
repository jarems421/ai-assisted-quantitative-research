# Research OS — Final Independent Research-Led Audit and V1 Implementation Specification

**Audited commit:** `a9422d0b6e55dfe3fcd302d94da828923a8c18e1` (merge of PR #50, `main`).
**Audit branch:** `audit/final-v1-specification`.
**Date:** 2026-12-10.
**Status:** complete audit package. **No production code, test, schema or official record was changed. No live provider, dataset, credential or human record was used.**

## 1. What this package is

This is the audit and engineering specification for the final V1 programme. It answers one question: **which remaining limitations are genuinely external, and which are internal defects that the repository can fix now?**

The answer is uncomfortable. The control spine is strong: the Lab conductor, the hash-chained ledger, the dataset builder, the CSCV implementation and the Battle freeze are carefully built. But the connections between the scientific stages are not yet real, and several official readiness claims do not survive inspection.

The audit found:

- The Scout measurement plan never reaches the Lab campaign. A caller-supplied spec triple can be applied to every card, and a card naming a stopped source can still be `READY_FOR_LAB`.
- The provider layer has no vendor transport. One authorisation cannot serve generation and criticism. A retry loop can dispatch three calls against one reservation, and the returned model is never checked.
- The rank-IC HAC test rejects a true null 16.1% of the time at 24 periods at the calibration test's lag 8 (20.1% at a longer lag), and 9.6% at 250, not the recorded 7%. The 24-period floor is the worst-calibrated point.
- Confirmation uses the ledger count and the null-estimator approximation, not the selection accounting. The record omits the basis, and `status` still reports `VERIFIED`. No programme registry prevents a second campaign from reusing the same confirmation panel.
- Battle freezes a strategy from a stage result whose hash it trusts but never re-derives. Two concurrent writers can corrupt the ledger.
- Campaign memory records a confirmed result as a failure and a single association as a closed mechanism.
- `campaign.status` verifies the ledger count, not its outcomes. A writer can flip a stage outcome, recompute the chain, and still get `VERIFIED`.

After reassessment, **0 of 18 readiness criteria are PASS**: 17 are PARTIAL and 1 is EXTERNALLY BLOCKED. This is not a judgement that nothing works. It is a judgement that every criterion that was marked PASS has at least one confirmed defect on the path that the criterion claims to protect.

## 2. How to read the package

**Start here.**

| Order | Document | What it gives you |
| --- | --- | --- |
| 1 | `EXECUTIVE_SUMMARY.md` | The result in eight pages: findings, decisions, programme, cost, external residue. |
| 2 | `READINESS_REASSESSMENT.md` | All 18 criteria, separated into engineering, mathematics, synthetic evidence and external dependency. |
| 3 | `FINDINGS_REGISTER.md` | The material findings, dispositions, work packages and priorities. |
| 4 | `FINAL_IMPLEMENTATION_SPECIFICATION.md` | The 25 work packages that the engineering agents will execute. |
| 5 | `freebuff_handoff/README.md` | The prompts and the order in which to give them to the engineering agents. |

**Domain documents.**

| Document | Purpose |
| --- | --- |
| `SYSTEM_AUDIT.md` | The architecture as built, the actual lifecycle trace, the breaks, and the cross-component failures. |
| `RESEARCH_SYNTHESIS.md` | The literature and the evidence classes behind the recommendations. |
| `SCIENTIFIC_ASSESSMENT.md` | Inference, multiple testing, confirmation, prospective validation and what may be claimed. |
| `SECURITY_AUDIT.md` | Threat model, trust boundaries, confirmed vulnerabilities, severity and proportionality. |
| `ARCHITECTURE_ASSESSMENT.md` | Whether the architecture is necessary, coherent and operable, and what to consolidate or archive. |
| `SCOUT_FORGE_RESEARCH.md` | The hypothesis-generation research, alternatives and the recommended design. |
| `MODEL_STACK_COMPARISON.md` | Verified model facts, cost arithmetic, role allocation and the provisional stack. |
| `RECOMMENDED_INTELLIGENCE_ARCHITECTURE.md` | The Scout, memory and Jev design in implementable detail. |
| `PROVIDER_AND_JEV_SPECIFICATION.md` | The provider set, routing, budgets, identity checks, replay and the Jev advisory path. |
| `INTELLIGENCE_EVALUATION_PROTOCOL.md` | The controlled study that must choose the model stack and the memory effect. |

**Engineering and handover.**

| Document | Purpose |
| --- | --- |
| `INTERFACE_AND_SCHEMA_CONTRACTS.md` | Versioned schemas, field rules and refusal codes. |
| `WORKSTREAM_DEPENDENCIES.md` | Which workstream owns which file, and which must finish first. |
| `VERIFICATION_AND_ACCEPTANCE_PLAN.md` | The calibration, synthetic rehearsals, clean-checkout reproduction and CI acceptance. |
| `IMPLEMENTATION_ORDER.md` | The wave plan, effort and the stop/go gates. |
| `freebuff_handoff/` | One standalone prompt per engineering workstream, the integration prompt, Git discipline, the tracking register and the acceptance checklist. |
| `OWNER_ACTION_PLAN.md` | The decisions and external acts that only the owner can take. |
| `DATA_ACQUISITION_PLAN.md` | Realistic data routes, fields, licences and the exact first steps. |
| `PROVIDER_ACTIVATION_PLAN.md` | Credentials, model identifiers, budgets, smoke tests and verification. |
| `PILOT_10_EXPERIMENT_PROTOCOL.md` | The first real research programme, preregistered. |
| `CAMPAIGN_100_EXPERIMENT_PROTOCOL.md` | The campaign that follows, with programme-level error control. |

**Evidence base.**

- `specialists/`: 16 specialist reports and 13 JSON digests.
- `challenges/`: three independent challenge reports and the principal's resolution.
- `process/`: the shared brief and the assignments, retained so a later session can resume without repeating the work.
- `tools/digest_stats.py`: prints every digest's summary, counts and IDs.

## 3. Method

The audit ran 15 specialist workstreams and 3 independent challengers. The specialists read the code, ran targeted diagnostics in temporary directories, reproduced numbers with Monte Carlo or independent reference implementations, and researched primary sources. The challengers re-ran the highest-risk claims with different seeds or probes and attacked the recommended architecture. The principal reconciled disagreements, made the architectural decisions, and wrote this specification.

Every factual claim in a specialist report carries one label: `VERIFIED-CODE`, `VERIFIED-RUN`, `RECORDED`, `REPORTED`, `PROPOSED` or `UNVERIFIED`. Every research claim carries a class: `ESTABLISHED-THEORY`, `EMPIRICAL`, `SYNTHETIC`, `ENGINEERING-JUDGEMENT` or `UNVERIFIED-HYPOTHESIS`.

The principal did not accept agent consensus as evidence. Where the challengers refuted or re-graded a specialist, the resolution is in `challenges/CHALLENGE_RESOLUTION.md` and the finding carries the corrected severity.

## 4. What was and was not checked

**Checked.** Repository state and history; the lifecycle end to end; provider and Jev code; Scout prompts, cards and handoffs; the statistical estimators and calibration; Whetstone leakage; Temper accounting against an independent reference; DSR and PBO; the confirmation path; Battle scoring and monitoring; memory consumers; path handling, secrets patterns, CI and dependencies; test inventory and guarded execution; clean-clone reproduction.

**Not checked.** No live model call, no provider endpoint, no CLI dispatch, no credential store, no vendor dataset, no web retrieval of research sources, no human rating, no real experiment, no prospective observation. No full guarded suite was run in this audit; the latest recorded green CI on the audited commit is accepted as `RECORDED`, not re-established.

**Important.** This package does not resolve any deficiency. It specifies the work that resolves it. A green test after implementation is evidence that the code does what the test says, not that a financial mechanism is real.

## 5. Reproduce the digest checks

```bash
python -s reports/final_v1_audit/tools/digest_stats.py
python -s -c "import json,glob; [json.load(open(p, encoding='utf-8')) for p in glob.glob('reports/final_v1_audit/specialists/*_findings.json')]"
```

The second command must exit 0. It checks that every digest is valid JSON.

## 6. Boundaries

- Nothing in this package authorises a trade, an order, capital, a provider call, a data purchase, a licence acceptance or a human review.
- `authorises` is empty in every record that the implementation will write.
- The audit branch is not merged into `main`.
- The official records that this audit finds to be false are named in `FINDINGS_REGISTER.md` and `READINESS_REASSESSMENT.md`. They are **not edited here**. The implementation programme corrects them as an explicit work package, with the evidence attached.

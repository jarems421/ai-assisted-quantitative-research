# Final independent audit: shared specialist brief

**2026-12-10. Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1` (`main`, merge of PR #50). Read-only research and audit. No production change.**

This brief is mandatory reading for every specialist in the final V1 audit. It fixes the rules, the evidence labels, the formats and the ownership boundaries so that sixteen specialists do not repeat each other's exploration. The principal investigator reconciles all specialist output into one findings register, one readiness reassessment and one implementation specification for a separate team of implementation agents ("Freebuff").

## 1. The assignment in one paragraph

Research OS is an offline quantitative research operating system: objective → Scout hypothesis generation → Lab campaign (Crucible association, Whetstone walk-forward prediction, Temper cost-aware portfolio) → selection accounting (trial ledger, grouped PBO, deflated Sharpe) → one independent confirmation → Jev interpretation → Armoury memory → bounded adaptation → Battle prospective validation. It must never authorise trading, orders or capital. The owner wants the platform brought to a state where every remaining limitation is genuinely external (real data, licences, authorised live model calls, human adjudication, real experiments, prospective observations). You are an independent researcher and auditor. **You do not implement.** You find what is wrong, missing, unjustified or over-built, research the alternatives, and specify precisely what should be built, so that an implementation agent can execute it without repeating your research or inventing a design decision.

Do not assume earlier agents were right. Previous research (below) is a foundation, not an authority. Challenge readiness labels, including PASS labels.

## 2. Repository facts already established by the principal

- Local `main` was fast-forwarded to `origin/main` = `a9422d0` (37 commits pulled). The working tree equals `origin/main`. The audit runs on branch `audit/final-v1-specification`, which equals `main` except for this report folder.
- Platform: Windows 11, Python 3.13.15, Git Bash and PowerShell. **Always run Python as `python -s`** (a user-site `glcontext` breaks the offline guard otherwise).
- Both CI workflows on `a9422d0` succeeded: `Offline verification` run 48643359673 (23m57s) and `Public synthetic checks` run 48643359674 (10m41s). `gh` is authenticated read-only for inspection (`gh run view <id>`); never trigger, re-run or cancel a workflow.
- Packages and size (lines): `intelligence_v1` 4,513; `lab_v1` 7,189; `crucible_v1` 1,374; `whetstone_v1` 1,086; `temper_v1` 1,017; `battle_v1` 2,826; `armoury_v1` 237; `graph` 7,567; `quarry_v1` 841; `source_v1` 1,400; `source_custody_v1` 230; `source_search_v1` 466; `discovery` 1,997; `study_readiness_v1` 746; `search_v1` 347; `pipeline_v1` 463; `loop_v1` 877; `jev_navigation_v1` 675; `jev_navigation_integration_v1` 642; `artifact_v1` 82; `operator` 2,496; `campaign_v1` 528; `campaign_connected_v1` 402; `campaign_evidence_v1` 417; `opportunity_scout` 11,262 (74 files). 413 Python files in `src`, 146 in `tests`, 299 Markdown files in `docs`.
- `requirements-offline-ci.txt` pins numpy 2.2.6, scipy 1.15.3, statsmodels 0.14.6, scikit-learn 1.9.1, jsonschema 4.26.0, pyarrow 20.0.0, duckdb 1.3.2, nexustrade 1.42.0 and others. `requirements.txt` pins only `tzdata`.
- `docs/INDEX.md` is generated from `docs/**/*.md` only. This report folder is under `reports/` and needs no index rebuild.
- Untracked, unignored local files exist in the owner's checkout (`.mcp.json`, `.vscode/`, `.claude/worktrees/`, `check_catalog.py`, `.reconcile_inventory.py`). They are not part of the audited commit. **Do not open them.**
- Claude model identifiers supplied by the runtime environment (treat as a fact to cross-check, not as pricing evidence): Fable 5.1 `claude-fable-5-1`, Opus 5.5 `claude-opus-5-5`, Sonnet 5.5 `claude-sonnet-5-5`, Haiku 5.5 `claude-haiku-5-5`. Everything else about models (GPT-6.2, Gemini 4 Argon, prices, context limits, reasoning settings) must be verified from official provider documentation with access dates.

## 3. Hard constraints (non-negotiable)

1. **Write only your own report files**: `reports/final_v1_audit/specialists/<ID>_<slug>.md` and `reports/final_v1_audit/specialists/<ID>_findings.json`. Nothing else in the repository may be created, edited, moved or deleted. No `git add/commit/checkout/stash/reset/branch/push`. Read-only git (`log`, `show`, `diff`, `blame`, `grep`) is fine.
2. **Diagnostics go in your scratch directory only**: `C:\Users\runni\AppData\Local\Temp\claude\c--Users-runni-quant\56f52e0b-e366-4dfb-a533-398f689b47ea\scratchpad\<ID>\` (Git Bash: `/c/Users/runni/AppData/Local/Temp/claude/c--Users-runni-quant/56f52e0b-e366-4dfb-a533-398f689b47ea/scratchpad/<ID>/`). Any command that writes output (demos, `--out`) must point there. Temporary diagnostic code is never production code; describe it in your appendix and keep it in scratch.
3. **No model or provider calls.** Never run `claude`, `codex`, `gemini`, `agy`, or any command that can dispatch to a model provider or retrieve a source: e.g. `opportunity_scout.scan_v001 scan`, `automation_v001 run`, `exploratory_v001 run`, `source_v1 run`, `operator run|continue`, any `post_generation` provider path. Reading their code is the job; executing a dispatch is forbidden.
4. **No credentials.** Never read `.env*`, `%LOCALAPPDATA%\ResearchOS\`, `~/.codex`, `~/.claude`, `~/.gemini`, `~/.config/gcloud`, keyrings, `.mcp.json` or any token store. Never print, copy or summarise a secret value. If a pattern scan matches a possible secret in tracked content or history, record only the file, line/commit and the pattern label, and flag it in your final message.
5. **No data acquisition.** Do not fetch SEC, vendor, exchange or any research dataset. Web access is for documentation, papers, advisories and official pricing pages only. Treat every downloaded file as untrusted: keep it in its own empty subdirectory of your scratch folder, never execute anything from it, and run any Python that reads it with `python -s -I`.
6. **No expensive full suites.** Do not run `python -m unittest discover`, full `src.research.offline_checks`, full `tools/guarded_shards.py`, `src.research.public_checks`, or the 50/100-experiment demos. (Only S14 may run the guarded acceptance once; see its assignment.) Targeted single modules are fine: `python -s -m unittest tests.test_<module> -v`. Small demos (`--experiments 10` or fewer) are fine when they establish a finding, with `--out` in scratch.
7. **Never author or draft owner or human records** (owner reviews, M/H decisions, study packets, scope or stop attestations, ratings, crosswalks, approvals). Recommending the *workflow* that collects them is in scope; filling them is not.
8. **Do not fabricate.** No invented papers, numbers, benchmark scores, model capabilities or prices. If you cannot verify something, say `UNVERIFIED` and say what would verify it.
9. **Budget your context.** Read code with targeted ranges and grep. Read the numbered prior-research chapters, not the 278 KB consolidated review or the PDF. Do not re-audit another specialist's scope (see §8); note cross-component issues for the principal instead.

### 3.1 Economy rules (added after the first launch exhausted the session budget)

- Your assignment is your section of `reports/final_v1_audit/process/SPECIALIST_ASSIGNMENTS.md`. Read only that section and this brief before starting.
- Report body 3,500–7,000 words (S01A up to 9,000). No padding, no restating of the brief, no long code quotations: cite `path:line`.
- At most about 15 web searches/fetches; prefer primary sources you can cite precisely. Do not open PDFs over ~40 pages in full; read abstracts and the relevant section.
- Read code with targeted ranges and grep; do not read whole large files when a function suffices. Read prior-research chapters once.
- Monte Carlo or demo runs: at most ~10 minutes each and ~25 minutes in total, single process.
- Write the JSON digest as you go, so a premature stop still leaves usable output; write the Markdown report before polishing.

## 4. Evidence and research labels

Every factual statement in a finding carries one evidence label:

| Label | Meaning |
| --- | --- |
| `VERIFIED-CODE` | You read the code; cite `path:line` and function. |
| `VERIFIED-RUN` | You executed a diagnostic; give the command and the relevant output. |
| `RECORDED` | A repository record states it; you did not re-check it. |
| `REPORTED` | An external source states it; cite it. |
| `PROPOSED` | Your recommendation; nothing implements it. |
| `UNVERIFIED` | Plausible but not checked; say what would check it. |

Every research claim also carries a class: `ESTABLISHED-THEORY`, `EMPIRICAL` (peer-reviewed or credible working-paper evidence), `SYNTHETIC` (simulation, including yours), `ENGINEERING-JUDGEMENT`, or `UNVERIFIED-HYPOTHESIS`. When sources conflict, say why and whether the difference matters for Research OS. For any reported improvement (e.g. an agentic-discovery paper), ask whether it comes from better reasoning, more calls, larger budgets, more iterations, better evidence, stronger selection, contamination, leakage, unfair comparison or publication bias.

## 5. Severity, confidence, priority, disposition

**Severity**

- `CRITICAL`: can make the system label a false or unsupported scientific result as eligible/confirmed without a visible warning; permits unauthorised spend, provider dispatch, order or credential exposure; or permits silent tampering with selection, confirmation or prospective evidence.
- `HIGH`: materially biases a statistic or decision, breaks a pathway V1 requires (e.g. a provider path that cannot work live), or is a realistic security weakness. Must be fixed before the 10-experiment pilot or the first provider smoke test.
- `MEDIUM`: bounded correctness, robustness, usability or efficiency issue, or one needing unusual conditions. Fix before the 100-experiment campaign.
- `LOW`: hygiene, minor inefficiency, documentation drift.
- `INFO`: observation or positive confirmation; no change.

**Confidence**: `CONFIRMED` (reproduced by a diagnostic, or unambiguous from cited code), `PLAUSIBLE` (strong code-based reasoning, not reproduced), `THEORETICAL` (possible under stated assumptions; no concrete path shown).

**Priority**: `P0` before any real-data pilot or provider smoke test; `P1` before the 100-experiment campaign; `P2` after the pilot; `P3` later or speculative.

**Disposition** (one per finding): `KEEP`, `OPTIMISE`, `EXTEND`, `REPLACE`, `CONSOLIDATE`, `REMOVE`, `DEFER`, `EXPERIMENTALLY_COMPARE`, `EXTERNALLY_BLOCKED`. Prefer the smallest change that removes the defect. A recommendation that adds complexity must say what decision it changes in the first 100 experiments; if none, it is `DEFER`.

## 6. Report structure (Markdown)

`reports/final_v1_audit/specialists/<ID>_<slug>.md`, in this order:

0. **Summary** (≤ 300 words): verdict, top findings, single most important recommendation.
1. **Purpose, current implementation, consumers**: what the component is for, what the code actually does, who consumes its output. Verified, concise.
2. **Prior research and its implementation**: a table of each relevant earlier recommendation (cite the chapter/item ID), whether it was implemented, whether the implementation is faithful, and your challenge where you disagree.
3. **Independent research**: per question, the sources (full citation, date, URL where public), what they establish, their class, their limits, the alternatives compared, and the implication for Research OS.
4. **Findings**: one block per finding `<ID>-Fnn` with: title; severity; confidence; priority; component; locations (`path:line` + function); current behaviour; evidence (with labels and any reproduction command and output); root cause; references; alternatives considered; recommended solution; expected benefit; scientific risks of the fix; effort (S ≤ 1 day, M ≤ 3 days, L ≤ 2 weeks, XL > 2 weeks of one engineer); dependencies; verification method (the exact test that would fail before and pass after); disposition; readiness criteria affected.
5. **Readiness criteria assessment**: for each criterion assigned to you (§8), separate engineering capability, internal mathematical verification, synthetic operational evidence and external empirical evidence; give the actual status (`PASS`, `PARTIAL`, `FAIL`, `EXTERNALLY_BLOCKED`), the internally resolvable deficiencies, the required changes, the internal acceptance evidence and the legitimate closure conditions. Do not manufacture a PASS.
6. **Proposed work packages** `<ID>-WPnn`: objective; findings resolved; research justification; exact files/modules; architecture change; input/output contracts; schema changes (with versioned names; never rewrite a frozen artifact in place); algorithms and mathematical definitions (formulas written out); error and refusal behaviour; security requirements; compatibility and migration; downstream consumers; dependencies; required tests (named, with what each asserts, including negative controls); acceptance criteria (objective, checkable); explicit non-goals. Make the design decision and justify it. Where a decision genuinely depends on unavailable empirical evidence, give the provisional implementation, the alternatives, and the evaluation that will choose between them.
7. **External dependencies**: what cannot be closed internally, and exactly what external act closes it.
8. **Preserve**: strengths that the implementation team must not break.
9. **Cross-component notes for the principal**: issues you noticed outside your scope, and any conflict between your recommendation and another component's design.
- **Appendix A**: diagnostics performed (commands, scratch script paths, outputs).
- **Appendix B**: references (full citation, publication date, URL, access date).

Depth over padding. Typical length 5,000–10,000 words; S01A and S01B may go to 14,000. Write formulas explicitly. Cite line numbers.

## 7. Structured digest (JSON)

`reports/final_v1_audit/specialists/<ID>_findings.json`, strict UTF-8 JSON, no comments, keys exactly:

```json
{
  "specialist": "S06",
  "title": "Crucible and statistical inference",
  "commit": "a9422d0b6e55dfe3fcd302d94da828923a8c18e1",
  "summary": "<= 120 words",
  "findings": [
    {
      "id": "S06-F01",
      "title": "<= 15 words",
      "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
      "confidence": "CONFIRMED|PLAUSIBLE|THEORETICAL",
      "priority": "P0|P1|P2|P3",
      "category": "security|scientific-integrity|correctness|operational-completeness|generation-quality|research-intelligence|research-effectiveness|maintainability|efficiency",
      "component": "short name",
      "locations": ["src/research/x/y.py:120 function_name"],
      "current_behaviour": "<= 60 words",
      "evidence": "<= 80 words, with labels",
      "root_cause": "<= 40 words",
      "recommendation": "<= 80 words",
      "alternatives": ["<= 25 words each"],
      "references": ["short citation"],
      "expected_benefit": "<= 30 words",
      "scientific_risks": "<= 30 words",
      "effort": "S|M|L|XL",
      "dependencies": ["other finding or WP ids"],
      "verification": "<= 40 words",
      "disposition": "KEEP|OPTIMISE|EXTEND|REPLACE|CONSOLIDATE|REMOVE|DEFER|EXPERIMENTALLY_COMPARE|EXTERNALLY_BLOCKED",
      "readiness_criteria": ["R-09"],
      "work_package": "S06-WP01"
    }
  ],
  "work_packages": [
    {
      "id": "S06-WP01",
      "title": "<= 12 words",
      "objective": "<= 50 words",
      "resolves": ["S06-F01"],
      "files": ["src/research/..."],
      "design_summary": "<= 150 words; full design in the Markdown report section 6",
      "tests": ["test name: what it asserts"],
      "acceptance": ["objective criterion"],
      "non_goals": ["..."],
      "depends_on": ["other WP ids, including other specialists' if known"],
      "effort": "S|M|L|XL",
      "priority": "P0|P1|P2|P3"
    }
  ],
  "readiness": [
    {
      "criterion": "R-09",
      "status": "PASS|PARTIAL|FAIL|EXTERNALLY_BLOCKED",
      "engineering": "<= 40 words",
      "internal_math": "<= 40 words",
      "synthetic_ops": "<= 40 words",
      "external": "<= 40 words",
      "internally_resolvable": "<= 60 words",
      "closure_conditions": "<= 60 words"
    }
  ],
  "external_dependencies": ["<= 40 words each"],
  "preserve": ["<= 30 words each"],
  "cross_component": ["<= 50 words each, naming the other specialist"]
}
```

Validate it before finishing: `python -s -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" <file>`.

## 8. Roster and ownership (do not audit another owner's scope; cross-reference it)

| ID | Specialist | Primary scope | Readiness criteria |
| --- | --- | --- | --- |
| S01A | Scout and Forge: generation architecture | `intelligence_v1/operational.py`, `lab_v1/scout.py`, generation lanes (`DIRECT_LLM`, `FORGE_CONTROL`, `FORGE_MEASURE`, `FORGE_M`, `FORGE_M_CRITIQUE`), critics, refinement, duplicates, diversity, measurement awareness, the Scout→Lab handoff contract, `opportunity_scout/` prompts, schema, critic and exploratory runner as historical context | R-10 |
| S01B | Scout and Forge: model stack and intelligence evaluation | Frontier-model suitability by research role, economical vs high-compute stacks, `intelligence_v1/comparison.py`, `evaluation.py`, the blinded human evaluation design, Objective B of the experimental programme | R-17 |
| S02 | Model infrastructure and providers | `intelligence_v1/providers.py`, `provider_transport.py`, provider use in `operational.py`, `jev.py`, `consumers.py`; `opportunity_scout/automation_v001`, `exploratory_v001`, `claude_subscription.py`, provider adapters; exact model identifiers, pricing, limits, reasoning settings, structured outputs, terms; Jev live dispatch; provider activation specification | (R-10/R-17 provider aspects) |
| S03 | Quarry and source acquisition | `quarry_v1/`, `source_v1/`, `source_custody_v1/`, `source_search_v1/`, `operator/` source steps, Source Discovery docs | — |
| S04 | Discovery Lab, Measurement Gate M, Anvil | `discovery/`, `study_readiness_v1/` (incl. `tiers.py`), `lab_v1/investigation.py`, `evidence_plan.py`, `handoff.py`, Level A routing, `docs/strategy/measurement_gate_m.md` | R-16 |
| S05 | Point-in-time data infrastructure; external data access research | `lab_v1/pit.py`, `quality.py`, `eligibility.py`, `dataset.py`, `evidence_demo.py`, `quarry_v1/dataset_custody.py`; `docs/data_access_v002.md`; realistic data-access routes for the owner | R-01, R-02, R-03 |
| S06 | Crucible and statistical inference | `crucible_v1/`, `whetstone_v1/inference.py`, inference parts of `lab_v1/accounting.py`, `tests/test_inference_calibration_v1.py`; HAC/bootstrap calibration | R-09 |
| S07 | Whetstone and machine learning | `whetstone_v1/` (engine, tuning, evaluation, models), the Whetstone→Temper handoff in `lab_v1/driver.py` | R-08 |
| S08 | Temper and portfolio research | `temper_v1/engine.py` (construction, DRIFT, turnover, costs, borrow, benchmark, performance), Temper parts of `driver.py` | — |
| S09 | Selection, DSR, PBO, confirmation; Objective A statistical programme | `temper_v1/pbo.py`, DSR in `temper_v1/engine.py`, `lab_v1/campaign.py` (`_build_pbo`, `_pbo_screen`, accounting), `driver.py` confirmation path, `accounting.py`, `ledger.py`, `tools/campaign_diagnostics.py`; statistical design of the 10- and 100-experiment programmes | R-04, R-05, R-06, R-07 |
| S10 | Battle and prospective validation | `battle_v1/`, `lab_v1/battle_bridge.py`, `battle_lifecycle.py` | R-18 |
| S11 | Jev, Armoury and Graph | `intelligence_v1/jev.py`, `consumers.py`, `knowledge.py`, `taxonomy.py`, `lab_v1/memory.py`, `armoury_v1/`, `graph/`, `jev_navigation_v1/`, `jev_navigation_integration_v1/` | R-11 |
| S12 | Search, Lab and adaptive orchestration | `lab_v1/campaign.py` (overall flow), `driver.py`, `policy.py`, `consumer.py`, `intelligence_v1/adaptation.py`, `lifecycle.py`; legacy `search_v1/`, `pipeline_v1/`, `loop_v1/`, `operator/`, `campaign_v1/`, `campaign_connected_v1/`, `campaign_evidence_v1/` | R-12, R-14 |
| S13 | Security and adversarial assessment | Whole repository and history; all trust boundaries; supply chain and CI | — (security) |
| S14 | Reproducibility, testing, performance | `lab_v1/repro.py`, `ops.py`, `src/research/offline_checks.py`, `tools/`, `tests/offline_inventory.json`, CI workflows, test effectiveness | R-13 |
| S15 | Product architecture and usability | Whole-system shape, entry points, duplication, documentation load, owner workflow | R-15 |

## 9. Prior research to reuse first

Read the chapters relevant to you before any external search:

- `reports/research_review_2026-12-09/`: `01_scout_hypothesis_generation.md` (S01A, S01B, S02), `02_jev_armoury_memory.md` (S11), `03_statistics_machine_learning.md` (S06, S07), `04_portfolio_orchestration.md` (S08, S09, S10, S12), `05_evidence_acquisition.md` (S03, S04, S05), `06_architecture_usability.md` (S14, S15), `12_research_quality_benchmarks.md` (S01B, S11), `13_initial_campaign_readiness.md` (S05, S09, S15); everyone: `09_disposition_register.md`, `10_target_architecture.md`, `11_optimisation_backlog.md` (skim the parts that touch your scope).
- `reports/implementation_v001/`: `HANDOVER_OPUS55.md` (everyone; its §5 lists the highest-value review questions and §6 the known open findings), `READINESS.md` (everyone), `SCIENTIFIC_COMPLETION_V001.md` (S06–S09), `INTELLIGENCE_LAYER_V001.md` and `INTELLIGENCE_LOOP_COMPLETION.md` (S01A, S01B, S02, S11), `INTEGRATION_ACCEPTANCE_2026-12-10.md`, `INTEGRATION_VERIFICATION.md`, `VERIFICATION.md`, `LOOP_REGRESSION_AUDIT.md` (S12, S14), `RECONCILED_BACKLOG.md` (everyone, briefly).
- `reports/completion_evidence_operations_v001.md` (S04, S05, S14, S15); `reports/battle_v002/COMPLETION_V001.md` (S10).
- `docs/research_lifecycle_v001.md` (everyone: the canonical architecture), `AGENTS.md` sections dated 2026-12-09/10 (everyone), `docs/verification_performance_v001.md` and `_v002.md` (S14), `docs/pilot_10_experiment_v001.md` (S05, S09, S15), `docs/data_access_v002.md` (S05), `docs/open_source_landscape_v001.md` (S01A, S12).

The prior programme concluded that Research OS had a strong control spine and a weak research engine, and recommended: a point-in-time data plane; an inference integrity package (DSR fix, grouped PBO, trial ledger, confirmation split, horizon purge); a two-stage measurement-first Scout with a `FORGE_M` memory lane and two blinded human raters; one conductor and one front door; and a typed memory that Scout and the conductor actually read. Much of this has since been implemented. Your job includes checking whether the implementation is faithful, whether the recommendation was right, and what was missed.

## 10. Known claims that must be independently re-checked

- HAC rank-IC inference rejects a true null about 14% of the time at 60 dependent periods and about 7% at 250; a 24-period floor restricts but does not repair (S06).
- Battle monitoring under AR(1) `phi = 0.6` crosses a nominal 5% boundary about 23.2% of the time and is treated as an alert (S10).
- DSR uses distinct base Temper configurations as the selection unit, with tuning and cost stress recorded separately (S09).
- The provider registry has GPT-6.1 Sol, not GPT-6.2; Claude Opus 5.5 and Gemini 4 Argon are registered; the authorised wrapper needs a caller-supplied transport; tests use in-process fixtures; the Scout passes one provider object through generation, criticism and refinement; the authorised provider checks one declared role, conflicting with multi-role Scout use; Jev can prepare and import advisory responses but has no complete live dispatch (S02, with S01A for the Scout side).
- Repro "bindings-only" comparisons may hide substantive differences; no clean-checkout whole-campaign re-derivation has been done (S14).
- The guarded suite: 978 tests in about 714.7 s in the latest acceptance; reviewed inventory must equal the test code exactly (S14).

## 11. Final message to the principal

When finished, reply in **at most 350 words**: the two file paths; counts of findings by severity; the five most important findings (one line each, with IDs); anything urgent (possible secret, safety concern, a claim in an official record that is false); and any decision you think only the principal or the owner can make. Do not paste the report into the message.

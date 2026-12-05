# Measurement Gate M: what it enforces, what it cannot, and what the campaign actually shows

**REVIEW ONLY — 2026-12-05. This review changed no gate rule, ledger, disposition, experiment, source record or authority.** It assesses [Gate M](measurement_gate_m.md), its implementation in the Discovery Lab and Level A preflight, and the [eight-family campaign](measurement_gate_campaign_report.md). Nothing here activates a study, reopens a source or overrides an owner decision.

## Verdict in one paragraph

M is a sound **stop gate**. It asks a narrow, answerable question — does the claimed economic object exist in an original record, with units, a separately observed outcome, a valid join and a listed exposure — and it refuses to certify prediction, causality, profitability or investment priority. Its enforcement is stronger than its prose: the Discovery Lab checklist blocks missing mechanical requirements, the ledger refuses an `M PASSED` disposition without a frozen claim and a human review evidencing all six requirements, and the Level A profile refuses legacy approvals admitted under older rules. Its weaknesses are not permissiveness in the mechanical checks. They are the **single-human pass judgment**, the **undefined word "distinctive"**, the **denominator of the campaign's 0/8 headline**, and the fact that the only recorded pass is a post-observation reformulation whose keys do not match the gate it claims to pass. The gate should be kept and not loosened. The next gain is upstream claim generation and record precision, not more gate prose.

## Scope and method

Read in full: [Gate M](measurement_gate_m.md), the [campaign report](measurement_gate_campaign_report.md), the [campaign plan](measurement_gate_campaign_plan.json), [ledger](measurement_gate_campaign_ledger.json), [validation](measurement_gate_campaign_validation.json), [cards](measurement_gate_campaign_cards.md), the [Discovery Lab review and ledger code](../../src/research/discovery/review.py), the [Level A readiness gate](../../src/research/study_readiness_v1/gate.py), and the [Level A integrity document](level_a_integrity_hardening_v001.md). The campaign's method hash (`af0727e5...`), plan hash (`b16ea00f...`) and ledger hash (`81742c80...`) match the validation receipt.

Not done: no source was fetched, no campaign was replayed, no economic or market test was run, and no human review, disposition or M judgment was created. This is a documentation and code review, not a replication of the campaign's source observations.

## What M is, and what it deliberately is not

The six requirements are a chain, not a score: a distinctive original quantity or right; meaning and units; a separately recorded outcome; a valid entity/cohort/geography/period/accounting join; a plausible public-time route; and a dated listed-parent bridge with credible scale. A missing requirement is `UNVERIFIED`, never compensated by a stronger one. `M PASSED` is a measurement finding only; `LEVEL A DESIGN CANDIDATE` needs M plus population, materiality, baseline and a worthwhile question; investment priority additionally needs **H**, a concrete expectation-revision event plausibly operating within 5–20 trading sessions. The document is explicit that public-time exactness can remain a Level B question, that a route-only outcome is provisional, and that a purposively selected positive control is not an untouched evaluation.

That separation is the gate's main intellectual strength. It prevents the common failure in which an interesting story, a famous case or a large file is treated as evidence that a measurable object exists.

## Enforcement: three layers, not one

| Layer | Mechanical | Human | Consequence |
| --- | --- | --- | --- |
| **Document rule** | None; it is a written standard. | All six judgments. | A reader can apply M, but nothing stops a document from claiming a pass. |
| **Discovery Lab** (`review.checklist`, `ledger.check_disposition`) | **Blockers that refuse `M PASSED`:** missing original predictor, unknown predictor value or units, non-independent or route-only outcome, unsupported join, unverified allocation, missing listed relationship, unquantified exposure, unknown public-time route, stale referenced records or revised sources. **Gaps recorded but not themselves refusing a pass:** unknown denominator, unresolved exact public time (a Level B question), material reformulation, post-outcome claim, untouched-evaluation ineligibility. A material revision is detected from the candidate's core digest, not self-declared. | Whether a blocker-free requirement is actually `EVIDENCED`, whether the claim is distinctive from prior public knowledge, whether materiality is credible, whether the public route is plausible. | `M PASSED` is refused while any blocker remains, without a frozen claim, without an all-six human M review, or with a review admitted under older rules. `scope` is mandatory and cannot be `UNKNOWN`. Gaps still travel with the record and must be read: a post-outcome reformulation can pass M, as EF06 v2 did. |
| **Level A readiness** (`study_readiness_v1`) | Exact ledger bytes/head, latest frozen candidate and digest, latest exact-version M review, current blockers, later `HOLD`/`REJECT`, superseded reviews, current-rule admission, both M-pass and design-candidate dispositions. | Eight signed reviews, including study design and exact M reaffirmation. | A legacy M label alone cannot open a Level A study. This is the strongest forward enforcement in the repository. |

Two details deserve credit because they close common loopholes. First, an `EVIDENCED` judgment must cite evidence references, and a material revision is derived by comparing the candidate's core digest with the prior frozen version — a reformulation cannot be relabelled as original by assertion. Second, a post-outcome flag propagates through the lineage, so a later cosmetic edit does not launder an outcome-informed claim.

## Findings

### 1. The campaign's 0/8 is arithmetically right but has two denominators (high, interpretive)

Eight original claims were fixed before discovery. Four received an original-source check: EF04 (Illinois wagering reports), EF05 (EPA automotive trends), EF06 (Citizens/HCI) and EF08 (Ofwat/United Utilities). The other four — EF01, EF02, EF03 and EF07 — stopped at original indexed descriptions and have no original-row measurement certificate. So the accurate statement is **0 of the 4 original claims that were checked passed; 4 of 8 were never checked at the original-record level**. The report says both things in different places ("Four of eight initial families received original-source checks"; "0 / 8" in the efficiency table) and warns that "not established here" is not "universally unavailable". The arithmetic is honest, but a reader who remembers only "0/8" will infer eight failed measurement attempts. Report the two numbers together.

This matters because the campaign is then used as evidence about the gate's stringency. It is not. It is evidence that eight mechanism-first claims, generated before the gate, mostly did not have an original measurable object at hand.

### 2. The pass side is one named human's judgment (medium-high, structural)

The mechanical side is genuinely strict, but `EVIDENCED` is not derived from the blockers: it is a human judgment recorded with a reason and evidence references. There is no second reviewer, no quorum, no independent re-review and no requirement that the reviewer differ from the person who selected the claim. A reviewer can mark all six `EVIDENCED` whenever no mechanical blocker remains. The record is inspectable and must cite evidence, which is a real constraint, but the gate ultimately trusts one person's integrity. The repository's general threat model already accepts local human control; this review does not treat it as a defect to fix in code. It does mean that `M PASSED` should never be read as independent certification.

### 3. "Distinctive" means "the object, not a proxy" — not "novel" (medium, definitional)

The requirement says an original record must contain the quantity, right or constraint "that makes this claim different", and the failure column rejects related industry data, a schema, an approval, a contract title or an asset visit without the required quantity. In practice that defines distinctiveness **against proxies for the object**, not against public knowledge. EF06 v2 demonstrates the gap: the HCI gross-book-to-Citizens-gross-earned relationship passes M even though the issuer publishes both sides, because it is a real measured object. The report correctly rejects it as an investment priority on H/competition grounds, not on M grounds.

That is coherent, but the word invites the stronger reading. A future record can pass M while acknowledging `COMPETITOR: not checked`; the checklist treats that as an acknowledgement, not a blocker. If M is meant to be measurement existence only — and it is — say so in one sentence: *distinctive means distinct from a proxy, not different from what is already public; novelty and increment belong to H and selection.* Otherwise readers will treat a pass as a novelty finding.

### 4. The only pass is a reformulation with non-canonical keys, and it is historical only (medium, record quality)

The EF06 v2 record is correctly labelled: it was formed after observation, changes granularity and financial basis, is excluded from the original-family numerator, and is rejected for investment priority. That discipline is a strength. Two record-level problems remain:

- Its `measurement_gate.requirements` object uses `distinctive_quantity`, `units`, `matched_outcome`, `no_invented_allocation`, `public_time_route` and `material_exposure`. The canonical six are `distinctive_predictor`, `meaning_and_units`, `separate_outcome`, `valid_join`, `public_time_route` and `financial_bridge`. Only `public_time_route` matches. The pass is prose-mapped, not schema-comparable, so no checker or later consolidation can mechanically compare it with a Discovery Lab review.
- It is a campaign record, not a Discovery Lab ledger event. The validation hashes it, but the JSON command "inspects the ledger; it does not replay acquisition". There is no replayable derivation of this pass. A future reader must trust the prose and the hashes.

Neither problem changes the scientific conclusion. Both make the one successful case harder to audit than it should be. It is also not admissible to a new Level A study as-is: `study_readiness_v1` requires an M review admitted under the current Discovery rules and an exact ledger record, so this campaign pass would have to be re-reviewed, not merely re-read. Any future campaign-style M record should use the canonical six keys and name the restricted scope in the decision label, not only in a nested object.

### 5. Gross/net and materiality are looser in code than in prose (low-medium, rule drift)

The prose says to record gross and net amounts separately; the mechanical rule blocks only when both are unknown for a monetary claim, and for a `GROSS` claim it blocks an unknown gross. A `GROSS` claim may therefore leave net `UNKNOWN`, and materiality is accepted once stated rather than independently verified. That is defensible for a measurement-existence gate — a company can be listed and the object material without a full bridge — but the prose should say whether "separately" means "both recorded" or "never conflated". Right now a reader can infer the stronger requirement and then find a pass that did not meet it.

### 6. The campaign tested the gate on weak inputs, cheaply (high, strategic)

The conservative clock ran about 21 minutes, with 19 original-source starts, 17 searches and 9.44 MiB (9,897,494 bytes) of bodies. That is a deliberately cheap filter, and it worked as a filter: it stopped four claims at indexed descriptions and found specific missing objects in the other four. But it is not a test of whether M can recognize a good claim. Most inputs were a mechanism first ("rail disruption", "LNG replacement", "IV shortage") and a quantity second. The one object that passed M emerged after observation, and it was correctly quarantined. A 0/8 result from mechanism-first inputs says more about the Forge than about the gate. If the goal is to learn whether M is calibrated, the next campaign should start from encountered original quantities and see whether any survives, not run eight more mechanism sketches through the same filter.

### 7. H governs investment priority, but only after M, and it is the least formalised (medium)

M itself rejects all eight original claims: every card records `measurement_gate.status = NOT_PASSED`, and the campaign's `original_claim_M_passes` is 0. H does not rescue or replace that result. H becomes operative only for a claim that passes M — in this campaign, the restricted EF06 v2 reformulation — and H is what rejects that version for investment work: completion can affect a quarterly outlook, but the issuer already supplies the interpretation and no distinct public lead is shown. H is described as a reasoned design assessment, not evidence that prices adjust slowly, and price inspection is forbidden to avoid circularity. That is the right epistemic stance, but it leaves H with no mechanical test of "plausible" or "material". In practice H can become a general veto: almost any documentary claim can be said to lack a demonstrated expectation-revision channel, and the claimant is not allowed to look at returns to prove one. That may be the correct conservative default; it should be stated as a default, not dressed as a measurement finding.

### 8. What works, and should not be weakened (positive)

- The pre-source checkpoint fixed the eight claims and their control frames before discovery; the plan and method were pushed before external work.
- There is no compensating score. Unknown stays `UNVERIFIED`, route-only stays provisional, and a restricted reformulation is excluded from the original numerator.
- The post-observation reformulation is recorded rather than hidden, and it is rejected for investment priority despite passing M.
- Source denials (the EPA 404, the Ofwat 403, the incomplete 6 MiB filing prefix) are preserved as limits, not converted into claims that the data do not exist.
- Zero economic evaluations, zero stock-return tests and zero investment pilots followed. The gate did not become a launch pad.
- The Discovery Lab and Level A layers turned the prose rule into mechanical blockers, digest-derived material revisions, mandatory scope and current-rule admission. That is the right direction: more enforcement below M, not more prose above it.

## What I would change if asked (recommendations, not enacted)

1. **Report both denominators.** Always pair "0 of the 4 original claims checked" with "4 of 8 not checked at the original-record level". Retire bare "0/8" as a summary of gate performance.
2. **Define distinctiveness in one sentence** in Gate M: distinct from a proxy for the object, not from public knowledge; novelty, increment and competition belong to H and selection.
3. **Use the canonical six keys** in every future M record, including campaign-style records, and make the restricted scope part of the decision label: `M PASSED — restricted gross group object (reformulation)`. The current `scope` field is mandatory; the label should carry it too.
4. **Require a second named human, or an independent re-review, for `M PASSED`** before Level A. The mechanical blockers already constrain the review; a second reader constrains the `EVIDENCED` judgment that remains.
5. **Make the gross/net wording explicit**: either require both quantities (one may be `UNKNOWN` with a reason) or state that a gross claim may record only gross. Do not leave the reader to infer.
6. **State H's default explicitly.** "No identified public lead and no increment beyond the issuer's own interpretation" is a reason to stop, not proof that no channel exists. Record it as `H NOT ESTABLISHED`, not as a negative economic result.
7. **Point Gate M at its implementation.** The document says it adds no automatic gate evaluator; `review.py` is a blocker checklist, not a certifier, so there is no contradiction — but a reader of M alone will not know the checklist exists or that Level A requires current-rule admission.

## Verification and limits

I checked the gate's hashes against the campaign validation, read the six mechanical requirement branches and the disposition path, and traced the Level A admission conditions. I did not re-run the campaign, re-fetch any source, inspect the private originals, or evaluate any economic proposition. The campaign's counts and quotations are taken from its ledger, report and validation; where the report and the ledger use different keys, I treated that as a record-quality finding, not as evidence that the underlying observation is wrong. No gate, ledger, disposition, experiment or source record was changed. The only repository changes are this review, the documentation index/search tooling and its tests, the expired graph test's clock pin in `tests/test_graph.py`, its public-suite and offline-inventory registration, and one-line navigation pointers in `AGENTS.md` and `research_os.md`.

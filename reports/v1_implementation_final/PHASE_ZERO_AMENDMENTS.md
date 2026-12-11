# Phase Zero specification amendments

**Baseline `0e404f4` on `audit/final-v1-specification`. This document resolves the eight
deficiencies named in the programme brief. It records what is implemented, what is
specified but not implemented, and what is an explicit V1 non-goal. It does not claim
more than the acceptance record shows.**

The audit package stays unchanged as historical evidence. A conflict is resolved here,
in favour of the stricter scientific rule, and the implementation follows this document.

## 4.1 Executable adaptive research

**Deficiency.** The orchestration specialist proposed `ADAPTIVE_CHILD_V002`, but the
central specification stopped at a proposal generator and a ledger row. A child could be
declared and never run. The earlier `intelligence_v1/adaptation.py` states this
explicitly: "Everything is a proposal. ... This module writes nothing."

**Resolution.** `src/research/lab_v1/adaptive.py` adds the missing execution pathway.
The intelligence layer keeps its admissibility rules; the Lab layer compiles and runs.

The pathway is:

1. Read the parent run from the programme registry and re-verify its approved plan hash.
2. Read the parent summary and the failing stage. A supported parent refuses with
   `ADAPTIVE_PARENT_SUCCEEDED`. An operational failure refuses: re-run the frozen spec,
   do not adapt.
3. Map the failure to the existing taxonomy: a failed Crucible is `MECHANISM_FALSIFIED`,
   a failed Whetstone is `MODEL_FAILURE`, a failed Temper is `PORTFOLIO_COST_FAILURE`.
4. Declare exactly one changed dimension and one `from`/`to` pair with
   `intelligence_v1.adaptation.variant`. The declared `from` value must equal the parent
   model, so a stale declaration is refused.
5. Write three new stage specs with new `INV-`, `WHT-` and `TMP-` identifiers. Only the
   declared dimension changes.
6. Compile a one-experiment `LAB_CAMPAIGN_V002` manifest with an `adaptive` block. The
   block enters the plan hash. The manifest carries no confirmation.
7. Decide authority. A `BOUNDED_EXPLORATORY` declaration with the dimension in its list,
   child count below `max_children` and stage-run room below `max_stage_runs` gives
   `WITHIN_PROGRAMME`. Anything else gives `OWNER_APPROVAL`.
8. Execute through `campaign.run`. The campaign conductor is still the only runner.
9. The driver registers the child in the programme and records `COMPLETE`. The child is
   appended as `ADAPTIVE_DECLARED` before the run and `ADAPTIVE_EXECUTED` after it. One
   child id is one declaration: a second `ADAPTIVE_DECLARED` for an existing id is
   refused, so the executed flag and the child budget cannot be reset.
10. Trial accounting keeps the parent and the child. The child's ledger is its own count;
    the programme journal carries both runs. The programme does not reset a count.

**Authority model.** One owner approval at programme creation covers the bounded
adaptations declared in `adaptation_authority`. A child outside that authority needs the
exact child plan hash, the same approval every campaign needs. A change of dataset, claim
grade, confirmation or budget ceiling is outside the authority by construction.

**Implemented dimensions.** `MODEL` has a real compiler. `MEASUREMENT` and `COST` are
refused with `ADAPTIVE_DIMENSION_UNSUPPORTED`. This is an explicit V1 limitation, not a
silent fallback:

- A `MEASUREMENT` child needs a new source or join to satisfy the existing admissibility
  rule. A column rename in the same panel is not a new measurement and would fake an
  adaptation.
- A `COST` child needs a gross/net/turnover decomposition from the parent result. That
  decomposition is not produced by the current Temper result, so the compiler is refused
  rather than fabricated.

**Statistical treatment.** A child is exploratory. It never reads the confirmation
panel. It is one more trial in the exploratory family. A child cannot enter a
confirmatory claim; only a new preregistered confirmatory family can test it. The child
plan is a new plan hash, and the programme refuses a reused plan hash.

**Acceptance case.** `tests/test_adaptive_v1.py::test_failed_parent_produces_an_executing_child`
runs a real parent campaign on a synthetic panel, fails it on a declared 0.9 skill gate,
compiles a model child, and executes it. The child's ledger has at least one
configuration, the programme shows `executed: true`, and the parent summary is unchanged.

## 4.2 Confirmation consumption and reuse

**Deficiency.** The WP-01 text refused a reused dataset hash. A renamed, reordered or
cosmetically transformed copy would pass. Consumption also depended on the result.

**Resolution.** `programme.observation` derives identity from panel content:

- dataset hash and panel byte hash;
- row count, sorted column names, entity count, date count and date span;
- the exact set of `(date, entity)` keys when at most 50,000 keys exist;
- otherwise a 16,384-bit Bloom signature, with a stricter overlap threshold.

Row order, file name, an added irrelevant column and a metadata edit do not change the
key set. `overlap` reports containment of the smaller panel in the larger. A containment
of at least 0.90 blocks a second run.

**States.** `RESERVED` is written when a run is registered. It binds the panel to that
attempt and blocks a second attempt. `ACCESSED` is written immediately before the first
confirmation stage runs, before any outcome exists in memory. It is permanent.
`RELEASED` is possible only from `RESERVED`, and only when no outcome was read: the
attempt was abandoned, or a completed attempt had no eligible candidate, or a verified
resume needs the untouched panel.

**Outcomes.** `CONFIRMED`, `REJECTED`, `INTERRUPTED`, `ABANDONED` and
`OPERATIONAL_FAILURE` all leave the exposure `ACCESSED`. A rejected or crashed
confirmation cannot be retried on the same panel.

One panel has one outcome. `record_confirmation` refuses a second row once the outcome
is no longer `PENDING`, so a `REJECTED` result cannot be appended over with `CONFIRMED`.
The adverse outcome is part of the programme record and cannot be rewritten.

**Atomicity.** The journal append takes a create-once directory lock, re-reads and
verifies the chain, then writes and fsyncs one row. A crash leaves a lock that a human
reconciles; software never removes a lock. Two processes cannot both write row `n`.

**Preserved reuse.** The rule applies to confirmation panels only. A training or
selection panel can be reused, and historical results can be re-analysed. The programme
records the dataset hashes but does not consume them for exploration.

**Acceptance.** `test_confirmation_copy_is_the_same_panel`,
`test_consumption_survives_a_rejection`, `test_released_reservation_allows_one_new_attempt`
and `test_disjoint_panel_is_not_an_overlap`.

## 4.3 Genuine interrupted-run recovery

**Deficiency.** The audit found no resume. The recovery specification offered a new
directory and repeated the whole plan.

**Resolution.** `programme.resume_contract` re-verifies:

- the registered run and its original plan hash, recomputed from `plan.json`;
- every ledger row's stage result, including cost-stress variants under
  `work/<id>/temper/cost-*/result.json`;
- that each verified result hash is the hash the ledger recorded;
- that a stage which passed is followed by the next stage, so a torn stage is not called
  complete;
- that a stage which stopped by design is complete with a negative result;
- the spent trial count and the spent stage-run count from the ledger, kept as two
  units because they are not interchangeable;
- the confirmation exposure state;
- that no confirmation record already exists;
- that the attempt has not already been resumed.

`programme.resume_run` builds a new manifest beside the original, so every relative
dataset, spec and programme path keeps its approved meaning. It:

- keeps only the verified-remaining experiments;
- writes a new campaign id with an attempt suffix;
- sets `max_stage_runs` to the original ceiling minus the spent **stage runs**, and
  carries the inherited **trial** count separately;
- records `resume` with the original plan hash, the completed ids, both inherited counts
  and the attempt number;
- drops the confirmation when the exposure is `ACCESSED`;
- declares `RESUME_DECLARED`, releases an untouched reservation, and runs through the
  conductor.

The new plan hash covers the resume block. The original attempt is marked `RESUMED`, not
deleted. Trials are not counted twice: each attempt has its own ledger, and the programme
keeps both ledgers' counts with the inherited count named.

**Acceptance.** `test_verified_resume_does_not_repeat_completed_work` simulates a host
failure after seven stage runs, verifies that at least one investigation is complete,
resumes, and asserts that the new run executes only the remaining ids. The same test
forges a `completed: []` block and confirms `campaign._validate` refuses it, then
confirms that a second resume of the attempt is refused. Scale acceptance at 10 and 100
experiments is **not yet run**; only the three-experiment demonstration is recorded.

## 4.4 Intelligence evaluation protocol

**Status: specified, not implemented.** No live evaluation is authorised. The following
decisions replace pages 38–39 and the earlier contracts.

**Generation calls per arm.** Each arm makes one generation call per declared card slot.
A retry is a new call and is recorded. An arm that fails a batch keeps the slot in the
denominator.

**Budget equality.** The operational constraint is an equal **monetary** ceiling per arm,
not an equal token ceiling. Tokens are not comparable across a reasoning model that bills
hidden reasoning tokens and one that does not. Record input, output and reasoning tokens
separately. When a provider does not report reasoning tokens, `usage_state` is `UNKNOWN`
and the arm is excluded from token-efficiency comparisons, not given a zero.

**Three different equalities.** Equal money, equal tokens and equal compute are three
different designs. V1 uses equal money. A secondary sensitivity may equalise output
tokens. Equal compute is not available without a provider compute unit; do not claim it.

**Criticism and refinement budgets.** Arms differ in critic and refinement calls by
design. Report the call and spend breakdown per arm. Do not compare a five-call arm with
a one-call arm as if the difference were model quality. The confirmatory contrasts are
between **complete declared pipelines**, not between model names in isolation.

**Readiness scale.** Scores 0–4 define a **five-point** ordinal scale. The earlier
"four-point" wording is an error. The scale is: 0 unusable, 1 unclear, 2 plausible but
unmeasured, 3 measurement-bound, 4 ready for a bounded investigation. Report the
distribution, not only the mean.

**Power.** Withdraw the ten-percentage-point memory threshold as a confirmatory target.
It was not supported by a power calculation. The design is:

1. **S0 smoke.** One structured call per vendor, `max_output_tokens=256`, `max_usd=1.00`.
2. **S1 feasibility.** A budget-capped batch per arm, used only to estimate the usable
   rate, the variance and the intra-cluster correlation. No confirmatory claim.
3. **S2 preregistered comparison.** Fix arms, contrasts, primary endpoint and analysis
   before data. Power comes from S1 variance. For a two-proportion cluster design with
   cluster size `m` and intra-cluster correlation `ρ`, the variance inflation is
   `1 + (m − 1)ρ`; choose the card count from the observed `p` and `ρ`, not from a
   round number. If the required count exceeds the budget, reduce the number of
   confirmatory contrasts, not the power.
4. **S3 expanded architecture evaluation.** Only if S2 justifies it. Exploratory.

**Multiple comparisons.** At most three preregistered contrasts, Holm at family-wise
0.05. Every other comparison is labelled exploratory. An arm chosen after seeing results
cannot enter the confirmatory set.

**Failed batches and missing cards.** Intention-to-treat. A missing required card scores
zero for that arm. A failed batch stays in the denominator. Report complete-case and
intention-to-treat side by side; never report only the favourable one.

**Blinding and adjudication.** Item ids are `HMAC(secret, card_sha256)`. The sheet has no
arm order and no seed. Raters A and B rate every item. Kappa and AC1 are pooled over the
fixed rater pair with a 0.6 gate. A disagreement is adjudicated by a third rater who sees
no arm. A free-text note that names an arm or a model is refused.

**Cost per usable hypothesis.** `actual spend / usable cards`, where the denominator
includes failed batches. Report the numerator components. A cheap arm that produces
nothing is not cheap.

## 4.5 Programme-level error control

**Status: specified, not implemented.**

**Family definition.** A family is a set of hypotheses fixed before the run, each with a
p-value from a test whose null is valid for that hypothesis. The plan declares the family
membership and its hash. A family cannot be assembled from the winners after the run.

**Inputs.** Only p-values from tests that were actually run. Not deflated Sharpe, not
PBO, not a confirmation pass/fail, not a selected-subset p-value. A failed or missing
test is reported as a failure, not as `p = 1`.

**Benjamini–Hochberg.** BH controls the false discovery rate under independence or
positive regression dependence (PRDS). Under arbitrary dependence it does not. Where the
dependence is unknown, use Benjamini–Yekutieli at `q / Σ(1/i)` or a hierarchical gate
with a held-out confirmation. State which procedure and why.

**Selection-induced bias.** BH over a set that was selected on the same data does not
control the FDR of the selected set. Two admissible designs: adjust over the full tested
family, including failures, or make the confirmatory claim on a disjoint panel that was
not used for selection. V1 uses the second and reports the first as a sensitivity.

**Adaptive testing.** A child chosen because of a parent's result does not have the same
null distribution as a preregistered test. Children are exploratory. A child enters a
confirmatory family only through a new preregistration on untouched data.

**Repeated exposure.** A confirmation panel is used once. V1 does not implement alpha
spending for repeated looks, so there is one look. A second look is a new panel and a new
family.

**PBO, DSR and confirmation are different objects.**

- PBO estimates the chance that the selected configuration ranks below the median of its
  family under combinatorial splits. It is a selection diagnostic.
- DSR deflates a Sharpe ratio for the number of trials and for non-normality. It is a
  single-hypothesis statistic with a selection-aware null, not an FDR procedure.
- Confirmation is a new test on untouched data.

None is interchangeable, and none corrects the others. Increasing the number of CSCV
splits reduces the simulation noise of PBO; it does not create independent evidence. The
split standard error is reported as a simulation quantity, never as a sampling standard
error of the strategy's performance.

**Calibration.** Each method is checked by simulation under its own null, with size and
power reported. A method outside its validity domain returns `UNRESOLVED`, not a number.

## 4.6 Literature and evidence discovery

**Status: specified, not implemented.** Live access stays disabled.

The interface reuses Quarry and the source transport. It is not a crawler.

- `evidence_query(objective)` turns an economic mechanism into a bounded query plan:
  mechanism terms, population, horizon, exclusions and a source allowlist.
- `source_candidate` records URL, title, date, access state, licence and a content hash.
  A candidate is not evidence.
- `evidence_extract` records an exact span, its hash and the extraction rule. A summary
  without a span is a note, not evidence.
- `evidence_bind` attaches extracted spans to a claim and records the novelty
  uncertainty. It cannot change a scientific classification or write memory.
- The transport refuses a domain outside the allowlist, respects terms and rate limits,
  caches by content hash, and has a replay mode for tests.

The fixture and replay lane must be complete before any live authorisation. The fixed
panel from the first pilot is a limitation of that pilot, not of the architecture.

## 4.7 Confirmatory study execution

**Status: specified, not implemented.**

A `LEVEL_A_PACKET_V001` is a create-once record with: the claim hash, the study design,
the reviewer records, reviewer kind `HUMAN`, two-token names, signature hashes and dates.
The software validates the packet and consumes it. It does not create a signature.

A fixture attestation carries `fixture: true` and is refused for a `CONFIRMATORY` claim.
A confirmatory campaign requires the packet hash in the plan. The execution path is the
same `lab_v1` conductor with `claim_grade: CONFIRMATORY`; there is no second study
runner.

## 4.8 Reconciliation of the findings

The audit records 183 findings. The 25 work packages are the disposition structure. This
wave implements and tests WP-00 and WP-01, plus the three Phase Zero capabilities above.
The remaining work packages keep their findings `OPEN` or `SPECIFIED`. No finding is
marked `VERIFIED` without a test that fails on the audited behaviour and passes on the
correction.

The master register in `MASTER_IMPLEMENTATION_REGISTER.md` records the status of every
work package and the exact scope of this wave. The audit's own register stays unchanged.

## Claim boundary

Every output keeps `authorises: []`. This wave adds no provider call, no real dataset,
no human review, no capital and no market claim. Synthetic fixtures only. The programme
registry and the adaptive executor are engineering evidence, not scientific evidence.

One qualification remains: the `programme` block is optional. A campaign without it runs
and keeps no programme record. WP-20 must make the block mandatory at the front door;
the current register states this against S09-F02.

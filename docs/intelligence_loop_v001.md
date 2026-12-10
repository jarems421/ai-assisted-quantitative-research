# Intelligence loop V001: operational Scout, Jev consumers and bounded adaptation

**2026-12-10. IMPLEMENTED OFFLINE. NO PROVIDER CALL, HUMAN LABEL, REAL DATA, CAMPAIGN RUN OR AUTHORITY.**

This document records the completion of the feedback loop that
`docs/intelligence_layer_v001.md` left as interfaces. It is a code and contract
record, not a research report. It does not restate the review; the review is the
foundation and is unchanged.

The work is on branch `completion/intelligence-loop`, based on
`development/operational-v1` at `b993142`.

## 1. The gap this closes

The intelligence layer was substantially implemented and partially connected.
Four specific disconnections remained, and each one is named in that document's
own limits section:

| Gap | Evidence in the earlier layer |
| --- | --- |
| Scout produced prompts, not a validated proposal | The bridge to Lab was "a declaration contract, not an executed run"; no workflow ran lanes, criticism and refinement in one pass. |
| Jev had no consumer | "Only `lifecycle` composes them today"; the consumers were declared and unimplemented. |
| Memory did not gate a later generation | `Index.brief()` existed and `FORGE_M` consumed it, but nothing demonstrated a prior investigation changing supplied information end to end. |
| No failure-driven experimentation | A follow-up was "a new declared experiment that counts as a trial", with no mechanism for parent links, budgets or confirmation isolation. |

The completion adds four modules to `src/research/intelligence_v1/` and one lane
to `lab_v1/scout.py`. It removes nothing and rewrites no existing module.

## 2. Operational Scout

`operational.py` turns one objective into one `SCOUT_TO_LAB_HANDOFF_V001`.

### 2.1 The objective

`objective(question, campaign=, catalogue=, feasibility=, tags=, source_stops=)`
must declare:

- the question and the workflow knowledge cutoff;
- the campaign id, family, mode and budget (`max_stage_runs`, `max_experiments`);
- a non-empty source catalogue, each row `ACCESSIBLE`, `STOPPED` or `UNKNOWN`;
- the measurement feasibility of each route, with a reason.

A source recorded as `STOPPED` in the catalogue, the feasibility list or the
`source_stops` argument **cannot** also be declared accessible. The check uses
the assembled stop set, so one catalogue cannot list the same route as both
`ACCESSIBLE` and `STOPPED`, and a feasibility stop blocks an accessible
catalogue row. That refusal is what stops a generation prompt from inviting a
route that a recorded stop forbids. The objective returns its own
`objective_sha256`.

Every lane except `DIRECT_LLM` receives a deterministic feasibility note: the
stopped sources ("do not propose"), the sources with unknown access and each
declared route status with its reason. Its hash enters the plan identity as
`feasibility_sha256`. `DIRECT_LLM` receives the question only, because context
is the thing the comparison varies.

### 2.2 Lanes

`lab_v1/scout.py` now declares four lanes. `DIRECT_LLM` was `DECLARED_ONLY`; it
is now a real single call so the comparison has a minimal baseline.

| Lane | Calls | Context supplied | Purpose |
| --- | --- | --- | --- |
| `DIRECT_LLM` | 1 | question only | Minimal baseline. |
| `FORGE_CONTROL` | 1 | question, cutoff, source catalogue | The original FORGE approach. |
| `FORGE_MEASURE` | 2 | diverge, then select with the catalogue | Measurement-first. |
| `FORGE_M` | 2 | `FORGE_MEASURE` plus the memory brief and memory rules | Memory-informed. |

All four produce the same card contract, so one scorer reads every arm. The
measured difference between arms is the process, not the requested format.

### 2.3 The provider is injected

Only `kind == "INJECTED_FIXTURE"` is accepted. Anything else raises
`PROVIDER_ACTIVATION_REQUIRES_OWNER_AUTHORISATION`. `FixtureProvider` records
prompt and reply characters, call count and refused repeats, and consumes each
reply once. A repeated or unmatched prompt is an error, so an extra call cannot
inflate an arm and a redundant call cannot go unnoticed.

This is the same boundary as `automation_v001`: the code path exists, and the
activation is an owner decision outside it.

### 2.4 Criticism and refinement

Three independent critics are asked: scientific, economic and adversarial.
`scout.ingest_critique` refuses a finding whose quote is not an exact substring
of the named card field. The three replies are merged into one finding list and
anchored once.

`operational.refinement_prompt` asks for one revised card set. `scout.refine_cards`
writes version 2, keeps the parent hash, and requires a response for every
`HARD` finding. A `CHANGED` response must actually change the named field.

### 2.5 The handoff and its refusals

`handoff()` produces:

```json
{
  "schema": "SCOUT_TO_LAB_HANDOFF_V001",
  "status": "READY_FOR_LAB_HANDOFF",
  "experiments": [{"id", "hypothesis_id", "family", "specs", "review_tier", "tags", "hypothesis"}],
  "measurement_plans": {"<experiment id>": {"source", "field", "join_key", ...}},
  "accepted": [...], "deferred": [...],
  "critique": {...}, "refinement": {...}, "memory": {...}, "usage": {...},
  "counts": {...}, "consumer": "LAB_V001_CAMPAIGN_OWNER",
  "does_not": [...], "authorises": [],
  "handoff_sha256": "..."
}
```

A card is **deferred with a reason** and never declared when:

| Reason | Rule |
| --- | --- |
| `HARD_CRITICISM_RETAINED` | The refinement kept a `HARD` finding. |
| `BATCH_DUPLICATE_FINGERPRINT_OF:<card>` | Two cards in one batch declare the same mechanism, predictor and outcome. |
| `NEAR_DUPLICATE_CARD_IN_BATCH` | The lexical mechanism report pairs this card with an earlier one above the declared threshold. |
| `DUPLICATE_OF_SUPPORTED_RESULT:<id>` | A prior record with the same fingerprint succeeded at some stage. |
| `DEFERRED_NO_FROZEN_SPECS` | No stage specification was supplied, so nothing is declarable. |

A lexical near-duplicate against an **earlier** record is different: a
legitimate retry may be close to a prior failure, so it is recorded in
`accepted[].prior_near_duplicates` for review and is not deferred. The query
text uses mechanism, predictor and outcome together, because `duplicates()`
compares against all three and a mechanism-only query would score too low.

`validate_handoff()` re-checks the field set, the required keys, tag lengths,
the hypothesis keys, the specs keys, the measurement plan and the empty
authority list. `run()` calls it before returning, so an invalid handoff cannot
leave the module. A test re-derives the Lab experiment field set from
`lab_v1/campaign.py::_validate` and asserts equality, so the contract cannot
drift silently.

`run()` is create-once: an output directory that already holds `session.json`
is refused.

## 3. Jev consumers and the advisory boundary

`consumers.py` implements four consumers and one guard.

| Consumer | Output | Consumer of it |
| --- | --- | --- |
| `campaign_report` | One report section: headline, failure class, mechanism status, alternatives, design weaknesses, next steps, uncertainty, memory summary. | Campaign report |
| `scout_feedback` | A short prompt note: design weaknesses to avoid, recurring blockers, closed mechanisms, open questions. | The next generation batch |
| `owner_queue` | Review items ordered `P0` to `P3` by a fixed rule. | Human review |
| `memory_proposal` | The Armoury entry, delegated to `lifecycle.memory_entry`. | Armoury writer |

Every output carries `advisory_only: true`, `scientific_conclusion_changed:
false`, `authorises: []` and the source `ADVISORY_NOT_EVIDENCE`.

`guard(output, record)` walks the whole structure and refuses:

- any key named `classification`, `scientific_conclusion` or
  `record_classification` — a consumer may not restate a classification;
- a `failure_class` that does not equal the record's `primary_failure_class` — a
  consumer may name the record's own class, never another one;
- `advisory_only` that is not `true` where the field appears;
- `confirmation_required` that is not `true` — a consumer may not weaken
  confirmation;
- `scientific_conclusion_changed` that is not `false`;
- a non-empty `authorises`;
- an `evidence_sha256` that is not among the record's evidence hashes.

`compose(diagnosis, brief)` builds the three consumable outputs and guards each
one. This is why `campaign_report` reports only a memory *summary*: the
diagnosis keeps the prior records, but a consumer may not re-emit another
record's classification.

The guard is tested both ways: a restated class, a weakened confirmation, an
unlinked hash, a claimed authority and a linked hash.

## 4. Active memory across campaigns

The memory itself is unchanged. `knowledge.Index` remains a read-only derived
index over Armoury entries and Lab ledger rows. What changed is consumption:

1. `operational.run` reads a brief before a memory-informed lane and records its
   `brief_sha256` in the result, the handoff and the batch identity.
2. `scout_feedback` turns a diagnosis into a prompt note that carries recurring
   blockers, closed mechanisms and open questions.
3. `run` computes the prior records for every refined card and defers a card
   whose fingerprint already succeeded.

Stable identity is the fingerprint from `lab_v1.memory.fingerprint`, which
hashes the normalised mechanism, predictor and outcome. `handoff` derives the
Lab `hypothesis_id` from the fingerprint alone (`H-<first 12 hex>`), so the same
hypothesis keeps one identity across campaigns and runs and Armoury can join it.
The `experiment_id` stays campaign-local (`<campaign>-E01`).

Duplicate handling is layered and explicit: exact fingerprint within a batch,
lexical near-duplicate within a batch, exact success in prior memory, and (in a
query) exact versus near matches. Every layer returns a review prompt, never an
automatic rejection of a hypothesis.

Conflicting findings stay visible: `Index.conflicts()` requires a success and a
failure of the same fingerprint **at the same stage**. A supported Crucible
followed by a failed Temper is a normal funnel, not a conflict. Unresolved
questions carry deterministic reconsideration conditions.

Compact context is bounded: the brief is capped at 12,000 characters when it
enters a prompt, stage 1 receives a compact subset (closed ids, prior failures,
recurring blockers, unresolved ids), and the full brief enters stage 2.

## 5. Bounded adaptive experimentation

`adaptation.py` restores failure-driven experimentation under five enforced
restrictions.

### 5.1 A declared variant

`variant(variant_id, dimension, description, addresses=, specs=, changes=, **evidence)`
must be declared **before** a result is seen. It changes exactly one dimension
of `MODEL`, `MEASUREMENT`, `COST`, `PORTFOLIO`, `HORIZON`, `POWER`,
`POPULATION` or `REPLICATION`.

The dimension must be admissible for the failure class:

| Failure class | Admissible dimensions |
| --- | --- |
| `MEASUREMENT_FAILURE` | `MEASUREMENT` |
| `SOURCE_UNAVAILABLE` | `MEASUREMENT`, `POPULATION` |
| `INSUFFICIENT_STATISTICAL_EVIDENCE` | `POWER`, `HORIZON` |
| `MODEL_FAILURE` | `MODEL`, `HORIZON` |
| `PORTFOLIO_COST_FAILURE` | `COST`, `PORTFOLIO` |
| `SELECTION_OVERFITTING` | `REPLICATION` |
| `ECONOMICALLY_IMMATERIAL` | `POPULATION`, `HORIZON` |
| `MECHANISM_FALSIFIED` | `REPLICATION` |
| `OPERATIONAL_FAILURE` | none — re-run the frozen spec, do not adapt |

A dimension also carries a required evidence block: a COST variant needs
`decomposition: GROSS_NET_TURNOVER`, a MEASUREMENT variant needs
`new_source_or_join: true`, a POWER variant needs a `power_analysis` with the
smallest detectable effect, a REPLICATION needs `independent_sample: true` and a
dataset, and a POPULATION variant needs a `materiality_basis`.

### 5.2 Proposal

`propose(parent, diagnosis, variants, budget=, children_so_far=, ledger_trials=,
confirmation=, child_dataset_sha256=, cost_ancestors=)` returns `PROPOSED` with
children or `REFUSED` with reasons.

Refusals happen when:

- the parent is `FROZEN_CONFIRMATORY` (`ADAPT_CONFIRMATORY_CANNOT_ADAPT`);
- the parent is `CONFIRMED` or `ERROR`;
- the child dataset is the confirmation dataset (`ADAPT_CONFIRMATION_CONTAMINATION`);
- `max_children` or `max_trials` is reached;
- a variant is already used, addresses a different failure class, or its
  dimension is inadmissible;
- a COST child would exceed `max_cost_descendants` (`ADAPT_COST_SEARCH_LIMIT`).

A refused proposal carries **no children**. A skipped variant is recorded in
`skipped_variants` and does not block a valid sibling.

A declared variant is a frozen object. `propose` recomputes its
`variant_sha256` and re-checks its dimension evidence before use, so a variant
edited after construction is refused with `ADAPT_VARIANT_TAMPERED`. The stage
budget is enforced: a child declares three stage runs, so a
`max_stage_runs` below three refuses the proposal.

`confirmation_untouched` is `true` only when a confirmation dataset was
declared and the child does not use it. With no declared confirmation the field
is `null`, because no check ran.

### 5.3 Trial accounting

Each child declares `counts_as_trial: true`, `trials_declared: 1`, its parent,
its failure rule and the budget it was granted. `ledger_rows()` returns
`ADAPTIVE_DECLARATION` rows for the existing Lab ledger writer. These are not
stage rows: no stage ran. The campaign ledger remains the only count, and the
module writes nothing itself.

`audit()` checks a set of proposals for duplicate children, a cycle, depth and
confirmation contamination, and reports how many were refused.

### 5.4 Exploration is not confirmation

The mode is explicit. An objective and a parent carry
`ADAPTIVE_EXPLORATION` or `FROZEN_CONFIRMATORY`. A confirmatory campaign has no
children. An exploratory child may never use the confirmation dataset, and its
`confirmation_sha256` is always `None`.

## 6. Evaluation infrastructure

`comparison.py` declares three protocols and executes all three offline.

| Protocol | Arms | Primary endpoint | Blocked by |
| --- | --- | --- | --- |
| `GENERATION_LANES` | `DIRECT_LLM`, `FORGE_CONTROL`, `FORGE_MEASURE`, `FORGE_M`, `FORGE_M_CRITIQUE` | `measurement_ready`, both raters | Two independent human raters; provider activation for real generation |
| `INTERPRETATION` | `DETERMINISTIC_JEV`, `JEV_WITH_ADVISORY`, `STAGE_PRIOR_BASELINE` | top-1 agreement with an independent human failure label | Independent human labels |
| `MEMORY` | `MEMORY_ENABLED`, `MEMORY_DISABLED` | `measurement_ready` plus prior-record avoidance | Two independent human raters |

Each design is `NOT_RUN`, returns `authorises: []`, and lists its exact
sequence and its contrasts. `GENERATION_LANES` states its three tests
explicitly: measurement-first against direct, memory against measure, and
criticism against memory.

`run_generation` executes every arm on the same objective and collects items for
the existing blinding code. `seal` returns a sheet with neutral ids and a
separate key. `score` returns `NOT_RUN` without two independent human ratings
and delegates to `evaluation.evaluate` when they exist.

The batch id is shared across arms (`<campaign>-GEN-B1`), because the paired
bootstrap joins on `(arm, batch_id)`. An arm-specific id would make every
contrast null while still looking like a valid execution, so a test supplies two
raters for every item and asserts a non-zero number of pairs and a non-null
difference.

An arm that cannot deliver a valid batch is recorded with `status: ARM_FAILED`
and counts as not measurement-ready. It is never dropped, because dropping failures would
flatter that arm.

`run_memory` runs the same objective with and without memory and reports whether
the enabled prompt carries the prior record, whether the disabled one does, and
whether the enabled card cites it. `run_interpretation` compares Jev with the
stage prior, accepts one imported advisory reading per record for the
`JEV_WITH_ADVISORY` arm, and labels its output
`DESCRIPTIVE_SYNTHETIC_NOT_A_RESULT` even when labels are supplied. The assisted
arm must reproduce the deterministic label: `consumers.with_advisory` copies it
back and the runner reports `changed_labels`. A non-zero count is a defect, not
a result.

None of this is a measurement result. The only honest statement is that the
harness executes and that every endpoint that needs a human remains open.

### 6.1 Status of R-10, R-11 and R-17

| Requirement | Before | After | Why not more |
| --- | --- | --- | --- |
| R-10 measurement-ready Scout | `PARTIAL` | `PARTIAL` | The workflow, the handoff validation and the comparison harness exist. No two-rater human evaluation has run, so the measurement-ready rate is `NOT_RUN`. |
| R-11 active memory | `PARTIAL` | `PARTIAL` | Memory is now read, recorded in the batch identity and shown to change the next prompt and card in the demo. No real campaign has consumed it: the campaign owner must opt into the memory root. |
| R-17 independent quality evaluation | `PARTIAL` | `PARTIAL` | Three executable protocols and an `ARM_FAILED` accounting exist. No human has rated anything and no provider has been activated. |

Marking any of these `PASS` would require data that does not exist.

## 7. Efficiency

`efficiency(execution)` reports, per arm, calls, cards, calls per card, prompt
characters per card and estimated tokens. It measures what the harness spent and
claims nothing about whether more calls produced a better card.

The measured structure of the harness is:

- A single-call arm costs one call per batch.
- A two-stage arm costs two calls per batch and **sends the catalogue and the
  memory brief twice**. That duplication is recorded, not removed: a shorter
  prompt is a different arm and needs its own measurement.
- The critique arm costs three critic calls plus one refinement call per batch,
  so six calls for two cards in the demo.

Retrieval relevance is measured by `evaluation.retrieval_report`, which needs
human relevance labels and returns `NOT_RUN` without them.

## 8. The demonstration

`python -m src.research.intelligence_v1 loop-demo --out <dir>` runs two
investigations against injected fixtures.

**Investigation 1** declares an objective, runs `FORGE_MEASURE`, receives two
cards, applies three critics (one `HARD` scientific finding), refines once and
declares two experiments. Its handoff is `READY_FOR_LAB_HANDOFF` with two
experiments and no deferral.

**Recorded outcomes.** The demo writes two ledger rows (`INV1-E02` Crucible not
supported, `INV1-E03` Temper cost failure) and diagnoses a third record
(`INV1-E01`, a measurement failure caused by a join key). The diagnosis is
recorded through `lifecycle.record_memory` into a real hash-chained Armoury
file, which reports `RECORDED` at sequence 0.

**Investigation 2** declares a related objective and runs `FORGE_M` with an
index rebuilt from the memory directory. The brief carries three records. The
demo asserts, and the summary records:

- `prior_record_in_inv2_prompt: true` — `INV1-E01` appears in the second prompt;
- `prior_record_in_inv1_prompt: false` — it cannot appear in the first;
- `inv2_card_cites_prior: true` and `inv1_card_cites_prior: false`;
- `brief_records_supplied: 3` with a 64-hex `brief_sha256`.

**Consumers.** The first diagnosis produces a campaign report headline, one
`P1` owner-queue item, a scout feedback note that names `valid_join`, and three
held guards. The mechanism-concentration report is recorded for both handoffs,
not only for the arm that requested criticism.

**Adaptation.** The Temper failure proposes two children (a cost variant with a
decomposition and a portfolio variant). A model variant is skipped because it
addresses the wrong failure class. A second cost child is refused by the cost
ladder cap, a child on the confirmation dataset is refused, and a zero-child
budget is refused. The audit reports two children, one level of depth and an
untouched confirmation.

**Comparison.** All five generation arms run, ten items are sealed with a
separate key, the endpoint stays `NOT_RUN`, the memory comparison shows a
different prompt with the prior record only on the enabled side, and the
interpretation comparison returns descriptive agreement on synthetic labels.

The demo writes `summary.json`, `inv1-handoff.json`, `inv2-handoff.json`,
`inv2-brief.json`, `consumers.json`, `adaptation.json` and `comparison.json`.

**What it shows:** the pieces are connected and the memory from one
investigation reaches the next generation.

**What it does not show:** that memory, criticism or measurement-first
generation improves research. Every reply is a fixture written for this test.

## 9. Lab integration contracts

### 9.1 Scout to Lab

Pass `handoff["experiments"]` into `manifest["experiments"]`. The fields are
exactly `id`, `hypothesis_id`, `family`, `specs`, `review_tier`, `tags`,
`hypothesis`. `tuning` is not added; the campaign owner may add it. The owner
still binds the plan hash, the dataset and the budget, and the runner refuses
any other hash.

### 9.2 Lab to memory

Pass each recorded stage result to `lifecycle.interpretation` or
`jev.diagnose`, then to `consumers.memory_proposal`, then append through
`lifecycle.record_memory`. A duplicate result hash returns `ALREADY_RECORDED`
with the existing sequence and hash. The Armoury writer is the only write path.

### 9.3 Campaign to Jev

`consumers.compose(diagnosis, brief)` returns the three consumable outputs.
`consumers.guard` is the boundary. The campaign owner should journal the brief
hash and the returned record hashes as a `MEMORY_QUERY` event; the event itself
is still the campaign owner's to write, because this package does not modify
campaign files.

### 9.4 Adaptation to the campaign

`adaptation.propose` returns children whose `experiment` objects match the Lab
contract. Append `adaptation.ledger_rows(proposal)["rows"]` through the existing
ledger writer so the trial count cannot lose a child. The campaign owner must
still declare the child's specs and run them under its own plan hash.

### 9.5 Evaluation

Supply `execution["items"]` to `seal`, keep the key separate, and give
`score` two independent human rating sets. Until then the endpoint is
`NOT_RUN`.

## 10. Command surface

```text
python -m src.research.intelligence_v1 taxonomy|diagnose|brief|protocol|providers|demo|check
python -m src.research.intelligence_v1 compare --protocol GENERATION_LANES|INTERPRETATION|MEMORY
python -m src.research.intelligence_v1 loop-demo --out <dir>
```

`compare` prints a protocol and starts nothing. `loop-demo` writes only to the
directory it is given.

## 11. Limits and what stays blocked

- A provider is still never called. The workflow is proven with fixtures only.
- The generation comparison has no score. Two independent human raters do not
  exist, and a model score is not a substitute.
- The demo asserts connectivity. It does not measure a benefit and cannot be
  cited as one.
- Lexical duplicate and mechanism detection is unchanged. It will miss synonyms
  and can group different mechanisms that share words.
- The refinement prompt is supplied by the caller's provider. The schema and the
  refusals are enforced; the quality of a real model's revision is unmeasured.
- The campaign does not yet consume the handoff or write a `MEMORY_QUERY`
  journal entry by itself. Both are owner actions through the documented
  contract, and the campaign files were not modified.
- The adaptive mechanism proposes and records. It never runs a child, and the
  campaign owner remains the only conductor.

## 12. Ownership

This work adds `intelligence_v1/operational.py`, `consumers.py`,
`adaptation.py` and `comparison.py`, and extends the lane block in
`lab_v1/scout.py`. It does not modify `lab_v1/campaign.py`, `driver.py`,
`ledger.py`, `dataset.py`, `policy.py`, `handoff.py`, `investigation.py`, the
stage engines, `loop_v1`, `pipeline_v1` or `search_v1`.

Tests: `tests/test_intelligence_completion.py`, 80 tests, reviewed in
`tests/offline_inventory.json`. The existing intelligence, Lab, Armoury and
Search suites pass unchanged.

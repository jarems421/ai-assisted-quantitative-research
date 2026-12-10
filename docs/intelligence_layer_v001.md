# Intelligence layer V001: Scout memory, Jev and evaluation

**2026-12-10. IMPLEMENTED OFFLINE. NO PROVIDER CALL, REAL CARD, HUMAN LABEL, CAMPAIGN RUN OR AUTHORITY.**

This document records the intelligence-layer implementation requested after the
2026-12-09 research review. It is not another research report. The review is the
foundation; this is the code, the interfaces and the evaluation that follow from
it.

The package is `src/research/intelligence_v1/`. The Scout card contract and
generation lanes are extended in `src/research/lab_v1/scout.py`. Armoury keeps
its hash-chained store and gains one optional entry field. No other component
was rewritten and no campaign file was changed.

## 1. Why this layer exists

The review found that Research OS had a credible provenance and refusal spine
and almost none of a research factory. Three specific gaps drove this work:

1. Scout generated interesting mechanisms with thin measurement and source
   plans. The 17.9 versus 22.5 record is confounded, but its largest gaps were
   measurement feasibility (2.21 against 3.50) and source feasibility (2.42
   against 3.70).
2. Jev produced advisory reports that nothing consumed. The loop wrote a
   `jev/report.json` built from its own failure strings and never read it.
3. Armoury recorded outcomes but did not change the next experiment. Its
   `brief()` ignored the hypothesis argument, and a failed experiment could be
   mistaken for a false mechanism.

The layer answers these gaps with four things: generation lanes with a memory
arm, a typed derived memory that is actually queried, deterministic
interpretation with a measured baseline, and a blinded evaluation harness.

## 2. Scout: three interchangeable lanes

`lab_v1/scout.py` now declares three lanes. All return prompts and make no
provider call. Any provider's output can be ingested.

| Lane | Calls | Memory | Purpose |
| --- | --- | --- | --- |
| `FORGE_CONTROL` | 1 | None | The original FORGE approach. It stays the experimental control. |
| `FORGE_MEASURE` | 2 | Optional | Diverge to 6-8 mechanisms, then select 2-4 cards with a complete measurement plan. |
| `FORGE_M` | 2 | Required | `FORGE_MEASURE` plus a compact memory brief: closed mechanisms, prior failures, recurring blockers, unresolved questions. The compact brief is in stage 1; the full brief is in stage 2. |

`FORGE_M` refuses an empty brief (`FORGE_M_REQUIRES_MEMORY`). Without that
refusal the arm would differ from the control only by prompt length, and the
comparison would measure nothing. The brief must be a
`RESEARCH_MEMORY_BRIEF_V001` with a positive record count, a 64-hex
`brief_sha256` and a result hash on every prior record. A hand-written dict is
refused. The brief is capped at 12,000 characters. Stage 1 receives a compact
form (closed ids, prior failures, blockers, unresolved ids); stage 2 receives
the full brief. The prompt tells the model not to repeat a closed mechanism, to
avoid a recurring blocker unless it names a different source or join, and to say
which prior record a close card differs from.

`ingest()` records the lane and, when a plan is supplied, the plan hash and the
memory-brief hash in the immutable batch. A card set can therefore be traced to
the arm and prompts that produced it.

The card contract is unchanged: title, mechanism, predictor, outcome, units,
falsifier, source route, uncertainty and a measurement object with source,
field, join key, population, window, expected N, cheapest weakening check and
analyst hours. A placeholder such as `UNKNOWN` is refused.

### Criticism and refinement

`critique_request()` builds independent scientific, economic and adversarial
critic prompts over supplied cards. `ingest_critique()` refuses a finding whose
quote is not an exact substring of the named card field
(`FINDING_n_ANCHOR_MISMATCH`). A finding is `HARD` or `SOFT`; the anchor is what
stops a critic from inventing a problem.

`refine_cards()` writes one new version. Every `HARD` finding on a card needs a
recorded response with a disposition, `CHANGED` or `RETAINED`. A retained finding
needs a justification. The original card is hashed as the parent, the refined
card is written once, and the falsifier, units and measurement plan stay
mandatory. Nothing is edited in place.

### Mechanism-level duplicate and concentration report

`mechanism_report()` computes lexical pairwise similarity over title, mechanism
and outcome. It reports duplicate pairs, prior-archive matches, the duplicate
rate, the number of clusters and the largest cluster share. This is a review aid,
not semantics. The report says so: two labels can share a mechanism, and one
label can contain distinct mechanisms, so a human cluster remains necessary.

## 3. Armoury: typed memory without a second store

`intelligence_v1/knowledge.py` is a **derived, read-only index**. It reads
Armoury entries and Lab trial ledger rows, validates them and writes nothing.
The append-only records remain the source of truth. This is REC-MEM-2 and
REC-MEM-4 from the review, implemented as an extension rather than a new memory
architecture.

Every derived record carries: hypothesis id, stage, classification, fingerprint,
mechanism, predictor, outcome, family, failure class, recorded failure class and
a mismatch flag, mechanism status, measurement blockers, lesson, tags,
configuration, trial count, dataset hash, result hash, parent, source and time.

The only change to Armoury itself is one optional entry field,
`fingerprint` (64 hex). Old entries load unchanged; existing writers are
unchanged; the entry hash still covers the whole object. A caller that does not
supply it is unaffected. Measurement blockers travel as `blocker:<name>` tags,
which fit the existing tag contract.

### Failure taxonomy

`intelligence_v1/taxonomy.py` maps a recorded stage outcome to one of nine
classes:

- `MECHANISM_FALSIFIED`
- `INSUFFICIENT_STATISTICAL_EVIDENCE`
- `MEASUREMENT_FAILURE`
- `SOURCE_UNAVAILABLE`
- `MODEL_FAILURE`
- `PORTFOLIO_COST_FAILURE`
- `SELECTION_OVERFITTING`
- `ECONOMICALLY_IMMATERIAL`
- `OPERATIONAL_FAILURE`

`INTELLIGENCE_FAILURE_TAXONOMY_V002` (2026-12-10) adds one stage, `BATTLE`, and
changes no V001 label. `PROSPECTIVE_ALIGNED` is `NO_FAILURE_RECORDED`; a
discrepancy, a deterioration signal, a mixed result and an inconclusive run map
to `INSUFFICIENT_STATISTICAL_EVIDENCE`; observations without a paper account map
to `OPERATIONAL_FAILURE`. A prospective miss is never `MECHANISM_FALSIFIED`.
Battle's `feedback.jev_record` supplies the record shape this table reads.

The mapping is a fixed table over stage, classification and an optional recorded
reason code. It refuses an unknown stage or classification instead of guessing.
Only `CRUCIBLE` / `CONTRADICTED` produces `MECHANISM_FALSIFIED`. The boolean
`mechanism_falsified` is true only when the record also sets
`falsifier_observed: true`; otherwise `direction_contradicted` records the
weaker, accurate claim, and the explanation says that confounding, measurement
and sample limits remain. A `MATERIAL_` reason code produces
`ECONOMICALLY_IMMATERIAL`, so a materiality failure is not mislabelled as a
statistical or operational one. A
`NOT_SUPPORTED` result is `INSUFFICIENT_STATISTICAL_EVIDENCE` with mechanism
status `MECHANISM_NOT_TESTED`. So is a Whetstone run with too few periods, a
Temper cost failure, a source stop and an operational error. This is the review's
central distinction, enforced in code rather than prose.

### Retrieval

`Index.query(subject, budget)` ranks by five declared components: exact
fingerprint (weight 10), shared tags (2 each), shared measurement blocker (2.5
each), BM25 lexical relevance (capped at 5) and recency (0 to 1.5, by recorded
time). Every row returns its components and a `why` list. The tie-break is
hypothesis id, stage, classification, so the result is deterministic.

`Index.brief()` returns a compact brief with closed mechanisms, prior failures,
recurring blockers, blocked sources, unresolved questions with reconsideration
conditions, and conflicts. It carries a `brief_sha256` so Scout and Jev runs can
record exactly which memory they saw.

Other deterministic views: `duplicates()` for exact and near matches,
`conflicts()` for a success and a failure of the same fingerprint **at the same
stage** (a supported Crucible followed by a failed Temper is a normal funnel,
not a conflict), `unresolved()` with the conditions under which to retry (a
later success closes the question only at the same stage), `source_reliability()`
as counts only and never a rate below three attempts, `evidence_standing()` with
`TENTATIVE_ASSOCIATION` or `REPLICATED_ASSOCIATION_IN_DECLARED_SAMPLES`. There
is no `ESTABLISHED_ECONOMIC_EFFECT` label, because the data cannot support one.

## 4. Jev: deterministic interpretation with a clear boundary

Jev V002 is `intelligence_v1/jev.py`. It answers a narrow question: given one
recorded stage result and the research memory, why did it end this way, what else
could explain it, and what is the cheapest defensible next step?

`diagnose()` returns a structured object:

- `primary_failure_class` and `mechanism_status`;
- `alternative_explanations`, each with a test kind and explicitly
  `supported_by_this_record: false`;
- `design_weaknesses` detected from declared fields: ignored dependence, HAC
  across entities, missing power, missing placebo, too few folds, an embargo
  shorter than the horizon, a training-mean baseline, PBO not computed, no
  independent confirmation;
- `refinements`, each requiring a new specification and stating what it must not
  weaken;
- `follow_ups`, each with an information goal and `counts_as_trial: true`;
- `evidence` hashes, memory retrieval summary, uncertainty level and reasons;
- `advisory_only: true`, `scientific_conclusion_changed: false`,
  `authorises: []`.

It abstains when the stage, classification, result hash or evidence fields are
missing. It does not guess. It never edits a result, a spec, a trial count or a
confirmation dataset. Its declared consumers are `CAMPAIGN_REPORT`,
`SCOUT_BRIEF`, `OWNER_REVIEW_QUEUE` and `MEMORY_UPDATE_PROPOSAL`. Only
`lifecycle` composes them today. No campaign, search, loop or pipeline file
imports this package, so a campaign-side consumer and its `MEMORY_QUERY`
journal entry are an interface, not an implemented call.

### Measured against a simpler baseline

`baseline()` returns the most common failure class for the stage and ignores the
recorded classification, so it is a real comparator rather than the same table.
`compare()` takes the same records and independent human labels and reports
top-1 agreement and multi-class kappa for Jev and for the baseline. Human labels
are supplied; the module never generates them. Small n and one labeller are
described as descriptive only.

### The advisory boundary

`prepare_advisory_request()` and `import_advisory()` exist so a future language
model can add a reading without contaminating the record. The payload declares
`provider_activation: false`, `model: NOT_SELECTED` and `advisory_only: true`.
An imported reply is labelled `ADVISORY_ONLY_NOT_EVIDENCE`; it has no path into
Armoury, a human field or a campaign decision.

## 5. The feedback loop

`intelligence_v1/lifecycle.py` implements the requested cycle as explicit
handoffs:

```text
brief -> generation plan -> criticism -> refinement -> experiment declaration
      -> interpretation -> memory proposal -> next brief
```

Every step returns a trace with an input hash and an output hash. It is not a
conductor: it runs no stage, writes no Armoury entry unless the caller calls
`record_memory`, and never approves an experiment.

`declaration()` produces exactly the Lab V001 experiment shape:
`{id, hypothesis_id, family, specs, review_tier, tags, hypothesis}` with
`hypothesis` limited to mechanism, predictor and outcome. It sets
`executes: false`, `counts_as_trial: true` and names the campaign owner as the
consumer. The campaign owner still binds the plan hash, the dataset and the
budget.

`memory_entry()` produces the seven-field Armoury entry plus the optional
fingerprint, and adds `blocker:` tags. `record_memory()` appends once through the
existing writer and reports an already-recorded result hash instead of a
duplicate. Memory influence is therefore auditable: the brief hash, the query
and the appended record are all recorded.

Adaptive research stays bounded. A refinement is a new card version with
recorded responses. A follow-up is a new declared experiment that counts as a
trial. The code has no path that changes a specification after seeing a result.

## 6. Evaluation and benchmarking

`intelligence_v1/evaluation.py` declares arms, a protocol, blinding, ratings,
per-arm endpoints, a paired bootstrap by batch, retrieval relevance and a funnel.
The default state is `NOT_RUN`. A protocol proves nothing and generates nothing.

Arms: `DIRECT_LLM`, `FORGE_CONTROL`, `FORGE_MEASURE`, `FORGE_M`,
`FORGE_M_CRITIQUE`. The design in the review is 20 batches per arm, 2 cards per
batch, 40 cards per arm, two independent human raters.

Endpoints include measurement-ready rate (both raters), source feasibility,
novelty and economic significance (human 1-5), mechanism diversity and duplicate
rate, research freeze rate, investigation completion rate, diagnosis quality,
follow-up usefulness, retrieval recall/precision/MRR, and measurement-ready
cards per dollar and analyst hour. Missing inputs stay `None`/`UNKNOWN`; they
are never filled by a model.

Blinding strips the arm and batch, shuffles with a declared seed and returns a
sheet with only a key hash. The sheet carries the full measurement plan and
source route, so a rater can judge the primary endpoint. The arm key is built by
`key_for()` and kept as a separate artifact. A rating that names an arm or
declares `source: MODEL` is refused. Two distinct raters must cover every item.
The comparison uses a fixed-seed paired bootstrap over batches (1,000
resamples, 2.5 and 97.5 percentiles).

Power is stated honestly: 40 cards per arm detects only a large difference;
about 80 per arm is needed for a 20-point difference at 80% power. The binding
cost is human review, not generation.

## 7. Model registry, verified 2026-12-10

`intelligence_v1/providers.py` records list prices and limits read from the
providers' own pages on 2026-12-10. It makes no call and reads no credential.

| Model | Context / output | Input / output per 1M | Published cutoff | Adapter |
| --- | --- | --- | --- | --- |
| Claude Opus 5.5 | 1M / 128K | $4 / $20 | June 2026 | `CLAUDE_CLI` |
| GPT-6.1 Sol | 1,050,000 / 128,000 | $2 / $10 | 2026-04-30 | `CODEX_CLI` |
| Gemini 4 Argon | 1,048,576 unified | $4 / $20 since 2026-12-01 | Not stated | `GEMINI_API` |

The Gemini introductory $2/$10 ended on 2026-11-30. Any plan that still uses it
must be re-priced or refused. An entry older than 30 days resolves as
`PRICE_REVIEW_REQUIRED` and cannot be costed.

`select(role)` returns a declared default for a controlled arm, its alternatives
and `owner_activation_required: true`. The default is a policy choice, not a
measured ranking: generation and interpretation use Opus 5.5, criticism uses
GPT-6.1 Sol, so the critic is not the same model as the generator. A different
model is a new arm, never a silent swap. `ANTIGRAVITY_CONSUMER` is recorded as
always unavailable.

## 8. Interfaces

```python
from src.research.intelligence_v1 import knowledge, jev, lifecycle, evaluation, providers
from src.research.lab_v1 import scout

index = knowledge.Index.from_root("out/campaign")          # read-only, writes nothing
brief = index.brief({"text": question, "tags": tags})       # compact, hashed
plan = lifecycle.generation(batch, "FORGE_M", index=index)  # prompts only
prepared = scout.ingest(batch, stage1, stage2, out)         # supplied model output
findings = scout.ingest_critique(cards, critic_reply)       # anchored findings
refined = lifecycle.refinement(cards, findings, revised, out)
declared = lifecycle.declaration(refined_card, experiment_id="EXP-1",
                                 hypothesis_id="HYP-1", family="pass_through",
                                 specs={"crucible": "...", "whetstone": "...", "temper": "..."},
                                 fingerprint=fp)
diagnosis = lifecycle.interpretation(record, index)
proposal = lifecycle.memory_entry(diagnosis, hypothesis_id="EXP-1", lesson="...",
                                  fingerprint=fp, measurement_blockers=["valid_join"])
lifecycle.record_memory(memory, proposal)                  # Armoury writer, once
```

The CLI is `python -m src.research.intelligence_v1
taxonomy|diagnose|brief|protocol|providers|demo|check`.

## 9. What is implemented, deferred and blocked

**Implemented and tested offline:** three Scout lanes, measurement-first cards,
memory-required `FORGE_M` with the compact brief in stage 1 and lane/brief/plan
identity in the batch record, anchored two-critic review, refinement that refuses
a `CHANGED` response which does not change the named field, lexical
duplicate/concentration reporting, deterministic taxonomy with economic
immateriality, typed derived memory, stage-aware brief, duplicates, conflicts,
unresolved questions, source counts, evidence standing, Jev diagnosis with
abstention and a stage-prior baseline, advisory boundary, blinded two-rater
evaluation with a separate key, paired bootstrap, retrieval and funnel metrics,
provider registry with staleness, lifecycle traces, Lab declaration contract,
synthetic demo, 59 tests and the reviewed inventory.

**Deferred:** semantic embeddings (no labelled set and no measured benefit),
vector database (a second store with no evaluation), multi-agent ideation
(modest measured gains, seven to eight calls), retrieval-augmented literature
(licensing and concentration risks), graph operator expansion (R3 found the
connections trivial), model comparison by arm (needs identity and price
verification plus a declared spend), calibration of Jev or critics (no anchors),
and any automatic selection from memory (the review requires at least 100
measured outcomes before prioritisation).

**Externally blocked:** provider activation and spend, real generation, two
independent human raters, human novelty and relevance labels, a licensed
point-in-time panel, a real confirmation run, and a forward Battle observation.
No evaluation result can be claimed until these exist.

## 10. How to evaluate during the pilot

For the first 10 experiments:

1. Generate 2 cards per batch with `FORGE_MEASURE`. Run `FORGE_M` in parallel
   only when a memory brief has at least one matched record, and keep the briefs.
2. Send every card to both critics. Record the reject rate. A stage-2 pass that
   rejects nothing is not a filter.
3. Declare one frozen experiment per accepted card and let the campaign owner
   run it. Count every follow-up as a trial.
4. Interpret every stage result with `diagnose`. Record the human failure label
   independently and compare top-1 agreement with `compare`.
5. Append the memory proposal for every result, then check the next brief. The
   measure of useful memory is whether a later card names a blocker it avoided,
   not the archive size.

For the 100-experiment campaign:

1. Run the declared two-rater protocol on 40 cards per arm first. Do not start
   100 experiments on an unmeasured generator.
2. Report measurement-ready rate, source feasibility, duplicate rate, freeze
   rate and completion rate with the recorded denominators.
3. Use retrieval recall@k on a human-labelled query set before claiming that
   memory helps.
4. Keep `FORGE_CONTROL` as the control in every comparison. A `FORGE_M` win is a
   result about this system at this scale, not a general claim about memory.
5. Never let a model score enter the primary endpoint. Model triage may be
   reported only beside human agreement.

## 11. Limits

- Duplicate and cluster detection is lexical. It will miss synonyms and can
  group different mechanisms that share words. A human cluster is still needed.
- Jev's design weaknesses depend on the design block the caller supplies. An
  absent block produces `DESIGN_NOT_SUPPLIED`; missing keys inside a supplied
  block are reported as undeclared fields, not as guessed facts about the study.
- The failure taxonomy is a fixed table. A new stage or classification is
  refused until the table is versioned. V002 is such a version: it adds
  `BATTLE` and keeps every V001 label.
- The provider prices are list prices, not invoices. Thinking tokens,
  subscriptions and provider request counts stay `UNKNOWN`.
- No human rating exists. The evaluation module is infrastructure, not a result.
- The bridge from Scout to Lab is a declaration contract, not an executed run.
  The campaign owner must accept and validate it.
- No campaign-side consumer exists yet, so no `MEMORY_QUERY` journal entry is
  written by a real run. The interface and the trace exist; the call does not.

## 12. Ownership and integration

The concurrent engineering workstream owns campaign execution, PBO, DSR,
temporal integrity and confirmation. This layer does not edit
`lab_v1/campaign.py`, `lab_v1/driver.py`, `lab_v1/ledger.py`, `lab_v1/dataset.py`,
`lab_v1/policy.py`, `lab_v1/handoff.py`, the stage engines, `loop_v1`,
`pipeline_v1` or `search_v1`.

Required integration points:

1. **Scout to Lab**: pass `declaration()["experiment"]` into the campaign
   manifest's `experiments` list. The shape matches the validated fields.
2. **Lab to memory**: pass each stage result and its campaign id to
   `memory_entry()` and append through `record_memory()`. The Armoury writer is
   the only write path.
3. **Campaign to Jev**: pass the recorded result plus the campaign memory root
   to `diagnose()`. Jev does not open the campaign's private artifacts. The
   campaign owner should also journal the brief hash and the returned record
   hashes as a `MEMORY_QUERY` event; that event is not written by this package.
4. **Evaluation**: the campaign supplies freeze and completion flags to
   `funnel_report()`. It does not supply scores.

`AGENTS.md` was not edited in the shared worktree. The integration branch adds
the package summary and the operating boundary.

## Integration corrections (2026-12-10)

- `Index.from_paths` reads campaign ledger rows. A Temper row takes its
  classification from `parameters.classification`, not only from the outer
  `outcome`. A tuning row with no scientific classification is counted as
  `skipped`, never fatal. Before this, `Index.from_root(campaign_root)` raised
  `KNOWLEDGE_UNMAPPED:TEMPER:PASS`.
- The taxonomy is authoritative. A stored `failure_class` is kept as
  `recorded_failure_class` with `failure_class_mismatch`; it can no longer turn
  an uninformative test into `MECHANISM_FALSIFIED` in a brief or a query.
- `Scout._check_brief` recomputes `brief_sha256` from the brief body. A forged
  hash is refused with `FORGE_M_BRIEF_HASH_MISMATCH`.
- `jev.compare` accepts an abstained diagnosis. An abstention is a top-1 miss
  and is excluded from kappa; it is no longer a `TypeError`.
- `evaluation.ingest_ratings` requires `source: HUMAN`. `AI`, `MODEL` or any
  other string is refused, not silently accepted.
- `lifecycle.declaration` bounds the family name so the derived
  `family:<name>` tag stays within the campaign's 60-character tag limit.

Nothing here claims that the intelligence layer improves research. The
blinded evaluation remains `NOT_RUN` because no human labels exist.

## Completion (2026-12-10)

Four disconnections recorded above are now implemented in
`docs/intelligence_loop_v001.md`: the operational Scout workflow and its
validated handoff (`operational.py`), four Jev consumers with an enforced
advisory guard (`consumers.py`), bounded adaptive children with parent links,
budgets and confirmation isolation (`adaptation.py`), and three executable
comparisons with a two-investigation demonstration (`comparison.py`).

Two statements above are superseded. "Only `lifecycle` composes them today" is
no longer true: `consumers.compose` is an implemented consumer path. `DIRECT_LLM`
is no longer `DECLARED_ONLY`; it is an implemented single-call lane. Everything
else stands, including the absence of a provider call, a human label and a
measured result.

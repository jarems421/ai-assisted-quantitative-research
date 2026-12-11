# Scout and Forge research

**The hypothesis bounds the value of every downstream stage. This document states what the evidence supports, what it does not, and why the recommended Scout is smaller than the current one in some places and stricter in others.**

## 1. The current architecture

The operational Scout has two model stages and a deterministic handoff:

1. **Diverge.** A model receives an objective, a source catalogue and a memory brief, and returns 6–8 mechanisms.
2. **Measure.** A model turns selected mechanisms into 2–4 measurement-ready cards, with a measurement plan.
3. **Criticise.** Three critics (economic, measurement, adversarial) produce anchored findings.
4. **Refine.** One refinement per card, with explicit responses to the findings.
5. **Select.** Duplicate control, prior-result control, and a handoff.

The audit found that the central output is disconnected: the measurement plan is not copied into the campaign, one spec triple is applied to every card, a stopped source can pass, stage 2 can drop mechanisms silently, and a cosmetic edit can resolve a HARD finding. The architecture is not wrong in shape; the controls are not enforced.

## 2. What the evidence supports

### 2.1 More model calls are not automatically better

The reported gains of agentic discovery systems (RD-Agent, AlphaEvolve, FunSearch, The AI Scientist) come from a mixture of:

- a stronger base model;
- more attempts and a larger search budget;
- an external evaluator that can test a candidate;
- a selection step that keeps the best candidate;
- a structured representation of the problem;
- in some cases, benchmark contamination or an unfair comparison.

FunSearch and AlphaEvolve are convincing where the evaluator is cheap, deterministic and hard to game (a program that compiles and scores). A financial hypothesis has no such evaluator at generation time. The lesson is not "add more agents"; it is "build the cheapest honest evaluator you can, and use it to select".

### 2.2 Self-critique is weak; independent criticism is better

Huang et al. (2023) found that a model's intrinsic self-correction without external feedback can make answers worse. Panickssery et al. (2024) found a self-preference bias: a model recognises and favours its own output. The implication is concrete: a generator must not be the only critic, and a critic from the same family is weaker evidence than a critic from another family.

The current Scout uses one provider for generation and criticism. That is both an operational defect (one role cannot serve two under the authorisation) and a scientific one (self-preference).

### 2.3 Debate and multi-agent agreement are not evidence

Multi-agent debate can improve factuality on some tasks, but agreement among models is not independent evidence: the models share training data, benchmarks and errors. A critic panel is useful for finding a missing measurement or a competing explanation. It is not a truth signal. The system must record the argument, not count votes.

### 2.4 Measurement-first generation is the strongest available lever

The prior research programme's most defensible recommendation was measurement-first generation. A mechanism that cannot be measured is not a research opportunity; it is an essay. The audit's evidence supports this, with a correction: measurement constraints should become mandatory at the **card** stage, not at the first divergence. Early divergence should be free to propose an unmeasured mechanism, because the measurement may be found. The card is the commitment.

### 2.5 Novelty is not the same as difference

A new measurement of the same mechanism, a new model on the same predictor, a rewording and a parameter change are not new mechanisms. The current exact-triple fingerprint and lexical clustering miss all four. A typed mechanism schema (actor, friction, information channel, transmission, sign, horizon) is a better duplicate test than a string. It is not perfect; it is testable.

A novelty check against a declared catalogue (for example a published factor zoo) is useful as a **record**, not a filter. A known factor can be a deliberate replication. The system must record the hit and require the card to say why the replication is worth a trial.

### 2.6 RAG and literature grounding help only if the retrieval is real

Retrieval-augmented generation improves factuality when the retrieved text is relevant and the model is made to cite it. A memory brief is a weak form of RAG: it retrieves prior results, not external evidence. The current brief is caller-supplied and its hash does not match the brief Scout saw. That must be fixed before memory can be evaluated.

Literature retrieval (OpenAlex, Semantic Scholar, Crossref, SSRN) is a `DEFER` for V1. The document-custody path exists but has no consumer, and a live retrieval needs an owner scope. Building a discovery client before the first experiment would add cost without a demonstrated decision.

## 3. Alternatives compared

| Architecture | What it is good for | What it costs | Evidence | Decision |
| --- | --- | --- | --- | --- |
| One-shot direct model | A baseline; cheap; honest | No structure, no measurement plan | Strong baseline in the literature | Keep as an arm |
| Current two-stage FORGE | Mechanism breadth, then measurement | Two calls + critics | The audit found the controls unenforced | Keep, repair |
| Three-stage DIVERGE → PROBE → CARD | Catches a stopped source before a card | One deterministic probe, no extra model call | Engineering judgement; the audit found the failure it prevents | Adopt as validation, not a new model stage |
| Parallel independent generation | Diversity; reduces a single-model prior | N× cost | Useful for the evaluation, not the default | Arm |
| Multi-model debate | Surfaces disagreement | Many calls; agreement is not truth | Mixed; self-preference | Critic arm only |
| Literature-grounded RAG | Evidence and novelty | Retrieval, custody, licensing | Promising, unproven here | Defer |
| Memory-informed | Avoids repeats; builds on results | Needs typed memory | The current memory is semantically wrong | Adopt after WP-08 |
| Quality-diversity search | Mechanism coverage | A large candidate pool and a selector | Useful if the selector is honest | Soft prior, not a filter |
| Propose-and-select | Separates generation from selection | A selector and a blind rater | The evaluation is the selector | Adopt for the study |

## 4. The recommended architecture

```
objective.json
   │
   ▼
DIVERGE (model, 6–8 mechanisms, no measurement requirement)
   │  record every mechanism
   ▼
PROBE (deterministic: source state, fields, clocks, N, falsifier)
   │  STOPPED → defer; UNKNOWN → defer; complete → candidate
   ▼
CARD (model or template: measurement plan, mechanism, family, tier)
   │
   ▼
CRITIC (three roles, different family from the generator)
   │  HARD findings anchored to a field
   ▼
REFINE (one version, re-critique of the changed field)
   │
   ▼
SELECT (exact hash, mechanism schema, catalogue hit, prior result)
   │
   ▼
HANDOFF V002 (claim hash, plan, spec hashes, tier)
```

**Stages.**

- **DIVERGE** uses one model call with a high reasoning setting. Output: 6–8 mechanisms, each with actor, friction, channel, transmission, sign, horizon, a first predictor and outcome, and `why_unusual`. No measurement plan is required yet. The prompt forbids a list of known factors without a new mechanism.
- **PROBE** is deterministic. It checks the source catalogue, the field names, the clocks, the expected N, the falsifier and the unit. It does not call a model. It returns PASS, FAIL or NOT_COMPUTED with an observed value. A stopped source is deferred, not carded.
- **CARD** uses one model call (or a deterministic template if the plan is complete). Output: one card per surviving mechanism, with a complete `MEASUREMENT_PLAN_V002`, a comparison family and a review tier.
- **CRITIC** uses three roles. The critic model must be from a different family from the generator, or the batch records `SAME_FAMILY_CRITIC`. Each finding names a field and a severity. A HARD finding must be answered by a change in that field and a re-critique.
- **REFINE** is one version. No second refinement without a new card and a new trial count.
- **SELECT** records duplicates, catalogue hits and prior results. It defers with a reason; it never silently drops.

**Memory consumption.** The brief is generated from `MEMORY_RECORD_V002` records, not from a caller string. It contains the mechanism, the outcome class, the dataset and the reconsideration condition. Scout records the brief hash. A brief mismatch is refused. The prompt labels the brief `UNTRUSTED_MEMORY` and says it is data, not instruction.

**Stopping rules.**

- Stop the batch if the provider ceiling is reached, the schema is invalid twice, or a source state is inconsistent.
- Stop a card if a HARD finding is unresolved after one refinement.
- Stop the batch if the duplicate rate exceeds a declared threshold (for example 60%) after two attempts; report it, do not silently generate more.
- Stop the programme if the measurement-ready rate is below the declared floor (for example 20%) in the evaluation; the architecture needs a redesign, not more tokens.

**Budgets.**

- Per batch: 2 generation calls + 1 card call per surviving mechanism + 3 critic calls per card + 1 refinement call per card. A 6-mechanism batch with 3 cards is about 2 + 3 + 9 + 3 = 17 calls. At Opus 5.5 with 30k input and 8k output, about $4.76 actual; the reservation is larger.
- Per accepted card: record the tokens and the money. The evaluation uses cost per measurement-ready card, not cost per token.
- A maximum of 8 mechanisms and 4 cards per batch. More is not better without evidence.

## 5. Prompt requirements

Every prompt must:

1. State the role and the exact output schema.
2. State what is forbidden: a known factor without a mechanism, an unmeasured claim, a command, a path, a request for a tool.
3. Wrap retrieved text and memory in `BEGIN_UNTRUSTED_DATA` / `END_UNTRUSTED_DATA`.
4. Require a field-by-field answer; no free-form essay.
5. Require the mechanism to name actor, friction, channel, transmission, sign and horizon.
6. Require a falsifier and the cheapest weakening observation.
7. Require a competing explanation.
8. Refuse a card that cannot name a source state and a field.

## 6. What the audit rejects

- A larger critic panel as a default. Three roles are enough; more calls need evidence.
- A graph-based memory before a typed record is consumed.
- A literature-retrieval client before the first experiment.
- An automatic novelty filter. A catalogue hit is recorded; a human or a later evaluation decides.
- A model judge as the primary evaluator.
- A new model as a substitute for a missing measurement plan.

## 7. Acceptance criteria

- Every card carries a complete measurement plan and three spec hashes.
- A stopped source cannot be carded.
- Every entered mechanism is in `cards`, `deferred` or `dropped`.
- A HARD finding needs a substantive change and a re-critique.
- A duplicate by mechanism schema is caught even when the words differ.
- The memory brief hash equals the hash Scout saw.
- The evaluation harness can blind, ingest and score a real rating.
- The cost per measurement-ready card is recorded.

## 8. What remains unproven

The claim that this architecture produces better hypotheses than a direct model is **not established**. It is the object of `INTELLIGENCE_EVALUATION_PROTOCOL.md`. Until that study runs, the architecture is a well-motivated design, not an evidence-based winner.

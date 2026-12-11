# Intelligence evaluation protocol

**This study chooses the model stack and tests whether memory and criticism improve research. It has not run. No winner is declared.**

## 1. Question

At equal compute, does any generation architecture produce a higher rate of measurement-ready, economically plausible and genuinely distinct cards than a direct frontier-model baseline? And does memory improve that rate?

The study is Objective B of the programme. It runs at the card stage. It does not need a campaign, a portfolio or a market result.

## 2. Arms

Eight arms. Drop an arm only with a written reason.

| Arm | Generation | Criticism | Memory | Purpose |
| --- | --- | --- | --- | --- |
| A1 | Direct GPT-6.2 Astra | none | off | Frontier baseline |
| A2 | Direct Claude Opus 5.5 | none | off | Frontier baseline, cheaper |
| A3 | Direct Gemini 4 Carbon | none | off | Third-family baseline |
| A4 | FORGE_CONTROL (two-stage) | none | off | The current lane without critics |
| A5 | FORGE_MEASURE | none | off | Measurement-first |
| A6 | FORGE_M | three critics | off | The current full lane |
| A7 | FORGE_M | three critics, cross-family | on | Memory and independent criticism |
| A8 | FORGE_M | three critics, cross-family | off | Memory contrast against A7 |

A1–A3 are direct prompts with the same objective and output schema as A4. A4–A6 isolate the lane. A7–A8 isolate memory.

**Dropped:** a multi-model debate arm (it is a criticism variant of A6, not a separate architecture); a RAG arm (no live retrieval is authorised); a graph-memory arm (no live consumer).

## 3. Unit and sample

- Unit: one card.
- Per arm: 150 cards from 30 objectives (5 cards per objective). Objectives are sampled from a declared pool before the run.
- The same 30 objectives are used in every arm, with the same source catalogue and the same token budget.
- A batch is one objective × one arm. Cards within a batch are correlated; the analysis clusters by batch.

**Power.** A 20-percentage-point difference in the measurement-ready rate needs about 90 cards per arm at 80% power and α=0.05 (two-sided), before clustering. With an intra-batch correlation of 0.1 and five cards per batch, the design effect is `1 + (5−1)×0.1 = 1.4`, so about 126 cards per arm. **150 per arm** gives a margin. The protocol computes this from the observed ICC; it does not use a hand-written sentence.

A smaller difference (10 points) needs about 350 per arm. The study is not powered for 10 points. Do not claim one.

## 4. Primary endpoint

**Measurement-ready rate**: the proportion of cards that two independent raters score 3 or 4 on a four-point readiness scale, where:

- 4 = a competent analyst could run it tomorrow with the named data;
- 3 = runnable after one small clarification;
- 2 = the mechanism is clear but a field, clock or join is missing;
- 1 = the mechanism is unclear or the measurement is not feasible;
- 0 = not a research hypothesis.

Both raters must score ≥3. A disagreement is adjudicated by a third named human before the analysis. The adjudicator does not see the arm.

## 5. Secondary endpoints

- Economic plausibility (1–5).
- Originality (1–5), with a catalogue-hit flag.
- Mechanism diversity (classes per batch; distinct mechanisms).
- Feasibility (fields, clocks, joins, N).
- Falsifiability (a named weakening observation).
- Duplicate rate (exact, schema, paraphrase).
- Critique quality (anchored, actionable, correct).
- Refinement gain (before/after readiness).
- Cost per card, per ready card and per batch.
- Analyst minutes per card.
- Later usefulness (does a card enter a campaign and complete?).

## 6. Equal-compute control

- The same token budget per objective, computed from the model's list price and a declared output cap.
- The same number of **generation** calls: one per objective for A1–A4; two for A5–A8 (diverge and card).
- Criticism calls are additional and are recorded. The primary comparison A6 vs A4 is therefore not equal-call; it is equal **generation** with a declared extra budget. A secondary comparison uses a fixed total token budget and lets each arm spend it as it chooses.
- A model that uses more thinking tokens is not penalised; the cost is recorded.

## 7. Blinding

- The rater sheet uses `item_id = HMAC(secret, card_sha256)`. The secret is held by the owner, not the rater.
- The sheet carries no seed, no arm, no model name, no batch order.
- Cards are rendered with one normaliser: same headings, same length limit, no model-specific formatting.
- A sealed arm key maps item to arm. It is opened after the ratings are frozen.
- An arm-guess probe asks each rater to guess the arm for 20 items. Accuracy near chance is required; above 60% is a blinding failure.

## 8. Raters

- Two independent humans. They do not see any model output before the anchors.
- Five anchor cards with owner-written labels, discussed once.
- Each rater scores all 1,200 cards (8 arms × 150), in a random order, over several sessions.
- Minutes per card are recorded.
- A third named adjudicator resolves disagreements.
- Reliability: pooled kappa and AC1, with a 0.6 gate. If the gate fails, the study is `UNRELIABLE`, not a winner.

No rating exists today. The protocol cannot be completed by an assistant.

## 9. Analysis

- Intention-to-treat: a missing required card scores zero.
- Primary: a sign-flip permutation test over batches, paired by objective, with Holm over at most three contrasts:
  1. A7 vs A8 (memory).
  2. A6 vs A4 (critique and measurement).
  3. The best two frontier arms vs each other (stack).
- Secondary: descriptive with intervals; no p-value fishing.
- Report the absolute rate, the difference, the 95% interval and the cost per ready card.
- An arm that fails to deliver a batch is `ARM_FAILED` and scores zero for that batch. It is not dropped.
- A model judge may triage, never replace a human rating. Its agreement with humans is reported.

## 10. What result changes the stack

- A 20-point primary gain at an accepted cost, with the interval excluding zero, changes the default.
- Equal quality at a materially lower cost changes the default to the cheaper arm.
- A memory gain of 10 points or more, with the interval excluding zero, makes memory a default.
- A null or a reversed result is recorded. It does not become a reason to add more calls.

No single arm, no single objective and no post-hoc subgroup declares a winner.

## 11. Cost

1,200 cards × 2 calls (generation and critic) = 2,400 calls. At an average of $0.30 per call, about **$720**. At $0.60, about **$1,440**. Add refinement and failures: **$900–$1,800**. Rater time is separate and is not assumed free.

## 12. Preregistration

Before the first card:

1. The objective pool and the five cards per objective.
2. The arms, models, reasoning and output caps.
3. The token budget.
4. The primary endpoint and the three contrasts.
5. The power calculation and the ICC assumption.
6. The blinding key procedure.
7. The rater anchors.
8. The analysis code path.

A change after the first rating is a new study.

## 13. What the study cannot show

- That a model is generally better at research.
- That a mechanism is real.
- That memory improves scientific truth.
- That a 10-point difference exists at this sample size.

It can show that, on this objective pool, at this budget, with these raters, one architecture produced more cards that a human judged runnable. That is a useful, bounded result.

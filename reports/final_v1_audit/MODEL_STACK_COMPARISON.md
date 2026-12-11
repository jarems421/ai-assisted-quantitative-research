# Model stack comparison

**Verified 2026-12-10 from official provider pages. Prices change. No live evaluation has run. The stack is provisional.**

## 1. Verified facts

| Model | ID | Status | Context | Max output | Price in/out | Reasoning | Cutoff |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6.2 Astra | `gpt-6.2-astra` | Active, 2026-11-17 | 1.05M | 128K | $8 / $40 | low, medium, high, xhigh, max; rejects `none` | 2026-05-18 |
| GPT-6.2 Sol | `gpt-6.2-sol` | Active | 1.05M | 128K | $2 / $10 | same | 2026-06-01 |
| GPT-6.1 Sol | `gpt-6.1-sol` | Active | 1.05M | 128K | $2 / $10 | no `none`/`minimal` | — |
| Claude Opus 5.5 | `claude-opus-5-5` | Active, 2026-09-22 | 1M | 128K | $4 / $20 | adaptive, default `medium` | Jun 2026 |
| Claude Fable 5.2 | `claude-fable-5-2` | Active | 1M | 128K | $8 / $40 | adaptive, default `high` | Jun 2026 |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | Active | 1M | 128K | $2 / $10 | adaptive, default `high` | — |
| Claude Haiku 5.5 | `claude-haiku-5-5` | Active | 1M | 128K | from $0.10 / $0.50 | adaptive, default `medium` | — |
| Gemini 4 Carbon | `gemini-4-carbon` | Active | 1,048,576 | 64K default / 1M | $2/$10 intro (2026-11-10) or $4/$20 | thinking low/medium/high | Mar 2026 |
| Gemini 4 Argon | `gemini-4-argon` | **Deprecated** | 1,048,576 | 1M | — | — | — |

Sources: OpenAI models and pricing pages; Anthropic models overview; Google AI Studio models and DeepMind Carbon card; Vertex Argon page. Access date 2026-12-10.

**Argon.** AI Studio says it is deprecated and reroutes to `gemini-4-carbon` on 2026-12-15 at Carbon rates. The Vertex page still lists Argon GA with a retirement date of 2027-10-13. The conflict is real. The registry must record both surfaces and refuse Argon for new work. The owner named Argon; the better current choice is Carbon, with the price verified at activation.

**Price conflict.** The Carbon launch post (2026-11-10) says $2/$10, the same introductory price as Argon. Another Google page in the audit records $4/$20. Do not assume. Verify at activation and record the date.

## 2. What the facts do and do not establish

They establish: identifiers, availability, context, output limits, list prices, reasoning settings, knowledge cutoffs.

They do **not** establish: which model writes a better economic mechanism, which is less sycophantic, which is better at measurement design, or which produces fewer duplicates. Those are empirical questions. No benchmark in this audit measures them for Research OS, and a general benchmark is not a substitute.

## 3. Role allocation

The allocation is a prior, not a finding.

| Role | Primary | Alternative | Reasoning | Why |
| --- | --- | --- | --- | --- |
| Mechanism discovery | Opus 5.5 | GPT-6.2 Astra | high | Broad economic reasoning at half Astra's price; strong long-context synthesis |
| Economic criticism | GPT-6.2 Astra | Opus 5.5 | high | A different family from the generator; Astra is the strongest general reasoner in the verified set |
| Measurement design | GPT-6.2 Sol | Sonnet 5.5 | medium | Structured extraction; cheap |
| Adversarial criticism | GPT-6.2 Astra or Gemini 4 Carbon | Opus 5.5 | high | Different family; seeks the cheapest weakening observation |
| Refinement | Opus 5.5 | Sonnet 5.5 | medium | Same family as the generator is acceptable here |
| Prioritisation | Opus 5.5 | Sol | medium | Judgement over a small set |
| Jev interpretation | Opus 5.5 | Sol | medium | Advisory only; evidence references |
| Summarisation | Haiku 5.5 | Sol | low | High volume |

**Do not** use one model for generation and adversarial criticism. Self-preference is documented. If you must, record `SAME_FAMILY_CRITIC`.

**Do not** use a subscription CLI for a batch. Anthropic and OpenAI documentation recommends API keys for automation. Consumer plans are sized for ordinary individual use. Use API keys.

## 4. Cost arithmetic

Per Scout call at Opus 5.5 with 30k input and an 8k output cap:

`30,000 × $4/1M + 8,000 × $20/1M = $0.12 + $0.16 = $0.28`

A six-call batch: **$1.68**. The worst-case reservation with a 128k output cap: `6 × ($0.12 + $2.56) = $16.08`.

At Astra $8/$40, the same call is `$0.24 + $0.32 = $0.56`. Six calls: **$3.36**; the 128k reservation is `6 × ($0.24 + $5.12) = $32.16`.

At Sol $2/$10: `$0.06 + $0.08 = $0.14` per call; six calls **$0.84**.

**Evaluation.** Eight arms × 150 cards × (1 generation + 1 critic) = 2,400 calls. At an average of $0.30 per call, about **$720**. At $0.60, about **$1,440**. Add refinement and failures: **$900–$1,800**. This is an order of magnitude, not a quote. The protocol computes the exact number from the declared mix.

## 5. The economical default and the high-compute configuration

**Economical default (first pilot):**

- Generation: Opus 5.5, `high`, 8k cap.
- Criticism: Sol, `high`, 4k cap (different family, cheaper) — but a weaker critic may miss a measurement defect. Test it.
- Measurement: Sol, `medium`, 4k.
- Refinement: Opus 5.5, `medium`, 6k.
- Jev: Sol, `medium`, 4k.
- Estimated cost per batch: about $2–$4 actual.

**High-compute configuration (evaluation arm, not default):**

- Generation: Astra, `high`, 8k.
- Criticism: Opus 5.5, `high`, 4k.
- Measurement: Opus 5.5, `medium`, 4k.
- Refinement: Astra, `medium`, 6k.
- Estimated cost per batch: about $5–$10 actual.

The difference is a hypothesis. The evaluation must show whether it buys a higher measurement-ready rate, a lower duplicate rate or a better critique. If it does not, the economical default wins.

## 6. What the owner asked about

- **GPT-6.2** exists: Astra and Sol. The registry had GPT-6.1 Sol only. Current choice: Astra for the high-compute arm, Sol for extraction.
- **Claude Opus 5.5** exists: `claude-opus-5-5`, $4/$20. It is a strong default for generation.
- **Gemini 4 Argon** exists but is deprecated on AI Studio from 2026-12-15. Use `gemini-4-carbon`, and verify the price.
- **Fable 5.2** exists at $8/$40. It is a high-cost alternative, not an obvious default.
- **Haiku 5.5** is the cheap summariser.

## 7. What would change the decision

The evaluation in `INTELLIGENCE_EVALUATION_PROTOCOL.md`. It measures measurement-ready rate, originality, mechanism diversity, feasibility, duplicate rate and cost per usable card at equal compute. A model that is 20 points better on the primary endpoint, at a cost the owner accepts, wins. A model that is cheaper with no quality loss wins the default.

Until then:

- The stack is **provisional**.
- No production claim depends on it.
- The provider set must make a swap a configuration change, not a code change.
- A model returned by the vendor must equal the model authorised. An alias is not a swap.

## 8. Limitations

- General benchmarks do not measure Research OS quality.
- Knowledge cutoffs (May/June 2026) mean the models may not know a very recent factor or dataset. That is a reason to check novelty externally, not to trust the model's memory.
- Prices and availability change. The registry has a verification date and refuses a stale entry.
- No live call was made in this audit. The first smoke test is an owner act.

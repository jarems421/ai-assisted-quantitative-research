# Provider activation plan

**All model facts were checked on 2026-12-10. Prices change. Re-verify before you authorize a batch.**

## 1. What activation requires

After the implementation programme, activation is:

1. A `PROVIDER_ROUTING_V002` file with one route per role and a ceiling.
2. Three credentials in the OS environment (or an owner-controlled store).
3. A provider-side hard spend limit.
4. Three smoke receipts.
5. An owner decision on the first batch budget.

It is not "one authorisation record plus one environment variable". That claim was false: there was no vendor transport, one role could not serve two, and the returned model was never checked.

## 2. Verified model facts

| Provider | Model ID | Status | Context / output | Price in/out per MTok | Notes |
| --- | --- | --- | --- | --- | --- |
| OpenAI | `gpt-6.2-astra` | Active, released 2026-11-17 | 1.05M / 128K | $8 / $40 | Reasoning low…max; rejects `none`; cutoff 2026-05-18 |
| OpenAI | `gpt-6.2-sol` | Active | 1.05M / 128K | $2 / $10 | Cutoff 2026-06-01; rejects `none` |
| OpenAI | `gpt-6.1-sol` | Active | 1.05M / 128K | $2 / $10 | Predecessor; keep for replay, not new work |
| Anthropic | `claude-opus-5-5` | Active, released 2026-09-22 | 1M / 128K | $4 / $20 | Adaptive thinking always on; default effort `medium`; cutoff Jun 2026 |
| Anthropic | `claude-fable-5-2` | Active | 1M / 128K | $8 / $40 | Default effort `high` |
| Anthropic | `claude-sonnet-5-5` | Active | 1M / 128K | $2 / $10 | |
| Anthropic | `claude-haiku-5-5` | Active | 1M / 128K | from $0.10 / $0.50 | High-volume extraction |
| Google | `gemini-4-carbon` | Active | 1,048,576 | $2/$10 introductory (2026-11-10) or $4/$20 (another page) | **Price conflict: verify at activation.** Cutoff Mar 2026 |
| Google | `gemini-4-argon` | **Deprecated** | — | — | AI Studio reroutes to Carbon on 2026-12-15; Vertex lists GA to 2027-10-13. Do not use for new work |

Sources: `developers.openai.com/api/docs/models`, `platform.claude.com/docs/en/models/overview`, `aistudio.google.com/docs/models`, `deepmind.google/models/model-cards/gemini-4-carbon/`, `docs.cloud.google.com/.../gemini/4-argon`. Access date 2026-12-10.

**Registration is not live compatibility.** A smoke test is the proof. A model page is a fact about a page.

## 3. Provisional routing

The stack is provisional until `INTELLIGENCE_EVALUATION_PROTOCOL.md` runs. These routes are the default for the first batch.

| Role | Primary | Reasoning | Output cap | Why |
| --- | --- | --- | --- | --- |
| GENERATION | `claude-opus-5-5` | `high` | 8,000 | Strong agentic and economic reasoning at $4/$20; cheaper than Astra |
| GENERATION (high-compute arm) | `gpt-6.2-astra` | `high` | 8,000 | Frontier capability; use for the comparison arm |
| CRITIC | `gpt-6.2-astra` or `gemini-4-carbon` | `high` | 4,000 | A different family from the generator reduces self-preference |
| REFINEMENT | `claude-opus-5-5` | `medium` | 6,000 | Same family as the generator is acceptable for refinement, not for criticism |
| MEASUREMENT | `gpt-6.2-sol` or `claude-sonnet-5-5` | `medium` | 4,000 | Structured extraction, cheaper |
| JEV_INTERPRETATION | `claude-opus-5-5` or `gpt-6.2-sol` | `medium` | 4,000 | Advisory only; evidence references |
| SUMMARISATION | `claude-haiku-5-5` or `gpt-6.2-sol` | `low` | 2,000 | High volume |

Do not use the same model for generation and adversarial criticism unless the batch records `SAME_FAMILY_CRITIC` as a limitation.

## 4. Ceilings

Start small and raise only with a recorded reason.

| Field | First smoke | First Scout batch | Evaluation |
| --- | --- | --- | --- |
| `max_calls` | 1 per route | 6 | 8 arms × 150 cards |
| `max_tokens` | 4,000 | 200,000 | compute from the plan |
| `max_usd` | 1.00 per route | 25.00 | compute from the plan |
| `max_retries` | 0 | 1 | 1 |
| `timeout_s` | 60 | 180 | 180 |
| `max_output_tokens` | 256 | 8,000 | 4,000–8,000 |

The reservation is `(1 + max_retries) × worst_case`. With one retry, the ceiling must cover two calls.

**Cost arithmetic example, not a quote.** Six calls at Opus 5.5 with 30k input and an 8k output cap: `6 × (30,000 × $4/1M + 8,000 × $20/1M) = 6 × ($0.12 + $0.16) = $1.68`. The worst-case reservation with a 128k cap is `6 × ($0.12 + $2.56) = $16.08`. Declare the output cap; do not rely on the reserve.

## 5. Credentials

| Adapter | Variable | Where |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | Anthropic | OS user environment or an owner-controlled secret store |
| `OPENAI_API_KEY` | OpenAI | Same |
| `GEMINI_API_KEY` | Google | Same |

- Never in the repository, a `.env` committed to git, a log, an audit record or a replay file.
- The audit record stores the variable **name**, never the value.
- The `credential_envs` allowlist is per adapter. A name outside it is refused.
- Set a provider-side hard limit before the first batch. The code ceiling is a second line of defence, not the first.
- Rotate a key if it appears in a transcript, a screenshot or a commit.

## 6. Terms

- Anthropic and OpenAI documentation recommends API keys for automation and for programmatic CLI workflows. Consumer subscription plans are sized for ordinary individual use. A 100-experiment batch is not obviously ordinary use.
- Use API keys for the programme. Use a subscription CLI only for attended pilot work, with `charge: UNKNOWN` recorded.
- Google's consumer Antigravity route is not a supported third-party API. Do not wrap it.
- Data retention: the vendor pages differ. Do not send licensed data to any provider without a disclosure decision (WP-22). Public or synthetic metadata is the default.

## 7. Smoke tests

### Fixture (CI, every commit)

- A `TransportFixture` returns a schema-valid JSON body, a usage block and a `model_returned` equal to the authorised model.
- Assert: role, identity, schema, usage, reservation and replay.
- No network.

### Live (owner, once per vendor)

1. Send one structured request: "Return a JSON object with `status: \"ok\"` and the model id you are."
2. `max_output_tokens=256`, `max_usd=1.00`, no retry.
3. Assert HTTP success, `model_returned == authorised`, schema valid, usage present, elapsed < timeout.
4. Send one deliberately invalid schema request. Assert a refusal, not a repair.
5. Replay the recorded reply. Assert the same body and no second call.
6. Write a smoke receipt: `{vendor, model, date, request_sha256, usage, cost, result, limitation}`. No prompt body, no credential.

### What each smoke proves

| Test | Proves |
| --- | --- |
| Identity | The vendor served the model you authorised |
| Schema | Structured output works or is refused |
| Usage | Token accounting is reported |
| Ceiling | A low ceiling refuses before dispatch |
| Replay | A run is reproducible without a second call |
| Refusal | An invalid request does not become a fabricated answer |

A smoke does **not** prove research quality. It proves the pipe.

## 8. Activation checklist

- [ ] The model ID and price page is open, dated and saved.
- [ ] `gemini-4-argon` is not in a new route.
- [ ] The Carbon price conflict is resolved in writing.
- [ ] The route file has a role for every call.
- [ ] Every route has `max_output_tokens`.
- [ ] The ceiling covers `(1+retries) × worst`.
- [ ] The credential is in the OS store, not the repo.
- [ ] A provider-side hard limit is set.
- [ ] The fixture smoke passes.
- [ ] Three live receipts exist (or the owner has recorded why not).
- [ ] No licensed data is in a prompt.
- [ ] The first batch budget is written down.

## 9. What remains external

- The credentials.
- The provider-side limit.
- The spend approval.
- The three live receipts.
- The decision on the model stack, which needs the evaluation.

The code must be ready so that these are the only steps. The audit cannot take them.

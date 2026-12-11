# Provider and Jev specification

**One provider layer. One Jev advisory path. No fallback. No caller transport in production.**

## 1. The problem this solves

The audited layer is a budget-and-audit skeleton with no live capability:

- `AuthorisedProvider` calls a caller-supplied callable; no vendor transport exists.
- One authorisation carries one role; Scout uses `GENERATION` and `CRITIC`.
- The retry loop reserves one call and can dispatch three.
- The returned model is never checked; the audit asserts the authorised model.
- Ceilings live in the object; a second process gets a fresh budget.
- Jev prepares and imports advice, but has no dispatcher; a second TypeSafe path has its own key.

## 2. The architecture

```
PROVIDER_ROUTING_V002
   │  roles -> (adapter, model, reasoning, max_output_tokens)
   ▼
ProviderSet
   ├─ AnthropicTransport  (Messages API, output_config, structured output)
   ├─ OpenAITransport     (Responses API, text.format json_schema)
   ├─ GeminiTransport     (generateContent, thinkingConfig, responseSchema)
   └─ FixtureTransport    (kind: TEST_FIXTURE only)
   │
   ├─ SpendLedger (cross-process lock, append-only)
   ├─ CallAudit   (metadata only)
   └─ ReplayStore (request hash -> recorded reply)
```

## 3. Authorisation and routing

`PROVIDER_ROUTING_V002` is owner-written. It names:

- `routes`: for each role, one or more `{adapter, model_id, reasoning, max_output_tokens}`.
- `ceilings`: `max_calls`, `max_tokens`, `max_usd`, `max_retries`, `timeout_s`.
- `credential_envs`: one allowed variable per adapter.

A role is required. There is no default. `ProviderSet.complete(prompt, role=...)` chooses the route. A role with no route is `PROVIDER_ROLE_NOT_AUTHORISED`.

A model entry is `ACTIVE`, `DEPRECATED` or `ALIAS_ROUTED`. A new authorisation refuses the last two. `gemini-4-argon` is `DEPRECATED`.

## 4. Transports

### Anthropic Messages

- Endpoint: the documented Messages API.
- Reasoning: `output_config.effort` in {low, medium, high, xhigh, max}. Opus 5.5 default `medium`; adaptive thinking always on; `thinking: disabled` is a 400.
- Structured output: `output_config.format = {type: "json_schema", schema}` with `additionalProperties: false`; no recursive schema; no `oneOf`.
- Thinking tokens count toward `max_tokens`.
- A refusal is a content item, not schema-valid. Treat it as `PROVIDER_REFUSAL`.

### OpenAI Responses

- Endpoint: the Responses API.
- Reasoning: `reasoning.effort` in {low, medium, high, xhigh, max}; GPT-6.2 rejects `none`.
- Structured output: `text.format = {type: "json_schema", name, strict: true, schema}`.
- An incomplete response is `PROVIDER_INCOMPLETE`, never a repair.
- Use Responses for tool calling; generation has no tools.

### Gemini generateContent

- Endpoint: the documented `generateContent` host; refuse every redirect.
- `x-goog-api-key` header.
- `thinkingConfig.thinkingLevel` in {low, medium, high}.
- Structured output via the documented schema field; verify the field name for Gemini 4 at activation.
- A blocked or empty candidate is a classified failure.

### Fixture

- Only `kind: TEST_FIXTURE`.
- Returns a declared reply and usage.
- The record says `fixture: true`.
- A production authorisation cannot use it.

## 5. Identity

Every reply must yield a served-model value:

- Anthropic: the response `model`.
- OpenAI: the response `model`.
- Gemini: `modelVersion` or the equivalent.

`model_returned == model_id`; otherwise `PROVIDER_MODEL_MISMATCH`. The mismatch is recorded, the reply is not used, and the reservation is not released.

An alias that silently routes Argon to Carbon is exactly this failure. The registry refuses the alias before dispatch.

## 6. Budget and concurrency

- `worst_case = input_tokens × input_price + max_output_tokens × output_price`.
- `reservation = (1 + max_retries) × worst_case`.
- Before dispatch: `reserved + reservation ≤ max_usd`, `tokens + estimate + max_output ≤ max_tokens`, `calls < max_calls`.
- The spend ledger is a locked JSONL file under the programme root. Each attempt appends. A second process sees it.
- A thread lock protects the in-process counters.
- The reservation is never released, even on failure. The actual is recorded beside it.
- `max_usd` is a finite decimal string. `inf`, `nan`, negative and malformed are refused.

## 7. Audit and replay

The audit record holds:

`programme_id, role, adapter, model_id, model_returned, request_sha256, prompt_sha256, reply_sha256, attempts, status, code, usage_state, input_tokens, output_tokens, reasoning_tokens, reserved_usd, actual_usd, elapsed_s, credential_source (name only)`.

It does not hold the prompt, the reply, a document or a credential.

Replay is keyed by `request_sha256` and `model_id`. A null hash matches nothing. A replay reply is marked `replay: true` and is not billed.

## 8. Failure classes

| Class | Retryable | Meaning |
| --- | --- | --- |
| `RATE_LIMIT` | Yes | 429 or documented quota |
| `TIMEOUT` | Yes | No response in `timeout_s` |
| `TRANSPORT` | Yes | Connection reset, DNS, TLS |
| `SERVER` | Yes | 5xx |
| `AUTH` | No | 401/403 |
| `REFUSAL` | No | Model refusal |
| `INVALID_REPLY` | No | Not JSON, wrong schema, incomplete |
| `MODEL_MISMATCH` | No | Served model differs |
| `UNKNOWN` | No | Anything else |

A retry is a billed attempt. The ledger records it.

## 9. Jev path

```
verified result (hash, evidence refs, classification)
   │
   ▼
prepare_advisory_request  ── schema, evidence refs, allowed/forbidden claims
   │
   ▼
ProviderSet.complete(role="JEV_INTERPRETATION")
   │
   ▼
validate_advisory_response  ── schema, every ref exists, advisory_only true
   │
   ▼
guard  ── no classification change, no authority, no unknown hash
   │
   ▼
consumers: campaign_report, scout_feedback, owner_queue, Armoury proposal
```

Jev's answer is advice. The deterministic record remains authoritative. A consumer output that restates a classification, changes the failure class, weakens `confirmation_required` or claims authority is refused.

## 10. What Jev must not do

- Choose an experiment.
- Route a card.
- Change a taxonomy label.
- Authorise a campaign or a provider call.
- Write a human judgment.
- Hide a negative result.

## 11. Activation

1. Owner writes the routing file.
2. Owner sets three credentials and a provider-side hard limit.
3. Fixture smoke passes.
4. One live smoke per vendor: 256 output tokens, $1 ceiling, identity, schema, usage, refusal, replay.
5. A receipt is written. No body, no key.
6. The first batch budget is declared.

## 12. Tests

- Deprecated model refused.
- Role required.
- Model mismatch refused and recorded.
- Caller transport refused in production.
- Fixture accepted only with `TEST_FIXTURE`.
- Three attempts reserve three.
- 20 threads stay within `max_calls`.
- A second process sees the ledger.
- `inf` refused.
- Invalid JSON leaves a record.
- Replay null refused.
- Jev fabricated evidence refused.
- Jev classification change refused.
- Consumer authority refused.

## 13. Residual limits

- A provider can change a price or a model without notice. The registry's verification date and the smoke identity check are the defence.
- A provider can retain data under its terms. A licensed payload needs a disclosure decision.
- A key can leak. Use a provider-side limit, rotate, and never put a key in a prompt or a log.
- The audit cannot produce a live receipt. That is the owner's act.

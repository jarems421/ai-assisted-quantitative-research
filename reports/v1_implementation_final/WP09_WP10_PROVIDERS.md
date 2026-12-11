# WP-09 and WP-10: provider registry V002, routing and spend accounting

**Branch.** `development/v1-implementation`, commit `25f6475` at the start of the work.
No commit was made by this agent.

**Scope.** Two new modules, two new test modules and this report. No existing file was
edited: `providers.py`, `provider_transport.py`, `lab_v1/*`, the audit package,
`AGENTS.md` and `tests/offline_inventory.json` are untouched.

| File | Role |
| --- | --- |
| `src/research/intelligence_v1/provider_registry_v2.py` | Model registry, routing, ProviderSet, requests, replies, fixture/replay/live transports |
| `src/research/intelligence_v1/provider_budget_v2.py` | Cross-process hash-chained spend ledger |
| `tests/test_provider_registry_v2.py` | 12 tests |
| `tests/test_provider_budget_v2.py` | 11 tests |
| `reports/v1_implementation_final/WP09_WP10_PROVIDERS.md` | This record |

## Result

```text
python -s -m unittest tests.test_provider_registry_v2 tests.test_provider_budget_v2
Ran 23 tests in 1.133s
OK
```

Windows host, CPython 3.13, `python -s`. Only synthetic fixtures and temporary
directories were used. No network call, credential, provider or paid request occurred.

## Model table and what was actually verified

Each entry carries `source_url`, `verified_at: 2026-12-11` and `verification_state`.
The facts below were read on that date.

| Model | Status | Price in/out per MTok | Context / output | Verified on |
| --- | --- | --- | --- | --- |
| `claude-opus-5-5` | ACTIVE | $4 / $20 | 1M / 128K, cutoff Jun 2026, default effort medium | platform.claude.com model page |
| `claude-fable-5-2` | ACTIVE | $8 / $40 | 1M / 128K, default effort high | platform.claude.com models overview |
| `claude-sonnet-5-5` | ACTIVE | $2 / $10 | 1M / 128K, default effort high | platform.claude.com models overview |
| `claude-haiku-5-5` | ACTIVE | from $0.10 / $0.50 | 1M / 128K, default effort medium | platform.claude.com models overview |
| `gpt-6.2-astra` | ACTIVE | $8 / $40 | 1,050,000 / 128K, cutoff 2026-05-18 | developers.openai.com model page |
| `gpt-6.2-sol` | ACTIVE | $2 / $10 | 1,050,000 / 128K, cutoff 2026-06-01 | developers.openai.com model page |
| `gemini-4-carbon` | ACTIVE | **UNVERIFIED** | 1,048,576 unified / 65,536 synchronous, cutoff Mar 2026, thinking MEDIUM | docs.cloud.google.com model page |
| `gemini-4-argon` | **DEPRECATED** | not stored | routes to Carbon from 2026-12-15 | ai.google.dev deprecations page |

What was not verified:

- **Gemini 4 Carbon price.** `ai.google.dev/gemini-api/docs/pricing` returned the
  navigation shell with no price table. The entry therefore has no price and
  `price_state: UNVERIFIED_CONFLICT`; `routable()` refuses a production route until
  WP-12 re-checks it. The audit records a $2/$10 introductory and a $4/$20 later price;
  neither is asserted here.
- **OpenAI default reasoning effort.** The model page lists supported values but not a
  default. `default_reasoning: medium` is this repository's policy choice, not a vendor
  fact.
- **Anthropic reasoning tokens.** The Messages API usage block that this parser reads
  does not separate them, so they are recorded as `null`, never guessed.

Discrepancies resolved:

- The audit's `gemini-4-argon` deprecation is **confirmed**: the official deprecations
  page says it is deprecated and API requests route to `gemini-4-carbon` from
  2026-12-15. The registry refuses a new route to it.
- The audit's `gpt-6.1-sol` entry is superseded by `gpt-6.2-sol`; the official pricing
  table lists both at $2/$10. V002 registers the current model only.

## Routing and ProviderSet

`PROVIDER_ROUTING_V002` is owner-written, validated and bound by `routing_sha256`.

- A role is required. `complete(prompt, role=...)` refuses a role with no route
  (`PROVIDER_ROLE_NOT_AUTHORISED`).
- Each route declares `adapter`, `model_id`, `reasoning`, `max_output_tokens`,
  `response_json` and an optional JSON schema with `schema_name`.
- A production routing (`fixture: false`) refuses `TEST_FIXTURE`, requires a credential
  variable name per adapter and refuses a model that is `DEPRECATED`, `ALIAS_ROUTED`, or
  has an unverified price.
- A fixture routing accepts only `TEST_FIXTURE`, and the ProviderSet refuses a live
  transport in that lane (and the reverse).
- The request builder follows the documented shape per vendor:
  Anthropic `output_config.effort` and `output_config.format`; OpenAI
  `reasoning.effort` and `text.format` with `strict: true`; Gemini
  `thinkingConfig.thinkingLevel` and `responseSchema`.
- The reply parser extracts the **served** model (`model`, `model`, or `modelVersion`),
  the text and the usage. A served model that differs from the authorised model is
  `PROVIDER_MODEL_MISMATCH`, the reply is not used and the reservation is kept.
  Equality is exact; a vendor's dated snapshot is a mismatch by design.
- A structured reply is validated against a strict JSON Schema subset. It is never
  repaired. Invalid JSON, a schema violation, a refusal and an incomplete OpenAI
  response are separate failure classes.

## Budget, concurrency and audit

Arithmetic in `provider_budget_v2.py`:

```text
input_estimate      = ceil(len(prompt) / 4)                     (estimate, not an invoice)
worst_case          = input_estimate x input_price + max_output x output_price
batch_reservation   = (1 + max_retries) x worst_case            (never released)
token_reservation   = (input_estimate + max_output) x (1 + max_retries)
```

- `reserve_batch` checks calls, tokens and money and appends the reservation in **one**
  locked critical section. The lock is a thread lock plus an OS byte-range lock on
  `<ledger>.lock` (`msvcrt` on Windows, `fcntl` elsewhere). Every read re-parses and
  re-hashes the whole file, so a second ledger object or process sees the same spend.
- The call and token ceilings count **authorised attempts**, not only attempt rows
  already written. This closes the race in which concurrent callers all pass the check
  before any of them dispatches. Twenty threads with `max_calls: 5` produce exactly five
  calls; the other fifteen are refused.
- One `ATTEMPT` row is written immediately before each dispatch, so a retry is a second
  billed attempt. A request with one retry reserves two attempts of money and tokens.
- A failed attempt settles with `status: FAILED`, the class, `usage_state: UNKNOWN` and
  the worst case as its actual. The reservation is never released.
- A reported usage is priced at the reported tokens; an unreported usage is priced at
  the reservation.
- Optional `role_ceilings` and `provider_ceilings` are tighter per-role or per-adapter
  ceilings, checked in the same locked section. A test proves a role ceiling binds
  before the global one.
- `max_usd` is a finite decimal; `inf`, `nan`, negative and malformed values refuse.
- Rows are hash-chained (`prev_sha256`, `row_sha256`) and the sequence is checked. A
  changed row or a broken chain refuses `verify()`.
- Replay is keyed by `(adapter, request body)` and the model. A null request hash is
  refused at construction. A different request is `REPLAY_REQUEST_MISMATCH`.
- The audit record holds programme, role, adapter, authorised and served model, request,
  prompt and reply hashes, attempts, status, code, usage state, tokens, reasoning
  tokens, reserved and actual money, elapsed time and credential **source name only**.
  The test asserts the prompt and the reply text are absent.

## Tests

Registry (12):

- verified facts carry a source; Carbon price is unverified and refused; Argon is
  deprecated and refused.
- role required; fixture refused in production; live transport refused in a fixture
  lane; routing frozen by hash.
- model mismatch is refused, recorded with the served model, and settled as failed.
- structured output accepted, missing required field refused, invalid JSON refused.
- each vendor request has its documented fields.
- replay works, refuses a changed request and refuses a null hash.
- live transport construction reads no credential.

Budget (11):

- a second ledger object sees the first reservation and cannot reset it.
- a retry reserves the whole worst case; a retry that exceeds `max_calls` is refused
  before dispatch.
- 20 threads stay within 5 calls.
- `inf`/`nan`/negative money refused.
- a changed row is refused.
- a failed attempt is recorded and never released.
- unreported usage charges the reservation.
- one settlement per attempt.
- role ceiling binds before the global ceiling.
- the audit holds no prompt and no reply.

## Not done, and worth checking

1. **`LiveTransport` is written but not exercised.** No test calls `send`. The three
   vendor endpoints, headers, redirect refusal, 8 MiB reply cap and HTTP error mapping
   are inspected code only. WP-12 must run one smoke per vendor before any batch and
   write a receipt. Do not describe the live path as verified.
2. **The V001 provider path is still present and unconnected.** `provider_transport.py`
   and `providers.py` keep their behaviour. No caller uses V002 yet; WP-11 (Jev) and the
   Scout must be migrated by their owners. A cross-component request is needed.
3. **No CLI, no routing file, no credentials.** WP-12 owns activation; WP-20 owns the
   front door.
4. **Tail truncation is not detected by the ledger alone.** The hash chain detects an
   edited row and a broken link, not deletion of the last rows. The run anchor (WP-02)
   must bind the head count and hash; until then, state this limit.
5. **The fixture lane uses the requested model's real adapter shape**, so the request
   parser and schema validation run for every fixture test. The served model may still
   differ, and that is how the mismatch test works.
6. **`tests/offline_inventory.json` was not edited** (parent-owned). The two new test
   modules need reviewed entries before the guarded suite can accept them.
7. **No per-provider invoice is available.** All money figures are list-price worst
   cases or provider-reported token usage, never an invoice.

## Owner activation steps for WP-12 (not performed)

1. Write one `PROVIDER_ROUTING_V002` with `fixture: false`, the three roles, the chosen
   models and one credential variable name per adapter.
2. Set the three variables in the owner's environment and a provider-side hard limit.
3. Re-check the Gemini 4 Carbon price and write it into the registry as `VERIFIED` with
   a new `verified_at`; a route stays refused until then.
4. Run one fixture smoke, then one live smoke per vendor with `max_output_tokens: 256`
   and a $1 ceiling: identity, schema, usage, refusal and replay.
5. Write the receipt. No body, no key. Then declare the first batch budget.

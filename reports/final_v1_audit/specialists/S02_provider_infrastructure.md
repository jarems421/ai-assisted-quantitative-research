# S02: Model infrastructure and providers

Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only audit; official facts accessed 2026-12-10.

## 0. Summary

**Verdict: the provider layer is a sound budget-and-audit skeleton with no live capability, and the statement "activation is one authorisation record plus one environment variable" (READINESS R-10, HANDOVER) is false.** Between the authorisation record and a real model there is no vendor transport at all (the wrapper takes a caller-supplied callable), the two CLI adapters it names cannot pass its own credential check, the authorisation binds one role while the Scout uses two, and nothing verifies which model answered.

Top findings:

- **S02-F01 (HIGH, P0)** The registry is already wrong against official pages: `gemini-4-argon` is registered `ACTIVE` but is **deprecated and reroutes to `gemini-4-carbon` on 2026-12-15**; GPT-6.2 (`gpt-6.2-sol`, `gpt-6.2-astra`), Claude Fable 5.2, Sonnet 5.5 and Haiku 5.5 are absent.
- **S02-F02 (HIGH, P0)** No production vendor transport exists behind `AuthorisedProvider`; `CLAUDE_CLI`/`CODEX_CLI` authorisations without `credential_env` fail after the reservation is spent (VERIFIED-RUN).
- **S02-F03 (HIGH, P0)** Returned model identity is never checked and the audit record asserts the authorised model (VERIFIED-RUN).
- **S02-F04 (HIGH, P0)** Single-role authorisation cannot serve the Scout's GENERATION plus CRITIC flow.
- **S02-F05 (HIGH, P0)** Ceilings live in the object, not the authorisation: a second instance or process gets a fresh budget; threads overshoot `max_calls` (5 calls vs 3, VERIFIED-RUN).
- **S02-F12 (HIGH, P1)** Jev has two unrelated "live" designs, neither complete: an advisory payload with no dispatcher, and a TypeSafe adapter with its own key and HTTP path outside the shared layer.

Single most important recommendation: build **one closed set of three vendor transports (Anthropic Messages, OpenAI Responses, Gemini generateContent) constructed by the provider layer from a versioned multi-role routing authorisation**, with a cross-process locked spend ledger, returned-model checking and native structured output; reuse the already hardened Gemini and Codex review code rather than writing a second one.

Counts: 0 CRITICAL, 6 HIGH, 8 MEDIUM, 2 LOW, 2 INFO (18 findings).

## 1. Purpose, current implementation, consumers

**Purpose.** Let the Scout, the criticism stage and Jev call a language model under owner-declared ceilings, with no fallback, no credential leakage and a reproducible replay.

**What exists (VERIFIED-CODE).**

| Piece | Location | Behaviour |
| --- | --- | --- |
| Registry | `intelligence_v1/providers.py:48-81` | Three models (`claude-opus-5-5`, `gpt-6.1-sol`, `gemini-4-argon`), list prices, limits, one adapter each, `verified_at` 2026-12-10, `MAX_AGE_DAYS=30`. `compatible()` (`:155`) only says an adapter name is listed. |
| Authorisation | `provider_transport.py:83-128` | One adapter, one model, one role, call/token/USD ceilings, retries 0-2, timeout, `credential_env`, hash-bound. |
| Wrapper | `provider_transport.py:144-277` `AuthorisedProvider.complete` | Role check, budget check with worst-case reservation, retry loop over an injected `transport(prompt, timeout_s=, credential=)`, JSON-or-refuse reply, metadata audit. |
| Replay | `:327-386` | `ReplayTransport`, `record_reply`, `replay_store`. A row with `request_sha256: None` matches any prompt (`:344`). |
| Scout use | `operational.py:111-131` `check_provider`; calls at `:339`, `:591`, `:601`, `:604`, `:630` | Accepts an `INJECTED_FIXTURE` or an `AUTHORISED_TRANSPORT` with `authorised=True`; calls `complete(prompt, role="GENERATION"|"CRITIC")` on one object. |
| Jev advisory | `jev.py:348-384` | `prepare_advisory_request` builds a payload with `model: "NOT_SELECTED"`; `import_advisory` validates a reply. No dispatcher. Only `comparison.py:655` consumes it, with fixtures. |
| Vendor adapters (separate subsystem) | `opportunity_scout/automation_v001/providers.py` (Codex review, Gemini request/review/`https_transport`), `pipeline.py:297-322` (Gemini dispatch with cap), `exploratory_v001/runner.py`, `claude_subscription.py` | Hardened, fail-closed, but bound to the historical Scout critic contract, not to `provider_transport`. |
| Jev navigation provider | `jev_navigation_integration_v1/provider.py`, `workspace.py:110-148` | TypeSafe System One over raw `http.client`, bearer key `TYPESAFE_API_KEY`, models `jev-1.13.0|1.14.0`. |

**Consumers.** `operational.run` (Scout), `comparison.py` (arms), `intelligence_v1/__main__.py providers` (read-only registry print). No campaign stage calls a model.

### Task A: claims confirmed or refuted

| # | Claim | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Registry has GPT-6.1 Sol, not GPT-6.2 | **Confirmed, with a correction.** GPT-6.1 Sol is a current model (page live, no deprecation notice), so its presence is valid. But GPT-6.2 exists: `gpt-6.2-sol` ($2/$10, same price) and `gpt-6.2-astra` ($8/$40). "GPT-6.2" is a family name, not an API id. | VERIFIED-CODE `providers.py:59`; REPORTED OpenAI models page and `gpt-6.2-sol`/`gpt-6.1-sol` pages (B1) |
| 2 | Opus 5.5 and Gemini 4 Argon registered | **Confirmed**, but Argon is deprecated (F01). | `providers.py:49,69` |
| 3 | Registration is not live compatibility | **Confirmed.** `compatible()` is a dictionary membership test (`:163-166`). What would be live compatibility: a smoke test that sends one bounded request through the real transport and asserts HTTP success, returned model id, usage fields, structured-output conformance and refusal handling (section 6, WP05). | VERIFIED-CODE |
| 4 | Authorised wrapper needs a caller-supplied transport | **Confirmed.** `complete` calls `self._transport(...)` (`:229`); the module opens no socket (docstring `:7-8`). | VERIFIED-CODE |
| 5 | Tests use in-process fixtures only | **Confirmed.** `tests/test_provider_transport_v1.py:1-3,23-47`; all 18 tests pass (VERIFIED-RUN, `unittest tests.test_provider_transport_v1`). Every test supplies `credential_env`, even for CLI adapters, which hides F02. | VERIFIED-RUN |
| 6 | Scout passes one provider through generation, criticism, refinement | **Confirmed.** `operational.py:339,591,601,604,630`, one `provider` argument to `run`. | VERIFIED-CODE |
| 7 | Authorised provider checks a single role | **Confirmed.** `provider.complete(prompt, role="CRITIC")` on a GENERATION authorisation raises `PROVIDER_ROLE_NOT_AUTHORISED:CRITIC` (`:212-213`). Output: `9 PROVIDER_ROLE_NOT_AUTHORISED:CRITIC`. The check fires before the reservation, so no spend is lost, but the Scout aborts after generation has been paid for. | VERIFIED-RUN (`scratchpad/S02/diag1.py`) |
| 8 | Jev prepares/imports advice but no live dispatch | **Confirmed**, plus a second unconnected Jev path (F12). | VERIFIED-CODE |

## 2. Prior research and its implementation

| Prior item | Implemented? | Faithful? | Challenge |
| --- | --- | --- | --- |
| Review ch.01 table, "Runner and providers" (line 26): live gates are consent, key, credit, exact Codex model, unobserved CLI profiles | Gates recorded | Yes | Understates the gap: the `provider_transport` path has no transport at all. |
| Review ch.01 item 3 (line 209): live model identity not established for every provider | Partly. Gemini and Codex review code check it; the Claude runner checks reported model; `provider_transport` does not | **No** for the shared layer | F03. |
| Review ch.01 item 7 (line 213): list prices, thinking tokens unknown, Gemini price stale after 2026-11-30 | Registry carries $4/$20 for Argon | Price correct; the model is now deprecated | F01. |
| HANDOVER_OPUS55 §3 (line 33): "authorisation record, credential from a named variable, ceilings, retries, structured replies, audit metadata, recorded replay" | Yes, in memory | Mechanically faithful; operationally incomplete | F02, F05, F06. |
| READINESS R-10 and HANDOVER: "needs one authorisation record plus one environment variable" | **Not true** | n/a | Needs transport, per-role routing and identity checks. |
| AGENTS.md: "`provider_transport.py` is the only place a model credential is read or a transport is called" | Not true repo-wide | n/a | F13: `pipeline.py:302` reads the Gemini key, `workspace.py:144` the TypeSafe key, both call HTTP/CLI directly. |

## 3. Independent research

All access dates 2026-12-10. Class: REPORTED official documentation unless stated.

**B1. Identifiers, availability, prices, limits (official model pages).**

| Provider | Model id | Status | Context / max output | Price in/out per MTok | Source |
| --- | --- | --- | --- | --- | --- |
| OpenAI | `gpt-6.2-sol` | "Latest" | 1.05M (922K input) / 128K | $2 / $10 | developers.openai.com/api/docs/models/gpt-6.2-sol |
| OpenAI | `gpt-6.2-astra` | listed | 1.05M / 128K | $8 / $40 | developers.openai.com/api/docs/models |
| OpenAI | `gpt-6.1-sol` | current, no deprecation notice | 1.05M (922K) / 128K | $2 / $10 (cached input $0.10, cache write $2.50; over 272K input tokens: 2x input, 1.5x output; Batch/Flex -50%) | .../models/gpt-6.1-sol |
| OpenAI | `gpt-6.1-terra`, `gpt-6-luna` | listed | 1.05M / 128K | $1/$5, $0.10/$0.50 | models page |
| Anthropic | `claude-fable-5-2` | latest top tier | 1M / 128K | $8 / $40 | platform.claude.com/docs/en/models/overview |
| Anthropic | `claude-opus-5-5` | current | 1M / 128K | $4 / $20 | same |
| Anthropic | `claude-sonnet-5-5` | current | 1M / 128K | $2 / $10 | same |
| Anthropic | `claude-haiku-5-5` | current | 1M / 128K | from $0.10 / $0.50 | same |
| Anthropic | `claude-fable-5-1` | superseded by 5.2 but listed | 1M / 128K | $10 / $50 | same |
| Google | `gemini-4-carbon` (stable), `gemini-4-neon`, `gemini-4-hydrogen` | current | 1,048,576 shared in/out; 65,536 default output, up to 1,048,576 long decode | $4/$20; $3/$15; $1.50/$7.50 (Batch/Flex half; thinking billed as output) | aistudio.google.com/docs/models, /docs/pricing |
| Google | `gemini-4-argon` | **deprecated** | n/a | $4/$20 | same |

Notes. The runtime-supplied "Fable 5.1" is real but superseded at lower price by Fable 5.2: a model named in the owner brief is not the one a new authorisation should choose without a recorded reason. Anthropic states every Claude id is a pinned snapshot, and a retirement floor (Opus 5.5 not before 2027-09-22). OpenAI lists `gpt-6.1-sol` with a single snapshot equal to the alias, so no dated pin is available. Registered Opus 5.5 limits and price match the registry. Gemini rate limits and per-model OpenAI rate limits at Build/Launch/Grow tier (5,000 RPM/1M TPM upward for `gpt-6.2-sol`) are not a constraint at this programme's volume (ENGINEERING-JUDGEMENT).

**Gemini Argon deprecation (decisive).** "Effective December 15, 2026 ... requests to `gemini-4-argon` automatically route to `gemini-4-carbon` at Carbon rates"; the page does not say whether returned `modelVersion` changes; Carbon "can spend more thinking tokens". Class: REPORTED, date-bound. Implication: the registry's `gemini-4-argon` entry is wrong five days after verification, and a silent alias is precisely the dispatch-model-differs-from-authorised-model hazard the brief requires the design to exclude. The existing Gemini review code treats an unexpected `modelVersion` as a fault (`providers.py:150-151`), which is the right behaviour, but whether that fires is UNVERIFIED (verify with one smoke call after 2026-12-15).

**B2. Endpoints and request parameters.**

- *Anthropic Messages.* Reasoning: `output_config.effort` in {low, medium, high, xhigh, max}; Opus 5.5 default `medium`; adaptive thinking is **always on** and `thinking:{"type":"disabled"}` returns 400; thinking tokens count toward `max_tokens` (a hard limit on total output). Structured output: `output_config.format = {type:"json_schema", schema}`, supported on Opus 5.5; `additionalProperties:false` required; no recursive schemas, no `oneOf`, array `minItems` only 0/1; first use of a schema adds compile latency (24 h grammar cache); changing the format invalidates the prompt cache. Header `anthropic-version: 2026-10-21` appears in the official example. Sources: platform.claude.com/docs/en/build-with-claude/effort and `/structured-outputs`. The page excerpt I read was truncated before refusal and `max_tokens` stop-reason handling, so those behaviours are UNVERIFIED (verify in the Messages API reference).
- *OpenAI.* Responses API: `text.format = {type:"json_schema", name, strict:true, schema}`; a refusal appears as a content item of type `refusal` and may not follow the schema; an incomplete response has `status:"incomplete"` and `incomplete_details.reason:"max_output_tokens"`. Reasoning effort values for `gpt-6.2-astra`/`-sol`: low, medium, high, xhigh, max; `gpt-6.2-sol` rejects effort `none`. Schema limits and the usage field for reasoning tokens and the served-model response field were not in the part of the guide I read: UNVERIFIED (verify in the Responses API reference).
- *Gemini.* generateContent with `x-goog-api-key` header; `thinkingConfig.thinkingLevel` in {low, medium, high} is what the repo uses (`providers.py:121,126-134`); the Carbon page lists "low, medium, high" but does not name the parameter, so the field name for Gemini 4 is UNVERIFIED. Structured output is listed as supported; the request field is UNVERIFIED.

**B3. Cost accounting.** Thinking tokens bill at the output rate on all three vendors (Gemini REPORTED; Anthropic: thinking counts in `max_tokens`; OpenAI reasoning tokens are output tokens, UNVERIFIED for GPT-6 usage field names). Batch discounts: 50% on all three (OpenAI Batch/Flex, Anthropic Message Batches, Gemini Batch/Flex). A Research OS call is synchronous and interactive; batch is a P3 optimisation for the 100-experiment campaign only if the Scout is made asynchronous (not needed now).

**B4. Retention.** OpenAI: abuse-monitoring logs "up to 30 days", Responses state kept 30 days by default, ZDR only for approved customers, API data not used for training by default (developers.openai.com/api/docs/guides/your-data). Anthropic: effort and structured outputs are ZDR-eligible excluding "Covered Models"; ZDR is organisation-level. Gemini: paid tier data not used to improve products (hydrogen free tier is). The prompts in this programme are synthetic research metadata, so no zero-retention requirement is binding, but any later use with licensed vendor data would need a licence check first (ENGINEERING-JUDGEMENT).

**B5. Terms for automated subscription use (key for the CLI adapters).**

- Anthropic (code.claude.com/docs/en/legal-and-compliance): OAuth "is designed to support ordinary use of Claude Code"; "Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK"; developers building products "should use API key authentication"; third parties may not route requests through plan credentials on behalf of users. An owner running their own scripted headless `claude -p` on their own plan is not the third-party case, but a 100-experiment, multi-call-per-card programme is not obviously "ordinary individual usage". UNVERIFIED whether this is enforceable against a single owner's batch use; the safe course is API keys for the programme and subscription CLIs only for attended pilot work.
- OpenAI (learn.chatgpt.com/docs/auth): "API keys are still the recommended default for automation"; "Use API key authentication for programmatic Codex CLI workflows, such as CI/CD jobs". No statement permits or forbids scripted ChatGPT-login use; the page recommends the opposite of what `codex_preflight` enforces (login must read exactly "Logged in using ChatGPT", API-key variables refused, `automation_v001/providers.py:73-77,86-92`).
- Google: the repository records that Google does not support wrapping `agy` under consumer plans (`providers.py:84-86`, RECORDED, not re-fetched).

Implication (F11): the subscription route has unknown billing (`charge: UNKNOWN` in every record), unknown rate limits, and vendor guidance that points to API keys. The consumer-subscription adapters should be demoted to optional, owner-attended routes, and API-key transports made primary.

**B6. CLIs.** `claude -p` JSON/stream, `codex exec --json` and Gemini CLI were not executed (brief §3.3). The repository's Codex event profile has "not been observed live" (RECORDED, `providers.py:9-11` docstring); Claude CLI flags (`--safe-mode`, `--restricted`, `--permission-prompts`) are checked by help-text preflight (`claude_subscription.py` REQUIRED_FLAGS), whose real-world existence I did not verify (UNVERIFIED; verify by reading `claude --help` output in an owner-run preflight).

**Alternatives for the architecture.** (a) Vendor SDKs (`anthropic`, `openai`, `google-genai`): faster to write, hide retries and redirects, add dependencies (supply-chain, contrary to the pinned offline requirements, and they retry internally, defeating one-attempt accounting). (b) Raw `urllib` over HTTPS with a refuse-redirect opener: matches the existing hardened `https_transport` (`providers.py:200-219`), zero new dependencies, exact control of retries, headers and byte limits. (c) A gateway (LiteLLM etc.): adds a third party that holds every key; rejected. **Choice: (b)** (ENGINEERING-JUDGEMENT).

## 4. Findings

Format: severity / confidence / priority. Labels per brief §4.

### S02-F01: Registry contains a deprecated model marked ACTIVE and omits current ones (HIGH / CONFIRMED / P0)
- Locations: `providers.py:48-81` (`MODELS`), `:97-108` `resolve`.
- Current behaviour: `gemini-4-argon` status `ACTIVE`, and the only Gemini model offered; GPT-6.2, Fable 5.2, Sonnet 5.5, Haiku 5.5 unavailable, so `authorisation(model_id="gpt-6.2-sol")` raises `MODEL_UNKNOWN`.
- Evidence: REPORTED Gemini pricing and Argon pages ("deprecated", reroute 2026-12-15); REPORTED OpenAI and Anthropic model tables (section 3).
- Root cause: a hand-edited constant with no deprecation or alias fields and no dated per-model citation of the status.
- Recommendation: registry V002 (WP01) with `status`, `deprecated_on`, `routes_to`, `source_url`, `verified_at` per model, a refusal of any `DEPRECATED` or `ALIAS_ROUTED` model for a new authorisation, and entries for the models the owner can choose among (section 6).
- Alternatives: fetch the registry live (rejected: network call at authorisation time, and prices are policy); a Models API listing for Anthropic (adds a call; use only inside the smoke test).
- Risk of fix: none scientific. Effort S. Verification: test that `authorisation(model_id="gemini-4-argon")` is refused after `routes_to` is set and that every registered model has a `source_url` and a parseable date. Disposition: EXTEND. Criteria: R-10.

### S02-F02: No vendor transport behind the authorised wrapper; CLI adapters cannot pass the credential check (HIGH / CONFIRMED / P0)
- Locations: `provider_transport.py:155-160,176-181,229-230`; `providers.py:51,60,70` adapters; `:109-110`.
- Current behaviour: `complete` always calls `self.credential()`, which refuses when `credential_env` is None. Only `GEMINI_API` forces `credential_env` at declaration (`:109`). A `CLAUDE_CLI` or `CODEX_CLI` authorisation (neither uses an env key; they use a subscription login) is created successfully and then fails at the first call.
- Evidence (VERIFIED-RUN, `diag1.py` case 1): `CLI no cred: IntelligenceError AUTHORISATION_CREDENTIAL_VARIABLE`; afterwards `calls=1, reserved_usd=2.560004, records=0`, so the reservation was spent, nothing was sent and no audit row exists. The tests avoid this by always passing a dummy `credential_env` (`test_provider_transport_v1.py:25`).
- Also: the "INJECTED_HTTP" adapter is in `ADAPTERS` but no model lists it, so it can never be authorised (`:108-109`).
- Root cause: the wrapper was written transport-agnostic; the vendor layer was never built.
- Recommendation: WP02. The provider layer constructs the transport from `(adapter)`; the credential rule becomes per-adapter (API adapters require a variable from a fixed allowlist; CLI adapters require none). The caller no longer passes a callable. A test seam remains but only via an explicit `FixtureTransport` class that the layer will not accept when `live=True`.
- Effort L. Verification: a test constructs each adapter's authorisation without a credential where the adapter does not need one and asserts a refusal occurs **before** any reservation for the ones that do. Disposition: EXTEND. Criteria: R-10.

### S02-F03: Dispatched model identity is never verified; the audit asserts the authorised model (HIGH / CONFIRMED / P0)
- Locations: `provider_transport.py:267-275` (record), `:279-294` `_validate_reply`.
- Evidence (VERIFIED-RUN, `diag1.py` case 7): a transport that returns `"model": "some-cheaper-model"` and zero usage is accepted; the record keys are `model_id` (taken from the authorisation), no served-model field; `spent_usd 0.000000`.
- Root cause: the reply contract is `{text|json, usage}` only. Server-side aliasing (the Argon reroute is a real example) and a lying transport are both invisible.
- Recommendation: the vendor transport must return `served_model` extracted from the response (`modelVersion`, response `model`) and the wrapper must compare it to a registry-declared accepted-id set for the authorised model (exact id, or the vendor's documented dated pattern), recording `model_identity_basis: OBSERVED_IN_RESPONSE|REQUESTED_ONLY`. An unobserved identity is a fault unless the authorisation declares `accept_requested_identity` (the existing Codex rule, reused). Reuse the pattern at `providers.py:150-151,167-168`.
- Effort M. Verification (named): `test_served_model_mismatch_is_a_fault_and_not_a_success`: a fake returning another model id gives `PROVIDER_FAILED:MODEL_MISMATCH`, an audit row with `served_model`, and the reply is not returned. Disposition: EXTEND. Criteria: R-10, R-17.

### S02-F04: One role per authorisation, but the Scout uses two roles on one provider (HIGH / CONFIRMED / P0)
- Locations: `provider_transport.py:212-213`; `operational.py:339,591,630`; `providers.py:41-46` `DEFAULT_ROLE_MODEL` (GENERATION=Opus 5.5, CRITIC=GPT-6.1 Sol, INTERPRETATION=Opus 5.5).
- Evidence: VERIFIED-RUN case 9 above. The registry's own default routing puts critics on a different vendor from the generator, which one `AuthorisedProvider` cannot express; `operational.run(provider)` accepts only one object.
- Impact: a live Scout run either cannot start the critic stage or, if the owner issues a GENERATION authorisation and calls with `role=None`, critics silently run on the generation model, defeating same-model-bias controls that the model-stack comparison (S01B) assumes.
- Recommendation: WP03: authorisation V002 holds a `routes` table `{role: {adapter, model_id, effort, max_output_tokens, schema_id}}` with a shared total ceiling and per-role sub-ceilings; the Scout receives a `Router` with `complete(prompt, role)`; an unrouted role is refused before any reservation. No fallback between routes.
- Effort L. Disposition: REPLACE (authorisation record V002; V001 stays loadable for replay). Criteria: R-10, R-17.

### S02-F05: Ceilings are per object, not per authorisation, and are not thread-safe (HIGH / CONFIRMED / P0)
- Locations: `provider_transport.py:155-173,194-221`.
- Current behaviour: `_calls`, `_reserved_usd` and token counters are instance attributes; `authorisation` is a plain dict. Two `AuthorisedProvider(authorisation, ...)` objects, or a restarted process, each start at zero, so the same record authorises unlimited total spend. The check at `:196-206` and the increment at `:220-221` are not under a lock.
- Evidence: VERIFIED-CODE for per-object state (no persistence of counters anywhere). VERIFIED-RUN (`diag2.py`, 16 threads, `max_calls=3`, switch interval 1e-6 s, 200 trials): transport invoked up to **5** times. Sequential case is correct (`diag1.py` case 8: second call refused at `5.120008>3.00`).
- Root cause: accounting state is not part of the authorisation's durable identity. Contrast with `automation_v001/pipeline.py:305-311`, whose reservation is journaled before dispatch.
- Recommendation: a per-authorisation **spend ledger** file (create-once header bound to `authorisation_sha256`, append-only reservation rows, `msvcrt.locking`/`os.O_EXCL` lock around check-and-reserve), read at every call so a new process sees prior reservations. Reservation is appended and flushed **before** the transport is invoked. Concurrent reservation is serialised under the lock.
- Effort M. Verification: `test_two_instances_share_one_ceiling`, `test_threads_cannot_exceed_max_calls` (fails now, passes after), `test_new_process_sees_prior_reservations` (subprocess). Disposition: REPLACE (state storage). Criteria: R-10.

### S02-F06: Worst-case reservation uses the model maximum, no output cap is sent, no reasoning setting exists (MEDIUM / CONFIRMED / P1)
- Locations: `provider_transport.py:184-192`, `:83-85` defaults.
- Evidence (VERIFIED-RUN case 2): with default `max_usd="1.00"` an Opus call is refused (`2.560004>1.000000`) because the reservation assumes all 128,000 output tokens; a Scout batch of about seven calls reserves about $18. The transport is never told an output limit, so the reservation cannot be tied to a vendor-enforced cap. The authorisation has no reasoning setting. On Opus 5.5 thinking is always on, defaults to `medium`, and counts toward `max_tokens` (REPORTED), so an unbounded request both costs more and can end at `max_tokens` with truncated JSON.
- Recommendation: per-route `max_output_tokens` (inclusive of thinking) and `effort`, declared in the authorisation, sent to the vendor, and used as the reservation basis: `reserve = ceil(in_tok*p_in + max_output_tokens*p_out)`. Input tokens: bytes/3 conservative upper bound until a vendor token-count endpoint is added in the smoke test (current `len//4` underestimates for non-English or JSON-heavy prompts: characters-over-four is not a bound).
- Effort M. Verification: a test asserts the reservation equals the formula for a route, and that a transport receiving `max_output_tokens` equal to the declared value. Disposition: EXTEND. Criteria: R-10.

### S02-F07: Retries are billed attempts but reserved once (MEDIUM / CONFIRMED / P1)
- Locations: `:220-247`. Evidence (VERIFIED-RUN case 5): `max_retries=2` gives 3 transport invocations, `calls 1`, `reserved 2.560004`. A timeout can be billed by the vendor after the client gives up (ENGINEERING-JUDGEMENT; REPORTED behaviour differs per vendor, UNVERIFIED). Recommendation: reserve per attempt, and make retries idempotent only for `TRANSPORT_FAILED` before any response byte; never retry `TIMEOUT` after request send without an explicit authorisation flag (default no retry on ambiguous failures, consistent with `pipeline.py` one-attempt policy). Effort S. Disposition: OPTIMISE.

### S02-F08: A billed call whose reply is not valid JSON leaves no audit record (MEDIUM / CONFIRMED / P1)
- Locations: `:249` (`_validate_reply` before `records.append`).
- Evidence (VERIFIED-RUN case 4): `PROVIDER_REPLY_NOT_JSON`, then `records 0, calls 1, reserved 2.560004, spent 0.000000`. The audit therefore shows a reservation with no call row. Also `reply_chars` in each record is the cumulative total (case 10: `[8, 16]`), mislabelled per call.
- Recommendation: write the call row first (status `REPLY_REJECTED:<code>`, request hash, usage if reported, reply hash and length, never the body), then raise. No repair policy: a rejected reply is a failed call, consistent with AGENTS ("never repaired"). Effort S. Disposition: OPTIMISE.

### S02-F09: Price freshness check is vacuous (MEDIUM / CONFIRMED / P1)
- Locations: `provider_transport.py:85` (`as_of=REG.VERIFIED_AT`), `providers.py:97-108`.
- Current behaviour: freshness compares `as_of` with `verified_at`; the default `as_of` is the registry's own verification date, so age is always 0 and `MODEL_PRICE_STALE` can never fire in practice (the recorded `as_of` is whatever the caller wrote, including a past date). Evidence VERIFIED-CODE; case 3 shows `as_of: 2026-12-10`.
- Recommendation: authorisation takes the **wall-clock date** (UTC) at declaration and again at the first dispatch of each session; a registry older than `MAX_AGE_DAYS` (30 is reasonable; 14 for any model with a recorded price change) is refused. Store `as_of` in the record for replay only. Effort S. Disposition: OPTIMISE.

### S02-F10: Credential variable name unrestricted; credential reaches an arbitrary callable (MEDIUM / CONFIRMED / P1)
- Locations: `:71-77`. `credential_from_env("PATH")` succeeds (VERIFIED-RUN case 12): any uppercase identifier is readable and handed to the transport. With a caller-supplied transport (F02) the callable can send it anywhere. The `Credential` class protects against accidental printing (`__repr__`, `__reduce__`) but `reveal()` hands out the plain string to any caller.
- Recommendation: per-adapter allowlist of variable names (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, or an owner-chosen name matching `^RESEARCHOS_[A-Z0-9_]{3,48}_KEY$`); the layer-owned transport receives the key and the host check refuses any non-documented host (extend `https_transport` host pinning per vendor); the `Credential` is consumed inside the transport only. Secret screen of every stored raw byte stays (`credentials.py` V002 is reusable). Effort S-M. S13 owns the adversarial review; this finding is the interface requirement. Disposition: OPTIMISE.

### S02-F11: Subscription CLI adapters conflict with vendor guidance and have unknowable billing (MEDIUM / PLAUSIBLE / P1; owner decision)
- Locations: `automation_v001/providers.py:73-77,86-92`; `claude_subscription.py`; `exploratory_v001/runner.py`.
- Evidence: REPORTED B5. Every Codex/Claude record carries `charge: UNKNOWN` and `underlying_provider_requests: UNKNOWN` (`providers.py:121-123`), so the programme cannot reconcile spend; a 100-experiment campaign multiplied by about seven calls per card (generation, three critics, refinement, retries) is a request volume the plan limits may not tolerate (UNVERIFIED; verify against the owner's plan limits page).
- Recommendation: keep both as owner-attended, single-attempt routes (they are carefully written); make the API-key transports (WP02) the programme default; require the owner to choose per run, never to fall back from one to another. Disposition: EXPERIMENTALLY_COMPARE only if the owner wishes to use plan allowance; otherwise DEFER.

### S02-F12: Jev has no complete live path; two disconnected designs exist (HIGH / CONFIRMED / P1)
- Locations: `jev.py:348-384`; `consumers.py` (no provider use); `jev_navigation_integration_v1/provider.py:1-93`, `workspace.py:110-148`; `docs/jev_navigation_provider_v001.md`.
- Evidence: (a) `prepare_advisory_request` emits `"model": "NOT_SELECTED"`, no prompt text, no response schema, no dispatcher; `import_advisory` accepts `evidence_sha256: None` claims and any number of claims (text truncated at 2,000 characters only). (b) The navigation adapter posts to `api.typesafe.ai/v1/systemone` with `TYPESAFE_API_KEY` (`workspace.py:143-145`) over raw `http.client` (`provider.py:21-35`), models `jev-1.13.0|1.14.0` hard-coded, outside the shared ledger, reservation and audit. Whether the TypeSafe service remains available, its prices ($42 per billion input tokens, output free, RECORDED `provider.py:16-17`) and the model list were **not re-verified** (UNVERIFIED; verify at docs.typesafe.ai/models).
- Answer to Task D: the legacy navigation path needs a separate proprietary bearer key and a vendor-specific question/choice protocol; the intelligence-layer advisory path needs none, because an interpretation is free text structured as claims over supplied evidence, which any of the three frontier models can produce through the shared layer.
- Recommendation: WP04. Keep the deterministic `diagnose` as the sole classifier. Add `jev.advise(diagnosis, router)` which builds a frozen prompt (hash-recorded), a JSON schema, calls role `INTERPRETATION` through the router, then validates and strips. Require every claim to carry an `evidence_sha256` from the payload (reject `None` as ungrounded, or tag it `UNGROUNDED` and exclude from consumers) and cap claim count. Retire the TypeSafe path to an optional, separately approved comparison arm (S11 owns whether Jev navigation is kept).
- Effort M. Criteria: R-10, R-11, R-17. Disposition: EXTEND (advisory), DEFER (TypeSafe).

### S02-F13: "Only place a credential is read" is false repository-wide; three adapter families duplicate controls (MEDIUM / CONFIRMED / P2)
- Locations: AGENTS.md Research lifecycle section; `pipeline.py:302` (Gemini key), `workspace.py:144` (TypeSafe), Codex/Claude CLI logins.
- Evidence VERIFIED-CODE. Reservation, host pinning, secret screening, identity checks and fault vocabularies exist in three styles (`provider_transport`, `automation_v001`, `jev_navigation_integration_v1`).
- Recommendation: one transport layer (WP02) reusing `automation_v001/providers.py` review functions; correct the AGENTS.md sentence to "the only place for the research-generation path". Do not delete the historical Scout runners (frozen by hash). Disposition: CONSOLIDATE.

### S02-F14: No native structured output or schema validation at the provider boundary (MEDIUM / CONFIRMED / P1)
- Locations: `:279-294`. The wrapper accepts any dict or list; a prompt-requested JSON is parsed; schema validation happens later in `operational.py`. All three vendors offer constrained schemas (Anthropic `output_config.format`, OpenAI `text.format strict:true`, Gemini listed as supported; section 3), which remove the most common failure (prose or truncated JSON) and, under a no-repair policy, a failed parse costs a full reservation.
- Recommendation: routes declare a `schema_id`; the transport sends the vendor-native schema; the wrapper validates with `jsonschema` (already pinned) and refuses on mismatch; refusal and `incomplete`/`max_tokens` stop reasons are classed `REFUSED` and `TRUNCATED`, never parsed. Repair policy: **zero repairs** (a failed call is recorded, the Scout card is deferred). Alternatives: one bounded repair re-call (rejected: doubles cost, hides generation-quality differences between arms, and the evaluation in S01B compares arms on first-pass quality). Effort M.

### S02-F15: Replay wildcard and weak binding (LOW / CONFIRMED / P2)
- Locations: `:339-351`, `:354-371`. A replay row with `request_sha256: None` matches any prompt and bypasses the "refuse a changed request" guarantee; a replay record omits the response hash and authorisation identity; the first unused matching row is consumed regardless of order. Recommendation: refuse null `request_sha256` rows at load, bind rows to `(route, request_sha256, reply_sha256)`. Effort S.

### S02-F16: Gemini adapter pinned to a deprecated model with a bounded thinking exposure (MEDIUM / PLAUSIBLE / P0 with F01)
- Locations: `providers.py:109-147` `gemini_request`/`gemini_review`; `pipeline.py:297-322`.
- Behaviour: `maxOutputTokens` 1000..65,536; `finishReason != STOP` is a fault. Carbon "can spend more thinking tokens" (REPORTED); with thinking counted in the output cap (UNVERIFIED for Gemini 4), a hard problem may end `MAX_TOKENS` with no text: a full worst-case reservation lost. Recommendation: after F01, smoke test at `thinkingLevel` low and medium with a representative prompt and record `thoughtsTokenCount` share before choosing the production setting.

### S02-F17: Positive: the Gemini and Codex adapters fail closed on identity and usage (INFO)
- `providers.py:96-106,141-170`: stream/response review requires exactly one turn/candidate, no tool items, usage present, model equality, credential screen. `https_transport` refuses every redirect before a follow-up exists (`:206-216`). VERIFIED-CODE. Preserve.

### S02-F18: Positive: reservation never released; one-attempt-per-request discipline in the historical runners (INFO)
- `pipeline.py:305-311` and `provider_transport.py:217-221`. Preserve both semantics (worst-case bound stays; estimate recorded beside it).

## 5. Readiness criteria assessment

These are the provider aspects of R-10 and R-17 (S01A and S01B own the rest).

| Aspect | Status | Engineering | Internal math | Synthetic ops | External | Internally resolvable | Closure |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R-10 provider path | **PARTIAL (nearer FAIL for live)** | Wrapper only; no vendor transport; role mismatch | Reservation arithmetic correct; identity unchecked | 18 fixture tests pass; none exercises a CLI adapter without a dummy credential | Credentials, a funded account, real responses | F01-F10, F14: WP01-WP03 | Offline acceptance of WP01-WP03, then the owner's smoke test (WP05) passing identity/schema/usage/refusal checks |
| R-17 provider aspect (equal-treatment arms) | **PARTIAL** | Per-arm routing impossible today | n/a | Fixtures only | Live arm comparison needs human raters | F03, F04 | Router with declared per-arm routes and identity records so arms differ only by declared route |
| Jev live interpretation (R-10/R-11 aspect) | **PARTIAL** | Advisory payload only | n/a | Fixture advisories | Authorised calls | F12 | WP04 offline; live use after owner approval |

I do not manufacture a PASS: nothing here can be PASS without a real response having been validated through the real transport.

## 6. Proposed work packages

### S02-WP01: Registry V002 and verification procedure (S, P0)
- **Objective.** Make the registry correct, dated and fail-closed on deprecation.
- **Resolves.** F01, F09.
- **Design.** New `INTELLIGENCE_MODEL_REGISTRY_V002` in `providers.py` (V001 constants stay for replay). Per model: `model_id`, `vendor`, `status` in {CURRENT, SUPERSEDED, DEPRECATED, ALIAS_ROUTED, RETIRED}, `deprecated_on`, `routes_to`, `accepted_served_ids` (list; exact vendor strings, e.g. `["claude-opus-5-5"]`, `["gpt-6.2-sol"]`), `context_tokens`, `max_output_tokens`, `price_input/output_usd_per_mtok` as strings (Decimal), `reasoning` {param, values, default, can_disable}, `structured_output` {mechanism, notes}, `source_urls`, `verified_at`. Initial entries (all REPORTED, 2026-12-10): `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `claude-fable-5-2`; `gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-sol` (CURRENT, see F01 note); `gemini-4-carbon`, `gemini-4-neon`; `gemini-4-argon` as DEPRECATED, routes_to carbon. `resolve` refuses DEPRECATED/ALIAS_ROUTED/RETIRED for new authorisations. Freshness uses wall-clock UTC date. A `verify_registry` command prints entries older than 14 days; a refresh is a human act that edits the file and a test pins that every entry has `source_urls` and a parseable `verified_at`.
- **Tests.** `test_deprecated_model_refused`, `test_registry_entries_have_sources_and_dates`, `test_stale_registry_refused_by_wall_clock` (clock injected), `test_v001_replay_still_loads`.
- **Acceptance.** Every model id in `DEFAULT_ROLE_MODEL` is CURRENT; no V002 entry is hand-priced without a URL.
- **Non-goals.** No network fetch; no automatic price refresh.

### S02-WP02: Closed vendor transport layer (L, P0)
- **Objective.** Replace caller-supplied callables with three layer-owned transports.
- **Resolves.** F02, F03, F10, F13, F14 (transport side), F16.
- **Files.** New `intelligence_v1/transports.py` (Anthropic Messages, OpenAI Responses, Gemini generateContent); reuse `opportunity_scout/automation_v001/providers.py` `https_transport`, `gemini_review`, credential screen (import, do not copy; if the import direction is undesirable, move the three functions to `src/research/artifact_v1/` is not appropriate; keep the import and note the dependency on a frozen file, which is read-only).
- **Contract.** `Transport.send(request) -> Response` where `request = {route, prompt, system?, schema, max_output_tokens, effort, timeout_s}` and `Response = {text|json, served_model, usage{input,output,reasoning?}, stop_reason, raw_sha256, raw_len}`. Fixed hosts: `api.anthropic.com`, `api.openai.com`, `generativelanguage.googleapis.com`; any redirect refused; header-only key; response bytes bounded (8 MiB); the secret screen runs on raw bytes; no SDK.
- **Vendor mapping.** Anthropic: `POST /v1/messages`, `anthropic-version` header from the registry entry (current official example `2026-10-21`; verify at smoke test), body `{model, max_tokens, messages, output_config:{effort, format:{type:"json_schema", schema}}}`; do not send `thinking:disabled` for Opus 5.5 (400). OpenAI: `POST /v1/responses`, `{model, input, max_output_tokens, reasoning:{effort}, text:{format:{type:"json_schema", name, strict:true, schema}}, store:false}`; refusal content item and `status:"incomplete"` classed per F14. Gemini: `POST .../models/{model}:generateContent`, `x-goog-api-key`, `generationConfig{maxOutputTokens, thinkingConfig{thinkingLevel}, response schema}` (field names UNVERIFIED, fixed by the smoke test).
- **Errors.** Classes: `AUTH`, `RATE_LIMIT`, `TIMEOUT`, `TRANSPORT_FAILED`, `HTTP_4XX`, `HTTP_5XX`, `REFUSED`, `TRUNCATED`, `MODEL_MISMATCH`, `USAGE_UNKNOWN`, `SCHEMA_INVALID`. Retries: only `TRANSPORT_FAILED` before the request body is acknowledged and HTTP 429/503 with `Retry-After`, at most the authorised count, with the delay capped by the remaining timeout; timeouts after send are not retried by default.
- **Windows credentials.** Keys come from the process environment under allowlisted names; the owner populates them for the session from the existing DPAPI store under `%LOCALAPPDATA%\ResearchOS\` (the pattern `scan_v001` already uses) or `[Environment]::SetEnvironmentVariable(..., 'User')`; never in a file in the repo, never in `.env`, logs or audit. `Credential` is consumed inside the transport only.
- **Tests.** Fake HTTPS handler (as in `automation_v001` tests): `test_each_transport_builds_documented_request` (golden JSON per vendor), `test_redirect_refused`, `test_key_only_in_header`, `test_served_model_mismatch_faults`, `test_no_fallback_between_vendors`, `test_secret_in_reply_faults`.
- **Non-goals.** No SDK dependency; no streaming; no batch API.

### S02-WP03: Authorisation V002, router and durable spend ledger (L, P0)
- **Objective.** Per-role routes, shared ceilings, race-free accounting, identity binding.
- **Resolves.** F03, F04, F05, F06, F07, F08, F15.
- **Schema.** `INTELLIGENCE_PROVIDER_AUTHORISATION_V002`: `owner`, `routes{role -> {adapter, model_id, effort, max_output_tokens, schema_id, accept_requested_identity=false, max_calls}}`, totals `{max_calls, max_usd (Decimal string), max_tokens}`, `max_retries`, `timeout_s`, `valid_until` (UTC date), `credential_env{adapter->name}`, `registry_verified_at`, hash. Status quo V001 loads for audit and replay but cannot dispatch.
- **Ledger.** `<ledger_dir>/<authorisation_sha256>.ledger.jsonl` with a create-once header; each reservation is one fsync-ed line `{seq, role, route, request_sha256, attempt, reserve_micro_usd}` written under an exclusive lock (`msvcrt.locking` on Windows, `fcntl.flock` elsewhere) after reading all previous rows; the check is `sum(previous)+reserve <= cap` computed in integer micro-USD with `math.ceil` (formula: `reserve = ceil(10^6*(in_tokens_upper*p_in + max_output_tokens*p_out)/10^6)`, `in_tokens_upper = ceil(bytes/3)`). A reservation is never released; a reported usage line is appended separately. Reservation per attempt (F07).
- **Router.** `Router.complete(prompt, role) -> body`; refuses unrouted roles before any write; passes `max_output_tokens`, `effort`, `schema`; verifies `served_model in accepted_served_ids` unless `accept_requested_identity`; writes the call row first, then returns the parsed body or raises (F08); `usage()` keeps the keys `operational._usage_delta` reads; `operational.check_provider` accepts a `Router` through the same `authorised=True` plus hash verification.
- **Tests.** `test_two_instances_share_one_ceiling`, `test_threads_cannot_exceed_max_calls` (16 threads, 200 trials, the diagnostic in Appendix A as the model), `test_new_process_sees_reservations`, `test_unrouted_role_refused_before_reservation`, `test_critic_routes_to_different_vendor`, `test_retry_reserves_each_attempt`, `test_invalid_json_reply_leaves_audit_row`, `test_replay_requires_request_hash`, `test_ledger_tamper_refused` (changed row breaks a chained hash).
- **Compatibility.** `FixtureProvider` and V001 replay unchanged; Scout, `comparison.py` and Lab consumers keep their calling convention.
- **Non-goals.** No cross-machine ledger; no cost refunds.

### S02-WP04: Jev advisory live pathway (M, P1)
- **Resolves.** F12. **Files.** `intelligence_v1/jev.py` (add `advise`), `consumers.py` (consume only `GROUNDED` claims).
- **Flow.** verified record -> `diagnose` (unchanged, deterministic) -> `prepare_advisory_request` V002 (adds frozen prompt id/hash, schema id, route role `INTERPRETATION`) -> `Router.complete` with a schema `{claims: [{claim<=1500 chars, evidence_sha256 (required, in payload), confidence enum}], max 8}` -> `import_advisory` (reject ungrounded claims, cap count, bind `payload_sha256`) -> consumers (advice only; classifications untouched; `consumers.guard` unchanged) -> feedback written as `SYSTEM_DERIVED` Armoury advice by the existing lifecycle.
- **Tests.** `test_advice_cannot_change_classification`, `test_claim_without_evidence_hash_refused`, `test_reply_with_foreign_hash_refused`, `test_interpretation_role_is_the_only_role_used`, `test_no_provider_means_deterministic_only`.
- **Non-goals.** Jev never classifies, never writes evidence; TypeSafe navigation remains a separate, separately approved arm (S11).

### S02-WP05: Owner activation and smoke-test procedure (M, P0 for the first live call)
- **Resolves.** F02, F03 verification and Task E. See Section 7 for the exact steps. **Files.** `intelligence_v1/smoke.py` (new; refuses to run without an authorisation file and a flag `--i-am-the-owner`), `docs/provider_activation_v002.md`.
- **Tests.** `test_smoke_plan_prints_without_calling`, `test_smoke_refuses_without_authorisation`, `test_smoke_cost_below_declared_ceiling` (fake transport).

Dependencies: WP01 -> WP02 -> WP03 -> {WP04, WP05}. Prior plan: no existing work package conflicts.

## 7. External dependencies and the owner activation specification (Task E)

**Not closable internally.** API keys and funded accounts at the vendors the owner selects; the owner's decision between API billing and subscription routes (F11); written confirmation of the owner's plan limits if subscription routes are used; first live responses (fix the three UNVERIFIED parameter names).

**What remains after WP01-WP05 are implemented.** Only credentials, configuration and a budget approval.

1. **Credentials (Windows).** Create keys in the Anthropic Console, OpenAI Platform and Google AI Studio projects with a monthly cap set in each vendor console that is no greater than the programme budget. Set per-session environment variables (PowerShell: obtain each value from your password manager, assign to `$env:ANTHROPIC_API_KEY`, `$env:OPENAI_API_KEY`, `$env:GEMINI_API_KEY`; do not paste into a file or command history that is retained). Never place a key in the repository, `.env` or the authorisation file.
2. **Configuration.** One authorisation file, for example `.research/providers/authorisation_v002.json`, with a `routes` table. Recommended first route set (ENGINEERING-JUDGEMENT; the model choice is a declared comparison arm, not a validated ranking): GENERATION `claude-opus-5-5`, effort `medium`, `max_output_tokens` 16,000; CRITIC `gpt-6.2-sol`, effort `medium`, `max_output_tokens` 8,000; INTERPRETATION `claude-opus-5-5`, effort `medium`, `max_output_tokens` 8,000. Totals for the smoke phase: 12 calls, `$2.00`. Fields: `valid_until`, `registry_verified_at`, `accept_requested_identity: false`.
3. **Budget approval.** The owner approves the reservation total in writing in the authorisation record `note`. Worst-case reservation for one 7-call Scout batch under these routes (16k+3x8k+... ) is bounded above by the sum of `max_output_tokens x price`, about $0.32 per 16,000 Opus tokens and $0.08 per 8,000 `gpt-6.2-sol` tokens, plus input; a batch is therefore reserved at well under $2 (compare $18 today, F06).
4. **Smoke tests** (all through `intelligence_v1.smoke`, each a single call, no retries, one vendor at a time; ceilings per call):

| Test | Prompt (frozen text) | Ceiling | Verifies |
| --- | --- | --- | --- |
| S1 identity+schema | "Return the JSON object {\"ok\": true, \"echo\": \"ping\"} and nothing else." with a 2-field schema | $0.05 | HTTP success, `served_model` in accepted ids, schema conformance, reasoning setting accepted, request body fields |
| S2 usage | Same prompt, `effort: low` | $0.05 | `usage.input/output/reasoning` present, integer, and not above `max_output_tokens`; the ledger reserve exceeds actual |
| S3 truncation | Prompt asking for a 400-word essay with `max_output_tokens: 64` | $0.05 | `TRUNCATED` class, no parse, reservation kept |
| S4 refusal/other | A benign prompt with an unsatisfiable schema constraint (documented per vendor) | $0.05 | Error class mapping (`SCHEMA_INVALID` or vendor 400) without a retry |
| S5 replay | Re-run S1 from the recorded reply with `ReplayTransport` | $0 | Replay hash binding; a changed prompt is refused |
| S6 ceiling | Two sequential calls with `max_calls: 1` | $0.05 | Second call refused before reservation, ledger shows one row |
| S7 Argon alias (optional, after 2026-12-15) | S1 on `gemini-4-argon` using a hand-authored V001 route | $0.05 | Whether `modelVersion` changes after the reroute |

5. **Verification procedure.** `python -s -m src.research.intelligence_v1 smoke --authorisation <file> --plan` prints calls and ceilings without dispatching; the owner reads it, then runs `smoke --execute`. The output is an audit file holding hashes, served model, usage, status and reserved cost, never a prompt or reply. The owner confirms the vendor console shows the same call count and a cost not above the reserved total; any difference is recorded, and the programme does not proceed until it is explained.

## 8. Preserve

- Hash-bound authorisation; worst-case reservation never released; no fallback model or provider; metadata-only audit.
- `Credential` redaction (`__repr__`, `__reduce__`) and the replay mismatch refusal.
- The Gemini/Codex response review (identity, exactly one turn/candidate, usage presence, secret screen) and the refuse-all-redirects HTTPS transport.
- `FixtureProvider` consume-once semantics and `PROVIDER_ACTIVATION_REQUIRES_OWNER_AUTHORISATION` default.
- One attempt per request in the historical runners; `ANTIGRAVITY_CONSUMER` permanently unavailable.

## 9. Cross-component notes for the principal

- **S01A/S01B.** The per-arm routing and identity recording (WP03) is a precondition for any fair lane comparison: arms must differ only by declared route and effort. `DEFAULT_ROLE_MODEL` assigns critics to a different vendor than generators, which is a design choice that needs the registry to carry the vendor.
- **S11.** Decide whether the TypeSafe navigation path stays. It duplicates credential handling and bypasses the shared ledger (F12, F13).
- **S13.** Review the `credential_env` allowlist (F10), the ledger lock file and the Windows environment-variable handling in WP02/WP05. This audit did not attack them.
- **S14.** Add the five new test modules to `tests/offline_inventory.json` with review reasons; the thread-race test must use `setswitchinterval` or it will pass by luck on a fast machine.
- **S12.** `operational.run` should receive a `Router`, not a provider, so `adaptation` children (which declare `reserved_children`, `provider_transport.py:155,171-173`) draw from the same durable ledger instead of an in-memory number. The existing `reserved_children` parameter is stored but never used in a check (VERIFIED-CODE: the only reference is the assignment at `:173`).
- Note: READINESS and HANDOVER sentences on activation ("one record plus one variable") and the AGENTS.md credential statement should be corrected after WP03.

## Appendix A: diagnostics performed

- Scratch dir: `C:\Users\runni\AppData\Local\Temp\claude\c--Users-runni-quant\56f52e0b-e366-4dfb-a533-398f689b47ea\scratchpad\S02\`.
- `python -s -m unittest tests.test_provider_transport_v1`: 18 tests OK.
- `diag1.py` (run with `PYTHONPATH=.`; fake transports, no endpoint): CLI authorisation without credential (case 1, F02); default budget refuses Opus (2); `as_of` default (3); non-JSON reply leaves no record (4, F08); retry reservation (5, F07); 8 threads, `max_calls=2` passed once by luck (6); model-mismatch accepted (7, F03); sequential ceiling correct (8); role refusal (9, F04); cumulative `reply_chars` (10); worst-case costs: Gemini 1.310724, GPT-6.1 Sol 1.280002 (11); `PATH` readable as credential (12, F10); audit keys `authorisation, authorises, calls, schema, usage` and no prompt or reply (13).
- `diag2.py`: 16 threads x 200 trials, `sys.setswitchinterval(1e-6)`, `max_calls=3`: maximum transport invocations 5 (F05).
- No real endpoint, CLI, credential or repository file was touched; no temporary code is production code.

## Appendix B: references (accessed 2026-12-10)

1. OpenAI, "Models", https://developers.openai.com/api/docs/models (no page date).
2. OpenAI, "GPT-6.2 Sol", https://developers.openai.com/api/docs/models/gpt-6.2-sol.
3. OpenAI, "GPT-6.1 Sol", https://developers.openai.com/api/docs/models/gpt-6.1-sol.
4. OpenAI, "Structured outputs", https://developers.openai.com/api/docs/guides/structured-outputs (read to the first ~100,000 characters).
5. OpenAI, "Your data", https://developers.openai.com/api/docs/guides/your-data.
6. OpenAI, "Authentication" (Codex), https://learn.chatgpt.com/docs/auth (redirect target of developers.openai.com/codex/auth).
7. Anthropic, "Models overview", https://platform.claude.com/docs/en/models/overview.
8. Anthropic, "Effort", https://platform.claude.com/docs/en/build-with-claude/effort.
9. Anthropic, "Structured outputs", https://platform.claude.com/docs/en/build-with-claude/structured-outputs (truncated; refusal/stop-reason sections not read).
10. Anthropic, "Legal and compliance" (Claude Code), https://code.claude.com/docs/en/legal-and-compliance.
11. Google, "Gemini models", https://aistudio.google.com/docs/models (redirect of ai.google.dev/gemini-api/docs/models); "Pricing", https://aistudio.google.com/docs/pricing (final 16,439 characters not read); "Gemini 4 Carbon", .../models/gemini-4-carbon; "Gemini 4 Argon", .../models/gemini-4-argon.
12. TypeSafe, System One API and models (cited by the repository; not re-fetched): https://docs.typesafe.ai/api/system-one, https://docs.typesafe.ai/models.

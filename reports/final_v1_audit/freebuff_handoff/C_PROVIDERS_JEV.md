# Workstream C — Providers and Jev

## Mission

Build one closed provider layer that can actually dispatch to Anthropic, OpenAI and Google, under a role-routed authorisation, with an identity check, a reservation that covers every retry, a cross-process spend ceiling and an audit record that contains no body. Then connect Jev through the same layer.

WP-09 and WP-10 are wave 1. Stop after WP-10. WP-11 starts only after Workstream B merges WP-08, because it consumes the typed memory record. WP-12 (activation) belongs to integration; do not implement it here.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-09, WP-10, WP-11.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §8 and §14.
- `../specialists/S02_provider_infrastructure.md` and the official model facts in §3.
- `../challenges/C1_scout_model_provider.md`.
- `../challenges/C3_security_adaptation.md` (provider section).
- `src/research/intelligence_v1/providers.py`, `provider_transport.py`, `jev.py`, `consumers.py`.
- `src/research/opportunity_scout/automation_v001/providers.py` (the hardened Gemini request code; reuse the pattern, not the contract).

## Branch and ownership

Branch `impl/v1-providers`, cut after G0.

You own:

- `src/research/intelligence_v1/providers.py`;
- `src/research/intelligence_v1/provider_transport.py`;
- new `src/research/intelligence_v1/spend.py`;
- new `src/research/intelligence_v1/transports/` (`anthropic.py`, `openai.py`, `gemini.py`, `fixture.py`);
- `src/research/intelligence_v1/jev.py`, `consumers.py`, `lifecycle.py`;
- new `tests/test_provider_v2.py`, `tests/test_provider_budget_v2.py`, `tests/test_jev_live_v1.py`.

You must not edit `operational.py`, `comparison.py`, `evaluation.py`, `lab_v1/scout.py`, `lab_v1/consumer.py` or any campaign file. Workstream B owns the Scout. Workstream G owns the CLI.

## Tasks

### WP-09 — Registry and transports

- Registry V002 with the entries in the specification and the verified facts:
  - `gpt-6.2-astra` $8/$40, 1.05M, 128K, cutoff 2026-05-18.
  - `gpt-6.2-sol` $2/$10, 1.05M, 128K, cutoff 2026-06-01.
  - `claude-opus-5-5` $4/$20, 1M, 128K, adaptive thinking, default medium.
  - `claude-fable-5-2` $8/$40, 1M, 128K, default high.
  - `claude-sonnet-5-5` $2/$10, 1M, 128K.
  - `claude-haiku-5-5` from $0.10/$0.50, 1M, 128K.
  - `gemini-4-carbon` 1,048,576; record the price conflict ($2/$10 introductory on 2026-11-10, $4/$20 on another page) and verify at activation.
  - `gemini-4-argon` `DEPRECATED`, routes to Carbon, refuse.
- `status`, `deprecated_on`, `routes_to`, `source_url`, `verified_at` per entry.
- `PROVIDER_ROUTING_V002`; a role is required.
- `ProviderSet` constructs the transports. No caller transport in production. `TransportFixture` only for `TEST_FIXTURE`.
- Check `model_returned`. Record it.
- Native structured output; validate; never repair.
- Credential env allowlist per adapter.

### WP-10 — Budget and audit

- Reservation `(1 + max_retries) × worst_case(prompt, max_output_tokens)`.
- `max_output_tokens` required; pre-dispatch token and money check.
- Cross-process locked spend ledger keyed by programme/route.
- Every attempt has a record, including invalid JSON and timeout.
- `max_usd` finite decimal; reject `inf`, `nan`, negative.
- Replay requires a non-null request hash.
- Closed failure classes.

### WP-11 — Jev

- `ADVISORY_REQUEST_V002` and `ADVISORY_RESPONSE_V002`.
- Route role `JEV_INTERPRETATION`.
- Validate every evidence ref.
- Guard: no classification change, no authority, `advisory_only: true`, no unknown hash.
- Consumers record `authorises: []`.
- TypeSafe path becomes `HISTORICAL`; the new layer does not read its key.

## Tests

Provider: deprecated refused; role required; model mismatch refused; caller transport refused; fixture labelled; schema refusal; returned model recorded; credential allowlist.
Budget: three attempts reserve three; 20 threads stay within `max_calls`; second process sees the ledger; `inf` refused; invalid JSON leaves a record; replay `None` refused; timeout classified.
Jev: fabricated ref refused; changed class refused; false headline refused; no call without authorisation; replay; consumer authority refused.

## Acceptance — G1-C, G2-C

- All tests pass on a fixture transport.
- A Scout batch can be authorised with three routes (GENERATION, CRITIC, REFINEMENT) and one provider set.
- No live call, key or endpoint is used.
- The README of the provider layer states that registration is not live compatibility, and a smoke receipt is the only proof.

## Prohibited

- Falling back to another model or provider.
- A caller-supplied transport in production.
- A credential in a file, log, audit or replay.
- A model alias accepted silently.
- A second Jev key path.
- A live call in a test.

## Report

State the files, the tests, the model table with sources, the budget arithmetic, the remaining activation steps for the owner, and the exact fixture commands.

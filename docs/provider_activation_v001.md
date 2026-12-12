# Provider activation V001

This document is the owner's activation procedure. It is not a claim that a
provider is active. No credential is in this repository. No live call was made
in the implementation programme.

## 1. What activation needs

1. One `PROVIDER_ROUTING_V002` file with a route per role and a ceiling.
2. One credential per adapter in the OS user environment.
3. A provider-side hard spend limit.
4. One fixture smoke and three live smoke receipts.
5. An owner decision on the first batch budget.

Activation is not "one authorisation record plus one environment variable".

## 2. Routing file

The smoke example below covers one role. A complete two-stage Scout run with
critique and refinement requires GENERATION, MEASUREMENT, CRITIC and REFINEMENT.
The operational runner checks the full set before its first call. Forge Hall
uses scripted fixtures exclusively.

Write `provider_routing.json`. It holds no secret. A production file has
`fixture: false`, a live adapter, a credential **variable name**, and an
absolute `ledger_path`:

```json
{
  "schema": "PROVIDER_ROUTING_V002",
  "owner": "OWNER",
  "programme_id": "PRG-001",
  "fixture": false,
  "ledger_path": "C:/Research/spend/PRG-001.jsonl",
  "routes": {
    "GENERATION": {
      "adapter": "ANTHROPIC_MESSAGES",
      "model_id": "claude-opus-5-5",
      "reasoning": "high",
      "max_output_tokens": 8000,
      "response_json": true,
      "schema": {"type": "object"},
      "schema_name": "generation_v1"
    }
  },
  "ceilings": {
    "max_calls": 6,
    "max_tokens": 200000,
    "max_usd": "25.00",
    "max_retries": 1,
    "timeout_s": 180
  },
  "credential_envs": {"ANTHROPIC_MESSAGES": "ANTHROPIC_API_KEY"}
}
```

The code does not add the routing hash. Run the smoke or `ProviderSet` to bind
it. A changed routing is `PROVIDER_ROUTING_CHANGED`; a new routing is a new
file, never an edit in place.

The activation smoke derives a copy of the routing with `max_output_tokens` at
most 256, one attempt and no retry. It records both the source and the derived
routing hashes. A smoke may lower an owner ceiling; it never raises one.

## 3. Credentials

| Adapter | Variable |
| --- | --- |
| `ANTHROPIC_MESSAGES` | `ANTHROPIC_API_KEY` |
| `OPENAI_RESPONSES` | `OPENAI_API_KEY` |
| `GEMINI_GENERATE_CONTENT` | `GEMINI_API_KEY` |

- Set the value in the OS user environment or an owner-controlled secret store.
- Never put it in the repository, a committed `.env`, a log, an audit record,
  a replay file or a screenshot.
- The audit record stores the variable name only.
- Rotate a key that appears in a transcript, a screenshot or a commit.
- Set a provider-side hard limit before the first batch. The code ceiling is a
  second line of defence, not the first.

The live smoke refuses with `SMOKE_CREDENTIAL_MISSING` before it builds a
transport when the named variable is absent or empty.

## 4. Smoke procedure

The smoke prompt asks for one JSON object with `status: "ok"` and the served
model id. The schema is closed: no other field is accepted. The output cap is
256 tokens, the ceiling is at most $1.00, and there is no retry.

### Fixture (offline, every commit)

```
python -s -m src.research.intelligence_v1 smoke \
  --routing tests/fixtures/provider_routing_fixture.json \
  --reply tests/fixtures/provider_reply.json \
  --out /tmp/smoke-receipt.json
```

The fixture transport must be labelled `TEST_FIXTURE`. It proves the wrapper,
the schema, the identity check, usage accounting and the receipt. It does not
prove a vendor works.

### Live (owner, once per vendor)

1. Write the production routing and the owner authorisation
   (`PROVIDER_SMOKE_AUTHORISATION_V001`).
2. Set the credential and the provider-side hard limit.
3. Run:

```
python -s -m src.research.intelligence_v1 smoke \
  --routing provider_routing.json \
  --authorisation smoke_authorisation.json \
  --live --out receipts/smoke-anthropic.json
```

4. Assert HTTP success, `model_returned` equal to the authorised model, a valid
   schema, a usage block and elapsed time below the timeout.
5. Send one deliberately invalid schema request. Assert a refusal, not a repair.
6. Replay the recorded reply. Assert the same body and no second call.

Every refusal is a stable code: `SMOKE_NOT_AUTHORISED`,
`SMOKE_CREDENTIAL_MISSING`, `SMOKE_CEILING`, `SMOKE_MODEL_MISMATCH`,
`SMOKE_SCHEMA`, `SMOKE_LEDGER_REQUIRED`.

## 5. Smoke receipt

```json
{
  "schema": "PROVIDER_SMOKE_RECEIPT_V001",
  "status": "PASS",
  "vendor": "anthropic",
  "adapter": "ANTHROPIC_MESSAGES",
  "model": "claude-opus-5-5",
  "model_returned": "claude-opus-5-5",
  "date": "YYYY-MM-DD",
  "request_sha256": "...",
  "routing_sha256": "...",
  "source_routing_sha256": "...",
  "usage": {"input_tokens": 0, "output_tokens": 0,
            "reasoning_tokens": null, "usage_state": "REPORTED"},
  "cost_usd": "0.000000",
  "fixture": false,
  "replay": false,
  "limitation": "A smoke proves the provider pipe; it does not prove research quality.",
  "authorises": []
}
```

The receipt has no prompt body and no credential value. A receipt that contains
either is refused by the test suite.

## 6. What a smoke proves

| Test | Proves |
| --- | --- |
| Identity | The vendor served the authorised model |
| Schema | Structured output works or is refused |
| Usage | Token accounting is reported |
| Ceiling | A low ceiling refuses before dispatch |
| Replay | A run is reproducible without a second call |
| Refusal | An invalid request does not become a fabricated answer |

It does not prove research quality, a price, a licence or a scientific claim.

## 7. Subscription CLI routes

Subscription CLI routes are `HISTORICAL_OPTIONAL`. They are not the primary
route. A batch programme uses API keys. An attended pilot may record a CLI
route with `charge: UNKNOWN`; the billing basis is not knowable from the vendor.

## 8. What remains external

- The credentials.
- The provider-side hard limit.
- The spend approval.
- The three live receipts.
- The model-stack decision, which needs the evaluation protocol.

The code is ready so that these are the only steps. The implementation
programme cannot take them.

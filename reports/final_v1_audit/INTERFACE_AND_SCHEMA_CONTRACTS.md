# Interface and schema contracts

**These contracts bind every implementation work package. Field names are exact. A change is a new version.**

## 1. Common rules

1. Every record has `schema` (exact string), a content hash (`*_sha256`) computed over the record without the hash field, and `authorises: []`.
2. Strict validation: an unknown field is refused. No silent trimming.
3. Hashes are SHA-256 over `canonical_bytes` (sorted keys, no NaN, UTF-8, trailing newline).
4. Dates are ISO 8601 with an offset. Money is a decimal string, never a binary float. Units are named in the record.
5. A create-once record is written with `O_CREAT|O_EXCL`, flushed and fsynced. A partial write leaves no manifest.
6. A V001/V002 record is never rewritten. New fields mean a new schema name. A loader may read an old version only through a declared adapter that does not change the old bytes.
7. A record that contains a human decision carries `review_is_human: null` unless a named human signed it. `authorises` stays empty.

## 2. Research programme

### `RESEARCH_PROGRAMME_V001`

```
schema: "RESEARCH_PROGRAMME_V001"
programme_id: string            # owner-assigned, [A-Za-z0-9_-]{1,64}, immutable
owner: string
created_at: ISO8601
question: string
claim_grade: "EXPLORATORY" | "CONFIRMATORY"
datasets: [{sha256, fixture, licence_ref}]
runs: [RUN_ROW_V001]
confirmations: [CONFIRMATION_ROW_V001]
journal_sha256: string
authorises: []
```

`RUN_ROW_V001`: `{run_id, campaign_id, plan_sha256, output_root, status, selection_start, selection_end, confirmation_dataset_sha256, trials, deflation_basis, created_at, anchor_sha256}`.
`status`: `PLANNED`, `RUNNING`, `COMPLETE`, `FAILED`, `INTERRUPTED`, `ABANDONED`.
`CONFIRMATION_ROW_V001`: `{candidate_id, run_id, status, claim_grade, basis}`.

**Invariants.**

- `plan_sha256` appears once per programme.
- A `confirmation_dataset_sha256` used by a `CONFIRMED_EXPLORATORY` or `CONFIRMED` row cannot be used again.
- A run is never removed.
- The journal is a hash chain over the rows in order. An edited row is `PROGRAMME_CHANGED`.

## 3. Run manifest and anchor

### `RUN_ROOT_MANIFEST_V001`

```
schema, run_id, plan_sha256, summary_sha256,
artifacts: [{path (relative), sha256, kind}],
created_at
```

`kind`: `PLAN`, `SUMMARY`, `LEDGER`, `DATASET_MANIFEST`, `STAGE_SPEC`, `STAGE_RESULT`, `PBO`, `CONFIRMATION`, `REPORT`, `MEMORY`, `OTHER`.

### `RUN_ANCHOR_V001`

```
schema, run_id, root_sha256, signature, key_fingerprint,
signed_at, status: "ANCHORED" | "UNANCHORED"
```

**Invariants.** The private key and the trust file are outside the checkout. `verify_anchor` recomputes the root from the files. A changed file is `CONTENT_CHANGED` even if the internal hash chain was recomputed.

## 4. Campaign

### `LAB_CAMPAIGN_V003`

Extends V002 with:

```
programme_id: string
handoff_sha256: string | null
experiments: [{
  id, hypothesis_id, family, comparison_family,
  claim_sha256: string | null,
  spec_sha256: {crucible, whetstone, temper},
  measurement_bound: bool,
  specs: {crucible, whetstone, temper},
  review_tier, tags, tuning, hypothesis
}]
partial: bool | null
partial_reason: string | null
```

**Invariants.**

- `max_experiments == len(experiments)` unless `partial: true` and a reason.
- With a handoff, each experiment equals a handoff card by `id`, `hypothesis_id`, `family`, `comparison_family` and the three `spec_sha256`.
- `plan_sha256` covers the handoff hash, the claim hashes, the spec content hashes and the programme id.
- `review_tier` is derived from the handoff or from the investigation handoff; `HIGH`/`STANDARD` are accepted only for a V002 manifest.

## 5. Scout handoff

### `SCOUT_TO_LAB_HANDOFF_V002`

```
schema, objective_sha256, lane, batch_id,
provider: {adapter, model_id, model_returned, reasoning, prompt_sha256},
cards: [CARD_V002],
deferred: [{id, reason}],
dropped: [{id, reason}],
handoff_sha256, authorises: []
```

`CARD_V002`:

```
id, hypothesis_id, hypothesis, claim_sha256,
mechanism: {actor, friction, information_channel, transmission, sign, horizon},
measurement_plan: MEASUREMENT_PLAN_V002,
comparison_family,
review_tier: "EXPLORATORY_PANEL" | "DOCUMENTARY" | "CONFIRMATORY",
specs: {
  crucible: {path, sha256},
  whetstone: {path, sha256},
  temper: {path, sha256}
},
card_sha256
```

**Invariants.**

- `entered == len(cards) + len(deferred) + len(dropped)`. A silent drop is `MECHANISM_UNACCOUNTED`.
- Every card has a complete measurement plan and three spec hashes.
- A card with a `STOPPED` source cannot be in `cards`; it goes to `deferred` with `SOURCE_STOPPED`.
- `handoff_sha256` is re-derived by the consumer. A comment in the file is not a field.

## 6. Measurement plan

### `MEASUREMENT_PLAN_V002`

```
predictor: {name, definition, unit, source_fields: [string], decision_clock}
outcome: {name, definition, horizon_periods, realisation_clock}
population: {description, universe_rule, survivorship_treatment}
join: {keys: [string], max_lag_periods}
sample: {expected_n, history_start, min_periods}
falsifier: {stage, metric, comparator, threshold}
mde: {metric, value, basis}
competing_explanations: [string]
cheapest_weakening: string
source_bindings: [{source_id, state, evidence_sha256, fields: [string]}]
```

`decision_clock` / `realisation_clock`: `OBSERVATION`, `AVAILABILITY`, `INGESTION`, `TARGET_REALISATION`.
`state`: `VERIFIED_ACCESSIBLE`, `DECLARED_ACCESSIBLE`, `UNKNOWN`, `STOPPED`.

**Invariants.** `falsifier.threshold` must be at least as strict as the executed gate. `mde.value > 0`. `expected_n >= min_periods`. `source_bindings` cannot be empty.

## 7. Memory

### `MEMORY_RECORD_V002`

```
schema, record_id, programme_id, investigation_id, claim_sha256,
mechanism: {actor, friction, information_channel, transmission, sign, horizon},
predictor, outcome, population, dataset_sha256,
stage, outcome_class, failure_class, evidence_grade,
blockers: [string], sample: {n, periods}, cost_sensitivity,
reconsider_if: [string], source_refs: [string],
created_at, authorises: []
```

`outcome_class`: `SUPPORTED`, `CONTRADICTED`, `UNINFORMATIVE`, `UNRESOLVED`, `CONFIRMED`, `REJECTED`, `OPERATIONAL_FAILURE`.
`failure_class`: the existing taxonomy, or `null`.
`reconsider_if`: subset of `NEW_DATASET`, `NEW_PERIOD`, `NEW_MEASUREMENT`, `REGIME_CHANGE`, `COST_REGIME`.

**Invariants.** `CONFIRMED` is success. `SUPPORTED` never closes a mechanism. Only `CONTRADICTED` with an observed falsifier may close one.

## 8. Providers

### `PROVIDER_ROUTING_V002`

```
schema, owner, programme_id,
routes: {ROLE: [{adapter, model_id, reasoning, max_output_tokens}]},
ceilings: {max_calls, max_tokens, max_usd, max_retries, timeout_s},
credential_envs: {ADAPTER: ENV_NAME},
created_at, authorises: []
```

`ROLE`: `GENERATION`, `CRITIC`, `REFINEMENT`, `MEASUREMENT`, `JEV_INTERPRETATION`, `SUMMARISATION`.
`adapter`: `ANTHROPIC_API`, `OPENAI_API`, `GEMINI_API`, `TEST_FIXTURE`.

**Invariants.** A role is required. A `DEPRECATED` or `ALIAS_ROUTED` model is refused. `max_output_tokens` is required and ≤ the model maximum. `max_usd` is a decimal string and finite.

### `PROVIDER_CALL_RECORD_V002`

```
schema, programme_id, role, adapter, model_id, model_returned,
request_sha256, prompt_sha256, reply_sha256,
attempts, status, code, usage_state,
input_tokens, output_tokens, reasoning_tokens,
reserved_usd, actual_usd, elapsed_s,
credential_source (name only), authorises: []
```

`status`: `OK`, `FAILED`, `INVALID_REPLY`, `TIMEOUT`.
`usage_state`: `REPORTED`, `UNKNOWN`.

**Invariants.** `model_returned == model_id` for `OK`. `reserved_usd >= (1+max_retries) × worst_case` at the attempt level. No body is stored.

## 9. Selection and confirmation

### `SELECTION_ACCOUNTING_V002`

```
schema, family, family_sha256,
trial_count_method: "DISTINCT_BASE_TEMPER_CONFIGURATION",
trial_count, trial_ids: [string],
dispersion, dispersion_unit, dispersion_method,
cost_stress_count, tuning_count,
created_at
```

**Invariants.** `trial_count == len(trial_ids)`. `dispersion` is in per-period units. The same record is read by the candidate and the confirmation.

### `PBO_RESULT_V004`

```
schema, family, family_sha256, matrix_sha256,
blocks, splits, split_se, pbo, pbo_upper,
group_size, gate, status, created_at
```

`status`: `PASS`, `FAIL`, `NOT_COMPUTED`.
**Invariants.** `splits >= 200` where the matrix allows; otherwise `NOT_COMPUTED`. `gate ≤ 0.5` for exploratory, `≤ 0.2` for confirmatory.

### `CONFIRMATION_V003`

```
schema, programme_id, candidate_id, run_id, claim_grade,
confirmation_dataset_sha256, selection_range, confirmation_range,
deflation_basis: {n, sigma, unit, method, source},
dsr, gate, mde, status, one_use,
created_at, authorises: []
```

`status`: `CONFIRMED`, `EXPLORATORY_CONFIRMED`, `REJECTED`, `UNDERPOWERED`, `NOT_COMPUTED`.
**Invariants.** `n` and `sigma` equal the selection accounting. `one_use: true`. `status` re-derives the basis.

## 10. Data

### `LAB_DATASET_V003`

Extends V002 with:

```
provenance: {
  fixture_class: "SYNTHETIC" | "RETROSPECTIVE" | "PUBLIC" | "LICENSED_VENDOR",
  licence_ref, custody_sha256, vendor, extract_sha256, terms_sha256
},
return_basis: "TOTAL_RETURN" | "PRICE_ONLY",
delisting_policy: "RETURN_REQUIRED" | "DECLARED_ABSENT"
```

**Invariants.** A non-synthetic class requires a custody record whose hash matches. `LIVE` requires a licence reference and a terms hash. The provenance is in the hashed spec and the manifest.

## 11. Inference

### `INFERENCE_RESULT_V002`

```
schema, method: "EWC" | "HAC" | "BLOCK_BOOTSTRAP",
periods, overlap, persistence, nu, critical_value,
estimate, statistic, p_value, mde, classification,
limitations: [string]
```

`classification`: `SUPPORTED_ASSOCIATION`, `NO_ASSOCIATION_DETECTED`, `UNRESOLVED_INSUFFICIENT_PERIODS`, `UNRESOLVED_PERSISTENCE`, `UNDERPOWERED`.
**Invariants.** `nu >= overlap`. `periods >= 36` unless `UNRESOLVED_INSUFFICIENT_PERIODS`. `mde > 0`.

## 12. Temper and Whetstone specs

### `TEMPER_SPEC_V002`

Adds to V001:

```
execution: {signal_lag_dates: int >= 0, decision: "PREVIOUS_CLOSE", trade: "NEXT_CLOSE"}
return_basis: "TOTAL_RETURN" | "PRICE_ONLY"
costs: {basis: "PER_ONE_WAY_TURNOVER_COMBINED" | "PER_SIDE", commission_bps, slippage_bps, borrow_bps_daily}
stress: {multiplier: 2.0, gate: true}
benchmark: {kind: "ZERO" | "UNIVERSE_EQUAL_WEIGHT_GROSS", universe_rule}
drawdown_includes_initial: true
```

### `WHETSTONE_SPEC_V002`

Adds to V001:

```
decision_clock: "ROW_CLOSE"
horizon_periods: int >= 1
purge_basis: "TARGET_REALISED_AT"
min_test_dates: int >= 36
minimum_skill: float > 0
baselines: ["TRAIN_MEAN", "OLS", "RIDGE", "ONE_FEATURE_SORT", "FACTOR_COMPOSITE"]
```

**Invariants.** A purge by calendar date is refused. `horizon_periods` must equal the Temper holding period or a declared mapping.

## 13. Battle

### `BATTLE_STRATEGY_STATE_V003`

Adds to V002:

```
source: {campaign_id, claim_sha256, anchor_sha256, result_sha256 (re-derived), claim_grade}
family_key: includes strategy_state_hash
```

**Invariants.** The bridge re-derives `result_sha256` and calls `campaign.status`. A state from an unverified source is refused. A family with mixed `strategy_state_hash` is refused.

## 14. Jev

### `ADVISORY_REQUEST_V002`

```
schema, record_sha256, evidence_refs: [string], question,
allowed_claims: [string], forbidden_claims: [string], output_schema
```

### `ADVISORY_RESPONSE_V002`

```
schema, interpretation, competing_explanations: [string],
evidence_refs: [string], confidence, limitations: [string],
suggested_follow_ups: [string], advisory_only: true
```

**Invariants.** Every ref exists in the record. `advisory_only` cannot be false. A classification field is not present.

## 15. Evaluation

### `RATING_ROW_V002`

```
schema, item_id (HMAC), rater_id, score (0-4), ready (bool),
minutes, notes_scanned, created_at
```

**Invariants.** No arm field. No rater name in the item. Free text is scanned for an arm name. A missing required item is scored zero under ITT.

## 16. Compatibility matrix

| Old | New | Reader | Writer |
| --- | --- | --- | --- |
| `LAB_CAMPAIGN_V002` | `V003` | V002 adapter, unchanged semantics | New runs write V003 |
| `SCOUT_TO_LAB_HANDOFF_V001` | `V002` | Refused for a new campaign; retained for replay | New runs write V002 |
| `MEMORY_RECORD_V001` | `V002` | Read-only index adapter | New records V002 |
| `CONFIRMATION_V002` | `V003` | V002 retained for historical replay | New runs V003 |
| `PBO_RESULT_V003` | `V004` | V003 retained | New runs V004 |
| `LAB_DATASET_V002` | `V003` | V002 verifies; new builds V003 | New builds V003 |
| `BATTLE_STRATEGY_STATE_V002` | `V003` | V002 ledger replays byte for byte | New states V003 |

**Refusal on a mixed manifest.** A V003 campaign cannot contain a V002 experiment. A V002 campaign remains reproducible; it is not extended.

## 17. Error-code rules

- A code is `UPPER_SNAKE_CASE`, optionally with `:detail`.
- A code means one thing. Do not reuse it.
- A refusal is not an exception message for a user; it is a machine-readable outcome. The CLI prints the code and a short remedy.
- The code list in each work package is the minimum. New codes are allowed only with a test.

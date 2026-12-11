# C1: Independent challenge — Scout, Forge, model stack and providers

**Challenger C1. Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. 2026-12-10. Read-only; all probes ran in `%TEMP%\c1probe` and `%TEMP%\c1demo`. No provider, model, credential, external source or production file was touched.**

## 0. Summary

The specialist findings are mostly right; several are more serious than their labels suggest. I confirmed every tested specialist claim; one needs a correction (a cosmetic refinement must be a non-whitespace change) and two need narrower scope. I refuted no specialist finding outright, but two **official-record** claims: that provider activation needs "one authorisation record plus one environment variable", and that `provider_transport.py` is the only place a model credential is read.

The largest missed fact is operational. The default authorisation cannot run **one** Opus 5.5 call: the worst case is $2.56 against a $1.00 default ceiling, so dispatch is refused before any network activity (verified). A six-call Scout batch reserves **$15.36**, needs `max_calls >= 6`, and needs a caller-supplied transport that does not exist in the package. With no reported usage, the default token ceiling fails on call two (`256004 > 200000`, verified). A live Scout is not "one record plus one variable"; it is two role authorisations, a real transport and non-default ceilings.

The main architectural recommendation is too large for the evidence. The measurement plan is already carried in the handoff as `measurement_plans`; the consumer drops it. The smallest fix is to copy it, hash the spec content and bind the Scout handoff hash into the campaign plan, not to invent a `SCOUT_TO_LAB_HANDOFF_V002` and a new model-driven `PROBE` stage. The confirmed stopped-source defect is a deterministic catalogue check, not a generation stage.

Per-role model allocation is speculation. Role separation is justified by the liveness defect and by self-preference evidence; the specific model names are not. Gemini 4 Argon is deprecated for the AI Studio API from 2026-12-15 and reroutes to Carbon at the same price; the registry cites the Vertex page, which still lists Argon as GA. The registry lacks GPT-6.2 Astra/Sol, Fable 5.2, Sonnet 5.5 and Haiku 5.5. The provisional economical default should be the cheaper current model (GPT-6.2 Sol), with Opus 5.5 and Fable 5.2 as arms, not a declared ranking.

Citations I checked are real: Si et al. (ICLR 2026), Ueda et al. (SIGDIAL 2025) and Stechly et al. (ICLR 2025). Some claims made from them are overreach.

## 1. Verdict table

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 1 | S01A-F01: the measurement plan is discarded before the campaign | **CONFIRMED** | `consumer.py:93-140` copies only `EXPERIMENT_FIELDS`; `measurement_plans` is never read. Probe P6: campaign keys have no plan, and both experiments carry the caller's spec paths. |
| 2 | S01A-F02: one provider cannot serve generation and criticism | **CONFIRMED** | `provider_transport.py:210-213`; probe P2: `PROVIDER_ROLE_NOT_AUTHORISED:CRITIC`, zero dispatches. `operational.py:335-339,563` uses one object for both roles. |
| 3 | S01A-F03: a STOPPED source reaches a READY handoff | **CONFIRMED** | `operational.py:201-209` records the stop; `scout.py:46-66` validates text only; `operational.py:488` checks presence. Probe P5: `READY_FOR_LAB_HANDOFF`, `VALID`. |
| 4 | S01A-F04: stage 2 silently drops mechanisms | **CONFIRMED** | `scout.py:107-145` requires only that `rejected` is a list. Demo: 6 ideas, 2 cards, `rejected: []`. |
| 5 | S01A-F06/F07: model and prompt provenance are not recorded | **CONFIRMED** | `scout.py:129,269` writes the constant `SUPPLIED_BY_CALLER_NOT_VERIFIED`; `operational.py:600` overwrites `plan2` identity; demo `session.json` stores `Ideas: []`. |
| 6 | S01A-F09: the handoff cannot express the derived tier or a claim | **CONFIRMED** | `operational.py:510` accepts only STANDARD/HIGH; `campaign.py:38` `TIERS`; no claim or investigation handoff is set by `consumer.build`. |
| 7 | S01A-F12: a HARD finding is resolved by a cosmetic edit | **CONFIRMED, with correction** | `scout.py:380-390` requires only `before != after`. Probe P4b: appending `X` was accepted. Appending a space is refused because `_text` strips it, so the claim "any character" is too strong; "any non-whitespace change" is exact. |
| 8 | S01B-F01: the blinded sheet publishes the shuffle seed | **CONFIRMED** | `evaluation.py:blind` returns `"seed"`; `key_for` uses the same seed and order. Probe P1 recovered all four arms from eight items. |
| 9 | S01B-F02: failed arms are dropped from scoring | **CONFIRMED** | `comparison.py:133-190` records `ARM_FAILED`; `score` (`:244`) passes only `items`; `evaluate` skips a batch missing on either side. |
| 10 | S01B-F03/F04: arms lack model identity; no rating I/O | **CONFIRMED** | `evaluation.py:_key_rows` stores arm, batch and card hash only; `__main__.py:38-61` has no rating command. |
| 11 | S02-F01: the registry is stale and Argon is deprecated | **CONFIRMED, with a surface conflict** | `providers.py:48-81`; OpenAI and Anthropic pages (2026-12-10) confirm GPT-6.2 Astra/Sol and Fable 5.2. AI Studio deprecations say Argon reroutes to Carbon on 2026-12-15; the Vertex page the registry cites says GA until 2027-10-13. |
| 12 | S02-F02: no production vendor transport exists | **CONFIRMED** | `provider_transport.py:144-229` takes a caller callable; no `CLAUDE_CLI`, `CODEX_CLI` or `GEMINI_API` implementation exists in this package. |
| 13 | S02-F03/S13-F04: the returned model is not checked; `role=None` bypasses | **CONFIRMED** | Probe P2: a reply labelled `claude-fable-5-2` was accepted and the audit said `claude-opus-5-5`; `role=None` succeeded. |
| 14 | S13-F03: the retry loop reserves one call but can dispatch three | **CONFIRMED** | Probe P3: 3 dispatches, `calls=1`, `reserved_usd=2.560008`; the possible spend is three times the reservation. |
| 15 | S13-F01: research hashes are unkeyed | **CONFIRMED; severity contested** | All records are SHA-256 chains with no signature; a writer can rewrite and recompute. It is CRITICAL under the brief's definition if any agent process can write, HIGH if the threat model is one trusted local owner. |
| 16 | S04-F01/S12-F01: the Scout handoff is outside the campaign plan | **CONFIRMED** | `campaign.py:121-137` verifies an optional **investigation** handoff and `_plan_value` (`:238-315`) hashes it; `consumer.build` never sets it, and `source_binding.json` is not read by `campaign.check`. Probe P6: no handoff or measurement plan in `campaign.json`. |
| 17 | S02-F12: Jev has two unrelated live paths | **PARTLY TRUE** | `jev.py:348-384` prepares/imports with no dispatcher; `jev_navigation_integration_v1/workspace.py:110-148` has a TypeSafe key path. I read both; I did not run the full Jev path. |

## 2. Evidence for the consequential claims

### 2.1 The measurement plan does not reach the campaign (S01A-F01)

`consumer.build` copies only `EXPERIMENT_FIELDS` (`consumer.py:35,123`); `measurement_plans` is not written to the manifest or the binding (`consumer.py:147-163`). Probe P6 built a campaign from the demo handoff. `campaign.json` keys were `campaign_id, dataset, experiments, fixture, question, rules, schema, selection`; `measurement_plans` was absent. The handoff's specs for both experiments were `{crucible.json, whetstone.json, temper.json}`; the caller's paths `{c.json, w.json, t.json}` replaced them in both. The campaign hashes spec JSON content, so the plan would change, but the **measurement** did not travel.

The demo shows the mismatch: `INV1-E01` tests "customer concentration" → "gross margin change" on field `contract_renewal_month`, and `INV1-E02` tests "fuel surcharge" → "inventory days" on field `surcharge`; both carry one spec triple and one `comparison_family`. A single Whetstone feature set cannot test both predictors unless it is generic. The defect is not the path substitution—the owner approves the resulting plan hash—but that the approved plan omits the reviewed measurement.

### 2.2 One provider cannot serve two roles (S01A-F02)

`AuthorisedProvider.complete` checks `role is None or role == authorisation["role"]` (`provider_transport.py:210-213`). `operational.run` uses one object with `role="GENERATION"` for generation and `role="CRITIC"` for three critics. A single-role provider therefore pays for generation and then aborts. Probe P2 produced `PROVIDER_ROLE_NOT_AUTHORISED:CRITIC` with zero transport calls; the refusal precedes the reservation, but the generation spend is already committed.

The registry's own defaults are different models: `DEFAULT_ROLE_MODEL` is Opus 5.5 for GENERATION and GPT-6.1 Sol for CRITIC (`providers.py:37-41`). A live batch cannot use that default through one provider. A `ProviderSet` or two authorisations is the minimum fix. Removing the role check is not acceptable: it is the only place the authorised role is enforced.

### 2.3 A stopped source passes (S01A-F03)

`objective()` accepts a catalogue row with `access: "STOPPED"`, adds it to `measurement_context.stopped_sources`, and refuses only a row that is both `ACCESSIBLE` and stopped (`operational.py:201-209`). The card contract (`scout.py:46-66`) validates that `measurement.source` is non-placeholder text; it never compares it with the catalogue. `validate_handoff` checks that a plan exists and its fields are non-UNKNOWN; it does not check access (`operational.py:488-540`).

Probe P5 built an objective with `closed archive` recorded STOPPED, set a card's measurement source to `closed archive`, and called `handoff`. Result: `READY_FOR_LAB_HANDOFF`, one accepted experiment, measured source `closed archive`, `validate_handoff` `VALID`.

This is a deterministic validation gap. A model-driven `PROBE` stage would not close it: a model can still name a stopped source, and the same check would be needed after the probe. The cheap fix is a catalogue lookup in `_measurement` or a post-card validator, with `STOPPED` refused, `UNLISTED` deferred with a reason, and `ACCESSIBLE` recorded with the catalogue entry hash.

### 2.4 The blinding leak and the failed-arm drop (S01B-F01/F02)

`blind()` returns the seed in the rater-facing object (`evaluation.py:blind`). `key_for` and `blind` shuffle `range(n)` with the same seed, and `run_generation` emits items arm by arm. Probe P1 used four arms × two batches, called `blind(seed=123456)`, reconstructed the permutation with `random.Random(sheet["seed"]).shuffle(range(8))`, and recovered all four arms exactly. The protocol document also publishes the seed (`protocol(..., seed=...)`), so a rater has two copies.

`score()` passes `items` to `evaluate` but not `failures` (`comparison.py:244`); `evaluate` skips a batch missing on either side. A failed batch therefore removes the arm's worst cases from the paired difference, and its denominator is cards produced, not cards declared. The docstring says a failure "counts as not measurement-ready"; the scorer does not implement that.

### 2.5 The returned model is not checked (S02-F03/S13-F04)

`AuthorisedProvider.complete` accepts a reply dict, validates `json` or `text`, and records `model_id = authorisation["model_id"]` (`provider_transport.py:270-277`). It never reads a `model` field from the reply. Probe P2's fake transport returned `{"json": {...}, "model": "claude-fable-5-2"}`; the call succeeded and the audit record said `claude-opus-5-5`. A server-side alias, a misconfigured endpoint or a malicious transport can therefore be recorded as the authorised model.

`role=None` is a second bypass: a caller that omits the role skips the check. The Scout passes explicit roles, but a future caller may not. Make the role required.

### 2.6 The default authorisation is unusable (missed by S01A/S02)

`authorisation()` defaults are `max_calls=1`, `max_tokens=200_000`, `max_usd="1.00"`, `max_retries=0` (`provider_transport.py:83-95`). For Opus 5.5 the worst case is 128,000 output tokens × $20/M = **$2.56**. Probe P4: a default authorisation for Opus refused the first call with `PROVIDER_SPEND_BUDGET_EXHAUSTED:2.560008>1.000000`. GPT-6.1 Sol is $1.28, also above the default. The registry's default generation model therefore cannot dispatch under the default authorisation.

A six-call batch reserves $15.36 (verified: `REG.cost_usd("claude-opus-5-5", 0, 128000*6)`). S01A's arithmetic is right, but it is a **reservation**, not an expected cost. At 8k input and 4k output per call, six calls cost about $0.67 at Opus list prices. The difference matters: the owner must set a ceiling above $15.36 even though the expected spend is under $1. A declared `max_output_tokens_per_call` (for example 8k) would make the reservation close to the expected cost and would also fix the token-accounting problem in Section 5.

## 3. Architecture challenge

### 3.1 Is DIVERGE → PROBE → CARD justified?

No, not as a default. Each confirmed failure is a deterministic contract gap: a stopped source passes a catalogue lookup, the measurement plan is dropped by the consumer, stage 2 has no partition rule, and a cosmetic edit satisfies a HARD finding. A `PROBE` model call would add a third stochastic step and a third prompt. It could improve feasibility judgments, but the repository has no evidence for that. The closest evidence is Ueda et al. (SIGDIAL 2025), which finds that critic-side diversity and up to three critique–revision turns improve diversity and feasibility in **NLP research ideation**; it does not test a measurement probe, and it does not test quantitative finance. Si et al. (ICLR 2026) finds that pre-execution novelty ratings do not survive execution; that argues for measuring execution, not for adding a pre-card model stage.

The cheapest design that closes the confirmed defects is:

- Keep two generation calls (diverge, card).
- Add a deterministic `source_access` field to every card and validate it against the objective catalogue.
- Add a deterministic `measurement_binding` check: predictor and outcome in the card must equal the Whetstone feature and target in the spec; the panel field must exist; the population and window must match the panel.
- Require every stage-1 idea to be carded or rejected with a reason.
- Re-run the same critic on a revised card, or require a structured resolution, before accepting a HARD response.

If a `PROBE` is still wanted, make it an arm (`FORGE_PROBE`) with the same endpoint and cost-per-ready-card measurement. Do not make it the default before the card-stage study.

### 3.2 Is the per-role model allocation supported?

Only partly. The **separation** is supported: a single role cannot serve the Scout (verified), and self-preference is a documented risk (Panickssery et al., NeurIPS 2024), although its magnitude is contested. A different-vendor critic is a reasonable default **for an experiment**.

The **specific allocation** is not supported. There is no quantitative-finance benchmark of hypothesis quality for these models. S01B says so. The registry's defaults (Opus for generation, GPT-6.1 Sol for critic) are a policy choice, not a measured ranking. Current facts: GPT-6.2 Sol $2/$10, Astra $8/$40 (1.05M/128k); Opus 5.5 $4/$20 and Fable 5.2 $8/$40 (1M/128k); Sonnet 5.5 $2/$10, Haiku 5.5 from $0.10/$0.50; Gemini Carbon $4/$20 (1M context, 64k default output), with Argon rerouting to Carbon on 2026-12-15 for the AI Studio API.

A defensible provisional default: GPT-6.2 Sol for generation and measurement, a different-vendor critic (Opus 5.5 or Gemini Carbon), Haiku 5.5 for summarisation, deterministic code for mechanical checks; Opus 5.5, Fable 5.2, GPT-6.2 Astra and Gemini Carbon are arms. Do not declare a winner.

### 3.3 Is a handoff V002 the smallest fix?

No. The handoff already has `measurement_plans`; the consumer drops it. The campaign already hashes spec JSON content; the handoff's spec values are bare names. The investigation handoff exists and the campaign verifies it if the manifest sets `handoff`. The smallest fix is:

1. `consumer.build` copies `measurement_plans`, `objective_sha256` and a per-experiment `card_sha256` into the manifest or a hash-bound sidecar.
2. `campaign._plan_value` includes the Scout handoff hash and the measurement plans. (It already includes the optional investigation handoff hash.)
3. `campaign._validate` refuses a manifest whose plan's predictor/outcome/population/window are not those in the Whetstone spec and the dataset.
4. `consumer.build` hashes the three spec files and stores the digests; `status` re-hashes them. The plan already does this; the binding should expose it.
5. For a non-synthetic fixture, require a verified `INVESTIGATION_HANDOFF_V001` (S04's object) and compare its experiments with the manifest. The Scout handoff is not a substitute for a reviewed claim.

A `SCOUT_TO_LAB_HANDOFF_V002` is justified only if the Lab needs a per-card measurement binding in the plan hash and a server-side refusal of a mismatch. That is a schema change with a migration and two representations of the same claim. Do it after the minimal binding is tested, not as the first fix.

### 3.4 Cheaper alternatives the specialists did not test

- **One strong model with a checklist and deterministic validation.** Two calls (diverge, card) plus a deterministic source/field check may beat six calls on cost per ready card. The demo spends six calls on two cards; no human has rated either. The marginal value of critics 2–3 and refinement is unmeasured.
- **Two independent generators and a deterministic selection step.** This buys diversity without a critic chain. It is a clean arm: two calls, two model families, select by the checklist. It is not in S01A's or S01B's arms.
- **Literature retrieval instead of more critics.** S01A's WP06 proposes a bounded retrieval arm. That is the right place for novelty, but it is an experiment, not a V1 gate. A `NOT_CHECKED` label is the honest V1 state.

The evaluation should compare at least: `FORGE_CONTROL` (1 call), `FORGE_MEASURE` (2), `FORGE_MEASURE + deterministic gate` (2), `FORGE_MEASURE + 3 critics + refinement` (6), and `TWO_GENERATORS + deterministic select` (2–4). Primary endpoint: adjudicated measurement-ready per declared card, intention to treat. Secondary: analyst minutes and model dollars per ready card. No arm is the default until this runs.

## 4. Citation and evidence quality

- **Si, Hashimoto and Yang, "The Ideation–Execution Gap", ICLR 2026.** Real; I read the proceedings abstract. LLM ideas are rated more novel before execution but lose more after execution. The specialists use it correctly as a warning about pre-execution scores; it does **not** show that measurement-first generation or a PROBE stage improves execution.
- **Ueda et al., "Exploring the Design of Multi-Agent LLM Dialogues for Research Ideation", SIGDIAL 2025.** Real. More critics (about three), deeper critique–revision (about three turns) and critic-side diversity improve diversity and feasibility, with diminishing returns. This supports three critics as a default arm, but the task is NLP ideation and the endpoint is not measurement readiness; it is not evidence for model allocation.
- **Stechly, Valmeekam and Kambhampati, ICLR 2025** (self-verification limits), **Huang et al., ICLR 2024** (self-correction limits) and **Panickssery et al., NeurIPS 2024** (self-preference) are real. They support a same-model caution and a different-vendor critic, but the magnitude of self-preference is contested and none establishes quantitative-criticism quality.
- **"Ideation Arena" (arXiv 2608.29696) and "Do LLM Evaluators Prefer Themselves" (arXiv 2504.03846).** Cited from search summaries; I did not verify them. Mark `UNVERIFIED`.
- **"6-call Opus batch reserves $15.36."** Correct (6 × $2.56, verified). It is a reservation, not expected cost; at 8k/4k the expected cost is about $0.67. Report both.
- **"GPT-6.2 Astra/Sol released 2026-11-17."** Verified from OpenAI's announcement and model pages. `gpt-6.2-astra` is $8/$40; `gpt-6.2-sol` is $2/$10; both 1.05M context, 128k output.
- **"Gemini 4 Argon is deprecated."** Verified from AI Studio deprecations and the December 1 changelog: effective 2026-12-15, API requests reroute to `gemini-4-carbon` at Carbon rates ($4/$20). The Vertex page cited by the registry still lists Argon as GA with a retirement date of 2027-10-13. This is a real surface conflict, not a specialist error. The registry must name the API surface and the deprecation source; a single `verified_at` for three different vendor surfaces is not enough.

## 5. What the specialists missed

1. **The default authorisation is unusable.** One Opus call needs $2.56 against $1.00; one Sol call needs $1.28. The defaults are incompatible with the registry's own models. `READINESS.md` R-10 and `HANDOVER_OPUS55.md` say activation is one record plus one variable; that is false in three ways (transport, roles, ceilings). A six-call batch reserves $15.36.
2. **The retry reservation is one call.** Three dispatches can occur against one reservation; the ceiling can be exceeded by 3×. Reserve `(1 + max_retries)`.
3. **Missing usage blocks a batch.** With no usage block, the default token ceiling fails on call two; a CLI adapter that reports no usage cannot run six calls. Use a declared per-call output cap.
4. **Cost per usable card is not measurable.** The batch records calls and characters, not per-card cost, analyst minutes or a ready rate. `value_per_cost` uses caller-supplied arm totals. Any claim that six calls are worth it is `PROPOSED`.
5. **The card cannot honestly supply `comparison_family` or `review_tier`.** `handoff` copies the campaign family to every experiment and uses STANDARD/HIGH; the demo's two different cards share one family. PBO's comparability is by portfolio/cost policy, not mechanism, so a broad family can group non-comparable cards. The derived tier is not expressible. A card-to-claim compiler is missing.
6. **No card or batch hash in the handoff.** A re-sealed handoff can change the measurement plan; `validate_handoff` would still pass. `refine_cards` stores `card_sha256`, but the handoff does not carry it.
7. **The consumer writes the manifest before the campaign check.** Probe P6: `campaign.json` remained after `DATASET_MANIFEST_MISSING`, so a retry is refused with `CAMPAIGN_EXISTS`.
8. **Subscription CLI terms.** The registry's Opus adapter is `CLAUDE_CLI`; Anthropic points products to API keys and describes subscriptions as ordinary individual use. Make API transports primary and subscription CLIs attended pilot only.

## 6. Resolutions

**Keep**

- The single-role check. Do not relax it; add a `ProviderSet`.
- Anchored critic quotes, consumed-once fixture replies, `authorises: []`, and the refusal to make a model the primary evaluator.
- The reservation-never-released rule, subject to the retry multiplication fix.
- The 3-critic structure as a default **arm**, consistent with Ueda et al. (2025), not as proof of quality.
- The existing `measurement_plans` in the handoff; do not duplicate them in a new schema before using them.

**Modify**

- `S01A-WP01`: bind the existing handoff; copy `measurement_plans`; hash the specs; add `card_sha256` and `batch_sha256`; defer `HANDOFF_V002` until this is tested; require an investigation handoff for non-synthetic fixtures.
- `S01A-WP02`: add a `ProviderSet` with separate role authorisations; make `role` required; record `model_returned` (or `UNVERIFIED`); add a `SELF_CRITIQUE` arm; do not claim cross-model superiority.
- `S01A-WP03`: use a deterministic catalogue check; no PROBE stage as default.
- `S01A-WP04`: require the stage-1 partition; keep novelty as a visible `NOT_CHECKED` label; make the typed mechanism an experiment.
- `S01A-WP05`: add a call ledger with prompt and reply hashes; bind the card and batch hashes.
- `S01B-WP01`: keep the HMAC blinding and ITT fixes; add the rating CLI and a closed schema; compute power in code.
- `S02-WP01`: registry V002 with per-model `status`, `deprecated_on`, `routes_to`, `api_surface`, `source_url`, `verified_at`; add GPT-6.2 Astra/Sol, Fable 5.2, Sonnet 5.5, Haiku 5.5 and Gemini Carbon; refuse a deprecated model for a new authorisation.
- `S02-WP02`: one closed transport set; no caller-supplied callable in production; reserve `1 + max_retries`; declare a per-call output cap; add a cross-process spend ledger.

**Reject**

- A `PROBE` model stage as the default fix. The stopped-source and measurement-binding defects are deterministic.
- A `SCOUT_TO_LAB_HANDOFF_V002` as the first fix. The handoff already carries the plan; the consumer and the campaign plan are the gaps.
- Any claim that cross-model criticism or six calls are better before the card-stage study, and any "best model" claim from the current registry or an unverified benchmark.
- "One authorisation record plus one environment variable" as a readiness statement.

**Unresolved**

- Must a non-synthetic Scout handoff require a verified `INVESTIGATION_HANDOFF_V001`? This is a governance choice among S01A, S04 and S12. My recommendation: yes for a scientific claim; a synthetic fixture may use the campaign plan hash with a visible `SYNTHETIC` label.
- Which model should be the economical default: GPT-6.2 Sol, Opus 5.5 or Gemini Carbon? This is empirical and needs the card-stage study.
- Is 2 calls + deterministic checks better than 6 calls + critics on cost per ready card? This is the central Scout experiment.
- Does a bounded literature retrieval improve novelty judgment without suppressing legitimate replication? S01A-WP06 is the right protocol; it is not a V1 gate.
- What is the actual cost per usable card? There are no human labels; the number is `NOT_RUN`.

## Appendix A: probes

All commands ran from the repository root with `PYTHONPATH` set and `python -s`; data and outputs were in `%TEMP%\c1demo` and `%TEMP%\c1probe`.

- `loop-demo`: `DEMO_COMPLETE`; the handoff has 2 experiments, 2 measurement plans and one shared spec triple.
- P1 blinding: 4 arms × 2 batches; the sheet seed recovered all four arms.
- P2 role/model: `PROVIDER_ROLE_NOT_AUTHORISED:CRITIC` with 0 calls; `role=None` accepted; a reply labelled `claude-fable-5-2` was recorded as `claude-opus-5-5`.
- P3 retries: 3 dispatches, `usage.calls=1`, `reserved_usd=2.560008`.
- P4 defaults: one Opus call refused with `PROVIDER_SPEND_BUDGET_EXHAUSTED:2.560008>1.000000`.
- P4b refinement: appending `X` was `RECORDED`; appending a space was refused because `_text` strips.
- P5 stopped source: `READY_FOR_LAB_HANDOFF`, `VALID`.
- P6 consumer: no `measurement_plans`; the caller's `{c.json, w.json, t.json}` replaced both; the manifest remained after `DATASET_MANIFEST_MISSING`.
- P7 missing usage: call 2 refused with `PROVIDER_TOKEN_BUDGET_EXHAUSTED:256004>200000`.

## Appendix B: sources (accessed 2026-12-10)

- OpenAI, GPT-6.2 Astra: https://developers.openai.com/api/docs/models/gpt-6.2-astra; GPT-6.2 Sol: https://developers.openai.com/api/docs/models/gpt-6.2-sol; announcement 2026-11-17.
- Anthropic, Fable 5.2: https://platform.claude.com/docs/en/models/fable-5-2/overview; Opus 5.5: https://platform.claude.com/docs/en/models/opus-5-5/overview; pricing: https://platform.claude.com/docs/en/about-claude/pricing.
- Google AI Studio, deprecations: https://ai.google.dev/gemini-api/docs/deprecations; changelog 2026-12-01; pricing: https://cloud.google.com/model-garden/pricing.
- Google Cloud, Gemini 4 Argon: https://docs.cloud.google.com/gemini/platform/models/gemini/4-argon (GA; retirement 2027-10-13 or later; conflicts with AI Studio).
- Si, Hashimoto, Yang, "The Ideation–Execution Gap", ICLR 2026: https://proceedings.iclr.cc/paper_files/paper/2026/hash/78d84ad7c99601a422301e4bdc4274ce-Abstract-Conference.html.
- Ueda et al., "Exploring the Design of Multi-Agent LLM Dialogues for Research Ideation", SIGDIAL 2025: https://aclanthology.org/2025.sigdial-1.26.
- Stechly, Valmeekam, Kambhampati, "On the Self-Verification Limitations of Large Language Models on Reasoning and Planning Tasks", ICLR 2025: https://proceedings.iclr.cc/paper_files/paper/2025/hash/f3c5e56274140e0420baa3916c529210-Abstract-Conference.html.

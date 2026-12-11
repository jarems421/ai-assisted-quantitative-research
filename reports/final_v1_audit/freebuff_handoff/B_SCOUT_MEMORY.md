# Workstream B — Scout, measurement and memory

## Mission

Make the reviewed card the executed experiment. Then make criticism and refinement honest, and make memory carry the mechanism into the next generation. This is the highest-value workstream: the quality of the hypothesis bounds the value of every downstream stage.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-05, WP-06, WP-07, WP-08.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, §4, §5, §6, §7, §15.
- `../specialists/S01A_scout_generation_architecture.md` and `../specialists/S01A_findings.json`.
- `../specialists/S01B_model_stack_evaluation.md` and `../specialists/S01B_findings.json`.
- `../specialists/S11_jev_armoury_graph.md` and `../specialists/S11_findings.json`.
- `../challenges/C1_scout_model_provider.md`.
- `../SCOUT_FORGE_RESEARCH.md`, `../RECOMMENDED_INTELLIGENCE_ARCHITECTURE.md`.
- `src/research/intelligence_v1/operational.py`, `comparison.py`, `evaluation.py`; `src/research/lab_v1/scout.py`, `consumer.py`, `memory.py`, `campaign.py` (WP-05 handoff validation and plan binding; `_prior` for WP-08).

## Branch and ownership

Branch `impl/v1-scout`, cut after A, C(WP-09/10) and E2 merge (wave 2b). E2 owns `campaign.py` before you; do not start until it is merged.

You own:

- `src/research/intelligence_v1/operational.py`, `comparison.py`, `evaluation.py`;
- new `src/research/intelligence_v1/rating_io.py`;
- `src/research/lab_v1/scout.py`, `consumer.py`, `memory.py`;
- `src/research/intelligence_v1/knowledge.py`, `src/research/armoury_v1/`;
- `src/research/lab_v1/campaign.py` — WP-05 handoff validation and plan binding, and `_prior` for WP-08. E2 merges first; I adds claim-grade fields after B.
- new `tests/test_scout_handoff_v2.py`, `tests/test_measurement_plan_v2.py`, `tests/test_critique_refinement_v2.py`, `tests/test_evaluation_v2.py`, `tests/test_memory_record_v2.py`.

You must not edit `jev.py`, `consumers.py`, `lifecycle.py` (Workstream C), `campaign.status`, `programme.py`, `anchor.py`, `whetstone_v1/`, `temper_v1/` or `__main__.py`.

## Tasks

### WP-05 — Handoff V002 and consumer

- Build `SCOUT_TO_LAB_HANDOFF_V002` exactly as the contract: per-card measurement plan, mechanism, claim hash, comparison family, review tier, three spec content hashes.
- `consumer.build` requires a spec hash per stage. It may compile specs from the plan with Workstream G's `init`, or verify supplied specs.
- `LAB_CAMPAIGN_V003` carries the handoff hash, `programme_id`, per-experiment claim hash and spec hashes; these enter the plan and the summary.
- With a handoff, an extra experiment, a missing card or a changed spec byte is refused.
- A non-synthetic campaign requires a handoff.
- The consumer checks the plan before writing `campaign.json`; a refusal writes nothing.

### WP-06 — Measurement plan and probe

- Implement `MEASUREMENT_PLAN_V002` and the deterministic probe.
- `STOPPED` refused; `UNKNOWN` deferred; a missing field fails; predictor after the decision clock fails; outcome before predictor fails; unit mismatch fails; low N flagged; a falsifier looser than the gate refused.
- Every row has an observed value. `NOT_COMPUTED` is not `PASS`.
- Source matching is canonical: casefold host, strip a trailing slash, add the scheme, compare the apex.

### WP-07 — Critic, refinement, diversity, evaluation

- Three critics with anchored findings. A HARD finding needs a non-whitespace change in the named field and a re-critique. One refinement. Every dropped mechanism recorded; `entered == cards + deferred + dropped`.
- Duplicate control: exact hash, normalised fingerprint, mechanism-schema equality, optional embedding similarity.
- Novelty catalogue with a source hash; a hit is recorded, not an automatic rejection. `why_unusual` stored.
- Diversity is a soft prior over mechanism classes.
- Generation and criticism use different model families, or the batch records `SAME_FAMILY_CRITIC`.
- Evaluation V002: HMAC item ids, no seed on the sheet, normalised rendering, ITT scoring, closed rating schema, pooled kappa and AC1 over fixed raters, 0.6 gate, sign-flip permutation with Holm over at most three contrasts, computed power, rating CLI.

### WP-08 — Memory V002

- `MEMORY_RECORD_V002` with mechanism, predictor, outcome, population, dataset, blockers, sample, cost sensitivity and `reconsider_if`.
- `CONFIRMED` is success; `SUPPORTED` does not close a mechanism; only `CONTRADICTED` with an observed falsifier may close one.
- The campaign writes to the declared `memory.root`. Scout records the same `brief_sha256`.
- One retrieval implementation. Graph catalogue kept; operators not extended.

## Tests

Handoff: unrelated experiment refused; changed spec byte refused; missing plan refused; summary carries the claim hash; a refused build writes no manifest; V002 still runs.
Probe: stopped source in three spellings refused; missing field; predictor after clock; unit mismatch; falsifier looser than gate; panel claim with document evidence refused.
Critique: one-character edit fails; re-critique passes; dropped mechanism counted; paraphrase duplicate caught; a seed cannot recover arms; failed arm scores zero; arm name in notes refused; power computed.
Memory: `CONFIRMED` not in `prior_failures`; `SUPPORTED` not in `closed_mechanisms`; brief mismatch refused; a second campaign accumulates.

Each test must fail on the base commit.

## Acceptance — G2-B

- S01A-F01/F03/F04/F09/F12, S01B-F01/F02/F04, S04-F01/F04, S11-F01/F02, S12-F01/F02 reverse.
- A campaign built from a handoff carries the card's claim hash in every result row.
- The next generation's prompt contains the first mechanism, not only its id.
- No model-stack winner is declared.

## Prohibited

- Applying one spec triple to every card.
- Accepting a stopped source.
- Resolving a HARD finding with a cosmetic edit.
- Recording a confirmed result as a failure.
- A learned retrieval layer.

## Report

State the files, the tests, the findings closed, the exact handoff fields, the prompt-size and cost change, and what Workstreams C, E and G must consume.

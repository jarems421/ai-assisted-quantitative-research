# S14 — Reproducibility, testing and performance

**Final V1 audit. Commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Branch `audit/final-v1-specification`. 2026-12-10. Read-only audit; no production file changed. Synthetic and offline evidence only; no provider call, credential or external data.**

## 0. Summary

The verification infrastructure is unusually strong for a research repository: a reviewed inventory that equals the test code by AST, a fail-closed IO/network guard in every acceptance shard, a static test-set equality proof, a read-only recovery command, and 978 guarded tests that passed on both CI platforms at this commit. I reproduced the 978/978 plan, the 35 targeted repro/operations tests, and a three-experiment campaign in a clean clone. The campaign matched its original substantively: 21 files identical, 23 clock-only, 63 bindings-only, 0 differing; the same path-free plan hash, dataset hashes, candidates and `CONFIRMED` outcome; all three trees `VERIFIED`.

The material defect is in the replay tool, not in the campaign: `repro.reproduce` recognises only `LAB_CAMPAIGN_SUMMARY_V002` (`src/research/lab_v1/repro.py:296`). The current campaign summary is `LAB_CAMPAIGN_SUMMARY_V003`. A tree with three valid datasets and a **tampered V003 stage result** returns `REPRODUCED, datasets 3, campaigns 0, failures 0`, while `campaign.status` correctly returns `ARTIFACT_CHANGED: STAGE_RESULT_CHANGED`. The demo that the acceptance record cites (`reproduce-demo`) prints that same vacuous `REPRODUCED`. No test calls `reproduce` on a campaign. A schema bump silently disabled campaign replay and the suite did not notice.

Two further structural gaps follow. First, R-13 is written as “re-derived byte for byte”, which the repository's own clock design makes impossible; the testable criterion is field-level equivalence with resolved bindings. Second, `ops.recover` can advise a new output directory for an interrupted plan, but no programme-level record makes the abandoned attempt visible, so a failed run can disappear. Ten findings and four work packages follow. The single most important recommendation is **S14-WP01**: make replay schema-explicit, resolve every stripped binding to a matching artifact in the tree, fail on an unknown campaign summary, and make `reproduce-demo` fail when replay fails.

## 1. Purpose, current implementation and consumers

### 1.1 What the component is for

The reproducibility and verification layer answers three questions that a research operating system must answer before any result can be believed:

1. **Did two executions of one declared campaign produce the same substantive content?** (`lab_v1/repro.py`)
2. **Can a later operator see what happened to a run, and recover without damaging it?** (`lab_v1/ops.py`)
3. **Did the guarded suite run the reviewed tests, on both platforms, with no network, credential or private-file access?** (`offline_checks.py`, `public_checks.py`, `tools/guarded_shards.py`, CI workflows)

These are not auxiliary conveniences. They are the difference between a research record and a folder of numbers. A result that is reproducible only on the machine that produced it is not evidence; a test that passes without exercising the claimed behaviour is not verification; a recovery command that hides a failed attempt is a selective-reporting mechanism.

### 1.2 What the code does

**`lab_v1/repro.py`.** `scan(root)` walks a tree in sorted order and records, per file, raw bytes, a canonical digest with volatile fields removed, a binding digest with volatile fields and raw digests removed, and the number of values that survive the binding projection. `_project` removes `VOLATILE_KEYS` at level 1 (`repro.py:51`), raw `*_sha256` and a few named bindings at level 2 (`:58`, `:70`, `:110`), and replaces every spelling of the tree root with `<TREE>`. `_classify` (`:212`) returns `IDENTICAL`, `RUNTIME_METADATA_ONLY`, `BINDINGS_ONLY` or `DIFFERS`; a binding-only file with zero surviving values is `DIFFERS`. `compare` (`:227`) returns `SUBSTANTIVE_MATCH` unless a file is `DIFFERS`, `ONLY_LEFT` or `ONLY_RIGHT`. `reproduce` (`:274`) re-verifies every dataset manifest through `dataset.verify`, then every `summary.json` whose schema is **`LAB_CAMPAIGN_SUMMARY_V002`** (`:296`) through `campaign.status`. `record`/`verify_record` write and compare a create-once tree record.

**`lab_v1/ops.py`.** `describe` (`:62`) classifies one run as `COMPLETE`, `INTERRUPTED`, `EMPTY`, `LOCKED`, `UNREADABLE`, `ARTIFACT_CHANGED` or `UNKNOWN_KIND`, and re-verifies a complete Lab run through `campaign.status`. `index` (`:122`) lists every run under a root. `locks` (`:139`) lists locks with age and `RECONCILE_BY_HAND`; it never removes one. `recover` (`:162`) returns safe actions and refusals and changes nothing; an interrupted run is refused in place and offered `RUN_INTO_NEW_OUTPUT_DIR_WITH_THE_SAME_PLAN` (`:183-184`). `resources` and `diagnose` are read-only.

**Verification.** `offline_checks.py` validates `tests/offline_inventory.json` against the test source by AST (`inventory`, `:137-155`), loads the reviewed `additional` modules, applies declared exclusions by prefix, clears the environment to a small whitelist (`:208`), redirects the temp directory, installs an audit hook plus an `os.open` patch, and refuses a run with any failure, skip, guard violation or `run != planned`. `public_checks.py` loads a fixed tuple of public modules under `sec_pilot.parsing.offline()` and blocks `data/`, `.research/`, `experiments/` and `.env`. `tools/guarded_shards.py` runs the same `additional` set as separate guarded processes, computes planned/excluded counts statically from the inventory (`expected_counts`), checks per-shard and total accounting, and refuses a missing `OFFLINE_RESULT`, a duplicate module, a stale exclusion or a coverage mismatch. `tools/reviewed.py` is the development loader; it deliberately does not apply the guard.

**CI.** `.github/workflows/offline-verification.yml` runs the inventory, the guard tests, the guarded additional suite, the public suite, the Scout V004 suite and six process-assurance modules on `windows-latest` and `ubuntu-latest`, then checks `git diff --exit-code HEAD`. `public-synthetic.yml` runs the public and Scout suites on Windows. Both pin actions by SHA and hold `contents: read`.

### 1.3 Consumers

- **Readiness R-13** depends on `reproduce`, `repro-record` and `repro-verify`.
- **The integration acceptance record** cites `reproduce-demo` and `tools/guarded_shards.py` as evidence.
- **Operators** use `index`, `locks`, `recover` and `resources` before and after a campaign.
- **Implementation agents** rely on the inventory and shard driver to avoid repeating the full suite.
- **The scientific chain** relies on `campaign.status` being re-derived independently of the summary; `ops.describe` and `repro.reproduce` both call it, so a defect here propagates to every “verified” label.

## 2. Prior research and its implementation

| Prior item | Recommendation | Implemented? | Faithful? | Assessment |
| --- | --- | --- | --- | --- |
| R-13, 2026-12-09 review | “Every campaign result is re-derived byte for byte on a clean clone” | Partly. `repro` compares a declared field projection; `record`/`verify` bind a tree; `ops` re-verifies runs. | No, deliberately. The implementation argues that a result carries `created_at_utc`, so raw bytes can never match. | The literal criterion is unsatisfiable. It was never replaced in `READINESS.md`, which still calls the missing byte-for-byte campaign replay a gap. The testable criterion must be field-level equivalence with resolved bindings. |
| `operational_completion_v001.md` §2 | Three comparison classes; `BINDINGS_ONLY` is weaker than a byte match and must say so | Yes. Classes, `substantive_fields`, limitations and `authorises: []` are present. | Yes, on the documented cases. | The policy is sound but incomplete: a stripped binding is never resolved to the artifact it binds (F04). |
| `operational_completion_v001.md` §2.3 | Independent clean checkout at `80f13ee`: two `git archive` exports, each building twice, both `SUBSTANTIVE_MATCH` and `REPRODUCED` | Recorded; not reproducible from the current commit. | It was evidence for that commit. | It is not evidence for `a9422d0`: V003 now exists, and `reproduce` skips it. The record should be dated and scoped to the schema version it tested. |
| Verification performance V001 | Guarded module sharding, full guard per shard, sequential fallback; 732 tests in 281.6 s | Yes. | Yes. | The speed claim holds in form; the test count has since grown to 978. |
| Verification performance V002 | Static exact-set counts, exclusion accounting, deterministic plan, missing-result refusal, platform identity, CI summary | Yes. | Yes; I reproduced the plan (66 modules, 989 declared, 11 excluded, 978 planned, no stale exclusions). | Good. The shard driver is still not wired into CI, and V002 itself says not to wire it until each platform has a clean run. |
| `operational_completion_v001.md` §3 | `recover` never resumes in place, never deletes, never removes a lock | Yes. | Yes; the crash rehearsal and lock tests pass. | The per-run rule is right. The programme-level rule is missing (F03). |
| Prior review, usability | One status vocabulary; 100 runs must be operable | Partly. `ops` has one vocabulary; `repro` has a second schema check that drifted. | No. | Schema checks are duplicated in `ops.KINDS` and `repro.reproduce`; the second drifted (F01). |

## 3. Independent research

### 3.1 What “reproducible” should mean

The ACM artifact-review vocabulary distinguishes **repeatability** (same team, same setup), **reproducibility** (different team, same setup and inputs) and **replicability** (different setup or data) (ACM, *Artifact Review and Badging*, v1.1, 2020). Research OS's `reproduce` is reproducibility in this sense: re-execution from retained inputs in a different directory. It is not independent replication, and no output should imply that it is. The code is careful about this: `limitations` says a match “does not prove that the numbers are correct”, and `authorises` is empty. That wording must be preserved.

The general reproducibility literature adds the conditions this repository mostly meets and partly misses. Peng (2011, *Science* 334:1226-1227) sets the standard as analytic code plus data sufficient for another person to reproduce the result. Sandve et al. (2013, *PLoS Comput Biol* 9:e1003285) give ten rules: track provenance, avoid manual steps, archive scripts, version everything, record the environment, use seeds, and so on. Research OS tracks content hashes and plans, uses fixed seeds in the synthetic generator, and records a plan hash; it does **not** record the interpreter, dependency lock or platform in the campaign artifact. That is a real gap for a “clean clone” claim: the same code on a different NumPy/BLAS build can change low-order digits and, in a marginal case, a classification. The CI matrix mitigates this for tests, not for a research result.

The reproducible-builds community shows why byte equality is the wrong target when a program deliberately embeds a clock or a path (reproducible-builds.org; Lamb & Zacchiroli, 2021, *IEEE Software* 38(3):82-88). Research OS intentionally keeps `created_at_utc` and the absolute dataset path in the resolved stage plan. The honest target is a **declared field policy**: every substantive value equal, every volatile value named, every binding re-resolved. That is what `repro` attempts. The policy must be narrow enough that a change in the scientific content cannot hide behind it.

Provenance standards (W3C PROV, 2013) model entities, activities and agents with `used`/`wasGeneratedBy` relations. A campaign tree is a provenance graph whose edges are the `*_sha256` bindings. The current comparison removes those edges at the binding level. Removing an edge is acceptable only if the edge is separately checked against its target; otherwise the graph is not verified, only its nodes. This is the theoretical basis for F04.

Crash-only software (Candea & Fox, 2003, *HotOS*) argues that recovery should restart from a known state rather than repair in place. `ops.recover` follows that: it never edits, resumes or deletes, and it refuses an interrupted run in place. But crash-only recovery assumes a durable record of the attempt. At the programme level, Research OS has no such record; a new output directory is a new attempt with no link to the old one (F03). This is an at-least-once execution system with no attempt log, not an exactly-once system, and it should say so.

### 3.2 What a test must establish

Coverage is a weak proxy for test effectiveness (Jia & Harman, 2011, *IEEE TSE* 37(5):649-678, on mutation testing). A test that executes a line without asserting the consequence is coverage, not verification. The repository's guard tests are strong in this respect: they assert that a real denied operation raises, that a swallowed violation stays latched, that an allowlisted credential path is still refused, and that a native Windows extended path uses the same boundary. Those are negative controls, not label checks.

The weaker pattern is the fixed-fixture scientific test. `test_inference_calibration_v1.py` is the clearest example: `test_hac_beats_iid_and_converges_with_the_series_length` uses 300 draws at 60 periods and 200 at 250, and asserts `hac_long <= 0.10` (`tests/test_inference_calibration_v1.py:152`). The official record says the measured size at 250 periods is 0.07. A test that passes at 0.096 does not establish 0.07; it establishes “no worse than 10%”. S06 independently measured 0.096 with a 4,000-draw replication (SE 0.0047). The test is deterministic and useful as a regression guard, but the claim and the test are not the same object. This is a test-effectiveness finding, not a demand to tighten the threshold until the answer is favourable.

Metamorphic testing (Chen et al., 1998; Segura et al., 2016, *ACM Computing Surveys* 51(1):1-37) is the right frame for a system with no market oracle: test relations that must hold (a relabelled entity must not change the result; a one-day execution lag must not improve a bounce signal; a tampered panel must fail verification). The repository uses several such relations well. It should add the replay relations that F01 and F04 expose.

Flaky-test research (Luo et al., 2014, *FSE*) identifies order dependence, time, network and state as the main causes. The acceptance path avoids most of them by running each reviewed module in its own process with a fresh temp root and a cleared environment. The targeted developer path does not; that is why `tools/dev_checks.py` is labelled `NOT_APPLIED_DEV_ONLY`. The label is correct and must not be weakened.

### 3.3 What performance work is justified

Module-level sharding is near the practical limit without splitting modules. The measured summed shard time is 1,932.3 s and the wall time is 714.7 s (2.7× parallel efficiency) for 978 tests; the slowest module (`test_campaign_continuity_v1`, 283.6 s) sets a floor. Amdahl's law makes further module-level gains small. Splitting a module risks shared class fixtures and global state, which is exactly what the per-module process isolation protects. Caching fitted models or panels was rejected in V001 for a good reason: a stale cache key can hide a leak.

The remaining performance work is organisational, not algorithmic: run the full guarded acceptance once per integration commit, run targeted modules per work package, and keep the sequential command as the reference. The shard driver should get a cheap `--plan-only` CI check on both platforms; a full shard run in CI is optional while the sequential run already covers the same 978 tests.

### 3.4 Recovery and the unit of evidence

A create-once writer is an idempotency check, not a transaction. `artifact_v1.write_once` compares bytes if the file exists and otherwise opens with `xb`; a crash between open and write leaves a partial file, and a retry refuses it because the bytes differ. That is the safe behaviour, but it means “written once” is not the same as “written completely”. `ops.recover` refuses such a run rather than repairing it, which is correct. The missing piece is the programme-level attempt record: if the same approved plan is run into a new directory after a failure, the first attempt must remain visible to the selection accounting and to any reader of the programme. Otherwise recovery becomes a mechanism for discarding an inconvenient result.

## 4. Findings

### S14-F01 — `reproduce` skips every current campaign; a tampered result reports `REPRODUCED`

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P0.
- **Category:** scientific-integrity / correctness.
- **Component:** `lab_v1/repro.py`, `reproduce`.
- **Locations:** `src/research/lab_v1/repro.py:296` (`summary.get("schema") == "LAB_CAMPAIGN_SUMMARY_V002"`), `src/research/lab_v1/repro.py:274` (`reproduce`), `src/research/lab_v1/__main__.py:485` (`replayed = repro.reproduce(...)`).
- **Current behaviour:** `reproduce` iterates `summary.json` files and re-verifies only those whose schema is exactly `LAB_CAMPAIGN_SUMMARY_V002`. The scientific completion writes `LAB_CAMPAIGN_SUMMARY_V003` (`src/research/lab_v1/driver.py:535`; `campaign.py:699` requires it). A V003 campaign is silently ignored. If the tree also contains datasets, they verify, and the function returns `status: REPRODUCED` with `campaigns: []` and no failure.
- **Evidence:** `VERIFIED-RUN`. I built the full demo tree twice (`python -s -m src.research.lab_v1 demo --out <tmp>/a/out` and `<tmp>/b/out`) and a third time in a clean `git clone --no-local` at `a9422d0`. I copied the second tree, changed one numeric field in `run/confirmation/EXP-A/temper/result.json`, and ran both tools:
  - `repro.reproduce(<tampered tree>)` → `REPRODUCED`, `datasets 3`, `campaigns 0`, `failures 0`.
  - `campaign.status(<tampered tree>/run)` → `ARTIFACT_CHANGED`, `STAGE_RESULT_CHANGED`.
  The untampered tree has `summary.schema = LAB_CAMPAIGN_SUMMARY_V003`, `status = COMPLETE`. `VERIFIED-CODE`: `repro.py:296` is the only campaign-schema check in the module; `ops.KINDS` (`ops.py:34-35`) already accepts both V002 and V003, so the two owners drifted.
- **Root cause:** A hard-coded schema version in one consumer, with no shared registry and no test that calls `reproduce` on a campaign. The test `test_a_verified_tree_is_reproduced` (`tests/test_reproducibility_v1.py:177`) builds a dataset only and asserts `len(result["datasets"]) == 1`; it never asserts a campaign was verified.
- **References:** W3C PROV (2013) on binding edges; the repository's own three-level policy (`docs/operational_completion_v001.md` §2).
- **Alternatives considered:** (a) Accept only V003 and refuse older trees — breaks historical replay. (b) Accept any `LAB_CAMPAIGN_SUMMARY_*` by prefix — accepts unknown future schemas. (c) A shared registry of supported summary schemas with an explicit verifier per version — chosen.
- **Recommended solution:** Move the supported campaign schemas into one owner (for example `campaign.SUMMARY_SCHEMAS = {"LAB_CAMPAIGN_SUMMARY_V002": ..., "LAB_CAMPAIGN_SUMMARY_V003": ...}`) and have both `ops.KINDS` and `repro.reproduce` use it. Accept V002 and V003. For any `summary.json` in a folder that also has `plan.json`, if the schema is unknown, corrupt or unsupported, add a failure (`REPRO_CAMPAIGN_SCHEMA_UNSUPPORTED`) instead of skipping it. Add a negative test that tampers a V003 stage result and requires `repro.reproduce` to return `FAILED`.
- **Expected benefit:** A campaign replay claim becomes true for the current schema; a tampered result can no longer be certified.
- **Scientific risks:** None. Older V002 trees continue to verify; an unknown schema becomes a visible refusal rather than a silent pass.
- **Effort:** S.
- **Dependencies:** None for the code change. The test inventory must be updated for the new test module if one is added.
- **Verification:** `test_tampered_v003_campaign_fails_reproduction` fails before and passes after; `test_unknown_campaign_schema_is_a_failure`; the existing dataset tests stay green.
- **Disposition:** EXTEND.
- **Readiness criteria:** R-13.

### S14-F02 — R-13 is defined as byte equality, which is impossible; no campaign-level clean-checkout acceptance exists

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1.
- **Category:** operational-completeness / scientific-integrity.
- **Component:** readiness criterion R-13, `reproduce-demo`, the suite.
- **Locations:** `reports/implementation_v001/READINESS.md:23` (“A whole campaign has still not been re-derived byte for byte in a second clean checkout”); `reports/research_review_2026-12-09/` R-13 (“Every campaign result is re-derived byte for byte on a clean clone”); `src/research/lab_v1/__main__.py:478-492`; `tests/test_reproducibility_v1.py:156-206`.
- **Current behaviour:** The criterion asks for raw byte equality. Every stage result and ledger row carries `created_at_utc`, and the resolved plan carries an absolute dataset path, so byte equality cannot occur between two runs by design. The implementation compares a declared projection instead, which is the right approach, but the readiness document still uses the impossible wording as the reason R-13 stays PARTIAL. No test and no CI job runs a campaign in two clean checkouts and compares it.
- **Evidence:** `VERIFIED-RUN`. Three executions of the same three-experiment demo (two in the working tree, one in a clean `git clone --no-local` at `a9422d0`) produced 107 files: 21 `IDENTICAL`, 23 `RUNTIME_METADATA_ONLY`, 63 `BINDINGS_ONLY`, 0 `DIFFERS`. The summary `plan_sha256` was `61cf6130…` in all three; the three dataset hashes were identical (`4a66ab0c…`, `b6cc8833…`, `abaad5db…`); the candidate set, final classifications and `CONFIRMED` were identical; `campaign.status` returned `VERIFIED` in all three. `VERIFIED-CODE`: the only campaign check in `repro` is V002 (F01), so the repository's own `reproduce` returned `campaigns: 0` on all three trees.
- **Root cause:** A criterion written before the clock design was understood, never restated; and a demonstration (`reproduce-demo`) that compares trees but does not exercise the campaign verifier it prints.
- **References:** ACM Artifact Review and Badging v1.1 (2020), reproducibility vs repeatability; reproducible-builds.org on why clocks and paths defeat byte equality; Sandve et al. (2013) on recording the environment.
- **Alternatives considered:** (a) Remove the clock from results to achieve byte equality — destroys the provenance of when a result was written and breaks every frozen hash. (b) Keep the byte wording and accept permanent PARTIAL — hides a fixable engineering gap behind an impossible test. (c) Restate R-13 as field-level equivalence with resolved bindings and a clean-checkout 10-experiment run — chosen.
- **Recommended solution:** Rewrite R-13 as: “A 10-experiment campaign, run in two independent clean checkouts at the same commit, has equal path-free plan hashes, equal dataset hashes, identical candidate and confirmation classifications, every substantive field equal under the declared policy, every binding resolved to a matching artifact, and `campaign.status == VERIFIED` in both trees; a tampered copy returns `FAILED`.” Implement it as a release script plus a test that uses a small campaign, with the full 10-experiment run recorded once per release. Do not require raw byte equality.
- **Expected benefit:** R-13 becomes testable and honest; a schema drift like F01 fails the criterion.
- **Scientific risks:** A field policy can be too permissive; F04 narrows it. The acceptance must print the policy and the counts.
- **Effort:** M.
- **Dependencies:** S14-F01, S14-F04.
- **Verification:** The new clean-checkout test fails if the campaign is tampered or if a schema is unsupported; it passes on the unmodified commit. The recorded run shows planned = run and both statuses `VERIFIED`.
- **Disposition:** REPLACE (the criterion), EXTEND (the test).
- **Readiness criteria:** R-13.

### S14-F03 — Recovery can hide an abandoned attempt; no programme-level record of a plan's prior runs

- **Severity:** HIGH. **Confidence:** CONFIRMED. **Priority:** P1.
- **Category:** scientific-integrity / operational-completeness.
- **Component:** `lab_v1/ops.py`, `recover`; the campaign ledger/programme registry.
- **Locations:** `src/research/lab_v1/ops.py:162-211`; the safe action at `:183-184`; `tests/test_operations_v1.py` recovery tests; cross-reference S09-F02 and S13-F02.
- **Current behaviour:** For an interrupted run, `recover` refuses `RESUME_IN_PLACE_FORBIDDEN` and offers `RUN_INTO_NEW_OUTPUT_DIR_WITH_THE_SAME_PLAN`. Nothing records that the first attempt existed, why it stopped, or that a second run used the same approved plan. A failed, inconvenient or aborted run can be left in a different directory and omitted from every count. The per-run recovery contract is safe; the programme-level contract is absent.
- **Evidence:** `VERIFIED-CODE`: `recover` returns an action plan and states “This command never deletes, edits or resumes a run”; it has no access to a registry and no field for prior attempts. `VERIFIED-RUN`: the existing test `test_an_interrupted_run_is_not_resumed_in_place` passes and returns exactly the new-directory action. `VERIFIED-CODE`: `campaign.py` and `ledger.py` key the ledger by `campaign_id` inside one output tree; there is no cross-tree index. `RECORDED`: S09-F02 reproduced a second campaign on the same selection and confirmation panels returning `CONFIRMED`/`VERIFIED`; S13-F02 reaches the same conclusion from the security side.
- **Root cause:** Recovery was designed for one run directory, not for a research programme. The absence of a programme registry makes “run into a new directory” indistinguishable from “discard the failed attempt”.
- **References:** Candea & Fox (2003), crash-only software: restart from a durable record. Exactly-once is not achievable; an attempt log is.
- **Alternatives considered:** (a) Forbid a second run of a plan — too strict; a genuine infrastructure crash must be recoverable. (b) Require the operator to write a disposition by hand — not enforceable. (c) A programme registry that records every plan use and requires a disposition before a new attempt — chosen, jointly with S09/S13.
- **Recommended solution:** Add a create-once `PLAN_ATTEMPT` record (plan hash, output root, start/end, state, reason, supersedes) written before a campaign run and updated only by append. `recover` must report `PRIOR_ATTEMPTS` and must not call a run `RECOVERABLE` when an earlier attempt of the same plan has no recorded disposition. The second run may proceed into a new directory only with an explicit disposition (`INFRASTRUCTURE_FAILURE`, `OWNER_ABORT`, `INVALID_PLAN`) recorded before it starts. Selection accounting must count every attempt, not only complete runs. Never delete the old directory.
- **Expected benefit:** A failed run cannot disappear; the trial and attempt counts remain complete; recovery stays non-destructive.
- **Scientific risks:** More paperwork for a genuine crash; the disposition vocabulary must be small and auditable. A malicious operator can still lie in a disposition, but the record makes the lie visible.
- **Effort:** M (registry owned by S09/S13; S14 owns the recovery acceptance).
- **Dependencies:** S09 programme registry, S13-F02.
- **Verification:** `test_recover_reports_prior_attempt_without_disposition`; `test_second_run_requires_disposition`; `test_attempt_count_includes_abandoned_run`; the existing crash rehearsal still changes nothing.
- **Disposition:** EXTEND.
- **Readiness criteria:** R-13, R-15.

### S14-F04 — `BINDINGS_ONLY` is treated as a substantive match without resolving the binding

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P1.
- **Category:** scientific-integrity.
- **Component:** `lab_v1/repro.py`, `_classify` and `compare`.
- **Locations:** `src/research/lab_v1/repro.py:58` (`BINDING_SUFFIXES`), `:70` (`_is_binding`), `:110` (binding keys removed at level 2), `:212` (`_classify`), `:227` (`compare`).
- **Current behaviour:** At the binding level, every key ending `_sha256`, and `prev`, `plan_sha256` and `handoff_sha256`, is removed. If the remaining content matches, the file is `BINDINGS_ONLY`, and `compare` returns `SUBSTANTIVE_MATCH`. The stripped binding is never checked against the artifact it names. A results-only export, or a tree whose bound dataset/spec is absent, can therefore pass while the result was produced from different inputs.
- **Evidence:** `VERIFIED-RUN`. Two `summary.json` files with the same `campaign_id` and `status` but different `dataset_sha256` values compare as `BINDINGS_ONLY` and `SUBSTANTIVE_MATCH` (`counts: BINDINGS_ONLY 1`). The unit test `test_a_binding_to_a_clock_bearing_result_is_bindings_only` encodes this as intended behaviour. In a full campaign tree the dataset manifest is also present and would differ, so the practical risk is lower today; the policy, not the current tree layout, is the problem.
- **Root cause:** The comparison removes provenance edges to avoid clock-induced hash churn, but does not re-establish them. The design conflates “the hash differs because the bound file has a clock” with “the hash differs because the input changed”.
- **References:** W3C PROV (2013); the repository's own limitation that a bindings-only match is weaker than a byte match.
- **Alternatives considered:** (a) Keep all bindings and accept that no two trees ever match — useless. (b) Remove bindings and declare a content-only match, as now — unsafe for results-only trees. (c) Remove a binding only after resolving its target in the same tree and comparing that target — chosen.
- **Recommended solution:** Build a binding map per artifact schema (`result_sha256` → a result path, `dataset_sha256` → the dataset manifest, `plan_sha256` → the plan). For each stripped binding, require the target to be present in the compared tree and to have the same class (`IDENTICAL` or `RUNTIME_METADATA_ONLY`); if it is absent, mark the file `UNVERIFIABLE` and the comparison `SUBSTANTIVE_DIFFERENCE`. If the binding names an external artifact (a licensed dataset outside the tree), the campaign must declare a custody reference; the comparison reports `EXTERNAL_BINDING_UNVERIFIED`, never a match. Narrow `*_sha256` stripping to the declared binding map; an unknown 64-hex string in a structured field is substantive.
- **Expected benefit:** A matching tree proves both content and provenance edges, not only content.
- **Scientific risks:** More files must be retained for a comparison; a results-only export will legitimately fail until its inputs are present. That is the correct behaviour.
- **Effort:** M.
- **Dependencies:** S14-F01.
- **Verification:** `test_two_summaries_binding_different_datasets_are_not_a_match` (currently fails), `test_absent_bound_artifact_is_unverifiable`, `test_unknown_digest_is_substantive`.
- **Disposition:** REPLACE (the binding projection rule).
- **Readiness criteria:** R-13.

### S14-F05 — The global volatile list treats every field named `at` as runtime metadata

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P2.
- **Category:** scientific-integrity / maintainability.
- **Component:** `lab_v1/repro.py`, `VOLATILE_KEYS`.
- **Locations:** `src/research/lab_v1/repro.py:51`; `src/research/phase3d/certification.py:86` (`'at': at` in `CERTIFIED_FOR_EVIDENCED_INSTANT`); `src/research/armoury_v1/memory.py:108` and `battle_v1/ledger.py:173` (ledger write clocks).
- **Current behaviour:** `VOLATILE_KEYS` contains the bare key `at`. `_project` drops it at level 1 for every structured artifact. Most current uses are write clocks, but `phase3d/certification.py` uses `at` for the evidenced instant of a certification. Any artifact where `at` carries the observation or evidence time is silently excluded from comparison.
- **Evidence:** `VERIFIED-RUN`. Two files `{"at": "2020-01-01T00:00:00"}` and `{"at": "2021-01-01T00:00:00"}` compare as `RUNTIME_METADATA_ONLY`, i.e. a match. `VERIFIED-CODE` for the key list and the phase3d use.
- **Root cause:** A generic key was added for ledger convenience and applied globally. The docstring correctly protects `observed_at_utc` and similar names, but not a bare `at`.
- **References:** the repository's own point-in-time rule (`AGENTS.md`: observation, availability, ingestion and target realisation clocks stay separate).
- **Alternatives considered:** (a) Remove `at` entirely — ledger event clocks would then differ on every run and produce false `DIFFERS`. (b) Keep it globally — hides a substantive evidence time. (c) Scope it to artifacts whose schema declares a ledger envelope (`seq`, `type`, `at`) and treat a bare `at` elsewhere as substantive — chosen.
- **Recommended solution:** Remove `at` from the global tuple. Add a per-schema volatile map: a ledger envelope may declare `at` volatile only when `seq` and `type` are present; the certification artifact keeps `at` substantive. Any new volatile key must be added with a schema and a reason, and a test asserts that a changed `at` outside a ledger is `DIFFERS`.
- **Expected benefit:** A genuine evidence time cannot be hidden by a generic name.
- **Scientific risks:** Older ledger files with no `type` would show differences; they are historical and should be read with their schema, not silently normalised.
- **Effort:** S.
- **Dependencies:** S14-F01.
- **Verification:** `test_bare_at_outside_a_ledger_is_substantive`; `test_ledger_event_time_is_volatile`.
- **Disposition:** OPTIMISE.
- **Readiness criteria:** R-13.

### S14-F06 — `reproduce-demo` exits 0 even when independent replay fails

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P1.
- **Category:** operational-completeness / correctness.
- **Component:** `lab_v1/__main__.py`, `reproduce-demo`.
- **Locations:** `src/research/lab_v1/__main__.py:478-492`; `replayed = repro.reproduce(root / "first")` at `:485`; exit condition at `:492`.
- **Current behaviour:** The command builds two campaigns, compares them, calls `repro.reproduce` on the first, and prints `replay` and `replay_failures`. Its exit status is 0 if `compared["status"] == "SUBSTANTIVE_MATCH"`; the replay status is not part of the condition. A caller or CI job that treats exit 0 as “the demo reproduced” is wrong when replay failed.
- **Evidence:** `VERIFIED-CODE`. The acceptance record cites `reproduce-demo` as `REPRODUCED, 0 differing files`; with a V003 campaign, `replay` is vacuous (F01). The exit condition is the only machine-readable signal.
- **Root cause:** The demo grew a second check without making it part of the contract.
- **References:** test-oracle discipline: a command that prints a failure but exits 0 is not fail-closed.
- **Alternatives considered:** (a) Drop the replay from the demo — loses the only end-to-end replay exercise. (b) Keep it informational — a CI caller can ignore it. (c) Require both compare and replay to match — chosen.
- **Recommended solution:** Exit 0 only when `compared["status"] == "SUBSTANTIVE_MATCH"` **and** `replayed["status"] == "REPRODUCED"` and `replayed["failures"] == []`. Print both. Add a test that monkeypatches `reproduce` to return `FAILED` and asserts exit 2.
- **Expected benefit:** The demo's exit code means what its name says.
- **Scientific risks:** None.
- **Effort:** S.
- **Dependencies:** S14-F01.
- **Verification:** `test_reproduce_demo_fails_when_replay_fails`; the existing demo still exits 0 on a clean tree.
- **Disposition:** OPTIMISE.
- **Readiness criteria:** R-13.

### S14-F07 — The calibration test's tolerance is looser than the published claim

- **Severity:** MEDIUM. **Confidence:** CONFIRMED. **Priority:** P1.
- **Category:** scientific-integrity / test-effectiveness.
- **Component:** `tests/test_inference_calibration_v1.py`.
- **Locations:** `tests/test_inference_calibration_v1.py:130-153` (`_size`), `:152` (`assertLessEqual(hac_long, 0.10)`); cross-reference `AGENTS.md` and `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md` (“0.07 at 250”).
- **Current behaviour:** The test measures the HAC null rejection rate with 200 draws at 250 periods and accepts anything at or below 10%. The official record states 7%. S06's 4,000-draw replication measured 0.096 (SE 0.0047), so the test passes at the true measured value while the document claims a materially better one.
- **Evidence:** `VERIFIED-CODE` for the test; `RECORDED` for S06's 4,000-draw result; `VERIFIED-RUN` that the targeted module passes. The test's own docstring says “the test is deterministic”; the `_size` sub-test is deterministic given the seed but its assertion is a bound, not an exact count.
- **Root cause:** A regression bound was written to tolerate the known anti-conservatism, then the descriptive claim was written more tightly than the bound. The two were never reconciled.
- **References:** Monte Carlo standard error; the test-calibration principle that a claim must be no stronger than the test that supports it.
- **Alternatives considered:** (a) Tighten the bound to 0.07 — the test would fail at the measured value and invite threshold tuning. (b) Leave it and change the claim to ≤10% — honest but loses the information that HAC is poor at 250 under strong dependence. (c) Report the measured value with its MC SE, state the claim as a measured range, and keep a fixed-seed regression bound with a tolerance derived from the SE — chosen.
- **Recommended solution:** In the test and the record, report `p_hat` and its Monte Carlo SE (for example 0.096 ± 0.005 at 250, φ = 0.6), replace “0.07” with “about 0.10 in a 4,000-draw replication”, and keep a regression bound that is explicitly `p_hat + 3·SE` or an exact fixed-seed count. Do not tighten the bound to make the claim look better.
- **Expected benefit:** The document and the test agree; a reader can see the uncertainty.
- **Scientific risks:** The true size may be worse on real data; the text must keep that limitation.
- **Effort:** S.
- **Dependencies:** S06.
- **Verification:** The report prints the measured value and SE; the test's bound is justified in a comment; no threshold is changed to pass.
- **Disposition:** OPTIMISE.
- **Readiness criteria:** R-09, R-13.

### S14-F08 — Guarded shard children inherit the full environment, including credentials

- **Severity:** LOW. **Confidence:** CONFIRMED. **Priority:** P2.
- **Category:** security / maintainability.
- **Component:** `tools/guarded_shards.py`, `run_shard`.
- **Locations:** `tools/guarded_shards.py:143` (`env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}`); compare `src/research/offline_checks.py:208` (whitelist).
- **Current behaviour:** Each shard is launched with the full parent environment. `offline_checks` later clears the environment to a whitelist before importing tests (`offline_checks.py:219`), so test code does not see provider keys. But the child interpreter, its `sitecustomize`, and any import performed before the clear do see them. The acceptance claim is “credential isolation”; the driver itself does not enforce it.
- **Evidence:** `VERIFIED-CODE`. The whitelist exists in the runner and not in the driver. CI is clean, so this is defense in depth, not a live exposure.
- **Root cause:** The driver was written to preserve `PATH`/`SYSTEMROOT` and did not reuse the runner's whitelist.
- **References:** least privilege for test processes; hermetic test environments.
- **Alternatives considered:** (a) Leave it — the runner clears later. (b) Clear the environment in the driver to the same whitelist — chosen.
- **Recommended solution:** Build the shard environment with the same whitelist as `offline_checks` plus `PYTHONDONTWRITEBYTECODE`, and a test that a fictional provider key in the parent is absent in the child.
- **Expected benefit:** The isolation claim is true at every process boundary.
- **Scientific risks:** None; a test that needs an environment variable must declare it in the whitelist.
- **Effort:** S.
- **Dependencies:** None.
- **Verification:** `test_shard_child_does_not_inherit_provider_keys`.
- **Disposition:** OPTIMISE.
- **Readiness criteria:** R-13 (security dimension, with S13).

### S14-F09 — The recovery “changes nothing” test hashes only top-level files

- **Severity:** LOW. **Confidence:** CONFIRMED. **Priority:** P2.
- **Category:** correctness / test-effectiveness.
- **Component:** `tests/test_operations_v1.py`.
- **Locations:** `tests/test_operations_v1.py:132-135` (`snapshot` iterates `folder.iterdir()` and only files).
- **Current behaviour:** The crash-rehearsal test compares `{name: sha256}` for top-level files before and after two `recover` calls. A nested artifact could be rewritten, created or deleted and the test would still pass. The current `recover` does not write, so this is a test gap, not a live bug.
- **Evidence:** `VERIFIED-CODE`. The fixture folder is flat (`plan.json`, `trials.jsonl`, `writer.lock`), so the test never exercises a nested path.
- **Root cause:** A convenient snapshot helper matched the small fixture.
- **References:** mutation-style test review; assertion completeness.
- **Alternatives considered:** (a) Hash the whole tree with `rglob` — chosen. (b) Add a nested file to the fixture — also needed.
- **Recommended solution:** Hash every file under the run with its relative path, including nested directories, and add a nested result file to the crash fixture. Assert the full mapping is unchanged.
- **Expected benefit:** The “recover changes nothing” claim covers the artifacts that matter.
- **Scientific risks:** None.
- **Effort:** S.
- **Dependencies:** None.
- **Verification:** The modified test fails if `recover` writes a nested file.
- **Disposition:** OPTIMISE.
- **Readiness criteria:** R-13.

### S14-F10 — The shard driver is claimed as acceptance but is not exercised by CI; two partition implementations exist

- **Severity:** LOW. **Confidence:** CONFIRMED. **Priority:** P2.
- **Category:** maintainability / operational-completeness.
- **Component:** `tools/guarded_shards.py`, `tools/reviewed.py`, CI workflows.
- **Locations:** `.github/workflows/offline-verification.yml` (runs `offline_checks`, not `guarded_shards`); `tools/reviewed.py:59-75` (`partition`, fallback weight 1.0); `tools/guarded_shards.py:76-112` (`weights`/`plan`, fallback declared count and missing-duration report).
- **Current behaviour:** The acceptance record uses the local shard driver (714.7 s, 978/978). CI uses the sequential guarded runner. Both run the same 978 tests, so coverage is not reduced; the driver's own portability (thread pool, temp logs, Windows/Ubuntu path handling) is not exercised in CI. Separately, `reviewed.partition` and `guarded_shards.plan` implement different balancing fallbacks, so the development runner and acceptance can produce different shard plans.
- **Evidence:** `VERIFIED-RUN`: `--plan-only` produced 66 modules, 989 declared, 11 excluded, 978 planned, no stale exclusions, deterministic plan. `VERIFIED-CODE` for the missing CI step and the two implementations. The V002 note explicitly says not to wire the driver into CI until a full run on each platform.
- **Root cause:** A local speed tool was promoted in the record before CI adoption; the development loader kept its own partition.
- **References:** single-source-of-truth for verification configuration; Amdahl/process-isolation limits.
- **Alternatives considered:** (a) Wire the full shard driver into CI now — doubles the test time on two platforms. (b) Add a cheap `--plan-only` job on both platforms and keep sequential acceptance — chosen. (c) Delete `reviewed.partition` and have `dev_checks` call `guarded_shards.plan` — chosen.
- **Recommended solution:** Add a CI step that runs `tools/guarded_shards.py --plan-only --jobs 4 --write-summary` on both platforms and asserts exit 0 with 978 planned. Optionally run the full shard driver on one platform as a non-blocking job until two clean runs exist. Replace `reviewed.partition` with the shared `plan` function, or delete it and have `dev_checks` import the acceptance planner.
- **Expected benefit:** The acceptance path is platform-tested; one planner cannot drift from the other.
- **Scientific risks:** None.
- **Effort:** S.
- **Dependencies:** None.
- **Verification:** CI plan-only job green on Ubuntu and Windows; `test_plan_is_deterministic` still passes; `dev_checks` and `guarded_shards --plan-only` produce the same plan.
- **Disposition:** CONSOLIDATE.
- **Readiness criteria:** R-13, R-15.

### S14-F11 (INFO) — Verified strengths that must be preserved

- **Severity:** INFO. **Confidence:** CONFIRMED. **Priority:** P3.
- **Evidence:** `VERIFIED-RUN`: `python -s tools/guarded_shards.py --plan-only --jobs 4` → 66 modules, 989 declared, 11 excluded, 978 planned, no stale exclusions. `python -s -m unittest tests.test_reproducibility_v1 tests.test_operations_v1` → 35 tests, OK, 2.884 s. `gh run view 48643359673` and `48643359674` → `success` on `a9422d0`, offline 23m57s, public 10m41s. The 3-experiment clean-clone comparison → `SUBSTANTIVE_MATCH`, 0 differing.
- **Recommendation:** Keep the AST inventory equality, the static shard counts, the per-shard guard, the cleared environment in the runner, the read-only recovery, the create-once writer, the refusal to remove a lock, the `authorises: []` fields, and the printed limitations. Do not “fix” performance by sharing fixtures or caching fitted models.

## 5. Readiness assessment

### R-13 — Reproducibility

| Dimension | Assessment |
| --- | --- |
| **Engineering capability** | Strong but incomplete. `scan`, `compare`, `record`, `verify_record`, `reproduce`, `ops.index`, `locks`, `recover` and `resources` exist and are read-only where they should be. A clean clone reproduces a 3-experiment campaign substantively. The campaign verifier is blind to V003 (F01), and binding edges are not resolved (F04). |
| **Internal mathematical verification** | The field policy is sound in form: volatile fields are named, point-in-time clocks are excluded from the volatile list, a zero-value binding-only file is `DIFFERS`, and `authorises` is empty. It is incomplete: a bare `at` is globally volatile (F05), and a stripped binding is not re-established (F04). |
| **Synthetic operational evidence** | `VERIFIED-RUN`: two working-tree runs and one clean-clone run of a 3-experiment campaign produced 21 identical, 23 clock-only, 63 binding-only, 0 differing files; equal `plan_sha256` (`61cf6130…`), equal dataset hashes, identical candidates and `CONFIRMED`, and `campaign.status == VERIFIED` in all three. The 107-file tree is not byte-identical, as designed. |
| **External empirical evidence** | None required for the reproducibility mechanism. A real vendor extract would add external-binding questions; it cannot be tested internally. |
| **Status** | **PARTIAL.** The current record is right that a whole campaign has not been re-derived in a clean checkout, but for the wrong reason (byte equality) and with a hidden defect (V003). |
| **Internally resolvable deficiencies** | F01, F02, F04, F05, F06, F09. |
| **Closure conditions** | S14-WP01 and S14-WP02 are implemented; a recorded 10-experiment clean-clone run has equal plan/dataset hashes, identical classifications, both `VERIFIED`, and a tampered V003 result returns `FAILED`. R-13 must be restated in field-level terms. |

### R-15 — Operability at 100 runs (verification and performance dimension)

| Dimension | Assessment |
| --- | --- |
| **Engineering capability** | `ops.index` indexes 100 runs in one pass and re-verifies complete Lab runs; `locks` never removes; `recover` never resumes in place. The guarded shard driver runs the full 978-test reviewed set with a full guard per shard. |
| **Performance evidence** | `RECORDED`: 714.7 s wall, 1,932.3 s summed shard time, 978/978. `VERIFIED-RUN`: the plan is exact and deterministic. `VERIFIED-RUN`: both CI workflows are green at `a9422d0` (23m57s offline, 10m41s public). The slowest module sets a 283.6 s floor; further module-level gains are small. |
| **Gap** | The 100-experiment campaign is synthetic and single-process; the shard driver is not CI-exercised; no programme-level attempt registry (F03). These are operational and S12/S09-owned, not a performance defect. |
| **Status** | **PARTIAL** (unchanged). No further local optimisation is justified before the pilot. |

## 6. Work packages

### S14-WP01 — Reproducibility V002: schema-explicit campaign replay and resolved bindings

- **Objective:** Make `reproduce` verify every supported campaign schema, resolve every stripped binding to a matching artifact, fail on unknown or corrupt summaries, and make the demo fail when replay fails.
- **Resolves:** S14-F01, S14-F04, S14-F05, S14-F06.
- **Files:** `src/research/lab_v1/repro.py`; `src/research/lab_v1/__main__.py`; `src/research/lab_v1/campaign.py` (export the supported-schema map); `tests/test_reproducibility_v1.py`; `tests/offline_inventory.json`; `docs/operational_completion_v001.md`, `reports/implementation_v001/READINESS.md`.
- **Design:** One `campaign.SUMMARY_SCHEMAS` map from schema to a verifier; `ops.KINDS` and `repro.reproduce` consume it. A `summary.json` beside a `plan.json` with an unknown/corrupt schema is a failure. A per-schema binding map resolves `plan_sha256`, `dataset_sha256`, `result_sha256`, `handoff_sha256` and `prev` to paths; unresolved external bindings are reported, never matched. Remove `at` from the global volatile tuple and scope it to ledger envelopes. `reproduce-demo` exits 0 only on both compare and replay success. Do not change the four class names without a V002 schema; do not rewrite frozen files.
- **Contracts:** `LAB_REPRODUCIBILITY_V002` output with `counts`, `unresolved_bindings`, `supported_schemas`, `policy_sha256`, `authorises: []`. `BINDINGS_ONLY` remains, but only after resolution.
- **Errors/refusals:** `REPRO_CAMPAIGN_SCHEMA_UNSUPPORTED`, `REPRO_BINDING_UNRESOLVED`, `REPRO_BINDING_TARGET_DIFFERS`, `REPRO_EXTERNAL_BINDING_UNVERIFIED`.
- **Security:** No execution of compared content; strict JSON; no symlink following; paths confined to the tree.
- **Compatibility:** V002 and V003 both verify; a V001 tree is refused as unsupported, not reinterpreted.
- **Downstream:** `ops.describe`, `reproduce-demo`, readiness R-13, the release acceptance record.
- **Tests:** `test_tampered_v003_campaign_fails_reproduction`; `test_unknown_campaign_schema_is_a_failure`; `test_two_summaries_binding_different_datasets_are_not_a_match`; `test_absent_bound_artifact_is_unverifiable`; `test_ledger_event_time_is_volatile_but_bare_at_is_not`; `test_reproduce_demo_fails_when_replay_fails`; `test_v002_tree_still_verifies`.
- **Acceptance:** All named tests green; `reproduce-demo` on a clean demo exits 0 with `replay: REPRODUCED`; the tampered tree exits 2 with `FAILED`; the inventory equals the code; `authorises: []` everywhere.
- **Non-goals:** Byte equality; keyed signatures; preventing a writer from rewriting hashes (S13).
- **Dependencies:** None.
- **Effort:** M. **Priority:** P0.

### S14-WP02 — Clean-checkout campaign acceptance

- **Objective:** Replace the impossible byte-for-byte criterion with a recorded field-level acceptance and a test that runs a real campaign in two clean checkouts.
- **Resolves:** S14-F02.
- **Files:** `tools/clean_checkout_acceptance.py` (new; release tool, not a second conductor); `tests/test_clean_checkout_acceptance_v1.py` (new); `tests/offline_inventory.json`; `.github/workflows/offline-verification.yml` (optional job); `reports/implementation_v001/READINESS.md`; `docs/operational_completion_v001.md`.
- **Design:** At the exact commit, export or clone into two empty directories with no `.git`; run a 10-experiment campaign in each with the same plan; compare with `repro.compare`; call `campaign.status` in both; write a create-once JSON record with platform, interpreter, dependency versions, plan hash, dataset hashes, counts per class, unresolved bindings, both statuses and `authorises: []`. The tool refuses a dirty tree, a different commit, a different plan hash, a differing substantive file, a non-`VERIFIED` status, or a missing record. A tamper mode changes a substantive value and requires `FAILED`.
- **Contracts:** `CLEAN_CHECKOUT_ACCEPTANCE_V001`; `status: PASS|FAIL`; `policy_sha256`; `counts`; `limitations`.
- **Errors/refusals:** `ACCEPTANCE_DIRTY_TREE`, `ACCEPTANCE_COMMIT_MISMATCH`, `ACCEPTANCE_PLAN_MISMATCH`, `ACCEPTANCE_SUBSTANTIVE_DIFFERENCE`, `ACCEPTANCE_STATUS_NOT_VERIFIED`, `ACCEPTANCE_TAMPER_NOT_DETECTED`.
- **Security:** No network; no credential; temp directories only; no production data.
- **Compatibility:** The 10-experiment demo is the fixture; no real data is required. The record is release-scoped, not evidence about markets.
- **Downstream:** R-13 closure; the final acceptance package.
- **Tests:** `test_two_clean_checkouts_match` (3 experiments in the ordinary suite; 10 in the release run); `test_dirty_tree_refused`; `test_tamper_detected`; `test_record_is_create_once`.
- **Acceptance:** One recorded 10-experiment run at the final commit with 0 differing and both `VERIFIED`; R-13 text updated; no byte-equality requirement remains.
- **Non-goals:** A real-data campaign; a second physical machine; independent replication.
- **Dependencies:** S14-WP01.
- **Effort:** M. **Priority:** P1.

### S14-WP03 — Recovery bound to a programme attempt registry

- **Objective:** Make every use of an approved plan visible, so recovery cannot hide an abandoned attempt.
- **Resolves:** S14-F03.
- **Files:** `src/research/lab_v1/ops.py`; `src/research/lab_v1/campaign.py`; a registry module owned jointly with S09/S13; `tests/test_operations_v1.py`; `tests/test_programme_registry_v1.py` (new); inventory.
- **Design:** A create-once `PLAN_ATTEMPT_V001` record per attempt: plan hash, output root, start/end clock, state, reason, supersedes. `campaign.run` writes it before execution. `recover` reads it and reports `PRIOR_ATTEMPTS`; it does not mark a run recoverable while an earlier attempt has no disposition. A new attempt requires `disposition` from a closed vocabulary. Selection accounting counts attempts and complete runs separately. Never delete a directory or a lock.
- **Contracts:** `PLAN_ATTEMPT_V001`; `recover` output adds `prior_attempts`, `disposition_required`, `attempt_count`.
- **Errors/refusals:** `ATTEMPT_DISPOSITION_REQUIRED`, `ATTEMPT_PLAN_MISMATCH`, `ATTEMPT_REGISTRY_UNAVAILABLE`.
- **Security:** Append-only; no secret; the registry is not an authorisation.
- **Compatibility:** Existing single-run trees remain readable; the first attempt recorded after the change is the baseline.
- **Downstream:** S09 accounting, S12 conductor, S13 anti-selective-reporting, R-13/R-15.
- **Tests:** `test_recover_reports_prior_attempt_without_disposition`; `test_second_run_requires_disposition`; `test_attempt_count_includes_abandoned_run`; `test_recover_never_deletes`.
- **Acceptance:** A synthetic interrupted run plus a second attempt yields two visible attempts and a refused recovery until a disposition is recorded.
- **Non-goals:** Preventing a determined operator from lying; cross-machine distributed locking.
- **Dependencies:** S09 programme registry, S13-F02.
- **Effort:** M. **Priority:** P1.

### S14-WP04 — Test hardening and shard verification

- **Objective:** Close the assertion and isolation gaps and make the acceptance planner single-source.
- **Resolves:** S14-F07, S14-F08, S14-F09, S14-F10.
- **Files:** `tests/test_inference_calibration_v1.py`; `tests/test_operations_v1.py`; `tools/guarded_shards.py`; `tools/reviewed.py`; `tools/dev_checks.py`; `.github/workflows/offline-verification.yml`; `AGENTS.md` / `SCIENTIFIC_COMPLETION_V001.md` (the 0.07 wording).
- **Design:** Report the measured size with its Monte Carlo SE and replace the 0.07 claim with the measured value/range; keep an exact fixed-seed regression or a bound justified by 3·SE, never tuned. Hash the whole recovery tree and add a nested file. Build shard child environments from the runner whitelist. Add a `--plan-only` CI step on both platforms. Delete `reviewed.partition` or make it call the acceptance planner.
- **Contracts:** `guarded_shards` plan output unchanged; CI summary written with `--write-summary`.
- **Errors/refusals:** `PLAN_COVERAGE_MISMATCH`, `CHILD_ENV_LEAK`, `SNAPSHOT_INCOMPLETE`.
- **Security:** No credential inheritance; no guard change.
- **Compatibility:** The 978-test plan is unchanged; only the environment and assertion coverage change.
- **Downstream:** Every implementation workstream; central acceptance.
- **Tests:** `test_hac_size_report_includes_mc_se`; `test_nested_artifact_change_is_detected`; `test_shard_child_does_not_inherit_provider_keys`; `test_dev_and_acceptance_plans_agree`; `test_plan_only_ci_contract`.
- **Acceptance:** CI plan-only green on Ubuntu and Windows; no test weakened; the claim and the measurement agree.
- **Non-goals:** Splitting modules to beat the 283.6 s floor; removing the sequential fallback.
- **Dependencies:** S06 for the calibration wording.
- **Effort:** S. **Priority:** P2.

## 7. External dependencies

- **None for the reproducibility mechanism.** A clean directory, the same interpreter and the pinned requirements are sufficient for field-level reproducibility. A second physical machine would strengthen the platform claim; CI already runs Ubuntu and Windows.
- **Real vendor data** would add external bindings (a licensed dataset outside the tree). That is a data-access dependency (S05/R-03), not a reproducibility dependency; the tool must report the external binding as unverified.
- **A full 10-experiment clean-checkout run** needs roughly 2 × 46 s of campaign time plus export overhead on this host; no external service.

## 8. What must be preserved

- The reviewed inventory as the source of truth, with AST equality between `declared_tests` and the module source.
- The static planned/excluded counts and the refusal of a stale exclusion, a duplicate module, a missing `OFFLINE_RESULT`, a skip and a guard violation.
- The full guard in every acceptance shard, with its own readable set and temp root.
- The cleared environment before test imports; the `-s` requirement on a host with a user-site `glcontext`.
- `ops.recover` never resuming in place, never deleting and never removing a lock; `ops.locks` advising `RECONCILE_BY_HAND`.
- The create-once writer and the refusal to repair a partial artifact.
- `authorises: []`, the printed limitations, and the distinction between reproducibility and replication.
- The sequential guarded command as the reference fallback.

## 9. Cross-component notes for the principal

- **S09 and S13:** F03 needs a programme-level attempt/plan registry. S09-F02 (confirmation panel reuse across output folders) and S13-F02 (no cross-campaign registry) are the same structural gap. One registry, not three.
- **S06:** F07 is the test-side counterpart of S06-F01. The record and the test must state the same measured size and uncertainty; do not let S06 tighten the claim while S14 keeps a 10% bound.
- **S12:** Recovery semantics are lifecycle. `recover` should not be the only place that knows an attempt exists; the conductor must write the attempt record before it runs.
- **S02 and S13:** F08 is a defense-in-depth item. If the shard driver is ever run with provider credentials in the environment, the child inherits them until the runner clears them.
- **S04 and S15:** R-13's wording appears in the readiness record and the owner-facing acceptance. Changing it is a governance act, not a documentation edit; it must be approved with the new test, not before it.
- **S13:** `repro` proves content equality, not authenticity. An unkeyed hash chain can be rewritten in both trees. Do not let a `SUBSTANTIVE_MATCH` be read as tamper-proof; S13-F01 owns the signing/anchoring decision.

## Appendix A — Diagnostics performed

All outputs are in `C:\Users\runni\AppData\Local\Temp\s14` (Git Bash `/tmp/s14`). No production file changed. Commands were run with `python -s`.

| # | Command | Result |
| --- | --- | --- |
| 1 | `python -s tools/guarded_shards.py --plan-only --jobs 4 --write-summary /tmp/s14/plan.json` | Exit 0. 66 reviewed `additional` modules; 989 declared methods; 11 excluded; 978 planned; 0 stale exclusions; 4 shards `[245, 246, 246, 236]`; Windows, Python 3.13.15, 12 CPUs. |
| 2 | `python -s -m unittest tests.test_reproducibility_v1 tests.test_operations_v1` | 35 tests, OK, 2.884 s. |
| 3 | `gh run view 48643359673 --json …` and `48643359674` | Both `success`; head `a9422d0`; offline 2026-12-10T20:44:16Z–21:08:13Z (23m57s); public 20:44:16Z–20:54:57Z (10m41s). |
| 4 | `python -s -m src.research.lab_v1 demo --out <tmp>/a/out` | Exit 0, 22 s. Tree: 3 datasets, 3 experiments, `CONFIRMED`. |
| 5 | Same into `<tmp>/b/out` | Exit 0, 17 s. |
| 6 | `git clone --no-local . /tmp/s14/clone`, `git checkout a9422d0`, `python -s -m src.research.lab_v1 demo --out <tmp>/cloneout/out` | Exit 0, 18 s. |
| 7 | `repro.compare(a, b)` and `repro.compare(a, cloneout)` | Both `SUBSTANTIVE_MATCH`; `IDENTICAL 21`, `RUNTIME_METADATA_ONLY 23`, `BINDINGS_ONLY 63`, `DIFFERS 0`, `ONLY_* 0`; differing `[]`. |
| 8 | `repro.reproduce(a)`, `(b)`, `(cloneout)` | All `REPRODUCED`, 3 datasets, **0 campaigns**, 0 failures. |
| 9 | Compare summaries | All three `plan_sha256 = 61cf61300f7c64797e6a981359af2b4dee640e2cde54eb933075657cb1c5be84`; dataset hashes `4a66ab0c…`, `b6cc8833…`, `abaad5db…` equal; candidates and `CONFIRMED` equal; `campaign.status = VERIFIED` in all three. |
| 10 | Tamper `run/confirmation/EXP-A/temper/result.json` in a copy, then `repro.reproduce` and `campaign.status` | `reproduce`: `REPRODUCED`, 3 datasets, 0 campaigns, 0 failures. `status`: `ARTIFACT_CHANGED`, `STAGE_RESULT_CHANGED`. |
| 11 | Synthetic binding probe: two summaries with different `dataset_sha256` | `BINDINGS_ONLY 1`, `SUBSTANTIVE_MATCH`. |
| 12 | Synthetic `at` probe: `2020…` vs `2021…` | `RUNTIME_METADATA_ONLY`, `SUBSTANTIVE_MATCH`. |
| 13 | Inventory count | 136 modules, 2,045 declared methods; 66 `additional` modules, 989 methods, 3 exclusion keys expanding to 11 methods. |
| 14 | Malformed plan probe: LAB summary + `{not json` plan, `ops.index`/`recover` | `INDEX_OK ARTIFACT_CHANGED`; `RECOVER_OK RECOVERY_REFUSED`. The “never raises” claim survived this probe. |

## Appendix B — References

- ACM, *Artifact Review and Badging — Version 1.1*, 2020. https://www.acm.org/publications/policies/artifact-review-and-badging-current (accessed 2026-12-10). Defines repeatability, reproducibility and replicability.
- Candea, G. and Fox, A., “Crash-Only Software”, *Proceedings of the 9th Workshop on Hot Topics in Operating Systems (HotOS IX)*, 2003. Recovery by restart from durable state.
- Chen, T. Y., Cheung, S. C. and Yiu, S. M., “Metamorphic Testing: A New Approach for Generating Next Test Cases”, Technical Report HKUST-CS98-01, 1998; Segura, S. et al., “A Survey on Metamorphic Testing”, *IEEE Transactions on Software Engineering* 42(9), 2016 (survey; bibliographic detail REPORTED).
- Jia, Y. and Harman, M., “An Analysis and Survey of the Development of Mutation Testing”, *IEEE Transactions on Software Engineering* 37(5):649-678, 2011.
- Lamb, C. and Zacchiroli, S., “Reproducible Builds: Increasing the Integrity of Software Supply Chains”, *IEEE Software* 38(3):82-88, 2021.
- Luo, Q. et al., “An Empirical Analysis of Flaky Tests”, *Proceedings of the 22nd ACM SIGSOFT International Symposium on Foundations of Software Engineering (FSE)*, 2014.
- Nosek, B. A. et al., “Promoting an Open Research Culture”, *Science* 348(6242):1422-1425, 2015.
- Peng, R. D., “Reproducible Research in Computational Science”, *Science* 334(6060):1226-1227, 2011.
- Sandve, G. K., Nekrutenko, A., Taylor, J. and Hovig, E., “Ten Simple Rules for Reproducible Computational Research”, *PLoS Computational Biology* 9(10):e1003285, 2013.
- W3C, *PROV-Overview: An Overview of the PROV Family of Documents*, 2013. https://www.w3.org/TR/prov-overview/ (accessed 2026-12-10).
- Reproducible Builds project, “Reproducible Builds — a set of software development practices”, https://reproducible-builds.org/ (accessed 2026-12-10).
- Repository records: `docs/operational_completion_v001.md` §2; `docs/verification_performance_v001.md`; `docs/verification_performance_v002.md`; `reports/implementation_v001/INTEGRATION_ACCEPTANCE_2026-12-10.md` §4 and §9; `reports/implementation_v001/READINESS.md` R-13 and R-15; `reports/research_review_2026-12-09/` R-13.

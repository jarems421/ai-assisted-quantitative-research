# System audit

**Audited commit `a9422d0`. Read-only. Evidence labels: `VERIFIED-CODE`, `VERIFIED-RUN`, `RECORDED`, `REPORTED`.**

## 1. What Research OS is, as built

Research OS is an offline research operating system with one campaign conductor. The intended path is:

```
objective → Scout → handoff → Lab campaign → selection → confirmation → Battle → memory
                ↑                                                              |
                └──────────────────── memory and Jev ──────────────────────────┘
```

The catalogue has 399 Python files under `src/` and 299 Markdown files under `docs/`. That does not make it one system. The live path is narrow; most of the repository is historical, frozen or a component without a consumer.

## 2. The live path

| Stage | Owner | Real status |
| --- | --- | --- |
| Objective | `intelligence_v1/operational.objective` | A Python function. No CLI. |
| Scout | `intelligence_v1/operational.run` + `lab_v1/scout.py` | Runs offline with an injected fixture or a caller-supplied transport. One provider object serves generation, criticism and refinement. |
| Handoff | `SCOUT_TO_LAB_HANDOFF_V001` | Validates fields; does not carry the measurement plan into the campaign. |
| Consumer | `lab_v1/consumer.py` | Copies nine experiment fields; substitutes caller-supplied spec paths; writes `campaign.json` before the campaign check. |
| Campaign | `lab_v1/campaign.py`, `driver.py` | One plan hash, one ledger, one confirmation. The handoff is a precondition, not a binding. |
| Stages | `crucible_v1`, `whetstone_v1`, `temper_v1` | Each is a real engine with its own schema and runner. The connections between them are weaker than the schemas suggest. |
| Selection | `accounting.py`, `pbo.py`, `campaign.py` | DSR and CSCV are correct; the applied count and basis are not. |
| Confirmation | `driver.py` | One run, disjoint in time, written once. It uses the wrong accounting and has no programme registry. |
| Battle | `battle_v1/`, `battle_bridge.py` | A real freeze, score, paper and monitor path. The bridge trusts a self-declared hash. |
| Memory | `lab_v1/memory.py`, `armoury_v1/`, `intelligence_v1/knowledge.py` | Three retrieval implementations; the campaign writes a thin record; no automatic Jev path. |

## 3. The breaks

### 3.1 The claim does not travel

The Scout handoff contains a measurement plan per card. `consumer.build` copies only the nine Lab experiment fields and replaces `specs` with caller-supplied file paths. The campaign therefore cannot know that the specs it runs express the card's predictor, outcome, population or falsifier. A test re-derives the Lab field set, so the fields cannot drift; it does not check the content.

**Evidence:** S01A-F01 (`VERIFIED-RUN`), S12-F01/F02 (`VERIFIED-RUN`), S04-F01/F04 (`VERIFIED-RUN`). A campaign with a `READY` handoff for one investigation and an unrelated experiment passed `check` (S04). A handoff with a different dataset and budget returned `BUILT`/`READY` (S12).

### 3.2 The accounting changes between selection and confirmation

Selection uses the declared comparison-family count and the family's Sharpe dispersion. Confirmation uses the ledger count and `NULL_ESTIMATOR_APPROXIMATION`. The confirmation record omits the basis, and `status` verifies the record without re-deriving it. In the demo, selection used N=3 and `DECLARED_TRIAL_DISPERSION`; confirmation recorded N=23 and the approximation, and the DSR rose from 0.9949 to 0.9986. The label `CONFIRMED` survived because the candidate was strong; a marginal candidate would flip.

**Evidence:** S09-F01 (`VERIFIED-RUN`), C2 (partly refuted the claim that the demo label itself was invalid, confirmed the record defect). This is the most serious scientific accounting defect.

### 3.3 Nothing anchors the run

All artifacts are unkeyed SHA-256 chains. A writer can change a result, recompute the chain and leave `status` at `VERIFIED`. `campaign.status` checks the ledger count, not the outcomes. C3 flipped a `TEMPER FAIL` to `PASS`, recomputed the chain, and `status` returned `VERIFIED`.

**Evidence:** S13-F01, C3-F01 (`VERIFIED-RUN`). The threat model matters: a single owner on a local machine may not fear a malicious writer. But a mistaken agent, a corrupted script or a compromised dependency is enough. The system should say `UNANCHORED`, not `VERIFIED`.

### 3.4 The provider path cannot run

There is no vendor transport behind `AuthorisedProvider`; it calls a caller-supplied callable. One authorisation carries one role, but Scout uses `GENERATION` and `CRITIC`. The retry loop reserves one call and can dispatch three. The returned model is never checked. `role=None` skips the role check. A test with a fake transport accepted a reply from `a-different-model` and recorded the authorised model.

**Evidence:** S02-F02–F05, S13-F03/F04, C1, C3 (`VERIFIED-RUN`). The READINESS sentence "one authorisation record plus one environment variable" is false.

### 3.5 The statistical engine is not calibrated

HAC size at 24 periods is 16.1% at the test's lag 8 (20.1% at a longer lag) under iid, and 25.8% at φ=0.6. At 60 it is 14.3%; at 250 it is 9.6%. The 24-period floor is the worst point. The block bootstrap is worse. The registered 0.07 at 250 is not reproducible (0.096 ± 0.005). The system records `UNRESOLVED_INSUFFICIENT_PERIODS` below 24, which is necessary but not sufficient.

**Evidence:** S06-F01–F04 (`VERIFIED-RUN`), C2 replicated with different lags and seeds.

### 3.6 Point-in-time Whetstone is not usable

`ENFORCED` retained one test date per fold in a two-fold probe; `RETROSPECTIVE` kept 20 periods. The purge uses calendar days and ignores `target_realised_at`, so a five-trading-day label crossed a weekend into the test window. The model horizon is never aligned with the portfolio holding period.

**Evidence:** S07-F01/F02/F04 (`VERIFIED-RUN`).

### 3.7 The panel cannot support a return claim

`delisting_return` is produced, gated and reported, but nothing consumes it. A held delisting either aborts the run or is silently dropped. As-of fundamentals can let an old restatement override a newer period. Provenance is a label; the same synthetic bytes can become `LIVE`.

**Evidence:** S05-F01/F02/F03/F05, S08-F01 (`VERIFIED-RUN`).

### 3.8 Memory is semantically wrong

The campaign writes a seven-field Armoury entry with a generic lesson. A `CONFIRMED` campaign is recorded as `success=False` and appears in `prior_failures`. A single `SUPPORTED_ASSOCIATION` enters `closed_mechanisms`. No campaign calls Jev or a consumer automatically.

**Evidence:** S11-F01–F03 (`VERIFIED-RUN`/`VERIFIED-CODE`).

### 3.9 The orchestration is not a loop

The Scout handoff is outside the plan; card-to-spec compilation is manual; campaign memory is local; adaptive children cannot run (`comparison_family` missing, `Ledger.append` refuses `ADAPTIVE_DECLARATION`, no CLI). `max_experiments` can silently truncate a declared list. There is no resume. A failed confirmation is reported as `NOT_RUN`.

**Evidence:** S12-F01–F10 (`VERIFIED-RUN`/`VERIFIED-CODE`).

## 4. Cross-component failures

These are failures that no single component owns. They matter more than the sum of the local defects.

| Failure | Components | Consequence |
| --- | --- | --- |
| Reviewed claim ≠ executed claim | Scout, consumer, campaign, Crucible/Whetstone/Temper | A campaign can run a different predictor, outcome or population from the one reviewed. |
| Selection accounting ≠ confirmation accounting | accounting, campaign, driver, status | A candidate can be labelled `CONFIRMED` on a basis its own selection forbids. |
| One output directory = one programme | campaign, ops, Battle, memory | Re-running in a new directory resets the trial count and reuses a confirmation panel. |
| Hash chain = integrity | artifact_v1, campaign, Battle, source custody | A writer can rewrite and re-hash. `VERIFIED` means "the chain is internally consistent", not "the content is the reviewed content". |
| Provider role = batch | Scout, provider transport | A live Scout batch cannot run with one authorisation. |
| Memory record = mechanism | Armoury, memory, Scout | The next generation cannot see what was tested, only a generic lesson. |
| Tier = route | investigation, campaign, packet | A tier label can be declared without a consumer. |
| Test = evidence | tests, READINESS, AGENTS.md | A test that asserts a label passes while the substantive path is broken. |

## 5. What is connected and works

- `lab_v1 demo` runs a complete synthetic campaign: dataset build, Crucible, Whetstone, Temper, selection, PBO, confirmation, report.
- `lab_v1 status` recomputes the plan and ledger and reports `ARTIFACT_CHANGED` on a changed stage result in the tested path.
- `pit-verify` re-derives the panel and the quality report from retained inputs.
- `battle-lifecycle` freezes a state from a recorded confirmation, values it, observes once, scores it and exports with `execution_permitted: false`.
- `reproduce`/`repro-record`/`repro-verify` exist and classify a pair; the adversarial substantive test works.
- `intelligence_v1 loop-demo` shows a recorded outcome reaching the next generation's prompt.
- The guarded suite runs 978 tests with the full guard per shard.

The problem is not that these paths are absent. It is that the connecting claims are asserted rather than enforced.

## 6. Architecture shape

The repository has 34 `__main__.py` entry points and 96 top-level modules. Most are historical. The live surface is:

```
src/research/lab_v1/            conductor, campaign, driver, accounting, memory, pit, repro, ops
src/research/crucible_v1/       association study
src/research/whetstone_v1/      walk-forward prediction
src/research/temper_v1/         portfolio backtest, PBO
src/research/battle_v1/         prospective validation
src/research/intelligence_v1/   Scout, Jev, evaluation, providers
src/research/armoury_v1/        append-only memory
src/research/artifact_v1/       create-once writes
src/research/source_v1/, quarry_v1/, source_custody_v1/   document custody
src/research/discovery/, study_readiness_v1/               claims and reviews
```

The historical surface is `search_v1`, `pipeline_v1`, `loop_v1`, `campaign_v1`, `campaign_connected_v1`, `campaign_evidence_v1`, most of `opportunity_scout/`, `graph/`, `jev_navigation_v1/`, `jev_navigation_integration_v1/`, `operator/` and `nexus`-era code. It must remain reproducible and must not masquerade as a current research route. The audit does not recommend deleting it: hash-bound closures and citations depend on the bytes.

## 7. The one-sentence diagnosis

Research OS has built the instruments of a scientific institution and not yet the chain of custody between them. The next programme is a chain-of-custody programme, not a modelling programme.

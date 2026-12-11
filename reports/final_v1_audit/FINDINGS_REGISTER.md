# Findings register

**Audited commit `a9422d0`. 16 specialist reports, 183 finding records, 3 challenge reports.**

## 1. How to read this register

- **ID** is the specialist's finding ID. The full block (locations, evidence, root cause, references, verification) is in `specialists/<ID>_findings.json` or the specialist Markdown.
- **Sev** is the final severity after the principal reconciled the specialist and the challenger. Where a challenger re-graded a finding, the register uses the corrected grade and the challenge is cited.
- **P** is priority: `P0` before any real-data pilot or provider smoke test; `P1` before the 100-experiment campaign; `P2` after the pilot; `P3` later.
- **WP** is the implementation work package in `FINAL_IMPLEMENTATION_SPECIFICATION.md`.
- Dispositions: `KEEP`, `OPTIMISE`, `EXTEND`, `REPLACE`, `CONSOLIDATE`, `REMOVE`, `DEFER`, `EXPERIMENTALLY_COMPARE`, `EXTERNALLY_BLOCKED`.

The register lists every CRITICAL and HIGH finding. MEDIUM, LOW and INFO findings are grouped at the end; the digests remain authoritative for them. The audit does not hide a finding by grouping it: the group names the IDs, and the specialist report gives the detail.

## 2. Programme integrity

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S13-F01 | CRITICAL | P0 | All research artifacts are unkeyed SHA-256 chains; a writer can rewrite a result and re-hash it while `status` reports `VERIFIED` | EXTEND | WP-02 |
| S13-F02 | CRITICAL | P0 | No cross-campaign run registry; a rerun can be presented as the only run and a confirmation panel reused | EXTEND | WP-01 |
| C3-F01 | CRITICAL | P0 | `campaign.status` verifies the ledger count, not its outcomes; a flipped stage outcome still returns `VERIFIED` | REPLACE | WP-03 |
| S09-F02 | CRITICAL | P0 | No programme registry; a second campaign reused the selection and confirmation panels and returned `CONFIRMED` | EXTEND | WP-01 |
| S14-F03 | HIGH | P1 | `ops.recover` offers a new output directory with no programme record, so a failed attempt can disappear | EXTEND | WP-01 |
| S12-F01 | HIGH | P0 | The Scout handoff is outside the campaign plan; a campaign bound to a different handoff returns `BUILT`/`READY` | REPLACE | WP-05 |
| S12-F05 | HIGH | P0 | `status` reports `VERIFIED` after a source spec is edited; `check` returns a new plan hash | REPLACE | WP-03 |
| S09-F09 | MEDIUM | P1 | `status` does not re-derive the PBO matrix from the verified base results | EXTEND | WP-17 |
| S14-F01 | HIGH | P0 | `repro.reproduce` accepts only `LAB_CAMPAIGN_SUMMARY_V002`; a tampered V003 tree returns `REPRODUCED` | REPLACE | WP-19 |
| S14-F04 | MEDIUM | P1 | `BINDINGS_ONLY` returns `SUBSTANTIVE_MATCH` without resolving the stripped binding | OPTIMISE | WP-19 |
| S13-F11 | MEDIUM | P1 | `write_once` is not crash-atomic | OPTIMISE | WP-19 |

## 3. Scout, handoff and measurement

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S01A-F01 | CRITICAL | P0 | The measurement plan is discarded before the Lab campaign; one caller spec triple serves every card | REPLACE | WP-05 |
| S01A-F02 | HIGH | P0 | One authorisation cannot serve generation and criticism; a live Scout batch cannot run | REPLACE | WP-09 |
| S01A-F03 | HIGH | P0 | A card naming a `STOPPED` source still returns `READY_FOR_LAB` and `VALID` | OPTIMISE | WP-06 |
| S01A-F04 | HIGH | P1 | Stage 2 silently drops mechanisms; the rejected list can be empty | EXTEND | WP-07 |
| S01A-F05 | HIGH | P0 | No external novelty check; `why_unusual` is discarded | EXTEND | WP-06 |
| S01A-F06 | HIGH | P0 | The batch does not record the dispatched model or its knowledge cutoff | OPTIMISE | WP-09 |
| S01A-F09 | HIGH | P1 | The handoff cannot express the derived review tier or a claim | REPLACE | WP-05 |
| S01A-F12 | HIGH | P1 | A HARD critic finding is resolved by any change to the named field, even one character | REPLACE | WP-07 |
| S01A-F07 | MEDIUM | P1 | The stage-2 prompt is not bound; the session records the wrong prompt | OPTIMISE | WP-07 |
| S01A-F08 | MEDIUM | P1 | The memory brief is caller-supplied and not provenance-checked | EXTEND | WP-08 |
| S01A-F10 | MEDIUM | P1 | Self-critique is the default; refinement runs on soft findings | OPTIMISE | WP-07 |
| S01A-F11 | MEDIUM | P1 | Exact-triple fingerprint and lexical clusters miss mechanism duplicates | EXTEND | WP-07 |
| S12-F02 | HIGH | P0 | No card-to-spec compiler; spec names are silently substituted | EXTEND | WP-05 |
| S04-F01 | HIGH | P0 | A bound handoff is a gate, not a binding; experiments are never compared with it | EXTEND | WP-05 |
| S04-F02 | HIGH | P0 | Six M requirements are accepted from `SOFTWARE` reviewer records | OPTIMISE | WP-17 |
| S04-F03 | HIGH | P0 | The tier is derived from a self-declared claim type; `REGISTERED_PANEL` bypasses documentary review | OPTIMISE | WP-17 |
| S04-F04 | HIGH | P0 | The claim hash never reaches the specs or results; measurement is not bound | EXTEND | WP-05 |
| S04-F05 | MEDIUM | P1 | Duplicate review records collapse last-wins; unknown check ids are ignored | OPTIMISE | WP-17 |
| S04-F06 | MEDIUM | P1 | Three tier vocabularies; the campaign's `review_tier` gates nothing | CONSOLIDATE | WP-17 |
| S04-F07 | MEDIUM | P1 | Falsifier, population and minimum effect are free text | EXTEND | WP-06 |
| S04-F08 | MEDIUM | P1 | `PANEL_MEASUREMENT_SCREEN` computes nothing | EXTEND | WP-06 |
| S04-F09 | MEDIUM | P2 | No route from a signed confirmatory packet to an executed study | DEFER | WP-17 |
| S03-F01 | HIGH | P0 | Scout catalogue `ACCESSIBLE` is a caller claim; the stop guard is a lowercase string match | REPLACE | WP-06 |
| S03-F02 | HIGH | P0 | The retrieval User-Agent has no contact, contrary to SEC fair access | OPTIMISE | WP-23 |

## 4. Providers and Jev

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S02-F01 | HIGH | P0 | Registry marks deprecated `gemini-4-argon` `ACTIVE`; GPT-6.2, Fable 5.2, Sonnet 5.5 and Haiku 5.5 are absent | REPLACE | WP-09 |
| S02-F02 | HIGH | P0 | No vendor transport behind the authorised wrapper; CLI authorisations fail the credential check | REPLACE | WP-09 |
| S02-F03 | HIGH | P0 | The returned model is never checked; the audit record asserts the authorised model | REPLACE | WP-09 |
| S02-F04 | HIGH | P0 | One role per authorisation; Scout uses `GENERATION` and `CRITIC` on one provider | REPLACE | WP-09 |
| S02-F05 | HIGH | P0 | Ceilings live in the object, not the authorisation; a second instance or process gets a fresh budget; threads overshoot | REPLACE | WP-10 |
| S02-F12 | HIGH | P1 | Jev has no complete live path; two disconnected designs exist | REPLACE | WP-11 |
| S13-F03 | HIGH | P0 | The retry loop reserves one call but can dispatch three | REPLACE | WP-10 |
| S13-F04 | HIGH | P1 | Caller-supplied transport, unchecked returned model, `role=None` bypass | REPLACE | WP-09 |
| S13-F05 | MEDIUM | P1 | Any environment variable can be named as a provider credential | OPTIMISE | WP-09 |
| S13-F06 | HIGH | P1 | No data-classification or disclosure gate for licensed data | EXTEND | WP-22 |
| S02-F06 | MEDIUM | P1 | Worst-case reservation uses the model maximum; no output cap and no reasoning setting | OPTIMISE | WP-10 |
| S02-F07 | MEDIUM | P1 | Retries are billed attempts but reserved once | OPTIMISE | WP-10 |
| S02-F08 | MEDIUM | P1 | A billed call whose reply is not valid JSON leaves no audit record | OPTIMISE | WP-10 |
| S02-F09 | MEDIUM | P1 | The price freshness check is vacuous | OPTIMISE | WP-09 |
| S02-F10 | MEDIUM | P1 | The credential variable name is unrestricted; the credential reaches an arbitrary callable | OPTIMISE | WP-09 |
| S02-F11 | MEDIUM | P1 | Subscription CLI adapters conflict with vendor guidance and have unknowable billing | DEFER | WP-12 |
| S02-F13 | MEDIUM | P2 | The claim that `provider_transport.py` is the only credential reader is false repo-wide | CONSOLIDATE | WP-12 |
| S02-F14 | MEDIUM | P1 | No native structured output or schema validation at the provider boundary | EXTEND | WP-09 |
| S02-F15 | LOW | P2 | Replay wildcard (`request_sha256: None`) matches any prompt | OPTIMISE | WP-10 |

## 5. Inference

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S06-F01 | HIGH | P0 | Shipped HAC rejects 16.1% at the test's lag 8 at 24 (20.1% at a longer lag), 25.8% at φ=0.6, 14.3% at 60 and 9.6% at 250 | REPLACE | WP-13 |
| S06-F02 | HIGH | P0 | The 24-period floor is the worst-calibrated point | REPLACE | WP-13 |
| S06-F03 | HIGH | P0 | The block-bootstrap p-value is uncentred, unstudentised and not a null test | REPLACE | WP-13 |
| S06-F04 | MEDIUM | P1 | The recorded 0.07 at 250 is not reproducible (0.096 ± 0.005) | OPTIMISE | WP-13 |
| S06-F05 | HIGH | P0 | Whetstone inference is optional; a direct run can use an iid t | OPTIMISE | WP-14 |
| S06-F06 | HIGH | P0 | `PANEL` is pooled OLS with a panel label; a correlated entity effect biases β | REPLACE | WP-13 |
| S06-F07 | HIGH | P0 | Clustered inference uses `n-k` df and admits two clusters | REPLACE | WP-13 |
| S06-F08 | MEDIUM | P1 | Power uses row counts; `NOT_SUPPORTED` can be underpowered | EXTEND | WP-13 |
| S06-F09 | HIGH | P0 | A calibrated 60-period test cannot detect plausible ICs | EXTEND | WP-13 |
| S06-F10 | MEDIUM | P1 | Free bandwidth, BH and placebo choices; dependence-ignoring profiles | OPTIMISE | WP-13 |

## 6. Whetstone

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S07-F01 | HIGH | P0 | `ENFORCED` collapses each test window to its first dates (2 periods against 20) | REPLACE | WP-14 |
| S07-F02 | HIGH | P0 | The purge uses calendar days and ignores `target_realised_at`; a weekend crosses the boundary | REPLACE | WP-14 |
| S07-F03 | HIGH | P1 | A negative `minimum_skill` still labels incremental skill supported | OPTIMISE | WP-14 |
| S07-F04 | HIGH | P1 | The target horizon and the portfolio holding period are never aligned | EXTEND | WP-14 |
| S07-F05 | MEDIUM | P2 | The top-bottom spread breaks prediction ties using the target | OPTIMISE | WP-14 |
| S07-F06 | MEDIUM | P2 | No per-date cross-sectional transform; the scaler mixes time and cross-section | OPTIMISE | WP-14 |
| S07-F07 | MEDIUM | P1 | The baseline suite and economic effect floor are too weak | EXTEND | WP-14 |
| S07-F08 | MEDIUM | P1 | No regression test covers the point-in-time, purge, tie or label failures | EXTEND | WP-14 |
| S07-F09 | MEDIUM | P2 | The period floor and stated calibration do not match the code | OPTIMISE | WP-14 |
| S07-F10 | LOW | P2 | Model diagnostics are missing; GradientBoosting is a different estimator | OPTIMISE | WP-14 |

## 7. Temper, PIT and data

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S05-F01 | HIGH | P0 | `delisting_return` is produced but never consumed; the Shumway bias remains | EXTEND | WP-15 |
| S05-F02 | HIGH | P0 | An as-of restatement of an old period overrides a newer period | REPLACE | WP-16 |
| S05-F03 | HIGH | P0 | Provenance and eligibility are label-only; synthetic bytes become `LIVE` | REPLACE | WP-16 |
| S05-F05 | HIGH | P0 | `policy.delisting: DECLARED_ABSENT` cannot build a usable panel | REPLACE | WP-16 |
| S05-F06 | HIGH | P1 | `MISSINGNESS` divides by the global grid, not each listing window | OPTIMISE | WP-16 |
| S05-F07 | HIGH | P0 | Raw `price` and `price_adjusted` are both exposed; Temper accepts raw | OPTIMISE | WP-15 |
| S08-F01 | HIGH | P0 | No delisting or total-return path; a held delisting aborts the run; eligibility peeks at tomorrow's price | EXTEND | WP-15 |
| S05-F04 | MEDIUM | P1 | The fixture taxonomy conflates data age and licence; no `LIVE` path | OPTIMISE | WP-16 |
| S05-F08 | MEDIUM | P1 | `TOTAL_RETURN` labels a split-only price return | OPTIMISE | WP-16 |
| S05-F09 | MEDIUM | P1 | The custody receipt is not bound to the retained inputs | EXTEND | WP-16 |
| S05-F10 | MEDIUM | P2 | Tautological and mislabelled quality gates | OPTIMISE | WP-16 |
| S08-F02 | MEDIUM | P1 | Execution timing is implicit; `RETROSPECTIVE` trades at the same close (Sharpe 10.8 against −2.4 lagged) | EXTEND | WP-15 |
| S08-F03 | MEDIUM | P1 | Constant cost model with undeclared units and 0.5 + 0.5 bp campaign defaults | OPTIMISE | WP-15 |
| S08-F04 | MEDIUM | P1 | Cost-stress runs are exactly derivable and do not gate candidacy (200 of 605 runs wasted) | REPLACE | WP-15 |
| S08-F05 | MEDIUM | P2 | The benchmark is long-only, uncosted and unscaled; no beta attribution | EXTEND | WP-15 |
| S08-F06 | LOW | P2 | Maximum drawdown ignores the starting NAV | OPTIMISE | WP-15 |
| S08-F07 | LOW | P2 | Risk-free, leverage financing and Sharpe basis are inconsistent | OPTIMISE | WP-15 |
| S08-F08 | LOW | P3 | DRIFT normalises weights by pre-cost growth | OPTIMISE | WP-15 |
| S08-F09 | LOW | P3 | Ties are alphabetical; Sharpe is annualised by √time | OPTIMISE | WP-15 |
| S08-F11 | LOW | P2 | Capacity is `UNKNOWN` because no volume input exists | DEFER | WP-15 |

## 8. Selection and confirmation

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S09-F01 | CRITICAL | P0 | Confirmation uses the ledger count and the null approximation, not the selection accounting; the basis is omitted and `status` verifies it | REPLACE | WP-17 |
| S09-F03 | HIGH | P0 | Base Temper candidate discovery uses an order-dependent ledger count (N 6/11/16 against 3) | REPLACE | WP-17 |
| S09-F04 | HIGH | P1 | PBO uses six blocks and 20 splits; a 0.4 PBO is not distinguishable from 0.5 | OPTIMISE | WP-17 |
| S09-F05 | HIGH | P1 | No minimum selection or PBO group size; 2–3 strategies can confirm | EXTEND | WP-17 |
| S09-F06 | HIGH | P1 | Declared-count and tuning sensitivities are recorded but do not gate | OPTIMISE | WP-17 |
| S09-F07 | MEDIUM | P1 | `maximum_pbo` can be 1.0, which disables the gate | OPTIMISE | WP-17 |
| S09-F08 | MEDIUM | P2 | The accounting hash includes static prose and a BLAS-dependent descriptive value | OPTIMISE | WP-17 |
| S09-F10 | MEDIUM | P1 | Confirmation is underpowered at 250 days; the protocol has no MDE | EXTEND | WP-17 |
| S09-F11 | LOW | P2 | `AGENTS.md` states the wrong dispersion source | OPTIMISE | WP-17 |

## 9. Battle

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S10-F01 | CRITICAL | P0 | The bridge trusts a self-declared stage hash and never re-derives the body; a tampered result becomes a frozen state | REPLACE | WP-18 |
| S10-F02 | HIGH | P1 | `Ledger.append` computes `seq` and `previous` before taking the lock; two writers produced two `seq 0` | REPLACE | WP-18 |
| S10-F03 | HIGH | P1 | Family identity omits `strategy_state_hash`; two strategies joined one family | OPTIMISE | WP-18 |
| S10-F05 | HIGH | P1 | `jev_record` infers `CONFIRMED` from an unverified 64-hex hash | REPLACE | WP-18 |
| S10-F06 | HIGH | P1 | A review-only revision resumes accrual after `STOP_ACCRUAL` | OPTIMISE | WP-18 |
| S10-F04 | MEDIUM | P1 | The lifecycle declares two singleton families, not one family | OPTIMISE | WP-18 |
| S10-F07 | MEDIUM | P2 | Maximum drawdown ignores the starting NAV | OPTIMISE | WP-18 |
| S10-F08 | MEDIUM | P2 | The cost basis is undeclared; the formula implies a round trip | OPTIMISE | WP-18 |
| S10-F09 | MEDIUM | P1 | The 23.2% monitoring calibration is not pinned; the test accepts 0.09–0.30 | OPTIMISE | WP-18 |
| S10-F10 | MEDIUM | P1 | `PROSPECTIVE_ALIGNED` does not require a monitoring assessment | OPTIMISE | WP-18 |

## 10. Memory, Jev and graph

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S11-F01 | HIGH | P0 | Campaign memory cannot carry the mechanism, source or blockers it must remember | EXTEND | WP-08 |
| S11-F02 | HIGH | P0 | A confirmed result is recorded as a failure and one association is a closed mechanism | REPLACE | WP-08 |
| S11-F03 | HIGH | P1 | No automatic campaign → Jev → Scout path | EXTEND | WP-11 |
| S11-F04 | MEDIUM | P1 | The consumer guard accepts a changed `mechanism_status` and a false headline | OPTIMISE | WP-11 |
| S11-F05 | MEDIUM | P1 | Three retrieval implementations and incomparable brief hashes | CONSOLIDATE | WP-08 |
| S11-F06 | MEDIUM | P1 | Stored lessons enter the generation prompt as instructions | OPTIMISE | WP-22 |
| S11-F07 | MEDIUM | P2 | Duplicate detection is lexical; a paraphrase defeats it | EXTEND | WP-07 |
| S11-F08 | LOW | P2 | Reconsideration drops the recorded period, source and blocker | OPTIMISE | WP-08 |
| S11-F09 | MEDIUM | P2 | Graph has no live consumer; its operators should not expand | DEFER | WP-08 |

## 11. Orchestration and product

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S12-F03 | HIGH | P1 | Campaign memory is local; the declared root is read-only | EXTEND | WP-08 |
| S12-F04 | HIGH | P1 | Bounded adaptive children cannot execute; the ledger refuses the declaration | EXTEND | WP-01 |
| S12-F06 | MEDIUM | P1 | `max_experiments` can silently truncate the declared list | OPTIMISE | WP-01 |
| S12-F07 | MEDIUM | P1 | `campaign-from-handoff` reports `BUILT` for a refused plan | OPTIMISE | WP-05 |
| S12-F08 | MEDIUM | P2 | `status` reports a failed confirmation as `NOT_RUN` | OPTIMISE | WP-03 |
| S12-F09 | LOW | P2 | `ADAPTIVE_UCB1` uses a stage-pass reward and is the demo default | OPTIMISE | WP-01 |
| S12-F10 | MEDIUM | P1 | No resume; recovery restarts the whole campaign | EXTEND | WP-01 |
| S15-F01 | HIGH | P0 | Objective, Scout, interpretation, memory write and adaptation need Python code | EXTEND | WP-20 |
| S15-F02 | HIGH | P0 | Every stage spec, fold list and rules file is hand-written; no scaffold exists | EXTEND | WP-20 |

## 12. Security

| ID | Sev | P | Finding | Disposition | WP |
| --- | --- | --- | --- | --- | --- |
| S13-F07 | MEDIUM | P1 | Campaign and experiment ids used as path components; `_spec_path` accepts `../` and absolute paths; case collisions | OPTIMISE | WP-21 |
| S13-F08 | HIGH (documentary) / MEDIUM (exploratory) | P1 | Review records and handoff seals are unauthenticated | EXTEND | WP-17 |
| S13-F09 | HIGH | P1 | Unignored local agent config and `AGENTS.md` as a supply chain; a truncated document can hide a rule | OPTIMISE | WP-23 |
| S13-F14 | MEDIUM | P1 | Dependencies are version-pinned but not hash-pinned | OPTIMISE | WP-23 |
| S13-F15 | LOW | P1 | The offline guard is described more strongly than it is | OPTIMISE | WP-23 |
| C3-F02 | HIGH | P1 | `role=None` and an accepted `a-different-model` reply are not recorded | REPLACE | WP-09 |
| C3-F03 | HIGH | P1 | Path traversal and Windows case collisions reach a spec file | OPTIMISE | WP-21 |

## 13. Medium, low and informational findings

These are material but do not decide the first programme. The specialist digests give each one.

- **S01B:** F05–F12 (power text, bootstrap, kappa, rating schema, blinding by id, duplicate card, stale registry, no item time). The evaluation harness is a P1 item even though most blocks are MEDIUM.
- **S02:** F16–F18 (adapter duplication, CLI profile drift, registry provenance). Treat with WP-09.
- **S03:** F03–F09 (no single evidence state, no consumer, duplicated validators, brittle stop freshness, 16 MiB limit, whole-implementation scope hash, positive confirmations). F05 is `REMOVE`; the rest are `DEFER` or `OPTIMISE`.
- **S05:** F11–F13 (unchecked timing attestations and related access checks). `OPTIMISE` or `DEFER`.
- **S04:** F10–F11 (Discovery ledger disconnected, unkeyed handoff). `DEFER`/`EXTEND`.
- **S08:** F06–F11 (drawdown, Sharpe basis, drift normalisation, ties, capacity). `OPTIMISE` or `DEFER`.
- **S09:** F08, F11, F12 (hash prose, wrong dispersion text, sound core). `KEEP` the core.
- **S11:** F04–F10 (guard, retrieval, prompt role, duplicate, reconsideration, graph, sound boundaries).
- **S12:** F06–F10 (truncation, exit code, `NOT_RUN`, UCB1 reward, no resume).
- **S13:** F10, F12, F13 (CI permissions, dependency breadth, unignored files).
- **S15:** F03–F12 (no entry document, 34 entry points, README, live/historical surface, documentation load, inert tier label, owner journey). The usability items are `P1` if the owner must run the pilot without an engineer.

## 14. Official records contradicted by the evidence

The audit does not edit these records. The implementation programme corrects them, with the evidence attached.

| Record | Claim | Evidence |
| --- | --- | --- |
| `READINESS.md` | R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-14, R-16, R-18 are PASS | Section 3 of `READINESS_REASSESSMENT.md`; each has a confirmed counter-example |
| `READINESS.md`, `HANDOVER_OPUS55.md` | Activation needs one authorisation record plus one environment variable | S02-F01–F05; C1. There is no transport, one role cannot serve two, and no model check exists |
| `AGENTS.md` | `provider_transport.py` is the only place a model credential is read or a transport is called | S02-F13; C1. `jev_navigation_integration_v1/workspace.py`, `opportunity_scout/providers.py` and `cli.py` also read credentials |
| `AGENTS.md`, `SCIENTIFIC_COMPLETION_V001.md` | HAC size is 0.07 at 250 periods | S06-F04: 0.096 ± 0.005 with 4,000 draws; the test accepts ≤0.10 |
| `AGENTS.md`, `SCIENTIFIC_COMPLETION_V001.md` | The final deflated Sharpe uses the cross-trial dispersion of the comparable family | True for selection, false for confirmation (S09-F01) |
| `reports/battle_v002/COMPLETION_V001.md` | Cross-strategy contamination is fixed | S10-F03: the family key omits `strategy_state_hash` |
| `reports/battle_v002/COMPLETION_V001.md` | A nominal 5% boundary crosses 23.2% at φ=0.6 | Design-specific; S10 measured 24.7–26.4% for four looks, and the test accepts 0.09–0.30 |
| `INTEGRATION_ACCEPTANCE_2026-12-10.md` and `docs/operational_integration_v001.md` | They disagree on whether a 100-experiment campaign ran | S12 cross-component note; the acceptance record says yes, the doc says no |
| `AGENTS.md` | The Scout handoff is validated against the exact Lab experiment field set | True for field names, false for content: the measurement plan is discarded (S01A-F01) |
| `docs/pilot_10_experiment_v001.md` | Tiers are `HIGH`/`STANDARD`, declared before results | The code enforces `EXPLORATORY_PANEL`/`DOCUMENTARY`/`CONFIRMATORY`; the campaign `review_tier` gates nothing (S04-F06) |

## 15. What the register does not say

It does not say that every finding must be fixed before the pilot. The P0 set does: WP-01, WP-02, WP-03, WP-05, WP-06, WP-08, WP-09, WP-10, WP-13, WP-14, WP-15, WP-16, WP-17, WP-18, WP-19 and WP-20, plus the path and prompt-injection fixes in WP-21 and WP-22. The P1 set must be fixed before the 100-experiment campaign. P2 and P3 can follow.

It does not say that a fixed defect makes a scientific claim true. It makes the claim testable.

# Finding closure register

**Sources:** the frozen audit `reports/final_v1_audit` at `a9422d0`; 143 specialist JSON records and 40 records from the S02, S03 and S05 Markdown reports. **183 original findings.**

A finding is not closed because a work package exists. It is closed only at the status its acceptance evidence supports. `EXTERNALLY_BLOCKED` and `DEFERRED` remain open; no receipt, human record, signature or market claim is invented here.

## Status counts

| Status | Findings |
| --- | ---: |
| `COVERED_BY_WP_TEST` | 87 |
| `DEFERRED` | 2 |
| `DOCUMENTED_LIMITATION` | 1 |
| `EXTERNALLY_BLOCKED` | 4 |
| `IMPLEMENTED_TESTED` | 80 |
| `NO_ACTION_REQUIRED` | 9 |

**Total:** 183

## Per-finding closure

| Finding | Severity | P | Title | V1 WP | Status | Closure basis |
| --- | --- | --- | --- | --- | --- | --- |
| S01A-F01 | CRITICAL | P0 | Measurement plan is discarded before the Lab campaign | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F02 | HIGH | P0 | One authorisation cannot serve generation and criticism | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F03 | HIGH | P0 | A stopped source passes into a READY handoff | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F04 | HIGH | P1 | Stage 2 silently drops mechanisms; rejected list may be empty | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F05 | HIGH | P0 | No external novelty check; why_unusual is discarded | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F06 | HIGH | P0 | Batch does not record the dispatched model or cutoff | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F07 | MEDIUM | P1 | Stage-2 prompt is not bound and the session records the wrong one | WP-05 | `COVERED_BY_WP_TEST` | tests/test_scout_handoff_v2.py |
| S01A-F08 | MEDIUM | P1 | Memory brief is caller-supplied and not provenance-checked | WP-05 | `COVERED_BY_WP_TEST` | tests/test_scout_handoff_v2.py |
| S01A-F09 | HIGH | P1 | Scout handoff cannot express the derived tier or a claim | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01A-F10 | MEDIUM | P1 | Self-critique is the default; refinement runs on soft findings | WP-05 | `COVERED_BY_WP_TEST` | tests/test_scout_handoff_v2.py |
| S01A-F11 | MEDIUM | P1 | Exact-triple fingerprint and lexical clusters miss mechanism duplicates | WP-05 | `COVERED_BY_WP_TEST` | tests/test_scout_handoff_v2.py |
| S01A-F12 | HIGH | P1 | Refinement accepts a cosmetic edit as resolving a HARD finding | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S01B-F01 | HIGH | P0 | Blinded sheet publishes shuffle seed, recovering every arm | WP-07 | `IMPLEMENTED_TESTED` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F02 | HIGH | P0 | Failed arm batches are dropped from scoring | WP-07 | `IMPLEMENTED_TESTED` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F03 | HIGH | P1 | Arms lack model identity; model stack cannot be evaluated | WP-07 | `IMPLEMENTED_TESTED` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F04 | HIGH | P1 | No export/import path for human ratings | WP-07 | `IMPLEMENTED_TESTED` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F05 | MEDIUM | P1 | Power statement inconsistent and optimistic | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F06 | MEDIUM | P1 | Bootstrap anticonservative, no multiplicity, uncomputable declared contrasts | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F07 | MEDIUM | P2 | Kappa per arm, arbitrary rater alignment, degenerate at extremes | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F08 | MEDIUM | P1 | Rating rows accept arbitrary keys; free text can leak arm | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F09 | MEDIUM | P1 | Blinding by id only; style cues not normalised | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F10 | LOW | P2 | Identical card across arms aborts blinding | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F11 | LOW | P1 | Stale declarations and registry model set | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S01B-F12 | MEDIUM | P1 | No item-level time, calibration set or adjudication | WP-07 | `COVERED_BY_WP_TEST` | tests/test_critique_refinement_v2.py; tests/test_evaluation_v2.py |
| S02-F01 | HIGH | P1 | Registry contains a deprecated model marked ACTIVE and omits current ones | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S02-F02 | HIGH | P1 | No vendor transport behind the authorised wrapper; CLI adapters cannot pass the credential check | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S02-F03 | HIGH | P1 | Dispatched model identity is never verified; the audit asserts the authorised model | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S02-F04 | HIGH | P1 | One role per authorisation, but the Scout uses two roles on one provider | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S02-F05 | HIGH | P1 | Ceilings are per object, not per authorisation, and are not thread-safe | WP-10 | `IMPLEMENTED_TESTED` | tests/test_provider_budget_v2.py |
| S02-F06 | MEDIUM | P1 | Worst-case reservation uses the model maximum, no output cap is sent, no reasoning setting exists | WP-10 | `COVERED_BY_WP_TEST` | tests/test_provider_budget_v2.py |
| S02-F07 | MEDIUM | P1 | Retries are billed attempts but reserved once | WP-10 | `COVERED_BY_WP_TEST` | tests/test_provider_budget_v2.py |
| S02-F08 | MEDIUM | P1 | A billed call whose reply is not valid JSON leaves no audit record | WP-10 | `COVERED_BY_WP_TEST` | tests/test_provider_budget_v2.py |
| S02-F09 | MEDIUM | P1 | Price freshness check is vacuous | WP-09 | `COVERED_BY_WP_TEST` | tests/test_provider_registry_v2.py |
| S02-F10 | MEDIUM | P1 | Credential variable name unrestricted; credential reaches an arbitrary callable | WP-09 | `COVERED_BY_WP_TEST` | tests/test_provider_registry_v2.py |
| S02-F11 | MEDIUM | P1 | Subscription CLI adapters conflict with vendor guidance and have unknowable billing | WP-12 | `EXTERNALLY_BLOCKED` | subscription CLI billing is owner/vendor external |
| S02-F12 | HIGH | P1 | Jev has no complete live path; two disconnected designs exist | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S02-F13 | MEDIUM | P1 | "Only place a credential is read" is false repository-wide; three adapter families duplicate controls | WP-12 | `EXTERNALLY_BLOCKED` | credential-reader consolidation; live path external |
| S02-F14 | MEDIUM | P1 | No native structured output or schema validation at the provider boundary | WP-09 | `COVERED_BY_WP_TEST` | tests/test_provider_registry_v2.py |
| S02-F15 | LOW | P1 | Replay wildcard and weak binding | WP-10 | `COVERED_BY_WP_TEST` | tests/test_provider_budget_v2.py |
| S02-F16 | MEDIUM | P1 | Gemini adapter pinned to a deprecated model with a bounded thinking exposure | WP-09 | `EXTERNALLY_BLOCKED` | Gemini Argon deprecation smoke after 2026-12-15 needs owner credentials |
| S02-F17 | INFO | P1 | Positive: the Gemini and Codex adapters fail closed on identity and usage | WP-09 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S02-F18 | INFO | P1 | Positive: reservation never released; one-attempt-per-request discipline in the historical runners | WP-10 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S03-F01 | UNKNOWN | P1 | Scout catalogue `access` is self-declared and the stop guard is a string match | WP-06 | `IMPLEMENTED_TESTED` | tests/test_measurement_plan_v2.py |
| S03-F02 | UNKNOWN | P1 | Retrieval User-Agent carries no contact, contrary to SEC fair access | WP-23 | `IMPLEMENTED_TESTED` | tests/test_supply_chain.py |
| S03-F03 | UNKNOWN | P1 | No single evidence-state record; V001 Quarry accepts self-consistent forged supply | WP-06 | `IMPLEMENTED_TESTED` | tests/test_measurement_plan_v2.py |
| S03-F04 | UNKNOWN | P1 | Document path and stop records have no consumer; stops are not memory | WP-06 | `IMPLEMENTED_TESTED` | tests/test_measurement_plan_v2.py |
| S03-F05 | UNKNOWN | P1 | `source_search_v1` and duplicated validators remain | WP-23 | `IMPLEMENTED_TESTED` | tests/test_supply_chain.py |
| S03-F06 | UNKNOWN | P1 | Stop freshness is brittle; unrelated stops invalidate, prose stops are invisible | WP-06 | `IMPLEMENTED_TESTED` | tests/test_measurement_plan_v2.py |
| S03-F07 | UNKNOWN | P1 | 16 MiB and per-URL limits cannot fetch EDGAR bulk or large per-company JSON | WP-06 | `IMPLEMENTED_TESTED` | tests/test_measurement_plan_v2.py |
| S03-F08 | UNKNOWN | P1 | Owner scope is bound to the whole implementation hash | WP-06 | `IMPLEMENTED_TESTED` | tests/test_measurement_plan_v2.py |
| S03-F09 | UNKNOWN | P1 | Positive confirmations | WP-06 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S04-F01 | HIGH | P0 | Bound handoff is a gate, not a binding; handoff is optional | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S04-F02 | HIGH | P0 | M requirements accepted from SOFTWARE reviewer records | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S04-F03 | HIGH | P0 | Tier derived from a self-declared claim type | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S04-F04 | HIGH | P0 | Claim hash does not travel; measurement not bound to specs | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S04-F05 | MEDIUM | P1 | Review records lack integrity rules | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S04-F06 | MEDIUM | P1 | Three tier vocabularies; HIGH/STANDARD inert and documented as routing | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S04-F07 | MEDIUM | P1 | Claim burdens do not protect; falsifier and MDE missing | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S04-F08 | MEDIUM | P1 | PANEL_MEASUREMENT_SCREEN computes nothing | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S04-F09 | MEDIUM | P2 | No route from signed confirmatory packet to executed study | WP-17 | `IMPLEMENTED_TESTED` | tests/test_level_a_execution.py consumes a signed synthetic packet |
| S04-F10 | MEDIUM | P2 | Discovery Lab does not feed the lifecycle | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S04-F11 | LOW | P2 | Handoff seal and review records are unkeyed attestations | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S04-F12 | INFO | P3 | Handoff verification and confirmatory refusal are sound | WP-05 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S05-F01 | HIGH | P1 | delisting return is never consumed | WP-15 | `IMPLEMENTED_TESTED` | tests/test_temper_v2.py; handoff terminal-return test |
| S05-F02 | HIGH | P1 | restated older period overrides a newer period | WP-16 | `IMPLEMENTED_TESTED` | tests/test_pit_provenance_v2.py |
| S05-F03 | HIGH | P1 | provenance and eligibility are label-only | WP-16 | `IMPLEMENTED_TESTED` | tests/test_pit_provenance_v2.py |
| S05-F04 | MEDIUM | P1 | fixture taxonomy conflates data age and licence; no LIVE path | WP-16 | `EXTERNALLY_BLOCKED` | no licensed LIVE dataset; fixture taxonomy is tested |
| S05-F05 | HIGH | P1 | `DECLARED_ABSENT` cannot build a usable panel | WP-16 | `IMPLEMENTED_TESTED` | tests/test_pit_provenance_v2.py |
| S05-F06 | HIGH | P1 | MISSINGNESS gate measured against the global date grid | WP-16 | `IMPLEMENTED_TESTED` | tests/test_pit_provenance_v2.py |
| S05-F07 | HIGH | P1 | raw `price` and `price_adjusted` both exposed; Temper accepts raw | WP-16 | `IMPLEMENTED_TESTED` | tests/test_pit_provenance_v2.py |
| S05-F08 | MEDIUM | P1 | label "TOTAL_RETURN" over a split-only price return | WP-16 | `COVERED_BY_WP_TEST` | tests/test_pit_provenance_v2.py |
| S05-F09 | MEDIUM | P1 | custody receipt not bound to the retained inputs | WP-16 | `COVERED_BY_WP_TEST` | tests/test_pit_provenance_v2.py |
| S05-F10 | MEDIUM | P1 | tautological and mislabelled gates | WP-16 | `COVERED_BY_WP_TEST` | tests/test_pit_provenance_v2.py |
| S05-F11 | MEDIUM | P1 | timing declarations are unchecked attestations | WP-16 | `COVERED_BY_WP_TEST` | tests/test_pit_provenance_v2.py |
| S05-F12 | MEDIUM | P1 | identifier history and delisting data model are thin | WP-16 | `COVERED_BY_WP_TEST` | tests/test_pit_provenance_v2.py |
| S05-F13 | INFO | P1 | positives | WP-16 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S06-F01 | HIGH | P0 | Shipped HAC rank-IC test is anti-conservative at short and moderate lengths | WP-13 | `IMPLEMENTED_TESTED` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F02 | HIGH | P0 | The 24-period floor is the worst-calibrated point | WP-13 | `IMPLEMENTED_TESTED` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F03 | HIGH | P0 | Block-bootstrap p-value is uncalibrated and not a null test | WP-13 | `IMPLEMENTED_TESTED` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F04 | MEDIUM | P1 | Recorded 0.07 size at 250 periods is not reproducible | WP-13 | `COVERED_BY_WP_TEST` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F05 | HIGH | P0 | Whetstone inference is optional; direct runs can use iid t | WP-13 | `IMPLEMENTED_TESTED` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F06 | HIGH | P0 | PANEL is pooled OLS with a panel label | WP-13 | `IMPLEMENTED_TESTED` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F07 | HIGH | P0 | Clustered inference uses n-k df and admits two clusters | WP-13 | `IMPLEMENTED_TESTED` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F08 | MEDIUM | P1 | Power uses row counts; NOT_SUPPORTED can be underpowered | WP-13 | `COVERED_BY_WP_TEST` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S06-F09 | HIGH | P0 | A calibrated 60-period test cannot detect plausible ICs | WP-13 | `DOCUMENTED_LIMITATION` | power at plausible IC is reported as MDE; no absence claim |
| S06-F10 | MEDIUM | P1 | Free bandwidth, BH and placebo choices; dependence-ignoring profiles | WP-13 | `COVERED_BY_WP_TEST` | tests/test_inference_v2.py; tests/test_whetstone_v2.py |
| S07-F01 | HIGH | P0 | ENFORCED collapses each test window to its first dates | WP-14 | `IMPLEMENTED_TESTED` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F02 | HIGH | P0 | Purge uses calendar days and ignores target_realised_at | WP-14 | `IMPLEMENTED_TESTED` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F03 | HIGH | P1 | Negative minimum_skill still labels incremental skill supported | WP-14 | `IMPLEMENTED_TESTED` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F04 | HIGH | P1 | Target horizon and portfolio holding period are never aligned | WP-14 | `IMPLEMENTED_TESTED` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F05 | MEDIUM | P2 | Top-bottom spread breaks prediction ties using the target | WP-14 | `COVERED_BY_WP_TEST` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F06 | MEDIUM | P2 | No per-date cross-sectional transform; pooled scaler mixes time and cross-section | WP-14 | `COVERED_BY_WP_TEST` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F07 | MEDIUM | P1 | Baseline suite and economic effect floor are too weak | WP-14 | `COVERED_BY_WP_TEST` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F08 | MEDIUM | P1 | No regression test covers the point-in-time, purge, tie or label failures | WP-14 | `COVERED_BY_WP_TEST` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F09 | MEDIUM | P2 | Period floor and stated calibration do not match the code | WP-14 | `COVERED_BY_WP_TEST` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S07-F10 | LOW | P2 | Model fit diagnostics missing and GradientBoosting is a different estimator | WP-14 | `COVERED_BY_WP_TEST` | tests/test_whetstone_v2.py; V002 is the scaffold/demo default |
| S08-F01 | HIGH | P0 | No delisting or total-return path: held delisting aborts run; eligibility peeks at next price | WP-15 | `IMPLEMENTED_TESTED` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F02 | MEDIUM | P1 | Execution timing is implicit; RETROSPECTIVE mode trades the signal at the same close | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F03 | MEDIUM | P1 | Constant cost model with undeclared units and very low campaign defaults | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F04 | MEDIUM | P1 | Cost-stress stage runs are exactly derivable and do not gate candidacy | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F05 | MEDIUM | P2 | Benchmark is long-only, uncosted and unscaled; no beta or factor attribution | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F06 | LOW | P2 | Maximum drawdown ignores the starting NAV | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F07 | LOW | P2 | Risk-free, leverage financing and Sharpe basis are inconsistent | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F08 | LOW | P3 | DRIFT normalises weights by pre-cost growth; small, documented-worthy deviation | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F09 | LOW | P3 | Ties broken alphabetically; Sharpe annualised by square root of time | WP-15 | `COVERED_BY_WP_TEST` | tests/test_temper_v2.py; handoff terminal-return test |
| S08-F10 | INFO | P1 | Independent reference reproduces the engine; no such test exists | WP-15 | `NO_ACTION_REQUIRED` | positive control or informational record; preserved |
| S08-F11 | LOW | P2 | Capacity is UNKNOWN because no volume input exists | WP-15 | `DEFERRED` | capacity needs volume/borrow input; UNKNOWN is declared |
| S09-F01 | CRITICAL | P0 | Confirmation uses ledger count and null approximation, not selection accounting | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S09-F02 | CRITICAL | P0 | No programme registry; selection and confirmation panels can be reused | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S09-F03 | HIGH | P0 | Base Temper candidate discovery uses an order-dependent ledger count | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S09-F04 | HIGH | P1 | PBO uses six blocks and a permissive 0.5 gate | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S09-F05 | HIGH | P1 | No minimum selection or PBO group size; 2-3 strategies can confirm | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S09-F06 | HIGH | P1 | Declared-count and tuning sensitivities are recorded but not gating | WP-17 | `IMPLEMENTED_TESTED` | tests/test_selection_v3.py |
| S09-F07 | MEDIUM | P1 | maximum_pbo can be 1.0, which disables the gate | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S09-F08 | MEDIUM | P2 | Accounting hash includes static prose and a BLAS-dependent descriptive value | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S09-F09 | MEDIUM | P1 | status does not re-derive the PBO matrix from the verified base results | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S09-F10 | MEDIUM | P1 | Confirmation is underpowered at 250 days; protocol has no MDE | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S09-F11 | LOW | P2 | AGENTS.md states the wrong dispersion source | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S09-F12 | INFO | P3 | Sound core: DSR, CSCV, ledger and status re-derivation must be preserved | WP-17 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S10-F01 | CRITICAL | P0 | Bridge trusts self-declared stage hashes; tampered result becomes a state | WP-18 | `IMPLEMENTED_TESTED` | tests/test_battle_integrity_v3.py |
| S10-F02 | HIGH | P1 | Ledger append computes seq and previous before taking the lock | WP-18 | `IMPLEMENTED_TESTED` | tests/test_battle_integrity_v3.py |
| S10-F03 | HIGH | P1 | Family identity omits the strategy state and mixes strategies | WP-18 | `IMPLEMENTED_TESTED` | tests/test_battle_integrity_v3.py |
| S10-F04 | MEDIUM | P1 | Lifecycle declares two singleton families, not one declared family | WP-18 | `COVERED_BY_WP_TEST` | tests/test_battle_integrity_v3.py |
| S10-F05 | HIGH | P1 | Jev record infers CONFIRMED from an unverified 64-hex hash | WP-18 | `IMPLEMENTED_TESTED` | tests/test_battle_integrity_v3.py |
| S10-F06 | HIGH | P1 | A review-only revision resumes accrual after STOP_ACCRUAL | WP-18 | `IMPLEMENTED_TESTED` | tests/test_battle_integrity_v3.py |
| S10-F07 | MEDIUM | P2 | Maximum drawdown ignores the starting net asset value | WP-18 | `COVERED_BY_WP_TEST` | tests/test_battle_integrity_v3.py |
| S10-F08 | MEDIUM | P2 | Cost basis is undeclared; the formula implies a round-trip rate | WP-18 | `COVERED_BY_WP_TEST` | tests/test_battle_integrity_v3.py |
| S10-F09 | MEDIUM | P1 | The 23.2% monitoring calibration is not pinned; the test accepts 0.09 to 0.30 | WP-18 | `COVERED_BY_WP_TEST` | tests/test_battle_integrity_v3.py |
| S10-F10 | MEDIUM | P1 | PROSPECTIVE_ALIGNED does not require a monitoring assessment | WP-18 | `COVERED_BY_WP_TEST` | tests/test_battle_integrity_v3.py |
| S11-F01 | HIGH | P0 | Campaign memory cannot carry the mechanism it must remember | WP-08 | `IMPLEMENTED_TESTED` | tests/test_memory_record_v2.py |
| S11-F02 | HIGH | P0 | Confirmed results are failures and one association is closed | WP-08 | `IMPLEMENTED_TESTED` | tests/test_memory_record_v2.py |
| S11-F03 | HIGH | P1 | No automatic campaign to Jev to Scout path | WP-11 | `IMPLEMENTED_TESTED` | tests/test_jev_live_v1.py; fixture/replay only |
| S11-F04 | MEDIUM | P1 | Consumer guard accepts changed mechanism status and false headline | WP-11 | `COVERED_BY_WP_TEST` | tests/test_jev_live_v1.py; fixture/replay only |
| S11-F05 | MEDIUM | P1 | Three retrieval implementations and incomparable brief hashes | WP-08 | `COVERED_BY_WP_TEST` | tests/test_memory_record_v2.py |
| S11-F06 | MEDIUM | P1 | Stored lessons enter the generation prompt as instructions | WP-22 | `COVERED_BY_WP_TEST` | tests/test_injection_disclosure.py |
| S11-F07 | MEDIUM | P2 | Duplicate detection is lexical and a paraphrase defeats it | WP-08 | `COVERED_BY_WP_TEST` | tests/test_memory_record_v2.py |
| S11-F08 | LOW | P2 | Reconsideration drops recorded periods, source and blocker | WP-08 | `COVERED_BY_WP_TEST` | tests/test_memory_record_v2.py |
| S11-F09 | MEDIUM | P2 | Graph has no live consumer and its operators should not expand | WP-08 | `DEFERRED` | graph has no live consumer in V1 |
| S11-F10 | INFO | P3 | Deterministic boundaries are sound and must be preserved | WP-08 | `NO_ACTION_REQUIRED` | positive control; preserved |
| S12-F01 | HIGH | P0 | Scout handoff is not bound into the campaign plan | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S12-F02 | HIGH | P0 | No card-to-spec compiler; spec names are silently substituted | WP-05 | `IMPLEMENTED_TESTED` | tests/test_scout_handoff_v2.py |
| S12-F03 | HIGH | P1 | Campaign memory is local; declared root is read-only | WP-08 | `IMPLEMENTED_TESTED` | tests/test_memory_record_v2.py |
| S12-F04 | HIGH | P1 | Bounded adaptive children cannot be executed | WP-01 | `IMPLEMENTED_TESTED` | tests/test_programme_v1.py |
| S12-F05 | HIGH | P0 | status does not verify source bindings after a run | WP-03 | `IMPLEMENTED_TESTED` | tests/test_status_rederivation_v1.py |
| S12-F06 | MEDIUM | P1 | max_experiments can silently truncate the declared list | WP-01 | `COVERED_BY_WP_TEST` | tests/test_programme_v1.py |
| S12-F07 | MEDIUM | P1 | campaign-from-handoff reports BUILT for a refused plan | WP-05 | `COVERED_BY_WP_TEST` | tests/test_scout_handoff_v2.py |
| S12-F08 | MEDIUM | P2 | status reports a failed confirmation as NOT_RUN | WP-03 | `COVERED_BY_WP_TEST` | tests/test_status_rederivation_v1.py |
| S12-F09 | LOW | P2 | ADAPTIVE_UCB1 uses a stage-pass reward and is the demo default | WP-01 | `COVERED_BY_WP_TEST` | tests/test_programme_v1.py |
| S12-F10 | MEDIUM | P1 | No resume; recovery restarts the whole campaign | WP-01 | `COVERED_BY_WP_TEST` | tests/test_programme_v1.py |
| S13-F01 | CRITICAL | P0 | Unkeyed hash chains; a writer can rewrite and re-hash a result | WP-02 | `IMPLEMENTED_TESTED` | Ed25519 anchor; conductor seals every run |
| S13-F02 | CRITICAL | P0 | No cross-campaign run registry; selective reporting and confirmation reuse | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S13-F03 | HIGH | P0 | Retry loop reserves one call but can dispatch three | WP-10 | `IMPLEMENTED_TESTED` | tests/test_provider_budget_v2.py |
| S13-F04 | HIGH | P1 | Caller transport and unchecked model; role can be omitted | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S13-F05 | HIGH | P1 | Any environment variable can be named as provider credential | WP-09 | `IMPLEMENTED_TESTED` | tests/test_provider_registry_v2.py |
| S13-F06 | HIGH | P1 | No data-classification or disclosure gate in generic provider | WP-22 | `IMPLEMENTED_TESTED` | tests/test_injection_disclosure.py |
| S13-F07 | HIGH | P1 | Unvalidated campaign ids used as path components | WP-21 | `IMPLEMENTED_TESTED` | tests/test_paths_v2.py |
| S13-F08 | HIGH | P1 | Review records and handoff seals are unauthenticated | WP-17 | `IMPLEMENTED_TESTED` | signed Level A fixture; real human approval remains external |
| S13-F09 | MEDIUM | P1 | Local agent config unignored; instructions are an auto-loaded supply chain | WP-23 | `COVERED_BY_WP_TEST` | tests/test_supply_chain.py |
| S13-F10 | MEDIUM | P2 | Replay accepts a row with no request hash for any prompt | WP-17 | `COVERED_BY_WP_TEST` | tests/test_selection_v3.py |
| S13-F11 | MEDIUM | P2 | write_once is not crash-atomic; partial file blocks correct write | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S13-F12 | MEDIUM | P2 | Infinite money ceiling accepted | WP-21 | `COVERED_BY_WP_TEST` | tests/test_paths_v2.py |
| S13-F13 | LOW | P3 | docs_index follows symlinks into local files | WP-21 | `COVERED_BY_WP_TEST` | tests/test_paths_v2.py |
| S13-F14 | MEDIUM | P2 | Dependencies version-pinned but not hash-pinned; nexustrade in offline path | WP-23 | `COVERED_BY_WP_TEST` | tests/test_supply_chain.py |
| S13-F15 | LOW | P3 | Offline guard described more strongly than it enforces | WP-23 | `COVERED_BY_WP_TEST` | tests/test_supply_chain.py |
| S14-F01 | HIGH | P0 | reproduce skips V003 campaigns; tampered result reports REPRODUCED | WP-19 | `IMPLEMENTED_TESTED` | tests/test_repro_v2.py |
| S14-F02 | HIGH | P1 | R-13 demands impossible byte equality; no campaign clean-checkout test | WP-19 | `IMPLEMENTED_TESTED` | tests/test_repro_v2.py |
| S14-F03 | HIGH | P1 | Recovery can hide an abandoned attempt; no plan-use registry | WP-19 | `IMPLEMENTED_TESTED` | tests/test_repro_v2.py |
| S14-F04 | MEDIUM | P1 | BINDINGS_ONLY matches without resolving the binding target | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S14-F05 | MEDIUM | P2 | Global volatile key 'at' can hide an evidence time | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S14-F06 | MEDIUM | P1 | reproduce-demo exits 0 when independent replay fails | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S14-F07 | MEDIUM | P1 | Calibration test tolerance is looser than the published claim | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S14-F08 | LOW | P2 | Guarded shard children inherit the full environment | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S14-F09 | LOW | P2 | Recovery changes-nothing test hashes only top-level files | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S14-F10 | LOW | P2 | Shard driver not CI-exercised; two partition implementations | WP-19 | `COVERED_BY_WP_TEST` | tests/test_repro_v2.py |
| S15-F01 | HIGH | P0 | Objective, Scout, interpretation, memory write and adaptation need Python code | WP-20 | `IMPLEMENTED_TESTED` | tests/test_owner_journey_v1.py |
| S15-F02 | HIGH | P0 | Every stage spec, fold list and rules file is hand-written; no scaffold exists | WP-20 | `IMPLEMENTED_TESTED` | tests/test_owner_journey_v1.py |
| S15-F03 | MEDIUM | P1 | No single entry document; README omits lab_v1; 34 entry points and 96 top-level modules | WP-20 | `COVERED_BY_WP_TEST` | tests/test_owner_journey_v1.py |
| S15-F04 | MEDIUM | P1 | AGENTS.md is 144 KB and 85 sections; about 71% is historical campaign state | WP-20 | `COVERED_BY_WP_TEST` | tests/test_owner_journey_v1.py |
| S15-F05 | MEDIUM | P1 | Run index lacks progress, budget use, failure triage, cost and a brief view | WP-20 | `COVERED_BY_WP_TEST` | tests/test_owner_journey_v1.py |
| S15-F06 | MEDIUM | P1 | Campaign review_tier (STANDARD/HIGH) is an inert label colliding with the real tier names | WP-20 | `COVERED_BY_WP_TEST` | tests/test_owner_journey_v1.py |
| S15-F07 | MEDIUM | P1 | Packaging: no pyproject, lock, licence or tag; one requirements file pulls a vendor SDK | WP-20 | `COVERED_BY_WP_TEST` | tests/test_owner_journey_v1.py |
| S15-F08 | LOW | P3 | Package coupling: lab_v1 and intelligence_v1 depend on each other | WP-20 | `COVERED_BY_WP_TEST` | tests/test_owner_journey_v1.py |
| S15-F09 | INFO | P3 | Working positives: 10-experiment campaign, verify, index and doctor run offline in seconds | WP-20 | `NO_ACTION_REQUIRED` | positive control or informational record; preserved |

## Additional Phase Zero requirements

| ID | Requirement | Status | Scope | Evidence |
| --- | --- | --- | --- | --- |
| PZ-01 | A failed parent compiles and executes a child | `IMPLEMENTED_TESTED` | MODEL dimension only; MEASUREMENT and COST refused | tests/test_adaptive_v1.py |
| PZ-02 | Confirmation identity is content-based and permanent | `IMPLEMENTED_TESTED` | content hash, one-use exposure | tests/test_programme_v1.py |
| PZ-03 | Verified resume does not repeat completed work | `IMPLEMENTED_TESTED` | 10 and 100 experiment demonstrations | tools/interrupted_recovery.py; tests/test_programme_v1.py |
| PZ-04 | Evaluation protocol is statistically defensible | `IMPLEMENTED_TESTED` | synthetic; no real-data calibration | tests/test_evaluation_v2.py |
| PZ-05 | Error control has a defined family and valid inputs | `IMPLEMENTED_TESTED` | synthetic family | tests/test_claim_grade_v1.py |
| PZ-06 | Authorised literature and evidence discovery pathway | `IMPLEMENTED_TESTED` | offline synthetic lane; live acquisition external | tests/test_discovery_lab.py; tests/test_measurement_plan_v2.py |
| PZ-07 | Level A packet is consumable by a real execution path | `IMPLEMENTED_TESTED` | signed synthetic packet; real approval external | tests/test_level_a_execution.py |

## Independent C3 challenge findings

These eight findings were raised by the independent C3 challenge, not by the original 183-finding audit. They are listed separately and do not change the original total.

| Finding | Severity | Title | Status | Closure basis |
| --- | --- | --- | --- | --- |
| C3-F01 | HIGH | status verifies ledger count, not ledger outcomes | `IMPLEMENTED_TESTED` | status re-derives every ledger outcome from its hashed result |
| C3-F02 | MEDIUM | Windows case-insensitive experiment id collision | `IMPLEMENTED_TESTED` | casefold uniqueness and the declared-id allowlist are enforced |
| C3-F03 | HIGH | Spec and dataset paths can escape the campaign base | `IMPLEMENTED_TESTED` | relative-only spec and dataset paths; escape is refused |
| C3-F04 | MEDIUM | write_once and read_json do not enforce the link policy | `COVERED_BY_WP_TEST` | atomic create-once and link-refusing path checks; junction test is public |
| C3-F05 | MEDIUM | A fingerprint-keyed registry is evadable | `DEFERRED` | owner-assigned programme/hypothesis registry is not part of V1 |
| C3-F06 | HIGH | A writer-held anchor key proves nothing | `EXTERNALLY_BLOCKED` | an owner-held signing key outside the checkout is required |
| C3-F07 | HIGH | AGENTS.md is silently truncated by the loader | `IMPLEMENTED_TESTED` | AGENTS.md split to a short current rulebook with dated history |
| C3-F08 | MEDIUM | Memory text enters Scout prompts as instructions | `IMPLEMENTED_TESTED` | memory and retrieved text are rendered as data; injection test exists |

## Open external items

- An owner-held anchor key outside the checkout (C3-F06); without it the run is `UNANCHORED` and not authentic.
- Three live provider smoke receipts: owner credentials and spend approval (WP-12).
- A real signed Level A packet and a real human M review (PZ-07; synthetic key is not approval).
- A licensed LIVE panel and a real market forward record (WP-16, WP-18).
- Subscription CLI billing and post-deprecation Gemini smoke (S02-F11, S02-F13, S02-F16).
- Capacity inputs (volume and borrow) remain `UNKNOWN` (S08-F11).
- A live consumer for the memory graph (S11-F09).

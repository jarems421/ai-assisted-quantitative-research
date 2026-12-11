# Record corrections

**Date:** 2026-12-11. **Scope:** the official records that `FINDINGS_REGISTER.md`
section 14 says the evidence contradicts. History is not rewritten. Each row
adds a dated correction and the evidence that supports it.

| Record | Old claim | Dated correction | Evidence |
| --- | --- | --- | --- |
| `reports/implementation_v001/READINESS.md` | R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-14, R-16, R-18 are PASS | 2026-12-11: the 2026-12-10 reassessment is authoritative. The path did not produce the claimed property at commit `a9422d0`. After WP-24 the synthetic paths are reassessed in `WP24_ACCEPTANCE.md`; R-09, R-13 and R-15 stay PARTIAL and R-03 stays EXTERNALLY BLOCKED. | `reports/final_v1_audit/READINESS_REASSESSMENT.md`; `WP24_ACCEPTANCE.md` |
| `READINESS.md`, `HANDOVER_OPUS55.md` | Activation needs one authorisation record and one environment variable | 2026-12-11: activation also needs a route per role, a declared output cap, a ledger path, a provider-side hard limit and owner spend approval. The code path is implemented; the receipts are external. | `docs/provider_activation_v001.md`; `tests/test_provider_smoke_fixture.py` |
| `AGENTS.md` | `provider_transport.py` is the only place a model credential is read or a transport is called | 2026-12-11: this is false repo-wide. The V002 layer names credential variables and does not read them until a live transport is authorised; historical CLI and Scout paths still exist. | `SECURITY_AUDIT.md` S02-F13; `provider_registry_v2.py` |
| `AGENTS.md`, `SCIENTIFIC_COMPLETION_V001.md` | HAC size is 0.07 at 250 periods | 2026-12-11: the recorded value is not reproducible. 4,000 draws give about 0.096 ± 0.005. The corrected EWC test is the V002 path; the V001 HAC result stays frozen and mis-calibrated. | `tests/test_inference_v2.py`; `reports/v1_implementation_final/WP13_INFERENCE_V2.md` |
| `AGENTS.md`, `SCIENTIFIC_COMPLETION_V001.md` | The final deflated Sharpe uses the cross-trial dispersion of the comparable family | 2026-12-11: true for selection after WP-17, false for confirmation before it. The candidate and the confirmation now read the same `SELECTION_ACCOUNTING_V002` record. | `tests/test_selection_v3.py` |
| `reports/battle_v002/COMPLETION_V001.md` | Cross-strategy contamination is fixed | 2026-12-11: the family key omitted `strategy_state_hash`. It is now included and a mixed family is refused. | `tests/test_battle_integrity_v3.py` |
| `reports/battle_v002/COMPLETION_V001.md` | A nominal 5% boundary crosses 23.2% at φ=0.6 | 2026-12-11: the 23.2% figure is not pinned. Monitoring is descriptive for V1: it reports autocorrelation, Ljung–Box p and the sd ratio; a boundary crossing is `ALERT`, never significance. | `tests/test_battle_integrity_v3.py` |
| `INTEGRATION_ACCEPTANCE_2026-12-10.md`, `docs/operational_integration_v001.md` | They disagree on whether a 100-experiment campaign ran | 2026-12-11: the earlier records keep their text. The current mechanical rehearsal is `tools/acceptance_rehearsal.py`; only the counts it prints are evidence. | `WP24_ACCEPTANCE.md` |
| `AGENTS.md` | The Scout handoff is validated against the exact Lab experiment field set | 2026-12-11: true for field names, false for content before WP-05. The V002 handoff now binds the claim, mechanism, measurement plan and three spec hashes. | `tests/test_scout_handoff_v2.py` |
| `docs/pilot_10_experiment_v001.md` | Tiers are `HIGH`/`STANDARD`, declared before results | 2026-12-11: the code uses `EXPLORATORY_PANEL`, `DOCUMENTARY` and `CONFIRMATORY`; `HIGH`/`STANDARD` remain readable for V002. The campaign tier is derived from the handoff; an M record needs a named human reviewer. | `tests/test_selection_v3.py`; `tests/test_review_tiers_v1.py` |

## End-review corrections (2026-12-11)

The final independent review reproduced eight defects. All eight are fixed.
Each fix has a regression test where the defect is reachable.

| # | Defect | Fix | Test |
| --- | --- | --- | --- |
| 1 | `campaign._policy` refused a V002 baseline suite | Accepts `metrics.baselines` with `TRAIN_MEAN` and records it | `test_whetstone_v2.CampaignPolicyTests` |
| 2 | `campaign.status` refused a V002 summary | Accepts V002 and V003; V002 keeps its historical checks | Schema-gate and procedure-field test; no full V002 fixture |
| 3 | V003 `status` rejected `EXPLORATORY_PANEL` | Tier set follows the summary schema; driver and consumer keep the tier | `test_contracts_v003`; integrated V003 campaign |
| 4 | Jev V002 dropped unknown reply fields | Unknown fields are refused | `test_jev_live_v1.JevLiveTests.test_an_unknown_reply_field_is_refused` |
| 5 | Programme error control always used `m=1` | Reads prior programme confirmations and records the scope | Function test only; the driver path has no two-confirmation fixture |
| 6 | Four new schemas were unregistered | Registered; the scan covers the new modules | `test_contracts_v003.SchemaTests.test_new_modules_register_every_schema` |
| 7 | A refused V001 build left `campaign.json` | The refused manifest is removed; the binding stays | V002 build test covers the cleanup; V001 path has no dedicated fixture |
| 8 | One acceptance paragraph said 125 tests | Corrected to the suite count | `WP24_ACCEPTANCE.md` |
| 9 | `LAB_CONFIRMATION_V003` refused its own written status and `error_control` | Schema accepts the written enum and fields | `test_contracts_v003` |
| 10 | A programme load failure restored `m=1` | Refuses the confirmation; a corrupt prior record is not skipped | Code path; no corrupt-programme fixture |

## Final engineering V1 corrections (2026-12-11)

| # | Earlier record | Dated correction | Evidence |
| --- | --- | --- | --- |
| 11 | WP-02 used HMAC-SHA256 and said the conductor did not seal an anchor | 2026-12-11: the anchor uses RFC 8032 Ed25519 (`lab_v1/ed25519.py`), the trust fingerprint is SHA-256 of the derived public key, the conductor seals one anchor beside every run, and `campaign.status` verifies it. HMAC is removed. | `tests/test_run_anchor_v1.py`; `tests/test_integration_acceptance_v1.py`; `WP02_RUN_ANCHOR.md` |
| 12 | `init` scaffolded V001 Whetstone and Temper defaults | 2026-12-11: the scaffold, demo and handoff default to `WHETSTONE_EVALUATION_SPEC_V002`, EWC, a baseline suite, total-return Temper fields, terminal return and execution timing. V001 specs remain readable. | `tests/test_lab_v1.py`; `tests/test_integration_acceptance_v1.py` |
| 13 | The integration fixture did not exercise a held-asset terminal return | 2026-12-11: `test_handoff_keeps_a_held_asset_terminal_return` builds the handoff and holds a delisting name through its declared `-0.35` terminal return. | `tests/test_temper_v2.py` |
| 14 | Resume was demonstrated at three experiments only | 2026-12-11: genuine host interruption and programme resume at 10 and 100 experiments. No completed work repeated; every remaining experiment ran once; the resumed anchor verifies. | `tools/interrupted_recovery.py`; `recovery_10.json`; `recovery_100.json` |
| 15 | Clean-checkout 10-experiment acceptance was not run | 2026-12-11: copy mode returns `MATCH` for plan, dataset, summary and stage results, with replay `REPRODUCED`; git mode is run on the exact final commit. | `tools/clean_checkout_acceptance.py` |
| 16 | Level A packet binding had no execution consumer | 2026-12-11: `study_readiness_v1/execution.py` verifies a signed synthetic packet, evaluates the declared construction and writes a descriptive result that authorises nothing. A real human signature stays external. | `tests/test_level_a_execution.py` |
| 17 | Both CI workflows failed with a YAML syntax error | 2026-12-11: the unquoted `--only-binary=:all:` argument is quoted in both files, and both workflows trigger on this branch so the exact commit is tested on Ubuntu and Windows. | `.github/workflows/*.yml`; CI run on the pushed commit |
| 18 | Closure was stated by work package, not by original finding | 2026-12-11: `FINDING_CLOSURE_REGISTER.md` contains all 183 original findings and PZ-01..PZ-07, generated from the audit records, with direct tests, work-package coverage, external blockers and deferred items separated. The eight C3 challenge findings are a separate table and do not change the 183 total. | `tools/build_closure_register.py`; `FINDING_CLOSURE_REGISTER.json` |
| 19 | A live generation could accept a bare provider transport with no spend ledger | 2026-12-11: `ProviderSet` is accepted by the generation path and a bare `AUTHORISED_TRANSPORT` is refused with `PROVIDER_BUDGET_LEDGER_REQUIRED`. A live generation must use the routing, ledger and transport together. | `tests/test_provider_registry_v2.py`; `tests/test_intelligence_completion.py`; `tests/test_provider_transport_v1.py` |

## What is not corrected

- No historical artifact bytes are edited.
- No readiness claim is made for a real dataset, provider or human review.
- The audit package `reports/final_v1_audit/` stays unchanged as evidence.

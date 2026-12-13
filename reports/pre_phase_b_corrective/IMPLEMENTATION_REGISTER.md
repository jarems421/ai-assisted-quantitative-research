# Pre-Phase B corrective implementation register

Status date: 13 December 2026. Source at the start of this pass: `b7536eb`.
Audited source: `ec33ce8`. Audit package: `e762a07`. The audit's
`reports/independent_system_audit/` directory is immutable evidence.

This register covers all 41 findings in the
[audit register](../independent_system_audit/FINDINGS_REGISTER.md). A software
test can show that a control behaves as specified. It cannot resolve a scientific
hypothesis. No row below is a market, causal or economic result.

Status codes in this pass:

- **FIXED** — code, refusal and regression test are in place for the stated scope.
- **PARTIAL** — the dominant defect is repaired, and a named limit remains.
- **RETAINED** — the audit's H or I disposition is preserved by existing tests.
- **OPEN** — the finding remains. The scope restriction below says what it blocks.
- **DEFERRED** — the work belongs to step 06–10 or 13–14 and is not required for
  the isolated synthetic study proposed here.
- **EXTERNAL** — evidence or rights outside the repository are required.

Disposition letters and severities are copied from the audit register.

| ID | Disp. | Step | Status | Evidence and remaining limitation |
|---|---|---|---|---|
| 01 | E | 14 | DEFERRED | Discovery value and criticism are not measured. No provider, model or owner-time experiment was run. |
| 02 | J | 13 | EXTERNAL | No licensed representative panel, source rights or independent as-of ratings exist. Real-data work stays blocked. |
| 03 | B | 06 | DEFERRED | Population filters can still condition on future outcomes. The proposed study uses the synthetic demo dataset and makes no population or real-data claim. `test_features_population_v1` keeps the Phase A evidence. |
| 04 | B | 06 | DEFERRED | A slice can still retain a future label past the decision boundary. The proposed study does not use `pit` or `dataset` slices for a confirmatory result. Predictive-only restriction stays. |
| 05 | B | 07 | DEFERRED | The share/cash basis is not reconciled against future splits. No total-return or economic claim is permitted. |
| 06 | B | 06 | DEFERRED | Date-only availability and mature-label separation are not repaired end to end. The synthetic path is explicitly labelled and is not real evidence. |
| 07 | C | 07 | DEFERRED | Session grid, terminal events and entitlement are not certified. No real execution or net performance is allowed. |
| 08 | H | 06 | RETAINED | Period-first `FIRST_AS_OF`, declared history completeness and `LEGACY_SEMANTICS_NOT_REPLAYED` remain. Tests in `test_features_population_v1`. A genuine first release still needs external vintage evidence. |
| 09 | I | 06 | RETAINED | The blanket gap-return and disappearing-mark criticisms remain rejected for a complete common grid. Tests in `test_temper_v2` and `test_pit_provenance_v2`. Whole-grid omissions remain finding 07. |
| 10 | D | 11 | DEFERRED | Sequential and parallel Crucible routes are not compared. The proposal keeps this as a later calibration question; no code path changes. |
| 11 | B | 05 | OPEN | Crucible still uses one cluster axis, HAC on unique times and row-count power. Formal causal claims are out of scope. The proposal uses the cross-sectional Whetstone contrast, not a Crucible causal claim. |
| 12 | B | 04 | PARTIAL | `FIXED` comparator mode now selects a declared baseline before evaluation and records the same-test RMSE reference. The production default remains legacy `SAME_TEST_RMSE`; it is reported as uncalibrated. Tests: `test_whetstone_v2.test_a_declared_comparator_is_fixed_before_evaluation`, `test_a_fixed_comparator_must_be_in_the_declared_suite`. Comparator policy still needs the Phase B comparison. |
| 13 | D | 11 | DEFERRED | Simple-baseline nomination versus model-only promotion is not executed. No promotion change. |
| 14 | B | 05 | PARTIAL | The AR(2) 0.85 world is reproduced by a deterministic test: 28.4% raw two-sided rejection at T=60, while the lag-one diagnostic stays far from its gate. EWC is explicitly restricted from formal use under unvalidated dependence. The estimator was not tuned. `test_inference_v2.test_lag_two_dependence_is_invisible_to_the_lag_one_gate`. |
| 15 | I | 03 | RETAINED | Date-shift, scaling, purge and paired-stride protections remain. The feasibility floor is now 36 for the paired EWC test. Tests in `test_feasibility_v1` and `test_whetstone_v2`. |
| 16 | B | 07 | OPEN | The executable target is not built. Prediction-only wording is mandatory; no economic-value claim is permitted. |
| 17 | B | 07 | OPEN | Benchmark membership, terminal borrow and net NAV are not reconciled for a real portfolio. No portfolio result is allowed. |
| 18 | B | 04 | FIXED | The V002 engine now uses a supplied `per_fold` vector verbatim and records `parameter_basis`, realised parameters and the training cutoff. `per_fold` plus internal tuning is refused as ambiguous. A selection-only vector cannot enter confirmation: `CONFIRMATION_PER_FOLD_UNSUPPORTED`. V003 reruns are refused by `ENGINE_VERSION_CHANGED`. Tests: `test_whetstone_v2.test_a_per_fold_parameter_vector_is_used_verbatim`, `test_per_fold_and_internal_tuning_are_ambiguous`, `test_confirmation_refuses_a_selection_only_per_fold_vector`, `test_rerun_of_a_different_engine_version_is_refused_by_name`. The internal tuner still needs its own calibration. |
| 19 | B | 05 | PARTIAL | A block-bootstrap p-value below 2/B now fails closed. EWC and HAC tails still need independent calibration. `test_claim_grade_v1.test_block_bootstrap_zero_tail_is_not_unlimited_precision`. |
| 20 | B | 03 | FIXED | The paired EWC test now shares the 36-period classification floor. A 250-day, 3-day design has 26 pairs and is refused before execution; 23/24/35 fail and 36 passes. `test_feasibility_v1.test_paired_ewc_needs_36_shared_dates_at_every_horizon`, `test_a_three_day_hac_plan_with_26_pairs_is_refused`. |
| 21 | I | 03 | RETAINED | The generated confirmation-fold union and execution refusal introduced at `ec33ce8` remain. The complete licensed-shape multi-entity contract panel is still absent; the one-entity helper establishes geometry only. |
| 22 | A | 01 | FIXED | One claim vocabulary now reaches the ledger, contract, programme journal, campaign status, typed memory, cohort evidence and the Jev adapter. The three interval labels are writable and validate; an inconclusive result maps to `stopped_on_evidence`, not operational failure. Unknown labels are refused. Tests: `test_claim_grade_v1.ConfirmationVocabularyTests` (including the exposure schema), `test_memory_record_v2.OutcomeTests`, `test_status_rederivation_v1`, `test_evidence_v1`, `test_battle_integrity_v3`. UI badges were not re-reviewed. |
| 23 | C | 09 | PARTIAL | Exact keys are used when available. Panels above the key cap store `SKETCH_ONLY`; an exact set against a sketch now returns a sound upper bound and a zero lower bound, never a resolved zero. `may_reuse` uses the upper bound and `proven_disjoint` requires zero. A disjoint date range needs the declared horizon gap. Tests: `test_programme_v1.test_one_excluded_key_cannot_clear_a_contained_panel`, `test_sketch_upper_bound_is_sound`, `test_all_excluded_keys_prove_disjoint`, `test_reuse_boundary_is_the_sound_upper_bound`, `test_date_gap_shorter_than_the_horizon_does_not_prove_separation`, `test_no_code_reads_the_containment_alias`. Sketch is bound-only; real panels above the cap need manual disjoint calendar reservation or a future exact sorted-merge store. |
| 24 | C | 09 | OPEN | Registration and access are not yet one atomic critical section, and a two-writer crash test is absent. Real use is restricted to one owner operation at a time. |
| 25 | D | 11 | DEFERRED | PBO, DSR and nomination value are not compared. Production PBO is unchanged. |
| 26 | B | 08 | OPEN | Exact clones are refused, but tied Sharpes still use the historical first-maximum/upper-rank convention. Ties are not yet labelled indeterminate. Affected selection campaigns are blocked. |
| 27 | H | 08 | RETAINED | The centre-rank convention and dependent split dispersion are preserved. `test_feasibility_v1.PboConventionTests`. |
| 28 | B | 08 | OPEN | DSR sensitivity is reported, but oracle histories and same-horizon all-rule comparison are absent. No PBO or DSR promotion change. |
| 29 | H | 05 | RETAINED | `p_joint = max(p_primary, p_paired)` with missing-component refusal and the existing alpha-spending threshold remain. A zero-resolution block p now also fails closed. `test_claim_grade_v1`. |
| 30 | C | 05 | OPEN | A formal test against an economic margin is not implemented. Formal wording is capped at positive prediction; the declared MDE is not an economic margin. |
| 31 | C | 09 | OPEN | Unbound library paths and fresh roots can still start a run. CLI program binding exists, but a global independence claim is not made. The proposed study is exploratory and synthetic. |
| 32 | D | 11 | DEFERRED | Policy value is not compared. No adaptive child was run. |
| 33 | C | 06 | PARTIAL | Feature verification carries the legacy non-replay status, but downstream wrappers are not required to veto all legacy material. New studies must use full replay; the proposal uses a fresh synthetic dataset. |
| 34 | E | 14 | DEFERRED | Memory and retrieval benefit are not measured. No claim of learning value. |
| 35 | E | 14 | DEFERRED | Jev stays advisory and unused. No provider or entailment claim. |
| 36 | C | 13 | DEFERRED | No Battle-connected experiment or prospective efficacy claim. |
| 37 | F | 01 | PARTIAL | Short reason and grade are preserved in memory and raw detail. The retro UI badges were not changed or browser-reviewed in this pass. |
| 38 | A | 02 | PARTIAL | The harness declares six controls, a truth matrix outside the engine, one record per assignment with one entry per experiment, a `FATAL_ERROR` row for a raised exception and an explicit `--approve-jobs` gate. The contaminated arm now uses independent invalid proxies that never enter the target, and the clean twin finds a candidate the contaminated twin does not. The gate record is a per-experiment chain; `any_stage_reached` is diagnostic only. `test_lab_v1.test_contaminated_generator_has_no_measured_decision_input`, `test_contamination_removes_a_candidate_the_clean_twin_finds`, `test_gate_chain_cannot_join_two_experiments`. No main calibration ran and there is no independent net-viability oracle. |
| 39 | F | 11 | PARTIAL | Stale comments were not swept. This register and the progress log provide a current version index. No frozen record was rewritten. |
| 40 | B | 02 | PARTIAL | The old equal-loading panel remains as a location-invariance control. A new test builds heterogeneous positive loadings and persistent entity residuals, verifies positive cross-sectional rank dependence, proves a common date shift cannot change ranks, and checks a null association. `test_inference_v2.test_heterogeneous_loadings_create_rank_dependence`. This generator has not yet been used to certify EWC size. |
| 41 | C | 13 | OPEN | The init/bridge/Battle field mismatch is not mapped. No Battle route is authorised. |

## Review follow-up rows

The independent review of `76877db` added three findings. Source here is the
follow-up commit. None of these rows authorises a Phase B run.

| ID | Finding | Status | Evidence and remaining limitation |
|---|---|---|---|
| R1 | The frozen V001 proposal could not be executed by any tool: no runner had its worlds, arms, partitions, numeric truth or coverage. | **FIXED as a proposal.** | `src/research/lab_v1/calibration_worlds.py` and `tools/calibrate_isolated.py` implement the method and stage layers. `tools/calibration_report.py` applies the bands. `PHASE_B_PROPOSAL_V002.md` supersedes V001 and names the runner, L1 as Whetstone `_hac_mean(·, 1)`, fixed order, the seed rule and the frozen challenge seed hash. The throughput gate uses a study key, engineering runs are capped at 100, and a failed gate does not consume the challenge. Tests: `test_calibration_worlds_v1`, `test_calibrate_isolated_v1`. Limit: the refit checks fold alpha and sign, not a full coefficient receipt. No development, validation or challenge partition ran; no spend is authorised. |
| R2 | `programme.overlap` returned a resolved zero from one excluded key, so a 90% contained panel could pass as new. | **FIXED.** | `overlap` returns a sound lower and upper bound; `resolved` requires equality. `may_reuse` reads the upper bound and `proven_disjoint` requires zero. The adaptive replication and confirmation sites migrated. A date proof needs the declared horizon gap. Exact keys now decide before a shared dataset hash, and confirmation access needs full exact-key containment or identical panel bytes. Tests in `test_programme_v1` (including two exact panels that share a dataset hash) and `test_adaptive_dimensions_v1`; an AST guard refuses a direct `containment` read. Limit: a sketch is bound-only, and real panels above the cap still need manual calendar reservation. |
| R3 | The contaminated control was predictive, the clean twin had no power at harness settings, and `_gates` joined different experiments. | **FIXED for the harness.** | Contaminated mode declares one independent invalid proxy per experiment; the proxies are drawn from a separate stream and never enter the target. Shared columns stay byte-identical. `GENERATOR_VERSION` is `LAB_DEMO_M2`, the incremental second weight is unequal, and the clean twin uses 40 entities at signal scale 0.5. Engineering reach was 7 of 8 seeds; contaminated was 0 of 4. `_gates` is a per-experiment chain. Tests: `test_contaminated_generator_has_no_measured_decision_input`, `test_contaminated_manifest_names_no_latent_decision_input`, `test_contamination_removes_a_candidate_the_clean_twin_finds`, `test_gate_chain_cannot_join_two_experiments`. No gate, threshold or estimator was changed. |

## Scope consequences

The proposed first study is an isolated, synthetic, one-day, fixed-policy
predictive calibration. Findings 12, 14, 18, 19, 20, 22, 23, 38 and 40 now have
concrete corrections or diagnostics. The following blocks remain in force:

- **W3 (03, 04, 05, 06, 07, 16, 17, 33):** blocks real data, executable-return
  claims, economic claims and any confirmatory real campaign.
- **W4 (24, 25, 26, 28, 31):** blocks selection, nomination, PBO/DSR and
  programme-independence claims, including reduced/full campaigns that rely on
  them.
- **W6 (01, 02, 34, 35, 36, 41):** blocks forward, Battle, real measurement and
  learning claims.

No row marks a scientific hypothesis resolved. The next comparison is a design
proposal, not an approved Phase B campaign.

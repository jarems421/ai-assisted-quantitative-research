# S12 - Search, Lab and adaptive orchestration

**Audit of commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1` (merge of PR #50). Read-only. No production change. Offline synthetic evidence only.**

## 0. Summary

`lab_v1` is the only module that executes a campaign, and its internal spine is sound: one path-independent `plan_sha256`, a hash-chained ledger, grouped PBO, one confirmation, and a `status` command that re-derives the accounting and every executed stage result. The integrated test (`tests/test_research_lifecycle_v1.py`, 6 tests, 25.5 s) runs a real Scout fixture, the real consumer, a real campaign and the later memory read. That is a genuine improvement over the pre-integration state.

The lifecycle around the spine is not one connected conductor. Four links are missing or inert:

1. The Scout handoff is copied into a manifest but never into the plan. `source_binding.json` sits outside the approved object and `status` does not verify it. A campaign can be approved and run with no trace of the handoff in its plan.
2. A Scout card has measurement fields but no executable stage specs. The owner supplies a `specs.json` map, and the consumer silently replaces the handoff's spec names with those paths. The card-to-spec translation is hand-built, so R-10 cannot be end-to-end.
3. Campaign results are appended to a local `armoury.jsonl`; the declared `memory.root` is read but never written. Cross-campaign knowledge accumulation is a manual copy.
4. `intelligence_v1.adaptation` produces a hash-frozen child, but the child lacks the campaign's required `comparison_family`, its `ledger_rows` cannot pass `Ledger.append`, and no CLI can execute it. Bounded adaptation is a library demonstration, not a lifecycle stage.

I reproduced five further defects with small local runs. `status` returns `VERIFIED` after a source spec is edited, while `check` returns a different plan hash. A campaign with three declared experiments and `max_experiments: 1` runs one and the report lists one, with no per-experiment refusal. `campaign-from-handoff` exits 0 and prints `BUILT` for a plan its own check calls `REFUSED`, and leaves create-once artifacts that cannot be rebuilt. The ledger's `selected` flag is never set, so `ledger.selected` is 0 and `configurations()` is empty. A failed confirmation is recorded as `ERROR` in the summary but `status` reports `NOT_RUN` when no `confirmation.json` exists.

**Single most important recommendation:** make the research object one immutable, hash-bound chain from validated card to executed plan: a `LAB_CAMPAIGN_V003` provenance block carrying the Scout handoff hash, objective hash, spec-bundle hash and source binding, a compiler that produces the three stage specs from the card, and a `status` that re-verifies all of them. Keep `FIXED` enumeration as the default. Do not add Hyperband, Bayesian optimisation or outcome-based early stopping at 10-100 experiments; the theoretical assumptions do not hold and the selection cost is real.

R-12 remains **PARTIAL**, not PASS. R-14 remains **PARTIAL**, because the plan does not cover the Scout handoff, the source binding or the source files after a run. R-15 remains **PARTIAL**: the 100-experiment synthetic run is reported in the acceptance record, but there is no resume, and the operating reference still says no 100-experiment campaign has run.

## 1. Purpose, current implementation, consumers

`lab_v1` is the campaign conductor. `campaign._validate` (line 95) reads the manifest, verifies the dataset through `lab_v1.dataset.verify`, evaluates eligibility, resolves and validates all three stage specs, applies the campaign policy (`HAC` or `BLOCK_BOOTSTRAP` inference, an explicit baseline, `hold_mode: DRIFT`), checks that every comparison family fixes portfolio and cost policy, and validates the budget, confirmation and optional Battle rule. `_plan_value` (238) builds the object that is hashed. `check` (308) returns the plan hash and the exact reservation. `run` (875) delegates to `driver.run` (281), which re-validates, re-prices the plan, requires the exact hash, writes `plan.json` once, and executes the three stages per declared experiment. `status` (695) re-reads the summary, ledger, plan, stage results, PBO artifacts and confirmation. `index` (869) delegates to `ops.index`, which calls `status` for every run root.

`consumer.build` (93) reads a `SCOUT_TO_LAB_HANDOFF_V001` (or a recorded operational session), re-derives its hash, validates it with `intelligence_v1.operational.validate_handoff`, requires a separate `specs` map keyed by accepted experiment id, copies every accepted experiment field, writes `campaign.json` and `source_binding.json` once (164-167), and calls `campaign.check` (168). It does not run the campaign. `__main__.py` exposes `campaign-from-handoff` (line 376).

`policy.order` (38) implements `FIXED` and `ADAPTIVE_UCB1`. The driver calls it at the top of every loop iteration; it reorders only the remaining declared experiments. `adaptation.propose` (208) builds a `BOUNDED_ADAPTATION_V001` proposal from a diagnosis, a declared variant and a parent. `adaptation.ledger_rows` (300) returns rows that a caller is supposed to append through the Lab ledger. `intelligence_v1.lifecycle.declaration` (84) builds one campaign-shaped experiment from a card, but it requires the caller to supply the three spec paths.

The consumers of the campaign are the owner CLI (`check`, `run`, `status`, `report`, `ledger`, `memory`, `index`, `recover`), `lab_v1.repro` (which scans a run tree), `battle_bridge` (which reads the plan, summary and confirmation), `ops.index`, and `intelligence_v1.knowledge.Index.from_paths`, which reads ledger rows. The legacy `search_v1`, `pipeline_v1` and `loop_v1` packages remain executable; `campaign_v1` is a continuity spine that attaches existing operator runs, not a campaign conductor; `operator` is a separate workflow automation with its own allowlist.

The 3-experiment demo is the clearest statement of what the spine does today. It ran in 22 stage runs against a reservation of 23, selected 2 candidates, confirmed `EXP-A`, froze a Battle forecast, and verified. It does not exercise a Scout card becoming a spec, a memory root being written, or an adaptive child being run.

The lifecycle arrows are not equally connected:

| Arrow | Mechanism | Kind |
| --- | --- | --- |
| Objective to Scout session | `intelligence_v1.operational.run` with an injected provider | Python call, no CLI |
| Session handoff to campaign manifest | `lab_v1 campaign-from-handoff` | Documented command |
| Card measurement to three stage specs | None; the owner writes `specs.json` and three spec files | Hand-built JSON |
| Manifest to plan and approval | `lab_v1 check`, then `run --confirm <hash>` | Documented commands |
| Stage execution to ledger, PBO and confirmation | `driver.run` | Automatic |
| Result to Jev diagnosis | `intelligence_v1 diagnose` | Documented command; no automatic consumer |
| Diagnosis to memory | `lifecycle.memory_entry` plus `record_memory` | Python call; manual append |
| Failure to child | `adaptation.propose` plus `ledger_rows` | Python call; cannot execute |
| Confirmed campaign to Battle state | `battle_bridge.build` and `battle-strategy` | Documented command; separate review record |
| Next generation brief | `intelligence_v1 brief`, `FORGE_M` | Python call or injected fixture |

## 2. Prior research and its implementation

| Prior recommendation | Where | Implemented? | Faithful? | My challenge |
| --- | --- | --- | --- | --- |
| One conductor, one front door | `reports/research_review_2026-12-09/06_architecture_usability.md`, `10_target_architecture.md` | Partly | `lab_v1` is the only stage conductor, but two handoff doors remain: the Scout consumer and the optional `INVESTIGATION_HANDOFF_V001`. A retrospective campaign can run with neither bound in the plan. | A conductor is not one door if the reviewed object is outside the plan. Bind the handoff and make the consumer the only producer of a non-synthetic manifest. |
| Restore the Loop V001 scientific handoffs (Whetstone to Temper, per-fold tuning, PBO, cost sensitivity, accounting) | `reports/implementation_v001/LOOP_REGRESSION_AUDIT.md` status update | Yes | The Lab demo shows Whetstone predictions reaching Temper, tuning candidates counted, grouped PBO, cost stress and complete trial accounting. | Keep. The remaining gap is not the stage chain; it is the research object around it. |
| Bounded failure-driven child experiment | `Loop V001` design; `intelligence_v1.adaptation` | No | `adaptation` is a library. Its child is not a valid campaign experiment and its ledger rows are not valid ledger records. | The Loop's failure-driven search was removed for good scientific reasons. Restore it only as a new manifest version with full accounting, not as an in-place mutation. |
| Active memory | `reports/research_review_2026-12-09/02_jev_armoury_memory.md`; `READINESS` R-11 | Partly | Scout `FORGE_M` reads a brief and the campaign `_prior` reads a declared root. The campaign writes only its local `armoury.jsonl`; the root is not updated. | "Active" should mean the next campaign sees this campaign's outcomes without a manual copy. The read path alone is provenance, not accumulation. |
| 100-run operability | `READINESS` R-15; `INTEGRATION_ACCEPTANCE_2026-12-10.md` | Partly | The acceptance record reports a 100-experiment run in 268 s. `docs/operational_integration_v001.md` section 4.7 says no 100-experiment campaign has run. There is no resume. | Two official records disagree. Neither is a substitute for a clean-checkout rerun on the final commit. R-15 should name the exact artifact and keep the doc consistent. |
| Scout handoff consumed by Lab | `INTEGRATION_ACCEPTANCE` defect table; `consumer.py` | Yes, but not bound | The consumer copies experiment fields and refuses a changed handoff. The handoff hash is only in `source_binding.json`, not in the plan. | Copying a value is not binding it. A campaign can be approved and verified without the handoff. |
| Card to executable specs | Not implemented as a prior recommendation | No | The handoff carries spec names (`crucible.json`), but the consumer replaces them with a caller-supplied map and does not compare them. | This is the largest manual step in the lifecycle. Without a compiler, R-10 is a card-quality claim, not an executable path. |

The prior programme's conclusion - a strong control spine and a weak research engine - is still the right description. Integration added the consumer and the provider transport, but it did not add the two things that make a research object executable: a compiler and a bound provenance block. It also did not make memory accumulate.

## 3. Independent research

### 3.1 What scheduling theory actually assumes

**Hyperband.** Li, Jamieson, DeSalvo, Rostamizadeh and Talwalkar (2018), *Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization*, JMLR 18(185):1-52, formulate hyperparameter optimisation as a pure-exploration non-stochastic infinite-armed bandit with a predefined resource (iterations, data samples, features). Successive halving allocates a small resource to many configurations, keeps the better fraction, and increases the resource. Hyperband runs several brackets with different starting budgets. The speedup depends on performance being informative at a small resource and on the resource being a fidelity axis that can be increased. The reported 6x-70x speedups are for training-time budgets, not for heterogeneous scientific experiments with different datasets, estimators and hypotheses. `ESTABLISHED-THEORY` for the algorithm; `EMPIRICAL` for the tuning speedups; neither transfers to a campaign of 10-100 distinct mechanisms.

For Research OS, a "cheap" Crucible run is not a low-fidelity version of the same experiment; it answers a different question on the same rows. Stopping a Whetstone or Temper run early changes the return series, the IC series and the classification. It also changes which configurations enter the PBO matrix and the selection family. Hyperband would therefore create a data-dependent selection process that the DSR and PBO machinery would have to count, and it would make the confirmation's "frozen procedure" harder to define. At the observed synthetic cost (100 experiments in 268 s, 513 stage runs), the compute saved is not the binding constraint. The binding constraints are real data, licences and analyst time. `ENGINEERING-JUDGEMENT`.

**UCB1.** Auer, Cesa-Bianchi and Fischer (2002), *Finite-time Analysis of the Multiarmed Bandit Problem*, Machine Learning 47:235-256, prove logarithmic regret for UCB1 under a stochastic bandit with independent arms, bounded rewards in [0,1], and the reward of the chosen arm observed after each pull. The index is

`U_i(t) = mu_i(t) + sqrt(2 ln t / n_i(t))`.

The Lab's `_ucb` (policy.py:30) uses this index. But the Lab's "arm" is a mechanism family, the "reward" is 0/1 stage pass, the stage rows are dependent within an experiment, and the number of pulls is fixed by the declared list. A family that passes Crucible and fails Whetstone gets 1/2; a family that passes all three stages gets 3/3. The reward is not the scientific outcome (a candidate, a confirmed result or an information gain), and the arm's reward distribution is not stationary: a family with a weak first experiment is not a permanently weak family. The policy is therefore a heuristic ordering, not a bandit with the theorem's guarantee. Confirmation still picks the first eligible candidate in declared order (`driver.py:502-503`), not the UCB order, so the two rules do not conflict and the ordering cannot change which candidate is confirmed. `ESTABLISHED-THEORY` for UCB1; the mismatch is `VERIFIED-CODE` and `ENGINEERING-JUDGEMENT`.

At a sufficient budget, the policy only changes the order of experiments that all run. At a binding budget, it decides which declared experiments are never run. That is a selection effect. The accounting records `declared_experiments` and `not_measured`, so the conservative sensitivity is available, but the per-experiment refusal is not. The demo defaults to `ADAPTIVE_UCB1` (`__main__.py:79`), and the observed 3-experiment order was `EXP-A`, `EXP-C`, `EXP-B` rather than declaration order. That is harmless at three experiments, but it is not evidence of better research.

**Bayesian optimisation and priority queues.** Snoek, Larochelle and Adams (2012), *Practical Bayesian Optimization of Machine Learning Algorithms*, NeurIPS 25; Frazier (2018), *A Tutorial on Bayesian Optimization*, arXiv:1807.02811. BO is sample-efficient for expensive black-box functions with a low-dimensional design space and a cheap surrogate. The campaign's design space is a set of structured specs with different variables, models, portfolios and datasets; a surrogate over that space would be a new scientific model, not an optimisation detail. BO also chooses the next point from observed outcomes, so every choice is a selection event. A priority queue is only a declared order, and information value needs a prior over hypotheses and a utility model that the repository does not have. Best-arm identification is for choosing one winner among many cheap configurations; the campaign estimates a family, it does not need a winner. `ESTABLISHED-THEORY` for BO; `ENGINEERING-JUDGEMENT` for the fit.

**Sequential stopping.** Wald (1947), *Sequential Analysis*; Anscombe (1954), *Fixed-sample-size analysis of sequential observations*, Biometrics 10(1):89-100. Optional stopping changes the sampling distribution of a test statistic. The campaign's fixed enumeration avoids this by construction. Any early stop based on interim results must be pre-declared, counted and reflected in the selection family. The current `STAGE_BUDGET` stop is budget-based, not outcome-based, so it is safe; it is recorded as a stop reason. `ESTABLISHED-THEORY`.

**Implication.** The defensible V1 scheduler is fixed enumeration in declaration order, a declared reservation, a budget stop, and explicit `NOT_RUN` records for every declared experiment that does not run. A deterministic owner-declared priority is a legitimate alternative if the owner reorders the manifest before approval. Adaptive allocation can be an experiment later, not a default.

### 3.2 The one-conductor architecture

A conductor is the only component that can turn a declaration into an executed, accounted result. `lab_v1` meets that definition for the stage sequence. The legacy packages are stage sequencers or continuity tools, not conductors: `search_v1` runs a declared sequence of Crucible/Whetstone/Temper specs; `pipeline_v1` runs Search plus PBO plus an optional forecast; `loop_v1` runs an approved adaptive chain; `campaign_v1` attaches existing operator runs; `operator` runs its own profile with an allowlist. None of them creates a `LAB_CAMPAIGN_V002` result. Today the system can reorder declared experiments (`ADAPTIVE_UCB1`) and propose a child (`adaptation`), but it cannot choose among declared alternatives, invent a configuration or execute a child inside the campaign. The proposal library is not a substitutable conductor.

The problem is not a second conductor. It is that the canonical path has two optional doors and one manual bridge. The Scout consumer and the investigation handoff are independent entry points; a campaign can bind neither for a synthetic fixture. The card-to-spec bridge is a human-written JSON map. A "one front door" claim should mean one object: the validated card, its compiled specs, the dataset, the family, the budget and the review tier, all under one hash. The current plan hash covers the specs and the dataset, but not the handoff that produced them.

### 3.3 What the 100-experiment evidence does and does not show

The acceptance record reports a 100-experiment run: 85 selection-family members, 54 candidates, 2 eligible, 461 ledger configurations, 268 s, 513 stage runs against a 605 reservation and an 808 declared ceiling. The `INTEGRATION_VERIFICATION.md` record says 50 is the largest complete campaign and 100 was refused at a 300-run cap; the scientific completion later raised the cap. The operating reference (`docs/operational_integration_v001.md` section 4.7) still says no 100-experiment campaign has run. I did not rerun the 100-experiment demo (the audit brief forbids it). The three records cannot all be current. The acceptance record is the most specific and is the basis of R-15; the operating reference should be corrected or dated as pre-completion.

What the 100-experiment synthetic run would establish is accounting coherence at scale, not research effectiveness. It has no real data, no dependence structure from a market, no analyst time and no licensed panel. Its 2 eligible candidates are a property of the synthetic generator and the deflation rule, not evidence of a market edge.

## 4. Findings

### S12-F01 - The Scout handoff is not bound into the campaign plan

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P0. **Component** Scout-to-Lab binding.

**Locations.** `src/research/lab_v1/consumer.py:93` (`build`), `:164` (`write_json_once` campaign), `:167` (source binding), `:168` (`C.check`); `src/research/lab_v1/campaign.py:95` (`_validate`), `:238` (`_plan_value`), `:695` (`status`).

**Current behaviour.** `build` writes `campaign.json` and `source_binding.json`. The manifest has no Scout handoff field. `_plan_value` includes the optional `INVESTIGATION_HANDOFF_V001` (`manifest["handoff"]`) but not the Scout handoff or the source binding. `status` never reads `source_binding.json`. A campaign can be checked, approved, run and verified with the binding deleted or replaced.

**Evidence.** `VERIFIED-CODE`: the consumer manifest keys are `campaign_id, dataset, experiments, fixture, question, rules, schema, selection`; the plan keys are the same plus `authorises`; neither contains `handoff`, `objective_sha256` or `source_binding`. `VERIFIED-RUN`: I built a campaign from `loop/inv1-handoff.json` with a different dataset (the confirmation panel) and a different budget (100 stage runs instead of the handoff's 9), campaign id `OTHER-2` and question `Different question`. The command returned `BUILT`, `campaign_status: READY`. The handoff's own `campaign` block (`family: pass_through`, `mode: ADAPTIVE_EXPLORATION`, `budget: {max_experiments: 4, max_stage_runs: 9}`) was not checked. The handoff has no dataset binding, so the dataset mismatch is not a contradiction of the handoff; it is a missing binding. The handoff hash is only in `source_binding.json`.

**Root cause.** The consumer was designed as a manifest copier, not as a provenance gate. The plan schema has no field for a generation handoff, so the approved object cannot carry it.

**References.** `AGENTS.md` lifecycle section: "lab_v1 is the only consumer of a Scout handoff"; `docs/research_lifecycle_v001.md` section 3.2; `READINESS` R-10.

**Alternatives considered.** (a) Put the handoff path and hash in the manifest's existing `handoff` field: refused, because that field has a different schema and meaning (`INVESTIGATION_HANDOFF_V001`). (b) Rely on `source_binding.json`: refused, because it is outside the plan and unverified. (c) Write the whole handoff into the campaign directory and hash it: acceptable but larger; the hash plus the required metadata is enough.

**Recommended solution.** Introduce `LAB_CAMPAIGN_V003` with an optional `scout_handoff` block: `{path, sha256, objective_sha256, binding_sha256, lane}` and a `source_binding` block `{sha256, present: true}`. The consumer writes the block, copies the handoff into `<out>/handoff.json` or references a stable path, and includes it in the manifest. `_plan_value` includes the block. `campaign-from-handoff` refuses a handoff whose `campaign.family` differs from the experiments' `family`, whose `mode` is not `ADAPTIVE_EXPLORATION`, or whose declared `max_experiments`/`max_stage_runs` exceeds the supplied rules; it records the accepted and deferred counts. `status` re-reads the handoff, re-derives its hash and compares it to the plan. Delete/refuse a campaign without the block for a non-`SYNTHETIC` fixture. V002 manifests keep working unchanged.

**Expected benefit.** The reviewed generation output and the executed plan become one object. A campaign cannot silently depart from the handoff.

**Scientific risks.** A handoff is a proposal, not a human review. Binding it does not make it evidence. The campaign must still refuse a missing investigation handoff for a retrospective or live fixture (S04-F01).

**Effort** M. **Dependencies** S01A (handoff fields), S04 (two doors), S14 (new test and inventory).

**Verification.** `test_scout_handoff_is_in_the_plan`: a consumer campaign's plan contains the exact handoff hash; `test_changed_handoff_after_build_refused`: `status` returns `HANDOFF_CHANGED`; `test_handoff_budget_mismatch_refused`: a rules block below the handoff's declared minimum is refused; `test_v002_manifest_still_runs`.

**Disposition** EXTEND. **Readiness** R-10, R-12, R-14.

### S12-F02 - No card-to-spec compiler; spec names are silently substituted

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P0. **Component** investigation preparation.

**Locations.** `src/research/lab_v1/consumer.py:74` (`_spec_map`), `:93` (`build`); `src/research/intelligence_v1/lifecycle.py:84` (`declaration`); `src/research/lab_v1/campaign.py:59` (`_load_specs`); `src/research/intelligence_v1/adaptation.py:67` (`variant`).

**Current behaviour.** A Scout experiment declares `specs: {crucible: "crucible.json", whetstone: "whetstone.json", temper: "temper.json"}`. Those are names, not content. The consumer requires a separate `specs.json` map and replaces the handoff's names with the caller's paths. It records the substitution in `source_binding.json` but does not require the target content to match anything the handoff declared. `lifecycle.declaration` requires the caller to supply the three paths. Nothing translates the card's `measurement` fields (`source`, `field`, `join_key`, `population`, `window`, `expected_n`, `cheapest_weakening_check`, `analyst_hours`) into a Crucible predictor/outcome, a Whetstone feature/target/folds, or a Temper signal/portfolio/costs.

**Evidence.** `VERIFIED-RUN`: the loop handoff's experiment specs are the three bare filenames. The consumer built `consumer-ok/campaign.json` with specs pointing at `demo3/specs/*.json`, which are for a different dataset and a different hypothesis; the check returned `READY` because the specs are schema-valid. The binding records the paths, but no hash ties them to the card. `VERIFIED-CODE`: no module in `src/research` imports both `lab_v1.scout` (or `operational`) and the three stage validators to compile a card.

**Root cause.** Scout was designed to produce a measurement-ready card, and the Lab stages were designed to consume hand-written specs. The integration copied the card's experiment fields but did not compile the measurement plan. The handoff's `specs` field is an aspiration, not a binding.

**References.** `READINESS` R-10: "A provider pathway exists... The remaining gap is human: no two-rater evaluation has run"; `docs/research_lifecycle_v001.md` section 3.2: "`specs.json` maps each accepted experiment id to its three dataset-bound spec paths."

**Alternatives considered.** (a) Remove `specs` from the handoff and make the owner supply a full spec bundle: honest but leaves the manual step. (b) Have Scout write specs directly: it has no dataset, no stage validators and no fold design; it would duplicate S07/S08. (c) A declared template plus a deterministic compiler that fills only the card's fields and refuses unknown or missing fields: the minimal scientifically defensible choice.

**Recommended solution.** Add `lab_v1/spec_compile.py` with one function per stage, plus `campaign-from-handoff --spec-template`. The compiler takes the validated handoff experiment, the verified dataset manifest, and a declared `SPEC_TEMPLATE_V001` (estimator, folds, embargo, horizon, portfolio, costs, inference method, baseline) and produces the three stage specs with the card's predictor/outcome/measurement fields. It refuses a card whose predictor or outcome is not a panel column, whose `available_at` is later than the decision clock, whose expected N is below the stage minimum, or whose units differ between predictor and outcome. It writes `spec_bundle.json` with the three content hashes and the compiler version. The consumer requires the bundle, binds its hash into the plan, and refuses a handoff whose declared spec names do not match the bundle's names. The template is owner-declared and hash-frozen; the compiler never invents an estimator, a fold or a portfolio.

**Expected benefit.** A validated card can become an executable investigation without hand-written JSON. R-10 becomes a card-to-campaign claim, not a card-quality claim.

**Scientific risks.** A template can encode a bad design (for example, a horizon that does not match the target). The stage validators and the investigation handoff must still check the scientific requirements. The compiler must not fill a human M field.

**Effort** L. **Dependencies** S01A (card schema), S04 (investigation handoff and M), S05 (panel columns and clocks), S06/S07/S08 (stage requirements), S14 (tests).

**Verification.** `test_card_compiles_to_three_valid_specs`; `test_compiler_refuses_unknown_predictor_column`; `test_compiler_refuses_predictor_available_after_decision`; `test_spec_bundle_hash_is_in_the_plan`; `test_spec_name_mismatch_refused`; `test_compiler_never_fills_a_human_field`.

**Disposition** EXTEND. **Readiness** R-10, R-12.

### S12-F03 - Campaign memory is local; the declared memory root is read-only

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P1. **Component** knowledge accumulation.

**Locations.** `src/research/lab_v1/driver.py:291` (`A.Memory(out / "armoury.jsonl")`), `:32` (`_temper_block` calls `_armoury`); `src/research/lab_v1/campaign.py:360` (`_armoury`), `:382` (`_prior`).

**Current behaviour.** The driver writes every stage result to `<run>/armoury.jsonl`. `_prior` reads the declared `memory.root` and returns a brief; the record stores `prior_failures`, `prior_brief_sha256` and `prior_memory_source`. The root is never appended to. A second campaign with the same root does not see the first campaign's results unless the owner manually copies the local file. The brief itself is stored only as a digest, so it cannot be reconstructed after the root changes.

**Evidence.** `VERIFIED-CODE`: `driver.run` constructs `A.Memory(out / "armoury.jsonl")` and `_armoury` appends there; `_prior` calls `M.load(path)` and `M.brief` on the declared root; there is no write to the root. `VERIFIED-RUN`: the 3-experiment demo recorded `prior_failures: 0` and `prior_memory_source: LOCAL_ARMOURY` for every experiment; the local armoury existed but the `_prior` path keyed on `hypothesis_id`, so even the second experiment in the same campaign saw zero. `INTEGRATION_ACCEPTANCE` shows the integrated test's memory read is the Scout/Jev path, not the campaign root.

**Root cause.** The memory design treats the root as an input to the campaign, and the local Armoury as an output. The two were never joined. The local `armoury.jsonl` is a campaign artifact, not a record in the shared knowledge base.

**References.** `docs/research_lifecycle_v001.md` section 3.4; `READINESS` R-11; `reports/research_review_2026-12-09/02_jev_armoury_memory.md`.

**Alternatives considered.** (a) Write directly to the root during the run: risks a partially written shared memory if the campaign crashes, and makes the root part of the run's mutable state. (b) Merge at the end with an idempotent append: safer. (c) Require the owner to copy: current behaviour; refused because it makes accumulation manual.

**Recommended solution.** At the end of a successful `driver.run`, merge the local entries into the declared root with a create-once lock, keyed by `(hypothesis_id, result_sha256)`, and write a `memory_merge` block in the summary (`root`, `before_count`, `after_count`, `merged`, `already_present`, `merge_sha256`). The merge is idempotent and refuses a changed entry with the same key. The plan includes a `memory_snapshot` hash (the root's last entry hash) so a root that changes between check and run is refused. `_prior` stores the brief body (or the exact record hashes it used), not only its digest. `status` re-reads the root and verifies the merge block. The merge is a separate command (`memory-merge`) if the owner prefers to review before writing.

**Expected benefit.** The next campaign sees the previous campaign's outcomes without a manual copy. R-11 becomes an accumulation claim.

**Scientific risks.** A shared memory can amplify an early error. The merge must record only descriptive outcomes, never a conclusion or a human judgment, and the entries must remain `SYSTEM_DERIVED`. The idempotent key prevents duplicates; it does not prevent a mistaken classification from propagating. The review should keep a `reconsideration` condition.

**Effort** M. **Dependencies** S11 (memory schema and retrieval), S13 (poisoning), S14 (tests).

**Verification.** `test_two_campaigns_share_one_memory_root`; `test_merge_is_idempotent`; `test_changed_entry_same_key_refused`; `test_memory_snapshot_change_refused`; `test_status_verifies_merge`.

**Disposition** EXTEND. **Readiness** R-11, R-12.

### S12-F04 - Bounded adaptive children cannot be executed

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P1. **Component** adaptive research.

**Locations.** `src/research/intelligence_v1/adaptation.py:173` (`_child`), `:182` (experiment), `:199` (`stage_runs_declared`), `:300` (`ledger_rows`); `src/research/lab_v1/ledger.py:30` (`_record`), `:76` (`append`); `src/research/lab_v1/campaign.py:95` (`_validate`).

**Current behaviour.** A proposal's child experiment is `{id, hypothesis_id, family, specs, review_tier, tags, tuning}`. It has no `comparison_family`, which `campaign._validate` requires for every experiment. `ledger_rows` returns `kind: ADAPTIVE_DECLARATION` with fields `parent, failure_rule, variant_id, dimension, counts_as_trial`, but `Ledger._record` requires exactly the 13 stage fields and a `stage` in `{CRUCIBLE, WHETSTONE, WHETSTONE_TUNE, TEMPER, CONFIRMATION}`. `Ledger.append` therefore refuses every adaptive row. There is no CLI command that turns a proposal into a campaign manifest or runs it.

**Evidence.** `VERIFIED-CODE`: compare `_child`'s experiment keys with `campaign._validate`'s required keys (`comparison_family` is missing) and `ledger_rows` with `Ledger._record` (the field sets differ and the stage is unknown). `VERIFIED-RUN`: the 3-experiment demo used no adaptation; `loop-demo` wrote `adaptation.json` but did not execute a child. The `LOOP_REGRESSION_AUDIT` status update still lists "bounded failure-driven child variants" as open.

**Root cause.** Adaptation was designed as a proposal library after the Loop path was retired. The proposal schema was not aligned with the Lab campaign or ledger schemas, and no execution owner was assigned.

**References.** `AGENTS.md` intelligence-loop section: "A declared variant is hash-frozen and re-checked before use"; `docs/research_lifecycle_v001.md` section 1; `LOOP_REGRESSION_AUDIT.md` section 5.

**Alternatives considered.** (a) Extend `Ledger.STAGES` with `ADAPTIVE_DECLARATION`: minimal, but it mixes a declaration with stage results and changes the multiple-testing count. (b) A separate `adaptive.jsonl` with the same hash-chain design: cleaner, but a second chain to verify. (c) Emit a new `LAB_CAMPAIGN_V003` manifest from the proposal, run it as a new campaign, and count the child in the same selection family via a `parent` field: the most coherent.

**Recommended solution.** `ADAPTIVE_CHILD_V002`: the child experiment includes `comparison_family` (inherited), `hypothesis` (from the parent or the variant), and the same field set as a campaign experiment. Add `lab_v1 adaptive-child --proposal <json> --campaign <manifest> --out <new-manifest>`: it validates the proposal, builds a new manifest version with the child appended, re-prices the reservation, refuses a confirmation-dataset overlap, and writes the new manifest. The child carries `parent`, `variant_id`, `dimension`, `failure_rule` and `counts_as_trial: true` in the ledger via a new `ADAPTIVE_DECLARATION` stage or a `campaign-children.jsonl` chain bound in the plan. The child's `stage_runs_declared` is computed by `accounting.reserve`, not fixed at 3. The new campaign is approved separately; no in-place edit.

**Expected benefit.** A justified failure can produce an executable child with its trials in the same selection family. The Loop's scientific capability returns without an in-place specification search.

**Scientific risks.** A child that reuses the selection dataset is exploratory, not confirmatory; it must be labelled and counted. A child on the confirmation dataset must be refused. The variant's one-dimension rule and evidence requirements must remain.

**Effort** L. **Dependencies** S01A (card), S09 (accounting), S11 (diagnosis), S14 (tests).

**Verification.** `test_child_is_a_valid_campaign_experiment`; `test_child_ledger_row_is_accepted`; `test_child_stage_runs_match_reservation`; `test_confirmation_dataset_child_refused`; `test_adaptive_child_requires_a_new_manifest`.

**Disposition** EXTEND. **Readiness** R-12, R-11.

### S12-F05 - `status` does not verify the source bindings it depends on

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P0. **Component** campaign verification.

**Locations.** `src/research/lab_v1/campaign.py:695` (`status`), `:815` (confirmation file check); `_plan_value` at 238; `_verify_result` at 654.

**Current behaviour.** `status` re-derives the summary's plan hash from `plan.json`, re-derives the trial accounting from the recorded base results, and verifies every executed stage result, plan, resolved spec and dataset. It does not re-read the manifest's source spec files, the dataset manifest, the investigation handoff, the Scout handoff or `source_binding.json`. The plan hash still commits to the source spec content at check time, but the current source files are not compared to it.

**Evidence.** `VERIFIED-RUN`: after the 3-experiment demo, I copied the campaign tree and changed `specs/whetstone_a.json` from `minimum_ic: 0.01` to `0.5`. `campaign.status` returned `VERIFIED` both before and after. `campaign.check` on the edited manifest returned a different plan hash (`e9af0a74...` against the recorded `61cf6130...`). `VERIFIED-CODE`: `status` reads only the run directory; there is no call to `_load_specs` or to the manifest source paths.

**Root cause.** The run directory is treated as the complete artifact, and the manifest directory is treated as an input that was already checked. That is true for the executed copy, not for the source binding. `check` is the only command that recomputes the source plan hash.

**References.** `docs/research_lifecycle_v001.md` section 3.3; `READINESS` R-13; `INTEGRATION_ACCEPTANCE` section 8 (`index` reports `verified: true`).

**Alternatives considered.** (a) Leave `check` as the audit command and document that `status` verifies only the run: honest but weak, because `index` uses `status`. (b) Copy the source specs into the run and treat them as the binding: already done for the executed specs, but the manifest's source files still drift. (c) Re-read and re-hash the source bindings in `status`: the smallest correct fix.

**Recommended solution.** `status` re-reads the manifest path from `plan.json` (or a new `manifest` field), re-hashes every source spec, the dataset manifest and the optional handoffs, and compares them to the plan's `specs[*].sha256` and `dataset.sha256`. A mismatch returns `SOURCE_BINDING_CHANGED` with the exact path. The run remains `VERIFIED` for its executed artifacts, but the source binding is a separate state. `ops.index` reports both. Add a `source_binding_sha256` to the plan and verify it.

**Expected benefit.** `status` and `index` cannot report a run as verified while the approved manifest has drifted.

**Scientific risks.** A legitimate post-run edit to a source spec (for example, a documentation fix) would make the source binding stale. That is correct: the approved object changed. The owner can create a new campaign version.

**Effort** S. **Dependencies** S12-F01 (handoff block), S14 (tests).

**Verification.** `test_source_spec_drift_is_detected_by_status`; `test_source_dataset_change_is_detected`; `test_source_handoff_change_is_detected`; `test_executed_artifacts_still_verify`.

**Disposition** OPTIMISE. **Readiness** R-13, R-14.

### S12-F06 - `max_experiments` can silently truncate the declared list

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** campaign validation.

**Locations.** `src/research/lab_v1/campaign.py:188-190` (`max_experiments` range), `src/research/lab_v1/driver.py:303` (`while remaining and len(records) < ...`), `:515` (`declared`).

**Current behaviour.** `_validate` accepts `1 <= max_experiments <= 100` and does not require `max_experiments >= len(experiments)`. The driver stops the loop after `max_experiments` records. The remaining declared experiments are not recorded, not listed in the report and not assigned a stop reason. The summary's `trial_accounting` reports `declared_experiments` and `not_measured`, so the count is visible, but the per-experiment refusal is not.

**Evidence.** `VERIFIED-RUN`: I copied the demo, set `rules.max_experiments = 1` with three declared experiments, ran `check` (READY, reservation 23) and `run`. The summary had one record (`EXP-A`), `declared_experiments: 3`, `not_measured: 2`; the report had one `### EXP-A` heading and no `EXP-B`/`EXP-C` record or reason.

**Root cause.** `max_experiments` was introduced as a budget ceiling, but the driver uses it as a loop bound. The consumer already enforces `max_experiments >= len(experiments)` (`consumer.py:117`), so the two entry points disagree.

**References.** `docs/lab_v1.md`; `consumer.build`'s `MAX_EXPERIMENTS_TOO_SMALL`.

**Alternatives considered.** (a) Refuse `max_experiments < len(experiments)`: simplest and consistent with the consumer. (b) Record every unrun experiment with `status: NOT_RUN`, `stop_reason: MAX_EXPERIMENTS` and no stages: preserves the declared list. (c) Treat `max_experiments` as a selection mechanism: refused, because it would be an undeclared selection effect.

**Recommended solution.** Do both (a) and (b): `_validate` refuses a cap below the declared list, and the driver writes a `NOT_RUN` record with the reason for any experiment it did not execute (for example, after a budget stop). The report lists every declared experiment with its status. The trial accounting's `not_measured` remains the conservative sensitivity.

**Expected benefit.** An approved plan cannot silently execute a subset. The report and the plan describe the same set.

**Scientific risks.** Refusing a cap below the list may break a test that uses the cap as a truncation. That test should use a shorter list instead.

**Effort** S. **Dependencies** S09 (trial accounting), S14 (tests).

**Verification.** `test_max_experiments_below_list_refused`; `test_budget_stop_records_every_unrun_experiment`; `test_report_lists_every_declared_experiment`.

**Disposition** OPTIMISE. **Readiness** R-14, R-15.

### S12-F07 - `campaign-from-handoff` reports `BUILT` for a refused plan

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** consumer CLI.

**Locations.** `src/research/lab_v1/consumer.py:164-168`; `src/research/lab_v1/__main__.py:376-381`; `src/research/lab_v1/campaign.py:308` (`check`).

**Current behaviour.** `build` writes `campaign.json` and `source_binding.json` before calling `C.check`. If the budget is infeasible, `check` returns `{"status": "REFUSED"}`; `build` returns `{"status": "BUILT", ..., "campaign_status": "REFUSED"}` and the CLI exits 0. The create-once files remain, so a corrected retry in the same directory fails `CAMPAIGN_EXISTS`.

**Evidence.** `VERIFIED-RUN`: `campaign-from-handoff` with `{"max_experiments": 2, "max_stage_runs": 1}` returned `status: BUILT`, `campaign_status: REFUSED`, `budget.status: REFUSED`, exit 0, and left `campaign.json` and `source_binding.json` in the output directory. The required stage runs were 8, declared 1.

**Root cause.** The consumer treats `check` as a report, not as an admission decision. The CLI maps every successful function return to exit 0.

**References.** `docs/research_lifecycle_v001.md` section 3.2; `AGENTS.md`: "check ... exits 2" for a refused plan.

**Alternatives considered.** (a) Run `check` before writing: impossible without a manifest, but a pure validation function could compute the reservation first. (b) Write to a temporary directory and move only on READY: safe, but adds a move. (c) Return `REFUSED`/exit 2 and keep the artifacts for inspection: simplest, but the directory is then unbuildable.

**Recommended solution.** Compute the plan and budget verdict before the first create-once write. If it is refused, write nothing (or write a single `refused.json` outside the campaign files) and return `REFUSED` with exit 2. If the owner wants the refused manifest for diagnosis, write it to `<out>/refused/campaign.json`. The CLI must exit non-zero. Add a test that a refused build leaves no `campaign.json`.

**Expected benefit.** A refused plan is not reported as a successful build, and a failed attempt does not poison the output directory.

**Scientific risks.** None.

**Effort** S. **Dependencies** S14 (tests).

**Verification.** `test_refused_build_exits_2`; `test_refused_build_writes_no_campaign`; `test_ready_build_still_writes_once`.

**Disposition** OPTIMISE. **Readiness** R-12, R-15.

### S12-F08 - `status` reports a failed confirmation as `NOT_RUN`

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P2. **Component** status and confirmation.

**Locations.** `src/research/lab_v1/driver.py:515-521` (confirmation exception), `:530` (summary confirmation), `src/research/lab_v1/campaign.py:815` (only reads `confirmation.json`), `:860` (return `NOT_RUN`).

**Current behaviour.** A confirmation exception is caught, recorded as `{"status": "ERROR", ...}` in the summary, and appended to the ledger. `_confirmation` does not write `confirmation.json` on failure. `status` checks only for the file; when it is absent it returns `"confirmation": "NOT_RUN"`. The summary's `ERROR` is not compared.

**Evidence.** `VERIFIED-CODE`: the `except Exception` block in `driver.run` sets `confirmation = {"status": "ERROR", ...}`; `status` reads `(out / "confirmation.json")` and has no branch for `summary["confirmation"]`. I did not trigger a real confirmation failure in the demo (it confirmed), so this is code-level rather than a run reproduction.

**Root cause.** The confirmation file is treated as the only confirmation record. The summary's status is a second record with no verifier.

**References.** `docs/lab_v1.md` confirmation section; `READINESS` R-07.

**Alternatives considered.** (a) Write a `confirmation.json` with `status: ERROR`: changes the create-once contract and the status vocabulary. (b) Have `status` compare the summary's confirmation status to the file and to the ledger: preserves the file contract. (c) Remove the summary field: loses the error.

**Recommended solution.** `status` compares `summary["confirmation"]["status"]` with the file (or its absence) and with the `CONFIRMATION` ledger row. It returns `CONFIRMATION_ERROR` with the recorded reason when the summary says `ERROR`; it returns `NOT_RUN` only when no confirmation was attempted. `ops.index` reports the same state. Add a negative test that injects a confirmation failure and asserts the state.

**Expected benefit.** A failed confirmation is visible, not hidden behind a benign `NOT_RUN`.

**Scientific risks.** None.

**Effort** S. **Dependencies** S09 (confirmation semantics), S14 (tests).

**Verification.** `test_failed_confirmation_is_error_in_status`; `test_not_run_requires_no_attempt`; `test_confirmation_file_mismatch_refused`.

**Disposition** OPTIMISE. **Readiness** R-12.

### S12-F09 - `ADAPTIVE_UCB1` uses a stage-pass reward and is the demo default

**Severity** LOW. **Confidence** CONFIRMED. **Priority** P2. **Component** selection policy.

**Locations.** `src/research/lab_v1/policy.py:19` (`_history_by_family`), `:30` (`_ucb`), `:38` (`order`); `src/research/lab_v1/driver.py:305` (policy call); `src/research/lab_v1/__main__.py:79` (demo default).

**Current behaviour.** The policy groups every ledger row by `family` and counts a row as a pass when its `outcome` is `PASS`. Rows include Crucible, Whetstone, tuning, Temper and confirmation. The UCB1 index is `mean + sqrt(2 ln total / n)`. A family with one Crucible pass and one Whetstone fail gets 0.5; a family with three stage passes gets 1.0. The arm is a family, but the reward is a stage-row pass rate, not the experiment's scientific result. The demo defaults to `ADAPTIVE_UCB1` and the observed order was `EXP-A`, `EXP-C`, `EXP-B`.

**Evidence.** `VERIFIED-CODE`: `_history_by_family` loops over every record and uses `record["outcome"]`; `_append` writes one row per stage. `VERIFIED-RUN`: the 3-experiment demo's summary order differs from declaration order. At the full budget all three ran, so the order did not change the set.

**Root cause.** The policy was added as a schedulable ordering before the stage row semantics were settled. `PASS` at Crucible means "association supported", not "the experiment is promising"; the reward is a proxy.

**References.** Auer et al. (2002); `docs/lab_v1.md` selection policy section; `LOOP_REGRESSION_AUDIT` section 5.

**Alternatives considered.** (a) Reward the experiment-level outcome (candidate or not): closer to the decision, but still a noisy proxy and still a selection effect. (b) Reward the final classification as an ordinal score: more informative, but adds a model of value. (c) Use a deterministic declared priority: transparent and assumption-free. (d) Remove the policy: loses the ability to order under a binding budget.

**Recommended solution.** Make `FIXED` the default in the demo and the docs. Keep `ADAPTIVE_UCB1` only as an explicitly labelled ordering heuristic: compute the reward from completed experiments (`candidate` or the final classification), not from stage rows; record the ordering and the dropped experiments; document that it is not an adaptive allocation and has no UCB1 regret guarantee. Do not use it to stop a family early. If the owner wants a priority, a declared `priority` field in the manifest is simpler. Compare the two only in a declared experiment.

**Expected benefit.** The default is assumption-free; any adaptive ordering is honest about what it measures.

**Scientific risks.** An experiment-level reward still uses results to order later work, which is a selection effect. It must be counted and reported, not hidden.

**Effort** S. **Dependencies** S09 (accounting), S15 (docs).

**Verification.** `test_default_policy_is_fixed`; `test_ucb_reward_counts_experiments_not_stage_rows`; `test_policy_order_is_recorded`; `test_ucb_does_not_stop_a_family`.

**Disposition** OPTIMISE. **Readiness** R-12.

### S12-F10 - There is no resume; recovery restarts the whole campaign

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** operability and recovery.

**Locations.** `src/research/lab_v1/ops.py:162` (`recover`), `src/research/lab_v1/driver.py:281` (`run`), `src/research/lab_v1/__main__.py:440` (`recover` CLI).

**Current behaviour.** `recover` classifies an interrupted run and returns `RUN_INTO_NEW_OUTPUT_DIR_WITH_THE_SAME_PLAN`. `run` in a new directory re-validates, re-prices and re-executes every experiment from the beginning. There is no command that reuses a verified completed stage result. `write_once` on `plan.json` refuses an in-place resume, which is correct for create-once, but the new-directory path is a restart, not a resume.

**Evidence.** `VERIFIED-CODE`: `ops.recover` builds only an action list; `driver.run` has no `resume_from` or completed-result scan; the ledger is opened fresh in the new output directory. `VERIFIED-RUN`: I ran `status` on a completed demo (VERIFIED) but did not simulate a crash; the code path is unambiguous. The `INTEGRATION_ACCEPTANCE` records a 268 s 100-experiment run, so a restart costs minutes of synthetic compute and much more on real data.

**Root cause.** Create-once artifacts and a single output directory were prioritised over continuation. The `recover` docstring explicitly says a new directory with the same plan is the only safe action.

**References.** `docs/campaign_continuity_v001.md` (a different continuity object); `READINESS` R-15; `AGENTS.md`: "recover never resumes in place".

**Alternatives considered.** (a) Resume in place: refused, because it violates create-once and can mix two runs. (b) A new directory with a `resume_from` pointer and verified reuse: safe if every reused result is re-hashed. (c) Restart: current; safe but expensive.

**Recommended solution.** `RESUME_V001`: a new output directory, the same plan hash, a `resume_from` block (`run_sha256`, completed experiment ids, completed result hashes), and a preflight that re-verifies every reused result, spec and dataset. The driver skips an experiment only when all three stage results verify and its declared spec hash matches. It writes a `RESUMED_FROM` ledger row, re-runs the accounting and PBO over the combined set, and never edits the old run. `recover` returns this plan and the exact reusable set. A resume with a changed plan hash is refused.

**Expected benefit.** A crash does not cost the completed work. R-15 becomes operable at 100 runs on a real panel.

**Scientific risks.** A reused result must be byte-identical and from the same plan. A partial stage (for example, Crucible complete, Whetstone absent) must re-run the incomplete stage and every later stage. The resume must not reuse a result from a different campaign or a different spec.

**Effort** L. **Dependencies** S12-F05 (source binding), S09 (accounting), S14 (tests).

**Verification.** `test_resume_reuses_only_verified_results`; `test_resume_refuses_changed_plan`; `test_resume_refuses_changed_spec`; `test_resume_reruns_incomplete_stage`; `test_resume_never_edits_source_run`.

**Disposition** EXTEND. **Readiness** R-15, R-13.

### S12-F11 - The ledger's `selection` flag is never set (report-only)

**Severity** LOW. **Confidence** CONFIRMED. **Priority** P2. **Component** ledger observability.

`_append` defaults `selection=False` and no driver call passes `selection=True`. `Ledger.count` therefore reports `selected: 0` in every campaign, and `Ledger.configurations` (ledger.py:111) returns an empty list. The selection family is derived from `base_variants`, not from this flag. This is not a scientific error, but it is a misleading audit field and a dead API. **Recommendation:** set `selection=True` on the base Temper row for each experiment, or remove the field and the method; add a test that `ledger.selected` equals `trial_accounting.trials`. **Disposition** OPTIMISE. **Readiness** R-06.

### S12-F12 - Legacy Search can write into the live Armoury without provenance (report-only)

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** legacy bypass.

`search_v1/controller.py:105` (`_armoury`) calls `armoury_v1.memory.from_result` and appends to any `--armoury` path. The entry envelope (`ARMOURY_ENTRY_V001`) has no producer, conductor or schema-version field beyond the stage result's own classification. A Search V001 Crucible result and a Lab Crucible result are indistinguishable in memory. `armoury_v1.memory.ACTORS` allows only `AGENT_SUMMARY`/`SYSTEM_DERIVED`, but both paths use the same. `docs/operational_integration_v001.md` labels Search historical; the memory does not. **Recommendation:** `ARMOURY_ENTRY_V002` with `producer: {conductor, schema, fixture}`; `Memory.append` requires it; legacy commands print a `HISTORICAL_V001` banner and default to a legacy-only memory; `ops.index` labels legacy roots. **Disposition** EXTEND. **Cross-component** S11, S13.

### S12-F13 - Official records disagree about the 100-experiment run (report-only)

**Severity** LOW. **Confidence** CONFIRMED. **Priority** P2. **Component** documentation.

`INTEGRATION_ACCEPTANCE_2026-12-10.md` section 6 reports a 100-experiment run (268 s, 85 selection-family members, 54 candidates, 2 eligible). `INTEGRATION_VERIFICATION.md` says the 50-experiment run is the largest complete campaign and 100 was refused at a 300-run cap. `docs/operational_integration_v001.md` section 4.7 says "no 100-experiment campaign has run." `READINESS` R-15 relies on the acceptance record. I did not rerun the 100-experiment demo. **Recommendation:** date the verification record as pre-completion, correct the operating reference, and make R-15 name the acceptance artifact by hash. **Disposition** CORRECT THE RECORD. **Cross-component** S14, S15.

## 5. Readiness criteria assessment

### R-12 - One campaign entry point

- **Engineering capability:** `lab_v1` is the only module that runs a campaign; the legacy paths are stage sequencers and are labelled historical in `docs/research_lifecycle_v001.md`.
- **Internal mathematical verification:** the plan hash, reservation and ledger are internally consistent; the integrated test passes.
- **Synthetic operational evidence:** the 3-experiment demo runs the full chain; the acceptance record reports 10/50/100 rehearsals.
- **External empirical evidence:** none.
- **Status:** **PARTIAL**, not PASS. The conductor exists, but the lifecycle has two optional handoffs, a manual spec bridge and no executable adaptive child.
- **Internally resolvable deficiencies:** F01, F02, F04, F07, F09.
- **Required changes:** bind the Scout handoff; compile the card to specs; make the child a campaign experiment; make the consumer's refusal an exit-2 refusal; default to FIXED.
- **Internal acceptance evidence:** a card from a recorded Scout session compiles to three specs, the consumer builds a plan containing the handoff and spec-bundle hashes, the campaign runs and verifies, and a declared child from the first campaign runs as a second campaign with its trials in the same family.
- **Closure conditions:** the above plus one real-data campaign with a human M review. The human review is external.

### R-14 - Campaign pre-registration

- **Engineering capability:** `plan_sha256` binds the dataset, spec content, rules, selection, maximum PBO, confirmation procedure and range, optional investigation handoff and optional memory root.
- **Internal mathematical verification:** path independence is tested; `status` re-derives the plan body and the accounting.
- **Synthetic operational evidence:** `check`/`run` refuse a changed plan; the 3-experiment demo verifies.
- **External empirical evidence:** none.
- **Status:** **PARTIAL**, not PASS. The plan does not bind the Scout handoff, the source binding or the source files after the run; `status` does not detect source drift.
- **Internally resolvable deficiencies:** F01, F05, F06.
- **Required changes:** the V003 provenance block; `status` source re-hashing; the `max_experiments` rule.
- **Internal acceptance evidence:** the reproduced source-drift case returns `SOURCE_BINDING_CHANGED`; the consumer plan contains the exact handoff and spec-bundle hashes; a declared list cannot be truncated.
- **Closure conditions:** all of the above on the final commit in a clean checkout, with a whole-campaign re-derivation. That is engineering, not external.

### R-15 - Operability at 100 runs

- **Engineering capability:** `check`, `run`, `status`, `report`, `index`, `recover`, `resources`, `locks`, `diagnose`.
- **Internal mathematical verification:** the reservation is a deterministic upper bound; the 3-experiment run used 22 of 23 reserved stage runs.
- **Synthetic operational evidence:** the acceptance record reports a 100-experiment run in 268 s; the operating reference denies it; I did not rerun it.
- **External empirical evidence:** none.
- **Status:** **PARTIAL**. No resume; single-process; no real data; the 100-run evidence is inconsistent across records.
- **Internally resolvable deficiencies:** F10, F06, F07, F08.
- **Required changes:** `RESUME_V001`; complete `NOT_RUN` records; a refused build that exits non-zero; a confirmation error state.
- **Internal acceptance evidence:** interrupt a 10-experiment run after 5, resume into a new directory, reuse the 5 verified experiments, and re-derive the same plan hash and a complete accounting. Repeat on 100 in a clean checkout.
- **Closure conditions:** the resume acceptance plus a real-data 100-experiment campaign. The data is external.

## 6. Proposed work packages

### S12-WP01 - `LAB_CAMPAIGN_V003` provenance block

**Objective.** One approved object carries the Scout handoff, objective, spec bundle and source binding.

**Resolves.** F01, F05 (partly), R-12, R-14.

**Files.** `src/research/lab_v1/campaign.py`, `consumer.py`, `driver.py`, `__main__.py`, `tests/test_research_lifecycle_v1.py`, `tests/test_operational_integration_v1.py`, `tests/offline_inventory.json`.

**Architecture.** A V003 manifest adds optional `scout_handoff` and `source_binding` blocks; `_plan_value` includes them; `consumer.build` writes them from the recorded handoff and binding; `campaign-from-handoff` checks the handoff's campaign family, mode and minimum budget; `status` re-reads the handoff and binding and returns `SOURCE_BINDING_CHANGED` on a mismatch. V002 is unchanged and is refused for a non-synthetic fixture without a handoff.

**Contracts.** `SCOUT_HANDOFF_BINDING_V001 = {path, sha256, objective_sha256, binding_sha256, lane, accepted, deferred}`. `SOURCE_BINDING_V001 = {sha256, handoff_sha256}`. The plan includes both. The campaign result's `summary` includes `handoff_sha256`, `objective_sha256` and `binding_sha256`.

**Refusals.** `HANDOFF_BUDGET_MISMATCH`, `HANDOFF_FAMILY_MISMATCH`, `HANDOFF_MODE_MISMATCH`, `HANDOFF_CHANGED`, `SOURCE_BINDING_MISSING`, `SOURCE_BINDING_CHANGED`.

**Tests.** `test_handoff_is_in_plan`, `test_handoff_budget_mismatch_refused`, `test_handoff_family_mismatch_refused`, `test_changed_handoff_after_build_refused`, `test_v002_compatibility`, `test_non_synthetic_without_handoff_refused`.

**Acceptance.** The integrated lifecycle campaign's plan contains the exact handoff hash and the spec-bundle hash; all named tests pass; the offline inventory is updated with a real reason.

**Non-goals.** No change to the frozen stage schemas; no manifest generation from the handoff; no human review.

**Dependencies.** S01A, S04, S14. **Effort** M. **Priority** P0.

### S12-WP02 - Card-to-spec compiler and spec bundle

**Objective.** A validated card becomes three schema-valid, dataset-bound stage specs without hand-written JSON.

**Resolves.** F02, R-10, R-12.

**Files.** `src/research/lab_v1/spec_compile.py` (new), `consumer.py`, `campaign.py`, `__main__.py`, `docs/research_lifecycle_v001.md`, tests.

**Architecture.** `compile_bundle(handoff_experiment, dataset_manifest, template, out)` produces `crucible.json`, `whetstone.json`, `temper.json`, a `spec_bundle.json` with the three content hashes, the template hash and the compiler version. The template is a declared `SPEC_TEMPLATE_V001` with estimator, folds, embargo, horizon, portfolio, costs, inference method and baseline. The compiler fills only the card's mechanism, predictor, outcome, population, window, units, join key and expected N. It validates the panel columns, the availability and decision clocks, the unit match and the minimum N. It refuses an unknown field, a missing field, a mismatched unit, an unavailable predictor or an insufficient N. The consumer requires a bundle and binds its hash.

**Tests.** `test_compile_three_specs`, `test_unknown_predictor_refused`, `test_availability_after_decision_refused`, `test_unit_mismatch_refused`, `test_insufficient_n_refused`, `test_bundle_hash_in_plan`, `test_no_human_field_filled`.

**Acceptance.** A recorded Scout session compiles to three specs and runs a 3-experiment campaign; a missing measurement field is refused with a named code; the bundle hash is in the plan.

**Non-goals.** No new estimator, fold design or portfolio; no M review; no real data.

**Dependencies.** S01A, S04, S05, S06, S07, S08, S14. **Effort** L. **Priority** P0.

### S12-WP03 - Memory merge and snapshot

**Objective.** Campaign outcomes accumulate in the declared root without a manual copy.

**Resolves.** F03, R-11, R-12.

**Files.** `src/research/lab_v1/driver.py`, `campaign.py`, `ops.py`, `src/research/armoury_v1/memory.py`, tests.

**Architecture.** `driver.run` writes a local `armoury.jsonl`; at the end it calls `memory_merge(root, local)` with a create-once lock, keyed by `(hypothesis_id, result_sha256)`, and records the merge in the summary. The plan includes `memory.snapshot_sha256` (the last entry hash) and refuses a root that changes between check and run. `_prior` stores the brief body and the record hashes. `status` re-reads the merge block. A `memory-merge` command allows a review-before-write workflow.

**Tests.** `test_two_campaigns_share_root`, `test_merge_idempotent`, `test_conflict_same_key_refused`, `test_snapshot_change_refused`, `test_status_verifies_merge`, `test_merge_is_system_derived_only`.

**Acceptance.** The second campaign's `prior_failures` is non-zero after the first campaign's merge; a repeated merge adds nothing; a changed entry is refused.

**Non-goals.** No semantic search; no human judgment; no model opinion.

**Dependencies.** S11, S13, S14. **Effort** M. **Priority** P1.

### S12-WP04 - Executable adaptive child

**Objective.** A justified failure produces a declared child that runs as a new campaign with its trials in the same selection family.

**Resolves.** F04, R-12.

**Files.** `src/research/intelligence_v1/adaptation.py`, `src/research/lab_v1/campaign.py`, `driver.py`, `ledger.py`, `__main__.py`, tests.

**Architecture.** `ADAPTIVE_CHILD_V002` adds `comparison_family`, `hypothesis` and the campaign field set; `stage_runs_declared` is computed by `accounting.reserve`; `adaptive-child` builds a new `LAB_CAMPAIGN_V003` manifest with the child appended; the child's parent, variant and failure rule are recorded in a `campaign-children.jsonl` chain bound in the plan. The child is counted as one trial; the confirmation dataset is refused; the variant hash is re-checked.

**Tests.** `test_child_valid_experiment`, `test_child_ledger_accepted`, `test_child_reservation`, `test_confirmation_child_refused`, `test_new_manifest_required`, `test_variant_tamper_refused`.

**Acceptance.** A failed parent produces a child, the child campaign checks and runs, and the combined accounting counts both.

**Non-goals.** No in-place mutation; no automatic approval; no new dimension.

**Dependencies.** S01A, S09, S11, S14. **Effort** L. **Priority** P1.

### S12-WP05 - Resume, truthful admission and status

**Objective.** A crash does not lose completed work, and every state is reported truthfully.

**Resolves.** F06, F07, F08, F10.

**Files.** `src/research/lab_v1/ops.py`, `driver.py`, `campaign.py`, `consumer.py`, `__main__.py`, tests.

**Architecture.** `RESUME_V001`: a new output directory, the same plan hash, a `resume_from` block, verified reuse of completed stage results, a `RESUMED_FROM` ledger row, and a re-derived accounting. `max_experiments` below the list is refused; unrun experiments get `NOT_RUN` records. A refused consumer build exits 2 and writes no campaign. `status` compares the summary confirmation status with the file and ledger and returns `CONFIRMATION_ERROR`.

**Tests.** `test_resume_reuses_verified`, `test_resume_refuses_changed_plan`, `test_resume_reruns_incomplete`, `test_max_experiments_refused`, `test_unrun_recorded`, `test_refused_build_exits_2`, `test_confirmation_error_visible`.

**Acceptance.** Interrupt and resume a 10-experiment run; the plan hash is identical, the accounting is complete, and no result is re-executed unnecessarily.

**Non-goals.** No in-place resume; no lock removal; no deletion.

**Dependencies.** S09, S14. **Effort** L. **Priority** P1.

## 7. External dependencies

- A licensed, point-in-time, delisting-inclusive panel is required before any of these WPs can be tested on real data. This is external.
- A named human M review is required for a documentary claim. This is external and must never be drafted by an assistant.
- An authorised provider and spend are required for the Scout generation path. This is external.
- A real 100-experiment campaign and a clean-checkout reproduction on the final commit are external in the sense that they need the data and the owner's budget; the clean-checkout engineering test is internal.

## 8. Preserve

- One path-independent `plan_sha256`; `run` refuses any other hash.
- Create-once `plan.json`, `summary.json`, `confirmation.json` and stage results.
- The hash-chained ledger, including errors and repeats.
- Grouped PBO with declared families and no borrowed pass.
- One confirmation, first eligible in declared order, on a later disjoint panel.
- The `status` re-derivation of stage results, specs, dataset and accounting.
- The consumer's field-for-field copy and its refusal of a changed handoff.
- The refusal vocabulary and the `authorises: []` on every output.
- The integrated lifecycle test's use of real components, not manufactured results.

## 9. Cross-component notes for the principal

- **S01A:** the card's measurement plan is the input to the compiler; the `DIRECT_LLM` lane has no catalogue, so a compiled card from that lane may lack a source. The compiler should refuse rather than invent.
- **S04:** the campaign has two doors (`SCOUT_TO_LAB_HANDOFF_V001` via the consumer and `INVESTIGATION_HANDOFF_V001` via `manifest.handoff`). S04-F01 already requires binding the investigation handoff to the experiment. My F01 is the Scout side. The V003 manifest should require at least one bound handoff for a non-synthetic fixture and should not let a campaign use the Scout handoff to skip the M review.
- **S09:** the `selected` flag, the `max_experiments` truncation and the adaptive child's trial accounting interact with DSR/PBO. The child must be in the same selection family; a `not_measured` experiment must stay in the declared sensitivity.
- **S11:** the memory merge is the campaign's write path; the Armoury entry V002 (F12) is the provenance guard. The Jev packet and the Scout brief should read the merged records.
- **S13:** the legacy `search_v1 --armoury` path can write into the live memory root; the fix is an entry-level producer field plus a legacy banner. The consumer's `source_binding.json` is not signed; the source drift fix is an integrity check, not authentication.
- **S14:** every WP adds tests; `tests/offline_inventory.json` must be updated with a real review reason. The guarded acceptance must run the new tests in both CI platforms.
- **S15:** the owner journey still requires hand-written `specs.json` and `rules.json`; WP02 and a `campaign-from-handoff` template reduce this. The 100-run document conflict should be corrected before the owner reads R-15.

## Appendix A - Diagnostics performed

All paths are under `C:\Users\runni\AppData\Local\Temp\s12-audit` (outside the repository). Commands were run with `python -s`.

1. `python -s -m unittest tests.test_research_lifecycle_v1 -v` -> 6 tests, OK, 25.500 s.
2. `python -s -m src.research.lab_v1 demo --out <tmp>/demo3 --experiments 3` -> exit 0; 2 candidates; confirmation `CONFIRMED`; status `VERIFIED`; ledger 24 configurations, 20 records; budget used 22 stage runs of 23 reserved; execution order `EXP-A`, `EXP-C`, `EXP-B`.
3. `python -s -m src.research.intelligence_v1 loop-demo --out <tmp>/loop` -> exit 0; `inv1-handoff.json` has 2 experiments (`INV1-E01`, `INV1-E02`), `campaign.budget {max_experiments: 4, max_stage_runs: 9}`, `campaign.family pass_through`, no dataset binding, experiment specs are bare filenames.
4. `python -s -m src.research.lab_v1 campaign-from-handoff ... --rules '{"max_experiments":2,"max_stage_runs":1}'` -> exit 0; `status: BUILT`; `campaign_status: REFUSED`; `campaign.json` and `source_binding.json` written.
5. `campaign-from-handoff` with `--dataset` = the confirmation panel, `--campaign-id OTHER-2`, `--question "Different question"`, `--rules '{"max_experiments":2,"max_stage_runs":100}'` -> `BUILT`, `READY`; the handoff's declared budget, mode and family were not checked.
6. Plan-key probe: `C._validate` + `C._plan_value` on `consumer-ok/campaign.json` -> plan keys `authorises, campaign_id, dataset, experiments, fixture, question, rules, schema, selection`; no `handoff`, no `scout`, no `objective_sha256`.
7. Source drift: copy `demo3`, change `specs/whetstone_a.json` `minimum_ic` from 0.01 to 0.5, `campaign.status` before and after -> `VERIFIED`, `VERIFIED`; `campaign.check` -> plan hash `e9af0a74...` versus recorded `61cf6130...`.
8. Truncation: copy `demo3`, set `rules.max_experiments = 1`, `check` -> `READY`, 3 experiments, reservation 23; `run` -> 1 record (`EXP-A`), `declared_experiments 3`, `not_measured 2`, report headings only `### EXP-A`.

No provider call, credential read, data acquisition, full suite or 100-experiment demo was performed.

## Appendix B - References

1. Auer, P., Cesa-Bianchi, N., Fischer, P. (2002). Finite-time Analysis of the Multiarmed Bandit Problem. *Machine Learning* 47, 235-256. https://link.springer.com/article/10.1023/A:1013689704352. Accessed 2026-12-10.
2. Li, L., Jamieson, K., DeSalvo, G., Rostamizadeh, A., Talwalkar, A. (2018). Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization. *JMLR* 18(185):1-52. https://jmlr.org/papers/v18/16-558.html. Accessed 2026-12-10.
3. Snoek, J., Larochelle, H., Adams, R. P. (2012). Practical Bayesian Optimization of Machine Learning Algorithms. *NeurIPS* 25. https://papers.nips.cc/paper/2012/hash/05311655a15b75fab86956663e1819cd-Abstract.html. Accessed 2026-12-10.
4. Frazier, P. I. (2018). A Tutorial on Bayesian Optimization. arXiv:1807.02811. https://arxiv.org/abs/1807.02811. Accessed 2026-12-10.
5. Wald, A. (1947). *Sequential Analysis*. Wiley. Bibliographic record; no URL.
6. Anscombe, F. J. (1954). Fixed-sample-size analysis of sequential observations. *Biometrics* 10(1), 89-100. https://doi.org/10.2307/3001665. Accessed 2026-12-10.
7. Jamieson, K., Talwalkar, A. (2016). Non-stochastic Best Arm Identification and Hyperparameter Optimization. *AISTATS* 51. https://proceedings.mlr.press/v51/jamieson16.html. Accessed 2026-12-10.
8. Repository records: `reports/research_review_2026-12-09/04_portfolio_orchestration.md`, `06_architecture_usability.md`, `08_integration_review.md`, `10_target_architecture.md`, `reports/implementation_v001/LOOP_REGRESSION_AUDIT.md`, `INTEGRATION_ACCEPTANCE_2026-12-10.md`, `INTEGRATION_VERIFICATION.md`, `READINESS.md`, `docs/research_lifecycle_v001.md`, `docs/operational_integration_v001.md`, `docs/lab_v1.md`, `docs/campaign_continuity_v001.md`.

# Research OS implementation handoff from Phase A to Phase B

13 December 2026 · Proposed engineering sequence for the implementing agent · [Audited source ec33ce8](https://github.com/jarems421/ai-assisted-quantitative-research/commit/ec33ce8d84d9d6d205e091edb89cb2316b30e770) · [Audit package e762a07](https://github.com/jarems421/ai-assisted-quantitative-research/commit/e762a07d7aac57d35d71d6c7f7ee772a99616632)

## Assignment for the next agent

When the owner authorises implementation, work through the numbered steps below in order of dependency. Deliver a **small, reproducible synthetic path whose results are interpretable**, with executable regression tests and a frozen proposal for the next comparison. Preserve the existing route as historical evidence. Do not use a higher promotion rate as a correctness test.

The owner asked for this plan separately from execution. This document supplies design recommendations, not new policy, approval of thresholds, permission to spend calibration compute or authority to access protected data. Keep work offline on temporary synthetic EXP999 fixtures. No real campaign, live or paid provider, historical outcome access, order, paper operation or owner-only confirmation. Where an existing scientific rule conflicts with a proposed challenger, preserve the reference and implement the alternative only in a separately authorised, versioned scope. Never silently change the default.

**Start at step 00.** Do not repeat the Phase A corrective pass. [Both hosted checks passed](../phase_a_scientific_correctness/PHASE_A_REPORT.md#hosted-verification-closeout). The audit subsequently ran 516 focused tests and reproduced defects outside their assertions. The 2,583-test run predates the last guard repair. Keep those evidence sets separate.

### Reading and resumption order

1. Read [AGENTS.md](../../AGENTS.md), [programme state](../v1_implementation_final/PROGRAMME_STATE.md) and [implementation register](../v1_implementation_final/MASTER_IMPLEMENTATION_REGISTER.md). Treat branch and pass counts there as dated engineering history. Inspect actual HEAD and pending changes.
2. Read [Phase A §§11–16](../phase_a_scientific_correctness/PHASE_A_REPORT.md), [claim definitions](../../docs/scientific_claims_v001.md), [proposed protocol](../../docs/empirical/calibration_protocol_v001.md), [data readiness](../../docs/empirical/data_readiness_v001.md) and [pilot V003](../../docs/pilot_10_experiment_v001.md). Read findings before accepting any earlier “fixed” label.
3. Read [final review and W1–W6](FINAL_AUDIT.md), [41 findings](FINDINGS_REGISTER.md), [initial design](VISION_AND_PRINCIPLES.md), [architecture and traces](ARCHITECTURE_REVIEW.md), [methodological evidence](RESEARCH_REFERENCES.md) and [revised calibration review](CALIBRATION_REVIEW.md). Use [audit state](AUDIT_STATE.md) for commands, [original overlay](evidence/overlay.sha256) for provenance only and [checks.py](evidence/checks.py) as a counterexample catalogue.
4. Resume from the implementing agent's separate progress log. If absent, create one under reports alongside the new engineering work. Keep the audit evidence immutable. Record source SHA, work item, finding IDs, failing reproduction, affected claim, files, chosen resolution or explicit exclusion, tests and counts, remaining limitation, commit, push and CI links, and next action. Never mark a scientific hypothesis resolved by a software test.

### Scope and dependency decisions

| Destination | Required preparation | What may stay deferred |
|---|---|---|
| Diagnostic and analytical checks | 00, then the relevant failing fixture | Full pipeline, new estimators and external dependencies |
| Isolated method calibration proposal | 01–02, relevant 03–05 and 11–12. Validate truth and the measurement being tested | Irrelevant portfolio, source, programme and UI work |
| Reduced or full comparative calibration proposal | All common work plus every affected branch of 03–10 and 11–12. Demonstrate equivalence to the actual path | Excluded capabilities with enforced refusals and a stated loss of scope |
| Real historical proposal | Applicable evidence above, 06–10, external rights and measurement review at 13 | Forward efficacy and AI expansion |
| Forward or learning claims | 13 and the explicitly approved parts of 14, fresh observed outcomes | No retrospective substitute |

The original findings assign **22 and 38** to the common pre-calibration gate. Finding 40 must be resolved before any factor-dependence experiment. The intended representative comparison uses that generator, so address it with 38. Findings with disposition B block the affected experiment. Findings with C block real use and any simulation relying on that exact capability. D and E are research questions. H and I are regression protections. F is maintenance. J requires external evidence. No requirement to build the whole future laboratory before testing a single estimator.

Suggested first scope is one-day, fixed-policy, cross-sectional prediction with a frozen simple comparator, EWC under investigation, synthetic inputs and no economic verdict. Preserve the production thresholds. A proposed research-only evaluation of one stage must label its result as such. It must never manufacture campaign eligibility or skip mandatory gates in a production run.

## Wave 0 · Establish the baseline

### 00 · Reproduce and bound the work

1. Run the commands below from the repository root. Compare changes since ec33ce8 by path. If another agent has already fixed a defect, demonstrate the new behaviour and keep its regression. Do not revert concurrent work.
2. Preserve [checks.py](evidence/checks.py) at its audited version. It prints observations, including examples of bad behaviour. A zero exit code does not mean the defects have disappeared. For each affected example write an independent expected-value assertion in the appropriate test module. Record the original failing result before editing the implementation. If a helper later moves, port the case into the new tests without rewriting the historical script.
3. Repeat the two demo controls from [audit state](AUDIT_STATE.md). At the audited version the default produces no candidate and the incremental fixture produces exploratory confirmation on 70 IC dates. Its two survivors do not establish real five-member feasibility. Save the cause of every stop, not only the final count.
4. Decide the earliest affected boundary for each new field or semantic change. Prefer existing registries, dataset, conductor, memory and status paths. Use a new version when identical input bytes would otherwise acquire a different scientific meaning. Specify which old records are fully replayable, byte-checkable only or refused. Do not rewrite old manifests, anchors, experiments or outcomes.

```powershell
git status --short --branch
git branch --show-current
git remote -v
git rev-parse HEAD
git diff --stat ec33ce8..HEAD
$env:PYTHONNOUSERSITE = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
python -m src.research.offline_checks --inventory
python -Bu reports/independent_system_audit/evidence/checks.py
```

**Exit evidence** — A dated before/after matrix, current source and dependency identity, scope exclusions, a test location for each affected defect and unchanged historical controls.

## Wave 1 · Make every calibration observation trustworthy

### 01 · W1 · Preserve scientific states end to end · Findings 22, 37, 39

**Files** — [claims](../../src/research/lab_v1/claims.py), [contracts](../../src/research/lab_v1/contracts_v003.py), [ledger](../../src/research/lab_v1/ledger.py), [programme](../../src/research/lab_v1/programme.py), [driver](../../src/research/lab_v1/driver.py), [status](../../src/research/lab_v1/campaign.py), [memory](../../src/research/lab_v1/memory.py), [taxonomy](../../src/research/intelligence_v1/taxonomy.py), [Forge Hall](../../src/research/workstation/web/app.js).

1. Derive a matrix of outcomes emitted by each gate version and allowed by each writer, reader, validator, summary, recovery path and UI. Distinguish scientific outcome, claim grade, execution status, evidence sufficiency and promotion eligibility. Keep the existing schema registry authoritative. Reuse the canonical status definitions, with version-specific subsets and explicit success cases.
2. First test the three V005 cases below with all preceding conditions met. Then test missing estimate, missing interval, point-only historical rules, unsupported direction, failed programme gate, exploratory success, formal success, unresolved persistence, insufficient periods, invalid data, operational failure and a genuine interruption. Verify boundary equality and invalid or inverted intervals. An unknown status must fail validation without ever becoming success.
3. Update writers and readers together. Preserve estimate, signed interval and basis, units, declared magnitude, design power, periods, paired test, programme index, version, and original classification. Re-derive the status from bound inputs. Confirm that a valid inconclusive result consumes the accessed panel exactly once and can be replayed without another decision. A failure after access must remain spent.
4. Keep V004 re-derivation frozen and V005 joint control intact. For new methods distinguish a missing required interval from an older rule that allowed a point estimate. Preserve separate non-promoting states in memory. Do not translate a failed increment into economic falsification. Never pass these outcomes into Battle as confirmed.
5. Expose short reason and grade on existing cards, with full detail on demand. Test badges using fixture data and local browser views. Keep the retro layout. Fix stale comments in accounting and paired comparison code when touched. Avoid unrelated UI work.

| Observed IC | 95% interval | Declared comparison .10 | Expected operational handling |
|---:|---|---|---|
| .12 | [.08, .16] | SUPPORTED_AT_POINT_ESTIMATE_NOT_CONFIDENCE | Recorded, non-promoting |
| .05 | [.04, .06] | EVIDENCE_AGAINST_DECLARED_MAGNITUDE | Recorded, non-promoting |
| .08 | [.06, .11] | MAGNITUDE_UNCERTAIN | Recorded, non-promoting |

**Accept** — Round-trip every case through the actual recorder, journal, campaign.status, memory, resume and surface. Tampered grade, p-value, interval and outcome must fail re-derivation. Use test_claim_grade_v1, test_programme_v1, test_status_rederivation_v1, test_memory_record_v2, test_workstation_v1 and test_battle_lab_bridge. No unexpected ERROR or retry of an accessed panel.

### 02 · W1 · Establish truth before measuring gates · Findings 38, 40

**Files** — [harness](../../tools/calibrate_campaign.py), [demo generator](../../src/research/lab_v1/__main__.py), [inference tests](../../tests/test_inference_v2.py), [acceptance chain](../../tests/test_integration_acceptance_v1.py).

1. Write a proposed case matrix with latent mechanism, observable proxy, cross-sectional truth, comparator advantage, executable truth, source validity, intended failure, expected stage reachability and permitted claim. Represent unknown, unmeasured, structurally impossible and invalid separately. Keep truth outside the engine input.
2. Separate six minimum controls — global null, predictive parity with a simple rule, incremental prediction, independently viable implementation, useful prediction erased by costs and contaminated measurement. Add partial nulls where only one component of the joint claim is true. Distinguish association driven by a common cause from causal evidence. Hold features, baseline menu and innovations fixed when changing just costs. Hold costs fixed when varying predictive strength.
3. Derive expected outcomes independently from known equations and small hand-built mark ledgers. Never set truth by asking whether the engine passed. For stochastic alternatives freeze distributions and tolerances before observing results. A single favourable realisation cannot certify power.
4. Retain the old panel test as a location/scale invariance control. Reproduce identical rank IC at loading 0 and .7 on the same innovations for T=60 and 250. Construct heterogeneous or sector loadings and persistent entity residuals. Use independent factor streams on feature and target sides for a true null. Inspect realised rank covariance, within-group dependence, temporal persistence and marginal null direction. A common additive shift cannot exercise rank dependence.
5. Add one output per assigned case and stage with seed and generator version, IDs and parent, eligibility, available and mature rows, chosen comparator, fold parameters, costs, truth, classification, p and CI basis, thresholds, elapsed time and reason for missing output. Persist fatal failures at assignment level. Reconcile expected assignments to attempts, including refusals and crashes. Join downstream flags by candidate ID before aggregation.
6. Separate smoke fixtures from full campaigns. Require an explicit proposed job count and output destination for a later run. The current 200 pairs across five controls would schedule 1,000 demo trials. Do not run that default. Provide a no-execution count and budget review before dispatch.

**Accept** — Deterministic fixtures isolate the intended differences, truth variables never enter features, a seeded failure remains in the denominator, and different candidates passing different gates cannot create a fictitious winner. No main calibration during engineering.

## Wave 2 · Make the evaluated policy match the declared policy

### 03 · W2 · Align clocks, folds and inference capacity · Findings 15, 20, 21

1. Trace [feasibility](../../src/research/lab_v1/feasibility.py), campaign._design_feasibility, _confirmation_folds, _design_refusal and driver.run through [Whetstone](../../src/research/whetstone_v1/engine_v2.py) and [inference](../../src/research/lab_v1/inference_v2.py). Keep ec33ce8's generated confirmation fold union. Selection folds are intentionally disjoint.
2. Share the classification floor of 36 with paired EWC even under HAC or block primary. Preserve the 24-period descriptive floor. Apply the primary 36 floor for every allowed campaign method. Recompute minimum_panel_days, failure reasons and reported binding test. Do not hard-code the favourable example.
3. Count actual scheduled decisions, chronology, train purge, embargo, distinct folds and adequate rows using only allowed preflight metadata. Compare dates on the declared market schedule. Keep score-dependent missingness unknown at planning time. At evaluation record scheduled, mature, valid primary, and shared nonconstant comparator dates. Refuse to promote an insufficient pair. Do not inspect protected outcomes to improve design.
4. At 250 dates verify 78 scheduled slots and theoretical spaced counts 78, 39, 26, 16, 4 and 2 for horizons 1, 2, 3, 5, 20 and 40. For h=3 HAC and block presently pass the structural check with only 26 pairs. Require refusal. Include 23/24/35/36 paired boundaries and h=5 around 901 dates. Verify intervals, early closures, missing dates and repeated folds cannot inflate counts.
5. Exercise owner-facing check, direct run, init, handoff, adaptive child and resume with temporary fixtures. Prove an impossible design stops before stage work or access. Test valid geometry with insufficient cross-sectional variation as a separate unresolved outcome.

**Accept** — test_feasibility_v1, test_lab_v1, test_whetstone_v2 and integration tests agree on the same schedule. Include a complete synthetic multi-entity contract test beyond the reduced one-entity helper. Keep synthetic exemptions explicit and separately test refusal logic.

### 04 · W2 · Repair model fitting and comparator selection · Findings 12, 15, 18

1. Start with [outer tuner](../../src/research/whetstone_v1/tuning.py), driver selection and confirmation tuning, engine_v2._tune, _fit and evaluate. Make a four-fold ridge fixture with alphas 1, 10, 100 and 1,000 on data where forecasts differ. Compare each fitted model and prediction with independent train-only fits. Before repair all resolve to 1.
2. Create an unambiguous selection rule for fixed parameters, externally selected per-fold parameters and internal tuning. Validate length, order and exclusivity. Reject ambiguous combinations. Use the actual outer index and record realised parameters plus the training cutoff. Do not introduce a second search. Changing fold j's setting should leave the other fixed-fold fits unchanged.
3. Mutate future labels, late publications and test-period feature scaling. Earlier training, tuning and predictions must be invariant except permitted same-decision cross-sectional inputs. Include inner validation purge and different selection and confirmation fold counts. Confirmation retunes only when the frozen procedure specifies it.
4. Keep evaluation-row RMSE choice as an identified audit reference. For the proposed primary contrast freeze one deployable simple comparator or a training-only selection rule. Recalculate predicted return units from training data. Test a rank winner different from the RMSE winner, negative ranks, ties, missing predictions, and a constant baseline. No shared IC means unresolved. A positive point estimate alone is descriptive.
5. Retain within-date centred MSE and rank IC as different losses, with coverage, raw errors and date weights. Separate information, increment, simple-rule performance and net implementation in the result. For a future claim of superiority over every comparator require the prespecified full set and valid component tests. Never pick the weakest after evaluation.

**Accept** — Parameter receipts, independent fits and saved forecasts agree through both stage paths. Exact parity cannot support improvement. A rank reversal does not change the frozen comparator. Use test_whetstone_v2, test_lab_v1, test_selection_v3 and test_status_rederivation_v1.

### 05 · W2 · Validate the scope of statistical claims · Findings 11, 14, 19, 29, 30

1. Document the estimand, alternative, sampling unit, sidedness, null distribution, minimum meaningful effect, prospective scale, rejection and refusal rules for each contrast. Do not conflate detectable and worthwhile. Preserve signed confidence limits. Distinguish evidence that an effect is below a margin from a noisy estimate near zero.
2. Reproduce the Gaussian projection reference analytically and the [bounded lag-two stress](evidence/checks.py) independently. X at t equals .85 times X at t−2 plus independent Gaussian noise scaled by sqrt(1−.85²). The marginal lag-one correlation is zero. At T=60 the audit observed 543/2,000 raw two-sided rejections and 256 admitted positive rejections. These are stress observations, never targets to optimise. Use this exposed world for development only. Do not promise that changing a persistence cutoff repairs all dependence.
3. Keep current EWC as a method under test. Restrict unsupported formal claims. Compare method-specific intervals and p-values at zero, near-zero variance and boundary effects. Distinguish conditional coverage after gating from all-assignment coverage. For block bootstrap the smallest positive two-sided step is 2/B. Do not interpret zero tail counts as unlimited precision. Return unresolved for unsupported thresholds or require an independently validated tail calculation.
4. For [Crucible](../../src/research/crucible_v1/estimators.py), define supported designs for independent rows, one ordered series and one clustering axis. Check few clusters, common date shocks, firm persistence, placebo exchangeability and controls. Use analytical design cases. Restrict unsupported designs rather than pretending global outcome permutation, HC3 or row-count power resolves joint dependence. Compare a date-score or multiway alternative only in the relevant study.
5. Preserve V005 max(primary p, paired p), missing-component refusal, signed direction and actual allocated alpha. Check zero, primary-only, paired-only and both-positive cases. The maximum protects a conjunction under component validity. It does not test profit or a meaningful margin. If formal wording claims an effect above a margin, require a separately specified test against that margin at the allocated error level, otherwise cap wording at positive prediction.
6. Recompute planning power at the registered attempt index using projected shared dates, conservative variance and both component requirements. Record the model used and uncertainty. Do not infer joint power by multiplying marginal powers without a dependence argument. Report declared power separately from empirical operating characteristics. Test q/[i(i+1)] at slots 1, 10, 100, 1,000 and the first numerically unsupported tail. Fail closed on nonfinite results.

**Accept** — test_inference_v2, test_crucible_v1, test_claim_grade_v1 and test_status_rederivation_v1 cover method and claim compatibility. A method with known distortion can enter calibration as an explicitly unvalidated comparator. It cannot supply a previously certified truth label.

## Wave 3 · Establish an investable data path where needed

### 06 · W3 · Prevent future-conditioned membership and labels · Findings 03, 04, 06, 08, 09, 33

1. Trace [ingest](../../src/research/lab_v1/ingest.py) → [PIT](../../src/research/lab_v1/pit.py) → [features](../../src/research/lab_v1/features.py) → [population](../../src/research/lab_v1/population.py) → [eligibility](../../src/research/lab_v1/eligibility.py) → [Crucible preparation](../../src/research/crucible_v1/data.py) → Whetstone. Record observation, release, vendor availability, retrieval, ingestion, feature availability, decision, entry and maturity separately. Check the latest required clock for a joined feature and identity.
2. Bind permitted predictors, controls and population filters to reviewed column roles and clocks. Deny outcome, target-realisation, future delisting, adjusted level and derived aliases as decision inputs. Test falsely static declarations and arbitrary as_of=date. Where derivation provenance is unavailable, allow only an explicitly reviewed field list. Test the dividend-winner case from finding 03.
3. Materialise the decision roster before joining future outcomes. Separate known-at-decision filter eligibility, prediction rows, mature label mask and continuous marks. Preserve missing reasons and denominator counts. Apply this to base datasets, feature and population slices, selection, confirmation and adaptive rebuilds. A blank tail must not drop a security from an earlier rank. Do not fill missing outcomes with zero.
4. A slice ending January 15 must not expose a January 18 label to selection. Test labels that mature exactly at, just before and after the admissible cutoff. Purge by actual maturity before each fit. Change all later releases, labels and exit values and compare earlier membership, feature values and eligible scores. Compare semantic values separately from whole-file hashes that must change.
5. Define date-only availability explicitly. Do not invent midnight or rely on the host zone. Test UTC conversion, early close, holidays, DST, late filing, late vendor receipt, stale first release with a fresh revision and a revision to an older economic period. Preserve FIRST_AS_OF as earliest retained under declared completeness. A real first release needs external evidence.
6. Require full eligible replay for new studies on both selection and confirmation. Carry legacy non-replay status through wrappers and child slices. Verify byte-only records remain inspectable without admitting them as current evidence. Keep confirmation preflight structural and avoid revealing protected values.

**Accept** — test_features_population_v1, test_pit_dataset_v1, test_pit_provenance_v2, test_pit_eligibility_v1 and test_lab_v1 plus an integrated roster-to-score fixture. Reconcile counts, exclusions, changed-input hashes and refusal causes. A prediction-only synthetic study bypassing these builders must explicitly disclaim testing them.

### 07 · W3 · Reconcile shares, trading and wealth · Findings 05, 07, 16, 17

1. Trace pit._derive, [dataset.build_forward_target](../../src/research/lab_v1/dataset.py), [handoff](../../src/research/lab_v1/handoff.py), [Temper](../../src/research/temper_v1/engine.py) and its contract. Specify price basis, split factor, cash units, entitlement date and settlement timing. The adaptive next-price ratio alone cannot certify a total-return target.
2. Create an independent share-and-cash ledger. A later two-for-one split must leave the earlier dividend return near .0109601038241, not .0209202036641. Test reverse splits, same-date dividends, multiple actions and cash already on the adjusted basis. Require explicit units or reject. Avoid adjusting twice.
3. Bind the session grid and security-class continuity. Include an omitted session across all assets, a single suspended security, ticker change, incompatible successor, delayed delisting and total loss. Model the holder entitled to each payoff. Verify a rebalance cannot transfer a terminal liability to a new position. Where unsupported, return a named refusal before using performance.
4. Preserve the observation-close target. Add or specify a separate versioned executable target from actual entry through the declared exit, including distributions and terminal rights. For D+1 entry test the isolated D→D+1 jump and D+1→D+2 jump. Verify no second lag, hard-coded target basis or off-by-one maturity. Bind target, return basis and holding policy into the hash and propagate them to memory.
5. Check expiry leaves valid marks, scheduled exits, no return across a missing session and turnover on liquidation. Test ordinary long, short, leveraged and cash residual books. The audit's two-name long example must give .04 first net return and approximately −.00048077 next, given its exact costs. Verify per-side versus combined cost units, borrow until actual exit, financing, net NAV drift, final liquidation convention and benchmark membership independent of remaining forecasts.
6. Require independent NAV and per-name contribution reconciliation under predeclared rounding tolerances. Add matched frictionless, costly and implementation-constrained cases. Compare gross return, commissions, slippage, financing, borrow, turnover, cash, mark-to-market wealth and compounded net return separately.

**Accept** — test_temper_v1, test_temper_v2, test_pit_provenance_v2, test_adaptive_dimensions_v1 and integrated handoff tests. Preserve DRIFT, prior timing controls and the economic restriction until exact alignment passes. No claim of actual capacity, fills or available borrow follows from fixtures.

## Wave 4 · Protect selection and scarce confirmation evidence

### 08 · W4 · Make selection diagnostics interpretable · Findings 25, 26, 27, 28

1. Trace [PBO](../../src/research/temper_v1/pbo.py), campaign._build_pbo, [accounting](../../src/research/lab_v1/accounting.py), driver._final_evaluate and declaration-order nomination. Record declared, attempted, completed base, profitable, comparable and eligible sets separately. Include rejected trials and prior reservations without inventing missing returns. Keep stress variants out of base-family counts.
2. Verify fixed risk/cost identity, common dates, truncation and block sizes. Preserve five comparable survivors for the real reference. Four of five remains unassessable. Do not pool families. Verify centre inclusion with uniform ranks gives .5, .6, .5 for 4, 5, 6. Report dependent split dispersion only.
3. Distinguish exact duplicate paths from different paths with identical Sharpe. Test the five permuted columns in checks.py, reversed order, near ties and constant splits. For an approved corrected version use a predeclared indeterminate outcome when ranking is uninformative. Preserve the historical computation. Do not choose a tie convention to improve promotion.
4. Independently calculate DSR for fixed moments with raw kurtosis and consistent per-period units. Test single trial, zero dispersion, serial dependence, correlated variants, one missing strategy and mixed portfolio families. Keep declared count and observable dispersion explicitly separate. Distinguish sensitivity from a valid familywise probability.
5. In synthetic comparator studies only, retain shadow histories of all scientifically executable rules regardless of upstream survival. Never add them to the real PBO matrix. Compare survivor and oracle dispersion, common periods and the future result of the actual first-eligible nominee. Keep data-invalid cases unmeasured.

**Accept** — test_selection_v3, test_temper_v2, test_lab_v1 and status replay reconstruct set membership, ordering, missingness, trial accounting and outcomes. Whether either veto adds value is a Phase B comparison.

### 09 · W4 · Bind independent exposure and recovery · Findings 23, 24, 31

1. Reproduce [programme](../../src/research/lab_v1/programme.py) key-cap cases. Two disjoint 50,001-key panels must have zero common keys. A 50,000-key subset of 50,001 must have containment one. Test 49,999/50,000/50,001, changed metadata, renamed files, row order, widening, aliases, partial overlap and neighbouring windows sharing label realisations.
2. Use an exact deterministic intersection or verified sorted merge at scale. A sketch may accelerate lookup but cannot adjudicate an uncertain match. Store evidence of matched counts and identity policy without exposing protected rows. Distinguish the existing reuse threshold from the stricter no-overlap claim for independent evidence. Share exact logic with [adaptive children](../../src/research/lab_v1/adaptive.py).
3. Bind real or formal entry points to a reviewed programme and prior exposure lineage. Inventory CLI, library, handoff, workstation, adaptive and resume routes. Keep unbound legacy synthetic paths labelled. A fresh root or campaign ID cannot confer new statistical independence. Include prior manual exposure, mechanisms and overlapping economic dates in review.
4. Move registration and access checks and their journal transitions into the same critical section, or formally exclude concurrent writers with an enforced single-writer path. Test two writers racing on the same panel, duplicate registration, stale state, crash before access, crash after access and before recording, and recovery after recording but before summary.
5. Reconcile slot index, reserved trials, parent lineage, panel state, one outcome and anchor during resume. Never release ACCESSED or retry an uncertain access. Check which failures count against the current registration-based alpha rule. Any different spending convention belongs to an explicitly separate experiment.

**Accept** — test_programme_v1, test_adaptive_v1, test_adaptive_dimensions_v1, test_run_anchor_v1 and test_status_rederivation_v1. Require exactly one permitted writer and no repeated completed investigation. Report throughput and peak memory at the cap. Do not claim global independence from key matching alone.

### 10 · W4 · Integrate the repaired route

1. Build a temporary synthetic source fixture through derivation, PIT construction, dynamic membership, measurement, V002 handoff, V003 plan, preflight, synthetic execution and status. Exercise init independently. Use the actual baseline menu and five comparable base configurations for a representative family. Keep the historical minimal demo separate.
2. Include a clean positive case, parity, costly prediction, delayed label, insufficient paired dates, an underfilled family, one non-promoting interval result, corrupted receipt and interrupted resume. Assert stage counts, inferred status, programme exposure, memory and UI agree. Verify no unapproved acquisition or transport. Do not create an owner-only Test or a real approval.
3. Compare re-derived decisions and canonical scientific bytes in a clean checkout. Keep timestamps and allowed environment metadata separate. Test unresolved states alongside successful outcomes. Keep Ed25519 as the sole anchor and UNANCHORED explicit. Record any excluded route.

**Accept** — Reproduce the full route on declared fixtures or identify the precise unconnected boundary. A demo-only chain cannot close a source-to-confirmation integration claim.

## Wave 5 · Prepare the decision to start Phase B

### 11 · W5 · Freeze the comparison proposal · Findings 10, 13, 25, 32

Translate the [calibration review](CALIBRATION_REVIEW.md), [architecture trials](../../docs/empirical/architecture_trials.md) and [study designs](../../docs/empirical/studies.md) into a versioned proposal. Do not execute the main simulations yet.

1. Freeze the reference as actually implemented, the corrected version, and one lean challenger. For material invalidity compare the old procedure only as an exposed diagnostic. Keep all integrity constraints common. Vary one policy at a time in development and freeze one combined challenger before validation.
2. For sequential versus parallel Crucible, use linear, square, pure interaction, confounded, attenuated proxy, regime switch and wrong-sign examples. Keep the research question fixed. A failed marginal slope can be correct even when a predictive alternative would succeed.
3. For baseline-first versus mandatory increment, compare simple-only parity, useful model improvement and improvements lost to turnover. Independently label prediction, incremental improvement, standalone net return and overlay utility. Include any alternative nomination in the search denominator.
4. For sparse versus dense scoring, compare the actual generated windows with chronological rolling predictions trained only on matured observations. Keep the full policy frozen. A denser calendar may increase information but does not guarantee independent observations.
5. For PBO and DSR, compare current vetoes against diagnostic-only use under matched search, disagreement and future regret of the actual nominee. For fixed versus UCB ordering test both equal resource truncation and full completion. Preserve unsuccessful assignments and adaptive child exposure. Pass fractions alone are not expected research utility.
6. Define partial and global nulls, economically meaningful margins, exact error family and spending rule. Compare registration spending against an explicitly frozen finite nomination budget only if authorised. Do not replace FWER with an FDR method on the assumption they offer the same guarantee.
7. Predeclare independent replication units, paired seed allocation, development/validation/challenge separation, challenge creator, allowed analyses, uncertainty, stop rules and irreversible handling of exposed challenge cases. Keep the audit diagnostics development-only. Use independent implementation or explicitly disclose internal stress validation.
8. Budget by decision precision. At true size .05 the probability of meeting the proposed one-sided 95% upper limit below .06 is about .56 at 1,825 draws and .982 at 7,300. Do not spread an acceptance budget evenly over an unbounded grid. Use paired objective-level comparisons and whole-world resampling. Distinguish false promotion per programme, non-entry, abstention, conditional coverage, power per assignment, timing and net utility. Report precision for each mandatory domain.
9. Prepare counts for isolated, reduced, full and held-back worlds independently. The existing proposal caps them at 250,000 isolated, 2,000 reduced and 200 full in total across stages, with 72 hours on eight workers. These are proposals, never implied spending authority. Bound runtime using measured setup and fixture costs, worker memory and contention. Put representative throughput measurement in the first authorised tranche. No unsupported extreme-tail certification from ordinary draws.

**Accept** — A reviewer can reconstruct exactly what is compared, how a result changes a decision, what each world costs, what remains untested and what happens on failure. The protocol specifies the smallest useful operating domain and lists economic values that require an owner decision.

### 12 · Release verification and stopping point

For every meaningful code unit run focused tests first, inspect staged changes, commit only relevant files and follow repository push rules. Maintain the reviewed inventory when tests change. The following are release checks, not permission for raw-data tests. Check the current workflows for changes first.

```powershell
python -m unittest tests.test_claim_grade_v1 tests.test_feasibility_v1 tests.test_inference_v2 tests.test_whetstone_v2 -v
python -m unittest tests.test_features_population_v1 tests.test_pit_provenance_v2 tests.test_temper_v2 tests.test_programme_v1 tests.test_selection_v3 -v
python -m unittest tests.test_status_rederivation_v1 tests.test_integration_acceptance_v1 tests.test_lab_v1 -v
python -m src.research.offline_checks --inventory
python -m unittest tests.test_offline_checks.GuardTests -v
python tools/guarded_shards.py --jobs 4
python -m src.research.public_checks
git diff --check
git diff --cached --check
git diff --cached --stat
```

Include the other named tests for each touched package. Use the guarded workflow and platform-specific checks in [offline verification](../../.github/workflows/offline-verification.yml) and [public synthetic checks](../../.github/workflows/public-synthetic.yml). Record command, platform, SHA, tests run, skips, failures, errors and forbidden operations. Do not silently drop slow or failing modules. Verify hosted job conclusions on the exact implementation SHA. A different commit's green CI cannot close that row.

Prepare one exit report with the following table completed for each intended study. Use pass, fail, explicitly excluded, external or unresolved. An exclusion requires an enforceable scope restriction, the missing capability and the resulting narrower claim.

| Evidence required | Decision |
|---|---|
| Common states, truth, denominator and reproducible inputs | Any material mismatch blocks the proposed main comparison |
| Relevant date, sample, estimator, comparator, accounting and exposure properties | Affected cell remains closed until repaired or removed before freeze |
| Reduced/full fidelity for any surrogate claims | No extrapolation beyond the implementation actually verified |
| Valid method domains and known failure worlds | Admit failures for diagnosis, refuse them as certified inference |
| Frozen alternatives, precision, runtime, independent challenge and stop criteria | Submit a bounded request with counts and scope, no automatic launch |
| Exact source, clean diff, guarded checks and both hosted workflows | Report pending or failed checks explicitly |

Answer the six [Phase A checkpoint questions](../phase_a_scientific_correctness/PHASE_A_REPORT.md#16-decisions-requested-at-the-checkpoint) with evidence. Recommend a scope for owner approval. Preserve the predictive-only restriction unless an executable contract passes. Keep one day provisional and two days a thin sensitivity. Keep PBO policy unchanged until the comparison earns a change. **Stop here for the calibration decision.** A small, truthful path can be ready even when richer paths remain closed. Passing software checks does not authorise market research.

## Later work · Keep off the critical path unless the scope requires it

### 13 · W6 · Real measurement and forward readiness · Findings 02, 36, 41

1. Before real history, require actual rights, a dated source denominator, point-in-time identity, included exits, genuine vintage evidence, calendar, timing, unambiguous settlement and owner review. Follow the [first-run worksheet](../../docs/empirical/first_run.md). Sample rejected and accepted measurements blind to results. A documented unavailable route remains a blocker specific to that route.
2. Before a Battle-connected experiment, reproduce the scaffold failure with [init defaults](../../src/research/lab_v1/init.py), [bridge](../../src/research/lab_v1/battle_bridge.py) and [Battle contract](../../src/research/battle_v1/contract.py). The default tie_break, tie_limit_share and cost_basis are rejected. Preserve frozen V001 payloads and V003 bindings. Specify a versioned mapping that proves equivalence or refuses unsupported semantics. Never silently discard per-side costs, financing or tie policy.
3. Reconcile [paper valuation](../../src/research/battle_v1/paper.py) against independent multi-day cash and holdings under nonzero costs, gross versus net drift, benchmark and borrow. Distinguish frozen exposure from an updating signal. Check issue time, source binding, as-of, horizon maturity, delayed or revised marks, missing prices, forecast grid and scoreboard family.
4. Validate [monitoring](../../src/research/battle_v1/monitoring.py) on stated assumptions, fixed looks, stopping and cross-strategy selection. Keep alerts descriptive where assumptions fail. Use test_battle_v2, test_battle_lab_bridge and test_battle_integrity_v3. No prospective performance conclusion until truly future observations mature under separate authorisation.

### 14 · W6 · Measure discovery and learning · Findings 01, 34, 35

1. Capture assigned objective, candidate pool including rejections, source blockers, generation context, prompt and version, cost, owner minutes, decision before advice, decision after advice and evidence that changed it. Reconcile with [Scout](../../src/research/lab_v1/scout.py), [evaluation](../../src/research/intelligence_v1/evaluation.py) and [retrieval](../../src/research/intelligence_v1/knowledge.py).
2. Compare owner checklist or direct generation against independent criticism and separately randomised retrieval. Hold allowed information, budget and grading fixed. Blind reviewers, sample apparent agreements and rejected ideas, and leave unavailable human endpoints unscored. Check economic duplication, coverage of unusual mechanisms and leakage from historical knowledge.
3. Retain old methods in memory with version and applicability. Test conflicting and obsolete records, scope of negatives and explicit reopening reasons. Measure useful corrections, harmful suppression, failure recurrence, time saved and defensible decisions per assigned objective. A relevant retrieval or second prompt proves transmission only.
4. Keep [Jev](../../src/research/intelligence_v1/jev.py) advisory. Verify referenced evidence entails each conclusion, compare no-advice controls and test fixture budgets, refusals and replay. Real providers, independent ratings and later objective cohorts require their own permissions. Do not add providers or graph infrastructure on speculative benefit.

## Finding coverage and implementation checkpoints

This table assigns each registered finding exactly one primary step. Other steps may consume its evidence. The [findings register](FINDINGS_REGISTER.md) remains authoritative for severity, confidence, conditions and dispositions.

| Step | Primary findings | Evidence to retain |
|---|---|---|
| 01 | 22, 37, 39 | State round trips, refusal and recovery examples |
| 02 | 38, 40 | Independent truth cases, generator diagnostics and assignment counts |
| 03 | 15, 20, 21 | Actual fold union, shared-date boundaries and execution refusals |
| 04 | 12, 18 | Per-fold oracle predictions and comparator identity |
| 05 | 11, 14, 19, 29, 30 | Dependence restrictions, component and programme tests |
| 06 | 03, 04, 06, 08, 09, 33 | Future perturbation, vintage and replay receipts |
| 07 | 05, 07, 16, 17 | Share and settlement ledger, executable clocks and net NAV |
| 08 | 26, 27, 28 | Rank conventions, ties, dispersion and search accounting |
| 09 | 23, 24, 31 | Exact overlap, writer isolation and interruption tests |
| 11 | 10, 13, 25, 32 | Frozen alternative policies and matched decision metrics |
| 13 | 02, 36, 41 | External data requirements and prospective compatibility |
| 14 | 01, 34, 35 | Later controlled discovery, advice and memory evaluation |

Use steps 00, 10 and 12 as cross-cutting checkpoints. The audit estimated W1 and W2 at 2–4 focused days each, W3 at 4–8, W4 at 2–4 and W5 design at 3–6. These are rough planning ranges for the relevant scope, excluding execution, external dependencies and review. Re-estimate after reproduction. Do not turn them into a reason to build every branch before obtaining evidence.

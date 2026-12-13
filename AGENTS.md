# Repository instructions

This is the current rulebook. The full dated history, including every earlier rule and
disposition, is in `docs/history/agent_rules_2026.md`. History is evidence, not current
authority. Read the programme register before a new research or engineering wave.

## Scientific correctness programme: Phase A checkpoint (2026-12-12)

- `reports/phase_a_scientific_correctness/PHASE_A_REPORT.md` is the Phase A record. It stops for independent scientific review. No real campaign, provider call or Phase B calibration is authorised by it.
- Claim semantics are in `docs/scientific_claims_v001.md`; the proposed Phase B protocol is `docs/empirical/calibration_protocol_v001.md`; data routes and blockers are in `docs/empirical/data_readiness_v001.md`.
- `src/research/lab_v1/feasibility.py` and `tools/feasibility_check.py` are deterministic. A 250-day confirmation panel is structurally incapable of 36 EWC periods at horizons of 5, 20 or 40 days. Non-synthetic preflight refuses such a design.
- Feature `FIRST_AS_OF` is period-first and needs `history_complete_from`; it is the earliest retained publication with a declared complete history, not a certified genuine first release. Observation mode honours the revision policy.
- Confirmation gate version V005 separates a small observed effect from an inadequate design. `SUPPORTED_BELOW_DECLARED_EFFECT` is not `CONFIRMED`. The V004 rule is kept only to re-derive frozen confirmations.
- PBO split dispersion is dependent. Do not present it as a confidence bound. The five-strategy null rate is 0.6 because the centre rank is counted.
- Whetstone now requires a paired model-minus-baseline IC test. The real baseline suite must be used in representative calibration.
- The PIT target and the executable entry start one market period apart. Economic-value claims are restricted until a versioned executable-target builder exists. Temper is a diagnostic on this path, not an economic verdict.
- The default synthetic demo stops at Whetstone because a constant/naive baseline has no cross-sectional IC. Use `demo(..., incremental=True)` for the two-signal positive control that reaches exploratory confirmation.
- The five-survivor PBO requirement remains. Do not pool, inflate or substitute a family to make it pass. Report an underfilled family as unassessable.
- Two-family, five-survivor, 250-day pilot designs need revision before a real campaign: use a 1-day horizon, lengthen the confirmation panel to at least 901 days for a 5-day horizon, or do not proceed.

## Pre-Phase B corrective pass: current status (2026-12-13)

- `reports/pre_phase_b_corrective/` holds the current register, progress log, frozen proposal and readiness assessment. The audit directory stays immutable evidence. No Phase B calibration has run.
- Steps 01–05, 11 and 12 are implemented for an isolated, synthetic, predictive-only study. Steps 06–10 are deferred because they are required only for reduced, full, real or selection/programme claims. Findings 03–07, 11, 16, 17, 24–28, 30–33, 36 and 41 still block those claims.
- The paired EWC confirmation floor is 36 periods, the same as the primary classification floor. A 250-day, 3-day design has 26 pairs and must be refused before execution. The 24-period floor remains descriptive inference only.
- A V002 Whetstone spec may declare `model.per_fold` or `model.tuning`, never both. The engine uses a declared vector verbatim and records it. Comparator mode `SAME_TEST_RMSE` is the unchanged production default and is uncalibrated; `FIXED` names a baseline before evaluation and is the proposal's comparator route.
- All three interval claim labels are accepted through ledger, contract, programme, status and memory. An unknown label fails validation. A block-bootstrap p below `2/draws` fails closed.
- Large confirmation panels above the key cap store `SKETCH_ONLY`. An exact-against-sketch comparison returns a sound upper bound and a zero lower bound; `may_reuse` uses the upper bound and `proven_disjoint` requires zero. A date proof needs the declared horizon gap. Real independent evidence above the cap needs manual disjoint calendar reservation.
- The calibration harness (`tools/calibrate_campaign.py`) has six truth-labelled controls, including an invalid-measurement control whose decision columns are independent proxies (`LAB_DEMO_M2`). `--dry-run` prints the job count; a real run needs `--approve-jobs` equal to it. Do not run the main calibration without a separate owner decision.
- The proposal runner is `tools/calibrate_isolated.py` (method and stage layers), with `tools/calibration_report.py`. `PHASE_B_PROPOSAL_V002.md` supersedes V001 and freezes 29,200 method and 18,600 stage assignments, zero reduced and zero full campaigns, and a 1,000-assignment throughput gate. This is a proposal, not spend authority. EWC remains diagnostic under unvalidated dependence.

## V1 implementation programme, wave 3-4: connection, surface and acceptance (2026-12-11)

- This section supersedes the status lines in the wave-1 and wave-2 sections below. Those sections remain as history; the current status is `reports/v1_implementation_final/PROGRAMME_STATE.md` and `MASTER_IMPLEMENTATION_REGISTER.md`.
- All 25 work packages now have code and named tests. WP-12 is `EXTERNALLY_BLOCKED` only for three live smoke receipts; its code, fixture tests and activation document exist. WP-24 is `IMPLEMENTED_TESTED` on synthetic evidence with the residuals below.
- `tests/test_integration_acceptance_v1.py` runs the real chain on synthetic fixtures: objective, V002 handoff, V003 campaign with V002 Whetstone and total-return Temper specs, status, Jev advisory through the fixture provider, typed memory and a second generation. `tools/acceptance_rehearsal.py` runs the 10/50/100 experiment mechanical rehearsal. `tools/interrupted_recovery.py` runs genuine interruptions at 10 and 100 experiments. Only the counts those tools print are evidence.
- `WP24_ACCEPTANCE.md` reassesses the 18 criteria on synthetic evidence. R-09 is addressed because the scaffold, demo and handoff default to V002 engines and calibrated EWC inference. R-13 is addressed by the 10-experiment clean-checkout comparison and R-15 by the 100-experiment resume, once the exact final commit passes them. R-03 stays external.
- The conductor seals an Ed25519 anchor beside every run, and `campaign.status` verifies content, chain and the anchor verdict. A run without an owner key is `UNANCHORED`, visible, and never called authentic. The key and trust file stay outside the run tree. HMAC is gone; do not add a second anchor form.
- The Battle payload remains `BATTLE_STRATEGY_STATE_V001`; the V003 source binding is a typed ledger record beside it so frozen states replay. The bridge accepts `CONFIRMED` and `EXPLORATORY_CONFIRMED` only when the claim grade matches.
- Do not weaken the integrated test, the inventory equality check or a residual limitation to make the acceptance look complete. Synthetic evidence is not a market claim. No provider, licence, human rating or capital authority is granted.

## V1 implementation programme, wave 2: anchor, status, providers, inference, ML, Temper (2026-12-11)

*Status lines in this section are historical at wave 2; the wave 3-4 section above is current.*

- `reports/v1_implementation_final/ACCEPTANCE_WAVE2.md` is the wave record. WP-02, WP-03, WP-09, WP-10, WP-13, WP-14 and WP-15 are implemented and tested; 16 work packages remain open. Synthetic fixtures only.
- `lab_v1/anchor.py` is the only run anchor. Content, chain and authenticity are separate verdicts; only all three are `ANCHORED`, and an unsigned run is `UNANCHORED`, never verified. The key and trust file live outside the run tree. HMAC proves key possession, not human identity. The conductor does not seal an anchor yet. Do not add a second anchor form.
- `campaign.status` re-derives the summary from the plan, ledger, stage results, PBO body, confirmation and handoff. Do not weaken it to a count comparison. It does not consume the anchor yet.
- `intelligence_v1/provider_registry_v2.py` and `provider_budget_v2.py` are the V002 provider path; the V001 path is not migrated. A model entry carries a source URL, access date and verification state; an unverified price cannot route. The spend ledger is cross-process, reservations are never released, and a live transport is unexercised. No live call or credential is authorised.
- `lab_v1/inference_v2.py` is the EWC estimator with a 36-period floor, a persistence gate and an MDE; it refuses outside its domain. Whetstone and selection still use the old estimator until WP-17. Do not tune the gate to produce a result.
- Whetstone V002 is opt-in through `WHETSTONE_EVALUATION_SPEC_V002`; V001 specs and frozen results are untouched. The conductor still builds V001 specs. Temper V002 adds optional fields; V001 defaults and the Battle bridge are unchanged.
- New tests: `tests/test_run_anchor_v1.py`, `test_status_rederivation_v1.py`, `test_provider_registry_v2.py`, `test_provider_budget_v2.py`, `test_inference_v2.py`, `test_whetstone_v2.py`, `test_temper_v2.py`, reviewed in `tests/offline_inventory.json` (146 entries).
- No readiness criterion is upgraded. The audit's 0 PASS / 17 PARTIAL / 1 EXTERNALLY BLOCKED remains current until WP-24.

## V1 implementation programme: contracts, programme registry, adaptive children (2026-12-11)

*Status lines in this section are historical at wave 1; the wave 3-4 section above is current.*

- `reports/v1_implementation_final/` is the implementation package. `PROGRAMME_STATE.md` is the resume entry point, `MASTER_IMPLEMENTATION_REGISTER.md` is the work-package and finding status, and `PHASE_ZERO_AMENDMENTS.md` freezes the Phase Zero decisions. The audit package `reports/final_v1_audit/` stays unchanged as evidence.
- `lab_v1/contracts_v003.py` is the one registry for the schemas this wave adds. `validate` refuses an unknown field, `content_sha256` is the only hash form, and `safe_relative` and `atomic_write_once` are the shared helpers. Later work packages import them; do not add a second registry.
- `lab_v1/programme.py` is the only programme registry. A campaign with a `programme` block registers before writing `plan.json`, consumes the confirmation panel before the first confirmation outcome, and records `COMPLETE` after the summary. A panel is identified by its content keys, not its path; `ACCESSED` is permanent; only an untouched `RESERVED` exposure can be released. `resume_run` is the only resume path: it re-verifies the plan, every result hash and the ledger, writes a new manifest beside the original, and never repeats a verified investigation. A resume block is re-derived by `campaign._validate`; a hand-written one is refused. A confirmation outcome is written once: a second `CONFIRMATION_RECORDED` row is refused, so a rejection cannot become a confirmation.
- `lab_v1/adaptive.py` executes a child that `intelligence_v1/adaptation.py` admits. It compiles one declared dimension, runs through `campaign.run`, and records `ADAPTIVE_DECLARED`/`ADAPTIVE_EXECUTED`. `MODEL` is implemented; `MEASUREMENT` and `COST` are refused with `ADAPTIVE_DIMENSION_UNSUPPORTED` until a real compiler exists. One child id is one declaration: a second `ADAPTIVE_DECLARED` for an existing id is refused. Do not add a second conductor or a second adaptation rule.
- The optional `programme`, `resume` and `adaptive` blocks enter the plan hash. A programme-bound manifest must declare every experiment; a shorter list is `CAMPAIGN_TRUNCATED`. A manifest without the blocks keeps the previous behaviour.
- Tests: `tests/test_contracts_v003.py`, `tests/test_programme_v1.py` and `tests/test_adaptive_v1.py`, reviewed in `tests/offline_inventory.json`. Synthetic fixtures and temporary directories only.
- No readiness criterion is upgraded by this wave. The audit's 0 PASS / 17 PARTIAL / 1 EXTERNALLY BLOCKED remains current until WP-24.


## Stable operating rules

## Research integrity

- Read the relevant manifest, report, processor, tests, and canonical processed results before changing an experiment.
- Treat raw research data as immutable. Keep it under ignored `data/raw/`; never edit raw responses or expose large payloads in public documentation.
- Preserve frozen strategy definitions, metric definitions, selection rules, evaluation windows, and regression baselines. Do not tune methodology after seeing held-out results.
- Nexus operations require task authorization. Local documentation and analysis tasks do not authorize new backtests, trades, portfolio changes, optimization, or additional experiments.
- EXP001 is complete. Its manifest retains a historical sealed-Test marker; the final report records the subsequent authorized one-time opening. Do not rewrite the historical manifest to resolve that distinction.
- Report negative and mixed findings honestly. Reducing volatility or drawdown is distinct from outperforming a benchmark; do not claim alpha without supporting evidence.

## Repository presentation

- Keep the repository understandable to a first-time reader. Public documentation should be concise, visually clean, technically credible, and free of internal clutter.
- Prefer explanatory tables, useful charts, diagrams, and links to deeper documentation over raw dumps or unexplained JSON.
- Give every completed experiment a human-facing summary with benchmark, costs, evaluation windows, selection rule, and limitations. Explain important numbers in context.
- Keep `README.md` current when the project meaningfully changes: explain the objective, architecture, completed work, current findings, and reproduction commands.
- Update the experiment registry and headline findings when experiments finish. Generate numeric tables from canonical processed results instead of manually duplicating values.
- Human-facing outputs need meaningful labels, units, dates, and explanations of ambiguous metrics. Preserve canonical filenames and experiment IDs unless a justified change is explicitly authorized.
- Use restrained, consistent chart styling, descriptive titles, labelled axes, readable dates, legends where needed, and clear captions. Avoid decorative charts and misleading scales.
- Generate figures and tables reproducibly from processed data. Document their commands and dependencies; identify what can be reproduced without private raw data.

## Git and GitHub workflow

- Treat Git history as part of the deliverable.
- At the beginning of meaningful work, inspect `git status`, the current branch, and configured remotes.
- Do not overwrite, discard, reset, or stage unrelated user changes.
- After completing a meaningful unit of work and verifying it, create a Git commit.
- For larger tasks, make multiple logical checkpoint commits rather than one giant final commit when appropriate.
- Use concise, descriptive commit messages explaining what changed; avoid vague messages such as `updates`.
- Stage only files relevant to the completed work.
- Run the relevant tests/checks before committing whenever the project has them.
- Before committing, inspect the staged diff for accidental secrets, generated junk, or unrelated changes.
- Never commit `.env`, API keys, credentials, secrets, ignored raw data, temporary extraction files, caches, or other files excluded by `.gitignore`.
- After a successful commit, push it to the current tracked GitHub branch when a GitHub remote is configured and authentication is available.
- If the current branch has no upstream, set an appropriate upstream on the first safe push.
- Never force-push, use destructive resets, rewrite published history, or amend already-pushed commits unless the user explicitly requests it.
- If a push is rejected because the remote has diverged, do not force it. Stop, inspect the situation, and tell the user what needs resolving.
- If tests fail, do not hide the failure. Fix failures caused by the current work; otherwise report the existing failure before deciding whether to commit.
- An explicit instruction not to commit or not to push overrides this default.
- At the end of each completed task, report the commit message, commit SHA, branch, whether it was pushed successfully, and tests/checks run. If Git or a remote is missing, report the blocker accurately; do not imply a commit or push happened.
- If Git, a remote, or an upstream is missing, explain exactly what is missing before taking account-level or remote-creation action. Do not invent a GitHub destination or publish private material.

## Local checks

- Run the research suite with `python -m unittest discover -s tests -v`. Integration tests require the ignored raw EXP001 files and regenerate existing outputs deterministically.
- Reproduce the existing local analysis with `python -m src.nexus.process_exp001` only when the task authorizes processing; it does not call Nexus.
- Generate public presentation artifacts with `python -m src.presentation.exp001`; verify them with `python -m src.presentation.exp001 --check`.
- Documentation work must leave raw files, experiment manifests, canonical processed results, and frozen metric code unchanged.

## Research OS v1

- New research uses `experiments/<ID>/spec.json` validated against `experiments/_template/spec.schema.json`; never migrate or rewrite immutable EXP001 results through Research OS.
- Follow the sequential gates and frozen specification/candidate hashes. Development access and candidate-formation corpus evidence cannot extend past the declared research cutoff. Validation cannot retune the candidate.
- Historical held-out data is `workflow_held_out`; modern AI may know historical events. Only forward evidence after freeze may be described as `genuinely_forward_unseen`.
- Never execute or supply the owner-only interactive Test or paper confirmations on the user's behalf. These are separate human decisions, even when broader research automation is authorized.
- Live trading has no Research OS path. Do not add brokerage/order operations to bypass this boundary.
- Aurora prompts are not access control. Remote Aurora stays disabled until an audited server-side tool/date isolation capability is available.
- Require current cost metadata, explicit execution opt-in, predeclared evaluation ceilings, and an extraction bridge before remote jobs. Preserve uncertain submissions and reconcile their existing IDs; never blindly resubmit.
- Use an already authorized included research allowance actively for bounded verification and auditability; do not request renewed approval for small calls within its scope and ceiling. Record estimates, actual debits when observable, and unknowns. Be generous with computation and strict with degrees of freedom: no unbounded strategy mining, retrospective grid changes, or early held-out access. An audit allowance does not authorize candidate studies, deployment, credit purchases, or later phases.
- Count all families, planned evaluations, failures, and poor results. Keep raw responses immutable and private; track specs, trial summaries, cards, reports, tests, and code.
- Infrastructure demonstrations must use synthetic EXP999 in temporary directories with fake transports. Do not start EXP002 during setup or tests.

## Aurora research artifacts

- Save every Aurora response immediately upon receipt, before auditing, summarizing, or updating the experiment specification. This includes manual responses supplied by the user, follow-ups, incomplete responses, and negative findings.
- Save the original response verbatim under `experiments/<ID>/research/aurora_research_memo_<NNN>.md`, starting at `001` and incrementing the highest existing number. Never overwrite or reuse an artifact number; corrections and later responses get new files.
- Keep interpretation, claim verification, and VERIFIED / PROPOSED / UNRESOLVED labels in separate provenance or analysis files. Link the original artifact and its SHA-256 in experiment provenance; record source, receipt date, session reference, and access bounds when known, and mark unknown metadata explicitly.
- Track research memos in Git using the Git and GitHub workflow above. Credentials or private raw datasets must remain in ignored private storage; any tracked redacted copy must be identified as such and reference the private original without exposing it.
- Preserve existing legacy memo paths and provenance references. Archival does not authorize Aurora execution, spending, performance queries, or access beyond the experiment cutoff.

## Governing direction: 2026-10-12

- Follow `docs/acceleration/master_plan.md` and the complete owner plan linked there until the owner changes direction. Older phase documents are historical evidence, not current execution authorization.
- Research OS is canonical for source state, historical population/identity, availability, contracts, trial accounting and inference. Nexus is downstream and historical execution remains blocked.
- Phase 3 is complete. Its source/compiler/execution demonstrations are historical, synthetic or partial evidence; they are not current acquisition authority. Use synthetic EXP999 in temporary directories for infrastructure demonstrations. Do not reopen EXP005 or inspect real strategy performance during Phase 4A selection.
- Keep failed Phase 3C calibration and single-concept feasibility evidence immutable. New pre-performance contracts get new versions and review receipts; never broaden tags or dates silently.
- Availability requires an explicit recorded owner decision. A modeled eligibility bound does not certify exact public availability or resolve acceptance clock uncertainty.
- EXP004 remains operationally paused. No remote Nexus/Aurora, support message, purchase, Orbis scraping, sealed-stage access, optimizer or paper/live operation is included in Phase 3D.
- Phase 4A now permits documentation, a bounded event-family shortlist and official-documentation feasibility review only. Stop after verified reporting/commits/pushes for owner family review. The graph, causal lab, portfolio layer and forward operations each require separate milestones and authorization.

## Phase 3E scope disposition

- The owner-authorized Phase 3E is separate from Phase 3D. Its complete request is archived in `docs/acceleration/owner_phase3e_2026-10-12.md`; the bounded plan and early-stop report use a new namespace and preserve all earlier evidence.
- Phase 3E stopped under owner section 37 at incompatibility between the existing twelve-year programme and the approved 2015–2021 pilot policy. EXP005 feasibility is REDESIGN_REQUIRED, freeze readiness NOT_READY. Source acquisition and inference v003 were deferred, not performed or certified.
- Reuse the exact approved pilot policy without requesting its approval again. A wider policy or a reviewed staged horizon is a separate owner decision; do not infer it from this roadmap. No real signal/performance, EXP004 resume, EXP005 creation or Phase 4A is authorized by the early-stop artifacts.

## Phase 3E-R redesign

- The owner authorized replacing the old mandatory 6/3/3 programme, bounded filing/header/calendar acquisition and synthetic stage/inference comparison. Preserve earlier Phase 3E reports as historical evidence; use `docs/acceleration/phase3e_redesign_report.md` and the exact owner request for this new scope.
- The owner approved exact v003 hash `438d7bcf7d091f596009ba841e6dacbd960c18493c34ffec798d8c1aaf1dacbd`, scope 2018-02-28 through 2026-09-30, conditional Stage C and the hierarchy/materiality semantics for planning/design only. See `docs/acceleration/availability_policy_v003_owner_decision.md` and its separate receipt. Preserve the historical proposal, v002 and its approval unchanged. V003 is NOT_ACTIVATED; exact public availability stays UNKNOWN and the Salesforce conflict stays unavailable. No real eligibility/performance or next-phase permission is implied.
- Preserve both v003 calibration runs and the analytical AR-generator correction receipt. Do not remove failed methods/worlds or claim synthetic power certifies real annual independence, accounting, class identity, population coverage or execution.
- The separate owner decision is now recorded; stop after verified approval documentation/commits/pushes pending a new bounded instruction. All remaining scientific gates stay fail-closed. EXP004 remains paused and EXP005 absent/NOT_READY; no real source-certification campaign, strategy calculation, heldout opening, Nexus/Aurora, purchase, optimizer, paper/live or Phase 4A is authorized by the planning/design approval.

## Final Phase 3 certification disposition

- The complete final owner instruction is `docs/acceleration/owner_phase3_final_2026-10-12.md`. The final pass stopped under section 29 at unsupported real-design Student dependence restrictions; see `docs/acceleration/phase3_final_report.md` and its inference certificate.
- Final verdict ABANDON_EXP005 / PHASE3_COMPLETION COMPLETE_EXP005_ABANDONED applies to the approved confirmatory design under the current certification requirements. It is not economic falsification of the revenue hypothesis and does not register, delete or mutate an experiment. EXP004 stays paused and EXP005 absent/NOT_READY.
- Preserve v003 planning approval, inactive policy, UNKNOWN public availability, unavailable Salesforce contributor, v002, all prior calibration/source artifacts and denominators. The new accounting/identity/terminal/price/NAV campaigns, Stage C adapter and real-design dry compiler are deferred at the upstream stop; never describe them as completed certifications.
- No further method/window search, source campaign, performance, Nexus/Aurora, purchase, optimizer, paper/live or Phase 4A follows automatically. Any future instruction must explicitly address the final scientific disposition; do not create another planning subphase independently.

## Phase 4 transition: active experiment selection

- The owner explicitly accepts Phase 3 completion and authorizes the revised Phase 4A in `docs/acceleration/owner_phase4_transition_2026-10-12.md`. Follow the updated master plan and `phase4a_plan.md`; historical stop statements remain historical records.
- EXP005 is abandoned for its approved confirmatory design, absent/unregistered/unfrozen with no real performance. Do not reopen it. This is not evidence that revenue acceleration has no alpha. EXP004 stays operationally paused.
- Compare at most three to five economically motivated event families using mechanism, primary-source documentation and cheap source/timing/identity/control/inference feasibility. No event study, prices for returns, strategy threshold/holding-period search, new experiment, freeze, performance, source-heavy campaign, graph or causal platform is authorized here.
- Government procurement is the leading investigation direction, not a forced winner. Record uncertainty, useful negative outcomes and dependence; event rows are not independent observations. Reuse existing infrastructure and preserve all old evidence.
- Final state: Phase4A ACTIVE_EXPERIMENT_SELECTION; next experiment NOT_YET_FROZEN; performance false; Nexus blocked; paper/live unauthorized. Stop for owner family/pilot review before full design or acquisition. Do not infer later permissions from this transition or from v002/v003 policy approvals.

## Approved procurement pilot: source gate stop

- The owner approved government procurement for bounded source feasibility in `docs/acceleration/owner_procurement_pilot_2026-10-12.md`. The exact 12-month manifest was committed before dispatch; the source-only approval never authorized an experiment, timing policy, performance, graph or causal claim.
- The pilot stopped with SOURCE_CHANNEL_BLOCKED / PROCUREMENT_FAMILY_REJECT under its frozen historical publication route. One ordinary official discovery request returned HTTP 403; one independent official USAspending documentation request returned HTTP 200 but was not an announcement substitute. Do not turn this bounded access failure into a claim that all procurement sources are impossible or that the economic mechanism lacks alpha.
- Keep all 12 slots: one attempted, 11 deferred. No selected award, matched lineage, recipient/public-issuer mapping, observed timing or effective sample geometry was established. Persisted stops and original/error bytes are immutable; no automatic retry, host rotation, mirror or evasion.
- Stop after verified report/commit/push for owner review. No larger procurement campaign or automatic switch to FDA/merger research is authorized. Preserve their original evidence, Phase3 history, EXP004 pause, EXP005 abandonment and inactive v002/v003 policies. A genuinely different official route/frame requires a separate bounded instruction; no price/performance, experiment, Nexus/Aurora, graph, causal lab, paper/live or Phase4B/4C work follows.

## FDA two-gate pilot: current owner scope

- The owner approved FDA regulatory decisions for cheap source feasibility in `docs/acceleration/owner_fda_pilot_2026-10-13.md`. Phase4A remains ACTIVE_EXPERIMENT_SELECTION; next experiment NOT_YET_FROZEN; performance false. Never reopen procurement or Phase3.
- Gate1 has10 starts including retries; the entire conditional pilot has60 including Gate1. Gate2 needs an evidenced non-outcome-selected historical frame and a separately frozen event definition/12-slot manifest. Approval-oriented products or negative actions of eventually approved applications do not establish a complete decision denominator.
- The FDA pilot is closed at Gate 1: FDA_FAMILY_REJECT for the bounded audited routes/frame. Five starts, zero retries: 200/200/302, then a separately frozen owner-authorized landing-route continuation returned 200/404. No outcome-complete denominator was certified, no Gate 2 ran, and F05 remained unvisited after the stop. Preserve the initial REDESIGN review, original draft/result and all bytes; neither redirect nor 404 proves FDA-wide inaccessibility or absent negative decisions.
- The exact v002 route amendment and original stop review were frozen before two continued starts under the owner's follow-up. Original stop/error bytes and the cumulative ledger remain intact. A new non-200/error invalidates reviewed resumption. Do not spend the five unused Gate 1 starts automatically after this closure. No negative-frame certification, approval-only sample, SEC/OpenFIGI mapping, prices, returns, experiment, causal claim, graph, paper/live or Phase4B/4C is authorized by a fail-closed gate.
- Keep the original shortlist capped at procurement, FDA and merger enforcement. The final predeclared merger family may receive one separately authorized bounded pass; never launch it automatically. After those three candidates stop and reassess hypothesis generation, rather than expanding families indefinitely. Preserve EXP004 pause, EXP005 abandonment/absence, policies and all earlier evidence.

## Final merger pilot and three-family stop

- Follow the complete owner instruction `docs/acceleration/owner_merger_pilot_2026-10-13.md`. Candidate3/3 is closed: MERGER_FAMILY_REJECT for its bounded audited source route/frame. The exact FTC directory returned404 on one request, with immutable body/receipt/stop. HSR, DOJ and SEC alternatives were unvisited; no claim of universal unavailability, HSR confidentiality or economic falsification follows.
- Preserve the12-start Gate1 /72-total ceilings, pre-decision risk-set requirement and separate event freeze. Gate2 did not run; no challenged/completed-only sample, current-survivor shortcut, target/acquirer substitution, intraday timing or lifecycle certificate is permitted from the stopped pilot. Do not retry/reopen FDA, procurement or merger routes automatically.
- Current state: PHASE4A_FAMILY_SCREEN THREE_PREDECLARED_FAMILIES_EXHAUSTED; NEXT_EXPERIMENT NONE_SELECTED. Use `phase4a_family_screen_summary.md` for the source/hypothesis/system distinction and six owner reassessment questions. Stop for an explicit architecture/research-direction instruction. Do not add a fourth family or launch Phase4B/4C, graph, causal lab, prices, experiment/EXP006, Nexus/Aurora or paper/live activity. EXP004 remains paused, EXP005 abandoned/absent, approved policies inactive and all prior evidence unchanged.

## Phase 4A-R: current source-first direction

- The owner architecture decision is `docs/acceleration/owner_source_first_2026-10-13.md`. Preserve the completed three-family screen and closed procurement/FDA/merger reports. Current PHASE4A_FAMILY_SCREEN COMPLETE_THREE_FAMILIES_EXHAUSTED; PHASE4A_R SOURCE_FIRST_RESEARCHABILITY_MAPPING; NEXT_EXPERIMENT NONE_SELECTED; performance false. This reassessment is not a fourth family pilot or Phase4B/4C.
- Exact access proof precedes scientific source interpretation. The fixed three-surface SEC/Federal Register/ClinicalTrials pass used six new starts of the36 ceiling, no discovery, and tiny neutral two-record samples. Per-surface stops do not authorize other routes on that stopped surface; independent frozen surfaces share a single quota/pacing ledger. Original bytes and archived SEC evidence are immutable, personal header identity never logged. No source list expansion, paid/evasive access, full corpus or performance.
- The source map recommends SOURCE_FIRST_DIRECTION_READY at planning-level SEC plausibility only; no complete census/PIT/public-timing/class/execution/inference certificate exists. Federal Register is conditional; ClinicalTrials current-version history is blocked under the probed route. Daily/quarterly PAC/deletion differences require a reviewed source denominator/version contract. No old availability policy is activated or applied to new forms automatically.
- Declare future directions PREDICTIVE or CAUSAL_CANDIDATE. Predictive claims need honest PIT/non-hindsight population, identity, dependence-aware calibrated inference/power, benchmark, costs, trial control and survivor-safe execution; they do not automatically need causal treatment/control identification. Causal claims have additional identification/counterfactual requirements. Preserve all prior experiment contracts and failures, including EXP002/EXP003; no source-surface review reopens them.
- KEEP_PHASE4B_LATER: these probes do not establish entity resolution as the dominant bottleneck. No graph, entity-spine campaign or causal lab is implemented. Stop after verified report/commit/push for owner approval of an exact bounded SEC filing-denominator/PAC/availability prototype and subsequent separate mechanism design. No next hypothesis/experiment, prices/returns, Nexus/Aurora/Orbis, policy activation, held-out opening or paper/live activity follows. EXP004 pause, EXP005 abandonment/absence and prior evidence remain unchanged.

## Phase 4A-I: completed integration and source-contract continuation

- Current owner scope is `docs/acceleration/owner_integration_2026-10-13.md`; current result is `phase4a_integration_report.md`. SEC was selected mechanically; one Item 2.02 PREDICTIVE candidate is structurally review-ready, not executable or registered. Stop for review and separately bounded certificate closure; no automatic next phase. Historical stop statements above retain their prior scope.
- Preserve source-first v001, closed family pilots, old Proof/Decimal execution, frozen experiments and inactive approved policies. EXP004 remains paused and EXP005 abandoned/absent.
- External datasets remain AUDITED_EXTERNAL_DERIVED. Official URLs do not promote derived rows to PRIMARY_ORIGINAL. Congressional as-of views require origin and version availability plus exclusive supersession, retain unresolved identities and separate printed/resolved tickers.
- Temporal primitives use explicit elapsed UTC buckets and fail on capacity/order violations. Local Nexus prepare_web_pages accepts archived literal bytes only; no client, host-fetch or remote operation. OpenBB/FinRL full runtimes are not installed or enabled.
- Design-only Proof v2 cannot advance Store state or supply scientific certification. No new market data, performance, held-out access, registration/freeze, Phase4B/4C, Nexus/Aurora or paper/live operation follows from structural review readiness.

## Item 2.02 freeze-closure disposition

- Current owner authority is `docs/acceleration/owner_item202_closure_2026-10-13.md`. Design parameters were adopted pre-performance and Development authorized only after every mandatory gate and an exact committed freeze. No old policy was globally activated.
- This pass stopped under owner sections 3/24 at AVAILABILITY_BLOCKED: SEC may adjust official filing date to an earlier attempted transmission without changing acceptance time. See `exp006_availability_contract.json` and `exp006_freeze_review.md`; do not silently substitute an acceptance maximum, waiting period or adjusted-filing exclusion.
- Full census, identity/terminal and market certification, matching algorithm, inference calibration and scientific freeze remain deferred at that upstream stop. EXP006 is absent/unregistered/unfrozen, all performance trials zero, confirmation access zero. Preserve the owner parameter adoption, old candidate/integration artifacts, policies, source archives, EXP004 pause and EXP005 abandonment.
- No new architecture phase, hypothesis search, external audit, reopened family, Nexus historical execution or automatic downstream campaign. A further bounded source-chronology instruction is needed before resumption. Public replay: `python -m src.research.item202_closure --check`; private hash audit adds `--audit` and never fetches sources.

## Acceptance-aware Item 2.02 remedy and source scaling stop

- Latest authority is `docs/acceleration/owner_item202_remedy_2026-10-13.md`. New EXP006-specific v002 modeled policy passed the scoped 48-original-header and NYSE calendar audit. Exact public availability remains UNKNOWN; global v002/v003 remain inactive and the failed filing-date-only contract is permanently rejected and byte-preserved.
- Automatic continuation enumerated all 24 Development quarters and reconciled current bulk metadata to 438,666 source rows. It stopped at SCALABLE_ACCEPTANCE_PROVENANCE_BLOCKED: 24/48 literal ISO metadata timestamps conflict with original-source UTC candidates. Do not guess per-record offsets, substitute bulk ISO values for raw SGML, broaden the clock model or acquire a six-year full-submission corpus automatically.
- Preserve provisional labels separately from certified events, complete cofiler/source keys, the archived failed report, all failed clock comparisons and the full quarantined ZIP. Only census-bound Development source fields were interpreted; current ticker/company fields supply no historical class certificate. No post-2020 feature/clock classification or market outcome is authorized.
- Original-primary/PAC, identity/terminal, provider/execution/matching and inference gates remain deferred. EXP006 absent/unregistered/unfrozen, performance and confirmation accesses zero, trial ceiling 12 unchanged. Stop for a new bounded original-header/provenance instruction for this same candidate; no architecture phase or hypothesis search.
- Reproduction: `python -m src.research.item202_remedy --check`; private streaming body/hash audit adds `--audit`. Neither performs acquisition. Legacy `item202_closure --check` verifies the exact archived v001 report; it cannot overwrite the current continuation review.

## Jev Research Navigation V001: prospective role replaces the shadow critic (2026-10-24)

- Current direction: `docs/jev_navigation_v001.md`; retirement map `docs/jev_navigation_v001/legacy_retirement.md`. Earlier Jev shadow-only/critic/calibration instructions describe retired compatibility, not a current role or activation path. Preserve frozen top-level Scout, V001–V004/N1, five-question instruments, historical outputs and general independent human review. Never invoke the dormant legacy Jev client for new work.
- `src/research/jev_navigation_v1/` is offline navigation over pinned supplied records only: evidence relevance, existing Armoury/Graph memory and deterministic workflow blockers. No provider, acquisition, credential, M/H certification, routing or study activation; outputs always `authorises: []`. Only explicitly synthetic saved classifications are importable. Any future provider use needs separate exact-payload/data-classification owner approval and independently labelled evaluation; synthetic comparisons establish no Jev effectiveness.

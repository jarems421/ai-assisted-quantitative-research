# First real campaign · evaluation worksheet

Use this alongside the [empirical programme](programme.md) and [pilot V003](../pilot_10_experiment_v001.md). Complete the pre-exposure sections before the first decision they describe, including a decision to reject an idea. Keep licensed evidence, source identifiers, keys and private reviews in their permitted locations. Publish only permitted aggregates and references.

**Purpose.** Estimate where valid work is lost, how much the process costs, and whether the documented chain can be reconstructed. This is a template for an evaluation note alongside the existing report. It neither creates a new registry nor changes a run artifact. An unavailable observation is unknown. A planned stage never reached has a reason. Neither is zero.

**2026-12-12 · Planning template**

## A. Before the first proposal

Copy these blanks into the private programme note. Date and freeze the approved version. If intake already began, identify the earliest observed point and mark earlier proposals as unobserved. Do not reconstruct missing proposals from the winners.

| Entry | Record before exposure |
|---|---|
| Decision and scope | Owner __ · objective frame and intake dates __ · intended population __ · why this cohort __ · route for every eligible objective __ · exclusion codes __ · action if inconclusive __ |
| Baseline | Commit and environment __ · active features and human responsibilities __ · operational policy and stop rules __ · comparator __ · decision deadline __ · primary endpoint and denominator __ · practical improvement and harm limits __ |
| Information boundary | Knowledge and availability cutoffs __ · previously seen families, dates, labels, source versions and public results __ · retrieval snapshot __ · people or models with access __ · reserved assessments and custodian __ |
| Resource contract | Provider and data permissions __ · dollar, token, retry, time and compute limits __ · analyst and reviewer minute budgets __ · investigation, tuning, stress and model-fit ceilings __ · common pricing date and allocation of shared costs __ |
| Independent review | Reviewers and conflicts __ · masked case list and key holder __ · rubric, anchors, disagreement policy __ · sampling probabilities for refusals __ · audit deadline __ |
| Analysis lock | Independent unit __ · pairing and randomisation if applicable __ · primary contrast and error family __ · uncertainty method __ · missingness and pending horizons __ · stopping rule __ · sensitivity checks __ · named decision-maker __ |

**Two baselines.** Record what actually runs, including manual workarounds. Keep a separate lean reference for later randomised comparisons. If the pilot uses hand-authored hypotheses, its upstream generator fields are inapplicable. Never impute a direct-model score. A later feature release cannot inherit the first cohort's result.

## B. Before authorising the pilot

Use the protocol's eight preconditions, design, review tiers and stop rules. Check the non-approval conditions before real-data preflight and obtain the owner's exact hash decision before execution. Resolve any conflict between written requirements and the actual validator before proceeding. In particular, the protocol lists plan approval among preconditions while the command path produces the hash at check time. No one can approve an unknown hash.

- [ ] Confirm [rights and custody](../data_access_v002.md), including retention, derivation and disclosure restrictions. Confirm delistings, as-reported values, point-in-time membership and instrument identity. Record the exact manifest schema and intended purpose. The pilot names V002. Later provenance support does not silently amend that contract. Resolve a different route with its owner.
- [ ] Inspect [eligibility](../../src/research/lab_v1/eligibility.py), [quality gates](../../src/research/lab_v1/quality.py) and [measurement probes](../../src/research/lab_v1/measurement.py). Preserve warnings, limits, unknowns and rationale. A catalogue match cannot verify legal access or reconstruct an observation.
- [ ] Trace sampled records from permitted source evidence through release, revision, availability, entity mapping, decision, trade, target interval and realisation in the correct timezone and calendar. Test boundaries explicitly, including a revision, a new listing, an exit and a missing join where present. Sample ordinary rows independently as well. A challenge sample cannot estimate natural error prevalence.
- [ ] Check that the **latest information used in a feature** precedes the decision, that training targets have matured before fitting, and that selection labels and transformations cannot read confirmation. Verify target and realisation fields actually consumed, adjusted versus raw basis, distributions and terminal handling. Avoid double counting distributions. An embargo cannot repair a backfilled history.
- [ ] Declare ten hypotheses in at least three economic families, all signs, weakening observations, designs, estimators, controls, dependence units, filters, power assumptions and tiers. Freeze selection of those ten from intake and the declared order. Record mechanistic overlap even across family names. Compare expected and usable observations before return inspection.
- [ ] Use at least 1,000 selection trading days and a separately verified, later, disjoint confirmation panel of at least 250 trading days. Reserve exclusive access under the programme. Log overlapping dates, securities and exposures across other programmes. A second vendor or a new hash cannot create independent history.
- [ ] Map every proposed base strategy to comparison family, identical portfolio and cost policy, horizon and common support. Count planned group sizes and which groups would remain eligible after losses. Check the real-data minimum of five and any higher declared minimum. See the [worked example](programme.md). Resolve structural infeasibility before results.
- [ ] Preserve FIXED policy, exploratory grade, declared order, nested tuning, base and higher cost stress, inference choice, selection limits and the actual reservation. Obtain the budget from preflight. Unstarted or failed work remains visible. Never consume confirmation as a diagnostic.
- [ ] Exercise the permitted controls in a separate development rehearsal. Verify that a known breach stops and a known valid case can pass. Any additional market-facing analysis, including a control, needs prior inclusion, review and trial accounting. Do not insert extra backtests into the pilot.

**Two clocks for review.** Freeze the original evidence and blind judgements before unmasking the allocation. Review operations and independent feasibility at campaign close. Revisit only explicitly scheduled outcomes at their declared maturities. A late label updates the follow-up record without rewriting the earlier decision.

**Stop reporting is part of the baseline.** At any stop, capture when, the exact refusal, which tasks became unreachable, exposure already consumed, what remains unknown and the evidence required to revisit. Do not retry a protected action. Preserve failed builds even when no campaign manifest was emitted. An interruption eligible for verified [programme recovery](../../src/research/lab_v1/programme.py) differs from a scientific refusal.

## C. Capture during work

Use native IDs, versions and content hashes. A single objective can produce several cards, one card several investigations, and several cards one mechanism. Keep explicit links, including duplicates and parents. Do not join on display titles. Preserve the following at the earliest point it is known.

| Unit and time | Reuse from the repository | Supplement in the evaluation note when absent |
|---|---|---|
| Objective or assigned slot, before screening | [Scout session and batch](../../src/research/intelligence_v1/operational.py), catalogue, prompts, memory brief | Intake source, eligibility, assignment, order, required slots, blocked attempts, difficulty stratum, prior exposure, independent family ID. Include objectives with no output. |
| Call and revision, at attempt | [Routing audit](../../src/research/intelligence_v1/provider_registry_v2.py), [spend ledger](../../src/research/intelligence_v1/provider_budget_v2.py), findings and revision paths | Requested and returned model, version drift, latency, retries, failure, reserved versus reported spend, manual edits, original and final card hashes, findings introduced or resolved. Snapshot per-call deltas when providers are reused. |
| Card, before and after review | Handoff, deferred and dropped reasons, [rating sheets](../../src/research/intelligence_v1/rating_io.py), duplicate reports | Human mechanism cluster and nearest antecedent, both independent labels, time, blind guess, disagreement, intended next action and confidence. Record the reason to proceed despite a prior failure. |
| Measurement, before outcome inspection | Custody, manifests, versioned source bindings, joins, quality and probe rows | Expected versus obtained coverage by date and group, exceptions by cause, unmatched entities, revision and delay distributions, reconstruction time, usable periods and precision. Record decisions made while answering feasibility questions. |
| Campaign and trial, at freeze and execution | Programme journal, handoff or init, `plan.json`, `trials.jsonl`, stage specs and results, [driver](../../src/research/lab_v1/driver.py) | Pre-result selection rationale, warning disposition, dependency graph, all manual overrides, refusal stage, active work and wait time, cause of rework, externally attempted alternatives. |
| Selection and confirmation, once permitted | `summary.json`, candidate screens, PBO groups, trial and selection accounting, `confirmation.json` if produced, status and anchor | Eligibility losses by cause, selected order, reasons for no access, exposure time, unresolved limits. Report content, chain and authenticity separately. UNANCHORED stays visible. |
| Learning and follow-up | `armoury.jsonl`, typed [memory records](../../src/research/lab_v1/memory.py), Jev output, parent and child journal, [Battle](../battle_v002.md) state | Pre-advice and final decisions, evidence used or missed, owner rationale, prospective prediction and maturity, withdrawals, scheduled review and reopening conditions. |
| Operator session | Hall objective, build and run references, logs and CLI status | Surface and version, task start and finish, active minutes by role, wait versus unattended compute, help or workaround, error, recovery, wrong-action attempts and comprehension check. |

For a burden-limited first day, prioritise perishable evidence including intake before filtering, information already seen, allocation and versions, rejected work, timestamps, costs, human judgement **before** advice or outcomes, and the reason for each change. Derive counts and metrics later from verified artifacts. Never store secrets or prohibited source text in evaluation notes.

## D. Close the cohort without changing the original decision

Reconcile separately at each unit. For each stage require **entered = advanced + stopped on evidence + blocked or failed + pending**, with mutually exclusive first dispositions at the report cutoff. Record later recovery as a linked event. Split pending from lost follow-up. Explain conversions where the unit changes.

| Report line | Denominator and interpretation |
|---|---|
| Delivery, joint readiness and distinct feasible yield | Required slots, including failures. Also show delivered cards, unique mechanism clusters and verified builds per assigned objective. Show rated-only results beside missing-label bounds. |
| Source and measurement | All sampled proposals with their inclusion probabilities. Separate documented possibility, legal access, successful reconstruction and scientifically adequate information. Show counts for passed and refused proposals. |
| Freeze and reach | Frozen among submitted and among all eligible intake. For each stage show reached among frozen, valid decisions among reached and valid decisions among frozen. Include a valid negative as completed. |
| Selection | Base strategies by comparable group, computable screens, eligible candidates, one first-eligible attempt if available and all untested candidates. Report grade and outcome for the actual attempt. No attempt means no estimated confirmation success rate. |
| Work and cost | Planned, reserved, attempted, settled, unknown and remaining amounts in native units. Separate [stage runs, ledger configurations and base strategies](../../src/research/lab_v1/accounting.py). Reconcile the final DSR count and dispersion to the same selection family. Do not add every stress as a selectable strategy. |
| Research quality | Verified defensible dispositions per assigned objective, missed opportunities among independently feasible cases and unsupported advances among independently invalid cases. Report unresolved references separately and by stratum. |
| Effort | End-to-end elapsed and active analyst minutes, CPU or accelerator time, provider costs, licence allocation and marginal rerun cost. Show median and range in a small pilot, later tail quantiles. Show totals and yield per hour and per currency unit separately. A zero yield gives no finite cost per success. |

Use the kept cohort, not the latest status of survivors. For example, if three of ten declarations reach Temper and all three have positive gross returns, state 3/10 reached and 3/3 gross positive, then report net results and the seven other dispositions. A single group of three cannot clear the real-data PBO minimum. No inference about the other seven returns or the whole system follows.

**One-page review to complete**

- What had been decided in advance? Which versions, exposure limits and operator actions actually occurred?
- Where did counts cease to reconcile? What evidence was inaccessible, corrected or quarantined?
- What was the largest justified stop? What was the largest *preventable* loss? Give the denominator and a counterexample for each.
- Which independent check changed a decision? What did the operator believe before seeing it?
- Which question remains unresolved because of scarce information, selective observation or an untested assumption?
- Which single change would most improve the next cohort? Identify the cheaper comparison, evidence that would reverse the decision, owner, next untouched unit and stop rule. “Keep current process” is a valid answer.

Review the [pilot acceptance and stop rules](../pilot_10_experiment_v001.md) separately. A documented stop can teach something important without satisfying pilot acceptance. Do not promote a failed or incomplete pilot on the strength of this worksheet.

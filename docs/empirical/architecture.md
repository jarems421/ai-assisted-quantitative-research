# Which parts of Research OS earn their place?

Use this reference when deciding whether to keep a stage, change how it works, move it, split it or retire it. Start with a decision that could have gone differently. Trace the evidence backwards before assigning responsibility to a component.

**2026-12-12 · Architectural review of [main at 53c2668](https://github.com/jarems421/ai-assisted-quantitative-research/tree/53c2668)**

| If you have… | Start here |
|---|---|
| A recurring failure or an apparently useless component | [Diagnostic index and worked Crucible → Whetstone example](diagnostics.md) |
| A proposal to change the pipeline | [Route and responsibility review](#routes-to-compare) below |
| A choice between plausible replacements | [Controlled comparisons for one researcher](architecture_trials.md) |
| An upcoming campaign | [First-run worksheet](first_run.md), then the [decision note](#decision-note) below |

**Central question.** Would a competent alternative make a better decision on the same incoming work, with the same information, protections and resources? A component can improve its own score while making the answer worse. A stage that uncovers no new facts may still save expensive downstream work or enforce a necessary boundary.

## The actual architecture has several paths

The [roadmap](../strategy/forging_an_edge_roadmap.md) already permits an evidence problem to start at Anvil and generate a Forge idea. The [research operator](../research_operator_v001.md) connects a Forge archive, Quarry, navigation, graph and Discovery Lab checks, and stops before downstream authority. The [Lab driver](../../src/research/lab_v1/driver.py) executes a different, narrower sequence on declared experiments. The [Hall rehearsal](../workstation_v001.md) is one synthetic front end. A button called Anvil, an evidence crosswalk and a compiled campaign are three different things. Identify which path produced a finding.

In the declared Lab path, [stage conditions](../../src/research/lab_v1/campaign.py) require supported association before predictive evaluation and incremental skill before portfolio simulation. [Whetstone predictions](../../src/research/lab_v1/handoff.py) enter Temper on the next available market date subject to an age limit. Selection and one-use confirmation precede the [Battle bridge](../../src/research/lab_v1/battle_bridge.py). Armoury and interpretation can affect the **next** objective or declared child. Their effects may be invisible in the current run.

At this baseline real source connectivity, live Hall generation, independently established measurement-error parents, population execution and multi-source construction are not assumed available. Verify the active commit, configuration, route and receipts against the [parallel development table](programme.md#parallel-development). A new capability starts a new comparison cohort. No proposed route below is an executable exception to today’s rules.

### Keep the guarantees, challenge the machinery

| Invariant | Design choice open to comparison |
|---|---|
| Right to use and disclose evidence, immutable originals, verified provenance and historical identity | Manual inspection versus assisted matching, where to check once and where freshness requires rechecking |
| Decision-time availability, matured labels, isolation of protected evidence and no hindsight-based selection | Feature representation, estimator, stage order and whether a learner is needed |
| Frozen question, scope, falsifier, selection rule, budget, adverse evidence and complete accounting | Which inexpensive checks run first, whether ranking is useful, how much optional review is worth buying |
| Valid uncertainty and limits on claims, honest comparison, one-use exposure, human decisions and authority | A particular significance screen, review format, model, retrieval method or interface, **only under a future preapproved design** |
| Authenticity reported separately from integrity, traceable decisions, no self-authorising advice or execution | Which component renders explanations, exposes warnings, maintains a derived index or prepares a recommendation |

Removal always means assigning required functions to an identified surviving owner and testing that protection. Duplicate verification across a trust boundary can catch changed inputs. Repeating the same calculation over unchanged inputs inside one boundary may only add latency. Compare the failure modes, not just the function names.

## First comparisons worth doing

Prioritise these in order of how cheaply they could reverse a development decision. None requires treating the first pilot as a tournament.

1. **Verify the information passed between stages.** On already authorised records compare the claim and clock declared, the effective fields consumed, the native classification, the stop displayed and the fact retained in memory. Reconcile lost distinctions before optimising any pass rate.
2. **Test whether the economic screen adds decision value.** Use the [worked diagnosis](diagnostics.md) if forecasts disappoint. Challenge the order on controlled cases, including designs excluded by the screen. A new learner cannot fix a task routed to the wrong test.
3. **Test whether optional interpretation changes your decisions.** Hide commentary, keep facts visible and record what you would do. Compare retrieval and explanation separately before paying for more model calls. This can begin on existing safe records, with live model comparisons deferred until authorised.
4. **Only then compare larger redesigns.** Prioritise a different portfolio route if predictions survive but feasible implementation does not. Prioritise memory or adaptation if decisions repeat the same correctable errors across genuinely different tasks.

## Routes to compare

Classify the question by its intended decision **before results**. Freeze the assignment rule and deal with ambiguous cases explicitly. A failed predictive test cannot become a successful explanatory study by relabelling it.

| Intended decision | Candidate path to compare with the current sequence | What would discriminate | Where the claim ends |
|---|---|---|---|
| Can the proposed field or event even be measured? | Anvil/Quarry first → bounded source reconstruction → Forge formulation or stop | Feasible distinct proposals per total hour, missed unconventional ideas and source concentration versus mechanism-first intake | Researchability. No performance inference. |
| Is a signed economic implication present? | Forge → evidence → Crucible with rival explanation and weakening test → record | Defensible dispositions and estimate precision versus forcing a predictive model | Association under the declared design. No investment claim. |
| What would an intervention change? | Identification review before costly features → causal design and negative controls if defensible, otherwise stop | Credible counterfactual, overlap and sensitivity to identifying assumptions. Prediction accuracy cannot decide this. | Only the identified effect in the supported population. A separate research authority may be required. |
| Can observable inputs improve a forecast? | Evidence and clock check → predictive comparison with economic review in parallel or afterwards | Incremental out-of-sample value missed by a marginal association screen, false discoveries, resource burden and stability | Predictive value conditional on information. A later explanation is exploratory until independently tested. |
| Does an established, fixed rule survive frictions? | Evidence → frozen signed rule → independent temporal evaluation → cost and risk assessment | Same dates, timing and exposure limits versus a learned signal. Compare net decisions, variance, effort and missed interactions. | A fixed rule still embeds a forecast. It can dispense with model fitting, never temporal validation. |
| Is the goal hedging, sizing or risk control? | Risk objective and reference portfolio first → risk estimates or deterministic constraints → out-of-sample stress and attribution | Risk reduction at fixed return or cost tolerance versus a simple exposure-matched policy | Risk-management evidence. Lower drawdown alone does not establish alpha. |
| Can discovery find unanticipated structure? | Development-only anomaly or interaction screen → independent economic and data audit → freeze → separate evaluation | Additional reproducible, distinct opportunities beyond simple screens and domain prompts, counting the entire search | Generated leads until tested on genuinely separate evidence. |
| Is an earlier result transferable? | Armoury lineage → exact replication or declared single change → fresh coverage and dependence checks | Independent reproduction, genuine transport failure, changed estimand or implementation drift | Replication under stated changes. A correction, a new variant and a replication need separate labels. |

The distinction between explanation and prediction follows [Shmueli](https://arxiv.org/abs/1101.0891) and [Kleinberg et al.](https://pubs.aeaweb.org/doi/10.1257/aer.p20151023). Prediction can inform a decision that does not require estimating an intervention effect. Economic investigation still has value before prediction when it determines the observable population, timing, sign or feasible action. Separate that **minimum design work** from a potentially dispensable requirement to show significant marginal association first.

A conditional router adds another selection layer. Compare a simple written decision tree with universal sequencing and discretionary owner assignment on the same eligible intake. Count triage errors, delays, ambiguous referrals and routes that never deliver. Evaluate within each claim class and at the frozen intake mix. Compare like decisions, never a cheap source stop against a completed investment study as if they were interchangeable successes. Retain universal sequencing if routing errors and maintenance absorb the gain.

## Responsibility review

Each row states the value the function would have to add. Read across to identify a cheaper challenger and the evidence needed to redistribute work. The unit is a responsibility, which may span several packages.

| Function and handoff | Architectural challenge | Test and decision |
|---|---|---|
| [Forge and operational Scout](../../src/research/intelligence_v1/operational.py) · objective, evidence constraints and priors → competing cards and retained rejections | Generation, measurement design and selection may reward a single style of answer. A catalogue can improve feasibility while anchoring search on familiar data. | Cross source-first and mechanism-first briefs with a common selector. Freeze the pool and swap selectors separately. Split ranking from generation if useful proposals exist but are consistently missed. Replace elaboration with a short template if verified diversity and decision quality survive. |
| [Critics, refinement and provider routing](../../src/research/intelligence_v1/comparison.py) · original card → finding, revision and unresolved objections | Correlated critics may reproduce one error. A schema validator might catch most actionable defects. A critic evaluating a missing field before reconstruction may guess. | Give the same defect set to a deterministic checker, single critic, independent critic and matched redraw. Compare before versus after evidence binding. Move factual checks to binding, retain early economic challenge only where it prevents wasted work. Require gains on final cards and no new unsupported claims. |
| Quarry, source discovery and custody · allowed source → versioned observation with rights | A search failure can be mistaken for unavailable data. Repeated source checks may mix legal, historical and scientific decisions. | Present the same known accessible, stale, prohibited and ambiguous cases to manual and assisted triage. Separate discovery recall from permission and continuity. Centralise custody evidence if duplicated, retain independent revalidation at use time. |
| [Anvil and measurement](../../src/research/lab_v1/measurement.py) · question and source evidence → operational definition and feasibility | Internal consistency is cheaper than actual reconstruction. Checking every field exhaustively before triage can crowd out good ideas. | Compare short mandatory checks plus sampled deep review with uniform review under one time allowance. Include rejected cards. Move the decisive cheap check earlier, escalate uncertain joins rather than replicating the full review in Forge. |
| [Point-in-time panel](../../src/research/lab_v1/pit.py), identity and features · dated records → eligible rows, availability and label clocks | Shared transformations may ensure consistency or spread the same mistake to every stage. Generic joins may hide source-specific meaning. | Independently reconstruct boundary cases and compare common-support versus deployment coverage. Use a shared tested operation for true invariants, separate adapters for source-specific clocks. Reject a new feature layer that merely selects an easier universe. |
| [Init](../../src/research/lab_v1/init.py), [handoff consumer](../../src/research/lab_v1/consumer.py) and plan compilation · reviewed claim → frozen executable specs | Independent claim translation can silently change the estimand, default timing or control set. Refusal may signal unsupported design rather than scientific weakness. | Compare a manually specified reference and both supported compiler paths on equivalent permitted fixtures. Check semantic equivalence field by field. Unify common translation, retain separate validation. Add an expressible design only when valid blocked cases recur. |
| [Crucible](../../src/research/crucible_v1/runner.py) · design, predictor and outcome → estimated association, uncertainty and weakening evidence | An association test can be useful on its own, redundant with a downstream screen, or actively suppress useful conditional predictions. | Compare hard gate, advisory result and later diagnostic on development cases. Measure informative exclusions and wasted downstream work. Keep design checks early. Make the statistical gate claim-specific if the association requirement loses useful predictions without protecting validity. |
| [Whetstone](../../src/research/whetstone_v1/engine_v2.py) · features, target and folds → held-out predictions, benchmark skill and uncertainty | Feature contribution, forecast usefulness and model choice are different questions. A learner may add estimation error to a stable rule. | Compare rule, controls-only, controls plus proposed signal and richer learner at matched information. Retain temporal testing separately if training adds nothing. Use an appropriate loss for the task before increasing model complexity. |
| [Signal handoff](../../src/research/lab_v1/handoff.py) and [Temper](../../src/research/temper_v1/engine.py) · timestamped predictions → positions and net outcome | Scoring forecasts separately from construction may ignore turnover and capacity. Combining them can hide overfitting and accounting defects. | Hold predictions fixed while changing construction, reverse the comparison, then consider direct policy learning. Pull rough feasibility bounds earlier when they reliably exclude impossible trades. Keep final independent simulation and cost reconciliation. |
| [Selection and confirmation](../../src/research/lab_v1/campaign.py) · base variants and comparable groups → limited candidate decision | A group screen, individual evidence and declared order solve different problems. Stacking tests may consume power. First-eligible may be sensitive to administrative order. | Simulate the entire policy and alternative frozen orders on known worlds. Measure false promotion, missed useful effects, sensitivity to ordering and use of scarce panels. Redesign comparability or policy prospectively. Never rerank real candidates after inspection. |
| [Battle](../../src/research/lab_v1/battle_lifecycle.py) · admitted frozen state → later observations, monitoring and attribution | A single forward score combines drift, operations, forecast error and implementation. Forecast monitoring and strategy monitoring might deserve different outputs. | Compare the richer monitor with a simple scheduled benchmark report on identical matured records. Keep immutable prospective observation. Split forecast, implementation and drift alerts if actions differ. Retire views that change no action and supply no audit value. |
| [Armoury](../../src/research/lab_v1/memory.py), [knowledge index](../../src/research/intelligence_v1/knowledge.py) and graph · verified history → retrieved evidence | Archiving, relevance ranking, duplicate suppression and interpretation have different error costs. Near-duplicate filtering can suppress legitimate replication. | Compare direct record lookup, current index, lexical and semantic retrieval, plus graph only for relation-dependent queries. Keep authoritative history independent of ranking. Return provenance on demand if injected memory narrows exploration. |
| [Jev](../../src/research/intelligence_v1/jev.py) and [consumers](../../src/research/intelligence_v1/consumers.py) · result and history → explanation, queue or proposal | A bespoke interpreter may duplicate the taxonomy or a general model. Advice shared with Scout and memory can amplify one mistake. | Compare a factual report, rule checklist, generic model over verified records and the hybrid. Replace rendering or routing independently. Keep deterministic verification and authority outside any model. |
| [Adaptive admission](../../src/research/intelligence_v1/adaptation.py), [execution](../../src/research/lab_v1/adaptive.py) and [scheduling](../../src/research/lab_v1/policy.py) · failure and budget → bounded next investigation | A useful repair, a new scientific test and reordering existing work have different opportunity costs. Pass-based rewards can favour easy families. | Compare next child with a new independent objective at equal resources. Separately compare fixed ordering and UCB1 on identical work. Restrict automation to causes it resolves and retain trial lineage even if the adaptive proposer is removed. |
| [Programme](../../src/research/lab_v1/programme.py), [accounting](../../src/research/lab_v1/accounting.py), verification and [Hall](../workstation_v001.md) · declared work → checked artifacts and human decision | One interface can remove context switching but conceal evidence. Repeated checks may share a single faulty implementation. | Match Hall and CLI tasks, compare frozen outputs, test recovery and challenge a known corruption. Consolidate presentation when the evidence is identical. Keep independent recomputation where tampering or stale state can cross a boundary. |

## Decision note

Append this short note to an existing cohort review. Link the [first-run record](first_run.md) rather than copying data.

> **Decision at risk** — Which action could change, for which class of objective?
>
> **Observation** — Numerator, eligible denominator, version, family, first exposure, missing outcomes and counterexample.
>
> **Explanations** — At least one non-architectural explanation and the observation that would distinguish it.
>
> **Challenge** — Current route, simplest alternative, what stays fixed, independent unit, budget, worthwhile gain, harm limit and required controls.
>
> **Result** — Paired changes, uncertainty, failure cases, reviewer type and remaining blind spots.
>
> **Disposition** — Retain, repair, relocate, split, combine, restrict, replace, remove or defer. Assign any surviving obligations and state what would reverse the decision.

Use [the programme’s promotion rules](programme.md#how-to-change-the-roadmap) for margins and uncertainty. A reproducible software counterexample justifies containment without waiting for a cohort. A recurring pattern justifies a discriminating test. A general change of architecture needs a fair policy comparison and a result that survives new tasks. When that evidence is unavailable, report the narrowest defensible finding.

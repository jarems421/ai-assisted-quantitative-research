# G. Initial campaign readiness assessment

**2026-12-09. Objective criteria, not a percentage-complete estimate. Each criterion has a pass condition, required evidence and current status at the baseline.**

## 1. Readiness criteria

| ID | Criterion | Pass condition | Required evidence | Status |
| --- | --- | --- | --- | --- |
| **R-01** | Point-in-time dataset | One licensed panel with frozen universe, vintages, delisting returns and a SHA-256 manifest | Dataset manifest; vendor receipt; row counts by period | **FAIL**. No panel exists. |
| **R-02** | Dataset builder correctness | Injected delisting, restatement, split and missing-price defects are all caught | Builder test report with defect list | **FAIL**. No builder exists. |
| **R-03** | Data-license clarity | The owner confirms the licence permits the intended research use | Written record from the owner | **FAIL**. Access is unknown. |
| **R-04** | Correct deflated Sharpe | The function reproduces the published numerical example | Golden test in the suite | **FAIL**. The formula omits `sqrt(V[SR_n])`. |
| **R-05** | Clean PBO matrix | A mixed cost/portfolio matrix is refused; one matrix per fixed rule | Refusal test and a real grouped matrix | **FAIL**. The loop mixes columns. |
| **R-06** | Complete trial ledger | Every inspected configuration is recorded; count equals the run artefacts | Reconciliation report over a full campaign | **FAIL**. Counts are partial. |
| **R-07** | Untouched confirmation period | Selection and confirmation use disjoint periods; a candidate is confirmed once | Campaign plan plus a confirmation run | **FAIL**. No split exists. |
| **R-08** | Purge by target horizon | A training label that crosses the test window is refused | Leakage test with a planted future signal | **FAIL**. No horizon field. |
| **R-09** | Dependence-aware inference | Panel HAC is refused; IC inference uses HAC or a block bootstrap; the baseline is strong | Tests plus a declared inference choice | **FAIL**. HAC is allowed on panels; IC is iid. |
| **R-10** | Measurement-ready Scout | ≥ 50% of full cards pass the 60–90 minute measurement check, judged by two blinded raters | Evaluation report with κ | **FAIL**. No such evaluation exists. |
| **R-11** | Active memory | Scout and the conductor query one typed memory; duplicates are caught at intake | Query journal and a duplicate test | **FAIL**. Memory is write-only. |
| **R-12** | One campaign entry point | `run`, `status`, `report` and `doctor` work from a clean clone | CLI test and onboarding run | **FAIL**. 26+ entry points; no dispatcher. |
| **R-13** | Reproducibility | Every campaign result is re-derived byte for byte on a clean clone | `verify` report over the campaign | **PARTIAL**. Stage `verify` exists; no campaign has run. |
| **R-14** | Campaign pre-registration | Hypotheses, variants, trial budget, confirmation period, kill rule and cost ceiling are frozen under one owner hash | Campaign plan JSON plus the owner's exact hash | **FAIL**. The loop binds a plan, but no full campaign plan exists. |
| **R-15** | Operability at 100 runs | A run index, one status model and one log answer "what is stale, failed, waiting or complete" | `status --all` output on a synthetic 100-run campaign | **FAIL**. No index or log. |
| **R-16** | Review tiering | Each hypothesis is assigned a declared review tier before results | Campaign plan field plus evidence per tier | **FAIL**. M is treated as universal. |
| **R-17** | Independent quality evaluation | Two human raters, blind to arm, with reported agreement | Evaluation protocol and scores | **FAIL**. The only comparison is same-author. |
| **R-18** | Forward plan | A frozen forecast object and one observation rule exist for a confirmed candidate | Battle spec plus strategy-state hash | **PARTIAL**. Battle exists; the object is a scalar. |

## 2. Current verdict

**0 of 18 criteria fully pass. 2 are partial. 16 fail.**

The two partial criteria (`R-13`, `R-18`) show what is strong: stage-level reproducibility and a forward ledger. They do not make a campaign ready, because no result has gone through the chain and the forecast object cannot represent a strategy.

## 3. What must be true before experiment 1

The minimum set is R-01, R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12 and R-14. R-03 is an owner prerequisite. R-15, R-16 and R-17 can be true at experiment 1 or shortly after, but must be true before the campaign report is interpreted.

If the owner cannot obtain a licensed panel, the campaign cannot start in the intended form. The fallback is a smaller, public, explicitly retrospective panel with the same manifest and defect tests, labelled `RETROSPECTIVE` and never described as live evidence.

## 4. Readiness gates in sequence

```text
Gate 1  DATA        R-01, R-02, R-03
Gate 2  INFERENCE   R-04, R-05, R-07, R-08, R-09
Gate 3  SELECTION   R-06, R-14
Gate 4  GENERATION  R-10, R-17
Gate 5  MEMORY      R-11
Gate 6  OPERATIONS  R-12, R-15, R-13
Gate 7  FORWARD     R-18
```

A later gate cannot compensate for an earlier failure. A perfect Scout cannot rescue a biased panel. A correct DSR cannot rescue a mixed PBO matrix.

## 5. Campaign shape once ready

| Parameter | Recommended value | Reason |
| --- | --- | --- |
| Hypotheses | 100 pre-registered | The owner's target |
| Hypothesis families | 2–3 | Enough diversity, enough depth |
| Models per hypothesis | 1–3 | Avoid a model zoo |
| Portfolio rules | 1 primary, 2 sensitivities | Equal-weight quantile primary |
| Cost levels | Base, 2×, 3× | Stress, not selection |
| Confirmation | One pre-declared period, disjoint from selection | Honest test |
| Trial budget | Declared and counted | Multiple testing |
| Stopping rule | Budget exhaustion, not first success | Avoid early stopping on noise |
| Forward freezes | At most one per confirmed candidate family | Avoid forecast shopping |
| Human approvals | One for the plan; one per scientific claim | Throughput and authority |
| Expected valid results | 60–80 completed experiments; 10–20 selected; 2–5 confirmed | Planning range, not a promise |

The expected counts are planning assumptions. They are not evidence and should be revised after the first 20 experiments.

## 6. What would make the campaign scientifically weak even if it runs

- A panel that omits delisted firms or uses restated fundamentals at the original date.
- A trial ledger that counts experiments but not variants.
- A confirmation period that overlaps selection.
- A cost model with a single optimistic level.
- A hypothesis set generated after seeing the data.
- A report that lists successes and omits nulls.
- A forward freeze chosen after observing the outcome.
- A quality claim scored by the model that generated the hypotheses.

Any one of these turns 100 experiments into 100 anecdotes.

## 7. Effort estimate

| Work | Estimate | Dependency |
| --- | --- | --- |
| Dataset access and licence | Unknown; owner action | Vendor or public route |
| Dataset builder and tests | 2–4 weeks | Access |
| Inference fixes and tests | 2–3 weeks | None |
| Trial ledger and confirmation split | 2–3 weeks | Inference contract |
| Scout two-stage and evaluation | 3–4 weeks | Two raters |
| Memory and query | 2 weeks | None |
| Dispatcher and run index | 2–3 weeks | None |
| Campaign plan and dry run | 1 week | All above |
| **Total** | **About 12–16 weeks** | Data access is the critical path |

These are engineering estimates. They assume one experienced developer and no external delays. They are not measured.

## 8. The honest readiness statement

Research OS is **not ready** for the 100-experiment campaign today. It is ready to begin the twelve-to-sixteen weeks of work that would make it ready, and the most valuable first step is not more Scout or more statistics. It is the dataset.

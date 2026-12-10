# Battle readiness: prospective validation

**2026-12-10. Reassessment of R-18 plus the criteria the forward layer needs. A synthetic pass is not prospective evidence.**

## 1. R-18

| ID | Criterion | Status | Evidence | Limit |
|---|---|---|---|---|
| R-18 | Forward plan: Battle is linked to the campaign candidate | **PARTIAL** | The strategy state binds the campaign identifiers, the confirmation hash, the model, the features, the measurement, the portfolio, the costs, the frozen weights and the review rule. A V002 strategy forecast must name an existing frozen state. | No real confirmed candidate has been frozen. The link is exercised on synthetic and retrospective fixtures only. |

R-18 changes from `FAIL` to `PARTIAL`. The infrastructure exists; the campaign use does not.

## 2. New prospective criteria

| ID | Criterion | Status | Evidence | Limit |
|---|---|---|---|---|
| P-01 | A frozen strategy state is exact and tamper-evident | **PASS** | `strategy_state_hash` covers the configuration except clock and notes; two freeze paths hash equal; a changed weight or signal refuses the record | The writer's clock and source hash are claims, not authentication |
| P-02 | A revision is a distinct, traceable configuration | **PASS** | A second freeze for the same `strategy_id` needs `supersedes` and a reason; the target must be the latest state; the old state stays in the ledger | A revision after outcomes exists is visible, but no rule can prove the motive |
| P-03 | Every supported subject has a typed forecast | **PASS** | `POINT`, `QUANTILES`, `NORMAL`, `DIRECTION`, `RANKING`, `PORTFOLIO_RETURN`, `STRATEGY_RETURN`; representation and payload must agree | A distribution needs a declared method; a normal is not suitable for fat tails |
| P-04 | Forecast families are counted and closed | **PASS** | `family_size` and `family_kind` are declared at the first freeze; an excess member, a different kind, a different size, a different subject or a different horizon is refused; every member is scored, and a family reports its members, completeness and a gap only when it is comparable | The count covers a declared family, not every family a researcher may open; correlated members make the effective trial count smaller |
| P-05 | Missing outcomes are explicit and retained | **PASS** | `MISSING` with a reason; counted in `status`; listed by `score`; never scored, filled or dropped | A reason is a string from the caller, not verified evidence |
| P-06 | Scores are proper and grouped | **PASS** | CRPS normal closed form and quantile sample estimator, pinball, Brier, PIT with KS, rank IC; groups by fixture, subject, horizon and representation; a board is scoped to one strategy for feedback and export; `pooled` is null with more than one group | Rank-IC inference is iid; there is no multiplicity correction inside a family; sample sizes are small |
| P-07 | Monitoring is pre-declared with a verified error rate | **PASS** | Looks, alpha, spending family, expectation and minimum observations are frozen; power-family boundaries from the exact density recursion; family-wise error checked by simulation at 0.0499–0.0504 and by an independent multivariate-normal evaluation at 0.94994 for 0.95 | Independent increments and a pre-declared variance are assumptions; a wrong variance, autocorrelation or a mid-course change invalidates the nominal alpha |
| P-08 | A forward paper account values the frozen strategy | **PASS** | Forward-only window; drift and rebalance; commission, slippage and borrow; benchmark, exposure, drawdown and contribution; create-once result; the ADV cap compares a trade notional with an ADV in one declared currency | Close-to-close prices and constant costs; no order book, impact, locate, tax or corporate action; the liquidity result depends on the declared paper size |
| P-09 | A forward result reaches research memory | **PASS** | Armoury `BATTLE` stage, Jev discrepancy packet, Scout lesson with `SINGLE_PROSPECTIVE_RUN` | One run is not a rule; the classification is descriptive |
| P-10 | An export cannot claim approval | **PASS** | `BATTLE_EXECUTION_SPEC_V001` with fixed `UNREVIEWED` / `NOT_APPROVED` / `NOT_GRANTED`, `execution_permitted: false`, `authorises: []`; a true value refuses validation | A downstream consumer can still misuse the data; the boundary proves only the document |
| P-11 | The Lab freezes a real confirmed candidate | **NOT DONE** | The required fields are listed in `docs/battle_v002.md` §10 | Owned by the Lab workstream; Battle must not edit those files |
| P-12 | A real forward price panel is registered | **EXTERNALLY BLOCKED** | The panel contract and the refusals exist | Needs a licensed dataset and an owner decision |
| P-13 | A real confirmed candidate is frozen | **EXTERNALLY BLOCKED** | Depends on P-11 and P-12, and on a campaign with a confirmation | Needs one real confirmed campaign |

## 3. Summary

- **PASS on synthetic fixtures: 10** (P-01 to P-10)
- **PARTIAL: 1** (R-18)
- **NOT DONE: 1** (P-11, a different owner)
- **EXTERNALLY BLOCKED: 2** (P-12, P-13)

Engineering readiness for a controlled forward pilot is **PASS**. Scientific readiness for a market claim is **NOT ESTABLISHED**, and it cannot be established by this change.

## 4. What must not be said

- That a strategy is validated, profitable, approved or executable.
- That one forward run proves or disproves a mechanism.
- That a paper result equals a tradable result.
- That the monitoring alpha is exact under dependence.
- That the forecast family count equals the effective number of trials.

## 5. Gate to a real forward pilot

1. Register one licensed forward panel and its manifest (P-12).
2. Freeze one confirmed candidate through the Lab contract (P-11).
3. Declare the family, the looks and the expectation before the first forward price.
4. Record every outcome, including missing ones, and run to the declared end.
5. Report the group scores, the family gap, the monitoring decision and the paper attribution together.
6. Keep the export unreviewed until a separate, named human approval exists.

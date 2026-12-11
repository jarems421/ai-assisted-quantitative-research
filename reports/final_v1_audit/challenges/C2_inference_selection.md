# C2 — Independent challenge: statistical inference and selection/confirmation

**2026-12-10. Challenger C2. Targets: S06 (Crucible and statistical inference) and S09 (selection, DSR, PBO, confirmation). Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only; no production change. All diagnostics in `%TEMP%`; no provider call, credential or real data.**

## 0. Summary

The core conclusions of both specialists survive, but three headline numbers do not survive as written, and one recommendation is too weak.

- The shipped HAC test is badly anti-conservative. At the calibration test's own lag of 8, I measure **16.1%** rejection at T = 24 under iid, not 20.1%; 20.1% is reproducible only at a larger lag. At T = 60, φ = 0.6 I measure **14.25%**, and at T = 250, φ = 0.6 **9.60%** (SE 0.0047). The recorded 0.07 at 250 is refuted; S06 is right about that.
- EWC (Lazarus–Lewis–Stock–Watson 2018) is the right replacement, and it is not over-engineered: it is about ten lines and every simpler alternative fails. But its size is **5.0–7.3%** for φ ≤ 0.6, not 5–7%; at T = 24, φ = 0.6 it is 7.3%, and under MA(4) overlap at T = 24 it is 7.0–8.1%. The 24-period floor should become a 36-period floor for classification, with 24–35 descriptive only.
- The block-bootstrap finding is **partly mis-stated**. S06's 15.5% at T = 60 is the two-sided p-value rate. The shipped classification also requires a positive mean, so its effective false-positive rate is **6.4%** at T = 60, 4.8% at 250 and 14.2% at φ = 0.9. The test is still not calibrated at high persistence and should be removed from classification, but the severity argument must use the right number.
- S09's confirmation defect is **confirmed exactly**: the demo confirms with N = 23, `NULL_ESTIMATOR_APPROXIMATION` and DSR 0.9986, while the selection accounting is N = 3 and σ = 0.6559; `status` returns `VERIFIED`. The record omits the basis. The correct pair (N = 3, σ = 0.6559) gives DSR **0.9597**, so the demo's label survives by a narrow margin; the incoherent pair (N = 23, σ = 0.6559) gives **0.0091**. A weaker candidate would flip. The defect is in the evidence, not necessarily in this one label.
- PBO with 6 blocks has 20 splits and a split-level SE near 0.11. That is a precision defect, not a mathematics error. The 0.5 gate must not be available for confirmation.
- R-04, R-05, R-06, R-07 and R-09 should be **PARTIAL**, not PASS. R-07 passes its literal wording; the scientific claim is not programme-wide.
- The largest missed issue is design, not arithmetic: the demo's selection IC series has **38 periods** and its confirmation series **24**. At 38 periods EWC power for IC 0.05 is about 15–18% and the 80% MDE is 0.136. On the demo's own data, EXP-C moves from HAC p = 0.0358 (supported) to EWC p = 0.0809 (not significant). The 10-experiment pilot as specified cannot detect realistic effects.

Verdict counts: **7 CONFIRMED, 3 PARTLY TRUE, 3 REFUTED.**

## 1. Method

I recomputed rather than reviewed. The HAC function is a line-for-line copy of `src/research/whetstone_v1/engine.py:152 _hac_mean`. The EWC function implements equation (10) of LLSS (2018): the average of squared Type II cosine projections with ν = ⌊0.4T^(2/3)⌋ and a t_ν reference. I used seed 424242, independent of S06's 20261210, with 4,000 replications for size and 1,500 for power. I also ran the repository's own `_block_means` and the lab demo, and recomputed DSR from the recorded daily returns. Commands and outputs are in Appendix A.

Evidence labels follow the audit brief. External papers are `REPORTED` unless I read the relevant page; the LLSS formula and bandwidth rule were read in the published article's text.

## 2. Verdicts on S06

| Claim | Verdict | My measurement |
| --- | --- | --- |
| Shipped HAC rejects ~20% at T = 24, iid | **PARTLY TRUE** | 16.1% at lag 8; S06's own lag table spans 8.6–27.9% for lags 2–12. The headline is lag-dependent. |
| Shipped HAC rejects 25.8% at T = 24, φ = 0.6 | **CONFIRMED** | 24.75% (SE 0.0068). |
| Shipped HAC rejects 14.3% at T = 60, φ = 0.6 | **CONFIRMED** | 14.25%. |
| Shipped HAC rejects 9.6%, not 0.07, at T = 250, φ = 0.6 | **CONFIRMED** | 9.60% (SE 0.0047). The 200-draw test asserts only ≤ 0.10; the record's 0.07 is not reproducible. |
| EWC holds 5–7% for φ ≤ 0.6 at T = 24–250 | **PARTLY TRUE** | 5.05, 7.30, 6.00, 5.35, 5.40% at (24, iid), (24, .6), (60, .6), (120, .6), (250, .6). 7.3% is outside 5–7%. |
| EWC holds under MA(4) overlap | **PARTLY TRUE** | 7.03% at T = 24 with ν = 3; 8.10% when ν is forced to the overlap 4; 6.02% at T = 60. The 24-period case is marginal. |
| EWC fails at φ ≥ 0.8 and needs a persistence gate | **CONFIRMED** | 21.3% at T = 60, φ = 0.9; 13.05% at T = 250, φ = 0.9. |
| EWC power at 60 is 0.25 for IC 0.05 | **CONFIRMED** | 0.255; IC 0.03 gives 0.127, IC 0.10 gives 0.659. |
| Block bootstrap rejects 15.5% at T = 60, φ = 0.6 | **PARTLY TRUE** | 13.8% two-sided p-value; **6.4%** for the shipped positive-only classification. At 250: 9.2% two-sided, 4.8% positive-only. At φ = .9, 250: 26.0% two-sided, 14.2% positive-only. |
| The 24-period floor is the worst-calibrated point | **CONFIRMED** | HAC8: 16.1% at 24, 9.0% at 60, 5.9% at 250 under iid. EWC: 5.1, 5.0, 4.8%. The floor is unsafe for HAC and marginal for EWC. |

The HAC failure has a simple cause, which S06 states correctly: the Bartlett-weighted variance is downward-biased when the bandwidth is a large fraction of T, and the t(n−1) reference does not compensate. At T = 24, L = 8, the leading bias is about (1 + L)/T = 37.5% of γ0. The free lag makes the test a researcher degree of freedom: at T = 24, iid, the size runs from 9.35% (L = 3) to 16.1% (L = 8) to 24.75% (L = 12 in the φ = .6 case). The repository records the lag but does not constrain it.

**The block-bootstrap correction matters for the fix.** The shipped `significant` expression is `block_p < 0.05 and mean_ic > 0` (`engine.py:305–315`). A two-sided p-value rate of 13.8% therefore becomes a 6.4% false-positive rate for a positive result at T = 60. That is close to nominal and does not justify S06's "worse than the HAC it replaces" at moderate dependence. At φ = 0.9 the positive-only rate is 14.2%, which is still unacceptable. The uncentered, unstudentized p-value is not a valid two-sided test, and the classifier should not use it. The recommendation to remove it or rebuild it as a studentized, null-centered bootstrap stands; the severity should be MEDIUM–HIGH, not the 15.5% headline.

## 3. Is EWC over-engineered? Decision

No. The alternatives are worse at the lengths the system admits:

- Keeping HAC with a larger minimum T: at T = 250, φ = .6 the shipped test still rejects 9.6%, so a 250-period floor is needed for HAC. That discards almost all pilot data and still fails at φ = .9.
- A persistence gate plus the iid t: at T = 60, φ = .6 the iid t rejects 34.1% (S06's table; my HAC8 14.25% is the relevant comparator). A gate cannot repair a 34% test.
- Fixed-b NW with S = ⌊1.3√T⌋: 7.8% at T = 60 and 11.9% at T = 24 for φ = .6 (S06). It misses the tolerance at the floor.
- A studentized block bootstrap: defensible, but more code, a block-length rule and a finite-sample calibration burden. EWC is smaller and has a published fixed-b reference.
- Date-level aggregation: the IC series is already one observation per date; aggregation does not remove serial dependence in the series.

EWC is a ten-line estimator with a published reference and a closed-form bandwidth. It is the smallest change that meets the size target. The decision is **REPLACE HAC and the block classifier with EWC**, not "compare the menu".

Three amendments are required, and they are not optional:

1. **Floor.** At T = 24, φ = .6, EWC is 7.3%; under MA(4) it is 7.0–8.1%. Use EWC for T ≥ 36 (6.55% at 36, φ = .6; 6.07% at 38) and make T = 24–35 descriptive. If the owner insists on 24, the result must carry `UNRESOLVED_MARGINAL_SIZE` and cannot be a candidate gate.
2. **Overlap.** The EWC bandwidth must be at least the target overlap: ν = max(⌊0.4T^(2/3)⌋, h−1). Without this, an overlapping-target series at T = 24 has 8.1% size. Record ν and h.
3. **Power.** Every result must carry the MDE

   \[
   \mathrm{MDE}_{80} = 2.8016\sqrt{\frac{\hat\sigma_{IC}^2(1+\hat\rho)}{(1-\hat\rho)T}},
   \]

   and return `UNRESOLVED_UNDERPOWERED` when the declared minimum effect is below it. The formula is the standard two-sided 5%/80% normal approximation with the AR(1) variance inflation; it reproduces S06's 0.109 at T = 60 and 0.053 at 250 with σ = 0.15, ρ = 0.6. It is a screen, not a guarantee; the observed σ and ρ replace the declared values.

A persistence gate at lag-1 ≥ 0.7 is necessary: EWC at φ = .9 rejects 21% at T = 60. The gate should return `UNRESOLVED_HIGH_PERSISTENCE`, not "no skill".

## 4. The confirmation defect: reproduced, with a correction

I ran `python -s -m src.research.lab_v1 demo --out <temp> --experiments 3` and read `run/confirmation.json`, `run/summary.json` and the confirmation Temper result.

- Confirmation: `status CONFIRMED`, `experiment_id EXP-A`, `trials 23`, `deflation_basis NULL_ESTIMATOR_APPROXIMATION`, `sigma_sr_daily 0.1730`, `dsr 0.9986`.
- Selection accounting: `trials 3`, `dispersion.sigma_sr_per_period 0.6558855700476542`.
- `campaign.status(...)` returns `{"status": "VERIFIED", "confirmation": "CONFIRMED"}`.
- The confirmation record's keys contain no `trials`, no `trial_sharpe_sd`, no `deflation_basis`, no `dsr`.

This is exactly S09-F01. I then recomputed the confirmation DSR from its recorded daily returns:

| Basis | N | σ | DSR |
| --- | ---: | ---: | ---: |
| Shipped (null approximation) | 23 | 0.1730 (implied) | 0.9986 |
| Correct selection accounting | 3 | 0.6559 | **0.9597** |
| Incoherent mix | 23 | 0.6559 | **0.0091** |

The correct pair still clears 0.95, so **the demo's CONFIRMED label survives under the correct accounting, by 0.0097 of DSR.** S09's statement that "the demo's CONFIRMED is not a valid confirmation under the campaign's own rule" is too strong: the campaign's own confirmation rule is the stage classification, and the correct-accounting DSR passes it. What is invalid is the *evidence record*: it reports a DSR computed on a basis the selection accounting forbids, and `status` does not detect it. A candidate with a selection DSR near 0.96 would flip. That is enough for a CRITICAL scientific-integrity finding, but the consequence should be stated as "a CONFIRMED label can rest on an undeclared, anti-conservative basis; the label is not reproducible from the record", not "this label is false".

The root cause is a category error: the confirmation takes `ledger.count(...).configurations + 1` (`driver.py:237`) and supplies no dispersion, so it mixes a stage/configuration count with a null-estimator variance. The selection count is the distinct base Temper configurations (`accounting.py:144`). The fix is to pass the accounting object into `_confirmation`, set `trials` to the selection count and `trial_sharpe_sd` to the measured dispersion, refuse when the dispersion is not measurable, write an evaluation block into the confirmation record, and re-derive it in `status`. S09-WP01 specifies this correctly.

**One addition.** The primary N for confirmation should be the **declared** count, not a selectable convention. The set of hypotheses is chosen by the researcher; the gate is data-dependent. A confirmation that uses only the measured subset can hide a hypothesis that was stopped. The measured-only count should be a sensitivity, not the default. This is stronger than S09's `SELECTION_FAMILY_AND_DECLARED` option: make `DECLARED` the default and require an explicit owner decision to use the measured count.

## 5. Programme registry and PBO

**Registry.** S09-F02 is confirmed by code inspection: `write_confirmation` is create-once per output directory (`driver.py:270`), and nothing outside that directory records that the selection or confirmation panel was used. A second campaign with a new output directory can bind the same panels. S09's `LAB_PROGRAMME_REGISTRY_V001` design (append-only, hash-chained, cumulative N and pooled dispersion, panel one-use) is the right smallest fix. It is an accounting owner, not a second conductor; it must not execute anything.

Two refinements:

1. **Cumulative N across the pilot and the 100 campaign.** If the 100 campaign reuses or overlaps the pilot's selection data, the combined programme has more trials than either campaign. The registry must sum the measured strategies and pool the dispersion, or require a disjoint sample. S09 states this; it should be a P0 acceptance condition for the pilot, because the pilot is explicitly a prelude to the 100 campaign.
2. **Programme-level error control.** Cumulative N controls the deflation for the best strategy; it does not control the error rate across multiple confirmed candidates. If the programme confirms K candidates in K independent campaigns at a 5% gate, the family-wise error is 1 − 0.95^K (9.8% at K = 2, 40.1% at K = 10). The registry should record every confirmation attempt, and the programme should declare either a Holm/Bonferroni rule over confirmed candidates or a pre-registered cap on confirmations. This is a design decision for the owner, not an implementation detail.

**PBO.** The CSCV mathematics is correct and the split-by-split reference test passes. The campaign hardcodes `PBO_BLOCKS = 6` (`campaign.py:481`) and `MIN_DATES_PER_BLOCK = 5` (`campaign.py:482`). At 48 common dates that is 8 periods per block and 20 splits. If the true PBO is 0.4, the binomial SE of the estimate is √(0.4·0.6/20) = 0.110. A PBO of 0.4 is therefore not distinguishable from 0.5, and the default gate of 0.5 is vacuous for this group. S09-F04 is **CONFIRMED**, but the defect is precision and gate calibration, not the CSCV formula. The fix: choose the largest even S in [8, 16] with at least 5 periods per block (prefer 10+), report the number of splits and `pbo_se`, require at least 160 common dates for a confirmation group, and cap `maximum_pbo` at 0.2 for confirmation; a value above 0.5 should be refused outright (`campaign.py:202`). The demo's 2-strategy group is also too small for a probability; S09-F05 is right.

## 6. Readiness: R-04, R-05, R-06, R-07, R-09

| Criterion | Verdict | Reason |
| --- | --- | --- |
| R-04 Correct deflated Sharpe | **PARTIAL** | The function reproduces the published example (0.1132/0.9004) and the final candidate path uses the selection accounting. The confirmation path uses N = 23 and the null approximation, records neither basis nor DSR, and `status` verifies it. The criterion is system-level, not function-level. |
| R-05 Clean PBO matrix | **PARTIAL** | Grouping, failed-member inclusion and the split-by-split reference are correct. The campaign's 6 blocks/20 splits and 0.5 gate make the screen imprecise; `status` checks the matrix hash but does not rebuild the matrix from the base results. |
| R-06 Complete trial ledger | **PARTIAL** | The per-campaign ledger is complete and hash-chained. There is no programme registry, so the trial count resets across campaigns; "complete" is campaign-scoped. |
| R-07 Untouched confirmation period | **PARTIAL** | The demo's confirmation range (2021-07-23 to 2022-02-07) starts after the selection range (ends 2021-06-20), is written once and retunes on training rows only: the literal criterion passes. The panel is reusable across campaigns, so the scientific claim "untouched" is not programme-wide. The confirmation IC series has only 24 periods, at the worst-calibrated point. |
| R-09 Dependence-aware inference | **PARTIAL** | S06 is right: the shipped test rejects 14.25% at 60 and 9.60% at 250; the 24-period floor is unsafe; the block classifier is uncalibrated at high persistence. |

The literal-wording distinction matters. I would not mark R-07 FAIL: the code does what the sentence says. I would mark it PARTIAL and add a programme-level one-use requirement, because the sentence is too weak for the scientific claim it is used to support.

## 7. What both specialists missed

1. **The pilot's IC series is too short.** The demo's selection Whetstone result has `ic_periods = 38` (four folds of 10/10/10/8 test dates) and the confirmation has `ic_periods = 24` (six folds of 4 dates). At 38 periods, φ = .6, EWC size is 6.07% and power for IC 0.05 is about 15–18%; the 80% MDE is 0.136. At 24 periods the MDE is 0.171. A realistic cross-sectional IC of 0.03–0.05 is undetectable. The pilot protocol's 168-day selection range cannot produce the 250 periods at which EWC power for IC 0.05 reaches 0.73. This is not a code defect; it is a design defect in the pilot. Either lengthen the selection window to at least two years, pool more dates, or label every pilot result `EXPLORATORY_UNDERPOWERED`.
2. **The demo already contains a flipped verdict.** On EXP-C's recorded IC series (mean 0.0424, 38 periods), the shipped HAC(3) gives t = 2.18, p = 0.0358 and classifies `INCREMENTAL_SKILL_SUPPORTED`. EWC with ν = 4 gives t = 2.32, p = 0.0809. Same data, different reference; the result is not significant. The correct classification is `UNRESOLVED_UNDERPOWERED`, not `NO_INCREMENTAL_SKILL`, because the design could not detect 0.042. This is the strongest evidence that S06-F01/F02/F09 are not academic.
3. **The confirmation gate is a 24-period test.** The confirmation's Whetstone IC series is exactly 24 periods. The synthetic signal is so strong (mean IC 0.66) that it passes trivially, but a realistic confirmation signal would be tested at the floor. The 250-day confirmation requirement is not enough: with daily data, 250 days should yield ~250 IC periods, but the fold construction yields 6 × 4 = 24 test dates. The fold generator, not the calendar range, is the binding constraint. This needs a design fix in the Whetstone confirmation spec.
4. **`EXPLORATORY_CONFIRMED` is not yet meaningful.** S09-F05 proposes it for the 10-experiment pilot. A label is meaningful only if it changes a decision. Define it as: a pre-registered out-of-sample check passed, but the selection family has fewer than 10 measured strategies, or the confirmation MDE exceeds the declared effect, or the confirmation series has fewer than 60 periods. It must carry the reason and the MDE, must not be exported or promoted, and must not be counted as a confirmed finding. Without those conditions it is a euphemism for an exploratory result.
5. **The "best of N" is not the only selection.** The campaign selects the first eligible candidate in declared order (`CONFIRMATION_SELECTION`). The declared order is a researcher choice. A candidate that is second in order is never confirmed even if it is better. The DSR accounts for the number of strategies, but not for the ordering rule. This is a minor point (the rule is pre-registered), but it should be stated in the confirmation record: `selection_rule: FIRST_ELIGIBLE_IN_DECLARED_ORDER`, and the full eligible list, not only the confirmed one.

## 8. Recommendation changes for the principal

1. **S06 headline correction.** Replace "20.1% at 24 iid" with "16.1% at the calibration test's lag 8; 20.1% at a larger lag; the size is a function of the free lag (9.4–27.9% at lags 3–12)". This does not weaken the finding; it makes it reproducible.
2. **S06 EWC amendment.** Keep EWC, but set the classification floor to 36 periods (24–35 descriptive), require ν ≥ h−1 and record ν, and state the measured size as 5.0–7.3% (8.1% under MA(4) at 24), not 5–7%.
3. **S06 block-bootstrap correction.** State the two-sided p-value rate (13.8% at 60) and the positive-only classification rate (6.4%); remove the block classifier on the high-persistence failure and the invalid p-value, not on the 15.5% headline.
4. **S09 confirmation consequence.** Keep F01 as CRITICAL, but state that the demo's label survives under the correct N = 3 accounting (DSR 0.9597); the defect is that the record's DSR is on a forbidden basis, status verifies it, and a weaker candidate would flip. The fix is the accounting object plus the record plus `status`, as specified.
5. **S09 primary N.** Make the declared count the primary N for confirmation and the measured count a sensitivity. Do not leave the convention as a menu.
6. **S09 programme error control.** Add a programme-level rule over confirmation attempts (Holm/Bonferroni over confirmed candidates, or a pre-registered cap), not only cumulative N.
7. **PBO.** Keep the CSCV code. Replace the fixed 6 blocks with a dynamic even S (≥ 8, ≥ 5 periods per block), report `pbo_se`, require ≥ 160 common dates for confirmation, and cap `maximum_pbo` at 0.2 for confirmation / 0.5 absolute.
8. **Pilot design.** Add an IC-period and MDE gate to the pilot protocol. A selection fold set that yields fewer than 60 IC periods cannot support a confirmatory claim. Print the MDE per experiment and label `EXPLORATORY_UNDERPOWERED` where it exceeds the declared effect.
9. **Readiness.** Mark R-04, R-05, R-06, R-07 and R-09 PARTIAL. Do not mark R-07 FAIL; mark it PARTIAL and add the programme-level one-use condition.

## 9. Unresolved

- **EWC at 24–35 periods.** My size estimates at 24 are 5.1–7.3%, but the power is low and the MA(4) case is 7.0–8.1%. A 36-period floor is my judgement, not a published rule. A targeted calibration at 30/36/42 periods with 4,000 draws would settle it.
- **The real IC dependence.** All calibration is AR(1), MA(4), t(5) and GARCH synthetic. No real IC series exists. The actual lag-1 and cross-sectional dependence of a licensed panel may be worse; the persistence gate and MDE must be re-measured on the pilot data before the 100 campaign.
- **Programme-level alpha.** The correct error-control procedure across K campaigns depends on how many candidates the programme will confirm and whether the campaigns are independent. The owner must choose a rule before the pilot, not after.
- **The confirmation gate.** I did not test whether a pre-registered one-sided persistence t-test with an MDE would be more powerful than the DSR on a 250-day panel. S09-WP08 proposes it; it needs a power comparison before adoption.
- **PBO S.** The right S depends on the panel length and the block-length floor. I did not run a CSCV simulation at S = 8/12/16 to measure the bias-variance trade-off; the 0.11 SE at 20 splits is analytic.

## Appendix A — Diagnostics

All in `%TEMP%`; no repository file changed. Python 3.13.15, `python -s`, numpy/scipy from `requirements-offline-ci.txt`.

1. `C2_mc.py` — HAC copy and true EWC; seed 424242; 4,000 reps for size, 1,500 for power. Cells: T ∈ {24, 36, 38, 60, 120, 250}, φ ∈ {0, 0.6, 0.9}, MA(4). Outputs quoted in §2–3.
2. `C2_block.py` — imports `src.research.whetstone_v1.engine._block_means`; 500 reps, 400 block draws, L = 8. Positive-only and any-sign rejection rates: 6.4/13.8% at 60, 5.6/12.0% at 120, 4.8/9.2% at 250, 14.2/26.0% at 250 φ = .9.
3. Demo: `python -s -m src.research.lab_v1 demo --out C:/Users/runni/AppData/Local/Temp/c2demo2 --experiments 3`. Read `run/confirmation.json`, `run/summary.json`, `run/confirmation/EXP-A/temper/result.json`.
4. DSR recomputation from the confirmation daily returns: N = 3, σ = 0.6558855700476542 → 0.9597; N = 23, same σ → 0.0091; N = 23, σ = None → 0.9986.
5. Whetstone series: `work/EXP-A|B|C/whetstone/result.json`; IC periods 38 (selection) and 24 (confirmation). EXP-C: HAC(3) t = 2.18, p = 0.0358; EWC ν = 4, t = 2.32, p = 0.0809.
6. `campaign.status(".../run")` → `VERIFIED`, confirmation `CONFIRMED`.

## Appendix B — References

- Lazarus, E., Lewis, D. J., Stock, J. H., & Watson, M. W. (2018). HAR inference: recommendations for practice. *Journal of Business & Economic Statistics* 36(4), 541–559. Equation (10), ν = 0.4T^(2/3), t_ν reference. Read in the published text; `REPORTED` for the Monte Carlo table.
- Kiefer, N. M., & Vogelsang, T. J. (2005). A new asymptotic theory for heteroskedasticity–autocorrelation robust tests. *Econometric Theory* 21(6), 1130–1164. Cited by S06; not independently read.
- Müller, U. K. (2004). A theory of robust long-run variance estimation. Cited by LLSS; not independently read.
- Künsch, H. R. (1989); Politis, D. N., & Romano, J. P. (1994); Patton, A., Politis, D. N., & White, H. (2009). Block-bootstrap references cited by S06; not independently read.
- Bailey, D. H., & López de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5), 94–107. The repository's reproduction 0.1132/0.9004 was not re-derived here; the confirmation defects are independent of the formula.
- Bailey, D. H., Borwein, J., López de Prado, M., & Zhu, Q. J. (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4), 39–69. Cited by S09; S = 16 / 12,870 splits is their default.

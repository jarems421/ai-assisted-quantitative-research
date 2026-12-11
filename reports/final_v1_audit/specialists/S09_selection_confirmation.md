# S09 - Selection, deflated Sharpe, PBO and confirmation

**2026-12-10. Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only audit. No production change. Every number below is synthetic or a diagnostic; none is evidence about markets.**

## 0. Summary

The deflated Sharpe and CSCV implementations are mathematically sound. The golden test reproduces SR0 = 0.1132 and DSR = 0.9004, the PBO matches a split-by-split reference, the ledger is hash-chained, a mixed family is refused, and `status` re-derives the accounting. The defects are at the accounting boundaries.

1. **The confirmation ignores the selection accounting.** It takes the trial count from the ledger (22 + 1 in the demo) and supplies no cross-trial dispersion, so the DSR uses `NULL_ESTIMATOR_APPROXIMATION`. The demo confirmed a candidate with N = 23 and the approximation, while the selection final used N = 3 and `DECLARED_TRIAL_DISPERSION`; the confirmation DSR (0.9986) was higher than the selection DSR (0.9949).
2. **There is no programme registry.** A second campaign with a new id and output directory bound the same selection and confirmation panels; `check` was READY, `run` completed, and the second summary was `CONFIRMED` with `status` VERIFIED. A panel is one-use inside one output, not across the programme.
3. **Candidate discovery uses an order-dependent ledger count.** The base runs used N = 6, 11 and 16; the final count was 3. The base classification decides who becomes a candidate, so a marginal strategy can be suppressed before the final rerun. The docs assume the final rerun repairs this; it repairs only the candidates.

The PBO screen uses 6 blocks and 20 splits, with a split-level standard error near 0.11, and a PBO of 0.5 passes. The paper's default is S = 16 and 12,870 splits. A three-strategy family can confirm, where neither statistic is credible.

R-04, R-05, R-06 and R-07 are PARTIAL, not PASS. The most important recommendation is to pass the campaign accounting into the confirmation and record its basis; the second is the programme registry. Both are code, not data.

## 1. Purpose, current implementation and consumers

### 1.1 What the layer is for

The selection layer answers four questions after the stage results exist:

1. Given the measured strategies, is the best-looking Sharpe beyond what the maximum of that many trials would produce under no skill? The deflated Sharpe ratio (DSR) is the answer.
2. Given a declared comparable family, does the in-sample winner stay above the out-of-sample median across symmetric time splits? The probability of backtest overfitting (PBO) is the answer.
3. Which candidate, if any, is eligible for the one confirmation run?
4. Was the confirmation run on an untouched later sample, and is its record bound to the selection?

The layer is not a conductor. `lab_v1` owns the campaign; `temper_v1` owns the backtest and the two statistics; `accounting.py` owns the counts; `campaign.py` owns the PBO groups and status; `driver.py` owns execution and confirmation; `ledger.py` owns the append-only record.

### 1.2 The implemented accounting

**Selection unit.** `accounting.py:39` declares `SELECTION_UNIT = "DISTINCT_BASE_TEMPER_CONFIGURATION"`. `selection_family` (`accounting.py:144-192`) takes one base Temper variant per experiment that produced a return series, orders by experiment id, computes the per-period Sharpe of each, and computes:

```text
SR_i = mean(r_i) / sd(r_i),                 sample sd, per-period units
sigma_SR = sqrt( sum_i (SR_i - mean(SR))^2 / (n - 1) )
trials = n = number of measured base strategies
declared_experiments = len(manifest.experiments)
not_measured = declared_experiments - n
```

The body also stores a `returns_sha256` per member, a descriptive `effective_trials` participation ratio `(sum lambda)^2 / sum lambda^2` of the trial return correlation matrix, a rationale, and a hash over the whole body.

**Deflated Sharpe.** `deflated_sharpe_from_moments` (`engine.py:167-201`) implements Bailey and Lopez de Prado (2014):

```text
SR0 = sigma_SR * [ (1 - gamma) * Z^-1(1 - 1/N)
                   + gamma * Z^-1(1 - 1/(N e)) ]
Var(SR) = (1 - skew*SR + (kurt - 1)/4 * SR^2) / (T - 1)
DSR = Phi( (SR - SR0) / sqrt(Var(SR)) )
```

`skew` and `kurt` are the sample skewness and the raw (non-excess) kurtosis of the selected return series. `SR` is per-period, not annualised. If `sigma_SR` is missing, the code substitutes `sqrt((1 + 0.5*SR^2)/(T-1))` and labels the result `NULL_ESTIMATOR_APPROXIMATION`. If `N = 1` it uses `SR0 = 0` and the label `SINGLE_TRIAL_NO_DEFLATION`. Otherwise the basis is `DECLARED_TRIAL_DISPERSION`.

**Candidate path.** `_temper_block` (`driver.py:37-103`) runs the base and the cost-stress Temper variants. Each variant's `evaluation.trials` is set to `max(spec.trials, ledger.count(campaign_id).configurations + 1)` (`driver.py:55-58`). `base_pass` is the base variant's classification. Only a `base_pass` experiment becomes a candidate. `_final_evaluate` (`driver.py:106-175`) reruns the selected base configuration with `trials = accounting["trials"]` and `trial_sharpe_sd = accounting["dispersion"].sigma_sr_per_period`, and the candidate is eligible only if the final classification is `POSITIVE_NET_PERFORMANCE_AFTER_COSTS`, the candidate's PBO group passes, and the final `deflation_basis` is `DECLARED_TRIAL_DISPERSION` or `SINGLE_TRIAL_NO_DEFLATION` (`driver.py:489-491`).

**PBO.** `_build_pbo` (`campaign.py:492-565`) groups every base variant by `_pbo_key` = hash of the declared `comparison_family` plus the full portfolio and cost dictionaries. A family with one member is `NOT_COMPUTED`. A family with at least two members and at least 30 common dates is written as a CSV matrix, aligned on the intersection of dates, truncated to a multiple of 6 blocks, and passed to `P.compute(matrix, 6)`. `_pbo_screen` (`campaign.py:463-479`) is PASS only if every candidate's group passes; `FAIL` and `NOT_COMPUTED` block confirmation. A group's screen is `PASS` if `pbo <= maximum_pbo`.

**Confirmation.** `_confirmation` (`driver.py:177-278`) builds the confirmation Whetstone spec from the selection spec, retunes the declared grid inside each confirmation fold, runs Whetstone and Temper on the later panel, and writes `confirmation.json` once. The Temper spec's trial count is `max(template.trials, ledger.count(campaign_id).configurations + 1)` (`driver.py:237-238`); there is no `trial_sharpe_sd`. The status is `CONFIRMED` if the confirmation Whetstone classification is `INCREMENTAL_SKILL_SUPPORTED` and the confirmation Temper classification is `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` (`driver.py:250`). The confirmation record stores the ranges, model, tuning, classifications and result hashes, but not the deflation basis, the trial count or the DSR (`driver.py:251-272`).

**Ledger and status.** `ledger.py` appends a hash-chained record for every stage, tuning pass, cost variant and confirmation; `count` sums the `trials` field. `write_confirmation` is create-once. `campaign.status` (`campaign.py:697-878`) re-reads the plan, the ledger, the stage result hashes, the PBO matrix and result hashes, the accounting and the confirmation classifications, and returns `VERIFIED` or `ARTIFACT_CHANGED`.

**Consumers.** `campaign.status`, `campaign.report`, the Battle bridge (a confirmed candidate), the Armoury/memory records, and the readiness record consume these outputs. None of them authorises a trade.

### 1.3 What the demo actually did

Command: `python -s -m src.research.lab_v1 demo --out /tmp/s09/demo` (exit 0). The summary and artifacts show:

| Experiment | Base N | Base basis | Final N | Final basis | Final DSR | Eligible |
| --- | ---: | --- | ---: | --- | ---: | --- |
| EXP-A | 6 | `NULL_ESTIMATOR_APPROXIMATION` | 3 | `DECLARED_TRIAL_DISPERSION` | 0.9949 | yes |
| EXP-B | 16 | `NULL_ESTIMATOR_APPROXIMATION` | 3 | `DECLARED_TRIAL_DISPERSION` | 0.9942 | yes |
| EXP-C | 11 | `NULL_ESTIMATOR_APPROXIMATION` | not run | - | 0.316 at base | no |

The selection family is 3 strategies with `sigma_SR = 0.6559` per period. The confirmation of EXP-A used N = 23, no sigma, `NULL_ESTIMATOR_APPROXIMATION`, and DSR = 0.9986; `status` reports `CONFIRMED` and `VERIFIED`. The ledger has 24 configurations across 20 records; the PBO group for EXP-A/B has 2 strategies, 48 common dates, 20 splits and PBO = 0.4, screen PASS; EXP-C's single-member group is `NOT_COMPUTED`.

These are not hypothetical code paths. They are the recorded output of the repository's own demo.

## 2. Prior research and its implementation

| Prior item | Recommendation | Implemented? | Faithful? | Challenge |
| --- | --- | --- | --- | --- |
| D-28 | `REPLACE` the DSR: the old formula omitted `sqrt(V[SR_n])` and used daily units. | Yes. `deflated_sharpe_from_moments`; golden test `test_paper_example` reproduces 0.1132/0.9004. | Yes at the function level. | The function is correct; the campaign does not use it consistently. The base stage and the confirmation use the approximation. F01, F03. |
| D-29 | `KEEP` CSCV; fix only the matrix it receives. | Yes. Grouped by declared family and policy; failed variants included; split-by-split reference test. | Yes for grouping and maths. | The block count and gate are not faithful to the paper's operating regime: 6 blocks/20 splits vs the S = 16 default; a 0.5 PBO passes. F04, F07. |
| D-42 | `DEFER` CPCV/path-based PBO. | Still deferred. | Yes. | No objection. The untouched confirmation is the higher priority. |
| Prior review, "the trial count must include every inspected configuration" | Count every portfolio and cost variant. | No. The implementation counts distinct base Temper configurations; cost stress and tuning are excluded and reported. | Partly. Cost stress is not selectable, so exclusion is defensible. Tuning and gate-stopped hypotheses are recorded as sensitivities but do not gate. | A candidate can pass the primary count while the conservative count fails. F06. The change is defensible only if the sensitivity gates confirmation. |
| REC-PORT-5, "cost-sensitive, not a candidate" | A candidate that dies at higher costs is not a candidate. | No. Cost stress is run and reported; candidacy uses the 1.0 cost only. | No. | Cross-component S08-F04. A candidate profitable only at the base cost can be confirmed. The DSR cannot fix a cost-assumption artefact. |
| `SCIENTIFIC_COMPLETION_V001` | One trial definition; the final DSR uses the same set for N and dispersion; PBO groups by declared family; 30 common dates. | Yes for the final rerun and the PBO groups. | Yes for the final rerun. | The base stage and the confirmation were not migrated. The report's statement that "the final candidate rerun uses the complete selection-family trial count" is true; the implication that the campaign's confirmation does too is false. F01, F03. |
| `READINESS.md` R-04, R-05, R-06, R-07 | All four PASS. | - | - | All four are PARTIAL. The DSR function is correct; the campaign's confirmation and base use are not. PBO is clean but coarse. The ledger is complete per campaign but not across the programme. Separation is enforced within a campaign but reuse is not prevented. |

The prior research was right about the formula and the family matrix. It underestimated the boundary problem: a correct function can be used at the wrong count, the wrong dispersion and the wrong moment. The implementation's own docs (`docs/lab_v1.md:155`) acknowledge the base count is order-dependent, but the repair is applied only to the candidates. The confirmation is not discussed in the accounting section at all.

## 3. Independent research

### 3.1 The deflated Sharpe ratio

Bailey and Lopez de Prado (2014) define the DSR as a probabilistic Sharpe ratio whose threshold is the expected maximum Sharpe under no skill:

```text
E[max SR_n] ~= sqrt(V[SR_n]) * ((1 - gamma) Z^-1(1 - 1/N)
                                + gamma Z^-1(1 - 1/(N e)))
DSR = PSR(SR0) = Phi( (SR - SR0) * sqrt(T - 1)
                     / sqrt(1 - skew*SR + (kurt - 1)/4 * SR^2) )
```

The paper's example (annualised SR 2.5, T = 1250 daily observations, N = 100, V[SR_n] = 0.002, skew = -3, kurtosis = 10) gives SR0 = 0.1132 in daily units and DSR = 0.9004. The repository's `tests/test_lab_v1.py:255-266` reproduces both values to three places, and the two DSR tests pass (`Ran 8 tests ... OK`). The implementation uses the per-period Sharpe, the raw kurtosis (`fisher=False`) and the `T - 1` denominator, which are the paper's conventions.

The paper's `N` is the number of independent trials. The repository uses the raw measured count. Under positive correlation between strategies, the raw count is larger than the effective count, so the expected maximum and the hurdle are larger: the test is conservative. The participation ratio is reported as descriptive. Using it to lower N would lower the hurdle, which is the anti-conservative direction; the repository correctly does not gate on it.

The paper's formula is a single-test diagnostic. It does not model dependence between strategies beyond the measured cross-trial dispersion; it assumes the expected-maximum approximation for independent trials. It is not a substitute for a holdout. The repository's own `docs/temper_v001.md` says this.

The weakness is not the formula. It is that `sigma_SR` must come from the same trials as `N`, and the confirmation supplies neither. In the demo the selection family's `sigma_SR` is 0.6559 per day; the confirmation's fallback is the null-estimator approximation, which is derived from the selected series' own SR and T, not from the cross-trial dispersion. The fallback can be smaller than the measured dispersion, so the confirmation can be *more lenient* than the selection gate. That is the opposite of what a confirmation is for.

### 3.2 The probability of backtest overfitting

Bailey, Borwein, Lopez de Prado and Zhu (2017) define CSCV over a `T x N` matrix of synchronous returns. Split the rows into `S` contiguous equal blocks; for every choice of `S/2` blocks, select the best in-sample Sharpe and find its out-of-sample relative rank `omega = rank/(N+1)`; `lambda = log(omega/(1-omega))`; PBO is the share of splits with `lambda <= 0`.

The paper's default is `S = 16`, which gives `C(16,8) = 12,870` splits; it reports an estimation error below 0.0045 at that count. The paper also requires the columns to be comparable configurations on a common sample, and it warns that `N` must be much larger than 10 for the logits to take enough values.

The repository's `pbo.py` matches the paper's split-by-split logic and the test `test_matches_an_independent_split_by_split_reference` passes. The campaign, however, fixes `S = 6` and `MIN_DATES_PER_BLOCK = 5` (`campaign.py:481-482`). A 30-date group is accepted, with 5 periods per block and 20 splits. The split-level standard error of a PBO estimate near 0.5 is `sqrt(0.25/20) = 0.112`; a PBO of 0.4 is not distinguishable from 0.5. The screen `pbo <= maximum` with a default `maximum = 0.5` passes a coin toss. The demo's group has 48 dates, 20 splits and PBO = 0.4; the screen is PASS.

The paper's `S = 16` is feasible in the repository's own guard: `TOO_MANY_SPLITS` is 20,000, and `C(16,8) = 12,870`. A 1,000-day selection sample with S = 16 gives 62 days per block. A 250-day confirmation sample with S = 8 gives 31 days per block and 70 splits, with a standard error near 0.06. The fixed six-block rule is unnecessarily coarse at both lengths.

The PBO is not a significance test and does not prove an edge. Its role is a selection diagnostic. A diagnostic that cannot distinguish 0.3 from 0.5 is not doing the job the campaign assigns it.

### 3.3 Multiple testing, the t-hurdle and the false-discovery rate

The empirical asset-pricing literature gives the programme its prior and its hurdle.

- Harvey, Liu and Zhu (2016) argue that a new factor should clear a t-statistic above 3.0, not 1.96, after accounting for the number of factors tried.
- Hou, Xue and Zhang (2020) replicate 452 anomalies; many fail, especially after value weighting. The RFS special-issue summary reports that 65% disappear with value weighting and 18% survive after the Harvey-Liu-Zhu hurdle.
- Jensen, Kelly and Pedersen (2023) estimate a Bayesian replication model and report a 55.6% baseline replication rate (61.3% after excluding factors that were insignificant in the original studies), cluster the factors into 13 themes, and find out-of-sample evidence across 93 countries. Their conclusion is less pessimistic than the "replication crisis" label.
- Chen and Zimmermann (2022) reproduce 319 characteristics; for the 161 that were clearly significant in the original papers, 98% of long-short portfolios have t-statistics above 1.96 in the original sample. Their point is that the replication rate depends on whether the original result was significant.
- McLean and Pontiff (2016) document post-publication decay in anomaly returns, consistent with publication bias and data mining.

The implication for Research OS is not "everything is false" or "everything replicates". It is that the prior depends on the hypothesis and the measurement, and the false-discovery rate depends on that prior. The DSR gate at 0.95 is a multiple-testing hurdle, not a 1.96 test. At N = 10 with a cross-trial annualised dispersion of 0.5, the DSR hurdle is about 0.79 annualised Sharpe; at N = 100 it is about 1.27. The power calculation below shows the minimum detectable effect is much higher, 1.6-2.4 annualised at 4 years. This is at or above the Harvey-Liu-Zhu t = 3.0 hurdle. The gate is not weak.

The false-discovery rate is a different quantity. Under a simple mixture with a per-candidate false-positive rate `alpha = 0.05`, prior `pi` and power `1 - beta`:

```text
FDR = (1 - pi) * alpha / ( pi * (1 - beta) + (1 - pi) * alpha )
```

| Prior `pi` | Power 0.5 | Power 0.8 |
| ---: | ---: | ---: |
| 0.05 | 0.655 | 0.543 |
| 0.10 | 0.474 | 0.360 |
| 0.20 | 0.286 | 0.200 |
| 0.30 | 0.189 | 0.127 |

A 5% gate does not imply a 5% false-discovery rate. With a low prior, most confirmed candidates can be false. The programme must report this sensitivity and must not describe a confirmed candidate as a discovery. The DSR's N adjustment lowers the per-candidate false-positive rate for the selected strategy, but the confirmation and the PBO filter also change the power; the table is a planning device, not a claim.

### 3.4 Confirmation design: selection-adjusted or persistence?

A confirmation is a fresh test on a sample that was not used for selection. There are two defensible gates.

**Selection-adjusted DSR.** Reuse the selection family's N and `sigma_SR`, and require the confirmation's DSR to clear 0.95. This asks: does the out-of-sample Sharpe exceed the expected maximum of the selection trials? It is conservative, because the out-of-sample Sharpe is a new estimate, not the maximum of the N trials. It is the natural continuation of the selection gate. It is the current intent.

**Persistence t-test.** Test the confirmation's mean net return against zero with a one-sided t-test at a pre-declared alpha, a minimum track record and a declared minimum detectable effect. This asks: does the candidate's net return persist on the new sample? It is the standard holdout test and it is more powerful. It does not adjust for the selection, because the selection was already adjusted at the selection stage. It is a valid second stage if the confirmation sample is genuinely untouched and the procedure is frozen.

The repository uses neither correctly. It uses a DSR with the wrong N and the wrong dispersion. The minimal correction is the selection-adjusted DSR. The power analysis shows that at 250 confirmation days, N = 10 and `sigma_ann = 0.5`, the selection-adjusted DSR needs a true annualised SR near 2.4 for 80% power; at 500 days, near 2.0; at 1,000 days, near 1.6. A 250-day confirmation is a powerful filter against weak effects and a weak filter for true moderate effects. If the owner wants the confirmation to detect a 1.0-1.5 annualised effect, the confirmation must be longer or the gate must be a persistence t-test with a pre-declared MDE.

The recommendation is to implement both behind a declared `confirmation_gate`, default `SELECTION_ADJUSTED_DSR` (after fixing N and sigma), and allow `PERSISTENCE_T` only with a pre-registered power table. The pilot's calibration compares the null rejection rate and the power; the choice is then evidence-based, not a post-hoc loosening. This is a genuine empirical choice and is labelled as such in the work package.

The confirmation's tuning is a separate issue. `RETUNE_EACH_CONFIRMATION_FOLD` selects hyperparameters inside each confirmation training fold. That is part of the frozen procedure, not a campaign-level strategy selection. The primary DSR N should be the selection family N; the tuning candidates are a sensitivity (`N + tuning_candidates`) and must be recorded. The current code adds the tuning and stage records into `total`, which is neither the selection family nor a clean confirmation count.

### 3.5 Programme-level accounting and the one-use confirmation

The DSR's N is the number of trials in one selection. A research programme runs many campaigns. If ten 10-experiment campaigns use the same selection panel and each computes N = 10, the true selection is over 100 strategies, and each campaign's DSR is too lenient. The repository has no registry that accumulates this.

The same gap applies to the confirmation. A confirmation panel is one-use inside one output directory (`write_confirmation` refuses a second write to the same path), but a new campaign with a new output path can reuse the same panel. A failed confirmation can be retried on the same data by starting a new campaign. That is optional stopping. The fix is a create-once, hash-chained programme registry keyed by the selection dataset hash and range, the confirmation panel hash and range, and the candidate configuration. A new campaign on an overlapping selection range must either declare `CUMULATIVE` and include the prior measured strategies in N and the pooled dispersion, or use a disjoint sample. A confirmation panel that has been used is refused for a new candidate; a new panel is required after a failure. This is the only way the programme-level multiple-testing and one-use claims can be true.

The effective-trials literature (Lopez de Prado 2019; the DSR paper's Appendix 3) offers a lower effective N for correlated trials. The repository reports the participation ratio but does not gate on it. That is the correct direction: a lower N would lower the hurdle. The programme registry should store the raw per-strategy Sharpes so a pooled dispersion can be computed; the raw N remains the conservative count.

### 3.6 The Objective A programme

The 10-experiment pilot and the 100-experiment campaign are different scientific objects. The pilot is a calibration study; the campaign is the first confirmatory programme.

**The 10-experiment pilot.** Ten hypotheses, at least three economic families, 1,000+ trading days of selection, 500+ days of confirmation (250 is the minimum but is underpowered), one confirmation. The pilot's purposes are to measure the stage pass rates, the cross-trial dispersion, the DSR/PBO behaviour under the real data pipeline, the analyst effort and the cost. Its confirmed candidates should be labelled `EXPLORATORY_CONFIRMED`, not `CONFIRMED` for promotion to Battle. A three- or ten-strategy selection is not enough to establish a mechanism; the 100-experiment campaign or a pre-registered replication is the confirmatory step. This protects the programme from overclaiming the pilot.

**The 100-experiment campaign.** One hundred pre-registered hypotheses in 10-20 economically distinct families, 1,500+ trading days of selection, 500+ days of confirmation, one confirmation per campaign, and a programme registry that accumulates the measured strategies across campaigns on overlapping data. The campaign should expect fewer confirmations than the pilot because N = 100 raises the hurdle: at `sigma_ann = 0.5` and 4 years, the DSR MDE is about 2.1 annualised; at `sigma_ann = 1.0`, about 3.4. A planning range of 2-5 confirmed is a prior, not a promise; the report must show the FDR sensitivity.

**Power table.** The exact minimum detectable annualised Sharpe for 80% power at the 0.95 DSR gate, computed by solving the DSR equation with normal moments and a zero mean under the null:

| N | sigma_ann | 1 year | 2 years | 4 years | 8 years |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 0.5 | 2.45 | 1.96 | 1.61 | 1.37 |
| 10 | 0.75 | 2.84 | 2.35 | 2.01 | 1.76 |
| 10 | 1.0 | 3.24 | 2.75 | 2.40 | 2.16 |
| 100 | 0.5 | 2.93 | 2.44 | 2.09 | 1.85 |
| 100 | 0.75 | 3.57 | 3.07 | 2.73 | 2.48 |
| 100 | 1.0 | 4.21 | 3.71 | 3.36 | 3.12 |

`sigma_ann` is the cross-trial Sharpe dispersion, annualised; it is unknown before the pilot. The table shows the cost of a short sample and a diverse trial family. A 250-day confirmation at N = 10 and `sigma_ann = 0.5` needs a 2.45 annualised SR, which is a very strong effect. The pilot should measure `sigma_ann` and report the actual MDE; the 100-campaign should use the measured value in its pre-registration.

**A good null campaign.** Twenty pure-null strategies with realistic dependence and costs, ten replications (forty at the unit level), and no candidate. Acceptance: the DSR gate passes in at most 2 of 40 replications; the PBO of the null groups lies between 0.3 and 0.7; no campaign produces a confirmation. The repository's `tests/test_inference_calibration_v1.py` already has a 40-replication null control at the unit level (0 of 40 pass); the null campaign is the end-to-end version.

**What counts as credible.** A confirmed candidate with a pre-registered plan, a declared family, a PBO pass, a selection-adjusted DSR (or a pre-registered persistence test with adequate power), a genuinely untouched confirmation, a named economic mechanism, and a Battle prospective test. It is not an edge, a forecast or an order. The FDR sensitivity is part of the claim.

**What to preregister.** The objective and hypotheses; the families and their economic mechanisms; the predictor and outcome definitions; the selection and confirmation ranges; the trial-count convention; the DSR and PBO gates; the minimum selection and group sizes; the confirmation gate and its alpha/MDE; the expected dispersion; the expected base rate and the FDR sensitivity; the stop rules; the owner and the plan hash. The owner writes the scientific fields; an assistant may prepare the template but must not fill them.

## 4. Findings

### S09-F01 - The confirmation uses the ledger count and the null approximation, not the selection accounting

**Severity** CRITICAL. **Confidence** CONFIRMED. **Priority** P0. **Component** confirmation / DSR.
**Locations** `src/research/lab_v1/driver.py:237-238` (`_confirmation`), `driver.py:250` (status), `src/research/temper_v1/engine.py:187-201` (DSR basis), `engine.py:356-361` (classification), `src/research/lab_v1/campaign.py:856-870` (status confirmation checks).
**Current behaviour.** The confirmation Temper spec sets `trials = max(template.trials, ledger.count(campaign_id).configurations + 1)` and never sets `trial_sharpe_sd`. The DSR therefore falls back to `NULL_ESTIMATOR_APPROXIMATION`. The Temper classification `POSITIVE_NET_PERFORMANCE_AFTER_COSTS` requires only `total_return > 0`, `sharpe > 0` and `dsr >= 0.95`; it does not check `deflation_basis`. The confirmation status requires only the Whetstone and Temper classifications. The confirmation record does not store the basis, trial count, sigma or DSR. `status` re-reads the classifications and result hashes, not the evaluation.
**Evidence.** `VERIFIED-RUN`: the demo confirmed EXP-A with N = 23, `deflation_basis = NULL_ESTIMATOR_APPROXIMATION`, `sigma = None`, DSR = 0.9986. The selection final for the same candidate used N = 3, `DECLARED_TRIAL_DISPERSION`, DSR = 0.9949. The confirmation DSR is higher. `python -s -m src.research.lab_v1 status --out /tmp/s09/demo/run` returns `VERIFIED` and `CONFIRMED`. The scratch inspection is `/tmp/s09/inspect_artifacts.py`; the output is in Appendix A.
**Root cause.** The accounting object exists only in the selection path. `_confirmation` was written before the accounting fix and still uses the live ledger count. The classification's basis check was added to the final candidate path (`driver.py:489-491`), not to the confirmation.
**References.** Bailey and Lopez de Prado (2014); `docs/lab_v1.md:155-157`; `SCIENTIFIC_COMPLETION_V001.md`.
**Alternatives.** (a) Reuse the selection accounting (recommended). (b) Recompute the confirmation DSR in Python from the result's daily returns with the selection N and sigma. (c) Use a persistence t-test with a pre-declared MDE (WP08). (d) Label the confirmation `CONFIRMED_APPROXIMATION` and forbid promotion; this preserves the defect and only renames it.
**Recommended solution.** Pass `accounting` into `_confirmation`; set `trials = accounting["trials"]` and `trial_sharpe_sd = accounting["dispersion"]["sigma_sr_per_period"]`; refuse the confirmation with `CONFIRMATION_NO_DISPERSION` if the dispersion is not measured. Require the confirmation Temper result's `deflation_basis` in `{DECLARED_TRIAL_DISPERSION, SINGLE_TRIAL_NO_DEFLATION}` and `trials == accounting["trials"]`. Add an `evaluation` block to `confirmation.json` with `{trials, sigma_sr_per_period, deflation_basis, dsr, sr0_daily, trial_accounting_sha256}`. `status` re-derives the block from the confirmation spec/result and the accounting, and refuses a mismatch as `CONFIRMATION_EVALUATION_CHANGED`.
**Expected benefit.** A `CONFIRMED` label means the same selection-adjusted standard was applied to the confirmation. The anti-conservative path is closed.
**Scientific risks.** A strict gate rejects more candidates; that is the intended direction. The power issue is separate (F10), and the optional persistence gate is the mitigation.
**Effort** M. **Dependencies** none, but WP02 must reuse the same record.
**Verification.** `test_confirmation_uses_selection_accounting`: the confirmation spec N equals `summary["selection_family_trials"]`, the sigma equals the accounting sigma, the result basis is `DECLARED_TRIAL_DISPERSION`, the record carries the evaluation, and `status` is VERIFIED. `test_confirmation_without_dispersion_is_rejected`: a one-strategy or unmeasured-dispersion campaign is REJECTED, not CONFIRMED. `test_status_refuses_changed_confirmation_basis`: changing the record's basis yields `ARTIFACT_CHANGED`.
**Disposition** REPLACE. **Readiness** R-04, R-07.

### S09-F02 - No programme-level registry: the same selection and confirmation panels can be confirmed twice

**Severity** CRITICAL. **Confidence** CONFIRMED. **Priority** P0. **Component** programme accounting.
**Locations** `src/research/lab_v1/campaign.py:206-217` (only the confirmation range is checked), `src/research/lab_v1/ledger.py` (per campaign), `src/research/lab_v1/driver.py:283` (`run` create-once per output), `src/research/lab_v1/ops.py` (`index` is read-only).
**Current behaviour.** A campaign binds one selection dataset and one confirmation manifest. Nothing records that the selection or confirmation panel has been used by another campaign. A new campaign with a new `campaign_id` and a new output directory can bind the same panels, pass `check`, run, and write a second `CONFIRMED` record.
**Evidence.** `VERIFIED-RUN`: copied `/tmp/s09/demo` to `/tmp/s09/reuse`, changed only `campaign_id` to `REUSE-002`, ran `check` (status READY, plan `753897da...`), then `run ... --out /tmp/s09/reuse/run2 --confirm 753897da...` (exit 0). The second summary reports `CONFIRMED` EXP-A; `status --out /tmp/s09/reuse/run2` returns `VERIFIED` and `CONFIRMED`. The selection range (`2021-01-04` to `2021-06-20`) and the confirmation manifest are identical. The ledger has the same 24 configurations. This is repeated confirmation on the same data.
**Root cause.** The selection accounting is campaign-scoped. `run` is create-once per output directory, not per programme or dataset. There is no dataset-level or programme-level record.
**References.** The one-use confirmation is required by `docs/lab_v1.md` and `docs/pilot_10_experiment_v001.md`; the multiple-testing literature (Harvey-Liu-Zhu 2016; Bailey et al. 2017) treats reuse as a selection event.
**Alternatives.** (a) A create-once programme registry (recommended). (b) A dataset custody record with a `used_for_campaign` flag; custody is about licensing, not selection. (c) A manual owner log; not enforceable. (d) A single global ledger; it would make every campaign depend on every other and is harder to back up.
**Recommended solution.** Add `LAB_PROGRAMME_REGISTRY_V001`, an append-only hash-chained JSONL file in a declared directory. A campaign manifest declares `programme: {id, registry, mode}` where `mode` is `INDEPENDENT`, `CUMULATIVE` or `EXPLORATORY`. The record stores `programme_id`, `campaign_id`, `plan_sha256`, `selection_dataset_sha256`, `selection_range`, `measured_strategies`, per-strategy `sharpe_per_period`, `selection_family_sha256`, `comparison_families`, `confirmation_panel_sha256`, `confirmation_range`, `confirmation_candidate`, `confirmation_status`, `recorded_at_utc`, `seq`, `prev`, `hash`. At `check`: if the new selection range overlaps a prior record in the same programme and `mode != CUMULATIVE`, refuse `PROGRAMME_SELECTION_OVERLAP`; if `CUMULATIVE`, set the DSR `trials` to the prior measured count plus the current count and compute the pooled dispersion; if the confirmation panel hash or range appears in a prior record whose confirmation is not `NOT_RUN`, refuse `CONFIRMATION_PANEL_ALREADY_USED`. At `run`, re-read the registry head after acquiring the output lock and before writing; append the record after `confirmation.json`; a concurrent campaign is refused. `status` re-derives the current record and checks the chain. The registry is not a conductor; it is an accounting owner. A `programme init` command creates the empty registry with an owner and programme id; the owner must back it up.
**Expected benefit.** Repeated campaigns cannot reset the trial count or reuse the confirmation. A programme-level false-discovery claim becomes possible.
**Scientific risks.** A legitimate new campaign on an overlapping sample must declare `CUMULATIVE`, which raises the hurdle; that is the correct direction. A disjoint sample is `INDEPENDENT` and is not penalised.
**Effort** L. **Dependencies** S09-WP01 (the record must carry the confirmation evaluation and panel hash).
**Verification.** `test_programme_refuses_reused_confirmation`: the second campaign fails at `check` with `CONFIRMATION_PANEL_ALREADY_USED`. `test_programme_cumulative_trials`: an overlapping campaign with `CUMULATIVE` has `trials = prior + current` and the pooled sigma; without it, refused. `test_programme_disjoint_sample_allowed`: a new panel and a disjoint range pass. `test_programme_record_hash_chain`: editing a record breaks the chain.
**Disposition** EXTEND. **Readiness** R-06, R-07.

### S09-F03 - Candidate discovery uses an order-dependent ledger count

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P0. **Component** base Temper stage.
**Locations** `src/research/lab_v1/driver.py:55-58` (`_temper_block`), `driver.py:476-494` (candidate collection), `driver.py:106-175` (`_final_evaluate`), `src/research/lab_v1/ledger.py` (`count`).
**Current behaviour.** Every base and cost-stress Temper variant sets `trials = max(spec.trials, ledger.count(campaign_id).configurations + 1)`. `ledger.count` sums the `trials` of Crucible, Whetstone, tuning and prior Temper records. The base classification at that N decides `base_pass`; only a `base_pass` experiment becomes a candidate and receives the final rerun at the correct selection N. A strategy that fails the base gate at the inflated N is never rerun, even if it would pass at the final N.
**Evidence.** `VERIFIED-RUN`: the demo's base N is 6 (EXP-A), 11 (EXP-C) and 16 (EXP-B); the final N is 3 for both candidates. The base DSR of EXP-C is 0.316 at N = 11; at N = 3 with the family sigma it would be 0.0044, so this is not a suppressed candidate. The defect is structural: the count grows with prior stage runs, so the same experiment in a different order has a different gate. A marginal series with a DSR of 0.96 at N = 3 and 0.94 at N = 6 would be suppressed; the DSR is monotone in N at a fixed sigma, so the boundary exists.
**Root cause.** The base stage predates the accounting object. `docs/lab_v1.md:155` says the first count is order-dependent and the final rerun repairs it, but the repair applies only to candidates.
**References.** The DSR's N must be the number of trials actually selected over. `docs/lab_v1.md:146-157`.
**Alternatives.** (a) Base stage with `trials = 1`, a screen classification, and a final rerun for every positive-net experiment (recommended). (b) Recompute the DSR from the base daily returns without rerunning; cheaper but the final artifact binding is weaker. (c) A declared provisional count; still arbitrary. (d) Run all final evaluations before PBO; the PBO needs the base returns, which exist.
**Recommended solution.** Set the base and cost-stress Temper specs to `trials = 1` (no sigma); treat the base result as a screen (`total_return > 0` and `sharpe > 0`), not as a candidate. After the selection stage, compute the accounting, then run `_final_evaluate` for **every** experiment whose base net return is positive, not only for the base-pass subset. The reservation already reserves `final_evaluations = len(experiments)`, so the budget covers it. Build the `candidates` list from the final results; `eligible` remains the same gate. Record the base screen and the final classification separately, and have `status` re-derive the candidate set from the final artifacts.
**Expected benefit.** The candidate set is independent of execution order, and the gate is the same for every experiment.
**Scientific risks.** More final runs (reserved, not extra); the demo's candidate set may change, which is the point. A negative-net experiment is not rerun, which is a screen on the sign only, not on significance.
**Effort** M. **Dependencies** S09-WP01 (the accounting object and the confirmation record).
**Verification.** `test_base_stage_uses_single_trial`; `test_final_evaluation_for_every_positive_experiment`; `test_reordered_campaign_has_same_candidates` (run the demo with the experiment order reversed and compare the final candidates and DSRs); `test_marginal_candidate_not_suppressed` (a synthetic series whose DSR is 0.96 at N = 3 and 0.94 at N = 6 is a candidate after the fix).
**Disposition** REPLACE. **Readiness** R-04, R-06.

### S09-F04 - PBO is too coarse and the screen is too lenient

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P1. **Component** grouped PBO.
**Locations** `src/research/lab_v1/campaign.py:481-482` (`PBO_BLOCKS = 6`, `MIN_DATES_PER_BLOCK = 5`), `campaign.py:513-530` (matrix and compute), `src/research/temper_v1/pbo.py:64-140` (`compute`), `pbo.py:105` (split limit).
**Current behaviour.** The campaign uses six blocks and a 30-common-date minimum. A group with 30 dates has 5 periods per block and 20 splits. A group passes if `pbo <= maximum_pbo`; the default maximum is 0.5. The result does not report a split-level standard error.
**Evidence.** `VERIFIED-RUN`: the demo's EXP-A/B group has 2 strategies, 48 common dates, 20 splits, PBO = 0.4 and screen PASS. The binomial standard error of 0.4 at 20 splits is `sqrt(0.4*0.6/20) = 0.110`; 0.4 is not distinguishable from 0.5. The paper's default is S = 16 and 12,870 splits, with an estimation error below 0.0045. The code's `TOO_MANY_SPLITS` limit is 20,000, so S = 16 is allowed. `tests/test_pbo_v1` has 6 tests and all pass, including the split-by-split reference; the defect is the campaign's parameters, not the CSCV function.
**Root cause.** A fixed six-block constant and a five-period floor were chosen to make small synthetic groups computable. The screen was set at the "coin toss" value.
**References.** Bailey, Borwein, Lopez de Prado and Zhu (2017); `docs/pbo_v001.md`.
**Alternatives.** (a) Dynamic S with a 20-period floor and S = 8-16 (recommended). (b) S = 12 for every group (924 splits; 20.8 periods per block at 250 days). (c) A bootstrap confidence interval on PBO; the split-level dependence makes it approximate. (d) CPCV/path-based PBO; deferred.
**Recommended solution.** Choose S dynamically: the largest even S in `[8, 16]` such that `len(dates)//S >= 20`; otherwise `NOT_COMPUTED` with `PBO_SAMPLE_TOO_SHORT`. Require at least 8 blocks and 160 common dates. Report `blocks`, `splits`, `block_length`, `pbo_se = sqrt(pbo*(1-pbo)/splits)` (labelled `BINOMIAL_APPROXIMATION`), and `minimum_common_dates`. Set the confirmation PBO maximum to 0.2 and the exploratory maximum to 0.5; a PBO of 0.5 fails a 0.2 gate. The result schema remains `LAB_PBO_V003` with the new fields; an old six-block result remains valid under its recorded block count.
**Expected benefit.** The PBO screen can distinguish a real selection from noise, and the estimate's precision is visible.
**Scientific risks.** A higher S shortens the out-of-sample blocks; 20 periods is a floor, not a guarantee. A 250-day sample with S = 8 has 31 periods per block, which is acceptable for a diagnostic; a 160-day sample is at the floor and should be labelled.
**Effort** M. **Dependencies** none.
**Verification.** `test_pbo_dynamic_blocks`: 1,000 dates -> S = 16, 12,870 splits; 250 -> S = 8, 70 splits; 159 -> NOT_COMPUTED. `test_pbo_reports_se`: `pbo_se` matches the binomial formula. `test_pbo_confirmation_gate`: a group with PBO = 0.4 fails a 0.2 confirmation gate.
**Disposition** OPTIMISE. **Readiness** R-05.

### S09-F05 - No minimum selection or group size; a 2-3 strategy campaign can confirm

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P1. **Component** eligibility.
**Locations** `src/research/lab_v1/campaign.py:498-510` (two-strategy group), `src/research/lab_v1/driver.py:489-491` (eligible), `src/research/lab_v1/accounting.py:83-104` (dispersion needs two).
**Current behaviour.** A PBO group with two strategies computes; a selection family with two or three measured strategies produces a DSR. The demo confirms at N = 3 with a PBO group of 2. The DSR's expected-maximum approximation is unstable at N < 10, and a PBO with two columns is a rank, not a probability.
**Evidence.** `VERIFIED-RUN`: the demo's selection family is 3, the PBO group is 2, PBO = 0.4, and the campaign confirms EXP-A. The paper says N must be much larger than 10 for the logits to take enough values. The DSR's `N` term at 2-3 is a coarse penalty; the measured dispersion from 2-3 Sharpes is very noisy.
**Root cause.** The mathematical minimum (two columns) was used as the scientific minimum.
**References.** Bailey et al. (2017), section on N; Bailey and Lopez de Prado (2014); `SCIENTIFIC_COMPLETION_V001.md`.
**Alternatives.** (a) A minimum measured-strategy and group-size rule (recommended). (b) A Bayesian small-sample correction; not justified at this scale. (c) Report only, no gate; leaves the claim unsupported.
**Recommended solution.** `MIN_SELECTION_STRATEGIES = 10` and `MIN_PBO_STRATEGIES = 5` for a `CONFIRMED` candidate. Below either, the candidate is `EXPLORATORY_ONLY` with `eligibility_reason = SELECTION_TOO_SMALL` or `PBO_GROUP_TOO_SMALL`; the campaign can still report it, but it cannot confirm or promote it. The 10-experiment pilot is a calibration/exploratory study; its label is `EXPLORATORY_CONFIRMED` and it cannot be promoted to Battle without a 100-campaign confirmation or a pre-registered replication. The 100-experiment campaign meets the minimum by design.
**Expected benefit.** A `CONFIRMED` label requires a selection set large enough for the DSR and PBO to mean something.
**Scientific risks.** A small pilot cannot confirm; that is the honest consequence. The pilot still produces calibration data.
**Effort** S. **Dependencies** S09-WP02 (the programme label), S09-WP04 (the PBO group).
**Verification.** `test_small_selection_is_not_eligible`: a 3-strategy campaign has `eligible = False` and `EXPLORATORY_ONLY`. `test_ten_strategy_selection_can_confirm`: a 10-strategy, 5-per-group campaign can confirm. `test_pilot_is_exploratory_label`.
**Disposition** EXTEND. **Readiness** R-04, R-05, R-07.

### S09-F06 - Conservative trial-count sensitivities are recorded but do not gate

**Severity** HIGH. **Confidence** CONFIRMED. **Priority** P1. **Component** eligibility / sensitivity.
**Locations** `src/research/lab_v1/driver.py:136-164` (sensitivity), `driver.py:489-491` (eligible ignores it), `src/research/lab_v1/accounting.py:144-192` (`not_measured`), `src/research/lab_v1/campaign.py:785-800` (final checks).
**Current behaviour.** The final evaluation records `sensitivity.dsr_at_declared_experiments` and `dsr_with_tuning_candidates`. Eligibility uses only the primary DSR. A candidate can be confirmed while the conservative convention fails.
**Evidence.** `VERIFIED-CODE`: the `eligible` expression does not read `sensitivity`. The 100-experiment report shows the two conventions both pass (0.952 vs 0.963) in that synthetic run, but the code does not require it. The stage-gate selection and the tuning are data-dependent; the declared-experiment count is the conservative denominator.
**Root cause.** The primary convention was chosen and the sensitivity was added as a report, not a gate.
**References.** Harvey-Liu-Zhu (2016); the prior review's "count every configuration" concern; `SCIENTIFIC_COMPLETION_V001.md` section 1.
**Alternatives.** (a) Require both the primary and the declared-N sensitivity for confirmation (recommended). (b) Make the primary N = declared (conservative; penalises an unmeasured strategy). (c) Impute a zero Sharpe for unmeasured strategies; not a Sharpe and not defensible. (d) Keep it informational and label the candidate `EXPLORATORY`.
**Recommended solution.** Declare `trial_count_convention` in the plan: `SELECTION_FAMILY` (primary only), `SELECTION_FAMILY_AND_DECLARED` (default for a confirmation), or `ALL_INSPECTED` (primary + declared + tuning). `eligible` requires the chosen convention's DSRs to clear 0.95 and records `trial_count_basis`. The tuning sensitivity is recorded in all modes. The plan hash binds the choice; the report labels it.
**Expected benefit.** The cheaper convention cannot be chosen after seeing the result. A candidate with a primary DSR of 0.96 and a declared-N DSR of 0.94 is not eligible.
**Scientific risks.** Fewer confirmations; the default is the conservative one, which is the right direction for a confirmatory programme.
**Effort** S. **Dependencies** S09-WP03 (the base/final split).
**Verification.** `test_declared_sensitivity_gates_confirmation`; `test_trial_count_convention_in_plan_hash`; `test_sensitivity_recorded_in_all_modes`.
**Disposition** OPTIMISE. **Readiness** R-04, R-06.

### S09-F07 - `maximum_pbo` can be 1.0, which disables the gate

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** PBO gate.
**Locations** `src/research/lab_v1/campaign.py:202-203` (0.0-1.0), `campaign.py:530-560` (`screen = PASS if pbo <= maximum`), `docs/pilot_10_experiment_v001.md:29` ("normally 0.5").
**Current behaviour.** An owner can declare `maximum_pbo = 1.0`; every computed PBO passes. The plan hash records the value, but there is no refusal, warning or label.
**Evidence.** `VERIFIED-CODE`: the validation accepts any number in [0, 1]. The default is 0.5. A PBO of 0.9 passes a 1.0 maximum. A PBO of 0.5 passes a 0.5 maximum. Both are vacuous screens.
**Root cause.** The field was treated as an owner preference, not as a scientific gate with a defensible range.
**References.** Bailey et al. (2017); `docs/pbo_v001.md` ("PBO near 0.5 means selection is close to noise").
**Alternatives.** (a) Bound the field to [0, 0.5] and require <= 0.2 for confirmation (recommended). (b) Require a written reason for > 0.2; the reason is not a scientific test. (c) Keep it and report the gate; the label "PASS" is still misleading.
**Recommended solution.** `maximum_pbo` is in [0, 0.5]; a value above 0.5 is `PBO_GATE_TOO_WEAK`. A confirmation requires `maximum_pbo <= 0.2`; an exploratory campaign may use 0.5 and is labelled `EXPLORATORY_PBO_GATE`. A V002 plan with 0.5 is accepted only with the label; a V003 plan uses the new range. The report states the gate and the PBO estimate with its SE.
**Expected benefit.** The PBO gate cannot be made vacuous silently.
**Scientific risks.** Some existing 0.5 plans become exploratory; they can be re-run with 0.2. Historical artifacts remain replayable under their recorded gate.
**Effort** S. **Dependencies** S09-WP04.
**Verification.** `test_pbo_maximum_above_half_refused`; `test_confirmation_requires_pbo_0_2`; `test_legacy_gate_labelled`.
**Disposition** OPTIMISE. **Readiness** R-05.

### S09-F08 - The accounting hash includes static prose and a BLAS-dependent descriptive value

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P2. **Component** reproducibility.
**Locations** `src/research/lab_v1/accounting.py:49-70` (`RATIONALE`), `accounting.py:180-183` (hash over the body), `src/research/lab_v1/campaign.py:717-726` (exact comparison).
**Current behaviour.** `selection_family` hashes a body that includes the static `RATIONALE` text and the `effective_trials` participation ratio. `status` recomputes the body with the current code and compares the hash. A future edit to the rationale, or a BLAS difference in the eigenvalue ratio (rounded to six decimals), changes the hash of a valid old run, and `status` reports `TRIAL_ACCOUNTING_CHANGED`.
**Evidence.** `VERIFIED-CODE`: `body["sha256"] = sha256(canonical(body))`, and `body` includes `rationale` and `effective_trials`. The participation ratio is computed by `numpy.linalg.eigvalsh` and `np.corrcoef` and rounded to six places; a different BLAS can differ in the last digit. The rationale is prose.
**Root cause.** The hash was used for both scientific identity and a document-like record, without a versioned data subset.
**References.** `docs/operational_completion_v001.md` (repro classifications); `reports/implementation_v001/READINESS.md` R-13.
**Alternatives.** (a) Hash only the data fields and keep the rationale outside the hash (recommended). (b) Freeze the module and never edit the rationale; brittle. (c) Store the whole accounting in the summary and compare only the scientific fields.
**Recommended solution.** Introduce `LAB_TRIAL_ACCOUNTING_V002` with `data_sha256` over the scientific fields (`schema`, `selection_unit`, `strategies`, `trials`, `declared_experiments`, `not_measured`, `members` with `returns_sha256` and `sharpe_per_period`, `dispersion`), and store `rationale` and `effective_trials` as unhashed descriptive fields. Keep the V001 `sha256` for historical records and dispatch on the schema. The `effective_trials` comparison uses a tolerance or is reported, not exact. Add a `test_accounting_hash_ignores_prose` and a `test_accounting_hash_changes_with_a_member`.
**Expected benefit.** A pilot run remains status-verifiable after a documentation edit; a substantive change still fails.
**Scientific risks.** Excluding the rationale from the hash is safe if the method is in the code version and the run records the commit; record the commit in the summary.
**Effort** S. **Dependencies** none.
**Verification.** The two tests above; `status` on a copied run with an edited rationale returns VERIFIED.
**Disposition** OPTIMISE. **Readiness** R-13 (cross-component S14).

### S09-F09 - `status` does not re-derive the PBO matrix from the verified base results

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** PBO integrity.
**Locations** `src/research/lab_v1/campaign.py:738-780` (status PBO checks), `campaign.py:492-565` (`_build_pbo`), `src/research/temper_v1/pbo.py`.
**Current behaviour.** `status` checks the matrix file hash against the summary's `matrix_sha256`, the result file hash, and the result body fields. It does not rebuild the matrix from the base Temper results or recompute PBO. A consistent edit of the matrix, the result and the summary's group fields would pass.
**Evidence.** `VERIFIED-CODE`: the status loop compares hashes and fields; there is no call to `_build_pbo` or `P.compute`. The base results are hash-verified, but the matrix is a separate artifact.
**Root cause.** The matrix is treated as an input artifact, not as a derived one.
**References.** The `repro`/`zero-trust` requirement; `docs/operational_completion_v001.md`.
**Alternatives.** (a) Re-derive the matrix from the base results in `status` (recommended). (b) Store the matrix bytes in the immutable base result; duplicates data. (c) Bind the matrix hash to the accounting hash; does not prove the matrix is the right one.
**Recommended solution.** Extract a shared `_pbo_matrix(base_variants)` helper used by `_build_pbo` and `status`. `status` rebuilds the matrix from the verified base result returns, compares `matrix_sha256`, and recomputes `P.compute` with the recorded blocks; compares PBO, splits, common dates, experiments and screen. A mismatch is `PBO_MATRIX_CHANGED`/`PBO_RESULT_CHANGED`. Add a tamper test that edits the matrix and the result consistently and expects `ARTIFACT_CHANGED`.
**Expected benefit.** The PBO cannot be edited consistently with the summary; the matrix is provably derived.
**Scientific risks.** Recomputation is deterministic and fast at this scale; a BLAS difference in the Sharpe means is negligible (the matrix values are fixed decimals).
**Effort** S. **Dependencies** S09-WP04 (the block count).
**Verification.** `test_status_recomputes_pbo_matrix`; a changed matrix/result pair is refused; an unchanged run is VERIFIED.
**Disposition** OPTIMISE. **Readiness** R-05, R-13.

### S09-F10 - The confirmation is underpowered at 250 days, and the protocol has no MDE

**Severity** MEDIUM. **Confidence** CONFIRMED. **Priority** P1. **Component** confirmation design.
**Locations** `docs/pilot_10_experiment_v001.md:29` (250-day confirmation), `:63-64` (acceptance), `src/research/temper_v1/engine.py:356-361` (DSR gate), `src/research/lab_v1/driver.py:250`.
**Current behaviour.** The protocol requires at least 250 confirmation days. The confirmation gate is the DSR at N = 10 (or the ledger count) with `sigma_ann` unknown. At `sigma_ann = 0.5`, 250 days and N = 10, the minimum detectable annualised SR for 80% power at the 0.95 gate is about 2.45; at 500 days, 1.96; at 1,000 days, 1.61. A true effect of 1.0-1.5 annualised will usually be rejected. The protocol has no power or MDE statement.
**Evidence.** `SYNTHETIC`: the exact table in section 3.6, computed from the repository's `deflated_sharpe_from_moments` with normal moments, zero mean under the null, and a root solve for DSR = 0.95 at 80% power. The 100-run's synthetic signals are very strong (annualised Sharpe above 20), so they pass; the table is about realistic effects.
**Root cause.** The 250-day minimum was chosen for data availability and for a "one-year confirmation"; it was not powered.
**References.** Bailey and Lopez de Prado (2014); the power arithmetic `t ~= SR_ann * sqrt(years)`; Harvey-Liu-Zhu (2016).
**Alternatives.** (a) Pre-register the MDE and use 500-1,000+ days (recommended). (b) Use a persistence t-test with a declared MDE; more powerful but a different gate (WP08). (c) Lower the DSR gate; not recommended. (d) Keep 250 days and label the confirmation `LOW_POWER`; honest but does not solve the programme's ability to detect real effects.
**Recommended solution.** Add a `minimum_detectable_effect(trials, sigma_ann_prior, periods, alpha, power)` function and print the MDE in `check` from a declared `expected_sigma_sr_per_period` and the declared confirmation length. The pilot protocol V002 states the MDE for 250/500/1,000 days and the expected dispersion. The owner chooses the confirmation length and gate before the run; the plan hash binds them. A confirmation below the MDE is labelled `UNDERPOWERED` and is not a scientific confirmation. The 10-pilot is `EXPLORATORY_CONFIRMED`; the 100-campaign uses the measured sigma.
**Expected benefit.** The pilot's confirmation is powered, and the owner sees the cost of a short window.
**Scientific risks.** A longer confirmation delays the programme and may overlap a regime; a persistence test is less strict than the DSR. The plan declares the choice; the report does not hide it.
**Effort** M. **Dependencies** S09-WP01, S09-WP08.
**Verification.** `test_mde_formula` against the table; `test_protocol_contains_power_table`; a 250-day plan with an MDE above the declared effect is `UNDERPOWERED`.
**Disposition** EXTEND. **Readiness** R-04, R-07.

### S09-F11 - `AGENTS.md` states the wrong dispersion source

**Severity** LOW. **Confidence** CONFIRMED. **Priority** P2. **Component** documentation / accounting.
**Locations** `AGENTS.md:71`; `docs/lab_v1.md:155-157`; `src/research/lab_v1/accounting.py:144-192`; `src/research/lab_v1/driver.py:476`.
**Current behaviour.** The operating instruction says "The final deflated Sharpe uses the cross-trial Sharpe dispersion of the candidate's comparable PBO family." The code and `docs/lab_v1.md` use the campaign-wide selection family. The code is correct: the DSR's N is the campaign-wide measured count, so the dispersion must come from the same set. A family-specific dispersion with a campaign-wide N is the incoherence the scientific completion fixed.
**Evidence.** `VERIFIED-CODE`: `accounting.selection_family(base_variants)` uses all base variants; `_final_evaluate` reads `accounting["dispersion"]`. The PBO group dispersion `group_trial_sharpe_sd` is stored in the PBO result and is not used by the final DSR (`campaign.py:545-560`; `driver.py:476-487`).
**Root cause.** The AGENTS section was written from an earlier design and not updated when the campaign-wide accounting was introduced.
**References.** `SCIENTIFIC_COMPLETION_V001.md` section 1; `docs/lab_v1.md`.
**Alternatives.** (a) Correct the text (recommended). (b) Change the code to the family dispersion; wrong, because the N is campaign-wide. (c) Remove the sentence; loses the explanation.
**Recommended solution.** Replace the sentence with: "The final deflated Sharpe uses the campaign-wide selection-family count and the cross-trial Sharpe dispersion of the same measured base strategies, in per-period units; the PBO group's within-family dispersion is informational only." Add a documentation test that greps the phrase and the code symbol.
**Expected benefit.** An implementation agent will not "fix" the code to a less coherent convention.
**Scientific risks.** None.
**Effort** S. **Dependencies** none.
**Verification.** `test_agents_dispersion_statement_matches_code`.
**Disposition** CONSOLIDATE. **Readiness** R-04.

### S09-F12 - The sound core must be preserved

**Severity** INFO. **Confidence** CONFIRMED. **Priority** P3. **Component** DSR / PBO / ledger.
**Locations** `src/research/temper_v1/engine.py:167-201`; `src/research/temper_v1/pbo.py:64-140`; `src/research/lab_v1/ledger.py`; `src/research/lab_v1/campaign.py:180-184`; `campaign.py:717-726`.
**Current behaviour.** The DSR reproduces the paper example; CSCV matches a split-by-split reference; the ledger is hash-chained and create-once for the confirmation; a mixed comparison family is refused; `status` re-derives the accounting and the candidate eligibility; the first-eligible rule is declared and bound.
**Evidence.** `VERIFIED-RUN`: `python -s -m unittest tests.test_lab_v1.DeflatedSharpeTests tests.test_pbo_v1 -v` -> 8 tests, OK, 3.6 s. The demo `status` returns VERIFIED. The PBO reference test passes.
**Root cause.** n/a.
**References.** Bailey and Lopez de Prado (2014); Bailey et al. (2017).
**Alternatives.** Do not replace the DSR with a simple t-test, the CSCV with a random split, or the raw N with the effective N for the gate. Do not remove the hash chain or the create-once confirmation.
**Recommended solution.** Keep. The changes in WP01-WP07 are boundary changes; the functions and the ledger stay.
**Expected benefit.** The audit does not reward a rewrite of the sound parts.
**Scientific risks.** None.
**Effort** S. **Dependencies** none.
**Verification.** The existing tests and the new boundary tests.
**Disposition** KEEP. **Readiness** R-04, R-05, R-06.

## 5. Readiness criteria assessment

| Criterion | Status | Engineering capability | Internal mathematical verification | Synthetic operational evidence | External empirical evidence |
| --- | --- | --- | --- | --- | --- |
| R-04 Correct deflated Sharpe | **PARTIAL** | The function exists and the golden test passes. The campaign's base and confirmation paths use the wrong count/basis. | The paper example reproduces 0.1132/0.9004. The formula, units and raw kurtosis are correct. The application is not coherent at the boundaries. | The demo confirms on the approximation with N = 23 while the selection uses N = 3. | None. |
| R-05 Clean PBO matrix | **PARTIAL** | Grouped by declared family and policy; failed members included; split-by-split test. The gate is 6 blocks/20 splits and 0.5. | CSCV is correct. The block count is too coarse; the SE is ~0.11; a 0.5 PBO passes. | The demo's 2-strategy group with 48 dates and PBO 0.4 passes. | None. |
| R-06 Complete trial ledger | **PARTIAL** | The log is complete per campaign and hash-chained. There is no programme-level registry or cross-campaign count. | The count is the sum of `trials`; the accounting re-derives the selection family; the two are intentionally different. | The reuse run created a second campaign on the same data; the ledger did not record the first campaign's use. | None. |
| R-07 Untouched confirmation period | **PARTIAL** | The confirmation range must start after the selection range; the record is create-once per output. Reuse across campaigns is not prevented. The statistical basis is wrong. | The range check is correct. The confirmation DSR is not the selection-adjusted test. | The same confirmation panel was used twice and both runs returned CONFIRMED/VERIFIED. | None. |

**R-04.** The criterion is mathematically satisfied at the function level and not satisfied at the campaign level. The internal deficiency is F01 and F03. The internal acceptance evidence is a demo confirmation whose `evaluation.trials` equals `summary.selection_family_trials`, whose `sigma` equals the accounting sigma, whose basis is `DECLARED_TRIAL_DISPERSION`, and whose `status` re-derives the block; a campaign without a measured dispersion is REJECTED. Closure also needs the base-stage order-independence test. No external act is required.

**R-05.** The matrix is clean; the screen is not. The internal deficiency is F04 and F07. The internal acceptance evidence is a 1,000-day group with S = 16 and 12,870 splits, a 250-day group with S = 8 and 70 splits, a reported `pbo_se`, and a confirmation that a PBO of 0.4 fails a 0.2 gate. The split-by-split reference remains. No external act.

**R-06.** The per-campaign ledger is complete. The programme-level claim is not. The internal deficiency is F02. The internal acceptance evidence is a create-once registry record for each campaign, a cumulative N for an overlapping selection range, and a refusal of a second campaign without the declaration. The registry must be hash-chained and backed up. No external act.

**R-07.** The range separation is correct. The one-use property and the statistical basis are not. The internal deficiency is F01, F02 and F05. The internal acceptance evidence is a reused confirmation panel refused at `check`, a confirmation record with the selection accounting, and a `CONFIRMED` label only for a campaign that meets the minimum selection and PBO group sizes (or an explicit `EXPLORATORY_CONFIRMED` label for the pilot). No external act.

The 10-experiment pilot is not a confirmatory study at these sizes. It is a calibration study; its confirmed candidates are `EXPLORATORY_CONFIRMED`. The 100-experiment campaign, with the registry and the minimum sizes, is the first confirmatory programme.

## 6. Proposed work packages

### S09-WP01 - Confirmation uses the selection accounting

**Objective.** Make the confirmation's DSR the same selection-adjusted test as the final candidate evaluation, and record its basis.
**Findings resolved.** F01, F10 (with WP08).
**Files.** `src/research/lab_v1/driver.py`, `src/research/lab_v1/campaign.py`, `src/research/temper_v1/engine.py` (only if the classification needs a basis helper), `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `_confirmation(..., accounting)`; `trials = int(accounting["trials"])`; `sigma = accounting["dispersion"].get("sigma_sr_per_period")`; if `sigma is None`, return `{"status": "REJECTED", "reason": "CONFIRMATION_NO_DISPERSION"}` and record it. Set the Temper spec `evaluation.trials` and `trial_sharpe_sd`; do not use `ledger.count`. The confirmation Temper result must have `deflation_basis` in `{DECLARED_TRIAL_DISPERSION, SINGLE_TRIAL_NO_DEFLATION}` and `trials == accounting["trials"]`; otherwise REJECTED with the reason. `confirmation.json` gains `evaluation: {trials, sigma_sr_per_period, deflation_basis, dsr, sr0_daily, trial_accounting_sha256, gate}`. `status` re-derives the block from the confirmation spec/result and the plan accounting; a mismatch is `CONFIRMATION_EVALUATION_CHANGED`. The confirmation record schema becomes `LAB_CONFIRMATION_V002`; V001 records are historical and are not re-labelled.
**Algorithms.** The DSR is unchanged. `trials` and `sigma` are the selection family's; `sr0` and `dsr` are recomputed from the confirmation result's daily returns to verify the record. The confirmation tuning candidates are counted as `sensitivity.trials_plus_confirmation_tuning`; the primary N is the selection family.
**Error and refusal.** `CONFIRMATION_NO_DISPERSION`, `CONFIRMATION_BASIS_NOT_DECLARED`, `CONFIRMATION_TRIALS_MISMATCH`, `CONFIRMATION_EVALUATION_CHANGED`. A refusal is a result; it is not retried.
**Security.** No new external input; the confirmation record is create-once and hash-bound.
**Compatibility.** V001 confirmation records remain readable; a new campaign writes V002. `status` dispatches on the schema.
**Downstream.** Battle bridge (a confirmed candidate), the programme registry (WP02), the report.
**Tests.** `test_confirmation_uses_selection_accounting`, `test_confirmation_without_dispersion_is_rejected`, `test_confirmation_record_carries_basis`, `test_status_refuses_changed_confirmation_basis`, plus the existing `test_lab_v1` confirmation tests re-baselined with reasons.
**Acceptance.** The demo confirmation's spec N equals `summary.selection_family_trials`; the sigma equals the accounting sigma; the result basis is `DECLARED_TRIAL_DISPERSION`; `status` is VERIFIED; a no-dispersion campaign is REJECTED.
**Non-goals.** No change to the DSR formula; no new runtime dependency; no live provider; no confirmation-reuse registry (WP02).

### S09-WP02 - Programme registry and cumulative trial accounting

**Objective.** Make the selection count and the confirmation one-use properties true across campaigns.
**Findings resolved.** F02, F05 (the programme label), F06 (the cumulative count).
**Files.** New `src/research/lab_v1/programme.py`; `src/research/lab_v1/campaign.py`, `driver.py`, `__main__.py`, `docs/lab_v1.md`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `LAB_PROGRAMME_REGISTRY_V001`: an append-only JSONL with `seq`, `prev`, `hash`, `record`. The manifest declares `programme: {id, registry, mode}`; `mode` is `INDEPENDENT`, `CUMULATIVE` or `EXPLORATORY`. A `programme init` command creates the file with an owner and programme id. The record fields are in F02. `check` reads the registry and applies the overlap/one-use rules; `run` re-reads the head, appends after the confirmation, and refuses a concurrent head change. `status` re-derives the current record and checks the chain. The cumulative DSR uses the prior measured strategies' stored per-period Sharpes and the current family; the pooled dispersion is the sample sd over the combined list. The raw count is the sum; the effective count is reported only.
**Algorithms.** Overlap: `new.start <= prior.end and prior.start <= new.end`. `trials_total = prior_measured + current_measured`. Pooled `sigma = sqrt( sum((SR_i - mean)^2) / (n_total - 1) )` over the prior and current Sharpes. If `n_total < 2`, `NOT_MEASURED`. A confirmation panel hash that appears with `confirmation_status != NOT_RUN` is used; a new panel is required.
**Error and refusal.** `PROGRAMME_REGISTRY_MISSING`, `PROGRAMME_SELECTION_OVERLAP`, `PROGRAMME_CUMULATIVE_REQUIRED`, `CONFIRMATION_PANEL_ALREADY_USED`, `PROGRAMME_HEAD_CHANGED`, `PROGRAMME_RECORD_CHANGED`. The registry is never repaired in place; a broken chain is reported.
**Security.** The registry path is owner-declared and outside the run; the file is not world-writable; the hash chain is not a signature. A concurrent campaign is refused; the owner resolves.
**Compatibility.** V002 manifests without a `programme` field are `UNREGISTERED` and cannot confirm; the historical runs remain readable. A V003 manifest adds the field; the plan hash binds it.
**Downstream.** The campaign report, the readiness record, the Battle bridge (only a confirmatory campaign can promote).
**Tests.** `test_programme_refuses_reused_confirmation`, `test_programme_cumulative_trials`, `test_programme_disjoint_sample_allowed`, `test_programme_range_overlap_refused`, `test_programme_record_hash_chain`, `test_programme_concurrent_head_refused`.
**Acceptance.** The reuse scenario fails at `check` with `CONFIRMATION_PANEL_ALREADY_USED`; the overlapping selection scenario requires `CUMULATIVE` and has the pooled N; a disjoint new panel passes; the registry chain verifies.
**Non-goals.** No second conductor; no scheduler; no network; no owner scientific record; no deletion of historical runs.

### S09-WP03 - Base-stage order independence

**Objective.** Remove the live ledger count from candidate discovery.
**Findings resolved.** F03, F06.
**Files.** `src/research/lab_v1/driver.py`, `campaign.py`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** The base and cost-stress Temper specs use `trials = 1`; no `trial_sharpe_sd`. `base_screen = total_return > 0 and sharpe > 0`. After the selection stage and the accounting, run `_final_evaluate` for every experiment whose base screen is true; the reservation already covers `final_evaluations = len(experiments)`. Build `candidates` from the final evaluations; `eligible` requires the final classification, the PBO pass, the basis, the minimum sizes and the sensitivity convention. Record `base_screen`, `final_classification` and `final_evaluation`. `status` re-derives the candidate set from the final artifacts, not the base classification.
**Algorithms.** The final DSR is the existing `deflated_sharpe_from_moments` with the accounting N/sigma. The base screen is a sign filter, not a significance test.
**Error and refusal.** `FINAL_EVALUATION_MISSING`, `CANDIDATE_SET_CHANGED`, `STAGE_BUDGET`. The budget reservation is unchanged; the final evaluations are already reserved.
**Compatibility.** The demo expectations change (3-experiment demo may not confirm); update the demo to 10 experiments or label it exploratory. V002 runs remain historical.
**Downstream.** The candidate list, the PBO screen, the confirmation.
**Tests.** `test_base_stage_uses_single_trial`, `test_final_evaluation_for_every_positive_experiment`, `test_reordered_campaign_has_same_candidates`, `test_marginal_candidate_not_suppressed`.
**Acceptance.** The demo with the experiment order reversed has the same candidate set and final DSRs; a marginal series that fails at the old base count is a candidate after the fix.
**Non-goals.** No change to the stage engines; no change to the accounting formula; no change to the PBO group.

### S09-WP04 - PBO block rule, precision and gate

**Objective.** Make the PBO estimate precise enough to screen, and make the gate protective.
**Findings resolved.** F04, F07.
**Files.** `src/research/temper_v1/pbo.py`, `src/research/lab_v1/campaign.py`, `tests/test_pbo_v1.py`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `pbo.choose_blocks(periods)` returns the largest even S in `[8, 16]` with `periods//S >= 20`; if none, `None`. `compute(matrix, blocks)` accepts an explicit S (for replay) and reports `splits`, `block_length`, `pbo_se` (binomial approximation), `minimum_common_dates`. The campaign uses the chosen S, requires at least 160 common dates, and records the fields. The screen is `PASS` if `pbo <= maximum_pbo`; `maximum_pbo` in [0, 0.5]; a confirmation requires <= 0.2; an exploratory plan may use 0.5 with a label. A plan with >0.5 is `PBO_GATE_TOO_WEAK`.
**Algorithms.** `C(S, S/2)` with S = 8, 10, 12, 14, 16; `pbo_se = sqrt(p*(1-p)/splits)`. The split-level dependence means the SE is descriptive; the label says so.
**Error and refusal.** `PBO_SAMPLE_TOO_SHORT`, `PBO_GATE_TOO_WEAK`, `PBO_BLOCKS_INVALID`, `PBO_SE_NOT_COMPUTABLE`. A group that cannot be computed is `NOT_COMPUTED`; it never passes.
**Compatibility.** Existing V003 PBO results record `blocks`; `status` reads the recorded value. New runs use the dynamic rule. A V002 plan with maximum 0.5 is `LEGACY_0.5` and cannot confirm; a new plan uses 0.2.
**Downstream.** The PBO screen, the candidate eligibility, the report.
**Tests.** `test_dynamic_blocks`, `test_pbo_se`, `test_short_sample_refused`, `test_pbo_gate_rejects_vacuous_maximum`, `test_pbo_split_by_split_reference_at_16`.
**Acceptance.** 1,000 days -> S = 16, 12,870 splits; 250 -> S = 8, 70 splits; 159 -> NOT_COMPUTED; a PBO of 0.4 fails the confirmation gate; a 1.0 maximum is refused.
**Non-goals.** No CPCV; no bootstrap over correlated splits; no change to the CSCV definition.

### S09-WP05 - Minimum selection size and sensitivity gate

**Objective.** A `CONFIRMED` label requires enough strategies and the conservative count.
**Findings resolved.** F05, F06.
**Files.** `src/research/lab_v1/campaign.py`, `driver.py`, `accounting.py`, `docs/lab_v1.md`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `MIN_SELECTION_STRATEGIES = 10`, `MIN_PBO_STRATEGIES = 5`. `eligible` requires `accounting["trials"] >= 10`, the candidate's group has >= 5 strategies, and the `trial_count_convention` DSRs pass. A candidate below the minimum is `EXPLORATORY_ONLY` with a reason. The 10-pilot is `EXPLORATORY_CONFIRMED`; the 100-campaign is `CONFIRMED`. The plan declares `trial_count_convention`; the default for confirmation is `SELECTION_FAMILY_AND_DECLARED`. The `sensitivity` block is recorded in all modes.
**Algorithms.** The eligibility predicate is a conjunction with named reasons. The declared-N sensitivity uses the same sigma and the declared count; the tuning sensitivity uses N + tuning candidates.
**Error and refusal.** `SELECTION_TOO_SMALL`, `PBO_GROUP_TOO_SMALL`, `SENSITIVITY_FAILED`, `TRIAL_COUNT_CONVENTION`. A refusal is recorded; the candidate is not promoted.
**Compatibility.** The 3-experiment demo is no longer confirmatory; change the demo to 10 or label it `EXPLORATORY_ONLY`. Historical runs remain.
**Downstream.** Confirmation, Battle promotion, the report.
**Tests.** `test_small_selection_is_not_eligible`, `test_ten_strategy_selection_can_confirm`, `test_sensitivity_gates_confirmation`, `test_trial_count_convention_in_plan_hash`.
**Acceptance.** A 3-strategy campaign is not eligible; a 10-strategy campaign with two 5-member families can confirm; a primary-pass/sensitivity-fail candidate is not eligible.
**Non-goals.** No Bayesian small-sample correction; no change to the DSR; no minimum on the number of declared hypotheses (only measured strategies).

### S09-WP06 - Accounting hash and PBO re-derivation

**Objective.** A valid old run stays verifiable after a prose edit, and a tampered PBO matrix is detected.
**Findings resolved.** F08, F09.
**Files.** `src/research/lab_v1/accounting.py`, `campaign.py`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `LAB_TRIAL_ACCOUNTING_V002` with `data_sha256` over the scientific fields; `rationale` and `effective_trials` are unhashed descriptive fields; `status` dispatches on the schema. `_pbo_matrix(base_variants)` shared by `_build_pbo` and `status`; `status` rebuilds the matrix and recomputes the PBO with the recorded blocks; compares the matrix hash, the result hash and the fields. A changed matrix/result pair is `ARTIFACT_CHANGED`.
**Algorithms.** The hash is `sha256(canonical(data_body))`. The data body includes the member `sharpe_per_period`, `returns_sha256`, `dispersion`, `trials`, `declared_experiments`, `not_measured`. The effective trials is a separate `descriptive` block.
**Error and refusal.** `TRIAL_ACCOUNTING_CHANGED` only on a data change; `ARTIFACT_CHANGED` on a PBO mismatch; `SCHEMA_LEGACY` for V001.
**Compatibility.** V001 records keep their `sha256`; V002 records use `data_sha256`. The `status` of a V001 record uses the old comparison and reports `ACCOUNTING_SCHEMA_V001`.
**Downstream.** `status`, `repro`, the pilot archive.
**Tests.** `test_accounting_hash_ignores_prose`, `test_accounting_hash_changes_with_a_member`, `test_status_recomputes_pbo_matrix`, `test_legacy_accounting_replays`.
**Acceptance.** Editing the rationale leaves `status` VERIFIED; changing a member return fails; a consistent matrix/result edit fails.
**Non-goals.** No signature; no external anchor; no change to the accounting method.

### S09-WP07 - Power, MDE and the Objective A protocol

**Objective.** The pilot and campaign declare the effect they can detect, and the protocol reports the FDR sensitivity.
**Findings resolved.** F10, F11 (the protocol and the AGENTS text).
**Files.** `src/research/lab_v1/accounting.py` (or a new `power.py`), `src/research/lab_v1/__main__.py` (a `power` command or a `check` print), `docs/pilot_10_experiment_v001.md` (V002), `docs/lab_v1.md`, `AGENTS.md`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `minimum_detectable_effect(trials, sigma_ann, periods, alpha=0.05, power=0.8)` solves the DSR equation for the annualised SR; `check` prints it from the plan's `expected_sigma_sr_per_period` and the confirmation length. The protocol V002 has the 10/100 tables, the FDR sensitivity table, the null campaign, the preregistration fields and the `EXPLORATORY_CONFIRMED` label. The AGENTS sentence is corrected (F11).
**Algorithms.** The exact DSR equation; a root solve; the normal-moment table. The FDR formula in section 3.3. The `t ~= SR_ann * sqrt(years)` cross-check.
**Error and refusal.** `MDE_UNDERPOWERED` if the declared effect is below the MDE; `SIGMA_PRIOR_MISSING`; `CONFIRMATION_TOO_SHORT`. A warning, not a hard refusal, for the exploratory pilot; a hard refusal for a confirmatory campaign.
**Compatibility.** The existing pilot protocol remains; V002 supersedes it; the old text is historical.
**Downstream.** The owner protocol, the campaign plan, the report.
**Tests.** `test_mde_formula` against the table; `test_protocol_contains_power_table`; `test_agents_dispersion_statement_matches_code`.
**Acceptance.** The `check` output prints the MDE for the declared N, sigma prior and confirmation length; the protocol tables match the function; the AGENTS sentence matches the code.
**Non-goals.** No market effect-size estimate; no fabricated dispersion; the prior is declared by the owner and revised after the pilot.

### S09-WP08 - Confirmation gate: selection-adjusted DSR or persistence t

**Objective.** Give the programme a pre-registered, powered confirmation gate, with the current DSR as the conservative default.
**Findings resolved.** F10 (the power choice).
**Files.** `src/research/lab_v1/driver.py`, `campaign.py`, `src/research/temper_v1/engine.py` (a pure net-return t helper, if needed), `docs/lab_v1.md`, `tests/test_lab_v1.py`, `tests/offline_inventory.json`.
**Design.** `rules.confirmation.gate` in `{SELECTION_ADJUSTED_DSR, PERSISTENCE_T}`. `SELECTION_ADJUSTED_DSR` is WP01. `PERSISTENCE_T`: from the confirmation Temper result's daily net returns, `t = mean/(sd/sqrt(T))`, one-sided `p = 1 - Phi(t)`, require `t >= z_{1-alpha}` with `alpha` declared (default 0.05) and `T >= min_days` (default 250); the Whetstone classification is also required. The DSR at the selection N is recorded as `secondary_dsr`. The confirmation record stores `gate`, `alpha`, `t`, `p`, `mde`, `secondary_dsr`, `basis`. `status` re-derives the t-test from the result and the plan. The default is `SELECTION_ADJUSTED_DSR`; a plan may choose `PERSISTENCE_T` only with a declared MDE and a power table. The pilot's calibration compares the null rejection rate and the power of the two gates; the choice is then evidence-based.
**Algorithms.** The one-sided t-test; the MDE from WP07; the selection-adjusted DSR from WP01. The t-test assumes iid daily net returns; report the lag-1 autocorrelation and a HAC t as a sensitivity (S06 owns the HAC).
**Error and refusal.** `CONFIRMATION_GATE_INVALID`, `CONFIRMATION_ALPHA_INVALID`, `CONFIRMATION_T_INSUFFICIENT`, `CONFIRMATION_MDE_MISSING`. A rejected confirmation is recorded, not retried.
**Compatibility.** A V002 confirmation record without `gate` is `SELECTION_ADJUSTED_DSR` by default; a new campaign writes V003 with the gate. Historical records remain.
**Downstream.** The confirmation, Battle promotion, the programme registry.
**Tests.** `test_persistence_t_confirmation`, `test_confirmation_gate_in_plan_hash`, `test_selection_adjusted_default`, `test_confirmation_t_statistic_recomputed`.
**Acceptance.** The two gates produce the recorded status; a plan without the gate uses the selection-adjusted default; a persistence plan with an MDE and 500 days passes the power check; a 250-day plan with an MDE above the declared effect is `UNDERPOWERED`.
**Non-goals.** No claim that one gate is universally better before the calibration; no change to the DSR function; no new model call.

## 7. External dependencies

- A licensed point-in-time selection panel and a later, disjoint confirmation panel (R-01, R-03). The 10- and 100-experiment programmes cannot start without them. The engineering in WP01-WP08 can be completed and tested on synthetic data.
- A named owner who approves the plan hash, the programme registry, the trial-count convention and the confirmation gate. The owner writes the scientific fields of the preregistration; an assistant must not.
- A real measured `sigma_SR` and stage pass rate for the power table. The prior is declared before the pilot and revised after it.
- A forward panel and elapsed time for Battle. S09 does not provide them.
- No model provider or credential is needed for this workstream.

## 8. Preserve

- The DSR formula, its per-period units, the raw kurtosis and the golden test.
- The CSCV split-by-split implementation and its independent reference test.
- The hash-chained trial ledger, the create-once confirmation record, the family policy refusal and the `status` accounting re-derivation.
- The `NULL_ESTIMATOR_APPROXIMATION` label as a diagnostic; it is not a gate.
- The raw measured count as the primary N; the effective-trials participation ratio as descriptive only.
- The `FIRST_ELIGIBLE_IN_DECLARED_ORDER` rule and the one-confirmation-per-campaign rule.
- `authorises: []` and the refusal to describe a confirmed candidate as an edge, forecast or order.

## 9. Cross-component notes for the principal

- **S08 (Temper).** S08-F04 is correct: cost stress is not a gate. A candidate profitable only at 1x cost can be confirmed by S09's path. The two workstreams must agree on a `COST_SENSITIVE` label and a confirmation requirement (positive net at the declared stress multiplier). The DSR cannot repair a cost-assumption artefact.
- **S07 (Whetstone).** The per-fold tuning is excluded from the primary DSR. That is defensible if the outer test is untouched. The tuning sensitivity is not gating (F06). The Whetstone `INCREMENTAL_SKILL_SUPPORTED` gate is a separate selection event; its own HAC size (S06) can pass a false model. The campaign should not treat a Whetstone pass as independent evidence of the DSR.
- **S06 (inference).** The DSR's null variance uses the selected strategy's skew and kurtosis; the HAC IC test is separate. A biased or dependent return series can pass both. The accounting cannot fix the return series.
- **S12 (orchestration).** `ADAPTIVE_UCB1` only reorders declared experiments; with the reservation, a valid plan runs all of them, so the candidate set is order-independent *after* WP03. The programme registry is not a second conductor; it is an accounting owner. The 10-pilot is `EXPLORATORY_CONFIRMED`; the 100-campaign is `CONFIRMED`.
- **S04 (Discovery/M).** The claim hash and the review tier should travel into the DSR result and the confirmation record. The DSR's `trial_accounting_sha256` and the programme record should bind the claim hash. The 10-pilot's exploratory label should match the handoff's review route.
- **S10 (Battle).** A `CONFIRMED` candidate from the 10-pilot must not be promoted to a live Battle state; the label is `EXPLORATORY_CONFIRMED`. The Battle bridge should require a confirmatory campaign or a pre-registered replication. The confirmation panel reuse would also be a Battle contamination path.
- **S14 (reproducibility).** F08 and F09 are in S14's scope. The accounting hash's prose and the PBO matrix re-derivation should be added to the clean-checkout reproduction test. The registry is a new artifact that must be backed up and re-derived.
- **S13 (security).** The programme registry is a new trust boundary: it is append-only, but it is not signed. A malicious owner can delete it; the hash chain detects edits, not deletion. The registry path should be outside the repo and backed up; a missing registry is `UNREGISTERED`, not "no prior campaigns". The confirmation record's `evaluation` block is metadata, not a signature.
- **S01A/S01B.** The hypothesis family and the expected dispersion are inputs from the intelligence layer. The 10/100 power table should inform how many hypotheses and families the Scout produces; a 100-experiment campaign with 20 families of 5 has a different `sigma_ann` from one with 5 families of 20. The family design is a scientific input, not an accounting detail.

## Appendix A - Diagnostics performed

All scratch work is in `/tmp/s09/` (Git Bash) = `C:\Users\runni\AppData\Local\Temp\s09\`. No repository file was modified except this report and its JSON.

1. `python -s -m src.research.lab_v1 demo --out /tmp/s09/demo` -> exit 0. The 3-experiment demo.
2. `/tmp/s09/inspect_artifacts.py` (read-only) printed:
   - `selection_family_trials 3`; `trial_accounting.strategies 3`; `dispersion sigma_sr_per_period 0.6558855700476542`; `not_measured 0`.
   - Base: EXP-A N = 6, approximation, DSR 0.9998; EXP-C N = 11, approximation, DSR 0.316; EXP-B N = 16, approximation, DSR 0.9995.
   - Candidates: EXP-A final N = 3, `DECLARED_TRIAL_DISPERSION`, DSR 0.9949; EXP-B final N = 3, 0.9942.
   - Confirmation: EXP-A, `CONFIRMED`; spec `trials 23`, `sigma None`; result N = 23, `NULL_ESTIMATOR_APPROXIMATION`, DSR 0.9986, `sr0 0.3394`.
   - Ledger: 24 configurations, 20 records.
3. `/tmp/s09/dsr.py` with the family sigma 0.6558855700476542 and N = 3: EXP-A DSR 0.9949, EXP-C 0.0044, EXP-B 0.9942. This shows the final convention and the base convention differ; EXP-C is not a counterexample at this seed.
4. Reuse test: `cp -r /tmp/s09/demo /tmp/s09/reuse`; changed only `campaign_id` to `REUSE-002` with a small script; `python -s -m src.research.lab_v1 check --manifest /tmp/s09/reuse/campaign.json` -> status READY, plan `753897da1bd53cb04a9110601e1860c1185aa20ab6bd398686cc6207f70fdb1f`; `python -s -m src.research.lab_v1 run --manifest /tmp/s09/reuse/campaign.json --out /tmp/s09/reuse/run2 --owner AUDIT --confirm 753897da...` -> exit 0; summary `CONFIRMED` EXP-A; `status --out /tmp/s09/reuse/run2` -> VERIFIED, CONFIRMED. The selection range and confirmation manifest are identical to the first run.
5. `python -s -m unittest tests.test_lab_v1.DeflatedSharpeTests tests.test_pbo_v1 -v` -> 8 tests, OK, 3.6 s. The golden DSR test and the split-by-split PBO test pass.
6. `python -s tools/campaign_diagnostics.py --run /tmp/s09/demo/run` -> trials 3, strategies 3, ledger 24; candidate rows show `trials_as_run 3`, `dsr_as_run 0.9949`, `legacy_trials 24`, `dsr_legacy_convention 0.99996` with the group sigma 0.0711. The legacy diagnostic is higher, which shows why the count and the dispersion must come from the same set.
7. `/tmp/s09/power.py` -> the MDE and FDR tables in section 3.6 and 3.3, computed with the repository's `deflated_sharpe_from_moments`, normal moments, and a root solve.
8. The PBO group inspection: `summary.pbo.groups` -> EW-Q20 `['EXP-A','EXP-B']`, common_dates 48, splits 20, PBO 0.4, screen PASS; EW-Q30 `['EXP-C']`, NOT_COMPUTED.

Limits: one synthetic demo seed; the 3-experiment demo is not a statistical test. The 10/100 campaign behaviour is not run in this audit (the brief forbids the full rehearsals). The reuse test is a copy of the demo, not a real data campaign.

## Appendix B - References

1. Bailey, D. H., and Lopez de Prado, M. (2014). "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality." Journal of Portfolio Management 40(5), 94-107. Working paper: https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf. Accessed 2026-12-10. REPORTED.
2. Bailey, D. H., Borwein, J., Lopez de Prado, M., and Zhu, Q. J. (2017). "The Probability of Backtest Overfitting." Journal of Computational Finance 20(4), 39-69. Working paper: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf. Accessed 2026-12-10. REPORTED. The paper's S = 16 example gives 12,870 splits; the estimation error is below 0.0045.
3. Harvey, C. R., Liu, Y., and Zhu, H. (2016). "... and the Cross-Section of Expected Returns." Review of Financial Studies 29(1), 5-68. https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.PDF. Accessed 2026-12-10. REPORTED. The t > 3.0 hurdle.
4. Hou, K., Xue, C., and Zhang, L. (2020). "Replicating Anomalies." Review of Financial Studies 33(5), 2019-2133. The RFS special-issue summary (https://academic.oup.com/rfs/article/33/5/1879/5758275) reports 65% disappear with value weighting and 18% after the Harvey-Liu-Zhu hurdle. REPORTED.
5. Jensen, T. I., Kelly, B., and Pedersen, L. H. (2023). "Is There a Replication Crisis in Finance?" Journal of Finance 78(5), 2465-2518. https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13249. Accessed 2026-12-10. REPORTED. 55.6% baseline, 61.3% adjusted, 13 themes.
6. Chen, A. Y., and Zimmermann, T. (2022). "Open Source Cross-Sectional Asset Pricing." Critical Finance Review 11(2), 207-264. https://www.emerald.com/cfr/article/11/02/207/1324917. Accessed 2026-12-10. REPORTED. 319 characteristics; 98% of the 161 clearly significant predictors have t > 1.96 in the original sample.
7. McLean, R. D., and Pontiff, J. (2016). "Does Academic Research Destroy Stock Return Predictability?" Journal of Finance 71(1), 5-32. REPORTED. Post-publication decay in anomaly returns.
8. Benjamini, Y., and Hochberg, Y. (1995). "Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing." Journal of the Royal Statistical Society, Series B 57(1), 289-300. ESTABLISHED-THEORY. The FDR formula in section 3.3 is the two-group mixture, not the BH procedure; the BH procedure is the alternative for a campaign-level FDR.
9. Lopez de Prado, M. (2019). "A Data Science Solution to the Multiple-Testing Crisis in Financial Research." Journal of Financial Data Science 1(1), 99-110. The effective-number-of-trials/ONC discussion. REPORTED; the repository's participation-ratio diagnostic is consistent with the direction, not a reproduction of the paper.
10. `docs/lab_v1.md`, `docs/pbo_v001.md`, `docs/temper_v001.md`, `docs/pilot_10_experiment_v001.md`, `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md`, `reports/research_review_2026-12-09/04_portfolio_orchestration.md`, `AGENTS.md`. RECORDED.

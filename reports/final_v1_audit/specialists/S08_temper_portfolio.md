# S08: Temper and portfolio research

Audited commit `a9422d0b6e55dfe3fcd302d94da828923a8c18e1`. Read-only. All diagnostics ran with `python -s` in a temporary directory. Evidence labels follow the audit brief: `VERIFIED-CODE`, `VERIFIED-RUN`, `RECORDED`, `REPORTED`, `PROPOSED`, `UNVERIFIED`; research classes are `ESTABLISHED-THEORY`, `EMPIRICAL`, `SYNTHETIC`, `ENGINEERING-JUDGEMENT`, `UNVERIFIED-HYPOTHESIS`.

This report was compiled from `S08_findings.json` and the audit diagnostics. The JSON digest is authoritative for exact fields, line references and test outcomes; this report gives the reasoning and the scientific context.

## 0. Summary

**Verdict: the arithmetic is sound; the engine cannot express what a real panel requires.** An independent dollar-accounting reference matches the engine to about 4e-13 for fixed weights and about 5e-6 per day for drifting weights, across five portfolio rules. That is strong evidence that the portfolio mathematics is not wrong.

The defects are in the observable assumptions:

- no delisting or total-return path; a held delisting aborts the run, and a name whose last row is a rebalance date is silently filtered;
- no declared execution lag; a same-close bounce signal gives Sharpe 10.8, a one-day lag gives −2.4;
- a constant, undeclared-unit cost model with 0.5 + 0.5 bp campaign defaults;
- cost-stress runs that are exactly derivable and do not gate candidacy (200 of 605 reserved runs);
- a long-only benchmark for a long-short book;
- a drawdown that ignores the starting NAV.

None of these is an arithmetic error. Each is a missing declaration or a missing terminal return. The single most important recommendation is to make the delisting return part of the holding-period return and to require a declared execution lag before any campaign output is classified as net performance.

## 1. Purpose and position in the lifecycle

`temper_v1` is the third scientific stage of `lab_v1`. Crucible produces an association; Whetstone produces a walk-forward prediction; Temper turns the prediction into a cost-aware cross-sectional portfolio. Its net return series is then used by:

- `lab_v1/accounting.py` for the Sharpe, the deflated Sharpe and the selection accounting;
- `temper_v1/pbo.py` for the CSCV matrix and the probability of backtest overfitting;
- `lab_v1/driver.py` for the campaign summary and the terminal classification;
- `battle_v1` only indirectly, through the frozen strategy state and the forward panel.

The engine supports:

- equal-weight quantile portfolios;
- inverse-volatility weights;
- long-only risk-parity weights;
- fixed weights or drift between rebalances;
- one-way turnover costs;
- daily short borrow;
- a descriptive equal-weight benchmark.

The campaign chooses the rule, the quantile, the rebalance frequency, the cost and the borrow rate through the spec. The spec is hashed into the plan. That part is good: the portfolio is preregistered. The problem is that several assumptions that determine the result are not in the spec.

## 2. Implementation trace

The main path is `temper_v1/engine.py`:

- `_returns` computes simple returns from the price column (`engine.py:57`).
- `_weights` builds the cross-sectional weights from the signal and the rule.
- `_point_in_time` filters the panel to the decision date (`engine.py:302`).
- The holding loop refuses a held entity with no next price (`MISSING_RETURN`, `engine.py:332`).
- Costs are subtracted at the rebalance (`engine.py:336`).
- `_benchmark_metrics` reports the equal-weight mean of eligible names (`engine.py:215`).

`lab_v1/driver.py` supplies the panel, the spec and the output root. `temper_v1/pbo.py` consumes the net return series. `lab_v1/accounting.py` consumes the Sharpe and the trial ledger.

The engine has no concept of:

- a terminal delisting return;
- a total-return adjustment separate from a price adjustment;
- an execution delay between the signal close and the trade;
- a cost that depends on size, spread or participation;
- a side-aware benchmark;
- a starting NAV for the drawdown.

Those absences are the findings.

## 3. Prior research and implementation

| Prior item | Implemented? | Faithful? | Finding |
| --- | --- | --- | --- |
| REC-PORT-1: cost-aware backtest | Yes | Arithmetic yes | The cost basis is undeclared (F03) |
| REC-PORT-5: cost-sensitive, not a candidate | No | Stress is a run, not a gate | F04 |
| REC-PORT-6: delisting bias | Partly | `delisting_return` exists in PIT, not in Temper | F01 |
| REC-PORT-9: drift holdings | Yes | Yes, with a small normalisation | F08 |
| REC-PORT-14: impact model | Deferred | Correct; no volume input | F11 |
| `AGENTS.md`: capacity `UNKNOWN` | Yes | Yes | Keep |
| `AGENTS.md`: benchmark is descriptive | Yes | But long-only for a long-short book | F05 |

The prior review recommended a cost-aware portfolio and deferred an impact model until volume data exists. The implementation followed that. The gap is that "cost-aware" became a constant cost, and the constant is not tied to a measured spread.

## 4. Independent research

### 4.1 Delisting

Shumway (1997, *Journal of Finance* 52(1), 327–340) documents a delisting bias in CRSP: performance-related delistings have large negative returns that are often missing from the return file. Shumway and Warther (1999, *Journal of Finance* 54(6), 2361–2379) find a larger Nasdaq bias and propose replacement values of about −30% for NYSE/AMEX and −55% for Nasdaq when the vendor supplies no performance delisting return. `EMPIRICAL`.

The implication for Temper is direct. A holding-period return must include the terminal return. A gate that checks a `delisting_return` column, but does not use it in the portfolio return, does not remove the bias. It certifies the presence of a column, not the absence of the bias.

A second implication: the terminal return must be applied at the correct date. If the delisting is announced after the last traded price, the return belongs to the holding period that contains the delisting, not to the next rebalance. A panel that silently drops a name whose last row is a rebalance date is worse than one that refuses: the refusal is visible, the drop is not.

### 4.2 Execution timing

A close-to-close backtest that trades the signal at the same close assumes that the decision and the trade happen at the same price. That is a same-bar assumption. The implementation-shortfall literature treats the decision price and the execution price as separate events, with a delay, a spread and an impact. `ENGINEERING-JUDGEMENT`; the empirical market-microstructure literature supports a non-zero cost of immediacy.

The audit's probe is deliberately simple: a one-day bounce signal. At lag 0 it earns the bounce; at lag 1 it earns the reversal. The difference is not a small sensitivity. It is the difference between a spectacular strategy and a losing one. That is why the lag must be declared in the plan, not inferred from the code.

### 4.3 Costs

Novy-Marx and Velikov (2016, *Review of Financial Studies* 29(1), 104–147) show that anomaly returns are sensitive to trading costs and that the cost ranking differs from the gross-return ranking. Frazzini, Israel and Moskowitz (2018) show that realistic costs vary with size, turnover and trade direction. Chen and Velikov (2023, *JFQA* 58(3), 968–1004) show that the expected returns of many anomalies shrink substantially after costs. `EMPIRICAL`.

The implication is not that a constant cost is useless. It is that a constant cost is a first-order approximation, and the approximation must be declared, sourced and stress-tested. A constant of 0.5 + 0.5 bp is plausible for a large, liquid US equity with a small trade, and implausible for a small-cap or a stressed market. The engine does not know which one it is running.

### 4.4 Spreads from daily data

Roll (1984, *Journal of Finance* 39(4), 1127–1139), Corwin and Schultz (2012, *Journal of Finance* 67(2), 719–760) and Abdi and Ranaldo (2017, *Review of Financial Studies* 30(12), 4437–4480) estimate spreads from daily prices. `EMPIRICAL`. They need OHLC or trade data. A close-only panel cannot support them. That is why `capacity: UNKNOWN` is the honest label, and why the cost must be a declared assumption, not a measured spread.

### 4.5 Benchmark and attribution

A long-short book's information ratio should be measured against a comparable benchmark, or against zero with an explicit alpha model. The equal-weight mean of eligible names is a long-only return. It is a reasonable descriptive statistic for a long-only portfolio and a misleading one for a dollar-neutral book. `ENGINEERING-JUDGEMENT`. The fix is to make the benchmark side-aware, or to label it clearly as a universe return, not an opportunity cost.

A factor regression (Fama–French five factors plus momentum, with HAC errors) is a useful descriptive check. It is not a gate, because the factor data and the regression have their own specification choices. `EMPIRICAL`/`ENGINEERING-JUDGEMENT`. Keep it descriptive.

## 5. Findings

All eleven findings are in `S08_findings.json`. The material ones follow.

### S08-F01 — No delisting or total-return path (HIGH, P0)

**Current behaviour.** A held entity with no next price raises `MISSING_RETURN` and aborts the run (`engine.py:332`). A name whose last row is a rebalance date is silently filtered by the eligibility step because the next price does not exist. `policy.delisting: DECLARED_ABSENT` does not build a usable panel (S05-F05). The `DELISTING_COVERAGE` gate passes when the column is present, even though Temper never consumes it.

**Probe.** A synthetic panel with one held stock that delists at −60% produced a minimum daily portfolio return of −1.4%, not −60%. The loss is spread over the remaining names or omitted. The gate reported coverage. `VERIFIED-RUN`.

**Root cause.** The PIT builder produces `delisting_return`, but the Temper holding loop only reads `price`. There is no terminal-return branch and no total-return adjustment. The panel's return basis is not declared.

**Impact.** Every portfolio result on a panel with attrition is biased upward. The size of the bias depends on the delisting rate and the terminal return. A strategy that holds small, distressed or delisting-prone names is affected most. The bias is in the same direction as the one the gate claims to prevent.

**Fix.** Add a terminal return to the holding-period return when the entity delists inside the holding window. Apply it at the correct date. Declare the return basis (price or total return) and the delisting policy in the spec. If the vendor supplies no terminal return, use a labelled, sensitivity-tested imputation; never a silent zero. WP-15.

### S08-F02 — Execution timing is implicit (MEDIUM, P1)

**Current behaviour.** `RETROSPECTIVE` trades at the signal close. There is no execution-lag field in the spec, and no check that the trade price is after the decision price.

**Probe.** A one-day bounce signal on a synthetic panel gave +118.9% and Sharpe 10.76 at lag 0. The same signal at a one-day lag gave Sharpe −2.44. `VERIFIED-RUN`.

**Root cause.** The engine treats the signal date's close as both the decision price and the execution price. The spec has no lag field, so the assumption cannot be declared or varied.

**Impact.** A backtest can manufacture a large Sharpe from a microstructure artefact. The result is not a strategy; it is a timing assumption. The audit's 13-point Sharpe difference is a warning, not a market fact.

**Fix.** Add `execution_lag: 0|1|...` to the spec, require it, and use the price at `decision_date + lag` for the trade. Report the lag in the summary. Test lag 0 and lag 1 and show the difference. WP-15.

### S08-F03 — Constant costs with undeclared units (MEDIUM, P1)

**Current behaviour.** The cost is a constant one-way turnover charge. The campaign defaults are 0.5 bp commission plus 0.5 bp spread. The unit is not declared in the spec; the code assumes a fraction.

**Probe.** A 10 bp cost on a 100% turnover rebalance reduces the return by 0.10 percentage points, as expected. The engine's arithmetic is correct. The issue is the assumption, not the multiplication. `VERIFIED-RUN`/`VERIFIED-CODE`.

**Root cause.** The cost model has one parameter and no source. It cannot express a size-dependent spread, a participation limit or a borrow fee that changes with the stock.

**Impact.** The net result inherits the assumption. A 0.5 + 0.5 bp cost is optimistic for a small-cap or a stressed market. The campaign does not report the break-even cost, so the reader cannot see how much the conclusion depends on it.

**Fix.** Declare the cost in basis points, its source and its date. Report the break-even multiplier. Add a size or spread proxy when the data supports one; otherwise state `UNKNOWN`. WP-15.

### S08-F04 — Cost stress is derivable and does not gate (MEDIUM, P1)

**Current behaviour.** The campaign runs a set of cost multipliers as separate stage runs. Because the portfolio weights are fixed within a run, the net return at multiplier `m` is exactly `gross − m × cost` (to floating-point precision). The runs do not change the classification.

**Probe.** The linear identity held to 1.7e-18 across the tested multipliers. 200 of 605 reserved stage runs were stress runs. `VERIFIED-RUN`/`VERIFIED-CODE`.

**Root cause.** Stress is implemented as repeated execution, not as a derived sensitivity attached to one result. The selection gate reads the base result, not the stress result.

**Impact.** The reservation is inflated by redundant runs. More importantly, a strategy that fails at 2× cost can still pass. The stress is displayed but not consumed.

**Fix.** Compute the stress analytically from the base result and the cost, store it as a derived sensitivity, and gate candidacy on a declared multiplier (for example, 2×). Remove the redundant runs from the reservation. WP-15.

### S08-F05 — Benchmark is long-only (MEDIUM, P2)

**Current behaviour.** `_benchmark_metrics` reports the equal-weight mean of eligible names, with no cost and no side. For a long-short book, that is a long-only universe return.

**Probe.** A dollar-neutral book with a positive spread can have a negative excess return against a rising universe. The benchmark is not wrong arithmetic; it answers a different question. `VERIFIED-CODE`.

**Root cause.** The benchmark is a single descriptive series, not a side-aware opportunity cost.

**Impact.** The information ratio is misleading. A reader can conclude that a profitable long-short strategy underperformed because the market rose.

**Fix.** Make the benchmark side-aware (long leg, short leg, or zero with an alpha model), or label it "universe return, not a benchmark". Keep it descriptive. WP-15.

### S08-F06 — Drawdown ignores the starting NAV (LOW, P2)

**Current behaviour.** The drawdown is computed from the running peak of the return series, not from the initial NAV. A series `[0.95, 0.97, 1.0]` returns 0.0 instead of −5%.

**Probe.** `VERIFIED-RUN`.

**Fix.** Include the starting NAV in the peak. Report the drawdown from inception. WP-15.

### S08-F07 — Sharpe basis is mixed (LOW, P2)

**Current behaviour.** The reported Sharpe subtracts the risk-free rate; the DSR uses raw net returns; the classification reads one and the summary reads the other.

**Probe.** `VERIFIED-CODE`.

**Fix.** Use one basis, declare it, and pass it to the DSR. WP-13/WP-15.

### S08-F08 — Drift normalisation (LOW, P2)

**Current behaviour.** Drift weights are normalised by the pre-cost growth factor. The independent reference matches to about 5e-6 per day, consistent with the documented normalisation.

**Impact.** Small, documented, not a decision driver.

**Fix.** Keep the documented convention; add the reference test. WP-15.

### S08-F09 — Ties and annualisation (LOW, P2)

**Current behaviour.** Ties are broken alphabetically; the Sharpe is annualised by √time.

**Impact.** A deterministic tie-break is acceptable if declared. The annualisation is standard for iid returns and optimistic under dependence; the inference layer owns the correction.

**Fix.** Declare the tie-break. Do not change the annualisation in Temper; the inference layer reports the dependence-aware statistic. WP-15/WP-13.

### S08-F10 — No independent reference test (INFO)

The audit's reference reproduces the engine. No such test exists in the repository. The absence is a gap in regression coverage, not a defect in the engine.

**Fix.** Add the reference as a named regression test. WP-15/WP-19.

### S08-F11 — Capacity is `UNKNOWN` (LOW)

There is no volume, participation or market-impact input. `capacity: UNKNOWN` is correct. Do not replace it with a number from a model that has no data.

**Fix.** Keep the label. Add a volume-based capacity estimate only when a volume panel exists. WP-15.

## 6. Reference arithmetic

The reference is a dollar-accounting simulation, not a copy of the engine. It tracks cash, each position's shares, the mark-to-market value and the cost of each trade. It reproduces:

| Rule | Maximum absolute difference |
| --- | --- |
| Equal weight, fixed | ~4e-13 |
| Inverse volatility, fixed | ~4e-13 |
| Long-only risk parity, fixed | ~4e-13 |
| Equal weight, drift | ~5e-6 per day |
| Inverse volatility, drift | ~5e-6 per day |

The fixed-weight agreement is at floating-point precision. The drift agreement is consistent with the engine's documented normalisation. This is strong evidence that the engine is not arithmetically wrong. It does not address the assumptions in §5.

## 7. Readiness input

- **R-01 (PIT dataset):** PARTIAL. A panel with a delisting cannot produce a valid portfolio return (F01).
- **R-02 (builder correctness):** PARTIAL. A provenance label can be changed (S05-F03), and the panel hash does not bind the label.
- **R-15 (100-run operability):** PARTIAL. The reservation includes 200 redundant stress runs (F04).
- **R-09 (inference):** the Sharpe basis is mixed (F07); the inference layer owns the dependence correction.

## 8. Work packages

| WP | Scope | Findings |
| --- | --- | --- |
| WP-15 | Temper V002: delisting and total return, execution lag, cost basis, derived stress and gate, side-aware benchmark | S08-F01–F09, S05-F01/F07 |
| WP-13 | Inference V002: one Sharpe basis, dependence-aware statistic | S08-F07 (joint) |
| WP-19 | Repro: reference regression test | S08-F10 (joint) |

The S08-specific decomposition in the digest is `S08-WP02` (delisting and total return), `S08-WP03` (execution lag), `S08-WP04` (cost basis, derived stress, gate) and `S08-WP05` (benchmark and attribution).

## 9. Preserve

- The refusal on a held entity with no next price. It is honest; the fix is to supply a terminal return, not to fill silently.
- The independent reference as a regression test.
- `capacity: UNKNOWN` until volume and participation exist.
- The descriptive benchmark, made side-aware.
- The `authorises: []` boundary and the "not executable" wording.
- The preregistered spec hash. The new fields must enter the plan hash.

## 10. Cross-component

- **S05:** the panel must supply `delisting_return`, `price_adjusted` and a return basis; the custody record must say whether the vendor supplies a return. The delisting return must be consumed by the forward return, not only by a coverage gate.
- **S07:** the model horizon must equal the holding period. A 21-day model on a 1-day rebalance is a different problem. `target_realised_at` must be the purge clock.
- **S09:** the cost gate changes which candidates are eligible; declare it in the plan hash before results. The stress multiplier is part of the selection policy.
- **S12:** removing the redundant stress runs changes the reservation arithmetic; the `check` output must reflect it.
- **S14:** the reference comparison becomes a named regression test; the clean-checkout run must include a delisting.

## 11. What this report does not claim

- It does not claim that a corrected Temper produces a real return. It produces a return under declared assumptions.
- It does not claim that a constant cost is always wrong. It claims that the constant must be declared and stressed.
- It does not claim that a delisting imputation is a measurement. It is a labelled assumption.
- It does not claim that the audit's synthetic probe generalises to a real panel. It shows the mechanism and its direction.

One distinction matters for the implementation. A declared assumption is not a measurement. The execution lag, the cost and the delisting imputation are assumptions; the audit can test that the engine applies them consistently, not that they are true. The acceptance test should assert that the declared value is used and reported, and the report should show the sensitivity. A test that only checks that a field exists would repeat the defect this audit found.

The scientific claim remains the owner's, under the pilot protocol. This report removes a reason to distrust the arithmetic and names the assumptions that must be declared before the arithmetic means anything.

## Appendix A — diagnostics

- `S08/ref.py`: independent dollar-accounting reference.
- `S08/probe.py`: held delisting, gap, eligibility.
- `S08/lag.py`: same-close vs one-day lag.
- `S08/lin.py`: derived stress linearity.

All outputs were in the S08 scratch directory and are summarised here; they are not production artifacts. The exact commands, seeds and outputs are in `S08_findings.json`.

## Appendix B — references

- Shumway, T. (1997). The Delisting Bias in CRSP Data. *Journal of Finance* 52(1), 327–340.
- Shumway, T., & Warther, V. (1999). The Delisting Bias in CRSP's Nasdaq Data and Its Implications for the Size Effect. *Journal of Finance* 54(6), 2361–2379.
- Novy-Marx, R., & Velikov, M. (2016). A Taxonomy of Anomalies and Their Trading Costs. *Review of Financial Studies* 29(1), 104–147.
- Frazzini, A., Israel, R., & Moskowitz, T. (2018). Trading Costs. Working paper.
- Chen, A., & Velikov, M. (2023). Zeroing In on the Expected Returns of Anomalies. *JFQA* 58(3), 968–1004.
- Roll, R. (1984). A Simple Implicit Measure of the Effective Bid-Ask Spread. *Journal of Finance* 39(4), 1127–1139.
- Corwin, S., & Schultz, P. (2012). A Simple Way to Estimate Bid-Ask Spreads from Daily High and Low Prices. *Journal of Finance* 67(2), 719–760.
- Abdi, F., & Ranaldo, A. (2017). A Simple Estimation of Bid-Ask Spreads from Daily Close, High, and Low Prices. *Review of Financial Studies* 30(12), 4437–4480.

Bibliographic details not re-read in this session are marked `UNVERIFIED` in the digest; the implications do not depend on the exact page range.

# Research register: external sources and design consequences

**Status: REFERENCE ONLY.** These sources informed the design of the failure
taxonomy, the hypothesis compiler and the adaptive boundaries. They are not data,
not a market claim and not evidence that any strategy works.

| # | Source | Relevant finding | Design consequence in this repository |
| --- | --- | --- | --- |
| 1 | Altman & Bland, *Statistics Notes: Absence of evidence is not evidence of absence*, BMJ 1995 | A non-significant test does not establish that an effect is absent. | `NOT_SUPPORTED` maps to `INSUFFICIENT_STATISTICAL_EVIDENCE`, never to a falsified mechanism. |
| 2 | Greenland et al., *Statistical tests, P values, confidence intervals, and power: a guide to misinterpretations*, Eur J Epidemiol 2016 | P values are not the probability that a hypothesis is true. | The taxonomy label is descriptive; Jev keeps every conclusion advisory and never changes a classification. |
| 3 | Button et al., *Power failure: why small sample size undermines the reliability of neuroscience*, Nat Rev Neurosci 2013 | Underpowered studies produce unstable effect estimates. | A `POWER` child needs more observations and a declared smallest detectable effect. |
| 4 | Gelman & Carlin, *Beyond power calculations: assessing type S and type M errors*, Perspect Psychol Sci 2014 | Low power inflates sign and magnitude error, not only false negatives. | A contradicted sign is separated from a falsified mechanism; magnitude error is a stated alternative explanation. |
| 5 | Earp & Trafimow, *Replication, falsification, and the crisis of confidence in social psychology*, Front Psychol 2015 | Falsification requires a stated falsifier and an informative test. | `MECHANISM_FALSIFIED` requires `falsifier_observed`; a bare contradiction is `DIRECTION_CONTRADICTED`. |
| 6 | Bailey & López de Prado, *The deflated Sharpe ratio*, J Portfolio Manage 2014 | Selection over many trials inflates the best Sharpe ratio. | The campaign counts every declared strategy and applies a deflated Sharpe with measured dispersion. |
| 7 | Harvey, Liu & Zhu, *…and the cross-section of expected returns*, Rev Financ Stud 2016 | Multiple testing raises the hurdle for a new factor. | The trial ledger is the multiple-testing count; tuning candidates and cost stress are reported separately and never hidden. |
| 8 | López de Prado, *Advances in Financial Machine Learning*, 2018 | Backtest overfitting and leakage are design failures, not bad luck. | Purge, embargo and target-horizon gaps are declared; CSCV gives a PBO screen per comparable family. |
| 9 | Kaufman et al., *Leakage in data mining*, ACM TKDD 2012 | A feature that uses future information produces invalid performance. | The hypothesis compiler requires a declared point-in-time clock and refuses an availability field later than the row date. |
| 10 | Nosek et al., *The preregistration revolution*, PNAS 2018 | A declared analysis before results limits undisclosed flexibility. | The plan hash binds the hypothesis, specs, budget and confirmation before any result. |
| 11 | White, *A heteroskedasticity-consistent covariance matrix estimator*, Econometrica 1980 | Naive standard errors are wrong under heteroskedasticity. | The compiler and the campaign require a declared covariance rule. |
| 12 | Cameron & Miller, *A practitioner's guide to cluster-robust inference*, J Hum Resour 2015 | Clustered dependence needs a declared cluster. | `PANEL` defaults its cluster to the entity; `LOGIT` refuses clustered covariance. |
| 13 | Newey & West, *A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix*, Econometrica 1987 | Serial dependence needs a lag window. | `HAC` needs time and a positive lag count; a horizon longer than one period needs lags at least `horizon - 1`. |

## How these were used

- The literature pass was read-only. No source supplied market data, a licence or
  an approval.
- Each consequence is implemented in a named code path or refused at compile
  time. The register does not claim that the papers endorse this repository.
- Where the implementation cannot meet a design requirement without real data
  (for example a successful independent replication), the boundary is a refusal,
  not a fabricated fixture.

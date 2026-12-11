# Campaign: 100-experiment protocol

**Claim grade: EXPLORATORY for the campaign; CONFIRMATORY only for a separately packet-bound study. One hundred trials do not create confirmatory evidence by themselves.**

## 1. Purpose

The 100-experiment campaign tests whether Research OS can run a large, auditable research programme and produce a small number of credible, cost-aware, independently confirmed candidates. It is not a search for 100 profitable strategies.

The campaign's scientific value is in:

- the completeness of its trial accounting;
- the honesty of its nulls;
- the separation of selection and confirmation;
- the cost sensitivity of its candidates;
- the usefulness of its memory and follow-up.

## 2. Design

### Families

Five mechanism programmes, each with 20 comparable base configurations:

| Family | Mechanism class | Base configurations | Confirmation panel |
| --- | --- | --- | --- |
| F1 | Information diffusion | 20 | C1 |
| F2 | Fundamental mispricing | 20 | C2 |
| F3 | Liquidity and microstructure | 20 | C3 |
| F4 | Corporate events | 20 | C4 |
| F5 | Behavioural / sentiment | 20 | C5 |

Each family declares one portfolio rule and one cost policy. A different rule is a different family; it cannot borrow another family's PBO pass.

Twenty is the minimum for a meaningful CSCV group and a stable dispersion estimate. If a family cannot reach 20, it is not a family for this campaign.

### Staging

1. **Screen (100 trials).** Run all 20 configurations per family through Crucible, Whetstone and Temper. Every trial is in the ledger.
2. **Select (5 candidates).** Per family, the best eligible configuration by the declared score, subject to PBO ≤ 0.2, DSR ≥ 0.95, net(2×) > 0.
3. **Confirm (≤5 runs).** One disjoint later panel per family, fixed before selection, one use per programme.
4. **Interpret (5 reports).** Jev advisory plus a deterministic report; memory records.

A family with no eligible candidate produces no confirmation. That is a valid outcome.

## 3. Power and the horizon trade-off

The effective number of independent IC periods is the binding constraint.

- With a 21-day horizon on 20 years of daily data, `T_eff ≈ 240`. The MDE for a rank IC is roughly 0.15–0.18 on an iid approximation. Only large effects are detectable.
- With a 1-day horizon, `T_eff` is much larger and the MDE is smaller, but turnover and costs rise. The 2× cost gate may reject the candidate.
- A 5-year confirmation with a 21-day horizon is more underpowered than selection.

The campaign must:

1. Declare the horizon per family before the run.
2. Compute and report the MDE.
3. State that a null below the MDE is `UNDERPOWERED`, not evidence of absence.
4. Not add trials after seeing a result.

A family that cannot meet its MDE at the declared horizon should be redesigned or dropped before the run, not after.

## 4. Error control

- Ten or more trials per family; 100 in total.
- Benjamini–Hochberg at q = 0.10 across the confirmed candidates, or a declared hierarchical gate.
- Report the raw p, the adjusted p and q for every confirmed candidate.
- Report the expected number of false discoveries under the null for the declared number of trials.
- A `CONFIRMED` label requires a confirmatory claim grade, a bound Level A packet and adequate power. The 100 campaign alone produces `EXPLORATORY_CONFIRMED`.

With five confirmations at q=0.10, at most about one false confirmation is expected if all nulls are true. That is a budget, not a guarantee.

## 5. Data

- One panel, 20+ years, US common stocks, survivorship-free, delisting-inclusive.
- Five disjoint confirmation panels or one later period split by family. The programme records the exact use.
- A family's confirmation panel cannot be used by another family.
- A failed confirmation cannot be retried on the same panel.

## 6. Budget

The `check` command prices the plan. An order-of-magnitude estimate:

- 100 experiments × 3 stages = 300 base stage runs.
- Tuning: up to 2 configurations per Whetstone experiment = 200 fits.
- Cost stress: 0 extra runs (derived).
- Confirmation: at most 5.
- Repairs: 20%.

A reserve of about 500–700 stage runs and 400–500 model fits is plausible. The exact number depends on the declared specs. **Never raise a ceiling to fit a larger plan; reduce the plan or justify the reservation.**

## 7. Resources

| Resource | Target | Note |
| --- | --- | --- |
| Runtime | < 2 hours single process | 100 synthetic experiments ran in minutes; real data is larger |
| Storage | < 10 GB | Panel, specs, results, reports |
| Provider spend | Declared in the plan | Scout and Jev, not the campaign stages |
| Human time | 2–4 weeks | Reading cards, reports, confirmations |

## 8. Governance

- One programme id, one root, no forks.
- Every attempt is registered before it runs.
- A change to a family, a spec or a gate after the first result is a new programme.
- A confirmation panel is one-use.
- An anchor is written for every run.
- No merge to a scientific claim without the report and the memory record.

## 9. Analysis and reporting

1. **Per experiment:** IC, p, MDE, DSR, PBO, gross/net, turnover, 2× stress, drawdown, benchmark, classification.
2. **Per family:** size, dispersion, PBO, selected candidate, selection bias, cost sensitivity.
3. **Programme:** 100 trials, raw and adjusted p, confirmed count, expected false discoveries.
4. **Memory:** 100 records plus confirmation records, with mechanisms and reconsideration conditions.
5. **Synthesis:** what was learned about mechanisms, measurement and the system; what to investigate next.

A report that lists only the winners is incomplete. The nulls and the cost-sensitive cases are results.

## 10. Stopping rules

Stop the campaign if:

- a structural data gate fails;
- calibration is outside the band;
- a claim binding fails;
- the programme registry detects a reuse;
- the budget is exhausted;
- a confirmation panel is unavailable;
- an anchor or status check fails.

Do not stop because the first family has no candidate. That is information.

## 11. Success criteria

The campaign succeeds if:

- all 100 trials are recorded and none disappears;
- every candidate's PBO and DSR use the declared family;
- every confirmation is one-use and uses the selection accounting;
- every result is cost-aware and reports its MDE;
- the programme reports its error budget;
- at least one null is recorded as useful memory;
- the next research cycle uses the memory.

It does not succeed because five strategies have a high Sharpe ratio.

## 12. What remains external

The licence, the panel, the provider budget, the raters and the owner's approval. The campaign cannot start without them.

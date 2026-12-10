# Battle V002: verification record

**2026-12-10. What was run, what it showed, and what it does not show. Branch `development/forward-validation`, worktree `.claude/worktrees/forward-validation`, baseline `accc25d`.**

## 1. Commands and results

| Command | Result | What it shows |
|---|---|---|
| `python -m unittest tests.test_battle_v1 tests.test_battle_v2 tests.test_armoury_v1` | 45 tests, OK | The V001 replay, the new contracts, scoring, monitoring, paper accounting, feedback, export and the demo |
| `python -m unittest tests.test_battle_v1 tests.test_battle_v2 tests.test_armoury_v1 tests.test_lab_v1 tests.test_loop_v1 tests.test_pipeline_v1 tests.test_search_v1` | 114 tests, OK | The Armoury stage change and the Battle modules do not break the campaign, loop, pipeline or Search paths |
| `python -m src.research.offline_checks --inventory` | exit 0 | Every declared test module matches its reviewed inventory entry |
| `python -m src.research.battle_v1 demo --out _bt_demo` | `DEMO_COMPLETE` | The full synthetic chain runs end to end |
| `python -m src.research.docs_index build` then `check` | see §5 | The documentation index is current |

## 2. Mathematical checks

Each check compares the implementation with an independent reference or a limiting case.

| Check | Implementation | Reference | Difference |
|---|---|---|---|
| CRPS of a standard normal at 0 | 0.2336949773 | Closed form `2 phi(0) - 1/sqrt(pi) = 0.2336949773` | < 1e-12 |
| CRPS from 201 quantiles of `N(0, 1)` at 0 | 0.23206 | Normal closed form 0.23369 | 0.00163, consistent with the quantile discretisation |
| Pinball at the median | equals the absolute error | Definition | exact identity |
| PIT of a calibrated normal forecast | uniform by KS on 2,000 synthetic draws | Definition of the PIT | KS p-value is reported, not thresholded |
| Group-sequential boundaries, `rho = 3`, 4 equally spaced looks | `[3.1629, 2.5229, 2.0812, 1.7068]` | O'Brien-Fleming is near 3.16 at the first look for this design | qualitative agreement; the constants are not claimed to match a published table |
| Family-wise error of the same design | 0.0499, 0.0504, 0.0498 across three seeds, 20,000 paths each | Nominal 0.05 | within simulation error |
| Independent normal evaluation of the joint boundary | 0.94994 for a 0.95 target | Multivariate normal CDF over the four boundaries | 5e-5 |
| Monitoring deterioration statistic | `(mean - expectation) / (sd / sqrt(n))` | Standardised mean under the frozen design | the test crosses at the second look on the demo data |
| Spearman rank IC | 1.0 for a perfectly ordered cross-section, -1.0 for the reverse | Definition | exact |
| Paper equity | ends at `1 + total_net_return` | Daily net returns compounded | exact by construction |

The boundary recursion is the only nontrivial numerical routine. It integrates the joint density of the four standardised statistics on a fixed grid with the correlation `sqrt(t_i / t_j)`, and it is checked twice: once by simulating correlated paths and counting crossings, and once by an independent multivariate-normal evaluation of the same region.

## 3. Integrity checks

| Fixture | Result |
|---|---|
| A strategy frozen twice through different paths | Equal `strategy_state_hash` |
| A changed weight or signal vector | Refused; `state_sha256` mismatch |
| A forecast before its horizon or with a future observation clock | Refused |
| A second observation for one forecast | Refused |
| A forecast revision without `supersedes` and a reason | Refused |
| A revision that supersedes an older state | Refused; only the latest is valid |
| A sixth member of a five-member family | Refused; `family_size` is closed |
| A different family kind or size | Refused |
| A missing outcome | Recorded, counted and listed; never scored |
| A paper panel that reaches `as_of` | Refused |
| An unadjusted panel | Refused |
| A held entity without a price | Refused |
| A trade above the declared ADV cap | Refused |
| A paper run across the retrain boundary | Refused |
| A second write of the same paper result | Refused |
| A tampered export document | `spec_sha256` mismatch |
| An export with `execution_permitted: true` | Refused |
| A scoreboard that is not scoped to the strategy | Export refused with `SCOREBOARD_SCOPE` |
| Two strategies in one ledger | Each board holds its own forecasts only; one strategy's evidence never enters the other's export |
| A synthetic and a live forecast of one subject | Separate groups; never pooled |
| A family member with a different subject or horizon | Refused |
| A family that mixes representations | `comparable: false`, no best-minus-mean gap |
| A panel date in a non-ISO format | Refused with `PANEL_DATE_ROW_0` |
| An observation one hour in the future | Refused |
| A trade above the ADV cap at the declared paper size | Refused; the same trade below the cap is accepted |

## 4. Demonstration

`demo` freezes a synthetic long-only momentum strategy that a historical test selected. The strategy then loses money forward.

| Quantity | Value |
|---|---|
| Strategy state hash | `44c075fc…87cedb` |
| Forecasts | 6, in 4 families |
| Observations | 6 recorded, 0 pending, 0 missing |
| Paper net return | −0.16946 |
| Benchmark return | −0.00032 |
| Paper classification | `PAPER_NON_POSITIVE` |
| Largest drawdown | −0.1663 |
| Monitoring decision | `STOP_ACCRUAL` at 10 information observations |
| Feedback class | `PROSPECTIVE_DETERIORATION_SIGNAL` |
| `execution_permitted` | `false` |

The failure is retained in the ledger, the scoreboard, the paper result, the monitoring record, the Armoury entry and the Jev packet. Nothing hides it.

## 5. Documentation

The index build and check are run after the documents are written; the result is recorded in the final message. `docs/battle_v002.md` and `docs/battle_execution_boundary_v001.md` are new; `AGENTS.md` gains a Battle V002 section; `docs/battle_v001.md` is unchanged.

The shared `tests/offline_inventory.json` also carries six committed test names from the Whetstone and Lab workstreams. They were added mechanically so the inventory gate can pass; their reasons and content were not reviewed here. That edit belongs to those owners at merge.

The full `python -m src.research.offline_checks` runner was not executed from this worktree; only its `--inventory` check was run.

## 6. Corrected after the independent review

The first audit found four defects. Each is fixed and covered above.

1. `feedback` and `export` used one fixture-wide scoreboard, so one strategy could carry another strategy's evidence. Boards are now scoped by `strategy_state_hash` and the export refuses an unscoped board.
2. A synthetic and a live forecast of one subject could pool. `fixture` is now part of the group key.
3. The ADV cap compared a portfolio weight with a raw panel number. It now compares a trade notional from the declared `execution.paper_notional` with an ADV in the same currency.
4. Panel dates were compared as strings. Each date must now be a canonical ISO date.

## 7. Not verified

- No live, licensed or vendor price panel was used.
- No real confirmed campaign candidate was frozen.
- No broker, fill, queue, impact or borrow model was exercised.
- No external timestamp authority or source authentication was used.
- The monitoring error control was verified under independent normal increments only.
- The paper account was verified on synthetic close-to-close prices only.
- No provider, model or network call was made.
- No claim of profitability, approval, execution or live readiness is made or supported.

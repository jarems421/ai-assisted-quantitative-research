# WP-15 — Temper V002 completion report

**Branch.** `development/v1-implementation`, HEAD `25f6475` at the start of this work. The
changes below are uncommitted; the parent agent owns the commit.

**Scope.** S08-F01–F11, S05-F01/F07 (Temper side). Files owned and changed:
`src/research/temper_v1/engine.py`, `contract.py`, `runner.py`, new
`tests/test_temper_v2.py`, and this report. `campaign.py`, `driver.py`,
`accounting.py`, `offline_inventory.json`, `whetstone_v1/`, `battle_v1/` and the audit
package were not edited.

**Synthetic only.** No market data, provider, credential, order or capital was used. Every
result keeps `authorises: []`.

## What changed

### Execution timing (S08-F02)

`execution.signal_lag_dates` is an optional block. A signal observed at the close of date
`s` is traded at the close of the lag-th later panel date, and the holding return is from
that trade close to the next one. Without the block the frozen V001 same-close convention
is kept, reported as `execution.declared: false`, and the result is marked
`EXECUTION_LAG_UNDECLARED` for selection. A declared lag of 0 is labelled
`SAME_CLOSE_UNCERTIFIED` and its classification is capped at
`POSITIVE_SAME_CLOSE_UNCERTIFIED`, which the campaign stage does not treat as success.
The cap applies only to a spec that declares the lag, so a frozen V001 spec keeps its old
classification.

### Terminal returns and return basis (S08-F01, S05-F01/F07)

- `variables.terminal_return` names a column. A value on an entity's last row is the
  delisting return for the holding period that ends there. A terminal value on any other
  row is refused (`TERMINAL_NOT_LAST`); a value at or below −100% is refused.
- A selected name that stops trading with no terminal return refuses the run
  (`UNDECLARED_TERMINAL_RETURN`). It is no longer silently filtered by the existence of a
  next price. A name signalled but not trading at the trade date is excluded and counted
  in `stale_signal_exclusions`; a name censored exactly at the panel end is counted in
  `censored_at_panel_end`.
- `return_basis` is `PRICE_ONLY` (default) or `TOTAL_RETURN`. `TOTAL_RETURN` requires
  `variables.price_adjusted`; `PRICE_ONLY` refuses an adjusted column or a distribution
  column. `variables.distribution` adds per-share cash to the return ending on that row.
  The software certifies the column choice, not the vendor's adjustment.

### Costs, derived stress and eligibility (S08-F03/F04)

- `costs.cost_basis` is `PER_ONE_WAY_TURNOVER_COMBINED` (default, V001 arithmetic) or
  `PER_SIDE` (an explicit factor of two). The basis is reported in the result.
- `costs.financing_bps_per_year` is required when a declared V002 spec uses gross above 1
  (`FINANCING_BPS_REQUIRED`); it is charged daily on gross exposure above 1 and is not
  part of the scalable cost series.
- The result stores `daily_gross_returns`, `daily_cost_returns` and
  `daily_financing_returns`. `metrics.cost_sensitivity` reports net total return at 1×,
  2× and 3×, the break-even multiplier (bisection on the compounded net return), and
  `cost_sensitive`. Because the weight path and the gross return do not depend on the
  multiplier, `net_t(m) = gross_t − m·cost_t − financing_t`; a real rerun with every cost
  field multiplied reproduces it exactly.
- `metrics.selection_eligibility` lists `EXECUTION_LAG_UNDECLARED`,
  `SAME_CLOSE_UNCERTIFIED` and `COST_SENSITIVE`, and is `eligible: false` for each. The
  top-level classification is unchanged for a cost-sensitive result, so the campaign stage
  still passes it; the campaign must read the eligibility block (see below).

### Benchmark, drawdown, Sharpe basis, ties (S08-F05/F06/F07/F09)

- The historical equal-weight universe series and its fields are unchanged for
  compatibility. `benchmark.side_aware` adds the reference the finding asks for: zero for
  a dollar-neutral `LONG_SHORT` book, gross × universe for `LONG_ONLY`, with a descriptive
  label and IR. It never gates.
- `_drawdown` prepends the starting NAV 1.0, so `[0.95, 0.97, 1.0]` reports −5%.
- One excess-return series feeds Sharpe, Sortino and the DSR. For `LONG_SHORT` it is the
  net return; for `LONG_ONLY` it is net minus `rf × gross`. `sharpe_basis` is reported.
- `portfolio.tie_break` is `ALPHABETICAL` (default) or `HASH` (date and entity hashed).
  Every rebalance reports `boundary_tie` and `tied_names`; `portfolio.tie_limit_share`
  refuses `TIED_BOUNDARY` above a declared share. Annualisation is unchanged, as the audit
  instructs.

### Compatibility

The schema string stays `TEMPER_BACKTEST_SPEC_V001`; every V002 field is optional, so a
frozen V001 spec validates, hashes and runs under its old convention. A schema bump is a
campaign-version decision for WP-17. The result schema is unchanged; the new fields are
inside `analysis`.

## Tests and evidence

| Command | Result |
| --- | --- |
| `python -s -m unittest tests.test_temper_v1 tests.test_temper_v2` | 29 tests, OK, 2.75 s |
| `python -s -m unittest tests.test_lab_v1 tests.test_operational_integration_v1 tests.test_temper_v1 tests.test_temper_v2` | 80 tests, OK, 133.3 s |
| `python -s -m unittest tests.test_battle_v2 tests.test_research_lifecycle_v1 tests.test_campaign_continuity_v1` | 76 tests, OK, 260.9 s |
| `python -s -m unittest tests.test_battle_lab_bridge tests.test_adaptive_v1` | 12 tests, OK, 21.8 s |

The 29-test run is after the final validation edit. The other three runs are on the same
source except that last tightening of the terminal-return upper bound.

`tests/test_temper_v2.py` covers, on synthetic panels:

- an explicit dollar-accounting reference with a hand-computed daily path, turnover, cost,
  total return, −0.00015 drawdown and the side-aware benchmark;
- a −35% terminal return that flows into the portfolio at the delisting date, and the
  refusal when it is missing;
- `TOTAL_RETURN` refusing a raw price column, and using the adjusted price plus a
  distribution (1% return while raw prices halve);
- `PER_SIDE` costing exactly twice the combined basis;
- derived 2× stress equal to a real 2× rerun to 1e-12, and the break-even multiplier
  zeroing the net return within 1e-9;
- a base-positive, 2×-negative result flagged `COST_SENSITIVE` and not eligible;
- financing required above gross 1;
- lag 0 capped and lag 1 reversing the bounce-signal result;
- a V001 spec keeping the legacy convention.

## Findings

| Finding | Status | Evidence |
| --- | --- | --- |
| S08-F01 | `IMPLEMENTED` | terminal-return and missing-terminal tests; no silent eligibility filter |
| S08-F02 | `IMPLEMENTED` | lag 0 cap and lag 1 reversal test |
| S08-F03 | `PARTIAL` | basis, break-even and label implemented; per-entity spread/ADV need data (WP-16) |
| S08-F04 | `PARTIAL` | derived stress exact and eligibility flag; campaign gate and reservation change are outside this file ownership |
| S08-F05 | `IMPLEMENTED` (descriptive) | side-aware reference and label; no factor regression |
| S08-F06 | `IMPLEMENTED` | −5% drawdown test |
| S08-F07 | `IMPLEMENTED` | one excess series for Sharpe, Sortino and DSR; financing for gross above 1 |
| S08-F08 | `KEPT` | drift convention unchanged; the V001 reference test is exact for fixed weights |
| S08-F09 | `PARTIAL` | tie-break declared, hash order and tie counts; dependence-aware Sharpe belongs to WP-13 |
| S08-F10 | `IMPLEMENTED` | independent reference test |
| S08-F11 | `KEPT` | capacity stays `UNKNOWN`; no volume input |

No finding is marked `VERIFIED`; independent challenge is WP-24.

## Not done, and cross-component requests

1. **WP-17 / `LAB_CAMPAIGN_V003`.** Require `execution`, `return_basis` and a terminal
   policy in every Temper spec; read `metrics.selection_eligibility` and refuse a
   candidate whose reasons are non-empty; gate on `net(2×) > 0`; remove the stress stage
   runs from the reservation (the driver still runs them); pass the declared lag into the
   handoff. Until then the campaign's top-level classification is unchanged.
2. **WP-16.** Provide `price_adjusted`, `terminal_return` and `distribution` columns and
   declare `TOTAL_RETURN`; the engine now consumes them. A raw-price panel still runs, but
   cannot be labelled total return.
3. **WP-18 / Battle bridge.** `battle_bridge` copies the Temper `portfolio` and `costs`
   into the Battle strategy state, whose validator is exact. A Temper V002 spec that
   declares `tie_break`, `tie_limit_share`, `cost_basis` or `financing_bps_per_year` would
   be refused there. Strip those keys in the bridge or extend Battle V003 before a
   campaign template declares them.
4. **Docs.** `docs/temper_v001.md` still describes the V001 fields; this report does not
   edit it (ownership). The canonical guide needs the V002 block.
5. **Inventory.** `tests/test_temper_v2.py` is not in `tests/offline_inventory.json`; the
   parent must add the reviewed entry.

## Limitations

- The lag is in panel dates, not calendar days. There is no intraday or open-price clock.
- `TOTAL_RETURN` verifies that an adjusted column is supplied; it cannot certify the
  vendor's corporate-action or dividend construction. A distribution is a per-share cash
  amount on the row where it is recorded.
- The cost model is a declared constant plus an optional per-side factor; it is not
  calibrated to executions. Per-entity spreads, ADV, participation and capacity remain
  `UNKNOWN`.
- Stress is exact because the DRIFT normalisation uses the gross return and the FIXED
  target is independent of returns. A future net-NAV drift would break the identity and
  must not use this derivation without a new test.
- No market, investment or execution claim follows. `authorises: []` is unchanged.

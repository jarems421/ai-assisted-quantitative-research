# WP-13 — Inference V002

**Status:** `IMPLEMENTED_TESTED`, standalone module. Not yet consumed by Whetstone.
**Source state:** uncommitted working tree on `development/v1-implementation` at
`ab61f82`; the parent agent owns the commit.
**Scope:** `src/research/lab_v1/inference_v2.py`, `tests/test_inference_v2.py`.
**Claim boundary:** synthetic calibration only. No real IC series, market data, provider
call or scientific claim. Every record carries `authorises: []`.

## 1. What was implemented

The audit's findings S06-F01, S06-F02 (method part), S06-F03 and S06-F09 require a
dependence-aware test that controls its size, a sample floor with a power screen, the
removal of the uncalibrated block classifier and an MDE record. This module is the
replacement estimator. It does not edit Whetstone, Crucible, the campaign gate or the
accounting module; those changes belong to WP-14, WP-17 and S06-WP03.

### 1.1 EWC

`ewc_mean(values, overlap=0, alpha=0.05)` implements the equal-weighted cosine test of
Lazarus, Lewis, Stock and Watson (2018), equation (10):

- center the series at its mean;
- project on Type II cosines, `lambda_j = sqrt(2/T) * sum_t e_t cos(pi j (t-1/2)/T)`;
- `Omega = (1/nu) * sum_{j=1..nu} lambda_j^2`;
- `t = mean / sqrt(Omega/T)`, reference `t_nu`;
- `nu = max(floor(0.4 * T^(2/3)), overlap)`, with `overlap = target_horizon - 1`.

The record contains `n`, `nu`, `dof`, `mean`, `se`, `t`, `p_value`, the critical value,
the lag-1 autocorrelation, the method and `authorises: []`.

### 1.2 Floor and persistence gate

| Condition | Result |
| --- | --- |
| `T < 24` | Refused, `INFERENCE_SERIES_TOO_SHORT` |
| `24 <= T < 36` | Estimate returned, `UNRESOLVED_INSUFFICIENT_PERIODS`, `classifiable: false` |
| one-sided 95% upper bound of lag-1 `>= 0.80` | `UNRESOLVED_HIGH_PERSISTENCE`, `classifiable: false` |
| `nu >= T` | Refused, `INFERENCE_BANDWIDTH_NOT_LESS_THAN_SERIES` |
| constant or non-finite series | Refused, `INFERENCE_DEGENERATE` / `INFERENCE_SERIES_NOT_FINITE` |

The 36-period floor is the stronger of the two audit recommendations. S06 proposed 24
for size; the independent challenge C2 measured 7.3% at T = 24 and 8.1% under MA(4)
overlap, and recommended 36 for classification with 24–35 descriptive. The conservative
choice is implemented. The persistence gate follows the measured failure at phi >= 0.8
(about 10% at 0.8 and 13–21% at 0.9); a larger bandwidth does not repair it.

The gate uses the one-sided 95% upper bound `rho + 1.645 * sqrt((1-rho^2)/T)`, not the
point estimate. This is a deliberate conservative amendment: at T = 60, 37% of AR(1) 0.9
series have a point lag-1 below 0.8, so a point gate admits them. The bound refuses 97.1%
at T = 60, 99.9% at T = 250 and 100% at T = 1000. The cost is that a short, moderately
persistent series can be refused too; that direction is safe.

### 1.3 Minimum detectable effect and classification

`minimum_detectable_effect` solves the exact noncentral-t power for the EWC scale and
`t_nu` reference, and also reports the normal approximation
`(z_{1-alpha/2} + z_power) * sqrt(LRV/T)` with an AR(1) LRV. The exact value is the gate;
the normal value is a screen. `power_at_effect` reports the power at a declared effect.

`classify(values, declared_minimum_effect=...)` returns one of:

- `SUPPORTED_ASSOCIATION` — p < alpha, mean > 0 and mean >= declared effect;
- `NO_ASSOCIATION_DETECTED` — not significant, and the design could detect the declared
  effect; a significant result below the declared effect is also recorded here with
  `significant_below_declared_effect: true`;
- `UNDERPOWERED` — the 80% MDE is above the declared effect, so a null is not evidence;
- `UNRESOLVED_INSUFFICIENT_PERIODS` — 24–35 periods;
- `UNRESOLVED_HIGH_PERSISTENCE` — observed lag-1 >= 0.8.

`classifiable` is true only for the first three. No result claims causation.

### 1.4 Corrected helpers, kept out of classification

- `hac_bandwidth(n) = floor(1.3 * sqrt(T))` (LLSS). `hac_fixed_b` uses that bandwidth,
  the Bartlett kernel and the Kiefer–Vogelsang cubic 97.5% critical value. It refuses
  below 250 periods and at any alpha other than 0.05, returns `p_value: null` (the cubic
  defines only a 5% decision) and is `classifiable: false`.
- `politis_white_block_length` implements the Politis–White (2004) flat-top automatic
  rule, raised to the target horizon.
- `block_bootstrap_mean` is null-centered and studentized: it resamples blocks of the
  centered series and recomputes the EWC t; the p-value is
  `(1 + #{|t*| >= |t|}) / (draws + 1)`. It is `diagnostic_only: true` and
  `classifiable: false`. It is not a second classifier.

## 2. Calibration evidence

Command:

```bash
python -s -m unittest tests.test_inference_v2 -v
```

Result: **9 tests, OK, 6.9 s**, deterministic seed `130013`. The size table uses 4,000
replications per cell; the standard error is at most 0.008. The persistence cells use
1,500 replications, the floor cell 2,000 and the panel cells 250.

### Size at nominal 5%

| Process | T = 60 | T = 250 | T = 1000 | nu |
| --- | --- | --- | --- | --- |
| iid | 0.0520 | 0.0490 | 0.0495 | 6 / 15 / 39 |
| AR(1) 0.3 | 0.0527 | 0.0470 | 0.0508 | 6 / 15 / 39 |
| AR(1) 0.6 | 0.0575 | 0.0568 | 0.0515 | 6 / 15 / 39 |

| Stress cell | Size | Note |
| --- | --- | --- |
| AR(1) 0.6, T = 36 | 0.0650 | Classification floor, 2,000 draws |
| MA(4) overlap, T = 60 | 0.0597 | `nu = max(rule, 4)` |
| MA(4) overlap, T = 250 | 0.0578 | same |
| AR(1) 0.6, t(5) innovations, T = 250 | 0.0558 | Heavy tails |
| Panel, common factors, T = 60 | 0.0720 | 250 null panels, 40 entities |
| Panel, common factors, T = 250 | 0.0720 | same |
| AR(1) 0.9, T = 60 | 0.2453 | **Refused**; 97.1% exceed the bound gate |
| AR(1) 0.9, T = 250 | 0.1520 | **Refused**; 99.9% exceed the bound gate |
| AR(1) 0.9, T = 1000 | 0.1087 | **Refused**; 100% exceed the bound gate |
| Diagnostic studentized block bootstrap, AR(1) 0.6, T = 250 | 0.0750 | Not classifiable; 120 replications, 200 draws |

The block bootstrap is better than the shipped percentile version (the audit measured
9–15%) but is still above nominal at moderate dependence. It stays diagnostic, exactly as
the audit requires. The panel cell is 7.2%, slightly above nominal; the test bound is
0.11 and the report records the value rather than tuning it. The high-persistence cells
report the **raw** EWC size before the gate; the classifier refuses them, so that size is
not the operating false-positive rate.

### Power and MDE (IC SD 0.15, AR(1) 0.6)

| T | Power at IC 0.05 | MDE at 80% (exact t) | MDE (normal screen) |
| --- | --- | --- | --- |
| 250 | 0.723 | 0.0537 | 0.0580 |
| 60 | 0.230 | 0.1566 | 0.1272 |

The 250-period power and MDE reproduce the audit (0.73 and about 0.053). The 60-period
result reproduces the audit's warning: a 60-period series cannot detect a realistic IC at
80% power and is classified `UNDERPOWERED`, not `NO_ASSOCIATION_DETECTED`. The exact
t-based MDE is larger than the audit's normal approximation because the t_nu critical
value is larger; that is the conservative direction.

## 3. Finding disposition

| Finding | Disposition in this module |
| --- | --- |
| S06-F01 (HAC anti-conservative) | `IMPLEMENTED`: EWC is the only classifier; the old HAC is not reproduced. |
| S06-F02 (floor and power screen) | `IMPLEMENTED` for the method: 36-period classification floor, 24–35 descriptive, upper-bound persistence gate, MDE gate. |
| S06-F03 (block bootstrap uncalibrated) | `IMPLEMENTED` as a corrected diagnostic; it is refused for classification. |
| S06-F04 (0.07 record) | `NOT_DONE`: the record and `AGENTS.md` are outside this work package. The parent must correct them; this report's table is the replacement evidence. |
| S06-F05 (inference optional) | `NOT_DONE`: requires a Whetstone contract change (WP-14). |
| S06-F06/F07/F08/F10 (panel, cluster, power basis, degrees of freedom) | `NOT_DONE`: Crucible and contract changes, outside this work package. |
| S06-F09 (60-period power) | `IMPLEMENTED` as a record: every classification carries its MDE and power basis. |

No finding is marked `VERIFIED`. Independent review is WP-24.

## 4. Integration request (not made, by ownership)

1. **WP-14, Whetstone.** Replace `_hac_mean`/`_block_means` classification with
   `inference_v2.classify`. Make `metrics.ic_inference` mandatory in a V002 contract, add
   `EWC` with no free parameter, record `nu`, `lag1`, `mde_80` and the resolution, and
   keep the old methods readable for historical plans. The old `MINIMUM_IC_PERIODS = 24`
   must become the 36 classification floor.
2. **WP-17, campaign.** The campaign gate must accept `EWC` and refuse a V002 spec without
   an inference declaration. The `HAC`/`BLOCK_BOOTSTRAP` methods should be accepted only
   for historical replay, not for a new classification.
3. **Records.** Correct the 0.07 size claim in `AGENTS.md` and
   `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md` to about 0.096
   (4,000 draws; 95% interval 0.087–0.105). This report does not edit them.
4. **Inventory.** Add `tests/test_inference_v2.py` to `tests/offline_inventory.json` with a
   review reason. This agent was told not to edit the inventory.
5. **S06-WP03.** Crucible still needs the within transformation, the `t(G-1)` reference
   and the cluster floor. This module does not address them.

## 5. Limitations

- The calibration is synthetic AR(1), MA(4), t(5) and a common-factor panel. It does not
  measure the dependence of a real IC series. A real campaign must report its own lag-1,
  dispersion and cross-sectional dependence.
- The panel simulation is a null panel with common factors; it does not model sector
  structure, missingness or corporate actions.
- EWC is not calibrated above a lag-1 of 0.8; the module refuses, it does not repair. At
  0.8 the measured size is about 10% (audit). The upper-bound gate is strict at short T,
  so a genuinely moderate series can be refused; the conservative direction is accepted.
- The block bootstrap is diagnostic and still above nominal at moderate dependence. It
  must not be used to classify until a licensed-panel calibration exists.
- `hac_fixed_b` returns no p-value; only the 5% fixed-b decision is defined by the cubic
  used. It is a comparison helper, not a classifier.
- The module is not yet called by Whetstone or the campaign. Until WP-14 integrates it,
  the shipped code path is unchanged and the audit's S06-F01 remains active in production.
- No real data, provider, credential, human review or market claim is involved.

## 6. Claim boundary

A calibrated test measures the error rate of a statistic on synthetic processes. It does
not show that a factor predicts returns. Every output is an association or a refusal,
never a causal, economic or investment claim. `authorises` is empty in every record.

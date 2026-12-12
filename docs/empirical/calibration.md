# Synthetic calibration before a first campaign

**2026-12-12 Phase A note.** This page preserves the baseline at `45f8ccb`.
The Phase A pass corrected feature vintage selection, the MDE label, PBO
uncertainty wording and the incremental-skill test, and added a deterministic
confirmation-geometry check. Those changes mean the old 200-pair numbers below
are historical, not a current estimate. Current evidence and the supported
operating domain are in
[`reports/phase_a_scientific_correctness/PHASE_A_REPORT.md`](../../reports/phase_a_scientific_correctness/PHASE_A_REPORT.md).

**Decision** Keep the first real exercise small. The synthetic chain rarely promoted even a planted signal. A stop at confirmation needs a power and coverage review before drawing a conclusion about the mechanism. Keep the thresholds fixed. Prioritise point-in-time data and the [first-run record](first_run.md) before adding governance or changing the architecture.

## How often did any experiment pass?

Each row counts campaigns out of 200 per world at commit `45f8ccb`. PBO and sensitivity are parallel checks on candidates. Eligibility requires their intersection on the same candidate plus the final evaluation. A downstream zero with no entrants provides no estimate of conditional gate size.

| At least one success | Noise | Planted signal |
| --- | ---: | ---: |
| Crucible association | 7 | 200 |
| Whetstone prediction | 2 | 151 |
| Temper candidate | 0 | 60 |
| Candidate passes PBO | 0 | 29 |
| Candidate passes DSR sensitivities | 0 | 49 |
| Eligible for confirmation | 0 | 28 |
| Exploratory confirmation | 0 | 4 |
| Recorded execution errors | 0 | 0 |

Exact two-sided 95% binomial intervals across independent seeds give 0 to 1.83% for noise candidates, 23.74 to 36.86% for planted candidates and 0.55 to 5.04% for planted confirmations. The observed confirmation rate was 4/28 among eligible planted campaigns. A nominal 5% individual test does not imply a 5% campaign rate.

The paired generator uses seeds 2026121200 through 2026121399, 400 calendar observations and 16 names. The next tradable return has independent Gaussian noise of standard deviation 0.008 and either zero or 0.0008 times a standard normal feature. Both worlds share the feature, shocks, end-of-panel terminal event and experiment definitions. The demo tests three correlated variants, with two in the main family, naive baselines and a one-period target. Each run uses the real conductor and its conditional stops. This is a synthetic configuration. It cannot establish power for a real five-member family, additional ranking baselines, cross-campaign adaptation or market frictions.

The initial 12-name smoke attempt stopped because an eight-date fold had only 96 of 100 required rows. The first complete 16-name run before integration produced 60 planted candidates, 28 eligible and 3 confirmed. The integrated run counts all declarations for Sharpe deflation, covers the last confirmation window through panel end and settles the final terminal mark against incoming holdings. The same seeds were reused for regression. The two runs are dependent.

## Overlapping labels

The separate probe uses 5,000 series per horizon. Each observation combines a rolling h-period sum of independent standard normals scaled to variance 0.6 with independent noise of variance 0.4. Both tests apply the persistence cutoff. The null columns count two-sided rejections at 5%. The last column counts positive rejections after a shift of 0.25 marginal standard deviations.

| Horizon | Original periods | Spaced periods | Previous null | Spaced null | Spaced positive |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 250 | 250 | 263 | 263 | 4785 |
| 5 | 250 | 50 | 265 | 242 | 1526 |
| 20 | 1000 | 50 | 354 | 250 | 1518 |
| 40 | 2000 | 50 | 508 | 247 | 1528 |

Spacing reduced false rejections in these worlds. It also reduces usable information. Longer dependence, missing dates across the entire panel and selection across related objectives remain separate risks. These results do not certify the Sharpe, PBO or skill gates individually.

## Reproduce offline

Run in a clean checkout with the research dependencies and an unused output path. The tool keeps one line per campaign and discards the temporary synthetic run trees. The SHA-256 of the 400 JSON lines in seed order with LF endings is `bed66431cfe6a01e857ccc94d38a20efa8b9708a69d6b59c6e98e43ca1c3ef1e`.

```sh
python -m tools.calibrate_campaign --pairs 200 --workers 6 --output calibration.jsonl
python -c "from tools.calibrate_campaign import overlap_probe; print(overlap_probe())"
```

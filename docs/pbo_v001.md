# PBO V001 — probability of backtest overfitting

`src/research/temper_v1/pbo.py` implements combinatorially symmetric
cross-validation (CSCV) from Bailey, Borwein, López de Prado and Zhu (2016).

## Input

A CSV matrix of per-period returns:

- one row per period;
- one column per configuration actually compared;
- an optional first column named `date`, `time` or `timestamp`;
- all columns aligned on the same periods and cost assumptions.

PBO is only meaningful when the columns are real, comparable configurations.
It is not meaningful for one strategy alone, or for columns measured on
different samples.

## Method

1. Split the `T` periods into `S` contiguous, equal blocks. `S` is even.
2. For each of the `C(S, S/2)` choices of half the blocks, use those blocks as
   in-sample and the other half as out-of-sample.
3. Compute the Sharpe ratio of every configuration in both sets.
4. Select the best in-sample configuration.
5. Find its out-of-sample rank and relative rank `w = rank / (N + 1)`. Ties count in favour of the selected configuration: `rank = count(out-of-sample Sharpe <= selected Sharpe)`.
6. Compute `lambda = log(w / (1 - w))`.
7. PBO is the share of splits with `lambda <= 0`. A split exactly at the median counts as overfit, as in the paper.

A PBO near 0.5 means selection is close to noise. A PBO near 0 means the
in-sample winner usually stays above the out-of-sample median. PBO does not
prove an edge.

## Command

```text
python -m src.research.temper_v1.pbo --returns returns.csv --blocks 12 --json-out pbo.json
```

The output includes PBO, probability of loss, mean and spread of the logits,
the selected in-sample and out-of-sample means, the degradation slope, the
period and configuration counts and the split count. It does not report every
split-level rank.

The command refuses a matrix that is too short, not divisible by the block
count, not finite, has a zero-variance column, or does not contain distinct
configurations. It never reports a clean PBO for a degenerate matrix.

## Limits

- It uses the Sharpe ratio only.
- It reports `PBO = 0` only when the selected winner really stays above the out-of-sample median; constant or duplicated columns are refused.
- It assumes the compared columns share one data policy and cost model.
- It does not correct for the number of trials before the matrix was built.
- It cannot repair a non-stationary sample.
- It does not replace the walk-forward test or the forward Battle ledger.

"""Probability of backtest overfitting through CSCV.

Input is a T x N matrix of per-period returns: one column per configuration
actually compared, aligned on the same periods and costs. The procedure splits
the rows into S contiguous blocks, forms every choice of S/2 blocks as the
in-sample set, selects the best in-sample Sharpe, and asks where that
configuration ranks out of sample.

PBO near 0.5 means the selection is indistinguishable from noise. PBO near 0
means the selected configuration usually stays above the out-of-sample median.
It does not prove an edge.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np

from src.research.artifact_v1 import write_once


class PBOError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise PBOError(message)


def read_matrix(path):
    p = Path(path)
    need(p.is_file(), "MATRIX_MISSING")
    need(p.stat().st_size <= 16 * 1024 * 1024, "MATRIX_TOO_LARGE")
    with p.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    need(len(rows) >= 2, "MATRIX_EMPTY")
    header = rows[0]
    need(header and len(set(header)) == len(header), "MATRIX_HEADER")
    need(len(header) <= 200, "MATRIX_TOO_MANY_COLUMNS")
    start = 0
    if header[0].lower() in {"date", "time", "timestamp"}:
        start = 1
        need(len(header) >= 3, "MATRIX_NEEDS_TWO_STRATEGIES")
    names = header[start:]
    data = []
    for line, row in enumerate(rows[1:], 2):
        if not row:
            continue
        need(len(row) == len(header), f"MATRIX_ROW_WIDTH:{line}")
        try:
            values = [float(x) for x in row[start:]]
        except ValueError as error:
            raise PBOError(f"MATRIX_NUMERIC:{line}") from error
        need(all(math.isfinite(x) for x in values), f"MATRIX_NONFINITE:{line}")
        data.append(values)
    matrix = np.asarray(data, dtype=float)
    need(matrix.ndim == 2 and matrix.shape[1] >= 2, "MATRIX_NEEDS_TWO_STRATEGIES")
    need(np.all(np.isfinite(matrix)), "MATRIX_NONFINITE")
    return names, matrix


def _block_stats(matrix, blocks):
    t, n = matrix.shape
    need(t % blocks == 0, "MATRIX_NOT_DIVISIBLE_BY_BLOCKS")
    size = t // blocks
    sums = np.zeros((blocks, n))
    squares = np.zeros((blocks, n))
    for b in range(blocks):
        block = matrix[b * size:(b + 1) * size]
        sums[b] = block.sum(axis=0)
        squares[b] = (block ** 2).sum(axis=0)
    return sums, squares, size


def _sharpe(sums, squares, count):
    mean = sums / count
    variance = (squares - sums * sums / count) / (count - 1)
    sd = np.sqrt(np.maximum(variance, 0))
    return np.divide(mean, sd, out=np.zeros_like(mean), where=sd > 1e-12)


def select_blocks(periods, *, minimum_block=2, minimum_splits=200, maximum_blocks=12,
                  allow_truncate=False):
    """The largest even block count that keeps a usable split count.

    A CSCV with 6 blocks and 20 splits cannot separate a PBO of 0.4 from 0.5.
    The campaign asks for at least 200 splits; the largest even block count in
    ``4..maximum_blocks`` that divides the period count and keeps at least
    ``minimum_block`` rows per block is used. A matrix too short for 200 splits
    reports ``NOT_COMPUTED``; the caller must not confirm from it.
    """
    need(isinstance(periods, int) and periods >= 4, "MATRIX_TOO_SHORT")
    need(type(minimum_block) is int and minimum_block >= 2, "MINIMUM_BLOCK")
    need(type(minimum_splits) is int and minimum_splits >= 1, "MINIMUM_SPLITS")
    need(isinstance(maximum_blocks, int) and maximum_blocks >= 4 and maximum_blocks % 2 == 0,
         "BLOCKS_EVEN_MIN_4")
    best = None
    for blocks in range(maximum_blocks, 3, -2):
        usable = periods - (periods % blocks) if allow_truncate else periods
        if usable % blocks:
            continue
        size = usable // blocks
        if size < minimum_block:
            continue
        splits = math.comb(blocks, blocks // 2)
        if best is None or splits > best["splits"]:
            best = {"blocks": blocks, "splits": splits, "block_size": size,
                    "usable_periods": usable, "minimum_splits": minimum_splits}
    if best is None:
        return {"status": "NOT_COMPUTED", "reason": "NO_USABLE_BLOCK_COUNT",
                "minimum_splits": minimum_splits}
    if best["splits"] < minimum_splits:
        return {"status": "NOT_COMPUTED", "reason": "TOO_FEW_SPLITS", **best}
    return {"status": "OK", **best}


def null_rank_rate(strategies):
    """Expected overfit fraction under exchangeable continuous ranks.

    The implementation counts ``logit(rank / (n + 1)) <= 0``. That includes the
    centre rank, so an odd family has an exchangeable-null rate above one half:
    five strategies count ranks 1, 2 and 3 of 5. This is a property of the
    declared convention, not a defect in a strategy.
    """
    need(type(strategies) is int and strategies >= 2, "MATRIX_NEEDS_TWO_STRATEGIES")
    return math.floor((strategies + 1) / 2) / strategies


def compute(matrix, blocks=None):
    """Deterministic CSCV. Every split is evaluated; no random seed.

    ``blocks=None`` selects the largest even block count that supports at least
    200 splits. An explicit count keeps the historical behaviour, so a stored
    result can be reproduced byte for byte.
    """
    matrix = np.asarray(matrix, dtype=float)
    need(matrix.ndim == 2 and matrix.shape[1] >= 2, "MATRIX_SHAPE")
    need(np.all(np.isfinite(matrix)), "MATRIX_NONFINITE")
    t, n = matrix.shape
    selected = None
    if blocks is None:
        selected = select_blocks(t)
        need(selected["status"] == "OK", f"PBO_SPLITS:{selected.get('reason')}")
        blocks = selected["blocks"]
    need(isinstance(blocks, int) and blocks >= 4 and blocks % 2 == 0, "BLOCKS_EVEN_MIN_4")
    need(t >= 2 * blocks, "MATRIX_TOO_SHORT")
    need(n >= 2 and np.unique(matrix, axis=1).shape[1] == n, "DEGENERATE_MATRIX: need distinct configurations")
    column_sd = np.std(matrix, axis=0, ddof=1)
    need(np.all(column_sd > 1e-12), "DEGENERATE_MATRIX: zero-variance column")
    combinations = math.comb(blocks, blocks // 2)
    need(combinations <= 20000, "TOO_MANY_SPLITS: use fewer blocks")
    sums, squares, size = _block_stats(matrix, blocks)
    indices = np.arange(blocks)
    records = []
    tie_counts = 0
    near_tie_counts = 0
    for chosen in itertools.combinations(range(blocks), blocks // 2):
        is_idx = np.asarray(chosen)
        oos_idx = np.setdiff1d(indices, is_idx)
        is_sums, is_squares = sums[is_idx].sum(axis=0), squares[is_idx].sum(axis=0)
        oos_sums, oos_squares = sums[oos_idx].sum(axis=0), squares[oos_idx].sum(axis=0)
        is_sharpe = _sharpe(is_sums, is_squares, len(is_idx) * size)
        oos_sharpe = _sharpe(oos_sums, oos_squares, len(oos_idx) * size)
        best = int(np.argmax(is_sharpe))
        rank = int(np.sum(oos_sharpe <= oos_sharpe[best]))
        ties = int(np.sum(oos_sharpe == oos_sharpe[best])) - 1
        near = int(np.sum(np.isclose(oos_sharpe, oos_sharpe[best], rtol=1e-9,
                                     atol=1e-12))) - 1
        tie_counts += max(0, ties)
        near_tie_counts += max(0, near)
        omega = rank / (n + 1)
        lam = math.log(omega / (1 - omega))
        records.append({"is_sharpe": float(is_sharpe[best]), "oos_sharpe": float(oos_sharpe[best]),
                        "rank": rank, "ties": max(0, ties), "omega": omega, "lambda": lam})
    lambdas = np.asarray([r["lambda"] for r in records])
    is_values = np.asarray([r["is_sharpe"] for r in records])
    oos_values = np.asarray([r["oos_sharpe"] for r in records])
    slope = float(np.polyfit(is_values, oos_values, 1)[0]) if np.ptp(is_values) > 0 else None
    pbo = float(np.mean(lambdas <= 0))
    # The splits reuse the same return rows. This dispersion describes how the
    # split set moves the statistic; it is not a binomial standard error and
    # not a confidence bound for PBO. Independent panels are required for that.
    split_se = math.sqrt(pbo * (1.0 - pbo) / len(records)) if records else None
    pbo_upper = (min(1.0, pbo + 1.6448536269514722 * split_se)
                 if split_se is not None else None)
    return {
        "schema": "TEMPER_PBO_V002",
        "status": "COMPUTED",
        "periods": int(t),
        "strategies": int(n),
        "blocks": blocks,
        "splits": len(records),
        "split_se": split_se,
        "pbo": pbo,
        "pbo_upper": pbo_upper,
        "pbo_upper_interpretation":
            "DESCRIPTIVE_SPLIT_DISPERSION_NOT_A_CONFIDENCE_BOUND",
        "split_uncertainty": {
            "basis": "DEPENDENT_SPLIT_REUSE",
            "independent_splits": False,
            "independent_panels_required": True,
            "split_se": split_se,
            "note": "The combinatorial splits reuse the same return rows. "
                    "A binomial standard error over splits overstates precision."},
        "rank_convention": "OMEGA=RANK/(N+1); COUNT LAMBDA<=0; CENTRE RANK INCLUDED",
        "null_rank_reference": {
            "strategies": int(n), "exchangeable_continuous_expected_pbo": null_rank_rate(int(n)),
            "note": "Expected value under exchangeable continuous ranks. An odd "
                    "family counts the centre rank, so the null rate is not 0.5."},
        "ties_in_selected_rank": tie_counts,
        "near_ties_in_selected_rank": near_tie_counts,
        "prob_loss": float(np.mean(oos_values < 0)),
        "lambda_mean": float(np.mean(lambdas)),
        "lambda_sd": float(np.std(lambdas, ddof=1)) if len(lambdas) > 1 else None,
        "is_oos_slope": slope,
        "selected_is_mean": float(np.mean(is_values)),
        "selected_oos_mean": float(np.mean(oos_values)),
        "note": "PBO is a selection diagnostic. It does not prove or disprove an edge. "
                "Its split dispersion is dependent and is not a confidence bound.",
        "authorises": [],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--returns", required=True)
    parser.add_argument("--blocks", type=int, default=12)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    try:
        names, matrix = read_matrix(args.returns)
        result = compute(matrix, args.blocks)
        result["strategies_names"] = names
        if args.json_out:
            path = Path(args.json_out)
            need(not path.exists(), "OUTPUT_EXISTS")
            write_once(path, (json.dumps(result, indent=2, allow_nan=False) + "\n").encode("utf-8"))
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({"status": "REFUSED", "reason": str(error), "authorises": []}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

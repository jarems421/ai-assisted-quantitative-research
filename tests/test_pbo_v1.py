"""Synthetic CSCV tests. No market data or strategy selection."""
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from src.research.temper_v1 import pbo as P


class PBOTests(unittest.TestCase):
    def test_noise_is_near_one_half_and_deterministic(self):
        rng = np.random.default_rng(7)
        matrix = rng.normal(0, 0.01, (240, 20))
        first = P.compute(matrix, 12)
        second = P.compute(matrix, 12)
        self.assertEqual(first, second)
        self.assertGreater(first["pbo"], 0.2)
        self.assertLess(first["pbo"], 0.8)
        self.assertEqual(first["splits"], 924)
        self.assertEqual(first["authorises"], [])

    def test_real_edge_reduces_pbo(self):
        rng = np.random.default_rng(11)
        matrix = rng.normal(0, 0.01, (240, 20))
        matrix[:, 0] += 0.004
        result = P.compute(matrix, 12)
        self.assertLess(result["pbo"], 0.2)
        self.assertGreater(result["selected_oos_mean"], 0)

    def test_shape_and_block_refusals(self):
        with self.assertRaisesRegex(P.PBOError, "BLOCKS_EVEN_MIN_4"):
            P.compute(np.zeros((40, 3)), 5)
        with self.assertRaisesRegex(P.PBOError, "MATRIX_TOO_SHORT"):
            P.compute(np.zeros((20, 3)), 12)
        with self.assertRaisesRegex(P.PBOError, "MATRIX_NOT_DIVISIBLE"):
            P.compute(np.arange(150, dtype=float).reshape(50, 3), 12)

    def test_matches_an_independent_split_by_split_reference(self):
        import itertools
        rng = np.random.default_rng(3)
        matrix = rng.normal(0, 0.01, (120, 7))
        got = P.compute(matrix, 6)
        blocks, size = 6, 20
        lambdas = []
        for chosen in itertools.combinations(range(blocks), 3):
            other = [b for b in range(blocks) if b not in chosen]
            is_data = np.concatenate([matrix[b * size:(b + 1) * size] for b in chosen])
            oos_data = np.concatenate([matrix[b * size:(b + 1) * size] for b in other])

            def sharpe(data):
                mean = data.mean(axis=0)
                sd = data.std(axis=0, ddof=1)
                return np.divide(mean, sd, out=np.zeros_like(mean), where=sd > 1e-12)

            is_s, oos_s = sharpe(is_data), sharpe(oos_data)
            best = int(np.argmax(is_s))
            omega = int(np.sum(oos_s <= oos_s[best])) / (matrix.shape[1] + 1)
            lambdas.append(math.log(omega / (1 - omega)))
        self.assertAlmostEqual(got["pbo"], float(np.mean(np.asarray(lambdas) <= 0)))

    def test_degenerate_matrices_are_refused(self):
        with self.assertRaisesRegex(P.PBOError, "DEGENERATE_MATRIX"):
            P.compute(np.zeros((40, 3)), 4)
        with self.assertRaisesRegex(P.PBOError, "DEGENERATE_MATRIX"):
            P.compute(np.full((40, 3), 0.01), 4)
        duplicate = np.tile(np.arange(40, dtype=float)[:, None], (1, 3))
        with self.assertRaisesRegex(P.PBOError, "DEGENERATE_MATRIX"):
            P.compute(duplicate, 4)

    def test_csv_matrix(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "returns.csv"
            path.write_text("date,a,b\n2020-01-01,0.01,0.0\n2020-01-02,0.02,0.01\n", encoding="utf-8")
            names, matrix = P.read_matrix(path)
            self.assertEqual(names, ["a", "b"])
            self.assertEqual(matrix.shape, (2, 2))


if __name__ == "__main__":
    unittest.main()

"""Check dense and duplicate CSC encodings of the same SeDuMi SDP through the CLI."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import loadmat, savemat
from scipy.sparse import csc_matrix, issparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", type=Path)
    solver = parser.parse_args().solver.resolve()
    checker = Path(__file__).with_name("dimacs_check.py")
    # Fix the two diagonal entries of a 2x2 PSD matrix at 3 and 4.
    # Its objective 2*X11 + X22 is then exactly 10 at every feasible point.
    a = csc_matrix([[1., 0., 0., 0.], [0., 0., 0., 1.]])
    b = np.array([[3.], [4.]])
    c = np.array([[2.], [0.], [0.], [1.]])
    # Nonadjacent duplicates in a column, and several entries in the same
    # column of a row vector (including cancellation at a zero coefficient).
    b_split = csc_matrix(([1., 4., 2.], [0, 1, 0], [0, 3]), shape=(2, 1))
    c_split = csc_matrix(([3., -1., 5., -5., 1.], [0]*5, [0, 2, 4, 4, 5]), shape=(1, 4))
    large = float(2**55)
    hard_b = csc_matrix(([large, 4., 3., -large], [0, 1, 0, 0], [0, 4]), shape=(2, 1))
    hard_c = csc_matrix(([large, 2., -large, 1.], [0, 0, 0, 3], [0, 4]), shape=(4, 1))
    hard_a = csc_matrix(([large, 1., -large, 1.], [0, 0, 0, 1], [0, 3, 3, 3, 4]), shape=(2, 4))
    cases = [
        ("dense", a, b, c), ("canonical", a, csc_matrix(b), csc_matrix(c)),
        ("duplicate_b", a, b_split, c), ("duplicate_c", a, b, c_split),
        ("both", a, b_split, c_split), ("cancellation", hard_a, hard_b, hard_c),
    ]
    with tempfile.TemporaryDirectory() as work:
        for name, matrix, rhs, objective in cases:
            prefix = Path(work) / name
            problem = prefix.with_suffix(".mat")
            savemat(problem, {"A": matrix, "b": rhs, "c": objective, "K": {"s": [[2.]]}})
            actual = loadmat(problem)
            for key, expected in (("A", matrix), ("b", rhs), ("c", objective)):
                if issparse(expected):
                    assert actual[key].nnz == expected.nnz, f"{name}: fixture coalesced {key}"
            result = subprocess.run([str(solver), str(problem), "-tol", "1e-8", "-threads", "1",
                                     "-x", str(prefix.with_suffix(".X")),
                                     "-y", str(prefix.with_suffix(".y"))],
                                    capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(f"{name}: solver exit {result.returncode}\n{result.stdout}\n{result.stderr}")
            checked = prefix.with_suffix(".json")
            subprocess.run([sys.executable, str(checker), str(problem), "--brisk",
                            str(prefix), "--out", str(checked)], check=True, stdout=subprocess.DEVNULL)
            data = json.loads(checked.read_text())
            assert data["valid"] and data["max_abs_dimacs"] <= 1e-7, (name, data["dimacs"])
            assert abs(data["CX"] - 10.) <= 1e-7, (name, data["CX"])
            print(f"{name}: objective {data['CX']:.10g}, DIMACS {data['max_abs_dimacs']:.3g}")


if __name__ == "__main__":
    main()

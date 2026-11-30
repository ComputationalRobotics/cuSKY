"""Run numerical and CLI regressions against a prepared cuSKY build."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import dimacs_check as dc
from test_presolve_certificates import check_presolve_certificates

ROOT = Path(__file__).resolve().parents[1]
BINARY = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "bin/cusky"
FIXTURES = ROOT / "tools/fixtures/direct"
TOL = 1e-4


def run(problem, *options, **environment):
    return subprocess.run(
        [BINARY, problem, "-threads", "2", "-v", *options],
        capture_output=True, text=True, timeout=60,
        env={**os.environ, "OPENBLAS_NUM_THREADS": "1", **environment},
    )


def main(work):
    check_presolve_certificates(BINARY, work)
    # Infeasible examples need either a certificate or an honest failure to
    # meet tolerance. The independent checker evaluates the actual exports.
    for problem in sorted(FIXTURES.iterdir()):
        name = problem.stem
        prefix = str(work / name)
        options = ["-tol", "1e-14"] if name == "psd" else []
        res = run(problem, "-x", prefix+".X", "-y", prefix+".y", "-z", prefix+".Z", *options)
        allowed = {"unbounded": {12}, "equalities": {10, 11, 14},
                   "free": {10, 12, 14}, "checker_cancel": {10, 12, 14}}
        assert res.returncode in allowed.get(name, {0}), (name, res.returncode, res.stdout[-1200:])
        model = dc.read_problem(str(problem))
        X, y = dc.read_brisk(prefix, model)
        verdict = dc.check(model, X, y)
        error = verdict["max_abs_dimacs"]
        if res.returncode == 0:
            assert error <= (1e-14 if name == "psd" else TOL), (name, error)
        if name in {"free", "checker_cancel", "equalities"}:
            assert error > TOL, (name, error)
        if name in {"objective", "permuted"}:
            assert verdict["CX"] == 1 and "primal <C,X> = 1.0000000000e+00" in res.stdout
        if name == "native_export":
            assert dc.read_brisk_blocks(prefix+".Z", model.blocks)[0][6] == 1
        if name == "mat_export":
            assert np.loadtxt(prefix+".Z")[3] == 1
    for n in (2, 129, 300, 401):
        diagonal = work / f"positive-{n}.dat-s"
        entries = "".join(f"0 1 {i} {i} -1\n" for i in range(1, n+1))
        diagonal.write_text(f"0\n1\n{n}\n" + entries)
        res = run(diagonal, "-tol", "1e-14")
        assert res.returncode == 0, (n, res.stdout[-1000:])
    problem = ROOT / "brisk/examples/theta3.dat-s"
    for flag in ("-mfipm", "-mftry", "-fom", "-bm", "-lralm", "-crossover", "-conesolver", "-dual"):
        assert run(problem, flag, "1", CUSKY_DIRECT_ONLY="0").returncode == 17, flag
    assert run(problem, "-prec", "dd", CUSKY_DIRECT_ONLY="0").returncode == 17
    assert run(problem, CUSKY_ZNATIVE=str(work/"missing"/"native.Z")).returncode == 16
    timed = run(problem, "-timelimit", "0.001")
    assert timed.returncode == 15 and "time limit reached" in timed.stdout + timed.stderr
    overflow = work / "overflow.dat-s"
    overflow.write_text("1\n1\n1\n1\n1 1 1 1 1e308\n1 1 1 1 1e308\n")
    refusal = run(overflow)
    assert refusal.returncode != 0 and "finite binary64 range" in refusal.stderr
    print("Direct-IPM numerical, export, deadline and route regressions passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        main(Path(folder))

"""Check feasible sets in the exported model, before any IPM stopping test."""
from pathlib import Path
import os
import subprocess


def check_presolve_certificates(binary: Path, work: Path):
    source, reduced = work / "input.dat-s", work / "reduced.dat-s"

    def export(text, *args, free_rows=None):
        source.write_text(text)
        reduced.unlink(missing_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith("BRISK_")}
        env.update(BRISK_WRITE_CONV=str(reduced), OPENBLAS_NUM_THREADS="1")
        if free_rows is not None:
            env["BRISK_DEPROWS"] = free_rows
        subprocess.run([binary, source, "-threads", "1", *args], env=env,
                       capture_output=True, text=True, check=True, timeout=30)
        lines = [line for line in reduced.read_text().splitlines() if not line.startswith('"')]
        n = int(lines[0])
        blocks = tuple(map(int, lines[2].split()))
        b = tuple(map(float, lines[3].split()))
        matrices = [{} for _ in range(n + 1)]
        for line in lines[4:]:
            row, block, i, j, value = line.split()
            matrices[int(row)][int(block), int(i), int(j)] = float(value)
        return blocks, b, matrices

    x, y = (1, 1, 1), (1, 2, 2)
    for delta in (2.0**-40, 2.0**-52):
        value = 1 + delta
        model = (f"2\n1\n-2\n1 1\n0 1 2 2 1\n1 1 1 1 1\n1 1 2 2 1\n"
                 f"2 1 1 1 1\n2 1 2 2 {value!r}\n")
        # Subtracting the two preserved equations forces x2 = 0.
        blocks, b, rows = export(model)
        assert (blocks, b, rows) == ((-2,), (1, 1), [{y: 1}, {x: 1, y: 1}, {x: 1, y: value}])

    # Three distinct patterns exercise the Gram candidate path, independently
    # of the fast proportional-row hash. Only the exact augmented relation
    # (row 3 = row 1 + row 2, including its RHS) can be removed.
    def combination(c, rhs):
        return export(f"3\n1\n-3\n1 1 {rhs!r}\n0 1 3 3 1\n"
                      "1 1 1 1 1\n1 1 3 3 1\n2 1 2 2 1\n2 1 3 3 1\n"
                      f"3 1 1 1 1\n3 1 2 2 1\n3 1 3 3 {c!r}\n")
    assert len(combination(2, 2)[1]) == 2
    assert len(combination(2 + 2.0**-40, 2)[1]) == 3
    assert len(combination(2, 2 + 2.0**-40)[1]) == 3

    # All 2x2 minors matter. A positive determinant forces the whole PSD
    # block to zero; a negative determinant does not expose such a face.
    def face(value):
        return (f"2\n2\n2 -1\n0 1\n0 2 1 1 -1\n1 1 1 1 1\n1 1 1 2 1\n"
                f"1 1 2 2 {value!r}\n2 1 1 1 1\n2 1 2 2 2\n2 2 1 1 1\n")
    for delta in (2.0**-40, 2.0**-52):
        for flags in ((), ("-deprows", "0")):
            blocks, b, rows = export(face(1 + delta), *flags)
            assert (blocks, b, rows) == ((-1,), (1,), [{x: -1}, {x: 1}])
        blocks, b, rows = export(face(1 - delta))
        assert blocks == (2, -1) and b == (0, 1) and rows[1][1, 2, 2] == 1 - delta
    assert export(face(1))[0] == (1, -1)  # genuinely rank one

    # A larger support uses the eigen fallback. A tiny positive eigenvalue
    # cannot justify replacing the original positive definite block by a ray.
    model3 = ("2\n2\n3 -1\n0 1\n0 2 1 1 -1\n1 1 1 1 1\n1 1 1 2 1\n"
              f"1 1 2 2 {1 + 2.0**-40!r}\n1 1 3 3 1\n"
              "2 1 1 1 1\n2 1 2 2 2\n2 1 3 3 1\n2 2 1 1 1\n")
    blocks, b, rows = export(model3, "-chordal", "0")
    assert (blocks == (3, -1) and b == (0, 1)) or (blocks == (-1,) and b == (1,))

    # The split pair is eliminated separately, leaving x = 1 and 2x = b2.
    def split(b2, setting):
        model = (f"3\n1\n-3\n1 {b2!r} 0\n0 1 1 1 -1\n1 1 1 1 1\n"
                 "2 1 1 1 2\n3 1 2 2 1\n3 1 3 3 -1\n")
        return export(model, "-deprows", "0", "-freeelim", "1", "-nofr", "-tracebound", "0",
                      free_rows=setting)

    for setting in (None, "0", "1"):
        for b2 in (1, 2 + 2.0**-50):
            blocks, b, rows = split(b2, setting)
            assert (blocks, b, rows) == ((-1,), (1, b2), [{x: -1}, {x: 1}, {x: 2}])
    assert len(split(2, "0")[1]) == 2
    assert split(2, "1") == ((-1,), (1,), [{x: -1}, {x: 1}])

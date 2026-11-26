"""Verify the original input and each exported solution for one completed timing pair."""
import json
import os
from pathlib import Path
import sys
import subprocess

root = Path(__file__).resolve().parents[2]
scratch = Path(os.environ["PLATO75_PAIRED_DIR"])
index = int(os.environ["SLURM_ARRAY_TASK_ID"])
name, view = json.loads((scratch / "queue.json").read_text())[index]
case = next(c for c in json.loads((root / "results/plato75/manifest.json").read_text()) if c["file"] == name)
pair = scratch / "pairs" / f"{name}-{view}"
# Use only a complete attempt. Multiple complete attempts must be reconciled explicitly.
complete, = pair.glob("*/complete.json")
data = complete.parent
checked = data / "checks"
checked.mkdir(exist_ok=True)
records = json.loads(complete.read_text())
os.environ.update(OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4", MKL_NUM_THREADS="4")
for row in records:
    cfg, rep = row["config"], row["repeat"]
    if row["solution_dir"] is None:
        continue
    d = data / row["solution_dir"]
    log = data / cfg / rep / f"{name}.log"
    out = checked / f"{cfg}-{rep}.json"
    if out.exists():
        obj = json.loads(out.read_text())
        assert obj["problem_sha256"] == case["input_sha256"]
        continue
    temp = checked / (out.stem + ".tmp")
    if row["solver"] == "cusky":
        opts = ["--brisk", str(d / name)]
        exists = all((d / (name + ext)).is_file() for ext in [".X", ".y"])
    else:
        solutions = list(d.glob("*.out.mat"))
        assert len(solutions) <= 1
        exists = bool(solutions)
        if exists:
            opts = ["--culorads", str(solutions[0]), "--culorads-log", str(log)]
    if exists:
        cmd = [sys.executable, str(root / "tools/dimacs_check.py"), case["input"], *opts, "--out", str(temp)]
        with (checked / (out.stem + ".log")).open("w") as stream:
            subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, check=True)
        obj = json.loads(temp.read_text())
        assert obj["problem_sha256"] == row["input_sha256"] == case["input_sha256"]
    else:
        failed = row["exit"] != 0 or row["time_limit_hit"]
        failed |= row["solver"] == "culorads" and row["status"] != "Problem Solved"
        if not failed:
            raise RuntimeError(f"No saved solution for successful run {cfg}/{rep} in {data}")
        obj = dict(valid=False, reason="solver returned no solution file", problem_sha256=case["input_sha256"])
        temp.write_text(json.dumps(obj, indent=1))
    temp.replace(out)
(data / "checked").touch()

"""Run each tolerance pair sequentially on the same H200 and host cores."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bench/plato75"))
from parse_runs import parse_run

CASES = json.loads((ROOT / "results/plato75/manifest.json").read_text())
VIEWS = [("S8", "L5", "1e-8", None), ("S4", "L4", "1e-4", "1e-4"),
         ("S6", "L6", "1e-6", "1e-6"), ("S8D", "L8", "1e-8", "1e-8")]
CUDA_ENV = ("CUSKY_DIRECT_ONLY=1 CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 "
            "CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 "
            "CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000")
cores = set(map(int, os.environ["CORES"].split(",")))
assert len(cores) == 12
os.sched_setaffinity(0, cores)
cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
           if line.startswith("model name"))
gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,uuid,driver_version",
                               "--format=csv,noheader"], text=True).strip()
assert "H200" in gpu and "\n" not in gpu, gpu
output = Path(os.environ["PLATO75_PAIRED_DIR"])
job = os.environ["SLURM_JOB_ID"]
host = os.uname().nodename
pilot = sys.argv[1:] == ["pilot"]
if pilot:
    selection = [(case, 1) for name in ("G48mc", "prob_2_4_1", "theta12")
                 for case in CASES if case["file"] == name]
    data_dir = output / "pilot" / job
else:
    i = int(os.environ["SLURM_ARRAY_TASK_ID"])
    # Queue the historically longest pairs first; each array element owns one pair.
    queue = json.loads((output / "queue.json").read_text())
    name, view = queue[i]
    selection = [(next(c for c in CASES if c["file"] == name), view)]
    attempt = os.environ.get("SLURM_RESTART_COUNT", "0")
    data_dir = output / "pairs" / f"{name}-{view}" / f"{job}-{attempt}"

data_dir.mkdir(parents=True, exist_ok=False)
runner = str(data_dir / "run_one.sh")
shutil.copyfile(ROOT / "bench/plato75/run_one.sh", runner)
def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

binary_hash = digest(os.environ["PLATO75_CUSKY_BIN"])
platform = dict(job=job, cpu=cpu, gpu=gpu, node=host, cores=sorted(cores), binary_sha256=binary_hash,
                culorads_version=(Path(os.environ["CULORADS_PKG"]) / "VERSION").read_text().strip())
(data_dir / "platform.json").write_text(json.dumps(platform, indent=2))
if not pilot:
    expected = json.loads((output / "platform.json").read_text())
    assert cpu == expected["cpu"] and binary_hash == expected["binary_sha256"], platform

def run(case, cfg, spec, rep, solution):
    out = data_dir / cfg / rep
    subprocess.run(["bash", runner, spec, case["file"], case["input"], str(out),
                    str(solution) if solution else "-"], check=True)
    row = parse_run(cfg, rep, case["file"], str(out / case["file"]))
    if row["exit"] in (126, 127) or row["solver_time_s"] is None and row["wall_s"] < 4 and row["exit"] != 0:
        raise RuntimeError(f"Launch failed: {out}, {row['exit']}")
    if row["wall_s"] >= float(os.environ["WALL_LIMIT_S"]) - 1 and row["exit"] != 0:
        row["time_limit_hit"] = True
    return row

tiny = dict(file="tiny", input=str(Path(os.environ["CULORADS_PKG"]) / "examples/tiny.dat-s"))
for cfg, spec in (("warm-s", f"W|cusky|warm|{CUDA_ENV}|-mixed 0"),
                  ("warm-l", "W|culorads|warm||")):
    warm = run(tiny, cfg, spec, "warm", data_dir / cfg / "out")
    assert warm["exit"] == 0 and warm["solver_time_s"] is not None, (cfg, warm)

records = []
for case, view in selection:
    name = case["file"]
    assert digest(case["input"]) == case["input_sha256"], name
    s, l, st, lt = VIEWS[view]
    specs = {s: f"{s}|cusky|{st}|{CUDA_ENV}|-mixed 0 -tol {st}",
             l: f"{l}|culorads|{lt or 'default'}||" + (f"--phase2Tol {lt}" if lt else "")}
    order = [s, l] if (CASES.index(case) + view) % 2 == 0 else [l, s]
    first = {}
    for k in range(1, 4):
        for cfg in order:
            if k > 1 and (first[cfg] >= 60 or pilot):
                continue
            solution = data_dir / cfg / ("r" + str(k)) / "solutions" / name
            save = k == 1 or cfg == l
            row = run(case, cfg, specs[cfg], f"r{k}", solution if save else None)
            row["solution_dir"] = str(solution.relative_to(data_dir)) if save else None
            row["input_sha256"] = case["input_sha256"]
            records.append(row)
            if k == 1:
                first[cfg] = row["inner_wall_s"]
            print(name, cfg, k, row["exit"], row["inner_wall_s"], flush=True)
(data_dir / "complete.json").write_text(json.dumps(records, indent=1))

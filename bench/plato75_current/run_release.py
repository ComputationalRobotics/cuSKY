"""Reproduce one shard of the H200 Direct-IPM release comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bench/plato75"))
from parse_runs import parse_run

TOL = {"S4": "1e-4", "S6": "1e-6", "S8D": "1e-8"}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def store(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, allow_nan=False))
    temp.replace(path)


def shard(index):
    before = json.loads((ROOT / "results/plato75_refresh/runs_parsed.json").read_text())
    groups, loads = [[] for _ in range(32)], [0.0] * 32
    for r in sorted((r for r in before if r["repeat"] == "r1"), key=lambda r: -r["wall_s"]):
        group = loads.index(min(loads))
        groups[group].append((r["instance"], r["config"]))
        loads[group] += r["wall_s"] * (1 if r["wall_s"] >= 60 else 3)
    return groups[index]


def hardware():
    cpu = next(line.partition(":")[2].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,uuid", "--format=csv,noheader"], text=True).strip()
    cores = sorted(os.sched_getaffinity(0))
    if "9374F" not in cpu or "H200" not in gpu or "\n" in gpu or len(cores) != 12:
        raise RuntimeError(f"Expected one H200 and 12 EPYC 9374F cores, got {gpu}, {cpu}, {cores}")
    return cpu, gpu, ",".join(map(str, cores))


def measure(args, case, problem, cfg, directory, identity):
    cpu, gpu, cores = hardware()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CUSKY_", "BRISK_"))}
    env.update(NT="12", SOLVER_LIMIT_S="3600", WALL_LIMIT_S="4500", CORES=cores, PLATO75_CUSKY_BIN=str(args.binary.resolve()))
    cmd = ["bash", ROOT / "bench/plato75/run_one.sh"]
    subprocess.run(cmd + ["W|cusky|warm||", "tiny", args.warmup, directory/"warm", directory/"warm/sol"], env=env, check=True)
    rows, name, tol = [], case["file"], TOL[cfg]
    for i in (1, 2, 3):
        if i > 1 and rows[0]["inner_wall_s"] >= 60:
            break
        rep = directory/f"r{i}"
        flags = "" if cfg == "S4" else "-tol "+tol
        subprocess.run(cmd + [f"{cfg}|cusky|{tol}||{flags}", name, problem, rep,
                              rep/"solutions" if i == 1 else "-"], env=env, check=True)
        row = parse_run(cfg, f"r{i}", name, str(rep/name))
        if row["exit"] in (126, 127) or not row["status"]:
            raise RuntimeError(f"Missing solver result for {name}, {tol}, repetition {i}")
        row.update(cores=cores, input_sha256=case["input_sha256"])
        rows.append(row)
    store(directory/"timed.json", dict(name=name, tol=tol, binary=identity, gpu=gpu, cpu=cpu, runs=rows))


def verify(problem, prefix, output, log, identity):
    if not all(Path(str(prefix)+ext).exists() for ext in (".X", ".y")):
        store(output, dict(valid=False, reason="solution missing", problem_sha256=identity))
        return
    with log.open("w") as handle:
        subprocess.run([sys.executable, ROOT/"tools/dimacs_check.py", problem, "--brisk", prefix, "--out", output],
                       stdout=handle, stderr=subprocess.STDOUT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("solve", "check"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--index", type=int, choices=range(32), default=int(os.getenv("SLURM_ARRAY_TASK_ID", "0")))
    parser.add_argument("--binary", type=Path, default=ROOT/"bin/cusky")
    parser.add_argument("--warmup", type=Path, help="tiny.dat-s distributed with cuLoRADS 1.1.0")
    parser.add_argument("--previous", type=Path, help="previous raw solution tree, <instance>/<tol>/r1/solutions")
    parser.add_argument("--inputs", type=Path, help="override manifest input directory, preserving basenames")
    args = parser.parse_args()
    if (args.mode == "solve" and args.warmup is None) or (args.mode == "check" and args.previous is None):
        parser.error("solve needs --warmup and check needs --previous")
    identity = digest(args.binary)
    cases = {r["file"]: r for r in json.loads((ROOT/"results/plato75/manifest.json").read_text())}
    for name, cfg in shard(args.index):
        case, tol = cases[name], TOL[cfg]
        path = Path(case["input"])
        if args.inputs is not None:
            path = args.inputs/path.name
        if digest(path) != case["input_sha256"]:
            raise ValueError(f"Input checksum mismatch for {name}")
        directory = args.output/name/tol
        directory.mkdir(parents=True, exist_ok=True)
        if args.mode == "solve":
            record = directory/"timed.json"
            if record.exists():
                saved = json.loads(record.read_text())
                if (saved["name"], saved["tol"], saved["binary"]) != (name, tol, identity):
                    raise ValueError(f"Output already contains a different measurement in {directory}")
                continue
            measure(args, case, path, cfg, directory, identity)
        else:
            if json.loads((directory/"timed.json").read_text())["binary"] != identity:
                raise ValueError(f"Binary checksum mismatch for {name}")
            verify(path, directory/"r1/solutions"/name, directory/"checker.json", directory/"check.log", case["input_sha256"])
            previous_prefix = args.previous/name/tol/"r1/solutions"/name
            verify(path, previous_prefix, directory/"previous-checker.json",
                   directory/"previous-check.log", case["input_sha256"])
            hashes = {"instance": name, "tolerance": tol}
            for suffix in ("X", "y"):
                for label, prefix in (("previous", previous_prefix), ("release", directory/"r1/solutions"/name)):
                    saved = Path(str(prefix)+"."+suffix)
                    hashes[f"{label}_{suffix}_sha256"] = digest(saved) if saved.exists() else None
            store(directory/"solution-hashes.json", hashes)


if __name__ == "__main__":
    main()

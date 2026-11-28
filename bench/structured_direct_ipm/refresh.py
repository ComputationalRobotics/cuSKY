"""Rerun the website's PLATO-only structured A/B experiment on the current binary."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bench/plato75_current"))
from brisk_pair import CUSKY_OPTIONS, CUSKY_SHA256, campaign_lock, sha

STORE = Path(os.environ["STRUCT75_DIR"])
BIN = ROOT / "bin/cusky-website"
MAN = {c["file"]: c for c in json.loads((ROOT / "results/plato75/manifest.json").read_text())}
QUEUE = (ROOT / "bench/structured_direct_ipm/queue_plato.txt").read_text().splitlines()
assert len(set(QUEUE)) == len(QUEUE) == 225


def measure(name, arms, directory):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CUSKY_", "BRISK_"))}
    env.update(PLATO75_CUSKY_BIN=str(BIN), NT="12", WALL_LIMIT_S="4500", SOLVER_LIMIT_S="3600")
    cores = env["CORES"].split(",")
    assert len(set(cores)) == 12 and sha(BIN) == CUSKY_SHA256
    assert "AMD EPYC 9374F" in Path("/proc/cpuinfo").read_text()
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,uuid", "--format=csv,noheader"], text=True).strip()
    assert gpu.startswith("NVIDIA H200, GPU-") and "\n" not in gpu
    physical = [tuple((Path("/sys/devices/system/cpu") / ("cpu" + c) / "topology" / k).read_text()
                      for k in ("core_id", "physical_package_id")) for c in cores]
    assert len(set(physical)) == 12
    # Publish both arms together. A restarted job repeats any unfinished pair in its entirety.
    attempt = Path(tempfile.mkdtemp(dir=directory, prefix="attempt-"))
    input_file = MAN[name]["input"]
    assert sha(input_file) == MAN[name]["input_sha256"]
    repeat = set(arms)
    for i in (1, 2, 3):
        for arm in arms:
            if arm not in repeat:
                continue
            tol = "1e-" + arm[-1]
            options = dict(CUSKY_OPTIONS, CUSKY_STRUCT=str(int(arm.startswith("B"))))
            spec = "|".join((arm, "cusky", tol, " ".join(k + "=" + v for k, v in options.items()), "-mixed 0 -tol " + tol))
            dest = attempt / arm / ("r" + str(i))
            sol = dest / "solution" if i == 1 else "-"
            subprocess.run(["bash", ROOT / "bench/plato75/run_one.sh", spec, name, input_file, dest, sol], env=env, check=True)
            meta = next(line.split() for line in (dest / (name + ".meta")).read_text().splitlines() if line.startswith("start "))
            assert int(meta[meta.index("exit") + 1]) not in (126, 127)
            if i == 1 and float(meta[meta.index("wall") + 1]) >= 60:
                repeat.remove(arm)
    (attempt / "hardware.json").write_text(json.dumps(dict(gpu=gpu, cores=cores, binary=CUSKY_SHA256, input=MAN[name]["input_sha256"])))
    (directory / "complete").symlink_to(attempt.name)


def verify(name, arms, directory):
    for arm in arms:
        base = directory / "complete" / arm
        checked = STORE / "checks" / arm / (name + ".json")
        checked.parent.mkdir(parents=True, exist_ok=True)
        if not checked.exists():
            tmp = checked.with_suffix(".tmp")
            with (base / "checker.log").open("w") as log:
                subprocess.run([sys.executable, ROOT / "tools/dimacs_check.py", MAN[name]["input"],
                                "--brisk", base / "r1/solution" / name, "--out", tmp], stdout=log, stderr=subprocess.STDOUT, check=True)
            result = json.loads(tmp.read_text())
            assert result["valid"] and result["problem_sha256"] == MAN[name]["input_sha256"]
            tmp.replace(checked)
        for rep in sorted(base.glob("r[123]")):
            dest = STORE / "runs" / arm
            if rep.name != "r1":
                dest = dest / rep.name
            dest.mkdir(parents=True, exist_ok=True)
            for suffix in (".log", ".meta", ".time_v"):
                target = dest / (name + suffix)
                if not target.exists():
                    target.symlink_to(rep / target.name)


if __name__ == "__main__":
    operation = sys.argv[1]
    assert operation in ("time", "check")
    shard = int(os.environ["SLURM_ARRAY_TASK_ID"])
    for line in QUEUE[shard::int(os.environ["STRUCT75_SHARDS"])]:
        configs, name, _ = line.split("|")
        arms = configs.split(",")
        directory = STORE / "pairs" / (name + "-" + arms[0][-2:])
        directory.mkdir(parents=True, exist_ok=True)
        with campaign_lock(directory / "lock", blocking=True):
            if operation == "check":
                verify(name, arms, directory)
            elif not (directory / "complete").exists():
                measure(name, arms, directory)
        print(operation, directory.name, flush=True)

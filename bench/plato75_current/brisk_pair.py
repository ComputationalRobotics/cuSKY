"""Time and independently check CPU BRISK / GPU cuSKY pairs on matched host cores."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bench/plato75"))
from parse_runs import parse_cusky

CASES = json.loads((ROOT / "results/plato75/manifest.json").read_text())
TOLERANCES = ("1e-8", "1e-6")
CUSKY_OPTIONS = dict(CUSKY_DIRECT_ONLY="1", CUSKY_GPUASM="1", CUSKY_GPUASM_MINFLOPS="5e10",
                     CUSKY_GPUASM_NOHOST="1", CUSKY_DENSE="1", CUSKY_DENSE_MINN="1024",
                     CUSKY_ZSP="1", CUSKY_GPU_SOFTM="3000", CUSKY_VERBOSE="1")


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def campaign_lock(path, blocking=False):
    # Keep the inode in place. The shared filesystem releases the advisory
    # lock when the process dies, including SIGKILL and node failure.
    with path.open("a+b") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
        else:
            try:
                yield True
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)


def reference_binary(scratch):
    binary = ROOT / "bin/brisk-ref-brisk75paired"
    marker = scratch / "brisk-build.sha256"
    if not marker.exists():
        with campaign_lock(scratch / "reference-build.lock", blocking=True):
            if not marker.exists():
                env = {**os.environ, "BUILD_TAG": "brisk75paired"}
                subprocess.run(["bash", "build.sh", "ref"], cwd=ROOT, env=env, check=True)
                tmp = marker.with_suffix(".tmp")
                tmp.write_text(sha(binary) + "\n")
                tmp.replace(marker)
    assert sha(binary) == marker.read_text().strip()
    return binary


def timed(solver, binary, problem, tol, directory):
    directory.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("CUSKY_")}
    flags = []
    if solver == "cusky":
        flags = ["-mixed", "0"]
        env.update(CUSKY_OPTIONS)
    cmd = ["timeout", "--foreground", "--signal=INT", "--kill-after=300", "4500",
           str(binary), str(problem), "-threads", "12", "-tol", tol, "-timelimit", "3600", "-v",
           *flags, "-x", str(directory / "sol.X"), "-y", str(directory / "sol.y")]
    log = directory / "stdout"
    with log.open("w") as output, (directory / "stderr").open("w") as errors:
        start = time.monotonic()
        run = subprocess.run(cmd, stdout=output, stderr=errors, stdin=subprocess.DEVNULL, env=env)
        wall = time.monotonic() - start
    row = parse_cusky(log.read_text(errors="replace"))
    if not row["status"] and run.returncode == 124:
        row.update(status="TIME LIMIT", time_limit_hit=True)
    if not row["status"] or (row["solver_time_s"] is None and not row["time_limit_hit"]):
        raise RuntimeError(f"No timed solver result in {directory}, exit {run.returncode}")
    return dict(solver=solver, wall_s=wall, exit=run.returncode,
                **{k: row.get(k) for k in ("solver_time_s", "time_limit_hit", "status",
                                            "iterations", "pobj", "dobj", "reported_errors")})


def run_pair(case, tol, pair, index):
    cores = sorted(map(int, os.environ["CORES"].split(",")))
    assert len(set(cores)) == 12
    os.sched_setaffinity(0, cores)
    topo = Path("/sys/devices/system/cpu")
    physical = [tuple((topo / f"cpu{n}" / "topology" / field).read_text().strip()
                      for field in ("physical_package_id", "core_id")) for n in cores]
    assert len(set(physical)) == 12, (cores, physical)
    cpu = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
               if s.startswith("model name"))
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,uuid", "--format=csv,noheader"], text=True).strip()
    assert "AMD EPYC 9374F" in cpu and "H200" in gpu and "\n" not in gpu, (cpu, gpu)
    assert sha(case["input"]) == case["input_sha256"]
    job = os.environ["SLURM_JOB_ID"]
    attempt = int(os.environ.get("SLURM_RESTART_COUNT", "0"))
    data = pair / f"{job}-{attempt}"
    while data.exists():
        attempt += 1
        data = pair / f"{job}-{attempt}"
    data.mkdir()
    bins = {"brisk": reference_binary(Path(os.environ["BRISK75_DIR"])), "cusky": ROOT / "bin/cusky-reader"}
    hashes = {k: sha(v) for k, v in bins.items()}
    assert hashes["cusky"] == "bdd3a94d5ff13f701a0cb6f089e8799c6e92958185f7781f57d122627dd24618"
    order = list(bins)
    if (index // 2 + index % 2) % 2:
        order.reverse()
    for solver in order:
        warm = timed(solver, bins[solver], ROOT / "third_party/brisk-1.6.5/examples/theta3.dat-s",
                     tol, data / ("warm-" + solver))
        assert warm["status"] == "OPTIMAL", warm
    runs, first = [], {}
    for rep in (1, 2, 3):
        for solver in order:
            if rep > 1 and first[solver] >= 60:
                continue
            dirname = f"{solver}-{rep}"
            row = timed(solver, bins[solver], case["input"], tol, data / dirname)
            first.setdefault(solver, row["wall_s"])
            runs.append(dict(repeat=rep, directory=dirname, **row))
            print(case["file"], tol, solver, rep, row["status"], row["wall_s"], flush=True)
    record = dict(instance=case["file"], tolerance=tol, input_sha256=case["input_sha256"], job=job,
                  node=os.uname().nodename, cpu=cpu, gpu=gpu, cores=cores, physical_cores=physical, binary_sha256=hashes,
                  order=order, runs=runs)
    tmp = data / "complete.tmp"
    tmp.write_text(json.dumps(record, indent=1))
    tmp.replace(data / "complete.json")


def check_pair(case, complete):
    record = json.loads(complete.read_text())
    assert sha(case["input"]) == record["input_sha256"]
    for row in record["runs"]:
        d = complete.parent / row["directory"]
        out = d / "check.json"
        if not all((d / f"sol.{ext}").exists() for ext in ("X", "y")):
            if row["status"] in ("OPTIMAL", "SOLVED TO REDUCED ACCURACY"):
                raise ValueError(f"Missing solution in {d}")
            row["check"] = None
            continue
        if not out.exists():
            tmp = d / "check.tmp"
            with (d / "check.log").open("w") as log:
                subprocess.run([sys.executable, str(ROOT / "tools/dimacs_check.py"), case["input"],
                                "--brisk", str(d / "sol"), "--out", str(tmp)],
                               stdout=log, stderr=subprocess.STDOUT, check=True)
            tmp.replace(out)
        check = json.loads(out.read_text())
        assert check["problem_sha256"] == case["input_sha256"] and check["valid"], d
        row["check"] = {k: check[k] for k in ("dimacs", "max_abs_dimacs", "problem_sha256")}
    tmp = complete.parent / "verified.tmp"
    tmp.write_text(json.dumps(record, indent=1, allow_nan=False))
    tmp.replace(complete.parent / "verified.json")


def location(index, cases, root):
    case, tol = cases[index // 2], TOLERANCES[index % 2]
    return case, tol, root / (case["file"] + "-" + tol)


def attempt_dirs(pair):
    return sorted((p for p in pair.glob("*-*") if p.is_dir() and
                   all(part.isdigit() for part in p.name.split("-", 1))), key=lambda p: p.name)


def selected_complete(pair, retests):
    source = pair / "designated" if pair.name in retests else pair
    paths = list(source.glob("*/complete.json"))
    if len(paths) > 1:
        raise ValueError(f"Unscheduled duplicate in {source}")
    return paths[0] if paths else None


def verify(case, pair, retests):
    complete = selected_complete(pair, retests)
    if complete is None or (complete.parent / "verified.json").exists():
        return
    with campaign_lock(complete.parent / "verification.lock") as acquired:
        if acquired and not (complete.parent / "verified.json").exists():
            check_pair(case, complete)


def measure(case, tol, directory, index):
    directory.mkdir(parents=True, exist_ok=True)
    with campaign_lock(directory / "measurement.lock") as acquired:
        if acquired and not any(directory.glob("*/complete.json")):
            run_pair(case, tol, directory, index)


if __name__ == "__main__":
    index = int(os.environ.get("SLURM_ARRAY_TASK_ID", 0))
    mode = sys.argv[1]
    root = Path(os.environ["BRISK75_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    inputs = json.loads((ROOT / "website/data/plato75.json").read_text())["instances"]
    gpu = {r["instance"]: r["cells"]["A"]["cusky"]["raw"] for r in inputs}
    cases = sorted(CASES, key=lambda c: (-gpu[c["file"]], c["file"]))
    indices = range(len(cases) * len(TOLERANCES))
    plan = root / "retest-plan.json"
    retests = set(json.loads(plan.read_text())["pairs"]) if plan.exists() else set()
    if mode == "seal":
        # Freeze the decision from job-directory counts, without looking at times, errors or statuses.
        names = []
        for i in indices:
            _, _, pair = location(i, cases, root)
            if not any(pair.glob("*/complete.json")):
                raise RuntimeError(f"Timing still outstanding for {pair}")
            if len(attempt_dirs(pair)) > 1:
                names.append(pair.name)
        tmp = root / f"retest-plan-{os.getpid()}.tmp"
        with tmp.open("x") as f:
            json.dump({"rule": "Retime every pair with multiple initial attempts in a designated allocation.",
                       "pairs": sorted(names)}, f, indent=1)
            f.write("\n")
        os.link(tmp, plan)
        tmp.unlink()
        print(f"Sealed {len(names)} pairs for retiming", flush=True)
    elif mode in ("run", "pack", "retest"):
        if mode == "retest" and not plan.exists():
            raise RuntimeError("Seal the retest plan before assigning its disjoint shards")
        work = [index] if mode == "run" else indices[index::int(os.environ.get("BRISK75_SHARDS", "6"))]
        for i in work:
            case, tol, pair = location(i, cases, root)
            if mode == "retest":
                if pair.name in retests:
                    measure(case, tol, pair / "designated", i)
            elif not plan.exists():
                measure(case, tol, pair, i)
    elif mode in ("check", "check-ready"):
        for i in ([index] if mode == "check" else indices):
            case, _, pair = location(i, cases, root)
            if plan.exists() or len(attempt_dirs(pair)) == 1:
                verify(case, pair, retests)
    else:
        raise ValueError(mode)

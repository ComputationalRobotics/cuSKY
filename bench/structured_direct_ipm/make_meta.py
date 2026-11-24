#!/usr/bin/env python3
"""Provenance of the structured Direct-IPM campaign (2026-11-23): writes into results/structured_direct_ipm/
  builds.json    the campaign build (tag, sha256, build host, compilers, the hook scripts and GPU sources by sha256), the
                 baseline build d9 it reproduces with the path off, the development builds superseded before any campaign
  hardware.json  per campaign job: node, GPU (name, UUID, driver), CPU model, cores used, memory (from the jobs' env.txt)
  manifest.csv   every campaign artifact: run logs, metas, check JSONs, and the solution files on netscratch (path, bytes;
                 sha256 for files under 64 MB)
usage: make_meta.py"""
import csv, glob, hashlib, json, os, re, subprocess
R = os.path.expanduser("~/cuSKY"); OUT = os.path.join(R, "results/structured_direct_ipm")
SOL = "/n/netscratch/hankyang_lab/Lab/yukuanwei/structured_direct_ipm_solutions"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()


def git(*a):
    try: return subprocess.check_output(["git", "-C", R, *a], text=True).strip()
    except Exception: return ""


def build_entry(tag):
    b = os.path.join(R, "bin", f"cusky-{tag}")
    e = dict(tag=tag, binary=os.path.relpath(b, R), sha256=sha(b) if os.path.exists(b) else None)
    log = open(os.path.join(R, "build/logs/build_env.txt"), errors="replace").read()
    m = list(re.finditer(rf"cusky-{tag}: ([0-9a-f]{{64}})\s+(\S+) \(build dir (\S+)\)", log))
    if m: e.update(logged_sha256=m[-1].group(1), built=m[-1].group(2), build_dir=os.path.relpath(m[-1].group(3), R))
    blocks = log.split("=== ")
    for blk in blocks:
        if f"cusky-{tag}:" in blk and m and m[-1].group(1) in blk:
            head = blk.splitlines()[0]; e["build_job"] = head
            for ln in blk.splitlines():
                if ln.startswith("gcc"): e["gcc"] = ln.strip()
                if "release" in ln and "Cuda" in ln: e["nvcc"] = ln.strip()
                if "Model name" in ln: e["build_cpu"] = ln.split(":", 1)[1].strip()
    return e


def main():
    hooks = sorted(glob.glob(os.path.join(R, "tools/apply_*_hooks.py")))
    srcs = [os.path.join(R, p) for p in ("gpu/cusky_spchol.cu", "gpu/cusky_spchol.h", "gpu/cusky_struct.c", "gpu/cusky_struct.h", "build.sh", "tools/prepare_sources.sh")]
    builds = dict(
        campaign_build=dict(build_entry("d11"), flags="-DCUSKY_GPU -DCUSKY_PROF -DCUSKY_DUMP -DCUSKY_ASMPROBE -DCUSKY_GPUASM -DCUSKY_DENSE -DCUSKY_CPUFAST -DCUSKY_SPGPU -DCUSKY_STRUCT",
                            note="the A arm runs it with the structured path off (no CUSKY_STRUCT), the B arm with CUSKY_STRUCT=1"),
        baseline_reference=dict(build_entry("d9"), note="the Direct-IPM build the A arm reproduces (bitwise, checked on the dev cases and on the campaign's A logs against the Direct-IPM campaign)"),
        development_builds=[build_entry(t) for t in ("x1", "x2", "x3", "x4", "x5", "x6", "d10")],
        development_note="x1-x6 and d10: development builds of 2026-11-23, superseded before the campaign; d10 (two binaries under that tag) did not "
                         "honor the structured order (BRISK's analysis ignores a forced order outside its AMD branch; fixed in d11 with schol_set_amd(2))",
        hook_scripts={os.path.relpath(p, R): sha(p) for p in hooks},
        sources={os.path.relpath(p, R): sha(p) for p in srcs if os.path.exists(p)},
        third_party=dict(brisk="third_party/brisk-1.6.5 (BRISK 1.6.5, Apache-2.0)", cuda="cuda/12.9.1-fasrc01", gcc="gcc/12.2.0-fasrc01", openblas="OpenBLAS 0.3.34 (~/cuadmm-env/lib)"),
        repository=dict(branch=git("rev-parse", "--abbrev-ref", "HEAD"), head=git("rev-parse", "HEAD"), base_direct_ipm="28f7ec0d3b4322cbd994e6a05efd1e5ac078741b"),
    )
    json.dump(builds, open(os.path.join(OUT, "builds.json"), "w"), indent=1)
    hw = []
    for env in sorted(glob.glob(os.path.join(OUT, "runs/env/*/env.txt"))):
        t = open(env, errors="replace").read(); job = os.path.basename(os.path.dirname(env))
        g = re.search(r"^\d+, (NVIDIA [^,]+), (GPU-[0-9a-f-]+), ([0-9A-F:.]+), (\d+ MiB), ([0-9.]+),", t, re.M)
        cpu = re.search(r"Model name:\s+(.*)", t); node = re.search(r"node (\S+)\s*$", t, re.M)
        cores = ""
        cp = os.path.join(os.path.dirname(env), "env.txt")
        m = re.search(r"^cores (\S+)", t, re.M)
        if m: cores = m.group(1)
        hw.append(dict(job=job, host=t.splitlines()[1].strip() if len(t.splitlines()) > 1 else "", gpu=g.group(1) if g else None, gpu_uuid=g.group(2) if g else None,
                       gpu_memory=g.group(4) if g else None, driver=g.group(5) if g else None, cpu=cpu.group(1).strip() if cpu else None, cores=cores,
                       slurm=(re.search(r"^SLURM: (.*)$", t, re.M).group(1) if re.search(r"^SLURM: (.*)$", t, re.M) else None)))
    json.dump(dict(campaign_jobs=hw, note="one H200 per job; 12 cores pinned on the GPU's NUMA node (bench/pick_cores.py); both arms of a cell in the same job"),
              open(os.path.join(OUT, "hardware.json"), "w"), indent=1)
    rows = []
    for p in sorted(glob.glob(os.path.join(OUT, "runs/**/*"), recursive=True)) + sorted(glob.glob(os.path.join(OUT, "checks/**/*"), recursive=True)):
        if os.path.isfile(p): rows.append(dict(path=os.path.relpath(p, R), bytes=os.path.getsize(p), sha256=sha(p) if os.path.getsize(p) < (64 << 20) else ""))
    for p in sorted(glob.glob(os.path.join(SOL, "**/*"), recursive=True)):
        if os.path.isfile(p): rows.append(dict(path=p, bytes=os.path.getsize(p), sha256=sha(p) if os.path.getsize(p) < (64 << 20) else ""))
    with open(os.path.join(OUT, "manifest.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "bytes", "sha256"]); w.writeheader(); [w.writerow(r) for r in rows]
    # the inputs: PLATO75 by the campaign's verified manifest, the trajectory SDPs hashed here; the checker's packages
    inputs = []
    man = list(csv.DictReader(open(os.path.join(R, "results/plato75/manifest.csv"))))
    for r in man: inputs.append(dict(set="plato", name=r["file"], path=r["input"], sha256=r["input_sha256"], bytes=int(r["input_bytes"]) if r.get("input_bytes") else None))
    for p in sorted(glob.glob("/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_horizons_sdp/*/*.mat")):
        inputs.append(dict(set="traj", name=os.path.basename(p)[:-4], path=p, sha256=sha(p), bytes=os.path.getsize(p)))
    try:
        pk = subprocess.check_output([os.path.expanduser("~/cusky-bench-env/bin/python3"), "-I", "-c",
                                      "import sys, numpy, scipy; print(sys.version.split()[0], numpy.__version__, scipy.__version__)"], text=True).split()
        pkgs = dict(python=pk[0], numpy=pk[1], scipy=pk[2])
    except Exception as e: pkgs = dict(error=str(e))
    json.dump(dict(inputs=inputs, checker=dict(path="tools/dimacs_check.py", sha256=sha(os.path.join(R, "tools/dimacs_check.py")), environment="~/cusky-bench-env", packages=pkgs)),
              open(os.path.join(OUT, "inputs.json"), "w"), indent=1)
    print(f"builds.json, hardware.json ({len(hw)} jobs), manifest.csv ({len(rows)} files), inputs.json ({len(inputs)} inputs)")


if __name__ == "__main__":
    main()

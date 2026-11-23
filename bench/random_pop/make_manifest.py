#!/usr/bin/env python3
"""Manifest of the random-POP benchmark (bench/random_pop): every SDP file of the dataset, its dimensions as read back
from the file, its SHA-256, the polynomial's data from the _pop.mat sidecar, and the memory class of each planned
(solver, formulation) pair. Writes <out>/manifest.csv, <out>/manifest.json and <out>/feasibility.tsv (read by
campaign.sh), and the group queues next to this script.

Dataset: ~/cuadmm-data/random_pop/mat (README.md there): randpop_n{n}_s1[_scaled]_{moment,sos,pop}.mat, SeDuMi A (m x N),
b, c, K.s = [s] with s = C(n+2,2); moment: m = 1 + s(s+1)/2 - C(n+4,4); SOS: m = C(n+4,4) - 1.

Memory classes (decided before any run, docs: results/random_pop/README.md):
  cuSKY, direct IPM: one dense FP64 Schur complement of order m on the device, 8 m^2 bytes, plus an overhead that the
  Direct-IPM PLATO campaign measured on the same H200s (peak device memory minus 8 m^2: theta12 899 MiB, theta102 925,
  theta123 1,863, neosfbr30e8 3,010; results/plato75_direct_ipm_native_z/runs/Direct-S8/r1/*.meta) -> 3,072 MiB here.
    FEASIBLE             8 m^2 + 3,072 MiB <= 0.95 x 143,771 MiB (the H200's memory as nvidia-smi reports it)
    NEAR_LIMIT           otherwise, if 8 m^2 alone <= 143,771 MiB: an initial pilot decides (bigmem.sh)
    RESOURCE_INFEASIBLE  8 m^2 alone > 143,771 MiB: the Schur complement cannot be held on the device
  The host also keeps M (peak RSS = 8 m^2 + 0.65..1.05 GiB on those runs), and BRISK refuses a dense Schur complement
  larger than half the job's memory limit (main.c: 8 m^2 > 0.5 brisk_mem_limit() -> code 4, a direct-only stop), so
  the job memory must be >= 2 x 8 m^2 (job_mem_needed_gb).
  cuLoRADS 1.1.0 (low-rank factors U, X = U U'): data A (nnz), its transpose and vectors of length m on the device;
  no dense m x m or s^2 x s^2 object -> FEASIBLE for every file here (estimate gpu_est_mib, a generous upper bound).
usage: make_manifest.py DATA_DIR OUT_DIR"""
import csv, hashlib, json, math, os, re, sys
import numpy as np
import scipy.io as sio
import scipy.sparse as sp

DEVICE_MIB = 143771.0          # NVIDIA H200, nvidia-smi memory.total on the gpu_h200 nodes (campaign env.txt files)
OVH_MIB = 3072.0               # cuSKY's measured device overhead above 8 m^2, rounded up (see the docstring)
MIB = 1048576.0
PILOT_N = (10, 20, 30)
MAIN_N = (60, 50, 40, 35, 25, 15)   # longest first inside each tolerance phase
TOLS = (4, 6, 8)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""): h.update(chunk)
    return h.hexdigest()


def scalar(d, k):
    v = d.get(k)
    if v is None: return None
    a = np.asarray(v).ravel()
    if a.dtype.kind in "US": return str(a[0]) if a.size else ""
    return float(a[0]) if a.size else None


def cusky_class(m):
    s = 8.0 * m * m / MIB
    if s + OVH_MIB <= 0.95 * DEVICE_MIB: return "FEASIBLE"
    if s <= DEVICE_MIB: return "NEAR_LIMIT"
    return "RESOURCE_INFEASIBLE"


def main():
    data, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    rows = []
    for f in sorted(os.listdir(data)):
        mo = re.fullmatch(r"randpop_n(\d+)_s(\d+)(_scaled)?_(moment|sos)\.mat", f)
        if not mo: continue
        n, seed, variant, form = int(mo.group(1)), int(mo.group(2)), ("scaled" if mo.group(3) else "raw"), mo.group(4)
        path = os.path.join(data, f)
        d = sio.loadmat(path)
        A = d["A"] if "A" in d else d["At"].T
        A = sp.csc_matrix(A)
        K = d["K"]; ks = [int(x) for x in np.asarray(K["s"][0, 0]).ravel()]
        kf = [int(x) for x in np.asarray(K["f"][0, 0]).ravel()] if "f" in K.dtype.names else [0]
        kl = [int(x) for x in np.asarray(K["l"][0, 0]).ravel()] if "l" in K.dtype.names else [0]
        b = np.asarray(d["b"].toarray() if sp.issparse(d["b"]) else d["b"], float).ravel()
        c = np.asarray(d["c"].toarray() if sp.issparse(d["c"]) else d["c"], float).ravel()
        m, N = A.shape
        assert N == sum(s * s for s in ks) and b.size == m and c.size == N and sum(kf) == 0 and sum(kl) == 0, f
        stem = f[:-4]; base = stem.rsplit("_", 1)[0]
        pop = sio.loadmat(os.path.join(data, base + "_pop.mat"))
        s = ks[0]
        assert s == math.comb(n + 2, 2)
        m_expect = 1 + s * (s + 1) // 2 - math.comb(n + 4, 4) if form == "moment" else math.comb(n + 4, 4) - 1
        assert m == m_expect, (f, m, m_expect)
        schur_gib = 8.0 * m * m / 2 ** 30
        cls = cusky_class(m)
        # cuLoRADS: A and A' (CSR, 12 bytes per nonzero each), C, b, y, a few m-vectors, factor U (s x r, r <= s), the
        # Julia/CUDA context (~1 GiB) - an upper bound with a factor 4 on the data
        lor_mib = 1024.0 + 4.0 * (2 * 12.0 * A.nnz + 8.0 * 8 * m + 8.0 * s * s * 2) / MIB
        rows.append(dict(
            stem=stem, instance=base, n=n, seed=seed, variant=variant, form=form, file=path, sha256=sha256(path),
            bytes=os.path.getsize(path), m=m, N=N, psd_block=s, nnz_A=int(A.nnz), nnz_c=int(np.count_nonzero(c)),
            b_max=float(np.max(np.abs(b))) if b.size else 0.0, c_max=float(np.max(np.abs(c))) if c.size else 0.0,
            alpha=scalar(pop, "alpha"), f0=scalar(pop, "f0"), f_local=scalar(pop, "f_local"),
            local_hits=int(scalar(pop, "local_hits")), local_starts=int(scalar(pop, "local_starts")),
            norm_x_local=float(np.linalg.norm(np.asarray(pop["x_local"], float))), pop_file=os.path.join(data, base + "_pop.mat"),
            pop_sha256=sha256(os.path.join(data, base + "_pop.mat")),
            schur_8m2_gib=schur_gib, schur_8m2_gb=8.0 * m * m / 1e9, cusky_gpu_est_mib=8.0 * m * m / MIB + OVH_MIB,
            cusky_host_est_gib=schur_gib + 1.05, job_mem_needed_gb=2 * 8.0 * m * m / 1e9,
            cusky_schur_fraction_of_device=8.0 * m * m / MIB / DEVICE_MIB,
            cusky_class=(cls if form in ("moment", "sos") else ""),
            culorads_class=("FEASIBLE" if form == "moment" else "NOT_PLANNED"), culorads_gpu_est_mib=lor_mib))
    # raw and scaled variants share the polynomial up to alpha: f_local(raw) = alpha^4 f_local(scaled)
    by = {(r["n"], r["variant"], r["form"]): r for r in rows}
    for r in rows:
        if r["variant"] == "scaled":
            raw = by[(r["n"], "raw", r["form"])]
            r["f_local_raw_from_scaled"] = r["alpha"] ** 4 * r["f_local"]
            r["f_local_raw_rel_diff"] = abs(r["f_local_raw_from_scaled"] - raw["f_local"]) / (1 + abs(raw["f_local"]))
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(os.path.join(out, "manifest.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(dict(device_mib=DEVICE_MIB, overhead_mib=OVH_MIB, rows=rows), open(os.path.join(out, "manifest.json"), "w"), indent=1)
    with open(os.path.join(out, "feasibility.tsv"), "w") as fh:
        for r in rows: fh.write(f"{r['stem']}\t{r['cusky_class']}\t{r['culorads_class']}\t{r['m']}\t{r['schur_8m2_gb']:.1f}\n")
    here = os.path.dirname(os.path.abspath(__file__))
    for name, ns, order in (("queue_pilot.txt", PILOT_N, "n_first"), ("queue_main.txt", MAIN_N, "tol_first")):
        items = ([(t, n, v) for n in ns for t in TOLS for v in ("raw", "scaled")] if order == "n_first"
                 else [(t, n, v) for t in TOLS for n in ns for v in ("raw", "scaled")])
        with open(os.path.join(here, name), "w") as fh:
            for q, (t, n, v) in enumerate(items, start=1): fh.write(f"{q}|{t}|{n}|{v}\n")
    near = [r for r in rows if r["cusky_class"] == "NEAR_LIMIT"]
    with open(os.path.join(here, "queue_bigmem.txt"), "w") as fh:
        q = 0
        for t in TOLS:
            for r in sorted(near, key=lambda r: (r["n"], r["variant"], r["form"])):
                q += 1; fh.write(f"{q}|{t}|{r['stem']}\n")
    print(f"make_manifest: {len(rows)} SDP files")
    for r in sorted(rows, key=lambda r: (r["form"], r["n"], r["variant"])):
        print(f"  {r['stem']:32s} m={r['m']:8d} s={r['psd_block']:5d} nnz={r['nnz_A']:8d} 8m^2={r['schur_8m2_gb']:9.1f} GB "
              f"({100 * r['cusky_schur_fraction_of_device']:6.1f}% of H200) cuSKY {r['cusky_class']:20s} cuLoRADS {r['culorads_class']}")


if __name__ == "__main__":
    main()

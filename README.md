# cuSKY

**A GPU-accelerated semidefinite programming solver**

Harvard Computational Robotics Group ([computationalrobotics.seas.harvard.edu](https://computationalrobotics.seas.harvard.edu)), Harvard John A. Paulson School of Engineering and Applied Sciences

**Authors:** Yukuan Wei, Shucheng Kang, Haoran Sun, Heng Yang

cuSKY is the primal–dual interior-point method of [BRISK 1.6.5](https://github.com/MilanKorda/brisk) (Milan Korda) with its heaviest linear algebra moved to an NVIDIA GPU. It solves

```
(P)  min <C,X>  s.t. <A_i,X> = b_i (i = 1..m),  X ⪰ 0          (D)  max b'y  s.t.  Σ y_i A_i + Z = C,  Z ⪰ 0
```

with several semidefinite blocks, LP blocks and free variables. BRISK's presolve, interior-point iterations, step and regularization policies, stopping rules and postsolve are kept unchanged. The GPU paths replace kernels inside that control flow, and every one of them can hand its work back to BRISK's CPU code.

> **Status.** Research software under development: there is no release and no publication yet. The results below are measurements on FASRC's H200 nodes, documented in `docs/`.

## Contents

[What runs on the GPU](#what-runs-on-the-gpu) · [Results](#results) · [Requirements](#requirements) · [Building](#building) · [Running](#running) · [Verifying solutions](#verifying-solutions) · [Reproducing the benchmarks](#reproducing-the-benchmarks) · [Repository layout](#repository-layout) · [Acknowledgments](#acknowledgments) · [License](#license) · [Citation](#citation)

## What runs on the GPU

| part of each iteration | on the GPU | enabled by |
|---|---|---|
| **Schur complement: Cholesky factorization, triangular solves, products with M** | cuSOLVER `Xpotrf`/`Xpotrs` and cuBLAS `symv`/`trsv` on the dense m × m Schur complement; FP64 with `-mixed 0` | on by default from order 1,000 (`CUSKY_GPU_MINM`, `CUSKY_GPU_SOFTM`) |
| **Schur complement assembly** | shared-memory gathers for light constraints, batched GEMM row products for heavy ones, dense constraints, LP blocks, free variables; M can stay on the device only | `CUSKY_GPUASM=1`, by BRISK's own work estimate |
| **Dense block algebra** | BRISK's large dense kernels on the n × n blocks: products, triangular solves, Cholesky, inverse, tridiagonalization, eigensolver, and the pattern product `prod_pat` | `CUSKY_DENSE=1`, from block order 1,000 |
| **Sparse-Z products** | (Z⁻¹ F_p R)′ by a kernel that reproduces BRISK's sums, then one DGEMM with a device copy of Z⁻¹ | `CUSKY_ZSP=1` |
| **Step lengths** | the Lanczos operator L⁻¹ D L⁻ᵀ of BRISK's step-length computation | with `CUSKY_DENSE=1` |

**Dispatch.** Size and work thresholds keep small problems on the CPU. Until another part has started CUDA, a cold-start rule leaves small dense calls to BRISK, so problems that cannot profit never pay CUDA's start-up.

**Fallback.** If the device lacks memory, the Schur complement is factored by BRISK on the CPU. A device error in the assembly, the dense layer or the Lanczos operator returns that work to BRISK's CPU code for the rest of the run. These paths are exercised by fault-injection switches.

[docs/CONFIGURATION.md](docs/CONFIGURATION.md) lists every switch, threshold and default. [docs/PLAN.md](docs/PLAN.md) gives the stage plan and [docs/ACCURACY.md](docs/ACCURACY.md) the numerical contract.

## Results

### The 75 PLATO sparse-SDP instances: cuSKY against cuLoRADS 1.1.0 (2026-11-16)

This compares cuSKY with the GPU code on [Mittelmann's sparse-SDP benchmark](https://plato.asu.edu/ftp/sparse_sdp.html) (PLATO) on all 75 of its instances.

* **Hardware and timing.** Both solvers ran on the same H200 GPUs (141 GB) with the same 12 host cores, one run at a time, under PLATO's GPU time limit of 3,600 s.
* **Checks.** Every saved solution was checked by one independent checker.
* **Error normalizations.**
  * "node3" is the 7th DIMACS Challenge normalization PLATO cites (1 + max|b_i|, 1 + max|C_ij|).
  * "sum" is the normalization both solvers print (1 + Σ|b_i|, 1 + Σ|C_ij|).

| | cuSKY | cuLoRADS 1.1.0 |
|---|---|---|
| PLATO-style SGM₁₀ at each solver's default, end-to-end times, node3 / sum errors | **9.32 / 9.32 s** | 272 / 101 s |
| same, the solvers' own reported times (as PLATO lists them) | **8.54 / 8.54 s** | 158 / 50.2 s |
| instances solved to max DIMACS error ≤ 1e-4 / 1e-6 / 1e-8, node3 | **68 / 66 / 53** | 10 / 4 / 1 |
| same, sum normalization | **73 / 73 / 69** | 37 / 21 / 12 |
| failures / time-outs at the defaults, node3 | **0 / 0** | 18 / 1 |
| total time at the defaults, end to end | **0.31 h** | 4.39 h |
| peak GPU memory, median / max | 959 MiB / 63.7 GB | **821 MiB / 1.9 GB** |

cuSKY ranks first in every view, but the margin depends on the time measure. On the solvers' own reported times, cuLoRADS's low-rank method is faster on 19 of the 56 instances both solve at the defaults, by up to 40× (G60mc). Those are large max-cut, bisection and quantum-chemistry problems with low-rank solutions. End to end, reading the input and start-up remove most of that advantage. cuLoRADS's solutions there have errors of 1e-5 to 1e-3 in the node3 normalization.

The full report, with all 75 instances, families, performance profiles and the answers to the study's questions, is [docs/RESULTS_PLATO75.md](docs/RESULTS_PLATO75.md). The protocol is [docs/BENCHMARK_PLATO75.md](docs/BENCHMARK_PLATO75.md).

### 73 PLATO instances: cuSKY against BRISK 1.6.5 (historical, 2026-11-14)

This was measured on one H200 node, the same 12 cores for both solvers, with BRISK's policies unchanged. It covers the 73 instances runnable at the time; prob_2_4_0 and prob_2_4_1 then existed only as MATLAB generators.

| tolerance | BRISK 1.6.5: sum, SGM₁₀ | cuSKY: sum, SGM₁₀ | gain | same status as BRISK |
|---|---|---|---|---|
| 1e-8 (default) | 4,133.8 s, 14.14 s | 990.0 s, 8.57 s | **4.18×, 1.65×** | 69 of 73 |
| 1e-6 (`-acc low`) | 2,927.2 s, 11.57 s | 800.6 s, 7.23 s | **3.66×, 1.60×** | 73 of 73 |

This is a separate, earlier campaign, not the 75-instance comparison. Its hamming_8_3_4 run used an incorrectly converted input file. That instance takes about 1 s, so the totals are essentially unaffected; [docs/RESULTS.md](docs/RESULTS.md) records the correction.

### Limitations

* **Memory.** The dense Schur complement needs 8m² bytes on the GPU in FP64: 64 GB for theta123 (m = 90,020). Problems with m above about 130,000 do not fit one H200.
* **Large dense blocks.** Problems whose solutions have low rank and whose blocks are large (n ≥ 5,000) remain dominated by O(n³) block operations. A low-rank method's core solve is faster there.
* **CPU phases.** Phases outside the main GPU kernels take about a third of cuSKY's time on PLATO, by its own timers ([RESULTS_PLATO75.md](docs/RESULTS_PLATO75.md), section 12). They are presolve, postsolve, setup, reading the input and BRISK's remaining "other" time, much of it on the CPU.
* **Stopping test.** cuSKY stops on BRISK's sum-normalized errors. On 16 instances that leaves the node3 error between 1e-8 and 1.3e-4, while the sum-normalized error is below 1e-8.

## Requirements

* **GPU:** NVIDIA, compute capability 8.0 or 9.0. Tested on the A100 (40 GB, also a MIG 3g.20gb slice) and the H200 (141 GB). FP64 throughput matters.
* **Host:** Linux x86-64. Builds use `-march=native` like BRISK's Makefile; tested on Intel Sapphire Rapids.
* **Software:**
  * GCC 12.2;
  * CUDA 12.9 (nvcc, cuBLAS, cuSOLVER);
  * OpenBLAS 0.3.34 with pthreads;
  * Python 3.11, NumPy and SciPy for the checker. The analysis also needs h5py and Matplotlib; the versions are in `bench/plato75/requirements-bench.txt`.

## Building

Run this on a compute node with the GPU's toolkit, not on a login node:

```sh
git clone git@github.com:yukuan-wei/cuSKY.git
cd cuSKY
bash tools/prepare_sources.sh            # brisk/ = the pristine BRISK 1.6.5 + cuSKY's hooks
BUILD_TAG=v1 bash build.sh all           # bin/cusky-v1, bin/brisk-ref-v1 (the unmodified BRISK), bin/test_backend
bin/test_backend unit                    # GPU backend unit tests against LAPACK (needs a GPU)
```

On FASRC, wrap the build in `srun -p test -c 16 --mem=16G -t 00:30:00`. `build.sh` reads three site settings:

* `CUSKY_MODULES`: the modules to load (default `gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01`; empty skips loading);
* `OPENBLAS_LIB`: the directory of `libopenblas.so.0`;
* `CUSKY_GCC_CHECK=0`: accepts a GCC other than 12.2.

A new `BUILD_TAG` gives a clean build directory.

## Running

```sh
export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1
bin/cusky third_party/brisk-1.6.5/examples/theta3.dat-s -mixed 0 -threads 12 -v

# the configuration of the benchmarks
CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 \
CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 bin/cusky problem.dat-s -mixed 0 -threads 12 -v -x sol.X -y sol.y
```

* **Input formats.** cuSKY reads what BRISK reads: SDPA sparse files (`.dat-s`), SeDuMi MAT-files, CBF, MPS and QPS. The GPU paths serve semidefinite problems; LPs, QPs and SOCPs without SDP blocks run BRISK's own code.
* **Options.** They are BRISK's ([OPTIONS.md](third_party/brisk-1.6.5/OPTIONS.md)):
  * `-tol` and `-acc low|default|high` set the accuracy (1e-6, 1e-8, 1e-10);
  * `-mixed 0` keeps every factorization in FP64, as the GPU paths were validated;
  * `-x` and `-y` write the solution;
  * `-timelimit` sets the time limit.

## Verifying solutions

`tools/dimacs_check.py` recomputes the six 7th-DIMACS errors from the original problem data, with numpy and scipy and no solver code. It takes BRISK's or cuSKY's X and y, or cuLoRADS's low-rank factors (X = UUᵀ):

```sh
python3 tools/dimacs_check.py problem.dat-s --brisk sol --out check.json      # reads sol.X and sol.y
```

**The DIMACS error.** Since checker revision 2026-11-24 the default is the sum normalization: err1 and err2 are divided by 1 + Σ|b_i|, err3 and err4 by 1 + Σ|C_ij| (the full symmetric matrices), and the DIMACS error of a point is the largest |err_j|. This is the normalization cuSKY (BRISK) prints and stops on, so the checker's value reproduces cuSKY's printed errors. The JSON keys `dimacs` and `max_abs_dimacs` hold it. The max-abs normalization of plato.asu.edu/dimacs/node3.html (1 + max|b_i|, 1 + max|C_ij|), which earlier revisions put under those keys, is still reported as `dimacs_node3` and `max_abs_dimacs_node3`, so a reader of both revisions takes `d.get("max_abs_dimacs_node3", d["max_abs_dimacs"])`. An audit against cuSKY's and cuLoRADS's printed errors found the checker's computation correct ([results/plato75/dimacs_audit/](results/plato75/dimacs_audit/README.md)).

**What a small error does and does not show.** A small DIMACS error does not certify the objective when the solution's norm is very large. The reports therefore list objective agreement with a reference separately; see [BENCHMARK_PLATO75.md](docs/BENCHMARK_PLATO75.md), section 5.

## Reproducing the benchmarks

* **The 75-instance comparison:** [results/plato75/README.md](results/plato75/README.md) gives the step-by-step procedure, from downloading and verifying the instances, through installing cuLoRADS in a container and the Slurm campaign, to the checks and analysis.
* **Historical campaigns and development measurements:** [bench/README.md](bench/README.md) maps every script to its results and its section of [docs/RESULTS.md](docs/RESULTS.md).
* **Site settings:** the scripts were written for FASRC's Cannon cluster, and their site-specific paths are listed in [bench/README.md](bench/README.md).
* **What the repository holds:** the logs, parsed runs, independent checks, tables and plots behind the reports.

**What it leaves out:**

* **Benchmark inputs and PLATO's pages and logs.** They are not redistributed; the URLs and SHA-256 sums are in [results/plato75/SOURCES.md](results/plato75/SOURCES.md).
* **Solution files.** They are up to 100 MB each and stay on the cluster.

## Repository layout

| path | contents |
|---|---|
| `gpu/` | cuSKY's CUDA layer: the Schur backend (`cusky_dense.cu`), the GPU assembly (`cusky_asm.cu`), the dense and sparse-Z offload (`cusky_dn.cu`), timers (`cusky_prof.c`) |
| `tools/` | the hook scripts that apply cuSKY to BRISK (`apply_*_hooks.py`, `prepare_sources.sh`), the independent checker (`dimacs_check.py`), unit tests and micro-benchmarks (`test_backend.cu`, `*_bench.cu`), profiling helpers |
| `third_party/brisk-1.6.5/` | the unmodified BRISK 1.6.5 release (Apache-2.0) |
| `build.sh` | builds cuSKY, the reference BRISK and the unit tests |
| `bench/` | benchmark and experiment scripts; `bench/plato75/` is the 75-instance comparison |
| `results/` | measured results: `plato75/` (the comparison), `plato_h200_final/` (the 73-instance campaign), and the development stages |
| `docs/` | plan, accuracy contract, configuration, results, benchmark protocol and report, third-party licensing |

`brisk/` (BRISK with cuSKY's hooks), `bin/` and `build/` are generated locally and are not tracked.

## Acknowledgments

* **BRISK.** cuSKY is built on BRISK by Milan Korda (LAAS-CNRS); please cite BRISK too when you use cuSKY. BRISK includes the AMD ordering of T. A. Davis, P. R. Amestoy and I. S. Duff.
* **Benchmark.** The benchmark is H. D. Mittelmann's PLATO sparse-SDP page.
* **Comparison solver.** cuLoRADS is by COPT-Public.
* **Compute.** The computations ran on the FASRC Cannon cluster, supported by the FAS Division of Science Research Computing Group at Harvard University.

[docs/THIRD_PARTY.md](docs/THIRD_PARTY.md) lists every third-party component and its license.

## License

cuSKY is released under the [Apache License 2.0](LICENSE); see also [NOTICE](NOTICE).

* BRISK 1.6.5 is Apache-2.0, and its bundled AMD is BSD 3-clause.
* BRISK's source is included unmodified. cuSKY's changes to it are applied at build time by the hook scripts in `tools/`.

## Citation

There is no cuSKY paper yet. If you use the software, please cite it through [CITATION.cff](CITATION.cff), or:

```bibtex
@software{cusky,
  author = {Wei, Yukuan and Kang, Shucheng and Sun, Haoran and Yang, Heng},
  title  = {{cuSKY}: a {GPU}-accelerated semidefinite programming solver},
  url    = {https://github.com/yukuan-wei/cuSKY},
  year   = {2026},
  note   = {Built on BRISK 1.6.5 by Milan Korda}
}
```

Please also cite BRISK, using the citation in [third_party/brisk-1.6.5/CITATION.cff](third_party/brisk-1.6.5/CITATION.cff).

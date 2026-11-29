# cuSKY

**A GPU-accelerated semidefinite programming solver**

[cuSKY website and benchmarks](https://computationalrobotics.seas.harvard.edu/cuSKY/)

Harvard Computational Robotics Group ([computationalrobotics.seas.harvard.edu](https://computationalrobotics.seas.harvard.edu)), Harvard John A. Paulson School of Engineering and Applied Sciences

**Authors:** Yukuan Wei, Shucheng Kang, Haoran Sun, Heng Yang

## News

- We released **cuSKY v0**, a semidefinite programming solver that uses a primal–dual interior-point method with GPU-accelerated direct solves. [Benchmark results](#results)

## Overview

cuSKY is the primal–dual interior-point method of [BRISK 1.6.5](https://github.com/MilanKorda/brisk) (Milan Korda) with its heaviest linear algebra moved to an NVIDIA GPU. It solves

```
(P)  min <C,X>  s.t. <A_i,X> = b_i (i = 1..m),  X ⪰ 0          (D)  max b'y  s.t.  Σ y_i A_i + Z = C,  Z ⪰ 0
```

with several semidefinite blocks, LP blocks and free variables. cuSKY presolves the input, factors the Newton system directly, restores the original variables and checks feasibility and optimality on the input model. The GPU paths replace kernels inside that control flow, and every one of them can hand its work back to BRISK's CPU code.

> **Status.** The results below are measurements on FASRC nodes with NVIDIA H200 GPUs and AMD EPYC 9374F CPUs.

## Contents

[What runs on the GPU](#what-runs-on-the-gpu) · [Results](#results) · [Requirements](#requirements) · [Building](#building) · [Running](#running) · [Verifying solutions](#verifying-solutions) · [Reproducing the benchmarks](#reproducing-the-benchmarks) · [Repository layout](#repository-layout) · [Acknowledgments](#acknowledgments) · [License](#license) · [Citation](#citation)

## What runs on the GPU

| part of each iteration | on the GPU | enabled by |
|---|---|---|
| **Schur complement: Cholesky factorization, triangular solves, products with M** | cuSOLVER `Xpotrf`/`Xpotrs` and cuBLAS `symv`/`trsv` on the dense m × m Schur complement; FP64 with `-mixed 0` | on by default from order 1,000 (`CUSKY_GPU_MINM`, `CUSKY_GPU_SOFTM`) |
| **Schur complement assembly** | shared-memory gathers for light constraints, batched GEMM row products for heavy ones, dense constraints, LP blocks, free variables; M can stay on the device only | `CUSKY_GPUASM=1`, by BRISK's own work estimate |
| **Dense block algebra** | BRISK's large dense kernels on the n × n blocks: products, triangular solves, Cholesky, inverse, tridiagonalization, eigensolver, and the pattern product `prod_pat` | enabled by default from block order 1,024 (`CUSKY_DENSE=1`) |
| **Sparse-Z products** | (Z⁻¹ F_p R)′ by a kernel that reproduces BRISK's sums, then one DGEMM with a device copy of Z⁻¹ | `CUSKY_ZSP=1` |
| **Step lengths** | the Lanczos operator L⁻¹ D L⁻ᵀ of BRISK's step-length computation | with `CUSKY_DENSE=1` |

**Dispatch.** Size and work thresholds keep small problems on the CPU. Until another part has started CUDA, a cold-start rule leaves small dense calls to BRISK, so problems that cannot profit never pay CUDA's start-up.

**Fallback.** If the device lacks memory, the Schur complement is factored by BRISK on the CPU. A device error in the assembly, the dense layer or the Lanczos operator returns that work to BRISK's CPU code for the rest of the run. These paths are exercised by fault-injection switches.

[docs/CONFIGURATION.md](docs/CONFIGURATION.md) lists every switch, threshold and default. [docs/PLAN.md](docs/PLAN.md) gives the stage plan and [docs/ACCURACY.md](docs/ACCURACY.md) the numerical contract.

## Results

### The 75 PLATO sparse-SDP instances: cuSKY against cuLoRADS 1.1.0

This compares cuSKY with the GPU code on [Mittelmann's sparse-SDP benchmark](https://plato.asu.edu/ftp/sparse_sdp.html) (PLATO) on all 75 of its instances.

Each run used an NVIDIA H200 and 12 pinned AMD EPYC 9374F cores. The GPU comparison uses a 3,600 s solver limit. PLATO-style scores use a 10 s shift and count a failure or timeout as 10,800 s.

<!-- plato75-table -->

| | cuSKY | cuLoRADS 1.1.0 |
|---|---:|---:|
| PLATO-style SGM₁₀ at each solver's default, end to end (sum / node3) | **6.18 / 6.18 s** | 98.20 / 290.77 s |
| Same score using solver-reported time (sum / node3) | **5.60 / 5.60 s** | 54.12 / 184.01 s |
| Instances reaching 1e-4 at each solver's default (sum) | **75** | 48 |
| Instances reaching 1e-4 / 1e-6 / 1e-8 at the matching tolerance (sum) | **75 / 73 / 68** | 41 / 22 / 11 |
| Same targets (node3) | **70 / 67 / 53** | 11 / 3 / 1 |
| Failures / timeouts at the defaults (sum) | **0 / 0** | 5 / 1 |
| Total end-to-end time at the defaults, before penalties | **0.17 h** | 4.04 h |
| Peak GPU memory at the defaults, median / maximum | **969 / 63,689 MiB** | 821 / 1,943 MiB |

The table uses 1,249 timed runs at the indicated tolerances. The default view uses cuSKY at 1e-4 and cuLoRADS at 1e-5. Of the 69 instances with a countable time for both solvers, cuLoRADS was faster on 22 by solver-reported time and on 2 end to end. Its largest reported-time advantage was 42.1× on G60_mb.

<!-- /plato75-table -->

[Measurements and protocol](results/plato75_release/README.md) · [All 75 results by instance](website/public/data/plato75_instances.csv) · [Independent checker analysis](results/plato75_release/analysis/plato75_analysis.json) · [Release versus previous build, per instance](website/public/data/release-comparison.csv)

### The 75 PLATO sparse-SDP instances: cuSKY against CPU BRISK 1.6.5

CPU BRISK and cuSKY each used 12 pinned AMD EPYC 9374F cores per run. cuSKY also used an NVIDIA H200. Both solvers read the same inputs and wrote solutions for independent verification. The total and SGM₁₀ use median end-to-end seconds over all 75 instances, including every solver outcome, with no scoring penalties. The accuracy columns count solutions that met the requested tolerance under the default checker.

<!-- brisk75-table -->

| Tolerance | BRISK total / SGM₁₀ (s) | cuSKY total / SGM₁₀ (s) | Speed-up, total / SGM₁₀ | BRISK / cuSKY at target | Same final status |
|---|---:|---:|---:|---:|---:|
| 1e-4 | 1450.3 / 8.69 | 610.1 / 6.18 | 2.38× / 1.41× | 73 / 75 | 73/75 |
| 1e-6 | 2962.2 / 11.81 | 679.7 / 6.90 | 4.36× / 1.71× | 72 / 73 | 74/75 |
| 1e-8 | 3826.0 / 14.01 | 951.6 / 8.77 | 4.02× / 1.60× | 68 / 68 | 73/75 |

<!-- /brisk75-table -->

[BRISK and cuSKY run records](website/public/data/brisk75_runs.json) · [Per-instance results](website/public/data/brisk75_instances.csv)

### Limitations

* **Memory.** The dense Schur complement needs 8m² bytes on the GPU in FP64: 64 GB for theta123 (m = 90,020). Problems with m above about 130,000 do not fit one H200.
* **Large dense blocks.** Problems whose solutions have low rank and whose blocks are large (n ≥ 5,000) remain dominated by O(n³) block operations. A low-rank method's core solve is faster there.
* **CPU phases.** The [component times](website/public/data/plato75.json) give presolve, postsolve, setup and input reading for the first Direct-IPM run of every instance at the default tolerance.
* **Stopping test.** cuSKY uses sum-normalized errors. The table above gives counts under both the sum and node3 normalizations.

## Requirements

* **GPU:** NVIDIA, compute capability 8.0 or 9.0. Tested on the A100 (40 GB, also a MIG 3g.20gb slice) and the H200 (141 GB). FP64 throughput matters.
* **Host:** Linux x86-64. The release benchmarks used AMD EPYC 9374F nodes and an executable built on an Intel Xeon Platinum 8480CL. The build uses `-march=native`, so the host running a build must support the instructions selected by its compiler.
* **Software:**
  * GCC 12.2;
  * CUDA 12.9 (nvcc, cuBLAS, cuSOLVER);
  * OpenBLAS 0.3.34 with pthreads and the GMP development library;
  * Python 3.11, NumPy and SciPy for the checker. The analysis also needs h5py and Matplotlib; the versions are in `bench/plato75/requirements-bench.txt`.

## Building

Run this on a compute node with the GPU's toolkit, not on a login node:

```sh
git clone -b main https://github.com/ComputationalRobotics/cuSKY.git
cd cuSKY
bash tools/prepare_sources.sh            # brisk/ = the pristine BRISK 1.6.5 + cuSKY's hooks
BUILD_TAG=v1 bash build.sh all           # bin/cusky-v1, bin/test_backend
bin/test_backend unit                    # GPU backend unit tests against LAPACK (needs a GPU)
```

On FASRC, wrap the build in `srun -p test -c 16 --mem=16G -t 00:30:00`. `build.sh` reads three site settings:

* `CUSKY_MODULES`: the modules to load (default `gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01`; empty skips loading);
* `OPENBLAS_LIB`: the directory of `libopenblas.so.0`;
* `CUSKY_GCC_CHECK=0`: accepts a GCC other than 12.2.

Each build recompiles the solver objects. A distinct `BUILD_TAG` preserves a separate executable. Run `python3 tools/test_direct_release.py bin/cusky` to check the release regressions for feasibility, objective values, solution export, deadlines and solver selection.

## Running

```sh
export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1
bin/cusky third_party/brisk-1.6.5/examples/theta3.dat-s -mixed 0 -threads 12 -v

# export the original-coordinate solution
bin/cusky problem.dat-s -threads 12 -v -x sol.X -y sol.y
```

* **Input formats.** The direct solver accepts SDPA sparse files and SeDuMi MAT-files. SDP models may include multiple PSD blocks, linear variables and free variables.
* **Options.** Run `bin/cusky` with no arguments for the supported solver options.
  * `-tol` and `-acc low|default|high` set the SDP accuracy (1e-6, 1e-4, 1e-10 for the three presets);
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

* **The 75-instance comparison.** The [measurement protocol](results/plato75_release/README.md) gives the settings, run records and commands for reproducing the current tables. The [input and container instructions](results/plato75/README.md) describe how to obtain the problems and install cuLoRADS.
* **The CPU BRISK comparison.** The [paired BRISK protocol](results/brisk75_paired/README.md) gives the CPU reference build, the three tolerance settings and the solution checks for all 75 inputs.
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
| `build.sh` | builds cuSKY and its GPU unit tests |
| `bench/` | benchmark scripts, including the paired-run drivers in `bench/plato75_current/` and shared analysis in `bench/plato75/` |
| `results/` | release measurements and previous-build comparison in `plato75_release/`, cuLoRADS reference in `plato75_paired/`, paired CPU BRISK runs in `brisk75_paired/`, and earlier measurements |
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
  url    = {https://github.com/ComputationalRobotics/cuSKY},
  year   = {2026},
  note   = {Built on BRISK 1.6.5 by Milan Korda}
}
```

Please also cite BRISK, using the citation in [third_party/brisk-1.6.5/CITATION.cff](third_party/brisk-1.6.5/CITATION.cff).

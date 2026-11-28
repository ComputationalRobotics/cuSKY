# cuSKY configuration

cuSKY takes BRISK's command-line options unchanged; [BRISK's OPTIONS.md](../third_party/brisk-1.6.5/OPTIONS.md) documents them all. Its GPU layer reads its own settings from the environment. The defaults leave every opt-in path off, so the binary then runs BRISK's algorithm with only the dense Schur complement on the GPU (stage 2).

## The configuration used in the benchmarks

The final 73-instance campaign and the 75-instance comparison ran:

```
CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 \
CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 \
OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 \
bin/cusky problem.dat-s -mixed 0 -threads 12 -tol 1e-8 -v
```

* **`-mixed 0` makes every factorization FP64.** By default BRISK picks FP32 factors from Schur order 1,000. The GPU paths were validated with FP64 factors.
* **Tolerances.** The cuSKY SDP default is 1e-4. An explicit `-tol` must be finite and positive. `-acc low` selects 1e-6, and `-tol 1e-8` selects the 1e-8 setting used in the benchmark above. All are tested in BRISK's normalization of the DIMACS errors, which divides by 1 + Σ|b_i| and 1 + Σ|C_ij|; see [BENCHMARK_PLATO75.md](BENCHMARK_PLATO75.md), section 5.
* **Output.** `-x file` and `-y file` write X and y for an independent check (`tools/dimacs_check.py`). `-timelimit s` sets the time limit. After an automatic matrix-free attempt ends at reduced accuracy, the remaining-time check prices a direct retry at the configured GPU factorization rate when the Schur complement can run on that device. The block operations retain their CPU cost estimate.

## Environment variables

### Stage 2: the dense Schur complement on the GPU (on by default)

| variable | meaning |
|---|---|
| `CUSKY_GPU=0` | BRISK's CPU code everywhere; the log is then identical to BRISK's, apart from times |
| `CUSKY_GPU_MINM` | smallest Schur order sent to the GPU (default 1000) |
| `CUSKY_GPU_SOFTM` | below this order (the campaigns use 3000), the Schur complement stays on the CPU unless the GPU assembly takes it |
| `CUSKY_DEVICE` | the CUDA device (default 0) |
| `CUSKY_MV=cpu` | products with M on the host |
| `CUSKY_PIN=0` | do not page-lock the host M |
| `CUSKY_VERBOSE=1` | device summary at exit (`2`: one line per factorization) |

### Stage 3: assembling the Schur complement on the GPU (opt-in)

| variable | meaning |
|---|---|
| `CUSKY_GPUASM=1` | assemble M on the GPU when BRISK's estimate of an assembly's work reaches `CUSKY_GPUASM_MINFLOPS` (default 2e10; the campaigns use 5e10). Covers sparse SDP blocks, dense constraints, LP blocks and free-variable modes 2 and 3. `=2` always assembles on the GPU |
| `CUSKY_GPUASM_LARGEN`, `CUSKY_GPUASM_LARGEDIV` | with a block of order at least LARGEN (4096), the threshold is divided by LARGEDIV (5) |
| `CUSKY_GPUASM_NOHOST=1` | a device-assembled M stays on the device only (no host copy). Not with free variables or `CUSKY_MV=cpu` |
| `CUSKY_ASM_LIGHTSM`, `CUSKY_ASM_HEAVYMAXN`, `CUSKY_ASM_HBYTES`, `CUSKY_ASM_IL`, `CUSKY_ASM_LPMAX`, `CUSKY_ASM_GBYTES`, `CUSKY_ASM_BIGHEAVY` | routing limits; defaults in brackets below |
| `CUSKY_ASM_KERNEL`, `CUSKY_ASM_LIGHTNR`, `CUSKY_ASM_HB` | kernel variant (3 = light/heavy split), the light constraints' row limit (16), heavy batch size (64) |
| `CUSKY_ASM_TIMING=1` | GPU time per route and block at every assembly |
| `CUSKY_ASM_PROBE=1,8,16` or `all` | at those assemblies, also assemble on the GPU and compare with BRISK's M |

The routing limits' defaults:

* `CUSKY_ASM_LIGHTSM`: light-route staging, 24 KB.
* `CUSKY_ASM_HEAVYMAXN`: largest block order for the heavy route, 2,048.
* `CUSKY_ASM_HBYTES`: heavy batch memory, 4 GB.
* `CUSKY_ASM_IL`: interleaved gather, on.
* `CUSKY_ASM_LPMAX`: LP pair cap, 2e8.
* `CUSKY_ASM_GBYTES`: dense-constraint chunk, 2 GB.
* `CUSKY_ASM_BIGHEAVY`: product-entry cap for many-row constraints in large blocks, 64 · 4096².

### Stage 4: BRISK's dense block algebra on the GPU (opt-in)

| variable | meaning |
|---|---|
| `CUSKY_DENSE=1` | BRISK's large dense kernels on the GPU from block order `CUSKY_DENSE_MINN` (default 1000; the campaigns use 1024). The kernels: products, triangular solves, Cholesky, inverse, tridiagonalization, eigensolver, and the pattern product prod_pat |
| `CUSKY_DENSE_LZ=0` | keep the Lanczos operator of the step-length computation on the CPU |
| `CUSKY_DN_COLDFLOPS` | until another part has started CUDA, dense calls stay on the CPU until their total work reaches this (default 6e10 flops), so small problems never start CUDA |
| `CUSKY_ZSP=1` | the sparse-Z products (Z⁻¹ F_p R) on the GPU from order `CUSKY_ZSP_MINN` (1024); `CUSKY_ZSP_LDPAD=1` pads the leading dimension |
| `CUSKY_DENSE_PINNED=0`, `CUSKY_DENSE_CHUNK` | pageable instead of pinned transfers; chunk size (64 MB) |
| `CUSKY_PROF_DENSE=1`, `CUSKY_ZSP_TIMING=1`, `CUSKY_ZSP_PROBE=k` | timers per size class; sparse-Z timing; compute the first k sparse-Z products both ways and compare |

### Host-side changes and the policy option

| variable | meaning |
|---|---|
| `CUSKY_SORT=0` | restore BRISK's qsort in presolve (cuSKY's counting sort is bit-identical and faster) |
| `CUSKY_MFTRY_GPU=1` | **a policy change, off by default and reported separately.** BRISK's rule for trying the matrix-free method first prices the factored method's m³/3 at `CUSKY_MFTRY_RATE` (default 1e13 flop/s) when the Schur complement would be factored on the GPU |

### Testing and diagnostics

| variable | meaning |
|---|---|
| `CUSKY_INJECT_NOMEM`, `CUSKY_INJECT_FACTFAIL`, `CUSKY_INJECT_FLOATFAIL` | force the CPU fallback (no device room) or failed factorizations |
| `CUSKY_DN_INJECT=k`, `CUSKY_ASM_INJECT=k` | the k-th device operation of the dense offload, or the k-th block assembly, fails |
| `CUSKY_DUMP_DIR`, `CUSKY_DUMP_CALLS`, `CUSKY_DUMP_MAXM` | dump real Schur complements |

## Fallback behaviour

Every GPU path either completes, or hands the work back to BRISK's CPU code with a message in the log.

* **No room on the device.** The Schur complement is factored by BRISK on the CPU.
* **A failed factorization.** BRISK's own regularization ladder continues, exactly as on the CPU.
* **A device error in the GPU assembly.** BRISK assembles that M and every later one.
* **A device error in the Lanczos operator.** BRISK's CPU operator is used for the rest of the run.
* **A device that is broken for good.** The run stops at the backend's next call with a clear message.

These paths are tested by the injection switches above; the results are in [RESULTS.md](RESULTS.md) under "Failure recovery inside real runs" and "Failure handling of the round-2 paths".

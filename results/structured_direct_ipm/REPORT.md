# A structure-aware Newton path for cuSKY's Direct IPM (2026-11-23)

Branch `feat/structured-direct-ipm`, build **d11**. Reproduction: [README.md](README.md).

**In short.**

* **PLATO75, A against B: identical.** Every one of the 225 cells (75 instances × 1e-4, 1e-6, 1e-8) produced an identical log in both arms (times removed). The qualified counts are equal: node3 70/67/55 and sum 75/73/69 at 1e-4/1e-6/1e-8. SGM10 differs by less than 0.5 %, and the median time ratio B/A is 1.002–1.004, so on PLATO the path changes nothing.
  * The detector finds a chain in 8 instances (chs_5000, ros_2000, mater-6, broyden25, taha1b, cnhil10, cphil12, e_moment_stable_17_0.5_2_2). In none of them is the structured order cheaper than BRISK's, and no PLATO sparse factor is large enough for the GPU.
* **Trajectory SDPs (PushT, PushBox; this report only):** the path works where M is large and chained.
  * **PushT N = 10 and 20:** the structured order needs 11.6× and 12.6× fewer flops than BRISK's. Runs are 1.5–1.9× faster: 1.5–1.6× per iteration at N = 10 and 1.7–1.8× at N = 20, with nearly equal iteration counts.
  * **PushT N = 50, 80 and PushBox N = 300:** these exceed BRISK's fixed pattern cap, and the general path stops (exit 17). With the path they solve to node3 1e-4 and 1e-6.
  * **At 1e-4:** B qualifies all 10 instances under node3, A 6.
  * **At 1e-8:** only PushT N = 5 qualifies, in both arms.
* **The source of the gain** is the elimination order (fewer flops), not the GPU. On PushT N = 20 (ablation runs, §5.6) the 26 Schur factorizations take 108 s with the path off, 11 s with the structured order alone, and 3.8 s with the order and the GPU. The run totals are 338 s, 191 s and 193 s, because assembly, solves and BRISK's other sparse factorizations are untouched. The GPU on BRISK's order alone reaches 6.8 s and 253 s.
* **The checker fix** changes one historical verdict: cuSKY biomedP S8, node3, 1e-8, now passes.

## 1. What was built

cuSKY is BRISK 1.6.5's primal–dual interior-point method with GPU kernels. Every IPM iteration solves the Newton system through the Schur complement M = A W Aᵀ (m × m). BRISK factors a dense M with LAPACK, which cuSKY moves to cuSOLVER, and a sparse M with its own supernodal sparse Cholesky (`sparsechol.c`) on the CPU.

The new path changes how a **sparse** Schur complement is ordered and factored. It is switched on with `CUSKY_STRUCT=1` and is off by default.

* BRISK's presolve, iteration, step and regularization policies, stopping rules, postsolve and every other engine are untouched.
* With the switch off, the solver executes exactly the code of the Direct-IPM build d9 (section 2.2).
* Primary runs use the Direct IPM only (`CUSKY_DIRECT_ONLY=1`). Any other engine would stop the run with exit 17.

### 1.1 Structure detection, on the actual Newton coupling (`gpu/cusky_struct.c`)

M couples two constraints exactly when they share a PSD (or second-order) block or an LP column. BRISK builds M's pattern as the union of one clique per block and per LP column, the "hyperedges" (`schur_pattern`, solver.c). It leaves out dense LP columns, which it treats as a low-rank term. The detector works on these hyperedges and reads no file or instance name.

1. **Border.** Constraints in an outlying number of hyperedges form the border: more than max(16, 8 × the 99th percentile) hyperedges, with at most 256 border constraints. The constant monomial of a moment relaxation, for example, couples every block.
2. **Levels.** A breadth-first search over the hyperedges, linked through shared non-border constraints, starts from a pseudo-peripheral hyperedge (two sweeps) and runs per connected component.
3. **Classes.** A constraint whose hyperedges all lie at level l is *interior* to l. One whose hyperedges lie at levels l and l + 1 is on the *interface* R_l. Anything else is a violation.
4. **Check.** Every hyperedge at level l may contain only border constraints, interiors of l, and interfaces R_{l−1} and R_l.
   * When that holds, M restricted to the non-border constraints is block tridiagonal along the chain once the interiors are eliminated, and the border is a bordering block.
   * A structure counts as found only with no violation, no check failure, and a chain of at least 3 levels.

The result is printed as `cuSKY structure: ...`: levels, interiors, interfaces (count, widest), border, reduced dimension (interfaces plus border), violations and check failures.

### 1.2 The structured order: exact Schur condensation

The order eliminates the constraints in this sequence (perm[new] = old):

1. isolated constraints;
2. every interior, each ordered by AMD on its own induced pattern;
3. the interfaces in block-cyclic-reduction order: interface i = l + 1 by the number of trailing zero bits of i, then i, so the odd interfaces go first; each interface is ordered by AMD on its own pattern;
4. the border last.

BRISK's sparse Cholesky with this order performs the exact Schur condensation of the interiors onto the interfaces and border, S = H_RR − Σ_j F_jᵀ D_j⁻¹ F_j, using factors and triangular solves with no explicit inverse. It then performs block cyclic reduction on the interface chain. The triangular solves recover the interiors.

**Decision.** BRISK analyzes both its own order and the structured one, and the structured order is taken only when its symbolic flop count is strictly lower (`CUSKY_STRUCT_ORDER_FACTOR`, default 1.0). The structured analysis runs under a flop cap equal to BRISK's own count, so a worse order is abandoned early. The decision is printed: `cuSKY structure: order structured|BRISK's: ... flops ..., the same permutation yes|no`.

**A pitfall found in development.** BRISK's analysis honors a caller's order (`schol_set_perm`) only in its AMD branch. With `BRISK_AMD=1`, the default, BRISK's own ordering runs first and silently ignores the forced order. The structured analysis therefore sets `schol_set_amd(2)` around itself; this was fixed in build d11. Development builds x1–x3 and d10 compared BRISK's own order with itself, and their "structured" flop counts are not the structured order's (`dev/`).

### 1.3 The GPU numeric factorization (`gpu/cusky_spchol.cu`)

BRISK's symbolic analysis (order, supernodes, row lists, tree) is kept, and its numeric factorization of large factors runs on the GPU by the multifrontal method.

* **Fronts.** The front of supernode k is its panel (pnr × w, column-major) plus a trailing update matrix U_k ((pnr − w)²).
* **Extend-add.** The children's U are added into the parent's panel and U. The positions come from merging the child's rows into the parent's row list; any containment failure stops the GPU path. Children are added one child slot per kernel launch, in increasing child order, so the sums are deterministic and use no atomics.
* **Level schedule.** The fronts are factored level by level of the tree (height above the leaves):
  * small fronts (w ≤ 32, pnr ≤ 256): one kernel per level;
  * large fronts: cuBLAS on four streams.
* **Two-level blocking.** Strips of 256 columns. Inside a strip, 64-column diagonal blocks are factored by a shared-memory kernel that applies **BRISK's tiny-pivot rule** (`chol_tiny_blocked_f`):
  * a pivot below 10·tinypiv (or tinypiv for w ≤ 96) times its original diagonal is replaced by 1e128 and its column is zeroed, or kept at max(treg·d0, floor) when BRISK asks for that;
  * the rows below get trsm, and the strip's own columns get rank-64 updates;
  * the columns to the right get one rank-256 syrk/gemm;
  * finally U_k −= L_below L_belowᵀ by syrk.
* **The diagonal shift** of BRISK's regularization ladder is applied to the assembled diagonal before assembly, as BRISK's `fnode` does.
* **A pivot ≤ 0** without the tiny-pivot rule makes the GPU report "not positive definite". The same values then go to BRISK's CPU factorization, so the CPU's verdict decides.
* **Transfers.**
  * The assembled values (BRISK's `pmat`) are pinned in place once per analysis (`cudaHostRegister`; unpinned in `schol_free`) and uploaded with one DMA per factorization.
  * BRISK's host copy of the values into the factor's storage is skipped, and made only on a fallback.
  * The factor stays on the device. Its host copy is downloaded lazily, by the first CPU routine that reads it: every reader in sparsechol.c syncs first.
  * Before the device buffer holds another analysis's factor, the previous owner's factor is downloaded ("owner flush").
* **Solves.** Each supernode in sequence, by trsv/trsm, gemv/gemm and a scatter or gather kernel (deterministic). The one-column solve is captured in a CUDA graph.
* **Products with M.** BRISK's residual checks and PCG need y = M x and |M||x|. These run on the device from a copy of the factored values, by three deterministic kernels:
  * panel rows;
  * panel columns, one warp per column;
  * a fixed-order combine.

  They are used only while the host's values still equal the copy at every diagonal entry and at 1,024 other sampled entries. A re-assembly changes them, and BRISK does not otherwise change M between a factorization and its solves.
* **Eligibility.** The GPU takes a factor only if it has at least 1e11 flops (`CUSKY_SPGPU_MINFLOPS`) and at least 1e8 flops per supernode (`CUSKY_SPGPU_MINSN`).
  * These thresholds were set from the development runs on PushT N=5, 10, 20, PushBox N=200 and broyden25, and are the same for every problem.
  * Below them the 12-core CPU factorization was as fast or faster. PushBox's factors have thousands of small fronts, where per-front launches and per-supernode solves lose.
  * Signed (quasi-definite), dynamically pivoted and in-place factors always stay on the CPU.

### 1.4 Validation against the full Newton operator, and the fallback

* **BRISK's own test, unchanged.** Every solve computes r = rhs − M x with the full assembled M and refines by PCG (`schur_solve_`). This holds whether the factor came from the CPU or the GPU.
* **Automatic re-check (added).** When a solve on a GPU factor ends above 10× its target, the factor is recomputed on the CPU with the same shift and pivot rule, and the solve is repeated. The better result is kept. After 2 cases where the CPU factor was 10× better, the GPU path is switched off for the run. After 2 where it was not, the re-checks stop, since the system itself is the limit.
* **Fallback.** A device error, too little device memory, an unsupported layout or a non-positive pivot hands the same values to BRISK's CPU factorization. Every decision is counted in the log (`cuSKY sparse GPU: ...`).
* **Test modes**, not used in the campaign:
  * `CUSKY_SPGPU_CHECK=1` probes every GPU factor: b = M v, x = (LLᵀ)⁻¹ b, and the backward error |b − Mx|∞ / (|M||x|∞ + |b|∞) must be ≤ 1e-9, else the CPU refactors;
  * `CUSKY_SPGPU_VERIFY=1` computes the CPU factor as well and compares the factors entry by entry;
  * `CUSKY_SPGPU_MVCHECK=1` computes the CPU's product too.

### 1.5 The pattern cap

BRISK gives up on a sparse Schur factorization when M's pattern has more than 2e8 adjacency entries (`schur_pattern`, a fixed cap). It then needs the dense M (hundreds of GB to TB here), and the direct-only mode stops.

With `CUSKY_STRUCT=1`, and only when a chain was found, the cap becomes 2 × BRISK's memory-scaled fill cap: 2 × 1e8 × memory / 8 GB, at most 2.0e9 because of the analysis's 32-bit indices. On other problems BRISK's 2e8 stands, so no other problem is rerouted.

### 1.6 Complexity, with its conditions

Take a chain of L levels with interiors of at most n_I constraints, interfaces of at most r, and border b, with all of these fixed as L grows. Then:

* the structured factorization costs O(L · (n_I³ + n_I² r + r³) + b·(m b + …)) flops, which is O(L) for fixed sizes;
* the block cyclic reduction has ⌈log₂ L⌉ elimination levels on the interface chain, so its depth is O(log L) for fixed local sizes;
* the GPU's level schedule follows the elimination tree, so its sequential depth is the tree's height.

None of this holds when interfaces grow with L, as happens when the chordal extension merges stages, nor when the border grows. Nothing here is claimed beyond what the measured flop counts and times show. The GPU kernels do not reduce arithmetic; only the order does.

### 1.7 Switches and instrumentation

All switches are listed in `tools/apply_struct_hooks.py` and `website/src/content/docs/configuration.tsx`:

* `CUSKY_STRUCT`, `CUSKY_STRUCT_ORDER`, `CUSKY_STRUCT_ORDER_FACTOR`;
* `CUSKY_SPGPU`, `CUSKY_SPGPU_{MINFLOPS, MINSN, SOLVE, MV, LAZY, REGISTER, PINNED, SKIPCOPY, NB2, GRAPH, RECHECK, CHECK, VERIFY, MVCHECK}`;
* `CUSKY_ADJCAP`.

The log reports the following (parsed into `runs.csv`):

* detection and order lines;
* at exit, the GPU path's counters: factorizations on the GPU and their flops, upload/kernel/download times, solves, products with M, factor downloads and flushes, fallbacks by reason, re-checks;
* the plan: supernodes, tree levels, small and large fronts, panel and update-arena memory, device peak.

## 2. Validation of the implementation

### 2.1 Unit tests

**`tools/test_spgpu.c`** (26 checks; `tests/test_spgpu_d11_a100.txt`; earlier builds on the H200 in `tests/`). Each case builds a matrix through BRISK's own sparse Cholesky and factors it on the GPU and on the CPU:

* a 40-block chain with a border, unshifted and with shift 1e-8;
* the same chain made indefinite: the GPU reports it and the CPU decides;
* a random sparse pattern;
* a singular graph Laplacian under the tiny-pivot rule: 1 pivot dropped by both;
* three right-hand sides at once, against one at a time;
* the CUDA-graph solve repeated: the same bits;
* the product with M against an independent reference built from the entries: 1.7e-16;
* a changed diagonal entry, which must make the product follow the new values.

Solutions agree to 1e-15 relative (4e-14 for the singular case), log det agrees, and the tiny-pivot counts agree.

**The checker:** `tools/test_dimacs_check.py`, `test_dimacs_check_exact.py` and `test_dimacs_check_more.py` all pass (`tests/checker_unit_tests.txt`).

### 2.2 The path off reproduces the baseline

* **Development builds against d9** (dev/t1, t1_a100; each pair on the same node): build x1 with the path off against d9 on PushT N=5, PushBox N=20, broyden25, chs_5000 and theta12, on an A100 and on an H200. Logs (times removed), X and y were bitwise identical in all 5 cases on both GPUs. The same held for x3 against d9 on PushT N=5.
* **d11 by construction.** Every new code path in d11 is guarded by `cusky_gpu > 0` (set only by `CUSKY_STRUCT`/`CUSKY_SPGPU`), `cusky_struct_on()`, or a cap macro that returns BRISK's 2e8. With the switches off, the remaining additions are flag tests and one no-op call.
* **The campaign's A arm** is compared with the historical Direct-IPM logs of the same configuration in section 5. That campaign ran with `--mem=240G` and this one with 400G, so BRISK's memory-scaled limits differ. On biomedP the only difference is the printed `-ddmaxn2` budget of a skipped double-double endgame.

### 2.3 GPU factors in real solves

These checks used builds x3–d11 in `dev/`.

* **GPU against CPU factors.** In `CUSKY_SPGPU_VERIFY=1` runs, GPU and CPU factors of the same assembled M agree column-wise to 7e-16 (early iterations) up to 1e-4 (late, ill-conditioned iterations). The exception is a final tiny-pivot factorization of PushT N=10, where 873 against 793 pivots fell below 1e-13 of their original diagonals, a decision at rounding level. That factorization is the last of the run; both factors there are valid regularized factors.
* **Residual probes.** Backward errors of every GPU factor stayed at or below 1.05e-15 (PushT N=10 and 20, broyden25).
* **Products.** Over 293 products in a PushT N=20 solve (d11), the GPU's product with M differed from the CPU's by at most 1.8e-15 relative to max |M||x|.

## 3. The checker fix and its effect on earlier results

See `results/dimacs_checker_fix_2026-11-23/README.md`.

**The defect.** Until 2026-11-23 `tools/dimacs_check.py` summed ⟨C,X⟩, A_i(X) − b_i and the entries of C − A*(y) as running sums. On biomedP after facial reduction, err1 came out as 6.9e-8 where the exact value is 1.4e-11.

**The revision (sha256 ec828e9d…).**

* ⟨C,X⟩, A_i(X) − b_i and b′y are computed exactly and rounded once: TwoProduct plus `math.fsum`.
* C − A*(y) is accumulated in extended precision, with an a posteriori bound.
* SeDuMi free variables are read, with Z := C − A*(y) on every variable as the primary convention.
* Problems with many blocks are vectorized.

**Regression tests.**

* 380 cells against an independent exact recheck: ⟨C,X⟩ and b′y identical, 0 verdict changes.
* `test_dimacs_check_more.py`:
  * a dense cancelling constraint against exact rational arithmetic;
  * sparse duplicates;
  * zero norms;
  * PSD eigenvalue rounding;
  * values 1e-6 relative above and below 1e-4, 1e-6 and 1e-8.

**The full recheck of the historical artifacts** (job 63190159; `recheck/compare_hist.txt`): 951 cells, made of the PLATO75 cuSKY S4/S6/S8 and cuLoRADS L4/L5/L6/L8 checks (789) and the random-POP checks (162).

* **One verdict changes:** cuSKY S8 biomedP under node3 at 1e-8, from 6.93e-8 to 2.39e-9, which now passes.
* The corrected PLATO75 analysis (`recheck/plato75_corrected/`) therefore has view D (node3, 1e-8) with cuSKY **54** solved instead of 53, and SGM10 98.45 s instead of 105.16 s. Every other view and count is unchanged.
* The website's 75-instance numbers now come from this corrected analysis.

**Checker cost.** On PLATO75 the fixed checker takes a median 1.24× the old time per check (total 7,982 s against 6,860 s for 789 checks; at most 155 s, p_auss2_3.0). On random POP it takes 0.92×.

## 4. The campaign

**Design.**

* **Cells.** Every cell (instance, tolerance) ran both arms back to back on the same H200, in alternating order from item to item.
  * A: the path off.
  * B: `CUSKY_STRUCT=1`.
* **Configuration**, everything else equal (`bench/structured_direct_ipm/campaign.conf`):
  * the PLATO campaigns' GPU settings;
  * direct-only;
  * `-mixed 0`;
  * `-tol 1e-4/1e-6/1e-8` (BRISK's stopping rule, unchanged);
  * 12 cores pinned on the GPU's NUMA node;
  * the solver's limit 3,600 s and the outer limit 4,500 s.
* **Timing.** The first run of each arm is the verification run, which writes X and y. Arms faster than 60 s ran twice more, and the cell's time is the median wall time.
* **Checking.** Every verification run's X and y were checked independently on the original data with Z := C − A*(y), in both normalizations (checker sha256 ec828e9d…, `checks/CHECKER_SHA256.txt`).

**Scale.**

* 85 instances × 3 tolerances × 2 arms = 510 cells:
  * 75 PLATO75 instances (the verified files, `inputs.json`);
  * PushT N = 5, 10, 20, 50, 80;
  * PushBox N = 20, 50, 100, 200, 300.
* 501 checks: the 9 A cells that stopped at the pattern cap have no solution.
* 9 jobs on 9 H200 nodes (`hardware.json`: driver 610.57.04, Xeon Platinum 8480CL), 6.24 GPU-hours.
* The ablations took 1.26 GPU-hours (1 job). Development took 0.95 GPU-hours (H200 0.6, A100 0.17, gpu_test 0.19; `dev/`).

**The trajectory SDPs.** These are SPOT fa76c71's Python examples, `pushT_Python.py` and `pushBox_Python.py`, as shipped, with only N changed: SOS relaxation, κ = 2, CS = MD, TS = NON, generated by `bench/spot_horizons/generate.py`.

* They are not claimed to equal the MIST paper's SDPs, whose settings are not stated.
* All have free variables (K.f from 9,653 to 235,696), which BRISK splits.
* They appear in this report only, never on the website.

## 5. Results

The tables are generated from the CSVs by `bench/structured_direct_ipm/report_tables.py` (`report_tables.md`). The plots are in `plots/`.

### 5.1 PLATO75: baseline against improved

| accuracy | node3 A | node3 B | sum A | sum B | SGM10 node3 A → B (s) | SGM10 sum A → B (s) | qualified in both, node3: SGM10 A → B (s) |
|---|---|---|---|---|---|---|---|
| 1e-4 | 70 | 70 | 75 | 75 | 16.1 → 16.1 | 7.23 → 7.26 | 70: 6.98 → 7.00 |
| 1e-6 | 67 | 67 | 73 | 73 | 25.4 → 25.5 | 11.5 → 11.6 | 67: 7.89 → 7.94 |
| 1e-8 | 55 | 55 | 69 | 69 | 95.3 → 95.5 | 22.0 → 22.1 | 55: 9.55 → 9.60 |

* SGM10 uses s = 10 s. An attempted cell that did not qualify counts 10,800 s, PLATO's penalty. No cell was missing, and none was excluded.
* **Every cell ended normally**: no direct-only stop and no time-out in either arm.
* **Log comparison** (`log_comparison.txt`, `bench/structured_direct_ipm/compare_ab.py`):
  * B's log equals A's in **225 of 225** cells, with times and cuSKY's own lines removed. The iterations, status, errors and objectives are the same, so on PLATO the path does not change any computation.
  * A's log equals the historical Direct-IPM campaign's log of the same configuration in 212 cells. The other 13 differ only in the printed double-double budget (`-ddmaxn2`, memory-scaled: 240G then, 400G now), so with that value masked all 225 are identical.
* **Time.** The median per-instance ratio B/A is 1.002 (1e-4), 1.004 (1e-6) and 1.003 (1e-8), with a range of 0.93–1.27. The tail is detection and analysis overhead on sub-second instances; e_moment_stable_17_0.5_2_2 at 1e-8, for example, took 0.79 s → 0.98 s.
* **Qualified counts.** The A counts equal the PLATO75 Direct-IPM campaign's, Z reconstructed, with the fixed checker: 70/67/55.

### 5.2 Where the structured path applies on PLATO75

The detector found a chain in 8 of the 75 instances, the same at every tolerance (`report_tables.md`, Table 2):

* **chs_5000** (2,500 levels), **ros_2000** (1,999 levels), **mater-6** (78 levels, border 3): BRISK factors these sparsely, and its own order already costs little (6.3e7, 2.0e6 and 5.4e8 flops). The structured order, which eliminates whole interiors first and the interfaces in cyclic-reduction order, needs more and was abandoned at BRISK's flop count.
* **broyden25** (4 levels): the structured permutation equals BRISK's, so nothing to take.
* **taha1b, cnhil10, cphil12, e_moment_stable_17_0.5_2_2:** BRISK uses the dense Schur complement, so there is no sparse factor to reorder.

No PLATO75 sparse factor reaches the GPU thresholds: the largest is broyden25's, 2.7e10 flops. The other 67 instances have no chain, or never build the sparse pattern.

### 5.3 PushT and PushBox (research report only)

`report_tables.md`, Table 3. Status is BRISK's own; node3 and sum are the independent check.

| problem | 1e-4: A → B | 1e-6: A → B | 1e-8: A → B | structured order (flops, B vs BRISK's) |
|---|---|---|---|---|
| PushT N=5 | OPT 10.1 s → OPT 10.9 s; 6.6e-7 both | OPT 19.8 → 20.4; 3.3e-9 | OPT 27.2 → 27.8; 2.0e-10 | the same permutation (1.7e10) |
| PushT N=10 | OPT 78 → OPT 52; 5.0e-7 / 5.2e-7 | RED 135 → RED 84; 6.8e-6 / 3.0e-5 | ND 133 → ND 84; 6.8e-6 / 3.0e-5 | taken: 6.1e10 vs 7.1e11 |
| PushT N=20 | OPT 273 → OPT 140; **1.3e-4 / 1.7e-5** | RED 340 → RED 198; 1.3e-4 / 6.3e-6 | ND 342 → ND 195; 1.3e-4 / 6.3e-6 | taken: 1.4e11 vs 1.8e12; GPU |
| PushT N=50 | stop (cap) → OPT 270; 2.3e-5 | stop → OPT 404; **4.8e-7** | stop → RED 404; 4.8e-7 | taken: 3.8e11 vs 1.2e12; GPU |
| PushT N=80 | stop → OPT 464; 2.0e-5 | stop → OPT 588; **9.5e-7** | stop → RED 617; 9.5e-7 | taken: 6.4e11 vs 8.1e11; GPU |
| PushBox N=20 | OPT 7.3 → 7.6 | OPT 10.1 → 10.7 | RED 10.3 → 10.5 | taken: 2.7e9 vs 3.0e9 |
| PushBox N=50 | OPT 17.8 → 19.5 | OPT 25.2 → 27.1 | RED 25.5 → 27.0 | taken: 6.8e9 vs 7.6e9 |
| PushBox N=100 | OPT 39.1 → 39.6 | OPT 54.3 → 57.4 | RED 54.7 → 57.2 | taken: 1.4e10 vs 1.5e10 |
| PushBox N=200 | OPT 85.1 → 86.4 | OPT 115 → 89 | RED 121 → 89 | taken: 2.8e10 vs 3.1e10 |
| PushBox N=300 | stop (cap) → OPT 128; 1.1e-5 | stop → OPT 180; 2.2e-7 | stop → RED 183; 2.2e-7 | taken: 4.1e10 vs 4.7e10 |

OPT: OPTIMAL. RED: SOLVED TO REDUCED ACCURACY. ND: NUMERICAL DIFFICULTIES. Stop: the direct-only stop (exit 17), when the pattern exceeds BRISK's 2e8 cap and the dense M (439 GB – 1.4 TB) does not fit. Errors are node3 max |DIMACS|, A / B.

**Qualified under node3 (sum in brackets):**

| accuracy | A | B |
|---|---|---|
| 1e-4 | 6 (7) | **10 (10)** |
| 1e-6 | 5 (5) | **8 (8)** |
| 1e-8 | 1 (1) | 1 (1) |

* **SGM10 node3,** with unqualified cells at 10,800 s: 364.6 s → 68.4 s (1e-4), 681 s → 237 s (1e-6), 6,121 s → 6,131 s (1e-8; both arms mostly penalties).
* **Qualified in both arms,** node3: 6 instances at 1e-4 (SGM10 29.8 → 28.4 s), 5 at 1e-6 (34.2 → 33.5 s), 1 at 1e-8. Those are the small instances where the path changes little. PushT N=20 is not in the 1e-4 set, because A's 1.3e-4 fails node3.
* **Per iteration** (`cells.csv`):
  * PushT N=10: 3.01 → 1.99 s at 1e-4, 4.03 → 2.54 s at 1e-8, with equal iteration counts.
  * PushT N=20: 7.79 → 4.37 s and 8.77 → 5.13 s.
  * PushBox N=200: 2.93 → 3.09 s and 3.03 → 3.05 s. B's 1.3–1.4× there at 1e-6 and 1e-8 comes from 29 iterations instead of 40: a different path through an ill-conditioned problem, not a faster iteration.
* **Small PushBox instances** (N ≤ 100) are 1–9 % slower with the path. The order saves about 10 % of the factor's flops; detection and the second analysis cost more.

### 5.4 General against structured: where the time goes

At 1e-8 (`report_tables.md`, Table 4; seconds):

| | total | Schur assembly | Schur factorizations | Schur solves | all sparse factorizations | peak RSS | GPU peak |
|---|---|---|---|---|---|---|---|
| PushT N=10 A | 132 | 17.5 | 44.3 (26) | 26.2 | 59.4 (50) | 6.6 GB | 0 |
| PushT N=10 B | 83 | 19.0 | 4.8 (26) | 18.3 | 17.9 (47) | 4.8 GB | 0 |
| PushT N=20 A | 340 | 47.9 | 109 (26) | 60.4 | 148 (59) | 14.1 GB | 0 |
| PushT N=20 B | 193 | 46.5 | 3.7 (26, GPU) | 45.6 | 43.9 (59) | 9.8 GB | 3.9 GB |
| PushT N=50 B | 400 | 136 | 7.8 (28, GPU) | 44.6 | 41.7 (80) | 22.9 GB | 8.9 GB |
| PushT N=80 B | 611 | 230 | 13.2 (31, GPU) | 63.1 | 56.3 (74) | 40.3 GB | 14.6 GB |
| PushBox N=300 B | 177 | 33.9 | 4.4 (26) | 19.9 | 10.3 (80) | 12.4 GB | 0 |

* **The order removes the Schur factorization as the bottleneck.** On PushT N=20 the 26 Schur factorizations take 109 s with BRISK's order on the CPU, 11.3 s with the structured order on the CPU (ablation, §5.6), and 3.7 s with the structured order on the GPU.
* **What is left.**
  * The CPU Schur assembly: 24–38 % of B's time on PushT.
  * The solves with BRISK's residual checks and PCG.
  * **BRISK's other sparse factorizations**, outside the Newton (Schur) path. The largest is the signed, in-place system of the free variables used in polishing and restoration: m + n_f = 64,189 for PushT N=10, 3.6e11 flops each. The path does not touch them.
* **The GPU's share.** Factorization kernels plus upload total 3.0 s (N=20) to 12.2 s (N=80) per run. Device memory peaks at 14.6 GB, and host memory falls with the smaller factor.
* **Flop growth.** The structured order's flops grow about linearly with the horizon: 6.1e10, 1.4e11, 3.8e11 and 6.4e11 for N = 10, 20, 50, 80, i.e. about 6–8e9 per stage. That is consistent with the O(N) bound for (nearly) fixed interface sizes; the widest interface is 7,364 at N = 10 and 6,022 at N = 20, 50, 80. BRISK's own order is irregular: 7.1e11, 1.8e12, 1.2e12, 8.1e11.

### 5.5 Memory

* **PLATO75:** the median peak RSS is 0.94–0.96 GB in both arms, and the largest GPU peak is 63.7 GB in both arms (the dense path; unchanged).
* **Trajectory SDPs:** see Table 4. B's host memory is lower where the order shrinks the factor (PushT N=20: 14.1 → 9.8 GB). The largest B run, PushT N=80, used 40.3 GB of host memory and 14.6 GB on the device.

### 5.6 Ablations

`report_tables.md`, Table 5: one component off at a time, `-tol 1e-8`, one run each, on the same kind of node; PushT N=20 unless stated.

These are single runs on ill-conditioned problems, so totals mix per-iteration costs with path changes; read the per-iteration times.

| variant (PushT, 1e-8) | time s | its | s per it | Schur factorizations s (calls) | Schur solves s | GPU upload / kernels s |
|---|---|---|---|---|---|---|
| N=20, path off (A) | 337.9 | 39 | 8.66 | 107.9 (26) | 59.7 | – |
| N=20, order and GPU off (detection and cap only) | 337.9 | 39 | 8.66 | 107.8 (26) | 59.7 | – |
| N=20, GPU only (BRISK's order) | 253.2 | 45 | 5.63 | 6.8 (26) | 70.9 | 1.75 / 4.25 |
| N=20, structured order only (CPU) | 191.2 | 37 | 5.17 | 11.3 (28) | 40.2 | – |
| **N=20, full path** | 193.3 | 38 | 5.09 | 3.8 (26) | 45.7 | 0.64 / 2.45 |
| N=20, full, CPU products with M | 200.5 | 39 | 5.14 | 3.9 (28) | 52.4 | 0.66 / 2.58 |
| N=20, full, CPU triangular solves | 194.7 | 39 | 4.99 | 4.2 (30) | 44.3 | 0.73 / 2.76 |
| N=20, full, pageable transfers (no pinning, no staging) | 199.8 | 38 | 5.26 | 6.9 (26) | 46.4 | 3.45 / 2.42 |
| N=20, full, values not pinned in place (staged) | 197.1 | 38 | 5.19 | 4.6 (26) | 46.2 | 1.00 / 2.40 |
| N=20, full, factor downloaded every time | 195.5 | 38 | 5.15 | 4.7 (26) | 46.3 | 0.65 / 2.40 |
| N=20, full, host copy of the values kept | 196.7 | 38 | 5.18 | 4.7 (26) | 46.3 | 0.66 / 2.40 |
| N=20, full, one-level blocking (64 columns) | 194.8 | 38 | 5.13 | 4.3 (26) | 44.1 | 0.64 / 2.60 |
| N=20, full, no CUDA graph | 197.0 | 38 | 5.18 | 4.3 (26) | 46.3 | 0.64 / 2.41 |
| N=20, full, no CPU re-check | 211.8 | 42 | 5.04 | 4.5 (28) | 47.5 | 0.69 / 2.59 |
| N=10, full path (below the GPU threshold) | 83.0 | 33 | 2.51 | 4.8 (26) | 18.3 | – |
| N=10, GPU only (BRISK's order, 7.1e11 flops) | 82.4 | 32 | 2.57 | 5.2 (26) | 23.5 | 0.83 / 2.07 |
| N=50, full path | 408.3 | 46 | 8.88 | 8.2 (28) | 45.4 | 1.71 / 5.40 |
| N=50, structured order only (CPU) | 373.4 | 39 | 9.57 | 27.3 (27) | 38.4 | – |
| N=50, GPU only (BRISK's order, 1.2e12 flops) | 362.2 | 43 | 8.42 | 9.0 (27) | 48.9 | 2.28 / 5.21 |

**What the ablations show.**

* **Either change alone removes the factorization bottleneck,** with a 1.5–1.7× gain per iteration on PushT N=20:
  * the structured order on the CPU cuts the 26 Schur factorizations from 108 s to 11 s by arithmetic (12.6× fewer flops);
  * the GPU on BRISK's order cuts them to 6.8 s by speed.
* **Together they add little,** because the rest of the iteration then dominates: assembly, solves and other factorizations.
* **At N=50 the three variants are within 15 % per iteration** (8.4–9.6 s). The GPU factorization of BRISK's 1.2e12-flop factor (9.0 s for 27) is as fast as the structured factor's (8.2 s for 28), and the totals differ mainly by iteration count (39–46).
* **The GPU-engineering components each change N=20's total by at most 4 %.** Their direct effects show at the component level:
  * pinning in place against pageable transfers: upload 3.45 s → 0.64 s;
  * GPU products with M: solves 52.4 s → 45.7 s;
  * the other switches are within noise.
* **No CPU re-check:** that run took 42 iterations instead of 38, a different path; it says nothing about the re-check's cost.
* **The structured order matters most where the GPU is not used:** factors under 1e11 flops (PushT N=10) and small fronts (PushBox), and in the absence of a GPU.

### 5.7 Plots

`plots/` holds:

* `plato_qualified.png`: qualified counts, A against B, both normalizations;
* `plato_ratio_S4/S6/S8.png`: per-instance B/A times;
* `plato_profile_S4/S6/S8.png`: matched-accuracy performance profiles;
* `traj_time.png` and `traj_accuracy.png`: time and max |DIMACS| against the horizon. An × marks a cell the arm could not run, the direct-only stop at the pattern cap after 7–37 s; it is drawn at 3,600 s and is not a time-out.

## 6. Unexpected failures, and their reasons

* **Campaign runs.** None crashed or timed out. The only failures are the 9 A cells that stopped at BRISK's pattern cap (PushT N=50, 80 and PushBox N=300 at every tolerance). There the dense Schur complement would need 439 GB – 1.4 TB, and the direct-only mode forbids BRISK's first-order fallback.
* **Development** (`dev/`; none of it is in the campaign build):
  * BRISK's analysis ignored the forced structured order outside its AMD branch. Every "structured" flop count of builds x1–x3 and d10 is BRISK's own order; fixed in d11 by `schol_set_amd(2)`.
  * The GPU hook first sat before BRISK built the tree, so the first factorization of each matrix always went to the CPU (x1; fixed in x2).
  * Pageable transfers ran at 8–15 GB/s and made the GPU path slower than the CPU on mid-sized factors. Fixed by pinning the assembled values in place (about 40 GB/s on the H200) and by lazy factor downloads.
  * The GPU product test first failed for two reasons. Its own reference summed |v| over repeated entries. Separately, a single changed diagonal entry escaped the 1,024-entry sample guard; that guard now covers every diagonal entry (x6).
  * On factors with thousands of small fronts (PushBox, 2,064 supernodes), the GPU factorization and per-supernode GPU solves were slower than the 12-core CPU, hence the eligibility thresholds.
  * In the last, nearly singular factorization of PushT N=10, the GPU and CPU factors dropped different pivot sets under BRISK's tiny-pivot rule: 873 against 793 pivots below 1e-13 of their original diagonals. This is a decision at rounding level.

## 7. Limitations, confidence, and hypotheses not proven

* **Applicability.** Few PLATO75 instances factor a sparse Schur complement, and in none of those is a chain-aware order cheaper than BRISK's. The path's measured benefit is confined to large chained problems: here, the trajectory SDPs.
* **The thresholds were set from the development runs.** The GPU thresholds (1e11 flops, 1e8 per supernode) came from runs on PushT N=5, 10, 20, PushBox N=200 and broyden25. These overlap the benchmark set, which makes the thresholds optimistic for those instances. The order rule (strictly fewer flops) and the cap rule were fixed in advance and involve no tuning.
* **Noise and ill-conditioning.** Cells over 60 s ran once. Several trajectory cells end with NUMERICAL DIFFICULTIES in both arms, and on such problems any rounding change alters the iteration count (PushBox N=200: 29 against 40). Speed-ups of single cells therefore mix per-iteration gains with path changes; the per-iteration times and the ablations separate them.
* **Inputs.** The trajectory SDPs are SPOT's examples as shipped (CS = MD). With minimum-degree chordal extension their interfaces are wide (up to 6,022 constraints). The MIST paper's own formulation, with interfaces of shared-state monomials, was not available, and its timings are not comparable. The 3D pendulum was not part of this brief and was not run.
* **Not covered:**
  * BRISK's other sparse systems (the signed free-variable system, now the largest factorization on PushT);
  * the Schur assembly, on the CPU;
  * signed or in-place factors on the GPU;
  * second-order cones and low-rank terms beyond BRISK's own handling.
* **Complexity claims** (§1.6) hold only for fixed local sizes. The measured flops are consistent with O(N) for PushT; the O(log N) depth applies to the block cyclic reduction among interfaces. The measured chains have 14, 29 and 44 levels at N = 20, 50, 80, and the GPU's level schedules 31, 48 and 57; both grow with N because the interiors' own trees are deeper than log N.
* **Identity of the off path.** It is shown bitwise (logs, X, y) on 5 development cases, and by logs on all 225 PLATO cells (against B) and on 235 cells (against the historical runs; 13 differ only in a memory-scaled budget). X and y were compared bitwise only in the development cases.
* **Hypotheses not tested:**
  * that a structure-aware order for the free-variable system would give similar savings;
  * that the GPU path would help on factors larger than PushT N=80's;
  * that a sequential (Thomas) interface order would beat BRISK's on chains of tiny blocks like chs_5000.

## 8. The questions of the brief

**1. Does the structure detector correctly recognize suitable Newton systems, including temporal chains?**

Yes, on every system it was given here, judged by the structure's own check rather than by names.

* **Trajectory SDPs:** it found the temporal chain in all 10:
  * PushT: 7–44 levels, interfaces up to 7,364 constraints;
  * PushBox: 24–304 levels, interfaces up to 1,157 constraints;
  * a border of 1 constraint (the constant monomial), no violations, no check failures.
* **PLATO75:** it found chains in 8 instances whose Newton couplings are chains:
  * chs_5000 and ros_2000 (2,500 and 1,999 levels);
  * mater-6 (78 levels, border 3);
  * broyden25, taha1b, cnhil10, cphil12, e_moment_stable_17_0.5_2_2.
* **No chain** was reported for the other 67 (for example theta, max-cut and the quantum-chemistry instances).

Recognizing a chain is not the same as benefiting from it. The structured order was cheaper than BRISK's only on the trajectory SDPs (§5.2, §5.3).

**2. Which PLATO cases benefit or regress, and why?**

None benefit, and none regress in outcome.

* All 225 cells give identical logs in both arms, with the same counts: node3 70/67/55, sum 75/73/69.
* Most instances never factor a sparse Schur complement: the dense GPU path serves them, and the path does not apply.
* Where a chain exists, BRISK's own order is already as cheap (identical for broyden25) or cheaper (chs_5000, ros_2000, mater-6), and no factor reaches the GPU thresholds.
* The only regression is time: detection and the extra analysis add up to about 0.5 s (chs_5000) and 24 % on the sub-second e_moment_stable_17_0.5_2_2. The median B/A ratio is 1.002–1.004.

**3. What are PushT and PushBox speedups and accuracy at each horizon and target?** (This report only; not on the website.)

See §5.3, which gives every cell with its node3 and sum errors.

* **PushT N = 10 and 20:** 1.5–1.9× faster at every tolerance.
* **PushT N = 50 and 80, and PushBox N = 300:** solved only with the path (A stops at BRISK's pattern cap). They are OPTIMAL at 1e-4 and 1e-6, with node3 errors 1.1e-5 to 2.3e-5 at 1e-4 and 2.2e-7 to 9.5e-7 at 1e-6. At 1e-8 BRISK ends with reduced accuracy (node3 2.2e-7 to 9.5e-7).
* **PushBox N = 20–100:** 0.91–0.99×, the overhead.
* **PushBox N = 200:** 0.98× at 1e-4, and 1.3–1.4× at 1e-6 and 1e-8 through fewer iterations.
* **PushT N = 5:** unchanged.
* **Qualified under node3 at 1e-4/1e-6/1e-8:** A 6/5/1, B 10/8/1. With the sum normalization: A 7/5/1, B 10/8/1.

**4. How do the general and structured Direct IPM paths differ in wall time, assembly, factorization and memory?**

See §5.4–5.6.

* **Assembly:** the same, on the CPU.
* **Schur factorization:** 9–28× less time on PushT (N = 10: 44 s → 4.8 s on the CPU; N = 20: 108 s → 3.8 s with the GPU), from the order (11.6× and 12.6× fewer flops) and the GPU. Wall time per iteration falls 1.5–1.8×.
* **The rest:** solves, assembly and BRISK's other sparse systems then dominate.
* **Memory:**
  * host memory falls with the smaller factor (PushT N = 20: 14.1 → 9.8 GB);
  * GPU memory up to 14.6 GB (PushT N = 80);
  * PLATO75 is unchanged: median host 0.94–0.96 GB, GPU peak 63.7 GB on the dense path.

**5. What additional improvements were implemented, and what do their ablations show?**

Implemented:

* GPU triangular solves, with a CUDA graph;
* GPU products with M for BRISK's residual checks, guarded by sampling;
* values pinned in place and uploaded with one DMA;
* a lazy host copy of the factor;
* BRISK's copy of the values skipped;
* two-level blocking;
* deterministic child-slot extend-add;
* the CPU re-check;
* the memory-scaled pattern cap.

What the ablations show (§5.6):

* The structured order and the GPU each give 1.5–1.7× per iteration on PushT N = 20, and together little more.
* Each GPU-engineering component is worth at most about 4 % of the total there. At the component level: pinning cuts the upload 5×, and the GPU products cut the solves by 13 %.
* The cap is the only reason PushT N = 50, 80 and PushBox N = 300 run at all.

**6. How many PLATO instances qualify at S4/S6/S8 under node3 and sum, before and after improvements?**

* Before (A) and after (B), node3: 70, 67, 55.
* Before and after, sum: 75, 73, 69.
* No cell changed.

**7. Did the numerical checker fix change any previously reported results?**

One verdict, out of 951 historical cells: cuSKY's biomedP at S8, node3, 1e-8, went from 6.93e-8 to 2.39e-9 and now passes.

* PLATO75 view D (node3, 1e-8) becomes 54 solved instead of 53, with SGM10 98.45 s instead of 105.16 s.
* The reduced-problem study's correction (54 → 55 for the Direct-IPM count) already used exact values.
* Every other change stays on the same side of every threshold. The largest is G48_mb at S8, node3, 2.99e-10 → 2.25e-11 (§3).

**8. Is final solution accuracy still independently validated using reconstructed Z = C − A*(y)?**

Yes. Every one of the 501 solutions was checked from the original problem file and the returned X and y, with Z := C − A*(y), in both normalizations, by the fixed checker (sha256 ec828e9d…).

* No result uses the solver's native or lifted Z, and none uses BRISK's printed errors.
* By construction err3 = 0, so dual feasibility rests on err4, the smallest eigenvalue of that Z. That is not a proof about the solver's internal slack.

**9. What limitations remain for general SDPs and other presolve transformations?**

See §7.

* The path covers only BRISK's sparse Schur complement after BRISK's presolve. It runs on whatever the presolve produced (symmetry, facial reduction, chordal conversion, free elimination, dual form) and does not change it.
* Not covered:
  * dense Schur complements (most PLATO instances);
  * signed or in-place factors, such as the free-variable system;
  * the Schur assembly;
  * matrix-free or low-rank engines, which direct-only excludes anyway.
* The structured order is a fixed chain-condensation order. It loses to BRISK's AMD order on chains of tiny blocks and on stage-merging chordal extensions (PushBox gains only about 10 %).
* The GPU thresholds were set from development runs that overlap the benchmark.

**10. Did the website update include PLATO results ONLY and remove just the group-name text while retaining Harvard references, links, logo, and truthful attribution?**

Yes.

* **PLATO results only.** The new A/B section, data files (`structured75.json` and `.csv`) and text cover PLATO75 only.
  * The export refuses any non-PLATO row.
  * The e2e test checks every page, in both themes, for "PushT"/"PushBox" in text, titles, alt and aria labels and meta tags: 0 found.
  * The built bundle (`out/`, `data/`, `public/`) contains neither name, in text or binary files.
* **The group name.** The visible text "Computational Robotics Group" / "Harvard Computational Robotics Group" was removed from the hero, footer, About page, research page, search index, and the logo's alt and aria text.
  * The group website link is kept, relabeled "research group website".
  * Harvard SEAS, Harvard University and the school's name are kept.
  * The logo image is unchanged (sha256 de990fbd…).
  * The phrase remains only in one source-code comment, which is not rendered.
* **Checks.** The 75-instance numbers now come from the fixed checker. The site was built, type-checked and link-checked, and the e2e suite passed 190 of 190 checks. Nothing was deployed.

**11. What is the feature branch, final commit SHA, and PR URL for my review?**

The branch is `feat/structured-direct-ipm`. The final SHA and the pull-request link are in the PR description and the session's final message; this file is committed before the last commit.

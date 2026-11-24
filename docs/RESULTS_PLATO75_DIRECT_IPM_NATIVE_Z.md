# Direct IPM only, with the native dual slack: cuSKY on PLATO's 75 instances

**Status: complete** (2026-11-18). All 300 cells ran (75 instances × 4 configurations), on H200, build d4. The numbers below come from the measured runs and the independent checker.

The question: does BRISK's presolve followed by its factored primal-dual interior-point method alone, verified with the solver's own dual slack Z, improve cuSKY's accuracy, speed, reliability and reach, compared with its earlier dispatch and with cuLoRADS 1.1.0?

| | |
|---|---|
| Branch | `Direct-IPM`, from `main` at c2fb4463fb74befce02e2ad2a9bf54dd689c3ca8 |
| Brief | `experiments/Direct_IPM_experiment_prompt.txt` |
| Protocol of the 75-instance comparison | [BENCHMARK_PLATO75.md](BENCHMARK_PLATO75.md); the historical results, unchanged, are in [RESULTS_PLATO75.md](RESULTS_PLATO75.md) |
| New material | `bench/plato75_direct/`, `results/plato75_direct_ipm_native_z/` |

## 1. The direct-only mode (`CUSKY_DIRECT_ONLY=1`)

`tools/apply_direct_hooks.py` adds the mode to the generated sources. Off by default: without the variable the solver is unchanged; build d4 reproduces the campaign's b33 line for line, `test_direct_only` T1.

What the mode keeps:

* **The only optimization engine** is BRISK's primal-dual interior-point method with a factored Schur complement:
  * infeasible start or the homogeneous self-dual embedding;
  * HKM or NT direction;
  * its regularization, best-iterate retention, polishes and end phases;
  * cuSKY's GPU Schur assembly and factorization, and BRISK's CPU factorization when M does not fit on the device.
* **BRISK's presolve and its automatic decisions** are unchanged:
  * facial reduction, symmetry and *-algebra reductions;
  * chordal conversion, dependent rows, free-variable elimination;
  * the dual form, the trace bound and the postsolve.

What it prevents:

1. **Engine options.** These options are forced off: `-mftry 0 -mfipm 0 -bm 0 -fom 0 -fomrace 0 -fombound 0 -lralm 0 -crossover 0 -conesolver 0`, and dual scaling. A run that asks for another engine explicitly (for example `-fom 1`, `-mftry 1`, `-bm -1`, `-dual`, `-prec`) stops before reading the file.
2. **The "does not fit" restarts.** BRISK has three places that return code 4 when the dense Schur complement exceeds half the memory limit, and every handler of that code turns the first-order engine on, **even with `-fom 0`**. In the mode, the run stops there with the reason. Inside a re-solve, after an interior-point result exists, the re-solve is declined (BRISK's code 5) and the first result is kept.
3. **Tripwires.** The first statement of every other engine stops the run:
   * the first-order engine, the matrix-free IPM, the dual-scaling methods;
   * Burer-Monteiro and its IPM variant, the low-rank ALM;
   * the high-precision method, the SDP crossover;
   * the SOCP solver, the LP IPM.

   The `.mps`, `.qps` and `.cbf` routes stop as well.

A stop prints `status: DIRECT-ONLY FAILURE (<reason>)` and exits with code 17. The run then counts as a direct-only failure.

What the mode does not change: BRISK's stopping rule. `-tol` still sets the tolerance of BRISK's sum-normalized measures.

The tests, `bench/plato75_direct/test_direct_only.sbatch`, all passed: 42 of 42 checks on build d4, job 61881997.

| Test | What it shows |
|---|---|
| T1 | Mode off reproduces b33, 8 problems |
| T2 | Mode on gives the same log where BRISK already runs the IPM |
| T3 | theta12: no matrix-free attempt |
| T4 | G48mc: no Burer-Monteiro |
| T5 | The forced "does not fit" path: BRISK restarts with the first-order engine; the mode stops |
| T6 | 14 conflicting options stop; their 0 forms are accepted |
| T7 | `.mps`, `.qps`, `.cbf` and a SeDuMi file without semidefinite blocks stop |
| T8 | truss1 and band120 (all blocks of order ≤ 2): the IPM instead of BRISK's SOCP route, same optimum |

## 2. The native dual slack (`CUSKY_ZNATIVE=<file>`)

### Why `-z` is not it

BRISK's `-z` writes C − A'y on the problem as read: a reconstruction (`main.c`, "Z = C - A'y on the original data").

There is a second trap. BRISK's end steps, the polishes, keep y and recompute Z = C̃ − Ã'ỹ on the solved problem. A polished point's own "Z" is therefore also a reconstruction.

### What is exported

`tools/apply_znative_hooks.py` exports the Z that the interior-point method maintained for the point whose y is returned:

* **Snapshots.** The solver keeps copies of every point the end steps can return, each with its own y and its own Z:
  * the final iterate (X/τ, y/τ, Z/τ after the embedding);
  * the best iterate, when BRISK stored it;
  * the restoration candidate;
  * the double-double end phase's point and the augmented-system end phase's point, taken before any polish.
* **Matching.** At the output, the returned y is compared bit for bit with the snapshots' y. The matching snapshot's Z, times BRISK's internal scale cs and symmetrized (as X is), is the native Z. If the returned X is that point's X after a polish, the metadata says so.
* **No match.** The native Z is unavailable, and nothing is written in its place.
* **Free pairs.** In the self-dual embedding's native free-variable mode, both slots of a split pair have z = 0. BRISK overwrites them with a synthetic μ/x at the end; the snapshots restore the 0.
* **The retry.** The in-solver retry with the other method keeps the capture of the solve whose result is returned.

### Mapping to the problem as read

The map follows the postsolve stage by stage, for the returned point only.

| Presolve step | Native-Z map | PLATO instances that need it |
|---|---|---|
| None applied | Identity | most |
| Permutation symmetry | `sym_unmap`'s map of X applied to Z̃_r / (d_r·bscale_k), because an invariant Z has reduced blocks d_r·bscale_k·W′ZW; an LP orbit's slack divided by the orbit's size | 1dc, 1et, 1tc, 1zc, hamming, neosfbr25, neu*g, … |
| Sign symmetry | The embedding (`sign_unmap`) | cnhil10, cphil12 |
| Dual form; moment form of the chordal conversion | The original Z is the solved problem's **primal** X of the same point. Used only when the returned X is that point's own X, bit for bit; otherwise unavailable, since BRISK's polishes act on that primal | fap09, spar060 (both also facially reduced); the moment form is not applied on PLATO in practice |
| Facial reduction | **Unavailable by construction**: the reduced Z determines the original Z only on the face, and off the face it depends on the rebuilt duals | G40_mb, G48_mb, G60_mb, G60mc, biomedP, cancer_100, foot, hand, inc_1200, rose15, swissroll, taha1*, tiger_texture, neu1/2/3, … |
| *-algebra, overlap chordal form, trace bound and free elimination outside the dual form, blkscale or moment ellipsoid, second-order-cone blocks, the solve's second point (`alt_judge`) | Not mapped: unavailable, with the stage named | *-algebra: never applied on PLATO |

### Output

* `<file>`: the `-x` format, the nonzeros of the upper triangle.
* `<file>.meta.json`:
  * availability, and the reason when unavailable;
  * the source point and its iteration;
  * how X relates to it;
  * the maps applied, per-block flags, and the file's line count.

### Tests

`bench/plato75_direct/test_znative.sbatch`, job 61881995 on build d4: 24 of 27 checks pass. The three failures are wrong expectations, the behaviour is correct:

* control1 and arch0 return polished points. The solver prints the residual of the recomputed Z there, so the consistency check does not apply.
* fap09 is facially reduced, which makes its native Z unavailable; the test expected another reason.

What the tests show:

* **The export changes nothing in the solve:** the logs with and without it are identical.
* **It is not a reconstruction:**
  * the native Z file always differs from `-z`;
  * at points stopped early (`-maxit 4`), the native dual residual's err3 is 0.027 (control1), 5.4 (theta3) and 0.62 (G48mc), where the reconstruction gives 0.
* **It is the solver's own Z.** On unpolished points the native residual in the solver's normalization, ‖C − A*(y) − Z‖_F / (1 + ‖C‖_F), equals the `dinf` the solver prints for the returned point to all printed digits:
  * theta1 6.223e-10 against 6.22e-10;
  * theta3 4.392e-10 against 4.39e-10;
  * theta12 8.214e-9 against 8.21e-9;
  * mcp250-1 4.26e-15 against 4.30e-15;
  * the early stops 1.689e-2 against 1.69e-2, and 7.122e-2 against 7.12e-2.
* **The symmetry maps are right.** The native Z of a symmetry-reduced solve against that of the same problem solved without the reduction (`-nosym`):
  * G48mc: 4.4e-9 (the reconstructed baseline 8.9e-9);
  * 1dc.1024: 1.6e-6 (baseline 1.6e-6);
  * cnhil10: equal to its baseline (the two solves end at different points).

  A wrong weight would give an O(1) difference.
* **The other paths work:**
  * a SeDuMi `.mat` input (torusg3-15, err3 2e-12);
  * native free pairs (NH2-, 3.7e-8);
  * a symmetry reduction down to LP pieces (hamming_9_5_6, 2.3e-9).

## 3. The independent checker (`tools/dimacs_check.py`)

The checker is extended, backward compatible. The existing result keys keep the reconstructed convention Z := C − A*(y), and the native ones are added under `native_z`.

* **Native Z.** With `--native-z`, the six errors are also computed with the solver's Z:
  * err3 = ‖C − A*(y) − Z‖_F / (1 + ‖C‖_max), evaluated from the data;
  * err4 = max(0, −λ_min(Z)) / (1 + ‖C‖_max), with that Z;
  * err6 = ⟨X, Z⟩ / (1 + |⟨C,X⟩| + |b′y|), with that Z;
  * err1, err2 and err5 unchanged.

  Also reported:
  * the sum-normalized variant;
  * ‖Rd‖_F per block;
  * the differences to the reconstructed errors.

  The two conventions differ exactly by Rd: Z_native − Z_reconstructed = −Rd.
* **Fail closed.** The native check is made only when the metadata exists, says `native_z_available` true, marks every block native, and the file's line count matches. The matrix readers reject malformed files instead of reading them as zeros.
* **Tests:**
  * 29 unit tests (`tools/test_dimacs_check.py`);
  * a regression on 11 historical solutions, identical in every field to `results/plato75/checks_final/`: `results/plato75_direct_ipm_native_z/checker_tests/`.

The primary qualification for Direct-IPM is max |node3 error| with the native Z. A cell without a native Z counts as not qualified and is listed apart. Comparisons with cuLoRADS, which has no Z and is checked with Z := C − A*(y), are made under both conventions and labelled.

## 4. Protocol of the new runs

Unchanged from [BENCHMARK_PLATO75.md](BENCHMARK_PLATO75.md):

* the 75 canonical inputs and their SHA-256;
* H200, one solver per GPU, 12 cores pinned on the GPU's NUMA node;
* the 3,600 s solver limit and the 4,500 s outer limit;
* three runs when the first takes under 60 s, and the median;
* end-to-end wall time;
* nvidia-smi peak GPU memory and `/usr/bin/time` peak RSS;
* a verification run writing the solution, whose log must equal the timed run's.

The configurations, in `bench/plato75_direct/campaign.conf`:

| Configuration | cuSKY direct-only | compared with |
|---|---|---|
| Direct-default | BRISK default (tol 1e-8) | cuLoRADS L5 (view A) |
| Direct-S4 | `-tol 1e-4` | L4 (view B) |
| Direct-S6 | `-tol 1e-6` (the historical S6 used `-acc low`) | L6 (view C) |
| Direct-S8 | `-tol 1e-8` | L8 (view D) |

The cuLoRADS results are **reused** from the 75-instance campaign. The conditions match: same H200 partition, same canonical inputs, configurations, 3,600 s limit and timing scope; checks with the reconstructed Z and the validated dual rescaling. Their cells are taken from `results/plato75/analysis/plato75_per_instance.csv`. The historical cuSKY cells come from the same file.

## 5. Execution

| | |
|---|---|
| Hardware | NVIDIA H200 (143,771 MiB, driver 610.57.04), 2× Xeon Platinum 8480CL (from each job's `runs/env/<job>/env.txt`); the same partition as the historical campaign |
| Binary | `bin/cusky-d4`, SHA-256 608f1fe5d4771e2b546c6a8a16855f30668877477f0ae93f38c459b5cd68cc5f, built from `tools/prepare_sources.sh` with the two new hook scripts |
| Pilot | jobs 61883430 and 61883434 (0.56 GPU-hours) |
| Campaign | jobs 61889370, 61889375, 61889378, 61889380: four H200s, 2026-11-18 13:55–14:56, 4.0 GPU-hours |
| Checks | job 61905008: 300 checks, all valid, 10.5 minutes |
| Analysis | `bench/plato75_direct/analyze_direct.py` → `results/plato75_direct_ipm_native_z/analysis/` |

The analysis files:

* `direct_cells.csv`: one row per (configuration, instance), 300 rows;
* `direct_runs.csv`: every run;
* `direct_tables.md`: the per-cell table;
* `direct_summary.json`;
* the plots.

Timed wall time over all cells: Direct-default 0.31 h, Direct-S4 0.20 h, Direct-S6 0.24 h, Direct-S8 0.31 h. There were no time-outs.

Large files stay on scratch, `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions/<config>/verify/`: X, y, the native Z with its metadata, and the reconstructed Z.

## 6. The route: did only the direct IPM run?

Yes, in all 300 cells. The log audit (`direct_ipm_audit`) found:

* the banner in every run;
* no line of another engine (matrix-free, first-order, Burer-Monteiro, low-rank ALM, dual method, SOCP solver, high precision, crossover);
* the interior-point method's own lines (the "Solve" lines name only the interior-point method, and "(Schur factor …)" appears);
* no direct-only stop;
* no time-out;
* no CPU fallback: every dense Schur complement fitted on the H200.

**Determinism.** In every cell the verification run's log equals the timed run's (300 of 300). The exported X, y and native Z are therefore those of the timed solve.

**Direct-default and Direct-S8 are the same solve.** Their logs are identical on all 75 instances, because `-tol 1e-8` is BRISK's default. They are reported against L5 (view A) and L8 (view D) respectively.

**Solver-reported statuses.** These are not used for qualification.

| Configuration | OPTIMAL | Reduced accuracy | Numerical difficulties |
|---|---|---|---|
| Direct-default, Direct-S8 | 68 | 5 | 2 |
| Direct-S4 | 75 | – | – |
| Direct-S6 | 72 | 3 | – |

What changed against the historical dispatch: 11 instances took another engine there, and now run the direct IPM.

| Instance | Historical engine | Historical s → direct s (default) | Max node3, reconstructed (default) | At 1e-4 (S4), historical → direct, reconstructed / native |
|---|---|---|---|---|
| theta12 | matrix-free attempt, then the IPM | 13.7 → 5.0 | 9.9e-8 → 9.9e-8 | 3.1e-5 → 3.1e-5 / 7.9e-4 |
| theta102 | matrix-free attempt; at S4 its result kept | 36.8 → 14.9 | 4.0e-8 → 4.0e-8 | **2.1e-3 → 4.4e-5** / 1.1e-3 |
| theta123 | matrix-free attempt; at S4 its result kept | 73.1 → 53.1 | 2.6e-8 → 2.6e-8 | **1.3e-3 → 2.5e-4** / 7.0e-3 |
| neosfbr30e8 | matrix-free attempt, then the IPM | 63.0 → 21.0 | 5.6e-10 → 5.6e-10 | 8.9e-5 → 8.9e-5 / 8.9e-5 |
| G48mc | Burer-Monteiro | 0.3 → 6.6 | 2.2e-9 → 6.6e-9 | **1.4e-4 → 2.5e-6** / 7.7e-5 |
| G55mc | Burer-Monteiro | 0.8 → 7.4 | 2.7e-10 → 2.0e-9 | 3.9e-5 → 3.5e-5 |
| G59mc | Burer-Monteiro | 1.5 → 9.2 | 2.5e-9 → 4.4e-9 | 4.6e-8 → 6.7e-6 |
| torusg3-15 | Burer-Monteiro | 1.6 → 5.0 | 2.8e-9 → 9.3e-9 | 2.3e-6 → 8.2e-5 |
| checker_1.5 | Burer-Monteiro | 0.5 → 14.1 | 9.8e-13 → 2.4e-10 | 4.3e-9 → 4.2e-6 |
| p_auss2_3.0 | Burer-Monteiro | 3.6 → 21.5 | 2.5e-12 → 9.7e-9 | 5.2e-9 → 3.3e-5 |
| ice_2.0 | Burer-Monteiro | 1.7 → 62.9 | 2.1e-12 → 5.5e-10 | 3.0e-11 → 9.1e-5 |

Two effects show:

* **The theta-type instances gain:** no wasted matrix-free attempt, 1.4–3× faster.
* **The max-cut instances lose time:** Burer-Monteiro solved them in 0.3–3.6 s. At 1e-4 it often stopped far more accurately, because it stops on a certified bound, not on the tolerance.

## 7. The pilot: the seven historical S4 node3 failures

The brief's historical diagnosis holds, checked against the historical logs:

* **theta102 and theta123:** at S4 the matrix-free result was kept. The log says "the factored method is not expected to finish in the … s left of the time limit: this result is kept"; the estimate is a CPU-priced one.
* **G48mc:** Burer-Monteiro at S4 and S8 (not the matrix-free method).
* **1dc.1024, 1et.2048, 1tc.2048:** the direct IPM. Their node3 errors are about 1e-3 while the sum-normalized errors are 1e-9 to 1e-10.
* **swissroll:** the direct IPM, with numerical difficulties at the stricter tolerances.

Direct-S4, node3, campaign cells (the pilot gave the same values):

| Instance | Historical S4 | Direct-S4, reconstructed Z | Direct-S4, native Z | Cause |
|---|---|---|---|---|
| G48mc | 1.4e-4 | **2.5e-6** | **7.7e-5** | **fixed by the routing**, in both conventions |
| theta102 | 2.1e-3 | **4.4e-5** | 1.1e-3 | **fixed by the routing** with the reconstructed Z; the native dual residual is above 1e-4 |
| theta123 | 1.3e-3 | 2.5e-4 | 7.0e-3 | improved fivefold by the routing; still above 1e-4: the stopping normalization (sum-normalized errors pass) |
| 1dc.1024 | 1.4e-3 | 1.4e-3 | 4.6e-2 | unchanged (same route): the stopping normalization |
| 1et.2048 | 1.2e-3 | 1.2e-3 | 1.9e-2 | the same |
| 1tc.2048 | 1.3e-3 | 1.3e-3 | 4.9e-2 | the same |
| swissroll | 1.9e-3 | 1.9e-3 | unavailable (facial reduction) | numerical difficulties; unchanged |

**Fixed by the direct-only routing itself: 2 of 7** under the reconstructed convention (G48mc, theta102); **1 of 7** under the native Z (G48mc). Of the rest, 4 are caused by the stopping normalization (theta123, 1dc, 1et, 1tc) and 1 by numerical difficulties (swissroll).

## 8. Accuracy: instances qualified (independent node3 errors)

A cell qualifies when its run ended within the limit with a valid solution and its max |node3 error| is at most the threshold. A Direct-IPM cell without a native Z does not qualify under the native convention.

| View (threshold) | Direct, native Z (primary) | Direct, reconstructed Z | Historical cuSKY (reconstructed) | cuLoRADS 1.1.0 (reconstructed) |
|---|---|---|---|---|
| B, 1e-4 (Direct-S4, S4, L4) | **35** | **70** | 68 | 10 |
| C, 1e-6 (Direct-S6, S6, L6) | **31** | **67** | 66 | 4 |
| D, 1e-8 (Direct-S8, S8D, L8) | **20** | **54** | 53 | 1 |
| A, PLATO-style flags (Direct-default, S8, L5) | 55 accurate, 20 without a native Z | 74 accurate, 1 "a" | 74 accurate, 1 "a" | 21 accurate, 35 "a", 18 "f", 1 "t" |

The native and reconstructed columns differ by more than accuracy alone. Under the native Z:

* **Rd = C − A*(y) − Z is measured**, and the node3 err3 normalizes it by 1 + ‖C‖_max.
* **Z itself lies in the cone.** In none of the 219 cells with a native Z is its err4 (PSD violation) larger than the reconstruction's; it is usually 0, because the iterate's Z is interior.

The reconstructed slack makes Rd zero by construction, but it can leave the cone. The two conventions measure different notions of dual feasibility. A comparison of Direct-IPM's native-Z column with cuLoRADS, which has no Z, is asymmetric; the reconstructed columns are the convention-matched comparison.

**Sum-normalized sensitivity.** Direct-IPM with the native Z, errors normalized by 1 + Σ|b_i| and 1 + Σ|C_ij|: B 45, C 41, D 33.

## 9. Speed: SGM₁₀ over all 75 instances

Unsolved cells count 10,800 s; the rules are `bench/plato75/scoring.py`.

| View | Direct, native Z | Direct, reconstructed Z | Historical cuSKY | cuLoRADS |
|---|---|---|---|---|
| A (PLATO-style) | 97.5 s | **10.0 s** | 9.3 s | 272.0 s |
| B (1e-4) | 504.8 s | **15.8 s** | 19.9 s | 5,524 s |
| C (1e-6) | 730.5 s | **25.1 s** | 27.2 s | 8,029 s |
| D (1e-8) | 1,963 s | **100.8 s** | 105.2 s | 9,945 s |

Against the historical dispatch, under the same (reconstructed) convention, direct-only cuSKY is:

* **faster in views B–D:** SGM ratios 0.80, 0.92 and 0.96;
* **slightly slower in view A** (1.08×), because of the Burer-Monteiro instances.

Against cuLoRADS, cuSKY is faster and more accurate in every view, under either convention. The native-Z SGMs are dominated by the 10,800 s penalties of the cells without a qualified native Z.

## 10. The native Z against the reconstructed Z

* **Availability.**
  * 55 of 75 instances in Direct-default, S4 and S8; 54 in S6.
  * All 20 instances without one are facially reduced: G40_mb, G48_mb, G60_mb, G60mc, biomedP, cancer_100, e_moment_quadknap_17_100_0.5_2_2, e_moment_stable_17_0.5_2_2, fap09, foot, hand, inc_1200, neu1, neu2, neu3, neu3g, spar060-020-1_LS, swissroll, taha1b, tiger_texture.
  * The 21st, diamond_patch at S6, is a fail-closed case: the in-solver retry returned the embedding's probe candidate from an earlier iteration, whose y does not belong to a stored Z.
* **The size of the difference.** Where both exist, the native max |node3 error| exceeds the reconstructed one by a median factor of 6.0 (Direct-default; 4.1 at S4, 3.9 at S6), up to 10⁵. The dual residual err3 is the largest native error in 20–23 of the 54–55 cells per configuration. Plot: `analysis/native_vs_reconstructed.png`.
* **Why.** BRISK's polishes keep y and recompute Z = C − A'y, and its status is measured on that polished point. So its own stopping test, in its sum or Frobenius normalization, never sees the iterate's residual Rd. That residual is often far above the requested tolerance under node3's normalization by 1 + ‖C‖_max, and sometimes even under the sum normalization. Section 2 shows that the exported Z is the solver's own: its residual equals the solver's printed dinf on unpolished points.

## 11. Memory and reach

* **Peak GPU memory:** 63.7 GB (theta123, the 90,020 × 90,020 Schur complement); peak RSS 64 GB.
* **No CPU fallback was needed.**

The direct IPM's dense Schur complement needs 8m² bytes and its factorization O(m³) operations. On a 141 GB H200 that limits it to about m ≈ 130,000. Beyond that the direct-only mode stops (exit 17) instead of using the first-order engine BRISK would fall back to; no PLATO instance comes near it. The engines the mode turns off are exactly those BRISK uses where the factored method does not fit or is too slow (Burer-Monteiro for very large max-cut-type problems, the matrix-free and first-order methods). So on larger problems than PLATO's, direct-only cuSKY reaches less far than its earlier dispatch.

## 12. Answer to the research question

* **Accuracy.** Convention-matched (reconstructed Z, node3), direct-only cuSKY qualifies about as many instances as the historical dispatch, slightly more: 70 / 67 / 54 against 68 / 66 / 53 at 1e-4 / 1e-6 / 1e-8. The routing fixes the historical matrix-free and Burer-Monteiro failures at 1e-4 (theta102, G48mc) and improves theta123. With the native Z as the primary check, far fewer cells qualify (35 / 31 / 20): 20 instances have no native Z because of facial reduction, and the iterate's own dual residual is often above node3 thresholds. **The routing does not make cuSKY's own Z accurate in node3's sense:** BRISK stops on its polished point with Z = C − A'y.
* **Speed.** Faster than the historical dispatch at the accuracy-qualified views (SGM₁₀ −20%, −8%, −4%), slightly slower PLATO-style (+8%). It is much faster on the theta-type problems and much slower on the max-cut problems that Burer-Monteiro solved in a second.
* **Reliability.** 300 of 300 cells ended normally on the direct IPM: no stop, no time-out, no CPU fallback, deterministic. The remaining failures are the stopping normalization and swissroll's numerical difficulties, not routing.
* **Reach.** Unchanged on PLATO (every instance fits); smaller in principle, as the fallbacks for problems whose Schur complement does not fit are gone.
* **Against cuLoRADS 1.1.0.** Direct-only cuSKY qualifies far more instances and is far faster in every view, in either convention. The comparison with the native Z is asymmetric, since cuLoRADS has no Z and is checked with C − A*(y).

## 13. Limitations and what was not done

* **Native Z unavailable in 20 instances.** Facial reduction leaves Z off the face undetermined. Forcing a map would mislabel a reconstruction, and turning the reduction off would change BRISK's presolve, which the brief keeps.
* **Maps not implemented**, unused on PLATO: the *-algebra reduction, the overlap chordal form, the trace bound and free elimination outside the dual form, blkscale and the moment ellipsoid, second-order-cone blocks.
* **The stopping rule is BRISK's**, unchanged as the brief requires. The secondary experiment with node3-aware stopping was **not run**.
* **cuLoRADS was reused**, not rerun. Its cells (and the historical cuSKY cells) come from the 75-instance campaign: same H200 partition, inputs, configurations, limit and timing scope. The new cuSKY runs did not share a GPU with them, as the historical pairs did.
* **Direct-S6 uses `-tol 1e-6`** as the brief specifies. The historical S6 used `-acc low`, which also moves BRISK's re-solve thresholds in the same proportions.

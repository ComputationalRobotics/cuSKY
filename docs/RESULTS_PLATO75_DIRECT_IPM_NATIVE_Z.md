# Direct IPM only, with the native dual slack: cuSKY on PLATO's 75 instances

**Status: in progress.** The method sections below describe what is implemented and tested. The results sections are filled in from measured runs only.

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

(Results: to be filled in from the pilot and the campaign.)

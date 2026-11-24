# PSD-lifted native Z: cuSKY's Direct IPM on PLATO's 75 instances, complete

**Status: complete** (2026-11-18). All 300 cells (75 instances × 4 configurations) are merged, each exactly once, with provenance.

* **The 81 rerun cells** (the 20 facial-reduction instances in four configurations, and diamond_patch at Direct-S6) ran again on H200.
* **The other 219 cells** were reused only after their verification runs, repeated with the new builds, matched the previous campaign bit for bit.
* **Every cell's solution** was verified with the final build d8 and checked independently on the original data.

| | |
|---|---|
| Branch | `Direct-IPM`, continuing from 7399ad80 (the Direct-IPM experiment) |
| Brief | `experiments/PSD_lifted_native_Z_prompt.txt` |
| Previous report (unchanged) | [RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md](RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md), data in `results/plato75_direct_ipm_native_z/` |
| Historical comparison (unchanged) | [RESULTS_PLATO75.md](RESULTS_PLATO75.md), `results/plato75/` |
| New material | `tools/apply_znative_hooks.py` (v6), `tools/dimacs_check.py`, `bench/plato75_direct/` (`*lift*`, `verify_runs.*`, `gen_fr_tests.py`, `compare_rerun_d4.sh`, `report_tables_lift.py`), `results/plato75_direct_ipm_psd_lifted/` |
| Builds | `cusky-d7` (v5) for the pilot, the first regression and the rerun; `cusky-d8` (v6, final) for the tests and the final verification of all 300 cells |

**The question.** The previous experiment could not export the IPM's own dual slack for the 20 facially reduced instances: the reduced problem determines Z only on the face. Here the brief asks for:

* a PSD-preserving lift of the actual IPM iterate's reduced slack to the original coordinates, with its dual equality residual measured rather than reconstructed away;
* the complete 75-instance comparison under that primary check.

## Summary

* **Recovered: all of it.**
  * The 20 facial-reduction instances have an original-coordinate, PSD-preserving Z derived from the actual IPM iterate in all four configurations (80 of 80 cells).
  * diamond_patch at Direct-S6 is repaired.
  * All 300 cells now have a native or PSD-lifted Z, and **every one of the 300 passes the PSD test**: the most negative λ_min is 7% of its rounding bound. No clipping or other correction was applied.
* **The solutions did not change.** All 300 final verification runs (build d8) reproduce their references bit for bit: log, X, y and C − A*(y). The references are the previous campaign for the 219 reused cells and the rerun for the other 81. The 81 rerun cells' timed and verification runs are identical to the previous campaign's.
* **The lift is exact where the mathematics says it should be.**
  * Tᵀ Z T = Z̃ to 2.9e-14, verified independently from the exported basis in 44 cells (11 instances).
  * Z vanishes off the face to 3.5e-15.
  * The complementarity of matching iterates is preserved to 1.0e-13 of Σ\|X∘Z\| in 173 cells.
* **It does not make dual equality hold.** Wherever the reduction exposed a genuine face, the residual off the face is large: over the 80 facial-reduction cells, err3 has median 7.5e2 and reaches 1.2e11. The residual on the face is the IPM's own (median 2.0e-8). That is the price of not reconstructing Z = C − A*(y), and it is measured, as the brief asks.
* **Accuracy under the new primary check** (node3, PSD-lifted Z, each configuration at its own threshold): **39 / 36 / 25** instances at 1e-4 / 1e-6 / 1e-8.

  | Check | 1e-4 | 1e-6 | 1e-8 |
  |---|---|---|---|
  | New primary (PSD-lifted Z) | **39** | **36** | **25** |
  | Previous native Z | 35 | 31 | 20 |
  | C − A*(y) (convention-matched) | 70 | 67 | 54 |
  | Historical cuSKY | 68 | 66 | 53 |
  | cuLoRADS 1.1.0 | 10 | 4 | 1 |

  The newly qualified instances are those whose lifted Z has a small residual off the face.
* **Work.** 854 completed H200 result runs (5.45 GPU-hours of jobs):

  | Runs | Count |
  |---|---|
  | Pilot | 25 |
  | Regression (d7) | 219 |
  | Rerun, timed | 229 |
  | Rerun, verification | 81 |
  | Final verification (d8) | 300 |

  Each job also made one warm-up run, not counted.

## A. Mathematics

### A.1 What BRISK's facial reduction does

These conventions were verified in the BRISK 1.6.5 source, not assumed.

**Each step is a congruence.** Each reduction step on a semidefinite block substitutes X = V W Vᵀ and replaces every data matrix M (C and each A_i) by Vᵀ M V (`presolve.c`):

| Step | Function | V |
|---|---|---|
| Deleting indices, including unused ones | `block_delete_indices` | Columns of I: a selection, orthonormal |
| A rank-one face | `block_rank1_reduce` | [e_k + w_k e_p]_{k≠p}: **not orthonormal** |
| A face of higher rank | `block_face_reduce` | The identity outside the support S, and an orthonormal N on S |
| An LP block | (selection with a scale) | x_o = t·x̃ with t > 0 |

**The cumulative basis.** `postsolve.c` keeps the product T = V₁V₂⋯V_K of every original block (`basis_delete`, `basis_rank1`, `basis_face`). Its `postsolve()` maps the solved X back as X_o = T X̃ Tᵀ (on an LP block, x_o = t·x̃). A block can be removed entirely, and then X_o = 0 there.

**The exposing constraints.** The constraints that certified a face are removed from the problem. BRISK's postsolve then rebuilds their duals: it chooses them so that C − A*(y) has the largest smallest eigenvalue it can reach (the recovery passes in `postsolve()`).

**What the reduced problem determines.** The reduced data are C̃ = TᵀCT and Ã_i = TᵀA_iT. So for any y, the reduced dual slack is Z̃ = Tᵀ(C − A*(y))T. **The reduced problem determines the original slack only through TᵀZT.**

### A.2 The lift

T has full column rank, so G = TᵀT is positive definite. With M = T G⁻¹:

Z_lifted = M Z̃ Mᵀ = T (TᵀT)⁻¹ Z̃ (TᵀT)⁻¹ Tᵀ.

**Computation, without explicit inverses.**

1. Factor G = UᵀU and Z̃ = LLᵀ (Cholesky, `dpotrf`).
2. Form F = T·(G⁻¹L) with two triangular solves (`dpotrs`) and one product (`dgemm`).
3. Form Z_lifted = FFᵀ (`dsyrk`).

F is the PSD certificate: the exported matrix is FFᵀ by construction.

**When Z̃ has no Cholesky factor** (an exactly zero or rounding-negative eigenvalue), the same solves give Z_lifted = T(G⁻¹Z̃G⁻¹)Tᵀ. This is a congruence, and nothing is clipped.

**Special cases.**

* When T has orthonormal columns (deletions, faces of higher rank), G = I and Z_lifted = T Z̃ Tᵀ.
* On an LP block, z_o = z̃ / t, and z_o = 0 on the deleted slots.
* A removed block has Z_lifted = 0.

### A.3 Properties, in exact arithmetic

**(i) PSD is preserved.** For any v, vᵀ Z_lifted v = (Mᵀv)ᵀ Z̃ (Mᵀv) ≥ 0 when Z̃ ⪰ 0. Equivalently, Z_lifted = (ML)(ML)ᵀ.

**(ii) The lift reproduces the reduced slack.** Tᵀ Z_lifted T = (TᵀT)G⁻¹ Z̃ G⁻¹(TᵀT) = Z̃.

**(iii) The lift is the smallest extension.**

* Z_lifted v = 0 for every v orthogonal to range(T), because Mᵀv = G⁻¹Tᵀv = 0.
* Write T = QR with Q orthonormal. Then M = Q R⁻ᵀ and Z_lifted = Q R⁻ᵀ Z̃ R⁻¹ Qᵀ.
* Every Z with TᵀZT = Z̃ has the same block QᵀZQ = R⁻ᵀ Z̃ R⁻¹. The lift sets the other blocks (the ones involving Q⊥) to zero.
* So it is the extension of least Frobenius norm. It is also the only one that vanishes off the face.

**(iv) Complementarity is preserved for the same point.** If X_o = T X̃ Tᵀ and Z̃ belong to the same iterate, then ⟨X_o, Z_lifted⟩ = tr(X̃ (TᵀM) Z̃ (MᵀT)) = tr(X̃ Z̃), because TᵀM = I. This holds only when X and Z come from the same iterate. When BRISK polished the returned X, the metadata says so (`x_polished`). The checker then reports the complementarity of the captured iterate (from the reduced files) and that of the returned X separately.

**(v) Dual equality does not hold off the face.** Let Rd = C − A*(y) − Z_lifted, and use orthonormal coordinates [Q, Q⊥].

* **On the face**, QᵀRdQ = R⁻ᵀ (Tᵀ(C − A*(y))T − Z̃) R⁻¹. This is the reduced problem's own residual. The removed exposing constraints do not enter, because their matrices vanish on the face.
* **Off the face**, the blocks QᵀRdQ⊥ and Q⊥ᵀRdQ⊥ are the corresponding blocks of C − A*(y). They depend on the rebuilt duals of the removed constraints, and the lift sets the matching blocks of Z to zero.

**Why the off-face residual is large.** A genuine face is exposed exactly when the primal has no interior point. (BRISK also deletes indices that no data touch; that removes nothing the dual needs.) The original dual then need not attain its optimum. An exposing matrix W ⪰ 0 with WT = 0 lets y move along a direction that leaves b'y unchanged.

To be PSD with zero residual, C − A*(y) needs off-face blocks that satisfy a Schur-complement condition against the on-face block, and that block becomes singular at the optimum. So those off-face blocks grow without bound as the IPM converges.

BRISK's rebuilt duals realize this: they make C − A*(y) nearly PSD, with large off-face entries. A PSD Z with zero residual would have to be such a C − A*(y), that is, a reconstruction. The lift instead keeps the IPM's Z̃ and leaves the off-face part of C − A*(y) in the residual, where the checker measures it.

### A.4 The other stages

Each stage below is an exact map of the IPM's Z, applied after the lift in the order of BRISK's `map_back`.

| Stage | Map of Z | PSD | ⟨X, Z⟩ |
|---|---|---|---|
| Internal scaling | Z = cs · (Z̃ + Z̃ᵀ)/2, cs > 0, as BRISK writes X with its own scale bs | kept | kept (both are reported in these scales) |
| Trace-bound row (tr X + s = R, added with the free elimination) | Z of the SDP blocks kept, the slack's block dropped. The row's multiplier w enters the original residual as w·I; it is recorded (`trace_bound_multiplier`) | kept | kept |
| Free-variable elimination | LP slots back to the file's layout; z = 0 on the eliminated free pairs | kept | kept |
| Symmetry reduction | Z_k = Σ_r Σ_i W_ri (Z_r / (d_r b_k)) W_riᵀ: a sum of congruences with positive weights. An LP orbit gets z / \|orbit\| | kept | kept |
| Sign symmetry | Embedding of the class blocks, zero between classes | kept | kept |
| Dual form (fap09, spar060) | The original Z is the solved problem's primal X′. Its facial reduction is BRISK's own map of X, T X̃′ Tᵀ (here a deletion of an unused index). When the returned X′ is a polish of the captured point (spar060 at Direct-S6), Z is built from the captured point's own X′ through the same maps (new in this build). | kept (X′ is the IPM's interior iterate) | see note |
| *-algebra, moment-form chordal, blkscale | Not applied on PLATO; they would fail closed | | |

Note on the dual form: there, the original X is BRISK's reconstruction from the dual form's y, so ⟨X, Z⟩ is not the iterate's complementarity.

### A.5 The three Z objects

The three are saved separately, and their names say which is which.

| Object | File | What it is |
|---|---|---|
| `Z_native_reduced` | `<name>.Zn.reduced` | The IPM's own dual slack of the returned point, on the solved (reduced) problem, scaled and symmetrized. `<name>.Zn.xcap.reduced` holds the same point's own X there. |
| `Z_psd_lifted` | `<name>.Zn`, with `<name>.Zn.meta.json` and `<name>.Zn.basis` | **The primary export.** `Z_native_reduced` mapped to the problem as read by A.2–A.4. Without facial reduction it is the previous experiment's native Z, bit for bit. Its `z_kind` is `psd_lifted` or `native`. |
| `Z_reconstructed` | `<name>.Zr` (BRISK's `-z`) | C − A*(y) of the returned y: **a diagnostic only.** |

The checker uses `Z_psd_lifted` as its native Z. Its "reconstructed" errors use Z := C − A*(y), computed from the data and y, not read from `.Zr`.

**What the name means.** The lifted matrix is called **PSD-lifted native-derived Z**. It is derived from the actual IPM iterate. Off the face it is a canonical choice (the extension of least norm), not a matrix that the original problem determines.

### A.6 Implementation

**Where it lives.**

* The code is in `tools/apply_znative_hooks.py` (v6), applied by `tools/prepare_sources.sh` to BRISK 1.6.5's `main.c` and `solver.c`.
* Two builds were used:
  * `bin/cusky-d7` (v5) for the pilot, the first regression and the rerun's timed and verification runs;
  * `bin/cusky-d8` (v6, the final build), which adds the solve's second point (below), for the final verification runs of all 300 cells.
* The committed hooks regenerate each build's sources bit for bit.
* The export is opt-in (`CUSKY_ZNATIVE=<file>`) and only copies and maps. **The optimization algorithm and the preprocessing decisions are unchanged.** This was verified three ways: by the tests' L0; by the pilot; and by the bitwise comparisons of B.2, every final run against the previous campaign or the rerun.

**What changed since the previous build (d4).**

* **Facial reduction.** `zn_p2o` no longer declares the native Z unavailable when a facial-reduction basis is not the identity. `zn_fr_lift` builds T densely from BRISK's own cumulative basis, `ps->basis[o]`, and maps each current block to its original one with `ps->cur2orig`. It then lifts the IPM's reduced Z as in A.2.
* **Self-checks per lifted block**, timed apart from the lift:
  * max|Tᵀ Z_o T − Z̃| / max|Z̃|;
  * the orientation of T against BRISK's own postsolve of the returned X, max|T X̃ Tᵀ − X_o| / max|X_o|.
* **The basis is written** to `<file>.basis` so that the checker can verify the lift independently.
* **diamond_patch at Direct-S6.** The embedding's probe candidate (`hsd_run`'s fallback) was returned with an iterate that had not been captured. That iterate (its y/τ, Z/τ, X/τ) is now copied where the candidate is stored (`zn_snap_fb`). The returned solution is unchanged: the pilot and the rerun compare it bitwise.
* **The dual form with a polished returned X′.** The original Z is built from the captured point's own X′, through the same maps BRISK applies to X (`zn_xcap_to_dual_stage`). This affects spar060-020-1_LS at Direct-S6.
* **The trace-bound row and the free elimination outside the dual form** are now mapped (A.4).
* **The solve's second point (v6).** BRISK's `alt_judge` can return the solve's other point instead of the polished one, when that point is better on the problem as read. inc_1200 does this at Direct-default and Direct-S8, returning "the method's point before the polishes". Build d7 left those two cells without a Z.
  * At the capture, the snapshot whose y, scaled exactly as BRISK stores the second point's y (cs·d_i·y_i), equals that point's y bit for bit is captured as well (`zn_capture_alt`). The retry's save and restore carry it along.
  * When `alt_judge` returns the second point, that capture replaces the main one. It is mapped through the same stages (`zn_map_chain`), without the orientation self-check, because BRISK has already mapped X back.

**The metadata `<file>.meta.json`** (format `cusky-native-z/3`) records:

* the source point and its iteration;
* the maps applied, in order;
* `z_kind` (`psd_lifted` or `native`);
* `x_native`, `x_polished` and `x_z_same_iterate`;
* the complementarity of the captured point and of the returned X, both on the solved problem;
* per lifted block: original and reduced orders, the method (`factor`, `congruence`, `selection` or `removed`), max|TᵀT − I| and the two self-check residuals;
* the lift's time, and the time of its checks;
* the trace-bound multiplier;
* `corrections` ("none: no eigenvalue clipping, no regularization, no shift");
* `limitations`;
* the reduced files and their blocks.

**The independent checker** (`tools/dimacs_check.py`) computes, from the original data, all six DIMACS errors with the lifted Z, in node3 and in sum normalization. It also gives:

* λ_min of the lifted Z, with the rounding bound ε·n·max|λ|, and a PSD verdict (λ_min ≥ −10 × bound);
* λ_min of the reduced Z;
* the complementarity of the captured iterate (from the reduced files) and of the returned X;
* the dual residual Rd and its difference from C − A*(y).

Where the postsolve's problem is the problem as read (no later stage), it also runs the **basis check**. From the basis file it recomputes, independently of the solver:

* the lift identity Tᵀ Z T = Z̃;
* the formula T G⁻¹ Z̃ G⁻¹ Tᵀ;
* the vanishing of Z off range(T);
* the orientation T X̃ Tᵀ = X;
* the split of Rd into its parts on and off the face.

Its unit tests pass (0 failures; `results/plato75_direct_ipm_psd_lifted/tests/checker/`).

### A.7 Tests 1–12

The tests (`bench/plato75_direct/test_psd_lift.sbatch`, on a gpu_test A100) use synthetic problems with known faces (`gen_fr_tests.py`, seeded) and PLATO instances. Each run is checked by the independent checker and asserted by `lift_test_check.py`.

* On the final build d8 (job 61946264): **29 of 29 passed**.
* On d7 (job 61921094): 26 of 26 passed. Those are the same tests, without L13 and inc_1200's L0.

| # | Brief's test | Case | What was asserted (and found) |
|---|---|---|---|
| 1 | One FR step, known lift | fr1: X₁₁ = 0, T a selection | Z's row and column 1 exactly 0; Tᵀ Z T = Z̃ exactly (0.0); PSD |
| 2 | Several FR steps | fr4 (depth 2: a deletion, then a rank-one face that becomes PSD only on the first face); e_moment_stable (depth 3, 4,845 constraints removed); tiger_texture (600 rank-one steps, 1801 → 1201) | Lift identity ≤ 1.4e-15; Z u = 0 for the excluded directions (fr4); "depth 2" and "depth 3" in the logs |
| 3 | Several SDP blocks | fr3: two SDP blocks and an LP block | Per block: identity ≤ 1.8e-16, Z zero on the deleted indices; the removed LP slack's z = 0 |
| 4 | Non-orthonormal basis | fr2: the face u = e₂ − e₃ (max\|TᵀT − I\| = 1) | Z u = 0 and Z e₁ = 0 (exactly, in floating point); identity 3.7e-16; formula 2.2e-16 |
| 5 | Nonzero dual residual | fr2 and fr4 stopped after 2 iterations, G40_mb after 4 (unpolished) | err3 0.22–0.45 with a residual on the face of 1e-3 to 8e-2: the iterate's own, which C − A*(y) cannot have; complementarity kept |
| 6 | Polished X | swissroll at 1e-6 (`x_polished` true) | Both complementarities given (captured 3.7e3, returned −4.2); `x_z_same_iterate` false |
| 7 | Symmetry with FR | fr5 (dihedral group of order 16, `-symmin 1`, X·1 = 0: the reduction splits the block into Fourier pieces and removes the trivial one); neu1; taha1b (symmetry with a depth-5 reduction, 4 lifted blocks) | Z·1 = 0 (6e-17); PSD; identity 3.7e-16 (taha1b) |
| 8 | FR with the dual form | fr6 `-dualize 1` (the dual form's FR removes the unused index of its primal, the original Z); fr6 without it (the primal's unused index); spar060 at 1e-6 (polished X′: Z from the captured X′); fap09 | Z e₅ = 0; valid and PSD |
| 9 | PSD preserved | every run above | λ_min ≥ −10 × rounding bound |
| 10 | Complementarity kept, matching iterates | every unpolished lifted run | \|⟨X, Z_o⟩ − ⟨X̃, Z̃⟩\| ≤ 1e-10 Σ\|X∘Z\| |
| 11 | Not secretly reconstructed | every run | The exported Z differs from C − A*(y); the stopped points have err3 ≥ 1e-6 |
| 12 | The 55 unchanged | B.2: their 219 verification runs repeated on H200, with d7 and with d8 | Bitwise: log, X, y, C − A'y, native Z (219 / 219 each time) |
| (L0) | The export does not change the solve | fr1, fr2, fr4, neu1, spar060, inc_1200 | The logs with and without `CUSKY_ZNATIVE` are identical |
| (L13) | The solve's second point | inc_1200 at the default tolerance: `alt_judge` returns "the method's point before the polishes" | Its own capture (the best iterate), lifted: PSD; basis check identity 1.8e-14, orientation 2.7e-13; complementarity 2.124169e-5 against 2.124170e-5 |

**Two earlier runs of the tests are kept, with their outputs.**

* **Job 61919312: 21 of 25 passed.** The 4 failures were assertions, not lifts.
  * G40_mb (n = 2000) compared the orientation at 1.6e-12 against a flat 1e-12. That is the rounding of length-2000 sums: a wrong T gives O(1) differences. The tolerance became max(1e-12, 64·n·ε).
  * fr5, neu1 and fr6 required a semidefinite self-check where only LP pieces had been lifted or removed. The self-check is now required only when a semidefinite block is lifted.
* **Job 61920236: 25 of 25 passed**, but its "early stop" (`-maxit 4`) was not early: the toy problems converge in 4 iterations. Test 5 now stops at 2 iterations and adds G40_mb stopped at 4, with an assertion that the residual on the face is nonzero.

## B. Recovery coverage

### B.1 The 20 facial-reduction instances (all four configurations)

Orders: original → reduced, per lifted block (the reduction is the same in the four configurations). λ_min(Z) is the worst of the four, with its rounding bound (the checker's PSD test is λ_min ≥ −10 × bound). err3 is the node3 dual equality error of the lifted Z (min–max over the four). The residual split is ‖Rd‖_F on the face and off it (Direct-S6; only where the checker could verify the basis independently).

| Instance | Lifted blocks | Other stages | Z recovered | PSD pass | worst λ_min(Z) (bound) | worst λ_min(Z̃) | err3 (node3), min–max | ‖Rd‖ on / off the face (S6) | X polished |
|---|---|---|---|---|---|---|---|---|---|
| biomedP | 6514→6513 congruence (default, S8); factor (S4, S6) (T not orthonormal) | – | 4/4 | 4/4 | -1.7e-13 (2e-12) | -1.3e-13 | 5.5e+03 – 1.5e+06 | 3.5e-10 / 1.3e+06 | 0/4 |
| cancer_100 | 569→371 factor (T not orthonormal) | – | 4/4 | 4/4 | -8.8e-14 (1e-11) | 2.0e-09 | 4.6e+09 – 7.9e+09 | 2.7e-08 / 1.0e+10 | 0/4 |
| e_moment_quadknap_17_100_0.5_2_2 | 1→0 removed | free elim., trace bound | 4/4 | 4/4 | 0.0e+00 (0e+00) | 6.1e-18 | 1.6e-11 – 5.3e-05 | – | 2/4 |
| e_moment_stable_17_0.5_2_2 | 171→18 factor | – | 4/4 | 4/4 | 0.0e+00 (4e-14) | 0.0e+00 | 1.3e+00 – 1.4e+05 | 2.1e-09 / 2.8e+05 | 0/4 |
| fap09 | (the dual form's primal: BRISK's own X map) | dual form | 4/4 | 4/4 | 6.9e-13 (4e-13) | 1.3e-19 | 8.6e-12 – 1.7e-07 | – | 0/4 |
| foot | 2208→2207 factor (T not orthonormal) | – | 4/4 | 4/4 | -7.9e-13 (2e-10) | 4.8e-09 | 8.3e+06 – 4.3e+09 | 2.7e-06 / 8.5e+09 | 0/4 |
| G40_mb | 2000→1999 factor (T not orthonormal) | – | 4/4 | 4/4 | -1.9e-15 (1e-11) | 3.7e-12 | 5.3e+03 – 8.3e+07 | 3.2e-09 / 9.4e+06 | 0/4 |
| G48_mb | 806→805 selection | symmetry | 4/4 | 4/4 | -8.9e-15 (1e-12) | 1.4e-15 | 4.1e-03 – 4.1e-03 | – | 0/4 |
| G60_mb | 7000→6999 factor (T not orthonormal) | – | 4/4 | 4/4 | -5.5e-15 (5e-12) | 1.0e-12 | 8.2e+03 – 9.0e+06 | 3.4e-10 / 1.4e+06 | 0/4 |
| G60mc | 7000→6999 factor (T not orthonormal) | – | 4/4 | 4/4 | -5.5e-15 (5e-12) | 1.0e-12 | 8.2e+03 – 9.0e+06 | 3.4e-10 / 1.4e+06 | 0/4 |
| hand | 1296→1295 factor (T not orthonormal) | – | 4/4 | 4/4 | 4.3e-14 (9e-12) | 1.0e-10 | 4.3e+04 – 5.9e+08 | 8.3e-09 / 2.3e+07 | 0/4 |
| inc_1200 | 1200→1199 factor (T not orthonormal) | – | 4/4 | 4/4 | -1.7e-16 (2e-12) | 6.7e-12 | 1.5e-04 – 1.5e-04 | 1.0e-07 / 3.1e-04 | 2/4 |
| neu1 | 1→0 removed | symmetry, free elim. | 4/4 | 4/4 | 0.0e+00 (0e+00) | 2.7e-13 | 4.1e-13 – 4.6e-07 | – | 3/4 |
| neu2 | 1→0 removed | symmetry, free elim. | 4/4 | 4/4 | 0.0e+00 (0e+00) | 6.9e-11 | 2.7e-11 – 4.4e-07 | – | 1/4 |
| neu3 | 25→13 factor; 19→4 factor; 25→6 factor; +41 more | symmetry, sign symmetry, free elim. | 4/4 | 4/4 | -4.0e-19 (9e-14) | 1.8e-11 | 8.2e-06 – 7.4e-04 | – | 3/4 |
| neu3g | 28→13 factor; 28→4 factor; 28→6 factor; +40 more | symmetry, sign symmetry | 4/4 | 4/4 | -2.6e-19 (1e-13) | 3.3e-11 | 9.7e-06 – 8.8e-04 | – | 2/4 |
| spar060-020-1_LS | (the dual form's primal: BRISK's own X map) | dual form | 4/4 | 4/4 | 9.0e-10 (0e+00) | 1.0e-17 | 7.2e-10 – 1.0e-05 | – | 1/4 |
| swissroll | 800→799 factor (T not orthonormal) | – | 4/4 | 4/4 | -1.7e-08 (5e-04) | 2.3e-05 | 2.0e+00 – 7.5e+02 | 5.6e-05 / 1.5e+03 | 4/4 |
| taha1b | 183→47 factor; 47→9 factor; 47→9 factor; +1 more | symmetry | 4/4 | 4/4 | 0.0e+00 (1e-12) | 7.8e-12 | 4.7e+08 – 4.9e+08 | – | 4/4 |
| tiger_texture | 1801→1201 factor (T not orthonormal) | – | 4/4 | 4/4 | -3.0e-15 (1e-12) | 1.0e-12 | 6.8e+07 – 1.2e+11 | 3.5e-06 / 5.7e+11 | 0/4 |

**diamond_patch at Direct-S6.** Z recovered: True (source: the iterate of the embedding's probe candidate, iteration 41); PSD pass True (λ_min 2.6e-07); max node3 8.2e-07 with this Z, 2.0e-08 with C − A*(y); returned X polished: True. The solve is unchanged: identical (132 lines after removing times) verification log, X identical, y identical against the previous campaign.

**Reading B.1.**

* **Every cell is recovered and PSD.**
* **The lift's form.**
  * Where T is not orthonormal (a rank-one face), the lift is the factor form: Z = FFᵀ with F = T(TᵀT)⁻¹L.
  * biomedP at Direct-default and Direct-S8 is the exception: Z̃'s smallest eigenvalue is −1.3e-13 there, so the congruence form was used, without clipping.
  * Where the symmetry or sign-symmetry reduction split a block into pieces (neu3, neu3g, taha1b), each reduced piece is lifted on its own, and the symmetry map then assembles the original block.
* **The size of the residual.**
  * Small where the reduction removed only an unused index or LP pieces: err3 is at most 5.3e-5 on neu1, neu2, e_moment_quadknap, fap09 and spar060-020-1_LS. G48_mb has 4.1e-3: its symmetry-reduced LP piece was removed.
  * Moderate on inc_1200 (1.5e-4) and on neu3 and neu3g (8e-6 to 9e-4).
  * Large, 1.3 to 1.2e11, on the other 11 instances, where the reduction exposed a face whose rebuilt duals are large.
  * For 7 of those 11, err3 grows by 2 to 5 orders of magnitude from Direct-S4 to Direct-S8 (G40_mb: 5.3e3, 1.1e6, 8.3e7), because a more singular reduced slack forces larger rebuilt duals (A.3 v). For the other 4 (cancer_100, foot, taha1b, tiger_texture) it is roughly constant or varies without a trend.
* **The cases earlier builds missed.**
  * inc_1200 at Direct-default and Direct-S8 returns BRISK's second point. Build d7 had no Z for those two cells; d8 has one (A.6).
  * diamond_patch at Direct-S6, missed by the previous experiment, is recovered from the embedding's probe candidate.

### B.2 The 55 previously supported instances: reused only after a bitwise regression (test 12)

**Two regressions.** The 219 cells whose native Z the previous build already exported (55 instances; 54 at Direct-S6, where diamond_patch is rerun) had their verification runs repeated twice on H200:

* with build d7 (jobs 61921101, 61921103, 61921128; 3,581 s of solver wall time);
* with the final build d8, as part of the final verification of all 300 cells (jobs 61947357–61947363).

**Both are bitwise identical to the previous campaign's verification runs in 219 of 219 cells:**

| Compared | d7 | d8 |
|---|---|---|
| Log (`compare_logs.py`: everything but times and host facts) | 219 / 219 | 219 / 219 |
| X | 219 / 219 | 219 / 219 |
| y | 219 / 219 | 219 / 219 |
| C − A'y | 219 / 219 | 219 / 219 |
| Native Z | 219 / 219 | 219 / 219 |

**The checks.** The checks of the d7 regression reproduce every value of the previous checks, under both conventions (219 / 219), and all 219 native Zs pass the PSD test.

**So the export and postsolve changes do not modify these solutions.** Their timed runs are reused from the previous campaign (jobs 61889370, 61889375, 61889378, 61889380, build d4). Their verification solutions and checks in the merged table are d8's.

**The 81 rerun cells** were verified again with d8 against the d7 rerun:

* logs, X, y and C − A'y are identical in 81 of 81;
* the lifted Z is bitwise d7's in 79;
* the 2 remaining cells are inc_1200's second point, new in d8.

**A record-keeping note.** The final verification's six jobs appended their comparison rows to one table over NFS, which lost 4 of the 300 rows. The table was rebuilt from the files in one process (`rebuild_verify_tsv.sh`); the concurrent one is kept. The runs themselves were complete.

### B.3 The H200 pilot

**What ran.** Job 61921099 (build d7) made 25 verification runs: G60mc, biomedP, fap09, swissroll, neu1 and taha1b in the four configurations, and diamond_patch at Direct-S6. Each was compared with the previous campaign's run and checked (job 61929259).

**The solve is unchanged.** All 25 logs, X, y and C − A'y are identical to the previous campaign's.

**Every run has a valid native or PSD-lifted Z, and all 25 pass the PSD test.**

**The lift is exact.** Where the checker could verify it independently (G60mc, biomedP, swissroll):

* Tᵀ Z T = Z̃ to at most 3e-14;
* Z vanishes off the face to 4e-15;
* the orientation T X̃ Tᵀ = X holds to 3e-10 on unpolished points (blocks of order 6514–7000, length-n summation rounding). On swissroll, whose returned X is a polish, it is 1e-4.

**Complementarity.** On every unpolished point it equals the captured iterate's (G60mc at Direct-S4: 3.58e-2 and 3.58e-2).

**The dual residual.** On G60mc and biomedP, ‖Rd‖_F is the IPM's own on the face (1e-11 to 1e-8) and 1.3e4 to 4.1e7 off it. On swissroll it is 4 to 1.5e3 off the face.

The full rerun was launched only after this pilot.

## C. Accuracy results

The primary comparison uses node3 DIMACS errors computed from the original data by the independent checker (`tools/dimacs_check.py`, SHA-256 b8da1328…2290). A cell qualifies when its run ended within the limit with a valid solution and its max |node3 error| is at most the threshold.

### C.1 Qualified instances, per target precision (independent node3 errors; 75 instances)

Each row is the configuration matched to the threshold (as in the previous report). A cell qualifies when its run ended within the limit with a valid solution and its max |node3 error| is at most the threshold.

| Precision (configuration) | New Direct, PSD-lifted Z (primary) | New Direct, C − A*(y) | Previous Direct, native Z | Previous Direct, C − A*(y) | Historical cuSKY, C − A*(y) | cuLoRADS 1.1.0, C − A*(y) | Native/lifted Z available | PSD pass |
|---|---|---|---|---|---|---|---|---|
| 1e-4 (Direct-S4) | **39** | 70 | 35 | 70 | 68 | 10 | 75/75 | 75/75 |
| 1e-6 (Direct-S6) | **36** | 67 | 31 | 67 | 66 | 4 | 75/75 | 75/75 |
| 1e-8 (Direct-S8) | **25** | 54 | 20 | 54 | 53 | 1 | 75/75 | 75/75 |
| PLATO-style flags (Direct-default) | 62 accurate, 2 a, 11 f, 0 t | 74 accurate, 1 a, 0 f, 0 t | – | – | 74 accurate, 1 a, 0 f, 0 t | 21 accurate, 35 a, 18 f, 1 t | 75/75 | 75/75 |

**The primary column.** The new Direct IPM is checked with its PSD-lifted Z, with the dual equality residual measured. The previous native-Z counts (35 / 31 / 20) become **39 / 36 / 25**. No cell lost its qualification.

**Where the gain comes from: cells whose lifted Z has a small residual off the face.**

* Where the reduction removed only an unused index or LP pieces: fap09, spar060-020-1_LS, neu1 and neu2, plus e_moment_quadknap at 1e-8.
* diamond_patch at Direct-S6, whose Z is no longer missing.
* In C.2's other columns, also neu3 and neu3g at 1e-4 under Direct-default and Direct-S8 (neu3g under Direct-S6 too). Their rebuilt duals are moderate.

**On the 11 instances whose rebuilt duals are large (B.1), every cell fails the primary check:** the off-face residual is far above every threshold (C.4). inc_1200 misses 1e-4 narrowly, with err3 1.5e-4.

**Previous convention-matched column.** The new Direct IPM checked with C − A*(y) qualifies exactly as before (70 / 67 / 54): the solutions are bitwise the previous ones.

**This comparison is asymmetric, and labelled so.** Comparing the PSD-lifted column with the historical cuSKY and cuLoRADS columns pits a slack whose dual residual is measured against slacks whose residual is zero by construction. The convention-matched comparison is the C − A*(y) column. The PLATO-style row reads the same way: with the PSD-lifted Z, 62 cells are accurate, 2 are "a" and 11 are "f". The previous native-Z run had 55 accurate cells and 20 without a native Z.

### C.2 Every configuration at every threshold (new Direct IPM: PSD-lifted Z / C − A*(y); in brackets the 20 facial-reduction instances)

| Configuration | 1e-4 | 1e-6 | 1e-8 | sum-normalized, PSD-lifted Z: 1e-4 / 1e-6 / 1e-8 |
|---|---|---|---|---|
| Direct-default | 62 / 74 [7 / 19] | 54 / 71 [5 / 16] | 25 / 54 [5 / 14] | 64 / 57 / 38 |
| Direct-S4 | 39 / 70 [4 / 19] | 0 / 6 [0 / 2] | 0 / 1 [0 / 1] | 50 / 1 / 0 |
| Direct-S6 | 54 / 75 [6 / 20] | 36 / 67 [4 / 18] | 0 / 5 [0 / 2] | 62 / 46 / 2 |
| Direct-S8 | 62 / 74 [7 / 19] | 54 / 71 [5 / 16] | 25 / 54 [5 / 14] | 64 / 57 / 38 |

### C.3 The six node3 errors: distributions (log10 of |error|; median [75th percentile, max]; cells with a valid Z)

| Configuration | Set | Z | err1 | err2 | err3 | err4 | err5 | err6 | max |
|---|---|---|---|---|---|---|---|---|---|
| default | 20 FR | lifted | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | 4.0 [7.6, 9.9] | -19.6 [-15.0, -8.1] | -8.6 [-8.2, -5.6] | -8.4 [-8.1, -5.2] | 4.0 [7.6, 9.9] |
| default | 20 FR | C − A*(y) | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | -300.0 [-300.0, -300.0] | -9.8 [-9.0, -3.9] | -8.6 [-8.2, -5.6] | -8.6 [-8.2, -5.6] | -8.3 [-6.9, -3.9] |
| default | 55 others | lifted | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -8.1 [-6.8, -5.5] | -300.0 [-300.0, -300.0] | -9.3 [-8.6, -6.2] | -8.2 [-7.4, -4.8] | -7.6 [-6.3, -4.8] |
| default | 55 others | C − A*(y) | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -300.0 [-300.0, -300.0] | -10.0 [-8.5, -6.7] | -9.3 [-8.6, -6.2] | -9.2 [-8.6, -6.2] | -8.4 [-7.9, -6.2] |
| S4 | 20 FR | lifted | -9.5 [-7.0, -4.8] | -15.8 [-6.8, -2.7] | 0.2 [4.5, 9.7] | -300.0 [-16.2, -12.4] | -4.7 [-4.7, -4.1] | -4.6 [-4.1, -2.6] | 0.2 [4.5, 9.7] |
| S4 | 20 FR | C − A*(y) | -9.5 [-7.0, -4.8] | -15.8 [-6.8, -2.7] | -300.0 [-300.0, -300.0] | -8.5 [-5.5, -3.1] | -4.7 [-4.7, -4.1] | -4.7 [-4.6, -4.1] | -4.7 [-4.6, -2.7] |
| S4 | 55 others | lifted | -7.0 [-5.5, -4.0] | -300.0 [-300.0, -4.2] | -4.5 [-3.9, -1.3] | -300.0 [-300.0, -300.0] | -5.0 [-4.3, -4.0] | -4.2 [-4.0, -1.3] | -4.1 [-3.8, -1.3] |
| S4 | 55 others | C − A*(y) | -7.0 [-5.5, -4.0] | -300.0 [-300.0, -4.2] | -300.0 [-300.0, -300.0] | -6.4 [-5.6, -2.8] | -5.0 [-4.3, -4.0] | -4.7 [-4.3, -4.0] | -4.5 [-4.1, -2.8] |
| S6 | 20 FR | lifted | -10.1 [-9.7, -6.5] | -16.5 [-8.2, -4.8] | 4.0 [6.8, 11.1] | -300.0 [-14.9, -8.1] | -6.6 [-6.2, -5.6] | -6.2 [-5.8, -4.3] | 4.0 [6.8, 11.1] |
| S6 | 20 FR | C − A*(y) | -10.1 [-9.7, -6.5] | -16.5 [-8.2, -4.8] | -300.0 [-300.0, -300.0] | -9.6 [-7.5, -4.6] | -6.6 [-6.2, -5.6] | -6.6 [-6.2, -5.6] | -6.6 [-6.1, -4.6] |
| S6 | 55 others | lifted | -9.2 [-7.6, -6.4] | -300.0 [-300.0, -6.3] | -6.2 [-5.9, -3.5] | -300.0 [-300.0, -300.0] | -7.1 [-6.5, -5.6] | -6.2 [-6.0, -3.1] | -6.0 [-5.6, -3.1] |
| S6 | 55 others | C − A*(y) | -9.2 [-7.6, -6.4] | -300.0 [-300.0, -6.3] | -300.0 [-300.0, -300.0] | -8.4 [-7.5, -4.9] | -7.1 [-6.5, -5.6] | -6.7 [-6.2, -5.6] | -6.5 [-6.2, -4.9] |
| S8 | 20 FR | lifted | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | 4.0 [7.6, 9.9] | -19.6 [-15.0, -8.1] | -8.6 [-8.2, -5.6] | -8.4 [-8.1, -5.2] | 4.0 [7.6, 9.9] |
| S8 | 20 FR | C − A*(y) | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | -300.0 [-300.0, -300.0] | -9.8 [-9.0, -3.9] | -8.6 [-8.2, -5.6] | -8.6 [-8.2, -5.6] | -8.3 [-6.9, -3.9] |
| S8 | 55 others | lifted | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -8.1 [-6.8, -5.5] | -300.0 [-300.0, -300.0] | -9.3 [-8.6, -6.2] | -8.2 [-7.4, -4.8] | -7.6 [-6.3, -4.8] |
| S8 | 55 others | C − A*(y) | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -300.0 [-300.0, -300.0] | -10.0 [-8.5, -6.7] | -9.3 [-8.6, -6.2] | -9.2 [-8.6, -6.2] | -8.4 [-7.9, -6.2] |

(log10 of 1e-300 marks an exact zero.)

**How the two conventions differ, in C.3.**

* **On the 55 instances without facial reduction:**
  * the native and reconstructed errors differ as in the previous report;
  * the native err4 is exactly 0 in every cell (the iterate's Z is interior), while C − A*(y) leaves the cone by up to 2e-7 in node3 terms at Direct-default and Direct-S8.
* **On the 20:**
  * the lifted Z's err3 dominates, with median log10 4.0 at Direct-default, S6 and S8, and 0.2 at S4;
  * its err4 stays at rounding level;
  * C − A*(y) has err3 = 0 by construction and its own err4, up to 8.8e-4 (swissroll at Direct-S4).
* **err1, err2 and err5 do not depend on Z**, so they are the same under both conventions.

### C.4 Dual equality residual and complementarity of the lifted Z

| Configuration | ‖Rd‖_F median [max], 20 FR | ‖Rd‖_F median [max], 55 others | err6 (node3) median [max], 20 FR | same-iterate cells: max \|⟨X,Z⟩ − ⟨X̃,Z̃⟩\| / Σ\|X∘Z\| | polished cells: median of that ratio | dual-form cells (X reconstructed by BRISK): max of that ratio |
|---|---|---|---|---|---|---|
| Direct-default | 1.4e+05 [1.7e+10] | 3.4e-08 [3.9e+02] | 3.8e-09 [6.6e-06] | 1.0e-13 (39 cells) | 1.1e-10 (31 cells) | 6.6e-10 (2 cells) |
| Direct-S4 | 3.3e+00 [1.0e+10] | 6.2e-05 [9.8e+05] | 2.6e-05 [2.3e-03] | 2.6e-14 (49 cells) | 1.6e-06 (20 cells) | 1.1e-05 (2 cells) |
| Direct-S6 | 1.4e+05 [5.7e+11] | 1.5e-06 [2.3e+04] | 6.2e-07 [4.8e-05] | 3.5e-14 (46 cells) | 6.8e-09 (25 cells) | 3.3e-07 (2 cells) |
| Direct-S8 | 1.4e+05 [1.7e+10] | 3.4e-08 [3.9e+02] | 3.8e-09 [6.6e-06] | 1.0e-13 (39 cells) | 1.1e-10 (31 cells) | 6.6e-10 (2 cells) |

**Reading C.4.**

* **Same iterate.** Where the returned X is the captured iterate's own (and not the dual form's reconstruction), complementarity on the original problem equals the reduced iterate's to at most 1.0e-13 of Σ\|X∘Z\|.
* **Polished X.** Where it is a polish, the two differ by up to 1.0e-3 of that sum. This mismatch makes err6 the largest native error while C − A*(y) qualifies in 13 cells each at Direct-default and Direct-S8, 9 at Direct-S4 and 10 at Direct-S6 (most of them among the 55).

## D. Performance

**The timed solver did not change, so no speedup or slowdown is claimed.**

* In every one of the 81 rerun cells, the timed and verification logs, X, y and C − A*(y) are identical to the previous campaign's (D.3), and so are the iteration counts (D.1).
* The new and previous median wall times differ by run-to-run variation only: their ratio has median 1.01 and ranges from 0.62 to 1.76. The extremes are sub-second instances.

**Additional time for the PSD lift.** The lift and its self-checks run only in verification runs (`CUSKY_ZNATIVE`), outside the timed solve. They are dense O(n³) operations per reduced block, on single-threaded OpenBLAS (`OPENBLAS_NUM_THREADS=1`, as the protocol sets it).

| Block | Lift | Self-checks |
|---|---|---|
| G60mc and G60_mb, order 7000 | 36.7 s | about as long again |
| biomedP, order 6514 | up to 43.5 s (Direct-S8) | about as long again |
| foot, order 2208 | 1.4 s | |
| Every other instance | below 1 s | |
| Maximum over all cells | 43.5 s | 40.9 s |

Summed over the 20 instances of one configuration, the lift takes 95–120 s. The longest verification run took 233 s (biomedP, with writing the matrices).

### D.1 The 81 rerun cells: previous and new timed runs (median wall seconds, iterations)

| Instance | default: d4 → new s (iters) | S4: d4 → new s (iters) | S6: d4 → new s (iters) | S8: d4 → new s (iters) | lift s (S6) | lift self-checks s (S6) | peak GPU MiB (S6) | peak RSS GB (S6) |
|---|---|---|---|---|---|---|---|---|
| biomedP | 100.1 → 106.7 (27) | 55.9 → 54.3 (17) | 58.6 → 59.4 (19) | 109.6 → 101.9 (27) | 3.0e+01 | 3.3e+01 | 2865.0 | 10.1 |
| cancer_100 | 4.6 → 4.7 (16) | 4.5 → 4.5 (13) | 4.6 → 4.6 (14) | 4.7 → 4.8 (16) | 2.2e-02 | 1.8e-02 | 0.0 | 0.3 |
| e_moment_quadknap_17_100_0.5_2_2 | 2.0 → 2.1 (15) | 1.6 → 1.6 (8) | 1.8 → 1.8 (11) | 1.9 → 2.2 (15) | 5.5e-05 | 0.0e+00 | 969.0 | 0.6 |
| e_moment_stable_17_0.5_2_2 | 0.8 → 1.3 (11) | 0.7 → 0.7 (8) | 0.8 → 0.8 (10) | 0.9 → 0.9 (11) | 1.6e-03 | 1.1e-04 | 0.0 | 0.3 |
| fap09 | 5.7 → 6.2 (17) | 5.1 → 5.2 (13) | 5.4 → 5.8 (15) | 5.9 → 6.0 (17) | 0.0e+00 | – | 2395.0 | 2.2 |
| foot | 14.4 → 14.7 (16) | 8.5 → 8.7 (13) | 8.7 → 8.7 (14) | 14.4 → 14.1 (16) | 1.4e+00 | 1.4e+00 | 1041.0 | 1.8 |
| G40_mb | 6.7 → 6.8 (17) | 5.8 → 6.1 (13) | 6.6 → 6.4 (15) | 6.7 → 6.6 (17) | 7.1e-01 | 6.9e-01 | 1017.0 | 1.7 |
| G48_mb | 11.1 → 11.6 (10) | 11.0 → 11.0 (9) | 11.0 → 11.2 (9) | 11.2 → 11.3 (10) | 1.3e-03 | 0.0e+00 | 0.0 | 1.9 |
| G60_mb | 63.1 → 66.5 (16) | 51.5 → 52.5 (13) | 54.8 → 52.6 (14) | 66.3 → 63.2 (16) | 2.5e+01 | 2.8e+01 | 3115.0 | 10.4 |
| G60mc | 67.0 → 62.0 (16) | 50.6 → 51.9 (13) | 55.4 → 51.6 (14) | 61.2 → 61.5 (16) | 3.7e+01 | 4.1e+01 | 3115.0 | 10.4 |
| hand | 4.1 → 3.9 (15) | 3.5 → 3.8 (12) | 4.1 → 4.1 (14) | 4.0 → 4.1 (15) | 3.2e-01 | 2.9e-01 | 945.0 | 1.1 |
| inc_1200 | 26.3 → 26.5 (34) | 17.8 → 17.3 (22) | 18.9 → 18.7 (25) | 26.9 → 26.2 (34) | 1.9e-01 | 1.5e-01 | 1499.0 | 1.6 |
| neu1 | 0.3 → 0.4 (19) | 0.3 → 0.3 (11) | 0.4 → 0.3 (15) | 0.3 → 0.4 (19) | 1.5e-05 | 0.0e+00 | 0.0 | 0.3 |
| neu2 | 0.3 → 0.3 (15) | 0.3 → 0.4 (12) | 0.3 → 0.4 (13) | 0.3 → 0.6 (15) | 2.3e-05 | 0.0e+00 | 0.0 | 0.3 |
| neu3 | 0.2 → 0.3 (12) | 0.2 → 0.2 (7) | 0.2 → 0.3 (9) | 0.2 → 0.3 (12) | 1.6e-03 | 3.9e-05 | 0.0 | 0.3 |
| neu3g | 0.2 → 0.3 (12) | 0.2 → 0.3 (7) | 0.3 → 0.3 (10) | 0.3 → 0.3 (12) | 1.4e-03 | 3.5e-05 | 0.0 | 0.3 |
| spar060-020-1_LS | 0.7 → 0.8 (17) | 0.9 → 0.6 (14) | 0.6 → 0.6 (15) | 0.6 → 0.8 (17) | 0.0e+00 | – | 0.0 | 0.3 |
| swissroll | 26.7 → 26.0 (61) | 7.8 → 7.7 (13) | 26.3 → 26.4 (61) | 26.3 → 26.3 (61) | 1.0e-01 | 7.8e-02 | 977.0 | 1.3 |
| taha1b | 1.4 → 1.8 (18) | 1.0 → 1.1 (11) | 1.2 → 1.2 (14) | 1.5 → 1.4 (18) | 2.3e-03 | 3.3e-04 | 0.0 | 0.3 |
| tiger_texture | 11.0 → 10.6 (32) | 6.6 → 6.4 (21) | 8.7 → 8.8 (25) | 11.0 → 11.0 (32) | 3.5e-01 | 4.2e-01 | 963.0 | 1.3 |
| diamond_patch | (reused) | (reused) | 76.4 → 74.3 (80) | (reused) | 0.0e+00 | – | 4763.0 | 8.2 |

### D.2 SGM₁₀ over the 75 instances (wall seconds; unsolved = 10,800 s)

| View | Unpenalized SGM₁₀, new Direct | New Direct, PSD-lifted Z | New Direct, C − A*(y) | Historical cuSKY | cuLoRADS 1.1.0 |
|---|---|---|---|---|---|
| A (PLATO-style) | 10.1 s | 38.4 s | 10.1 s | 9.3 s | 272.0 s |
| B (1e-4) | 7.1 s | 347.2 s | 15.9 s | 19.9 s | 5524.1 s |
| C (1e-6) | 8.3 s | 472.0 s | 25.0 s | 27.2 s | 8028.8 s |
| D (1e-8) | 10.1 s | 1242.6 s | 100.9 s | 105.2 s | 9944.7 s |

**Reading D.2.**

* **The C − A*(y) column** differs from the previous report's (10.0, 15.8, 25.1, 100.8 s) only through the re-measured wall times of the 81 rerun cells.
* **The PSD-lifted column** is lower than the previous native-Z SGM₁₀ (97.5, 504.8, 730.5 and 1,963 s). This is **not a solver speedup**: more cells qualify under the native convention, and unqualified cells count 10,800 s.
* **The unpenalized column** is the timed solver's own SGM₁₀ over the 75 instances.

**Total successful instances** (each configuration at its own threshold):

| Check | 1e-4 | 1e-6 | 1e-8 |
|---|---|---|---|
| PSD-lifted Z | 39 | 36 | 25 |
| C − A*(y) | 70 | 67 | 54 |

C.2 gives every configuration at every threshold.

### D.3 Provenance of the 300 cells

| Configuration | cells | rerun (d7) | reused (d4 timed runs) | reused: d7 regression identical to d4 | final verification (d8) identical to its reference | of which the native Z is new | final verification log = timed log | rerun (d7) vs d4: r1 log / verification log / X / y identical |
|---|---|---|---|---|---|---|---|---|
| Direct-default | 75 | 20 | 55 | 55 of 55 | 75 of 75 | 1 | 75 | 20 / 20 / 20 / 20 of 20 |
| Direct-S4 | 75 | 20 | 55 | 55 of 55 | 75 of 75 | 0 | 75 | 20 / 20 / 20 / 20 of 20 |
| Direct-S6 | 75 | 21 | 54 | 54 of 54 | 75 of 75 | 0 | 75 | 21 / 21 / 21 / 21 of 21 |
| Direct-S8 | 75 | 20 | 55 | 55 of 55 | 75 of 75 | 1 | 75 | 20 / 20 / 20 / 20 of 20 |

**Memory.** The timed solve is unchanged, so its peaks are the previous campaign's.

* **GPU.** Over the 75 instances the peak is 63,689 MiB (theta123, a reused cell). Over the 81 rerun cells it is 4,763 MiB (diamond_patch).
* **Host.** The rerun cells' timed runs peak at 19.4 GB of RSS. Their verification runs peak at 21.4 GB: they add the lift's dense work arrays (T, TᵀT, the factors, Z_o and the self-checks' product, each about n² doubles: about 2.4 GB for order 7000).

## E. Scientific conclusions

**1. Were all 20 original-coordinate Z matrices recovered?**

**Yes: in all four configurations, 80 of 80 cells.** diamond_patch at Direct-S6 is recovered too: its Z comes from the iterate of the embedding's probe candidate, with the returned solution unchanged. So **all 300 cells** now have an original-coordinate native or PSD-lifted Z derived from the actual IPM iterate.

How the 20 divide:

| Instances | How their Z is obtained |
|---|---|
| G40_mb, G60_mb, G60mc, biomedP, cancer_100, e_moment_stable, foot, hand, inc_1200, swissroll, tiger_texture; and taha1b, neu3, neu3g after their symmetry reductions | The semidefinite lift of A.2 |
| G48_mb, neu1, neu2, e_moment_quadknap | An LP selection, or blocks the reduction removed |
| fap09, spar060-020-1_LS | The dual form: BRISK's own map of the dual form's primal |

**What it took.**

* Build d7 recovered 78 of the 80.
* inc_1200 at Direct-default and Direct-S8 returns BRISK's second point (`alt_judge`). Build d8 captures that point's own Z (A.6).

**2. Do the recovered Z matrices satisfy the PSD cone condition?**

**Yes.**

* **All 300 exported Zs pass the checker's test** λ_min ≥ −10 × the eigenvalue rounding bound.
* **The most negative λ_min** of any cell is 7% of its rounding bound. 39 cells, all among the 80 facial-reduction cells, have a slightly negative λ_min within rounding: the rounding of the serialized dense matrix, not an indefinite lift.
* **Every lifted semidefinite block carries the factor certificate F** (Z = FFᵀ), except biomedP at Direct-default and Direct-S8. There Z̃'s own λ_min is −1.3e-13, so the congruence form was used. The lifted Z is still PSD to rounding: −1.7e-13 against a bound of 2e-12.
* **The reduced native Z passes the same PSD test** in all 300 cells (its λ_min is at least −1.3e-13).
* **No eigenvalue clipping or other correction was applied.**

**3. How large are their dual equality residuals?**

**Small on the face, large off it, wherever a genuine face was exposed.**

* **On the face, the residual is the IPM's own.** In the 44 cells checked independently, ‖QᵀRdQ‖_F has median 2.0e-8 and ranges from 9.4e-12 to 5.5e-2. The largest is swissroll, whose returned X is polished.
* **Off the face**, ‖Rd‖_F has median 6.4e6 and ranges from 3.0e-4 (inc_1200) to 5.7e11 (tiger_texture).
* **In node3 terms**, err3 over the 80 facial-reduction cells has median 7.5e2 and reaches 1.2e11.
* **By instance:**
  * 1.3 to 1.2e11 on 11 instances: G40_mb, G60_mb, G60mc, biomedP, cancer_100, e_moment_stable, foot, hand, swissroll, taha1b and tiger_texture;
  * 1.5e-4 on inc_1200, and 8e-6 to 9e-4 on neu3 and neu3g;
  * at most 5.3e-5 where the reduction removed only an unused index or LP pieces (G48_mb: 4.1e-3).
* **The residual grows with accuracy on most of the large ones.** For 7 of those 11 instances, err3 grows by 2 to 5 orders of magnitude from Direct-S4 to Direct-S8, as the reduced slack becomes more singular (A.3 v).
* **For comparison, on the 55 instances without facial reduction** the native err3 has median 3.8e-8 and is at most 4.9e-2.

**4. How much complementarity is preserved?**

**All of it, for matching iterates.**

* **Same iterate.** In the 173 cells whose returned X is the captured iterate's own (outside the dual form), ⟨X, Z⟩ on the original problem equals the reduced iterate's ⟨X̃, Z̃⟩ to at most 1.0e-13 of Σ\|X∘Z\|: rounding.
* **Polished X.** In the 107 cells whose returned X is BRISK's polish (outside the dual form), the two differ (median 8.9e-10, at most 1.0e-3, of that sum). The metadata says so, and both values are reported.
* **The cost of the polish.** That mismatch is the largest native error in 9 to 13 cells per configuration, almost all among the 55, while C − A*(y) qualifies (C.4).
* **The dual form (8 cells).** The original X is BRISK's reconstruction from the dual form's y, so its complementarity is not the iterate's. The difference is at most 1.1e-5.

**5. Did any mappings materially change the solver results?**

**No.**

* **All 300 final verification runs** (build d8) have logs, X, y and C − A*(y) bitwise identical to their references: the previous campaign for the 219 reused cells, the d7 rerun for the 81 rerun cells.
* **All 81 rerun cells** (build d7) are identical to the previous campaign in their timed and verification logs, X, y and C − A*(y).
* **The reused cells' native Zs** are bitwise the previous campaign's, in the d7 regression and in the final runs.
* **In 79 of the 81 rerun cells, the lifted Z of d8 is bitwise d7's.** The other 2 are inc_1200's newly captured second point.

The export is opt-in, and it only copies and maps.

**6. How many of the 75 instances pass each target precision under the new primary check?**

With each configuration at its own threshold:

| Check | 1e-4 (Direct-S4) | 1e-6 (Direct-S6) | 1e-8 (Direct-S8) |
|---|---|---|---|
| PSD-lifted Z (new primary) | **39** | **36** | **25** |
| Previous native Z | 35 | 31 | 20 |
| C − A*(y), unchanged | 70 | 67 | 54 |

Under the PLATO-style flags with Direct-default, the PSD-lifted Z gives 62 accurate cells, 2 "a" and 11 "f".

**7. What fraction of historical native-Z failures came from missing lifting rather than numerical convergence?**

### E.7 The previous experiment's native-Z failures, by cause (each configuration at its own threshold)

| Threshold (configuration) | Previous native-Z failures | ... without a native Z (facial reduction; diamond_patch S6) | ... of these, now qualified with the lifted Z | ... err3 the largest error, C − A*(y) passes | ... err3 the largest error, C − A*(y) fails too | ... a polished X (err6 the largest) | ... numerics | Previous failures with a native Z |
|---|---|---|---|---|---|---|---|---|
| 1e-4 (Direct-S4) | 40 | 20 | 4 (fap09, neu1, neu2, spar060-020-1_LS) | 13 | 1 (swissroll) | 2 (e_moment_quadknap_17_100_0.5_2_2, inc_1200) | 0 | 20 |
| 1e-6 (Direct-S6) | 44 | 21 | 5 (diamond_patch, fap09, neu1, neu2, spar060-020-1_LS) | 13 | 2 (cancer_100, swissroll) | 1 (e_moment_quadknap_17_100_0.5_2_2) | 0 | 23 |
| 1e-8 (Direct-S8) | 55 | 20 | 5 (e_moment_quadknap_17_100_0.5_2_2, fap09, neu1, neu2, spar060-020-1_LS) | 9 | 6 (biomedP, cancer_100, foot, inc_1200, swissroll, tiger_texture) | 0 | 0 | 35 |

**What the table shows.**

| Threshold | Previous native-Z failures | Without a native Z | With a native Z |
|---|---|---|---|
| 1e-4 | 40 | 20 (50%) | 20 (50%) |
| 1e-6 | 44 | 21 (48%) | 23 (52%) |
| 1e-8 | 55 | 20 (36%) | 35 (64%) |

The failures without a native Z were all on facially reduced instances, plus diamond_patch at Direct-S6. The failures with a native Z come from convergence, the stopping normalization, or numerics.

**Only about one failure in ten came from the missing lift alone.** Recovering the lift qualifies 4, 5 and 5 of them: 10%, 11% and 9% of all failures.

**Most of the other facially reduced cells fail on the lifted Z's dual residual off the face.**

* 13, 13 and 9 cells fail on it while C − A*(y) passes. In 1, 2 and 6 more, err3 is also the largest error, but C − A*(y) fails as well.
* That residual is neither a lifting error nor a lack of convergence. The reduced IPM converged on the face, where its residual is the IPM's own (question 3).
* The residual reflects the original problem: it has no primal interior point, so its dual need not be attained, and no PSD Z with T'ZT = Z̃ satisfies dual equality for the returned y off the face.

**The rest** fail because the returned X is a polish that no longer matches the iterate's Z: 2, 1 and 0 cells.

**8. How does the new Direct IPM compare with cuLoRADS under both evaluation conventions?**

**cuSKY is far ahead under either convention.**

| Comparison | 1e-4 / 1e-6 / 1e-8 qualified | SGM₁₀ B / C / D | SGM₁₀ PLATO-style (A) |
|---|---|---|---|
| Direct IPM, C − A*(y) | 70 / 67 / 54 | 15.9 s / 25.0 s / 100.9 s | 10.1 s |
| Direct IPM, PSD-lifted Z | 39 / 36 / 25 | 347.2 s / 472.0 s / 1,242.6 s | 38.4 s |
| cuLoRADS 1.1.0, C − A*(y) | 10 / 4 / 1 | 5,524 s / 8,029 s / 9,945 s | 272.0 s |

* **Convention-matched** (C − A*(y) for both): the first and third rows.
* **Asymmetric** (cuSKY's PSD-lifted Z against cuLoRADS's C − A*(y)): the second and third rows. This comparison is biased against cuSKY. Its slack must satisfy dual equality on its own, while cuLoRADS's satisfies it by construction. cuSKY is still ahead.

**9. Is PSD-preserving native-Z output suitable as the standard output contract for cuSKY?**

**As an export, yes. As the only accuracy criterion for facially reduced problems, no.**

What makes it a good export:

* It is cheap, apart from a dense O(n³) step on large reduced blocks.
* It is opt-in and changes nothing in the solve.
* It is PSD by construction, with a factor certificate, and is verified after serialization.
* It carries complete metadata: the source iterate, the maps, the lift per block, the residuals of its self-checks, whether X was polished.
* It says the truth about the iterate's dual infeasibility, which C − A*(y) hides.

Why it cannot be the only criterion on a facially reduced problem:

* Its dual equality residual is dominated by the part off the face.
* That part is not a convergence defect. It follows from the missing interior point (A.3 v).
* Judged alone, it fails most such instances by orders of magnitude (the 11 whose rebuilt duals are large), however well the solver converged.

**The recommended output contract for facially reduced problems** has three parts:

1. `Z_psd_lifted` with its metadata, as the PSD dual slack.
2. `Z_native_reduced` with the basis T, as the certificate of the reduced problem's optimality. That certificate is exact: its residual on the face is the IPM's own.
3. C − A*(y), labelled as a reconstruction, with its own PSD violation.

The evaluation convention must always be stated. A native-versus-reconstructed comparison between solvers is asymmetric, and should be labelled as such.

**10. What additional changes are needed to improve internal dual feasibility without sacrificing PSD?**

* **Stop on the native Z.** BRISK's stopping test and its polishes judge the point with Z = C − A'y. A test on the native Z's residual in the node3 normalization, ‖C − A*(y) − Z‖_F / (1 + ‖C‖_max), would let the IPM keep iterating until its own slack meets the target. The previous report found this residual to be the binding error in 20–23 of 55 cells per configuration.
* **Restore dual feasibility at the end, with Z kept positive definite.** A final dual-only Newton correction (A*(δy) + δZ = Rd) with a fraction-to-boundary step on Z reduces the residual and keeps Z PD. It changes y, so it belongs to the solver, not to the export.
* **Keep X, y and Z from one iterate.** The X polishes give a returned X that no longer matches the iterate's Z. In 9 to 13 cells per configuration, mostly among the 55, that mismatch (err6) is the largest native error while C − A*(y) qualifies (C.4). Polishing the triple together, or returning the iterate when the polish gains little, keeps the same-iterate complementarity.
* **For facially reduced problems, export the reduction's certificate.** That is the exposing matrices and their multipliers, together with T and Z̃. The original dual is generally not attained, so no PSD Z with a small residual off the face exists for the returned y. A certificate in that form is complete and exact. The other option is to report the residual on the face, which is what the reduced problem controls. Moving y along the exposing directions only trades the residual for the norm of y.
* **Speed up the lift on large blocks.** Use T's sparsity: a rank-one face changes TᵀT by a rank-one term. Or use the GPU BLAS that cuSKY already links. The dense lift took up to tens of seconds per block of order about 7000 (D).

## F. Limitations

* **The lift is not unique off the face.**
  * Every Z with TᵀZT = Z̃ has the same block on the face. The lift's choice of zero elsewhere is the extension of least norm (A.3 iii).
  * Its residual off the face is set by BRISK's rebuilt duals of the removed constraints, not by the IPM.
  * Filling the off-face blocks from C − A*(y) would be a partial reconstruction. It was not done.
* **The dual form (fap09, spar060-020-1_LS).**
  * The original Z is the IPM's own: the dual form's primal X′.
  * The original X is BRISK's reconstruction from the dual form's y. ⟨X, Z⟩ there is therefore not the iterate's complementarity.
  * With a polished X′ (spar060 at Direct-S6), Z comes from the captured X′ and y from the polished point.
* **A polished X.** In some cells the returned X is BRISK's polish of the captured point: the metadata's `x_polished`. ⟨X, Z⟩ with the returned X is then not the iterate's complementarity, so both values are reported.
* **The independent basis check** applies where the postsolve's problem is the problem as read: the plain facial-reduction instances. Elsewhere (symmetry, sign symmetry, the trace bound, the free elimination, the dual form), the lift rests on:
  * the solver's own self-checks of the identity and the orientation;
  * the checker's PSD, residual and complementarity checks on the original data.
* **Cost.** The lift and its self-checks are dense O(n³) per reduced block. They run single-threaded (OpenBLAS with `OPENBLAS_NUM_THREADS=1`, as in the protocol) and only in verification runs, outside the timed solve.
* **Maps not implemented.** None of these stages occurs on PLATO; each would make the export unavailable, with the reason stated:
  * the *-algebra reduction;
  * the overlap form of the chordal conversion;
  * facial reduction together with a chordal conversion;
  * blkscale and the moment ellipsoid;
  * second-order-cone blocks.

  The solve's second point (`alt_judge`), unmapped in d7, is mapped in d8.
* **The unit tests ran on an A100** (gpu_test). The pilot, the regression and the rerun ran on H200.
* **What was reused and kept fixed.**
  * The timed runs of the 219 reused cells come from the previous campaign (build d4). The regression shows the new build produces the same solutions; their timings were not measured again.
  * cuLoRADS 1.1.0 and the historical cuSKY cells were reused, not rerun, exactly as in the previous report.
  * BRISK's stopping rule is unchanged, as the brief requires.

## G. Provenance and reproduction

| Item | Value |
|---|---|
| Code commits on `Direct-IPM` | d3b8c9a3 (hooks v5, checker, tests; build d7); aaa19426 (hooks v6, build d8; the pilot, regression and rerun data); this report's commit adds the final verification, its checks and the analysis |
| Builds | `cusky-d7`: SHA-256 `bce319404b51d3f23bc46ee73f30012500f27943361d1f62e7428547d8d0301a`. `cusky-d8`: SHA-256 `148170d8587ce9937666eeabae615324c7aceb854ebfc4d6421bd99c5a58e22d`. Both are regenerated bit for bit by `tools/prepare_sources.sh` at their commits |
| Checker | `tools/dimacs_check.py`, SHA-256 `b8da1328f3cc1ea756e10a654c3764a0c97958e6b3f3aefa3b5c1d3324b32290`, the same in every check run |
| Tests (gpu_test, A100) | 61919312 (d7, 21/25), 61920236 (d7, 25/25), 61921094 (d7, 26/26), 61946264 (d8, 29/29) |
| H200 jobs | Pilot: 61921099. Regression (d7): 61921101, 61921103, 61921128. Rerun (d7): 61931175, 61931178, 61931184, 61931188. Final verification (d8): 61947357, 61947359, 61947360, 61947361, 61947362, 61947363 |
| CPU jobs | Checks: 61929259 (pilot), 61928096 (regression), 61932063 (rerun), 61947399 (final). Comparison with the previous campaign: 61932066. Table rebuild: 61954916 |
| Reused | Timed runs of the 219 reused cells: the previous campaign (61889370, 61889375, 61889378, 61889380; build d4). The historical cuSKY and cuLoRADS 1.1.0 cells: `results/plato75/analysis/plato75_per_instance.csv` |
| H200 result runs | **854**: 25 pilot + 219 regression + 229 rerun timed + 81 rerun verification + 300 final verification. One warm-up run per job (14) is not counted |
| GPU time | 5.45 GPU-hours of job time: pilot 0.56, regression 1.14, rerun 1.77, final 1.98 |
| Merged cells | `results/plato75_direct_ipm_psd_lifted/analysis/lift_cells.csv`: 300 rows, one per (configuration, instance). Per row: `cell_source` (reused or rerun), the timed and verification jobs and builds, `regression_identical`, `final_identical` with the reference, the checker's results |

**Reproduction.** `results/plato75_direct_ipm_psd_lifted/README.md` gives the commands: build, tests, pilot, regression, rerun, final verification, checks, analysis, tables. The tables of this report are generated by `bench/plato75_direct/report_tables_lift.py` (`analysis/report_tables.md`), and the numbers in its text by `report_facts_lift.py` (`analysis/report_facts.json`).

**Preserved, unchanged.** `results/plato75/`, `results/plato75_direct_ipm_native_z/` and `docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md`. `main` is untouched.

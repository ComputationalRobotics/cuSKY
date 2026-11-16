# Is the DIMACS computation right? (2026-11-16)

This audit answers one question: do the DIMACS errors behind the 75-instance comparison compute what the 7th DIMACS Challenge defines? It covers:

* the independent checker `tools/dimacs_check.py`, which decides every result;
* the errors cuSKY prints, which it inherits from BRISK 1.6.5 unchanged;
* the errors cuLoRADS prints.

## Verdict

* **The checker is correct.** It computes node3's six errors as the page defines them. Every quantity that cuSKY prints, it reproduces, and so does every quantity cuLoRADS prints whenever cuLoRADS computes the same thing.
* **cuSKY's printed errors are not node3's errors.** They are node3's six formulas, but divided by 1 + Σ|b_i| and 1 + Σ|C_ij| instead of 1 + max|b_i| and 1 + max|C_ij|. cuSKY's OPTIMAL status is decided on these values.
  * The formulas, the residuals, the eigenvalue tests and the objectives are right.
  * The normalization is BRISK's. It is more lenient than node3's by up to the number of constraints, or of entries of C.
  * This is documented (README, "Stopping test"), and no result depends on it: every view is decided by the checker.
* **cuLoRADS's printed errors do not always describe the solution it saves.** In some runs they understate its errors, in others they overstate them. Its printed dual infeasibility is also a different measure from err4. The benchmark scores the saved solution, measured by the checker.
* **One rule of the protocol is stricter than node3's text.** node3 defines err6 only when X and Z are both in the cone, but the protocol counts |err6| always. This changes:
  * nothing in views B–D;
  * nothing for cuSKY;
  * one cuLoRADS instance in view A (rose15);
  * a few cuLoRADS instances in the sum-normalized views (below).

## 1. The definition

`../source/dimacs_node3_2026-11-14.html` is plato.asu.edu/dimacs/node3.html, the page PLATO cites, as archived on 2026-11-14. The checker implements it as follows:

* **err1** = ‖A(X) − b‖₂ / (1 + ‖b‖₁)
* **err2** = max(0, −λmin,K(X)) / (1 + ‖b‖₁)
* **err3** = ‖A*(y) + Z − C‖ / (1 + ‖C‖₁)
  * Z := C − A*(y), so err3 = 0. The page prescribes this "for codes that do not maintain z", and BRISK's own measure does the same.
* **err4** = max(0, −λmin,K(Z)) / (1 + ‖C‖₁)
* **err5** = (⟨C,X⟩ − b'y) / (1 + |⟨C,X⟩| + |b'y|)
  * err5 is signed. The page explains that a negative err5 is "worse" than a positive one of the same size, so qualification uses |err5|.
* **err6** = ⟨X,Z⟩ / (1 + |⟨C,X⟩| + |b'y|), "when x and z are both in K, that is err2 = err4 = 0".

λmin,K is the smallest eigenvalue over the semidefinite blocks and the smallest LP component.

The page defines "‖a‖₁" as "the absolute value of the largest component of a". The checker reads this as max_i |a_i|. The literal alternative, |max_i a_i|, is not a norm: it is 0 for a = (−1, 0).

## 2. cuSKY: the checker against cuSKY's printed errors

`crosscheck_printed.txt` (by `bench/plato75/crosscheck_printed.py`) compares two sets of numbers for each of the 225 cuSKY solutions (S4, S6 and S8 × 75):

* the checker's sum-normalized errors;
* the "DIMACS errors" line in the log of the run that saved the solution (2 printed digits).

| error | agree | how BRISK computes it |
|---|---|---|
| err1 | 225 / 225 | the residual, as the checker |
| err2 | 225 / 225 | an upper bound from Cholesky tests (postsolve.c, `ps_lammin_tol`): 0 if X factors; δ = 1e-12 (1 + Σ\|b\|) if X + δI factors; a ladder of shifts beyond. Agreement means BRISK's value is at least the exact one, or both are at the eigensolver's rounding level (24 runs: BRISK prints 0, and the exact λmin is about −1e-16) |
| err3 | 225 / 225 | 0: Z = C − A'y |
| err4 | 210 / 225 | as err2. The other 15 are below the exact value, all on the 7 instances BRISK solves on its fixed-diagonal low-rank path (bm.c; G48mc, G55mc, G59mc, checker_1.5, ice_2.0, p_auss2_3.0, torusg3-15), where λmin(Z) is estimated. The largest gap is 1.0e-9 against a printed 0 (torusg3-15, S4, tolerance 1e-4). At the default S8 the largest is 1.0e-12 against 9.2e-13. None comes near the run's tolerance |
| err5 | 223 / 225 | the other two: 4.3e-9 printed against 4.17e-9 (cancer_100, S8), and −1.5e-13 against −1.67e-13 (G48_mb, S8) |
| err6 | 221 / 225 | the other four differ by at most about the rounding scale of ⟨X,Z⟩, ε Σ\|X_ij Z_ij\| / (1 + \|⟨C,X⟩\| + \|b'y\|) |

So the checker and cuSKY compute the same six quantities. node3's errors and cuSKY's printed errors differ only in the denominators:

* 1 + max|b_i| against 1 + Σ|b_i|;
* 1 + max|C_ij| against 1 + Σ|C_ij|.

BRISK's sums run over the full symmetric C, counting off-diagonal entries twice (problem.c:1772, postsolve.c:331). They exclude a trace-bound row that BRISK may add itself.

## 3. cuLoRADS: the checker against cuLoRADS's printed errors

The same script compares 552 cuLoRADS runs. Its "Solution Information" table prints "primal infeasibility (DIMACS)", "dual infeasibility (DIMACS)" and "primal dual gap (DIMACS)" to 7 digits. Twelve runs (biggs and neu2c) print no dual infeasibility and are skipped.

| printed value | equal to 7 digits | within 1e-3 | 1e-3 to 10% | printed lower by > 10% | printed higher by > 10% |
|---|---|---|---|---|---|
| gap against \|err5\| | 507 | 43 | 2 | 0 | 0 |
| primal infeasibility against err1 | 371 | 121 | 17 | 30 (12 instances) | 13 (5 instances) |
| dual infeasibility against err4 | 311 | 25 | 42 | 19 (10 instances) | 155 (31 instances) |

The gap equals the checker's |err5|, so cuLoRADS uses the sum normalization, as the protocol states. Where its other values differ, `diag_printed_vs_saved.py` recomputed the saved solution in more detail (`diag.sh`, `diag2.sh`; outputs `diag-out.txt` and `diag2-out.txt`, CPU jobs 61189829 and 61190183).

In every run examined, the printed dual infeasibility or gap equals the checker's value on the saved solution. So the checker reads the saved X and y correctly. The differences are in what cuLoRADS prints:

* **Primal infeasibility, printed too low.** The printed value leaves out the residual of the structured (low-rank) constraint that the log reports ("structured terms: … A=1"), the instance's last row.

  | run | residual of the last row | printed | checker's err1, sum-normalized |
  |---|---|---|---|
  | G40_mb, L6 r1 | 2.4e-2 | 8.6e-10 | 1.2e-5 |
  | G60_mb, L8 r1 | 8.2e-4 | 1.9e-16 | 1.2e-7 |
  | foot, L8 r1 | 2.0e-3 | 1.5e-11 | 8.8e-7 |
  | hand, L8 r1 | 7.3e-2 | 2.8e-14 | 5.6e-5 |

  G40_mb's L5 run prints the same quantity with that row included: 6.805e-7, equal to the checker's value.
* **Primal infeasibility, printed too high.** 1tc.2048 (L8 r1) prints 0.528, while the saved solution's err1 is 5.6e-5. 1et.2048 and prob_2_4_0/1 are similar.
* **Dual infeasibility, a different measure.** On the three multi-block runs examined, the printed value is the sum over blocks of max(0, −λmin(Z_k)), over 1 + Σ|C_ij|:

  | run | that sum | printed | err4, sum-normalized |
  |---|---|---|---|
  | NH3, L4 r1 | 1.7757e-4 | 1.775689e-4 | 1.79e-5 |
  | BH2, L4 r1 | 2.0549e-4 | 2.054929e-4 | 2.29e-5 |
  | CH2, L4 r1 | 1.2719e-4 | 1.271861e-4 | 1.41e-5 |

  err4 takes the single most negative eigenvalue. Two more multi-block runs lie between err4 and the sum: Bex2_1_5 and shmup4. Single-block runs print err4 exactly, for example G48_mb, G60_mb and 1tc.2048.
* **Dual infeasibility, printed too low.** Some runs print a much smaller value than the exact eigenvalue gives:

  | run | λmin(Z) | printed | err4, sum-normalized |
  |---|---|---|---|
  | swissroll, L4 r1 | −0.027 (‖Z‖ 4.6e5) | 0 | 3.3e-5 |
  | neu2g, L6 r1 | | 2.0e-5 | 9.5e-4 |
  | neu3, L8 r1 | | 3.7e-11 | 1.1e-5 |

  cuLoRADS is binary-only, so how it computes this value cannot be read.

Suppose qualification used cuLoRADS's printed values instead of the checker's, both sum-normalized:

| threshold | runs that would pass, but fail the checker | runs that would fail, but pass the checker |
|---|---|---|
| 1e-4 | 11 | 22 |
| 1e-6 | 16 | 6 |
| 1e-8 | 2 | 1 |

The protocol scores what a user receives, the saved solution.

## 4. The err6 rule: a sensitivity check

Qualification uses the maximum of all six |err_j|, the rule BRISK applies to itself (`brisk_acc_err`). node3 defines err6 only when err2 = err4 = 0.

`PLATO75_ERR6=in_cone bench/plato75/analyze.py` reads the page literally: err6 counts only when X and Z are in the cone to the eigensolver's rounding (ε n max|λ|). The output is in `err6_in_cone/`, and the comparison in `err6_in_cone/compare_with_protocol.txt`. The default (`always`) reproduces the committed analysis byte for byte.

| view | cuSKY | cuLoRADS solved or flags: protocol → literal | cuLoRADS SGM₁₀ | ratio |
|---|---|---|---|---|
| A (node3) | unchanged | f 18 → 17, a 35 → 36 (rose15) | 272 → 256 | 29.2 → 27.5 |
| B, C, D (node3) | unchanged | unchanged | unchanged | unchanged |
| A_sum | unchanged | f 4 → 3, a 21 → 22 (rose15) | 101 → 94.8 | 10.9 → 10.2 |
| B_sum | unchanged | 37 → 40 | 756 → 625 | 81.1 → 67.0 |
| C_sum | unchanged | 21 → 23 | 2,368 → 2,081 | 216 → 190 |
| D_sum | unchanged | 12 → 13 | 4,661 → 4,317 | 224 → 207 |

The protocol's rule is stricter than node3's text in these few runs. It is applied to both solvers alike, and it does not change the ranking in any view.

## Reproduce

```
python3 bench/plato75/crosscheck_printed.py results/plato75 > results/plato75/dimacs_audit/crosscheck_printed.txt
srun -p test -c 8 --mem=96G -t 00:40:00 results/plato75/dimacs_audit/diag2.sh     # (and diag.sh)
PLATO75_CHECKS=results/plato75/checks_final PLATO75_OUT=results/plato75/dimacs_audit/err6_in_cone \
  PLATO75_ERR6=in_cone python3 bench/plato75/analyze.py
```

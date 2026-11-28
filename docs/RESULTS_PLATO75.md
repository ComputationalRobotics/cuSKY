# cuSKY vs cuLoRADS on the 75 PLATO sparse-SDP instances: results

The current H200 measurements for the SDP default of `1e-4` and the two stricter tolerances are in the [current results](../results/plato75_refresh/README.md) and [paired BRISK comparison](../results/brisk75_paired/README.md). The experiments documented below give the historical measurements for their respective builds.


> **Current numbers (2026-11-24):** [results/plato75_current/README.md](../results/plato75_current/README.md): cuSKY build d11 (`CUSKY_DIRECT_ONLY=1`) and the same cuLoRADS runs, judged by the DIMACS error. This report describes the cuSKY build b33 runs of 2026-11-15/16.

This report compares cuSKY with cuLoRADS 1.1.0, the GPU code on PLATO's sparse-SDP page, on all 75 of the page's instances. Both solvers ran on the same H200 GPUs under the same limits, and every saved solution was checked by one independent checker.

* **Protocol:** [BENCHMARK_PLATO75.md](BENCHMARK_PLATO75.md) defines the instances, configurations, timing, checker and scoring rules.
* **Data:** `results/plato75/` holds the logs, runs, checks and analysis; its [README](../results/plato75/README.md) lists the contents.
* **Generated tables:** [tables.md](../results/plato75/analysis/tables.md) contains the summary, the views, the 75-row table, the margins, families, one-solver-only lists and audits.
* **Report facts:** [report_facts.md](../results/plato75/analysis/report_facts.md) contains the other figures this report quotes.

The historical 73-instance BRISK vs cuSKY results in [RESULTS.md](RESULTS.md) are separate, and their numbers are unchanged.

## 1. Status: complete and independently verified

* **Complete.** All 75 instances have results for both solvers in all four views (A–D). The campaign ran 1,657 runs:
  * cuSKY: S8 286, S8D 211, S4 296, S6 288, and the optional S8p 12. These counts include the verification runs that write X and y.
  * cuLoRADS: L5 157, L4 175, L6 125, L8 107.
* **Hardware.** Six single-GPU jobs ran on three gpu_h200 nodes (holygpu8a12203, holygpu8a12601, holygpu8a12604), from 2026-11-15 21:58 to 2026-11-16 04:38. Within each pair, the two solvers ran one after the other on the same physical GPU and node, pinned to the same 12 cores. They never shared a GPU.
* **Verified with one checker version.** Every saved solution was re-checked into the fresh directory `results/plato75/checks_final/` (job 61065688): 225 cuSKY solutions (the S8, S4 and S6 verification runs) and all 564 cuLoRADS runs.
  * The checker is `tools/dimacs_check.py`, SHA-256 `a95eb18c…48322e4`.
  * All views below are computed from that directory.
  * The incremental checks written during the campaign agree with it (section 13).
* **Audits.**
  * **cuSKY is deterministic.** On all 75 instances (0 mismatches), every run of a configuration reaches the same iteration count, status and objective to 10 significant digits, and so does every S8D run against S8.
  * **cuLoRADS dual scale.** The saved dual of each cuLoRADS run is unscaled by an exact power of ten, which is cross-checked against the dual objective in the run's log. All 564 runs are consistent.
  * **No failed check.** Every check produced a valid result.
* **Representative cuLoRADS runs.** On the instances where PLATO lists a time of at least 1 s, our cuLoRADS reported solve times on the H200 are 0.91× PLATO's B200 times as a geometric mean (median 0.90; 10th–90th percentile 0.42–1.79; n = 72). Our failure flags (f/t) agree with PLATO's on 71 of 75 instances under the sum normalization that cuLoRADS itself prints ([plato_page_compare.md](../results/plato75/analysis/plato_page_compare.md)).
* **GPU time.** 37.7 H200 GPU-hours in all, below the approved 40–70:
  * campaign: 36.9 (6 jobs × 6.0–6.6 h);
  * pilot: 0.68;
  * cuLoRADS smoke test: 0.06.

  Of the campaign's run time, cuLoRADS used 33.5 GPU-hours and cuSKY 3.2 (sum of the runs' wall times).

## 2. Summary

Primary times are each solver process's end-to-end wall time, including reading the input and start-up. "Reported" times are the solvers' own, which are what PLATO lists. Errors are recomputed by the checker. "node3" is the official 7th DIMACS normalization (1 + max|b_i|, 1 + max|C_ij|); "sum" is the normalization both solvers print (1 + Σ|b_i|, 1 + Σ|C_ij|).

| Metric | cuSKY | cuLoRADS | Better |
|---|---|---|---|
| PLATO-style SGM₁₀, view A, primary times, node3 errors (s) | **9.32** | 272 | cuSKY (29.2×) |
| PLATO-style SGM₁₀, view A, primary times, sum errors (s) | **9.32** | 101 | cuSKY (10.9×) |
| PLATO-style SGM₁₀, view A, reported times (PLATO's practice), node3 / sum errors (s) | **8.54** / **8.54** | 158 / 50.2 | cuSKY (18.4× / 5.9×) |
| Total wall-clock time, view A, sum of primary times, no penalties (h) | **0.31** | 4.39 | cuSKY |
| Solved at 1e-4, view B, node3 (sum) | **68** (73) | 10 (37) | cuSKY |
| Solved at 1e-6, view C, node3 (sum) | **66** (73) | 4 (21) | cuSKY |
| Solved at 1e-8, view D, node3 (sum) | **53** (69) | 1 (12) | cuSKY |
| Median per-instance speed-up, view A, 56 instances both solved, primary times | **14.2×** | | cuSKY faster on 53, cuLoRADS on 3 |
| Same, solvers' reported times | **5.1×** | | cuSKY faster on 37, cuLoRADS on 19 |
| Peak GPU memory, view A, median / max (MiB) | 959 / 63,689 | **821 / 1,943** | cuLoRADS |
| Time-outs / failures, view A (t / f), node3 | **0 / 0** | 1 / 18 | cuSKY |
| Inaccurate, flag a (1e-4 < max error ≤ 1e-2), view A, node3 | **1** | 35 | cuSKY |

**cuSKY ranks first in every view, under both normalizations and every time measure computed.** The margin depends strongly on the time measure and the normalization:

* **SGM ratio.** It ranges from 5.9× (view A, reported times, sum errors) to about 300× (view C, node3 errors: 295× end to end, 301× on reported times).
* **The source of most of the margin.** cuLoRADS's default solutions often do not reach 1e-4 in the official measure, and it fails or times out on 19 instances.
* **Speed alone.** On the solvers' own reported times, cuLoRADS is faster than cuSKY on 19 of the 56 instances both solved: large max-cut, bisection and quantum-chemistry problems, and the PLATO-generated prob_2_4 instances. The largest margin is 40×, on G60mc. Its end-to-end time is dominated by reading the input and by start-up (section 4).

## 3. The four views

| view | normalization | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio | SGM₁₀ on reported times (ratio) | cuSKY solved / flags | cuLoRADS solved / flags |
|---|---|---|---|---|---|---|---|
| A: PLATO-style, defaults (S8 vs L5) | node3 | 9.32 | 272 | 29.2 | 8.54 / 158 (18.4) | ok 74, a 1 | ok 21, a 35, f 18, t 1 |
| B: max error ≤ 1e-4 (S4 vs L4) | node3 | 19.9 | 5,524 | 278 | 18.6 / 4,930 (264) | 68 | 10 |
| C: max error ≤ 1e-6 (S6 vs L6) | node3 | 27.2 | 8,029 | 295 | 25.7 / 7,743 (301) | 66 | 4 |
| D: max error ≤ 1e-8 (S8D vs L8) | node3 | 105 | 9,945 | 94.6 | 102 / 9,857 (96.9) | 53 | 1 |
| A_sum | sum | 9.32 | 101 | 10.9 | 8.54 / 50.2 (5.88) | ok 75 | ok 49, a 21, f 4, t 1 |
| B_sum | sum | 9.33 | 756 | 81.1 | 8.49 / 478 (56.2) | 73 | 37 |
| C_sum | sum | 11.0 | 2,368 | 216 | 10.1 / 1,833 (182) | 73 | 21 |
| D_sum | sum | 20.8 | 4,661 | 224 | 19.6 / 4,190 (214) | 69 | 12 |

The rules behind the table are in the protocol:

* An unsolved instance counts 10,800 s; flag "a" counts at its time.
* Each cell is the median run: of three runs when the first took under 60 s, otherwise the single run.
* Each view sets each solver's documented tolerance option to the view's threshold.
* cuSKY's `-tol` is tested in the sum normalization. cuLoRADS prints its errors in the same normalization: its printed gap equals the checker's sum-normalized |err5| to all 7 digits in 507 of 552 runs. Its printed primal and dual infeasibility do not always describe the solution it saves (section 13).

View A also has two more timing variants:

* the outer wall time, including the container's start: cuLoRADS 273 s (ratio 29.4);
* time-outs counted at 3,600 s instead of 10,800 s: 268 s (28.8).

**Each solver's best configuration, chosen after the fact.** This "oracle" sensitivity check takes, for each instance, the fastest of a solver's four configurations whose median run qualifies. It is not a protocol, because the choice uses the outcome.

| threshold | node3: cuSKY solved / SGM₁₀ | node3: cuLoRADS solved / SGM₁₀ | sum: cuSKY | sum: cuLoRADS |
|---|---|---|---|---|
| 1e-4 | 75 / 6.90 | 37 / 1,046 | 75 / 6.72 | 58 / 201 |
| 1e-6 | 73 / 11.1 | 12 / 4,984 | 74 / 9.24 | 35 / 1,067 |
| 1e-8 | 53 / 104 | 1 / 9,945 | 69 / 20.3 | 12 / 4,661 |

Even with its best setting per instance, cuLoRADS reaches 1e-4 in the official measure on 37 of 75 instances; cuSKY reaches it on all 75.

## 4. Time scopes: end-to-end against the solvers' own times

PLATO lists each solver's own reported time, and those times have different scopes. cuSKY's excludes reading the input. cuLoRADS's "Problem Solved (t s)" excludes reading, its Julia start-up, the transfer to the GPU and the final evaluation. On the view A median runs:

* **Time outside cuSKY's reported time:** median 0.41 s, 10th–90th percentile 0.15–2.4 s, at most 16.8 s.
* **Time outside cuLoRADS's reported time:** median 26.9 s, 10th–90th percentile 14.9–86 s, at most 220 s.
  * The shortest cuLoRADS process took 11.3 s, while cuSKY finished 44 of the 75 instances in under 10 s end to end.
  * Reading the input dominates on the large graphs. On G60mc, cuLoRADS's log shows 38.5 s reading the file and 1.1 s solving.
* **The container** adds a median 0.38 s (at most 0.71 s) and is excluded from the primary time.

On reported times, cuLoRADS is faster on 19 of the 56 instances both solved in view A. Each cell here is the median run by reported time:

| instance | cuLoRADS faster by |
|---|---|
| G60mc | 40.4× |
| G60_mb | 35.5× |
| prob_2_4_0 | 18.0× |
| prob_2_4_1 | 16.3× |
| NH4+ | 13.5× |
| G48_mb | 12.0× |
| NH2- | 6.4× |
| G40_mb | 4.6× |
| hamming_9_5_6 | 4.1× |
| biomedP | 3.0× |
| AlH | 2.2× |
| H3O+ | 1.9× |
| NH3 | 1.6× |
| hamming_8_3_4 | 1.5× |
| BH2 | 1.5× |
| G59mc | 1.5× |
| G55mc | 1.2× |
| p_auss2_3.0 | 1.04× |
| CH2 | 1.03× |

The median ratio is still 5.1× in cuSKY's favour, and cuSKY is faster on the other 37 instances. Several of these cuLoRADS results are flagged "a": G60mc 9.2e-4, G60_mb 5.7e-4, biomedP 3.2e-4, NH3 3.5e-4. The second panel of figure `speedup_distribution` shows the whole distribution.

End to end, cuLoRADS is faster on only three instances: G60mc 1.24×, NH4+ 1.15× and G60_mb 1.12×. On each, its error is 900–370,000 times larger than cuSKY's.

## 5. Accuracy, and which normalization

The 7th DIMACS Challenge's error definitions (node3) normalize by "the absolute value of the largest component" (the archived page, verbatim). BRISK, cuSKY and cuLoRADS all print errors normalized by sums of absolute values instead. The difference is the number of comparable entries, which can be large:

* On theta102, C is the 500 × 500 all-ones matrix, so 1 + Σ|C_ij| = 250,001 against 1 + max|C_ij| = 2.
* cuLoRADS's default solution there has λmin(Z) = −1.46. Its dual infeasibility (err4) is therefore 5.9e-6 in the sum normalization but 0.73 in node3's: a failure, although its objective is within 1.8e-5 of the optimum.

PLATO's own "a" flags for cuLoRADS follow neither rule exactly (protocol, section 6). This report therefore:

* qualifies views B–D with node3's normalization;
* reports every view under both normalizations;
* leaves the ranking unchanged by the choice.

**Objective accuracy.** The DIMACS errors are also checked against a reference objective, our BRISK 1.6.5 run on the same file. Restricted to the 61 instances where that reference is OPTIMAL and agrees with PLATO's MOSEK and COPT logs to 1e-6, the relative objective error of the view A median run is:

| | median | 90th percentile | max | > 1e-6 | > 1e-4 | > 1e-2 |
|---|---|---|---|---|---|---|
| cuSKY | 5.1e-12 | 6.8e-10 | 4.4e-7 | 0 | 0 | 0 |
| cuLoRADS | 4.8e-5 | 1.4e-2 | 5.0e7 | 53 | 19 | 7 |

Figure `objective_vs_dimacs` plots this objective error against both normalizations. On those default runs, how often is the objective error more than 10× the max DIMACS error (and above 1e-8)?

* **cuLoRADS:** 12 of 137 runs with node3's normalization, but 44 with the sum normalization. The sum normalization therefore more often understates how far a solution is off.
* **cuSKY:** 3 of 173 runs under either normalization, all on buck5.

The reverse also happens. cuLoRADS's primal objective is often accurate while its dual is far from feasible: theta123's L8 objective is within 2.8e-7, but its node3 error is 0.19. PLATO's DIMACS errors, and this report's views, judge both sides.

The DIMACS errors do not bound the objective error when the solution has a very large norm. Two instances show this, and neither has a reliable reference:

* **diamond_patch:** cuSKY's node3 error is 1.3e-8, but ‖Z‖ is 7.3e5 and the objective differs from MOSEK's and COPT's by 2.7e-4.
* **swissroll:** ‖y‖ is 4.2e9, and the solvers disagree by up to 24% (section 11).

## 6. Robustness

* **cuSKY** never crashed and never hit a time limit in any of its 1,093 runs.
  * Its default status was OPTIMAL on 68 instances and SOLVED TO REDUCED ACCURACY on 5 (NH4+, diamond_patch, shmup4, taha1b, trto4). It was NUMERICAL DIFFICULTIES on 2 (inc_1200, swissroll), whose recomputed errors are still 3.5e-5 and 1.4e-5 (node3).
  * By default it reached node3 ≤ 1e-4 on 74 instances; foot reached 1.34e-4.
  * Repeated runs differ in time by a median 1.9–3.9% per configuration, and never in outcome.
* **cuLoRADS**, at its defaults, failed (max error > 1e-2) on 18 instances under node3 and 4 under the sum normalization. It hit the 3,600 s limit on taha1c.
  * Across configurations it hit the limit 12 times: taha1c in L5; mater-6 and taha1c in L6; inc_1200, mater-6, neu3, reimer5, rose15, shmup5, taha1a, taha1b and vibra5 in L8.
  * **It is not deterministic.** Among the instances run three times, the runs disagreed on whether the threshold was met on 7 of 41 (L5), 9 of 50 (L4) and 2 of 25 (L6). The spread between the slowest and fastest of the three runs was a median 4.5–11% of the median time, and up to 3 times the median in L4 and L6.
  * Its re-optimization rounds (ALM restarts) ranged from 0 to 12 per run: 165 runs had none, and 23 had 12.
  * **Tighter tolerances barely help in the official measure.** At the matching settings it meets 1e-4 on 10 instances, 1e-6 on 4, and 1e-8 on 1 (cphil12) in node3's measure. In its own sum normalization, `--phase2Tol 1e-8` reaches 1e-8 on 12.

## 7. Families

The SGM₁₀ ratio is cuLoRADS / cuSKY, so > 1 means cuSKY is faster; the counts are instances won.

| family | n | A: ratio (wins cuSKY–cuLoRADS) | B | C | D |
|---|---|---|---|---|---|
| quantum chemistry | 7 | 1.98 (6–1) | 1,190 (7–0) | 823 (7–0) | 210 (6–0) |
| max-cut / bisection | 10 | 2.50 (8–2) | 177 (9–0) | 490 (10–0) | 170 (8–0) |
| hard SDP generator (prob_2_4) | 2 | 2.93 (2–0) | 3.37 (2–0) | 743 (2–0) | 693 (2–0) |
| QAP relaxation | 2 | 3.37 (2–0) | 478 (2–0) | 452 (2–0) | 423 (2–0) |
| image partitioning | 8 | 4.64 (8–0) | 174 (8–0) | 78.9 (7–0) | 30.3 (4–0) |
| frequency assignment | 1 | 19.1 (1–0) | 2,200 (1–0) | 1,990 (1–0) | 1,780 (1–0) |
| structural design | 8 | 64.5 (8–0) | 1,630 (8–0) | 345 (7–0) | 39.8 (5–0) |
| polynomial / SOS / moment | 24 | 178 (24–0) | 3,590 (24–0) | 4,950 (24–0) | 437 (21–0) |
| embedding / localization / other | 4 | 217 (4–0) | 129 (3–0) | 41.5 (3–0) | 25.8 (2–0) |
| stable set / theta | 9 | 238 (9–0) | 9.36 (4–0) | 8.54 (3–0) | 4.40 (2–0) |

Every family favours cuSKY in every view. cuLoRADS comes closest on four families in view A: quantum chemistry (2.0×), max-cut and bisection (2.5×), the prob_2_4 instances (2.9×) and the QAP relaxations (3.4×). On the solvers' reported times it is faster than cuSKY on all 7 quantum-chemistry instances, 7 of the 10 max-cut and bisection instances, and both prob_2_4 instances. The stable-set family is close in views B–D only because both solvers miss the official threshold on its theta-type members, where C has n² equal entries.

## 8. Structure: what explains the differences

These statistics take the view A instances both solvers finished on their own (74), correlating log(cuLoRADS time / cuSKY time) with structure. Spearman correlations:

| largest PSD block n | cuLoRADS factor rank / n | Σ block orders | nonzeros of A | m / n | LP size | factor rank | blocks | m |
|---|---|---|---|---|---|---|---|---|
| −0.54 | +0.53 | −0.41 | −0.36 | +0.31 | +0.28 | +0.27 | +0.07 | −0.05 |

* **cuLoRADS comes closest to cuSKY when n is large and the solution's rank is small.** On G60mc and G60_mb (n = 7000, factor rank / n = 0.003), biomedP (n = 6514), diamond_patch (n = 5477) and quantum chemistry (rank / n ≈ 0.01–0.03), its time is within 0.8–2.5× of cuSKY's end to end, and faster on reported times. Theta102 and theta123 come close too, but only because their L5 runs end early with failed solutions.
* **It is slowest where the needed rank is a large fraction of n and there are many constraints per block order.** These are mostly the polynomial/SOS/moment problems (n = 61–462, m = 1,819–8,007, rank / n = 0.24–1.0): neu*, taha1b, cnhil10, biggs, spar060 and reimer5, 142–839× slower end to end. mater-6 is the other case: structural design, blocks of order at most 11, m = 20,463, 679× slower.
* **cuSKY's interior-point cost is set by the m × m Schur complement and the dense n × n block operations, not by the rank.** It converges in tens of iterations to 1e-8 regardless. Its relative cost therefore grows with n (dense O(n³) work) and with m (theta123: m = 90,020, a 64 GB dense Schur complement).

## 9. Largest margins and one-sided outcomes

The full lists, by view, are in [tables.md](../results/plato75/analysis/tables.md).

**Largest margins.**

* **View A, counted times (penalties included):** cuSKY's largest leads are neu2, biggs, rose15, Bex2_1_5, 1dc.1024, neu2c, 1zc.1024, 1et.2048, sensor_1000 and 1tc.2048 (984–34,839×). All are cuLoRADS failures counted at 10,800 s. cuLoRADS leads on G60mc (1.24×), NH4+ (1.15×) and G60_mb (1.12×).
* **View A, instances both solved (raw primary times):**
  * cuSKY's ten largest: neu2g 839×, mater-6 679×, taha1b 557×, neu1g 367×, cnhil10 288×, neu1 277×, neu3g 242×, neu3 197×, spar060-020-1_LS 174× and reimer5 142×.
  * cuLoRADS's: the three above.
* **Views B–D, both solved:**
  * On end-to-end times, every instance favours cuSKY: 10 in B (largest taha1b 438×, taha1c 279×, neu3 196×), 4 in C, and 1 in D (cphil12, 56×).
  * On reported times, cuLoRADS is faster on 4 of B's 10 (prob_2_4_0 15.9×, G48_mb 11.9×, prob_2_4_1 11.8×, hamming_9_5_6 4.1×) and 1 of C's 4 (G48_mb 10.5×).

**Solved by one solver only.**

* **Node3:** 19 in view A, 58 in B, 62 in C and 52 in D, always cuSKY. No instance is solved by cuLoRADS only.
* **Sum normalization:** cuLoRADS alone solves theta102 in B_sum and shmup4 in D_sum.

**Solved by neither (node3).**

* **View B, 7:** 1dc.1024, 1et.2048, 1tc.2048, G48mc, swissroll, theta102, theta123.
* **View C, 9:** 1dc.1024, 1et.2048, 1tc.2048, buck5, cancer_100, hamming_8_3_4, swissroll, theta102, theta123.
* **View D, 22:** 1dc.1024, 1et.2048, 1tc.2048, Bst_jcbpaf2, NH4+, biomedP, cancer_100, diamond_patch, foot, hamming_8_3_4, inc_1200, neu2g, rendl1_2000_1e-6, rose15, shmup4, swissroll, theta12, theta102, theta123, tiger_texture, trto4, trto5.

  For cuSKY, 16 of these 22 end OPTIMAL by its own sum-normalized test (sum errors 3e-14 to 8e-9) but exceed 1e-8 in node3's. Examples are the theta-type problems, where Σ|C| / max|C| reaches 4.2 million, and the large image and max-cut problems. The other 6 end with reduced accuracy or numerical difficulties: NH4+, diamond_patch, inc_1200, shmup4, swissroll and trto4.

**Faster but markedly less accurate.** In view A, every case is cuLoRADS:

| instance | cuLoRADS faster by | cuLoRADS error | cuSKY error |
|---|---|---|---|
| G60mc | 1.24× | 9.2e-4 | 2.5e-9 |
| G60_mb | 1.12× | 5.7e-4 | 2.5e-9 |
| NH4+ | 1.15× | 4.0e-5 | 4.4e-8 |

## 10. The instances singled out in the brief

The times below are primary times (s) of the median runs; errors are node3 max |DIMACS|; "unsolved" means the run does not meet the view's threshold.

| instance (m, n) | view | cuSKY | cuLoRADS | notes |
|---|---|---|---|---|
| theta123 (90,020, 600) | A | 73.1, 2.6e-8 | f (45.2 s, 13.8) | cuSKY's dense Schur complement: 64 GB GPU, 62 GB host; Cholesky 42.5 s |
| | B / C / D | 1.3e-3 / 4.9e-6 / 2.6e-8, unsolved | 14.5 / 0.34 / 0.19, unsolved | node3 normalizes by max\|C\| = 1 where Σ\|C\| = 360,000. cuSKY's S8 error is 3.4e-13 in the sum normalization; cuLoRADS's L8 objective is within 2.8e-7 |
| theta102 (37,467, 500) | A | 36.8, 4.0e-8 | f (22.3 s, 0.73; sum 8.5e-6) | cuLoRADS's objective is within 1.8e-5, but λmin(Z) = −1.46 |
| | B / C / D | 2.1e-3 / 9.1e-6 / 4.0e-8, unsolved | 2.4 / 0.32 / 2.5e-3, unsolved | B_sum: cuLoRADS solves, cuSKY does not |
| G60_mb (7,001, 7,000) | A | 67.3, 2.5e-9 | 60.3, a 5.7e-4 (reported 1.5 s) | cuLoRADS reads the file for ≈ 38 s; its error stays 4.5e-4–1.8e-3 for every phase2Tol |
| | B / C / D | ✓ 57.4 / 60.1 / 69.5 | unsolved | |
| G60mc (7,001, 7,000) | A | 70.1, 2.5e-9 | 56.6, a 9.2e-4 (reported 1.3 s) | same pattern as G60_mb |
| | B / C / D | ✓ 59.0 / 60.8 / 76.7 | unsolved | |
| NH3 (2,964, 736; 22 blocks) | A | 14.1, 1.4e-10 | 38.5, a 3.5e-4 | L6 / L8 take 206 / 315 s and stay at 2.8e-5 / 3.8e-5 |
| | B / C / D | ✓ 8.2 / 11.5 / 14.4 | unsolved | |
| NH4+ (4,743, 1,053; 21 blocks + LP 190) | A | 36.8, 4.4e-8 (reduced accuracy) | 32.0, 4.0e-5 (reported 2.1 s) | the one view A instance where cuLoRADS is faster end to end and accurate to 1e-4 |
| | B / C / D | ✓ 14.2 / 22.4 / unsolved (4.4e-8) | unsolved (3.1e-4 / 3.6e-5 / 1.7e-5) | |
| biomedP (6,515, 6,514) | A | 103.8, 6.9e-8 | 106.4, a 3.2e-4 (reported 31.6 s) | cuSKY's longest instance: dense 30 s, CPU-side "other" 31 s, presolve 10 s |
| | B / C / D | ✓ 60.4 / 62.0 / unsolved (6.9e-8) | unsolved (1.7e-3 / 1.2e-3 / 6.5e-6) | |
| diamond_patch (5,478, 5,477) | A | 79.5, 1.3e-8 (reduced accuracy) | 121.4, a 8.0e-4 | objective 16.25626 against MOSEK and COPT ≈ 16.2607 (2.7e-4): huge ‖Z‖, no certified reference |
| | B / C / D | ✓ 62.3 / 73.6 / unsolved (1.3e-8) | unsolved | |

## 11. Inputs and references that needed attention

* **The normalization difference.** See section 5. It changes cuLoRADS's view A failures from 4 to 18, and cuSKY's view D count from 69 to 53. It does not change any ranking.
* **hamming_8_3_4.**
  * Both solvers read the official DIMACS SeDuMi `.mat`, as do hamming_9_5_6 and torusg3-15.
  * On it, both reach PLATO's optimum: cuSKY −25.599999984 (error 3.3e-8); cuLoRADS −25.59999 (L5, 1.1e-3) and −25.600000005 (L8, 1.3e-4).
  * The `.dat-s` conversion used by the historical 73-instance campaign had F0 = c instead of −c: a different problem, with optimum ≈ 0. That campaign's result is marked in [RESULTS.md](RESULTS.md) and left unchanged.
* **neu2.**
  * **Our runs.** On the official file (SHA-256 `98801705…`), cuSKY's point has ⟨C,X⟩ = −604.01864621 and b'y = −604.01864615, with node3 max error 4.9e-9, Z ⪰ 0 to rounding and trace(X) = 3,581. cuLoRADS, an independent method, reaches −604.0221 at 2.9e-6 (L8), and our BRISK 1.6.5 −604.01864621 (OPTIMAL).
  * **PLATO's logs** report ≈ 0 for the same structure (3,003 constraints, one block of order 252, 2 LP variables): BRISK −2.8e-5 (numerical difficulties), MOSEK 6.1e-7, COPT 1.9e-4.
  * **Why the logs cannot be reconciled with this file.** A feasible point at −604.02 with a 5e-9 residual rules out an optimum near 0, unless the problem is ill-posed. The published logs cannot settle whether PLATO used another version of the file. Both solvers here solve the same official file, and qualification uses only the recomputed DIMACS errors, so the comparison is unaffected.
* **prob_2_4_0 and prob_2_4_1** (regenerated with PLATO's scripts in MATLAB R2015b). cuSKY's objectives match the reference to 1.6e-11 and 1.0e-11 relative. cuLoRADS's match to 9e-7 and 2e-7 (L5, DIMACS errors 3e-5 and 2e-5) and to 8e-8 and 1e-7 (L8).
* **swissroll** has no reliable reference.
  * cuSKY: −472,324 (node3 1.4e-5).
  * Our BRISK: −472,912 (numerical difficulties).
  * PLATO: BRISK −470,403, MOSEK −534,187 and COPT −585,518.
  * cuLoRADS: −567,275 at 1.1e-2.
* **inc_1200 and diamond_patch** end with numerical difficulties or reduced accuracy in both BRISK and cuSKY, and their references agree with PLATO's only to 1e-4. cuSKY's objectives are 6e-6 and 2e-4 from those references.

## 12. Where cuSKY's time goes

These are cuSKY's own timers, summed over the first S8 run of each instance (1,095 s of process time in all):

| component | seconds | share |
|---|---|---|
| dense block linear algebra (eigen / Cholesky of the n × n blocks) | 262 | 23.9% |
| other CPU-side phases | 160 | 14.6% |
| step lengths | 114 | 10.4% |
| Schur complement assembly | 101 | 9.3% |
| presolve and analysis | 94 | 8.6% |
| first matrix-free attempt | 92 | 8.4% |
| Schur Cholesky and solves | 84 | 7.7% |
| process start-up, CUDA and exit | 51 | 4.7% |
| postsolve | 51 | 4.6% |
| setup | 43 | 4.0% |
| reading the input | 42 | 3.8% |

The longest instances show where this time goes:

* biomedP 104 s (dense 30, other 31, presolve 10);
* diamond_patch 79 s (dense 23, other 35, steps 13);
* shmup5 73 s (other 30, steps 16, dense 12);
* theta123 73 s (Cholesky 42.5, matrix-free attempt 20);
* G60mc and G60_mb 70 s and 67 s (dense 16, presolve 11);
* neosfbr30e8 63 s (matrix-free attempt 41).

**Peak GPU memory** has a median of 959 MiB; the maximum is 63.7 GB, on theta123. cuLoRADS's maximum is 1.9 GB.

**Optional configuration S8p** (`CUSKY_MFTRY_GPU=1`, the matrix-free attempt on the GPU) is reported apart from the views. It reaches the same objective to 10 digits, and is faster on all four instances where it was tried:

| instance | S8, s | S8p, s | speed-up |
|---|---|---|---|
| neosfbr30e8 | 63.0 | 20.7 | 3.0× |
| theta102 | 36.8 | 14.0 | 2.6× |
| theta12 | 13.7 | 5.6 | 2.5× |
| theta123 | 73.1 | 51.0 | 1.4× |

## 13. Validation of the outputs

* **One checker version.** `checks_final/` (job 61065688, 16 min on 16 cores) re-checked all 789 saved solutions with the final checker. `bench/plato75/compare_checks.py` compares it with the incremental `checks/`, written during the campaign partly by earlier checker versions:
  * **Identical results.** All 789 checks are present in both and valid in both. max |DIMACS| in both normalizations, ⟨C,X⟩, b'y and the dual-scale factor are equal to a relative 1e-9.
  * **Dual scales.** All 564 cuLoRADS dual scales were determined as exact powers of ten; none fell back.
* **Consistent analysis.** The analysis computed from `checks_final/` reproduces the one computed from `checks/` in every value of every view summary, the oracle table, the structure statistics, the time breakdown and the audits. `plato75_analysis.json` records the directory it read (`checks_from`).
* **Earlier dual-scale rules.** The rules 10^k and 10^min(k,3) were superseded during the campaign. Their outputs are kept as `*.superseded-kcap3` and `*.superseded-rule2`; none is used.
* **The DIMACS computation, audited (2026-11-16; [`results/plato75/dimacs_audit/`](../results/plato75/dimacs_audit/README.md)).**
  * **The checker computes node3's six errors as defined.** Its sum-normalized errors reproduce cuSKY's printed ones on all 225 cuSKY solutions: err1 and err3 in every run, err5 in 223 and err6 in 221, the rest within rounding. BRISK's err2 and err4 are Cholesky bounds, at least the exact values except for 15 runs at most 1.0e-9 below them. So cuSKY's printed errors are node3's formulas with sums in the denominators, not node3's errors.
  * **cuLoRADS's printed values do not always describe its saved solution.** On its saved solutions the checker reproduces cuLoRADS's printed gap and, on single-block problems, its dual infeasibility. Where they differ, cuLoRADS's printout is the cause:
    * Its primal infeasibility can leave out the residual of a structured constraint (G40_mb L6: 8.6e-10 printed, 1.2e-5 on the saved solution) or overstate it (1tc.2048 L8: 0.53 against 5.6e-5).
    * On multi-block problems its dual infeasibility sums the blocks' eigenvalue violations.
    * In a few runs it misses a negative eigenvalue (swissroll: 0 printed, λmin(Z) = −0.027).
    * The views score the saved solution.
  * **The err6 rule.** node3 defines err6 only when X and Z are in the cone, but qualification counts |err6| always. With the literal rule (`PLATO75_ERR6=in_cone`):
    * views B–D and every cuSKY number are unchanged;
    * cuLoRADS improves in view A: rose15 changes from f to a, SGM₁₀ 272 → 256, ratio 29.2 → 27.5;
    * it also improves in the sum views: solved 37 → 40, 21 → 23 and 12 → 13 in B_sum–D_sum.
* **Faithful records.** No run was discarded or repeated selectively. The interrupted pilot run (stale NFS handle) belongs to the pilot, which is not part of the results.

## 14. Answers to the brief's eleven questions

1. **Which solver ranks first under the actual PLATO scoring methodology?** cuSKY.
   * PLATO's method uses the solvers' reported times, DIMACS-error flags, shift 10 and 10,800 s for failures. Under it, cuSKY's SGM₁₀ is 8.54 s against cuLoRADS's 158 s with node3 flags (18.4×), or 50.2 s with sum flags (5.9×).
   * With end-to-end times the ratios are 29.2× and 10.9×.
   * This is a ranking of our measurements on one H200 under PLATO's rules, not a PLATO listing.
2. **Which is better at 10⁻⁴?** cuSKY: 68 against 10 instances solved (node3) and 73 against 37 (sum); SGM₁₀ 19.9 against 5,524 s. With each solver's best setting chosen after the fact: 75 against 37.
3. **At 10⁻⁶?** cuSKY: 66 against 4 (node3) and 73 against 21 (sum); SGM₁₀ 27.2 against 8,029 s.
4. **At 10⁻⁸?** cuSKY: 53 against 1 (node3) and 69 against 12 (sum); SGM₁₀ 105 against 9,945 s. cuLoRADS hits its time limit on 9 instances at this setting.
5. **Which has the smaller total wall-clock time?** cuSKY.
   * Defaults, view A median runs, no penalties: 0.31 h against 4.39 h.
   * Campaign total: 3.2 against 33.5 GPU-hours.
6. **Which is more robust across all 75?** cuSKY.
   * It has no failure or time-out in 1,093 runs and is deterministic.
   * By default it reaches node3 ≤ 1e-4 on 74 instances, and every instance is solved at 1e-4 by one of its settings.
   * cuLoRADS fails on 18 instances at its defaults (node3; 4 in the sum normalization) and times out 12 times across settings. Its outcome changed between repeated runs for 18 instance–setting pairs (16 instances).
7. **Which families favour cuSKY?** All ten, in every view.
   * End to end, the largest margins are stable set/theta (238×), embedding and localization (217×), polynomial/SOS/moment (178×) and structural design (65×).
   * At 1e-8, polynomial/SOS/moment (437×), quantum chemistry (210×) and max-cut (170×).
8. **Which families favour cuLoRADS?** No family as a whole.
   * Instance by instance, cuLoRADS's core solve is faster on large low-rank problems: max-cut and bisection with n = 3000–7000 (up to 40×), quantum chemistry (NH4+ 13×, NH2- 6.4×), prob_2_4 (16–18×), hamming and biomedP.
   * End to end, its input reading and start-up remove most of that advantage, and its solutions there are at 1e-5–1e-3 in node3 errors.
9. **Which structural properties explain the advantages?**
   * cuLoRADS's cost scales with the factor rank, and it is competitive when n is large and the rank small relative to n: Spearman +0.53 with rank / n, −0.54 with n.
   * Its augmented-Lagrangian dual does not make Z = C − A*(y) positive semidefinite to high accuracy. That shows most on problems whose C has many equal entries (theta: C = J) and on SOS/moment problems with many constraints per block order.
   * cuSKY's interior-point cost scales with the Schur complement (m) and the dense blocks (n), not with the rank. It reaches 1e-8 in tens of iterations, so it wins wherever m and n are moderate, which is most of PLATO's set.
10. **What bottlenecks remain in cuSKY?**
    * Dense O(n³) block operations (24% of its time; n ≥ 5000 instances).
    * The phases outside the main GPU kernels, much of them still on the CPU: "other" (15%), presolve (9%), postsolve (5%), setup (4%) and reading the input (4%), 36% together. biomedP, diamond_patch and shmup5 each spend 30–35 s in "other".
    * The CPU matrix-free first attempt (8%; up to 41 s on neosfbr30e8, cut 1.4–3× by S8p).
    * The FP64 dense Schur complement's memory: m = 90,020 needs 64 GB, so m above about 130,000 does not fit one H200.
    * A stopping test in the sum normalization: 16 instances end OPTIMAL but above 1e-8 in node3's measure.
    * Seven ill-conditioned instances end with reduced accuracy or numerical difficulties.
11. **What would be most valuable for future GPU solvers?**
    * **GPU MFIPM:**
      * the matrix-free path on the GPU with stronger preconditioners, and an earlier decision between matrix-free and direct;
      * mixed-precision or multi-GPU Schur complements for m ≥ 10⁵;
      * the remaining CPU phases on the GPU;
      * stopping tests that can target node3's normalization.
    * **Low-rank solvers:**
      * a fast input path;
      * a final dual-certificate step: compute λmin(Z) and repair y, or take a few interior-point steps;
      * reporting node3-normalized errors;
      * deterministic runs.
    * **Hybrids:** use the low-rank solution as a warm start or crossover for an interior-point polish where rank / n is small and n large (G60mc: cuLoRADS's 1.3 s solve against cuSKY's 53 s, but 9e-4 against 2.5e-9). A rank- and size-based rule could choose the path automatically.
    * **Benchmarks:** check every solution independently in the official normalization, report end-to-end and solver-reported times, and treat objective agreement separately from DIMACS errors.

## 15. Limitations

* **One GPU model and host.** All runs used H200 nodes with Sapphire Rapids hosts. PLATO ran cuLoRADS on a B200, and our cuLoRADS times match PLATO's on average (section 1). Absolute times on other hardware will differ.
* **cuLoRADS is a binary-only distribution.** It ran in an Ubuntu 22.04 container because the host's glibc is too old. The container's start is measured and excluded; its effect on the solver itself is not measurable from outside.
* **Repeats.** Runs of at least 60 s were run once; the medians cover only shorter runs. cuLoRADS's run-to-run variation (section 6) therefore affects some long single runs.
* **Time scope in views B–D.** These views are ranked on end-to-end times. Their SGMs on the solvers' reported times are also given (section 3), and change no conclusion.
* **The 10,800 s penalty dominates the SGMs in views B–D.** The solved counts are the more informative numbers there.
* **References.** Objective references are our BRISK runs. Nine of them are not OPTIMAL (7 reduced accuracy, 2 numerical difficulties), and two disagree with PLATO's logs (neu2, swissroll). They serve as diagnostics only; qualification uses the recomputed DIMACS errors.
* **err6.** Qualification counts |err6| always, as BRISK's own test does. node3 defines err6 only when X and Z are in the cone. Reading node3 literally changes view A for cuLoRADS (ratio 29.2 → 27.5) and its sum-view counts, but no ranking (section 13).
* **Scope.** Only cuSKY and cuLoRADS were compared. PLATO's other codes (CPU, and COPTPUB on GPU) were not run.

## 16. Figures

The figures are in `results/plato75/analysis/plots/` as PNG and SVG (`bench/plato75/plots.py`).

**Performance profiles of the four views. An unsolved instance never counts.**

![performance_profiles](../results/plato75/analysis/plots/performance_profiles.png)

**Median-run times per instance, by outcome; unsolved counts 10,800 s.**

![time_scatter](../results/plato75/analysis/plots/time_scatter.png)

**View A: cuLoRADS time / cuSKY time for the 56 instances both solved, end to end (top) and on the solvers' reported times (bottom).**

![speedup_distribution](../results/plato75/analysis/plots/speedup_distribution.png)

**Every timed run: recomputed max |DIMACS| (node3) against time.**

![accuracy_vs_time](../results/plato75/analysis/plots/accuracy_vs_time.png)

**Outcomes per view and solver.**

![outcomes](../results/plato75/analysis/plots/outcomes.png)

**SGM₁₀ and summed counted times per view (log scale).**

![sgm_and_totals](../results/plato75/analysis/plots/sgm_and_totals.png)

**SGM₁₀ ratio per family and view (> 1: cuSKY faster).**

![families](../results/plato75/analysis/plots/families.png)

**Relative speed against the number of constraints, the largest block order and cuLoRADS's factor rank / n.**

![structure](../results/plato75/analysis/plots/structure.png)

**Objective error against the recomputed DIMACS error, both normalizations (hollow: uncertain reference).**

![objective_vs_dimacs](../results/plato75/analysis/plots/objective_vs_dimacs.png)

**Peak GPU memory per instance, view A.**

![gpu_memory](../results/plato75/analysis/plots/gpu_memory.png)

## 17. Reproducing the analysis

```
cd ~/cuSKY
PY=~/cusky-bench-env/bin/python3
$PY -I bench/plato75/parse_runs.py                                     # runs/ -> runs_parsed.{csv,json}
sbatch --export=ALL,PLATO75_CHECKS=$HOME/cuSKY/results/plato75/checks_final bench/plato75/check_all.sbatch
PLATO75_CHECKS=$HOME/cuSKY/results/plato75/checks_final $PY -I bench/plato75/analyze.py
$PY -I bench/plato75/plots.py; $PY -I bench/plato75/make_tables.py; $PY -I bench/plato75/report_facts.py
$PY -I bench/plato75/plato_page_compare.py
$PY -I bench/plato75/compare_checks.py results/plato75/checks results/plato75/checks_final
```

The campaign itself is `sbatch bench/plato75/campaign.sbatch`, run in six copies; the protocol, section 4, describes it.

## Appendix: all 75 instances

<!-- per-instance table: generated by bench/plato75/make_tables.py; do not edit below -->

Primary times in seconds of the median run (end to end). View A: the time, then the flag (a: 1e-4 < max error ≤ 1e-2); f (max error > 1e-2 or failed) and t (time limit) count 10,800 s, and the run's own time is given in parentheses. Views B–D: ✓ and the time when the median run's recomputed max |DIMACS| meets the threshold; otherwise ✗ and that error, or t (time limit). Errors use node3's normalization. m = constraints, n = order of the largest PSD block.

| instance | family | m | n | A cuSKY | A cuLoRADS | A err cuSKY | A err cuLoRADS | B cuSKY | B cuLoRADS | C cuSKY | C cuLoRADS | D cuSKY | D cuLoRADS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1dc.1024 | stable set / theta | 24,064 | 1,024 | 5.3 | f (41.5) | 6.54e-08 | 2.31 | ✗ 1.41e-03 | ✗ 118 | ✗ 5.30e-06 | ✗ 2.36 | ✗ 6.54e-08 | ✗ 0.192 |
| 1et.2048 | stable set / theta | 22,529 | 2,048 | 8.6 | f (47.0) | 2.09e-07 | 6.07 | ✗ 1.17e-03 | ✗ 198 | ✗ 1.41e-05 | ✗ 0.664 | ✗ 2.09e-07 | ✗ 0.512 |
| 1tc.2048 | stable set / theta | 18,945 | 2,048 | 11.0 | f (30.6) | 2.68e-08 | 97.7 | ✗ 1.33e-03 | ✗ 200 | ✗ 7.90e-06 | ✗ 2.42 | ✗ 2.68e-08 | ✗ 0.253 |
| 1zc.1024 | stable set / theta | 16,641 | 1,024 | 5.5 | f (28.2) | 2.71e-09 | 11.3 | ✓ 5.0 | ✗ 126 | ✓ 5.7 | ✗ 0.684 | ✓ 5.9 | ✗ 0.0433 |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | quantum chemistry | 7,230 | 1,450 | 43.2 | 58.0 | 1.49e-09 | 1.73e-05 | ✓ 23.3 | ✗ 1.80e-04 | ✓ 31.0 | ✗ 2.63e-05 | ✓ 43.3 | ✗ 2.40e-05 |
| BH2_2A1_STO-6GN7r14g1T2 | quantum chemistry | 1,743 | 490 | 12.3 | 34.4 | 1.37e-09 | 7.86e-05 | ✓ 5.3 | ✗ 2.07e-04 | ✓ 8.8 | ✗ 5.72e-05 | ✓ 12.3 | ✗ 9.21e-04 |
| Bex2_1_5 | polynomial / SOS / moment | 3,002 | 66 | 2.7 | f (38.3) | 9.85e-09 | 0.0531 | ✓ 2.8 | ✗ 3.85e-03 | ✓ 2.8 | ✗ 3.94e-05 | ✓ 3.2 | ✗ 1.41e-06 |
| Bst_jcbpaf2 | polynomial / SOS / moment | 3,002 | 66 | 3.1 | 110.5 | 1.39e-08 | 2.00e-05 | ✓ 2.7 | ✗ 9.94e-03 | ✓ 2.9 | ✗ 1.00e-05 | ✗ 1.39e-08 | ✗ 1.39e-06 |
| CH2_1A1_STO-6GN8r14g1T2 | quantum chemistry | 1,743 | 490 | 10.1 | 37.0 a | 3.35e-09 | 3.65e-04 | ✓ 5.2 | ✗ 2.96e-04 | ✓ 7.2 | ✗ 1.42e-05 | ✓ 10.0 | ✗ 7.07e-05 |
| G40_mb | max-cut / bisection | 2,001 | 2,000 | 7.2 | 28.1 a | 2.17e-09 | 6.51e-04 | ✓ 6.5 | ✗ 6.92e-04 | ✓ 6.7 | ✗ 0.0122 | ✓ 7.2 | ✗ 4.58e-06 |
| G48_mb | max-cut / bisection | 3,001 | 3,000 | 12.3 | 21.5 | 2.99e-10 | 8.91e-06 | ✓ 12.4 | ✓ 21.3 | ✓ 12.5 | ✓ 22.3 | ✓ 12.4 | ✗ 9.43e-08 |
| G48mc | max-cut / bisection | 3,000 | 3,000 | 0.3 | 12.8 a | 2.23e-09 | 6.70e-04 | ✗ 1.42e-04 | ✗ 6.06e-04 | ✓ 0.2 | ✗ 5.49e-04 | ✓ 0.3 | ✗ 3.37e-07 |
| G55mc | max-cut / bisection | 5,000 | 5,000 | 0.8 | 15.3 a | 2.73e-10 | 4.27e-04 | ✓ 0.5 | ✗ 5.61e-04 | ✓ 0.6 | ✗ 3.35e-04 | ✓ 0.8 | ✗ 2.17e-04 |
| G59mc | max-cut / bisection | 5,000 | 5,000 | 1.5 | 19.7 a | 2.49e-09 | 2.79e-04 | ✓ 1.2 | ✗ 2.79e-04 | ✓ 1.3 | ✗ 2.78e-04 | ✓ 1.5 | ✗ 2.79e-04 |
| G60_mb | max-cut / bisection | 7,001 | 7,000 | 67.3 | 60.3 a | 2.48e-09 | 5.65e-04 | ✓ 57.4 | ✗ 1.75e-03 | ✓ 60.1 | ✗ 8.97e-04 | ✓ 69.5 | ✗ 4.51e-04 |
| G60mc | max-cut / bisection | 7,001 | 7,000 | 70.1 | 56.6 a | 2.48e-09 | 9.16e-04 | ✓ 59.0 | ✗ 8.08e-04 | ✓ 60.8 | ✗ 8.60e-04 | ✓ 76.7 | ✗ 4.51e-04 |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | quantum chemistry | 2,964 | 736 | 13.6 | 34.7 | 1.94e-09 | 8.03e-05 | ✓ 8.2 | ✗ 2.02e-04 | ✓ 12.2 | ✗ 4.34e-04 | ✓ 13.5 | ✗ 1.54e-05 |
| NH2-.1A1.STO6G.r14 | quantum chemistry | 1,743 | 490 | 12.7 | 24.6 | 3.40e-09 | 5.81e-05 | ✓ 4.7 | ✗ 1.80e-04 | ✓ 7.1 | ✗ 7.76e-06 | ✓ 12.6 | ✗ 1.58e-05 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | quantum chemistry | 2,964 | 736 | 14.1 | 38.5 a | 1.45e-10 | 3.49e-04 | ✓ 8.2 | ✗ 9.67e-04 | ✓ 11.5 | ✗ 2.78e-05 | ✓ 14.4 | ✗ 3.75e-05 |
| NH4+.1A1.STO6GN.r18 | quantum chemistry | 4,743 | 1,053 | 36.8 | 32.0 | 4.39e-08 | 4.05e-05 | ✓ 14.2 | ✗ 3.10e-04 | ✓ 22.4 | ✗ 3.62e-05 | ✗ 4.39e-08 | ✗ 1.68e-05 |
| biggs | polynomial / SOS / moment | 1,819 | 91 | 0.8 | f (200.2) | 5.41e-09 | 4,529 | ✓ 0.7 | ✗ 2,395 | ✓ 0.8 | ✗ 980 | ✓ 0.8 | ✗ 2,404 |
| biomedP | max-cut / bisection | 6,515 | 6,514 | 103.8 | 106.4 a | 6.93e-08 | 3.24e-04 | ✓ 60.4 | ✗ 1.71e-03 | ✓ 62.0 | ✗ 1.21e-03 | ✗ 6.93e-08 | ✗ 6.49e-06 |
| broyden25 | polynomial / SOS / moment | 15,971 | 120 | 11.8 | f (141.5) | 1.53e-11 | 1 | ✓ 10.4 | ✗ 0.0685 | ✓ 11.2 | ✗ 0.0409 | ✓ 11.8 | ✗ 0.0103 |
| buck5 | structural design | 3,280 | 1,761 | 32.5 | 1035.0 a | 2.95e-09 | 4.11e-03 | ✓ 11.9 | ✗ 0.0253 | ✗ 2.45e-06 | ✗ 5.05e-04 | ✓ 32.8 | ✗ 0.0251 |
| cancer_100 | image partitioning | 10,469 | 569 | 4.7 | 46.9 | 4.38e-05 | 6.59e-05 | ✓ 4.5 | ✗ 0.631 | ✗ 2.81e-05 | ✗ 1.88e-03 | ✗ 4.38e-05 | ✗ 5.90e-04 |
| checker_1.5 | image partitioning | 3,970 | 3,970 | 0.5 | 14.6 | 9.83e-13 | 6.44e-06 | ✓ 0.3 | ✓ 15.6 | ✓ 0.4 | ✓ 16.1 | ✓ 0.5 | ✗ 8.64e-08 |
| chs_5000 | polynomial / SOS / moment | 99,974 | 10 | 3.2 | 24.4 a | 8.85e-10 | 7.67e-04 | ✓ 2.8 | ✗ 7.57e-03 | ✓ 3.1 | ✗ 0.0128 | ✓ 3.3 | ✗ 3.19e-05 |
| cnhil10 | polynomial / SOS / moment | 5,005 | 220 | 0.2 | 59.3 a | 4.02e-09 | 3.09e-03 | ✓ 0.2 | ✗ 4.34e-03 | ✓ 0.2 | ✗ 3.17e-03 | ✓ 0.2 | ✗ 0.0522 |
| cphil12 | polynomial / SOS / moment | 12,376 | 364 | 0.2 | 11.3 | 1.65e-09 | 3.50e-05 | ✓ 0.2 | ✗ 1.30e-04 | ✓ 0.2 | ✗ 2.44e-06 | ✓ 0.2 | ✓ 12.3 |
| diamond_patch | image partitioning | 5,478 | 5,477 | 79.5 | 121.4 a | 1.30e-08 | 8.02e-04 | ✓ 62.3 | ✗ 3.85e-03 | ✓ 73.6 | ✗ 5.75e-04 | ✗ 1.30e-08 | ✗ 3.91e-04 |
| e_moment_quadknap_17_100_0.5_2_2 | polynomial / SOS / moment | 5,984 | 171 | 1.8 | 168.8 a | 1.75e-10 | 3.72e-04 | ✓ 1.3 | ✗ 3.41e-04 | ✓ 1.7 | ✗ 7.51e-04 | ✓ 1.9 | ✗ 7.87e-04 |
| e_moment_stable_17_0.5_2_2 | polynomial / SOS / moment | 5,984 | 171 | 0.8 | 40.6 a | 2.10e-10 | 1.77e-03 | ✓ 0.7 | ✗ 2.68e-04 | ✓ 0.7 | ✗ 8.54e-06 | ✓ 0.8 | ✗ 6.27e-07 |
| fap09 | frequency assignment | 30,276 | 174 | 5.9 | 112.1 | 8.75e-10 | 8.16e-05 | ✓ 4.9 | ✗ 0.0598 | ✓ 5.4 | ✗ 3.10e-05 | ✓ 6.1 | ✗ 3.00e-05 |
| foot | image partitioning | 2,209 | 2,208 | 15.0 a | 118.1 a | 1.34e-04 | 8.77e-04 | ✓ 9.3 | ✗ 8.57e-04 | ✓ 9.5 | ✗ 9.76e-04 | ✗ 1.34e-04 | ✗ 9.76e-04 |
| hamming_8_3_4 | stable set / theta | 16,129 | 256 | 0.9 | 16.2 a | 3.27e-08 | 1.06e-03 | ✓ 0.9 | ✗ 4.71e-04 | ✗ 2.94e-06 | ✗ 8.37e-04 | ✗ 3.27e-08 | ✗ 1.33e-04 |
| hamming_9_5_6 | stable set / theta | 53,761 | 512 | 2.3 | 16.3 | 3.81e-10 | 8.03e-05 | ✓ 2.3 | ✓ 15.4 | ✓ 2.3 | ✗ 4.59e-04 | ✓ 2.3 | ✗ 2.74e-07 |
| hand | image partitioning | 1,297 | 1,296 | 4.4 | 31.0 a | 5.39e-09 | 6.93e-04 | ✓ 3.8 | ✗ 8.04e-04 | ✓ 4.4 | ✗ 1.70e-04 | ✓ 4.3 | ✗ 0.0363 |
| ice_2.0 | image partitioning | 8,113 | 8,113 | 1.7 | 18.3 | 2.13e-12 | 8.02e-06 | ✓ 0.9 | ✓ 16.3 | ✓ 0.9 | ✗ 2.24e-06 | ✓ 1.8 | ✗ 1.58e-08 |
| inc_1200 | embedding / localization / other | 5,175 | 1,200 | 26.0 | f (210.5) | 3.52e-05 | 0.1 | ✓ 17.5 | ✗ 0.0951 | ✓ 18.7 | ✗ 0.0842 | ✗ 3.52e-05 | t |
| mater-6 | structural design | 20,463 | 11 | 4.5 | 3053.4 a | 2.09e-11 | 4.36e-03 | ✓ 3.6 | ✗ 1.14e-03 | ✓ 3.8 | t | ✓ 4.2 | t |
| neosfbr25 | QAP relaxation | 14,376 | 577 | 7.1 | 68.2 a | 8.74e-10 | 1.73e-03 | ✓ 5.6 | ✗ 0.0128 | ✓ 6.3 | ✗ 1.38e-03 | ✓ 7.2 | ✗ 1.41e-04 |
| neosfbr30e8 | QAP relaxation | 25,201 | 842 | 63.0 | 106.4 a | 5.60e-10 | 1.78e-03 | ✓ 57.9 | ✗ 0.0139 | ✓ 60.6 | ✗ 8.86e-04 | ✓ 63.7 | ✗ 7.85e-04 |
| neu1 | polynomial / SOS / moment | 3,003 | 252 | 0.3 | 94.1 a | 7.13e-09 | 4.42e-03 | ✓ 0.3 | ✗ 6.21e-03 | ✓ 0.3 | ✗ 2.25e-04 | ✓ 0.3 | ✗ 5.93e-04 |
| neu1g | polynomial / SOS / moment | 3,002 | 252 | 0.3 | 104.6 a | 3.88e-09 | 3.00e-03 | ✓ 0.3 | ✗ 5.76e-03 | ✓ 0.3 | ✗ 6.09e-04 | ✓ 0.3 | ✗ 1.21e-05 |
| neu2 | polynomial / SOS / moment | 3,003 | 252 | 0.3 | f (68.9) | 4.92e-09 | 0.0137 | ✓ 0.3 | ✗ 6.95e-04 | ✓ 0.3 | ✗ 5.66e-03 | ✓ 0.3 | ✗ 2.86e-06 |
| neu2c | polynomial / SOS / moment | 3,002 | 252 | 5.4 | f (263.5) | 5.56e-09 | 254,298 | ✓ 4.2 | ✗ 146,187 | ✓ 5.0 | ✗ 436,400 | ✓ 5.7 | ✗ 377,132 |
| neu2g | polynomial / SOS / moment | 3,002 | 252 | 0.3 | 250.0 a | 1.77e-08 | 1.26e-03 | ✓ 0.3 | ✗ 3.09e-03 | ✓ 0.3 | ✗ 9.50e-04 | ✗ 1.77e-08 | ✗ 2.22e-04 |
| neu3 | polynomial / SOS / moment | 7,364 | 418 | 0.2 | 44.8 a | 5.79e-09 | 8.58e-04 | ✓ 0.2 | ✓ 43.4 | ✓ 0.2 | ✗ 1.66e-06 | ✓ 0.2 | t |
| neu3g | polynomial / SOS / moment | 8,007 | 462 | 0.3 | 62.0 a | 8.17e-09 | 3.47e-04 | ✓ 0.3 | ✗ 8.77e-04 | ✓ 0.2 | ✗ 1.56e-03 | ✓ 0.3 | ✗ 8.35e-06 |
| p_auss2_3.0 | image partitioning | 9,115 | 9,115 | 3.6 | 18.4 | 2.47e-12 | 5.13e-06 | ✓ 0.6 | ✓ 19.3 | ✓ 3.5 | ✓ 18.1 | ✓ 3.6 | ✗ 8.38e-08 |
| prob_2_4_0 | hard SDP generator | 200 | 400 | 15.4 | 45.0 | 6.38e-09 | 3.19e-05 | ✓ 14.4 | ✓ 45.7 | ✓ 14.5 | ✗ 2.60e-06 | ✓ 15.9 | ✗ 3.71e-06 |
| prob_2_4_1 | hard SDP generator | 200 | 400 | 15.2 | 44.7 | 7.42e-09 | 2.11e-05 | ✓ 12.7 | ✓ 45.6 | ✓ 14.6 | ✗ 7.32e-06 | ✓ 15.2 | ✗ 3.20e-06 |
| rabmo | polynomial / SOS / moment | 5,004 | 220 | 3.3 | 150.5 a | 9.32e-11 | 4.08e-04 | ✓ 3.0 | ✗ 5.78e-03 | ✓ 3.1 | ✗ 2.75e-05 | ✓ 3.4 | ✗ 6.42e-07 |
| reimer5 | polynomial / SOS / moment | 6,187 | 462 | 7.5 | 1062.8 | 1.96e-10 | 3.21e-05 | ✓ 6.9 | ✗ 3.42e-04 | ✓ 7.1 | ✗ 4.23e-05 | ✓ 7.5 | t |
| rendl1_2000_1e-6 | max-cut / bisection | 2,001 | 2,000 | 7.6 | 67.0 a | 2.27e-07 | 6.36e-04 | ✓ 6.1 | ✗ 9.96e-04 | ✓ 6.4 | ✗ 7.37e-04 | ✗ 2.27e-07 | ✗ 1.64e-04 |
| ros_2000 | polynomial / SOS / moment | 19,988 | 6 | 0.6 | 20.6 | 3.79e-09 | 4.83e-05 | ✓ 0.5 | ✗ 0.0135 | ✓ 0.6 | ✗ 4.98e-04 | ✓ 0.8 | ✗ 1.02e-05 |
| rose15 | polynomial / SOS / moment | 3,860 | 135 | 2.2 | f (124.2) | 4.85e-08 | 0.0356 | ✓ 1.4 | ✗ 1.89e-03 | ✓ 1.6 | ✗ 4.40e-04 | ✗ 4.85e-08 | t |
| sensor_1000 | embedding / localization / other | 5,549 | 982 | 10.8 | f (39.4) | 3.92e-09 | 0.256 | ✓ 9.0 | ✗ 0.233 | ✓ 9.6 | ✗ 4.69e-04 | ✓ 10.6 | ✗ 4.69e-04 |
| shmup4 | structural design | 800 | 1,681 | 10.9 | 130.4 | 5.72e-07 | 3.64e-05 | ✓ 5.6 | ✗ 2.30e-04 | ✓ 6.7 | ✗ 1.61e-03 | ✗ 5.72e-07 | ✗ 2.34e-07 |
| shmup5 | structural design | 1,800 | 3,721 | 73.2 | f (222.6) | 5.49e-09 | 0.0801 | ✓ 23.0 | ✗ 0.0226 | ✓ 28.7 | ✗ 0.0787 | ✓ 71.0 | t |
| spar060-020-1_LS | polynomial / SOS / moment | 7,261 | 61 | 0.6 | 110.7 a | 1.44e-09 | 6.52e-04 | ✓ 0.6 | ✗ 0.553 | ✓ 0.6 | ✗ 6.64e-04 | ✓ 0.6 | ✗ 4.93e-04 |
| swissroll | embedding / localization / other | 3,380 | 800 | 25.7 | f (141.3) | 1.42e-05 | 0.0108 | ✗ 1.93e-03 | ✗ 0.0134 | ✗ 1.42e-05 | ✗ 0.0169 | ✗ 1.42e-05 | ✗ 0.0236 |
| taha1a | polynomial / SOS / moment | 3,002 | 252 | 4.1 | 208.7 | 6.47e-10 | 2.58e-05 | ✓ 3.3 | ✗ 6.43e-04 | ✓ 3.8 | ✗ 7.16e-05 | ✓ 4.2 | t |
| taha1b | polynomial / SOS / moment | 8,007 | 286 | 1.4 | 791.8 | 3.46e-10 | 9.65e-06 | ✓ 1.0 | ✓ 449.6 | ✓ 1.2 | ✗ 1.44e-05 | ✓ 1.4 | t |
| taha1c | polynomial / SOS / moment | 6,187 | 462 | 14.0 | t (3624.2) | 4.05e-10 | 3.69e-04 | ✓ 10.1 | ✓ 2831.2 | ✓ 12.3 | t | ✓ 14.1 | ✗ 2.57e-04 |
| theta12 | stable set / theta | 17,979 | 600 | 13.7 | f (35.7) | 9.87e-08 | 0.903 | ✓ 23.0 | ✗ 70.7 | ✓ 19.1 | ✗ 2.31 | ✗ 9.87e-08 | ✗ 0.102 |
| theta102 | stable set / theta | 37,467 | 500 | 36.8 | f (22.3) | 4.01e-08 | 0.732 | ✗ 2.07e-03 | ✗ 2.38 | ✗ 9.10e-06 | ✗ 0.324 | ✗ 4.01e-08 | ✗ 2.47e-03 |
| theta123 | stable set / theta | 90,020 | 600 | 73.1 | f (45.2) | 2.63e-08 | 13.8 | ✗ 1.26e-03 | ✗ 14.5 | ✗ 4.90e-06 | ✗ 0.342 | ✗ 2.63e-08 | ✗ 0.192 |
| tiger_texture | image partitioning | 1,802 | 1,801 | 10.9 | 53.9 a | 1.68e-07 | 4.43e-04 | ✓ 6.6 | ✗ 2.49e-03 | ✓ 8.8 | ✗ 2.43e-04 | ✗ 1.68e-07 | ✗ 2.44e-04 |
| torusg3-15 | max-cut / bisection | 3,375 | 3,375 | 1.6 | 35.3 a | 2.81e-09 | 2.11e-04 | ✓ 1.1 | ✗ 7.45e-04 | ✓ 1.3 | ✗ 2.54e-04 | ✓ 1.6 | ✗ 6.61e-08 |
| trto4 | structural design | 1,200 | 673 | 2.4 | 284.2 a | 2.63e-07 | 9.87e-03 | ✓ 0.8 | ✗ 0.016 | ✓ 1.7 | ✗ 6.64e-03 | ✗ 2.63e-07 | ✗ 2.97e-03 |
| trto5 | structural design | 3,280 | 1,761 | 12.8 | f (282.4) | 5.63e-08 | 0.0163 | ✓ 5.3 | ✗ 0.0913 | ✓ 7.1 | ✗ 0.0114 | ✗ 5.63e-08 | ✗ 8.15e-03 |
| vibra4 | structural design | 1,200 | 673 | 6.9 | 108.1 a | 1.85e-10 | 4.64e-03 | ✓ 2.3 | ✗ 4.31e-03 | ✓ 2.7 | ✗ 6.50e-04 | ✓ 7.0 | ✗ 5.04e-04 |
| vibra5 | structural design | 3,280 | 1,761 | 28.5 | 688.0 a | 4.10e-09 | 9.15e-04 | ✓ 8.8 | ✗ 1.18e-03 | ✓ 25.0 | ✗ 4.54e-04 | ✓ 27.4 | t |
| yalsdp | embedding / localization / other | 5,051 | 100 | 3.9 | 72.7 a | 1.05e-09 | 1.41e-04 | ✓ 3.8 | ✗ 7.88e-03 | ✓ 3.9 | ✓ 119.6 | ✓ 3.9 | ✗ 2.76e-08 |

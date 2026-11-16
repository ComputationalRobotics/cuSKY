# prob_2_4_0 and prob_2_4_1: regenerating PLATO's two generator-only instances

PLATO distributes these two instances only as MATLAB scripts (`plato.asu.edu/ftp/sdp/00README`: "prob*: due to size only the generating m-files are given, see [7]", [7] = genhardSDP.m of Wei and Wolkowicz).

## Sources

The archived copies are in `../source/generators/`.

| file | from | SHA-256 | history |
|---|---|---|---|
| `prob_2_4_0.m` | plato.asu.edu/ftp/sdp/ | 98e57ba9…d5dbdb | Wayback digest EQI3V3ZJ… unchanged since 2006-09-01 |
| `prob_2_4_1.m` | plato.asu.edu/ftp/sdp/ | a6216a28…6d100eb | Wayback digest KM25YAWR… unchanged since 2006-09-01 |
| `genHardSDP.m` | math.uwaterloo.ca/~hwolkowi/henry/software/psd_tool.d/ | 82dced5b…2fe92b02 | Wayback digest YGIFJBNN…, the same 2006-05 to 2022-11 |
| `writesdpa.m` | same folder (CSDP's writer) | 04fe0934…e9aae | |

The scripts call `genHardSDP(m=200, n=400, gap=200, NoP=100, NoD=100, dualHasInteriorFlag)` with flag 0 for prob_2_4_0 and flag 1 for prob_2_4_1. The generator draws only from `rand` and sets no seed. The instance therefore depends on MATLAB's random stream at the time of the call, and (through `orth`) on the MATLAB release.

## What reproduces PLATO's instances

The generator also returns its optimal pair (X, y, Z), so b'y is the instance's optimal value without solving. PLATO's BRISK logs give 2.0181806052e+11 (prob_2_4_0) and 3.2258150452e+11 (prob_2_4_1).

| setting | prob_2_4_0 b'y | prob_2_4_1 b'y | result |
|---|---|---|---|
| R2015b, fresh session (default stream: twister, seed 0) | 2.0181805645e+11 | 3.2258148343e+11 | **matches** (2e-8, 6.5e-8) |
| R2019b / R2022b / R2024b, fresh session | 1.9869487933e+11 | 3.1823253346e+11 | another instance (orth/svd output changed) |
| R2022b, prob_2_4_1 run after prob_2_4_0 in one session | – | -1.3385592018e+11 | another instance |
| R2024b, rand('state',0) / rand('seed',0) (legacy generators) | -8.5157116510e+10 / 1.6721826457e+11 | | other instances |
| R2024b, seeds 1, 2, 3 | -3.7e10, 7.4e9, 1.5e11 | | other instances (b'y spread about 1e11) |

Logs: `probe-60672306.out`, `probe_old-60680342.out`, `seeds-60676995.out`.

## Generation

Job `generate-60682126.out`, MATLAB R2015b (`module load ncf/1.0.0-fasrc01 matlab/R2015b-ncf`). Each script runs unmodified in a fresh session in its own folder.

* **prob_2_4_1.m** writes `prob.dat-s` with `writesdpa`.
* **prob_2_4_0.m** saves `pro.mat`, which stores `At` as m x N (200 x 160000). BRISK rejects that orientation ("A is 200 x 160000"), and it is not SeDuMi's N x m. The script's commented-out line `writesdpa('prob.dat-s',AT,b,c,K)` was therefore run on the same data (job `prob240_datas-60683310.out`, R2015b).

`writesdpa` prints every coefficient with `%.18e`, which round-trips exactly. It writes F0 = -C and the upper triangle of each matrix as stored. Its symmetrization branch never runs: MATLAB's `if` on the matrix `work ~= work'` is false because the diagonal is false.

## Identity evidence

BRISK 1.6.5 (`bin/brisk-ref-b6`, 12 threads, default options as on the page) was run on both files. Every row of its iteration table matches PLATO's BRISK log of the instance in every printed digit: 9-digit primal and dual objectives, residuals, step lengths. The final objectives are identical:

* prob_2_4_0: 2.0181806052e+11 / 2.0181806068e+11
* prob_2_4_1: 3.2258150452e+11 / 3.2258150492e+11

The iterates depend on all of C, A and b, so the files are PLATO's instances. Logs: `fingerprint/`, `fingerprint-60682717.out`, `prob240_datas-60683310.out`.

## Files used by the benchmark (both solvers read the same file)

* `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/prob_2_4/prob_2_4_0/prob.dat-s`, 619,225,614 bytes, sha256 a0a7903c998c7cc5597c6f95be7a46ff2819143c004ee54e04a23d796151596a
* `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/prob_2_4/prob_2_4_1/prob.dat-s`, 619,225,145 bytes, sha256 6c5976da7967821f93ad8dabe77f594a022337558bc6889538066517656de7ff

## To reproduce

```sh
module load ncf/1.0.0-fasrc01 matlab/R2015b-ncf
# in an empty folder, with genHardSDP.m and writesdpa.m on the path:
matlab -nodisplay -r "run('prob_2_4_1.m'); exit"                         # -> prob.dat-s
matlab -nodisplay -r "run('prob_2_4_0.m'); exit"                         # -> pro.mat
matlab -nodisplay -r "load pro.mat; writesdpa('prob.dat-s',At,b,c,K); exit"   # -> prob.dat-s
```

Use one fresh session per script. A MATLAB release from R2019b on gives different instances.

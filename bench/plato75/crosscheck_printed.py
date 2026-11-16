#!/usr/bin/env python3
"""Compare the independent checker's errors with the errors each solver printed for the same run.

The checker (tools/dimacs_check.py) reports node3's six DIMACS errors twice: with node3's normalization
(1 + max|b_i|, 1 + max|C_ij|) and with the sums of absolute values (1 + sum|b_i|, 1 + sum|C_ij|) that BRISK, and so
cuSKY, and cuLoRADS use. Where the checker's sum-normalized errors equal what a solver printed, the checker and the
solver compute the same quantity, and the two definitions differ only in the denominators.

* cuSKY (S4, S6, S8): the last "DIMACS errors" line of the run that saved the solution
  (runs/<config>/verify/<instance>.log; "pinf .., X>=0 .., dinf .., Z>=0 .., gap .., compl .." or six bare numbers),
  printed to 2 significant digits, against the checker's sum-normalized err1..err6. BRISK measures err2 and err4 by
  Cholesky factorizations (postsolve.c, ps_lammin_tol): 0 when X (or Z) factors, delta = 1e-12 (1 + the norm) when
  X + delta I factors, else a ladder of shifts or the eigenvalue. Its err2 and err4 are therefore upper bounds of the
  violation, and they are compared as such: they agree when BRISK's value is at least the checker's exact one.
  err6 = <X,Z> / (1 + |<C,X>| + |b'y|) is a sum of products of both signs; a difference is set against its rounding
  scale eps * sum|X_ij Z_ij| / (1 + |<C,X>| + |b'y|) (the checker's XZ_abs_sum). An exact err2 or err4 at the
  eigensolver's rounding level (eps * n * max|lambda|, normalized) agrees with a printed 0.
* cuLoRADS (L4, L5, L6, L8): the "primal infeasibility", "dual infeasibility" and "primal dual gap" it printed
  (runs_parsed.csv, 7 significant digits), against the checker's sum-normalized err1, err4 and |err5|.

A printed value equals the checker's when they differ by at most one unit in the last printed digit, or when both are
below 1e-14.

usage: crosscheck_printed.py [results/plato75] > crosscheck_printed.txt"""
import csv, glob, json, math, os, re, sys

R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "../../results/plato75")
CHK = os.path.join(R, "checks_final")
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
EPS = 2.0 ** -52


def equal(printed, value, digits):
    if abs(printed) < 1e-14 and abs(value) < 1e-14:
        return True
    if value == 0 or printed == 0:
        return False
    ulp = 10.0 ** (math.floor(math.log10(abs(value))) - (digits - 1))
    return abs(printed - value) <= ulp


def printed_cusky(log):
    t = open(log, errors="replace").read()
    m = re.findall(r"DIMACS errors:\s+pinf (" + NUM + r"), X>=0 (" + NUM + r"), dinf (" + NUM + r"), Z>=0 (" + NUM
                   + r"), gap (" + NUM + r"), compl (" + NUM + r")", t)
    if m:
        return [float(v) for v in m[-1]]
    m = re.findall(r"DIMACS errors:\s+(" + r")\s+(".join([NUM] * 6) + r")\s*$", t, re.M)
    return [float(v) for v in m[-1]] if m else None


rounding = {1: 0, 3: 0}


def cusky():
    n, missing, tally, notes = 0, [], {k: [0, 0] for k in range(6)}, []
    for cfg in ("S4", "S6", "S8"):
        for f in sorted(glob.glob(os.path.join(CHK, cfg, "*.json"))):
            d = json.load(open(f))
            inst = os.path.basename(f)[:-5]
            log = os.path.join(R, "runs", cfg, "verify", inst + ".log")
            p = printed_cusky(log) if os.path.exists(log) else None
            if not d.get("valid") or p is None:
                missing.append(f"{cfg} {inst}"); continue
            c = d["dimacs_brisk_norm"]
            den = 1 + abs(d["CX"]) + abs(d["by"])
            xz_round = EPS * d["XZ_abs_sum"] / den
            nr = d["norms"]
            eig_round = {1: d["eig_rounding_X"] / (1 + nr["b_1"]), 3: d["eig_rounding_Z"] / (1 + nr["C_1"])}
            n += 1
            for k in range(6):
                if k in (1, 3):                       # Cholesky bounds: BRISK's value >= the exact one
                    ok = p[k] >= c[k] - 10.0 ** (math.floor(math.log10(c[k])) - 1) if c[k] > 0 else True
                    if ok and not equal(p[k], c[k], 2) and p[k] > 1e-8:
                        notes.append(f"{cfg} {inst}: err{k + 1} bound {p[k]:.1e} >= exact {c[k]:.2e}")
                    if not ok and c[k] <= eig_round[k]:
                        rounding[k] += 1; ok = True   # the exact value is at the eigensolver's rounding level
                    elif not ok:
                        notes.append(f"{cfg} {inst}: err{k + 1} printed {p[k]:.1e}, exact {c[k]:.2e} (rounding level "
                                     f"{eig_round[k]:.1e}): BRISK's value is below the exact one")
                        tally[k][1] += 1; continue
                else:
                    ok = equal(p[k], c[k], 2)
                    if not ok and k == 5:
                        notes.append(f"{cfg} {inst}: err6 printed {p[k]:.1e}, checker {c[k]:.2e}; difference "
                                     f"{abs(p[k] - c[k]):.1e} = {abs(p[k] - c[k]) / xz_round:.0f} x the rounding scale {xz_round:.1e}")
                tally[k][0 if ok else 1] += 1
                if not ok and k not in (1, 3, 5):
                    notes.append(f"{cfg} {inst}: err{k + 1} printed {p[k]:.1e}, checker {c[k]:.2e}")
    return n, missing, tally, notes


def nums(s):
    return [float(x) for x in re.findall(r"nan|NaN|[-+]?inf|" + NUM, s)]


def culorads():
    runs = {(r["config"], r["repeat"], r["instance"]): r for r in csv.DictReader(open(os.path.join(R, "runs_parsed.csv")))
            if r["solver"] == "culorads"}
    n, missing, tally, notes = 0, [], {k: [0, 0] for k in range(3)}, []
    names = {0: "primal infeasibility vs err1", 1: "dual infeasibility vs err4", 2: "gap vs |err5|"}
    for cfg in ("L4", "L5", "L6", "L8"):
        for f in sorted(glob.glob(os.path.join(CHK, cfg, "*.json"))):
            d = json.load(open(f))
            inst, rep = os.path.basename(f)[:-5].rsplit(".", 1)
            r = runs.get((cfg, rep, inst))
            p = nums(r["reported_errors"]) if r and r["reported_errors"] else []
            if not d.get("valid") or len(p) != 3 or not all(math.isfinite(v) for v in p):
                missing.append(f"{cfg} {inst} {rep}: printed {r['reported_errors'] if r else None!r}, check valid {d.get('valid')}"); continue
            c = d["dimacs_brisk_norm"]
            c3 = [c[0], c[3], abs(c[4])]
            n += 1
            for k in range(3):
                ok = equal(abs(p[k]), c3[k], 7)
                tally[k][0 if ok else 1] += 1
                if not ok:
                    rel = abs(abs(p[k]) - c3[k]) / max(c3[k], 1e-300)
                    notes.append(f"{cfg} {inst} {rep}: {names[k]}: printed {p[k]:.6e}, checker {c3[k]:.6e} (relative difference {rel:.1e})")
    return n, missing, tally, notes


if __name__ == "__main__":
    n, missing, tally, notes = cusky()
    print(f"cuSKY: {n} runs compared; no printed errors or no valid check: {len(missing)} {missing}")
    for k in range(6):
        how = (f"BRISK's Cholesky bound >= the exact value, or both at the eigensolver's rounding level ({rounding[k]} runs)"
               if k in (1, 3) else "equal to the printed digits")
        print(f"  err{k + 1}: {tally[k][0]} agree, {tally[k][1]} differ ({how})")
    for s in notes: print("   ", s)
    n, missing, tally, notes = culorads()
    print(f"\ncuLoRADS: {n} runs compared; skipped: {len(missing)}")
    for s in missing: print("   ", s)
    for k, name in enumerate(("primal infeasibility = err1", "dual infeasibility = err4", "gap = |err5|")):
        print(f"  {name}: {tally[k][0]} agree, {tally[k][1]} differ (7 printed digits)")
    for s in notes: print("   ", s)

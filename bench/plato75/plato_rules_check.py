#!/usr/bin/env python3
"""Recompute the PLATO sparse-SDP page's "scaled shifted geometric means" from the page's own per-instance table, under
candidate rules (shift, penalty for f/m/t, treatment of "a"), to find which rule reproduces the published ratios.
usage: plato_rules_check.py sparse_sdp_<date>.txt   (the text dump of plato.asu.edu/ftp/sparse_sdp.html)"""
import itertools, math, re, sys
lines = open(sys.argv[1], errors="replace").read().splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith("problem") and "BRISK" in l)
codes = ["BRISK", "COPT", "CSDP", "MOSEK", "SDPA", "SDPT3", "SeDuMi", "cuLoRADS", "COPTPUB"]
rows = {}
for l in lines[start + 2:]:
    if l.startswith("="): break
    f = l.split()
    if len(f) != 10: raise SystemExit("unexpected row: " + l)
    rows[f[0]] = f[1:]
pub = {"BRISK": 1, "COPT": 1.89, "CSDP": 11.4, "MOSEK": 6.55, "SDPA": 14.6, "SDPT3": 11.0, "SeDuMi": 53.9, "cuLoRADS": 1, "COPTPUB": 1.43}
print(f"{len(rows)} instances in the table")
def val(s, pen_f, pen_t, a_rule):
    m = re.match(r"^(\d+(?:\.\d+)?)(a?)$", s)
    if m:
        t = float(m.group(1))
        return pen_f if (m.group(2) and a_rule == "penalty") else t
    return pen_t if s == "t" else pen_f
def sgm(ts, shift): return math.exp(sum(math.log(t + shift) for t in ts) / len(ts)) - shift
res = []
for shift, pen_f, pen_t, a_rule in itertools.product([1, 10], [10800, 3600], [3600, 10800, 40000], ["time", "penalty"]):
    out = {}
    for grp in (codes[:7], codes[7:]):
        g = {c: sgm([val(rows[n][codes.index(c)], pen_f, pen_t, a_rule) for n in rows], shift) for c in grp}
        best = min(g.values())
        out.update({c: g[c] / best for c in grp})
    err = max(abs(out[c] - pub[c]) / pub[c] for c in codes)
    res.append((err, shift, pen_f, pen_t, a_rule, out))
res.sort(key=lambda r: r[0])
for err, shift, pen_f, pen_t, a_rule, out in res[:6]:
    print(f"max rel. deviation {err:.3f}: shift {shift}, f/m {pen_f} s, t {pen_t} s, 'a' -> {a_rule}: " + ", ".join(f"{c} {out[c]:.3g}" for c in codes))
# the page's "solved of 75" row against a recount of the table (f, m, t = not solved)
for c in codes:
    unsolved = sum(1 for n in rows if not re.match(r"^\d", rows[n][codes.index(c)]))
    print(f"{c}: recount solved {len(rows) - unsolved}, 'a' {sum(1 for n in rows if rows[n][codes.index(c)].endswith('a'))}")

#!/usr/bin/env python3
"""Compares two BRISK logs of the same instance after removing everything that is a time or a host fact.
Prints 'identical' or the first differing lines. Used to check that a build reproduces another one
(cuSKY with CUSKY_GPU=0 against the reference BRISK, the reference against the campaign's binary).
usage: compare_logs.py <log a> <log b>"""
import re, sys

TIME = re.compile(r"(\d+\.\d+s\b|\d+\.\d+ s\b|time[: ]+\S+|\(\d+\.\d+s\)|read \d+\.\d+s|\d+\.\d+ GB)")
def clean(path):
    out = []
    for ln in open(path, errors="replace"):
        s = ln.rstrip("\n")
        if s.startswith(("cuSKY", "time:", "  Time:", "(solver setup", "   [", "Number of threads")) or "GB available" in s:
            continue
        if re.match(r"^\s*\d+\s+[-+]?\d", s):          # iteration rows: drop the time (column 11; the embedding adds kap/mu after it)
            tok = s.split()
            if len(tok) >= 15 and tok[10].isdigit(): del tok[-1]     # the matrix-free table: CG counts, k, kbulk, then the time
            elif len(tok) >= 11: del tok[10]
            s = " ".join(tok)
        s = re.sub(r"\(\d+ % of the time\)", "(<p> % of the time)", s)     # a share of the time (the presolve advice)
        out.append(TIME.sub("<t>", s))
    return out

a, b = clean(sys.argv[1]), clean(sys.argv[2])
if a == b:
    print("identical (%d lines after removing times)" % len(a)); sys.exit(0)
for i, (x, y) in enumerate(zip(a, b)):
    if x != y:
        print("first difference at cleaned line %d:\n  a: %s\n  b: %s" % (i, x, y)); break
else:
    print("one log is a prefix of the other: %d vs %d lines" % (len(a), len(b)))
sys.exit(1)

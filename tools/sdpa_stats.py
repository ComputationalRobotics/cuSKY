#!/usr/bin/env python3
"""Structure of an SDPA sparse (.dat-s) problem's constraint matrices, per SDP block: entries per constraint (upper
triangle as stored), distinct rows touched (both triangles, as BRISK's row-product routes count them), and the size
of the union pattern (both triangles). Run on a compute node.
usage: python3 -I sdpa_stats.py <file.dat-s> [block numbers...]"""
import sys, collections

def main():
    fn = sys.argv[1]
    want = set(int(a) for a in sys.argv[2:])
    with open(fn) as f:
        lines = (l for l in f if l.strip() and l.lstrip()[0] not in '"*')
        m = int(next(lines).split()[0])
        nb = int(next(lines).split()[0])
        sizes = [int(abs(float(t))) for t in next(lines).replace(',', ' ').replace('{', ' ').replace('}', ' ').replace('(', ' ').replace(')', ' ').split()[:nb]]
        _b = next(lines)
        ents = collections.defaultdict(lambda: collections.defaultdict(list))   # blk -> con -> [(i, j)]
        for l in lines:
            t = l.split()
            if len(t) < 5: continue
            c, k, i, j = int(t[0]), int(t[1]), int(t[2]), int(t[3])
            if want and k not in want: continue
            if float(t[4]) == 0: continue
            ents[k][c].append((i - 1, j - 1))
    print(f"{fn}: m = {m}, blocks {nb}, sizes {sizes[:8]}{' ...' if nb > 8 else ''}")
    for k in sorted(ents):
        cons = ents[k]
        n = sizes[k - 1]
        if n <= 1: continue
        efs, rows, union = [], [], set()
        for c, es in cons.items():
            if c == 0: continue
            r = set()
            for i, j in es:
                r.add(i); r.add(j)
                union.add((i, j)); union.add((j, i))
            efs.append(len(es)); rows.append(len(r))
        if not efs: continue
        efs.sort(); rows.sort()
        q = lambda v, p: v[min(len(v) - 1, int(p * len(v)))]
        tot = sum(efs)
        print(f"  block {k}: n = {n}, constraints {len(efs)}, entries (stored) total {tot}, per constraint min/med/p90/max "
              f"{efs[0]}/{q(efs, .5)}/{q(efs, .9)}/{efs[-1]}; distinct rows min/med/p90/max {rows[0]}/{q(rows, .5)}/{q(rows, .9)}/{rows[-1]}; "
              f"union pattern (both triangles) {len(union)} = {100.0 * len(union) / (n * n):.2f}% of n^2; sum over constraints of rows {sum(rows)}")
        # the work of BRISK's union-pattern route per assembly: sum_a unf * r_a (multiply-adds), and of the 'needed entries'
        # form: sum_a r_a * sum_{b >= a} ef_b (constraint order as listed)
        order = sorted(c for c in cons if c != 0)
        ef_by = [len(cons[c]) for c in order]; r_by = []
        for c in order:
            r = set()
            for i, j in cons[c]: r.add(i); r.add(j)
            r_by.append(len(r))
        suffix = 0; need = 0
        for a in range(len(order) - 1, -1, -1):
            suffix += 2 * ef_by[a]
            need += r_by[a] * suffix
        print(f"    union-pattern route: {len(union) * sum(r_by):.3e} multiply-adds; needed entries only: {need:.3e}")

main()

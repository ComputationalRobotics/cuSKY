#!/usr/bin/env python3
"""Prototype of the structure detector for cuSKY's structured Newton path (2026-11-23): what the C implementation does,
on the problem as read (SeDuMi .mat or SDPA .dat-s), to see whether a temporal chain exists and how large its parts are.

The Schur complement M = A W A' of an SDP couples two constraints when they share a PSD block or an LP/free column, so
its sparsity graph is the union of cliques ("hyperedges"): one per PSD block and one per LP/free column, over the
constraints that touch it. The detector
  1. puts border nodes aside: constraints in an outlying number of hyperedges (above max(16, factor x the 99th
     percentile), and a hard cap on the border size);
  2. levels the hyperedges by breadth-first search over shared constraints, from a pseudo-peripheral hyperedge (two
     sweeps), component by component;
  3. classifies every other constraint by the levels of its hyperedges: one level -> interior of that level, two
     consecutive levels l, l+1 -> interface R_l, more (or non-consecutive) -> a violation (the chain fails, or the node
     joins the border when there are few);
  4. reports the number of levels, interior and interface sizes, border size, and the cost of the condensed solve
     (dense interior Cholesky + block-tridiagonal interface + border) against the dense Schur complement.
usage: detect_proto.py <problem> [...]"""
import sys, os, time, collections
import numpy as np
import scipy.sparse as sp

sys.path.insert(0, os.path.expanduser("~/cuSKY/tools"))
import dimacs_check as dc  # noqa: E402  (its readers)


def hyperedges(P):
    """Lists of constraints per hyperedge: one per PSD block, one per LP/free column (diagonal entries of an LP/free
    block), from the problem's A entries (con >= 0)."""
    sel = P.con >= 0
    con, blk, i = P.con[sel], P.blk[sel], P.i[sel]
    kinds = P.kinds[blk]
    key = np.where(kinds == 's', blk.astype(np.int64) * 0 - 1 - blk, 0)          # PSD: -1-blk; LP/free: column id below
    off = np.concatenate(([0], np.cumsum(P.ns)))[:-1]
    key = np.where(kinds == 's', -1 - blk.astype(np.int64), off[blk] + i)
    order = np.lexsort((con, key)); key, con = key[order], con[order]
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[starts[1:], key.size]
    edges = [np.unique(con[a:b]) for a, b in zip(starts, ends)]
    return [e for e in edges if e.size >= 1]


def detect(P, border_factor=8.0, border_cap=256):
    t0 = time.time()
    E = hyperedges(P); m = P.m
    deg = np.zeros(m, np.int64)
    for e in E: deg[e] += 1
    thr = max(16.0, border_factor * np.percentile(deg[deg > 0], 99)) if (deg > 0).any() else 16
    border = np.flatnonzero(deg > thr)
    if border.size > border_cap: border = np.argsort(-deg)[:border_cap]
    isb = np.zeros(m, bool); isb[border] = True
    # node -> hyperedges (without border nodes)
    inc = collections.defaultdict(list)
    for k, e in enumerate(E):
        for v in e:
            if not isb[v]: inc[v].append(k)
    # hyperedge adjacency through shared non-border nodes; BFS levels per component
    nE = len(E); level = np.full(nE, -1, np.int64); comp = np.full(nE, -1, np.int64)
    def bfs(src, mark_comp=None):
        lev = {src: 0}; q = collections.deque([src]); last = src
        while q:
            k = q.popleft(); last = k
            for v in E[k]:
                if isb[v]: continue
                for k2 in inc[v]:
                    if k2 not in lev: lev[k2] = lev[k] + 1; q.append(k2)
        return lev, last
    ncomp = 0
    for s in range(nE):
        if comp[s] >= 0: continue
        lev, far = bfs(s); lev2, far2 = bfs(far)              # pseudo-peripheral start (two sweeps)
        for k, l in lev2.items(): level[k] = l; comp[k] = ncomp
        ncomp += 1
    # classify nodes
    viol = []; interior = collections.Counter(); iface = collections.Counter()
    node_cls = np.full(m, -3, np.int64)        # -2 border, -1 isolated, >= 0: level (interior) or 2*l+1 code below
    for v in range(m):
        if isb[v]: node_cls[v] = -2; continue
        ks = inc.get(v, [])
        if not ks: node_cls[v] = -1; continue
        ls = sorted({(int(comp[k]), int(level[k])) for k in ks})
        if len(ls) == 1: interior[ls[0]] += 1
        elif len(ls) == 2 and ls[0][0] == ls[1][0] and ls[1][1] == ls[0][1] + 1: iface[ls[0]] += 1
        else: viol.append(v)
    nlev = int(level.max()) + 1 if nE else 0
    isz = np.array(list(interior.values()) or [0]); fsz = np.array(list(iface.values()) or [0])
    # cost model (flops): dense interiors n^3/3 + interior-interface trsm/syrk, interface chain blocks r^3, border
    cost = sum(n ** 3 / 3.0 for n in isz) + sum(n * n * 2 * fsz.max() for n in isz) + len(fsz) * (2 * fsz.max()) ** 3 + border.size ** 3
    return dict(m=m, hyperedges=nE, components=ncomp, levels=nlev, border=int(border.size), border_thr=float(thr),
                violations=len(viol), interiors=int(len(interior)), interior_max=int(isz.max()), interior_median=float(np.median(isz)),
                interior_total=int(isz.sum()), interfaces=int(len(iface)), iface_max=int(fsz.max()), iface_median=float(np.median(fsz)),
                iface_total=int(fsz.sum()), flops_condensed=float(cost), flops_dense=m ** 3 / 3.0, seconds=time.time() - t0)


for path in sys.argv[1:]:
    t = time.time(); P = dc.read_problem(path); tr = time.time() - t
    r = detect(P)
    print(f"{os.path.basename(path)}: read {tr:.1f}s; " + ", ".join(f"{k}={v:.3g}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()), flush=True)

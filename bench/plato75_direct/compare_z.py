#!/usr/bin/env python3
"""Relative difference of two dual slacks of the same problem (the -x / -z / native-Z format, read by the checker's
fail-closed reader): ||Za - Zb||_F / max(1, ||Zb||_F) over all blocks (LP blocks as vectors). Used to test the native
Z's symmetry map: the native Z of a symmetry-reduced solve against that of the solve without the reduction (-nosym),
next to the same difference of the reconstructed slacks (C - A'y) as the baseline.
usage: compare_z.py PROBLEM ZA ZB"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import numpy as np
import dimacs_check as dc

P = dc.read_problem(sys.argv[1])
A = dc.read_brisk_blocks(sys.argv[2], P.blocks)
B = dc.read_brisk_blocks(sys.argv[3], P.blocks)
d2 = sum(float(np.sum((a - b) ** 2)) for a, b in zip(A, B))
nb = math.sqrt(sum(float(np.sum(b * b)) for b in B))
print(f"{math.sqrt(d2) / max(1.0, nb):.3e}")

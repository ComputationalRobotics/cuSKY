#!/usr/bin/env python3
"""Scoring rules of the cuSKY vs cuLoRADS benchmark (bench/plato75), in one place, independently testable
(test_scoring.py).

Shifted geometric mean (the PLATO pages' measure):  SGM_s(t) = exp( (1/N) sum_i log(t_i + s) ) - s,  s = 10 s.
PLATO's sparse-SDP page (9 Nov 2026) ranks within a group ("1" is fastest) by SGM_10 ratios; reproducing its published
ratios from its own table (plato_rules_check.py) fixes the rules: shift 10; "f" (a DIMACS error > 1e-2, or a failure) and
"m" (memory) count as 10,800 s; "a" (a DIMACS error > 1e-4) counts its time (no penalty); CPU and GPU codes are ranked
separately. The page does not define "t" (time limit); here a time-out counts as a failure (10,800 s), and the
alternative 3,600 s (PLATO's GPU maxtime) is reported as a sensitivity.

Views:
  A  PLATO-style: each solver's default run; time = the solver's own reported time (PLATO lists those) and, as the
     primary, the measured end-to-end wall time; flags from the independently recomputed DIMACS errors (also from the
     solver-reported ones); f/m/t -> penalty, a -> time counted.
  B/C/D  accuracy-qualified at 1e-4 / 1e-6 / 1e-8: a run counts as solved only if it ended normally within the time limit
     and its independently recomputed max |DIMACS error| <= the threshold; otherwise it is unsolved and its time is the
     penalty (10,800 s). Solver status messages are not used."""
import math

SHIFT = 10.0
PENALTY = 10800.0          # PLATO: "f" and "m" counted as 10,800 s
PENALTY_ALT = 3600.0       # PLATO's GPU maxtime, the sensitivity for time-outs


def sgm(times, shift=SHIFT):
    """Shifted geometric mean; times must be finite and >= 0."""
    ts = list(times)
    if not ts: raise ValueError("sgm of an empty list")
    for t in ts:
        if not (t >= 0 and math.isfinite(t)): raise ValueError(f"invalid time {t!r}")
    return math.exp(math.fsum(math.log(t + shift) for t in ts) / len(ts)) - shift


def plato_flag(max_err, failed=False, timed_out=False, memory=False):
    """PLATO's per-result flag from the largest DIMACS error: '' (accurate), 'a' (> 1e-4), 'f' (> 1e-2 or failure),
    'm' (memory), 't' (time-out). max_err None = no solution to evaluate (failure)."""
    if memory: return "m"
    if timed_out: return "t"
    if failed or max_err is None or not math.isfinite(max_err): return "f"
    if max_err > 1e-2: return "f"
    if max_err > 1e-4: return "a"
    return ""


def plato_time(time_s, flag, timeout_penalty=PENALTY):
    """The time a PLATO-style SGM uses for one result."""
    if flag in ("f", "m"): return PENALTY
    if flag == "t": return timeout_penalty
    return time_s


def qualified(max_err, threshold, ended_normally):
    """Accuracy-qualified views: solved iff the run ended within the limit and max |DIMACS| <= threshold."""
    return bool(ended_normally and max_err is not None and math.isfinite(max_err) and max_err <= threshold)


def qualified_time(time_s, ok):
    return time_s if ok else PENALTY


def ratios(sgms):
    """{solver: sgm} -> {solver: sgm / min sgm} (PLATO's '1 is fastest')."""
    best = min(sgms.values())
    return {k: v / best for k, v in sgms.items()}


def performance_profile(times_by_solver, taus):
    """Dolan-More profile: for each solver, the fraction of instances whose time is within tau x the best solver's
    time (unsolved = inf). times_by_solver: {solver: [t_i or None]} over the same instances."""
    solvers = list(times_by_solver)
    n = len(next(iter(times_by_solver.values())))
    best = []
    for i in range(n):
        ts = [times_by_solver[s][i] for s in solvers if times_by_solver[s][i] is not None]
        best.append(min(ts) if ts else None)
    out = {}
    for s in solvers:
        r = [(times_by_solver[s][i] / best[i]) if (times_by_solver[s][i] is not None and best[i]) else math.inf for i in range(n)]
        out[s] = [sum(1 for x in r if x <= tau) / n for tau in taus]
    return out

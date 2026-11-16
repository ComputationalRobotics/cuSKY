#!/usr/bin/env python3
"""Stage 1: where BRISK's "other" time goes, from its own logs (no instrumentation).
BRISK's timers (schur, chol/solve, dense, step, setup, postsolve) belong to the solve that is returned; the time of
earlier solves (a matrix-free first attempt, an infeasible-start solve re-solved with the self-dual embedding) and of
the work after the last iteration (polishing, the augmented-system end phase, the double-double endgame) lands in
"other". Per instance: other, earlier solves (exact, from the Summary's "Solve k:" lines), the end phase after the
last printed iteration of the returned solve (estimate: the iteration rows carry the process clock), and the rest.
usage: other_breakdown.py <dir with <name>.log> <out.csv>"""
import csv, re, sys, pathlib

def num(x):
    try: return float(x)
    except: return float("nan")

rows = []
for log in sorted(pathlib.Path(sys.argv[1]).glob("*.log")):
    txt = log.read_text(errors="replace")
    m = re.search(r"^time: total ([\d.]+)s \(read ([\d.]+), presolve\+analysis ([\d.]+)\) \| schur ([\d.]+)\s+chol/solve ([\d.]+)\s+dense ([\d.]+)\s+step ([\d.]+)\s+postsolve ([\d.]+)\s+setup ([\d.]+)\s+other ([\d.]+)", txt, re.M)
    if not m:
        continue
    total, read, pre, schur, chol, dense, step, post, setup, other = map(float, m.groups())
    solves = re.findall(r"^  Solve(?: (\d+))?:\s+(.*?)\(([\d.]+) s, ended at ([\d.eE+-]+)\)(; returned)?", txt, re.M)
    earlier = sum(float(s[2]) for s in solves if not s[4]) if len(solves) > 1 else 0.0
    mt = re.search(r"^  Time:\s+[\d.]+ s \(presolve [\d.]+, solve and re-solves ([\d.]+)", txt, re.M)
    solve_total = float(mt.group(1)) if mt else total - pre
    final_t = solve_total - earlier          # the returned solve, its postsolve included
    methods = "; ".join(f"{s[1].strip()} {s[2]} s -> {s[3]}" for s in solves if not s[4]) if len(solves) > 1 else ""
    it_rows = re.findall(r"^\s*(\d+)\s+[-+]\d\.\d+e[-+]\d+\s+[-+]\d\.\d+e[-+]\d+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+([\d.]+)", txt, re.M)
    last_it_t = float(it_rows[-1][1]) if it_rows else float("nan")
    # the returned solve ends at read + presolve + earlier + final (the process clock); minus its postsolve
    end_phase = max(0.0, read + pre + earlier + final_t - post - last_it_t) if it_rows else float("nan")
    if end_phase == end_phase and end_phase > final_t: end_phase = float("nan")
    rest = other - earlier - (end_phase if end_phase == end_phase else 0.0)
    rows.append(dict(name=log.stem, total=total, read=read, presolve=pre, schur=schur, chol=chol, dense=dense, step=step,
                     postsolve=post, setup=setup, other=other, n_solves=len(solves), earlier_solves=round(earlier, 2),
                     end_phase_est=round(end_phase, 2) if end_phase == end_phase else "", rest=round(rest, 2),
                     earlier_detail=methods, final_solve=final_t))
rows.sort(key=lambda r: -r["other"])
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f"{'instance':14s} {'total':>8s} {'other':>7s} {'earlier':>8s} {'endphase':>8s} {'rest':>7s}  earlier solves")
for r in rows[:25]:
    print(f"{r['name']:14s} {r['total']:8.1f} {r['other']:7.1f} {r['earlier_solves']:8.1f} {str(r['end_phase_est']):>8s} {r['rest']:7.1f}  {r['earlier_detail'][:70]}")
tot = sum(r["other"] for r in rows); te = sum(r["earlier_solves"] for r in rows)
tp = sum(r["end_phase_est"] for r in rows if r["end_phase_est"] != "")
print(f"all {len(rows)} logs: other {tot:.1f} s = earlier solves {te:.1f} s + end phase (est.) {tp:.1f} s + rest {tot - te - tp:.1f} s")

#!/usr/bin/env python3
"""Aggregates stack samples (tools/stack_sample.sh): for the main thread (the lowest thread id), the share of samples
by innermost BRISK function (frames outside libopenblas/libgomp/libc), and by the chain of the three BRISK frames
above it. Worker threads are counted by their innermost BRISK frame too (time on the threads).
usage: stack_agg.py <stacks file> [top]"""
import re, sys, collections
path = sys.argv[1]; top = int(sys.argv[2]) if len(sys.argv) > 2 else 25
samples = open(path, errors="replace").read().split("=== sample")[1:]
FR = re.compile(r"^#\d+\s+(?:0x[0-9a-f]+ in )?([A-Za-z_][\w.]*)\s*\(")
EXT = ("gomp", "GOMP", "omp_", "pthread", "clone", "start_thread", "__", "syscall", "nanosleep", "sched_yield", "futex", "poll")
def brisk_frames(lines):
    out = []
    for ln in lines:
        m = FR.match(ln.strip())
        if not m: continue
        f = m.group(1)
        out.append(f)
    return out
inner_main = collections.Counter(); chain_main = collections.Counter(); inner_workers = collections.Counter()
n = 0
for s in samples:
    threads = re.split(r"^Thread ", s, flags=re.M)[1:]
    if not threads: continue
    n += 1
    def tid(t):
        m = re.match(r"(\d+)", t); return int(m.group(1)) if m else 0
    threads.sort(key=tid)
    for k, t in enumerate(threads):
        fr = brisk_frames(t.split("\n")[1:])
        own = [f for f in fr if not f.startswith(EXT) and not f.startswith(("dgemm", "dsyrk", "dtrsm", "dpotrf", "dsymm", "dtrmm", "dsytrd", "dsyev", "dgemv", "dsymv", "dtrsv", "ddot", "daxpy", "dcopy", "dscal", "sgemm", "strsm", "spotrf"))]
        blas = [f for f in fr[:3] if f.startswith(("dgemm", "dsyrk", "dtrsm", "dpotrf", "dsymm", "dtrmm", "dsytrd", "dsyev", "dgemv", "dsymv", "dtrsv", "sgemm", "strsm"))]
        key = (own[0] if own else (fr[0] if fr else "?")) + (" [" + blas[0] + "]" if blas else "")
        if k == len(threads) - 1 or k == 0 and False: pass
        if t.lstrip().startswith("1 "):
            inner_main[key] += 1
            chain_main[" < ".join(own[:4]) or key] += 1
        else:
            inner_workers[key] += 1
print(f"{n} samples")
print("main thread, innermost BRISK frame (share of samples):")
for k, c in inner_main.most_common(top): print(f"  {100.0 * c / max(1, n):5.1f}%  {k}")
print("main thread, chains:")
for k, c in chain_main.most_common(top): print(f"  {100.0 * c / max(1, n):5.1f}%  {k}")
tw = sum(inner_workers.values())
print("worker threads, innermost frame (share of worker samples):")
for k, c in inner_workers.most_common(15): print(f"  {100.0 * c / max(1, tw):5.1f}%  {k}")

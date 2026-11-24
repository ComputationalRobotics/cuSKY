#!/usr/bin/env python3
"""Compare two results of tools/dimacs_check.py field by field (the checker regression of the Direct-IPM experiment):
every number and string must be equal, apart from the timings (keys starting with "seconds") and the solution/problem
paths. Prints "identical" or the differing fields; exit status 0 when identical.
usage: compare_check_json.py OLD.json NEW.json"""
import json, sys

SKIP_PREFIX = ("seconds",)
SKIP = {"problem", "solution", "log"}


def walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k.startswith(SKIP_PREFIX) or k in SKIP: continue
            if k not in a or k not in b: out.append(f"{path}.{k}: only in {'new' if k in b else 'old'}"); continue
            walk(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(f"{path}: length {len(a)} vs {len(b)}"); return
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: {a!r} vs {b!r}")


def main():
    old, new = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
    out = []
    walk(old, new, "", out)
    print("identical" if not out else f"{len(out)} difference(s): " + "; ".join(out[:8]))
    return 0 if not out else 1


if __name__ == "__main__":
    sys.exit(main())

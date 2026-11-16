#!/usr/bin/env python3
"""Prints the structure of cuLoRADS .out.mat files (keys, types, shapes; cell elements), to fix the checker's reader.
usage: inspect_outmat.py FILE.out.mat ..."""
import sys
import numpy as np


def show_h5(f, name, obj, ind="  "):
    import h5py
    if isinstance(obj, h5py.Dataset):
        cls = obj.attrs.get("MATLAB_class", b"").decode() if "MATLAB_class" in obj.attrs else ""
        print(f"{ind}{name}: dataset shape {obj.shape} dtype {obj.dtype} class {cls}")
        if obj.dtype == object or obj.dtype.kind == "O" or cls == "cell":
            refs = obj[()]
            for k, r in enumerate(refs.ravel()[:50]):
                d = f[r]
                print(f"{ind}  [{k}] shape {d.shape} dtype {d.dtype} class {d.attrs.get('MATLAB_class', b'').decode()}"
                      + (f" min {np.min(d[()]):.3e} max {np.max(d[()]):.3e}" if d.dtype.kind == 'f' and d.size else ""))
        elif obj.dtype.kind == 'f' and obj.size:
            v = obj[()]; print(f"{ind}  min {np.min(v):.6e} max {np.max(v):.6e} first {np.ravel(v)[:4]}")
    else:
        print(f"{ind}{name}: group {list(obj.keys())[:20]}")


for path in sys.argv[1:]:
    head = open(path, "rb").read(128)
    print(f"== {path}\n  header: {head[:116].decode('latin1').strip()}")
    if head.startswith(b"MATLAB 7.3"):
        import h5py
        with h5py.File(path, "r") as f:
            for k in f.keys():
                if k == "#refs#": continue
                show_h5(f, k, f[k])
    else:
        import scipy.io as sio
        for name, shape, cls in sio.whosmat(path): print(f"  whosmat: {name} {shape} {cls}")
        d = sio.loadmat(path, squeeze_me=False)
        for k, v in d.items():
            if k.startswith("__"): continue
            print(f"  {k}: {type(v).__name__} shape {getattr(v, 'shape', None)} dtype {getattr(v, 'dtype', None)}")
            if isinstance(v, np.ndarray) and v.dtype == object:
                for j, e in enumerate(v.ravel()[:50]):
                    e = np.asarray(e)
                    print(f"    [{j}] shape {e.shape} dtype {e.dtype}" + (f" min {e.min():.3e} max {e.max():.3e}" if e.dtype.kind == 'f' and e.size else ""))
            elif isinstance(v, np.ndarray) and v.dtype.kind == 'f' and v.size:
                print(f"    min {v.min():.6e} max {v.max():.6e} first {v.ravel()[:4]}")

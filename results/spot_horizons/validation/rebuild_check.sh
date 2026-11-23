#!/bin/bash
set -u
E=$HOME/spot-env/bin/python; O=$HOME/cuSKY/results/spot_horizons/validation/rebuild
cd $HOME/spot-src/SPOT
$E -I $HOME/SPOT_TrajOpt_SeDuMi/tools/export_sedumi.py --spot-root $HOME/spot-src/SPOT --out $O --only PushBox --inst 1 --ts MF 2>&1 | tail -3
$E -I - <<'PY'
import scipy.io as sio, numpy as np, os
a = sio.loadmat(os.path.expanduser("~/cuSKY/results/spot_horizons/validation/rebuild/PushBox/PushBox_inst01_CS-MF_TS-MF.mat"))
b = sio.loadmat(os.path.expanduser("~/SPOT_TrajOpt_SeDuMi/PushBox/PushBox_inst01_CS-MF_TS-MF.mat"))
for k in ("A", "b", "c"):
    x, y = a[k], b[k]
    x = x.toarray() if hasattr(x, "toarray") else x; y = y.toarray() if hasattr(y, "toarray") else y
    print(k, x.shape, "identical" if x.shape == y.shape and np.array_equal(x, y) else "DIFFERENT")
for f in a["K"].dtype.names: print("K." + f, "identical" if np.array_equal(a["K"][f][0, 0], b["K"][f][0, 0]) else "DIFFERENT")
PY

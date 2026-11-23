#!/usr/bin/env python3
"""The SDPs of the MIST paper's experiments, generated with SPOT (2026-11-23).

  PushT     SPOT Python-examples/pushT_Python.py as shipped, N in {5, 10, 20, 50, 80}
  PushBox   SPOT Python-examples/pushBox_Python.py as shipped, N in {20, 50, 100, 200, 300}
  3D pendulum  Elshani's Ridged_Body_SDP/pendulum_SO3_Python.py as shipped (N = 20), target rotation about x in
            {0, 45, 90, 135, 180} degrees (thesis Table 6.2)
As shipped means the examples' own settings: SOS relaxation, kappa = 2, CS = MD (minimum-degree chordal extension),
TS = NON, ts_mom = NON, ts_eq = NON, their initial states, the objective unscaled (clean_all scale_obj=False). The
only change is one substitution (N, or the target angle), checked to occur exactly once.

Each example's main() runs with CSTSS_pybind intercepted: SPOT's converter (CSTSS_Python_pybind.my_function) is called
with the settings the example passes (input_info), the SOS data (MOSEK form) are converted to SeDuMi (A, b, c, K) by
the dataset tool's to_sedumi (~/SPOT_TrajOpt_SeDuMi/tools/export_sedumi.py: c = -[prob_c; 0], so the SOS bound is
-c'x), and main() is stopped before MOSEK. Written per problem: <out>/<family>/<tag>.mat and <tag>.aux.pkl (cliques,
TS info, monomial tables: what SPOT's extraction needs). The examples write their ./data ./logs ... under <out>/_work,
and their printed output goes to <out>/_work/<tag>/example_stdout.log.
usage: generate.py --out DIR [--only PushT PushBox Pendulum3D] [--probe]"""
import argparse, datetime, hashlib, json, os, pickle, subprocess, sys, time

import numpy as np
import scipy.io as sio

SPOT = os.path.expanduser("~/spot-src/SPOT")
ELS = os.path.expanduser("~/spot-src/elshani")
sys.path.insert(0, SPOT); sys.path.insert(0, os.path.join(SPOT, "SPOT", "PYTHON", "build"))
sys.path.insert(0, os.path.expanduser("~/SPOT_TrajOpt_SeDuMi/tools"))
import export_sedumi as ex  # noqa: E402  (to_sedumi, cell)

FAMILIES = {
    "PushT": dict(file=os.path.join(SPOT, "Python-examples", "pushT_Python.py"), values=[5, 10, 20, 50, 80],
                  old="    N = 30\n", new="    N = {v}\n", tag="PushT_N{v:03d}"),
    "PushBox": dict(file=os.path.join(SPOT, "Python-examples", "pushBox_Python.py"), values=[20, 50, 100, 200, 300],
                    old="    N = 30; params['N'] = N\n", new="    N = {v}; params['N'] = N\n", tag="PushBox_N{v:03d}"),
    "Pendulum3D": dict(file=os.path.join(ELS, "Ridged_Body_SDP", "pendulum_SO3_Python.py"), values=[0, 45, 90, 135, 180],
                       old="    target_angle_deg = 180.0; params['target_angle_deg'] = target_angle_deg\n",
                       new="    target_angle_deg = {v}.0; params['target_angle_deg'] = target_angle_deg\n", tag="Pendulum3D_N020_target{v:03d}"),
}


class _Captured(Exception):
    pass


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def rev(path):
    try: return subprocess.check_output(["git", "-C", path, "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception: return "?"


def patched(cfg, v):
    src = open(cfg["file"]).read()
    n = src.count(cfg["old"])
    if n != 1: raise RuntimeError(f"{cfg['file']}: expected exactly one {cfg['old']!r}, found {n}")
    return src.replace(cfg["old"], cfg["new"].format(v=v))


def capture_run(code, path, workdir, cs_override=None):
    """exec the patched example and run main() up to SPOT's converter; returns what the converter produced."""
    import CSTSS_Python_pybind
    cap = {}

    def capture(poly_data, d, n, input_info):
        t0 = time.time()
        settings = (input_info["relax_mode"], cs_override or input_info["cs_mode"], input_info["ts_mode"], input_info["ts_mom_mode"], input_info["ts_eq_mode"])
        cs_info, ts_info, moment_info, sos_info = CSTSS_Python_pybind.my_function(
            d, n, poly_data["coeff_f"], poly_data["supp_rpt_f"], poly_data["coeff_g"], poly_data["supp_rpt_g"],
            poly_data["coeff_h"], poly_data["supp_rpt_h"], poly_data["dj_g"], poly_data["dj_h"], *settings, input_info["cliques"], [])
        aux = dict(cliques=cs_info.cI, clique_size=ts_info.tI_size, ts_info=ts_info.tI, mon_rpt=cs_info.mon,
                   mon_rpt_g=cs_info.mon_g, mon_rpt_h=cs_info.mon_h)
        cap.update(conv_time=time.time() - t0, kappa=d, n_var=n, n_ineq=len(poly_data["coeff_g"]), n_eq=len(poly_data["coeff_h"]),
                   settings=dict(zip(("relax_mode", "cs_mode", "ts_mode", "ts_mom_mode", "ts_eq_mode"), settings)),
                   sos_info=sos_info, ts_info=ts_info, aux=aux, params={k: v for k, v in input_info.items() if not callable(v) and k != "aux_info"})
        raise _Captured

    ns = {"__name__": "spot_horizons_problem", "__file__": path}
    cwd = os.getcwd(); os.makedirs(workdir, exist_ok=True); os.chdir(workdir)
    try:
        exec(compile(code, path, "exec"), ns)
        ns["CSTSS_pybind"] = capture
        # the example's printed output is kept (not discarded): <workdir>/example_stdout.log
        logf = open(os.path.join(workdir, "example_stdout.log"), "w"); old = sys.stdout; sys.stdout = logf
        try: ns["main"]()
        except _Captured: pass
        finally: sys.stdout = old; logf.close()
    finally:
        os.chdir(cwd)
    if not cap: raise RuntimeError("the converter call was not reached")
    return cap


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--only", nargs="*"); ap.add_argument("--probe", action="store_true"); ap.add_argument("--cs", default=None, help="override the CS mode (e.g. SELF: the examples' own stage-window cliques)"); ap.add_argument("--values", nargs="*", type=int, default=None)
    a = ap.parse_args(); out = os.path.abspath(a.out); manifest = []
    for fam, cfg in FAMILIES.items():
        if a.only and fam not in a.only: continue
        for v in (a.values or cfg["values"]):
            tag = cfg["tag"].format(v=v); t0 = time.time()
            cap = capture_run(patched(cfg, v), cfg["file"], os.path.join(out, "_work", tag), a.cs)
            s = np.asarray(cap["ts_info"].tI_size, dtype=np.int64).ravel()
            A, b, c, K, n_dup = ex.to_sedumi(cap["sos_info"], s)
            row = dict(file=f"{fam}/{tag}.mat", family=fam, tag=tag, value=v, m=int(A.shape[0]), n_x=int(A.shape[1]), nnz_A=int(A.nnz),
                       K_f=int(K["f"]), n_psd=int(s.size), max_psd=int(s.max()), sum_psd_sq=int(np.sum(s * s)), pop_vars=cap["n_var"],
                       pop_ineq=cap["n_ineq"], pop_eq=cap["n_eq"], kappa=cap["kappa"], settings=cap["settings"], bara_duplicates=int(n_dup),
                       conv_time_s=cap["conv_time"], total_time_s=time.time() - t0, example=cfg["file"], example_sha256=sha(cfg["file"]),
                       substitution=cfg["new"].format(v=v).strip())
            print(f"{tag:32s} m={row['m']:8d} n={row['n_x']:10d} nnz={row['nnz_A']:10d} f={row['K_f']:7d} #psd={row['n_psd']:6d} "
                  f"max={row['max_psd']:4d} {cap['settings']} ({row['total_time_s']:.1f}s)", flush=True)
            manifest.append(row)
            if a.probe: continue
            os.makedirs(os.path.join(out, fam), exist_ok=True)
            info = dict(family=fam, tag=tag, value=float(v), kappa=float(cap["kappa"]), **{k: str(x) for k, x in cap["settings"].items()},
                        source=f"SPOT git {rev(SPOT)}" + (f", Elshani git {rev(ELS)}" if fam == "Pendulum3D" else "") + f", {os.path.basename(cfg['file'])} with '{row['substitution']}'",
                        objective_note="SeDuMi primal min c'x, c = -[prob_c; 0]: SPOT's SOS bound (MOSEK's maximized objective) = -c'x",
                        generated=datetime.datetime.now().isoformat(timespec="seconds"))
            sio.savemat(os.path.join(out, fam, tag + ".mat"), {"A": A, "b": b, "c": c, "K": K, "info": info}, do_compression=True, oned_as="column")
            with open(os.path.join(out, fam, tag + ".aux.pkl"), "wb") as f:
                pickle.dump(dict(aux=cap["aux"], params=cap["params"], n_var=cap["n_var"], kappa=cap["kappa"], settings=cap["settings"]), f)
    if not a.probe:
        prev = []
        mp = os.path.join(out, "manifest.json")
        if os.path.exists(mp): prev = [r for r in json.load(open(mp)) if r["tag"] not in {x["tag"] for x in manifest}]
        json.dump(prev + manifest, open(mp, "w"), indent=1)


if __name__ == "__main__":
    main()

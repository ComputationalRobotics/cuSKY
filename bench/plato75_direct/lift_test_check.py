#!/usr/bin/env python3
"""Assertions on one run of the PSD-lifted native-Z tests (bench/plato75_direct/test_psd_lift.sbatch, 2026-11-18): reads
the independent check (tools/dimacs_check.py --native-z, JSON) and, for directions that must be annihilated, the exported
Z itself. Prints "OK ..." or "FAIL ..." (the failed assertions first, then the measured values) and exits 0 / 1.
Assertions (--need, comma-separated; the default set applies to every converged facial-reduction test):
  valid      the native (PSD-lifted) Z is available and the check read it;
  psd        lambda_min(Z) >= -10 x its eigenvalue rounding bound (the checker's psd_pass);
  selfcheck  the solver's own checks of the lift, when a semidefinite block was lifted (an LP selection or a removed
             block has none): max|T' Z_o T - Z~| / max|Z~| <= tol and, where BRISK's postsolve of the returned X was
             compared, max|T X~ T' - X_o| / max|X_o| <= tol;
  basis      the checker's independent basis check (when the postsolve's problem is the problem as read): lift identity,
             the formula T G^-1 Z~ G^-1 T', Z_o zero off range(T) all <= tol, the identity blocks and the LP selections
             exact, and the orientation T X~cap T' = X <= tol when X is the captured point's own;
             tol = max(1e-12, 64 n eps), n the largest lifted order, eps = 2^-52: the rounding of length-n sums (the first
             run used a flat 1e-12, which G40_mb, n = 2000, exceeded at 1.6e-12 on the orientation: rounding, not a wrong T,
             which gives O(1) differences);
  comp       for an unpolished returned X of the captured point: <X, Z_o> (problem as read) = <X~cap, Z~> (reduced
             files) within 1e-10 of sum |X o Z_o|;
  zerodirs   (--zero-dirs) max|Z_b v| / (max|Z_b| ||v||_1) <= 1e-12 for the directions the face excludes;
plus --min-err3 (a clearly nonzero dual equality residual), --min-onface (a nonzero residual ON the face: the iterate's own,
not only the part off the face that the reduced problem leaves open), --non-orthonormal (a lifted block with max|T'T - I| >= 0.5),
--maps (substrings the metadata's maps must contain, |-separated), --polished (the returned X must be a polish)."""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.expanduser("~"), "cuSKY", "tools"))
import dimacs_check as dc   # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("check_json"); ap.add_argument("--problem"); ap.add_argument("--zn")
    ap.add_argument("--zero-dirs", help='JSON {"block": [[v...], ...]} (1-based blocks of the problem as read)')
    ap.add_argument("--need", default="valid,psd,selfcheck,basis,comp")
    ap.add_argument("--min-err3", type=float); ap.add_argument("--non-orthonormal", action="store_true")
    ap.add_argument("--maps"); ap.add_argument("--polished", action="store_true")
    ap.add_argument("--min-onface", type=float, help="the basis check's residual on the face (the reduced problem's own) must be at least this")
    a = ap.parse_args()
    need = set(x for x in a.need.split(",") if x)
    r = json.load(open(a.check_json)); nz = r.get("native_z") or {}; m = nz.get("metadata") or {}
    bad, info = [], []
    if "valid" in need and nz.get("valid") is not True: bad.append(f"native Z not valid: {nz.get('reason')}")
    if nz.get("valid"):
        info.append(f"lmin(Z) {nz['lmin_Z']:.2e} (rounding {nz['eig_rounding_Z']:.1e}), err3 {nz.get('dimacs_node3', nz['dimacs'])[2]:.2e}, max native {nz.get('max_abs_dimacs_node3', nz['max_abs_dimacs']):.2e}"
                    f" vs reconstructed {r.get('max_abs_dimacs_node3', r.get('max_abs_dimacs', float('nan'))):.2e}, ||Rd||_F {nz['Rd_fro']:.2e}")
        if "psd" in need and nz.get("psd_pass") is not True: bad.append(f"PSD fails: lmin {nz['lmin_Z']:.3e} < -10 x {nz['eig_rounding_Z']:.1e}")
        if a.min_err3 is not None and not nz.get("dimacs_node3", nz["dimacs"])[2] >= a.min_err3: bad.append(f"err3 {nz.get('dimacs_node3', nz['dimacs'])[2]:.2e} < {a.min_err3:.0e}")
    lifted = "PSD-preserving lift" in (m.get("maps") or "")
    lc = m.get("lift_counts") or {}; sdp_lifted = (lc.get("factor", 0) + lc.get("congruence", 0)) > 0
    nmax = max([int(b.get("n_orig", 0)) for b in m.get("lift_blocks", []) if b.get("type") == "sdp"] + [1])
    tol = max(1e-12, 64 * nmax * 2.0 ** -52)
    info.append(f"lifted {lifted}, x_native {m.get('x_native')}, x_polished {m.get('x_polished')}, source {(m.get('source') or {}).get('point')}")
    if "selfcheck" in need and lifted:
        li, orr = m.get("lift_identity_residual"), m.get("orientation_residual")
        info.append(f"self-check lift {li}, orientation {orr} (tol {tol:.1e}; counts {lc})")
        if sdp_lifted:
            if li is None or not li <= tol: bad.append(f"solver lift identity {li}")
            if orr is not None and not orr <= tol: bad.append(f"solver orientation {orr}")
        elif li is not None: bad.append("a lift identity residual without a lifted semidefinite block")
    bc = nz.get("basis_check") or {}
    if "basis" in need and lifted:
        if bc.get("applicable"):
            if not bc.get("valid"): bad.append(f"basis check invalid: {bc.get('reason')}")
            else:
                w = bc["worst"]; info.append("basis check " + ", ".join(f"{k} {v:.1e}" for k, v in w.items()))
                for k, tk in (("lift_identity", tol), ("formula", tol), ("off_face", tol), ("identity_blocks", 0.0), ("lp_selection", 1e-15)):
                    if not w[k] <= tk: bad.append(f"basis {k} {w[k]:.2e} > {tk:.1e}")
                if m.get("x_native") and not m.get("x_polished") and not w["orientation"] <= tol: bad.append(f"basis orientation {w['orientation']:.2e} > {tol:.1e}")
                rs = bc.get("residual_split_lifted_blocks")
                if rs: info.append(f"Rd on the face {rs['Rd_on_face_fro']:.2e}, off it {rs['Rd_off_face_fro']:.2e}, ||T'RdT|| {rs['Rd_TtRdT_fro']:.2e}")
                if a.min_onface is not None and not (rs and rs["Rd_on_face_fro"] >= a.min_onface): bad.append(f"the residual on the face is below {a.min_onface:.0e}")
        elif a.min_onface is not None: bad.append("--min-onface: the basis check does not apply")
        else: info.append("basis check not applicable (" + str(bc.get("reason", "no lift"))[:60] + ")")
    rc = nz.get("reduced_check") or {}
    if "comp" in need and nz.get("valid"):
        cc = rc.get("comp_captured_reduced")
        info.append(f"<X,Z> returned/original {nz['XZ']:.6e}, captured/reduced {cc if cc is None else format(cc, '.6e')}")
        if m.get("x_native") and not m.get("x_polished"):
            if cc is None or not abs(nz["XZ"] - cc) <= 1e-10 * max(nz["XZ_abs_sum"], 1e-300): bad.append(f"complementarity not kept: {nz['XZ']!r} vs {cc!r}")
    if a.polished and not m.get("x_polished"): bad.append("the returned X is not a polish (expected one)")
    if a.polished and m.get("x_z_same_iterate") is not False: bad.append("x_z_same_iterate should be false for a polished X")
    if a.non_orthonormal and not any(b.get("max_abs_TtT_minus_I", 0) >= 0.5 for b in m.get("lift_blocks", [])): bad.append("no non-orthonormal lifted block")
    if a.maps:
        for sub in a.maps.split("|"):
            if sub not in (m.get("maps") or ""): bad.append(f"maps lack {sub!r}")
    if a.zero_dirs and nz.get("valid"):
        P = dc.read_problem(a.problem); Z = dc.read_brisk_blocks(a.zn, P.blocks)
        for bk, vs in json.loads(a.zero_dirs).items():
            B = Z[int(bk) - 1]; s = float(np.max(np.abs(B))) if B.size else 0.0
            for v in vs:
                v = np.asarray(v, float); q = float(np.max(np.abs(B @ v))) / (max(s, 1e-300) * np.sum(np.abs(v)))
                info.append(f"|Z_{bk} v|/(|Z||v|) {q:.1e}")
                if not q <= 1e-12: bad.append(f"block {bk}: Z v = {q:.2e} (not annihilated)")
    print(("FAIL " + "; ".join(bad) + " | " if bad else "OK ") + "; ".join(info))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

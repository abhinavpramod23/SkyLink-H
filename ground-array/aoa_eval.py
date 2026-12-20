"""SkyLink-H Step 2f: direction-finding accuracy of the 2x2 array, uncalibrated vs calibrated.

Run (numpy + scipy):
  python aoa_eval.py                                    # truth = calibration = openEMS manifold (array_manifold.npz)
  python aoa_eval.py --truth hfss_out/array --cal array_manifold.npz   # cross-solver test: HFSS "is the world",
                                                        # openEMS is the calibration table (or the other way round)
  python aoa_eval.py --phase-err 2                      # add 2 deg rms per-element phase error (cables, build spread)
Estimator: phase interferometer on baselines 1-2 / 3-4 (x) and 1-3 / 2-4 (y); the 2*pi ambiguity of the
1-lambda baseline is resolved with a +/-5 deg trajectory prior. Calibration = subtract the phase error the
calibration manifold predicts at the current estimate, 3 iterations. Noise from spec.json (per-burst SNR).
"""
import os, sys, glob, re, json
import numpy as np
from scipy.interpolate import RegularGridInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
spec = json.load(open(os.path.join(HERE, "spec.json")))
LAM = spec["lambda0_mm"]
D = spec["aoa_array"]["spacing_mm"]
K = 2 * np.pi / LAM
FOV = spec["flight"]["max_off_boresight_deg"]
SNR = 10 ** (spec["rf_link"]["SNR_dB"] / 10)
NS = spec["rf_link"]["samples_per_burst"]
PRIOR = 5.0                                         # deg, 3-sigma trajectory prior used for unwrapping

def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

def load(src):
    """Return theta_deg, phi_deg, F[4, ntheta, nphi] (complex RHCP field, array-centre phase reference)."""
    if src.endswith(".npz"):
        z = np.load(src)
        return z["theta_deg"], z["phi_deg"], z["F"]
    # HFSS CSV exports from hfss_build.py: E_P1.csv ... E_P4.csv, columns per Phi
    Fs = []
    for p in range(1, 5):
        f = glob.glob(os.path.join(src, f"E_P{p}*.csv"))[0]
        hdr = open(f).readline().strip().split(",")
        data = np.loadtxt(f, delimiter=",", skiprows=1)
        th = data[:, 0]
        cols = {}
        for j, h in enumerate(hdr[1:], start=1):
            mph = re.search(r"Phi='(-?[\d.]+)deg'", h)
            kind = "re" if h.strip('"').startswith("re(rERHCP)") else "im" if h.strip('"').startswith("im(rERHCP)") else None
            if mph and kind:
                cols.setdefault(float(mph.group(1)), {})[kind] = data[:, j]
        ph = np.array(sorted(cols))
        Fs.append(np.array([cols[x]["re"] + 1j * cols[x]["im"] for x in ph]).T)
    return th, ph, np.array(Fs)

def phase_diffs(F):
    dx = np.angle(F[1] * np.conj(F[0]) + F[3] * np.conj(F[2]))
    dy = np.angle(F[2] * np.conj(F[0]) + F[3] * np.conj(F[1]))
    return dx, dy

wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi

def make_cal(th, ph, F):
    T, P = np.meshgrid(np.radians(th), np.radians(ph), indexing="ij")
    u, v = np.sin(T) * np.cos(P), np.sin(T) * np.sin(P)
    dx, dy = phase_diffs(F)
    ex, ey = wrap(dx - K * D * u), wrap(dy - K * D * v)
    # interpolate the phase error on a regular (u, v) grid, which is smooth across theta = 0
    from scipy.interpolate import griddata
    ug = np.linspace(-0.85, 0.85, 69)
    pts = np.column_stack([u.ravel(), v.ravel()])
    gx = griddata(pts, ex.ravel(), (ug[:, None], ug[None, :]), method="linear")
    gy = griddata(pts, ey.ravel(), (ug[:, None], ug[None, :]), method="linear")
    ix = RegularGridInterpolator((ug, ug), np.nan_to_num(gx), bounds_error=False, fill_value=0.0)
    iy = RegularGridInterpolator((ug, ug), np.nan_to_num(gy), bounds_error=False, fill_value=0.0)
    return lambda uu, vv: (ix(np.column_stack([uu, vv])), iy(np.column_stack([uu, vv])))

def estimate(dx, dy, u_true, v_true, cal=None, iters=3):
    # unwrap with the prior: pick the 2*pi branch closest to the prior direction (prior centred on truth
    # plus a random offset inside +/- PRIOR/3 sigma)
    rng = np.random.default_rng(1)
    up = u_true + np.sin(np.radians(PRIOR / 3)) * rng.standard_normal(u_true.shape)
    vp = v_true + np.sin(np.radians(PRIOR / 3)) * rng.standard_normal(v_true.shape)
    def solve(cx, cy):
        nx = np.round((K * D * up - (dx - cx)) / (2 * np.pi))
        ny = np.round((K * D * vp - (dy - cy)) / (2 * np.pi))
        return (dx - cx + 2 * np.pi * nx) / (K * D), (dy - cy + 2 * np.pi * ny) / (K * D)
    u, v = solve(0, 0)
    if cal is not None:
        for _ in range(iters):
            cx, cy = cal(u, v)
            u, v = solve(cx, cy)
    return u, v

def ang_err(u, v, ut, vt):
    w, wt = np.sqrt(np.clip(1 - u**2 - v**2, 0, 1)), np.sqrt(np.clip(1 - ut**2 - vt**2, 0, 1))
    return np.degrees(np.arccos(np.clip(u * ut + v * vt + w * wt, -1, 1)))

if __name__ == "__main__":
    truth_src = arg("--truth", os.path.join(HERE, "array_manifold.npz"))
    cal_src = arg("--cal", truth_src)
    perr = float(arg("--phase-err", 0.0))
    th, ph, Ft = load(truth_src)
    thc, phc, Fc = load(cal_src)
    cal = make_cal(thc, phc, Fc)
    T, P = np.meshgrid(np.radians(th), np.radians(ph), indexing="ij")
    m = np.degrees(T) <= FOV
    ut, vt = (np.sin(T) * np.cos(P))[m], (np.sin(T) * np.sin(P))[m]
    rng = np.random.default_rng(7)
    res = {}
    for label, use_cal in (("uncalibrated", None), ("calibrated", cal)):
        errs = []
        for trial in range(20):
            F = Ft[:, m].copy()
            sig = np.sqrt(np.mean(np.abs(F) ** 2) / SNR / NS)          # noise after integrating one burst
            F = F + sig * (rng.standard_normal(F.shape) + 1j * rng.standard_normal(F.shape)) / np.sqrt(2)
            if perr > 0:
                F = F * np.exp(1j * np.radians(perr) * rng.standard_normal((4, 1)))
            dx, dy = phase_diffs(F)
            u, v = estimate(dx, dy, ut, vt, use_cal)
            errs.append(ang_err(u, v, ut, vt))
        e = np.concatenate(errs)
        res[label] = dict(rms_deg=float(np.sqrt(np.mean(e**2))), p95_deg=float(np.percentile(e, 95)),
                          max_deg=float(e.max()))
    req = spec["aoa_requirement"]["sigma_theta_req_deg"]
    print(f"truth: {os.path.relpath(truth_src, HERE)}   calibration: {os.path.relpath(cal_src, HERE)}"
          f"   extra per-element phase error: {perr} deg rms   FOV: +/-{FOV:.0f} deg")
    for k, r in res.items():
        ok = "meets" if r["rms_deg"] <= req else "MISSES"
        print(f"  {k:12s}: rms {r['rms_deg']:.3f} deg, 95% {r['p95_deg']:.3f} deg, max {r['max_deg']:.3f} deg"
              f"  -> {ok} the {req:.2f} deg rms requirement")
    json.dump(dict(truth=truth_src, cal=cal_src, phase_err_deg=perr, requirement_deg=req, **res),
              open(os.path.join(HERE, "results_aoa_eval.json"), "w"), indent=1)

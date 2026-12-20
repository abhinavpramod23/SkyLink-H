"""SkyLink-H Step 2d: the ground 2x2 AoA array in openEMS -> embedded element patterns and AoA error.

Run (openEMS venv):  python openems_array.py          # 4 runs, one per excited element (~2-4 min each)
                     python openems_array.py --post   # re-analyse saved runs only
Reads spec.json (spacing d) and patch_tuned.json (element). Writes:
  array_manifold.npz  : complex RHCP far field of each embedded element on a (theta, phi) grid,
                        phase-referenced to the array centre -> the AoA calibration table
  results_openems_array.json : S-matrix at f0, embedded gain, uncalibrated AoA bias over the FOV
Element numbering (top view, +z up):   3 (-x,+y)   4 (+x,+y)
                                       1 (-x,-y)   2 (+x,-y)
All four elements are identical and identically oriented (feed on each element's +x side).
"""
import os, sys, json, tempfile
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0, EPS0

HERE = os.path.dirname(os.path.abspath(__file__))
spec = json.load(open(os.path.join(HERE, "spec.json")))
pt = json.load(open(os.path.join(HERE, "patch_tuned.json")))
F0 = spec["f0_Hz"]
D = spec["aoa_array"]["spacing_mm"]
L, A, XF, H, ER, TAND = pt["L_mm"], pt["corner_cut_mm"], pt["feed_from_centre_mm"], pt["h_mm"], pt["er"], pt["tand"]
EDGE = 50.0                                                     # board edge beyond the element centres' span
G = D + 2 * EDGE                                                # square ground / substrate size
POS = [(-D / 2, -D / 2), (D / 2, -D / 2), (-D / 2, D / 2), (D / 2, D / 2)]
SIM_ROOT = os.path.join(tempfile.gettempdir(), "skylink_array")
TH = np.arange(0, 62, 2.0)
PH = np.arange(0, 360, 5.0)

def build(excite_idx):
    fc = 0.6e9
    FDTD = openEMS(NrTS=150000, EndCriteria=1e-4)
    FDTD.SetGaussExcite(F0, fc)
    FDTD.SetBoundaryCond(["PML_8"] * 6)
    CSX = ContinuousStructure(); FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid(); mesh.SetDeltaUnit(1e-3)
    res = C0 / (F0 + fc) / 1e-3 / 25
    pad = 0.3 * C0 / F0 * 1e3
    for d in "xy":
        mesh.AddLine(d, [-G / 2 - pad, G / 2 + pad, -G / 2, G / 2])
    mesh.AddLine("z", [-pad * 0.8, H + pad])
    mesh.AddLine("z", np.linspace(0, H, 5))
    kappa = 2 * np.pi * F0 * EPS0 * ER * TAND
    CSX.AddMaterial("FR4", epsilon=ER, kappa=kappa).AddBox([-G / 2, -G / 2, 0], [G / 2, G / 2, H], priority=0)
    CSX.AddMetal("gnd").AddBox([-G / 2, -G / 2, 0], [G / 2, G / 2, 0], priority=10)
    s = L / 2
    n = 2 * int(round(s / 1.0)); dx = 2 * s / n
    metal = CSX.AddMetal("patches")
    ports = []
    for i, (cx, cy) in enumerate(POS):
        pts = np.array([[-s, -s], [s - A, -s], [s, -s + A], [s, s], [-s + A, s], [-s, s - A]]).T
        pts = pts + np.array([[cx], [cy]])
        metal.AddPolygon(pts, "z", H, priority=10)
        lx = cx - s + dx * np.arange(-3, n + 4)
        ly = cy - s + dx * np.arange(-3, n + 4)
        mesh.AddLine("x", lx); mesh.AddLine("y", ly)
        xf = float(lx[np.argmin(abs(lx - (cx + XF)))])
        ports.append(FDTD.AddLumpedPort(i + 1, 50, [xf, cy, 0], [xf, cy, H], "z",
                                        1.0 if i == excite_idx else 0.0, priority=5))
    mesh.SmoothMeshLines("all", res, 1.4)
    nf2ff = FDTD.CreateNF2FFBox()
    return FDTD, ports, nf2ff

def circ_R(Et, Ep):
    return (Et + 1j * Ep) / np.sqrt(2)

def run_all(do_run=True):
    fields, S, gains = [], np.zeros((4, 4), complex), []
    for k in range(4):
        sim = os.path.join(SIM_ROOT, f"exc{k+1}")
        FDTD, ports, nf2ff = build(k)
        done = os.path.isdir(sim) and any(f.startswith("nf2ff") for f in os.listdir(sim))
        if do_run and not done:                                    # reuse finished runs
            os.makedirs(SIM_ROOT, exist_ok=True)
            FDTD.Run(sim, cleanup=True, verbose=0, numThreads=os.cpu_count())
        for j, pr in enumerate(ports):
            pr.CalcPort(sim, [F0])
        inc = ports[k].uf_inc[0]
        for j, pr in enumerate(ports):
            S[j, k] = pr.uf_ref[0] / inc
        p_acc = abs(0.5 * np.real(ports[k].uf_tot[0] * np.conj(ports[k].if_tot[0])))
        r = nf2ff.CalcNF2FF(sim, F0, TH, PH, center=[0, 0, H * 1e-3], verbose=0, read_cached=False)
        ER_ = circ_R(r.E_theta[0], r.E_phi[0])                     # (theta, phi), ref. at array centre
        fields.append(ER_)
        # embedded RHCP gain at boresight: 4*pi*U/P_acc, U = |E|^2 r^2 / (2 eta0)
        U0 = abs(ER_[0, 0]) ** 2 * r.r ** 2 / (2 * 376.73)
        gains.append(float(np.squeeze(10 * np.log10(4 * np.pi * U0 / p_acc))))
        print(f"element {k+1}: S{k+1}{k+1} {20*np.log10(abs(S[k,k])):.1f} dB, embedded RHCP gain {gains[-1]:.2f} dBi", flush=True)
    return np.array(fields), S, gains

def aoa_analysis(F, S, gains):
    lam = C0 / F0 * 1e3
    k = 2 * np.pi / lam
    T, P = np.meshgrid(np.radians(TH), np.radians(PH), indexing="ij")
    u, v = np.sin(T) * np.cos(P), np.sin(T) * np.sin(P)
    # measured phase differences (element 2 - 1 along x, element 3 - 1 along y), averaged over both rows/cols
    dphx = np.angle(F[1] * np.conj(F[0]) + F[3] * np.conj(F[2]))
    dphy = np.angle(F[2] * np.conj(F[0]) + F[3] * np.conj(F[1]))
    idx, idy = k * D * u, k * D * v                                # ideal phase differences
    wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
    ex, ey = wrap(dphx - idx), wrap(dphy - idy)                    # phase error vs ideal model
    # uncalibrated estimate: prior-resolved unwrap (prior = true direction +/- 5 deg is enough at d = 1 lambda)
    u_hat = (idx + ex) / (k * D); v_hat = (idy + ey) / (k * D)
    w = np.sqrt(np.clip(1 - u_hat**2 - v_hat**2, 0, 1))
    cosang = np.clip(u * u_hat + v * v_hat + np.cos(T) * w, -1, 1)
    err = np.degrees(np.arccos(cosang))
    fov = spec["flight"]["max_off_boresight_deg"]
    m = T <= np.radians(fov)
    amp_imb = 20 * np.log10(np.abs(F).max(0) / np.abs(F).min(0))
    res = dict(
        spacing_mm=D, board_mm=G, f0_MHz=F0 / 1e6,
        S_dB=(20 * np.log10(np.abs(S))).round(2).tolist(),
        isolation_worst_dB=float(-20 * np.log10(np.abs(S[~np.eye(4, dtype=bool)]).max())),
        embedded_gain_dBi=gains,
        fov_half_deg=fov,
        phase_err_rms_deg=float(np.degrees(np.sqrt(np.mean(np.concatenate([ex[m], ey[m]]) ** 2)))),
        phase_err_max_deg=float(np.degrees(np.abs(np.concatenate([ex[m], ey[m]])).max())),
        aoa_bias_uncal_rms_deg=float(np.sqrt(np.mean(err[m] ** 2))),
        aoa_bias_uncal_max_deg=float(err[m].max()),
        amp_imbalance_max_dB_in_fov=float(amp_imb[m].max()),
        sigma_theta_req_deg=spec["aoa_requirement"]["sigma_theta_req_deg"],
    )
    np.savez(os.path.join(HERE, "array_manifold.npz"), theta_deg=TH, phi_deg=PH, F=F, f0=F0, d_mm=D,
             positions_mm=np.array(POS))
    return res

if __name__ == "__main__":
    F, S, gains = run_all(do_run="--post" not in sys.argv)
    res = aoa_analysis(F, S, gains)
    json.dump(res, open(os.path.join(HERE, "results_openems_array.json"), "w"), indent=1)
    for kk, vv in res.items():
        print(f"{kk}: {vv}")

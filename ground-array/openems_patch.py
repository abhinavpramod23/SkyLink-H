"""SkyLink-H Step 2c: full-wave (FDTD) model of ONE RHCP truncated-corner patch in openEMS.
Used to tune the analytic start values and to cross-check HFSS.

Run (inside the openEMS venv):
    python openems_patch.py                       # uses patch_tuned.json if present, else patch_start.json
    python openems_patch.py L=43.6 a=5.6 xf=5.0   # override any of L, a, xf, gnd (mm)
    python openems_patch.py --pattern             # also cut patterns at f0
Prints S11, Zin and boresight axial ratio / RHCP gain across the Iridium band and writes
results_openems_patch.json.  Geometry convention (same as the HFSS script):
    ground at z=0, patch at z=h, feed probe on +x axis at (xf,0), corners cut at (+x,-y) and (-x,+y).
"""
import os, sys, json, tempfile
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0, EPS0

def load_params(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    src = "patch_tuned.json" if os.path.exists(os.path.join(here, "patch_tuned.json")) else "patch_start.json"
    p0 = json.load(open(os.path.join(here, src)))
    spec = json.load(open(os.path.join(here, "spec.json")))
    p = dict(L=p0["L_mm"], a=p0["corner_cut_mm"], xf=p0["feed_from_centre_mm"], gnd=100.0,
             h=p0["h_mm"], er=p0["er"], tand=p0["tand"], f0=spec["f0_Hz"], band=spec["band_Hz"])
    for arg in argv:
        if "=" in arg:
            k, v = arg.split("=")
            p[k] = v if k == "bc" else float(v)
    return p

def build_and_run(p, sim_dir, nf2ff_needed=True):
    f0, fc = p["f0"], 0.6e9
    h, L, a, xf, G = p["h"], p["L"], p["a"], p["xf"], p["gnd"]
    kappa = 2 * np.pi * p["f0"] * EPS0 * p["er"] * p["tand"]       # FR4 loss at f0
    FDTD = openEMS(NrTS=150000, EndCriteria=1e-4)   # high-Q patch: let the energy decay to -40 dB
    FDTD.SetGaussExcite(f0, fc)
    FDTD.SetBoundaryCond([p.get("bc", "PML_8")] * 6 if isinstance(p.get("bc", "PML_8"), str) else ["PML_8"] * 6)
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(1e-3)
    res = C0 / (f0 + fc) / 1e-3 / 25
    pad = 0.3 * C0 / f0 * 1e3                                       # >= lambda/4 to the PML
    mesh.AddLine("x", [-G / 2 - pad, G / 2 + pad])
    mesh.AddLine("y", [-G / 2 - pad, G / 2 + pad])
    mesh.AddLine("z", [-pad * 0.8, h + pad])

    s = L / 2
    # square with (+x,-y) and (-x,+y) corners truncated by legs a  ->  RHCP towards +z
    pts = np.array([[-s, -s], [s - a, -s], [s, -s + a], [s, s], [-s + a, s], [-s, s - a]]).T
    patch = CSX.AddMetal("patch")
    patch.AddPolygon(pts, "z", h, priority=10)
    # uniform 1 mm mesh over the patch so the corner cuts and the probe position are resolved
    # (no sub-mm lines: the smallest cell sets the time step and the run time)
    n = 2 * int(round(s / 1.0))                                     # even: a line sits at 0 for the probe
    dx = 2 * s / n                                                   # ~1 mm, lines land exactly on the edges
    lines = -s + dx * np.arange(-3, n + 4)
    for d in "xy":
        mesh.AddLine(d, lines)
    xf = float(lines[np.argmin(abs(lines - xf))])                    # probe snaps to the nearest line
    p["xf_eff"] = xf

    sub = CSX.AddMaterial("FR4", epsilon=p["er"], kappa=kappa)
    sub.AddBox([-G / 2, -G / 2, 0], [G / 2, G / 2, h], priority=0)
    mesh.AddLine("z", np.linspace(0, h, 5))
    mesh.AddLine("x", [-G / 2, G / 2]); mesh.AddLine("y", [-G / 2, G / 2])
    gnd = CSX.AddMetal("gnd")
    gnd.AddBox([-G / 2, -G / 2, 0], [G / 2, G / 2, 0], priority=10)

    port = FDTD.AddLumpedPort(1, 50, [xf, 0, 0], [xf, 0, h], "z", 1.0, priority=5, edges2grid="xy")
    mesh.SmoothMeshLines("all", res, 1.4)
    nf2ff = FDTD.CreateNF2FFBox()
    FDTD.Run(sim_dir, cleanup=True, verbose=0, numThreads=os.cpu_count())
    return port, nf2ff

def circ(Et, Ep):
    ER = (Et + 1j * Ep) / np.sqrt(2)      # IEEE RHCP, exp(+jwt) phasors, outgoing wave
    EL = (Et - 1j * Ep) / np.sqrt(2)
    ar = (np.abs(ER) + np.abs(EL)) / np.maximum(np.abs(np.abs(ER) - np.abs(EL)), 1e-30)
    return ER, EL, 20 * np.log10(ar)

def analyse(p, port, nf2ff, sim_dir, pattern=False):
    f = np.linspace(1.55e9, 1.70e9, 301)
    port.CalcPort(sim_dir, f)
    s11 = port.uf_ref / port.uf_inc
    zin = port.uf_tot / port.if_tot
    s11db = 20 * np.log10(np.abs(s11))
    fb = np.linspace(p["band"][0], p["band"][1], 5)
    fbb = np.concatenate([fb, [p["f0"]]])
    port.CalcPort(sim_dir, fbb)
    p_acc = np.abs(0.5 * np.real(port.uf_tot * np.conj(port.if_tot)))   # accepted power per freq
    th_s, ph_s = np.arange(0, 181, 5.0), np.arange(0, 360, 5.0)        # full sphere for Prad / gain
    out = dict(params={k: v for k, v in p.items() if k != "band"})
    ar_b, gR_b = [], []
    for i, fi in enumerate(fbb):
        r = nf2ff.CalcNF2FF(sim_dir, fi, th_s, ph_s, center=[0, 0, p["h"] * 1e-3], verbose=0, read_cached=False)
        Et, Ep = r.E_theta[0][0, 0], r.E_phi[0][0, 0]                  # theta = 0 (boresight)
        ER, EL, ar = circ(Et, Ep)
        Prad = r.Prad[0]
        Dmax_lin = r.Dmax[0]
        Umax = (np.abs(r.E_theta[0]) ** 2 + np.abs(r.E_phi[0]) ** 2).max()
        D0 = Dmax_lin * (abs(Et) ** 2 + abs(Ep) ** 2) / Umax         # directivity at boresight
        eff = Prad / p_acc[i]
        gR = 10 * np.log10(D0 * eff * abs(ER) ** 2 / (abs(Et) ** 2 + abs(Ep) ** 2))
        ar_b.append(float(ar)); gR_b.append(float(gR))
        if i == len(fbb) - 1:
            out.update(rad_eff=float(eff), D_dBi=float(10 * np.log10(D0)),
                       RHCP_minus_LHCP_dB=float(20 * np.log10(abs(ER) / abs(EL))))
    imin = int(np.argmin(s11db))
    inband = (f >= p["band"][0]) & (f <= p["band"][1])
    i0 = int(np.argmin(abs(f - p["f0"])))
    out.update(f_s11min_MHz=float(f[imin] / 1e6), s11min_dB=float(s11db[imin]),
               s11_worst_inband_dB=float(s11db[inband].max()),
               Zin_f0=[float(zin[i0].real), float(zin[i0].imag)],
               band_MHz=[float(x / 1e6) for x in fb], AR_band_dB=ar_b[:-1], AR_f0_dB=ar_b[-1],
               GainRHCP_band_dBi=gR_b[:-1], GainRHCP_f0_dBi=gR_b[-1])
    # AR-minimum frequency (fine search at boresight)
    ff = np.linspace(1.59e9, 1.65e9, 61)
    rr = nf2ff.CalcNF2FF(sim_dir, ff, [0.0], [0.0], center=[0, 0, p["h"] * 1e-3], verbose=0, read_cached=False)
    ars = [float(circ(rr.E_theta[i][0, 0], rr.E_phi[i][0, 0])[2]) for i in range(len(ff))]
    out["f_ARmin_MHz"] = float(ff[int(np.argmin(ars))] / 1e6)
    out["ARmin_dB"] = float(min(ars))
    out["AR3dB_bw_MHz"] = float((np.array(ars) < 3).sum() * 1.0)
    if pattern:
        th = np.arange(-90, 91, 2.0)
        rp = nf2ff.CalcNF2FF(sim_dir, p["f0"], th, [0.0, 90.0], center=[0, 0, p["h"] * 1e-3], verbose=0, read_cached=False)
        Et, Ep = rp.E_theta[0], rp.E_phi[0]
        ER, EL, ar = circ(Et, Ep)
        i0 = int(np.argmin(abs(th)))
        U0 = abs(Et[i0, 0]) ** 2 + abs(Ep[i0, 0]) ** 2                   # boresight, scaled by full-sphere D0
        gR = 10 * np.log10(10 ** (out["D_dBi"] / 10) * out["rad_eff"] * abs(ER) ** 2 / U0)
        out["pattern"] = dict(theta=th.tolist(), GainRHCP_phi0=gR[:, 0].tolist(), GainRHCP_phi90=gR[:, 1].tolist(),
                              AR_phi0=ar[:, 0].tolist(), AR_phi90=ar[:, 1].tolist())
    out["s11_curve"] = dict(f_MHz=(f / 1e6).tolist(), s11_dB=s11db.tolist())
    return out

if __name__ == "__main__":
    p = load_params(sys.argv[1:])
    sim_dir = os.path.join(tempfile.gettempdir(), f"skylink_patch_{p['L']:.2f}_{p['a']:.2f}_{p['xf']:.2f}")
    port, nf2ff = build_and_run(p, sim_dir)
    out = analyse(p, port, nf2ff, sim_dir, pattern="--pattern" in sys.argv)
    here = os.path.dirname(os.path.abspath(__file__))                # FDTD.Run changes the working dir
    json.dump(out, open(os.path.join(here, "results_openems_patch.json"), "w"), indent=1)
    print(f"L={p['L']:.2f} a={p['a']:.2f} xf={p['xf']:.2f} (on grid {p['xf_eff']:.2f}) gnd={p['gnd']:.0f} mm")
    print(f"  S11 min {out['s11min_dB']:.1f} dB at {out['f_s11min_MHz']:.1f} MHz; worst in band {out['s11_worst_inband_dB']:.1f} dB;"
          f" Zin(f0) {out['Zin_f0'][0]:.1f}{out['Zin_f0'][1]:+.1f}j")
    print(f"  AR min {out['ARmin_dB']:.2f} dB at {out['f_ARmin_MHz']:.1f} MHz; AR<3dB width ~{out['AR3dB_bw_MHz']:.0f} MHz;"
          f" AR in band {['%.1f' % x for x in out['AR_band_dB']]}")
    print(f"  RHCP gain f0 {out['GainRHCP_f0_dBi']:.2f} dBi, D {out['D_dBi']:.2f} dBi, eff {out['rad_eff']*100:.0f}%,"
          f" RHCP/LHCP {out['RHCP_minus_LHCP_dB']:.1f} dB")

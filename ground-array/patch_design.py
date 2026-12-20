"""SkyLink-H Step 2b: analytic starting design of the single-feed RHCP patch (truncated corners).
The SAME element is used twice: flat, as each element of the ground 2x2 AoA array, and wrapped
on the 98 mm airframe as the rocket's Iridium antenna (Step 3). Frequency comes from spec.json.

Run: python patch_design.py      (needs numpy, scipy; reads spec.json from link_spec.py)
Output: patch_start.json (start values). openems_patch.py then tunes them with a full-wave solver.
Method: transmission-line model for L (Balanis ch.14), Balanis G1/G12 for the edge resistance,
cavity-model Q (Jackson & Alexopoulos) for the corner cut: delta_S/S = 1/(2 Q0)  (Garg et al.).
"""
import json, math
import numpy as np
from scipy.integrate import quad
from scipy.special import j0

c, mu0, eps0 = 299_792_458.0, 4e-7 * math.pi, 8.854187817e-12
spec = json.load(open("spec.json"))
f0 = spec["f0_Hz"]
lam0 = c / f0
k0 = 2 * math.pi / lam0

ER, H, TAND = 4.4, 1.6e-3, 0.02      # FR4 (HFSS library "FR4_epoxy"); RO4003C: 3.55, 0.813e-3, 0.0027
SIGMA_CU, T_CU = 5.8e7, 35e-6
R_PIN, R_COAX_OUT = 0.635e-3, 2.05e-3   # SMA pin and PTFE dielectric radius (50 ohm)

def eeff(W):
    return (ER + 1) / 2 + (ER - 1) / 2 / math.sqrt(1 + 12 * H / W)

def dL(W):
    e = eeff(W)
    return 0.412 * H * ((e + 0.3) * (W / H + 0.264)) / ((e - 0.258) * (W / H + 0.8))

# Square patch: W = L, solve L = c/(2 f sqrt(eeff)) - 2 dL self-consistently
L = c / (2 * f0 * math.sqrt(ER))
for _ in range(50):
    L = c / (2 * f0 * math.sqrt(eeff(L))) - 2 * dL(L)
W = L

# Edge conductance and mutual conductance (Balanis 14-12, 14-18)
G1 = quad(lambda t: (math.sin(k0 * W / 2 * math.cos(t)) / math.cos(t))**2 * math.sin(t)**3
          if abs(math.cos(t)) > 1e-9 else (k0 * W / 2)**2, 0, math.pi)[0] / (120 * math.pi**2)
G12 = quad(lambda t: (math.sin(k0 * W / 2 * math.cos(t)) / math.cos(t))**2 * j0(k0 * L * math.sin(t))
           * math.sin(t)**3 if abs(math.cos(t)) > 1e-9 else (k0 * W / 2)**2 * j0(k0 * L), 0, math.pi)[0] / (120 * math.pi**2)
R_edge = 1 / (2 * (G1 + G12))
# Inset distance y0 from the radiating edge for 50 ohm: R = R_edge cos^2(pi y0 / L)
y0 = L / math.pi * math.acos(math.sqrt(50 / R_edge))
feed_from_centre = L / 2 - y0

# Q factors
n = math.sqrt(ER)
c1 = 1 - 1 / n**2 + 2 / (5 * n**4)
p = 1 - 0.16605 * (k0 * W)**2 / 20 + 0.02283 * (k0 * W)**4 / 560 - 0.009142 * (k0 * L)**2 / 10
Q_rad = 3 * ER / (16 * p * c1) * (lam0 / H) * (L / W)
Q_d = 1 / TAND
Q_c = H * math.sqrt(math.pi * f0 * mu0 * SIGMA_CU)
Q0 = 1 / (1 / Q_rad + 1 / Q_d + 1 / Q_c)
eff = (1 / Q_rad) / (1 / Q0)
bw_vswr2 = 1 / (math.sqrt(2) * Q0)               # fractional VSWR<2 bandwidth, linear pol
# Two truncated corners, each an isosceles right triangle with legs a: delta_S = a^2
a = L / math.sqrt(2 * Q0)
band_frac = (spec["band_Hz"][1] - spec["band_Hz"][0]) / f0

out = dict(f0_Hz=f0, er=ER, h_mm=H * 1e3, tand=TAND, L_mm=L * 1e3, W_mm=W * 1e3, eeff=eeff(W),
           R_edge_ohm=R_edge, feed_from_centre_mm=feed_from_centre * 1e3, corner_cut_mm=a * 1e3,
           Q_rad=Q_rad, Q_d=Q_d, Q_c=Q_c, Q0=Q0, rad_eff=eff, bw_vswr2_frac=bw_vswr2,
           pin_r_mm=R_PIN * 1e3, coax_r_mm=R_COAX_OUT * 1e3,
           note="RHCP (IEEE, radiating +z, feed on +x axis): truncate the (+x,-y) and (-x,+y) corners")
json.dump(out, open("patch_start.json", "w"), indent=2)

print(f"f0 {f0/1e6:.2f} MHz on FR4 er={ER}, h={H*1e3} mm, tan d={TAND}")
print(f"Square patch L = W = {L*1e3:.2f} mm   (eeff {eeff(W):.3f})")
print(f"Edge resistance {R_edge:.0f} ohm -> 50 ohm probe {feed_from_centre*1e3:.2f} mm from centre on the x axis")
print(f"Q_rad {Q_rad:.1f}, Q_d {Q_d:.0f}, Q_c {Q_c:.0f} -> Q0 {Q0:.1f}; radiation efficiency ~{eff*100:.0f} %")
print(f"Linear-pol VSWR<2 bandwidth ~{bw_vswr2*100:.2f} %  (Iridium needs {band_frac*100:.2f} %)")
print(f"Corner truncation: two corners, legs a = {a*1e3:.2f} mm each   (CP axial-ratio BW will be ~1/3 of the VSWR BW)")
print("RHCP: feed on +x axis, cut the (+x,-y) and (-x,+y) corners.  Wrote patch_start.json")

"""SkyLink-H step 1: starting dimensions from textbook formulas.
Run:  python dims.py   (needs only Python 3)
Every number here is a STARTING point to be tuned in HFSS / openEMS."""
import math
c = 299_792_458.0
f0 = 1621.25e6            # centre of Iridium band 1616-1626.5 MHz
lam0 = c / f0

# --- Airframe (edit to match your rocket) ---
D_body = 98e-3            # outer diameter, 98 mm airframe
n_fins = 4
t_fin = 3.2e-3            # G10 fin thickness

# --- Patch substrate (on the airframe) ---
er_p, h_p = 4.4, 1.6e-3   # FR4 / G10. Swap for Rogers RO4003C: 3.55, 0.813 mm

def patch(er, h, f):
    W = c / (2*f) * math.sqrt(2/(er+1))
    ee = (er+1)/2 + (er-1)/2 / math.sqrt(1+12*h/W)
    dL = 0.412*h*((ee+0.3)*(W/h+0.264))/((ee-0.258)*(W/h+0.8))
    L = c/(2*f*math.sqrt(ee)) - 2*dL
    return W, L, ee

W, L, ee = patch(er_p, h_p, f0)
Lsq = L                    # near-square patch for truncated-corner CP
Q = 1/(0.0167*1.6)         # rough FR4 patch Q estimate for corner cut (tune!)
cut = Lsq*math.sqrt(1/(2*Q)) # truncated-corner leg (rule of thumb, tune in HFSS)

R = D_body/2
circ = math.pi*D_body
bay_arc = circ/n_fins - t_fin
half_angle = math.degrees((Lsq/2)/R)
sag = R - math.sqrt(R**2-(Lsq/2)**2)

# --- Fin strip (parasitic) ---
# A strip inside a thin G10 fin mostly sees air; effective er ~1.4-2.0. Start at 1.6.
for ee_fin in (1.4, 1.6, 2.0):
    lam_f = lam0/math.sqrt(ee_fin)
    print(f"strip  ee={ee_fin:.1f}: resonant ~{0.47*lam_f*1e3:5.1f} mm, "
          f"reflector (+5%) ~{0.50*lam_f*1e3:5.1f} mm, director (-10%) ~{0.42*lam_f*1e3:5.1f} mm")
# Distance from patch centre to a fin root along the surface
d_fin = (circ/n_fins)/2

print(f"\nf0 = {f0/1e6:.2f} MHz, free-space wavelength = {lam0*1e3:.1f} mm")
print(f"Patch on er={er_p}, h={h_p*1e3:.2f} mm: W={W*1e3:.1f} mm, L={L*1e3:.1f} mm, eeff={ee:.2f}")
print(f"CP start: square {Lsq*1e3:.1f} x {Lsq*1e3:.1f} mm, truncate two opposite corners by ~{cut*1e3:.1f} mm")
print(f"Airframe: circumference {circ*1e3:.0f} mm, usable arc per fin bay {bay_arc*1e3:.0f} mm")
print(f"Patch wraps {2*half_angle:.0f} deg of the tube; curvature sag {sag*1e3:.1f} mm (not negligible -> model it curved)")
print(f"Patch centre to fin root: {d_fin*1e3:.0f} mm = {d_fin/lam0:.2f} wavelengths (good for parasitic coupling: 0.1-0.25)")
print("\nCheck: strip length must fit inside your fin's span or chord. Typical 98 mm fins: span 80-100 mm, root chord 120-180 mm.")

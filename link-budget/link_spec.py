"""SkyLink-H Step 2a: derive every antenna number from the project's own link calculations.

Run:   python link_spec.py                      (synthetic K-motor flight)
       python link_spec.py flight_attitude.csv  (your OpenRocket flight from Step 1)
Needs: numpy.  Writes spec.json, which ALL later scripts (HFSS, openEMS, AoA) read,
so a change here flows through the whole project.

Chain of reasoning (each block below is one link of the chain):
  1. Flight geometry seen from the ground station  -> field of view the AoA array must cover
  2. Field of view                                  -> element spacing d (no phase ambiguity)
  3. Rocket Iridium burst -> ground array link     -> SNR per burst -> noise-limited AoA error
  4. Modulating-retroreflector (MRR) optical link   -> acquisition beam width
  5. Acquisition-time target + beam width           -> required AoA accuracy -> phase-error budget
  6. Iridium regulatory/modem limits                -> rocket antenna spec (gain cap, VSWR)
All inputs are in the INPUTS block. Values marked (ASSUMED) are design choices to log and revisit.
"""
import sys, json, math
import numpy as np

c = 299_792_458.0
# ----------------------------------------------------------------- INPUTS
F_LO, F_HI = 1616.0e6, 1626.5e6        # Iridium L-band (uplink = downlink, TDD)
F0 = 0.5 * (F_LO + F_HI)               # 1621.25 MHz design centre
LAM = c / F0

GS_EAST, GS_NORTH = 2000.0, 0.0        # ground station position from pad, m (ASSUMED, crosswind side)
WIND_DRIFT_DIR = 0.0                   # synthetic flight drifts toward north (deg from north) (ASSUMED)
MIN_ALT_TRACK = 300.0                  # optical tracking starts once rocket is 300 m up (clear of pad haze)

# Iridium modem (Iridium 9603 developer guide v2.2)
P_TX_DBM = 10 * math.log10(1.6e3)      # 1.6 W average during a transmit slot = 32.0 dBm
BURST_S, FRAME_S = 8.28e-3, 90e-3      # TDMA burst / frame
SYM_RATE = 25e3                        # DE-QPSK symbol rate, 41.67 kHz channel
G_ROCKET_TO_GS_DBI = -10.0             # conformal patch seen from the ground, worst case (ASSUMED, HFSS later)
POL_LOSS_DB = 3.0                      # RHCP off-axis axial-ratio mismatch allowance (ASSUMED)
NF_DB, L_CABLE_DB = 2.0, 1.0           # ground LNA noise figure, cable loss
G_ELEM_DBI_GUESS = 2.2                 # FR4 patch RHCP gain from openEMS (2026-12-07); update with HFSS

# Optical MRR link (ground interrogator -> retro on rocket -> ground receiver)
LAM_O = 1550e-9
P_INT_W = 1.0                          # interrogator laser CW power (ASSUMED; check eye-safety, class 4)
D_MRR = 0.012                          # MRR clear aperture, m (ASSUMED)
ETA_MRR = 10 ** (-6 / 10)              # MQW double-pass loss + modulation efficiency (ASSUMED)
D_RX = 0.15                            # ground receive telescope, m (ASSUMED, 6-inch amateur scope)
ETA_RX = 0.5                           # receive optics + filter
T_ATM = 0.85                           # one-way clear-air transmission over a few km (ASSUMED)
SCINT_MARGIN_DB = 6.0                  # scintillation fade allowance
P_DET_ACQ_DBM = -70.0                  # quad-cell detection threshold in ~1 kHz bandwidth (ASSUMED)
P_DET_DATA_DBM = -45.0                 # InGaAs APD sensitivity at 10 Mb/s OOK, BER 1e-6 (ASSUMED)
DWELL_S = 2e-3                         # fast-steering-mirror step + detect per spiral cell (ASSUMED)
T_ACQ_TARGET_S = 0.50                  # re-acquisition time target with RF assistance (DESIGN GOAL)
FOU_NO_AID_DEG = 5.0                   # 3-sigma pointing uncertainty from predicted trajectory only (ASSUMED,
                                       # replace with an OpenRocket wind Monte Carlo)
SBD_LATENCY_S = 10.0                   # mean Iridium SBD delivery latency (ASSUMED, measure/literature)
CERTUS_LATENCY_S = 1.4                 # Iridium Certus 95th percentile (SITA tests, FAA ISPACG FIT33 2025)
D_CAP_LAMBDA = 1.0                     # largest spacing allowed (board size -> HFSS student mesh cap)
MP_PHASE_DEG = 2.0                     # ground-multipath phase error allowance (ASSUMED)

# ------------------------------------------------------- 1. flight geometry
def synthetic_flight():
    t = np.arange(0, 22.0, 0.05)
    tb = 2.5                                         # burn time, K-class
    a = 90.0                                         # boost accel m/s^2 (~9 g)
    v = np.where(t < tb, a * t, a * tb - 9.81 * (t - tb))
    v = np.clip(v, 0, None)
    h = np.where(t < tb, 0.5 * a * t**2, 0.5 * a * tb**2 + a * tb * (t - tb) - 0.5 * 9.81 * (t - tb)**2)
    h = np.maximum.accumulate(np.clip(h, 0, None))
    zen = np.radians(5.0 + 0.4 * t)                  # rod angle + weathercock/gravity turn
    horiz = np.cumsum(v * np.sin(zen)) * 0.05
    az = math.radians(WIND_DRIFT_DIR)
    return t, h, horiz * math.sin(az), horiz * math.cos(az), v

def flight_from_csv(path):
    d = np.loadtxt(path, delimiter=",", skiprows=1)
    t, h, v, elev, az = d[:, 0], d[:, 1], d[:, 2], np.radians(d[:, 3]), np.radians(d[:, 4])
    dt = np.gradient(t)
    vh = v * np.cos(elev)                       # elev_deg = body-axis angle above the horizon
    e = np.cumsum(vh * np.sin(az) * dt)
    n = np.cumsum(vh * np.cos(az) * dt)
    up_to_apogee = np.arange(len(t)) <= np.argmax(h)
    return t[up_to_apogee], h[up_to_apogee], e[up_to_apogee], n[up_to_apogee], v[up_to_apogee]

src = sys.argv[1] if len(sys.argv) > 1 else None
t, h, e, n, v = flight_from_csv(src) if src else synthetic_flight()
m = h >= MIN_ALT_TRACK
r = np.column_stack([e[m] - GS_EAST, n[m] - GS_NORTH, h[m]])     # GS -> rocket, ENU
rng = np.linalg.norm(r, axis=1)
u = r / rng[:, None]
el = np.degrees(np.arcsin(u[:, 2]))
bore = u.mean(axis=0); bore /= np.linalg.norm(bore)              # array boresight = mean direction
off = np.degrees(np.arccos(np.clip(u @ bore, -1, 1)))
# array frame: x' horizontal (perp. to boresight), y' "up" in boresight plane
xa = np.cross([0, 0, 1], bore); xa /= np.linalg.norm(xa)
ya = np.cross(bore, xa)
ux, uy = u @ xa, u @ ya                                          # direction cosines on the array axes
ang_rate = np.degrees(np.linalg.norm(np.diff(u, axis=0), axis=1) / np.diff(t[m]))
R_MAX = rng.max() * 1.25                                         # 25 % range margin for dispersion

# ----------------------------------------------------- 2. element spacing
# Without any prior, |k d u| < pi over the FOV needs d < lambda/(2 u_max) (about lambda/2 here).
# But we DO have a prior: the predicted trajectory (+/- FOU_NO_AID_DEG) and the last GPS fix sent over
# Iridium. A prior that narrow resolves the 2*pi phase ambiguity of a much longer baseline, so the
# spacing is set by accuracy and board size instead. Accuracy scales as 1/d.
u_max = max(np.abs(ux).max(), np.abs(uy).max()) * 1.2            # 20 % FOV margin
d_unamb = LAM / (2 * u_max)                                      # no-prior limit
du_prior = math.sin(math.radians(FOU_NO_AID_DEG))                # 3-sigma prior in direction cosine
d_prior = LAM / (2 * 1.5 * du_prior)                             # ambiguity spacing >= 3x prior width
d = min(d_prior, D_CAP_LAMBDA * LAM)
d = math.floor(d * 1e3) / 1e3
fov_half_deg = math.degrees(math.asin(min(1.0, LAM / (2 * d))))

# ------------------------------------------- 3. RF link + noise-limited AoA
fspl = 20 * math.log10(4 * math.pi * R_MAX / LAM)
B = 41.667e3
noise_dbm = -174 + 10 * math.log10(B) + NF_DB
pr_dbm = P_TX_DBM + G_ROCKET_TO_GS_DBI - fspl + G_ELEM_DBI_GUESS - POL_LOSS_DB - L_CABLE_DB
snr_db = pr_dbm - noise_dbm
N = int(BURST_S * SYM_RATE)                                      # samples per burst (1 sample/symbol)
k = 2 * math.pi / LAM
cos_worst = math.sqrt(max(1e-6, 1 - u_max**2))
sig_phi_noise = 1 / math.sqrt(2 * N * 10 ** (snr_db / 10))       # rad, phase-difference CRB-like
sig_th_noise = math.degrees(sig_phi_noise / (k * d * cos_worst))

# ------------------------------------------------ 4. MRR optical link
def mrr_rx_dbm(theta_int, R):
    theta_ret = 2.44 * LAM_O / D_MRR                              # diffraction-limited return (full angle)
    p = (P_INT_W * T_ATM**2 * (D_MRR / (theta_int * R))**2 * ETA_MRR
         * (D_RX / (theta_ret * R))**2 * ETA_RX)
    return 10 * math.log10(p * 1e3) - SCINT_MARGIN_DB

def widest_beam(p_req_dbm, R):
    lo, hi = 1e-6, 0.2
    for _ in range(100):                                         # bisection on divergence
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if mrr_rx_dbm(mid, R) >= p_req_dbm else (lo, mid)
    return lo

th_acq = widest_beam(P_DET_ACQ_DBM, R_MAX)                       # rad, full angle
th_data = widest_beam(P_DET_DATA_DBM, R_MAX)

def t_acq(fou_full_rad):
    cells = max(1, math.ceil(1.21 * (fou_full_rad / th_acq) ** 2))   # hex-spiral covering
    return cells * DWELL_S, cells

t_no_aid, cells_no_aid = t_acq(math.radians(2 * FOU_NO_AID_DEG))

# --------------------------- 5. required AoA accuracy and phase-error budget
cells_allowed = max(1, int(T_ACQ_TARGET_S / DWELL_S))
fou_full_req = th_acq * math.sqrt(cells_allowed / 1.21)          # full cone the spiral can clear in time
sig_th_req = math.degrees(fou_full_req / 2 / 3)                  # 3-sigma half-cone
sig_phi_total = math.radians(sig_th_req) * k * d * cos_worst     # allowed rms phase-difference error
sig_phi_cal = math.sqrt(max(0.0, sig_phi_total**2 - sig_phi_noise**2 - math.radians(MP_PHASE_DEG)**2))
t_aid, cells_aid = t_acq(2 * 3 * math.radians(math.hypot(sig_th_req, 0)))

# --------------------------------------------- 6. Iridium-side constraints
VSWR_MAX = 1.5
s11_rocket = 20 * math.log10((VSWR_MAX - 1) / (VSWR_MAX + 1))
doppler_rocket = v.max() / LAM

# ------------------------------------------------------------- latency hint
pkt_bits = 340 * 8
t_opt = pkt_bits / 10e6
crossover_ploss = SBD_LATENCY_S / max(t_no_aid, 1e-9)
be = lambda lat, ta: min(1.0, lat / max(ta, 1e-9))

spec = {
    "f0_Hz": F0, "band_Hz": [F_LO, F_HI], "lambda0_mm": LAM * 1e3,
    "flight": {"source": src or "synthetic", "R_max_design_m": R_MAX, "elev_deg": [float(el.min()), float(el.max())],
               "boresight_enu": bore.tolist(), "boresight_elev_deg": float(math.degrees(math.asin(bore[2]))),
               "max_off_boresight_deg": float(off.max()), "max_angular_rate_dps": float(ang_rate.max())},
    "aoa_array": {"layout": "2x2 square", "spacing_mm": d * 1e3, "spacing_lambda": d / LAM,
                  "unambiguous_half_fov_deg_no_prior": fov_half_deg, "u_max": u_max,
                  "d_no_prior_mm": d_unamb * 1e3, "d_prior_limit_mm": d_prior * 1e3,
                  "S11_max_dB": -10.0, "isolation_min_dB": 15.0, "AR_max_dB_over_fov": 3.0,
                  "polarisation": "RHCP", "elem_gain_min_dBi": G_ELEM_DBI_GUESS},
    "rf_link": {"P_tx_dBm": P_TX_DBM, "FSPL_dB": fspl, "Pr_dBm": pr_dbm, "noise_dBm": noise_dbm,
                "SNR_dB": snr_db, "samples_per_burst": N, "aoa_update_Hz": 1 / FRAME_S,
                "sigma_theta_noise_deg": sig_th_noise},
    "optical": {"theta_acq_mrad": th_acq * 1e3, "theta_data_mrad": th_data * 1e3,
                "t_acq_no_aid_s": t_no_aid, "cells_no_aid": cells_no_aid,
                "t_acq_with_aid_s": t_aid, "cells_with_aid": cells_aid},
    "aoa_requirement": {"sigma_theta_req_deg": sig_th_req, "sigma_phi_total_deg": math.degrees(sig_phi_total),
                        "sigma_phi_cal_allowed_deg": math.degrees(sig_phi_cal)},
    "rocket_antenna": {"max_gain_dBi": 3.0, "VSWR_max": VSWR_MAX, "S11_max_dB": s11_rocket,
                       "polarisation": "RHCP", "doppler_from_rocket_Hz": doppler_rocket},
    "latency_hint": {"sbd_latency_s": SBD_LATENCY_S, "optical_tx_time_340B_s": t_opt,
                     "optical_worth_it_if_Ploss_below": crossover_ploss},
}
json.dump(spec, open("spec.json", "w"), indent=2)

p = print
p(f"=== SkyLink-H Step 2a link-derived spec  (flight: {spec['flight']['source']}) ===")
p(f"f0 {F0/1e6:.2f} MHz, lambda {LAM*1e3:.1f} mm")
p(f"[1] Ground station sees rocket at elev {el.min():.0f}-{el.max():.0f} deg, design range {R_MAX/1e3:.2f} km")
p(f"    Tilt array boresight to elev {spec['flight']['boresight_elev_deg']:.0f} deg; max off-boresight {off.max():.1f} deg;"
  f" max angular rate {ang_rate.max():.1f} deg/s")
p(f"[2] Element spacing d = {d*1e3:.0f} mm = {d/LAM:.2f} lambda. No-prior limit would be {d_unamb*1e3:.0f} mm;"
  f" the trajectory prior allows up to {d_prior*1e3:.0f} mm; capped at {D_CAP_LAMBDA:.1f} lambda for board size/mesh")
p(f"    Without a prior this d is unambiguous only within +/-{fov_half_deg:.0f} deg; the trajectory prior resolves the rest")
p(f"[3] Iridium burst at the array: Pr {pr_dbm:.1f} dBm, noise {noise_dbm:.1f} dBm, SNR {snr_db:.0f} dB,"
  f" {N} samples/burst -> noise AoA error {sig_th_noise:.3f} deg rms, update {1/FRAME_S:.1f} Hz")
p(f"[4] MRR link at {R_MAX/1e3:.1f} km: acquisition beam {th_acq*1e3:.2f} mrad, data beam {th_data*1e3:.2f} mrad")
p(f"    Spiral acquisition WITHOUT RF aid (+/-{FOU_NO_AID_DEG} deg): {cells_no_aid} cells -> {t_no_aid:.1f} s")
p(f"[5] To re-acquire in {T_ACQ_TARGET_S*1e3:.0f} ms the AoA must be good to {sig_th_req:.3f} deg rms per axis")
p(f"    -> total phase-difference budget {math.degrees(sig_phi_total):.2f} deg rms;"
  f" left for calibration/mutual coupling: {math.degrees(sig_phi_cal):.2f} deg rms")
p(f"    With RF aid: {cells_aid} cells -> {t_aid*1e3:.0f} ms  (speed-up x{t_no_aid/max(t_aid,1e-9):.0f})")
p(f"[6] Rocket antenna: RHCP, gain <= 3 dBi (Iridium 9603 limit), VSWR <= 1.5 -> S11 <= {s11_rocket:.1f} dB"
  f" over {F_LO/1e6:.0f}-{F_HI/1e6:.1f} MHz; rocket Doppler up to {doppler_rocket/1e3:.2f} kHz")
p(f"Latency hint: 340 B takes {t_opt*1e3:.2f} ms on optics. Sending on optics stays faster than RF while")
p(f"  P(optical loss) x re-acquisition time < RF latency. Break-even P(loss):")
p(f"    vs SBD ({SBD_LATENCY_S:.0f} s):     unaided {be(SBD_LATENCY_S,t_no_aid):.2f}   RF-aided {be(SBD_LATENCY_S,t_aid):.2f}")
p(f"    vs Certus ({CERTUS_LATENCY_S} s): unaided {be(CERTUS_LATENCY_S,t_no_aid):.2f}   RF-aided {be(CERTUS_LATENCY_S,t_aid):.2f}")
p("  -> the RF-aided acquisition time changes WHICH link the latency-aware scheduler picks.")
p("Wrote spec.json")

"""Plot the OpenRocket baseline flight and the wind study.
Run from the repo root:  python rocket/scripts/plot_flight.py
Needs numpy and matplotlib. Writes PNGs into rocket/figures/."""
import glob, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "figures")
GS = (2000.0, 0.0)  # ground station 2 km east of the pad


def load(path):
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    hdr = [l for l in lines if l.startswith("# Time")][0].lstrip("# ").strip().split(",")
    events = {}
    for l in lines:
        if "Event" in l and "occurred at t=" in l:
            name = l.split("Event")[1].split("occurred")[0].strip()
            events[name] = float(l.split("t=")[1].split()[0])
    d = np.genfromtxt(path, delimiter=",", comments="#")
    col = lambda n: d[:, [i for i, h in enumerate(hdr) if h.startswith(n)][0]]
    return col, events


def flight_profile():
    col, ev = load(os.path.join(ROOT, "flights", "K695R_wind4.csv"))
    t = col("Time")
    asc = t <= ev["APOGEE"] + 3
    fig, ax = plt.subplots(3, 1, figsize=(8, 8), sharex=True)
    ax[0].plot(t[asc], col("Altitude (m)")[asc], color="#1f5fa8")
    ax[0].set_ylabel("Altitude (m)")
    ax[1].plot(t[asc], col("Total velocity")[asc], color="#c2552b")
    ax[1].set_ylabel("Speed (m/s)")
    a_snd = np.nanmean(col("Speed of sound")[asc])
    m = ax[1].twinx()
    lo, hi = ax[1].get_ylim()
    m.set_ylim(lo / a_snd, hi / a_snd)
    m.set_ylabel("Mach (approx.)")
    ax[2].plot(t[asc], np.abs(col("Roll rate")[asc]), color="#2b8a3e")
    ax[2].set_ylabel("Roll rate (deg/s)")
    ax[2].set_xlabel("Time (s)")
    for a in ax:
        a.grid(alpha=0.3)
        for name in ("BURNOUT", "APOGEE"):
            a.axvline(ev[name], color="0.5", lw=0.8, ls="--")
    ax[0].text(ev["BURNOUT"] + 0.2, 100, "burnout", color="0.4", fontsize=8)
    ax[0].text(ev["APOGEE"] - 2.2, 100, "apogee", color="0.4", fontsize=8)
    fig.suptitle("Baseline flight: K695R, 4 m/s wind, 5 deg rail", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "flight_profile.png"), dpi=130)


def wind_tracks():
    fig, ax = plt.subplots(figsize=(9, 5.6))
    files = [os.path.join(ROOT, "flights", "K695R_wind4.csv")] + sorted(
        glob.glob(os.path.join(ROOT, "wind_study", "K695R_w*.csv")))
    for f in files:
        col, ev = load(f)
        t = col("Time")
        asc = t <= ev["APOGEE"]
        label = os.path.basename(f).replace("K695R_", "").replace(".csv", "")
        label = {"wind4": "4 m/s, 90 deg (baseline)", "w2": "2 m/s, 90 deg", "w6": "6 m/s, 90 deg",
                 "w8": "8 m/s, 90 deg", "w6d0": "6 m/s, 0 deg", "w6d60": "6 m/s, 60 deg",
                 "w6d120": "6 m/s, 120 deg", "w6d180": "6 m/s, 180 deg"}.get(label, label)
        line, = ax.plot(col("Position East")[asc], col("Position North")[asc], lw=1.6, label=label)
        ax.plot(col("Position East")[~asc], col("Position North")[~asc], lw=0.8, ls=":", color=line.get_color())
    ax.plot(0, 0, "k^", ms=9, label="pad")
    ax.plot(*GS, "ks", ms=8, label="ground station")
    ax.set_xlabel("East of pad (m)")
    ax.set_ylabel("North of pad (m)")
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper right", title="wind speed, direction", title_fontsize=8)
    ax.set_title("Ground tracks: solid = ascent, dotted = descent under chute", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "wind_tracks.png"), dpi=130)


if __name__ == "__main__":
    flight_profile()
    wind_tracks()
    print("Wrote flight_profile.png and wind_tracks.png")

"""SkyLink-H step 1b: turn an OpenRocket CSV export into the attitude timeline
the antenna and link-budget code will use.
Run:  python parse_openrocket.py flight.csv      (needs numpy)
Writes flight_attitude.csv with: t, altitude, speed, elev_deg, azimuth_deg, roll_deg.
NOTE: OpenRocket's "Vertical orientation (zenith)" is the body axis angle ABOVE THE HORIZON
(85 deg on a 5 deg launch rod), so it is written here as elev_deg (90 = straight up)."""
import sys, csv, re
import numpy as np

WANT = {  # our name : words that must appear in the OpenRocket column header
    "t": ["time"], "alt": ["altitude"], "v": ["total velocity"],
    "zen": ["vertical orientation"], "az": ["lateral orientation"], "roll_rate": ["roll rate"],
}

def load(path):
    header, rows = None, []
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s.startswith("#"):
                cells = [c.strip() for c in s.lstrip("#").split(",")]
                if len(cells) > 3 and "time" in cells[0].lower():
                    header = cells          # the column-name comment line
                continue                    # event lines like '# Event APOGEE ...'
            rows.append([float(x) if x.strip() not in ("", "NaN") else np.nan
                         for x in next(csv.reader([s]))])
    if header is None:
        sys.exit("No header found. In OpenRocket export, tick 'Include field descriptions as comments'.")
    data = np.array(rows, dtype=float)
    idx = {}
    for key, words in WANT.items():
        hit = [i for i, h in enumerate(header) if all(w in h.lower() for w in words)]
        if not hit:
            sys.exit(f"Column for '{key}' not found. Export it from OpenRocket (see the guide). Header was:\n{header}")
        idx[key] = hit[0]
    unit_deg = {k: ("°" in header[i] or "deg" in header[i].lower()) for k, i in idx.items()}
    return data, idx, unit_deg

def main(path):
    data, idx, deg = load(path)
    col = lambda k: data[:, idx[k]]
    t = col("t")
    keep = ~np.isnan(t)
    t = t[keep]
    get = lambda k: np.nan_to_num(col(k)[keep])
    zen, az, rr = get("zen"), get("az"), get("roll_rate")
    if not deg["zen"]: zen = np.degrees(zen)
    if not deg["az"]: az = np.degrees(az)
    if not deg["roll_rate"]: rr = np.degrees(rr)
    # OpenRocket gives roll RATE only; integrate to get roll ANGLE (start at 0 deg)
    roll = np.concatenate([[0.0], np.cumsum(0.5*(rr[1:]+rr[:-1])*np.diff(t))]) % 360
    out = path.rsplit(".", 1)[0] + "_attitude.csv"
    np.savetxt(out, np.column_stack([t, get("alt"), get("v"), zen, az, roll]), delimiter=",",
               header="t_s,altitude_m,speed_mps,elev_deg,azimuth_deg,roll_deg", comments="", fmt="%.4f")
    print(f"{len(t)} samples, {t[0]:.1f}-{t[-1]:.1f} s, apogee {get('alt').max():.0f} m, "
          f"max speed {get('v').max():.0f} m/s, max roll rate {np.abs(rr).max():.0f} deg/s")
    if np.abs(rr).max() < 1:
        print("WARNING: roll rate is ~0. Add 0.5-1 deg fin cant in OpenRocket so the flight rolls like a real one.")
    print("Wrote", out)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "flight.csv")

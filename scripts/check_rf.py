"""Recompute the documented RF comparison using the Python standard library."""
import csv
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src)
        next(reader)
        for row in reader:
            yield tuple(map(float, row))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sweep(name, angular=False):
    output = {}
    for cut, length, lv, *values in rows(name):
        if angular:
            phi, theta, *values = values
            require(phi == theta == 0, name)
        feed, ghz, *measurements = values
        require((length, lv, feed) == (60.4, 62, 10), name)
        key = (cut, round(ghz * 1000, 6))
        require(key not in output, f"Duplicate sample {key}")
        output[key] = measurements
    return output


def axial_ratio(ratio_db, phase_deg):
    a = 10 ** (ratio_db / 20)
    spread = math.hypot(a*a - 1, 2*a*math.cos(math.radians(phase_deg)))
    return 10 * math.log10((a*a + 1 + spread) / (a*a + 1 - spread))


def main():
    reflection = sweep("PS_Cut_S11_Comparison")
    amplitude = sweep("PS_Cut_Boresight_AmplitudeRatio", True)
    phase = sweep("PS_Cut_Boresight_PhaseDifference", True)
    gain = sweep("FINAL_RF_RealizedGain", True)
    efficiency = sweep("FINAL_RF_Efficiency")
    fields = [1616 + 2*i for i in range(6)]
    band = [1616 + i/2 for i in range(22)]
    print("Cut mm   S11 passes   Best AR   Worst AR")
    for cut, lo, hi, count, passed, best, worst in rows("Baseline_selection"):
        s = [reflection[cut, f][0] for f in band]
        ar = [axial_ratio(amplitude[cut, f][0], phase[cut, f][0]) for f in fields]
        hits = sum(x <= -10 for x in s)
        require((count, passed) == (22, hits), cut)
        require(all(abs(x-y) < 1e-6 for x,y in zip(
            (min(s),max(s),min(ar),max(ar)), (lo,hi,best,worst))), cut)
        print(f"{cut:6.0f}   {hits:5}/22     {min(ar):6.2f}     {max(ar):6.2f}")
    vswr = []
    for f in band:
        rho = 10 ** (reflection[7, f][0] / 20)
        vswr.append((1 + rho) / (1 - rho))
    print(f"VSWR {min(vswr):.3f} to {max(vswr):.3f}")
    print("MHz     S11   Total    RHCP    LHCP      AR")
    for f in fields:
        total, right, left = gain[7, f]
        ratio = 10 ** (-abs(right-left)/20)
        ar = 20 * math.log10((1+ratio)/(1-ratio))
        require(abs(ar-axial_ratio(amplitude[7,f][0],phase[7,f][0])) < 1e-6, f)
        require(abs(total-10*math.log10(10**(right/10)+10**(left/10))) < 1e-6, f)
        print(f"{f} {reflection[7,f][0]:7.2f} {total:7.2f} {right:7.2f} {left:7.2f} {ar:7.2f}")
    rad, overall = efficiency[7,1622]
    print(f"Radiation {100*rad:.3f}%, total {100*overall:.3f}%")
    if rad > 1:
        print("Warning: radiation efficiency exceeds unity. Check power balance.")
    pattern = {(theta,phi):g for theta,phi,g in rows("FINAL_RF_3D_RHCP")}
    peak = max(pattern, key=pattern.get)
    print(f"Peak {pattern[peak]:.3f} dBic at (theta, phi) {peak}, nose {pattern[90,0]:.3f} dBic")


if __name__ == "__main__":
    main()

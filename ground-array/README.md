# Ground station antennas

[Back to overview](../README.md) · [Link budget](../link-budget/README.md)

The ground station listens to the rocket's own Iridium bursts on a 2×2 array of RHCP patches and works out which direction they're coming from. That direction then points the optical terminal. I designed and checked the element and the array in two solvers: openEMS first, because it's free and has no mesh cap, then HFSS Student.

## Single element

The element is a corner-truncated square patch with a probe feed: cuts at (+x, -y) and (-x, +y), feed on +x, giving RHCP toward +z. It sits on a 100 mm ground.

| Version | Substrate | L / cut / feed (mm) | S11 in band | Axial ratio | RHCP gain | Notes |
|---|---|---|---|---|---|---|
| Textbook start | FR4, 1.6 mm | 44.1 / 5.3 / 4.5 | | | | The textbook feed point is far off for lossy FR4 |
| openEMS | FR4, 1.6 mm | 43.14 / 5.3 / 13.7 | ≤ -16.1 dB | ≤ 2.0 dB, 0.59 dB at f0 | 2.16 dBi | 35% efficiency |
| HFSS, converged | FR4, 1.6 mm | 43.6 / 5.2 / 13.7 | ≤ -20 dB | ≤ 1.9 dB | 2.3 dBi | Rejected on tolerance, see below |
| HFSS, final | Rogers RO4003C, 3.048 mm | 47.4 / 5.4 / 10.5 | ≤ -16.5 dB | 0.9 dB at f0, ≤ 2.7 dB | 6.6 dBi | [patch_rogers_final.json](patch_rogers_final.json) |

Two things I learned the hard way:

- **Coarse meshes lie.** The first HFSS run said the FR4 patch was fine. Converging the mesh with a 3 mm seed moved the CP point to about 1636 MHz, roughly 1% high, and the patch had to be retuned.
- **FR4 is too unpredictable.** A ±0.2 change in εr pushed the axial ratio to 10–14 dB at 1621 MHz. Rogers RO4003C at 1.524 mm was too narrowband (best in-band AR 4.9 dB), so I went to 3.048 mm. It still shifts about ±10 MHz with a ±0.05 εr change, so the plan is to buy a certified Dk lot or trim L after the first board.

## 2×2 array

184 mm spacing (1.0 λ) on a 284 mm board.

| Check | openEMS (FR4) | HFSS (Rogers, converged at 49.9k tets) |
|---|---|---|
| S11 | about -17 dB at f0 | ≤ -16 dB on all four |
| Isolation | ≥ 34 dB | ≥ 25.1 dB adjacent, 33–34 dB diagonal |
| Embedded RHCP gain | 2.04–2.08 dBi | 6.2–6.3 dBi |
| Axial ratio | | 3.4 dB at 1621 MHz, best 0.8 dB at 1612 MHz |

The board pulls the CP point about 9 MHz low. Shrinking the array patch to L ≈ 47.1 mm should fix it, but that's a prediction I haven't re-simulated.

## Direction-finding accuracy

`aoa_eval.py` runs a phase interferometer on the simulated array patterns. The 2π ambiguity of the 1 λ baseline is resolved with the trajectory prior from the wind study. The requirement from the link budget is 1.27° rms per axis over ±26°.

| Case | rms error | 95% | max |
|---|---:|---:|---:|
| Uncalibrated | 0.61° | 1.12° | 1.55° |
| Calibrated with the simulated manifold | 0.01° | 0.02° | 0.03° |
| Uncalibrated, plus 2° rms phase error per element | 0.71° | 1.27° | 2.13° |
| Calibrated, plus 2° rms phase error per element | 0.45° | 0.75° | 1.01° |

All four meet the requirement. Mutual coupling and pattern differences between the elements are the main error source. Calibration removes almost all of it, as long as the real array behaves like the simulated one, and that's a big if before any hardware exists.

```bash
cd ground-array
python aoa_eval.py
python aoa_eval.py --phase-err 2
```

You need numpy and scipy. `openems_patch.py` and `openems_array.py` also need openEMS, which I built from source.

## Files

| File | What it is |
|---|---|
| `patch_design.py` | Textbook starting dimensions, writes `patch_start.json` |
| `openems_patch.py`, `tune_patch.py` | openEMS model of one element and a small sweep driver |
| `openems_array.py` | 2×2 array: S-matrix and embedded element patterns, writes `array_manifold.npz` |
| `aoa_eval.py` | Direction-finding error, uncalibrated and calibrated |
| `patch_tuned.json` | openEMS-tuned FR4 element |
| `patch_rogers_final.json` | Final HFSS Rogers element |
| `results_*.json`, `array_manifold.npz` | Saved outputs |
| `spec.json` | Copy of the link-budget output, which the scripts read |

The HFSS projects for the ground antennas are still on my laptop. Only the tuned dimensions are here.

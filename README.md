# SkyLink-H

Hybrid RF and optical telemetry for a sounding rocket. I worked through it in order: the rocket first in OpenRocket, then a link budget built on its simulated flight, then the ground station's direction-finding array, and finally the part that took the longest, a conformal L-band patch that wraps around the 98 mm airframe and talks to the Iridium network. The antenna work was done in Ansys HFSS Student 2025 R2 between 9 and 19 December 2026.

[Rocket](rocket/README.md) · [Link budget](link-budget/README.md) · [Ground array](ground-array/README.md) · [Rocket antenna: HFSS setup](HFSS/README.md) · [Results](docs/results.md) · [RF report (PDF)](docs/SkyLink_H_RF_Baseline.pdf)

| The rocket | The conformal antenna on the airframe |
|---|---|
| ![OpenRocket side view](rocket/figures/rocket_side.png) | ![HFSS model of the conformal patch, top view](docs/figures/hfss-model.png) |

![HFSS model of the conformal patch, end view along the tube](docs/figures/hfss-model-end.png)

Both pictures are from the final HFSS model. The orange patch, with its two truncated corners, sits on green RT/duroid 5880 wrapped around the fibreglass tube. The grey cylinder inside is the motor casing. The end view shows how far the patch curves around the 98 mm tube, which is why the axial and circumferential lengths have to be tuned separately. Dimensions are in the [antenna model](#antenna-model) section.

## Contents

1. [Summary](#summary)
2. [The system](#the-system)
3. [Rocket and flight](#rocket-and-flight)
4. [Ground station](#ground-station)
5. [Rocket antenna requirements](#requirements)
6. [Antenna model](#antenna-model)
7. [How the design got here](#how-the-design-got-here)
8. [Final results](#final-results)
9. [What the polarization problem actually is](#what-the-polarization-problem-actually-is)
10. [Limitations](#limitations)
11. [Reproducing the results](#reproducing-the-results)
12. [Repo layout](#repo-layout)
13. [What's next](#whats-next)

## Summary

The rocket and the ground side are done on paper. The rocket flies to 1878 m at Mach 0.94 and spins at up to 460°/s. The ground array meets its direction-finding target in simulation.

The rocket antenna matches well across the Iridium band. It doesn't produce clean circular polarization there yet.

- All 22 S11 samples from 1616 to 1626.5 MHz are below -10 dB. The worst is -12.32 dB and the deepest is -13.92 dB at 1623 MHz.
- VSWR runs from 1.504 to 1.639, so it just misses the 1.5 limit that the Iridium 9603 terminal asks for.
- Boresight axial ratio is 11.5 to 14.2 dB in band. The target is 3 dB.
- RHCP realized gain at boresight is 4.72 dBic at 1622 MHz, with LHCP at 0.84 dBic. The right hand dominates, but not cleanly.
- Toward the nose the RHCP gain drops to about -6.98 dBic, which is 11.7 dB below the peak.

The best axial ratio the design reaches is 2.49 dB, at 1586 MHz. That's 35 MHz below the band, and the match there is only -5.97 dB. So matching and circular polarization happen at different frequencies. Most of the later work was about understanding why.

## The system

SkyLink-H uses two telemetry paths, each suited to a different job.

| Path | Hardware | What it carries | Trade-off |
|---|---|---|---|
| Satellite RF | Iridium SBD terminal (9603 class, 1.6 W) and this conformal patch | Short status messages | Slow, roughly 10 s per message, but works without a ground station in view |
| Optical | 1550 nm modulating retroreflector on the vehicle, laser and receiver on the ground | Larger data transfers | Fast, but needs accurate pointing and tracking |

The ground station listens to the rocket's own Iridium bursts on a small antenna array, works out which direction they come from, and uses that to point the optical terminal. The [link budget](link-budget/README.md) turns the simulated flight into requirements for every antenna in the system.

![Simulated RHCP pattern of the conformal patch](docs/figures/rhcp-cuts.png)

## Rocket and flight

Full write-up with the OpenRocket model, every flight export and the plotting scripts: [rocket/](rocket/README.md).

| | |
|---|---|
| Airframe | 98 mm fibreglass tube, ogive nose, 4 canted fins, 1650 mm long |
| Mass | 4130 g with an AeroTech K695R |
| Apogee | 1878 m at 17.1 s (4 m/s wind, 5° rail) |
| Max speed | 317 m/s, Mach 0.94 |
| Max acceleration | about 22 g |
| Max roll rate | 460°/s |
| Stability | 1.7 cal static |

![Altitude, speed and roll rate during the ascent](rocket/figures/flight_profile.png)

Three of those numbers shaped the antenna work. The 98 mm tube sets how much the patch curves. The 460°/s roll means a single patch keeps spinning away from any given satellite. A wind study showed that the trajectory seen from the ground station moves about 11° with wind direction, but only about 1° with wind speed. That spread became the pointing prior for the optical link.

## Ground station

Full write-up: [ground-array/](ground-array/README.md).

The ground array is four RHCP patches on a 284 mm board, spaced 184 mm (1 λ) apart. I tuned the element in openEMS first, then moved to HFSS. FR4 turned out to be too sensitive to εr tolerance (a ±0.2 change wrecked the axial ratio), so the final element is on 3.048 mm Rogers RO4003C:

- S11 at or below -16.5 dB across the band
- AR of 0.9 dB at the band centre
- 6.6 dBi RHCP gain

The full array has at least 25 dB isolation between elements. In simulation it locates the rocket to within 0.61° rms uncalibrated and 0.01° rms calibrated. The requirement is 1.27°.

## Requirements

These are for the rocket's own antenna.

| Parameter | Target | Source |
|---|---|---|
| Band | 1616 to 1626.5 MHz, centre 1621.25 MHz | Iridium L-band |
| Polarization | RHCP, AR ≤ 3 dB | Iridium |
| Match | S11 ≤ -10 dB screening, VSWR ≤ 1.5 (S11 ≤ -13.98 dB) final | Terminal integration notes |
| Gain | Around 3 dBi maximum | Historical integrator guidance, not yet verified against the current datasheet |
| Mechanical | Conforms to the 98 mm tube, low profile | Airframe |

## Antenna model

A single-feed, corner-truncated patch. Cutting two opposite corners splits the patch's fundamental mode into two orthogonal modes. If they sit at the right frequency spacing and have 90° phase difference, you get circular polarization from one probe feed.

| Part | Detail |
|---|---|
| Substrate | Rogers RT/duroid 5880, εr 2.2, 3.175 mm thick, thermoformed to a 49 mm radius |
| Airframe | Fibreglass tube, 98 mm OD, 2 mm wall, εr 4.5, 250 mm section modelled |
| Inside | 54 mm PEC cylinder standing in for the motor casing |
| Patch and pin | PEC, probe-fed, pin radius 0.635 mm, 50 Ω lumped port |
| Solver | HFSS Modal Network, adaptive at 1621.25 MHz, discrete far-field sweep with fields saved |

Final dimensions:

| Variable | Value | What it controls |
|---|---:|---|
| L | 60.4 mm | Axial length, along the tube |
| Lv | 62 mm | Circumferential length, around the tube |
| cut | 7 mm | Corner truncation |
| xf | 10 mm | Feed offset from the centre |

I started with thinner substrates (0.787 and 1.575 mm) and both were too narrowband to cover 10.5 MHz, so I moved to 3.175 mm.

The curvature is the reason there are two lengths instead of one. On a flat square patch the two modes are symmetric. Bend the patch around a 49 mm radius and the circumferential mode sees a different effective length, so L and Lv have to be tuned separately.

## How the design got here

Each stage changed one thing and kept the rest fixed. The raw exports for all of it are in `data/studies/`.

1. First conformal build. L = 60.4, Lv = 62.8, cut = 7, xf = 10 gave S11 of about -15 dB at 1621 MHz. The AR minimum was 2.7 dB, but down at 1578 MHz. In band it was 15 to 17 dB.
2. Scaling both lengths together (58.8 / 61.2 mm) broke polarization completely, with AR around 30 dB. The two lengths can't be treated as one knob.
3. Lv sweep, 60.4 to 64.4 mm. Lv = 62 mm gave the best AR minimum (about 2.5 dB near 1586 MHz) and kept the S11 dip near 1622 MHz. Bigger Lv pushed the match lower in frequency.
4. Paired L and Lv shifts, then a 3 × 3 independent sweep (L 58.8 to 60.4, Lv 60.4 to 62). Some pairs matched very deeply (one hit about -23 dB) with AR still above 20 dB. That's when I stopped trusting deep S11 dips as a sign of progress.
5. Corner cut sweep, 4 to 10 mm at L = 60.4, Lv = 62. Cut = 5 mm had a -33 dB dip with AR near 40 dB. Only 7 mm passed -10 dB at every in-band sample. 8 mm had slightly better AR but failed 5 of 22 match checks. [Comparison table](data/Baseline_selection.csv).
6. Angular studies over the full sampled hemisphere at 1622 and 1626 MHz, then a closer look near the tangent plane (θ = 84 to 96°). Some directions beyond the tangent plane do pass AR at both frequencies, but they point back toward the airframe. Nothing inside the outward hemisphere passed at 1626 MHz.
7. Coordinate check. I verified that the far-field sphere uses the patch's local frame (θ = 0° radially outward) and not the global tube axis. A mix-up there would have made every angular result meaningless.
8. Boresight field balance. I exported the amplitude ratio and phase difference of Eθ and Eφ for every cut. Details are in the next section.
9. Final reports for cut = 7 mm: S11, VSWR, AR, realized gain (total, RHCP, LHCP), 2D and 3D RHCP patterns, efficiency, power and surface current.

## Final results

Boresight samples for the final geometry:

| MHz | S11 (dB) | Total (dBi) | RHCP (dBic) | LHCP (dBic) | AR (dB) |
|---:|---:|---:|---:|---:|---:|
| 1616 | -12.32 | 6.14 | 4.88 | 0.14 | 11.48 |
| 1618 | -13.01 | 6.17 | 4.83 | 0.41 | 12.06 |
| 1620 | -13.56 | 6.20 | 4.78 | 0.64 | 12.62 |
| 1622 | -13.87 | 6.21 | 4.72 | 0.84 | 13.17 |
| 1624 | -13.89 | 6.21 | 4.65 | 1.00 | 13.70 |
| 1626 | -13.61 | 6.19 | 4.57 | 1.14 | 14.21 |

| S11 | Axial ratio |
|---|---|
| ![S11](docs/figures/s11.webp) | ![Axial ratio](docs/figures/axial-ratio.webp) |

| Realized gain | 3D RHCP pattern |
|---|---|
| ![Gain](docs/figures/gain.webp) | ![Pattern](docs/figures/pattern.webp) |

Other numbers worth knowing:

- Peak RHCP gain is at θ = 2°, φ = 265°, so the beam is almost exactly radial.
- 3 dB beamwidths of the RHCP gain are roughly 99° and 88° on the two principal planes. That describes gain only, not circular-polarization coverage.
- Total efficiency is 96.0% at 1622 MHz. Radiation efficiency comes out as 100.1%, which can't be right for a passive antenna. It's about 1 mW of excess on 1 W incident. I suspect mesh or integration error and haven't resolved it.
- The RHCP peak of 4.72 dBic is above the roughly 3 dBi guidance. The PEC motor casing behind the patch acts like a partial ground plane and pushes the gain up.

The full write-up with surface current and power plots is in [docs/results.md](docs/results.md).

## What the polarization problem actually is

A good match doesn't mean good circular polarization. To get CP you need the two orthogonal field components to have equal amplitude and 90° phase difference at the same frequency.

At boresight in this design:

- The amplitudes become equal near 1606 MHz.
- The phase difference crosses 90° near 1586 MHz.
- At the band centre the phase difference is around 150°, and the amplitudes are about 3.4 dB apart.

So the two modes are spaced too far apart in frequency for this feed position, and phase error is the bigger of the two problems. Changing the corner cut moves the amplitude balance around but doesn't fix the phase. That's why sweeping cut alone stalled, and why the next design step is about feed position.

## Limitations

- Everything is simulated. Nothing has been fabricated or measured.
- HFSS Student caps the mesh at 64k tetrahedra. Adaptive convergence on S-parameters doesn't prove the far fields are mesh-independent.
- The patch and motor casing are PEC, so conductor loss is ignored.
- Far-field data is sampled every 2 MHz and S11 every 0.5 MHz. Nothing here claims behaviour between samples.
- The angular grid covers θ = 0 to 90°. Directions behind the tangent plane are unknown in the main dataset.
- One patch on a spinning vehicle will lose the satellite part of every roll. Roll coverage hasn't been analysed yet.
- No link budget yet. The gain data is ready for one, but I haven't closed the link.

## Reproducing the results

Rocket and link budget (numpy and matplotlib):

```bash
python rocket/scripts/parse_openrocket.py rocket/flights/K695R_wind4.csv
python rocket/scripts/plot_flight.py
cd link-budget && python link_spec.py ../rocket/flights/K695R_wind4_attitude.csv && cd ..
```

Ground array direction finding (numpy and scipy):

```bash
cd ground-array && python aoa_eval.py && cd ..
```

Rocket antenna numbers, checked without HFSS. You only need Python 3.9 or newer and no extra packages:

```bash
python scripts/check_rf.py
```

On Windows, `py -3 scripts/check_rf.py` also works. It recomputes the cut comparison, VSWR, axial ratio from the RHCP and LHCP split, and total gain. It also flags the efficiency problem, so expect one warning.

To re-solve the model:

1. Open `HFSS/SkyLink_H_conformal_patch.aedt` in Ansys Electronics Desktop 2025 R2 or newer.
2. Set Lv to 62 mm. The saved nominal is 62.8 mm, left over from an earlier sweep.
3. Analyze `Setup1`, then regenerate the reports listed in [HFSS/README.md](HFSS/README.md).

## Repo layout

```
rocket/                  OpenRocket model, flight and wind-study exports, plots, scripts
link-budget/             link_spec.py: flight -> antenna requirements (spec.json)
ground-array/            openEMS models, tuned elements, direction-finding evaluation
HFSS/                    rocket antenna HFSS project and report settings
data/                    final rocket-antenna exports used in the report
data/studies/            raw exports from the parametric and angular studies
docs/
  SkyLink_H_RF_Baseline.pdf
  results.md             detailed results with figures
  system.md              system plan and how to use the antenna data
  figures/               plots used in the docs
scripts/check_rf.py      independent check of the exported antenna numbers
scripts/hfss/            native AEDT scripts that build, solve and sweep the models
```

## What's next

1. Mesh convergence and the radiation-efficiency anomaly.
2. Fix polarization at 1621 MHz. The first thing to try is moving the feed circumferentially to rebalance the mode phases. A small matching network is the fallback for the VSWR margin.
3. Roll coverage. Try two or four patches around the tube and check AR and gain over a full rotation at the 460°/s roll rate from the flight sim.
4. Rerun the link budget with the real HFSS pattern instead of the -10 dBi placeholder, over the full attitude timeline in `rocket/flights/`.
5. Re-simulate the ground array with L ≈ 47.1 mm to pull its CP point back to 1621 MHz.
6. The optical path: detailed link budget, pointing and tracking.

## Status

By Abhinav Pramod (B.Tech ECE, VIT Chennai). Simulation-only so far: nothing here has been built or measured.

The code, data and documents are under the [MIT License](LICENSE). Use them however you like, and if this repo helps your own work, a credit or a link back is appreciated. Questions and suggestions are welcome through GitHub issues.

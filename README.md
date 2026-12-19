# SkyLink-H

Hybrid RF and optical telemetry for a sounding rocket. This repo is the RF half's first real milestone: a conformal L-band patch antenna that wraps around a 98 mm airframe and is designed to work with the Iridium satellite network. I designed and simulated it in Ansys HFSS Student 2025 R2 between 9 and 19 December 2026.

[RF report (PDF)](docs/SkyLink_H_RF_Baseline.pdf) · [HFSS setup](HFSS/README.md) · [Results write-up](docs/results.md) · [Data guide](data/README.md) · [System plan](docs/system.md)

![RHCP realized gain at 1622 MHz on two principal planes through the patch](docs/figures/rhcp-cuts.png)

## Contents

1. [Summary](#summary)
2. [The system](#the-system)
3. [Requirements](#requirements)
4. [Antenna model](#antenna-model)
5. [How the design got here](#how-the-design-got-here)
6. [Final results](#final-results)
7. [What the polarization problem actually is](#what-the-polarization-problem-actually-is)
8. [Limitations](#limitations)
9. [Reproducing the results](#reproducing-the-results)
10. [Repo layout](#repo-layout)
11. [What's next](#whats-next)

## Summary

The antenna matches well across the Iridium band. It doesn't produce clean circular polarization there yet.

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

The reference vehicle comes from an OpenRocket model I built first:

- 98 mm fibreglass body tube, 165 cm long overall, with a 54 mm motor mount
- AeroTech K695R baseline motor, about 4.1 kg at liftoff
- Simulated apogee 1878 m, peak Mach 0.94, peak roll rate around 460°/s

That roll rate matters for the antenna. The vehicle spins, so a single patch on one side will keep turning toward and away from any given satellite.

## Requirements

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

Check the numbers without HFSS. You only need Python 3.9 or newer and no extra packages:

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
HFSS/                    HFSS project and report settings
data/                    final exports used in the report
data/studies/            raw exports from the parametric and angular studies
docs/
  SkyLink_H_RF_Baseline.pdf
  results.md             detailed results with figures
  system.md              system plan and how to use the antenna data
  figures/               plots used in the docs
scripts/check_rf.py      independent check of the exported numbers
```

## What's next

1. Mesh convergence and the radiation-efficiency anomaly.
2. Fix polarization at 1621 MHz. The first thing to try is moving the feed circumferentially to rebalance the mode phases. A small matching network is the fallback for the VSWR margin.
3. Roll coverage. Try two or four patches around the tube and check AR and gain over a full rotation.
4. Iridium link budget over vehicle attitude, using the angular gain data in `data/`.
5. The optical path: link budget, pointing and tracking.

## Status

Private research by Abhinav Pramod (B.Tech ECE, VIT Chennai), done as part of the BECE310L Satellite Communications course. Please don't copy, share or reuse this without asking me first. There's no open-source license on purpose.

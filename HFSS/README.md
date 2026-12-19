# HFSS setup

[Back to overview](../README.md) · [Results](../docs/results.md)

`SkyLink_H_conformal_patch.aedt` is the working project from Ansys Electronics Desktop Student 2025 R2.4. It has the design `patch_conformal` (Modal Network) and every parametric setup from the study, including the PS_Cut, PS_Lv, PS_Independent and PS_Edge sweeps and the final reports.

The solved results folder (`.aedtresults`) isn't in the repo. It's large and it regenerates when you run the setups, so open the project and analyze `Setup1` first.

## Model

A curved PEC patch and feed pin sit on an RT5880 substrate wrapped around a fibreglass tube. There's a PEC motor body inside and a lumped port P1 at the feed. Since the patch is PEC, conductor loss isn't modelled.

| Variable | Value used | Role |
|---|---:|---|
| f0 | 1621.25 MHz | Design frequency |
| L | 60.4 mm | Patch length |
| Lv | 62 mm | Second patch dimension |
| cut | 7 mm | Corner truncation |
| xf | 10 mm | Feed offset |
| r_pin | 0.635 mm | Feed pin radius |

One thing to watch: the nominal `Lv` stored in the project is 62.8 mm, left over from an earlier sweep. The results in this repo use the solved variation with Lv = 62 mm. Pick that variation in the report families, or set Lv to 62 mm before re-solving.

## Where each report comes from

| Report | Solution | Sweep and fixed values |
|---|---|---|
| dB(S(P1,P1)) | Setup1 : Sweep | 1550 to 1700 MHz, 0.5 MHz step |
| Axial ratio, total and circular realized gain | Setup1 : SweepFF | 1570 to 1670 MHz, 2 MHz step, θ = φ = 0° |
| Directional RHCP gain | Setup1 : SweepFF | 1622 MHz, all θ and φ samples |
| Radiation and total efficiency | Setup1 : SweepFF | Frequency sweep, no angular family |
| Mag_Jsurf | Setup1 : LastAdaptive | Patch surface, 1621.25 MHz |

The far-field sweep has no sample at exactly 1621.25 MHz, so 1622 MHz is used as the nearest point. Angles are in the patch's local coordinate system: θ = 0° points radially outward, and θ = 90°, φ = 0° points toward the nose. Check the coordinate system before reading any angular plot.

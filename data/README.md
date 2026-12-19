# Data guide

[Overview](../README.md) · [Verification script](../scripts/check_rf.py)

The six HFSS exports retain their original column headers. Frequencies are in GHz in the exports and MHz in the report. The only derived file is the seven-row selection table.

| File | Contents |
|---|---|
| [S11 sweep](PS_Cut_S11_Comparison.csv) | Port reflection in dB for cuts from 4 to 10 mm |
| [Amplitude ratio](PS_Cut_Boresight_AmplitudeRatio.csv) | Boresight magnitude ratio of θ and φ field components in dB |
| [Relative phase](PS_Cut_Boresight_PhaseDifference.csv) | Phase of the same complex field ratio in degrees |
| [Realized gain](FINAL_RF_RealizedGain.csv) | Total, RHCP and LHCP at boresight for the 7 mm cut |
| [Angular gain](FINAL_RF_3D_RHCP.csv) | RHCP gain at 1622 MHz, θ from 0° to 90° by 2°, φ from 0° to 355° by 5°. Frequency comes from the report context |
| [Efficiency](FINAL_RF_Efficiency.csv) | Radiation and total efficiency as linear fractions |
| [Cut comparison](Baseline_selection.csv) | S11 extrema and pass counts over 22 samples, AR extrema over six field samples |

## Calculation checks

Run `python scripts/check_rf.py` from the repository root. The script prints the comparison and raises an error if the calculated values disagree with the selection table or the two gain checks fail.

- Reflection magnitude is 10 raised to S11_dB / 20. VSWR is (1 + magnitude) / (1 − magnitude).
- The script recovers the polarization ellipse from orthogonal amplitude and relative phase. It independently calculates axial ratio from circular gain separation. For separation D in dB, r = 10^(−D/20) and AR in dB is 20 log10((1 + r)/(1 − r)).
- Total gain is the sum of the two circular component powers in linear units, converted back to dB.
- S11 uses 0.5 MHz spacing through 1626.5 MHz. The fields use 2 MHz spacing through 1626 MHz within the band. Neither check guarantees behavior between samples.

Agreement checks postprocessing consistency. It cannot establish solver convergence or hardware performance.

## Study exports

`studies/` holds the raw HFSS exports from the investigation that came before the final reports. Columns are exactly as HFSS wrote them. These are what the conclusions about cut, Lv and polarization were based on.

| File | What it is |
|---|---|
| PS_Lv_Transition_S11 / _AR | S11 and boresight AR while stepping Lv |
| PS_Cut_CP_Handedness | RHCP and LHCP gain by cut, used to confirm the handedness |
| PS_Cut_FullAngular_AR, _AR_1626 | AR over the full sampled sphere at 1622 and 1626 MHz for every cut |
| PS_Cut7_8_Complex_S11 | Complex S11 for the 7 and 8 mm cuts, used for the impedance study |
| PS_Cut7_8_Angular_Bandwidth_AR, PS_Cut7_8_Phi265_Gain | AR bandwidth and gain along the best off-boresight direction |
| PS_Cut8_CP_Bandwidth_AR / _Gain, PS_Cut8_FullAngular_RHCP_Gain | Bandwidth and angular gain checks for the 8 mm cut |
| PS_Edge_AR_1622_1626, PS_Edge_Local_* | AR, gain and bandwidth near the edge of the hemisphere (θ around 84 to 90°) |

The big angular files are 1 to 2.5 MB each. That's fine for git, but don't expect GitHub to preview them.

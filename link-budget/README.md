# Link-derived requirements

[Back to overview](../README.md) · [Rocket](../rocket/README.md) · [Ground array](../ground-array/README.md)

`link_spec.py` takes the OpenRocket attitude timeline and turns it into antenna requirements, so every number traces back to the flight. Its output, `spec.json`, is what the antenna scripts read.

```bash
cd link-budget
python link_spec.py ../rocket/flights/K695R_wind4_attitude.csv
```

You only need numpy. The full printout is saved in [link_spec_output.txt](link_spec_output.txt).

## What it works out, in order

1. **Geometry.** For a ground station 2 km east of the pad, the rocket sits between 9° and 51° elevation while it's being tracked (above 300 m altitude). The design range is 3.05 km, including a 25% margin. Tilting the ground array to 35° elevation keeps every point within 26° of boresight.
2. **Array spacing.** 184 mm, which is 1.0 λ. On its own, that spacing is only unambiguous within ±30°. The trajectory prior from the wind study resolves the rest.
3. **Iridium burst at the ground.** The rocket transmits 1.6 W. With a pessimistic -10 dBi rocket antenna toward the ground, the burst arrives at -86 dBm. That's about 40 dB of SNR, and 206 samples per burst at 11 bursts per second.
4. **Optical link.** At 3.1 km, the 1550 nm acquisition beam is 9.3 mrad wide and the data beam is 0.52 mrad.
5. **Pointing accuracy.** Re-acquiring the optical link within 500 ms needs direction estimates good to about 1.3° rms per axis. That turns into a phase-error budget for the array.
6. **Rocket antenna.** RHCP, gain about 3 dBi or less, and VSWR ≤ 1.5 (S11 ≤ -14 dB) across 1616 to 1626.5 MHz. Doppler goes up to 1.7 kHz.

## Caveats

A lot of the inputs are assumptions, and they're marked `(ASSUMED)` in the INPUTS block at the top of the script. They include:

- the rocket antenna's gain toward the ground
- the laser power, retroreflector aperture and receiver sensitivity
- atmospheric loss
- Iridium latency

The optical numbers are paper estimates. Nothing on the optical side has been simulated in detail.

The rocket gain was set to -10 dBi before the HFSS work existed. The conformal patch data now in `data/` gives -7 dBic toward the nose and 4.7 dBic at the peak, so this calculation should be rerun with the real pattern.

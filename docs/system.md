# Telemetry system and validation plan

[Project overview](../README.md) · [RF evidence](results.md)

The concept pairs short satellite messages with an optical return path. The current evidence covers one component of the satellite path, the antenna on the vehicle.

| Path | Proposed operation | Evidence still needed |
|---|---|---|
| RF | Onboard telemetry feeds an Iridium SBD terminal through the conformal patch. A ground application receives status messages through the satellite service. | Terminal compatibility, installation loss, satellite visibility, message delay and link margin |
| Optical | A ground station illuminates a vehicle-mounted modulating retroreflector at 1550 nm. The receiver recovers telemetry from the modulated return. | Two-way optical budget, pointing and tracking tolerance, atmospheric loss and receiver sensitivity |

## How to use the antenna data

1. Transform the satellite direction into the local patch frame for each vehicle attitude. Local θ = 0° points radially outward. The noseward direction used here is θ = 90°, φ = 0°.
2. Read the directional RHCP realized gain for an ideal RHCP counterpart. At 1622 MHz the sampled peak is 4.723 dBic and noseward gain is −6.976 dBic. The 11.70 dB difference carries directly into a link comparison when all other terms stay fixed.
3. Add transmit power in dBW and subtract external feed loss in dB to obtain directional RHCP EIRP in dBW. Realized component gain already includes mismatch and circular projection. Subtracting either twice would understate the result.
4. Treat directions outside the sampled hemisphere as unknown. Complete the budget with verified terminal power, propagation losses, satellite receiver performance and the required service margin.

## Validation priorities

- Check adaptive convergence, port normalization, full-sphere integration and material losses. Compare accepted and radiated power again.
- Investigate orthogonal field amplitude and phase together. Check the full operating band, including 1626.5 MHz, after any geometry change.
- Map both polarization components over roll and look angle. Estimate outage periods before assigning traffic to either path.
- Evaluate optical pointing and link losses separately. Record measured results only after a hardware test.

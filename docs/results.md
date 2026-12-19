# RF results and interpretation

[Overview](../README.md) · [Source data](../data/README.md) · [PDF report](SkyLink_H_RF_Baseline.pdf)

## Matching and polarization

The sampled S11 minimum is −13.92 dB at 1623 MHz. Linear interpolation between adjacent samples places the −10 dB crossings near 1609.90 and 1636.73 MHz.

![HFSS S11 for the 7 mm cut](figures/s11.webp)

The axial-ratio minimum occurs near 1586 MHz, where AR is 2.49 dB and S11 is only −5.97 dB. The two objectives peak at different frequencies.

![HFSS boresight axial ratio with minimum below the operating band](figures/axial-ratio.webp)

## Boresight samples

| MHz | S11 (dB) | Total (dBi) | RHCP (dBic) | LHCP (dBic) | AR (dB) |
|---:|---:|---:|---:|---:|---:|
| 1616 | −12.32 | 6.14 | 4.88 | 0.14 | 11.48 |
| 1618 | −13.01 | 6.17 | 4.83 | 0.41 | 12.06 |
| 1620 | −13.56 | 6.20 | 4.78 | 0.64 | 12.62 |
| **1622** | **−13.87** | **6.21** | **4.72** | **0.84** | **13.17** |
| 1624 | −13.89 | 6.21 | 4.65 | 1.00 | 13.70 |
| 1626 | −13.61 | 6.19 | 4.57 | 1.14 | 14.21 |

![Total, right-hand and left-hand circular realized gains](figures/gain.webp)

## Directional gain

The sampled peak lies at θ = 2°, φ = 265°. The [principal cuts](figures/rhcp-cuts.png) combine opposite azimuths on a signed angle axis. Interpolated 3 dB widths are approximately 99.2° and 87.8°. These widths describe RHCP gain only. They do not establish circular-polarization coverage.

![HFSS rendering of the sampled RHCP pattern](figures/pattern.webp)

## Surface current

At the 1621.25 MHz adaptive solution, the legend spans 0.05–110 A/m on a logarithmic scale. The displayed extrema are 0.067 and 102.598 A/m. This scalar view cannot establish current rotation or explain the parallel bands.

![Surface current on the conformal patch](figures/current.webp)

## Power balance

At 1622 MHz, with incident power normalized to 1 W, the exported efficiencies imply about 0.96004 W radiated and 0.95898 W accepted. The 1.06 mW excess is unphysical for a passive antenna. Treat efficiency as provisional.

![HFSS radiation and total efficiency in linear units](figures/efficiency.webp)

![HFSS incident, accepted and radiated power](figures/power.webp)

The original research archive holds the complete screenshot history. The selected views here correspond to entries 198, 199, 201, 203, 215, 204 and 205 in display order.

# Rocket design and flight analysis

[Back to overview](../README.md) · [Link budget](../link-budget/README.md)

I designed the rocket before the antenna, so every antenna number later on comes from a real airframe and a real flight. The tube diameter fixes how much the patch has to curve. The roll rate tells you how fast a side-mounted antenna sweeps past a satellite. The trajectory sets where the ground station has to look.

Tool: OpenRocket 24.12. The model is [SkylinkH.ork](SkylinkH.ork), so you can open it and rerun any simulation.

![Side view of the SkyLink-H rocket in OpenRocket](figures/rocket_side.png)

## Airframe

| Part | Choice |
|---|---|
| Nose cone | Ogive, fibreglass, 450 mm long, 2 mm wall, 100 mm shoulder |
| Body tube | Fibreglass, 98 mm OD (49 mm radius), 1200 mm long, 2 mm wall |
| Fins | 4 trapezoidal, fibreglass, 3 mm thick. Root chord 160 mm, tip 60 mm, span 100 mm, sweep 60 mm |
| Fin cant | 0.5° |
| Motor mount | 54 mm inner tube, 500 mm long, 3 centering rings |
| Recovery | 1.2 m parachute, single deployment at apogee |
| Avionics bay | 300 g mass allowance |
| Overall | 1650 mm long. 2643 g without motor, 4130 g with the K695R |
| Stability | 1.7 cal on the design screen (CG 115 cm, CP 131 cm at Mach 0.3) |

The fin cant is deliberate. With 0° cant OpenRocket predicts no roll at all, and then the hardest part of the antenna problem quietly disappears. Real rockets roll, so I put in 0.5° to get a realistic spin.

![3D render of the rocket](figures/rocket_3d.png)

## Launch setup

- Site: Thumba, Kerala (8.53° N, 76.87° E)
- 1.8 m launch rail, tilted 5°
- Baseline wind 4 m/s
- Motors: AeroTech K695R as the baseline, K513FJ as the alternate. Both are 54 mm.

## Baseline flight (K695R, 4 m/s wind)

| Quantity | Value |
|---|---|
| Rail exit speed | About 25 m/s |
| Burnout | 2.3 s |
| Max speed | 317 m/s, Mach 0.94 |
| Max acceleration | 216 m/s², about 22 g |
| Apogee | 1878 m at 17.1 s |
| Max roll rate | 460°/s |
| Descent rate under chute | 7.5 m/s |
| Landing drift | About 550 m |
| Flight time | 256 s |

![Altitude, speed and roll rate during the ascent](figures/flight_profile.png)

The roll rate is the number that matters most for the antenna. It peaks at 460°/s near burnout, which is more than one full turn per second. It's still about 50°/s at apogee. A single patch on one side of the tube points away from any given satellite for part of every turn.

The simulated stability margin is about 0.9 cal just off the rail, where the rocket is barely moving. For the rest of the boost and coast it stays between 1.8 and 2.9 cal.

The K513FJ gives almost the same apogee (1872 m) with a gentler 15 g peak. Its rail exit speed is lower, though, at 21.8 m/s.

## Wind study

The optical half of SkyLink-H has to point a narrow beam at the rocket. So I needed to know how much the trajectory moves around with the weather. I reran the flight with different wind speeds and directions and compared what a ground station 2 km east of the pad would see.

| Wind | Apogee | Max angle from baseline, seen from the station |
|---|---:|---:|
| 2 m/s, 90° | 1895 m | 0.9° |
| 6 m/s, 90° | 1862 m | 0.6° |
| 8 m/s, 90° | 1846 m | 1.1° |
| 6 m/s, 60° | 1866 m | 2.3° |
| 6 m/s, 120° | 1865 m | 2.0° |
| 6 m/s, 0° | 1861 m | 10.9° |
| 6 m/s, 180° | 1862 m | 11.4° |

![Ground tracks for the wind study](figures/wind_tracks.png)

Wind speed barely matters: about 1° between 2 and 8 m/s. Direction is what moves the trajectory, because the rocket weathercocks into the wind. Wind across the station's line of sight (0° or 180°) shifts the path by about 11°. If the rail is aimed according to the forecast wind, keeping the remaining error within ±30°, the spread drops to about 2°. That's where the ±2.5° pointing prior in the link budget comes from.

## What this fed into

| Flight result | Where it went |
|---|---|
| 98 mm tube | Patch bent to a 49 mm radius, so L and Lv have to be tuned separately |
| 460°/s roll | Roll coverage is an open problem for one patch. Next step is 2 or 4 patches |
| Station sees the rocket from 9° to 51° elevation, max range about 3 km | Ground array tilt and field of view ([link budget](../link-budget/README.md)) |
| ±2.5° trajectory spread | Pointing prior for the optical acquisition |
| Mach 0.94, 22 g | Mechanical loads on a conformal antenna (not analysed yet) |

## Files

```
SkylinkH.ork                         OpenRocket model with both motors and all wind cases
flights/K695R_wind4.csv              full OpenRocket export, 58 variables
flights/K695R_wind4_attitude.csv     time, altitude, speed, elevation, azimuth, roll angle
wind_study/K695R_*.csv               full exports for each wind case
wind_study/summary_*.csv             OpenRocket summary rows
scripts/parse_openrocket.py          export -> attitude timeline (integrates roll rate into roll angle)
scripts/compare_flights.py           apogee, drift and angular spread seen from the station
scripts/plot_flight.py               makes the two plots above
scripts/dims.py                      first-cut patch numbers from textbook formulas
```

To regenerate everything from the repo root:

```bash
python rocket/scripts/parse_openrocket.py rocket/flights/K695R_wind4.csv
python rocket/scripts/compare_flights.py rocket/flights/K695R_wind4.csv rocket/wind_study/K695R_w*.csv
python rocket/scripts/plot_flight.py
```

One gotcha: OpenRocket's "vertical orientation (zenith)" column is actually the angle above the horizon. It reads 85° on a 5° rail, not 5°. The parser treats it that way.

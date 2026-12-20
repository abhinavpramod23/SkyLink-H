# HFSS automation scripts

[Back to overview](../../README.md)

Windows App Control on my laptop blocks `python.exe`, so PyAEDT wouldn't run. I wrote everything as native AEDT scripts instead, and they run headless inside Electronics Desktop's own IronPython:

```powershell
"C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\ansysedtsv.exe" -ng -RunScriptAndExit conformal_build.py
```

The PowerShell wrappers set the parameters as environment variables, start AEDT, wait for it to finish, and print a summary. Results go to `hfss_out\` next to the scripts. That folder is set by `SKYLINK_DIR`, which defaults to my laptop path.

| Script | What it does |
|---|---|
| `conformal_build.py` + `run_conformal.ps1` | Builds and solves the rocket model: tube, motor casing, wrapped substrate, patch, probe and port. Parameters: `-L -Lv -Cut -Xf -H -Seed -Refine -Passes` |
| `run_conformal_tune.ps1` | Parametric sweep on a conformal project |
| `hfss_build_native.py` + `run_native.ps1` | Builds flat single patches or the 2×2 array: `run_native.ps1 single\|array -L .. -Cut .. -Xf .. -Er .. -H ..` |
| `tune_stage.py` + `run_tune.ps1` | Adds an Optimetrics parametric sweep to an existing project: `run_tune.ps1 -Var cut -Data "LIN 4mm 10mm 1mm"` |
| `analyze_tune.ps1` | Table of AR, S11 and gain for each swept value |
| `summarize.ps1` | S11 dip, worst in-band S11, AR, gain and convergence for one run |
| `run_checks.ps1`, `run_ro_checks.ps1` | Tolerance runs (εr and thickness) for the FR4 and Rogers ground patches |
| `open_review.py` | Opens the final projects in the GUI |
| `hfss_build_pyaedt.py` | The original PyAEDT version, for machines where Python isn't blocked |

## HFSS Student quirks I ran into

- The mesh cap is about 64k tetrahedra. For the conformal model I used seed 0 and refine 15 to stay under it.
- The default mesher crashed on boards larger than about 130 mm. The Classic mesher fixed the flat array, but Auto worked better for the conformal model.
- `WrapSheet` fails in the Student version, so the patch is a thin PEC sheet projected onto the substrate and merged with the pin.
- Far fields need a discrete sweep with fields saved. An interpolating sweep only gives S-parameters.
- Only one AEDT instance can run at a time, and the laptop going to sleep breaks the licence link mid-solve.
- In AR reports, Freq has to be the first item in the families list.

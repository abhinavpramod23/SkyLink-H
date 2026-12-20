"""SkyLink-H Step 2e: build, solve and export the antennas in Ansys HFSS (student) with PyAEDT.

Install once:   pip install pyaedt numpy            (PyAEDT 1.x, "ansys.aedt.core")
Run:            python hfss_build.py single          # one element, 100 mm ground  (~10-25k tets)
                python hfss_build.py array           # 2x2 AoA array, 1 lambda spacing (~35-60k tets)
                python hfss_build.py single --sweep  # adds an Optimetrics sweep of cut and xf
Options:        --version 2025.2   (your AEDT version)   --no-student  (if you have a full licence)

Every number comes from spec.json and patch_tuned.json, so HFSS, openEMS and the link budget stay in step.
Geometry (identical to openems_patch.py / openems_array.py):
  ground at z = 0, patch at z = h, probe on each element's +x axis at xf from its centre,
  corners cut at (+x,-y) and (-x,+y)  ->  RHCP towards +z.
Port: 50-ohm lumped port on the annular gap between the probe pin and the ground clearance hole
(lighter mesh than a coax wave port; same answer within ~0.2 dB for a thin substrate).
Outputs in ./hfss_out/<mode>/ : S-parameter CSV, axial-ratio CSV, and for the array one CSV of the
complex RHCP far field per excited port (rERHCP), which aoa_eval.py turns into the AoA calibration table.
"""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
spec = json.load(open(os.path.join(HERE, "spec.json")))
pt = json.load(open(os.path.join(HERE, "patch_tuned.json")))
MODE = "array" if "array" in sys.argv else "single"
VERSION = sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else None
STUDENT = "--no-student" not in sys.argv
OUT = os.path.join(HERE, "hfss_out", MODE)
os.makedirs(OUT, exist_ok=True)
F0_MHZ = spec["f0_Hz"] / 1e6

from ansys.aedt.core import Hfss

hfss = Hfss(project=os.path.join(OUT, f"skylink_{MODE}.aedt"), design=f"patch_{MODE}",
            solution_type="Modal", version=VERSION, non_graphical=False, new_desktop=True,
            student_version=STUDENT)
hfss.modeler.model_units = "mm"

# ---------------------------------------------------------------- design variables
V = {
    "f0": f"{F0_MHZ:.3f}MHz",
    "L": f"{pt['L_mm']:.3f}mm",            # square patch side
    "cut": f"{pt['corner_cut_mm']:.3f}mm",  # corner truncation leg
    "xf": f"{pt['feed_from_centre_mm']:.3f}mm",
    "h": f"{pt['h_mm']:.3f}mm",
    "r_pin": "0.635mm",                     # SMA pin
    "r_gap": "2.05mm",                      # ground clearance = PTFE radius of a 50-ohm SMA
    "d": f"{spec['aoa_array']['spacing_mm']:.1f}mm",
    "G": "100mm" if MODE == "single" else f"{spec['aoa_array']['spacing_mm'] + 100:.1f}mm",
}
for k, v in V.items():
    hfss[k] = v

if MODE == "single":
    centres = [("0mm", "0mm")]
else:                                        # 3 (-,+) 4 (+,+) / 1 (-,-) 2 (+,-)
    centres = [("-d/2", "-d/2"), ("d/2", "-d/2"), ("-d/2", "d/2"), ("d/2", "d/2")]

m = hfss.modeler
sub = m.create_box(["-G/2", "-G/2", "0mm"], ["G", "G", "h"], name="FR4", material="FR4_epoxy")
gnd = m.create_rectangle("XY", ["-G/2", "-G/2", "0mm"], ["G", "G"], name="GND")

patches, pins, gaps = [], [], []
for i, (cx, cy) in enumerate(centres, start=1):
    X = lambda e: f"({cx})+({e})"
    Y = lambda e: f"({cy})+({e})"
    pts = [[X("-L/2"), Y("-L/2"), "h"], [X("L/2-cut"), Y("-L/2"), "h"], [X("L/2"), Y("-L/2+cut"), "h"],
           [X("L/2"), Y("L/2"), "h"], [X("-L/2+cut"), Y("L/2"), "h"], [X("-L/2"), Y("L/2-cut"), "h"],
           [X("-L/2"), Y("-L/2"), "h"]]
    patches.append(m.create_polyline(pts, cover_surface=True, close_surface=True, name=f"Patch{i}"))
    px, py = X("xf"), cy
    pin = m.create_cylinder("Z", [px, py, "0mm"], "r_pin", "h", name=f"Pin{i}", material="pec")
    hole = m.create_circle("XY", [px, py, "0mm"], "r_gap", name=f"Hole{i}")
    gap = m.create_circle("XY", [px, py, "0mm"], "r_gap", name=f"Port{i}")
    inner = m.create_circle("XY", [px, py, "0mm"], "r_pin", name=f"PinFoot{i}")
    m.subtract(gap, inner, keep_originals=False)            # annulus = the port sheet
    m.subtract(gnd, hole, keep_originals=False)              # clearance hole in the ground
    m.subtract(sub, pin, keep_originals=True)                # pin goes through the FR4
    pins.append(pin); gaps.append(gap)

hfss.assign_perfecte_to_sheets([p.name for p in patches] + [gnd.name], name="PEC_sheets")

dmm = spec["aoa_array"]["spacing_mm"]
num_centres = [(0.0, 0.0)] if MODE == "single" else [(-dmm/2, -dmm/2), (dmm/2, -dmm/2), (-dmm/2, dmm/2), (dmm/2, dmm/2)]
for i, (gap, (cx, cy)) in enumerate(zip(gaps, num_centres), start=1):
    # integration line from the pin surface to the hole edge, along +x (numbers in mm)
    x0, y0 = cx + pt["feed_from_centre_mm"], cy
    r1, r2 = 0.635, 2.05
    hfss.lumped_port(assignment=gap.name, integration_line=[[x0 + r1, y0, 0], [x0 + r2, y0, 0]],
                     impedance=50, name=f"P{i}", renormalize=True)

# radiation boundary lambda/4 away, as the HFSS "open region" wizard does
hfss.create_open_region(frequency=V["f0"].replace("MHz", "") + "MHz", boundary="Radiation")

setup = hfss.create_setup("Setup1")
setup.props["Frequency"] = V["f0"]
setup.props["MaximumPasses"] = 10
setup.props["MaxDeltaS"] = 0.02
setup.props["MinimumConvergedPasses"] = 2
setup.props["PercentRefinement"] = 20          # small steps -> stays under the student tetrahedra cap
setup.update()
hfss.create_linear_count_sweep("Setup1", "MHz", 1550, 1700, 301, name="Sweep", save_fields=False,
                               sweep_type="Interpolating")
hfss.insert_infinite_sphere(definition="Theta-Phi", theta_start=0, theta_stop=90, theta_step=2,
                            phi_start=0, phi_stop=355, phi_step=5, name="ff_sphere")
hfss.insert_infinite_sphere(definition="Theta-Phi", theta_start=-180, theta_stop=180, theta_step=2,
                            phi_start=0, phi_stop=90, phi_step=90, name="cuts")

if MODE == "single" and "--sweep" in sys.argv:
    ps = hfss.parametrics.add("cut", 4.6, 6.0, 0.2, variation_type="LinearStep", name="tune_cut_xf")
    ps.add_variation("xf", 12.5, 14.5, 0.5, variation_type="LinearStep")

hfss.save_project()
hfss.analyze_setup("Setup1", cores=4)
if MODE == "single" and "--sweep" in sys.argv:
    hfss.analyze_setup("tune_cut_xf", cores=4)

# ------------------------------------------------------------------- exports (CSV)
post = hfss.post
ports = [f"P{i}" for i in range(1, len(centres) + 1)]
sexpr = [f"dB(S({a},{b}))" for a in ports for b in ports]
post.create_report(sexpr, "Setup1 : Sweep", primary_sweep_variable="Freq", plot_name="S_dB", show=False)
post.export_report_to_csv(OUT, "S_dB")

ar_ctx = {"Theta": ["0deg"], "Phi": ["0deg"], "Freq": ["All"]}
post.create_report(["dB(AxialRatioValue)", "dB(GainRHCP)", "dB(GainLHCP)"], "Setup1 : Sweep",
                   report_category="Far Fields", context="ff_sphere", primary_sweep_variable="Freq",
                   variations=ar_ctx, plot_name="AR_gain_boresight", show=False)
post.export_report_to_csv(OUT, "AR_gain_boresight")

def excite_only(k):
    src = {f"{p}:1": ("1W" if j == k else "0W", "0deg") for j, p in enumerate(ports)}
    hfss.edit_sources(src)

ff_var = {"Freq": [V["f0"]], "Theta": ["All"], "Phi": ["All"]}
for k, p in enumerate(ports):
    excite_only(k)
    name = f"E_{p}"
    post.create_report(["re(rERHCP)", "im(rERHCP)", "dB(GainRHCP)", "dB(AxialRatioValue)"],
                       "Setup1 : LastAdaptive", report_category="Far Fields", context="ff_sphere",
                       primary_sweep_variable="Theta", variations=ff_var, plot_name=name, show=False)
    post.export_report_to_csv(OUT, name)
excite_only(0)
post.create_report(["dB(GainRHCP)", "dB(GainLHCP)", "dB(AxialRatioValue)"], "Setup1 : LastAdaptive",
                   report_category="Far Fields", context="cuts", primary_sweep_variable="Theta",
                   variations={"Freq": [V["f0"]], "Theta": ["All"], "Phi": ["All"]}, plot_name="cuts", show=False)
post.export_report_to_csv(OUT, "cuts")
hfss.save_project()
print("Exports written to", OUT)
print("Mesh size: HFSS > Results > Solution Data > Profile (check it stayed under the student limit).")
hfss.release_desktop(close_projects=False, close_desktop=False)

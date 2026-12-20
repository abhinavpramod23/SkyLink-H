# SkyLink-H Step 2e -- native AEDT-scripting port of hfss_build.py (same geometry, values, setup, exports).
# Why: on this PC Windows Application Control blocks every standalone python.exe (incl. AEDT's bundled
# CPython), so PyAEDT cannot run. This script runs inside AEDT's own interpreter instead:
#   set SKY_MODE=single|array  [SKY_PASSES=10 SKY_REFINE=20]
#   ansysedtsv.exe -ng -RunScriptAndExit hfss_build_native.py
import ScriptEnv, os, json, traceback
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")

HERE = os.environ.get("SKYLINK_DIR", r"C:\Users\pabhi\Downloads\hfss_antenna_research\skylink_hfss")
spec = json.load(open(os.path.join(HERE, "spec.json")))
pt = json.load(open(os.path.join(HERE, "patch_tuned.json")))
# optional overrides of the tuned dimensions (mm), e.g. after the HFSS retune
for _k, _e in (("L_mm", "SKY_L"), ("corner_cut_mm", "SKY_CUT"), ("feed_from_centre_mm", "SKY_XF"), ("h_mm", "SKY_H")):
    if os.environ.get(_e):
        pt[_k] = float(os.environ[_e])
MODE = os.environ.get("SKY_MODE", "single")
PASSES = int(os.environ.get("SKY_PASSES", "10"))
REFINE = int(os.environ.get("SKY_REFINE", "20"))
SEED = float(os.environ.get("SKY_SEED_MM", "0"))   # optional patch length-based mesh seed (not in the spec run)
TAG = os.environ.get("SKY_TAG", "")
# HFSS Student 2025 R2: the default (auto -> TAU) initial mesher crashes ("mesh3d: Unexpected internal software
# error") once the board is larger than ~130 mm, so the array uses the Classic initial mesher.
MESHMETHOD = os.environ.get("SKY_MESHMETHOD", "AnsoftClassic" if os.environ.get("SKY_MODE", "single") == "array" else "")
OUT = os.path.join(HERE, "hfss_out", MODE + TAG)
if not os.path.isdir(OUT):
    os.makedirs(OUT)
LOG = open(os.path.join(OUT, "log.txt"), "w")
def log(s):
    LOG.write(str(s) + "\n"); LOG.flush()
F0_MHZ = spec["f0_Hz"] / 1e6
PNAME, DNAME = "skylink_%s" % MODE, "patch_%s" % MODE

V = [
    ("f0", "%.3fMHz" % F0_MHZ),
    ("L", "%.3fmm" % pt["L_mm"]),
    ("cut", "%.3fmm" % pt["corner_cut_mm"]),
    ("xf", "%.3fmm" % pt["feed_from_centre_mm"]),
    ("h", "%.3fmm" % pt["h_mm"]),
    ("r_pin", "0.635mm"),
    ("r_gap", "2.05mm"),
    ("d", "%.1fmm" % spec["aoa_array"]["spacing_mm"]),
    ("G", "100mm" if MODE == "single" else "%.1fmm" % (spec["aoa_array"]["spacing_mm"] + 100)),
]
VD = dict(V)

try:
    oProject = oDesktop.NewProject()
    oProject.Rename(os.path.join(OUT, PNAME + ".aedt"), True)
    oProject.InsertDesign("HFSS", DNAME, "HFSS Modal Network", "")
    oDesign = oProject.SetActiveDesign(DNAME)
    for k, v in V:
        oDesign.ChangeProperty(["NAME:AllTabs", ["NAME:LocalVariableTab",
            ["NAME:PropServers", "LocalVariables"],
            ["NAME:NewProps", ["NAME:" + k, "PropType:=", "VariableProp", "UserDef:=", True, "Value:=", v]]]])
    SUBMAT = "FR4_epoxy"
    TAND = os.environ.get("SKY_TAND", "0.02")
    if os.environ.get("SKY_ER"):          # custom substrate: SKY_ER (+ SKY_TAND), e.g. Rogers RO4003C 3.55 / 0.0027
        SUBMAT = "sub_er%s_td%s" % (os.environ["SKY_ER"].replace(".", "p"), TAND.replace(".", "p"))
        oProject.GetDefinitionManager().AddMaterial(["NAME:" + SUBMAT, "CoordinateSystemType:=", "Cartesian",
            "BulkOrSurfaceType:=", 1, ["NAME:PhysicsTypes", "set:=", ["Electromagnetic"]],
            "permittivity:=", os.environ["SKY_ER"], "dielectric_loss_tangent:=", TAND])
        log("substrate material %s" % SUBMAT)
    oEditor = oDesign.SetActiveEditor("3D Modeler")
    oEditor.SetModelUnits(["NAME:Units Parameter", "Units:=", "mm", "Rescale:=", False])

    def attrs(name, mat="vacuum", solve=True, color="(143 175 143)", transp=0.0):
        return ["NAME:Attributes", "Name:=", name, "Flags:=", "", "Color:=", color,
                "Transparency:=", transp, "PartCoordinateSystem:=", "Global", "UDMId:=", "",
                "MaterialValue:=", "\"%s\"" % mat, "SurfaceMaterialValue:=", "\"\"",
                "SolveInside:=", solve, "IsMaterialEditable:=", True,
                "UseMaterialAppearance:=", False, "IsLightweight:=", False]
    def subtract(blank, tool, keep):
        oEditor.Subtract(["NAME:Selections", "Blank Parts:=", blank, "Tool Parts:=", tool],
                         ["NAME:SubtractParameters", "KeepOriginals:=", keep])
    def circle(name, x, y, r):
        oEditor.CreateCircle(["NAME:CircleParameters", "IsCovered:=", True, "XCenter:=", x, "YCenter:=", y,
            "ZCenter:=", "0mm", "Radius:=", r, "WhichAxis:=", "Z", "NumSegments:=", "0"], attrs(name))

    centres = [("0mm", "0mm")] if MODE == "single" else \
        [("-d/2", "-d/2"), ("d/2", "-d/2"), ("-d/2", "d/2"), ("d/2", "d/2")]
    # optional subset of array elements (e.g. SKY_ELEMS=1: one element on the full array board)
    ELEMS = [int(e) for e in os.environ.get("SKY_ELEMS", "1,2,3,4").split(",")]
    if MODE == "array":
        centres = [c for j, c in enumerate(centres, 1) if j in ELEMS]
    oEditor.CreateBox(["NAME:BoxParameters", "XPosition:=", "-G/2", "YPosition:=", "-G/2", "ZPosition:=", "0mm",
        "XSize:=", "G", "YSize:=", "G", "ZSize:=", "h"], attrs("FR4", SUBMAT, True, "(0 128 64)", 0.6))
    oEditor.CreateRectangle(["NAME:RectangleParameters", "IsCovered:=", True, "XStart:=", "-G/2",
        "YStart:=", "-G/2", "ZStart:=", "0mm", "Width:=", "G", "Height:=", "G", "WhichAxis:=", "Z"],
        attrs("GND", color="(255 128 64)"))
    patches = []
    for i, (cx, cy) in enumerate(centres, start=1):
        X = lambda e: "(%s)+(%s)" % (cx, e)
        Y = lambda e: "(%s)+(%s)" % (cy, e)
        pts = [[X("-L/2"), Y("-L/2")], [X("L/2-cut"), Y("-L/2")], [X("L/2"), Y("-L/2+cut")],
               [X("L/2"), Y("L/2")], [X("-L/2+cut"), Y("L/2")], [X("-L/2"), Y("L/2-cut")],
               [X("-L/2"), Y("-L/2")]]
        oEditor.CreatePolyline(["NAME:PolylineParameters", "IsPolylineCovered:=", True,
            "IsPolylineClosed:=", True,
            ["NAME:PolylinePoints"] + [["NAME:PLPoint", "X:=", a, "Y:=", b, "Z:=", "h"] for a, b in pts],
            ["NAME:PolylineSegments"] + [["NAME:PLSegment", "SegmentType:=", "Line", "StartIndex:=", j,
                                          "NoOfPoints:=", 2] for j in range(len(pts) - 1)],
            ["NAME:PolylineXSection", "XSectionType:=", "None", "XSectionOrient:=", "Auto",
             "XSectionWidth:=", "0mm", "XSectionTopWidth:=", "0mm", "XSectionHeight:=", "0mm",
             "XSectionNumSegments:=", "0", "XSectionBendType:=", "Corner"]],
            attrs("Patch%d" % i, color="(255 128 0)"))
        patches.append("Patch%d" % i)
        px, py = X("xf"), cy
        oEditor.CreateCylinder(["NAME:CylinderParameters", "XCenter:=", px, "YCenter:=", py, "ZCenter:=", "0mm",
            "Radius:=", "r_pin", "Height:=", "h", "WhichAxis:=", "Z", "NumSides:=", "0"],
            attrs("Pin%d" % i, "pec", False, "(255 215 0)"))
        circle("Hole%d" % i, px, py, "r_gap")
        circle("Port%d" % i, px, py, "r_gap")
        circle("PinFoot%d" % i, px, py, "r_pin")
        subtract("Port%d" % i, "PinFoot%d" % i, False)      # annulus = the port sheet
        subtract("GND", "Hole%d" % i, False)                # clearance hole in the ground
        subtract("FR4", "Pin%d" % i, True)                  # pin goes through the FR4
    log("geometry ok: " + ",".join(oEditor.GetObjectsInGroup("Solids")) + " | " +
        ",".join(oEditor.GetObjectsInGroup("Sheets")))

    oB = oDesign.GetModule("BoundarySetup")
    oB.AssignPerfectE(["NAME:PEC_sheets", "Objects:=", patches + ["GND"], "InfGroundPlane:=", False])
    dmm = spec["aoa_array"]["spacing_mm"]
    num_centres = [(0.0, 0.0)] if MODE == "single" else \
        [(-dmm / 2, -dmm / 2), (dmm / 2, -dmm / 2), (-dmm / 2, dmm / 2), (dmm / 2, dmm / 2)]
    if MODE == "array":
        num_centres = [c for j, c in enumerate(num_centres, 1) if j in ELEMS]
    for i, (cx, cy) in enumerate(num_centres, start=1):
        x0, y0 = cx + pt["feed_from_centre_mm"], cy
        r1, r2 = 0.635, 2.05
        mmv = lambda v: "%.6fmm" % v
        oB.AssignLumpedPort(["NAME:P%d" % i, "Objects:=", ["Port%d" % i], "RenormalizeAllTerminals:=", True,
            "DoDeembed:=", False,
            ["NAME:Modes", ["NAME:Mode1", "ModeNum:=", 1, "UseIntLine:=", True,
                ["NAME:IntLine", "Start:=", [mmv(x0 + r1), mmv(y0), "0mm"], "End:=", [mmv(x0 + r2), mmv(y0), "0mm"]],
                "AlignmentGroup:=", 0, "CharImp:=", "Zpi", "RenormImp:=", "50ohm"]],
            "ShowReporterFilter:=", False, "ReporterFilter:=", [True],
            "Impedance:=", "50ohm"])
    oDesign.GetModule("ModelSetup").CreateOpenRegion(["NAME:Settings", "OpFreq:=", "%.3fMHz" % F0_MHZ,
        "Boundary:=", "Radiation", "ApplyInfiniteGP:=", False])
    log("boundaries ok; objects now: " + ",".join(oEditor.GetObjectsInGroup("Solids")))

    if SEED > 0:
        oDesign.GetModule("MeshSetup").AssignLengthOp(["NAME:Seed_patch", "RefineInside:=", False, "Enabled:=", True,
            "Objects:=", patches, "RestrictElem:=", False, "NumMaxElem:=", "1000", "RestrictLength:=", True,
            "MaxLength:=", "%gmm" % SEED])
        log("mesh seed: length op %g mm on patches" % SEED)
    if MESHMETHOD:
        oDesign.GetModule("MeshSetup").InitialMeshSettings(["NAME:MeshSettings",
            ["NAME:GlobalSurfApproximation", "CurvedSurfaceApproxChoice:=", "UseSlider", "SliderMeshSettings:=", 5],
            ["NAME:GlobalCurvilinear", "Apply:=", False], ["NAME:GlobalModelRes", "UseAutoLength:=", True],
            "MeshMethod:=", MESHMETHOD, "UseLegacyFaceterForTauVolumeMesh:=", False, "DynamicSurfaceResolution:=", False,
            "UseFlexMeshingForTAUvolumeMesh:=", False, "UseAlternativeMeshMethodsAsFallBack:=", True,
            "AllowPhiForLayeredGeometry:=", False])
        log("initial mesh method " + MESHMETHOD)
    oA = oDesign.GetModule("AnalysisSetup")
    oA.InsertSetup("HfssDriven", ["NAME:Setup1", "SolveType:=", "Single", "Frequency:=", VD["f0"],
        "MaxDeltaS:=", 0.02, "MaximumPasses:=", PASSES, "MinimumPasses:=", 1, "MinimumConvergedPasses:=", 2,
        "PercentRefinement:=", REFINE, "IsEnabled:=", True, "BasisOrder:=", 1, "DoLambdaRefine:=", True,
        "DoMaterialLambda:=", True, "SetLambdaTarget:=", False, "Target:=", 0.3333,
        "UseMaxTetIncrease:=", False, "PortAccuracy:=", 2, "UseABCOnPort:=", False,
        "SetPortMinMaxTri:=", False, "UseDomains:=", False, "UseIterativeSolver:=", False,
        "SaveRadFieldsOnly:=", False, "SaveAnyFields:=", True])
    def sweep(name, typ, start, stop, n, radf):
        oA.InsertFrequencySweep("Setup1", ["NAME:" + name, "IsEnabled:=", True, "RangeType:=", "LinearCount",
            "RangeStart:=", start, "RangeEnd:=", stop, "RangeCount:=", n, "Type:=", typ,
            "SaveFields:=", radf, "SaveRadFields:=", radf, "InterpTolerance:=", 0.5, "InterpMaxSolns:=", 250,
            "InterpMinSolns:=", 0, "InterpMinSubranges:=", 1, "ExtrapToDC:=", False, "InterpUseS:=", True,
            "InterpUsePortImped:=", False, "InterpUsePropConst:=", True, "UseDerivativeConvergence:=", False,
            "InterpDerivTolerance:=", 0.2, "UseFullBasis:=", True, "EnforcePassivity:=", True,
            "PassivityErrorTolerance:=", 0.0001])
    sweep("Sweep", "Interpolating", "1550MHz", "1700MHz", 301, False)
    oR = oDesign.GetModule("RadField")
    oR.InsertInfiniteSphereSetup(["NAME:ff_sphere", "UseCustomRadiationSurface:=", False, "CSDefinition:=", "Theta-Phi",
        "Polarization:=", "Linear", "ThetaStart:=", "0deg", "ThetaStop:=", "90deg", "ThetaStep:=", "2deg",
        "PhiStart:=", "0deg", "PhiStop:=", "355deg", "PhiStep:=", "5deg", "UseLocalCS:=", False])
    oR.InsertInfiniteSphereSetup(["NAME:cuts", "UseCustomRadiationSurface:=", False, "CSDefinition:=", "Theta-Phi",
        "Polarization:=", "Linear", "ThetaStart:=", "-180deg", "ThetaStop:=", "180deg", "ThetaStep:=", "2deg",
        "PhiStart:=", "0deg", "PhiStop:=", "90deg", "PhiStep:=", "90deg", "UseLocalCS:=", False])
    oProject.Save()
    log("setup ok (passes %d, refine %d)" % (PASSES, REFINE))

    oDesign.Analyze("Setup1")
    oProject.Save()
    log("solve ok")
    try:
        oDesign.ExportConvergence("Setup1", "", os.path.join(OUT, "convergence.conv"))
    except Exception:
        log("convergence export failed: " + traceback.format_exc())

    oRep = oDesign.GetModule("ReportSetup")
    VARF = sum([[k + ":=", ["Nominal"]] for k, _ in V], [])
    ports = ["P%d" % i for i in range(1, len(centres) + 1)]
    def export(name):
        oRep.ExportToFile(name, os.path.join(OUT, name + ".csv"))
    def nrows(name):
        p = os.path.join(OUT, name + ".csv")
        return sum(1 for _ in open(p)) - 1 if os.path.isfile(p) else -1

    sexpr = ["dB(S(%s,%s))" % (a, b) for a in ports for b in ports]
    oRep.CreateReport("S_dB", "Modal Solution Data", "Rectangular Plot", "Setup1 : Sweep",
        ["Domain:=", "Sweep"], ["Freq:=", ["All"]] + VARF,
        ["X Component:=", "Freq", "Y Component:=", sexpr])
    export("S_dB"); log("S_dB rows %d" % nrows("S_dB"))

    ar_expr = ["dB(AxialRatioValue)", "dB(GainRHCP)", "dB(GainLHCP)"]
    def ar_report(sol):
        try:
            oRep.DeleteReports(["AR_gain_boresight"])
        except Exception:
            pass
        oRep.CreateReport("AR_gain_boresight", "Far Fields", "Rectangular Plot", sol,
            ["Context:=", "ff_sphere"], ["Freq:=", ["All"], "Theta:=", ["0deg"], "Phi:=", ["0deg"]] + VARF,
            ["Primary Sweep:=", "Freq", "X Component:=", "Freq", "Y Component:=", ar_expr])
        export("AR_gain_boresight")
    ok = False
    try:
        ar_report("Setup1 : Sweep"); ok = nrows("AR_gain_boresight") > 0
    except Exception:
        log("AR on interpolating sweep failed: " + traceback.format_exc().splitlines()[-1])
    if not ok:
        # Interpolating sweep stores no radiated fields -> add a discrete in-band sweep that does.
        ff = os.environ.get("SKY_FF", "1606,1636,31").split(",")
        log("adding discrete far-field sweep SweepFF %s-%s MHz, %s pts" % tuple(ff))
        sweep("SweepFF", "Discrete", ff[0] + "MHz", ff[1] + "MHz", int(ff[2]), True)
        oDesign.Analyze("Setup1 : SweepFF"); oProject.Save()
        ar_report("Setup1 : SweepFF")
    log("AR rows %d" % nrows("AR_gain_boresight"))

    oSol = oDesign.GetModule("Solutions")
    def excite_only(k):
        oSol.EditSources([["IncludePortPostProcessing:=", False, "SpecifySystemPower:=", False]] +
            [["Name:=", "%s:1" % p, "Magnitude:=", "1W" if j == k else "0W", "Phase:=", "0deg"]
             for j, p in enumerate(ports)])
    for k, p in enumerate(ports):
        excite_only(k)
        name = "E_%s" % p
        oRep.CreateReport(name, "Far Fields", "Rectangular Plot", "Setup1 : LastAdaptive",
            ["Context:=", "ff_sphere"], ["Theta:=", ["All"], "Phi:=", ["All"], "Freq:=", [VD["f0"]]] + VARF,
            ["Primary Sweep:=", "Theta", "X Component:=", "Theta",
             "Y Component:=", ["re(rERHCP)", "im(rERHCP)", "dB(GainRHCP)", "dB(AxialRatioValue)"]])
        export(name); log("%s rows %d" % (name, nrows(name)))
    excite_only(0)
    oRep.CreateReport("cuts", "Far Fields", "Rectangular Plot", "Setup1 : LastAdaptive",
        ["Context:=", "cuts"], ["Theta:=", ["All"], "Phi:=", ["All"], "Freq:=", [VD["f0"]]] + VARF,
        ["Primary Sweep:=", "Theta", "X Component:=", "Theta",
         "Y Component:=", ["dB(GainRHCP)", "dB(GainLHCP)", "dB(AxialRatioValue)"]])
    export("cuts"); log("cuts rows %d" % nrows("cuts"))
    oProject.Save()
    log("done; exports written to " + OUT)
except Exception:
    log("FATAL: " + traceback.format_exc())
    try:
        for msg in oDesktop.GetMessages(PNAME, DNAME, 0):
            log("MSG " + str(msg))
    except Exception:
        log("no messages")
    try:
        oProject.Save()
    except Exception:
        pass
LOG.close()

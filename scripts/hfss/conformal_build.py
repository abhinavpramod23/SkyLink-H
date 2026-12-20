# SkyLink-H Step 3 -- conformal RHCP Iridium patch on the rocket body tube (native AEDT script).
#   Body tube 98 mm OD (fibreglass wall 2 mm, er 4.5), PEC motor casing 54 mm OD inside, 250 mm section.
#   Patch on flexible RT/duroid 5880 (er 2.2, tand 0.0009, 0.787 mm) wrapped on the tube; its own ground =
#   inner face of the substrate sector. Patch centred at phi=0 (global +X), tube axis = global Z (nose = +Z).
#   Patch local frame: u (feed axis) = +Z, v = -Y, normal = +X  -> same RHCP sense as the flat design.
#   env: CF_L CF_CUT CF_XF CF_G (ground arc/length mm) CF_TAG CF_PASSES CF_REFINE CF_SEED CF_FF="1570,1670,51"
#   ansysedtsv.exe -ng -RunScriptAndExit conformal_build.py
import ScriptEnv, os, math, traceback
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
HERE = os.environ.get("SKYLINK_DIR", r"C:\Users\pabhi\Downloads\hfss_antenna_research\skylink_hfss")
E = os.environ.get
TAG = E("CF_TAG", "")
OUT = os.path.join(HERE, "hfss_out", "conformal" + TAG)
if not os.path.isdir(OUT):
    os.makedirs(OUT)
LOG = open(os.path.join(OUT, "log.txt"), "w")
def log(s):
    LOG.write(str(s) + "\n"); LOG.flush()
PASSES, REFINE, SEED = int(E("CF_PASSES", "15")), int(E("CF_REFINE", "20")), float(E("CF_SEED", "3"))
F0 = "1621.250MHz"
R_TUBE_O, WALL, R_MOTOR = 49.0, 2.0, 27.0
LT = float(E("CF_LT", "250"))
H = float(E("CF_H", "0.787"))
RG, RP = R_TUBE_O, R_TUBE_O + H                           # ground (substrate inner face), patch radius
G = float(E("CF_G", "100"))                               # substrate/ground: G arc length x G along the axis
GAP = 0.2                                                 # lumped gap-port height at the bottom of the pin
XF = float(E("CF_XF", "10"))
V = [("f0", F0), ("L", E("CF_L", "62.2") + "mm"), ("Lv", (E("CF_LV") or E("CF_L", "62.2")) + "mm"), ("cut", E("CF_CUT", "4.0") + "mm"), ("xf", "%gmm" % XF),
     ("r_pin", "0.635mm")]
VD = dict(V)
PNAME, DNAME = "skylink_conformal", "patch_conformal"
try:
    oProject = oDesktop.NewProject()
    oProject.Rename(os.path.join(OUT, PNAME + ".aedt"), True)
    oProject.InsertDesign("HFSS", DNAME, "HFSS Modal Network", "")
    oDesign = oProject.SetActiveDesign(DNAME)
    for k, v in V:
        oDesign.ChangeProperty(["NAME:AllTabs", ["NAME:LocalVariableTab", ["NAME:PropServers", "LocalVariables"],
            ["NAME:NewProps", ["NAME:" + k, "PropType:=", "VariableProp", "UserDef:=", True, "Value:=", v]]]])
    dm = oProject.GetDefinitionManager()
    for name, er, td in (("RT5880", "2.2", "0.0009"), ("fibreglass", "4.5", "0.02")):
        dm.AddMaterial(["NAME:" + name, "CoordinateSystemType:=", "Cartesian", "BulkOrSurfaceType:=", 1,
            ["NAME:PhysicsTypes", "set:=", ["Electromagnetic"]], "permittivity:=", er, "dielectric_loss_tangent:=", td])
    oEditor = oDesign.SetActiveEditor("3D Modeler")
    oEditor.SetModelUnits(["NAME:Units Parameter", "Units:=", "mm", "Rescale:=", False])
    mm = lambda v: "%.6fmm" % v
    def attrs(name, mat="vacuum", solve=True, color="(143 175 143)", transp=0.0):
        return ["NAME:Attributes", "Name:=", name, "Flags:=", "", "Color:=", color, "Transparency:=", transp,
                "PartCoordinateSystem:=", "Global", "UDMId:=", "", "MaterialValue:=", "\"%s\"" % mat,
                "SurfaceMaterialValue:=", "\"\"", "SolveInside:=", solve, "IsMaterialEditable:=", True,
                "UseMaterialAppearance:=", False, "IsLightweight:=", False]
    def cyl(name, r, z0, hgt, mat="vacuum", solve=True, color="(143 175 143)", tr=0.0):
        oEditor.CreateCylinder(["NAME:CylinderParameters", "XCenter:=", "0mm", "YCenter:=", "0mm", "ZCenter:=", mm(z0),
            "Radius:=", mm(r), "Height:=", mm(hgt), "WhichAxis:=", "Z", "NumSides:=", "0"], attrs(name, mat, solve, color, tr))
    def subtract(blank, tool, keep):
        oEditor.Subtract(["NAME:Selections", "Blank Parts:=", blank, "Tool Parts:=", tool],
                         ["NAME:SubtractParameters", "KeepOriginals:=", keep])
    def polyline(name, pts, covered=True, a=None):
        oEditor.CreatePolyline(["NAME:PolylineParameters", "IsPolylineCovered:=", covered, "IsPolylineClosed:=", True,
            ["NAME:PolylinePoints"] + [["NAME:PLPoint", "X:=", x, "Y:=", y, "Z:=", z] for x, y, z in pts],
            ["NAME:PolylineSegments"] + [["NAME:PLSegment", "SegmentType:=", "Line", "StartIndex:=", j,
                                          "NoOfPoints:=", 2] for j in range(len(pts) - 1)],
            ["NAME:PolylineXSection", "XSectionType:=", "None", "XSectionOrient:=", "Auto", "XSectionWidth:=", "0mm",
             "XSectionTopWidth:=", "0mm", "XSectionHeight:=", "0mm", "XSectionNumSegments:=", "0",
             "XSectionBendType:=", "Corner"]], a or attrs(name))

    # rocket: PEC motor casing + fibreglass body-tube wall (250 mm section centred on the patch)
    cyl("Motor", R_MOTOR, -LT / 2, LT, "pec", False, "(128 128 128)")
    cyl("Tube", R_TUBE_O, -LT / 2, LT, "fibreglass", True, "(230 230 200)", 0.5)
    cyl("TubeIn", R_TUBE_O - WALL, -LT / 2, LT)
    subtract("Tube", "TubeIn", False)
    # substrate sector RG..RP, arc G at RG, length G along Z
    al = (G / 2.0) / RG
    cyl("Sub", RP, -G / 2, G, "RT5880", True, "(0 128 64)", 0.4)
    cyl("SubIn", RG, -G / 2, G)
    subtract("Sub", "SubIn", False)
    Rb = 2 * RP
    polyline("Wedge", [(mm(0), mm(0), mm(-G / 2)), (mm(Rb * math.cos(al)), mm(-Rb * math.sin(al)), mm(-G / 2)),
                       (mm(Rb * math.cos(al)), mm(Rb * math.sin(al)), mm(-G / 2)), (mm(0), mm(0), mm(-G / 2))])
    oEditor.SweepAlongVector(["NAME:Selections", "Selections:=", "Wedge", "NewPartsModelFlag:=", "Model"],
        ["NAME:VectorSweepParameters", "DraftAngle:=", "0deg", "DraftType:=", "Round", "CheckFaceFaceIntersection:=", False,
         "SweepVectorX:=", "0mm", "SweepVectorY:=", "0mm", "SweepVectorZ:=", mm(G)])
    oEditor.Intersect(["NAME:Selections", "Selections:=", "Sub,Wedge"], ["NAME:IntersectParameters", "KeepOriginals:=", False])
    # patch: corner-cut square drawn in the tangent plane X=RP (u->Z, v->-Y), then wrapped onto the substrate
    uv = [("-L/2", "-Lv/2"), ("L/2-cut", "-Lv/2"), ("L/2", "-Lv/2+cut"), ("L/2", "Lv/2"), ("-L/2+cut", "Lv/2"),
          ("-L/2", "Lv/2-cut"), ("-L/2", "-Lv/2")]   # L along the tube axis, Lv around the circumference
    wrapped = True
    try:
        polyline("Patch", [(mm(RP), "-(%s)" % v, u) for u, v in uv], True, attrs("Patch", color="(255 128 0)"))
        oEditor.WrapSheet(["NAME:Selections", "Selections:=", "Patch,Sub"], ["NAME:WrapSheetParameters", "Imprinted:=", False])
        log("patch wrapped onto substrate (WrapSheet)")
    except Exception:
        wrapped = False
        log("WrapSheet failed -> projected thin patch: " + traceback.format_exc().splitlines()[-1])
        for o in ("Patch",):
            try:
                oEditor.Delete(["NAME:Selections", "Selections:=", o])
            except Exception:
                pass
        polyline("Patch", [("0mm", "-%gmm*sin((%s)/%gmm)" % (RP, v, RP), u) for u, v in uv], True,
                 attrs("Patch", "pec", False, "(255 128 0)"))
        oEditor.SweepAlongVector(["NAME:Selections", "Selections:=", "Patch", "NewPartsModelFlag:=", "Model"],
            ["NAME:VectorSweepParameters", "DraftAngle:=", "0deg", "DraftType:=", "Round",
             "CheckFaceFaceIntersection:=", False, "SweepVectorX:=", mm(RP + 1), "SweepVectorY:=", "0mm", "SweepVectorZ:=", "0mm"])
        cyl("PShell", RP + 0.05, -G, 2 * G); cyl("PShellIn", RP, -G, 2 * G)
        subtract("PShell", "PShellIn", False)
        oEditor.Intersect(["NAME:Selections", "Selections:=", "Patch,PShell"], ["NAME:IntersectParameters", "KeepOriginals:=", False])
    # probe: radial pin from RG+GAP to RP at (Y=0, Z=xf); gap port in the Y=0 plane between ground and pin
    oEditor.CreateCylinder(["NAME:CylinderParameters", "XCenter:=", mm(RG + GAP), "YCenter:=", "0mm", "ZCenter:=", "xf",
        "Radius:=", "r_pin", "Height:=", mm(RP - RG - GAP), "WhichAxis:=", "X", "NumSides:=", "0"],
        attrs("Pin", "pec", False, "(255 215 0)"))
    subtract("Sub", "Pin", True)
    if not wrapped:   # flat pin top pokes ~4 um into the curved thin patch -> merge the two PEC parts
        oEditor.Unite(["NAME:Selections", "Selections:=", "Patch,Pin"], ["NAME:UniteParameters", "KeepOriginals:=", False])
    oEditor.CreateRectangle(["NAME:RectangleParameters", "IsCovered:=", True, "XStart:=", mm(RG), "YStart:=", "0mm",
        "ZStart:=", "xf-r_pin", "Width:=", "2*r_pin", "Height:=", mm(GAP), "WhichAxis:=", "Y"], attrs("Port"))
    log("geometry ok: " + ",".join(oEditor.GetObjectsInGroup("Solids")) + " | " + ",".join(oEditor.GetObjectsInGroup("Sheets")))

    oB = oDesign.GetModule("BoundarySetup")
    gface = oEditor.GetFaceByPosition(["NAME:FaceParameters", "BodyName:=", "Sub",
        "XPosition:=", mm(RG * math.cos(0.3)), "YPosition:=", mm(RG * math.sin(0.3)), "ZPosition:=", mm(-G / 4)])
    log("ground face id %s" % gface)
    oB.AssignPerfectE(["NAME:GND", "Faces:=", [gface], "InfGroundPlane:=", False])
    if wrapped:
        oB.AssignPerfectE(["NAME:PatchPEC", "Objects:=", ["Patch"], "InfGroundPlane:=", False])
    oB.AssignLumpedPort(["NAME:P1", "Objects:=", ["Port"], "RenormalizeAllTerminals:=", True, "DoDeembed:=", False,
        ["NAME:Modes", ["NAME:Mode1", "ModeNum:=", 1, "UseIntLine:=", True,
            ["NAME:IntLine", "Start:=", [mm(RG), "0mm", mm(XF)], "End:=", [mm(RG + GAP), "0mm", mm(XF)]],
            "AlignmentGroup:=", 0, "CharImp:=", "Zpi", "RenormImp:=", "50ohm"]],
        "ShowReporterFilter:=", False, "ReporterFilter:=", [True], "Impedance:=", "50ohm"])
    oDesign.GetModule("ModelSetup").CreateOpenRegion(["NAME:Settings", "OpFreq:=", F0, "Boundary:=", "Radiation",
        "ApplyInfiniteGP:=", False])
    # far-field CS: local z = patch normal (+X), local x = rocket axis (+Z, nose), local y = -Y
    oEditor.CreateRelativeCS(["NAME:RelativeCSParameters", "Mode:=", "Axis/Position", "OriginX:=", mm(RP),
        "OriginY:=", "0mm", "OriginZ:=", "0mm", "XAxisXvec:=", "0mm", "XAxisYvec:=", "0mm", "XAxisZvec:=", "1mm",
        "YAxisXvec:=", "0mm", "YAxisYvec:=", "-1mm", "YAxisZvec:=", "0mm"], ["NAME:Attributes", "Name:=", "CS_patch"])
    oEditor.SetWCS(["NAME:SetWCS Parameter", "Working Coordinate System:=", "Global", "RegionDepCSOk:=", False])
    log("boundaries ok")
    ms = oDesign.GetModule("MeshSetup")
    if SEED > 0: ms.AssignLengthOp(["NAME:Seed_patch", "RefineInside:=", False, "Enabled:=", True, "Objects:=", ["Patch"],
        "RestrictElem:=", False, "NumMaxElem:=", "1000", "RestrictLength:=", True, "MaxLength:=", "%gmm" % SEED])
    ms.InitialMeshSettings(["NAME:MeshSettings",
        ["NAME:GlobalSurfApproximation", "CurvedSurfaceApproxChoice:=", "UseSlider", "SliderMeshSettings:=", 5],
        ["NAME:GlobalCurvilinear", "Apply:=", False], ["NAME:GlobalModelRes", "UseAutoLength:=", True],
        "MeshMethod:=", "AnsoftClassic", "UseLegacyFaceterForTauVolumeMesh:=", False, "DynamicSurfaceResolution:=", False,
        "UseFlexMeshingForTAUvolumeMesh:=", False, "UseAlternativeMeshMethodsAsFallBack:=", True,
        "AllowPhiForLayeredGeometry:=", False])
    oA = oDesign.GetModule("AnalysisSetup")
    oA.InsertSetup("HfssDriven", ["NAME:Setup1", "SolveType:=", "Single", "Frequency:=", F0,
        "MaxDeltaS:=", 0.02, "MaximumPasses:=", PASSES, "MinimumPasses:=", 1, "MinimumConvergedPasses:=", 2,
        "PercentRefinement:=", REFINE, "IsEnabled:=", True, "BasisOrder:=", 1, "DoLambdaRefine:=", True,
        "DoMaterialLambda:=", True, "SetLambdaTarget:=", False, "Target:=", 0.3333, "UseMaxTetIncrease:=", False,
        "PortAccuracy:=", 2, "UseABCOnPort:=", False, "SetPortMinMaxTri:=", False, "UseDomains:=", False,
        "UseIterativeSolver:=", False, "SaveRadFieldsOnly:=", False, "SaveAnyFields:=", True])
    def sweep(name, typ, start, stop, n, radf):
        oA.InsertFrequencySweep("Setup1", ["NAME:" + name, "IsEnabled:=", True, "RangeType:=", "LinearCount",
            "RangeStart:=", start, "RangeEnd:=", stop, "RangeCount:=", n, "Type:=", typ, "SaveFields:=", radf,
            "SaveRadFields:=", radf, "InterpTolerance:=", 0.5, "InterpMaxSolns:=", 250, "InterpMinSolns:=", 0,
            "InterpMinSubranges:=", 1, "ExtrapToDC:=", False, "InterpUseS:=", True, "InterpUsePortImped:=", False,
            "InterpUsePropConst:=", True, "UseDerivativeConvergence:=", False, "InterpDerivTolerance:=", 0.2,
            "UseFullBasis:=", True, "EnforcePassivity:=", True, "PassivityErrorTolerance:=", 0.0001])
    sweep("Sweep", "Interpolating", "1550MHz", "1700MHz", 301, False)
    ff = E("CF_FF", "1570,1670,51").split(",")
    sweep("SweepFF", "Discrete", ff[0] + "MHz", ff[1] + "MHz", int(ff[2]), True)
    oR = oDesign.GetModule("RadField")
    def sphere(name, t0, t1, ts, p0, p1, ps):
        oR.InsertInfiniteSphereSetup(["NAME:" + name, "UseCustomRadiationSurface:=", False, "CSDefinition:=", "Theta-Phi",
            "Polarization:=", "Linear", "ThetaStart:=", t0, "ThetaStop:=", t1, "ThetaStep:=", ts,
            "PhiStart:=", p0, "PhiStop:=", p1, "PhiStep:=", ps, "UseLocalCS:=", True, "CoordSystem:=", "CS_patch"])
    sphere("ff_sphere", "0deg", "90deg", "2deg", "0deg", "355deg", "5deg")      # same name/context as flat designs
    sphere("full", "0deg", "180deg", "5deg", "0deg", "355deg", "5deg")
    sphere("cuts", "-180deg", "180deg", "2deg", "0deg", "90deg", "90deg")
    oProject.Save()
    log("setup ok (passes %d, refine %d, seed %g)" % (PASSES, REFINE, SEED))
    oDesign.Analyze("Setup1"); oProject.Save(); log("solve ok")
    try:
        oDesign.ExportConvergence("Setup1", "", os.path.join(OUT, "convergence.conv"))
    except Exception:
        log("convergence export failed")
    oDesign.Analyze("Setup1 : Sweep"); oDesign.Analyze("Setup1 : SweepFF"); oProject.Save()
    oRep = oDesign.GetModule("ReportSetup")
    VARF = sum([[k + ":=", ["Nominal"]] for k, _ in V], [])
    def export(name):
        oRep.ExportToFile(name, os.path.join(OUT, name + ".csv"))
    oRep.CreateReport("S_dB", "Modal Solution Data", "Rectangular Plot", "Setup1 : Sweep", ["Domain:=", "Sweep"],
        ["Freq:=", ["All"]] + VARF, ["X Component:=", "Freq", "Y Component:=", ["dB(S(P1,P1))"]])
    export("S_dB")
    oRep.CreateReport("AR_gain_boresight", "Far Fields", "Rectangular Plot", "Setup1 : SweepFF", ["Context:=", "ff_sphere"],
        ["Freq:=", ["All"], "Theta:=", ["0deg"], "Phi:=", ["0deg"]] + VARF,
        ["Primary Sweep:=", "Freq", "X Component:=", "Freq",
         "Y Component:=", ["dB(AxialRatioValue)", "dB(GainRHCP)", "dB(GainLHCP)"]])
    export("AR_gain_boresight")
    oRep.CreateReport("cuts", "Far Fields", "Rectangular Plot", "Setup1 : LastAdaptive", ["Context:=", "cuts"],
        ["Theta:=", ["All"], "Phi:=", ["All"], "Freq:=", [F0]] + VARF,
        ["Primary Sweep:=", "Theta", "X Component:=", "Theta",
         "Y Component:=", ["dB(GainRHCP)", "dB(GainLHCP)", "dB(GainTotal)", "dB(AxialRatioValue)"]])
    export("cuts")
    oRep.CreateReport("full_sphere", "Far Fields", "Rectangular Plot", "Setup1 : LastAdaptive", ["Context:=", "full"],
        ["Theta:=", ["All"], "Phi:=", ["All"], "Freq:=", [F0]] + VARF,
        ["Primary Sweep:=", "Theta", "X Component:=", "Theta",
         "Y Component:=", ["dB(GainTotal)", "dB(GainRHCP)", "dB(RealizedGainTotal)"]])
    export("full_sphere")
    oProject.Save()
    log("done; exports written to " + OUT)
except Exception:
    log("FATAL: " + traceback.format_exc())
    try:
        for msg in oDesktop.GetMessages(PNAME, DNAME, 0)[-15:]:
            log("MSG " + str(msg))
    except Exception:
        pass
    try:
        oProject.Save()
    except Exception:
        pass
LOG.close()

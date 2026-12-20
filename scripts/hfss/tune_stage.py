# Parametric tuning stage on hfss_out\single_meshseed\skylink_single_meshseed_tune.aedt (converged mesh-seeded patch).
#   set TUNE_VAR=L|cut|xf  TUNE_DATA="LIN 43.4mm 44mm 0.2mm"  TUNE_SET="L=43.7mm;cut=5.3mm"  (nominal values to fix first)
#   ansysedtsv.exe -ng -RunScriptAndExit tune_stage.py
import ScriptEnv, os, traceback
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
HERE = os.environ.get("SKYLINK_DIR", r"C:\Users\pabhi\Downloads\hfss_antenna_research\skylink_hfss")
PROJ = os.environ.get("TUNE_PROJ") or os.path.join(HERE, r"hfss_out\single_meshseed\skylink_single_meshseed_tune.aedt")
DESIGN = os.environ.get("TUNE_DESIGN", "patch_single")
PNAME = os.path.splitext(os.path.basename(PROJ))[0]
VAR = os.environ["TUNE_VAR"]; DATA = os.environ["TUNE_DATA"]
SETS = [kv.split("=") for kv in os.environ.get("TUNE_SET", "").split(";") if "=" in kv]
OUT = os.environ.get("TUNE_OUT") or os.path.join(HERE, "hfss_out", "tune")
if not os.path.isdir(OUT):
    os.makedirs(OUT)
LOG = open(os.path.join(OUT, "stage_%s.log" % VAR), "w")
def log(s):
    LOG.write(str(s) + "\n"); LOG.flush()
VARS = os.environ.get("TUNE_VARS", "f0,L,cut,xf,h,r_pin,r_gap,d,G").split(",")
try:
    oProject = oDesktop.OpenProject(PROJ)
    oDesign = oProject.SetActiveDesign(DESIGN)
    for k, v in SETS:
        oDesign.ChangeProperty(["NAME:AllTabs", ["NAME:LocalVariableTab", ["NAME:PropServers", "LocalVariables"],
            ["NAME:ChangedProps", ["NAME:" + k, "Value:=", v]]]])
        log("set %s = %s" % (k, v))
    if os.environ.get("TUNE_MESH"):
        oDesign.GetModule("MeshSetup").InitialMeshSettings(["NAME:MeshSettings",
            ["NAME:GlobalSurfApproximation", "CurvedSurfaceApproxChoice:=", "UseSlider", "SliderMeshSettings:=", 5],
            ["NAME:GlobalCurvilinear", "Apply:=", False], ["NAME:GlobalModelRes", "UseAutoLength:=", True],
            "MeshMethod:=", os.environ["TUNE_MESH"], "UseLegacyFaceterForTauVolumeMesh:=", False, "DynamicSurfaceResolution:=", False,
            "UseFlexMeshingForTAUvolumeMesh:=", False, "UseAlternativeMeshMethodsAsFallBack:=", True, "AllowPhiForLayeredGeometry:=", False])
        log("mesh method " + os.environ["TUNE_MESH"])
    oOpt = oDesign.GetModule("Optimetrics")
    name = os.environ.get("TUNE_SETUP") or ("PS_" + VAR if VAR != "L" else "ParametricSetup1")
    body = ["NAME:" + name, "IsEnabled:=", True,
            ["NAME:ProdOptiSetupDataV2", "SaveFields:=", True, "CopyMesh:=", False, "SolveWithCopiedMeshOnly:=", True],
            ["NAME:StartingPoint"], "Sim. Setups:=", ["Setup1"],
            ["NAME:Sweeps", ["NAME:SweepDefinition", "Variable:=", VAR, "Data:=", DATA, "OffsetF1:=", False, "Synchronize:=", 0]] + ([["NAME:SweepDefinition", "Variable:=", os.environ["TUNE_VAR2"], "Data:=", os.environ["TUNE_DATA2"], "OffsetF1:=", False, "Synchronize:=", 0]] if os.environ.get("TUNE_VAR2") else []),
            ["NAME:Sweep Operations"], ["NAME:Goals"]]
    if name in list(oOpt.GetSetupNames()):
        oOpt.EditSetup(name, body)
    else:
        oOpt.InsertSetup("OptiParametric", body)
    oProject.Save()
    log("solving %s %s" % (name, DATA))
    oOpt.SolveSetup(name)
    oProject.Save()
    log("solve ok")
    oRep = oDesign.GetModule("ReportSetup")
    fam = []
    for v in VARS:
        fam += [v + ":=", ["All"] if v in (VAR, os.environ.get("TUNE_VAR2")) else ["Nominal"]]
    def rep(nm, cat, sol, ctx, pts, comp, csv):
        try:
            oRep.DeleteReports([nm])
        except Exception:
            pass
        oRep.CreateReport(nm, cat, "Rectangular Plot", sol, ctx, pts + fam, comp)
        oRep.ExportToFile(nm, os.path.join(OUT, csv))
        log("exported " + csv)
    rep("tune_%s_AR" % VAR, "Far Fields", "Setup1 : SweepFF", ["Context:=", "ff_sphere"],
        ["Freq:=", ["All"], "Theta:=", ["0deg"], "Phi:=", ["0deg"]],
        ["Primary Sweep:=", "Freq", "X Component:=", "Freq", "Y Component:=", ["dB(AxialRatioValue)"]], "%s_AR.csv" % VAR)
    rep("tune_%s_G" % VAR, "Far Fields", "Setup1 : SweepFF", ["Context:=", "ff_sphere"],
        ["Freq:=", ["All"], "Theta:=", ["0deg"], "Phi:=", ["0deg"]],
        ["Primary Sweep:=", "Freq", "X Component:=", "Freq", "Y Component:=", ["dB(GainRHCP)"]], "%s_G.csv" % VAR)
    rep("tune_%s_S11" % VAR, "Modal Solution Data", "Setup1 : Sweep", ["Domain:=", "Sweep"],
        ["Freq:=", ["All"]], ["X Component:=", "Freq", "Y Component:=", ["dB(S(P1,P1))"]], "%s_S11.csv" % VAR)
    oProject.Save()
    log("done")
except Exception:
    log("FATAL: " + traceback.format_exc())
    try:
        for m in oDesktop.GetMessages(PNAME, DESIGN, 0)[-12:]:
            log("MSG " + str(m))
    except Exception:
        pass
LOG.close()

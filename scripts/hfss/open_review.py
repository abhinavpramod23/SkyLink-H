# Opens the tuned SkyLink-H projects (and the tuning sweeps) in the AEDT GUI for review:
#   ansysedtsv.exe -RunScript open_review.py
import ScriptEnv, os
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
O = r"C:\Users\pabhi\Downloads\hfss_antenna_research\skylink_hfss\hfss_out"
for p in [r"single_ro_final\skylink_single.aedt", r"array_ro_elem12\skylink_array.aedt"]:
    try:
        oDesktop.OpenProject(os.path.join(O, p))
    except Exception as e:
        oDesktop.AddMessage("", "", 2, "could not open %s: %s" % (p, e))


import sys, json, itertools, os, tempfile, shutil
import numpy as np
import openems_patch as op
grid = json.loads(sys.argv[1])
rows=[]
for L,a,xf in itertools.product(grid["L"],grid["a"],grid["xf"]):
    p=op.load_params([f"L={L}",f"a={a}",f"xf={xf}"])
    d=os.path.join(tempfile.gettempdir(),f"t_{L}_{a}_{xf}")
    port,nf=op.build_and_run(p,d)
    o=op.analyse(p,port,nf,d)
    shutil.rmtree(d,ignore_errors=True)
    cost=max(o["AR_band_dB"])+0.5*max(0,o["s11_worst_inband_dB"]+14)
    rows.append((cost,L,a,p["xf_eff"],o["f_s11min_MHz"],o["s11_worst_inband_dB"],o["f_ARmin_MHz"],max(o["AR_band_dB"]),o["GainRHCP_f0_dBi"],o["Zin_f0"]))
    print("%.2f L=%.2f a=%.2f xf=%.2f | S11min@%.1f worst %.1f | ARmin@%.1f ARmax_band %.2f | G %.2f | Z %s"%(rows[-1][:9]+(np.round(o["Zin_f0"],1),)),flush=True)
rows.sort()
print("BEST",rows[0][:4])

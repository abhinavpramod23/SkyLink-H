# Builds/solves the 3.175 mm conformal model, then a 2D Optimetrics sweep Lv x cut on it.
$h = Split-Path -Parent $MyInvocation.MyCommand.Path; Set-Location $h
while (Get-Process ansysedtsv -ErrorAction SilentlyContinue) { Start-Sleep 20 }
.\run_conformal.ps1 -Tag _d -H 3.175 -L 61 -Lv 63.5 -Cut 7.5 -Xf 10 -Seed 0 -Refine 15 -Passes 15 *> "$h\hfss_out\conformal_d_run.txt"
$env:TUNE_PROJ = "$h\hfss_out\conformal_d\skylink_conformal.aedt"; $env:TUNE_DESIGN = "patch_conformal"
$env:TUNE_OUT = "$h\hfss_out\conformal_tune"; $env:TUNE_SETUP = "PS_Lv_cut"; $env:TUNE_VARS = "f0,L,Lv,cut,xf,r_pin"
$env:TUNE_VAR2 = "cut"; $env:TUNE_DATA2 = "LIN 6.5mm 8.5mm 1mm"
.\run_tune.ps1 -Var Lv -Data "LIN 62.5mm 64.5mm 1mm" -Set "L=61mm" *> "$h\hfss_out\conformal_tune_run.txt"

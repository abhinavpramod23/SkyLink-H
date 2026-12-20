# Post-tune checks: neighbour effect (2 elements on the array board) and FR4 tolerance (er, h).
$h = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $h
$tuned = @{ L = "43.6"; Cut = "5.2"; Xf = "13.7" }
"##### 2 elements (P1,P2) on 284 mm board, seeded"
.\run_native.ps1 array -Tag _elem12 -Seed 3 -Passes 15 -Elems "1,2" @tuned 2>$null | Where-Object { $_ -match "elapsed|FATAL|Mesh size|Converged|done" }
.\summarize.ps1 hfss_out\array_elem12
foreach ($er in "4.2", "4.6") {
    "##### single tuned, er = $er"
    .\run_native.ps1 single -Tag "_er$($er -replace '\.','p')" -Seed 3 -Passes 15 -Er $er @tuned 2>$null | Where-Object { $_ -match "elapsed|FATAL|Converged|done" }
    .\summarize.ps1 "hfss_out\single_er$($er -replace '\.','p')"
}
"##### single tuned, h sweep 1.5-1.7 mm"
$env:TUNE_PROJ = Join-Path $h "hfss_out\single_tuned\skylink_single.aedt"; $env:TUNE_DESIGN = "patch_single"
$env:TUNE_OUT = Join-Path $h "hfss_out\tolerance"; $env:TUNE_SETUP = "PS_h"
.\run_tune.ps1 -Var h -Data "LIN 1.5mm 1.7mm 0.1mm" 2>$null | Where-Object { $_ -match "elapsed|FATAL|done" }
"##### checks finished"

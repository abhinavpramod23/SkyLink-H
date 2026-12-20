# Rogers RO4003C 3.048 mm final design: final solve, tolerance, array-board checks (back to back).
$h = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $h
$env:SKY_FF = "1606,1636,31"
$d = @{ Er = "3.55"; Tand = "0.0027"; H = "3.048"; L = "47.4"; Cut = "5.4"; Xf = "10.5" }
function Show($tag) { .\summarize.ps1 "hfss_out\$tag" }
"##### FINAL single"
.\run_native.ps1 single -Tag _ro_final -Seed 3 -Passes 15 @d 2>$null | Where-Object { $_ -match "elapsed|FATAL|done" }; Show single_ro_final
foreach ($er in "3.50", "3.60") {
    "##### tolerance er $er"
    $t = $d.Clone(); $t.Er = $er
    .\run_native.ps1 single -Tag "_ro_er$($er -replace '\.','p')" -Seed 3 -Passes 15 @t 2>$null | Where-Object { $_ -match "elapsed|FATAL|done" }; Show "single_ro_er$($er -replace '\.','p')"
}
"##### tolerance h 2.998-3.098"
$env:TUNE_PROJ = Join-Path $h "hfss_out\single_ro_final\skylink_single.aedt"; $env:TUNE_DESIGN = "patch_single"
$env:TUNE_OUT = Join-Path $h "hfss_out\ro_tolerance"; $env:TUNE_SETUP = "PS_h"
.\run_tune.ps1 -Var h -Data "LIN 2.998mm 3.098mm 0.05mm" 2>$null | Where-Object { $_ -match "elapsed|FATAL|done" }
.\analyze_tune.ps1 h ro_tolerance
"##### array board, element 1 only"
.\run_native.ps1 array -Tag _ro_elem1 -Seed 3 -Passes 15 -Elems 1 @d 2>$null | Where-Object { $_ -match "elapsed|FATAL|done" }; Show array_ro_elem1
"##### array board, elements 1+2"
.\run_native.ps1 array -Tag _ro_elem12 -Seed 4 -Passes 15 -Elems "1,2" @d 2>$null | Where-Object { $_ -match "elapsed|FATAL|done" }; Show array_ro_elem12
"##### full 2x2 array (E_P1-E_P4)"
.\run_native.ps1 array -Tag _ro_full -Passes 8 -Refine 15 @d 2>$null | Where-Object { $_ -match "elapsed|FATAL|done|E_P" }; Show array_ro_full
"##### ro checks finished"

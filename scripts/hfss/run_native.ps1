# usage: .\run_native.ps1 single|array [-Tag _x] [-Seed 3] [-Passes 10] [-Refine 20]
param([string]$Mode = "single", [string]$Tag = "", [double]$Seed = 0, [int]$Passes = 10, [int]$Refine = 20, [string]$L = "", [string]$Cut = "", [string]$Xf = "", [string]$Elems = "", [string]$Er = "", [string]$Tand = "", [string]$H = "")
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $here "hfss_out\$Mode$Tag"
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
$env:SKY_MODE = $Mode; $env:SKY_TAG = $Tag; $env:SKY_SEED_MM = "$Seed"
$env:SKY_ELEMS = $(if ($Elems) { $Elems } else { "1,2,3,4" }); $env:SKY_ER = $Er; $env:SKY_TAND = $Tand; $env:SKY_H = $H; $env:SKY_L = $L; $env:SKY_CUT = $Cut; $env:SKY_XF = $Xf
$env:SKY_PASSES = "$Passes"; $env:SKY_REFINE = "$Refine"; $env:ANS_USE_ISOLATED_CLIPBOARD = "1"
$t = Get-Date
$p = Start-Process -PassThru -NoNewWindow "C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\ansysedtsv.exe" `
    -ArgumentList '-ng', '-RunScriptAndExit', (Join-Path $here 'hfss_build_native.py')
if (-not $p.WaitForExit(3600000)) { "TIMEOUT after 60 min - killing AEDT"; Get-Process | Where-Object { $_.Name -match "ansysedt|ansyscl|hfss" } | Stop-Process -Force }
"elapsed {0:n0} s" -f ((Get-Date) - $t).TotalSeconds
Get-Content (Join-Path $out "log.txt") | Where-Object { $_ -notmatch "^MSG .*(Renormaliz)" }
$conv = Join-Path $out "convergence.conv"
if (Test-Path $conv) { Get-Content $conv | Select-String "Converged|Completed|^\s+\d+\|" }

param([string]$Tag = "", [string]$L = "62.2", [string]$Cut = "4.0", [string]$Xf = "10", [int]$Passes = 15, [int]$Refine = 20, [string]$Seed = "3", [string]$G = "100", [string]$Lt = "250", [string]$Lv = "", [string]$H = "0.787")
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $here "hfss_out\conformal$Tag"
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
$env:CF_TAG = $Tag; $env:CF_L = $L; $env:CF_CUT = $Cut; $env:CF_XF = $Xf; $env:CF_PASSES = "$Passes"; $env:CF_REFINE = "$Refine"; $env:CF_SEED = $Seed; $env:CF_G = $G; $env:CF_LT = $Lt; $env:CF_LV = $Lv; $env:CF_H = $H
$env:ANS_USE_ISOLATED_CLIPBOARD = "1"
$t = Get-Date
$p = Start-Process -PassThru -NoNewWindow "C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\ansysedtsv.exe" -ArgumentList '-ng', '-RunScriptAndExit', (Join-Path $here 'conformal_build.py')
if (-not $p.WaitForExit(3600000)) { "TIMEOUT - killing AEDT"; Get-Process | Where-Object { $_.Name -match "ansysedt|ansyscl|hfss" } | Stop-Process -Force }
"elapsed {0:n0} s" -f ((Get-Date) - $t).TotalSeconds
Get-Content (Join-Path $out "log.txt")
& (Join-Path $here "summarize.ps1") $out

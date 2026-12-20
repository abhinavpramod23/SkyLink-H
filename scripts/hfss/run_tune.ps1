# usage: .\run_tune.ps1 -Var L -Data "LIN 43.4mm 44mm 0.2mm" [-Set "L=43.7mm;cut=5.3mm"]
param([string]$Var, [string]$Data, [string]$Set = "")
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:TUNE_VAR = $Var; $env:TUNE_DATA = $Data; $env:TUNE_SET = $Set; $env:ANS_USE_ISOLATED_CLIPBOARD = "1"
$t = Get-Date
$p = Start-Process -PassThru -NoNewWindow "C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\ansysedtsv.exe" `
    -ArgumentList '-ng', '-RunScriptAndExit', (Join-Path $here 'tune_stage.py')
if (-not $p.WaitForExit(5400000)) { "TIMEOUT - killing AEDT"; Get-Process | Where-Object { $_.Name -match "ansysedt|ansyscl|hfss" } | Stop-Process -Force }
"elapsed {0:n0} s" -f ((Get-Date) - $t).TotalSeconds
$od = if ($env:TUNE_OUT) { $env:TUNE_OUT } else { Join-Path $here "hfss_out\tune" }
Get-Content (Join-Path $od "stage_$Var.log")

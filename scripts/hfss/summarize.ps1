# usage: .\summarize.ps1 hfss_out\single   -> key metrics from the exported CSVs
param([string]$Dir)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not [IO.Path]::IsPathRooted($Dir)) { $Dir = Join-Path $here $Dir }
$f1, $f2, $f0 = 1.616, 1.6265, 1.62125
"== $Dir"
$conv = Join-Path $Dir "convergence.conv"
if (Test-Path $conv) {
    $rows = Get-Content $conv | Where-Object { $_ -match "^\s+\d+\|\s+\d+\|" }
    $last = ($rows[-1] -split "\|")
    "passes {0}, last-pass tetra {1}, last dS {2}, {3}" -f $last[0].Trim(), $last[1].Trim(), $last[2].Trim(), ((Get-Content $conv | Select-String "Converged").Line)
}
$s = Import-Csv (Join-Path $Dir "S_dB.csv"); $cols = $s[0].psobject.Properties.Name
$fc = $cols[0]
$diag = $cols | Where-Object { $_ -match "S\((P\d),\1\)" }
foreach ($c in $diag) {
    $min = $s | Sort-Object { [double]$_.$c } | Select-Object -First 1
    $inb = $s | Where-Object { [double]$_.$fc -ge $f1 - 1e-9 -and [double]$_.$fc -le $f2 + 1e-9 }
    $worst = ($inb | ForEach-Object { [double]$_.$c } | Measure-Object -Maximum).Maximum
    "{0}: dip {1:n1} MHz at {2:n2} dB; worst in band {3:n2} dB" -f $c, (1000 * [double]$min.$fc), [double]$min.$c, $worst
}
$off = $cols | Where-Object { $_ -match "S\((P\d),(P\d)\)" -and $_ -notmatch "S\((P\d),\1\)" }
if ($off) {
    $inb = $s | Where-Object { [double]$_.$fc -ge $f1 - 1e-9 -and [double]$_.$fc -le $f2 + 1e-9 }
    $res = foreach ($c in $off) { [pscustomobject]@{ S = $c; worst = ($inb | ForEach-Object { [double]$_.$c } | Measure-Object -Maximum).Maximum } }
    $res | Sort-Object worst -Descending | ForEach-Object { "{0}: worst in band {1:n2} dB" -f $_.S, $_.worst }
}
$ar = Join-Path $Dir "AR_gain_boresight.csv"
if (Test-Path $ar) {
    $a = Import-Csv $ar; $ac = $a[0].psobject.Properties.Name
    $cAR = $ac | Where-Object { $_ -match "AxialRatio" }; $cR = $ac | Where-Object { $_ -match "GainRHCP" }; $cL = $ac | Where-Object { $_ -match "GainLHCP" }
    $inb = $a | Where-Object { [double]$_.($ac[0]) -ge $f1 - 1e-9 -and [double]$_.($ac[0]) -le $f2 + 1e-9 }
    "boresight AR in band: {0:n2} .. {1:n2} dB" -f ($inb | ForEach-Object { [double]$_.$cAR } | Measure-Object -Minimum).Minimum, ($inb | ForEach-Object { [double]$_.$cAR } | Measure-Object -Maximum).Maximum
    "boresight RHCP gain in band: {0:n2} .. {1:n2} dBi" -f ($inb | ForEach-Object { [double]$_.$cR } | Measure-Object -Minimum).Minimum, ($inb | ForEach-Object { [double]$_.$cR } | Measure-Object -Maximum).Maximum
    $near = $a | Sort-Object { [math]::Abs([double]$_.($ac[0]) - $f0) } | Select-Object -First 1
    "at {0} GHz: RHCP {1:n2} dBi, LHCP {2:n2} dBi, AR {3:n2} dB" -f $near.($ac[0]), [double]$near.$cR, [double]$near.$cL, [double]$near.$cAR
    $best = $a | Sort-Object { [double]$_.$cAR } | Select-Object -First 1
    "min AR {0:n2} dB at {1} GHz" -f [double]$best.$cAR, $best.($ac[0])
}

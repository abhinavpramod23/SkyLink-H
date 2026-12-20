# usage: .\analyze_tune.ps1 L   -> per-value table from hfss_out\tune\<var>_AR/_G/_S11.csv
param([string]$Var, [string]$Sub = "tune")
$d = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) "hfss_out\$Sub"
$f1, $f2, $f0 = 1.616, 1.6265, 1.621
function Get-Cols($file) {
    $rows = Import-Csv (Join-Path $d $file); $cols = $rows[0].psobject.Properties.Name
    $res = @{}
    foreach ($c in $cols[1..($cols.Count - 1)]) {
        if ($c -match "$Var='([^']+)'") { $res[$matches[1]] = @($rows | ForEach-Object { , @([double]$_.($cols[0]), [double]$_.$c) }) }
    }
    $res
}
$ar = Get-Cols "$($Var)_AR.csv"; $g = Get-Cols "$($Var)_G.csv"; $s = Get-Cols "$($Var)_S11.csv"
$out = foreach ($k in ($ar.Keys | Sort-Object { [double]($_ -replace '[a-z]', '') })) {
    $a = $ar[$k]; $inb = $a | Where-Object { $_[0] -ge $f1 - 1e-9 -and $_[0] -le $f2 + 1e-9 }
    $min = $a | Sort-Object { $_[1] } | Select-Object -First 1
    $at0 = ($a | Sort-Object { [math]::Abs($_[0] - $f0) } | Select-Object -First 1)[1]
    $gg = ($g[$k] | Sort-Object { [math]::Abs($_[0] - $f0) } | Select-Object -First 1)[1]
    $sb = $s[$k] | Where-Object { $_[0] -ge $f1 - 1e-9 -and $_[0] -le $f2 + 1e-9 }
    $smin = $s[$k] | Sort-Object { $_[1] } | Select-Object -First 1
    [pscustomobject]@{
        $Var = $k; 'ARmin_dB' = [math]::Round($min[1], 2); 'ARmin_MHz' = [math]::Round(1000 * $min[0], 1)
        'AR@1621' = [math]::Round($at0, 2); 'ARmax_band' = [math]::Round(($inb | ForEach-Object { $_[1] } | Measure-Object -Maximum).Maximum, 2)
        'S11worst_band' = [math]::Round(($sb | ForEach-Object { $_[1] } | Measure-Object -Maximum).Maximum, 2)
        'S11@1621' = [math]::Round(($s[$k] | Sort-Object { [math]::Abs($_[0] - $f0) } | Select-Object -First 1)[1], 2)
        'S11dip_MHz' = [math]::Round(1000 * $smin[0], 1); 'RHCP@1621' = [math]::Round($gg, 2)
    }
}
$out | Format-Table -AutoSize | Out-String -Width 200

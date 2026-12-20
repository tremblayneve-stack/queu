# Pose dans le 399 : le gel au changement de cote, SANS la condition « hors ».
# A lancer depuis le terminal de l utilisateur, MT5 FERME.
$inst = 'C:\MT5_Demo2'
if (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$inst\*" }) {
  '  MT5 DU 399 ENCORE OUVERT -- j abandonne, rien n a ete touche'; exit 1
}
$h = Get-Date -Format 'yyyyMMdd_HHmmss'
$cd = "$inst\MQL5\Profiles\Charts\Default"
foreach ($c in @('chart01.chr','chart02.chr')) {
  if (Test-Path "$cd\$c") { Copy-Item "$cd\$c" "$cd\$c.BON_$h" -Force }
}
"  graphiques sauvegardes sous .BON_$h"

$n = 'CANAL_SCALP_GRID_V2'
$dst = "$inst\MQL5\Experts\$n.mq5"
if (-not (Test-Path $dst)) { $dst = "$inst\MQL5\Experts\Crib\$n.mq5" }
if (-not (Test-Path $dst)) { '  SOURCE INTROUVABLE dans le 399'; exit 2 }
$ex = [IO.Path]::ChangeExtension($dst, '.ex5')
Copy-Item $dst "$dst.avant_$h" -Force
if (Test-Path $ex) { Copy-Item $ex "$ex.avant_$h" -Force }
Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2.mq5' $dst -Force
"  source copiee vers $dst"

Remove-Item $ex -Force -EA SilentlyContinue
$log = "$inst\MQL5\Experts\pose_$h.log"
& "$inst\metaeditor64.exe" /compile:$dst /log:$log | Out-Null
Start-Sleep -Seconds 4
if (Test-Path $log) {
  (Get-Content $log -Encoding Unicode | Where-Object { $_ -match 'Result:' }) -join '' |
    ForEach-Object { '  ' + $_ }
}
if ((Test-Path $ex) -and (Get-Item $ex).Length -gt 50000) {
  "  ex5 : {0:N0} o, ecrit a {1}" -f (Get-Item $ex).Length, (Get-Item $ex).LastWriteTime.ToString('HH:mm:ss')
} else {
  '  BINAIRE PAS REECRIT -- je restaure la sauvegarde'
  if (Test-Path "$ex.avant_$h") { Copy-Item "$ex.avant_$h" $ex -Force }
  Copy-Item "$dst.avant_$h" $dst -Force
  exit 3
}

# les quatre cles, dans le graphique du BTC
$f = "$cd\chart01.chr"
$t = [IO.File]::ReadAllText($f, [Text.Encoding]::Unicode)
foreach ($kv in @(@('InpCanalFige','true'), @('InpFigeAuRetourne','true'),
                  @('InpFigeSiHors','false'), @('InpFigePenteMin','0.5'))) {
  $k, $v = $kv
  if ($t -match "(?m)^$k=") { $t = $t -replace "(?m)^$k=.*$", "$k=$v" }
  else { $t = $t -replace "(?m)^(InpCanalDev=.*)$", "`$1`r`n$k=$v" }
}
[IO.File]::WriteAllText($f, $t, [Text.Encoding]::Unicode)
'  cles posees dans chart01 :'
foreach ($k in @('InpCanalFige','InpFigeAuRetourne','InpFigeSiHors','InpFigePenteMin')) {
  $m = [regex]::Match($t, "(?m)^$k=(.*)$")
  "    {0,-20} {1}" -f $k, $(if ($m.Success) { $m.Groups[1].Value.Trim() } else { 'ABSENTE' })
}

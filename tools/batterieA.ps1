# BATTERIE A : l echelle du temps. M30 et H4, les deux unites jamais testees.
# Un SEUL lanceur, et il attend que le rattrapage soit fini (24 rapports cc).
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\cc'
$cells = @('cc_m30_base','cc_h4_base')
$fenetres = @(@('2025.04.01','2025.08.01'), @('2026.04.01','2026.08.01'), @('2026.08.01','2026.12.01'))
$ea      = 'CanalContact'

# il faut que le rattrapage ait fini : on attend les 24 rapports, pas la
# disparition de metatester64 (qui disparait entre deux passes).
$n = 0
while ($n -lt 60) {
  $r = (Get-ChildItem $sortie -Directory -Filter "f20*" -EA SilentlyContinue |
        ForEach-Object { Get-ChildItem $_.FullName -Filter "CanalContact.htm" -EA SilentlyContinue }).Count
  if ($r -ge 24) { break }
  Start-Sleep -Seconds 60; $n++
}
"rattrapage fini ($r rapports) a $(Get-Date -Format HH:mm:ss)"
while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 20 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 20 }
"banc libre a $(Get-Date -Format HH:mm:ss) -- 6 passes"

$liste = Join-Path $sortie 'liste_A.csv'
"ea;relatif;symbole;timeframe`n$ea;Queu\$ea.mq5;BTCUSD;M5" | Out-File -FilePath $liste -Encoding ASCII
$setFile = "$install\MQL5\Profiles\Tester\CRIB_$ea.set"
foreach ($f in $fenetres) {
$du = $f[0]; $au = $f[1]
foreach ($c in $cells) {
  Copy-Item (Join-Path $sortie "$c.set") $setFile -Force
  $nom = 'f' + ($du -replace '\.','') + '_' + $c
  $t0 = Get-Date
  & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $install -Liste $liste `
      -Sortie (Join-Path $sortie $nom) -Du $du -Au $au -Depot 10000 -Model 4 2>&1 | Out-Null
  $rap = Join-Path (Join-Path $sortie $nom) "$ea.htm"
  "  {0,-14} {1,-11} {2,5:N0} s  {3}" -f $c, $du, ((Get-Date) - $t0).TotalSeconds,
    $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' })
}
}
"fini a $(Get-Date -Format HH:mm:ss)"

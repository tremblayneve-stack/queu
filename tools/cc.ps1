# CanalContact sur les prix de PU Prime : 8 cellules x 3 fenetres.
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\cc'
$cells = @('cc_m15_base','cc_m15_suivi','cc_m15_rsi4','cc_m15_deux','cc_h1_base','cc_h1_suivi','cc_h1_rsi4','cc_h1_deux')
$fenetres = @(@('2025.04.01','2025.08.01'), @('2026.04.01','2026.08.01'), @('2026.08.01','2026.12.01'))
$ea      = 'CanalContact'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Queu\$ea.mq5;BTCUSD;M5" | Out-File -FilePath $liste -Encoding ASCII

while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 15 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 15 }
"banc libre a $(Get-Date -Format HH:mm:ss)"
"$($cells.Count) cellule(s) x $($fenetres.Count) fenetre(s) = $($cells.Count * $fenetres.Count) passe(s)"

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

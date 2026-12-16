# Les 5 passes qui manquent a la batterie du SL panier, apres CanalContact.
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\pslpanier'
$cells = @('sl0300','sl0600','sl1200','sl2400','sl3000')
$ea      = 'CANAL_SCALP_GRID_V2G'
$du = '2026.08.01'; $au = '2026.12.01'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" | Out-File -FilePath $liste -Encoding ASCII

while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 20 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 20 }
"banc libre a $(Get-Date -Format HH:mm:ss)"

$setFile = "$install\MQL5\Profiles\Tester\CRIB_$ea.set"
foreach ($c in $cells) {
  Copy-Item (Join-Path $sortie "$c.set") $setFile -Force
  $nom = 'f' + ($du -replace '\.','') + '_' + $c
  $t0 = Get-Date
  & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $install -Liste $liste `
      -Sortie (Join-Path $sortie $nom) -Du $du -Au $au -Depot 10000 -Model 4 2>&1 | Out-Null
  $rap = Join-Path (Join-Path $sortie $nom) "$ea.htm"
  "  {0,-13} {1,5:N0} s  {2}" -f $c, ((Get-Date) - $t0).TotalSeconds,
    $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' })
}
"fini a $(Get-Date -Format HH:mm:ss)"

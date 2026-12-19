# Le gardien 160 sur DEUX fenetres de 2025 : le seul candidat de la section 66.
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\p3gard'
$cells = @('0_sans','38_gardien140','33_gardien_x2','39_gardien180')
$fenetres = @(@('2025.04.01','2025.08.01'), @('2025.08.01','2025.12.01'))
$ea      = 'CANAL_SCALP_GRID_V2G'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" | Out-File -FilePath $liste -Encoding ASCII

while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 25 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 25 }
"banc libre a $(Get-Date -Format HH:mm:ss)"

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
  "  {0,-18} {1,-11} {2,5:N0} s  {3}" -f $c, $du, ((Get-Date) - $t0).TotalSeconds,
    $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' })
}
}
"fini a $(Get-Date -Format HH:mm:ss)"

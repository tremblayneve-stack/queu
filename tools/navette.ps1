<#
  LA NAVETTE : la cible est la zone suivante, pas un multiple de R.
  Sept cellules x deux fenetres de quatre mois = 14 passes.
  Le temoin n0 est ce qui tourne sur le 399 aujourd hui.
#>
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\navette'
$cells = @('n0_temoin','n1_fvg','n2_poche','n3_deux','n4_poche2','n5_deux_retour','n6_retour_seul')
$fenetres = @(@('2026.04.01','2026.08.01'), @('2026.08.01','2026.12.01'))
$ea      = 'FvgLiquidityEngine'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Queu\$ea.mq5;NAS100.s;M5" |
  Out-File -FilePath $liste -Encoding ASCII

# il passe APRES la batterie de l ecart : 12 rapports attendus
while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 15 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 15 }
"banc libre a $(Get-Date -Format 'HH:mm:ss')"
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
  "  {0,-13} {1,5:N0} s  {2}" -f $c, ((Get-Date) - $t0).TotalSeconds,
    $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' })
}
}
"fini a $(Get-Date -Format 'HH:mm:ss')"

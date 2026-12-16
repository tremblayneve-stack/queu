<#
  LE REJEU DE LA JOURNEE, deuxieme essai.

  Le premier a echoue : mon .ini fait main ne produisait aucun rapport, alors que
  le test tournait (le journal du testeur dit « final balance -8.09 USD » et
  « automatic testing finished »). Il manquait l en-tete [Common], ExecutionMode,
  Visual et ForwardMode, et l ordre des arguments n etait pas celui qui marche.
  Celui-ci passe donc par criblage.ps1, le chemin eprouve des 12 passes du gardien.
#>
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\pbiais'
$cells = @('b0_temoin','b1_sien_priorise','b2_sien_seulement','b3_inv_priorise','b4_inv_seulement')
$fenetres = @(@('2025.04.01','2025.08.01'), @('2026.04.01','2026.08.01'), @('2026.08.01','2026.12.01'))
$ea      = 'CANAL_SCALP_GRID_V2G'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" |
  Out-File -FilePath $liste -Encoding ASCII

# ATTENTE PAR LE COMPTE DE RAPPORTS, jamais par la disparition d un processus :
# metatester64 disparait ENTRE DEUX PASSES, pas seulement a la fin. C est ce qui a
# fait se marcher dessus trois lanceurs le 16 decembre (14 passes perdues).
$n = 0
while ($n -lt 240) {
  $rcc = (Get-ChildItem 'C:\MT5_work\resultats\cc' -Directory -Filter 'f20*' -EA SilentlyContinue |
          ForEach-Object { Get-ChildItem $_.FullName -Filter 'CanalContact.htm' -EA SilentlyContinue }).Count
  $rsl = (Get-ChildItem 'C:\MT5_work\resultats\pslpanier' -Directory -Filter 'f20*' -EA SilentlyContinue |
          ForEach-Object { Get-ChildItem $_.FullName -Filter 'CANAL_SCALP_GRID_V2G.htm' -EA SilentlyContinue }).Count
  if ($rcc -ge 24 -and $rsl -ge 14) { break }
  Start-Sleep -Seconds 30; $n++
}
"banc libre a $(Get-Date -Format 'HH:mm:ss') (cc $rcc/24, slpanier $rsl/14)"
"$($cells.Count) cellule(s) x $($fenetres.Count) fenetre(s) = $($cells.Count * $fenetres.Count) passe(s)"

# criblage.ps1 NE COMPILE PAS (sa ligne 60 : « le source doit etre present et
# compile dans cette installation »). On copie et on compile ICI, apres l attente :
# le faire avant changerait le binaire que la batterie du SL panier est en train
# de tester, en plein vol.
Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5' "$install\MQL5\Experts\Crib\" -Force
& "$install\metaeditor64.exe" /compile:"MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" /log | Out-Null
Start-Sleep -Seconds 3
$lg = "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.log"
if (Test-Path $lg) { (Get-Content $lg -Encoding Unicode | Select-String 'Result:') -join '' }
$ex = "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.ex5"
if (-not (Test-Path $ex)) { 'PAS DE BINAIRE -- j arrete'; exit 1 }
"binaire : {0:N0} o, ecrit a {1}" -f (Get-Item $ex).Length, (Get-Item $ex).LastWriteTime.ToString('HH:mm:ss')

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

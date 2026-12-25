<#
  LE REJEU DE LA JOURNEE, deuxieme essai.

  Le premier a echoue : mon .ini fait main ne produisait aucun rapport, alors que
  le test tournait (le journal du testeur dit « final balance -8.09 USD » et
  « automatic testing finished »). Il manquait l en-tete [Common], ExecutionMode,
  Visual et ForwardMode, et l ordre des arguments n etait pas celui qui marche.
  Celui-ci passe donc par criblage.ps1, le chemin eprouve des 12 passes du gardien.
#>
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\pecart2k'
$cells   = @('k0_temoin','k1_ecart','k2_pic5','k3_les_deux')
$fenetres = @(@('2026.12.11','2026.12.13'), @('2026.04.01','2026.08.01'), @('2026.08.01','2026.12.01'))
$ea      = 'CANAL_SCALP_GRID_V2G'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" |
  Out-File -FilePath $liste -Encoding ASCII

# il passe en DERNIER : apres pecart (12) et paffine (10)
while (((Get-ChildItem 'C:\MT5_work\resultats\paffine' -Directory -Filter 'f2026*' -EA SilentlyContinue |
         ForEach-Object { Get-ChildItem $_.FullName -Filter '*.htm' -EA SilentlyContinue }).Count) -lt 10) { Start-Sleep -Seconds 30 }
while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 15 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 15 }
"banc libre a $(Get-Date -Format 'HH:mm:ss')"
"$($cells.Count) cellule(s) x $($fenetres.Count) fenetre(s) = $($cells.Count * $fenetres.Count) passe(s)"

$setFile = "$install\MQL5\Profiles\Tester\CRIB_$ea.set"
$premiere = $true
foreach ($f in $fenetres) {
$du = $f[0]; $au = $f[1]
foreach ($c in $cells) {
  Copy-Item (Join-Path $sortie "$c.set") $setFile -Force
  $nom = 'f' + ($du -replace '\.','') + '_' + $c
  $t0 = Get-Date
  & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $install -Liste $liste `
      -Sortie (Join-Path $sortie $nom) -Du $du -Au $au -Depot 10000 -Model 4 2>&1 | Out-Null
    # --- garde 5 : LA PREMIERE PASSE A-T-ELLE VU DES BOUGIES ? (19 dec 2026)
    #     ptol a enchaine 18 passes a Bars=0 sans un mot. Le nom du fichier
    #     .hcc ne suffit pas : il couvre l annee entiere et ne dit pas que les
    #     barres s arretent au 10 novembre a l interieur de 2026.
    if ($premiere) {
      $premiere = $false
      $rap = Join-Path (Join-Path $sortie $nom) 'CANAL_SCALP_GRID_V2G.htm'
      if (Test-Path $rap) {
        $txt = Get-Content $rap -Raw -Encoding Unicode
        if ($txt -match 'Bars:</td>\s*<td[^>]*>\s*0\s*<' -or $txt -match '>Bars:<[^0-9]*0<') {
          "[$Install part $Part] ABANDON : la premiere passe n a vu AUCUNE bougie -- fenetre hors des donnees"
          exit 8
        }
      }
    }
  $rap = Join-Path (Join-Path $sortie $nom) "$ea.htm"
  "  {0,-13} {1,5:N0} s  {2}" -f $c, ((Get-Date) - $t0).TotalSeconds,
    $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' })
}
}
"fini a $(Get-Date -Format 'HH:mm:ss')"
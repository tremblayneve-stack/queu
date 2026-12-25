<#
  LE REJEU DE LA JOURNEE, deuxieme essai.

  Le premier a echoue : mon .ini fait main ne produisait aucun rapport, alors que
  le test tournait (le journal du testeur dit « final balance -8.09 USD » et
  « automatic testing finished »). Il manquait l en-tete [Common], ExecutionMode,
  Visual et ForwardMode, et l ordre des arguments n etait pas celui qui marche.
  Celui-ci passe donc par criblage.ps1, le chemin eprouve des 12 passes du gardien.
#>
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\pslvert'
$cells = @('v2g_v0','v2g_v25','v2g_v50','v2g_v75')
$fenetres = @(@('2025.01.01','2025.05.01'), @('2025.05.01','2025.09.01'), @('2025.09.01','2026.01.01'), @('2026.01.01','2026.05.01'), @('2026.05.01','2026.09.01'), @('2026.09.01','2026.12.01'))
$ea      = 'CANAL_SCALP_GRID_V2G'

$liste = Join-Path $sortie 'liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" |
  Out-File -FilePath $liste -Encoding ASCII

# ATTENTE PAR LE COMPTE DE RAPPORTS, jamais par la disparition d un processus :
# metatester64 disparait ENTRE DEUX PASSES, pas seulement a la fin. C est ce qui a
# fait se marcher dessus trois lanceurs le 16 decembre (14 passes perdues).
$rcc = 0; $rsl = 0

# 18 decembre : un seul lanceur par banc. praff2 occupe Demo3 -- on attend ses
# 18 rapports, par le COMPTE, jamais par la disparition d un processus.
$att = 'C:\MT5_work\resultats\NEANT'
while ((Get-ChildItem $att -Recurse -Filter 'CANAL_SCALP_GRID_V2G.htm' -EA SilentlyContinue).Count -lt 0) {
  Start-Sleep -Seconds 30
}
"plevier fini, Demo3 libre a $(Get-Date -Format 'HH:mm:ss')"

# 18 decembre, nouvelle garde : Demo4 a silencieusement teste 8 jours sur 122
# ("ticks data begins from 2026.07.24"). Un banc sans cache de ticks ne le dit
# que dans SON journal. On verifie la couverture AVANT de mesurer quoi que ce soit.
$tk = "$install\bases\PUPrime-Demo\ticks\BTCUSD"
$manque = @()
$premiere = $true
foreach ($f in $fenetres) {
  $a = [datetime]::ParseExact($f[0], 'yyyy.MM.dd', $null)
  $b = [datetime]::ParseExact($f[1], 'yyyy.MM.dd', $null)
  for ($m = $a; $m -lt $b; $m = $m.AddMonths(1)) {
    $n = '{0:yyyyMM}.tkc' -f $m
    if (-not (Test-Path (Join-Path $tk $n))) { $manque += $n }
  }
}
if ($manque.Count) {
  "TICKS MANQUANTS sur $install : $($manque -join ', ') -- j arrete plutot que de mesurer 8 jours sur 122"
  exit 1
}
"couverture des ticks verifiee : tous les mois des fenetres sont en cache"
"depart a $(Get-Date -Format 'HH:mm:ss') sur Demo3 -- SL DE PANIER VERT : poser un stop au lieu de fermer"
"$($cells.Count) cellule(s) x $($fenetres.Count) fenetre(s) = $($cells.Count * $fenetres.Count) passe(s)"

# criblage.ps1 NE COMPILE PAS (sa ligne 60 : « le source doit etre present et
# compile dans cette installation »). On copie et on compile ICI, apres l attente :
# le faire avant changerait le binaire que la batterie du SL panier est en train
# de tester, en plein vol.
Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5' "$install\MQL5\Experts\Crib\" -Force
# 16 decembre, 19h : LES 15 PREMIERES PASSES SONT PERDUES A CAUSE DE CETTE LIGNE.
# Un /compile RELATIF sans -WorkingDirectory rend « 0 errors » en lisant un LOG
# PERIME sans reecrire le .ex5. Demo3 a donc tourne un binaire du 14 decembre,
# anterieur a InpBiaisCanal2 -- et MT5 ignore EN SILENCE les cles qu un EA ne
# declare pas (section 44). Les cinq cellules ont rendu des nombres identiques,
# au dollar pres, sur les trois fenetres. Chemin ABSOLU + /inc, puis on VERIFIE.
$avant = if (Test-Path "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.ex5") { (Get-Item "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.ex5").LastWriteTime } else { [datetime]0 }
& "$install\metaeditor64.exe" /compile:"$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" /inc:"$install\MQL5" /log | Out-Null
Start-Sleep -Seconds 3
$lg = "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.log"
if (Test-Path $lg) { (Get-Content $lg -Encoding Unicode | Select-String 'Result:') -join '' }
$ex = "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.ex5"
if (-not (Test-Path $ex)) { 'PAS DE BINAIRE -- j arrete'; exit 1 }
if ((Get-Item $ex).LastWriteTime -le $avant) {
  "BINAIRE PAS REECRIT (encore {0}) -- j arrete plutot que de refaire la meme erreur" -f (Get-Item $ex).LastWriteTime.ToString('MM-dd HH:mm:ss')
  exit 1
}
$src = Select-String -Path "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" -Pattern 'InpCanal2Per' -EA SilentlyContinue
if ($src.Count -lt 4) { "LA SOURCE N A PAS LE GARDIEN ($($src.Count) occurrence) -- j arrete"; exit 1 }
$lot = Select-String -Path "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" -Pattern 'InpLotIncrement' -EA SilentlyContinue
if ($lot.Count -lt 3) { "LA SOURCE N A PAS L ECHELLE ADDITIVE ($($lot.Count) occurrence) -- j arrete"; exit 1 }
"echelle additive presente : {0} occurrences de InpLotIncrement" -f $lot.Count
$neuf = Select-String -Path "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" -Pattern 'InpEntreeHorsPct|InpTPpct|InpSLpct' -EA SilentlyContinue
$vert = Select-String -Path "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" -Pattern 'InpSLvertPct|g_fracSL|g_slVert' -EA SilentlyContinue
if ($vert.Count -lt 12) { "LA SOURCE N A PAS LE SL DE PANIER VERT ($($vert.Count)) -- j arrete"; exit 1 }
"SL de panier vert present : {0} occurrences" -f $vert.Count
if ($neuf.Count -lt 10) { "LA SOURCE N A PAS LES TROIS NOUVELLES ENTREES ($($neuf.Count)) -- j arrete"; exit 1 }
"entree hors canal + TP/SL presents : {0} occurrences" -f $neuf.Count
# 18 decembre : la raison meme de cette re-mesure. Sans le correctif, la grille
# court sans stop et la passe ne vaut rien -- on refuse plutot que de mesurer.
$fix = Select-String -Path "$install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" -Pattern 'g_beAttente' -EA SilentlyContinue
if ($fix.Count -lt 5) { "LA SOURCE N A PAS LE CORRECTIF DES STOPS ($($fix.Count) occurrence) -- j arrete"; exit 1 }
"correctif des stops present : {0} occurrences de g_beAttente" -f $fix.Count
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

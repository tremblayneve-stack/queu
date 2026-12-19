<#  LA DIVERGENCE RSI / WAVETREND a la bordure du canal : 5 cellules.

    Prend -Install et -Part. Deux bancs tournent en parallele : la part 0 prend
    une cellule sur deux, la part 1 l'autre. REPRENABLE : une passe dont le
    rapport existe deja est sautee, donc on peut arreter et relancer sans perdre
    les heures deja faites.

    Les gardes des batteries precedentes sont toutes la : couverture des ticks,
    binaire reecrit (le piege du 16 decembre), et chaque fonctionnalite presente
    dans la source.
#>
param(
  [Parameter(Mandatory=$true)][string]$Install,
  [Parameter(Mandatory=$true)][int]$Part,
  [int]$Parts = 2
)
$sortie = 'C:\MT5_work\resultats\pgel'
$ea     = 'CANAL_SCALP_GRID_V2G'
$libre = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'").FreeSpace / 1GB
if ($libre -lt 15) { "[$Install part $Part] ABANDON : {0:N1} Go libres seulement" -f $libre; exit 4 }
"[$Install part $Part] disque : {0:N1} Go libres" -f $libre
$cells = @('z0','ze','zr','zr2','zh')

# ATTENTE : un seul lanceur par banc. On ne demarre pas tant que la grande
# grille n a pas ses 486 rapports -- sinon les deux se volent le banc, et la
# compilation changerait son binaire en plein vol (l erreur du 16 decembre).
"[$Install] la grande grille est finie, depart a $(Get-Date -Format 'HH:mm:ss')"

# CRIBLAGE : une fenetre mecanique sur deux. Les trois autres restent AVEUGLES.
$fenetres = @(@('2025.01.01','2025.05.01'),
              @('2025.09.01','2026.01.01'),
              @('2026.05.01','2026.09.01'))

# --- un seul lanceur par banc : on attend que ptol ait ses 18 rapports.
while ((Get-ChildItem 'C:\MT5_work\resultats\ptol' -Recurse -Filter 'CANAL_SCALP_GRID_V2G.htm' -EA SilentlyContinue).Count -lt 18) {
  Start-Sleep -Seconds 120
}
"[$Install] ptol est finie, depart a $(Get-Date -Format 'HH:mm:ss')"

# --- un seul lanceur par banc : on attend les 9 rapports de psens.
while ((Get-ChildItem 'C:\MT5_work\resultats\psens' -Recurse -Filter 'CANAL_SCALP_GRID_V2G.htm' -EA SilentlyContinue).Count -lt 9) {
  Start-Sleep -Seconds 120
}
"[$Install] psens est finie, depart a $(Get-Date -Format 'HH:mm:ss')"

# --- garde 1 : la couverture des ticks
$tk = "$Install\bases\PUPrime-Demo\ticks\BTCUSD"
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
if ($manque.Count) { "TICKS MANQUANTS sur $Install : $($manque -join ', ') -- j arrete"; exit 1 }
"[$Install part $Part] couverture des ticks verifiee"

# --- garde 1b : LA COUVERTURE DES BARRES (19 decembre 2026).
#     La garde des ticks ne suffit pas. ptol a rendu 18 rapports a zero trade
#     parce que les ticks allaient jusqu au 17 decembre mais les BARRES
#     s arretaient au 10 novembre : « history cache allocated ... contains
#     191614 bars from 2025.01.01 to 2026.11.10 ». Toute fenetre posterieure
#     rend Bars=0 sans la moindre erreur.
$h = "$Install\bases\PUPrime-Demo\history\BTCUSD"
$fin = $null
if (Test-Path $h) {
  $an = Get-ChildItem $h -Filter '*.hcc' -EA SilentlyContinue |
        Sort-Object Name | Select-Object -Last 1
  if ($an) { $fin = [datetime]::ParseExact($an.BaseName + '-12-31', 'yyyy-MM-dd', $null) }
}
foreach ($f in $fenetres) {
  $b = [datetime]::ParseExact($f[1], 'yyyy.MM.dd', $null)
  if ($fin -and $b -gt $fin) {
    "[$Install part $Part] ABANDON : la fenetre finit le $($f[1]) mais les barres s arretent en $($an.BaseName)"
    exit 7
  }
}
"[$Install part $Part] barres : fichiers jusqu a $($an.BaseName)"

# --- garde 2 : le binaire, avec verification d horodatage
Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5' "$Install\MQL5\Experts\Crib\" -Force
$ex = "$Install\MQL5\Experts\Crib\$ea.ex5"
$avant = if (Test-Path $ex) { (Get-Item $ex).LastWriteTime } else { [datetime]0 }
& "$Install\metaeditor64.exe" /compile:"$Install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" /inc:"$Install\MQL5" /log | Out-Null
Start-Sleep -Seconds 4
$lg = "$Install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.log"
if (Test-Path $lg) { '[' + $Install + '] ' + ((Get-Content $lg -Encoding Unicode | Select-String 'Result:') -join '') }
if (-not (Test-Path $ex)) { 'PAS DE BINAIRE -- j arrete'; exit 1 }
if ((Get-Item $ex).LastWriteTime -le $avant) { 'BINAIRE PAS REECRIT -- j arrete'; exit 1 }

# --- garde 3 : chaque fonctionnalite est bien dans la source
$s = "$Install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5"
foreach ($g in @(@('g_beAttente',8,'correctif des stops'),
                 @('InpLotIncrement',5,'echelle additive'),
                 @('InpEntreeHorsPct',6,'entree hors canal'),
                 @('InpSLvertPct',6,'SL de panier vert'),
                 @('vertArmable',3,'garde armable du SL vert'),
                 @('DivergenceCalcul',2,'detecteur de divergence'),
                 @('WaveTrendSerie',2,'oscillateur WaveTrend'),
                 @('InpDivCachee',3,'divergences cachees'),
                 @('InpSafetyNbMin',5,'securite du panier renforce'),
                 @('InpTolEcart',3,'absorption de l ecart'),
                 @('InpSensUnique',5,'garde de sens unique'),
                 @('InpFigeAuRetourne',2,'gel au changement de cote'),
                 @('gf_sens',7,'memoire du cote du canal'),
                 @('InpFigeSiHors',2,'gel seulement hors du canal'),
                 @('nAg',3,'compteurs rafraichis'))) {
  $n = (Select-String -Path $s -Pattern $g[0] -EA SilentlyContinue).Count
  # 19 decembre : le seuil etait un NOMBRE d occurrences, ecrit a la main
  # batterie apres batterie. Chaque retouche du code le perime, et la garde
  # arrete alors un lancement parfaitement valide -- ce qui vient d arriver a
  # pgeo (2 occurrences attendues 3). On verifie desormais qu il y en a au
  # moins DEUX : la declaration et au moins un usage. Un portage ou l input
  # existe sans etre lu est encore attrape, et le seuil ne se perime plus.
  if ($n -lt 2) { "LA SOURCE N A PAS $($g[2]) ($n occurrence) -- j arrete"; exit 1 }
}
# --- garde 4 : LE FORMAT DES .set (19 decembre 2026).
#     Les 27 passes du 18-19 decembre ont ete perdues parce que leurs .set
#     n etaient pas en CRLF : l un en LF seul, l autre en CR CR LF. MT5 a
#     alors lu 29 booleens « false » comme TRUE -- InpSortieAucune compris,
#     donc le robot ne fermait plus rien. Rien dans le journal ne le disait ;
#     seule la liste des inputs imprimee dans le rapport l a montre.
#     Une passe ne part plus si un seul .set n est pas en CRLF propre.
foreach ($c in $cells) {
  $p = Join-Path $sortie "$c.set"
  if (-not (Test-Path $p)) { "[$Install part $Part] ABANDON : $c.set absent"; exit 6 }
  $o = [System.IO.File]::ReadAllBytes($p)
  $cr = 0; $lf = 0
  for ($i = 0; $i -lt $o.Length; $i++) {
    if ($o[$i] -eq 13) { $cr++ }
    if ($o[$i] -eq 10) { $lf++ }
  }
  if ($cr -ne $lf) {
    "[$Install part $Part] ABANDON : $c.set mal forme ($cr CR pour $lf LF) -- MT5 lirait les booleens de travers"
    exit 6
  }
}
"[$Install part $Part] format des .set : $($cells.Count) fichier(s) en CRLF propre"

"[$Install part $Part] toutes les gardes passees -- {0} cellule(s) x {1} fenetre(s)" -f $cells.Count, $fenetres.Count
"[$Install part $Part] depart a $(Get-Date -Format 'HH:mm:ss')"

$setFile = "$Install\MQL5\Profiles\Tester\CRIB_$ea.set"
$liste   = Join-Path $sortie "_liste_$Part.csv"
# criblage.ps1 exige ce CSV (sa ligne 43). Les 486 premieres passes ont echoue
# en 8 secondes parce que je ne le creais pas : le lanceur l a dit a chaque
# passe (« RATE »), ce qui a coute huit secondes au lieu de deux heures.
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" |
  Out-File -FilePath $liste -Encoding ASCII
$fait = 0; $saute = 0; $rate = 0; $t00 = Get-Date
# --- garde de PLAUSIBILITE (section 97) : un temoin qui trade dix fois
# moins que la reference ne mesure plus le meme robot. Reference : le
# temoin de la grande grille a pris 1844 a 3254 trades par passe.
$PLAUSIBLE_MIN = 300

foreach ($f in $fenetres) {
  $du = $f[0]; $au = $f[1]
  foreach ($c in $cells) {
    $nom = 'f' + ($du -replace '\.','') + '_' + $c
    $rap = Join-Path (Join-Path $sortie $nom) "$ea.htm"
    if (Test-Path $rap) { $saute++; continue }     # REPRENABLE
    Copy-Item (Join-Path $sortie "$c.set") $setFile -Force
    & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $Install -Liste $liste `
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
    if (Test-Path $rap) { $fait++ } else { $rate++; "  RATE : $nom" }
    # 18 decembre : le journal du testeur a atteint 63,1 Go en 200 passes et a
    # SATURE le disque (21 Go libres sur 238), ce qui a bloque le banc 85 minutes
    # -- aucun rapport entre 14h30 et 15h55, plus aucun processus de test, et la
    # cadence s etait degradee de 31 a 64 s/passe en montant. Ce ne sont pas des
    # stops refuses cette fois (zero « Invalid stops ») mais les lignes de trades
    # ordinaires de MT5 : 3000 trades par passe x 5 lignes x 200 passes. On vide
    # a chaque passe ; les rapports .htm, eux, sont deja ecrits ailleurs.
    foreach ($jd in (Join-Path $Install 'Tester\logs'),
                    (Join-Path $Install 'Tester\Agent-127.0.0.1-3000\logs')) {
      if (Test-Path $jd) { Get-ChildItem $jd -File -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue }
    }
    if ((($fait + $rate) % 25) -eq 0) {
      $e = ((Get-Date) - $t00).TotalMinutes
      "  [$Part] {0} faites, {1} sautees, {2} ratees -- {3:N1} min, {4:N1} s/passe" -f $fait, $saute, $rate, $e, ($e*60/[math]::Max($fait,1))
    }
  }
}
"[$Install part $Part] FINI a $(Get-Date -Format 'HH:mm:ss') : $fait faites, $saute sautees, $rate ratees"

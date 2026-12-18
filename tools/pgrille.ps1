<#  LA GRANDE GRILLE : 324 cellules, criblage sur 3 fenetres.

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
$sortie = 'C:\MT5_work\resultats\pgrille'
$ea     = 'CANAL_SCALP_GRID_V2G'
$toutes = Get-Content (Join-Path $sortie '_cellules.txt') | Where-Object { $_.Trim() }
$cells  = @(); for ($i = $Part; $i -lt $toutes.Count; $i += $Parts) { $cells += $toutes[$i] }

# CRIBLAGE : une fenetre mecanique sur deux. Les trois autres restent AVEUGLES.
$fenetres = @(@('2025.01.01','2025.05.01'),
              @('2025.09.01','2026.01.01'),
              @('2026.05.01','2026.09.01'))

# --- garde 1 : la couverture des ticks
$tk = "$Install\bases\PUPrime-Demo\ticks\BTCUSD"
$manque = @()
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
foreach ($g in @(@('g_beAttente',5,'correctif des stops'),
                 @('InpLotIncrement',3,'echelle additive'),
                 @('InpEntreeHorsPct',4,'entree hors canal'),
                 @('InpSLvertPct',5,'SL de panier vert'),
                 @('vertArmable',3,'garde armable du SL vert'))) {
  $n = (Select-String -Path $s -Pattern $g[0] -EA SilentlyContinue).Count
  if ($n -lt $g[1]) { "LA SOURCE N A PAS $($g[2]) ($n occurrence) -- j arrete"; exit 1 }
}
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
foreach ($f in $fenetres) {
  $du = $f[0]; $au = $f[1]
  foreach ($c in $cells) {
    $nom = 'f' + ($du -replace '\.','') + '_' + $c
    $rap = Join-Path (Join-Path $sortie $nom) "$ea.htm"
    if (Test-Path $rap) { $saute++; continue }     # REPRENABLE
    Copy-Item (Join-Path $sortie "$c.set") $setFile -Force
    & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $Install -Liste $liste `
        -Sortie (Join-Path $sortie $nom) -Du $du -Au $au -Depot 10000 -Model 4 2>&1 | Out-Null
    if (Test-Path $rap) { $fait++ } else { $rate++; "  RATE : $nom" }
    if ((($fait + $rate) % 25) -eq 0) {
      $e = ((Get-Date) - $t00).TotalMinutes
      "  [$Part] {0} faites, {1} sautees, {2} ratees -- {3:N1} min, {4:N1} s/passe" -f $fait, $saute, $rate, $e, ($e*60/[math]::Max($fait,1))
    }
  }
}
"[$Install part $Part] FINI a $(Get-Date -Format 'HH:mm:ss') : $fait faites, $saute sautees, $rate ratees"

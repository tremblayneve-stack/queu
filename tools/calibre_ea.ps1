<#
  CALIBRER UN EA SUR UNE GRILLE, SANS SE MENTIR SUR LE RESULTAT.

  POURQUOI CE PROTOCOLE, ET PAS UNE OPTIMISATION NUE

  Balayer N configurations et annoncer la meilleure est le protocole qui a
  fabrique tous les faux positifs de ce depot : le +181 % de CANAL_FIBO_V2, le
  +1 243 $ de VModelGold. Le maximum d une grille est contamine par la taille
  de la grille -- c est la section 14.4 du registre, ou l achat a 10:00 NY sans
  aucune condition se classait 20e sur 1 328 cellules.

  Trois garde-fous, imposes par la structure de ce script :

   1. LA CALIBRATION NE VOIT QU UNE FENETRE. Le script tourne sur la fenetre
      -Du/-Au. La fenetre de confirmation n est PAS touchee ici : elle est
      jouee separement, apres coup, par `confirme_ea.ps1`. Le seul chiffre
      qu on a le droit d annoncer est celui de la fenetre de confirmation.

   2. LA GRILLE ENTIERE EST CONSERVEE, pas seulement son maximum. Sans la
      distribution complete on ne peut pas dire si le meilleur sort du lot.
      `lit_calibration.py` rend le classement ET la dispersion.

   3. LE TEMOIN RESTE OBLIGATOIRE. Une configuration calibree qui gagne sur la
      fenetre de confirmation doit encore battre des entrees au hasard
      APPARIEES EN DIRECTION (`temoin_conf_nas.py`), sinon elle ne mesure que
      l orientation du marche. C est ce controle qui a refute
      ConfluenceEA_NAS100 sur NAS100.s (section 20).

  Model=1 (OHLC M1) est utilise pour la grille, parce que pour CET EA
  l equivalence avec les ticks reels est mesuree : +319 $ contre +318 $, PF
  1,32 des deux cotes (section 19.2). La confirmation, elle, tourne en ticks
  reels. Ne pas reprendre ce raccourci pour un autre EA sans le verifier.
#>
param(
  [string] $Install = 'C:\MT5_Demo3',
  [string] $EA      = 'ConfluenceEA_NAS100',
  [string] $Relatif = 'ConfluenceEA_NAS100.mq5',
  [string] $Symbole = 'BTCUSD',
  [string] $TF      = 'M15',
  [string] $Du      = '2023.01.02',
  [string] $Au      = '2025.01.01',
  [int]    $Model   = 1,
  [string] $Sortie  = 'C:\MT5_work\resultats\calib',
  [int]    $Depart  = 1          # pour reprendre une serie interrompue
)

# --- LA GRILLE -------------------------------------------------------------
# Quatre parametres, ceux qui decident quand l EA entre et comment il sort.
# Volontairement grossiere : une grille fine ne calibre pas mieux, elle
# augmente seulement le nombre de cellules et donc l inflation du maximum.
# Le risque par trade n est PAS dans la grille : le dimensionner plus gros ne
# cree pas d avantage, il amplifie le resultat dans les deux sens.
$grille = @{
  'InpAdxThreshold'  = @('16.0','20.0','24.0','28.0')
  'InpMinConfluence' = @('2','3','4')
  'InpSL_ATR'        = @('1.0','1.5','2.0')
  'InpTP_ATR'        = @('2.0','3.0','4.0')
}

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
if (-not (Test-Path $setFile)) { Write-Output "ABANDON : reglages absents : $setFile"; exit 3 }
$base = Get-Content $setFile

New-Item -ItemType Directory -Force $Sortie | Out-Null

# Produit cartesien, ordre stable.
$cles = @('InpAdxThreshold','InpMinConfluence','InpSL_ATR','InpTP_ATR')
$cellules = @(@{})
foreach ($k in $cles) {
  $suivant = @()
  foreach ($c in $cellules) { foreach ($v in $grille[$k]) {
    $n = @{}; foreach ($kk in $c.Keys) { $n[$kk] = $c[$kk] }; $n[$k] = $v; $suivant += $n
  } }
  $cellules = $suivant
}

$carte = Join-Path $Sortie 'cellules.csv'
if ($Depart -le 1) { ('cellule;' + ($cles -join ';')) | Set-Content -Encoding ascii $carte }

Write-Output "CALIBRATION : $($cellules.Count) cellules, $EA sur $Symbole $TF, du $Du au $Au, Model=$Model"
Write-Output ('=' * 104)
Write-Output "  La fenetre de confirmation n est PAS jouee ici. Le chiffre de cette grille"
Write-Output "  ne doit JAMAIS etre annonce comme un resultat."
Write-Output ''

$i = 0
foreach ($c in $cellules) {
  $i++
  if ($i -lt $Depart) { continue }
  $nom = 'cell{0:D3}' -f $i
  # Une seule ligne changee par parametre, et on le verifie.
  $txt = $base | ForEach-Object {
    $k = ($_ -split '=')[0].Trim()
    if ($c.ContainsKey($k)) { "$k=$($c[$k])" } else { $_ }
  }
  $vus = ($txt | Where-Object { $cles -contains ($_ -split '=')[0].Trim() }).Count
  if ($vus -ne $cles.Count) {
    Write-Output "  $nom ABANDON : $vus parametres trouves dans les reglages, $($cles.Count) attendus."
    exit 4
  }
  $txt | Set-Content -Encoding ascii $setFile
  ("$nom;" + (($cles | ForEach-Object { $c[$_] }) -join ';')) | Add-Content -Encoding ascii $carte

  $liste = Join-Path $Sortie 'liste.csv'
  'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
  "$EA;$Relatif;$Symbole;$TF" | Add-Content -Encoding ascii $liste

  $t0 = Get-Date
  & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
      -Sortie (Join-Path $Sortie $nom) -Du $Du -Au $Au -Model $Model 2>&1 | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds

  $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
  $etat = if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' }
  Write-Output ("  [{0,3}/{1}] {2}  ADX {3,-4} conf {4} SL {5,-3} TP {6,-3}  {7,6:N0} s  {8}" -f `
                $i, $cellules.Count, $nom, $c['InpAdxThreshold'], $c['InpMinConfluence'], `
                $c['InpSL_ATR'], $c['InpTP_ATR'], $sec, $etat)
}

# On remet les reglages d origine : laisser une cellule de grille en place
# ferait tourner la prochaine mesure sur des parametres calibres sans qu on
# s en apercoive.
$base | Set-Content -Encoding ascii $setFile
Write-Output ''
Write-Output "Reglages d origine remis dans $setFile"
Write-Output "Lire la grille : python tools\lit_calibration.py $Sortie"

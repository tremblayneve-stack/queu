<#
  BALAYAGE DE L ECART MINIMUM AVANT RENFORT -- CANAL_SCALP_GRID_V2.

  Demande de l utilisateur : ne faire varier QUE `InpEcartMinAtr` (« ecart mini
  depuis le dernier ajout, en ATR »), et chercher a atteindre le palier 6 -- le
  maximum de `InpMaxParSens` -- le moins souvent possible.

  POURQUOI UN BALAYAGE COMPLET ET PAS OPTUNA. Sur UN seul parametre, un
  balayage donne la COURBE DE REPONSE entiere, et c est elle qui dit si l effet
  est reel : le registre (section 21.3) a etabli qu une reponse qui zigzague
  signale du bruit, et qu un optimum colle a une borne signale un
  surajustement. Optuna echantillonne inegalement et cache justement cette
  courbe. Le balayage repond donc mieux a la question posee -- si une recherche
  Optuna est quand meme voulue par-dessus, elle se greffe ensuite.

  CE QUI EST MESURE, pour chaque valeur :
    - le net et le drawdown en EQUITY (un grid se juge sur le drawdown) ;
    - le nombre d entrees a chaque palier, compte EXACTEMENT dans le
      commentaire des transactions : l EA ecrit « CSG A<n> » a l achat et
      « CSG V<n> » a la vente, ou n est le palier ;
    - le palier maximum atteint, et le nombre de fois ou le palier 6 est touche.

  Les reglages de depart sont ceux de l utilisateur, extraits de son graphique
  par `tools/set_depuis_graphique.py`. Un seul parametre bouge, et le fichier
  de reglages est remis en etat a la fin.
#>
param(
  [string]   $Install = 'C:\MT5_Demo3',
  [string]   $EA      = 'CANAL_SCALP_GRID_V2',
  [string]   $Relatif = 'Crib\CANAL_SCALP_GRID_V2.mq5',
  [string]   $Symbole = 'BTCUSD',
  [string]   $TF      = 'M5',
  [string]   $Du      = '2026.08.01',
  [string]   $Au      = '2026.12.01',
  [int]      $Model   = 4,
  [string]   $Sortie  = 'C:\MT5_work\resultats\v2_ecart',
  [string[]] $Valeurs = @('0.25','0.50','0.75','1.00','1.50','2.00','3.00','4.00')
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
if (-not (Test-Path $setFile)) { Write-Output "ABANDON : reglages absents : $setFile"; exit 3 }
$base = Get-Content $setFile
if (-not ($base | Where-Object { $_ -match '^InpEcartMinAtr=' })) {
  Write-Output "ABANDON : InpEcartMinAtr absent des reglages. Rien n a ete lance."; exit 4
}
$depart = ($base | Where-Object { $_ -match '^InpEcartMinAtr=' }) -replace '^InpEcartMinAtr=',''

New-Item -ItemType Directory -Force $Sortie | Out-Null
$nomModele = if ($Model -eq 4) { 'ticks reels' } else { 'OHLC M1' }
Write-Output "BALAYAGE de InpEcartMinAtr -- $EA sur $Symbole, du $Du au $Au, $nomModele"
Write-Output ('=' * 104)
Write-Output "  reglages de depart : ceux de l utilisateur. InpEcartMinAtr vaut $depart chez lui."
Write-Output "  un seul parametre bouge ; tout le reste est inchange."
Write-Output ''

foreach ($v in $Valeurs) {
  $txt = $base | ForEach-Object {
    if ($_ -match '^InpEcartMinAtr=') { "InpEcartMinAtr=$v" } else { $_ }
  }
  $bouges = (Compare-Object $base $txt | Measure-Object).Count
  if ($bouges -ne 2) {   # une ligne retiree + une ajoutee
    Write-Output "  ecart $v : ABANDON, $bouges difference(s) au lieu de 2."; continue
  }
  $txt | Set-Content -Encoding ascii $setFile

  $liste = Join-Path $Sortie 'liste.csv'
  'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
  "$EA;$Relatif;$Symbole;$TF" | Add-Content -Encoding ascii $liste

  $nom = 'ecart' + ($v -replace '\.','p')
  $t0 = Get-Date
  & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
      -Sortie (Join-Path $Sortie $nom) -Du $Du -Au $Au -Model $Model 2>&1 | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds
  $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
  Write-Output ("  InpEcartMinAtr = {0,-5}  {1,6:N0} s  {2}" -f $v, $sec,
                $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' }))
}

$base | Set-Content -Encoding ascii $setFile
Write-Output ''
Write-Output "Reglages de l utilisateur remis dans $setFile (InpEcartMinAtr = $depart)"
Write-Output "Lire : python tools\lit_balayage_ecart.py $Sortie"

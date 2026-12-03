<#
  CONFIRMER UNE CONFIGURATION CALIBREE SUR UNE FENETRE QU ELLE N A PAS VUE.

  C est l etape qui donne le seul chiffre annoncable. La grille de
  `calibre_ea.ps1` sert a CHOISIR ; elle ne mesure rien, parce que le maximum
  d une grille est contamine par la taille de la grille.

  Deux precautions imposees ici :

   1. TICKS REELS (Model=4). La grille tourne en OHLC M1 pour la vitesse ; la
      confirmation, non. C est ce test qui a fait tomber CANAL_FIBO_V2 de
      +18 077 $ a -5 973 $ (section 13.3).

   2. PLUSIEURS CELLULES, PAS SEULEMENT LA PREMIERE. Si la meilleure cellule
      confirme et que ses voisines s effondrent, le « reglage optimal » est un
      accident de la grille. Une configuration qui tient debout a des voisines
      qui tiennent debout aussi.

  Les reglages d origine sont remis a la fin : laisser une cellule calibree
  dans le .set ferait tourner la prochaine mesure sur des parametres optimises
  sans qu on s en apercoive.
#>
param(
  [string] $Install = 'C:\MT5_Demo3',
  [string] $EA      = 'ConfluenceEA_NAS100',
  [string] $Relatif = 'Crib\ConfluenceEA_NAS100.mq5',
  [string] $Symbole = 'BTCUSD',
  [string] $TF      = 'M15',
  [string] $Du      = '2025.01.02',
  [string] $Au      = '2026.12.01',
  [int]    $Model   = 4,
  [string] $Grille  = 'C:\MT5_work\resultats\calib',
  [string] $Sortie  = 'C:\MT5_work\resultats\confirme',
  [string[]] $Cellules = @('cell108','cell107','cell104','cell090')
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$carte = Join-Path $Grille 'cellules.csv'
if (-not (Test-Path $carte)) { Write-Output "ABANDON : carte des cellules absente : $carte"; exit 3 }
$lignes = @(Import-Csv $carte -Delimiter ';')

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$base = Get-Content $setFile
$cles = @('InpAdxThreshold','InpMinConfluence','InpSL_ATR','InpTP_ATR')

New-Item -ItemType Directory -Force $Sortie | Out-Null
$nomModele = if ($Model -eq 4) { 'ticks reels' } else { 'OHLC M1' }
Write-Output "CONFIRMATION : $($Cellules.Count) cellules, $EA sur $Symbole $TF, du $Du au $Au, $nomModele"
Write-Output ('=' * 104)
Write-Output "  Fenetre JAMAIS vue par la grille. C est le seul chiffre annoncable."
Write-Output ''

foreach ($nom in $Cellules) {
  $r = $lignes | Where-Object { $_.cellule -eq $nom }
  if (-not $r) { Write-Output "  $nom introuvable dans la carte."; continue }

  $txt = $base | ForEach-Object {
    $k = ($_ -split '=')[0].Trim()
    if ($cles -contains $k) { "$k=$($r.$k)" } else { $_ }
  }
  $vus = ($txt | Where-Object { $cles -contains ($_ -split '=')[0].Trim() }).Count
  if ($vus -ne $cles.Count) { Write-Output "  $nom ABANDON : $vus parametres au lieu de $($cles.Count)."; continue }
  $txt | Set-Content -Encoding ascii $setFile

  $liste = Join-Path $Sortie 'liste.csv'
  'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
  "$EA;$Relatif;$Symbole;$TF" | Add-Content -Encoding ascii $liste

  $t0 = Get-Date
  & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
      -Sortie (Join-Path $Sortie $nom) -Du $Du -Au $Au -Model $Model 2>&1 | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds
  $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
  Write-Output ("  {0}  ADX {1,-4} conf {2} SL {3,-3} TP {4,-3}  {5,6:N0} s  {6}" -f `
                $nom, $r.InpAdxThreshold, $r.InpMinConfluence, $r.InpSL_ATR, $r.InpTP_ATR, `
                $sec, $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' }))
}

$base | Set-Content -Encoding ascii $setFile
Write-Output ''
Write-Output "Reglages d origine remis dans $setFile"

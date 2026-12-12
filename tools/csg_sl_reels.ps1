<#
  REJOUER CHAQUE SL PANIER REEL AVEC CHAQUE GARDE-FOU DE CANAL_SCALP_GRID_V2G.

  Entree : la liste des evenements ecrite par
      python tools\csg_sl_reels.py extraire --deals <...>\MQL5\Files\deals_csg.csv --sortie <...>\sl_reels.csv
  Pour chaque evenement : une passe en TICKS REELS du jour ou le panier a commence
  au lendemain du stop, sur le symbole de l evenement, pour chaque variante
  fabriquee par tools\csg_garde_set.py (reglages REELS de l utilisateur).
#>
param(
  [string] $Install    = 'C:\MT5_Demo3',
  [string] $Evenements = 'C:\MT5_work\resultats\v2g_sl\sl_reels.csv',
  [string] $TF         = 'M5',
  [string] $Sortie     = 'C:\MT5_work\resultats\v2g_sl',
  [string]   $Base      = '',     # ex. 25_e3p0_x2 : nouvelle base pour toutes les variantes
  [string]   $Seulement = ''      # ex. '0,3,35' : seulement ces variantes (vide = toutes)
)
$EA = 'CANAL_SCALP_GRID_V2G'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
if (-not (Test-Path $Evenements)) { Write-Output "ABANDON : evenements absents : $Evenements"; exit 3 }
$reel = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set'
if (-not (Test-Path $reel)) { Write-Output "ABANDON : reglages reels absents : $reel"; exit 3 }

New-Item -ItemType Directory -Force $Sortie | Out-Null
$prefixe = Join-Path $Sortie 'v2g'
Get-ChildItem "$prefixe`_*.set" -EA SilentlyContinue | Remove-Item -Force
python (Join-Path $PSScriptRoot 'csg_garde_set.py') --set $reel --sortie $prefixe --base "$Base" --seulement "$Seulement" | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Output 'ABANDON : fabrication des reglages refusee.'; exit 4 }
$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$liste = Join-Path $Sortie 'liste.csv'

foreach ($ev in @(Import-Csv $Evenements -Delimiter ';')) {
  'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
  "$EA;Crib\$EA.mq5;$($ev.symbole);$TF" | Add-Content -Encoding ascii $liste
  foreach ($s in (Get-ChildItem "$prefixe`_*.set")) {
    $var = $s.BaseName -replace '^v2g_',''
    Copy-Item $s.FullName $setFile -Force
    $nom = ('e{0:D2}_{1}' -f [int]$ev.num, $var)
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $ev.du -Au $ev.au -Model 4 2>&1 | Out-Null
    $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
    Write-Output ("  evenement {0} ({1})  {2,-22} {3}" -f $ev.num, $ev.du, $var,
                  $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' }))
  }
}
Write-Output "Lire : python tools\csg_sl_reels.py lire --evenements $Evenements --dossier $Sortie"

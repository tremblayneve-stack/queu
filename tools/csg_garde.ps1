<#
  LES CINQ GARDE-FOUS DE CANAL_SCALP_GRID_V2G, MESURES UN PAR UN.

  Pour chaque variante fabriquee par `tools/csg_garde_set.py` (0 = aucun
  garde-fou, 1 a 5 = un seul, 6 = tous, 7 = verrou de bascule, 8 = B, 9 = C, 10 = D lots fixes, 11 a 14 = mouvement fort, 15 a 22 = canal TF sup, journee, spread, ADX, 23 a 31 = grille ecart x lots, 32 a 34 = canal gardien) et pour chacune des deux fenetres du
  registre, une passe en TICKS REELS sur BTCUSD M5 avec les reglages REELS de
  l utilisateur. Rien d autre ne bouge.

  La variante 0 est le CONTROLE : sur la fenetre 2026.08-12 elle doit rendre le
  meme net que la V2 (-5 964 $, registre 24.2). Si ce n est pas le cas, la V2G
  ne reproduit pas la V2 et AUCUN autre chiffre ne doit etre lu.
#>
param(
  [string]   $Install = 'C:\MT5_Demo3',
  [string]   $Symbole = 'BTCUSD',
  [string]   $TF      = 'M5',
  [int]      $Model   = 4,
  [string]   $Sortie  = 'C:\MT5_work\resultats\v2g_garde',
  [string[]] $Fenetres = @('2026.04.01-2026.08.01', '2026.08.01-2026.12.01'),
  [string]   $Base      = '',     # ex. 25_e3p0_x2 : nouvelle base pour toutes les variantes
  [string]   $Seulement = ''      # ex. '0,3,35' : seulement ces variantes (vide = toutes)
)
$EA = 'CANAL_SCALP_GRID_V2G'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$reel = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set'
if (-not (Test-Path $reel)) { Write-Output "ABANDON : reglages reels absents : $reel"; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null
$prefixe = Join-Path $Sortie 'v2g'
Get-ChildItem "$prefixe`_*.set" -EA SilentlyContinue | Remove-Item -Force
# la base est notee : le lecteur sait alors que la ligne 0 n est plus la V2
if ($Base) { $Base | Set-Content -Encoding ascii (Join-Path $Sortie 'base.txt') }
else { Remove-Item (Join-Path $Sortie 'base.txt') -EA SilentlyContinue }
# 12 decembre : PowerShell SUPPRIME un argument qui est la chaine vide avant de
# le passer a un executable natif, donc --base "" devenait --base tout court et
# argparse refusait ("expected one argument"). La forme --cle=valeur survit au vide.
python (Join-Path $PSScriptRoot 'csg_garde_set.py') --set $reel --sortie $prefixe "--base=$Base" "--seulement=$Seulement"
if ($LASTEXITCODE -ne 0) { Write-Output 'ABANDON : fabrication des reglages refusee.'; exit 4 }

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

foreach ($f in $Fenetres) {
  $du, $au = $f -split '-'
  foreach ($s in (Get-ChildItem "$prefixe`_*.set" | Sort-Object Name)) {
    $var = $s.BaseName -replace '^v2g_',''
    Copy-Item $s.FullName $setFile -Force
    $nom = 'f' + ($du -replace '\.','') + '_' + $var
    $t0 = Get-Date
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $du -Au $au -Model $Model 2>&1 | Out-Null
    $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
    Write-Output ("  {0} -> {1}  {2,6:N0} s  {3}" -f $f, $var, ((Get-Date) - $t0).TotalSeconds,
                  $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' }))
  }
}
Write-Output "Lire : python tools\lit_csg_garde.py $Sortie"

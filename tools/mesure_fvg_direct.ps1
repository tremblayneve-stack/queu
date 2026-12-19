<#
  Ce que fait l entree directe dans un FVG, mesuree sur l EA reel.

  Aucun filtre : des que le prix est dans la zone, on entre. C est la regle
  demandee, telle quelle. Elle est deja mesuree sur le banc Python
  (hypothese A, « = hasard », esperance nette -0,028 R sur NAS100.s) ; ceci la
  verifie sur l EA, en ticks reels, avec les couts du courtier.

  Le balayage sert a voir si le resultat tient quand on bouge le voisinage
  (regle 35.3) : pas de point unique.

      powershell -File tools\mesure_fvg_direct.ps1 -Fenetre calibrage
#>
param(
  [ValidateSet('calibrage','confirmation','t3')]
  [string] $Fenetre = 'calibrage',
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Symbole = 'NAS100.s',
  [string] $Racine  = 'C:\MT5_work\resultats\fvg_direct'
)
$ErrorActionPreference = 'Stop'
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path

$periodes = @{
  calibrage    = @{ Du = '2026.06.01'; Au = '2026.12.01' }
  confirmation = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  t3           = @{ Du = '2025.06.01'; Au = '2026.01.01' }
}

# Trois objectifs x trois marges de stop. Neuf cellules : assez pour voir si
# un eventuel gain tient dans son voisinage, pas assez pour pecher un point.
$bras = @(
  'InpRR          = 1.0 2.0 3.0'
  'InpSLbufferAtr = 0.1 0.2 0.4'
  'InpFvgTF       = 15'
  'InpSens        = 0'
  'InpTradeEnabled = true'
  'InpJournal     = false'
)

$p = $periodes[$Fenetre]
$fich = Join-Path $env:TEMP "batterie_fvg_direct.txt"
$bras | Set-Content -Encoding ascii $fich

Write-Output "ENTREE DIRECTE DANS LE FVG : fenetre $Fenetre, du $($p.Du) au $($p.Au)"
Write-Output "  $Symbole M5, ticks reels, 9 cellules"
Write-Output ''

& (Join-Path $ici 'batterie_ea.ps1') `
    -Install $Install -EA 'FVG_ENTREE_DIRECTE' `
    -Relatif 'Queu\FVG_ENTREE_DIRECTE.mq5' `
    -Symbole $Symbole -TF 'M5' -Du $p.Du -Au $p.Au -Model 4 `
    -Batterie $fich -Sortie (Join-Path $Racine $Fenetre)

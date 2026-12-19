<#
  CONSERVATEUR CONTRE AGRESSIF, SUR L EA REEL.

  Protocole fige d avance : docs\PREENREGISTREMENT_FVGLE_PROFIL.md.
  Ce script n invente rien, il execute ce qui y est ecrit.

  InpProfile ECRASE InpMinConfluences et InpMinScore :
    profil 0 -> 4 confluences, score = InpMinScore + 10
    profil 1 -> 3 confluences, score = InpMinScore
  Le croisement se recouvre donc volontairement, et c001/c005 puis c002/c006
  comparent 4 confluences contre 3 A SCORE CONSTANT.

      powershell -File tools\mesure_profil_fvgle.ps1 -Fenetre calibrage
#>
param(
  [ValidateSet('calibrage','confirmation','t3')]
  [string] $Fenetre = 'calibrage',
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Symbole = 'NAS100.s',
  [string] $Racine  = 'C:\MT5_work\resultats\fvgle_profil'
)
$ErrorActionPreference = 'Stop'
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path

$periodes = @{
  calibrage    = @{ Du = '2026.06.01'; Au = '2026.12.01' }
  confirmation = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  t3           = @{ Du = '2025.06.01'; Au = '2026.01.01' }
}

# L ordre des valeurs fixe la numerotation des cellules du tableau
# pre-enregistre : c001..c003 = profil 0, c004..c006 = profil 1.
$bras = @(
  'InpProfile   = 0 1'
  'InpMinScore  = 45 55 65'
)

$p = $periodes[$Fenetre]
$fich = Join-Path $env:TEMP "batterie_fvgle_profil.txt"
$bras | Set-Content -Encoding ascii $fich
$sortie = Join-Path $Racine $Fenetre

Write-Output "PROFIL DU FVGLE : fenetre $Fenetre, du $($p.Du) au $($p.Au)"
Write-Output "  $Symbole M5, ticks reels, 6 cellules"
Write-Output '  Le calibrage sert a CHOISIR. Seule la confirmation decide.'
Write-Output ''

& (Join-Path $ici 'batterie_ea.ps1') `
    -Install $Install -EA 'FvgLiquidityEngine' `
    -Relatif 'Queu\FvgLiquidityEngine.mq5' `
    -Symbole $Symbole -TF 'M5' -Du $p.Du -Au $p.Au -Model 4 `
    -Batterie $fich -Sortie $sortie

Write-Output ''
Write-Output "Lire : python tools\lit_rapports.py $sortie FvgLiquidityEngine"

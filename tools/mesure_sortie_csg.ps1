<#
  LA SORTIE EN DEUX ETAGES DE CANAL_SCALP_GRID_V2, MESUREE.

  Protocole fige d avance : docs\PREENREGISTREMENT_CSG_SORTIE_DEUX_ETAGES.md.
  Ce script n invente rien, il execute ce qui y est ecrit.

  Trois bras, deux fenetres. Chaque bras est une batterie d UNE cellule : on
  reutilise `batterie_ea.ps1` parce qu il verifie, pour chaque cellule, que
  les lignes modifiees dans le fichier de reglages correspondent exactement
  aux parametres demandes. Sans ce controle, une faute de nom mesurerait la
  configuration de depart en croyant mesurer un bras.

  POURQUOI UN TEMOIN PASSIF (bras C). L ancienne mecanique coupait les gains a
  0,0156 $. N importe quoi qui la desarme peut paraitre meilleur. Le bras C,
  qui n a aucune sortie active, dit si le bras B gagne par SA sortie ou
  seulement parce qu il a desarme l ancienne.

      powershell -File tools\mesure_sortie_csg.ps1
      powershell -File tools\mesure_sortie_csg.ps1 -Fenetre confirmation
#>
param(
  [ValidateSet('calibrage','confirmation','sensibilite')]
  [string] $Fenetre = 'calibrage',
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Symbole = 'BTCUSD',
  [string] $TF      = 'M1',
  [string] $Racine  = 'C:\MT5_work\resultats\csg_sortie'
)

$ErrorActionPreference = 'Stop'
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path

# --- les deux fenetres, telles que pre-enregistrees ------------------------
$periodes = @{
  calibrage    = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  confirmation = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  sensibilite  = @{ Du = '2026.06.01'; Au = '2026.09.01' }
}

# --- les trois bras, tels que pre-enregistres ------------------------------
# Chaque bras donne UNE cellule : une seule valeur par parametre.
$bras = [ordered]@{
  'A_ancienne' = @(
    'InpSortieSimple  = false'
    'InpFermTousVerts = true'
    'InpTrailDollar   = 100.0'
    'InpCloseVert     = true'
  )
  'B_deux_etages' = @(
    'InpSortieSimple  = true'
    'InpSortiePartMed = 80.0'
    'InpFermTousVerts = false'
    'InpTrailDollar   = 0.0'
    'InpCloseVert     = false'
  )
  'C_temoin_passif' = @(
    'InpSortieSimple  = false'
    'InpFermTousVerts = false'
    'InpTrailDollar   = 0.0'
    'InpCloseVert     = false'
  )
}

# Le balayage de sensibilite est DECLARE EXPLORATOIRE dans le
# pre-enregistrement : il regarde la forme de la reponse, il ne choisit pas
# une valeur. Son maximum n est pas un resultat.
$sensibilite = @(
  'InpSortieSimple  = true'
  'InpSortiePartMed = 50.0 65.0 80.0 95.0'
  'InpFermTousVerts = false'
  'InpTrailDollar   = 0.0'
  'InpCloseVert     = false'
)

$p = $periodes[$Fenetre]
$lots = if ($Fenetre -eq 'sensibilite') { [ordered]@{ 'S_part_mediane' = $sensibilite } } else { $bras }

Write-Output "MESURE DE LA SORTIE : fenetre $Fenetre, du $($p.Du) au $($p.Au)"
Write-Output "  $Symbole $TF, ticks reels, $($lots.Count) bras"
Write-Output ('=' * 104)
Write-Output '  Le calibrage sert a CHOISIR. Seule la confirmation decide.'
Write-Output ''

$t0 = Get-Date
foreach ($nom in $lots.Keys) {
  $fich = Join-Path $env:TEMP "batterie_csg_$nom.txt"
  $lots[$nom] | Set-Content -Encoding ascii $fich
  $sortie = Join-Path $Racine "$Fenetre`_$nom"

  Write-Output ">>> bras $nom"
  & (Join-Path $ici 'batterie_ea.ps1') `
      -Install $Install -EA 'CANAL_SCALP_GRID_V2' `
      -Relatif 'Crib\CANAL_SCALP_GRID_V2.mq5' `
      -Symbole $Symbole -TF $TF -Du $p.Du -Au $p.Au -Model 4 `
      -Batterie $fich -Sortie $sortie
  Write-Output ''
}

Write-Output ("Termine en {0:N0} min." -f ((Get-Date) - $t0).TotalMinutes)
Write-Output "Lire : python tools\lit_rapports.py $Racine\$Fenetre`_<bras> CANAL_SCALP_GRID_V2"

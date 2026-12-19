<#
  LA MATRICE : les 15 cellules de csg_matrice_set.py sur les 7 quinzaines
  du tableau de la section 56, celles ou le proprietaire veut savoir jusqu ou
  le compte monte avant de mourir.

  -Etage A, B ou C pour n en lancer qu un ; vide = les trois, dans l ordre.
  L ordre compte : A fige tout sauf la sortie, B tout sauf les lots, C tout
  sauf la protection. La cellule A_e8020 est le temoin des trois.
#>
param(
  [string]   $Install  = 'C:\MT5_Demo3',
  [string]   $EA       = 'CANAL_SCALP_GRID_V2G',
  [string]   $Symbole  = 'BTCUSD',
  [string]   $TF       = 'M5',
  [double]   $Depot    = 10000,
  [int]      $Model    = 4,
  [string]   $Etage    = '',
  [string]   $Sortie   = 'C:\MT5_work\resultats\csg_matrice',
  [string[]] $Fenetres = @('2026.01.01-2026.01.15','2026.01.15-2026.01.29','2026.01.29-2026.02.12','2026.02.12-2026.02.26','2026.02.26-2026.03.12','2026.03.12-2026.03.26','2026.03.26-2026.04.09')
)

$exe = Join-Path $Install 'terminal64.exe'
if (-not (Test-Path $exe)) { Write-Output "ABANDON : $exe absent."; exit 2 }
$deja = Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$motif = if ($Etage) { "mx_${Etage}_*.set" } else { 'mx_*.set' }
$cells = Get-ChildItem (Join-Path $Sortie $motif) -ErrorAction SilentlyContinue | Sort-Object Name
if (-not $cells) { Write-Output "ABANDON : aucun $motif dans $Sortie."; exit 4 }

$fen = @()
foreach ($f in $Fenetres) { $p = $f -split '-'; $fen += ,@($p[0], $p[1]) }

Write-Output ("{0} cellule(s) x {1} quinzaine(s) = {2} passe(s)" -f $cells.Count, $fen.Count, ($cells.Count * $fen.Count))
$t0 = Get-Date
$n = 0
foreach ($s in $cells) {
  $cell = $s.BaseName -replace '^mx_', ''
  Copy-Item $s.FullName $setFile -Force
  foreach ($f in $fen) {
    $nom = 'f' + ($f[0] -replace '\.', '') + '_' + $cell
    if (Test-Path (Join-Path (Join-Path $Sortie $nom) "$EA.htm")) { $n++; continue }
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $f[0] -Au $f[1] -Depot $Depot -Model $Model 2>&1 | Out-Null
    if (Test-Path (Join-Path (Join-Path $Sortie $nom) "$EA.htm")) { $n++ }
  }
  Write-Output ("  {0,-12} fait ({1} rapport(s), {2:N0} s)" -f $cell, $n, ((Get-Date) - $t0).TotalSeconds)
}
Write-Output ("{0} rapport(s) en {1:N0} s" -f $n, ((Get-Date) - $t0).TotalSeconds)

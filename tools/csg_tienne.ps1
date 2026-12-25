<#
  TROIS GRILLES x DEUX SORTIES, sur la V2G PORTEE.

  Le proprietaire a demande le 11 decembre de relancer avec la version
  corrigee -- celle qui declare enfin InpSortiePartMed, InpSLmiChemin et
  InpSLsuiviCanal -- et d ajouter une question de son cru : garder le panier
  JUSQU A LA BORDURE OPPOSEE vaut-il mieux que son 80/20 a la mediane ?

  Les 22 passes du matin ne pouvaient pas y repondre : le binaire ignorait
  ces cles en silence, donc TOUTES les cellules tournaient avec la meme
  sortie a 100 % a la bordure. Ici la sortie est une dimension a part, donc
  l ecart e1 - e2 a grille identique est attribuable a la SORTIE SEULE.

  Fenetres : celles des sections 24 et 25, pour pouvoir comparer aux chiffres
  du matin. 2026.08-12 est BRULEE (c est la ou vivent le -5964 $ et l optimum
  c010) ; 2026.04-08 n a jamais servi a choisir quoi que ce soit. Une seule
  des deux est donc aveugle, et une cellule positive sur les deux n aura ete
  confirmee qu UNE fois, pas deux. Ecrit avant d avoir vu un resultat.
#>
param(
  [string]   $Install  = 'C:\MT5_Demo5',
  [string]   $EA       = 'CANAL_SCALP_GRID_V2G',
  [string]   $Symbole  = 'BTCUSD',
  [string]   $TF       = 'M5',
  [double]   $Depot    = 10000,
  [int]      $Model    = 4,
  [string]   $Sortie   = 'C:\MT5_work\resultats\csg_tienne',
  [string[]] $Fenetres = @('2026.01.01-2026.01.15', '2026.01.15-2026.01.29', '2026.01.29-2026.02.12', '2026.02.12-2026.02.26', '2026.02.26-2026.03.12', '2026.03.12-2026.03.26', '2026.03.26-2026.04.09', '2026.04.09-2026.04.23', '2026.04.23-2026.05.07', '2026.05.07-2026.05.21', '2026.05.21-2026.06.04', '2026.06.04-2026.06.18', '2026.06.18-2026.07.02', '2026.07.02-2026.07.16', '2026.07.16-2026.07.30', '2026.07.30-2026.08.13', '2026.08.13-2026.08.27', '2026.08.27-2026.09.10', '2026.09.10-2026.09.24', '2026.09.24-2026.10.08', '2026.10.08-2026.10.22', '2026.10.22-2026.11.05', '2026.11.05-2026.11.19', '2026.11.19-2026.12.03')
)

$exe = Join-Path $Install 'terminal64.exe'
if (-not (Test-Path $exe)) { Write-Output "ABANDON : $exe absent."; exit 2 }
$deja = Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

New-Item -ItemType Directory -Force $Sortie | Out-Null
$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$cells = Get-ChildItem (Join-Path $Sortie 'tienne_*.set') | Sort-Object Name
if (-not $cells) { Write-Output "ABANDON : aucun gs_*.set dans $Sortie."; exit 4 }

$fen = @()
foreach ($f in $Fenetres) { $p = $f -split '-'; $fen += ,@($p[0], $p[1]) }

Write-Output ("{0} cellule(s) x {1} fenetre(s) = {2} passe(s)" -f $cells.Count, $fen.Count, ($cells.Count * $fen.Count))
$t0 = Get-Date
$n = 0
foreach ($s in $cells) {
  $cell = $s.BaseName -replace '^tienne_', ''
  Copy-Item $s.FullName $setFile -Force
  foreach ($f in $fen) {
    $nom = 'f' + ($f[0] -replace '\.', '') + '_' + $cell
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $f[0] -Au $f[1] -Depot $Depot -Model $Model 2>&1 | Out-Null
    if (Test-Path (Join-Path (Join-Path $Sortie $nom) "$EA.htm")) { $n++ }
  }
  Write-Output ("  {0,-14} fait ({1} rapport(s), {2:N0} s)" -f $cell, $n, ((Get-Date) - $t0).TotalSeconds)
}
Write-Output ("{0} rapport(s) en {1:N0} s" -f $n, ((Get-Date) - $t0).TotalSeconds)
Write-Output "Lire : python tools\lit_pic.py $Sortie"



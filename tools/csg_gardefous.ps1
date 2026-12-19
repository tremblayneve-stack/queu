<#
  LES SEPT GARDE-FOUS, UN PAR UN, SUR UNE ECHELLE QUI SURVIT.

  A lancer APRES csg_echelles.ps1, avec -Echelle <nom> : le nom de l echelle
  retenue par cette premiere mesure. Les 22 passes du 11 decembre avaient
  deja teste ces garde-fous, mais sur la grille x3 a six crans avec 10 000 $,
  ou les onze variantes liquidaient le compte : la mesure ne disait rien.

  Apparie : memes fenetres, memes lots, un garde-fou de difference a la fois,
  plus une cellule "tous" et une cellule de base. Neuf cellules.

  COMPARAISONS MULTIPLES : sept tests sur les memes donnees. On ne retient un
  garde-fou que s il tient sur les DEUX moities disjointes de la periode,
  jugees a part. Fige avant toute mesure.
#>
param(
  [Parameter(Mandatory=$true)][string] $Echelle,
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Source  = 'C:\MT5_work\resultats\csg_echelles',
  [string] $Symbole = 'BTCUSD',
  [string] $TF      = 'M5',
  [int]    $Model   = 4,
  [int]    $Depot   = 500,
  [int]    $Jours   = 14,
  [string] $Debut   = '2026.01.01',
  [string] $Fin     = '2026.12.01',
  [string] $Sortie  = 'C:\MT5_work\resultats\csg_gardefous'
)
$EA = 'CANAL_SCALP_GRID_V2G'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$base = Join-Path $Source "ech_$Echelle.set"
if (-not (Test-Path $base)) { Write-Output "ABANDON : echelle introuvable : $base"; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null
$prefixe = Join-Path $Sortie 'gf'
python (Join-Path $PSScriptRoot 'csg_gardefous_set.py') --set $base --sortie $prefixe
if ($LASTEXITCODE -ne 0) { Write-Output 'ABANDON : fabrication des reglages refusee.'; exit 4 }

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

$d0 = [datetime]::ParseExact($Debut, 'yyyy.MM.dd', $null)
$dF = [datetime]::ParseExact($Fin,   'yyyy.MM.dd', $null)
$fen = @(); $c = $d0
while ($c.AddDays($Jours) -le $dF) {
  $fen += ,@($c.ToString('yyyy.MM.dd'), $c.AddDays($Jours).ToString('yyyy.MM.dd'))
  $c = $c.AddDays($Jours)
}
$gf = Get-ChildItem "$prefixe`_*.set" | Sort-Object Name
Write-Output ("echelle {0} | {1} fenetre(s) x {2} cellule(s) = {3} passes, depot {4} `$" -f `
              $Echelle, $fen.Count, $gf.Count, ($fen.Count * $gf.Count), $Depot)

foreach ($s in $gf) {
  $v = $s.BaseName -replace '^gf_',''
  Copy-Item $s.FullName $setFile -Force
  $n = 0; $t0 = Get-Date
  foreach ($f in $fen) {
    $nom = 'd' + ($f[0] -replace '\.','') + '_' + $v
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $f[0] -Au $f[1] -Depot $Depot -Model $Model 2>&1 | Out-Null
    if (Test-Path (Join-Path (Join-Path $Sortie $nom) "$EA.htm")) { $n++ }
  }
  Write-Output ("  {0,-12} {1,2} / {2} rapports  {3,5:N0} s" -f $v, $n, $fen.Count, ((Get-Date) - $t0).TotalSeconds)
}
Write-Output "Lire : python tools\lit_gardefous.py $Sortie $Depot"

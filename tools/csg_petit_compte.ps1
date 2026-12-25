<#
  LE PETIT COMPTE : 500 $, des fenetres COURTES, beaucoup de fenetres.

  La question n est plus "cet EA est-il rentable sur quatre mois" -- il ne
  l est pas, et le compte y est liquide. La question est celle du
  proprietaire : "si je depose 500 $, combien de fois sur dix puis-je
  retirer du profit avant de tout perdre, et combien ?"

  C est donc une DISTRIBUTION qu on mesure, pas une moyenne : une fenetre
  courte par echantillon, beaucoup d echantillons, et on compte. Une
  martingale gagne souvent un peu et perd tout rarement ; sur quatre mois la
  queue finit toujours par arriver, sur deux semaines pas forcement.

  Valeurs FIGEES avant d avoir vu un seul resultat : depot 500 $, fenetres
  de 14 jours sans recouvrement, BTCUSD M5, ticks reels.
#>
param(
  [string]   $Install  = 'C:\MT5_Demo3',
  [string]   $Symbole  = 'BTCUSD',
  [string]   $TF       = 'M5',
  [int]      $Model    = 4,
  [int]      $Depot    = 500,
  [int]      $Jours    = 14,
  [string]   $Debut    = '2026.01.01',
  [string]   $Fin      = '2026.12.01',
  [string]   $Sortie   = 'C:\MT5_work\resultats\csg_petit_compte',
  [string[]] $Variantes = @('0_sans', '5_urgence', '8_B_moderee', '9_C_optimisee', '10_D_lots_fixes')
)
$EA = 'CANAL_SCALP_GRID_V2G'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$reel = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set'
if (-not (Test-Path $reel)) { Write-Output "ABANDON : reglages reels absents : $reel"; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null
$prefixe = Join-Path $Sortie 'v2g'
python (Join-Path $PSScriptRoot 'csg_garde_set.py') --set $reel --sortie $prefixe | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Output 'ABANDON : fabrication des reglages refusee.'; exit 4 }

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

# les fenetres, decoupees d avance
$d0 = [datetime]::ParseExact($Debut, 'yyyy.MM.dd', $null)
$dF = [datetime]::ParseExact($Fin,   'yyyy.MM.dd', $null)
$fen = @()
$c = $d0
while ($c.AddDays($Jours) -le $dF) {
  $fen += ,@($c.ToString('yyyy.MM.dd'), $c.AddDays($Jours).ToString('yyyy.MM.dd'))
  $c = $c.AddDays($Jours)
}
Write-Output ("{0} fenetre(s) de {1} jours x {2} variante(s) = {3} passes, depot {4} `$" -f `
              $fen.Count, $Jours, $Variantes.Count, ($fen.Count * $Variantes.Count), $Depot)

foreach ($v in $Variantes) {
  $s = "$prefixe`_$v.set"
  if (-not (Test-Path $s)) { Write-Output "  variante ABSENTE : $v"; continue }
  Copy-Item $s $setFile -Force
  $n = 0
  foreach ($f in $fen) {
    $nom = 'd' + ($f[0] -replace '\.','') + '_' + $v
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $f[0] -Au $f[1] -Depot $Depot -Model $Model 2>&1 | Out-Null
    if (Test-Path (Join-Path (Join-Path $Sortie $nom) "$EA.htm")) { $n++ }
  }
  Write-Output ("  {0,-18} {1} / {2} rapports" -f $v, $n, $fen.Count)
}
Write-Output "Lire : python tools\lit_petit_compte.py $Sortie"

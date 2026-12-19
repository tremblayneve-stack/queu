<#
  LES ECHELLES DE LOTS SUR UN COMPTE DE 500 $.

  Le proprietaire a dit la vraie question le 11 decembre : il ne cherche pas
  un robot rentable pendant quatre mois. Il depose 500 $, veut retirer du
  profit pendant quelques jours, et accepte de tout perdre ensuite. Et il
  sait que ses lots actuels (grille x3, 20,05 BTC a plein) demandent 19 fois
  son depot en marge : c est cela qu il ajuste.

  On mesure donc une DISTRIBUTION, pas une moyenne : une fenetre courte par
  echantillon, beaucoup d echantillons, et on compte les gagnantes et les
  ruinees. Sur une martingale la moyenne est tiree par la queue et ne dit
  rien d utile.

  Seuls les LOTS changent (InpLotsFixes). Sa sortie simple, son partiel a
  80 %, son SL a mi-chemin suiveur et son canal M1/80 sont conserves tels
  quels, pour que l ecart soit attribuable aux lots et a rien d autre.

  Valeurs FIGEES avant toute mesure : depot 500 $, fenetres de 14 jours sans
  recouvrement, BTCUSD M5, ticks reels, six echelles de 0,06 a 0,40 BTC.
#>
param(
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Symbole = 'BTCUSD',
  [string] $TF      = 'M5',
  [int]    $Model   = 4,
  [int]    $Depot   = 500,
  [int]    $Jours   = 14,
  [string] $Debut   = '2026.01.01',
  [string] $Fin     = '2026.12.01',
  [string] $Sortie  = 'C:\MT5_work\resultats\csg_echelles'
)
$EA = 'CANAL_SCALP_GRID_V2G'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$reel = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set'
if (-not (Test-Path $reel)) { Write-Output "ABANDON : reglages reels absents : $reel"; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null
$prefixe = Join-Path $Sortie 'ech'
python (Join-Path $PSScriptRoot 'csg_echelles_set.py') --set $reel --sortie $prefixe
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
$ech = Get-ChildItem "$prefixe`_*.set" | Sort-Object Name
Write-Output ("{0} fenetre(s) de {1} jours x {2} echelle(s) = {3} passes, depot {4} `$" -f `
              $fen.Count, $Jours, $ech.Count, ($fen.Count * $ech.Count), $Depot)

foreach ($s in $ech) {
  $v = $s.BaseName -replace '^ech_',''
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
Write-Output "Lire : python tools\lit_echelles.py $Sortie $Depot"

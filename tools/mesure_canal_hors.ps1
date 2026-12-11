<#
  LA GEOMETRIE DU CANAL : quel TF x periode colle au prix du BTC ?

  Le proprietaire a demande le 11 decembre quel TF x periode "respecte le
  mieux les deplacements du BTC". Ce n est pas la rentabilite : c est une
  propriete du prix, qui se mesure sans trader. Donc rien a surajuster.

  Les sections 36 et 39 avaient balaye ces deux axes en PROFIT : InpCanalTF
  s inverse d une fenetre a l autre, InpCanalPeriode s inverse plus
  violemment encore, et la part de cellules positives passe de 100 % sur la
  fenetre de choix a 0 % sur la fenetre neuve. Ici on ne mesure pas un
  profit, donc ce piege ne s applique pas -- mais la question "le classement
  tient-il d une fenetre a l autre ?" reste entiere, et c est pour cela qu on
  mesure sur TROIS fenetres disjointes et non sur une.

  Le proprietaire disait que deux jours suffisent. C est vrai des petites
  combinaisons et faux de la plus grande : M15 periode 200 demande 200 x 15
  minutes, soit 2,08 jours, rien que pour CONSTRUIRE le canal une fois. Avec
  14 jours, chaque combinaison dispose d au moins 500 bougies d evaluation,
  donc d armes egales. Une passe par fenetre, quelques minutes chacune.
#>
param(
  [string]   $Install = 'C:\MT5_Demo4',
  [string]   $Symbole = 'BTCUSD',
  [string]   $TF      = 'M1',
  [int]      $Model   = 4,
  [string]   $Sortie  = 'C:\MT5_work\resultats\mesure_canal_hors',
  [string[]] $Fenetres = @('2026.11.01-2026.11.15', '2026.07.01-2026.07.15', '2026.03.01-2026.03.15')
)
$EA = 'MESURE_CANAL_HORS'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null

$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

foreach ($f in $Fenetres) {
  $du, $au = $f -split '-'
  $nom = 'f' + ($du -replace '\.','')
  $t0 = Get-Date
  & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
      -Sortie (Join-Path $Sortie $nom) -Du $du -Au $au -Model $Model 2>&1 | Out-Null
  $log = Join-Path (Join-Path $Sortie $nom) "$EA.log.txt"
  $n = 0
  if (Test-Path $log) { $n = (Get-Content $log -Encoding Unicode | Select-String 'MESURE_CANAL_HORS : M').Count }
  Write-Output ("  {0} -> {1,3} combinaison(s) mesuree(s)  {2,5:N0} s" -f $f, $n, ((Get-Date) - $t0).TotalSeconds)
}
Write-Output "Lire : python tools\lit_mesure_canal_hors.py $Sortie"
